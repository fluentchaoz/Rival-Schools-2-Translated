"""English WINNER label for the Tournament bracket (replaces the Japanese 優 and 勝 sprites).

The bracket (PLSEL4) draws the two kanji beside the trophy as two 32x32 sprites from the banner page (texpage 832):
  left  (PLSEL4 0x6a4c/0x6a54): u=72, v=224  (the 優 sprite under the cell grid)
  right (PLSEL4 0x6b68/0x6b6c): u=0,  v=0    (cell (0,0) 勝, also used by Versus/Team Battle titles)
v195 leaves both original pixel blocks alone and repoints the sprites at cells this overlay does not use:
  left  -> cell (7,2) (old レ), u=224 v=64, painted `WIN`
  right -> cell (0,1) (old 利), u=0 v=32, painted `NER`
The right sprite has no spare register for v, so `sb r0,21(r22)` becomes `sb r2,21(r22)`; r2 holds the x position 288,
whose low byte is 0x20 = 32 = row 1. Only the SELP4 atlas is repainted (PLSEL4 is paired with SELP4).
Runs on the exact v194 BIN.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from build_practice_v30 import replace_pixels, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from charselect_v145 import banner_rect, clean_fill, learn_union, paint, place, render_mask
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha

TIM_OFFSET = 0x17800
RECORD = 'DAT2/SELP4.BIZ'
OVERLAY = 'DAT1/PLSEL4.BIN'
STYLE_CELLS = ((1, 0), (2, 0), (3, 0), (1, 1), (3, 1))  # TO UR NA ME NT from v191: style source only
# (cell, ((letter, width, x offset), ...)): a narrow I between wide W and N keeps WIN readable
CELLS = (
    ((7, 2), (('W', 11, 1), ('I', 4, 13), ('N', 10, 19))),
    ((0, 1), (('N', 9, 2), ('E', 9, 12), ('R', 9, 22))),
)
CODE_PATCHES = (  # (offset, old, new)
    (0x6a4c, bytes.fromhex('48000224'), bytes.fromhex('e0000224')),  # addiu r2,r0,72  -> 224 (u of cell (7,2))
    (0x6a54, bytes.fromhex('e0000224'), bytes.fromhex('40000224')),  # addiu r2,r0,224 -> 64  (v of cell (7,2))
    (0x6b6c, bytes.fromhex('1500c0a2'), bytes.fromhex('1500c2a2')),  # sb r0,21(r22)   -> sb r2,21(r22) (r2=288 -> 32)
)


def paint_cells(raw, font):
    t = tim(raw, TIM_OFFSET)
    pixels = t['pixels'].copy()
    fill, _ = learn_union(pixels, [banner_rect(c) for c in STYLE_CELLS])
    style = (clean_fill(fill, {0, 1}), [1] * 32)
    rects = []
    for cell, letters in CELLS:
        rect = banner_rect(cell)
        core = np.zeros((32, 32), dtype=bool)
        for letter, width, offset in letters:
            core |= place(render_mask(letter, width, 22, font=str(font), stretch=True), 32, 32, 'left', offset)
        pixels = paint(pixels, rect, core, 1, style, shadow=(2, 2, 13))
        rects.append(rect)
    changed = bytearray(raw)
    replace_pixels(changed, t, pixels, rects)
    return bytes(changed)


def patch_overlay(overlay):
    out = bytearray(overlay)
    for offset, old, new in CODE_PATCHES:
        if bytes(out[offset:offset + 4]) != old:
            raise ValueError(f'Unexpected code at {offset:#x}: {bytes(out[offset:offset + 4]).hex()}')
        out[offset:offset + 4] = new
    return bytes(out)


def build(master, output, master_sha, font):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    src = Disc(master)
    stored = src.record(RECORD)
    raw, _ = decode(stored)
    encoded, _ = compress(paint_cells(raw, font), stored)
    if encoded[:4] != stored[:4]:
        raise ValueError(f'Loader signature changed for {RECORD}')
    replacements = {RECORD: encoded, OVERLAY: patch_overlay(src.record(OVERLAY))}
    require_catalog(src, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-bracket-winner.bin'
    changed = install_records(src, target, replacements)
    verify_disc(src, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed}
    (output / 'bracket-winner-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(replacements)} records, {len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    parser.add_argument('--font', type=Path, default=Path('C:/Windows/Fonts/arialbd.ttf'))
    args = parser.parse_args()
    build(args.master, args.output, args.master_sha, args.font)
