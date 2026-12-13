# What is left to translate (as of v217, 2026-12-12)

One list. "Changed" means differs from the original disc; it does not mean proofread or seen in game.

## Dating sim / story text (`DAT2/MG*.BIZ`, 78 records), rechecked on v210
No Japanese was found in dialogue, prompts, stats, items or practice descriptions. The earlier counts (6 dialogue,
322 name/stat slots, 78 memory-card, 4 practice) were almost all English already in the original wide letters
(CLEAR!, NO DATA, DATA ERROR, CANCEL, ?, digits). Translated strings were also checked for leftover kana: only digits
and punctuation from the original font remain.

Still Japanese, and apparently developer debug menus (inferred, never seen in play; `make_dialogue_spec_v47.py`
calls the pick menus "debug-style"):
- "誰にしますか" (pick a character) name list, 78 records.
- Month, day, school, club and event pick menus in MGK04.BIZ, MGT00.BIZ (English elsewhere; skipped for lack of space).

Not done: proofreading every route in game (line breaks, meaning, names). Only samples of paths have been played.

## Pictures with Japanese
| What | Where | Who |
|---|---|---|
| 先制 (first hit) popup | source not found (not in the CEFT sheets searched) | find |
| 完全 win-mark icon (beside V / D / T / P) | `DAT2/CEFT1.BIZ` TIM 0x10800 | painter |
| "スア" pair beside the small digits, use unknown | `DAT2/CEFT3.BIZ` TIM 0x10800 | find where it shows |
| Fundamentals Exam 6, second-term HUD counters, exam character-select choices | SIKEN files | painter |
| Last four posters (text review) | `DAT2/CARD.BIZ` | review |

## Menu / system text
- Word sheet in `DAT2/EDITMOJI.TIZ` (TIM at stream offset 0x21000): キャラデータ, パスワード入力, パスワード表示, CPUエディット, 登録抹消, 中止, 確認 and the move-guide words. Drawn by sprite tables in `SLPS_021.20` (around 0x7993c) and by `0xffRC` string codes.
- Modchip shutdown notice (`KOUBAI2.BIN`, `MGTIT`, `MODESEL.BIN`).
- Prompts seen mixed-language: `Is this lineup OK?`, `Play again?`, `Shuffle team order?` (queue 007).

## Not yet checked (could hold more)
- 768x256 sheets in `OMOIDE.TZZ` and `NKBG.BIZ`.
- Signs inside fight stage textures (a poolside "no running" sign was seen in game).
- Voices and movies are out of scope (not subtitled).

## Built but never seen in game
Password code-menu lines, stat labels and ratings, memory-card save title, Ending pictures, edit portraits, gallery captions, staff credits, CEFT3 banners, tournament certificate, TRUE BOND burst, HYO / NAGARE / ROBERTO labels, Training GO! and team-up/dream/guts strips, school-song lyrics and backdrops, loading cards 15/16/17/30/31/33, finishing-move strips.
