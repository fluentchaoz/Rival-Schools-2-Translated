"""Second-term exam HUD counters (DAT2/CEFT4.BIZ and CEFT6.BIZ, TIM 0x10800).

The rows read ①回目  N回. The cells are 16x8: 回 (120..127) is also the unit after each count, so it is cleared, and
目 (128..135) becomes TRY. A row then reads "① TRY  N".
"""
import argparse
import json
from pathlib import Path

import numpy as np

from build_practice_v30 import replace_pixels, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import audit_catalog, require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha

RECORDS = ('DAT2/CEFT4.BIZ', 'DAT2/CEFT6.BIZ')
TIM_OFFSET = 0x10800
KAI = (240, 120, 16, 8)
ME = (240, 128, 16, 8)
TRY = ('####.###..#..#', '.##..#..#.#..#', '.##..#..#..##.', '.##..###...##.', '.##..#.#...##.', '.##..#..#..##.')


def cell(px, rect):
    x, y, w, h = rect
    return px[y:y + h, x:x + w]


def patch_pixels(px):
    old = cell(px, ME).copy()
    fill = [int(np.bincount(row[row > 1], minlength=16).argmax()) for row in old[1:7]]
    mask = np.zeros(old.shape, bool)
    mask[1:7, 1:15] = [[c == '#' for c in line] for line in TRY]
    ring = np.zeros_like(mask)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ring |= np.roll(np.roll(mask, dy, 0), dx, 1)
    new = np.where(ring, 1, 0).astype(px.dtype)
    for row, value in enumerate(fill, 1):
        new[row][mask[row]] = value
    out = px.copy()
    cell(out, KAI)[:] = 0
    cell(out, ME)[:] = new
    return out, [KAI, ME]


def build(master, original_bin, output, master_sha, accelerator):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source, original = Disc(master), Disc(original_bin)
    require_catalog(source)
    replacements = {}
    for record in RECORDS:
        stored = source.record(record)
        before = decode(stored)[0]
        pixels = tim(before, TIM_OFFSET)['pixels']
        untouched = tim(decode(original.record(record))[0], TIM_OFFSET)['pixels']
        for rect in (KAI, ME):
            if not np.array_equal(cell(pixels, rect), cell(untouched, rect)):
                raise ValueError(f'{record}: unexpected counter cell')
        after = bytearray(before)
        replace_pixels(after, tim(bytes(after), TIM_OFFSET), *patch_pixels(pixels.copy()))
        replacements[record] = compress(bytes(after), stored, accelerator)[0]
    bindings = audit_catalog(source, replacements)['mismatches']
    if bindings:
        exe = bytearray(source.record('SLPS_021.20'))
        for row in bindings:
            if row['path'] not in RECORDS:
                raise ValueError('Unexpected loader mismatch')
            exe[row['signature_offset']:row['signature_offset'] + 4] = replacements[row['path']][:4]
        replacements['SLPS_021.20'] = bytes(exe)
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-exam-counter.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'records': list(RECORDS),
              'rectangles': [KAI, ME], 'signature_rebound': bool(bindings), 'changed_sectors': changed}
    (output / 'exam-counter-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}, signature rebound: {bool(bindings)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--accelerator', type=Path, default=None)
    args = parser.parse_args()
    build(args.master, args.original, args.output, args.master_sha, args.accelerator)
