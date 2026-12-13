"""Import repainted school-song backdrops (DAT2/KOUKA0n.BIZ, 512x480 8-bit TIM at 0x0).

Each job is N=PNG (0 Taiyo, 1 Gorin, 3 Gedo), prepared like a loading card: equal to the exported original except
where repainted. The lyric sheet at 0x3c800 is left alone.
"""

import argparse
import json
from pathlib import Path

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from loading_card_art_v207 import encode, paint
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha


def build(master, output, master_sha, jobs, accelerator):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    replacements, report_jobs = {}, {}
    for number, png in jobs.items():
        name = f'DAT2/KOUKA0{number}.BIZ'
        stored = source.record(name)
        painted, count, box = paint(decode(stored)[0], png)
        replacements[name], method = encode(stored, painted, accelerator)
        report_jobs[name] = {'picture_sha256': file_sha(png), 'pixels': count, 'box': box, 'method': method}
        print(f'{name}: {count} pixels in {box}, {method}')
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-school-art.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed,
              'records': report_jobs}
    (output / 'school-art-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('art', nargs='+', help='N=picture.png')
    parser.add_argument('--master-sha', required=True)
    parser.add_argument('--accelerator', type=Path, required=True, help='practice_lz.dll')
    args = parser.parse_args()
    jobs = {int(k): Path(v) for k, v in (item.split('=', 1) for item in args.art)}
    build(args.master, args.output, args.master_sha, jobs, args.accelerator)
