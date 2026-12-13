"""School Life dialogue box: 12 px between letters instead of 20 (DAT1/MGAME.BIN).

The text routines place each 20x20 glyph sprite at x = base + column*20, computed as
`sll v,col,2; addu v,v,col; sll d,v,2`. Making the first shift 1 gives column*12. Only the screen-x sites change;
the matching lookups into the 20 px glyph cache keep *20.
The menu cursor tables move to the same grid.
"""
import argparse
import json
import struct
from pathlib import Path

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, file_sha

RECORD = 'DAT1/MGAME.BIN'
SITES = (0x1127c, 0x113c0, 0x114d8, 0x115f4, 0x11710, 0x118c8, 0x11a28, 0x11b88, 0x11ce8, 0x11dc4,  # message box
         0x13e48, 0x15aac, 0x15c68, 0x15f84, 0x16284,  # other text panels
         0x1a7d8, 0x1a974, 0x1ac08, 0x1adf0, 0x1afd8, 0x1b1c0)


def patch(data):
    out = bytearray(data)
    for at in SITES:
        first, add, last = struct.unpack_from('<III', out, at)
        # Skip over a load-delay filler if the compiler put one between the three instructions.
        rt, rd, shift = first >> 16 & 31, first >> 11 & 31, first >> 6 & 31
        if first >> 26 or first & 63 or shift != 2:
            raise ValueError(f'{at:#x}: not a *4 shift')
        window = struct.unpack_from('<6I', out, at + 4)
        adds = [w for w in window[:3] if w >> 26 == 0 and w & 63 == 33 and w >> 11 & 31 == rd
                and {w >> 21 & 31, w >> 16 & 31} == {rd, rt}]
        if not adds:
            raise ValueError(f'{at:#x}: no add of the column')
        struct.pack_into('<I', out, at, first - (1 << 6))
    patch_cursor(out)
    return bytes(out)


def patch_cursor(out):
    """The menu cursor has its own grid: (x, y) tables on base 84 or 24, a width table and two default widths."""
    for start, end, base in ((0x1d08, 0x1d38, 84), (0x1d40, 0x1e8c, 24)):
        for at in range(start, end, 4):
            x = struct.unpack_from('<H', out, at)[0]
            if (x - base) % 20 or not base <= x <= 424:
                raise ValueError(f'{at:#x}: unexpected cursor x {x}')
            struct.pack_into('<H', out, at, base + (x - base) // 20 * 12)
    widths = struct.unpack_from('<8H', out, 0x1eac)
    if widths != (40, 40, 200, 456, 120, 456, 60, 80):
        raise ValueError('unexpected cursor widths')
    struct.pack_into('<8H', out, 0x1eac, *(w if w == 456 else w * 3 // 5 for w in widths))   # 456 spans the whole box
    for at, old in ((0x16ef8, 400), (0x16f00, 200)):
        if struct.unpack_from('<I', out, at)[0] != 0x24020000 | old:
            raise ValueError(f'{at:#x}: unexpected default cursor width')
        struct.pack_into('<I', out, at, 0x24020000 | old * 3 // 5)


def build(master, output, master_sha):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    require_catalog(source)
    replacements = {RECORD: patch(source.record(RECORD))}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-dialogue-spacing.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'sites': [hex(s) for s in SITES],
              'changed_sectors': changed}
    (output / 'dialogue-spacing-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    args = parser.parse_args()
    build(args.master, args.output, args.master_sha)
