"""English Training gold labels on DAT2/CEFT3.BIZ TIM 0x10800 (4-bit, drawn with six palettes).

Wording matches the English fight HUD: 開始 -> GO! (FIGHT! is unreadable in the tall cell), 愛と友情のツープラトン -> FRIENDSHIP TEAM-UP,
完全燃焼アタック -> DREAM ATTACK, 根性カウンター -> GUTS COUNTER, 発 -> HIT. Each label is rebuilt with the index layering
of the original art (outer edge, ring, vertical fill gradient), and the bars behind the three strips are kept.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from hud_v150 import text_mask
from inventory_sweep import find_tims
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha
from training_menu_v211 import encode

SHEET = 'DAT2/CEFT3.BIZ'
TIM_AT = 0x10800
BIG = (0, 152, 80, 96)
STRIPS = [((80, 152, 127, 32), 'FRIENDSHIP', 'TEAM-UP'), ((80, 184, 127, 32), 'DREAM', 'ATTACK'),
          ((80, 216, 127, 32), 'GUTS', 'COUNTER')]
HITS = (100, 136, 24, 16)
HIT_ROWS = ['X...X.XXX.XXXXX', 'X...X..X....X..', 'X...X..X....X..', 'X...X..X....X..', 'XXXXX..X....X..',
            'X...X..X....X..', 'X...X..X....X..', 'X...X..X....X..', 'X...X.XXX...X..']


def layered(core, rings, fill):
    """rings: (index, width) from the outer edge inwards; fill: indices from the top of the letters to the bottom."""
    pad = sum(width for _, width in rings)
    canvas = np.pad(core, pad)
    out = np.zeros(canvas.shape, np.uint8)
    reach = pad
    for index, width in rings:
        out[binary_dilation(canvas, iterations=reach) if reach else canvas] = index
        reach -= width
    for y in range(core.shape[0]):
        row = out[y + pad]
        row[canvas[y + pad]] = fill[y * len(fill) // core.shape[0]]
    return out


def place(target, art, x, y):
    height, width = art.shape
    region = target[y:y + height, x:x + width]
    if region.shape != art.shape:
        raise ValueError('Label does not fit its cell')
    region[art != 0] = art[art != 0]


def word(text, max_width, height):
    core = text_mask(text, 400, height, shear=0.18, gap=1, variation=b'Bold')
    if core.shape[1] > max_width:
        core = np.array(Image.fromarray((core * 255).astype(np.uint8)).resize(
            (max_width, core.shape[0]), Image.LANCZOS)) >= 128
    return core


def strip(pixels, original, rect, top, bottom):
    x, y, width, height = rect
    cell = original[y:y + height, x:x + width]
    rows = np.flatnonzero((cell[:, :3] == 6).sum(axis=1) >= 2)
    pixels[y:y + height, x:x + width] = 0
    pixels[y + rows.min():y + rows.max() + 1, x:x + width] = 6
    upper = layered(word(top, width - 12, 11), [(7, 1), (9, 1)], [15, 14, 14, 13, 13])
    lower = layered(word(bottom, width - 12, 12), [(8, 1), (9, 1)], [2, 4, 4, 3, 3])
    place(pixels, upper, x + 3, y)
    place(pixels, lower, x + width - 2 - lower.shape[1], y + height - lower.shape[0])


def big(pixels):
    x, y, width, height = BIG
    core = text_mask('GO!', 400, 60, shear=0.18, gap=3, variation=b'Bold')
    core = np.array(Image.fromarray((core * 255).astype(np.uint8)).resize((width - 10, 62), Image.LANCZOS)) >= 128
    art = layered(core, [(11, 2), (2, 2)], [6, 6, 5, 5, 4, 4, 3])
    pixels[y:y + height, x:x + width] = 0
    place(pixels, art, x + (width - art.shape[1]) // 2, y + (height - art.shape[0]) // 2)


def paint(data):
    tim = next(t for t in find_tims(data) if t['at'] == TIM_AT)
    if (tim['mode'], tim['width'], tim['height']) != (0, 256, 256):
        raise ValueError('Unexpected Training sheet')
    original = tim['pixels']
    pixels = original.copy()
    big(pixels)
    for rect, top, bottom in STRIPS:
        strip(pixels, original, rect, top, bottom)
    hit_x, hit_y, hit_width, hit_height = HITS
    core = np.array([[c == 'X' for c in row] for row in HIT_ROWS])
    pixels[hit_y:hit_y + hit_height, hit_x:hit_x + hit_width] = 0
    place(pixels, layered(core, [(11, 1), (9, 1)], [15, 14, 13, 13, 12]), hit_x + 2, hit_y)
    raw = pixels.ravel()
    packed = (raw[::2] | (raw[1::2] << 4)).astype(np.uint8).tobytes()
    patched = bytearray(data)
    patched[tim['offset']:tim['offset'] + len(packed)] = packed
    return bytes(patched), pixels, tim['palette']


def preview(source, path, original=False):
    data = decode(source.record(SHEET))[0]
    _, pixels, palette = paint(data)
    if original:
        pixels = next(t for t in find_tims(data) if t['at'] == TIM_AT)['pixels']
    sheets = []
    for clut in (2, 3, 1):
        colours = np.array([((v & 31) * 8, ((v >> 5) & 31) * 8, ((v >> 10) & 31) * 8)
                            for v in (int(c) for c in palette[clut * 16:clut * 16 + 16])], np.uint8)
        sheets.append(colours[pixels[132:250, 0:210]])
    Image.fromarray(np.hstack(sheets)).resize((1890, 354 * 2 // 2), Image.NEAREST).resize(
        (2520, 472), Image.NEAREST).save(path)


def build(master, output, master_sha):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    stored = source.record(SHEET)
    stream, method = encode(stored, paint(decode(stored)[0])[0])
    replacements = {SHEET: stream}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-training-labels.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed,
              'sheet_method': method}
    (output / 'training-labels-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{method}, {len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--master-sha')
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    if args.preview:
        preview(Disc(args.master), args.preview)
    else:
        build(args.master, args.output, args.master_sha)
