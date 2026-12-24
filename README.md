# Token Handoff v1.4

Token Handoff helps a coding assistant finish the core task when usage is low, and resume later from a small project checkpoint (`AI_HANDOFF.md`).

It **cannot** read your private quota, add usage, or save anything after a sudden cutoff. Recovery depends on the last successful save.

**Requirements:** Python 3.10+ for the helper script. Git is needed when saving inside a repository. Without them the skill falls back to a manual or chat-only handoff.

## Install

Pick **one** method. "All projects" installs for your user account. "One project" installs inside a single repository.

### Method 1: GitHub CLI (one command)

Needs [GitHub CLI](https://cli.github.com/manual/gh_skill_install) 2.90.0 or later. `gh skill` is in preview.

```shell
gh skill install ambar-py-404/token-handoff token-handoff --agent AGENT --scope user
```

Replace `AGENT` with `claude-code`, `codex`, `cursor`, `gemini-cli`, `antigravity`, `antigravity-cli`, `github-copilot`, `devin` or `grok`. Use `--scope project` to install into the current repository only.

Gemini CLI also has its own installer:

```shell
gemini skills install https://github.com/ambar-py-404/token-handoff.git --path token-handoff
```

### Method 2: Git clone and copy

First find your folder:

| Assistant | All projects | One project |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills` | `.claude/skills` |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | `~/.agents/skills` | `.agents/skills` |
| [Cursor](https://cursor.com/docs/skills) | `~/.cursor/skills` | `.cursor/skills` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `~/.gemini/skills` | `.gemini/skills` |
| [Antigravity (app and CLI)](https://antigravity.google/docs/skills/) | `~/.gemini/config/skills` | `.agents/skills` |
| [GitHub Copilot](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills) | `~/.copilot/skills` | `.github/skills` |
| [Windsurf / Devin Desktop](https://docs.devin.ai/desktop/cascade/skills) | `~/.codeium/windsurf/skills` | `.devin/skills` |
| Grok Build (terminal) | `~/.grok/skills` | `.grok/skills` |

**macOS / Linux** (change the first line to your folder):

```bash
SKILLS="$HOME/.claude/skills"
git clone https://github.com/ambar-py-404/token-handoff.git
mkdir -p "$SKILLS"
cp -R token-handoff/token-handoff "$SKILLS/"
```

**Windows PowerShell** (change the first line to your folder):

```powershell
$Skills = "$HOME\.claude\skills"
git clone https://github.com/ambar-py-404/token-handoff.git
New-Item -ItemType Directory -Force $Skills | Out-Null
Copy-Item -Recurse -Force token-handoff\token-handoff $Skills
```

### Method 3: Manual (no terminal)

1. On this page, click **Code → Download ZIP** and extract it.
2. Inside the extracted folder, copy the `token-handoff` folder (the one containing `SKILL.md`).
3. Paste it into your folder from the table above. Create the folder if it does not exist. Folders starting with a dot are hidden: press `Cmd+Shift+.` on macOS, or enable **Hidden items** on Windows.

The result must look like `.../skills/token-handoff/SKILL.md`. Then start a new session.

### Claude app (web, desktop)

1. In **Settings → Capabilities**, turn on code execution and file creation.
2. Zip the `token-handoff` folder itself (the zip must contain the folder, not just its files).
3. Open [claude.ai/plugins](https://claude.ai/plugins), then **Add → Upload plugin**, and choose the zip. If your sidebar shows **Customize**, use **Customize → Skills → + → Upload a skill**.

See [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

### Any other AI (no skill support)

Attach or paste `token-handoff/SKILL.md` and `token-handoff/references/checkpoint.md` into the chat or project instructions, then say:

> Follow this Token Handoff workflow for this task.

The script will not run there unless the AI can run code. It can still give you the six-line handoff as text.

## Use it

| Assistant | Call it explicitly |
| --- | --- |
| Claude Code, Cursor, Antigravity | `/token-handoff` |
| Codex | `$token-handoff` |
| Windsurf / Devin Desktop | `@token-handoff` |
| Gemini CLI, GitHub Copilot, others | "Use the token-handoff skill." |

Example prompts:

- "Migrate the checkout in stages. Save a checkpoint before the first stage."
- "I'm on my last message. Finish the validation fix and record what still needs testing."
- "Continue where we left off. Read AI_HANDOFF.md and check the current diff first."

## Sample AI_HANDOFF.md

```md
# AI Handoff

- Goal: Reject blank checkout emails
- Completed: Added the input guard
- Pending: Check keyboard submission
- Files: src/form.ts, tests/form.test.ts
- Tests: Form unit tests passed; browser test pending
- Next: Run the checkout keyboard smoke test
```

Keep handoffs local and omit credentials and personal data. The helper adds Git ignore rules before saving. In a project nested inside another repository, it can update that project's `.gitignore`. See the [checkpoint guide](token-handoff/references/checkpoint.md).

## Uninstall

Delete the `token-handoff` folder from your skills folder.

## Tests

From the repository root, with Git on PATH:

```shell
python -B token-handoff/scripts/test_checkpoint.py
```

Use `python3` if `python` is unavailable.

## License

[MIT](LICENSE) © 2026 [Ambar Sharma](https://github.com/ambar-py-404)

---

Install paths and commands were checked against vendor documentation in December 2026. These tools change often, so follow the linked page if a path does not work.
