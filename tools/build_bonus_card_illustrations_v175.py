"""Localize the illustration bylines, numbers, and the group-photo caption."""

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation
from scipy.spatial import cKDTree

from build_bonus_card_credits_v173 import color_mask, restore_ink_background
from build_bonus_card_letters_v172 import ARCHIVE, BOLD as HANDWRITING, HEIGHT, WIDTH, card_extents, get_face
from build_bonus_text_v169 import FONT, encoded_art
from build_practice_v30 import replace_pixels, rgb_palette
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha


MASTER = 'bfecb50d66c125b15a3f96b1d3efe7883e213c87715ea1ba25c5b68af5e03136'
COPY = Path(__file__).resolve().parents[1] / 'translations' / 'bonus_card_illustrations_en.json'
NUMBERS = (10, 11, 12, 13, 14, 15, 16, 25, 26, 29)
ITALIC = 'C:/Windows/Fonts/georgiai.ttf'
SERIF = 'C:/Windows/Fonts/georgia.ttf'
WHITE = (255, 255, 255)
CREAM = (246, 246, 238)
BLUE = (41, 49, 131)


@dataclass(frozen=True)
class Label:
    source: tuple
    dest: tuple
    background: tuple
    color: tuple
    align: str = 'left'
    size: int = 16
    font: str = ITALIC
    rotate: bool = False
    erase_tolerance: int = 0
    clone_y: int = 0


# Rectangles use (left, top, right, bottom). On textured backgrounds a
# tolerance selects the old ink. The other labels sit in solid-color bands.
BYLINES = {
    10: Label((132, 4, 241, 28), (135, 4, 299, 28), (238, 230, 230), WHITE, erase_tolerance=100),
    11: Label((12, 34, 98, 58), (9, 34, 123, 57), (90, 82, 139), (65, 57, 115),
              size=15, erase_tolerance=60),
    12: Label((8, 36, 112, 64), (9, 37, 124, 63), (255, 0, 0), (205, 0, 0),
              size=15, erase_tolerance=130),
    13: Label((191, 29, 279, 52), (191, 29, 301, 51), (238, 24, 24), (205, 0, 8),
              size=15, erase_tolerance=115),
    14: Label((20, 289, 48, 371), (20, 265, 48, 370), (180, 238, 238), (197, 246, 238),
              size=15, font=SERIF, rotate=True, erase_tolerance=121, clone_y=-82),
    15: Label((88, 24, 170, 46), (89, 25, 171, 44), (82, 0, 90), (74, 0, 90),
              size=14, erase_tolerance=100),
    16: Label((102, 3, 174, 28), (106, 4, 205, 28), (98, 82, 0), (205, 213, 82),
              size=16, font=FONT),
    29: Label((11, 304, 293, 359), (12, 306, 292, 357), WHITE, (8, 8, 8),
              align='center', size=39, font=str(HANDWRITING)),
}
FOOTERS = {
    10: Label((214, 370, 304, 384), (214, 370, 300, 384), (16, 0, 32), WHITE, 'right'),
    11: Label((204, 362, 291, 378), (204, 362, 287, 378), WHITE, (49, 65, 246), 'right'),
    12: Label((208, 361, 296, 378), (208, 361, 292, 378), WHITE, (205, 32, 32), 'right'),
    13: Label((9, 361, 94, 378), (12, 361, 98, 378), WHITE, (172, 49, 90)),
    14: Label((197, 372, 296, 384), (204, 371, 286, 384), (0, 32, 49), (180, 238, 238), 'right'),
    15: Label((211, 366, 303, 382), (211, 366, 298, 382), CREAM, BLUE, 'right'),
    16: Label((211, 367, 304, 383), (211, 367, 296, 383), (98, 82, 0), (205, 213, 82), 'right'),
    25: Label((7, 365, 91, 378), (8, 364, 100, 379), (82, 65, 213), (57, 49, 180), erase_tolerance=95),
    26: Label((215, 369, 304, 384), (213, 369, 298, 384), (246, 131, 16), (131, 65, 0),
              'right', erase_tolerance=105),
    29: Label((216, 365, 304, 382), (214, 365, 298, 382), WHITE, (8, 8, 8), 'right'),
}


def render_mask(label, text, maximum, font_path):
    x, y, right, bottom = label.dest
    width, height = right - x, bottom - y
    size = (height, width) if label.rotate else (width, height)
    mask = Image.new('L', size)
    draw = ImageDraw.Draw(mask)
    for px in range(maximum, 7, -1):
        font = ImageFont.truetype(font_path, px)
        x0, y0, x1, y1 = draw.textbbox((0, 0), text, font=font)
        text_width, text_height = x1 - x0, y1 - y0
        if text_width <= mask.width - 2 and text_height <= mask.height - 2:
            break
    else:
        raise ValueError(f'Label does not fit at {label.dest}: {text}')
    inset = {'left': 1, 'right': mask.width - text_width - 1, 'center': (mask.width - text_width) // 2}[label.align]
    draw.text((inset - x0, (mask.height - text_height) // 2 - y0), text, fill=255, font=font)
    if label.rotate:
        mask = mask.transpose(Image.Transpose.ROTATE_270)
    return np.asarray(mask).astype(np.float32) / 255


def patch_face(raw, card, copy):
    face = get_face(raw)
    pixels = face['pixels'].copy()
    palette = rgb_palette(face)
    rgb = palette[pixels]
    indices = np.flatnonzero(face['palette'])
    lookup = cKDTree(palette[indices])
    title = copy['artists'].get(str(card)) or copy['captions'].get(str(card))
    footer = copy['card_number'].format(number=card)
    labels = [(BYLINES[card], title, BYLINES[card].size, BYLINES[card].font)] if title else []
    labels.append((FOOTERS[card], footer, 10, FONT))
    owned = []
    for label, text, maximum, font in labels:
        x, y, right, bottom = label.source
        source = np.s_[y:bottom, x:right]
        if label.erase_tolerance:
            original = rgb[source]
            # Card 26's cyan field varies in red, while the number's
            # antialiasing reduces the green or blue channel as well.
            mask = (original[:, :, 1:].min(axis=2) < 255 if card == 26
                    else color_mask(original, label.background, label.erase_tolerance))
            if np.count_nonzero(mask) < 25:
                raise ValueError(f'Expected old ink on card {card} at {label.source}')
            mask = binary_dilation(mask, iterations=2 if title == text else 1)
            if label.clone_y:
                # Sample the adjacent textured margin.
                pixels[source][mask] = face['pixels'][y + label.clone_y:bottom + label.clone_y, x:right][mask]
            else:
                dirty = np.zeros(pixels.shape, dtype=bool)
                dirty[source] = mask
                restore_ink_background(rgb, dirty, lookup, indices, pixels)
        else:
            pixels[source] = indices[lookup.query(label.background)[1]]
        owned.append((x, y, right - x, bottom - y))

        x, y, right, bottom = label.dest
        target = pixels[y:bottom, x:right]
        alpha = render_mask(label, text, maximum, font)
        ink = alpha > 0
        opacity = alpha[ink, None]
        blended = palette[target[ink]] * (1 - opacity) + np.array(label.color) * opacity
        target[ink] = indices[lookup.query(blended)[1]]
        owned.append((x, y, right - x, bottom - y))

    _, first, inverse = np.unique(face['palette'], return_index=True, return_inverse=True)
    modified = pixels != face['pixels']
    pixels[modified] = first[inverse[pixels[modified]]]
    result = bytearray(raw)
    replace_pixels(result, face, pixels, owned)
    start = face['offset']
    end = start + WIDTH * HEIGHT
    if result[:start] != raw[:start] or result[end:] != raw[end:]:
        raise ValueError(f'Edit altered palette or TIM metadata on card {card}')
    return bytes(result), Image.fromarray(palette[pixels])


def patch_archive(stored, copy, accelerator):
    extents = card_extents(stored)
    if set(copy['artists']) != {str(card) for card in range(10, 17)} or set(copy['captions']) != {'29'}:
        raise ValueError('Unexpected illustration batch content')
    result, previews, profiles = bytearray(stored), {}, {}
    for card in NUMBERS:
        start, end = extents[card - 1]
        original = stored[start:end]
        try:
            painted, previews[card] = patch_face(decode(original)[0], card, copy)
            replacement, profiles[card] = encoded_art(original, painted, accelerator, fit_tail=True)
        except ValueError as error:
            raise ValueError(f'Card {card}: {error}') from error
        result[start:end] = replacement
    changed = [card for card, (start, end) in enumerate(extents, 1) if result[start:end] != stored[start:end]]
    if changed != list(NUMBERS) or result[:2048] != stored[:2048] or len(result) != len(stored):
        raise ValueError('Unexpected archive changes')
    return bytes(result), previews, profiles


def build(master, output, accelerator):
    if os.environ.get('JG2_MASTER', MASTER).lower() != MASTER:
        raise ValueError('JG2_MASTER must identify v174')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v174 BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    require_catalog(source)
    copy = json.loads(COPY.read_text(encoding='utf-8'))
    archive, previews, profiles = patch_archive(source.record(ARCHIVE), copy, accelerator)
    replacements = {ARCHIVE: archive}
    require_catalog(source, replacements)

    output.mkdir(parents=True)
    for card, preview in previews.items():
        preview.save(output / f'card-{card:02}-preview.png')
    target = output / 'justice-gakuen2-v175.bin'
    changed = install_records(source, target, replacements)
    catalog = verify_disc(source, target, replacements, changed)
    if file_sha(master) != MASTER:
        raise ValueError('Master changed during the build')
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii')
    )
    report = dict(master_sha256=MASTER, output_sha256=file_sha(target), archive=ARCHIVE,
                  cards=profiles, catalog_entries=catalog['bound_entries'], changed_sectors=changed,
                  native_gameplay='pending')
    (output / 'bonus-card-illustrations-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'v175 {report["output_sha256"]}, {len(changed)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator)
