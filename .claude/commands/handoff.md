---
description: End-of-shift handover - read the private plan, update the local PROGRESS.md and docs/MODIFICATIONS.md
---

End-of-shift handover for team Copy Paste FC.

1. Read the team plan in `CLAUDE.local.md` section 15 (private, git-ignored): gates, timeline, checklists.
2. Run `git log --oneline -15`, `git status --short` and `pytest -q`. Never invent results.
3. In `CLAUDE.local.md` section 15, tick `[x]` only for tasks whose "Done when" test passes now.
4. Rewrite `PROGRESS.md` completely, max 15 lines, exactly 4 lists: **Done**, **In progress** (with file names), **Next** (the next unchecked items of each person's checklist, in order), **Blockers / decisions needed**. PROGRESS.md is local only (git-ignored, never on GitHub); share it with the teammate privately.
5. Add one line per change versus the starter project to `docs/MODIFICATIONS.md`.
6. Show the staged file list and a proposed commit message (`docs:` prefix, no Co-Authored-By line). Never stage `CLAUDE.local.md`, `CLAUDE.md` or `PROGRESS.md`. Do not commit or push until the user says "ok".
