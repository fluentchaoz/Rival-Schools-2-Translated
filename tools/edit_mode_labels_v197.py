"""English labels for the Edit mode sheet (DAT2/EDITMOJI.TIZ, 1024x256 4-bit TIM at offset 0).

The game gives each label its own palette, so every replacement reuses the colour indices (fill, outline, tab
background) of the lettering it replaces and stays inside the original box. Runs on the exact v195b or v196 BIN.
`--preview PNG` renders the patched sheet with palette 0 without writing a disc.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from build_practice_v30 import replace_pixels, rgb_palette, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha

RECORD = 'DAT2/EDITMOJI.TIZ'
FONTS = Path('C:/Windows/Fonts')
# name: (box x0, y0, x1, y1), text, font file, fill index, outline index (None = none), background index
LABELS = {
    'taiyo': ((440, 97, 511, 116), 'Taiyo High', 'arialbd.ttf', 1, 10, 0),
    'gorin': ((440, 116, 511, 136), 'Gorin High', 'arialbd.ttf', 1, 10, 0),
    'gedo': ((400, 176, 470, 196), 'Gedo High', 'arialbd.ttf', 1, 10, 0),
    'pacific': ((400, 196, 480, 215), 'Pacific HS', 'arialbd.ttf', 1, 10, 0),
    'justice': ((512, 213, 594, 232), 'Justice High', 'arialbd.ttf', 1, 10, 0),
    'list': ((400, 216, 509, 243), 'Saved Fighters', 'arialbd.ttf', 3, 8, 0),
    'gold': ((848, 137, 956, 159), 'Battle Tactics', 'arialbi.ttf', 10, 12, 0),
    'card': ((512, 170, 718, 193), 'Checking Memory Card...', 'arialbi.ttf', 1, 8, 0),
    # Tabs: only the lettering inside each coloured tab is replaced.
    'far': ((775, 173, 830, 189), 'Long', 'arialbd.ttf', 1, None, 15),
    'near': ((871, 173, 926, 189), 'Close', 'arialbd.ttf', 1, None, 12),
    'unusable': ((788, 193, 933, 212), 'Unavailable', 'arialbd.ttf', 1, None, 14),
    'vnear': ((515, 235, 585, 252), 'Point-Blank', 'arialbd.ttf', 1, None, 10),
    'mid': ((614, 235, 668, 252), 'Mid', 'arialbd.ttf', 1, None, 9),
}
TITLE = 'EDIT CHARACTER ENTRY'
TITLE_TEXT = (550, 136, 808, 170)
TITLE_BAND = (142, 165)  # rows of the red ellipse behind the title


def ink_mask(text, font_name, width, height):
    """Draw text at the largest size that fits the height, then squeeze it to the width if needed."""
    for size in range(height + 6, 5, -1):
        font = ImageFont.truetype(str(FONTS / font_name), size)
        left, top, right, bottom = font.getbbox(text)
        if bottom - top <= height:
            break
    image = Image.new('L', (right - left, bottom - top))
    ImageDraw.Draw(image).text((-left, -top), text, fill=255, font=font)
    if image.width > width:
        image = image.resize((width, image.height), Image.LANCZOS)
    return np.asarray(image) >= 110


def place(mask, width, height):
    canvas = np.zeros((height, width), bool)
    y, x = (height - mask.shape[0]) // 2, (width - mask.shape[1]) // 2
    canvas[y:y + mask.shape[0], x:x + mask.shape[1]] = mask
    return canvas


def grow(mask):
    pad = np.pad(mask, 1)
    out = np.zeros_like(mask)
    for dy in range(3):
        for dx in range(3):
            out |= pad[dy:dy + mask.shape[0], dx:dx + mask.shape[1]]
    return out


def paint_label(pixels, box, text, font_name, fill, outline, background):
    x0, y0, x1, y1 = box
    width, height = x1 - x0, y1 - y0
    edge = 1 if outline is not None else 0
    ink = place(ink_mask(text, font_name, width - 2 * edge - 1, height - 2 * edge - 2), width, height)
    region = np.full((height, width), background, np.uint8)
    if outline is not None:
        region[grow(ink)] = outline
    region[ink] = fill
    pixels[y0:y1, x0:x1] = region


def paint_title(pixels):
    x0, y0, x1, y1 = TITLE_TEXT
    width, height = x1 - x0, y1 - y0
    pixels[y0:y1, x0:x1] = 0
    # Rebuild the ellipse: bright red at both ends, fading to near-black in the middle like the original.
    distance = np.abs(np.linspace(-1, 1, width))
    ramp = np.array([15, 14, 13, 12, 11, 10, 9, 8], np.uint8)
    shade = ramp[np.clip((distance * 8).astype(int), 0, 7)]
    pixels[TITLE_BAND[0]:TITLE_BAND[1], x0:x1] = shade
    ink = place(ink_mask(TITLE, 'arialbd.ttf', width - 6, height - 7), width, height)
    shadow = np.roll(ink, (2, 2), (0, 1))
    region = pixels[y0:y1, x0:x1]
    region[grow(ink)] = 12
    region[shadow] = 1
    region[ink] = 5


def patch_record(record):
    original, _ = decode(record)
    texture = tim(original, 0)
    if (texture['width'], texture['height'], texture['mode']) != (1024, 256, 0):
        raise ValueError('Unexpected Edit mode sheet')
    pixels = texture['pixels'].copy()
    areas = []
    for box, text, font_name, fill, outline, background in LABELS.values():
        paint_label(pixels, box, text, font_name, fill, outline, background)
        areas.append((box[0], box[1], box[2] - box[0], box[3] - box[1]))
    paint_title(pixels)
    areas.append((TITLE_TEXT[0], TITLE_TEXT[1], TITLE_TEXT[2] - TITLE_TEXT[0], TITLE_TEXT[3] - TITLE_TEXT[1]))
    updated = bytearray(original)
    replace_pixels(updated, texture, pixels, areas)
    compressed, _ = compress(bytes(updated), record)
    if len(compressed) != len(record):
        raise ValueError(f'Compressed extent changed: {len(compressed)} vs {len(record)}')
    return compressed, texture, pixels


def save_preview(texture, pixels, path):
    colours = np.array([c[:3] for c in rgb_palette(texture)[:16]], np.uint8)
    shown = colours[pixels]
    gold = np.array([c[:3] for c in rgb_palette(texture, 60)[:16]], np.uint8)
    shown[136:160, 846:958] = gold[pixels[136:160, 846:958]]
    image = Image.fromarray(shown[90:256, 340:960])
    image.resize((image.width * 3, image.height * 3), Image.NEAREST).save(path)


def build(master, output, master_sha):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    record, _, _ = patch_record(source.record(RECORD))
    replacements = {RECORD: record}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-edit-labels.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target),
              'labels': {name: entry[1] for name, entry in LABELS.items()} | {'title': TITLE},
              'changed_sectors': changed}
    (output / 'edit-labels-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--master-sha')
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    if args.preview:
        _, texture, pixels = patch_record(Disc(args.master).record(RECORD))
        save_preview(texture, pixels, args.preview)
    else:
        build(args.master, args.output, args.master_sha)
