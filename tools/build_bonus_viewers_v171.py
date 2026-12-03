"""Localize gallery controls and the five PocketStation reference screens."""

import argparse
import json
import os
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageFont
from scipy.ndimage import binary_dilation, binary_fill_holes, distance_transform_edt, gaussian_filter
from scipy.spatial import cKDTree

from build_bonus_text_v169 import BOLD, FONT, encoded_art
from build_practice_v30 import replace_pixels, rgb_palette, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from img_label import text_mask
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha


MASTER = 'b71c57aff5cd8e9b3354effd689d0b55c61ea1bed6e43e2dcc08d23e612c2354'
COPY = Path(__file__).resolve().parents[1] / 'translations' / 'bonus_viewers_en.json'
POCKET = 'DAT2/PDATIM.BIZ'
GALLERY_ATLASES = ('DAT2/MENU.BIZ', 'DAT2/MOJI2.TIZ')
GALLERY_X, GALLERY_Y = 888, 160
WHITE = (250, 250, 250)
DARK = (23, 24, 33)
YELLOW = (255, 211, 14)
GREEN = (23, 169, 46)
PURPLE = (132, 46, 216)
BLUE = (21, 55, 205)
RED = (223, 31, 26)


def patch_gallery(decoded, labels):
    atlas = tim(decoded, 0)
    if (atlas['x'], atlas['y'], atlas['width'], atlas['height'], atlas['mode']) != (768, 0, 1024, 256, 0):
        raise ValueError('Unexpected gallery atlas geometry')
    pixels = atlas['pixels'].copy()
    background = pixels[GALLERY_Y + 18:GALLERY_Y + 20, GALLERY_X + 86:GALLERY_X + 88]
    if background.tolist() != [[0, 9], [9, 0]]:
        raise ValueError('Unexpected gallery control background')
    owned = []
    for (x, y, width, height), text in zip(
        ((5, 5, 85, 21), (5, 26, 85, 20), (5, 46, 87, 20)), labels, strict=True,
    ):
        rows, columns = np.indices((height, width))
        checker = background[(rows + y) % 2, (columns + x) % 2]
        letters = text_mask(text, width, height, FONT, pad=1, align='left', max_size=21)
        section = np.where(binary_dilation(letters), 1, checker)
        section[letters] = 8
        x, y = GALLERY_X + x, GALLERY_Y + y
        pixels[y:y + height, x:x + width] = section
        owned.append((x, y, width, height))
    result = bytearray(decoded)
    replace_pixels(result, atlas, pixels, owned)
    # This sprite's renderer uses CLUT (448, 480) in the shared atlas.
    _, clut_x, clut_y, clut_width, _ = struct.unpack_from('<IHHHH', decoded, 8)
    clut = ((480 - clut_y) * clut_width + 448 - clut_x) // 16
    return bytes(result), Image.fromarray(rgb_palette(atlas, clut)[pixels[160:232, 888:1016]])


class PagePainter:
    def __init__(self, decoded, page):
        self.decoded = decoded
        self.atlas = tim(decoded, 0)
        if (self.atlas['mode'], self.atlas['width'], self.atlas['height']) != (1, 512, 480):
            raise ValueError('Unexpected PocketStation page geometry')
        self.pixels = self.atlas['pixels'].copy()
        self.palette = rgb_palette(self.atlas)
        self.index = cKDTree(self.palette)
        self.flat = int(self.pixels[-2, -2])
        self.page = page
        self.owned = []

    def clear(self, rect, mode):
        x, y, width, height = rect
        self.owned.append(rect)
        area = self.pixels[y:y + height, x:x + width]
        if mode == 'flat':
            area[:] = self.flat
            return area
        # The illustration is light behind these labels. Remove the strong
        # outlines and colored ink while sampling intact pixels around them.
        origin_x, origin_y = max(0, x - 4), max(0, y - 4)
        extra = self.pixels[origin_y:y + height + 4, origin_x:x + width + 4]
        colors = self.palette[extra].astype(float)
        if mode == 'dark_ink':
            ink = colors.max(axis=2) < 125
        else:
            low = colors.min(axis=2)
            spread = colors.max(axis=2) - low
            ink = ((low < 161) | (spread > 104)) & (extra != self.flat)
            if mode == 'annotation':
                red, green, blue = colors.transpose(2, 0, 1)
                ink |= (red > green + 9) & (blue > green + 22)
        bounds = np.s_[y - origin_y:y - origin_y + height, x - origin_x:x - origin_x + width]
        mask = np.zeros(extra.shape, dtype=bool)
        mask[bounds] = binary_dilation(binary_fill_holes(ink[bounds]))
        neighbors = distance_transform_edt(mask, return_distances=False, return_indices=True)
        background = colors[tuple(neighbors)]
        for _ in range(34):
            smoothed = gaussian_filter(background, (1.2, 1.2, 0))
            background[mask] = smoothed[mask]
        selection = mask[bounds]
        area[selection] = self.index.query(background[bounds][selection])[1]
        return area

    def text(self, rect, lines, mode='light', color=WHITE, outline=DARK, size=23, align='left'):
        if isinstance(lines, str):
            lines = [lines]
        area = self.clear(rect, mode)
        height, width = area.shape
        line_height = height // len(lines)
        fill = self.index.query(color)[1]
        edge = self.index.query(outline)[1] if outline is not None else None
        pad = 2 if edge is not None else 1
        font_path = BOLD if size >= 26 else FONT
        for fitted in range(size, 9, -1):
            font = ImageFont.truetype(font_path, fitted)
            bounds = [font.getbbox(line) for line in lines]
            if all(right - left <= width - 2 * pad and lower - upper <= line_height - 2 * pad
                   for left, upper, right, lower in bounds):
                break
        else:
            raise ValueError(f'PocketStation page {self.page + 1} text does not fit: {lines!r}')
        for row, line in enumerate(lines):
            if not line:
                continue
            letters = text_mask(line, width, line_height, font_path, pad=pad, align=align, max_size=fitted)
            cell = area[row * line_height:(row + 1) * line_height]
            if edge is not None:
                cell[binary_dilation(letters)] = edge
            cell[letters] = fill

    def finish(self):
        result = bytearray(self.decoded)
        replace_pixels(result, self.atlas, self.pixels, self.owned)
        return bytes(result), Image.fromarray(self.palette[self.pixels])


def patch_pocket_page(decoded, number, copy):
    p = PagePainter(decoded, number)
    if number == 0:
        for y, label in zip((113, 194), copy['bank'], strict=True):
            p.text((219, y, 76, 31), label, 'dark_ink', (30, 49, 66),
                   outline=None, size=27, align='center')
        return p.finish()

    page = copy['pages'][number - 1]
    p.text((47, 28, 395, 43), copy['title'], 'flat' if number == 1 else 'light',
           color=(43, 215, 185) if number == 3 else RED,
           size=31, align='center')
    heading = ((52, 82, 237, 36), (52, 82, 238, 35), (47, 75, 253, 35), (52, 83, 182, 34))[number - 1]
    if number == 3:
        p.clear((300, 77, 23, 31), 'light')
    p.text(heading, page['name'], 'flat' if number in (2, 3) else 'light',
           color=BLUE, outline=WHITE, size=22)
    exit_x = 351 if number == 4 else 297
    p.text((exit_x, 423, 29, 24), copy['exit'], 'flat' if number in (3, 4) else 'light',
           RED, DARK, size=19, align='center')

    if number == 1:
        p.text((36, 118, 443, 115), page['body'], color=DARK, outline=WHITE, size=21)
        p.text((36, 241, 436, 49), page['note'], color=YELLOW, size=21)
        p.text((204, 313, 71, 90), page['buttons'], color=GREEN, outline=WHITE, size=17)
        p.text((281, 313, 113, 90), page['actions'], color=DARK, outline=WHITE, size=17)
    elif number == 2:
        p.text((36, 117, 443, 72), page['body'], size=21)
        p.text((36, 202, 445, 75), page['note'], color=YELLOW, size=20)
        p.text((356, 300, 75, 28), page['buttons'], color=GREEN, outline=WHITE, size=18)
        p.text((375, 326, 54, 27), page['actions'], color=DARK, outline=WHITE, size=17)
    elif number == 3:
        p.clear((216, 339, 91, 26), 'flat')
        p.text((33, 120, 183, 244), page['body'], 'flat', size=18)
        p.clear((33, 384, 465, 30), 'flat')
        p.text((33, 393, 465, 25), page['note'], 'flat', color=YELLOW, size=18)
        for row, (button, action) in enumerate(zip(page['buttons'], page['actions'], strict=True)):
            x, y, width = ((395, 168, 107), (328, 224, 157), (328, 284, 171), (328, 348, 171))[row]
            if row == 0:
                p.clear((393, 189, 107, 46), 'annotation')
            p.text((x, y, width, 23), button, 'light', PURPLE, WHITE, size=17)
            p.text((x, y + (28 if row == 0 else 22), width, 23), action,
                   'light', DARK, WHITE, size=17)
    else:
        p.text((236, 99, 256, 190), page['body'], 'flat', size=20)
        p.clear((314, 393, 40, 26), 'flat')
        p.text((35, 315, 281, 105), page['note'], color=YELLOW, size=19)
        for rect in ((47, 123, 123, 43), (122, 156, 112, 52), (126, 247, 109, 50)):
            p.clear(rect, 'annotation')
        for row, (button, action) in enumerate(zip(page['buttons'], page['actions'], strict=True)):
            x, y, width = ((47, 123, 87), (123, 163, 104), (126, 249, 101))[row]
            p.text((x, y, width, 20), button, 'annotation', PURPLE, WHITE, size=17)
            p.text((x, y + 19, width, (20, 23, 28)[row]), action,
                   'annotation', DARK, WHITE, size=17)
    return p.finish()


def patch_pocket(stored, copy, accelerator):
    if len(copy['pages']) != 4 or stored[40:2048].strip(b'\0'):
        raise ValueError('Unexpected PocketStation archive directory')
    result = bytearray(stored)
    profiles, previews = [], []
    for index in range(5):
        offset, size = struct.unpack_from('<II', stored, index * 8)
        end = offset + size
        if offset % 2048 or offset < 2048 or end > len(stored):
            raise ValueError('Invalid PocketStation stream extent')
        source = stored[offset:end]
        painted, preview = patch_pocket_page(decode(source)[0], index, copy)
        try:
            replacement, profile = encoded_art(source, painted, accelerator, fit_tail=True)
        except ValueError as error:
            raise ValueError(f'PocketStation archive entry {index}: {error}') from error
        result[offset:end] = replacement
        profiles.append(profile)
        previews.append(preview)
    return bytes(result), profiles, previews


def build(master, output, accelerator):
    if os.environ.get('JG2_MASTER', MASTER).lower() != MASTER:
        raise ValueError('JG2_MASTER must identify v170')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v170 BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    require_catalog(source)
    copy = json.loads(COPY.read_text(encoding='utf-8'))
    replacements, report = {}, {}
    for path in GALLERY_ATLASES:
        stored = source.record(path)
        painted, gallery_preview = patch_gallery(decode(stored)[0], copy['gallery'])
        replacements[path], report[path] = encoded_art(stored, painted, accelerator, fit_tail=True)
    replacements[POCKET], report[POCKET], previews = patch_pocket(source.record(POCKET), copy, accelerator)
    require_catalog(source, replacements)

    output.mkdir(parents=True)
    gallery_preview.save(output / 'gallery-controls-preview.png')
    for index, preview in enumerate(previews):
        preview.save(output / f'pocketstation-{index}-preview.png')
    target = output / 'justice-gakuen2-v171.bin'
    changed = install_records(source, target, replacements)
    catalog = verify_disc(source, target, replacements, changed)
    if file_sha(master) != MASTER:
        raise ValueError('Master changed during the build')
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii')
    )
    summary = dict(master_sha256=MASTER, output_sha256=file_sha(target), records=report,
                   catalog_entries=catalog['bound_entries'], changed_sectors=changed,
                   native_gameplay='pending')
    (output / 'bonus-viewers-report.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(f'v171 {summary["output_sha256"]}, {len(changed)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator)
