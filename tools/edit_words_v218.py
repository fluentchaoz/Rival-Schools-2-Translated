"""English for the word labels on the Edit mode's second sheet. Runs on the exact v217 BIN.

The sheet is the TIM at stream offset 0x21000 of DAT2/EDITMOJI.TIZ (4-bit, 256x256, VRAM 704,0). Each label keeps its
box, so the sprite tables that draw it are untouched; the indices are a grey ramp (brightness), so English is painted
with the same ramp and a darker rim. Single glyph cells (the 0xffRC font in the rows between) are left alone: every
string that used them has been rewritten with ordinary glyphs. `--preview PNG` renders the sheet without a disc.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from loading_card_art_v207 import encode
from native_resource_catalog import require_catalog
from password_heading_v217 import PIXELS_AT, ROW_BYTES, SHEET
from practice_disc_v30 import Disc, decode, file_sha

FONT = 'C:/Windows/Fonts/arialbd.ttf'
# box (x, y, width, height), English, brightest index, rim index
LABELS = (
    ((160, 0, 80, 20), 'DELETE', 14, 4),
    ((160, 20, 80, 20), 'CONFIRM', 14, 4),
    ((0, 40, 104, 20), 'FIGHTER DATA', 14, 4),
    ((120, 40, 104, 20), 'PASSWORD ENTRY', 14, 4),
    ((0, 60, 104, 20), 'CPU EDIT', 14, 4),
    ((120, 60, 104, 20), 'SHOW PASSWORD', 14, 4),
    ((0, 140, 104, 20), 'BATTLE TACTICS', 14, 4),
    ((104, 140, 96, 20), 'VERY OFTEN', 10, 2),
    ((200, 140, 40, 20), 'AVG', 10, 2),
    ((0, 160, 72, 20), 'OFTEN', 10, 2),
    ((72, 160, 104, 20), 'NOT MUCH', 10, 2),
    ((0, 180, 104, 20), 'RARELY', 10, 2),
)


def label(width, height, text, bright, rim):
    scale = 4
    font = ImageFont.truetype(FONT, 17 * scale)
    left, top, right, bottom = font.getbbox(text)
    big = Image.new('L', (right - left, bottom - top))
    ImageDraw.Draw(big).text((-left, -top), text, fill=255, font=font)
    target = (min(width - 4, big.width // scale), big.height // scale)
    small = big.resize(target, Image.LANCZOS)
    canvas = Image.new('L', (width, height))
    canvas.paste(small, ((width - target[0]) // 2, (height - target[1]) // 2))
    ink = np.asarray(canvas, np.float32) / 255
    around = np.asarray(canvas.filter(ImageFilter.MaxFilter(3)), np.float32) / 255
    # Rim where only the neighbourhood is inked, then blend from rim to fill by coverage.
    under = np.where(around > 0.35, rim, 0)
    return np.rint(under * (1 - ink) + bright * ink).astype(np.uint8)


def paint(decoded):
    raw = np.frombuffer(decoded[PIXELS_AT:PIXELS_AT + ROW_BYTES * 256], np.uint8).reshape(256, ROW_BYTES)
    pixels = np.zeros((256, 256), np.uint8)
    pixels[:, 0::2], pixels[:, 1::2] = raw & 15, raw >> 4
    for (x, y, width, height), text, bright, rim in LABELS:
        pixels[y:y + height, x:x + width] = label(width, height, text, bright, rim)
    result = bytearray(decoded)
    result[PIXELS_AT:PIXELS_AT + ROW_BYTES * 256] = (pixels[:, 0::2] | (pixels[:, 1::2] << 4)).tobytes()
    return bytes(result), pixels


def build(master, output, master_sha, accelerator):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    stored = source.record(SHEET)
    updated, _ = paint(decode(stored)[0])
    sheet, method = encode(stored, updated, accelerator)
    replacements = {SHEET: sheet}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-edit-words.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed,
              'sheet_method': method, 'labels': [text for _, text, _, _ in LABELS]}
    (output / 'edit-words-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, {method}, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--master-sha')
    parser.add_argument('--preview', type=Path)
    parser.add_argument('--accelerator', type=Path, default=Path('C:/Users/Fluent/JG2-Project/build-tools/practice_lz.dll'))
    args = parser.parse_args()
    if args.preview:
        _, pixels = paint(decode(Disc(args.master).record(SHEET))[0])
        Image.fromarray(pixels[:200, :240] * 17).resize((960, 800), Image.NEAREST).save(args.preview)
    else:
        build(args.master, args.output, args.master_sha, args.accelerator)
