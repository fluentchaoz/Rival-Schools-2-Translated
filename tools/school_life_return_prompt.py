"""Install the English School Life return confirmation on a verified master."""

import argparse
import json
import struct
from pathlib import Path

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import audit_catalog, require_catalog
from options_v162 import encode
from practice_disc_v30 import Disc, compress, decode, file_sha, sha

PLAIN = 'DAT1/MGTIT.BIN'
COMPRESSED = 'DAT1/MGTIT.BIZ'
PROMPT_START = 0x30
PROMPT_END = 0x64
PROMPT_HASH = '64ee6917850032d2b9af2c1c32c10348d8f81b1b04ec836f09958000d7c76ca1'


def replace_prompt(raw):
    if sha(raw[PROMPT_START:PROMPT_END]) != PROMPT_HASH:
        raise ValueError('Unexpected School Life confirmation strings')
    question = encode('Return~to~menu?~')
    choices = encode('Yes~No~')
    # Keep both counts, the question terminator and the four-cell Yes/No split.
    result = bytearray(raw)
    struct.pack_into('<16H', result, PROMPT_START + 2, *question)
    struct.pack_into('<7H', result, 0x56, *choices)
    return bytes(result)


def prepare(source):
    plain = source.record(PLAIN)
    stored = source.record(COMPRESSED)
    raw, _ = decode(stored)
    compressed, _ = compress(replace_prompt(raw), stored)
    replacements = {PLAIN: replace_prompt(plain), COMPRESSED: compressed}
    bindings = audit_catalog(source, replacements)['mismatches']
    if bindings:
        executable = bytearray(source.record('SLPS_021.20'))
        for entry in bindings:
            if entry['path'] != COMPRESSED or entry['expected'] != stored[:4].hex():
                raise ValueError('Unexpected master catalog mismatch')
            offset = entry['signature_offset']
            executable[offset:offset + 4] = compressed[:4]
        replacements['SLPS_021.20'] = bytes(executable)
    require_catalog(source, replacements)
    return replacements


def build(master, output, expected_sha):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != expected_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    replacements = prepare(source)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-return-menu.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    if file_sha(master) != expected_sha:
        raise ValueError('Master BIN changed during the build')
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n'
        '    INDEX 01 00:00:00\r\n'.encode('ascii')
    )
    report = {
        'master_sha256': expected_sha,
        'output_sha256': file_sha(target),
        'changed_records': list(replacements),
        'changed_sectors': changed,
    }
    (output / 'return-menu-report.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8'
    )
    print(f'{target.name}, {len(changed)} changed sectors, {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    args = parser.parse_args()
    build(args.master, args.output, args.master_sha)
