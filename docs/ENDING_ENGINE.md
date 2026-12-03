# Ending and epilogue text

The game pairs `DAT2/EDnn.BIZ` ending dialogue with `DAT1/ENDnn.BIN`. The 22 epilogue assets `DAT2/EDBnn.BIZ` share `DAT1/END00.BIN`, whose pointer table at 0x54 selects a script for each character. Seven narration assets reuse a script and its English copy. Batsu's pilot shipped in v167. v168 extends the same renderer changes to the full set.

## Drawing order

The overlays load at 0x800a2000. Ending dialogue uses several script entry points per scene. Some callers set the script address several instructions before the call. ED24 jumps to a shared parser call. Read the original scripts in call order to reconstruct the Japanese panels and speaker changes.

A panel begins with a two-word visual cue and first reveal delay. `(cell, count)` pairs draw a run of consecutive cells. `0xfffd` skips one destination column, `0xfffe` starts a new row, `0xfffc` advances to the next panel and `0xffff` ends the script before its final hold word.

For cell `n`, the source page is `n // 160`, x is `(n % 16) * 16` and y is `((n % 160) // 16) * 24`. The original renderer places 16×24 sprites at `x = 64 + col * 17`, `y = 324 + row * 36`. The builder makes one guarded instruction edit per overlay to use a 16-pixel horizontal pitch so English strokes meet across adjacent sprites.

## Editing and verifying

Edit `translations/ending_panels_en.json`. Each entry is a list of panels in native order. Dialogue entries carry a speaker label and text. Narrator lines, sound effects and transition captions take a single text field. The builder fits each panel to its available rows and paints with the original palette. It updates the sprite runs and preserves cue, delay, skip, newline and termination commands.

1. Run `tools/build_ending_layout_v167.py <exact v166 BIN> <new folder> --original <original BIN>` to reproduce the Batsu pilot.
2. Run the same command with the exact v167 BIN and `--all` for v168. It verifies that Batsu's texture records and script ranges still match the pilot.
3. Check the per-asset previews and `ending-layout-report.json`. The builder verifies native sprite readback, compression bounds and stream lengths, catalog bindings, sector ownership and EDC/ECC. Run `tools/inventory_sweep.py` on the completed BIN.
4. Replay from Videos before the scene loads. See `SAVESTATES.md` and `PLAYTEST_LIST.md` for tested scenes.

`Top Boss` follows the repo's existing Gedo terminology. ED24 uses Nagare, the swimmer whom Shoma addresses, following the spelling in the Pool Club translation. The English uses short readable speaker labels in place of some Japanese role labels. The Videos list and footer use a separate menu text system.
