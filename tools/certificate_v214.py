"""English tournament certificate (DAT2/TOROFY.BIZ, drawn by DAT1/PLSEL4.BIN).

The body art is horizontal English made with ChatGPT from the original page. Only the lettering is taken from it: pixels
that are dark in either the Japanese page or the English one, inside the border. The game draws the winning team's letter
(A-H, 16x32 cells at x 447 of the sheet) on top, so those letters are redrawn at the size of the CHAMPIONS line and the
two screen co-ordinates in the overlay are moved to the blank after TEAM. Both copies of the page (TIM 0 and 0x4a000)
are patched.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from inventory_sweep import find_tims
from loading_card_art_v207 import encode
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha

SHEET, CODE = 'DAT2/TOROFY.BIZ', 'DAT1/PLSEL4.BIN'
PAGES = (0, 0x4A000)
BODY = (446, 393)
TEXT_BOX = (62, 74, 386, 338)
FONT = 'C:/Windows/Fonts/timesbd.ttf'
# (file offset in the overlay, original instruction, new instruction): addiu v0,zr,x / addiu v0,zr,y of the letter
MOVES = [(0x7EDC, 0x24020146, 0x2402014E), (0x7EE4, 0x240200E0, 0x240200AC)]


def colours(texture):
    return np.array([((v & 31) * 8, ((v >> 5) & 31) * 8, ((v >> 10) & 31) * 8)
                     for v in (int(c) for c in texture['palette'][:16])], np.int32)


def letter(text):
    """16x32 cell, capital 16 rows tall in rows 8..23, black with grey edges; 0 is transparent."""
    font = ImageFont.truetype(FONT, 96)
    left, top, right, bottom = font.getbbox(text)
    big = Image.new('L', (right - left, bottom - top), 0)
    ImageDraw.Draw(big).text((-left, -top), text, font=font, fill=255)
    width = min(14, max(8, round(big.width * 16 / big.height)))
    alpha = np.array(big.resize((width, 16), Image.LANCZOS))
    cell = np.zeros((32, 16), np.uint8)
    region = cell[8:24, (16 - width) // 2:(16 - width) // 2 + width]
    for low, index in ((60, 3), (120, 2), (175, 1)):
        region[alpha > low] = index
    return cell


def paint_page(texture, art):
    rgb = colours(texture)
    pixels = texture['pixels'].copy()
    x0, y0, x1, y1 = TEXT_BOX
    old = rgb[pixels[y0:y1, x0:x1]]
    new = np.array(art, np.int32)[y0:y1, x0:x1]
    weight = np.array([0.3, 0.59, 0.11])
    mask = binary_dilation((old @ weight < 140) | (new @ weight < 140), iterations=2)
    nearest = ((new[..., None, :] - rgb[None, None, 1:]) ** 2).sum(axis=3).argmin(axis=2) + 1
    pixels[y0:y1, x0:x1][mask] = nearest[mask]
    pixels[0:128, 447:481] = 0
    for index, text in enumerate('ABCDEFGH'):
        x, y = 447 + 17 * (index % 2), 32 * (index // 2)
        pixels[y:y + 32, x:x + 16] = letter(text)
    return pixels


def paint(data, art_path):
    art = Image.open(art_path).convert('RGB').resize(BODY, Image.LANCZOS)
    tims = {t['at']: t for t in find_tims(data)}
    patched = bytearray(data)
    for at in PAGES:
        texture = tims[at]
        if (texture['mode'], texture['width'], texture['x'], texture['y']) != (0, 512, 512, 0):
            raise ValueError('Unexpected certificate page')
        raw = paint_page(texture, art).ravel()
        packed = (raw[::2] | (raw[1::2] << 4)).astype(np.uint8).tobytes()
        patched[texture['offset']:texture['offset'] + len(packed)] = packed
    return bytes(patched)


def patch_code(code):
    result = bytearray(code)
    for offset, old, new in MOVES:
        if int.from_bytes(code[offset:offset + 4], 'little') != old:
            raise ValueError(f'Unexpected instruction at {offset:#x}')
        result[offset:offset + 4] = new.to_bytes(4, 'little')
    return bytes(result)


def preview(source, art_path, path, team=0):
    data = paint(decode(source.record(SHEET))[0], art_path)
    texture = next(t for t in find_tims(data) if t['at'] == 0)
    rgb = colours(texture).astype(np.uint8)
    page = texture['pixels'][:393, :446].copy()
    x, y = 447 + 17 * (team % 2), 32 * (team // 2)
    cell = texture['pixels'][y:y + 32, x:x + 16]
    target = page[172 - 32:172, 334 - 32:334 - 16]
    target[cell != 0] = cell[cell != 0]
    Image.fromarray(rgb[page]).resize((1115, 786), Image.LANCZOS).save(path)


def build(master, art_path, output, master_sha, accelerator):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    stored = source.record(SHEET)
    stream, method = encode(stored, paint(decode(stored)[0], art_path), accelerator)
    replacements = {SHEET: stream, CODE: patch_code(source.record(CODE))}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-certificate.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed,
              'sheet_method': method}
    (output / 'certificate-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{method}, {len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('art', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--master-sha')
    parser.add_argument('--accelerator', type=Path, default=None)
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    if args.preview:
        preview(Disc(args.master), args.art, args.preview)
    else:
        build(args.master, args.art, args.output, args.master_sha, args.accelerator)
