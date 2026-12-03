"""Replace striped Bonus menu lettering with solid-color glyphs."""

import argparse
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation

from build_bonus_text_v169 import BOLD, VIDEOS_ART, encoded_art
from build_bonus_categories_v170 import HUB
from build_practice_v30 import replace_pixels, rgb_palette, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from img_label import text_mask
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha


MASTER = 'c4b98a57c3b8b0ac1fe5e1fb91c70ed9ff71171be14ca1736778623c8e5fa6e2'
HUB_ROWS = (
    ((0, 0, 256, 34), 'GO TO STORE', 144),
    ((0, 40, 256, 34), 'BONUSES BOUGHT', 238),
    ((0, 80, 256, 34), 'BACK TO MODE MENU', 238),
)
CATEGORY_ROWS = (
    ((0, 48, 199, 20), 'CARDS', 72),
    ((0, 72, 199, 19), 'POSTERS', 85),
    ((0, 96, 140, 19), 'CD', 27),
    ((0, 120, 199, 20), 'VIDEOS', 77),
    ((0, 144, 199, 20), 'ARTWORK', 104),
    ((0, 168, 199, 20), 'POCKETSTATION', 167),
    ((143, 96, 38, 20), 'BACK', 38),
)


def paint(raw, offset, geometry, rows, fill, edge, max_size, preview_clut):
    texture = tim(raw, offset)
    if (texture['width'], texture['height'], texture['mode']) != (*geometry, 0):
        raise ValueError('Unexpected Bonus label atlas geometry')
    pixels = texture['pixels'].copy()
    for (x, y, width, height), label, ink_width in rows:
        letters = text_mask(label, ink_width, height, BOLD, pad=2, max_size=max_size)
        outline = binary_dilation(letters)
        cell = pixels[y:y + height, x:x + width]
        cell[:] = 0
        ink = cell[:, :ink_width]
        ink[outline] = edge
        ink[letters] = fill
    painted = bytearray(raw)
    replace_pixels(painted, texture, pixels, [rect for rect, _, _ in rows])
    preview = Image.fromarray(rgb_palette(texture, preview_clut)[pixels])
    return bytes(painted), preview


def build(master, output, accelerator):
    if os.environ.get('JG2_MASTER', MASTER).lower() != MASTER:
        raise ValueError('JG2_MASTER must identify v178')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v178 BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    require_catalog(source)

    replacements, profiles, previews = {}, {}, {}
    jobs = (
        (HUB, 0x3C800, (256, 256), HUB_ROWS, 12, 2, 31, 0),
        (VIDEOS_ART, 0, (1024, 256), CATEGORY_ROWS, 13, 3, 21, 6),
    )
    for name, *job in jobs:
        stored = source.record(name)
        painted, previews[name] = paint(decode(stored)[0], *job)
        replacements[name], profiles[name] = encoded_art(stored, painted, accelerator, fit_tail=True)
        print(f'{name} texture readback passed', flush=True)

    require_catalog(source, replacements)
    output.mkdir(parents=True)
    for name, preview in previews.items():
        preview.save(output / (Path(name).stem + '-preview.png'))
    target = output / 'justice-gakuen2-v179.bin'
    changed = install_records(source, target, replacements)
    catalog = verify_disc(source, target, replacements, changed)
    if file_sha(master) != MASTER:
        raise ValueError('Master changed during the build')
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii')
    )
    report = dict(master_sha256=MASTER, output_sha256=file_sha(target), records=profiles,
                  catalog_entries=catalog['bound_entries'], changed_sectors=changed,
                  native_gameplay='pending')
    (output / 'bonus-legibility-report.json').write_text(json.dumps(report, indent=2) + '\n',
                                                        encoding='utf-8')
    print(f'v179 {report["output_sha256"]}, {len(changed)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator)
