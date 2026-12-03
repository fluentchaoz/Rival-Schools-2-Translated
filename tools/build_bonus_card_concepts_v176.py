"""Localize the first nine collectible character and school concept cards."""

import argparse
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation, maximum_filter
from scipy.spatial import cKDTree

from build_bonus_card_credits_v173 import color_mask, restore_ink_background
from build_bonus_card_illustrations_v175 import Label, render_mask
from build_bonus_card_letters_v172 import ARCHIVE, HEIGHT, WIDTH, card_extents, get_face
from build_bonus_text_v169 import BOLD, FONT, encoded_art
from build_practice_v30 import replace_pixels, rgb_palette
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha


MASTER = '0be0a54a2b1a195be9d2eb2d5b9405b5fba80453add315b846b3b2d5bb18c3c8'
COPY = Path(__file__).resolve().parents[1] / 'translations' / 'bonus_card_concepts_en.json'
CARDS = range(1, 10)
DARK = (18, 16, 24)
WHITE = (255, 255, 255)
GOLD = (238, 213, 139)
MINT = (156, 230, 148)
CYAN = (156, 222, 255)

# Source rectangles are (left, top, right, bottom), followed by the sampled
# ink color, color tolerance and mask radius for its antialiasing/shadow.
INK = {
    1: [((221, 25, 290, 231), (190, 131, 197), 93, 6), ((18, 153, 91, 351), (197, 164, 98), 84, 2)],
    2: [((178, 174, 288, 214), (8, 35, 239), 69, 2), ((180, 216, 287, 363), (106, 205, 255), 65, 5)],
    3: [((13, 16, 64, 364), (90, 8, 8), 25, 1), ((238, 17, 292, 357), (90, 8, 8), 25, 1),
        ((56, 268, 264, 358), (230, 172, 172), 65, 4)],
    4: [((238, 15, 268, 154), (238, 238, 238), 83, 3), ((267, 14, 285, 126), (74, 16, 24), 46, 2),
        ((40, 183, 85, 358), (139, 197, 123), 77, 5), ((196, 181, 274, 365), (131, 197, 115), 77, 5)],
    5: [((29, 264, 162, 309), (255, 123, 131), 63, 4), ((7, 310, 193, 371), (255, 156, 65), 78, 4)],
    6: [((137, 247, 272, 295), (139, 230, 131), 83, 5), ((122, 296, 301, 363), (180, 189, 246), 77, 4)],
    7: [((21, 177, 48, 291), (246, 246, 164), 82, 3), ((263, 17, 287, 152), (246, 246, 164), 82, 3),
        ((18, 289, 227, 367), (131, 255, 131), 98, 5), ((126, 206, 158, 231), (16, 16, 24), 57, 1)],
    8: [((109, 24, 286, 59), (213, 139, 57), 90, 6), ((15, 316, 290, 366), (32, 230, 57), 78, 5)],
    9: [((105, 23, 288, 60), (82, 205, 148), 85, 6), ((14, 300, 293, 365), (131, 213, 222), 76, 5)],
}

# English headline box, fill, maximum font size, and rotation (clockwise).
HEADLINES = {
    1: [((227, 40, 281, 224), (222, 164, 230), 36, 90)],
    2: [((176, 173, 291, 192), CYAN, 13, 0), ((176, 192, 291, 214), WHITE, 16, 0)],
    3: [((14, 18, 64, 366), GOLD, 30, -90), ((240, 18, 291, 350), GOLD, 27, 90)],
    4: [((265, 12, 287, 161), GOLD, 15, 90), ((235, 16, 265, 183), WHITE, 22, 90)],
    5: [((19, 264, 194, 284), (255, 172, 156), 14, 0), ((19, 282, 194, 307), (255, 148, 131), 18, 0)],
    6: [((128, 246, 289, 266), GOLD, 14, 0), ((126, 266, 290, 291), MINT, 18, 0)],
    7: [((15, 175, 54, 289), GOLD, 19, -90), ((260, 19, 290, 151), GOLD, 16, 90),
        ((122, 207, 164, 230), (24, 24, 41), 10, 0)],
    8: [((98, 25, 288, 58), GOLD, 20, 0)],
    9: [((102, 25, 288, 58), MINT, 20, 0)],
}

# Panel box, note slice, body color, and maximum body font size.
PANELS = {
    1: [((17, 151, 96, 359), slice(None), GOLD, 14)],
    2: [((177, 216, 288, 365), slice(None), CYAN, 15)],
    3: [((57, 270, 246, 366), slice(None), (255, 213, 205), 15)],
    4: [((194, 185, 271, 352), slice(0, 1), MINT, 14), ((17, 185, 86, 355), slice(1, 2), MINT, 13)],
    5: [((8, 307, 196, 374), slice(None), GOLD, 14)],
    6: [((116, 296, 302, 364), slice(None), CYAN, 14)],
    7: [((22, 291, 224, 361), slice(None), MINT, 15)],
    8: [((15, 317, 289, 366), slice(None), MINT, 16)],
    9: [((14, 302, 296, 366), slice(None), CYAN, 16)],
}


def wrap(text, font, width):
    lines = []
    line = ''
    for word in text.split():
        if font.getlength(word) > width:
            return []
        candidate = f'{line} {word}' if line else word
        if font.getlength(candidate) > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return lines + [line] if line else lines


def panel_mask(width, height, notes, maximum):
    for size in range(maximum, 9, -1):
        font = ImageFont.truetype(FONT, size)
        heading = ImageFont.truetype(FONT if width < 80 else BOLD, min(12, size))
        pitch = max(font.getbbox('Mg')[3] - font.getbbox('Mg')[1] + 2, size)
        groups = [(role.upper(), wrap(text, font, width - 8)) for role, text in notes]
        count = sum(len(lines) + bool(role) for role, lines in groups)
        if (all(lines and heading.getlength(role) <= width - 8 for role, lines in groups)
                and count * pitch + 4 <= height):
            break
    else:
        raise ValueError(f'English notes do not fit a {width}x{height} panel')
    mask = Image.new('L', (width, height))
    draw = ImageDraw.Draw(mask)
    y = 3
    for role, lines in groups:
        if role:
            draw.text((4, y), role, font=heading, fill=255, anchor='lt')
            y += pitch
        for line in lines:
            draw.text((4, y), line, font=font, fill=255, anchor='lt')
            y += pitch
    return np.asarray(mask).astype(np.float32) / 255


def paint(pixels, palette, lookup, indices, box, alpha, fill, outline=DARK):
    x, y, right, bottom = box
    region = pixels[y:bottom, x:right]
    if outline is not None:
        stroke = maximum_filter(alpha, size=3)
        visible = stroke > 0
        weight = stroke[visible, None]
        colors = palette[region[visible]] * (1 - weight) + np.array(outline) * weight
        region[visible] = indices[lookup.query(colors)[1]]
    visible = alpha > 0
    weight = alpha[visible, None]
    colors = palette[region[visible]] * (1 - weight) + np.array(fill) * weight
    region[visible] = indices[lookup.query(colors)[1]]
    return x, y, right - x, bottom - y


def patch_face(raw, card, copy):
    face = get_face(raw)
    pixels = face['pixels'].copy()
    palette = rgb_palette(face)
    rgb = palette[pixels]
    indices = np.flatnonzero(face['palette'])
    lookup = cKDTree(palette[indices])
    dirty = np.zeros(pixels.shape, dtype=bool)
    owned = []
    for (x, y, right, bottom), ink, tolerance, radius in INK[card]:
        here = np.s_[y:bottom, x:right]
        detected = color_mask(rgb[here], ink, tolerance)
        if np.count_nonzero(detected) < 35:
            raise ValueError(f'Source ink not found on card {card} at {x},{y}')
        dirty[here] |= binary_dilation(detected, iterations=radius)
        owned.append((x, y, right - x, bottom - y))
    if card == 8:
        # The last punctuation dot is too dark to match the green ink.
        dirty[353:364, 215:232] = True
        owned.append((215, 353, 17, 11))
    restore_ink_background(rgb, dirty, lookup, indices, pixels)

    for (box, fill, size, rotation), name in zip(HEADLINES[card], copy['headings'], strict=True):
        label = Label(box, box, DARK, fill, align='center', rotate=bool(rotation), size=size, font=BOLD)
        alpha = render_mask(label, name, size, BOLD)
        if rotation < 0:
            alpha = alpha[::-1, ::-1]
        outline = None if name == 'TRAINEE' else DARK
        owned.append(paint(pixels, palette, lookup, indices, box, alpha, fill, outline))

    for box, group, color, size in PANELS[card]:
        x, y, right, bottom = box
        notes = copy['notes'][group]
        if card in {5, 6}:
            notes = [('', f'[{role}] {text}') for role, text in notes]
        alpha = panel_mask(right - x, bottom - y, notes, size)
        owned.append(paint(pixels, palette, lookup, indices, box, alpha, color))

    x, right = (4, 95) if card == 6 else (201, 304)
    footer = (x, 367, right, 384)
    pixels[367:384, x:right] = indices[lookup.query((24, 16, 32))[1]]
    footer_label = Label(footer, footer, DARK, WHITE, align='left' if card == 6 else 'right')
    alpha = render_mask(footer_label, f'CARD NO. {card:02}', 10, FONT)
    owned.append(paint(pixels, palette, lookup, indices, footer, alpha, GOLD, None))

    _, first, inverse = np.unique(face['palette'], return_index=True, return_inverse=True)
    changed = pixels != face['pixels']
    pixels[changed] = first[inverse[pixels[changed]]]
    result = bytearray(raw)
    replace_pixels(result, face, pixels, owned)
    start = face['offset']
    end = start + WIDTH * HEIGHT
    if result[:start] != raw[:start] or result[end:] != raw[end:]:
        raise ValueError(f'Edit altered palette or TIM metadata on card {card}')
    return bytes(result), Image.fromarray(palette[pixels])


def patch_archive(stored, copy, accelerator):
    extents = card_extents(stored)
    if set(copy) != {f'{card:02}' for card in CARDS}:
        raise ValueError('Expected English for cards 01–09')
    result, previews, profiles = bytearray(stored), {}, {}
    for card in CARDS:
        start, end = extents[card - 1]
        original = stored[start:end]
        try:
            painted, previews[card] = patch_face(decode(original)[0], card, copy[f'{card:02}'])
            replacement, profiles[card] = encoded_art(original, painted, accelerator, fit_tail=True)
        except ValueError as error:
            raise ValueError(f'Card {card:02}: {error}') from error
        result[start:end] = replacement
    changed = [card for card, (start, end) in enumerate(extents, 1) if result[start:end] != stored[start:end]]
    if changed != list(CARDS) or result[:2048] != stored[:2048] or len(result) != len(stored):
        raise ValueError('Unexpected archive changes')
    return bytes(result), previews, profiles


def build(master, output, accelerator):
    if os.environ.get('JG2_MASTER', MASTER).lower() != MASTER:
        raise ValueError('JG2_MASTER must identify v175')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v175 BIN')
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
    target = output / 'justice-gakuen2-v176.bin'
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
    (output / 'bonus-card-concepts-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'v176 {report["output_sha256"]}, {len(changed)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator)
