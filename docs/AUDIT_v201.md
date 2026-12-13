# Whole-disc audit of v200 (2026-12-11)

Tool: `tools/audit_disc_v201.py <v200 BIN> <original BIN> <out dir>` (output stays outside the repo; v200 run is in `JG2-Project/work/audit201`).
It compares every file with the original disc, lists each indexed TIM as painted or original, renders contact sheets of the original (never painted) TIMs,
and scans raw data of DAT1 and the EXE for Shift-JIS runs. This replaces the v45 `REMAINING_JAPANESE_AUDIT.md` as the "what is left" list.

## Totals
947 files; 644 byte-identical to the original, 301 changed. Indexed TIMs: 207 painted, 489 original. Most untouched files are fighter and stage data (PL*, PLE*, PPE*, INST, CST*), sound (COMN, VAB, SEP) or movies, and the sheets show no text in them.

## Confirmed remaining Japanese (ranked)
| # | Where | What | Seen when | Technique |
|---|---|---|---|---|
| 1 | `DAT2/EDSR.BIZ` TIMs 0xa0000 (1024x256), 0xc0800 (512x256) | staff roll credit text (role titles in green, names in white); the art around it needs nothing | ending credits | painter, names stay romanized from the roll |
| 2 | `DAT2/CEFT3.BIZ` TIM 0x19000 (256x256) | round announcer banners: 最終 / 第N戦 / 開始! / 決着 and numerals 一二三四五 (red ladder frame) | a mode that uses CEFT3 (not yet identified) | banner painter (v157 style) |
| 3 | `DAT2/CEFT3.BIZ` TIM 0x10800 (256x256) | Training mode tips (yellow Japanese paragraph), トータルコンボダメージ, ツープラトン, 完全燃焼, 根性, 開始 | Training mode | glyph/label painter |
| 4 | `DAT2/KOUKA00-04.BIZ` | school-song lyric sheets (vertical text, 320x256, TIM 0x3c800) plus the 校歌 title strip on the art | school songs | vertical band text |
| 5 | `DAT2/TOROFY.BIZ` | award certificate | winning a tournament | image generation |
| 6 | `DAT1/MGAME.BIN`, `SLPS_021.20` | memory-card save title `私立ジャスティス学園熱血青春日記` | memory card manager | SJIS title string (check the format) |
| 7 | `DAT1/KOUBAI2.BIN`, `MGTIT.BIN`, `MGTIT.BIZ`, `MODESEL.BIN` | forced-shutdown notice `強制終了しました / 本体が改造されている / おそれがあります` | only on modchip detection | low value |
| 8 | CEFT1 leftovers | 友情 burst word, two long name labels, 電/流 badges, 先制 popup (queue 008) | fights | painter |
| 9 | `DAT1/PASS.BIN` | password screen (never examined) | password entry | unchecked |

## Not covered by this audit (follow up)
- **`MGSTAFF1.BIZ` (12 MB), `OMOIDE.TZZ` (22 MB), `NKBG.BIZ` (9.5 MB)** contain hundreds of TIMs (308 four-bit, 459 and 217 eight-bit) but the sweep saw none, so they need an offset-table walk. MGSTAFF1 is probably staff or character art for School Life; OMOIDE is the memories gallery.
- Dialogue, selectors and stat strings were not re-diffed here. The v136+ notes say the dialogue is essentially all English; run `tools/audit_remaining_text.py` (paths are v45-era) against v200 to confirm.
- Glyph-table text drawn from shared atlases (menu labels) is not visible to a TIM diff.
- Movies (`.STR`, `.XA`) are out of scope.

## Looked at and fine
EDSR/ED*/EDB* art, MENU previews, MGBG*/ED* character art, MGSTAT icons, KOUBAI portraits and the glyph atlas: no text to translate.

## Follow-up: the three big archives (read 2026-12-11)
Layout: each file starts with a 0x800-byte table of `u32 offset, u32 size` pairs (sector aligned); every member is an LZ stream holding indexed TIMs. All three are byte-identical to the original disc. Contact sheets: `JG2-Project/work/audit201/archives/`.

| File | Members | Images (unique) | What is in it |
|---|---|---|---|
| `DAT2/MGSTAFF1.BIZ` | 20 | 380 (323) | character-route ending art (416x192 strips), plus the **same staff-credit text sheets in every member**: one unique 1024x256 and one unique 768x256 at 0xa0000 / 0xc0800, and a 256x256 `PRESENTED BY CAPCOM`. |
| `DAT2/OMOIDE.TZZ` | 90 | 539 (304) | Memories gallery: 256x244 location backdrops (205 copies, 46 unique) with a **baked Japanese caption** on a black strip (教室, 屋上, グラウンド, 海の家, 縁日, プールサイド, 恋愛神社, 2F廊下, 喫茶店, パーティ会場, 渡り廊下, ステージ), character cut-outs, and 768x256 composite sheets. |
| `DAT2/NKBG.BIZ` | 18 | 241 (172) | character poses and 256x208 location backgrounds; the first sheet shows no captions. Not fully reviewed. |

Consequences for the plan:
- **Staff credits are one batch job**: translate the 1024x256 and 768x256 sheets once (they appear in EDSR too), then write the same bytes into all 20 MGSTAFF1 members and EDSR. The members are LZ streams, so each needs `surgical_patch` (v199 method) and the archive table stays the same if the slot size is kept.
- **OMOIDE captions are a second batch job**: about a dozen distinct caption texts, repainted on the strip at the bottom of each of the 46 unique backdrops, then fanned out to the 205 copies. The caption strip is a plain black band with italic white text, so the HUD painter's text style is not needed; the original font is simple.
- The 768x256 sheets in OMOIDE (19 unique) and NKBG (18) have not been viewed at full size; they could be art composites (as in `m1 0x42000`) or text. Check before building.

## Status after v201
Item 1 (staff roll) is done offline in v201 (roles only; names untouched). Next in the ranked list: OMOIDE captions, CEFT3 banners and Training text, school songs, certificate, save title, PASS.BIN.

v202 paints the OMOIDE gallery captions offline (all 205 backdrop copies). Remaining: CEFT3 banners and Training text, school songs, certificate, save title, PASS.BIN, and a look at the 768x256 sheets in OMOIDE and NKBG.

v203 translates the CEFT3 banners (copy of the CEFT1 region). Training atlas (CEFT3 0x10800) is still Japanese.

v204 paints the Training combo counter strip (TTL / COMBO / DAMAGE; seen in game). Training menu text and tips remain: string records not found. Surgical-stream builds are suspect (see HANDOFF v204).
