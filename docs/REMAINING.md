# What is left to translate (as of v219, 2026-12-12)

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
- Single glyph cells on the `DAT2/EDITMOJI.TIZ` word sheet (性別, 男女, 削除, 表示 and the like) are still Japanese; no rewritten string uses them, and whether any sprite draws them is unknown.

## Signs painted into artwork (left as is unless wanted)
`OMOIDE.TZZ` and `NKBG.BIZ` were checked on v219: the wide portrait sheets, event pictures, town backgrounds and a
sample of the gallery backdrops. No Japanese interface text or captions; only signs inside the art (beach-contest and
shop banners, food stalls, the culture festival board, haunted-house and shrine signs, cafe menus). The narrow
character cut-outs were not all looked at.

## Not yet checked (could hold more)
- Kanji glyph cells for school and place names on the `SELP` sheets; whether any screen still draws them.
- Signs inside fight stage textures (a poolside "no running" sign was seen in game).
- Voices and movies are out of scope (not subtitled).

## Built but never seen in game
Shutdown notice, the `Is this lineup OK?` prompt, Edit word-sheet labels (need a saved EDIT fighter), Password code-menu lines, stat labels and ratings, memory-card save title, Ending pictures, edit portraits, gallery captions, staff credits, CEFT3 banners, TRUE BOND burst, the GO!, team-up and guts strips, school-song lyrics and backdrops, loading cards 15/16/17/30/31/33, finishing-move strips.

Seen on v219 (fresh boot): tournament certificate, `Play again?`, `Shuffle team order?`, the bracket WINNER,
HYO / NAGARE / ROBERTO name labels, the DREAM ATTACK strip (from a CPU attack).
