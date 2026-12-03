"""Localize animation credits on the nine illustrated Bonus cards."""

import argparse
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter
from scipy.spatial import cKDTree

from build_bonus_card_letters_v172 import ARCHIVE, HEIGHT, WIDTH, card_extents, get_face
from build_bonus_text_v169 import BOLD, FONT, encoded_art
from build_practice_v30 import replace_pixels, rgb_palette
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha


MASTER = '6af7966096fe22cde944fce922d6c4c73c4b6af071c07eaa6f69de39a9128aa3'
COPY = Path(__file__).resolve().parents[1] / 'translations' / 'bonus_card_credits_en.json'
CARDS = range(50, 59)

# Source ink windows are (left, top, right, bottom). The window for each
# line limits erasure where the same palette color also appears in the art.
INK_WINDOWS = {
    50: [(1, 291, 304, 309), (1, 308, 304, 327), (1, 326, 209, 345), (1, 344, 168, 363)],
    51: [(4, 298, 300, 316), (4, 315, 300, 334), (4, 332, 222, 352), (4, 348, 172, 367)],
    52: [(6, 234, 197, 255), (5, 257, 198, 277), (6, 279, 254, 299),
         (6, 301, 140, 321), (6, 323, 272, 343), (6, 346, 222, 365)],
    53: [(2, 230, 254, 248), (46, 259, 302, 277), (2, 289, 174, 307), (160, 320, 304, 337)],
    54: [(83, 125, 230, 141), (69, 142, 239, 157), (109, 157, 203, 173),
         (144, 173, 158, 189), (110, 190, 201, 205), (102, 206, 208, 221),
         (94, 222, 217, 237), (72, 238, 235, 254), (69, 255, 236, 271)],
    55: [(140, 1, 281, 16), (140, 17, 281, 32), (168, 32, 254, 47),
         (201, 48, 220, 63), (121, 63, 303, 77), (156, 78, 268, 92),
         (159, 92, 266, 107), (134, 106, 290, 123)],
    56: [(34, 167, 170, 185), (34, 195, 170, 212), (58, 224, 144, 241),
         (93, 238, 110, 254), (15, 252, 189, 270), (47, 281, 157, 299),
         (52, 309, 151, 327), (82, 336, 120, 353), (45, 351, 157, 368)],
    57: [(8, 187, 297, 203), (8, 203, 297, 220), (8, 218, 266, 237), (8, 234, 184, 250)],
    58: [(7, 310, 299, 328), (7, 327, 299, 345), (7, 344, 254, 361), (7, 360, 168, 376)],
}

# Source core ink, mask radius, English ink and outline. Match the source
# card's colors, including dark lettering on the orange and lilac cards.
INK = {
    50: ((246, 255, 0), 3, (246, 255, 0), (8, 16, 49)),
    51: ((255, 205, 0), 6, (255, 205, 0), (57, 24, 8)),
    52: ((255, 255, 255), 6, (255, 255, 255), (123, 0, 90)),
    53: ((255, 255, 0), 1, (255, 255, 0), (106, 16, 139)),
    54: ((255, 255, 255), 5, (255, 255, 255), (82, 32, 148)),
    55: ((0, 0, 0), 4, (8, 8, 0), (255, 205, 123)),
    56: ((255, 255, 255), 7, (255, 255, 255), (0, 65, 98)),
    57: ((255, 255, 255), 6, (255, 255, 255), (49, 32, 74)),
    58: ((57, 0, 32), 5, (57, 0, 32), (238, 222, 238)),
}

# English text placement uses the native credits band or stack. Card 53
# has four separate colored rules and alternates left and right alignment.
PLACEMENT = {
    50: (5, 300, [292, 310, 328, 346], 'left'),
    51: (6, 298, [299, 316, 333, 350], 'left'),
    52: (8, 258, [240, 260, 279, 301, 325, 346], 'left'),
    53: (5, 299, [231, 261, 291, 321], 'staggered'),
    54: (65, 239, [124, 143, 162, 181, 200, 219, 238, 257], 'center'),
    55: (121, 299, [3, 18, 33, 48, 63, 78, 93, 108], 'center'),
    56: (15, 186, [170, 195, 220, 244, 269, 294, 319, 345], 'center'),
    57: (9, 295, [188, 204, 220, 236], 'left'),
    58: (8, 296, [308, 323, 338, 353], 'left'),
}


def color_mask(rgb, target, tolerance):
    return (np.abs(rgb.astype(np.int16) - target).max(axis=2) <= tolerance)


def restore_ink_background(rgb, dirty, lookup, indices, pixels):
    nearest = distance_transform_edt(dirty, return_distances=False, return_indices=True)
    restored = rgb[tuple(nearest)].astype(np.float32)
    for _ in range(36):
        softened = gaussian_filter(restored, (1.0, 1.0, 0))
        restored[dirty] = softened[dirty]
    pixels[dirty] = indices[lookup.query(restored[dirty])[1]]


def caption_lines(copy, card, line_count):
    pair = copy['characters'][str(card)]
    title = f'{copy["title"]} / {copy["platform"]}'
    studio = f'{copy["production"]} / {copy["studio"]}'
    if line_count == 4:
        return (title, copy['animation'], f'{copy["design"]} / {pair}', studio)
    opening_ending, animation = copy['animation'].rsplit(' ', 1)
    if line_count == 6:
        return (title, opening_ending, animation, copy['design'], pair, studio)
    if line_count == 8:
        return (copy['title'], f'{copy["platform"]} EDITION', opening_ending, animation,
                copy['design'], pair, copy['production'], copy['studio'])
    raise ValueError(f'Unsupported animation credit layout for card {card}')


def lettering(pixels, text, colors, left, right, top, align, *, maximum=16, small=False):
    mask = Image.new('L', (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(mask)
    for size in range(maximum, (6 if small else 10), -1):
        font = ImageFont.truetype(FONT if small else BOLD, size)
        x0, y0, x1, y1 = draw.textbbox((0, 0), text, font=font)
        width = x1 - x0
        if width <= right - left and top + y1 - y0 < HEIGHT - 1:
            break
    else:
        raise ValueError(f'Animation credit does not fit: {text}')
    x = {'left': left, 'center': (left + right - width) // 2, 'right': right - width}[align]
    draw.text((x - x0, top - y0), text, font=font, fill=255)
    letters = np.asarray(mask) >= 100
    stroke = binary_dilation(letters, iterations=1 if small else 2)
    pixels[stroke] = colors[1]
    pixels[letters] = colors[0]
    return stroke


def patch_face(raw, card, copy):
    face = get_face(raw)
    pixels = face['pixels'].copy()
    palette = rgb_palette(face)
    rgb = palette[pixels]
    indices = np.flatnonzero(face['palette'])
    lookup = cKDTree(palette[indices])
    source_color, radius, fill, outline = INK[card]
    core = color_mask(rgb, source_color, 23)
    red, green, blue = rgb.astype(np.int16).transpose(2, 0, 1)
    if card == 50:
        core = (red >= 148) & (green >= 156) & (blue < 80)
    elif card == 52:
        halo = (red > 209) & (green < 181) & (blue > green + 25) & (blue > 173)
        core &= binary_dilation(halo, iterations=3)
    source = np.zeros(pixels.shape, dtype=bool)
    for left, top, right, bottom in INK_WINDOWS[card]:
        source[top:bottom, left:right] = core[top:bottom, left:right]
    if source.sum() < 430:
        raise ValueError(f'Ink identification failed for card {card}')
    dirty = binary_dilation(source, iterations=radius)

    restore_ink_background(rgb, dirty, lookup, indices, pixels)

    left, right, rows, align = PLACEMENT[card]
    colors = indices[lookup.query([fill, outline])[1]]
    footer_top = {54: 373, 55: 366}.get(card, 367)
    footer_left = 220 if card == 54 else 209
    footer_band = np.s_[footer_top:HEIGHT, footer_left:WIDTH]
    for row, (top, text) in enumerate(zip(rows, caption_lines(copy, card, len(rows)), strict=True)):
        line_align = ('right' if row % 2 else 'left') if align == 'staggered' else align
        stroke = lettering(pixels, text, colors, left, right, top, line_align)
        if np.any(stroke[footer_band]):
            raise ValueError(f'Animation credit overlaps card {card} number tag')
        dirty |= stroke
    # The number tag covers the old subpixel lettering at the card edge.
    pixels[footer_band] = indices[lookup.query((24, 16, 32))[1]]
    dirty[footer_band] = True
    footer_color = (238, 172, 172) if card == 58 else (238, 238, 238)
    footer_colors = indices[lookup.query([footer_color, (32, 24, 41)])[1]]
    number = copy['number'].format(number=card)
    dirty |= lettering(pixels, number, footer_colors, footer_left, 299, 375,
                       'right', maximum=10, small=True)

    # Consolidate duplicate color indices where the repaired pixels are
    # written so their streams can fit without a change to the archive table.
    _, first, inverse = np.unique(face['palette'], return_index=True, return_inverse=True)
    pixels[dirty] = first[inverse[pixels[dirty]]]
    ys, xs = np.nonzero(dirty)
    x, y = int(xs.min()), int(ys.min())
    bounds = [(x, y, int(xs.max()) - x + 1, int(ys.max()) - y + 1)]
    if np.any(pixels[~dirty] != face['pixels'][~dirty]):
        raise ValueError(f'Pixel write escaped the credit mask on card {card}')
    result = bytearray(raw)
    replace_pixels(result, face, pixels, bounds)
    start = face['offset']
    end = start + WIDTH * HEIGHT
    if result[:start] != raw[:start] or result[end:] != raw[end:]:
        raise ValueError(f'Card {card} edit altered TIM metadata')
    return bytes(result), Image.fromarray(palette[pixels]), int(dirty.sum())


def patch_cards(stored, copy, accelerator):
    extents = card_extents(stored)
    if set(copy['characters']) != {str(card) for card in CARDS}:
        raise ValueError('Expected credits for cards 50–58')
    result, previews, profiles = bytearray(stored), {}, {}
    for card in CARDS:
        start, end = extents[card - 1]
        original = stored[start:end]
        localized, preview, changed_pixels = patch_face(decode(original)[0], card, copy)
        try:
            replacement, profile = encoded_art(original, localized, accelerator, fit_tail=True)
        except ValueError as error:
            raise ValueError(f'Card {card}: {error}') from error
        result[start:end] = replacement
        profiles[card] = dict(profile, credit_mask_pixels=changed_pixels)
        previews[card] = preview
    start = extents[CARDS.start - 1][0]
    end = extents[CARDS.stop - 2][1]
    if len(result) != len(stored) or result[:start] != stored[:start] or result[end:] != stored[end:]:
        raise ValueError('Card archive directory or neighboring entries changed')
    for card in CARDS:
        _, end = extents[card - 1]
        start, _ = extents[card]
        if result[end:start] != stored[end:start]:
            raise ValueError('Card archive sector padding changed')
    return bytes(result), previews, profiles


def build(master, output, accelerator):
    if os.environ.get('JG2_MASTER', MASTER).lower() != MASTER:
        raise ValueError('JG2_MASTER must identify v172')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v172 BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    require_catalog(source)
    copy = json.loads(COPY.read_text(encoding='utf-8'))
    archive, previews, profiles = patch_cards(source.record(ARCHIVE), copy, accelerator)
    replacements = {ARCHIVE: archive}
    require_catalog(source, replacements)

    output.mkdir(parents=True)
    for card, preview in previews.items():
        preview.save(output / f'card-{card:02}-preview.png')
    target = output / 'justice-gakuen2-v173.bin'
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
    (output / 'bonus-card-credits-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'v173 {report["output_sha256"]}, {len(changed)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator)
