"""First-hit popup and perfect win mark (DAT2/CEFT1.BIZ TIM 0x10800, 768x256, 8-bit).

The strip at (576,144,132,16) is two sprites, not one: フィニッシュ (88 px) and 先制, the latter drawn alone as the
first-hit popup. v200 painted it as one "FINISHING MOVE", so the popup read "MOVE". Now FINISH + FIRST.
The 完全 win mark beside V / D / T / P becomes PF (perfect); the dark triangle behind it is kept.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from build_practice_v30 import replace_pixels, rgb_palette, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from hud_v150 import render_cell
from native_resource_catalog import audit_catalog, require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha

RECORD = 'DAT2/CEFT1.BIZ'
TIM_OFFSET = 0x10800
TEAM = (576, 112, 128, 31)          # untouched; its original pixels are the style source
FINISH = (576, 144, 88, 16)
FIRST = (664, 144, 44, 16)
PERFECT = (162, 129, 21, 12)
RECTS = [FINISH, FIRST, PERFECT]


def perfect_mark(px):
    x, y, w, h = PERFECT
    cell = px[y:y + h, x:x + w].copy()
    cell[(cell >= 5) & (cell <= 11)] = 0
    big = Image.new('L', (w * 8, h * 8), 0)
    font = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 100)
    text = Image.new('L', (200, 120), 0)
    ImageDraw.Draw(text).text((10, 5), 'PF', 255, font=font)
    big = text.crop(text.getbbox()).resize((w - 3, h - 2), Image.LANCZOS)
    mask = np.zeros((h, w), bool)
    mask[1:h - 1, 1:w - 2] = np.array(big) > 120
    ring = np.zeros_like(mask)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ring |= np.roll(np.roll(mask, dy, 0), dx, 1)
    cell[ring] = 5
    shade = np.array([8, 8, 8, 8, 9, 9, 9, 10, 10, 10, 11, 11], cell.dtype)
    cell[mask] = np.broadcast_to(shade[:, None], (h, w))[mask]
    return cell


# The popup is only 44 px wide, too small for a font: 2-pixel stems drawn by hand.
GLYPHS = {
    'F': ('######', '######', '##....', '##....', '#####.', '##....', '##....', '##....', '##....'),
    'I': ('##', '##', '##', '##', '##', '##', '##', '##', '##'),
    'R': ('#####.', '##..##', '##..##', '##..##', '#####.', '####..', '##.##.', '##..##', '##..##'),
    'S': ('.#####', '##...#', '##....', '###...', '.####.', '...###', '....##', '#...##', '#####.'),
    'T': ('######', '######', '..##..', '..##..', '..##..', '..##..', '..##..', '..##..', '..##..'),
}


def first_word(out):
    """Draw FIRST in FINISH's row colours, slanted like it, with its one-pixel drop shadow."""
    x, y, w, h = FINISH
    done = out[y:y + h, x:x + w]
    used = [int(v) for v in np.unique(done) if v]
    shadow = max(used, key=lambda v: np.nonzero(done == v)[0].mean())
    fill = [np.bincount(row[(row != 0) & (row != shadow)], minlength=16).argmax() for row in done]
    top = next(i for i, v in enumerate(fill) if v)
    rows = [v for v in fill[top:] if v]
    cell = np.zeros((FIRST[3], FIRST[2]), out.dtype)
    height = 11
    mask = np.zeros_like(cell, bool)
    cursor = 3
    for char in 'FIRST':
        glyph = np.array([[c == '#' for c in line] for line in GLYPHS[char]])
        glyph = glyph[[i * 9 // height for i in range(height)]]
        for row in range(height):
            lean = (height - 1 - row) // 5
            mask[2 + row, cursor + lean:cursor + lean + glyph.shape[1]] |= glyph[row]
        cursor += glyph.shape[1] + 2
    cell[np.roll(np.roll(mask, 1, 0), 1, 1)] = shadow
    for row in range(height):
        cell[2 + row][mask[2 + row]] = rows[row * len(rows) // height]
    return cell


def patch_pixels(current, original):
    out = current.copy()
    x, y, w, h = FINISH
    out[y:y + h, x:x + FINISH[2] + FIRST[2]] = 0
    out = render_cell(out, 'FINISH', FINISH, [TEAM], src=original, text_h=14, gap=1, shear=0.12, outline=0,
                      shadow=(1, 1), align='center', variation=b'Bold')
    x, y, w, h = FIRST
    out[y:y + h, x:x + w] = first_word(out)
    x, y, w, h = PERFECT
    out[y:y + h, x:x + w] = perfect_mark(original)
    return out, RECTS


def pixels_of(master, original_bin):
    source, original = Disc(master), Disc(original_bin)
    stored = source.record(RECORD)
    before = decode(stored)[0]
    base = tim(before, TIM_OFFSET)['pixels'].copy()
    style = tim(decode(original.record(RECORD))[0], TIM_OFFSET)['pixels'].copy()
    pixels, rects = patch_pixels(base, style)
    return source, stored, before, pixels, rects


def build(master, original_bin, output, master_sha, accelerator):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source, stored, before, pixels, rects = pixels_of(master, original_bin)
    require_catalog(source)
    after = bytearray(before)
    replace_pixels(after, tim(bytes(after), TIM_OFFSET), pixels, rects)
    encoded, _ = compress(bytes(after), stored, accelerator)
    replacements = {RECORD: encoded}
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
    target = output / 'justice-gakuen2-popup-art.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'rectangles': rects,
              'texts': ['FINISH', 'FIRST', 'PF'], 'signature_rebound': bool(bindings), 'changed_sectors': changed}
    (output / 'popup-art-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}, signature rebound: {bool(bindings)}')


def preview(master, original_bin, path):
    source, _, before, pixels, _ = pixels_of(master, original_bin)
    grey = (pixels * 17).astype(np.uint8)
    sheet = Image.new('L', (1056, 500), 60)
    sheet.paste(Image.fromarray(grey[142:162, 572:712]).resize((140 * 7, 140), Image.NEAREST), (0, 0))
    sheet.paste(Image.fromarray(grey[126:145, 140:210]).resize((70 * 12, 19 * 12), Image.NEAREST), (0, 160))
    sheet.save(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--master-sha')
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--accelerator', type=Path, default=None)
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    if args.preview:
        preview(args.master, args.original, args.preview)
    else:
        build(args.master, args.original, args.output, args.master_sha, args.accelerator)
