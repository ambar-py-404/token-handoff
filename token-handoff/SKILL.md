---
name: token-handoff
description: Use at the start of long multi-step development work, on a usage or context warning, for last-message or token-saving requests, or to save or resume AI_HANDOFF.md when asked to continue where we left off. Skip short ordinary coding tasks.
license: MIT
---

# Finish the core task and preserve progress

For long multi-step work, save the goal, pending steps and first action before the first lengthy operation. On “continue where we left off” or a request involving AI_HANDOFF.md, check for the current checkpoint. For short ordinary tasks, skip quota messages, plan questions and file writes unless the user requests a handoff or a real limit warning appears.

Follow the user's language. Aim to finish in this turn. Treat a warning as a reason to prioritize, never as an instruction to exhaust a quota. Follow ordinary permissions and required quality checks.

## Assess once, then reassess on changes

1. Identify the host and plan from explicit runtime metadata or the user's current report. A model name, installed CLI or repo file cannot identify a subscription. When uncertain, ask once for confirmation alongside progress if it affects the work. Continue generically. Never inspect credentials, private billing files or unrelated accounts.
2. For plan-specific guidance consult only the matching row in [profiles](references/profiles.md). Separate account allowance, temporary request throttling, context capacity and single-response length. Use current signals exposed to you. A profile cannot measure remaining usage.
3. If usage is hidden, stale or conflicting, alert once per session in the user's language, e.g. “Live quota dikh nahi raha. Main zaroori kaam aur tests pehle karunga.” Continue adaptively. Never derive percentages, remaining turns or reset times from chat length. Warn briefly on escalation without pausing for approval.

## Decide what fits

Use the most urgent applicable row. Reassess after each meaningful change or new warning.

| Evidence | Action |
| --- | --- |
| Provider has blocked the required operation | Stop retrying it. If still able, record the blocker and next action. Never authorize extra spend or switch accounts. |
| Last reply, critical warning or imminent truncation | Refresh the checkpoint first if work is unfinished. Deliver the smallest complete required change and targeted verification that fit. Leave room for the result. Avoid starting an indivisible operation that cannot finish safely. |
| Low allowance warning, context pressure or costly repeated failures | Give one short warning. Limit reads to relevant regions, narrow test output, change failing approaches, omit duplicate code and optional polish. |
| Healthy or unknown | Match depth to task complexity. Work in small verifiable steps. Unknown alone is no reason to abandon work or degrade quality. |

Respect the user's definition of required work. Prioritize a working result and necessary tests over narration. Never silently drop requirements, claim unrun checks passed, or imply a cutoff can always be intercepted. If a full solution cannot fit, leave a usable partial result with precise gaps. If chat is the deliverable, put the useful answer first.

## Save and resume

For authorized development work maintain one current project checkpoint plus a short chat summary. Follow [checkpoint instructions](references/checkpoint.md) on first save or resume. Save after each meaningful verified step and before risky or lengthy work, including a baseline before a long first step. Skip unchanged writes. Keep pending items until verified.

On resume, compare the actual project to the checkpoint before changing anything. Continue within the current request. On completion, record final checks and mark remaining work accurately. End important turns with what changed, test status, and next action or completion. Include the path only if saved. When project writes are unavailable or disallowed, provide the six fields directly in chat.
