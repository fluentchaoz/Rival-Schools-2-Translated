"""Fix Records autosave spacing on the verified v163 BIN."""

import argparse
import json
from pathlib import Path

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, file_sha


MASTER = 'dea8529d63909ad24566b5dee4f7cdb6f0e371fdc1c815ffa8fdd4c739bdfef6'
EXECUTABLE = 'SLPS_021.20'
EDITS = (
    # Records draws AUTO at column 2 and used to start SAVE at column 5.
    (0x7A75C, b'\x05\x08\x07\x2c', b'\x06\x08\x07\x2c', 'SAVE column'),
    # Move the status clear of AUTOSAVE. ON has an extra column of right alignment.
    (0xD904, b'\x09\x00\x24\x26', b'\x0b\x00\x24\x26', 'ON/OFF base column'),
    (0xD928, b'\x06\x00\x06\x24', b'\x08\x00\x06\x24', 'Selected label color width'),
    (0x7A764, b'\x03\x03\x0a\x04', b'\x03\x03\x0c\x04', 'Autosave selection bar width'),
    (0xDEA0, b'\x09\x00\x04\x24', b'\x0b\x00\x04\x24', 'Card check column'),
    (0xEC6C, b'\x06\x00\x04\x24', b'\x05\x00\x04\x24', 'Overwrite prompt column'),
)


def patch_executable(before):
    after = bytearray(before)
    for offset, expected, replacement, field in EDITS:
        end = offset + len(expected)
        if before[offset:end] != expected:
            raise ValueError(f'{field} differs from the verified v163 layout')
        after[offset:end] = replacement

    expected_changes = {
        offset + index
        for offset, expected, replacement, _ in EDITS
        for index, (old, new) in enumerate(zip(expected, replacement, strict=True))
        if old != new
    }
    actual_changes = {
        index for index, (old, new) in enumerate(zip(before, after, strict=True)) if old != new
    }
    if actual_changes != expected_changes:
        raise ValueError('Unexpected executable changes')
    return bytes(after)


def build(master, output):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact verified v163 BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')

    source = Disc(master)
    require_catalog(source)
    replacements = {EXECUTABLE: patch_executable(source.record(EXECUTABLE))}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-v164.bin'
    changed_sectors = install_records(source, target, replacements)
    catalog = verify_disc(source, target, replacements, changed_sectors)
    if file_sha(master) != MASTER:
        raise ValueError('Master BIN changed during the build')

    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii')
    )
    report = {
        'master_sha256': MASTER,
        'output_sha256': file_sha(target),
        'changed_sectors': changed_sectors,
        'catalog_entries': catalog['bound_entries'],
        'native_gameplay': 'pending',
    }
    (output / 'autosave-v164-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'v164 {report["output_sha256"]}, {len(changed_sectors)} changed sectors')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build(args.master, args.output)
