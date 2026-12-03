"""Localize the remaining character, illustration, and filmstrip cards."""

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation
from scipy.spatial import cKDTree

from build_bonus_card_concepts_v176 import DARK, WHITE, paint, panel_mask
from build_bonus_card_credits_v173 import color_mask, restore_ink_background
from build_bonus_card_illustrations_v175 import Label, SERIF, render_mask
from build_bonus_card_letters_v172 import ARCHIVE, HEIGHT, WIDTH, card_extents, get_face
from build_bonus_text_v169 import BOLD, FONT, encoded_art
from build_practice_v30 import replace_pixels, rgb_palette
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha


MASTER = 'd63b451b43f9a0c386d14d9543349aa356265b60d1a00f5339257f34bb6ac36f'
COPY = Path(__file__).resolve().parents[1] / 'translations' / 'bonus_card_gallery_en.json'
CARDS = (17, 18, 19, 20, 21, 22, 23, 24, 27, 28)


@dataclass(frozen=True)
class Ink:
    box: tuple
    color: tuple
    tolerance: int
    radius: int
    clone_margin: bool = False


# Limit cleanup to the original lettering. On #17 the horizontal paper
# grain repeats across the card and can be sampled from its right margin.
INK = {
    17: [Ink((26, 27, 137, 228), (45, 106, 131), 139, 6, True),
         Ink((23, 229, 128, 365), (98, 8, 65), 102, 2, True)],
    18: [Ink((125, 258, 263, 284), (230, 41, 156), 120, 5),
         Ink((102, 283, 288, 362), (230, 123, 172), 77, 4)],
    19: [Ink((14, 260, 291, 286), (255, 115, 0), 96, 5),
         Ink((26, 293, 286, 347), (0, 180, 24), 86, 5)],
    21: [Ink((83, 243, 94, 254), WHITE, 97, 2), Ink((150, 219, 158, 230), WHITE, 97, 2)],
    23: [Ink((261, 164, 286, 178), WHITE, 91, 3)],
    24: [Ink((14, 40, 49, 74), WHITE, 79, 6), Ink((67, 40, 104, 74), WHITE, 79, 6),
         Ink((110, 41, 141, 120), WHITE, 79, 6), Ink((14, 76, 101, 273), WHITE, 79, 6)],
    27: [Ink((17, 231, 104, 257), WHITE, 71, 5),
         Ink((35, 261, 284, 368), WHITE, 73, 5)],
    28: [Ink((264, 103, 302, 263), (0, 139, 139), 98, 0)],
}

# Lettering boxes use (left, top, right, bottom).
TITLES = {
    17: Label((26, 34, 132, 226), (26, 34, 132, 226), (0, 65, 131), (0, 172, 189),
              'center', size=53, font=SERIF, rotate=True),
    18: Label((108, 257, 271, 283), (108, 257, 271, 283), DARK, (246, 41, 172),
              'center', size=17, font=BOLD),
    19: Label((13, 261, 290, 286), (13, 261, 290, 286), (57, 8, 98), (255, 156, 41),
              'center', size=20, font=BOLD),
    24: Label((20, 41, 145, 66), (20, 41, 145, 66), (0, 98, 222), WHITE, size=18, font=BOLD),
    27: Label((18, 226, 114, 254), (18, 226, 114, 254), (0, 74, 41), WHITE, size=15, font=BOLD),
    28: Label((264, 103, 302, 263), (264, 103, 302, 263), DARK, (0, 156, 156),
              'center', size=31, font=SERIF, rotate=True),
}
PANELS = {
    17: ((23, 231, 136, 362), (90, 8, 65), (255, 189, 238), 16),
    18: ((105, 282, 290, 361), (246, 180, 222), DARK, 15),
    19: ((23, 288, 289, 354), (189, 255, 131), (0, 16, 74), 15),
    24: ((16, 75, 111, 265), WHITE, (0, 82, 205), 13),
    27: ((29, 260, 288, 368), WHITE, (0, 74, 41), 15),
}

FLAT_FRAMES = {
    20: [(14, 108, 55, 147), (92, 67, 133, 106), (170, 109, 211, 148), (248, 150, 289, 188),
         (14, 231, 55, 270), (92, 273, 133, 311), (170, 232, 211, 270), (248, 273, 289, 311)],
    23: [(124, 84, 172, 119), (238, 140, 286, 174), (124, 195, 172, 226),
         (237, 249, 286, 282), (124, 306, 179, 353)],
}

# Clockwise frame corners on #21. The two red frames read from upper left
# to lower right. The three blue frames read from lower left to upper right.
CURVED_FRAMES = [
    ((51, 135), (88, 111), (109, 132), (73, 157)),
    ((203, 257), (229, 214), (244, 235), (218, 277)),
    ((46, 241), (63, 221), (101, 234), (78, 259)),
    ((113, 205), (130, 192), (159, 210), (145, 234)),
    ((168, 98), (192, 70), (214, 99), (185, 126)),
]
WORDMARKS = [(18, 29, 75, 45), (18, 301, 75, 316), (18, 342, 75, 356), (18, 357, 75, 373)]
FOOTERS = {
    17: ((205, 370, 293, 383), (41, 16, 32), None),
    18: ((10, 370, 97, 384), (255, 238, 205), None),
    19: ((207, 369, 295, 383), (131, 41, 16), None),
    20: ((218, 4, 304, 17), WHITE, (24, 24, 24)),
    21: ((1, 2, 87, 17), WHITE, (24, 24, 24)),
    22: ((215, 365, 304, 383), (255, 131, 32), (0, 0, 0)),
    23: ((210, 366, 302, 383), WHITE, (24, 24, 24)),
    24: ((216, 369, 304, 383), (0, 49, 246), None),
    27: ((203, 368, 294, 383), (255, 255, 189), None),
    28: ((211, 355, 303, 377), (32, 24, 24), None),
}


def curved_mask(text, quad):
    """Project a flat caption into the quadrilateral of a curved film frame."""
    box = (min(x for x, _ in quad), min(y for _, y in quad),
           max(x for x, _ in quad) + 1, max(y for _, y in quad) + 1)
    x0, y0, x1, y1 = box
    width, height = 64, 48
    equations, outputs = [], []
    for (x, y), (u, v) in zip(quad, ((0, 0), (width, 0), (width, height), (0, height))):
        x, y = x - x0, y - y0
        equations.extend([(x, y, 1, 0, 0, 0, -u * x, -u * y), (0, 0, 0, x, y, 1, -v * x, -v * y)])
        outputs.extend([u, v])
    coeffs = np.linalg.solve(equations, outputs)
    plane = (0, 0, width, height)
    label = Label(plane, plane, DARK, WHITE, align='center')
    flat = render_mask(label, text, 23, BOLD)
    projected = Image.fromarray((flat * 255).astype(np.uint8)).transform(
        (x1 - x0, y1 - y0), Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BICUBIC)
    mask = Image.new('L', projected.size)
    ImageDraw.Draw(mask).polygon([(x - x0, y - y0) for x, y in quad], fill=255)
    return box, np.asarray(projected, dtype=np.float32) / 255, np.asarray(mask) > 0


def patch_face(raw, card, copy):
    face = get_face(raw)
    pixels = face['pixels'].copy()
    palette = rgb_palette(face)
    rgb = palette[pixels]
    indices = np.flatnonzero(face['palette'])
    lookup = cKDTree(palette[indices])
    dirty = np.zeros(pixels.shape, dtype=bool)
    owned, letters = [], []

    def mark(box, mask, radius=0, clip=None):
        x, y, right, bottom = box
        if np.count_nonzero(mask) < 6:
            raise ValueError(f'Expected source text at {box}')
        if radius:
            mask = binary_dilation(mask, iterations=radius)
        if clip is not None:
            mask &= clip
        dirty[y:bottom, x:right] |= mask
        owned.append((x, y, right - x, bottom - y))

    def label(box, text, size, font, fill, outline=None, *, align='center'):
        spec = Label(box, box, DARK, fill, align=align)
        letters.append((box, render_mask(spec, text, size, font), fill, outline))

    for ink in INK.get(card, ()):
        x, y, right, bottom = ink.box
        src = np.s_[y:bottom, x:right]
        mask = color_mask(rgb[src], ink.color, ink.tolerance)
        if ink.clone_margin:
            mask = binary_dilation(mask, iterations=ink.radius)
            if np.count_nonzero(mask) < 6:
                raise ValueError(f'Expected source text at {ink.box}')
            columns = 251 + np.arange(right - x) % 34
            pixels[src][mask] = face['pixels'][y:bottom, columns][mask]
            owned.append((x, y, right - x, bottom - y))
        else:
            mark(ink.box, mask, ink.radius)

    if spec := TITLES.get(card):
        alpha = render_mask(spec, copy['title'], spec.size, spec.font)
        letters.append((spec.dest, alpha, spec.color, spec.background if card != 28 else None))
    if panel := PANELS.get(card):
        box, fill, outline, size = panel
        x, y, right, bottom = box
        notes = copy['notes']
        if card in {19, 27}:
            notes = [('', f'[{role}] {text}') for role, text in notes]
        alpha = panel_mask(right - x, bottom - y, notes, size)
        letters.append((box, alpha, fill, outline))
    for box, text in zip(FLAT_FRAMES.get(card, ()), copy.get('frames', ()) if card != 21 else (), strict=True):
        x, y, right, bottom = box
        mark(box, rgb[y:bottom, x:right].min(axis=2) > 166, 4)
        label(box, text, 24, BOLD, WHITE, (127, 144, 144))
    if card == 21:
        for quad, text in zip(CURVED_FRAMES, copy['frames'], strict=True):
            box, alpha, clip = curved_mask(text, quad)
            x, y, right, bottom = box
            mark(box, (rgb[y:bottom, x:right].min(axis=2) > 157) & clip, 4, clip)
            letters.append((box, alpha, WHITE, (123, 139, 139)))

    footer, fill, background = FOOTERS[card]
    x, y, right, bottom = footer
    if background is None:
        mark(footer, color_mask(rgb[y:bottom, x:right], fill, 100), 1)
    label(footer, f'CARD NO. {card:02}', 10, FONT, fill, align='left' if card in {18, 21} else 'right')
    if dirty.any():
        restore_ink_background(rgb, dirty, lookup, indices, pixels)
    if background is not None:
        pixels[y:bottom, x:right] = indices[lookup.query(background)[1]]
        owned.append((x, y, right - x, bottom - y))
    if card == 23:
        black = indices[lookup.query((0, 0, 0))[1]]
        for box, text in zip(WORDMARKS, copy['wordmarks'], strict=True):
            x, y, right, bottom = box
            pixels[y:bottom, x:right] = black
            owned.append((x, y, right - x, bottom - y))
            label(box, text, 11, BOLD, WHITE)
    for box, alpha, fill, outline in letters:
        owned.append(paint(pixels, palette, lookup, indices, box, alpha, fill, outline))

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
        raise ValueError('Unexpected set of gallery translations')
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
        raise ValueError('JG2_MASTER must identify v176')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v176 BIN')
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
    target = output / 'justice-gakuen2-v177.bin'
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
    (output / 'bonus-card-gallery-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'v177 {report["output_sha256"]}, {len(changed)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator)
