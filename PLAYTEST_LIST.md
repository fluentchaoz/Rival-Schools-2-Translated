# Playtest list (v130, DuckStation)

Keys (added to DuckStation): Enter = Start, C = Circle (confirm), X = Cross (cancel), arrows = D-pad.
Tip: click the game window before each key press; hold keys ~0.2 s.

## Checked and fine
- Boot, intro movie, title, Mode Select, PLAY/LOAD: OK
- Class president tutorial text, 4-line boxes: fit, no overflow
- Two-column help menu (GOAL/CONTROLS/SETUP/FLOW/GROWTH/ABOUT/SKIP): aligned
- Controls help page, colored button names (O/SQ/TRI/L1, X/L2): OK
- Enrollment form, school picker, favorite words: original baked English, OK
- Entrance exam quiz: questions and 4 answer options render correctly
- Exam result scene and "INT DECREASED!!" stat screen: OK

- April 8 entrance ceremony title card, command menu CONTINUE/STATUS/DIARY with description line ("START THE EVENT"): OK

## FIXED in v131 (verified in game)
- Gorin High April 8 entrance ceremony scene now fully English ("TODAY IS GORIN HIGH'S CEREMONY...", "PHEW... EARLY RISING FEELS GOOD. SOMEONE'S HERE FIRST... IT'S SHOMA.", "SHOMA, YOU'RE OVERDOING IT. WARM UP FIRST.", "OH, EVERYONE. YOU'RE FIRED UP."), player name token works ("HEY, SEIGI!"), speaker faces/boxes fine.
- Fix = patched school scripts now also written into DAT2/MGG04/06/08/09/11.BZZ bundles (25 members). Build report: 38,597/38,597 entries applied, 0 skipped, 1917 changed sectors.

## FIXED in v132
- Item 4 (name-token clipping): the wrapper only reserved space for name tokens 2000/2001, but codes 2003-2009 (about 1,500 uses) also insert the player's name. Wrapper and validator now count all of them at 7 cells; 103 lines that no longer fit were shortened by hand (tr_dlg_110/111.txt). Example: id 3553 is now "HEY, {0}! I'M A / HIGH SCHOOL BASEBALL / PLAYER NOW! NO TIME / TO LAZE AROUND!". Build: 38,597/38,597 applied, 0 skipped, all 25 bundle slots identical to their scripts.
- Checked and dropped: "A BIG GUY'S HEAT TAKES TIME" is NOT a mistranslation (the source is a joke on the proverb using 熱 "heat").
- Static audit: of 862 other disc files scanned, only the five MGG04/06/08/09/11 bundles hold story script copies.

## REMAINING GAME MESSAGES (v136/v137)
Re-audit of v135 (tools: repo/tools/extract_remaining.py) found the dialogue system already ~100% English; what was left was 63 distinct messages: 49 practice descriptions (what each training does, "{0}NAME{1}" + stat names), 2 mini-game practice notices (Doki-Waku Dance, Roberto's PK), YES/NO prompt, gender prompt, and event/club/school/day/month menus. All translated as ids 20000+ (tr_dlg_112/113.txt). Digits are now allowed in the bitmap text (original atlas cells 1..10).
Build: 39,653/39,653 entries applied, 0 skipped. v137 = v136 dialogue + v135 image labels. Boots, School Life opens normally.
NOT yet seen in game: the practice descriptions (need to reach the practice menu in School Life).
Left Japanese on purpose: debug-style "who will it be" character grid (7 distinct texts, 88 slots) and five debug menus (event/club/school/day/month) in MGK04 and MGT00 only (those two records have no spare text space).
Other text systems still Japanese: Solo Play story/episode screens (e.g. 20世紀末..., 第一話), character select (キャラクターセレクト, 主役, 相棒), "かかって来なさい!" banner, ending epilogues (EDB/ED), option help (OPTINFO), move lists (EDITCM), cards, credits.

## BAKED IMAGES (v133-v135, historical)
New tool: repo/tools/img_label.py (learns a label's fill gradient/outline/shadow from the Japanese glyphs and redraws English with the same palette indices) + repo/tools/build_images_v135.py (only named rectangles may change; sector/ownership audit).
Done and verified in game (v135): Bonus menu labels GO TO STORE / BONUSES BOUGHT / BACK TO MODE MENU, store title STORE (KOUBAI0.TIZ); bonus list VIEW BONUSES, CARDS, POSTERS, CD, VIDEOS, ARTWORK, POCKETSTATION, BACK (KOUBAI1.TIZ).
Lesson: the game crops each label sprite to the width of the original Japanese text (row 1 was only 146 px), so English must fit that width (fit_w).
Still Japanese:
- Bonus screen rainbow title おまけ (KOUBAI0 #1 art).
- Bonus list panel (所持 / カードをみる / カードをあげる) and footer hint (<方向キー:選択 ○ボタン:決定 ×ボタン:戻る>): not baked pictures; drawn from a glyph-atlas text table (different technique, needs the string table located).
- Second 戻る and カードを見る in the KOUBAI1 sheet (card viewer screen).
- HERE.TIZ vertical flame "ちょっと待った!" (artistic lettering).
- OPTINFO.TIZ option-help paragraphs (5 images).
- Ending epilogues EDB01-EDB25 (33 text images, 4-bit 512x256 / 256x256, white on black, ~10 lines each) and ED01-ED24 narration pages: need the on-screen display geometry before re-lettering (display region unknown; reaching an ending in game or finding the draw code is the blocker).
- EDITCM01-24 move lists, CARD (39 images), TOROFY, KOUKA, credits/OP01.
- Main menu strip: "SOLO PLAY" and "SKILL 99" are cut off at the right edge of the Mode Select list (older art).

## New small items from the v131 replay
4. (FIXED in v132, see above) Possible right-edge clipping near the player name.
5. Commas look like small dots in the bitmap font ("OH, EVERYONE, YOU'RE") - cosmetic, glyph is what it is.
6. Only checked Gorin (MGG04O) and Taiyo (MGG04T) April 8; Justice/Pacific/Gedo April 8 and the other bundle months (June, Aug, Sep, Nov) not yet viewed.

## Issues to fix (history)
0. (FIXED in v131, see above) **MAJOR: April 8 entrance-ceremony story scene is entirely in JAPANESE** (several consecutive dialogue boxes, quoted lines omitted here) Tutorial/quiz/teacher text is English, so the scene's text is not covered by the dialogue spec (different text bank/record or not extracted). Need to find where it lives.
1. Enrollment confirm dialog shows leftover Japanese "か?" after "IS EVERYTHING CORRECT?" - baked image, needs picture edit.
2. Tutorial line "USE TRI-SKIP TO CHOICE" is awkward - reword (source near ids 4703/4704 area).
3. Quiz intro "ANSWER QUICKLY: THE BIGGER THE TIME BONUS. ANSWER QUICKLY!" repeats itself - find source line, reword.

- Confirmed over ~12 consecutive boxes (Gorin entrance ceremony: Batsu/Shoma/Natsu/Roberto-style cast) that the whole scene is Japanese, so this is systematic for story scenes, not a single bad line.

### Notes on issue 0 (investigation)
- v130 build report says DAT2/MGG04O.BIZ got 1148/1148 entries, and the disc readback matches, incl. id 10270 (EARLY RISING...). Yet the game shows the Japanese line for 10270 on screen.
- The disc also has DAT2/MGG04.BZZ (1.1 MB bundle, byte-identical to v46, never patched) and DAT2/MGG04T.BIZ (no spec entry, unpatched). The scene may be read from the .BZZ bundle instead of (or before) the .BIZ.
- Spec covers only 76 records; corpus has 215 record-sets (many shared/comma lists, 92 lines only in MGG04T).
- Next step: confirm which file the game loads for this scene (DuckStation CD read log) and extend patching to it.

### ROOT CAUSE of issue 0 (found)
- The game loads the April/June/Aug/Sep/Nov story scenes from the bundles DAT2/MGG04.BZZ, MGG06, MGG08, MGG09, MGG11 (each holds 5 members = the 5 school scripts, byte-identical to the loose MGG04x.BIZ files on the original disc). CD read log at the April 8 scene shows MGG04.BZZ being read and no MGG04x.BIZ.
- My v47..v130 dialogue patch and the v46 shared strings only changed the loose .BIZ files, so the bundles still have Japanese for the Gorin/Justice/Pacific/Gedo schools. Taiyo (MGG04T) was already patched in the bundle by older hand-translation work, which is why the Taiyo April 8 scene is English.
- Verified: bundle member + shared_v46 spec == v46 loose .BIZ, byte for byte (all 5 for MGG04). So the fix is to write the patched script into the matching bundle slot (same compressed size).
- Other direct .BIZ reads seen working: MGK04.BIZ (class president tutorial).

## Not tested yet
- Club menu, stat-training menus, first school days, battles, later story

## v144 in-game survey of Solo Play (2026-11-24)
Verified: v144 Solo Play route works. (The old screenshots from this survey were deleted in the 2026-12-03 cleanup; those screens are translated since.)
Still Japanese, found on the Solo Play route:
- Character select (キャラクターセレクト): red title banner; 主役 (Lead) and 相棒 (Partner) headers; top-right blinking prompt スタートボタンを押して！ / ちょっと待って！; name captions under the two portraits (バツ, ひなた) — likely a glyph or baked name atlas.
- Episode card 第一話 (white serif on black) before the first fight, plus the top-right banner かかって来なさい！ which stays on screen through the fight.
- Fight HUD: 第一戦 (Match 1) announcer text, 準備OK!! (both corners, Ready OK), red vertical name labels バツ / さくら beside the health bars.
- School Life 2 confirmation verified in DuckStation on the v186-based return-menu build (2026-12-03). Press Cross on PLAY/LOAD to see “Return to menu?” with Yes and No. Both highlights fit. No restored PLAY/LOAD and Yes returned to Mode Select. The playtest started from a Mode Select state updated to use the patched disc path and the matching executable catalog signature. The fresh boot reached the opening movie.
Not seen: story/episode text between fights, results, ending. Loading screen shows English NOW LOADING.
Driving note: window flips between maximized and small after refocus; screenshot to find the left black margin before clicking, use hold_key 0.2 s, and title needs double Start.

## v145 (2026-11-24): character select
Verified in game: PLAYER SELECT banner, LEAD, PARTNER, BATSU caption. Not yet seen: the other 23 name captions, "2" variants, PLSEL3/4 league/tournament select screens (their titles still use the original Japanese cells, intentionally), the other four schools' atlases. Still Japanese on this screen: top-right スタートボタンを押して！ / ちょっと待って！ and かかって来なさい！. PARTNER header is small (7 letters in 40 px); revisit if it is hard to read at fullscreen.

## v146 (2026-11-24): character select restyle
v145 lettering looked garbled at 1080p fullscreen (striped banner, uneven PL AYER spacing, mushy LEAD/PARTNER). v146 fixes the styling; verified in game fullscreen: PLAYER SELECT, LEAD, PARTNER, BATSU now clean. Captions still to eyeball: DAIGO, HAYATO, "2" variants.

## v147 (2026-11-24): shared overlay prompts
Verified in game fullscreen: PRESS START! and COME ON! alternate top-right at character select; COME ON! also over the Solo Play opening narration. Not yet seen: HOLD ON! (after the lead is picked, timing), ADD n COINS!, STREAK! RIVAL, and the fight screen.

## v148 (2026-11-24): Mode Select clipping fixed
Verified in game: SOLO PLAY / TRAINING / SKILL 99 list labels and card tabs display in full. TOURNAMENT is in a tiny font (legible, a bit crushed). Not rechecked: VERSUS/LEAGUE/CO-OP/EDIT/BONUS/RECORDS/OPTIONS tabs (unchanged, were fine in v147).

## v149 (2026-11-24): Mode Select list centred
Verified in game: all 12 list labels centred in the green panel (VERSUS .. OPTIONS), highlight bars and card tabs unchanged.

## v150 (2026-11-26): fight HUD announcer art (CEFT1)
Verified in game fullscreen: READY!! in both lower corners of the fight HUD; "ROUND 2" banner (yellow); HOLD ON! seen top-right between narration and fight (v147 item, now confirmed). Not yet seen: ROUND 1, 3, 4, 5; FIN AL (final fight); FIN ISH (KO banner). Check that nothing is clipped or has a seam. Still Japanese in the fight: 開始!, 制圧!, 時間切れ, 主役交代?/相棒交代?, 完全夢想アタック / 根性カウンター popups, vertical red name labels.

## v151-v154 (2026-11-26): rest of the fight HUD
Verified in game fullscreen: ROUND 1 and ROUND 2, FIGHT! (one word since v152), TIME UP, FIN ISH, PERFECT! (reads correctly since v153/v154), DREAM ATTACK, READY!!. Not yet seen: FIN AL (final fight), ROUND 3/4/5 and numerals 3-5, DRAW, GUTS COUNTER, SUPER! (shown when 制圧! would be). Check for clipping and seams. See `queue/002`.

## v155 (2026-11-27): prompt text
Seen in game: FIN AL (deciding round at 1-1), and on v155 "SWAP LEAD ?" under the portrait box after a round (legible). Not yet seen: "SWAP ALLY ?", ROUND 3-5 numerals, DRAW, GUTS COUNTER, SUPER!. Still Japanese on screen: the win banner 辛勝!, the vertical red name labels, the 第一話 card, the "N勝" win counter (queue 003/006/008).

## v156 (2026-11-27): epilogue narration (EDB), unverified
Built, not seen in game: 22 EDB pages in English (queue 011). To check: reach an epilogue; text should be readable, not clipped, no black screen. Ending dialogue pages ED01-24 are still Japanese.

## v157 (2026-11-28): CLOSE WIN! banner, HEAL sprite (unverified)
Built, not seen in game: win banner after a won round should read CLOSE WIN! (when the win is narrow); HEAL under GUTS UP / LIFE UP for characters 140/240/410. Savestates: a state made mid-fight keeps old HUD art in memory; use slot 5/12 (the loading card) to see new art from the disc.

## v158 (2026-11-28): ending dialogue pages (ED01-24), unverified
Built, not seen: all 23 ED pages in English (plus the v156 epilogues and v157 HUD fixes). Check: readable, complete, not clipped; no black screen; reading order correct (speaker flow). Fine-tune font size and breaks afterwards.

## v159 (2026-11-28): move-list sheets (EDITCM), unverified
Built, not seen: the 24 move-list screens (probably EDIT mode): headers, move names, AIR/HOLD/MASH labels, L/H on the tag-attack row, and the thin-line tag-attack name list. Check legibility and that no icon is damaged.

## v160-v161 (2026-11-28)
Seen in game (walk from Mode Select, v161): fighter name labels BAT/SU and DAI/GO (rotated, readable), "2 HITS" combo counter, DREAM ATTACK banner. Not yet seen: CLOSE WIN!, HEAL, the other 15 labels, 先制 popup (still Japanese).

## v163-v164 (2026-11-29)

- DuckStation cold boot into Mode Select and Records on v164. The v163 RECORDS heading is intact, including the O beside the tile boundary.
- Both AUTOSAVE values fit on the main screen. OFF stays intact while the Load confirmation is displayed. Loading the copied test card shows LOADED and restores AUTOSAVE ON after dismissing the result.
- Save, Overwrite, Yes/No and KEEP CARD IN are legible. Confirming Overwrite on the copied test card shows SAVED and DuckStation reports the card write.

## v165 (2026-11-29): Options headings

- Cold boot, title, Mode Select and return from Options passed in DuckStation. OPTIONS, GAME SYSTEM and KEY CONFIG display in English with every letter visible. Both submenus return to Options through Exit.
- Solo Play opened Player Select with Batsu and Hinata and reached the playable first fight against Shoma. The BAT/SU and SHO/MA fight labels rendered in English.
- SOUND TEST passed the atlas and string readback checks. The runtime Options list exposes a SOUND mode setting, and confirming it leaves the menu on that row. The Sound Test screen remains unverified in game.
- On v165 the blue Game System help panel was still Japanese. BACKDASH and BACKJUMP sit very close to their values, and the two DEFAULT labels crowd each other.

## v165 ending and epilogue QA (2026-11-30)

- The Batsu and Hinata Solo Play run reached Chapter Seven and played Batsu's epilogue (`EDB02.BIZ`). The isolated QA profile shortened fights. The epilogue rendered English with missing characters and wide gaps within some lines.
- On the same v165 disc, the native Bonus → Bonuses Bought → Videos menu replayed Batsu ED1 (`ED02.BIZ`) and ED2 (`EDB02.BIZ`) with the battle assist disabled. ED1 mixed fragments from separate dialogue lines and cut letters. ED2 reproduced the epilogue issue. Two replay unlock bits were set in a copy of the emulator state. DuckStation replugged the isolated test card when the state was loaded. Other ending pages and the full good-ending battle route remain unverified.
- The live Bonus Store showed a Japanese heading, point label, item list and greeting. The Videos list still used Japanese character names and footer prompts. In Solo Play the red Roberto HUD name and Chapter Three and Seven cards also appeared in Japanese. The Batsu win banner repeatedly rendered as `WIN SU !` with remnants of the old art beneath.

## v166 (2026-11-30) Game System help

- In DuckStation 0.1-12777, entered Options → System from a Mode Select state retargeted to the exact v166 CUE. The log identified the v166 disc and reported the isolated memory card replugging. The battle assist was disabled.
- Cycled all 17 Player 1 settings across TECH, GUTS, GUARD, BACKDASH and BACKJUMP. The panel matched each selected value and every English line fit. Default restored the changed Backjump value. Exit returned to Options.
- The Game System labels BACKDASH/BACKJUMP and DEFAULT still crowd adjacent values or labels. Guts START values also meet the Player 2 column when selected. Player 2 input and the combat effects of these settings remain unverified.

## v167 and v168 endings (2026-11-30)

- v167 from the Videos checkpoint on the exact pilot CUE. Batsu ED1 showed intact speaker labels, a complete two-line Shizuku panel and the later Batsu pledge on its own illustration. Batsu ED2 showed complete narration and returned to Videos.
- v168 from the isolated 39-replay Videos fixture on the exact v168 CUE. Hinata ED1 showed readable speaker changes, the classroom illustration transition and a complete Class President line. Hinata ED2 showed the opening narration intact. Both returned naturally to Videos. The isolated state reported a memory card mismatch. The test used the copied QA card.
- All 45 assets and 430 panels passed offline replay. The rebuild preserved Batsu's pilot data. Other in-game scenes and story-triggered routes still need coverage. The Videos names and button prompts still display Japanese.

## v169 Bonus Videos and Store (2026-11-30)

- The builder checked all 68 Videos labels and 81 Store listings, their descriptions, and 20 clerk messages. Both texture assets passed readback and the image inventory still found 697 TIMs. Two independent builds produced the same BIN.
- In DuckStation, Videos displayed the English SELECT, CONFIRM and BACK prompts, the 39/68 ownership count, and the locked Credits entry. The three 11-character Kyosuke labels fit. Kyosuke ED1 and ED2 opened the corresponding scenes in QA3 and QA4 and returned to their rows. The final BIN retains the QA4 Videos code and textures byte for byte.
- From Mode Select on the final CUE, the Store showed English headings, item labels, descriptions and purchase prompts. Starting with 2,200 test points, one card cost 200 and displayed `CARD 01 ADDED` with the live card number. The ten-card pack cost 1,800 and displayed ten live numbers across two rows. Cards showed 11/60 owned afterward.
- A second pack attempt showed NOT ENOUGH POINTS and kept the balance at 200. Exit returned to the Bonus hub. The other clerk's greeting and discount prices appeared in a separate test. Costume unlocks and sold-out/restock messages passed offline checks and remain unverified in game.
- The Bonus hub heading and the Cards View and Give actions still display Japanese. See queue 014 for the remaining Bonus categories.

## v170 Bonus collection (2026-11-30)

- The final v170 CUE loaded from Mode Select in DuckStation. The rainbow BONUS heading and the existing menu art rendered correctly. The Store also opened on the v170 QA2 disc. Its code and texture match v169.
- Cards displayed VIEW CARDS, GIVE CARDS, the 1/4 page counter and VIEW CARD footer. Card 01 opened. Both EXIT? and GIVE CARD? displayed the full YES highlight. Exiting and canceling a transfer returned to the collection with 1/60 owned. The printed text on the card face remains Japanese.
- Posters displayed all four English names. The CD rack displayed the English track names and the longest names fit after their start position moved six pixels left. Selecting TAIYO ROOF left the expected row highlighted. Audio output was not checked.
- On the final disc, PocketStation opened and showed its five English actions. Download displayed SLOT 1 ONLY and INSERT POCKETSTATION. Confirming YES reported NO POCKETSTATION and PRESS A BUTTON. Dismissing it returned to the menu. Successful downloads, J Bank operations, formatting and memory-card swaps remain unverified.
- The Artwork gallery opened in QA1. Its Next, Previous and Return help remains Japanese. The PocketStation instruction image pages also remain open.
- Offline checks covered 73 table entries, the card prompts and texture readback, the replay mapping, sector integrity, all 876 catalog entries, and 697 inventoried TIMs.

## v171 PocketStation and Artwork viewers (2026-11-30)

- The final CUE cold-booted through the title to Mode Select. The copied QA memory card was used. The English Artwork controls were present in the new state's VRAM and displayed in the viewer. Circle advanced from page 7 to the next owned page, 10. Cross returned to page 7. Start returned to View Bonuses.
- All four PocketStation instruction pages opened in order and the last page returned to the PocketStation menu. The device illustrations and button diagrams rendered. A clipped letter on `PICK LEVEL` in Nagare's page was corrected and retested in the final build. The PocketStation menu returned to View Bonuses.
- The J-Bank option reached the insert-device prompt. Wallet and Savings labels passed texture readback. Display with a connected PocketStation and successful transfers are still open.
- Poster 1 opened and Cross returned to its selected row. The 60 collectible card faces remain in Japanese.
- Offline checks covered all five `PDATIM.BIZ` streams, both copies of the Artwork control box, 501 changed sectors, all 876 catalog entries and 697 inventoried TIMs.

## v172 collectible letter cards (2026-11-30)

- The exact v172 CUE loaded from the isolated Mode Select state. View Cards displayed 60/60 with all cards selectable. R1 reached pages 3 and 4. Circle opened the highlighted face, Cross returned to the same slot, and the grid's EXIT confirmation returned to View Bonuses.
- Cards 31, 33, 34, 35, 46 and 49 displayed their complete English letters and signatures. Hinata's bunny doodle remained visible. Natsu's and Roberto's cards used compacted duplicate palette indices and rendered normally. Card 50 opened with its original Japanese credits.
- Offline readback verified all 20 edited faces (#30–49), with the original portraits, palette words and slot extents preserved. It also verified the other 40 faces, four Posters, 920 changed sectors, all 876 catalog entries and 697 inventoried TIMs. The other 14 translated letters were reviewed in previews.

## v173 animation credit cards (2026-11-30)

- All nine edited faces (#50–58) opened on the final v173 CUE in the isolated DuckStation profile. The character pair, production credit and number rendered on each. Card 58's last line fit above the number tag after the final revision. Card 59 opened with its Japanese designer notes. Cross returned to the grid and the EXIT confirmation returned to View Bonuses with 60/60 owned.
- The number tags were repainted as solid strips after the live test showed remnants of the source lettering. Some soft marks from the prior credits remain in the reconstructed backgrounds, especially card 52's magenta glow and card 54's outline. The title logos are still the original art.
- Offline readback verified the source palettes, original archive entry sizes and final input sectors for the nine edits. The other 51 card streams and four Posters matched v172. The build verified 307 changed sectors, 876 catalog entries and 697 inventoried TIMs.

## v174 designer-note cards (2026-11-30)

- The final v174 CUE opened cards #59 and #60 with their complete English headings, notes and card numbers. The Akira note retained its horizontal rules. The Kyoko note uses narrower body type and retains the original title logo. Some shadow from the earlier lettering remains in the blue backdrop. Cross returned to the card grid, and confirming EXIT returned to View Bonuses.
- Card #58 and the adjacent Poster 1 opened from their existing streams. Closing Poster 1 returned to its selected row. Offline readback verified that the two edited faces retained their palettes, portraits above the notes and original compressed extents. The remaining 58 card streams, four Posters and directory matched v173 byte for byte. The build verified 70 changed sectors, 876 catalog entries and 697 inventoried TIMs.

## v175 illustration credits and captions (2026-12-01)

- Opened all ten edited cards (#10–16, #25–26 and #29) on the final v175 CUE. The names and numbers fit in the viewer, including the rotated name on #14 and the handwritten Our Memories title on #29. The small Japanese signs inside #29's illustration are still present. Card #30 opened with Batsu's letter and EXIT returned to View Bonuses with 60/60 owned.
- Verified targeted grid states on pages 1 and 2 using the page and cursor bytes. Offline readback covered all ten streams and verified the original palettes and pixels outside the caption rectangles. The other 50 faces, four Posters, archive directory and padding were byte-identical to v174. The build verified 378 changed sectors, 876 catalog entries and 697 inventoried TIMs.

## v176 early concept cards (2026-12-01)

- Opened #01–09 on the final v176 CUE and checked the English headings, notes and numbers. The Design and Planning comments remain distinct. #07's armband reads TRAINEE. #08 and #09 show the early Taiyo High and Gorin High designs. #10 opened with its existing byline and card number. Closing a face restored the grid cursor. Confirming EXIT returned to View Bonuses with 60/60 owned.
- Narrow and rotated text fits within the original layouts. Some captions still show traces of the original lettering and surround, especially on #06–08. The original title logos are visible. The name Yu Arise follows the reading associated with the drama CD mentioned on #01. [Drama CD character notes](https://renote.net/en/articles/332036/page/10)
- Disc readback verified nine edited streams with their original TIM palettes, extents and final compressed sectors. The other 51 faces, four Posters, archive directory and padding matched v175 byte for byte. The build verified 326 changed sectors, 876 catalog entries and 697 inventoried TIMs.

## v177 remaining collectible faces (2026-12-01)

- Opened #17–24 and #27–28 in DuckStation across the two v177 test builds. #18 and #24 were corrected and reopened on the final CUE. The two test builds have identical streams for the other eight edited cards. Adjacent #25 and #29 opened, and EXIT on the final CUE returned to View Bonuses with 60/60 owned.
- The Pocket Justice displays on #20, #21 and #23 retain their frames and reading order. #22 required the number caption alone. #28 corrects Tiffany's name in the existing English heading. The translation on #19 interprets the designer's reference as the shaved head. #24 keeps the graphic name in Japanese order and uses Mari Nanase above the English notes. Some captions show slight blur from removing the original lettering. The original logos and small writing within the illustrations are visible.
- Disc readback verified the ten edited faces with their original TIM palettes, archive extents and final compressed sectors. The other 50 faces, four Posters, directory and padding matched v176 byte for byte. The build verified 382 changed sectors, 876 catalog entries and 697 inventoried TIMs.

## v178 Skill 99 exam screens (2026-12-01)

- On the final CUE, opened the 1999 and Fundamentals menus, both View Report sheets, the term and subject selectors, and the three practical exam introductions. The second-term and year-end instructions rendered all lines. The first-term instructions from v32 still display.
- First- and second-term failures displayed a live score, grade and FAIL result. Try Again reloaded the first-term introduction. A copy of the second-term failure state with an eight-block score reran native grading and showed grade B, PASS and the red stamp. Choose Another Task returned to the exam menu. The earlier small red PASS badge has low contrast.
- Seven exam resource records changed. The disc verified 627 changed sectors, 876 catalog entries and 697 inventoried TIMs. Archive directories and padding were preserved, along with all untouched `TESTMJ.TIZ` members. The standalone green results art and replacement stamps passed decoded readback.
- Remaining Japanese observed in the character-select exam popup, Fundamentals exam and subject rows, the movement drill title and commands, the second-term HUD counters and decorative backdrops.

## v179 Bonus menu legibility (2026-12-01)

- Reproduced broken letter strokes on all three Bonus hub choices and inactive Artwork on v178. Retested the same menus in DuckStation on the v179 CUE. The hub choices use solid cyan lettering with a thin dark outline. Artwork and the other inactive collection rows use solid light lettering.
- The Store and its return to the Bonus hub worked. Bonuses Bought opened the collection, and the selected Artwork row displayed 07/50 and opened the viewer. The Artwork viewer's Start return and the hub's Back to Mode Menu action were not retested successfully on this pass.
- Two texture records changed across 129 sectors. The catalog retained 876 bindings and the inventory found 697 TIMs.

## v180 Game System spacing (2026-12-01)

- On the v180 disc in DuckStation, the Backdash and Backjump labels cleared their values and the player headings and Reset actions had visible gaps. The first player heading and five setting names moved left on the native grid.
- Player 1 cycled through 5, 9 and 0 BARS. Each help panel showed the matching starting stock count. Reset restored NORMAL and Exit returned to Options. The main Options screen also showed RESET from the shared label. Player 2 input and the effect of the settings in combat were not tested.
- Only two sectors in `DAT1/NEWOPT.BIN` changed. The catalog retained 876 bindings and the inventory found 697 TIMs.

## v181 Fundamentals subject titles and Movement Basics (2026-12-01)

- On the v181 CUE, Skill 99 → Review the Basics displayed EXAM, DRILL and Movement Basics in the subject picker. The Movement Basics introduction showed all five English lines. Both live commands, Forward and Back, and the HUD title rendered in full.
- A no-input run finished with grade E. The green results sheet displayed the English Movement Basics title, the blue FAIL badge and the animated FAIL stamp. Try Again reopened the lesson. The green PASS variant has offline coverage.
- Decoded and reassembled all 30 subject labels, including 13 composed from two sprites. The 30 result-title streams passed readback with their own transparent palette indices. The remaining 29 in-drill lessons and the two character-select choices still need translation.
- Four records changed across 203 sectors. The catalog retained 876 bindings, the inventory found 697 TIMs, and every other lesson and term result member verified byte for byte.

## v182 Fundamentals Exam 1 lessons (2026-12-01)

- On the v182 CUE, checked the subject titles for drills 2–5. Basics Review displayed all four English introduction lines and its HUD title. Heavy Kick, Jump, Crouch and the two-part Light Punch prompt rendered in the running drill. The grade E result showed Basics Review and its FAIL badge in the fifth column. Choose Another Task returned to the subject selector.
- Gravity Theory opened from that selector with all five English lines. The HUD title and Crouch prompt rendered, and pressing Down earned a success mark.
- All 14 command entries reconstructed from both native overlays with their original voice selectors and sprite counts. Four lesson streams changed, and the archive directory, palettes and all 29 other members matched the source. The individual Punching Power and Kicking Theory lessons have offline coverage.
- Three disc records changed across 41 sectors. The catalog retained 876 bindings and the inventory found 697 TIMs.

## v183 Fundamentals Exam 2 lessons (2026-12-01)

- On the v183 CUE, the 3D Movement subject and HUD titles rendered in DuckStation. All five English introduction lines fit, including the last line composed from two tile runs. Both live prompts, Sidestep Away and Sidestep Toward, rendered in full. A no-input run showed the English 3D Movement result at grade E, with the FAIL badge in row 2, column 2 and the large FAIL stamp. Choose Another Task returned to the Skill 99 menu.
- Quick Steps, Applied Gravity, Throw Mechanics and Special Actions Review have offline coverage. Readback reconstructed all 21 intro lines and 16 commands from both overlays. The command voice selectors and span widths, archive directory, palettes and 28 other lesson members matched the v182 master.
- Three disc records changed across 53 sectors. The catalog retained 876 bindings and the inventory found 697 TIMs. The shared builder also rebuilt v182 with the original SHA-256.

## v184 Fundamentals Exam 3 lessons (2026-12-02)

- On the v184 CUE, Offense and Defense showed all four English introduction lines and its full HUD title. The live 3-Hit Combo, Roll Back and Team-Up Attack prompts rendered from remapped command tiles. Recovery Basics, Four-Way Rise, Teamwork and Combo Theory have offline lesson coverage.
- Readback reconstructed all 24 intro lines and 18 commands from both overlays. The command order, voice selectors, span widths, palettes and 28 other archive members matched v183. The review drill reused old command tiles with the unrelated art on tile 72 intact.
- Three disc records changed across 52 sectors. The catalog retained 876 bindings and the inventory found 697 TIMs. Rebuilding v182 and v183 with the shared builder reproduced their original disc hashes.

## v185 Fundamentals Exam 4 lessons (2026-12-02)

- On the v185 CUE, Progress Check displayed its subject and HUD titles, all five English intro lines, and the live Full Burn Attack, Roll Back and Attack, and Air Burst prompts. Air Bursts, Advanced Four-Way Rise, Guts Counters and Full Burn have offline lesson coverage.
- Readback reconstructed all 24 English intro lines and 14 prompts from both overlays. Non-text pixels, voice selectors, span widths, command sequences, palettes and the other 28 archive members matched v184. Air Bursts and Full Burn spell out the original direction and button icons in English.
- Three records changed across 51 sectors. The catalog retained 876 bindings and the inventory found 697 TIMs. The revised tile allocator regenerated the v182–v184 sectors and CUEs byte for byte.

## v186 Fundamentals Exam 5 lessons (2026-12-02)

- In DuckStation, Guts Counter Mastery and One Hit to Victory displayed their English introductions, HUD titles, and the full two-line Full Burn Attack counter cue. A no-input Guts Counter Mastery run produced grade E and the FAIL badge in Exam 5, subject 4. Choose Another Task returned to the exam list with Exam 5 selected.
- Advanced Sidesteps, Throw Escapes and Attack Clashes have offline lesson coverage. Readback reconstructed 22 intro lines and eight active cues in both overlays, including two cues with native line breaks. Three unreachable command entries and their pixels remain intact. Voice selectors, command order, other texture pixels and the other 28 archive members matched v185.
- Three records changed across 53 sectors. The catalog retained 876 bindings and the inventory found 697 TIMs. The updated parser regenerated v182–v185 byte for byte by comparing against the retained images.

## Exam 6 command layout QA (2026-12-02)

- A local v187 test image used synthetic copy. In DuckStation, Exam 6 subject 2 displayed all five intro lines, the HUD title, and live cues 2, 4 and 8. Cue 2 rendered all its text after its span shrank from six tiles to four.
- Offline readback covered all five drills and both overlays. Drills 27–29 used compacted command spans. Command order, voices, line breaks, unused cue entries and tiles, palettes and the 25 earlier lesson members matched v186. The image changed 55 sectors.
- In Exam 6 subject 3, DuckStation displayed all four intro lines, the HUD title, and both lines of synthetic cue 8. Its first row went from nine tiles to four across two spans, and its second row went from five tiles to four. Both overlays use the same widths.
- A no-input run on subject 3 gave grade E and marked the correct report-card cell with FAIL. Choose Another Task returned to Skill 99, and reopening Review the Basics restored Exam 6 as the selected exam.
- In subject 4, all four synthetic intro lines, the HUD title and live cue 11 appeared. The overlay still uses all four spans for cue 11, with the total width reduced from seven tiles to four.
- In subject 5, all five synthetic intro lines appeared. The only command entry has zero spans, but gameplay draws a separate counter from TESTMJ member 29. The counter build showed both synthetic text fragments and the native initial value 30. The two overlays and digit tiles remained identical to the build without counter copy.

## v187 Fundamentals Exam 6 lessons (2026-12-03)

- Built, NOT seen in game with real copy: Review Exam 1, Review Exams 2 and 3, Review Exams 4 and 5, Review All Exams and Hayato's Review in English. Copy reuses Exam 1-5 wording; Hayato's counter reads LEFT [30] HITS. `build_exam_six_v187.py --check` passed, readback matched, 55 sectors changed. Preview sheets: `work/v187-exam-six-a/drill-26..30.png`.
- Unreachable command entries (Exams 2/3 idx 8 and 10, Exams 4/5 idx 2, Review All idx 8) are left Japanese on purpose. In the original, Exams 4/5's first rise command renders as a roll glyph; the English follows the Exam 4 order instead.
- Seen in DuckStation on a fresh boot of the v187 CUE (2026-12-03): subject 1 (Review Exam 1) showed its four-then-five intro lines typing in, HUD title `TASK 1 : REVIEW EXAM 1` and the first cue `Forward`. Subject 5 (Hayato's Review) showed all five intro lines unclipped, HUD title `TASK 5 : HAYATO'S REVIEW` and the counter `LEFT 30 HITS`.
- Seen later the same day (fresh boot of the v187 CUE): subject 2 (Review Exams 2 and 3): all five intro lines, HUD title, cues Backdash, Standing Throw, 4-Hit Combo. Subject 3 (Review Exams 4 and 5): all four intro lines, cues Roll Back and Attack, Throw Break, Clash, Air Burst, Full Burn Attack, Circle Behind and the two-line `Use a Full Burn Attack / to counter!`. Subject 4 (Review All Exams): all four intro lines, HUD title, cues Roll Back and Attack, Throw Break. Nothing clipped. Cues advance on their own in these drills.
- Still not seen: every individual cue (e.g. Rise in Place and Attack, Roll Forward and Attack, Light Kick, Recover), and the Hayato counter counting down below 30.

## Loading-caption build on v186 (2026-12-03)

- In DuckStation, loading card 25 displayed the newly typeset LOADING... caption at the lower right, and the game continued into the selected Skill 99 drill. Tiffany’s card (member 7) displayed its existing caption in a separate run.
- Disc verification and archive readback covered all eight edited caption textures. Only ALOAD32 changed, across 118 sectors. All illustrations, palettes, and 42 untouched archive members matched v186.

## Loading-card illustration credits (2026-12-03)

- DuckStation displayed the complete Junji Ohno credit on members 35, 36 and 37. An isolated QA disc redirected the loading choices to the exact compressed images from the verified credit build. The credit build retains the original card-selection table.
- Readback verified the three credit regions, the original palettes, the separate loading captions and all 47 other members. Relative to the caption build, only ALOAD32 changed, across 224 sectors.

## Solo Play chapter headings (2026-12-03)

- From the patched Mode Select checkpoint, Solo Play with Batsu and Hinata reached the opening narration and continued to the first fight. Replaying the pre-title transition on the same disc showed “Chapter 1” centered in white on black.
- Chapters 2–7 and Final Chapter passed decoded-disc readback and draw-area checks. Their in-game timing and placement are unverified. All eight subtitles and locations still need translation. The build changed 35 sectors in `DAT2/TITLE.BIN`.

## Tournament Mode Select and roster checks (2026-12-03)

- Returned from School Life 2 to force a fresh `MENU.BIZ` load. The larger TOURNAMENT label fit the unselected row, highlighted row and cyan card tab. Confirming Tournament opened the setup screen.
- Solo Play rendered DAIGO and HAYATO without clipping. The four numbered variant captions are present in all five atlases and still need live QA. Ran and Nagare still displayed Japanese. Tournament setup still has a Japanese banner and mixed-language selection and back prompts.

## Remaining roster captions (2026-12-03)

- On the roster-caption build, the Solo Play selector loaded the new atlas from disc. RAN and NAGARE displayed in English with the same placement and style as the adjacent captions.
- Decoded readback verified RAN, NAGARE and AKIRA 2 in all five atlases. In-game verification remains for Akira 2 and the four purchasable costume variants. Data outside the three caption rectangles and all five loader signatures matched the master.

## Solo Play costume captions (2026-12-03)

- Bought all four outfits in the Bonus Store using test points on a copied save with an isolated memory card. All four rows showed SOLD OUT after purchase.
- In DuckStation, pressing Start on each Solo Play lead slot switched to the alternate portrait and displayed HINATA 2, NATSU 2, TIFFANY 2, or KYOKO 2. All four captions fit beneath the portraits.
- Start on masked Akira kept the portrait and AKIRA caption. AKIRA 2 passed decoded-atlas readback, and its in-game use remains unverified.

## v188 Skill 99 branch popup (2026-12-04)

- On a fresh boot of the v188 CUE, Skill 99 > Player Select > C, C showed the popup with `'99 Exam` and `Review the Basics`; both fit the box and match the font weight of the surrounding captions. Unverified: the other SELP atlas prompts (shuffle question, yes/no, controller/START, confirm, play again) are still Japanese.

## v190 and v191 Player Select prompts and headers (2026-12-04)

- v190: League > match preview showed `Ready OK ?` (two cells around the game's own OK). The v189 attempt had split it into `Read OK y?`. Unseen: `Is this lineup OK?`, `Play again?`, `Shuffle team order?`, Yes/No, and the widened controller box.
- v191: fresh boot, Tournament and League showed `TOURNAMENT` / `LEAGUE` headers and a clean `PLAYER   SELECT`. Still Japanese: `SELECTボタン = BACK`, League `何組参加しますか`, the League table 勝/敗. Not rechecked: the Skill 99 and Solo Play selects after the banner-gap change.

## v192 Exam 6 merged into v191 (2026-12-04)

- Built with build_exam_six_v187.py on the v191 BIN (BIN SHA-256 9bb1c1ae...a970e, 55 sectors). Fresh boot in DuckStation: subject 1 shows the English intro, REVIEW EXAM 1 title and a Light Punch cue.
- Subjects 2-5 also seen on v192 (fresh boot): intros, HUD titles (REVIEW EXAMS 2 AND 3 / 4 AND 5 / REVIEW ALL EXAMS / HAYATO'S REVIEW), cues (Backdash, Use a Full Burn Attack to counter!, Roll Back and Attack, LEFT 30 HITS). Pause > BACK returns to Mode Select. Not checked: later cues, the counter countdown, grades.

## v193 League/Tournament prompts (2026-12-04)

- Built on v192 with league_prompts_v193.py, BIN SHA-256 adbcea2b...4375. Fresh boot in DuckStation: Tournament and League player select show `SELECT = BACK`; League setup shows `HOW MANY TEAMS?`; League table shows `OW OL 1st` (W/L headers).
- Open: League match preview center banner shows `LEAG` (third cell missing/clipped); Yes/No, `Is this lineup OK?`, `Play again?`, `Shuffle team order?` still unseen.

## v194 League/Tournament V S and prompts (2026-12-04)

- Fresh boot of v194 (BIN SHA-256 334d8a43...2e): League title LEAGUE (LEA/GUE cells), League preview and Tournament bracket show `V S`, Tournament and League `SELECT = BACK`, Tournament `Shuffle team order?` with Yes/No box (both look right), `Ready OK ?`.
- Seen still Japanese: Tournament bracket 優勝 (cells 優 + (0,0) 勝; (0,0) is shared with Versus titles).
- Unseen: `Is this lineup OK?`, `Play again?`. Versus is skipped by the Mode Select cursor on one pad; League (3 teams) and Tournament (8) never showed them. Try League with 2 teams, Co-op, or a second pad in DuckStation.

## v195 Tournament bracket WINNER (2026-12-09)

- Built on v194 with bracket_winner_v195.py; BIN SHA-256 969198cf...1b4a (qa/v195b-bracket-winner). Fresh boot in DuckStation: Tournament, 8 picks, Shuffle team order? Yes, bracket shows `WIN` / `NER` beside the trophy (v195 first attempt had a merged I and was replaced).
- Unseen: `Is this lineup OK?`, `Play again?`; later bracket rounds and the champion screen were not played.


## v196 Solo chapter subtitles and captions (2026-12-09)

- Built on v195b with solo_chapter_captions_v196.py, BIN SHA-256 eae0b6cb...b3b9 (qa/v196-chapter-captions). Offline readback of all eight cards clean.
- Fresh boot, Solo Play: the Chapter 1 pre-title card shows only the heading. The new subtitle and caption rows were NOT seen; unverified. Chapters 2-7 and Final not reached.
- Follow-up with a 300 ms frame recording: the Chapter 1 card shows only the heading for about 2.5 s; no subtitle or caption row appears. Frame: screenshots/KEEP/solo-chapter-card/chapter1-card-v196.png. The v196 rows are not drawn at this transition.

## v197 (2026-12-10): Edit mode sheet
Seen: `EDIT CHARACTER ENTRY` and `Saved Fighters` (Mode Select > Edit).
- Unseen (need Edit character data or a password): school names, range tabs, `Unavailable`, `Battle Tactics`, `Checking Memory Card...`.
- Still Japanese: the four side buttons and the load messages on the Edit screen.

## v198 (2026-12-10): Edit mode screen text
Seen: side buttons, Not loaded, Load data? Yes/No, Loading, No save data for this mode, Press a button.
- Unseen (need an Edit character): fighter menu buttons, help lines, status/profile panels, memory card errors. Check line breaks, centring and Boy/Girl.
- Cosmetic: the Yes highlight covers only two letters.

## v199 (2026-12-11): Edit mode move-name pictures, unseen
Built from `DAT2/EDITCE.BIZ`, offline-verified only. Needs an Edit character to appear. Check that each fighter's move list is legible, centred and not clipped, and that no sheet is garbled.

## v200 (2026-12-11): finishing-move strips, unseen
Fight HUD seen intact. Check after a finishing-move KO (a tag finisher): `FRIENDSHIP TEAM-UP` on the pink bar and `FINISHING MOVE` beside the FIN ISH banner; legibility, and that `MOVE` does not touch the HITS counter.

## v201 (2026-12-11): staff credits, unseen
After an ending (EDSR) and in School Life credits (MGSTAFF1): green role titles in English, names in Japanese. Check: no title touches a name or the next column, nothing clipped at the right edge, the CAPCOM logo page and the `(KANA ORDER)` note look right.

## v202 (2026-12-11): gallery captions, unseen
Open the Memories gallery (bonus menu, needs unlocked scenes): each backdrop shows an English place name centred in the black band under it; check that long ones (Parasol Beach, Dept. Store, Residential) are readable and nothing from the old caption remains.

## v203 (2026-12-11): CEFT3 banners, unseen
Find the mode that uses CEFT3 (probably Training or Team Battle); at round start the banner should read ROUND 1-5 / FIGHT! / FINAL ROUND / FINISH, with the same split lettering seen in the normal fights.

## v204 (2026-12-12): Training combo counter, seen
Training (Mode Select, 5 Downs) shows TTL / COMBO / DAMAGE and DAMAGE; a faint dark dot after DAMAGE is a known leftover. Still Japanese: the Start menu (メニュー ...) and tips. Open risk: builds made with the surgical stream patcher (v200-v203) may decode wrongly in game; see HANDOFF v204.

## v205 (2026-12-12): rebuilt streams, unseen
Look at any ending picture, the edit-mode portraits (needs saved EDIT data) and the Memories gallery: no stray gradient lines or speckle where the art should be blank. Supersedes the v200-v203 stream risk noted under v204.

## v206 (2026-12-12): school-song lyrics, unseen
Open a school song: the English lines should be fully on screen and readable over the backdrop; check whether the sheet scrolls (lines must not be cut).

## v207 (2026-12-12): loading card 33, unseen
Loading cards are random: when Ran's camera card appears, "SHUTTER CHANCE!" should be clean, with no leftover Japanese or odd colors around the letters.

## v208 (2026-12-12): five more loading cards, unseen
When the Giant Raizo, Ran sketch ("It's a scoop!"), Hyo, Batsu or Hinata name card appears: lettering clean, no Japanese left, no odd colors.

## v209 (2026-12-12): school backdrops, unseen
On each school song screen (Taiyo, Gorin, Gedo): English school name clean, no Japanese left, lyrics still drawn over it.

### v209 playtest result (2026-12-12, fresh boot, test-only card-forcing disc `qa/TEST-v209-cards`)
Seen in Solo Play loads and clean: cards 15 (Giant Raizo), 16 (It's a scoop!), 30 (Batsu Ichimonji), 31 (Hinata Wakaba). Not seen: 17 (Hyo), 33 (Shutter Chance). Not checked: school backdrops (screens locked). Flaw: on card 31 "Now loading" covers the last letter of WAKABA (the Japanese column ended higher); on card 30 it covers the bottom I of ICHIMONJI (the Japanese reached there too). Noticed: a Japanese wall sign (poolside, no running) on a fight stage.

## v214 (2026-12-12): English tournament certificate, unseen
Win a tournament, `qa/v214-certificate`: CERTIFICATE OF HONOR page in English, and the winning team's letter (A-H) sits
right after CHAMPIONS - TEAM at the same size as that line.

## v213 (2026-12-12): last name labels and the friendship burst, HAYATO seen
Fresh boot, `qa/v213-fight-names`, Solo Play with Hayato + Hyo: the label under Hayato's health bar reads HAYATO.
Unseen: HYO, NAGARE (two lines, NAG / ARE), ROBERTO, and TRUE BOND in the dream-attack burst (was 友情).

## v212 (2026-12-12): Training gold labels, HIT seen
Fresh boot, `qa/v212-training-labels`, Training: a two-hit combo shows `2 HIT` in English. Not triggered, so unseen:
GO! (was 開始), FRIENDSHIP TEAM-UP, DREAM ATTACK, GUTS COUNTER. No start banner appeared entering Training.

## v211 (2026-12-12): Training pause menu, seen
Fresh boot, `qa/v211-training-menu`, Training, then Start. Seen in English and lined up: MENU, RESUME TRAINING,
SITUATION SETUP, CHANGE CHARACTER, BACK TO MODE MENU; in Situation Setup: ENEMY STATE (STAND, CROUCH, JUMP), GUARD,
RECOVERY, ON, OFF, BACK. SHOW COMMAND LIST is painted but is not in the menu's line table and was not seen.

## v210 (2026-12-12): shorter WAKABA, unseen
Card 31: the final A of WAKABA should sit above "Now loading".

## v219 playtest (2026-12-12)
- Seen: tournament certificate (all-CPU bracket with one idle team), `Play again?`, `Shuffle team order?`, HUD name labels HYO, NAGARE, ROBERTO, SHOMA, DREAM ATTACK strip.
- Not reachable: Bonus viewers (nothing owned without save data).
- Not triggered: team-up (needs two buttons at once; the keyboard bindings have no L1/R1).

## v221 playtest (2026-12-13)
- Seen: exam popup ('99 Exam / Review the Basics), second-term counter "① TRY N", the FIRST popup after a first hit.
- Not triggered: PF mark (needs a perfect win), counter rows ② and ③ after the change.

## v222 playtest (2026-12-13)
- Seen: School Life opening dialogue at the new spacing, help menu columns, cursor on both columns, one help answer.
- To check: status, shop, save/load, name entry and choice boxes in School Life for cursor or column alignment.
- "YOU KNOW HINATA, YES" (help answer) looks like it lost its ending; check the script.

## v222 School Life screens (2026-12-13, fresh boot, up to the entrance exam)
- Aligned: PLAY/LOAD menu, help menu and SKIP, dialogue, name-entry grid and side buttons, school / sex / date / subject / word choice boxes, face select.
- Bug: the enrollment form's "IS EVERYTHING CORRECT?" banner leaves Japanese "んか？" showing to its right (`screenshots/KEEP/schoollife-v222/enrollment-confirm-leftover.jpg`).
- Bug: LOAD with no save shows Japanese "ファイルがありません / なにかボタンをおしてください".
- Cosmetic: wide gap in "CHOOSE 3 FAVORITE   WORD".
- Not yet checked: exam, status, shop, save.

## v222 School Life, after the exam (2026-12-13)
- Seen and aligned: first-week events, daily CONTINUE / STATUS / DIARY menu, STATUS, DIARY menu, BACKUP, save slot list (nothing saved).
- Bug: the baseball club practice menu and its chart labels are entirely Japanese (`baseball-practice-menu-japanese.jpg`).
- Bug: stat-change arrows cover the words UP / DOWN / DECREASED (`stat-updown-arrows.jpg`, `stat-decreased-arrow.jpg`). Likely from v222's 12 px spacing with arrow positions still on the 20 px grid (not confirmed).
- To check: the typed name's "B" looks broken on STATUS (`status-name-B.jpg`); dialogue addressing the player showed "03!" for nickname "0".
- Not reached: shop, midterm exam, other clubs' practice menus, filled save slots.

## v223 stat arrows (built 2026-12-13, NOT yet seen in game)
- `tools/stat_arrows_v223.py`: the nine arrow x offsets (MGAME.BIN 0x21d4) all moved to 194, right of the longest stat line. Correction to the v222 note: the arrows never followed the 20 px grid; they sat in the two blank cells of the Japanese messages.
- CUE `JG2-Project/qa/v223-stat-arrows/justice-gakuen2-stat-arrows.cue`, BIN SHA-256 `37b3c44b3efdd040951246dda2d837351c7755335cf093894295929a46dc8082` (master v222, 1 sector, verify_disc, catalog and LZ check passed).
- To check: exam result "INT DECREASED!!" and a club practice result.

## v223b playtest (2026-12-14)
- Seen and fixed: stat arrows sit in one column clear of the text on the club results (`v223b-arrows-fixed.jpg`). v223 (offset 194) still clipped the exam's "INCREASED!!"; v223b (246) was not re-seen on the exam line.
- Aligned: field-trip choice box, club list, join YES/NO, coach's replay choice.
- Still Japanese: title-screen load prompt "どのデータではじめますか?" (and 太陽学園 / 月 / 日 in the slot list); in-game save slot shows 太陽学園.
- To check: exam question header reads "QUEST" (cut off "QUESTION"?); the exam stat line shows "PO" for "POT".
- Not reached: shop, midterm, other clubs' practice menus.
