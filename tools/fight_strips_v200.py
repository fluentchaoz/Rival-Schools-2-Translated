"""English finishing-move strips on the CEFT1 announcer sheet (DAT2/CEFT1.BIZ TIM 0x10800, 768x256, 8-bit).

Two strips sit at the right of the FIN ISH banner, drawn in the brush gradient with a red outline:
  (576,112,128,31)  愛と友情のツープラトン over a pink bar  -> FRIENDSHIP TEAM-UP (the bar is kept)
  (576,144,132,16)  フィニッシュ必殺                         -> FINISHING MOVE
The style (fill gradient, ring, shadow) is learnt from the ORIGINAL strips, the same way as the other HUD jobs. Runs on
the exact v199 BIN; the current sheet is the base, so every earlier job stays.
"""

import argparse
import json
import os
import shutil
from pathlib import Path

import numpy as np

from build_practice_v30 import replace_pixels, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from hud_v150 import render_cell
from native_resource_catalog import audit_catalog, require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha

RECORD = 'DAT2/CEFT1.BIZ'
TIM_OFFSET = 0x10800
TEAM = (576, 112, 128, 31)
FINISH = (576, 144, 132, 16)
TEAM_TEXT, FINISH_TEXT = ('FRIENDSHIP', 'TEAM-UP'), 'FINISHING MOVE'
TEAM_LINES = ((576, 111, 128, 16), (576, 127, 128, 16))


def bar_layer(original, rect):
    """The pink bar behind the top strip as a solid rectangle: rows where the left edge column holds the bar index."""
    x, y, w, h = rect
    cell = original[y:y + h, x:x + w]
    edge = cell[:, 1:4].ravel()
    pink = int(np.bincount(edge[edge != 0], minlength=256).argmax())
    rows = np.nonzero((cell == pink).sum(axis=1) >= 12)[0]
    bar = np.zeros_like(cell)
    bar[rows.min():rows.max() + 1, :] = pink
    return bar, pink


def patch_pixels(current, original):
    out = current.copy()
    styles = [TEAM]
    out = render_cell(out, FINISH_TEXT, FINISH, styles, src=original, text_h=14, gap=1, shear=0.12, outline=0,
                      shadow=(1, 1), align='center', variation=b'Bold')
    x, y, w, h = TEAM
    scratch = np.zeros_like(original)
    for line, rect in zip(TEAM_TEXT, TEAM_LINES):
        scratch = render_cell(scratch, line, rect, styles, src=original, text_h=15, gap=1, shear=0.12, outline=0,
                              shadow=(1, 1), align='center', variation=b'Bold')
    bar, _ = bar_layer(original, TEAM)
    text = scratch[y:y + h, x:x + w]
    out[y:y + h, x:x + w] = np.where(text != 0, text, bar)
    return out, [TEAM, FINISH]


def build(master, original_bin, output, master_sha, accelerator):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source, original = Disc(master), Disc(original_bin)
    require_catalog(source)
    stored = source.record(RECORD)
    before = decode(stored)[0]
    base = tim(before, TIM_OFFSET)['pixels'].copy()
    style = tim(decode(original.record(RECORD))[0], TIM_OFFSET)['pixels'].copy()
    pixels, rects = patch_pixels(base, style)
    after = bytearray(before)
    replace_pixels(after, tim(bytes(after), TIM_OFFSET), pixels, rects)
    encoded, _ = compress(bytes(after), stored, accelerator)
    replacements = {RECORD: encoded}
    # The disc locator keeps the first four bytes of each stream; rewrite them in the executable if they moved.
    bindings = audit_catalog(source, replacements)['mismatches']
    if bindings:
        exe = bytearray(source.record('SLPS_021.20'))
        for row in bindings:
            if row['path'] != RECORD:
                raise ValueError('Unexpected loader mismatch')
            exe[row['signature_offset']:row['signature_offset'] + 4] = encoded[:4]
        replacements['SLPS_021.20'] = bytes(exe)
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-fight-strips.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'rectangles': rects,
              'texts': [' '.join(TEAM_TEXT), FINISH_TEXT], 'signature_rebound': bool(bindings), 'changed_sectors': changed}
    (output / 'fight-strips-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}, signature rebound: {bool(bindings)}')


def preview(master, original_bin, path):
    from PIL import Image
    from build_practice_v30 import rgb_palette
    source, original = Disc(master), Disc(original_bin)
    texture = tim(decode(source.record(RECORD))[0], TIM_OFFSET)
    style = tim(decode(original.record(RECORD))[0], TIM_OFFSET)['pixels']
    pixels, _ = patch_pixels(texture['pixels'].copy(), style)
    colours = np.array([c[:3] for c in rgb_palette(texture)[:256]], np.uint8)
    image = Image.fromarray(colours[pixels[100:170, 560:760]])
    image.resize((image.width * 5, image.height * 5), Image.NEAREST).save(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--master-sha')
    parser.add_argument('--original', type=Path, required=True, help='original disc BIN (style source)')
    parser.add_argument('--accelerator', type=Path, default=None)
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    if args.preview:
        preview(args.master, args.original, args.preview)
    else:
        build(args.master, args.original, args.output, args.master_sha, args.accelerator)
