"""Give the Game System labels and player columns room on the native grid."""

import argparse
import json
import os
import struct
from pathlib import Path

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from options_v162 import BASE, encode
from practice_disc_v30 import Disc, file_sha, sha


MASTER = '357817319cb663982ee7359f60f2af6acef7ac9f179690fce115f878a9c9b8cc'
OVERLAY = 'DAT1/NEWOPT.BIN'
OVERLAY_SHA = '95fd0784f509ba117c6c993f9cd7f36c9e663a291d4549cc390158dbadc7ad31'
STRINGS = (
    (0x0C84, 'DEFAULT', 'RESET'),
    (0x0D1C, '5~START', '5~BARS'),
    (0x0D20, '9~START', '9~BARS'),
    (0x0D24, '0~START', '0~BARS'),
)


def glyph_record(label):
    codes = encode(label)
    return struct.pack(f'<{len(codes) + 1}H', len(codes), *codes)


def patch_layout(overlay):
    if sha(overlay) != OVERLAY_SHA:
        raise ValueError('Unexpected Options overlay')
    patched = bytearray(overlay)
    # Rows are (column, row, color, string index) in the 24-column glyph grid.
    # Move the first player heading and the five setting names left one cell.
    for offset in (0x104, *range(0x10C, 0x120, 4)):
        patched[offset] -= 1
    for pointer, old, new in STRINGS:
        offset = struct.unpack_from('<I', overlay, pointer)[0] - BASE
        original = glyph_record(old)
        converted = glyph_record(new)
        end = offset + len(original)
        if overlay[offset:end] != original or len(converted) > len(original):
            raise ValueError(f'Unexpected string at {pointer:#x}')
        patched[offset:end] = converted.ljust(len(original), b'\0')
    return bytes(patched)


def build(master, output):
    if os.environ.get('JG2_MASTER', MASTER).lower() != MASTER:
        raise ValueError('JG2_MASTER must identify v179')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v179 BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    require_catalog(source)
    replacements = {OVERLAY: patch_layout(source.record(OVERLAY))}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-v180.bin'
    changed = install_records(source, target, replacements)
    catalog = verify_disc(source, target, replacements, changed)
    if file_sha(master) != MASTER:
        raise ValueError('Master changed during the build')
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii')
    )
    report = dict(master_sha256=MASTER, output_sha256=file_sha(target),
                  changed_sectors=changed, catalog_entries=catalog['bound_entries'],
                  native_gameplay='pending')
    (output / 'options-layout-report.json').write_text(json.dumps(report, indent=2) + '\n',
                                                       encoding='utf-8')
    print(f'v180 {report["output_sha256"]}, {len(changed)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build(args.master, args.output)
