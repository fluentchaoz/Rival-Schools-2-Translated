# 011 Ending (ED01-24) and epilogue (EDB01-25) narration text

**Needs:** none for the build; emulator for the final check
**Claimed by:** Claude (2026-11-27)
**Priority:** high
**Verify:** offline (rendered page), then a savestate or one ending in game
**Source:** `DAT2/ED01-ED24.BIZ` 512x256 text page at 0x4000 (ED24: 256x168); `DAT2/EDB01-EDB25.BIZ` 512x256 at 0x5f800. See `docs/INVENTORY.md` rows 1-2.

## Result, 2026-11-30

v167 fixed Batsu ED1 and ED2, with representative panels observed in fullscreen DuckStation from the Videos checkpoint. v168 rebuilt all 23 ending dialogue and 22 epilogue assets, including seven narration aliases. The build replayed all 430 asset panels offline and passed the disc audit with 876 catalog bindings. Both versions rebuilt to the same SHA-256 in fresh folders.

Hinata ED1 and ED2 loaded on v168 and returned to Videos. The observed dialogue and narration read in order with complete lines. Other characters and story-triggered routes still need in-game coverage. The Videos menu names and footer are tracked in 014. See `docs/ENDING_ENGINE.md` for the current builder and `docs/SAVESTATES.md` for the replay fixture.

## Earlier investigation

## Problem
The ending and epilogue narration are baked Japanese images, about 49 pages, one set per ending. Same kind of image as OP01, which is done (v144).

## Findings 2026-11-27
- 45 pages, not 49: ED01-16, 18-24 (23) and EDB01-14, 17, 18, 20-25 (22). Widths vary: 512, 768 or 1024 px for most ED pages (ED02 is 1024x256), 256 px wide for ED21-24 and several EDB. Height 256 px = 10 bands of 24 px.
- Volume: about 10,400 Japanese characters in total (`python repo/tools/ed_pages.py stats`), roughly 6-7k English words. ED pages are character dialogue (about 250-540 chars each); EDB pages are short narration (about 130-220 chars each).
- Layout: in ED01 each 24 px band reads left half then right half as one continuous line (32 glyphs across 512 px), unlike OP01 where a row is a band pair inside one 256 px column. The last bands of a page are often half width. The game most likely crops each line to the original ink width, as in OP01, but this is NOT confirmed for ED/EDB: it needs one ending seen in game before building all pages. The data before the text TIM (first 0x4000 bytes) is a script (`pQES` header), not yet decoded.
- Tooling: `tools/ed_pages.py dump` writes stacked page images to `work/hud/pages_NN.png`; `stats` prints size and volume.
- Suggested order: EDB first (short narrator text, 22 pages), then ED. Translate to `translations/endings_en.json` (one entry per page), then fit lines to the per-band width limits (ink width of the original right half) and rebuild with the surgical LZ patch (as v143).

## Progress 2026-11-27: epilogues (EDB) built as v156, NOT yet seen in game
- Layout confirmed from the pixels: EDB pages use the same pair-of-bands rows as OP01. One paragraph per page, read column 0 rows 0-4 then column 1 (e.g. EDB13 ends "...今度は、" in column 0 and "自分が力になる番なのだ…" in column 1). 22 EDB pages, 15 unique texts (EDB20=01, 21=04, 22=07, 23=24=10, 17=11, 25=13).
- Translations (draft, my reading of the baked text) in `translations/endings_en.json`. `tools/endings_v156.py` wraps each paragraph into the usable rows (rows whose left band had ink; width = 256 + original right-band ink - 3) at the largest font that fits (17 down to 12 px; EDB13/14/18 end up at 12-13 px) and letters it with the page's own grey palette (palette index 1 or 15 is black depending on the page; the OP01 mapping would have inverted the peak white).
- `tools/build_endings_v156.py` builds on exact v155: each page is patched surgically against its original stream, with the new `equalize_size` option in `surgical_lz_v143.py` that pads the re-encoded region to the original token and byte count so everything after it keeps its original byte offset. Per-page output size is no longer checked against the file's own maximum (shipped files decode pages of over a million words); page-crossing blocks are informational (originals have 84-154).
- NOT verified: nothing has been seen in game. Risks: (1) the row cropping/stretch for EDB is assumed to match OP01; (2) the re-encoded streams. Check by viewing one ending/epilogue; if the screen goes black, fall back to v155 and re-check the stream.
- Still to do: the ED01-24 dialogue pages (about 10,000 characters; widths 512/768/1024 need their own slot logic), after the EDB result is confirmed.

## Notes
Technique: `tools/band_text_v141.py` + `build_images_v143.py` (see "FIXED in v143/v144" in `docs/archive/HANDOFF_history_v143-v154.md`: rows are pairs of 24 px bands, the game stretches about 1.3x and crops the right band to the original ink width; `surgical_lz_v143.py` for streams that do not follow the page schedule). Steps: read each page's Japanese from the sheet, write the English into `translations/` (JSON; no Japanese dumps committed), run the band painter per file, rebuild in one batch, check the rendered pages offline, then play one ending.

## Result

On v165, Solo Play as Batsu with Hinata reached the English `EDB02.BIZ` epilogue after Chapter Seven. The test profile shortened the fights. The native Videos menu then replayed Batsu ED1 (`ED02.BIZ`) and ED2 (`EDB02.BIZ`) from the v165 disc. ED1 shows fragments out of order and cut letters. ED2 has cut letters and large gaps within lines. The reusable Videos checkpoint tests both scenes without running the fights again. See `docs/SAVESTATES.md` for the path and the two QA-only unlock bits.

Keep this task open. Decode the draw command sequence in END00 and END02 and validate Batsu's two pages from the replay checkpoint before applying changes to the other 43 pages.

## Attempt to see an epilogue (2026-11-27, failed)
Tried a throwaway test disc (`work/mk_test_disc.py`) with EDB05 written into the OP01 slot (catalog signature rebound) and started Solo Play from a retargeted Mode Select state: the game stopped on the character-select screen (HOLD ON!) and never showed a scene, so the epilogue scene cannot be played through the narration slot. Endings are reached only by finishing the story. The ED/EDB layout is therefore still unconfirmed in game. Ideas: find which resource id the game requests at the end of a story and patch the savestate RAM to request it; or clear a story (long).

## Progress 2026-11-28: ED dialogue pages built as v158 (unverified)
- Reading rule found in the overlay code (see `docs/ENDING_ENGINE.md`): every page is ONE continuous character stream read column by column (16 glyphs per 24-px band, bands top to bottom in a 256-px column, then the next column). Earlier "band-major" reading of ED pages was wrong; split into 256-px columns and they read cleanly.
- `translations/endings_ed_en.json`: 23 ED pages (ED01-16, 18-24), drafted from the baked Japanese. Speaker changes are unmarked in the source, so lines run on; stray name headers (e.g. "バツ雫恭介ひなた") were dropped; ED12 starts with a mispronounced Sun Yat-sen / Xinhai Revolution lesson (kept as a joke of Gan's studying). Names follow `charselect_v145.py`; "Top Boss" for 総番長.
- `tools/endings_v156.py` generalized (any number of 256-px columns, trailing single band, clipping); `tools/build_endings_v158.py` builds on exact v157 with `JG2_MASTER`. Built `1-KEEP/v158-CURRENT-play-this` (SHA-256 `7da50d74...adfa`): all 22 EDB + 23 ED pages + v157 HUD/HEAL.
- NOT verified in game. Risks as before (row cropping and stream loading for ED/EDB). First thing to check when an ending is reached: text readable and complete, no black screen, no wrong speaker flow. Fine-tuning (font size 12-17 px, line breaks) comes from that look.
