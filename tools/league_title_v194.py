"""Restore the banner `V` `S` cells and spell LEAGUE with free cells instead.

v191 repainted banner cells (4,1),(5,1),(6,1) as LE / AG / UE, but the League match preview and the Tournament bracket
draw `V S` from (4,1),(5,1) (it read `LEAG` in game). This build copies the original (4,1),(5,1) pixels back from the v190
BIN and spells LEAGUE as two three-letter cells, `LEA` in (6,1) and `GUE` in (2,1) (ー, used only by the old League and
Tournament titles). Cells (0,0) 勝 and (4,0) 戦 must stay: Versus/Team Battle titles and the Tournament bracket's 優勝 use them.
The League title string in PLSEL3 (0x46c) becomes cells (6,1),(2,1).
Runs on the exact v193 BIN with the v190 BIN as the pixel source.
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
RECORDS = tuple(f'DAT2/SELP{index}.BIZ' for index in range(1, 6))
STYLE_CELLS = ((1, 0), (2, 0), (3, 0), (1, 1), (3, 1))  # TO UR NA ME NT painted in v191: style source only
RESTORE = ((4, 1), (5, 1))
CELLS = (((6, 1), 'LEA'), ((2, 1), 'GUE'))
LEAGUE_OLD = bytes([3, 4, 1, 5, 1, 6, 1])
LEAGUE_NEW = bytes([2, 6, 1, 2, 1, 0, 0])


def cells(raw_new, raw_old, font):
    new, old = tim(raw_new, TIM_OFFSET), tim(raw_old, TIM_OFFSET)
    pixels = new['pixels'].copy()
    fill, _ = learn_union(pixels, [banner_rect(c) for c in STYLE_CELLS])
    style = (clean_fill(fill, {0, 1}), [1] * 32)
    rects = []
    for cell in RESTORE:
        x, y, w, h = banner_rect(cell)
        pixels[y:y + h, x:x + w] = old['pixels'][y:y + h, x:x + w]
        rects.append((x, y, w, h))
    for cell, text in CELLS:
        rect = banner_rect(cell)
        core = np.zeros((32, 32), dtype=bool)
        for index, letter in enumerate(text):
            core |= place(render_mask(letter, 9, 22, font=str(font), stretch=True), 32, 32, 'left', 2 + index * 10)
        pixels = paint(pixels, rect, core, 1, style, shadow=(2, 2, 13))
        rects.append(rect)
    changed = bytearray(raw_new)
    replace_pixels(changed, new, pixels, rects)
    return bytes(changed)


def build(master, source_old, output, master_sha, font):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    src, old = Disc(master), Disc(source_old)
    replacements = {}
    for record in RECORDS:
        stored = src.record(record)
        raw, _ = decode(stored)
        old_raw, _ = decode(old.record(record))
        encoded, _ = compress(cells(raw, old_raw, font), stored)
        if encoded[:4] != stored[:4]:
            raise ValueError(f'Loader signature changed for {record}')
        replacements[record] = encoded
    overlay = src.record('DAT1/PLSEL3.BIN')
    if overlay.count(LEAGUE_OLD) != 1:
        raise ValueError('League title string not found exactly once')
    replacements['DAT1/PLSEL3.BIN'] = overlay.replace(LEAGUE_OLD, LEAGUE_NEW)
    require_catalog(src, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-league-title.bin'
    changed = install_records(src, target, replacements)
    verify_disc(src, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed}
    (output / 'league-title-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(replacements)} records, {len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('source_old', type=Path, help='v190 BIN holding the original (4..6,1) cells')
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    parser.add_argument('--font', type=Path, default=Path('C:/Windows/Fonts/arialbd.ttf'))
    args = parser.parse_args()
    build(args.master, args.source_old, args.output, args.master_sha, args.font)
