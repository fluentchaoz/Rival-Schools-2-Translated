"""English for the forced-shutdown notice shown if the game thinks the console is modified. Runs on the exact v218 BIN.

The notice is one NUL-terminated Shift-JIS string (58 bytes, lines split by 0x0A), stored in three overlays and once
more inside the compressed DAT1/MGTIT.BIZ. English uses full-width letters so the same text drawing handles it.
"""

import argparse
import json
from pathlib import Path

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from loading_card_art_v207 import encode
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha

PLAIN = {'DAT1/MODESEL.BIN': 0x8A44, 'DAT1/KOUBAI2.BIN': 0x1531C, 'DAT1/MGTIT.BIN': 0x9E18}
PACKED, PACKED_AT = 'DAT1/MGTIT.BIZ', 0x9E18
JAPANESE = '強制終了しました。\n本体が改造されている\nおそれがあります。'.encode('cp932')
ENGLISH = 'ＳＴＯＰＰＥＤ．\nＣＯＮＳＯＬＥ　ＩＳ\nＭＯＤＩＦＩＥＤ？'.encode('cp932')


def patch(data, at):
    if data[at:at + len(JAPANESE)] != JAPANESE or len(ENGLISH) > len(JAPANESE):
        raise ValueError(f'Unexpected notice at {at:#x}')
    result = bytearray(data)
    result[at:at + len(JAPANESE)] = ENGLISH.ljust(len(JAPANESE), b'\0')
    return bytes(result)


def build(master, output, master_sha, accelerator):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    replacements = {name: patch(source.record(name), at) for name, at in PLAIN.items()}
    stored = source.record(PACKED)
    replacements[PACKED], method = encode(stored, patch(decode(stored)[0], PACKED_AT), accelerator)
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-shutdown-notice.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed,
              'packed_method': method, 'notice': ENGLISH.decode('cp932')}
    (output / 'shutdown-notice-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, {method}, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    parser.add_argument('--accelerator', type=Path, default=Path('C:/Users/Fluent/JG2-Project/build-tools/practice_lz.dll'))
    args = parser.parse_args()
    build(args.master, args.output, args.master_sha, args.accelerator)
