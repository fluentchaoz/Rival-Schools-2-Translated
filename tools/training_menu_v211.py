"""English Training pause menu.

The menu letters are a sheet of 24x12 cells at the top of DAT2/CEFT3.BIZ TIM 0x10800 (10 per row). DAT1/TRAIN.BIN
holds each line as `count, (column, row, cells) * count` and draws it at a hand-centred position. Each English line
is painted into a run of the same width as the Japanese, so positions stay unchanged; the two empty rows under the
Japanese letters give the extra room.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from check_lz_v205 import zero_fills
from inventory_sweep import find_tims
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha
from surgical_lz_v143 import surgical_patch

SHEET, CODE = 'DAT2/CEFT3.BIZ', 'DAT1/TRAIN.BIN'
TIM_AT = 0x10800
FONT = 'C:/Windows/Fonts/arialbd.ttf'
# (offset in TRAIN.BIN, column, row, cells, English, original bytes)
LINES = [
    (0x084, 0, 5, 4, 'MENU', '01000004'),
    (0x088, 0, 2, 8, 'RESUME TRAINING', '04040002'),
    (0x098, 0, 3, 8, 'SHOW COMMAND LIST', '05010102'),
    (0x0A8, 0, 0, 10, 'SITUATION SETUP', '08070102'),
    (0x0C4, 0, 4, 8, 'CHANGE CHARACTER', '06050201'),
    (0x0D8, 0, 1, 10, 'BACK TO MODE MENU', '06080201'),
    (0x0EC, 4, 5, 4, 'ENEMY STATE', '01020304'),
    (0x0F0, 0, 7, 3, 'GUARD', '03060301'),
    (0x0FC, 3, 7, 3, 'RECOVERY', '01070303'),
    (0x100, 8, 2, 2, 'BACK', '01000302'),
    (0x104, 8, 3, 2, 'STAND', '01000402'),
    (0x108, 0, 6, 4, 'CROUCH', '01020404'),
    (0x10C, 4, 6, 4, 'JUMP', '04060401'),
    (0x11C, 8, 4, 2, 'ON', '02080401'),
    (0x124, 6, 7, 3, 'OFF', '03020401'),
]


def line_art(text, cells):
    width = cells * 24
    font = ImageFont.truetype(FONT, 40)
    left, top, right, bottom = font.getbbox(text)
    big = Image.new('L', (right - left, bottom - top), 0)
    ImageDraw.Draw(big).text((-left, -top), text, font=font, fill=255)
    # Screen pixels are half as wide as they are tall, so letters are up to 12 texels wide and 10 tall.
    wide = min(width - 4, 12 * len(text))
    art = Image.new('L', (width, 12), 0)
    art.paste(big.resize((wide, 10), Image.LANCZOS), ((width - wide) // 2, 1))
    alpha = np.array(art)
    pixels = np.zeros((12, width), np.uint8)
    ink = alpha > 40
    shadow = np.zeros_like(ink)
    shadow[1:, 1:] |= ink[:-1, :-1]
    shadow[1:, :] |= ink[:-1, :]
    pixels[shadow] = 1
    for low, index in ((40, 6), (90, 9), (150, 14), (205, 15)):
        pixels[alpha > low] = index
    return pixels


def paint(data):
    tim = next(t for t in find_tims(data) if t['at'] == TIM_AT)
    if (tim['mode'], tim['width'], tim['height']) != (0, 256, 256) or np.any(tim['pixels'][72:96, :240]):
        raise ValueError('Unexpected Training sheet')
    pixels = tim['pixels'].copy()
    pixels[0:96, :240] = 0
    for _, column, row, cells, text, _ in LINES:
        pixels[row * 12:row * 12 + 12, column * 24:(column + cells) * 24] = line_art(text, cells)
    raw = pixels.ravel()
    packed = (raw[::2] | (raw[1::2] << 4)).tobytes()
    patched = bytearray(data)
    patched[tim['offset']:tim['offset'] + len(packed)] = packed
    return bytes(patched), pixels


def patch_code(code):
    result = bytearray(code)
    for offset, column, row, cells, text, original in LINES:
        if code[offset:offset + 4].hex() != original:
            raise ValueError(f'Unexpected Training line at {offset:#x}: {code[offset:offset + 4].hex()}')
        result[offset:offset + 4] = bytes((1, column, row, cells))
    return bytes(result)


def encode(stored, updated):
    errors = []
    for method in ('encoder', 'encoder-previous-page', 'surgical'):
        try:
            if method == 'surgical':
                stream, _ = surgical_patch(stored, updated, equalize_size=True)
            else:
                stream, _ = compress(updated, stored, allow_previous_page=method != 'encoder')
                stream = stream.rstrip(b'\0') + bytes(8)
            stream += bytes(max(0, len(stored) - len(stream)))
            while len(stream) > len(stored) and stream[-1] == 0:
                stream = stream[:-1]
            if len(stream) != len(stored) or decode(stream)[0] != updated or zero_fills(stream) != 0:
                raise ValueError('does not fit its slot cleanly')
            return stream, method
        except (ValueError, IndexError) as error:
            errors.append(f'{method}: {error}')
    raise ValueError('; '.join(errors))


def build(master, output, master_sha):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    stored = source.record(SHEET)
    stream, method = encode(stored, paint(decode(stored)[0])[0])
    replacements = {SHEET: stream, CODE: patch_code(source.record(CODE))}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-training-menu.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed,
              'sheet_method': method}
    (output / 'training-menu-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{method}, {len(changed)} sectors, SHA-256 {report["output_sha256"]}')


def preview(source, path):
    pixels = paint(decode(source.record(SHEET))[0])[1]
    grey = np.array([0, 20, 30, 40, 50, 80, 110, 130, 150, 170, 185, 200, 215, 225, 235, 255], np.uint8)
    canvas = Image.new('L', (600, 16 * len(LINES)), 60)
    for i, (_, column, row, cells, _, _) in enumerate(LINES):
        piece = pixels[row * 12:row * 12 + 12, column * 24:(column + cells) * 24]
        canvas.paste(Image.fromarray(grey[piece]), (10, i * 16 + 2))
    canvas.resize((1200, 64 * len(LINES) // 1), Image.NEAREST).save(path)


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
