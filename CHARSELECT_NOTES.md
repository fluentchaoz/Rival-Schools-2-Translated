# Solo Play character select: investigation notes (started 2026-11-24, v144)

Status: **implemented (v145, restyled in v146) and verified in game fullscreen: PLAYER SELECT banner, LEAD, PARTNER, name captions. The top-right prompts turned out to live in OVER.TIZ (v147).**

## What is on screen (all Japanese in v144)
Screenshot: was `work/shots/solo_charselect.jpg` (deleted in the 2026-12-03 cleanup; the screen is translated).
- Red banner キャラクターセレクト (10 glyphs, one repeated: ク x2).
- Column headers 主役 (Lead) and 相棒 (Partner).
- Blinking top-right prompt: スタートボタンを押して！ alternating with ちょっと待って！.
- Name captions under the two chosen portraits (バツ, ひなた).
- Background watermark LEGION OF HEROES is already English.

## Where it comes from
- Code overlays `DAT1/PLSEL1..5.BIN` (24-51 KB each, raw MIPS, first word is an 0x800aXXXX pointer, not LZ-packed).
  The Legion of Heroes background means PLSEL1/SELP1 for the Justice school; 2-5 are the other schools.
- Textures `DAT2/SELP1..5.BIZ` (TIM members at 0x6800 school crest, 0x8800 portraits, 0x17800 text atlas 1024x256, 0x38000 font atlas 768x256).
  Previous sheets: `work/survey2/SELPn_BIZ_*.png`, `work/s_selp.png`. The enlarged captures were deleted in the 2026-12-03 cleanup; regenerate from SELP1.BIZ if needed.
- There is no Shift-JIS text and no "SELP" filename string anywhere on the disc (checked all records, raw and decoded). Strings are glyph indices into the atlases; files are loaded by catalog index.
- 0x17800 atlas holds: stylized red banner cells (勝 ナ メ ン 戦 対 団 体 / 利 リ ー グ V S 1 2 / P キ ャ ラ ク タ セ レ ト), a 16x16 kanji/kana block that includes 主役相棒負番, the character-name labels (バツ ひなた 恭介 将馬 夏 ロベルト ロイ ティファニー ボーマン エッジ アキラ 岩 英雄 響子 雷蔵 雪 さくら 醍醐 隼人 あきら), and the prompts スタートボタンを押して下さい / この組み合わせでしますか？ / もう一回しますか？.
  Already-English cells exist in the same atlas (large and small A-Z, a-z, digits, OK!, CPU MAN, 1st-6th).
- 0x38000 atlas is a 36 x 12 grid of 20x20 cells: Latin + kana + the kanji used by the menus.

## PLSEL1.BIN layout seen so far (file offsets)
- 0x20-0x9f: table of (x,y) u16 pairs (screen positions of the 3x9 grid of portrait slots, 0x1e..0x1ae, y = 0x03/0x45/0x87 = 3, 69, 135).
- 0xa0-0x2ff: 16-byte glyph/sprite records. Pattern `0003 KK00 AA00 BB00 ...` where KK steps by 0x10 and (AA,BB) = (48*(n//4), 64*(n%4)): looks like a table of texture cell origins, to be decoded.
- 0x300-0x6ef: small byte tables (cell index pairs like `0a06 0b06 0c06 ...`, probably per-glyph column/row indices into the 0x38000 font, i.e. string data) followed by pointer tables to 0x800a25xx/0x800a28xx.
- Code starts around 0x960.
These are leads, not a decoded format. Stride-12 and stride-8 descriptor scans (the v37 MGAME format) found nothing here, so the format differs.

## Plan
1. Decode the glyph record table and string tables (use `work/mips.py` to read the draw routine near 0x960, as for END01).
2. Locate the strings for the banner, 主役/相棒, the two prompts and the name captions.
3. Either (a) re-letter the atlas cells in place so the same descriptors show English (names and headers fit; the banner has only 10 cells for CHARACTER SELECT, so use two letters per cell or rebind descriptors as v37 #024 did), or (b) rebind descriptors to existing English cells.
4. Apply to all five SELP/PLSEL pairs, keep every other byte exact, run the sector/ownership audit used by `build_images_v14x.py`.
5. Verify through the route in `PLAYTEST_HOWTO.md` (Solo Play, character select screen).

## Related untranslated screens on the same route
Episode card 第一話, banner かかって来なさい！, fight HUD (第一戦, 準備OK!!, vertical name labels). See `PLAYTEST_LIST.md`, section "v144 in-game survey".

## League/Tournament leftovers: what the 2026-12-04 decode attempt found (v192 base)
- The 0x38000 font atlas (768x256 TIM, Latin + kana + menu kanji, 3 blocks of 12 columns x 12 rows) exists ONLY in `DAT2/SELP1.BIZ` (decoded length 0x50200). SELP2..5 decode to exactly 0x38000 bytes and have no such TIM, so PLSEL3/PLSEL4 (League/Tournament) cannot be indexing it directly out of their own SELP record.
- Searching PLSEL1..5 for the (col,row) byte pairs of 何組参加 (20,9)(21,9)(22,9)(23,9), 勝 (12,10) and 敗 (21,11) in that atlas finds nothing for 何組/敗, so the strings are NOT plain (col,row) pairs into the 0x38000 atlas.
- PLSEL3/4 0x300-0x44f is a full grid table of (col,row) pairs (cols 0..0x14, rows 6..0x0e), i.e. a glyph-id to cell table; 0x450+ holds glyph-id lists (e.g. `07 0a 00 00 02 03 01 04 05 06 07 08 09 0a 0b 0c 0d 0e 0f 10 14 13 1a 19 11 12`) and sprite position records. The banner strings patched in v191 are count-less (col,row) lists on the 0x17800 banner page, a different mechanism.
- Next step needs the draw routine (disassemble the PLSEL3 code with `work/mips.py`, find the reader of 0x450 lists) or an in-game VRAM capture of the League screen to see which atlas page the 何組参加しますか / 勝 / 敗 / SELECTボタン cells come from. Alternative: repaint the cells they use on whichever page that is, as v191 did.

### Correction (v193 decode, 2026-12-04)
The earlier note above is superseded: PLSEL overlays load at 0x800a2000; each string is a (col,row) list whose cell unit and page are set by its draw function (`a2` = VRAM texpage x: 768 = atlas page 0, 832 = banner page, 896 = names page). `SELECTボタン = BACK` is 16 entries of 8x16 cells (PLSEL3 0x4a4, PLSEL4 0x474), `何組参加しますか` is PLSEL3 0x491 (20x20 cells on page 0), and the League table 勝/敗 are 16x16 cells at (672,96)/(688,96) on page 1+ of TIM 0x17800 shown with CLUT 3. No 0x38000 font involvement.
