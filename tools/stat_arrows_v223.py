"""School Life stat-change arrows: move them clear of the English text (DAT1/MGAME.BIN).

The arrow sprite (48x24) is drawn at x = 84 + table[stat]. The nine entries were sized to the Japanese stat names,
whose messages leave two blank cells for it; the English "ATTACK UP!!" has none, so the arrow covered "UP"/"DOWN".
All arrows now share one column just right of the longest line. That is the entrance exam's (MGK04: name, the 4 blank
cells the Japanese layout left, "INCREASED!!"), 19 cells of 12 px and drawn about 14 px further right than the
16-cell training lines ("POTENTIAL DOWN!!"). Both message kinds read the same table.
"""
import argparse
import json
import struct
from pathlib import Path

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, file_sha

RECORD = 'DAT1/MGAME.BIN'
TABLE = 0x21d4
OLD = (88, 88, 68, 68, 108, 108, 88, 88, 68)   # ATTACK DEFENSE STAMINA GUTS POTENTIAL SPEED PUNCH KICK INT
NEW = 246


def patch(data):
    out = bytearray(data)
    if struct.unpack_from('<9H', out, TABLE) != OLD:
        raise ValueError('unexpected arrow table')
    struct.pack_into('<9H', out, TABLE, *([NEW] * 9))
    return bytes(out)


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
    target = output / 'justice-gakuen2-stat-arrows.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'arrow_offset': NEW,
              'changed_sectors': changed}
    (output / 'stat-arrows-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    args = parser.parse_args()
    build(args.master, args.output, args.master_sha)
