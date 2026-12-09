---
description: End-of-shift handover - update PROGRESS.md and docs/MODIFICATIONS.md, then show what to commit
---

End-of-shift handover for team Copy Paste FC.

1. Run `git log --oneline -15` and `git status --short` to see what changed this shift.
2. Run `pytest -q` and note the result (number passed / failed). Never invent results.
3. Rewrite only the **Handover** block at the top of `PROGRESS.md` (4 lists, max 15 lines total); never delete the Plan part below it:
   - **Done**: what was finished this shift (only items whose test passes).
   - **In progress**: what is started but not finished, with the file name.
   - **Next**: the next unchecked items of each person's checklist (PROGRESS.md "Checklists"), in order.
   - **Blockers / decisions needed**.
   No surnames, emails or secrets: PROGRESS.md is public.
4. Tick `[x]` in the PROGRESS.md checklists only for tasks whose "Done when" test passes now.
5. Add one line per change versus the starter project to `docs/MODIFICATIONS.md`.
6. Show the staged file list and a proposed commit message (`docs:` prefix, no Co-Authored-By line). Do not commit or push until the user says "ok".
