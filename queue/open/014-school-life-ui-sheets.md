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

v163-v165 cover the Records heading, Records autosave and save/load prompts, and Options headings. OPTIONS, GAME SYSTEM and KEY CONFIG were seen in DuckStation on v165. SOUND TEST passed offline readback and remains unverified in game.

v166 translates the blue Game System help panel. `DAT2/OPTINFO.TIZ` holds five 256×256 TIMs. `DAT1/NEWOPT.BIN` holds the help scripts and pointers, used to draw 20×24-pixel slices for the header and selected value. The builder repacks complete English lines and validates them using the installed scripts and palette. DuckStation displayed all 17 Player 1 variants, reset Backjump with Default and returned to Options with Exit.

v169 installs English for all 68 Videos entries, their shared button prompts and ownership label, and the live Store's 81 items, clerk dialogue and card receipts. The Store uses shorter labels where the price column limits the width. Longer names appear in the item descriptions. DuckStation tests covered Kyosuke replays, a one-card purchase and a ten-card pack, the receipts and ownership counter, and an attempt with insufficient points.

The builder uses the 20×20 Latin glyphs already in the Store and Videos font sheets. `DAT1/KOUBAI2.BIN` has Videos pointers at 0x11e8 and the replay ID/type table at 0x1424. `DAT1/KOUBAI.BIN` has pointers for item descriptions, names and clerk prompts at 0x2458, 0x2cbc and 0x371c. A glyph uses (page, column, row), a `63 63 63` space, `80` newline and `81` terminator. `translations/bonus_en.json` shares the replay names between both overlays.

The Store receipts count each caption's glyphs in a leading byte at 0x3bac and 0x3bbc of `DAT1/KOUBAI.BIN`. The game's number renderer supplies the card IDs. Use a Mode Select state for Store changes so the overlay loads from disc.

`DAT2/KOUBAI1.TIZ` TIM 0 holds the shared footer and selected Back art. `DAT2/KOUBAI.TIZ` TIM 0x1e000 holds the Store and Points graphics. The first Store texture attempt reproduced the English pixels offline but corrupted adjacent pixels in DuckStation. The final builder re-encodes whole compressed blocks on sector boundaries and fits the tail into the original final sector. Use the same approach when updating this texture again.

v170 translates the rainbow Bonus title in `KOUBAI0.TIZ`, the Cards grid and confirmations, four Poster labels, 13 CD track titles, and PocketStation menus and device messages. The category table begins at 0x1308 in `DAT1/KOUBAI2.BIN`. The Cards header and footer also use `KOUBAI1.TIZ`.

The PocketStation text renderer uses 13 sprite packets per adjacent text slot. Spaces advance the cursor without consuming a packet. The first pass stalled when the menu's message-card label used 14 drawn glyphs and shared one packet with the following line. The builder now checks the native slot budget. The final menu and missing-device route passed in DuckStation.

v171 translates the four PocketStation instruction pages and J-Bank's Wallet and Savings labels. The first sector of `DAT2/PDATIM.BIZ` holds five little-endian `(offset, size)` entries, in order J-Bank, Pocket J Mail, Shoma, Ran and Nagare. Preserve each stream's sector extent. The Artwork controls are at `(888, 160)` in TIM 0 of both `DAT2/MENU.BIZ` and `DAT2/MOJI2.TIZ`. DuckStation verified all four instructions, the Artwork controls and the return paths. J-Bank live balances need a connected PocketStation.

`DAT2/CARD.BIZ` holds 64 individual indexed images. Zero-based entries 0–59 are 304×384 collectible cards. Entries 60–63 are 384×480 Posters, with Poster 1 verified in game. The first sector holds `(offset, size)` pairs. Offsets are sector aligned and sizes count the compressed streams. Card faces load on demand from the grid.

v172 translates letter cards #30–49. The paper grain aligns across all twenty, so the builder samples the original cards at matching positions, restores each card's ruling and sets English text using the existing palette. It preserves Hinata's doodle, Roy's signature and Tiffany's XXX. Cards #34 and #35 needed duplicate palette indices consolidated within the paper area to fit their original compressed slots. No palette words, portrait pixels, directory entries or neighboring streams changed. DuckStation verified six translated cards and unmodified card 50.

v173 translates the nine PlayStation animation credits and number captions on #50–58. It reuses English copy in `translations/bonus_card_credits_en.json` and sets each character pair in the original layout with the source palette. The original logos are separate from the credits. DuckStation verified all nine cards and the grid's return path. The production name follows the studio's English spelling. [Ashi Productions company profile](https://ashipro.jp/company/)

v174 translates the early outfit designer notes and card numbers on #59–60. The builder restores only the lower captions, preserves the Akira panel rules and uses a narrower body face for Kyoko's column. Both notes, card #58 and Poster 1 passed in DuckStation.

v175 translates the illustration bylines on #10–16, the main Our Memories caption on #29 and the number labels on those cards and #25–26. All ten were verified in DuckStation. The artist spellings follow Japanese Media Arts Festival, VIZ, Kohime Ohse's portfolio and Junji Ohno's English publisher. [Kazuhiko Shimamoto](https://www.bunka.go.jp/j-mediaarts-festival/award/profile/shimamoto-kazuhiko/index.html) · [Nobuyuki Anzai](https://www.viz.com/flame-of-recca) · [Kohime Ohse](https://www.resume.id/works/b8a9fc17c6864745) · [Junji Ohno](https://www.penguinrandomhouse.com/books/769614/mobile-suit-gundam-the-origin-msd-cucuruz-doans-island-1-by-junji-ohno/hardcover/)

v176 translates the headings, staff comments and numbers on concept cards #01–09, including #07's trainee armband. The English copy is in `translations/bonus_card_concepts_en.json`. The builder reuses the native indexed palettes, rotates headings where needed and keeps each stream in its original compressed extent. All nine faces, adjacent #10 and the menu return passed in DuckStation. The original title logos are visible, and some caption backgrounds show traces of the source lettering.

v177 covers the final ten collectible faces (#17–24 and #27–28), so all 60 have localized text. The builder fits the Pocket Justice lettering into the film frames, including the perspective on #21. It translates the character notes and card numbers and corrects Tiffany's name. All ten edited faces opened in DuckStation. The embedded Japanese title logos and small lettering in the artwork are still visible. The four Poster streams need a text review.

v178 translates Skill 99 term menus, the Fundamentals and 1999 history reports, the standalone green result sheet and stamps, the second-term and year-end instruction tiles, and retry choices. The menu overlays store counted sprite descriptors. Result prompts use nine bytes per sprite and keep their modulation flags. DuckStation verified the reports opened from the two menus, a normal failure and retry, and a passing report calculated from a controlled QA score. The character-select branch labels, Fundamentals task titles and in-drill commands, and second-term HUD counters remain, along with Edit-mode UI and Game System spacing.

## Seen in game 2026-11-28 (v161, Mode Select -> OPTIONS)
The whole Options screen is Japanese: title (オプション), 11 row labels (CPU難度, 攻撃力, タイマースピード, マッチ数(CPU/VS), CPUラウンド間キャラ交代, コンティニュー時キャラ変更, 振動, サウンドモード, ゲームシステム変更, キー操作変更, デフォルト; EXIT is already English), star rows, and the values (する, 無し, ステレオ, 2マッチ). First job for this queue item: find which sheet holds each (MOJI2/MENU/OPTINFO?) and the submenus (ゲームシステム変更 opens the OPTINFO help text, whose sheets are sentence fragments around dynamic values). Reach it with `-statefile` on a retargeted slot 3: Down x8 from SOLO PLAY, C.

## Progress 2026-11-28: Options text built as v162 (seen in game: Options list and GAME SYSTEM submenu)
- The Options/Records/memory-card text is a counted u16 glyph-code string table, NOT baked art. It lives twice: `DAT1/NEWOPT.BIN` 0x36c..0xb90 and the copy in `SLPS_021.20` at file 0x801f0 (pointers relocated, base 0x8008f9f0). The game uses the EXE copy (patching only NEWOPT.BIN changed nothing). 134 strings, pointer table at +0xb90..0xddc (id -> address).
- Code layout (atlas = MENU.BIZ TIM 0 / MOJI2.TIZ): code = block*256 + row*16 + col, block = 256 px column, 12 columns of 20x20 cells per row, so cols 12-15 are unused. Block 0: digits 1-9,0, A-Z, a-z, symbols, hiragana; 1: dakuten kana, katakana, kanji; 2: kanji; 3: gold art. 4095 = blank cell. Period code 0x67 is a STAR (do not use); no period/hyphen glyph.
- Area is fixed (2084 bytes) and the JP strings already fill it, so English is abbreviated (CPU LV, RND, H PCH, STEP, TECH...). Strings kept Japanese on purpose: art rows 598 5f0 778 78c 7a4 8b8 (gold block-3 titles), 874 (一人称バトル, meaning unclear), save-file titles b64/b74, fighter and school name list 7cc-868/b10-b50 (no room; where they show is unknown).
- Label "RND (CPU)": the first part (string 468, shared with the value "2RND") is clipped to 3 cells and the second part starts at cell 3, so MATCH could not fit.
- STILL JAPANESE on these screens: gold titles オプション / ゲームシステム変更 / 記録 (block-3 art, needs a painter on the atlas), the blue help panel under the SYSTEM submenu (OPTINFO.TIZ band text, sentence fragments around dynamic values), key-config and sound-test screens not yet looked at, TECH label (added after the last test), Records screen with v162 not yet seen.
- Tool: `python tools/options_v162.py <NEWOPT.bin>` reports string-area use; savestate slot 8 now holds the Options screen made on v161 (copy `work/states/options_v161.sav`; the old fight state in slot 8 is in `work/states/SLPM-86750_8.sav`).

On v179, repainting the three Bonus hub labels and the inactive View Bonuses rows removed the horizontal color bands. Verified all repainted labels in DuckStation, along with Store access and return, and opening Artwork. Game System spacing remains open.

v180 gives the five Game System setting names and player headings more room and shortens the Guts starting values and Reset labels. The three starting values, Player 1 Reset and return to Options passed in DuckStation. Remaining Options checks include Sound Test and Player 2 input.

v181 translates all 30 Fundamentals subject and result titles. The subject picker composes one or two strips from a 20-pixel-high atlas row. For Movement Basics, TESTMJ member 0 uses tiles 0–3 for the HUD title, 5–48 for the introduction (10/9/10/8/7 tiles), 49–50 for Forward and 52–53 for Back. The other 29 lesson members still need their own row and command mappings.

v182 completes the four remaining Exam 1 lessons. In both SIKENGO overlays, the TESTMJ introduction pointer table starts at 0x530 and the per-drill command-group pointers start at 0xECC. For these four lessons the intro pairs are (first tile, count) with FE as a row break and FF as the terminator. Each command has a voice selector, part count and tile/count pairs. v182 relocates overlapping command fragments into clear tiles, preserving the voice selector, span widths, sequence and archive extents. The same table locations cover the later drills. Later command groups contain special markers and an empty command that need decoding before reuse.

v183 completes Quick Steps, 3D Movement, Applied Gravity, Throw Mechanics and Special Actions Review. The shared lesson builder renders each intro line as one strip and splits it at the native tile boundaries. The final line in 3D Movement uses two runs, starting at tile 40 for four tiles and 47 for ten. The two sidestep labels describe movement relative to the camera. Exams 3–6 still had 20 in-drill lessons to translate after v183.

v184 completes Recovery Basics, Four-Way Rise, Teamwork, Combo Theory and Offense and Defense. The last drill needs 63 command tiles. The shared builder reuses original command tiles after the intro where necessary, leaving unrelated art such as tile 72 intact.

v185 completes Air Bursts, Advanced Four-Way Rise, Guts Counters, Full Burn and Progress Check. The review drill could not fit all its command spans in original order. Trying the longest spans first found a layout that preserves every native span length and voice selector.

v186 completes Advanced Sidesteps, Throw Escapes, Attack Clashes, Guts Counter Mastery and One Hit to Victory. The command span count counts only the tile/count pairs. FF between pairs is a line break and stays in place. The 30-byte sequence selects the reachable commands. Guts Counter Mastery calls only command index 2. Its three unused entries and their tiles were preserved. The final five Exam 6 lessons remain. The parser reads their tables, including the zero-span cue in Hayato's Review. Drills 27, 28 and 29 need shared prompt tiles because their active spans total 83, 65 and 104 tiles compared with 69, 63 and 75 available slots.

Exam 6 tooling is ready for review. On the v186 BIN, `python tools/build_exam_six_v187.py "<v186 BIN>" --layout` reports the five drill titles, introduction widths and command widths. A null command entry means the slot is unreachable or has no text spans. Use the same English JSON format as Exam 5, with null entries in those slots.

To validate copy without writing a disc, run `python tools/build_exam_six_v187.py "<v186 BIN>" --copy exam_six_en.json --check --accelerator "<practice_lz.dll>"`. Use `--template` to generate the JSON structure. Replace each null inside an intro or command line list with text and retain standalone null command slots. Drills 27–29 share matching tiles and can trim fully blank trailing tiles when the native widths exceed capacity. Longer synthetic prompts passed compression and pixel readback in all five drills. Exam 6 subject 2 displayed its introduction and several live synthetic cues in DuckStation. The English lesson copy remains pending.

Hayato’s Review builds its counter outside the lesson command table. TESTMJ member 29 uses tiles 63–65 for the prefix, 66–75 for live digits, and 76 for the suffix. Supply the prefix and suffix under `counter` in the Exam 6 JSON. Each must be a string. Use an empty string when one side needs no wording. The game supplies the number.


v187 (2026-12-03) translates the five Exam 6 review drills, including the Hayato counter. Offline only; still to see in DuckStation. See PLAYTEST_LIST.

v188 (2026-12-04) translates the Skill 99 branch popup (`'99 Exam`, `Review the Basics`); seen in game. v190 adds the other Player Select atlas prompts; only `Ready OK ?` has been seen. v187 Exam 6 was later seen in DuckStation (all five subjects) and still needs merging into the v191 line.
