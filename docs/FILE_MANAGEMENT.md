# File management (what to keep, what is safe to delete)

One setup for every assistant (Claude, ChatGPT/Codex) and the user. Disc images are 632 MB each and a normal week produces dozens, so deleting with confidence needs a convention, not memory. Nothing here goes in git: it is about the workspace folders next to the repo.

## The folders (workspace root: `C:\Users\Fluent\JG2-Project\`)

| Folder | Meaning | Who may delete |
|---|---|---|
| `1-KEEP\` | builds that must survive: `original-disc`, `v46-base-for-next-patch`, the last fully verified rollback (v155) and older chain builds | nobody without the user's explicit yes |
| `KEEP-LIST.txt` | builds that must survive but live in dated Codex folders (the current playable build, the exact master for the next builder, chain stages, checkpoint `.sav` folders) | nobody without the user's explicit yes |
| `2-CAN-DELETE\` | replaceable builds | assistants **move** things here; only the user (or an explicit "empty it") deletes |
| `screenshots\KEEP\<topic>\` | screenshots that repo docs or queue items cite, one folder per topic (`008-win-banner`) | nobody without the user's yes |
| `screenshots\SCRATCH\` | every other capture (`loopcap2.ps1` writes here) | anyone, any time |
| `qa\` or a dated Codex folder | working output of a build or test (new build folders go here) | see "Deleting" below |

The audit tool treats any path containing a folder named `1-KEEP` or `KEEP`, or inside a `KEEP-LIST.txt` entry, as protected, and `2-CAN-DELETE` or `SCRATCH` as disposable. Anything else is unclassified and needs a decision.

## One checkout, one source of truth
- The canonical checkout is `C:\Users\Fluent\JG2-Project\repo`. Claude and Codex both work there, and it is the folder that is pushed to GitHub. Copies elsewhere (for example the dated folders under `Documents\Codex`) are stale snapshots: do not edit them, and delete them only through the protocol below.
- There are no mirrored handoff files. `HANDOFF_NEXT_CHAT.md` and `PLAYTEST_LIST.md` exist once, in the repo.
- Savestates record the disc path they were made on. Moving or deleting a build folder breaks states in that folder, so do not move a KEEP-LIST folder; add and remove lines in `KEEP-LIST.txt` instead.

## What counts as KEEP
1. `original-disc` and `v46-base-for-next-patch`, always.
2. The current playable build, and the previous build in the chain (the exact master the next builder checks by SHA).
3. The last fully verified rollback.
4. Chain stage builds the handoff names, until a later build supersedes them and the handoff stops naming them.
5. Screenshots a doc or queue item cites, copied into `screenshots\KEEP\<topic>\` and cited by that path.

Everything else is replaceable: each build is reproducible from the committed builder, `translations/*.json` and the previous BIN.

## Adding things (the habit that makes cleaning safe)
- New builder output goes to a new folder (builders already require this). Name it `vNNN-topic`.
- After a build is verified: add its folder to `KEEP-LIST.txt` if it is now current, the master for the next step, or a named stage. Update the handoff build table.
- Screenshots: capture into `screenshots\SCRATCH\`. If a doc or queue item will mention one, copy it into `screenshots\KEEP\<topic>\` first and cite that path. Never cite a SCRATCH path.
- Scripts and notes for a task go in `tools/` or `docs/`, not in `work\`.

## Deleting (protocol for any assistant)
1. Run the audit. It is read-only:
   ```powershell
   python tools\workspace_audit.py --root C:\Users\Fluent\JG2-Project --root C:\Users\Fluent\Documents\Codex --hash
   ```
   `safe` means disposable (SCRATCH or `2-CAN-DELETE`) or byte-identical to a KEEP image and not named in the docs. `ask` means unclassified and unnamed. `protected` means KEEP or named in the repo docs.
2. Show the user the list with sizes: what goes, what stays and why. Deletion is permanent and cannot be undone by a git checkout.
3. Delete only after an explicit yes for that list. Delete files, not folders that hold `.sav`, `.cue` or report files you did not list.
4. Never delete anything in `1-KEEP` or on `KEEP-LIST.txt`, and never empty `2-CAN-DELETE` unasked.
5. Afterwards re-run the audit and note what was removed in the commit or handoff message when it changes what a doc names.

Last cleanup: 2026-12-03, 65 disc images and old screenshots (about 41 GB) after a SHA-256 audit; 13 images kept.
