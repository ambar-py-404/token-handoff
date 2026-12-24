"""Read or replace a six-field handoff in the current project."""
import argparse
import hashlib
import json
import os
import socket
import stat
import subprocess
from pathlib import Path
import sys
import tempfile
import unicodedata

TARGET = Path("AI_HANDOFF.md")
FIELDS = ("goal", "completed", "pending", "files", "tests", "next")
HEADER = "# AI Handoff\n\n"


def git(*args, allowed=(0,)):
    try:
        result = subprocess.run(["git", *args], capture_output=True)
    except FileNotFoundError:
        raise ValueError("Git is required inside a repository. See the manual fallback in references/checkpoint.md.") from None
    if result.returncode not in allowed:
        raise ValueError(f"Git {args[0]} failed. Check repository access")
    return result


def enter_project(root):
    if root is not None:
        os.chdir(Path(root).resolve(strict=True))
    cwd = Path.cwd()
    if Path(".git").exists():
        return "worktree"
    if any((p / ".git").exists() for p in cwd.parents):
        if root is None:
            raise ValueError("Inside a parent repository. Pass --root with the intended project directory")
        return "nested"
    return "standalone"


def protect_local_files(location):
    if location == "standalone":
        return
    names = [TARGET.name, TARGET.name + ".lock"]
    if git("ls-files", "--", *names).stdout:
        raise ValueError("Handoff or lock already tracked. Use chat, leave index unchanged")
    exclude = (Path(".gitignore") if location == "nested" else
               Path(git("rev-parse", "--git-path", "info/exclude").stdout.decode("utf-8").rstrip("\r\n")))
    if exclude.is_symlink() or exclude.parent.is_symlink():
        raise ValueError("Refusing linked Git exclude path")
    exclude.parent.mkdir(exist_ok=True)
    rules = ["/" + name for name in names] + ["/.AI_HANDOFF.*.tmp"]
    previous = exclude.read_bytes() if exclude.exists() else b""
    missing = [rule.encode() for rule in rules if rule.encode() not in previous.splitlines()]
    if missing:
        tracked = location == "nested" and bool(git("ls-files", "--", ".gitignore").stdout)
        prefix = b"\n" if previous and not previous.endswith(b"\n") else b""
        with exclude.open("ab") as stream:
            stream.write(prefix + b"\n".join(missing) + b"\n")
        if tracked:
            print(f"Updated tracked .gitignore at {exclude.resolve()}. Review its diff before committing.", file=sys.stderr)
    for name in names + [".AI_HANDOFF.probe.tmp"]:
        if git("check-ignore", "-q", "--", name, allowed=(0, 1)).returncode:
            raise ValueError("Git ignore override detected. Use chat only")


def render(data):
    if not isinstance(data, dict) or set(data) != set(FIELDS):
        raise ValueError("Expected goal, completed, pending, files, tests, next")
    lines = []
    for key in FIELDS:
        value = data[key]
        if not isinstance(value, str) or len(value) > 4096:
            raise ValueError(f"{key} must be a string of at most 4096 characters")
        if not value.strip() or value.splitlines() != [value]:
            raise ValueError(f"Expected one nonempty line for {key}")
        if any(unicodedata.category(c) == "Cc" and c != "\t" for c in value):
            raise ValueError(f"Unexpected control character in {key}")
        lines.append(f"- {key.title()}: {value.strip()}\n")
    return (HEADER + "".join(lines)).encode("utf-8")


def read():
    if TARGET.is_symlink():
        raise ValueError("Refusing a linked checkpoint")
    try:
        raw = TARGET.read_bytes()
    except FileNotFoundError:
        return {"revision": "new"}
    try:
        decoded = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("Open the checkpoint in your editor and save the file as UTF-8, then retry.") from None
    if "\x00" in decoded:
        raise ValueError("Check the editor encoding and save the file as UTF-8, then retry.")
    text = decoded.replace("\r\n", "\n").rstrip() + "\n"
    if text.startswith(HEADER):
        text = HEADER + "\n".join(line.rstrip(" \t") for line in text[len(HEADER):].split("\n"))
    rows = text.removeprefix(HEADER).splitlines()
    data = {key: row.removeprefix(f"- {key.title()}: ")
            for key, row in zip(FIELDS, rows)}
    if len(rows) != len(FIELDS) or render(data).decode() != text:
        raise ValueError("Unrecognized file. Preserve it and use chat")
    return {"revision": hashlib.sha256(raw).hexdigest(), **data}


def save(expected, data, location="standalone"):
    raw = render(data)
    lock = TARGET.with_suffix(".md.lock")
    try:
        with lock.open("x", encoding="utf-8") as marker:
            marker.write(f"host={socket.gethostname()} pid={os.getpid()}\n")
    except FileExistsError:
        raise ValueError(f"{lock.absolute()} exists. Another writer may be active or a save was interrupted. "
                         "Verify host/PID and all writers before moving a confirmed stale lock aside. "
                         "Reread before retrying. If unsure, use chat.") from None
    tmp = None
    try:
        current = read()
        if expected != current["revision"]:
            raise ValueError("Checkpoint changed. Reread before saving")
        protect_local_files(location)
        if all(current.get(k) == data[k].strip() for k in FIELDS):
            return current
        with tempfile.NamedTemporaryFile(dir=".", prefix=".AI_HANDOFF.", suffix=".tmp", delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        if os.name == "posix" and current["revision"] != "new":
            tmp.chmod(stat.S_IMODE(TARGET.stat().st_mode) & 0o777)
        if read() != current:
            raise ValueError("Concurrent edit detected")
        os.replace(tmp, TARGET)
        return read()
    finally:
        lock.unlink()
        if tmp:
            tmp.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--root", help="Authorized project directory")
        parser.add_argument("action", choices=["read", "save"])
        parser.add_argument("revision", nargs="?")
        args = parser.parse_args()
        location = enter_project(args.root)
        if args.action == "read" and args.revision is None:
            result = read()
        elif args.action == "save" and args.revision is not None:
            try:
                data = json.loads(sys.stdin.buffer.read())
            except RecursionError:
                raise ValueError("Checkpoint JSON is nested too deeply") from None
            result = save(args.revision, data, location)
        else:
            raise ValueError("Use read or save REVISION with JSON stdin")
        print(json.dumps({**result, "path": str(TARGET.resolve())}))
    except (OSError, ValueError) as error:
        sys.exit(f"Checkpoint error: {error}")
