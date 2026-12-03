# Rival Schools 2 Translated

## Current status (2026-12-03)

**Current playable build: v186 plus the loading-card, School Life return-menu, Solo Play chapter, Tournament label, and roster-caption patches.** Use `justice-gakuen2-roster-captions.cue` for regular playtesting.

**v187 is the separate Fundamentals Exam 6 QA branch.** Its disc uses synthetic text to test layouts and live commands. The English lesson copy is pending. The v187 changes are outside the current playable build.

**Working on this repo with an AI assistant? Read [AGENTS.md](AGENTS.md), then the START HERE block of [HANDOFF_NEXT_CHAT.md](HANDOFF_NEXT_CHAT.md).** Older per-version status notes (v33-v37) are in [docs/archive/](docs/archive/); superseded scripts are in [legacy/scripts/](legacy/scripts/).

## Start here

- [Whole-disc roadmap (archived, old)](docs/archive/TRANSLATION_ROADMAP.md): priorities, batch workflow, release and recovery requirements.
- [Old milestone log](docs/archive/CURRENT_MILESTONE.md): historical (v29-era); the live status is above and in the handoff.
- [Progress ledger](translation_progress.json): separate draft, fit, build and native statuses.
- [Project handoff](docs/archive/PROJECT_HANDOFF.md): historical checkpoints and technical constraints.
- [Translation conventions](TRANSLATION_STYLE.md).

## Historical build notes

**v32 is withdrawn after a reported native boot freeze. Latest candidate: v33
boot hotfix.** A one-byte title-resource catalog correction preserves all v32
work. Catalog/sector checks and six tests pass; native boot is pending.
See [boot hotfix directions](docs/archive/BOOT_HOTFIX_V33.md). Keep v31 as fallback.


**Withdrawn build: v32.** Installs the supplied English title art,
repairs points/replay native layout defects, and translates the reported
first-term Practice Exam card. Earlier practice translations are retained.
Seven tests and all three updater paths passed; native testing is pending.
See [v32 details and directions](docs/archive/TITLE_EXAM_V32.md).


**Previous candidate: v31.** Current Points and the shared replay
prompts are English; the full FIERY SPRINT label and all v30 practice work are
retained. Updater paths from v29 and v30 passed exact-hash checks. Native testing
is pending. See [the v31 directions](docs/archive/MENU_FIXES_V31.md).


**Previous candidate: v30 practice interfaces.** All six practice
landing screens and seven rules pages are translated, shared menu labels are
updated, and FIERY SPRINT fits its native selection strip. The recovered-v29
sector updater reproduced the exact candidate hash. **Native testing is pending.**
See [practice audit and directions](docs/archive/PRACTICE_V30.md); keep v29.


**Recovered baseline: v29.** Its recovered BIN is 663,216,960 bytes, with
SHA-256 `f4f974c40220dd82925d4b17d6a31b3f95218a6017783666851204ea3040c67f`.
Archive extraction, CUE identity and all four startup-notice string slots passed
read-only checks. See [recovery verification](legacy/validation/boot-notice-v29-recovered.json).
The original build log/report was not supplied; v29 native gameplay is pending.

**Latest user-confirmed gameplay: v28.** Both Windows tests and final verification
passed; the user reports that Status and Diary menus work in DuckStation.
See [v28 details](docs/archive/STATUS_DIARY_V28.md) and legacy/validation/status-diary-v28-windows.json.
Keep v27 as its fallback. Not every item description or birthday variant is native-tested.

**Fresh-boot the recovered v29 CUE to test its startup notice.** See
[the v29 directions](docs/archive/BOOT_NOTICE_V29.md). It translates the two startup messages
using existing English glyphs. No additional private translation ZIP is needed.
Keep v28; practical-exam instruction graphics are still under investigation.

The project is moving to corpus-based batches instead of discovering each page
during a playthrough. The original-disc structural scan verified **78 School Life
text images, 62,639 message coordinates and 18,807 exact glyph/control patterns**.
Coordinates include repeats, variants and potentially unreferenced content.
These counts are not an English completion percentage.

## Existing translation and recovery work

Historical layers cover mode selection, School Life entry, admissions/enrollment,
English name entry, the quiz and fixed UI, stat messages, Taiyo ceremony,
pool/club orientation, club joining, spring field trip, event dates/titles and
matching location/name-insertion work. Coverage is partial; other schools and
later story content remain untranslated.

See the milestone/handoff for actual hashes and bounded playtest evidence.
The original recovery reproduced all 22 historical stages through v16; later
builders create separate verified candidates. Do not use an older builder over
a later working master without its required input hash.

## Tooling and reproducibility

Based on `mcpads/justice-gakuen2-kr-patch`, pinned upstream commit
`98ca12ddf082d6e2367b2963f76edf5a09242deb`.
The local `upstream/` checkout is intentionally not committed.

Read-only inventory (Python 3.11+ and Pillow, used by the shared reader):

```sh
python tools/inventory_disc_translation.py "/path/to/original.bin" "/private/disc-translation-inventory.json" --private-output "/private/source-review"
python tools/test_disc_translation_inventory.py
python tools/audit_shared_dates_batch01.py "/private/shared_daily_dates_batch01.json"
```

The optional private output contains extracted records and source fingerprints;
keep it outside public Git. See the roadmap for source binding, compression,
pointer, layout, sector and clean-rebuild requirements.

## Backups and public distribution

GitHub holds original translations, code, documentation, hashes and metadata.
It does **not** back up the original disc, extracted game assets/source text,
fonts, private codebook/workspace inputs, generated images or emulator saves.
Keep a separate private backup of those prerequisites and memory cards.

No ROM/disc image, BIOS or copyrighted game asset is distributed here.
The public-release goal is a reproducible differential patch for the exact
supported original, with installation directions, credits and known issues.
