# Token Handoff v1.4

Token Handoff helps a coding assistant finish the core task when usage is low and resume from a small project checkpoint. It records a baseline before long multi-step work and updates it after verified progress. Short ordinary coding tasks stay quiet.

The skill cannot read your private quota, add usage or save anything after a sudden cutoff. It can use a warning exposed by the host or supplied by you. Recovery depends on the last successful save. In a chat-only environment, carry the handoff text into the next conversation.

## Install

Clone the repository:

```shell
git clone https://github.com/ambar-py-404/token-handoff.git
```

Copy the entire `token-handoff/` folder from this repository into one of the following directories. Create the destination directory first. The resulting path should end in `skills/token-handoff/SKILL.md`.

| Assistant | In one project | For your user account |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `~/.claude/skills/` |
| [Codex](https://developers.openai.com/codex/skills) | `.agents/skills/` | `~/.agents/skills/` |

Start a fresh session in the project. Use `/token-handoff` in Claude Code or `$token-handoff` in Codex to request the skill explicitly. The helper uses Python 3.10 or later and the standard library. Git is needed for repository saves. See the [checkpoint guide](token-handoff/references/checkpoint.md) for manual and chat-only fallbacks.

## Example prompts

- “Migrate the checkout in stages. Save a checkpoint before the first stage.”
- “I'm on my last message. Finish the validation fix and record what still needs testing.”
- “Continue where we left off. Read AI_HANDOFF.md and check the current diff first.”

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

Keep handoffs local and omit credentials and personal data. The helper adds Git ignore rules before saving. When you explicitly select a project nested inside another repository, it can update that project's .gitignore.

## Tests

Run from the repository root with Git on PATH:

```shell
python -B token-handoff/scripts/test_checkpoint.py
```

Use `python3` if `python` is unavailable. Tests run in temporary projects. GitHub Actions runs the suite on Ubuntu, macOS and Windows with Python 3.10 and 3.13. POSIX permissions and Windows symlink privileges are platform-dependent.

## License

[MIT](LICENSE) © 2026 [Ambar Sharma](https://github.com/ambar-py-404)
