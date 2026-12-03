# Savestates and fast triggers (playtesting)

States are DuckStation files `%LOCALAPPDATA%\DuckStation\savestates\SLPM-86750_<slot>.sav` (copies in `C:\Users\Fluent\JG2-Project\work\states\`). They are not committed. Slots 1 and 2 are the user's older states: do not overwrite them. Use slots 3 and up.

Load one at launch (about 10 s to the scene, instead of about 3 minutes from boot):

```powershell
Start-Process "$env:LOCALAPPDATA\Programs\DuckStation\duckstation-qt-x64-ReleaseLTCG.exe" -ArgumentList @('-batch','-state','9','"<path to the build>.cue"')
```

Then `work/fg2.ps1` and click the left margin as usual. The window opens windowed with a menu bar (F11 for fullscreen). In-game: F4 selects the next slot, F2 saves, F1 loads.

| Slot | Scene | Made on | Notes |
|---|---|---|---|
| 3 | Mode Select, cursor on SCHOOL LIFE | v155 | Down, then C for Solo Play |
| 4 | Solo Play character select, Batsu + Hinata chosen | v155 | press C once, then hold Start 0.6 s |
| 5 | NOW LOADING card (Japanese "ただいまロード中…") right before fight 1 | v155 | art is loaded from the disc after this point: shows new art on a new build |
| 6 | Fight 1, round 1, timer about 67 | v155 | VRAM already holds the HUD art of the build that made it |
| 7, 8 | same fight, timer about 58 and 36 | v155 | used to find the timer; otherwise redundant |
| 8 | (since 2026-11-28) Options screen, made on a fresh v161 boot | v161 | RAM source for the string-table work; the old fight state is in work/states |
| 9 | Fight 1 with the timer set to 1 (made by `tools/state_patch.py`) | v155 | round ends in about 8 s with TIME UP, then PERFECT! and the "SWAP LEAD ?" prompt (checked) |

## Solo Play chapter headings

The local chapter build keeps `chapter-one-before-display.sav` in `work/v186-solo-chapters-qa`. It was captured from the completed Batsu/Hinata opening narration before the game loaded the first title texture. The heading appears shortly after loading this checkpoint. `chapter-one-on-screen.sav` is for inspecting the already-loaded pixels and draw packet.

## Batsu ending and epilogue replay

The local QA states are in `C:\Users\Fluent\Documents\Codex\2026-11-29\le\work\ending-qa`. They were made with the isolated DuckStation 0.1-12777 profile. Keep the states and the disc images outside Git.

| State | Build | Use |
|---|---|---|
| `v165-batsu-video-menu.sav` | v165 | Videos list with Batsu ED1 highlighted. Confirm for `ED02.BIZ`. Press Down once and confirm for `EDB02.BIZ`. Both selections were tested. |
| `v165-chapter-seven.sav` | v165 | Post-round screen after Gan, just before Raizo loads. The battle assist in the isolated QA profile can shorten the remaining round. |
| `v165-batsu-ending.sav` / `v165-batsu-epilogue.sav` | v165 | Already inside the scene, useful for inspecting the displayed v165 assets. |
| `v167-batsu-video-menu.sav` | v167 | Batsu ED1 selected, with Batsu ED2 immediately below. Loads the pilot assets from disc. |
| `v168-ending-video-menu.sav` | v168 | 39 ending and epilogue replays unlocked in the isolated state. Batsu ED1 selected, with Hinata ED1 three rows below. |
| `v169-bonus-hub.sav` | v169 QA4 | Bonus hub with 39 Videos replays unlocked. Use for Videos and replay QA. |
| `v169-bonus-mode-select-qa5.sav` / `v169-bonus-mode-select-qa5-2200points.sav` | v169 QA5 | School Life 2 selected. Navigate to Bonus → Go to Store to load the current overlay. The second state supplies 2,200 test points. |
| `v170-bonus-collection-qa3.sav` | v170 QA3 | School Life 2 selected. Navigate to Bonus → Bonuses Bought. One card, four posters, the soundtrack, 39 videos, and PocketStation are enabled in the QA state. |
| `v171-viewers-unlocked.sav` | v171 QA4 | Cold-boot Mode Select with School Life 2 selected. Navigate to Bonus → Bonuses Bought for Cards, Posters, Artwork, and PocketStation. |
| `v172-all-cards.sav` | v172 | Mode Select with the full 60/60 collection. Go to Bonus → Bonuses Bought → Cards → View Cards. |
| `v172-card-grid-page1.sav`, `v172-card-grid-page3.sav`, `v172-card-grid-page4.sav` | v172 | Card grid with card 01, 31 or 46 selected. L1 and R1 change pages. Circle loads the selected face from disc. Cross closes the face. |
| `v173-final-all-cards.sav`, `v173-final-card-grid-page4.sav`, `v173-final-card-grid-51.sav`, `v173-final-card-grid-56.sav` | v173 final | 60/60 Mode Select and page-four grid checkpoints with card 46, 51 or 56 selected. From card 56, move right three times to select card 59. |
| `v174-all-cards.sav`, `v174-card-grid-56.sav` | v174 | 60/60 Mode Select and page-four grid on card 56. Both were retargeted from the final v173 checkpoints. |
| `v175-all-cards.sav`, `v175-card-grid-base.sav` | v175 | 60/60 Mode Select and page-one grid with card 01 selected. The grid can be patched to start at any card. |
| `v176-all-cards.sav`, `v176-card-grid-base.sav`, `v176-card-grid-06.sav` | v176 | 60/60 Mode Select and page-one grid checkpoints for cards 01 and 06. |
| `v177b-all-cards.sav`, `v177b-card-grid-base.sav`, `v177b-card-grid-18.sav`, `v177b-card-grid-24.sav`, `v177b-card-grid-27.sav` | v177 | 60/60 Mode Select, grid base and page-two checkpoints for the three rows of the final batch. |
| `v178-mode-select.sav`, `v178-first-term-instructions.sav`, `v178-second-term-report.sav`, `v178-second-term-pass-qa.sav` | v178 | Entry before Skill 99 loads, first-term introduction, natural second-term failure and controlled passing report. |
| `v179-mode-select.sav` | v179 | Mode Select before Bonus loads. The QA profile has 60/60 cards and seven unlocked Artwork pages. |
| `v180-mode-select.sav` | v180 | Mode Select before the Options overlay loads. Open Options → System to verify the two-column layout. |
| `v181-mode-select.sav` | v181 | Mode Select before Skill 99 loads. Pick the second branch in the Player Select popup, then Review the Basics → Exam 1 → Drill 1. |
| `v182-mode-select.sav` | v182 | Mode Select before Skill 99 loads. In Review the Basics select any of the five Exam 1 drills. |
| `v183-mode-select.sav` | v183 | Mode Select before Skill 99 loads. In Review the Basics choose Exam 2, then drill 2 for the split-line 3D Movement lesson. |
| `v184-mode-select.sav` | v184 | Mode Select before Skill 99 loads. In Review the Basics choose Exam 3, then drill 5 for Offense and Defense. |
| `v185-mode-select.sav` | v185 | Mode Select before Skill 99 loads. In Review the Basics choose Exam 4, then drill 5 for Progress Check. |
| `v186-mode-select.sav` | v186 | Mode Select before Skill 99 loads. In Review the Basics choose Exam 5, then drill 4 or 5 for the two-line counter prompt. |
| `v165-mode-select.sav` / `v166-mode-select.sav` | v165 / v166 | School Life 2 highlighted. Use Mode Select → Options → System to load the current build's help resources. |
| `v166-game-system.sav` | v166 | Game System open on TECH Normal. Useful for reproducing the v166 layout. |

`v165-batsu-video-menu.sav` has SHA-256 `f140f0f3027e4dfadc19be84ab5cece1624298d96796854ff0605d79a92cd74f`. It holds the Videos menu in RAM so both scenes load their assets from disc on demand. Retarget a copy and confirm the CUE path in the DuckStation log before testing a new ending build. A state captured inside a scene already contains the old assets.

To rebuild the replay fixture, set bits 1 and 2 of PS1 RAM byte `0x801f5b10` in a copy of the v165 Mode Select state. It was originally zero. This enables Batsu ED1 and ED2 in the Bonus menu without playing the story. In this specific state use `python tools/state_patch.py <mode-select.sav> <qa-copy.sav> 0x1f7573=0x06`. Go to Bonus → Bonuses Bought → Videos. The unlock mask and replay indices are read in `DAT1/KOUBAI2.BIN` at `0x800a6510` and `0x800a3424` respectively. This was a test-only change to a state loaded with a copied memory card.

For the v168 fixture, write `b6 6d db b6 6d db 5a 0d 00` at the same data offset in a copy of the Videos state, then retarget the CUE. These bits select the non-credit entries of type 0 or 1 from the menu's `(replay id, type)` table. The fixture SHA-256 is `0821a31da00406563ae9fb6f08d666c37c91e60acd8b490fa1c90d3489f9796b`.

The v169 QA4 Bonus hub state has SHA-256 `f53a9e14b2c684de3b48dafb9972332815248734659883170abb270b9dd87f1b`. Press Down once and confirm Bonuses Bought. In View Bonuses, Videos is three rows below Cards. The final v169 build has the same Videos code and textures as QA4.

Use Mode Select when testing a changed Store overlay. The Bonus hub can keep the prior Store overlay in RAM after the recorded CUE path has been updated. The QA5 Mode Select state has SHA-256 `0e46c2f7602b07e856bcff3accb7ad851715d48d30f323bc2509e7dc5822e166`. Its funded copy has SHA-256 `3546f02141aca956ce632fddeae00156bc8c02e034efc6c2cf486292f6dd62c7`. Set data-frame offset `0x1f7567` through `0x1f756a` to `98 08 00 00` to reproduce the 2,200-point fixture. The states use an isolated copy of the memory card.

The v170 collection state has SHA-256 `9f87497f33d3b3af4cffd6aeb6830ffa2a9db4c71d4022fa0c9b1602d6d1191d`. To reproduce it, retarget the zero-point v169 Mode Select state and use `state_patch.py` with `0x1f756b=0x01 0x1f7585=0x7f`. These two bytes enable card 01 and the bonus categories. The replay bits were already set in the v169 state. Start from Mode Select for any new Bonus texture or overlay build.

The v171 collection state has SHA-256 `284770b1d2cab6ed26678fa7fede1c54f737afcd7b89d1e107f70bc100566257`. It starts from `v171-cold-mode-select.sav` with `0x1f756b=0x01 0x1f7573=0xb6 0x1f7585=0x7f`. The QA state has card 01, four posters, and seven artwork pages. Mode Select already holds the shared gallery atlas in VRAM. Boot the target disc from scratch when changing that atlas. The PocketStation instructions and card faces load on demand after entering their viewers.

The v172 all-cards state has SHA-256 `6294d908dbdf871e6fab52420b920bfd431d33edbc57cb3572b5713861d430d4`. Retarget a copy of `v171-viewers-unlocked.sav` and set data offsets `0x1f756b` through `0x1f7572` to `ff ff ff ff ff ff ff 0f`. The grid states were captured before opening a face. Retarget one of these to test a new card face and confirm the CUE path in the DuckStation log. Use the Mode Select state when replacing the grid overlay itself.

To start a copied `v177b-card-grid-base.sav` on a specific card, use `state_patch.py` to set `0x1e9a81` to the zero-based page and `0x1e9a84` to the zero-based slot on that page. For card number `n`, these are `(n - 1) // 15` and `(n - 1) % 15`. The page and cursor changes were verified on pages 1 and 2. This applies to a state saved in the card grid before a face is open. Retarget to the disc being tested first, check the highlight, then open the face with Circle.

## Solo Play costume-caption checkpoint (2026-12-03)

The local checkpoint is at C:/Users/Fluent/Documents/Codex/2026-12-02/ric/work/costume-caption-qa/all-outfits-character-select.sav. Its SHA-256 is `9e58c83a838c45582a7dc31918e8bccb55afbd3f555fabf5696e939d481c3453`. It opens at Solo Play lead selection with all four Bonus Store costumes owned. Highlight Hinata, Natsu, Tiffany, or Kyoko and press Start. This state already contains the roster atlas. To test changes to the atlas, enter Solo Play from a Mode Select checkpoint.

To reproduce the purchases on an isolated memory card, retarget a Mode Select state to the roster-caption build and set data-frame offsets `0x1f7567` and `0x1f7568` in a copy to `0f 27` (9,999 points). Buy rows 03–05 at 3,000 points each. Capture a second state and set those same two bytes in a copy to `b8 0b` (3,000 points). Buy row 06, return to Mode Select, and enter Solo Play.

## Forcing events by patching a state
`python tools/state_patch.py <src.sav> <dst.sav> <data_offset>=<byte>` uses Python 3.14. Offsets are relative to the decompressed machine-data frame. RAM starts at data offset `0x1a63` in the checked QA states. Verify this offset against a recognizable code sequence before using it on another state format.

In the copied v178 second-term report state, set `0x1f3465=0x00` to rerun the result calculation and `0x1f3487=0x08` to supply an eight-block attempt. The game computes grade B and displays both the small PASS badge and the large red stamp. The fixture tests result presentation with the isolated memory card. Start from Mode Select when changing exam assets.

- The round timer seconds are at PS1 address `0x8009d29c` (`0x9ecff` in the checked states). Set to 1 for a quick TIME UP. The original diff tracked values 67 → 59 → 36.
- The fighter HP low bytes at `0x801efa02` and `0x801efe02` were checked against v155 battle snapshots. The v165 battle assist set the first to 200, the second to 0 and the timer to 0 each frame only while the CDEMO overlay entry at `0x800a2000` was `0x800a2874`. The assist ran on the emulator's test profile with the v165 disc intact. Disable it for regular play.

## Caveats
- A state taken after the HUD art was uploaded keeps the OLD art in VRAM. To see new art, use slot 5 (before the load) or make a new state on the new build. **A state records the path of the disc it was made on and loading it can switch the emulator back to that disc.** So `-state N` with another build's cue may silently run the OLD build (found 2026-11-27 when a test disc kept playing the original narration). Retarget first with `python tools/state_retarget.py <src.sav> <dst.sav> <old cue path> <new cue path>` (same length; v155 -> v156 is). The earlier note that slot 3 "reloads on v156" was wrong: it had run the v155 disc. States made at the character select (slot 4 and later) also already hold the scene data that was preloaded then (the opening narration is loaded during character select), so they cannot show a changed OP01; use slot 3 and walk through.
- The in-app cheat route did not work (the Cheats menu stayed disabled even with `EnableCheats` set); patching the state file is the reliable way.
- Slot, timer address and offsets are specific to SLPM-86750 / the memory layout of the fight scene; re-find them for other scenes.

## Which states show new art (checked 2026-11-28)
- The disc path stored in a state IS used when it can be opened (DuckStation falls back to the command-line disc only if it cannot open it, and says so on screen). Retarget with `tools/state_retarget.py` and it loads that build. If a build changes an executable catalog signature, use a checkpoint made with the new executable or update the saved RAM catalog entry to the verified on-disc value. Retargeting the disc path alone leaves that entry stale even in a Mode Select state.
- BUT a state made after the fight HUD has loaded (slots 4, 5, 6, 7, 8, 9 and anything saved in a fight) keeps the OLD HUD art in VRAM: the new CEFT1 art never appears from them. To see new HUD art, load slot 3 (Mode Select) and walk (Down, C, C, C, C, hold Start 0.6 s, about 80 s to the fight). Slot 9 (timer = 1) is only good for checking things that were already loaded, such as prompts and banners from the same build.
