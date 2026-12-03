"""Install the remaining English roster captions in the five character-select atlases."""

import argparse
import json
from pathlib import Path

from build_practice_v30 import replace_pixels, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from charselect_v145 import BOLD, paint, place, render_mask
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha, sha

TIM_OFFSET = 0x17800
RECORDS = tuple(f'DAT2/SELP{index}.BIZ' for index in range(1, 6))
CAPTIONS = (
    ('RAN', (928, 96, 48, 16), '8b53f7b5336597906709186c8574bc7a69e8927b841e077f840170ed13c0b072'),
    ('NAGARE', (880, 96, 48, 16), 'f17a71a623c914d98211b72487beca36851641cf41df0843c20f5e2be7a48840'),
    ('AKIRA 2', (608, 64, 48, 16), '2a28131020061cbe3657e349e64be83bfb6d83adf8e91548debf332ea7866bfa'),
)


def replace_captions(raw, font):
    texture = tim(raw, TIM_OFFSET)
    if (texture['mode'], texture['width'], texture['height']) != (0, 1024, 256):
        raise ValueError('Unexpected selection atlas')
    pixels = texture['pixels']
    for name, box, expected in CAPTIONS:
        x, y, width, height = box
        if sha(pixels[y:y + height, x:x + width].tobytes()) != expected:
            raise ValueError(f'Unexpected source caption for {name}')
        ink = place(render_mask(name, width - 4, 9, font=str(font)), width, height)
        pixels = paint(pixels, box, ink, 1, ([14] * height, [2] * height))
    changed = bytearray(raw)
    replace_pixels(changed, texture, pixels, [box for _, box, _ in CAPTIONS])
    return bytes(changed)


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
        encoded, compression = compress(replace_captions(raw, font), stored)
        if encoded[:4] != stored[:4]:
            raise ValueError(f'Loader signature changed for {record}')
        replacements[record] = encoded
        profiles[record] = compression
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-roster-captions.bin'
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
        'captions': {name: box for name, box, _ in CAPTIONS},
        'compression': profiles,
        'changed_sectors': changed,
    }
    (output / 'roster-captions-report.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8'
    )
    print(f'{len(replacements)} atlases, {len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    parser.add_argument('--font', type=Path, default=Path(BOLD))
    args = parser.parse_args()
    build(args.master, args.output, args.master_sha, args.font)
