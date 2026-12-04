"""English `SELECT = BACK` (League and Tournament player select) and `HOW MANY TEAMS?` (League setup).

* `SELECTボタン = BACK` is a 16-entry list of 8x16 cells on the SELP banner page (page 1 of TIM 0x17800), the same small
  Latin font the SELECT/BACK letters already use. PLSEL3 holds it at 0x4a4, PLSEL4 at 0x474. The katakana ボタン and the
  `=` gap are replaced by existing Latin/blank cells: ` SELECT = BACK  `.
* The League table's `勝` / `敗` headers are 16x16 cells at (672,96) and (688,96) of the same atlas (drawn cyan by CLUT 3);
  they become W and L.
* `何組参加しますか` is the 8-cell string at PLSEL3 0x491 on the 20x20 block of page 0 of the same atlas, cells
  (6..9,5) and (7..10,1). Those eight cells are repainted with two capital letters each: HO, W_, MA, NY, _T, EA, MS, ?.
Runs on the exact v192 BIN (Exam 6 merged). Touches DAT2/SELP1..5.BIZ, DAT1/PLSEL3.BIN and DAT1/PLSEL4.BIN.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from build_practice_v30 import replace_pixels, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from charselect_v145 import learn_union, paint, place, render_mask
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha

TIM_OFFSET = 0x17800
RECORDS = tuple(f'DAT2/SELP{index}.BIZ' for index in range(1, 6))
# (col,row) of 20x20 cells on page 0 and the two letters painted into each
CELLS = (((6, 5), 'HO'), ((7, 5), 'W '), ((8, 5), 'MA'), ((9, 5), 'NY'),
         ((7, 1), ' T'), ((8, 1), 'EA'), ((9, 1), 'MS'), ((10, 1), '?'))
STYLE = ((0, 8), (1, 8), (2, 8), (3, 8), (4, 8))  # 臨海合宿所: style source only
# small 16x16 table-header cells (cyan via CLUT 3 on the League table): 勝 and 敗 sit right of 組
SMALL = (((672, 96, 16, 16), 'W'), ((688, 96, 16, 16), 'L'))
SMALL_STYLE = ((656, 96, 16, 16), (672, 96, 16, 16), (688, 96, 16, 16))
S, E, L, C, T, SP, EQ, B, A, K = (13, 1), (17, 0), (6, 1), (15, 0), (14, 1), (0, 4), (8, 4), (14, 0), (13, 0), (5, 1)
SELECT_OLD = bytes([13, 1, 17, 0, 6, 1, 17, 0, 15, 0, 14, 1, 12, 7, 4, 5, 13, 6, 0, 4, 8, 4, 0, 4, 14, 0, 13, 0, 15, 0, 5, 1])
SELECT_NEW = bytes(v for cell in (SP, S, E, L, E, C, T, SP, EQ, SP, B, A, C, K, SP, SP) for v in cell)
OVERLAYS = {'DAT1/PLSEL3.BIN': ((SELECT_OLD, SELECT_NEW),), 'DAT1/PLSEL4.BIN': ((SELECT_OLD, SELECT_NEW),)}


def cell_rect(cell):
    return (cell[0] * 20, cell[1] * 20, 20, 20)


def replace_cells(raw, font):
    texture = tim(raw, TIM_OFFSET)
    if (texture['mode'], texture['width'], texture['height']) != (0, 1024, 256):
        raise ValueError('Unexpected selection atlas')
    pixels = texture['pixels']
    fill, outline = learn_union(pixels, [cell_rect(c) for c in STYLE])
    rects = []
    for cell, text in CELLS:
        core = np.zeros((20, 20), dtype=bool)
        for index, letter in enumerate(text):
            if letter == ' ':
                continue
            core |= place(render_mask(letter, 8, 14, stretch=True, font=str(font)), 20, 20, 'left', 1 + index * 10)
        pixels = paint(pixels, cell_rect(cell), core, 1, (fill, outline))
        rects.append(cell_rect(cell))
    small_fill, small_outline = learn_union(pixels, list(SMALL_STYLE))
    for rect, letter in SMALL:
        core = place(render_mask(letter, 11, 11, stretch=False, font=str(font)), 16, 16)
        pixels = paint(pixels, rect, core, 1, (small_fill, small_outline))
        rects.append(rect)
    changed = bytearray(raw)
    replace_pixels(changed, texture, pixels, rects)
    return bytes(changed)


def patch_overlay(raw, edits):
    result = bytearray(raw)
    for old, new in edits:
        if len(old) != len(new) or raw.count(old) != 1:
            raise ValueError('Overlay string not found exactly once')
        at = raw.index(old)
        result[at:at + len(old)] = new
    return bytes(result)


def build(master, output, master_sha, font):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    replacements = {}
    for record in RECORDS:
        stored = source.record(record)
        raw, _ = decode(stored)
        encoded, _ = compress(replace_cells(raw, font), stored)
        if encoded[:4] != stored[:4]:
            raise ValueError(f'Loader signature changed for {record}')
        replacements[record] = encoded
    for record, edits in OVERLAYS.items():
        replacements[record] = patch_overlay(source.record(record), edits)
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-league-prompts.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed}
    (output / 'league-prompts-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(replacements)} records, {len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    parser.add_argument('--font', type=Path, default=Path('C:/Windows/Fonts/arialbd.ttf'))
    args = parser.parse_args()
    build(args.master, args.output, args.master_sha, args.font)
