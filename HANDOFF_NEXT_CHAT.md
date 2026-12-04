# START HERE (updated 2026-12-04)

**Canonical checkout (the only one to edit): `C:/Users/Fluent/JG2-Project/repo`.** Open Claude or Codex there. Older copies, such as the dated Codex folder `Documents/Codex/2026-11-29/le/work/repo`, are stale snapshots: do not edit them. See `docs/FILE_MANAGEMENT.md`.

**v192 merges Exam 6 into v191 (2026-12-04):** `tools/build_exam_six_v187.py` (MASTER = v191 BIN) built on the v191 BIN with `--copy translations/exam_six_en.json`; 55 sectors changed, no catalog mismatch. Output `C:/Users/Fluent/JG2-Project/qa/v192-exam-six/justice-gakuen2-v187.cue` (file name still says v187), BIN SHA-256 `9bb1c1ae9c535485fe1c19dbbdec5a5a774454bcd583205ce5d0d6610f0a970e`. **Seen in DuckStation on a fresh boot:** Skill 99 > Review the Basics > Exam 6 > subject 1: English intro, `REVIEW EXAM 1` HUD title, `Light Punch` cue. Subjects 2-5 also seen on v192 (intros, HUD titles, first cues, LEFT 30 HITS); later cues and the counter countdown unchecked. **This is now the newest playable build; the next builder takes its BIN as master.**

**Previous playable build (2026-12-04): v191.** It is the v186 line (loading-card, School Life return-menu, Solo Play chapters, Tournament Mode Select label, roster captions) plus v188 (Skill 99 branch popup), v190 (Player Select prompts) and v191 (Tournament/League headers). **CUE: `C:/Users/Fluent/JG2-Project/qa/v191-charselect-headers/justice-gakuen2-charselect-headers.cue`** (BIN SHA-256 `54009cb6adb6acb11ef7669b5ed18d4ab2ab22c16b0ebd823a6d5d7095c84227`). Everything is on origin/main (HEAD `1d9bc48` or later). The next builder takes the v191 BIN as its exact master.

**Not yet merged into the playable line: v187 (Fundamentals Exam 6).** v187 was built on the v186 BIN (`6ac6a02d...`); `tools/build_exam_six_v187.py` is locked to that SHA, so merging means changing its `MASTER` constant to the v191 BIN's SHA-256 and rebuilding into a new folder. It edits only the practical-exam overlays (`OVERLAY_HASHES` in the builder), which v188-v191 did not touch, so those hash checks should still pass; if the build reports a catalog mismatch, re-bind it as the other builders do. Then re-test the five Exam 6 subjects. This is the recommended next step.

**Work still open, in order:** (1) Exam 6 merge done and seen; spot-check later cues if desired; (2) League/Tournament leftovers: `SELECTボタン = BACK` (both), League `何組参加しますか`, the League table 勝/敗, which are glyph-pair strings in `DAT1/PLSEL3.BIN` / `PLSEL4.BIN` (generic font atlas, SELP TIM 0x38000), not yet decoded; (3) prompts built but unseen in game: `Is this lineup OK?`, `Play again?`, `Shuffle team order?`, Yes/No; (4) queue 014 (Solo chapters 2-7 subtitles, second-term HUD counters, Edit-mode UI, Posters), 008, 015.

**Practicalities:** disc images stay outside git (`JG2-Project/qa/vNNN-topic`, listed in `KEEP-LIST.txt`; v189 folder is superseded and unlisted). Test on a fresh boot of the newest CUE with DuckStation fullscreen, following `PLAYTEST_HOWTO.md` (Enter=Start, C=confirm, X=cancel, Backspace=Select; hold_key about 0.2 s; Down presses one at a time). A route to the Player Select prompts: Mode Select > League, C, C (3 teams), C x8 (picks), C, C (table), C (match preview). Python with numpy: `C:/Users/Fluent/JG2-Project/venv/Scripts/python.exe`. Commit/push/delete only on the user's yes.

**v191 adds English Tournament and League headers (2026-12-04), built on v190** (`tools/charselect_headers_v191.py`): `TOURNAMENT` and `LEAGUE` replace トーナメント戦 / リーグ戦, and the PLAYER SELECT banner gap no longer shows the stray 勝. Mechanism: PLSEL4 (Tournament, at 0x494) and PLSEL3 (League, at 0x46c) spell their titles as (col,row) lists of 32x32 cells on the SELP atlas banner page (TIM 0x17800, x=256). The ナ/メ/ン/リ/グ cells and the unused V812 cells (4..7,1) became two-letter cells (TO UR NA ME NT / LE AG UE); the banner now uses blank cell (7,1) instead of (0,0). Output `C:/Users/Fluent/JG2-Project/qa/v191-charselect-headers/justice-gakuen2-charselect-headers.cue`, SHA-256 `54009cb6adb6acb11ef7669b5ed18d4ab2ab22c16b0ebd823a6d5d7095c84227`. **Seen in DuckStation on a fresh boot:** Tournament and League headers and PLAYER SELECT. **Still Japanese:** `SELECTボタン = BACK` (both), League `何組参加しますか` (how many teams), the League table (勝/敗) and the match-preview `OK!`. Those are glyph-pair lists in PLSEL3/PLSEL4 (e.g. PLSEL3 at 0x440: (0x13,0x0d),(0x14,0x0d),(0,0x0e)...), not yet decoded; they use the generic font atlas (SELP TIM 0x38000), not the banner page.

**v190 replaces v189 (2026-12-04): the rest of the Player Select atlas prompts, built on v188** (`tools/charselect_prompts_v190.py`, all five SELP atlases, source boxes SHA-checked): `Ready` + `?` (the game draws 準備, then OK, then ？ as separate pieces, so they are two boxes and read `Ready OK ?`), `Controller to use:` / `Press START`, `Is this lineup OK?`, `Play again?`, `Shuffle team order?`, Yes/No labels. Output: `C:/Users/Fluent/JG2-Project/qa/v190-charselect-prompts/justice-gakuen2-charselect-prompts.cue`, SHA-256 `7fb846f695716ad18a73ac3a903b3d448690be7fdd9a2c541d17e61056deae8b`. **Seen in DuckStation on a fresh boot: League > 3 teams > match preview shows `Ready OK ?`** (v189 showed a split `Read OK y?` and a stray Japanese fragment beside the controller box; both fixed in v190, the controller box was seen in v189 only). Unseen: `Is this lineup OK?`, `Play again?`, `Shuffle team order?`, Yes/No. Still Japanese and not in this atlas: League setup (リーグ戦, 何組参加しますか), the League table (勝/敗), Tournament player select (トーナメント戦, PLAYER勝 SELECT, SELECTボタン = BACK). Route: Mode Select > League, C, C (3 teams), C x8 (picks), C, C (table), C (preview).

**v188 is the Skill 99 branch popup build (2026-12-04):** English for the two Player Select popup labels, `Review the Basics` and `'99 Exam`, painted into the shared text atlas (TIM 0x17800) of all five `DAT2/SELP1..5.BIZ` records (`tools/skill99_popup_labels.py`, source boxes SHA-checked) on the exact roster-captions BIN (`e524978b...`). **Verified in DuckStation on a fresh boot** (Skill 99 > Player Select > C, C: both labels fit the popup). Output: `C:/Users/Fluent/JG2-Project/qa/v188-skill99-labels/justice-gakuen2-skill99-labels.cue`, SHA-256 `64aee857406921f1d5bc50c5384f7dd3ee47124597325396fcda7bcbfc6a959e`. The same atlas still holds unseen Japanese prompts (team shuffle question, yes/no box, controller/START prompts, 'combination OK?', 'play again?') that are not yet translated.

**v187 is the Fundamentals Exam 6 build (2026-12-03):** real English for all five review drills (`translations/exam_six_en.json`, `tools/build_exam_six_v187.py`) on the exact v186 BIN. Read back offline; in DuckStation all five subjects were seen (intros, HUD titles, a sample of cues, the two-line counter cue, `LEFT 30 HITS`); not every cue and the counter countdown are checked, and it is not in the roster-caption playable build. Disc: `C:/Users/Fluent/Documents/Codex/2026-11-29/le/work/v187-exam-six-a/justice-gakuen2-v187.cue`, SHA-256 `2f528a657dde4616f3cbd60137ab4effd9b0b67946bcaeca79bc8f34023a1aeb`.

**Previous playable CUE (v186 roster captions, the master of v188):** `C:/Users/Fluent/Documents/Codex/2026-12-02/ric/work/v186-roster-captions-qa/justice-gakuen2-roster-captions.cue`.

**Fast checkpoints:** `C:/Users/Fluent/Documents/Codex/2026-12-02/ric/work/v186-roster-captions-qa/mode-select.sav` for fresh menu and roster loads, and `C:/Users/Fluent/Documents/Codex/2026-12-02/ric/work/costume-caption-qa/all-outfits-character-select.sav` for the four purchased costume variants.

**Verified in Solo Play:** RAN, NAGARE, HINATA 2, NATSU 2, TIFFANY 2, and KYOKO 2. AKIRA 2 has atlas readback only. Tournament and League headers are English (v191); their `SELECTボタン = BACK` line is still Japanese.

**Exam 6 QA CUE:** `C:/Users/Fluent/Documents/Codex/2026-12-02/ric/work/exam-six-counter-qa/justice-gakuen2-v187.cue`. Work is tracked in `queue/open/014-school-life-ui-sheets.md` and the Exam 6 section of `PLAYTEST_LIST.md`.

**Read first:** `AGENTS.md` (rules, "New here? Do these 5 things", Workflow), then this block, `PLAYTEST_HOWTO.md`, `docs/INVENTORY.md` (what is still Japanese), `docs/SAVESTATES.md` (fast tests), `docs/ENDING_ENGINE.md` (how ending text is drawn). `python tools/queue_status.py` lists the work queue; all open work is in `queue/`.

## Build history and source discs
- `1-KEEP\v162-CURRENT-play-this\justice-gakuen2-v162.cue`: older build kept in 1-KEEP. The validated v163 Records and v164 Autosave builders continue this chain. The local QA discs are in `C:\Users\Fluent\Documents\Codex\2026-11-28\g\work\records-v163\title-atlas-spacing` and `records-v164\autosave-complete`, respectively.
- `C:\Users\Fluent\Documents\Codex\2026-11-29\le\work\v186-exam-five-a\justice-gakuen2-v186.cue` is the Exam 5 QA build. See `docs/SAVESTATES.md` for the Options, Skill 99 and Bonus checkpoints.
- The original BIN remains in `1-KEEP/original-disc` and matches the recorded SHA-256. For original-disc playtesting, use `C:/Users/Fluent/Documents/Codex/2026-12-02/ric/work/original-disc-playtest.cue`. The CUE bundled with the original BIN refers to a different filename.
- The local roster-caption build follows the Tournament label BIN. Local CUE: `C:/Users/Fluent/Documents/Codex/2026-12-02/ric/work/v186-roster-captions-qa/justice-gakuen2-roster-captions.cue`. `tools/roster_missing_captions.py` installs RAN, NAGARE and AKIRA 2 in all five selection atlases. Ran and Nagare were seen in Solo Play. The Akira variant was checked offline. BIN SHA-256 `e524978b8b2d33e5fdc9b0899f34486c72b369945e8e1eeb368036ebddd0a60e`.
- The local Tournament label build follows the Solo Play chapter BIN. `tools/tournament_menu_labels.py` enlarges the Mode Select row and card tab. DuckStation verified the highlight, unselected row and tab, then opened Tournament setup. BIN SHA-256 `857a76f78878f6fb0b920a979ed6e8a7d48fb02d1f8a7be90fcd2d48094e317e`.
- The Solo Play chapter build adds “Chapter 1” through “Chapter 7” and “Final Chapter” using `tools/solo_chapter_headings.py` on the return-menu master. Chapter 1 was seen in DuckStation. Local CUE: `C:\Users\Fluent\Documents\Codex\2026-12-02\ric\work\v186-solo-chapters-qa\justice-gakuen2-solo-chapters.cue`. BIN SHA-256 `51950d30d54d9d2cb3e20b1a856d976cefb41a5495e3bef09da1c7973bbadde9`.
- The local School Life return-menu build follows the loading-card credits BIN. Use `tools/school_life_return_prompt.py` with the exact credits master. DuckStation verified both choices from a Mode Select checkpoint carrying the new catalog signature. BIN SHA-256 `69f38cfed9461c589375430a7503bfb903479157f1fce2bc747396e74c1ed7c2`.
- The v186-based loading-card branch installs the shared English loading caption and Junji Ohno’s three credits. Build the caption stage with `tools/loading_card_captions.py` and the credits with `tools/loading_card_credits.py`. The verified credit BIN has SHA-256 `74a4c939d4dbc23046057e2f32fc6c567df551191f21d3ab874f88bf7ac2dbdc`. See queue 005 and the playtest log.
- `1-KEEP\v155-CURRENT-play-this`: retained rollback build for the v156–v161 chain.
- `1-KEEP\original-disc` and `v46-base-for-next-patch`: never remove. `2-CAN-DELETE\`: older and intermediate builds; only the user empties it.

| Build | Adds (builder script in `tools/`) | Seen in game? | SHA-256 |
|---|---|---|---|
| v155 | "SWAP LEAD ?" prompt (`build_hud_v155.py`) | yes | 31fd479195f2138ddcc5307e6917bc3d283712c7b0b7e25247a5058b4f4fd17c |
| v156 | 22 epilogue pages EDB (`build_endings_v156.py`) | Batsu EDB02 loads on v165 with text layout defects. Other pages pending. | 28300c131dde3335ae6cad0ef2aa6ef4158e75f2a7a2a8795f9b165ff46f1eff |
| v157 | CLOSE WIN! banner, HEAL sprite in PL140/240/410 (`build_hud_v157.py`) | NO | 8e2baab650175d92ceb186962e5531c127161e5366eb10ed3f836379bb1ac657 |
| v158 | 23 ED ending dialogue pages (`build_endings_v158.py`) | Batsu ED02 loads on v165 with text layout defects. Other pages pending. | 7da50d7426d17db637c7124cb0355bf54a44abb00b3b7a69f93380e5bbc5fada |
| v159 | 24 move-list sheets EDITCM + tag-attack list (`build_editcm_v159.py`) | NO | 87bd1105fda2a513c249cd3059b67b9cfdc994963edeca04bb440765b0c73673 |
| v160 | 17 fighter name labels (`build_hud_v160.py`) | yes (BAT/SU, DAI/GO) | 8a354b8ff012a5289146a8a49b8684c3cf7611267bc699949dfc1c16eff9cc62 |
| v161 | HITS combo counter (`build_hud_v161.py`) | yes ("2 HITS") | b2875f9873e16d4198cc2ca199ad6a7b27c03e70806ff4aa61d4ab9ff4679615 |
| v162 | Options/Records/memory-card strings in English (`build_options_v162.py`, `options_v162.py`, `translations/options_en.json`) | Options list + SYSTEM submenu yes; rest NO | 1e279219075599e7c7b45d069929a54fe733bb0a929331cf2f27b75eaa0a2546 |
| v163 | Records heading (`build_records_v163.py`) | yes | dea8529d63909ad24566b5dee4f7cdb6f0e371fdc1c815ffa8fdd4c739bdfef6 |
| v164 | Records autosave and memory-card prompt layout (`build_autosave_v164.py`) | yes, including a save/load round trip on a copied card | 9046b80750dc6150920a79026d49faf956611175240069ddd80f6ed18b4fc8d8 |
| v165 | Options, Game System, Key Config and Sound Test headings (`build_options_headings_v165.py`) | first three yes, Sound Test offline only | 00d75063379ace3b9f926e01c4d9154437002cbd98c0c272c69350953adaf07b |
| v166 | English Game System help (`build_options_help_v166.py`, `translations/options_help_en.json`) | all five rows and 17 Player 1 values, Default and Exit | 18d2e085e13e47755e2bd8b3a9e1ad1979b3814755fc20bc64acb3a4f1c35a31 |
| v167 | Rebuilds Batsu's ending and epilogue from native panel commands (`build_ending_layout_v167.py`) | Batsu ED1 and ED2 replay samples | c20b89ca22c987fcb61e0b98fe116e3ea4d368c05403f17894ee666224e2ef14 |
| v168 | Extends the same builder to all 23 ED dialogue and 22 EDB narration assets (`--all`) | Hinata ED1 and ED2 sampled from Videos. All 45 assets checked offline. | 4934c7f250a3351dcc3f385c688fa4ed882cbe5be6bb4ebe0f32b398f2bce2f1 |
| v169 | Bonus Videos titles, shared View Bonuses prompts, and Store text (`build_bonus_text_v169.py`) | Kyosuke replays, single card and pack receipts, point deductions, insufficient funds, and ownership count | 6ff482bec4efbc0f8030ff04967cf6cf5be6c3ec872cca6d84528e6e9dcfd827 |
| v170 | Rainbow Bonus heading, Cards menus and grid, Poster labels, CD titles, and PocketStation menus (`build_bonus_categories_v170.py`) | Card view, exit and transfer cancellation, CD layout, and PocketStation missing-device flow | b71c57aff5cd8e9b3354effd689d0b55c61ea1bed6e43e2dcc08d23e612c2354 |
| v171 | Four PocketStation instruction pages, J-Bank labels and Artwork controls (`build_bonus_viewers_v171.py`) | Help pages and Artwork controls verified. Poster 1 opened and closed. J-Bank reached the device prompt. | 7e50ff946ba0edf53b24fa3a1de5877f864662ae08240346cf8b03eee9740210 |
| v172 | 20 letter cards, #30–49 (`build_bonus_card_letters_v172.py`) | Six English cards and adjacent card #50 opened. Paging and return to View Bonuses worked. | 6af7966096fe22cde944fce922d6c4c73c4b6af071c07eaa6f69de39a9128aa3 |
| v173 | Animation credits and card numbers on #50–58 (`build_bonus_card_credits_v173.py`) | All nine cards and neighboring card #59 opened. Exit returned to View Bonuses. | a3f328314c4cd666d65949f963b92b80d3e5c14136b634a43e965a419cc83373 |
| v174 | Akira and Kyoko designer notes and number captions on #59–60 (`build_bonus_card_designs_v174.py`) | Both notes, adjacent #58, Poster 1 and the return paths verified. | bfecb50d66c125b15a3f96b1d3efe7883e213c87715ea1ba25c5b68af5e03136 |
| v175 | Illustration bylines, card numbers and the Our Memories caption on #10–16, #25–26 and #29 (`build_bonus_card_illustrations_v175.py`) | All ten cards, neighboring #30 and return to View Bonuses verified. | 0be0a54a2b1a195be9d2eb2d5b9405b5fba80453add315b846b3b2d5bb18c3c8 |
| v176 | Concept titles, staff notes and card numbers on #01–09, plus the #07 trainee badge (`build_bonus_card_concepts_v176.py`) | All nine cards, neighboring #10 and return to View Bonuses verified. | d63b451b43f9a0c386d14d9543349aa356265b60d1a00f5339257f34bb6ac36f |
| v177 | Character notes, Pocket Justice lettering, Tiffany's name and number captions on #17–24 and #27–28 (`build_bonus_card_gallery_v177.py`) | All ten opened in DuckStation. Revised #18 and #24 and the return to View Bonuses passed on the final disc. | 87cda68b9dc5939062557e8d3b90f8bc4b8f3c7b83529a1e5efa11d9841a14a1 |
| v178 | Skill 99 menus, reports, stamps, second-term and year-end instructions, and result prompts (`build_exam_screens_v178.py`) | Term exam failure, retry and a controlled passing result verified. | c4b98a57c3b8b0ac1fe5e1fb91c70ed9ff71171be14ca1736778623c8e5fa6e2 |
| v179 | Solid lettering for the Bonus hub choices and inactive collection rows (`build_bonus_legibility_v179.py`) | All repainted labels and the Artwork viewer entry checked. | 357817319cb663982ee7359f60f2af6acef7ac9f179690fce115f878a9c9b8cc |
| v180 | Game System label spacing, shorter Guts values and Reset wording (`build_options_layout_v180.py`) | All revised labels, three starting Guts values, Player 1 Reset and Exit checked. | c6266bd4c47a39e414821ff0795aa28213bed1595641c1345c1922d04cdf56e2 |
| v181 | All 30 Fundamentals subject and result titles, and the Movement Basics instructions and commands (`build_fundamentals_v181.py`) | Movement Basics selector, lesson, green failure report and retry checked in DuckStation. | 7ebed2b26e109bafc8536c275a207c7069b1da7bc01f47c8fc07c0d7022ebb39 |
| v182 | Gravity Theory, Punching Power, Kicking Theory and Basics Review lesson text (`build_exam_one_v182.py`) | All four selector titles, Basics Review results and return, and Gravity Theory's successful crouch checked. | 2f80a4eaa18ee6eca03c4c6e710f863ceb77a7966d220bb7352b95cebb9eb131 |
| v183 | All five Fundamentals Exam 2 lessons and commands (`build_exam_two_v183.py`) | 3D Movement checked in DuckStation. All five lessons checked offline. | 9842bc5b0fc80ab0c9621c7d5abf83075a8d002d60749b7c138968c4d5de03b6 |
| v184 | All five Fundamentals Exam 3 lessons and commands (`build_exam_three_v184.py`) | Offense and Defense played in DuckStation. All five lessons checked offline. | ffab97682534db18395f137c9ef3011411ebe1b56bd7149201add7a39ad3c015 |
| v185 | All five Fundamentals Exam 4 lessons and commands (`build_exam_four_v185.py`) | Progress Check played in DuckStation. All five lessons checked offline. | ad89f8a24f011eba6b400a44de868c174bc7829246f5cee641c50c9f57dc229b |
| v186 | All five Fundamentals Exam 5 lessons and active commands (`build_exam_five_v186.py`) | Guts Counter Mastery and One Hit to Victory played in DuckStation, including both two-line cues. All five lessons checked offline. | 6ac6a02dc98f6a97c089678c19b1d61e8cbdea1abd45f24f6caaa35d6512701f |
| v187 | All five Fundamentals Exam 6 review drills and the Hayato counter (`build_exam_six_v187.py`) | NO (offline readback only; synthetic-copy layout QA was seen) | 2f528a657dde4616f3cbd60137ab4effd9b0b67946bcaeca79bc8f34023a1aeb |
| v188 | Skill 99 branch popup labels (`skill99_popup_labels.py`) | Seen on fresh boot. | 64aee857406921f1d5bc50c5384f7dd3ee47124597325396fcda7bcbfc6a959e |
| v190 | Player Select prompts: Ready OK ?, controller/START, lineup, play again, shuffle, Yes/No (`charselect_prompts_v190.py`; v189 was superseded) | Ready OK ? seen in League match preview; rest unseen. | 7fb846f695716ad18a73ac3a903b3d448690be7fdd9a2c541d17e61056deae8b |
| v191 | TOURNAMENT and LEAGUE headers, blank PLAYER SELECT gap (`charselect_headers_v191.py`) | Seen on fresh boot. | 54009cb6adb6acb11ef7669b5ed18d4ab2ab22c16b0ebd823a6d5d7095c84227 |

Rebuild/extend: `JG2_MASTER=<sha of previous BIN> JG2_VERSION=NNN PYTHONPATH=tools python tools/<builder>.py <previous BIN> <NEW folder> [--accelerator build-tools/practice_lz.dll] --original <original disc BIN>` (new folder every time; builders enforce the exact master). New painter jobs go in the matching `tools/hud_*.py` / `endings_v156.py` / `editcm_v159.py`; translations in `translations/*.json` (English only).

Prefer comparing regenerated sectors against the existing QA image to avoid making a second full disc image. The user has authorized ongoing removal of redundant verification BINs in the Codex workspace after a full SHA-256 match to a retained build and a check for save-state or playtest references. Keep the copy at its documented path.

## Testing rules that cost time when ignored
- Close DuckStation when a test is done. Launch with `-batch -state N <cue>`; a state records its disc path (retarget with `tools/state_retarget.py`).
- New fight HUD art only shows when walking from slot 3 (Mode Select); states made after the HUD loads keep the old art in VRAM.
- Character select needs one extra C before Start, then hold Start 0.6 s.

## Next work (priority order)
1. Merge v187 into the v191 line (see the top block). Queue 014 covers the remaining items: second-term HUD counters and Edit-mode UI. All 60 collectible faces have localized captions, with original title logos and some illustrated lettering still visible. The four Posters occupy separate entries at the end of `DAT2/CARD.BIZ` and still need a text review. J-Bank's live balance UI needs a working PocketStation connection.
2. Use the Videos checkpoint for wider ending QA as needed. Also view CLOSE WIN!, HEAL, the move-list screens (013), the other name labels (003 follow-up) and the first-hit popup (008).
3. Queue 008: remaining CEFT1 strips (愛と友情のツープラトン, フィニッシュ必殺), CEFT3 copy of the banners and Training text; 007; 015 (certificate, school songs).
4. Keep `docs/INVENTORY.md` current: re-run `tools/inventory_sweep.py` on each new build.

Tools added recently: `inventory_sweep.py`, `ed_pages.py`, `endings_v156.py`, `editcm_v159.py`, `hud_v155/v157/v160.py`, `state_patch.py`, `state_retarget.py`, `vram_from_state.py` (+ the builders above).

---

## Build chain (each step takes the exact previous BIN as master, checks size 663216960 + SHA, writes to a NEW output folder)
1. `repo/tools/build_dialogue_v136.py` (from v46 base, dialogue + bundle mirroring) - spec: `make_dialogue_spec_v47.py` -> `repo/assets/dialogue_spec.json`
2. `build_images_v137.py` (v135 image labels on v136 output)
3. `build_tweak_v138.py` (tutorial heading colour)
4. v139: hand-rewrote 509 lines the fitter had mangled; squeeze is now whole-word-safe (dialogue rebuilt)
5. `build_images_v140.py` + `minigame_pages_v140.py`: minigame title cards, taglines, rules pages
6. `build_images_v141.py` + `band_text_v141.py`: Solo Play opening narration (OP01 band text)
7. `build_images_v142.py` + `label_jobs_v142.py`: AISYOU compatibility labels and HERE.TIZ "Hold on" text
Env var `JG2_MASTER` overrides the expected master SHA. Image jobs only let named rectangles change (`replace_pixels`) and audit sector ownership.

## Key discoveries (read these)
1. The game loads April/June/Aug/Sep/Nov story from `DAT2/MGG04/06/08/09/11.BZZ` bundles (5 school scripts each), not the loose `MGGmmS.BIZ`. Every build must also write patched scripts into the bundle slots (done since v131).
2. Name tokens (codes 2000-2009) print the player's name at runtime: wrapper reserves 7 cells for each (`NAME_CODES` in make_dialogue_spec_v47.py).
3. The game crops baked label sprites to the width of the ORIGINAL Japanese text; English must fit that width (`fit_w` in `repo/tools/img_label.py`).
4. DuckStation keyboard keys were added to the REAL settings.ini (backup: settings.ini.bak-before-keyboard): Enter=Start, C=Circle(confirm), X=Cross, arrows. The game window loses focus, so click the window margin before each key; hold keys ~0.2 s; Start must be pressed twice with a pause on the title.
5. Do NOT call the computer-use `open_application` for DuckStation after launching it: it starts a second copy. Launch once with Start-Process; bring forward with `work\fg.ps1`.
6. pip install was blocked by the safety classifier (tried capstone); do not work around it.
7. Bitmap font: A-Z, digits, space ! ' , - . / ? only; <=20 cells per line, <=4 lines. Style guide: `repo/TRANSLATION_STYLE.md`.


Per-version history (v143-v154 notes, prompt-hunt research, fight HUD details): `docs/archive/HANDOFF_history_v143-v154.md`.
