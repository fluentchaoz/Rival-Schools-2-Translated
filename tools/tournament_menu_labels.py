"""Make the Mode Select Tournament row and card tab easier to read."""

import argparse
import json
from pathlib import Path

import numpy as np

from build_practice_layout_v34 import GLYPHS
from build_practice_v30 import replace_pixels, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha, sha

RECORD = 'DAT2/MENU.BIZ'
TIM_OFFSET = 0x22800
LABEL = 'TOURNAMENT'
JOBS = (
    ((889, 185, 92, 20), 12, 7,
     'fa93d16b6bcd0084c7f75d338c716898a280fbb1132db759f55456788ebbac43'),
    ((313, 181, 94, 24), 1, 3,
     '9de6111ba117600efd60d11baafc6da3e0a2eecb5544d2efd282b897bcef0aa0'),
)


def label_mask():
    letters = []
    for letter in LABEL:
        glyph = np.array([[bit == '1' for bit in row] for row in GLYPHS[letter]])
        letters.append(glyph.repeat(2, axis=0).repeat((1, 2, 1, 2, 1), axis=1))
    mask = np.zeros((14, 89), dtype=bool)
    for column, glyph in enumerate(letters):
        x = column * 9
        mask[:, x:x + 7] = glyph
    return mask


def replace_labels(raw):
    texture = tim(raw, TIM_OFFSET)
    if (texture['mode'], texture['width'], texture['height']) != (0, 1280, 256):
        raise ValueError('Unexpected Mode Select texture')
    pixels = texture['pixels'].copy()
    mask = label_mask()
    h, w = mask.shape
    for (x, y, width, height), ink, shade, expected in JOBS:
        region = pixels[y:y + height, x:x + width]
        if sha(region.tobytes()) != expected:
            raise ValueError(f'Unexpected Tournament label at {(x, y)}')
        region.fill(0)
        left = (width - w - 1) // 2
        top = (height - h - 1) // 2
        region[top + 1:top + h + 1, left + 1:left + w + 1][mask] = shade
        region[top:top + h, left:left + w][mask] = ink
    changed = bytearray(raw)
    replace_pixels(changed, texture, pixels, [box for box, _, _, _ in JOBS])
    return bytes(changed)


def build(master, output, master_sha):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    stored = source.record(RECORD)
    raw, _ = decode(stored)
    encoded, compression = compress(replace_labels(raw), stored)
    replacements = {RECORD: encoded}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-tournament-labels.bin'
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
        'record': RECORD,
        'rectangles': [box for box, _, _, _ in JOBS],
        'compression': compression,
        'changed_sectors': changed,
    }
    (output / 'tournament-labels-report.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8'
    )
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    args = parser.parse_args()
    build(args.master, args.output, args.master_sha)
