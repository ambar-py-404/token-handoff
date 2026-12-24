import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import contextmanager
import os
import checkpoint
from concurrent.futures import ThreadPoolExecutor


@contextmanager
def project():
    old = Path.cwd()
    with tempfile.TemporaryDirectory() as root:
        os.chdir(root)
        try:
            yield
        finally:
            os.chdir(old)


class TestCheckpoint(unittest.TestCase):
    def setUp(self):
        ctx = project()
        ctx.__enter__()
        self.addCleanup(ctx.__exit__, None, None, None)
        self.data = dict(goal="Fix email", completed="Guard added",
                         pending="Verify", files="form.js",
                         tests="Not run", next="Test खाली input")

    def cli(self, *args):
        output = subprocess.check_output(
            [sys.executable, "-B", checkpoint.__file__, *args],
            input=json.dumps(self.data, ensure_ascii=False).encode())
        return json.loads(output)

    def test_resume_in_fresh_process(self):
        self.assertEqual(self.cli("read"), {"revision": "new", "path": str(checkpoint.TARGET.resolve())})
        saved = self.cli("save", "new")
        self.assertEqual(self.cli("read"), saved)
        self.assertEqual(saved["next"], self.data["next"])

    def test_bom_resume(self):
        self.cli("save", "new")
        raw = checkpoint.TARGET.read_bytes()
        checkpoint.TARGET.write_bytes(b"\xef\xbb\xbf" + raw)
        state = self.cli("read")
        self.assertEqual(state["next"], self.data["next"])
        self.data["tests"] = "Verified"
        self.assertEqual(self.cli("save", state["revision"])["tests"], "Verified")

    def test_utf16_message(self):
        raw = checkpoint.render(self.data).decode().encode("utf-16")
        checkpoint.TARGET.write_bytes(raw)
        with self.assertRaisesRegex(ValueError, "save the file as UTF-8"):
            checkpoint.read()
        self.assertEqual(checkpoint.TARGET.read_bytes(), raw)

    def test_tracked_ignore_notice(self):
        subprocess.run(["git", "init", "-q"], check=True)
        Path("app").mkdir()
        os.chdir("app")
        Path(".gitignore").write_bytes(b"# local rules\n")
        subprocess.run(["git", "add", ".gitignore"], check=True)
        def attempt(rev):
            return subprocess.run([sys.executable, "-B", checkpoint.__file__, "--root", ".", "save", rev],
                                  input=json.dumps(self.data).encode(), capture_output=True)
        first = attempt("new")
        self.assertEqual(first.returncode, 0)
        self.assertIn(b"tracked .gitignore", first.stderr)
        self.assertEqual(attempt(json.loads(first.stdout)["revision"]).stderr, b"")

    def test_nested_project(self):
        subprocess.run(["git", "init", "-q"], check=True)
        parent = Path.cwd()
        exclude = parent / ".git/info/exclude"
        prior = exclude.read_bytes() if exclude.exists() else None
        nested = parent / "nested project"
        nested.mkdir()
        os.chdir(nested)
        attempt = subprocess.run([sys.executable, checkpoint.__file__, "save", "new"],
                                 input=json.dumps(self.data).encode(), capture_output=True)
        self.assertNotEqual(attempt.returncode, 0)
        self.assertIn(b"--root", attempt.stderr)
        saved = self.cli("--root", ".", "save", "new")
        self.assertEqual(Path(saved["path"]), (nested / checkpoint.TARGET).resolve())
        self.assertEqual(self.cli("read", "--root", "."), saved)
        self.assertFalse((parent / checkpoint.TARGET).exists())
        self.assertEqual(prior, exclude.read_bytes() if exclude.exists() else None)
        subprocess.run(["git", "check-ignore", "-q", "--", checkpoint.TARGET.name], check=True)

    def test_single_latest(self):
        old = checkpoint.save("new", self.data)
        self.data.update(tests="Passed", pending="None", next="None")
        checkpoint.save(old["revision"], self.data)
        self.assertEqual(checkpoint.read()["tests"], "Passed")
        self.assertEqual(list(Path().iterdir()), [checkpoint.TARGET])

    def test_interruption(self):
        old = checkpoint.save("new", self.data)
        with patch.object(os, "replace", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                checkpoint.save(old["revision"], dict(self.data, tests="Passed"))
        self.assertEqual(checkpoint.read(), old)
        self.assertEqual(list(Path().iterdir()), [checkpoint.TARGET])

    def test_stale_revision(self):
        old = checkpoint.save("new", self.data)
        with self.assertRaises(ValueError):
            checkpoint.save("new", self.data)
        self.assertEqual(checkpoint.read(), old)

    def test_protect_existing(self):
        checkpoint.TARGET.write_bytes(b"my notes")
        with self.assertRaises(ValueError):
            checkpoint.save("new", self.data)
        self.assertEqual(checkpoint.TARGET.read_bytes(), b"my notes")

    def test_trailing_whitespace(self):
        old = checkpoint.save("new", self.data)
        with checkpoint.TARGET.open("ab") as f:
            f.write(b" \r\n\t\n")
        updated = checkpoint.read()
        self.assertEqual(updated["goal"], self.data["goal"])
        self.assertNotEqual(updated["revision"], old["revision"])

    def test_leftover_lock(self):
        lock = Path("AI_HANDOFF.md.lock")
        lock.touch()
        with self.assertRaisesRegex(ValueError, "writer.*interrupted"):
            checkpoint.save("new", self.data)
        self.assertTrue(lock.exists())

    def test_git_subfolder(self):
        subprocess.run(["git", "init", "-q"], check=True)
        saved = self.cli("save", "new")
        Path("src").mkdir()
        os.chdir("src")
        self.assertEqual(self.cli("--root", "..", "read"), saved)
        self.data["tests"] = "Passed"
        self.cli("save", saved["revision"], "--root", "..")
        self.assertEqual(self.cli("read", "--root", "..")["tests"], "Passed")
        self.assertFalse(checkpoint.TARGET.exists())

    def test_git_exclusion(self):
        subprocess.run(["git", "init", "-q"], check=True)
        exclude = Path(".git/info/exclude")
        exclude.parent.mkdir(exist_ok=True)
        exclude.write_bytes(b"# keep me")
        saved = self.cli("save", "new")
        self.cli("save", saved["revision"])
        self.assertEqual(subprocess.check_output(["git", "status", "--porcelain"]), b"")
        self.assertTrue(exclude.read_bytes().startswith(b"# keep me\n"))
        self.assertEqual(exclude.read_bytes().count(b"/AI_HANDOFF.md\n"), 1)

    def test_tracked_file(self):
        subprocess.run(["git", "init", "-q"], check=True)
        saved = self.cli("save", "new")
        subprocess.run(["git", "add", "-f", "AI_HANDOFF.md"], check=True)
        self.data["tests"] = "Changed"
        result = subprocess.run([sys.executable, "-B", checkpoint.__file__, "save", saved["revision"]],
                                input=json.dumps(self.data).encode(), capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"already tracked", result.stderr)
        self.assertEqual(self.cli("read"), saved)

    @unittest.skipUnless(os.name == "posix", "POSIX permissions")
    def test_shared_permissions(self):
        saved = checkpoint.save("new", self.data)
        checkpoint.TARGET.chmod(0o640)
        checkpoint.save(saved["revision"], dict(self.data, tests="Passed"))
        self.assertEqual(checkpoint.TARGET.stat().st_mode & 0o777, 0o640)

    def test_manual_template(self):
        docs = Path(checkpoint.__file__).parents[1] / "references/checkpoint.md"
        sample = docs.read_text(encoding="utf8").split("```md\n")[1].split("```")[0]
        checkpoint.TARGET.write_bytes(sample.encode())
        self.assertEqual(checkpoint.read()["goal"], "Reject blank checkout emails")

    def test_nul_rejected_before_writing(self):
        def reject(revision, field):
            payload = dict(self.data)
            payload[field] += "\x00tail"
            result = subprocess.run([sys.executable, "-B", checkpoint.__file__, "save", revision],
                                    input=json.dumps(payload).encode(), capture_output=True)
            self.assertNotEqual(result.returncode, 0)

        for field in self.data:
            reject("new", field)
            self.assertFalse(checkpoint.TARGET.exists(), field)
        saved = self.cli("save", "new")
        reject(saved["revision"], "next")
        self.assertEqual(self.cli("read"), saved)

    def attempt(self, raw, revision="new", **kwargs):
        return subprocess.run([sys.executable, "-B", checkpoint.__file__, "--root", ".", "save", revision],
                              input=raw, capture_output=True, **kwargs)

    def test_deep_json(self):
        result = self.attempt(b"[" * 200000)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(result.stderr.startswith(b"Checkpoint error:"), result.stderr[:100])

    def test_git_missing(self):
        Path(".git").mkdir()
        result = self.attempt(json.dumps(self.data).encode(), env={**os.environ, "PATH": ""})
        self.assertIn(b"Git is required", result.stderr)
        self.assertIn(b"manual fallback", result.stderr)

    def test_stale_ignore(self):
        subprocess.run(["git", "init", "-q"], check=True)
        Path("nested").mkdir()
        os.chdir("nested")
        for prior in (None, b"# keep\n"):
            ignore = Path(".gitignore")
            if prior:
                ignore.write_bytes(prior)
            result = self.attempt(json.dumps(self.data).encode(), "stale")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(ignore.read_bytes() if ignore.exists() else None, prior)

    def test_field_length(self):
        checkpoint.render(dict(self.data, goal="x" * 4096))
        with self.assertRaises(ValueError):
            checkpoint.save("new", dict(self.data, goal="x" * 4097))
        self.assertFalse(checkpoint.TARGET.exists())

    def test_control(self):
        checkpoint.render(dict(self.data, goal="a\tb"))
        with self.assertRaises(ValueError):
            checkpoint.save("new", dict(self.data, goal="a\x1bb"))
        self.assertFalse(checkpoint.TARGET.exists())

    def test_line_padding(self):
        raw = checkpoint.render(self.data).replace(b"Guard added\n", b"Guard added \t\n")
        checkpoint.TARGET.write_bytes(raw.replace(b"\n", b"\r\n"))
        self.assertEqual(checkpoint.read()["completed"], self.data["completed"])
        checkpoint.TARGET.write_bytes(raw.replace(b"- Goal:", b"- goal:"))
        with self.assertRaises(ValueError):
            checkpoint.read()

    def test_incomplete(self):
        for data in [{}, dict(self.data, tests=""), dict(self.data, next="a\nb")]:
            with self.assertRaises(ValueError):
                checkpoint.save("new", data)
        self.assertFalse(checkpoint.TARGET.exists())

    def test_parallel_first_save(self):
        with ThreadPoolExecutor(max_workers=20) as pool:
            results = list(pool.map(self.attempt, [json.dumps(self.data).encode()] * 20))
        self.assertEqual(sum(r.returncode == 0 for r in results), 1)
        self.assertEqual(list(Path().iterdir()), [checkpoint.TARGET])
        self.assertEqual(checkpoint.read()["goal"], self.data["goal"])

    def test_symlink(self):
        target = Path("original.md")
        target.write_bytes(b"preserve")
        try:
            checkpoint.TARGET.symlink_to(target)
        except OSError as error:
            if os.name == "nt" and getattr(error, "winerror", None) == 1314:
                self.skipTest("Windows symlink privilege unavailable")
            raise
        with self.assertRaisesRegex(ValueError, "linked checkpoint"):
            checkpoint.save("new", self.data)
        self.assertEqual(target.read_bytes(), b"preserve")

    def test_unignored(self):
        subprocess.run(["git", "init", "-q"], check=True)
        Path(".gitignore").write_bytes(b"!AI_HANDOFF.md\n")
        result = self.attempt(json.dumps(self.data).encode())
        self.assertIn(b"ignore override", result.stderr)
        self.assertFalse(checkpoint.TARGET.exists())

    def test_linked_worktree(self):
        subprocess.run(["git", "init", "-q"], check=True)
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                        "commit", "--allow-empty", "-qm", "fixture"], check=True)
        subprocess.run(["git", "worktree", "add", "-q", "--detach", "linked"], check=True)
        os.chdir("linked")
        self.cli("save", "new")
        self.assertEqual(subprocess.check_output(["git", "status", "--porcelain"]), b"")
        self.assertFalse((Path("..") / checkpoint.TARGET).exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
