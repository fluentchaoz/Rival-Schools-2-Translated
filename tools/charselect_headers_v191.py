"""Install English TOURNAMENT / LEAGUE header cells and a true blank gap in the PLAYER SELECT banner.

The character-select overlays (DAT1/PLSEL1..5.BIN) draw their banners from 32x32 cells of the SELP text atlas
(DAT2/SELP1..5.BIZ, TIM 0x17800, banner page x=256). PLSEL4 spells Tournament as ト ー ナ メ ン ト 戦 and PLSEL3
spells League as リ ー グ 戦. The ナ, メ, ン, リ and グ cells are used only by those two strings, and the V812 cells
are unused, so those eight cells are repainted as two-letter English cells and both strings are rewritten.
The PLAYER SELECT banner used cell (0,0) (勝) as its gap; it now uses the blank cell (7,1).
"""

import argparse
import json
from pathlib import Path

import numpy as np

from build_practice_v30 import replace_pixels, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from charselect_v145 import BANNER_NEW, banner_rect, clean_fill, learn_union, paint, place, render_mask
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha, sha

TIM_OFFSET = 0x17800
RECORDS = tuple(f'DAT2/SELP{index}.BIZ' for index in range(1, 6))
STYLE_CELLS = ((1, 0), (2, 0), (3, 0), (4, 0), (1, 1), (3, 1))
CELLS = (
    ((1, 0), 'TO'), ((2, 0), 'UR'), ((3, 0), 'NA'), ((1, 1), 'ME'), ((3, 1), 'NT'),
    ((4, 1), 'LE'), ((5, 1), 'AG'), ((6, 1), 'UE'),
)
BLANK = (7, 1)
TOURNAMENT_OLD = bytes([7, 0, 3, 2, 1, 1, 0, 2, 0, 3, 0, 0, 3, 4, 0])
TOURNAMENT_NEW = bytes([5, 1, 0, 2, 0, 3, 0, 1, 1, 3, 1]) + bytes(4)
LEAGUE_OLD = bytes([4, 1, 1, 2, 1, 3, 1, 4, 0])
LEAGUE_NEW = bytes([3, 4, 1, 5, 1, 6, 1]) + bytes(2)
BANNER_SPACED = bytes([7, 1, 2, 2, 2, 3, 2, 7, 1, 4, 2, 5, 2, 6, 2])
OVERLAYS = {
    'DAT1/PLSEL1.BIN': ((BANNER_NEW[:15], BANNER_SPACED),),
    'DAT1/PLSEL3.BIN': ((LEAGUE_OLD, LEAGUE_NEW), (BANNER_NEW[:15], BANNER_SPACED)),
    'DAT1/PLSEL4.BIN': ((TOURNAMENT_OLD, TOURNAMENT_NEW), (BANNER_NEW[:15], BANNER_SPACED)),
}



def replace_cells(raw, font):
    texture = tim(raw, TIM_OFFSET)
    if (texture['mode'], texture['width'], texture['height']) != (0, 1024, 256):
        raise ValueError('Unexpected selection atlas')
    pixels = texture['pixels']
    fill, _ = learn_union(pixels, [banner_rect(cell) for cell in STYLE_CELLS])
    style = (clean_fill(fill, {0, 1}), [1] * 32)
    rects = []
    for cell, text in CELLS:
        rect = banner_rect(cell)
        core = np.zeros((32, 32), dtype=bool)
        for index, letter in enumerate(text):
            core |= place(render_mask(letter, 13, 22, font=str(font), stretch=True), 32, 32, 'left', 2 + index * 15)
        pixels = paint(pixels, rect, core, 1, style, shadow=(2, 2, 13))
        rects.append(rect)
    rect = banner_rect(BLANK)
    pixels = paint(pixels, rect, np.zeros((32, 32), dtype=bool), 0, ([0] * 32, [0] * 32))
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
    profiles = {}
    for record in RECORDS:
        stored = source.record(record)
        raw, _ = decode(stored)
        encoded, compression = compress(replace_cells(raw, font), stored)
        if encoded[:4] != stored[:4]:
            raise ValueError(f'Loader signature changed for {record}')
        replacements[record] = encoded
        profiles[record] = compression
    for record, edits in OVERLAYS.items():
        replacements[record] = patch_overlay(source.record(record), edits)
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-charselect-headers.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    if file_sha(master) != master_sha:
        raise ValueError('Master BIN changed during the build')
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n'
        '    INDEX 01 00:00:00\r\n'.encode('ascii')
    )
    report = {
        'master_sha256': master_sha,
        'output_sha256': file_sha(target),
        'cells': {text: cell for cell, text in CELLS},
        'blank_cell': BLANK,
        'overlays': list(OVERLAYS),
        'compression': profiles,
        'changed_sectors': changed,
    }
    (output / 'charselect-headers-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(replacements)} records, {len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    parser.add_argument('--font', type=Path, default=Path('C:/Windows/Fonts/arialbd.ttf'))
    args = parser.parse_args()
    build(args.master, args.output, args.master_sha, args.font)
