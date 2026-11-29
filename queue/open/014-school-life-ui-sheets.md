# 014 School Life and menu UI sheets (SIKEN, KOUBAI, OPTINFO, MENU/MOJI2, EDITMOJI, SELP)

**Needs:** none for the build; emulator for a last look
**Claimed by:** -
**Priority:** medium
**Verify:** offline, then a savestate
**Source:** `DAT2/SIKEN1/2/10/20.BIZ`, `KOUBAI.TIZ`/`KOUBAI0.TIZ`/`KOUBAI1.TIZ`, `OPTINFO.TIZ`, `MENU.BIZ` TIM 0x0, `MOJI2.TIZ`, `EDITMOJI.TIZ`, `SELP1-5.BIZ`. See `docs/INVENTORY.md` rows 6-9.

## Problem
Exam question and results sheets, shop labels, option descriptions and list labels, Edit mode captions, yes/no.

## Notes
Batch by file; most are text sheets that fit the band-text technique or small sprite labels for the painter. The shared 1024x256 font sheets are only the dialogue font: do not translate them.

## Result

## Seen in game 2026-11-28 (v161, Mode Select -> OPTIONS)
The whole Options screen is Japanese: title (オプション), 11 row labels (CPU難度, 攻撃力, タイマースピード, マッチ数(CPU/VS), CPUラウンド間キャラ交代, コンティニュー時キャラ変更, 振動, サウンドモード, ゲームシステム変更, キー操作変更, デフォルト; EXIT is already English), star rows, and the values (する, 無し, ステレオ, 2マッチ). First job for this queue item: find which sheet holds each (MOJI2/MENU/OPTINFO?) and the submenus (ゲームシステム変更 opens the OPTINFO help text, whose sheets are sentence fragments around dynamic values). Reach it with `-statefile` on a retargeted slot 3: Down x8 from SOLO PLAY, C.

## Progress 2026-11-28: Options text built as v162 (seen in game: Options list and GAME SYSTEM submenu)
- The Options/Records/memory-card text is a counted u16 glyph-code string table, NOT baked art. It lives twice: `DAT1/NEWOPT.BIN` 0x36c..0xb90 and the copy in `SLPS_021.20` at file 0x801f0 (pointers relocated, base 0x8008f9f0). The game uses the EXE copy (patching only NEWOPT.BIN changed nothing). 134 strings, pointer table at +0xb90..0xddc (id -> address).
- Code layout (atlas = MENU.BIZ TIM 0 / MOJI2.TIZ): code = block*256 + row*16 + col, block = 256 px column, 12 columns of 20x20 cells per row, so cols 12-15 are unused. Block 0: digits 1-9,0, A-Z, a-z, symbols, hiragana; 1: dakuten kana, katakana, kanji; 2: kanji; 3: gold art. 4095 = blank cell. Period code 0x67 is a STAR (do not use); no period/hyphen glyph.
- Area is fixed (2084 bytes) and the JP strings already fill it, so English is abbreviated (CPU LV, RND, H PCH, STEP, TECH...). Strings kept Japanese on purpose: art rows 598 5f0 778 78c 7a4 8b8 (gold block-3 titles), 874 (一人称バトル, meaning unclear), save-file titles b64/b74, fighter and school name list 7cc-868/b10-b50 (no room; where they show is unknown).
- Label "RND (CPU)": the first part (string 468, shared with the value "2RND") is clipped to 3 cells and the second part starts at cell 3, so MATCH could not fit.
- STILL JAPANESE on these screens: gold titles オプション / ゲームシステム変更 / 記録 (block-3 art, needs a painter on the atlas), the blue help panel under the SYSTEM submenu (OPTINFO.TIZ band text, sentence fragments around dynamic values), key-config and sound-test screens not yet looked at, TECH label (added after the last test), Records screen with v162 not yet seen.
- Tool: `python tools/options_v162.py <NEWOPT.bin>` reports string-area use; savestate slot 8 now holds the Options screen made on v161 (copy `work/states/options_v161.sav`; the old fight state in slot 8 is in `work/states/SLPM-86750_8.sav`).
