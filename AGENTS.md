# AGENTS.md - rules for any AI assistant (Claude, ChatGPT/Codex) on this project

English patch for Justice Gakuen 2 / Rival Schools 2 (PSX, SLPM-86750), played in DuckStation.
This file is the shared contract. `CLAUDE.md` points here. If this file and an older doc disagree, this file wins.

## New here? Do these 5 things
1. Read this file, then the START HERE block of `HANDOFF_NEXT_CHAT.md`.
2. Run `git log -5` and `python tools/queue_status.py` to see where things stand.
3. Pick a task in `queue/open/` that you can do (check its **Needs** line: `emulator`, `image-generation` or `none`), move it to `queue/in-progress/`, and when done fill in **Result** and move it to `queue/done/`.
4. If you cannot do something (no emulator, cannot draw English art for a Japanese image), say so in the task file and move it back. Do not guess or fake it.
5. Never push, never commit disc data, never delete anything without the user's yes (see `docs/FILE_MANAGEMENT.md`). Mark anything you did not see in game as unverified.

## Read order
1. The "START HERE" block at the top of `HANDOFF_NEXT_CHAT.md` - the ONLY live handoff.
2. `PLAYTEST_HOWTO.md` (driving DuckStation) and `PLAYTEST_LIST.md` (what is verified / pending).
3. `TRANSLATION_STYLE.md` before writing any English text.
Everything in `docs/archive/` and `legacy/` is history. Do not treat it as current.

## Layout
- `queue/` - the work queue: one file per task, folder = status (`open/`, `in-progress/`, `done/`). Read `queue/README.md`; `python tools/queue_status.py` lists it. Any assistant may take a task it can do.
- `tools/` - the live Python toolchain (build chain v47 -> current; see the handoff's build table).
- `docs/FILE_MANAGEMENT.md` - what to keep and what is safe to delete (builds, screenshots, checkouts); `tools/workspace_audit.py` is its read-only audit.
- `docs/INVENTORY.md`, `docs/SAVESTATES.md`, `docs/ENDING_ENGINE.md` - live reference docs (what is still Japanese, how to test fast, how ending text is drawn).
- `assets/`, `translations/` - English text and small JSON inputs. Never commit extracted Japanese text, glyph tables, previews or disc data (see `.gitignore`).
- `tests/` - unit tests. Some still pin Codex-era scripts at the repo root (`build_*_english_v*.ps1`, `probe_stat_results_v18.ps1`, `Apply-Practice-Roof-v37.ps1`, `PRACTICE_*_V3*.md`); do not move those without updating the tests. Known baseline (project venv, `PYTHONPATH=tools python -m unittest discover -s tests` from `repo/`, 2026-11-28): 68 tests, 1 failure (quiz builder preflight, a PowerShell quirk), 3 errors (tests that need disc-path env vars such as `JG2_V33_V32`), 61 skipped. Anything beyond that is a regression.
- `legacy/scripts/` - superseded PowerShell/probe scripts (Codex era, v1-v37). Reference only.
- `docs/archive/` - superseded per-version notes, old handoffs and milestones.
- Game builds and screenshots live OUTSIDE the repo under `C:\Users\Fluent\JG2-Project\` (`1-KEEP\`, `2-CAN-DELETE\`, `KEEP-LIST.txt`, `screenshots\KEEP` and `screenshots\SCRATCH`) and in dated Codex folders. The START HERE block names the live checkout and the current playable CUE. There is ONE canonical checkout, `C:\Users\Fluent\JG2-Project\repo`; any other copy is a stale snapshot, so check your working directory before editing.

## Hard rules
- Never delete a build or screenshot yourself. Move replaceable builds to `2-CAN-DELETE`; only the user empties it. To free space, run `tools/workspace_audit.py`, show the user the keep/delete list with sizes, and delete only after an explicit yes. `original-disc`, `v46-base-for-next-patch`, `1-KEEP` and everything in `KEEP-LIST.txt` are never deleted.
- Screenshots: capture into `screenshots\SCRATCH`. A screenshot that a doc or queue item cites goes into `screenshots\KEEP\<topic>` first, and docs cite that path.
- Each build step takes the exact previous BIN as master (size 663216960 + SHA check, `JG2_MASTER` env var) and writes to a NEW folder.
- The user commits and pushes only when they say so. Never push on your own.
- Do not commit `*.bin`/`*.cue`/disc images or extracted game assets.
- Do not work around blocked installs (e.g. pip) - ask.
- Keep DuckStation fullscreen (F11) while playtesting; do not call `open_application` for it after launch (spawns a second copy).
- Bitmap font: A-Z, digits, space ! ' , - . / ? only; <= 20 cells per line, <= 4 lines.

## Workflow (how work is done here)
1. **Inventory before editing.** Know what is still Japanese before translating. The inventory is task 009; keep it current as items are fixed.
2. **Batch by source file.** Group every item that lives in one disc file (e.g. all of `DAT2/CEFT1.BIZ`) into one build. One build per batch, not one per sprite.
3. **Verify offline first.** Preview the patched sheet with the game's real palette, or dump VRAM from a savestate, before touching the emulator. Playing is for placement, cropping, timing and wording in context.
4. **Verify on a fresh boot of the newest CUE.** A savestate records its disc path and can silently load an older build, and the user does not trust retargeted states, so do not use `-state` to verify a build. Use a state only to read RAM offline (`docs/SAVESTATES.md` lists them). The Mode Select route to Skill 99 or Solo Play takes about a minute.
5. **One short in-game pass per batch.** Record what was seen and what was not in `PLAYTEST_LIST.md`; log newly found Japanese as inventory entries, not as ad-hoc tasks.
6. **Split by capability.** Tasks that need real art generation go to whoever has image tools; the sprite painter and emulator work go to whoever can drive DuckStation.

## Shared vocabulary (so both assistants mean the same thing)
- **Build / BIN / CUE**: one patched disc image and its cue. Never committed.
- **Master**: the exact previous BIN a builder checks by size and SHA-256.
- **Current playable**: the build the handoff START HERE names for regular play.
- **KEEP / SCRATCH**: see `docs/FILE_MANAGEMENT.md`. Unlabelled means ask, not delete.
- **Verified**: seen in DuckStation on a fresh boot. Offline readback alone is only "built".

## Handoff protocol (so two assistants don't collide)
- Before starting: read the START HERE block, then `git status` / `git log -5`. Say which build you are continuing from.
- One assistant works on a given build step at a time. Note in START HERE who has it ("in progress: <assistant>, <target>") and clear it when done.
- Open work lives in `queue/`, not in the handoff. Claim by moving the task file to `in-progress/`; finish by filling in **Result** and moving it to `done/`; if you cannot finish, move it back with notes.
- After each VERIFIED (seen in game) build: update START HERE and `PLAYTEST_LIST.md`. Do not create new `*_Vnn.md` files or new root-level scripts; put feature notes in the handoff or in a short file under `docs/`, and new tools in `tools/`.
- Mark anything not seen in game as unverified. "Built" is not "works".
