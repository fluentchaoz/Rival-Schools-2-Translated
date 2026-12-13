# What is left to translate (as of v206, 2026-12-12)

One list. "Changed" means differs from the original disc; it does not mean proofread or seen in game.

## Dating sim / story text (`DAT2/MG*.BIZ`, 78 records), counted on v206
| Group | Changed | Still Japanese |
|---|---:|---:|
| Dialogue, both player variants (selectors 0/1) | 40,133 | 6 |
| Names, stats, items (selector 2) | 12,938 | 322 slots (84 distinct) |
| Daily prompts (selectors 3/4) | 5,928 | 0 |
| Memory-card messages (selector 5) | 2,340 | 78 slots (1 distinct) |
| Practice descriptions (selector 6) | 890 | 4 |

Count script: `tools/audit_remaining_text.py` (paths edited to the newest BIN).
Not done: proofreading every route in game (line breaks, meaning, names). Only samples of paths have been played.

## Pictures with Japanese
| What | Where | Who |
|---|---|---|
| Loading cards 15 (ジャイアント雷蔵), 16 (handwritten note), 17 (雹), 30 (一文字伐), 31 (若葉ひなた), 33 (シャッターチャンス!) | `DAT2/ALOAD32.BIZ` | ChatGPT art, then import |
| School-song backdrop titles (Taiyo, Gorin, Gedo) | `DAT2/KOUKA00/01/03.BIZ` TIM 0 | ChatGPT art, then import |
| Award certificate | `DAT2/TOROFY.BIZ` | ChatGPT art, then import |
| 友情 burst, two vertical name labels, 電/流 badges, 先制 popup | `DAT2/CEFT1.BIZ` | painter |
| Training gold labels (開始, ツープラトン, 完全燃焼, 根性) | `DAT2/CEFT3.BIZ` TIM 0x10800 | painter |
| Fundamentals Exam 6, second-term HUD counters, exam character-select choices | SIKEN files | painter |
| Last four posters (text review) | `DAT2/CARD.BIZ` | review |

## Menu / system text
- Training pause menu and tips (glyph table; string records not found yet).
- Password screen (`DAT1/PASS.BIN`), never examined.
- Memory-card save title (`DAT1/MGAME.BIN`, `SLPS_021.20`).
- Modchip shutdown notice (`KOUBAI2.BIN`, `MGTIT`, `MODESEL.BIN`).
- Prompts seen mixed-language: `Is this lineup OK?`, `Play again?`, `Shuffle team order?` (queue 007).

## Not yet checked (could hold more)
- 768x256 sheets in `OMOIDE.TZZ` and `NKBG.BIZ`.
- Voices and movies are out of scope (not subtitled).

## Built but never seen in game
Ending pictures, edit portraits, gallery captions, staff credits, CEFT3 banners, school-song lyrics, finishing-move strips.
