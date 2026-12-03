"""Localize the Akira and Kyoko design notes on Bonus cards 59 and 60."""

import argparse
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageFont
from scipy.ndimage import binary_dilation
from scipy.spatial import cKDTree

from build_bonus_card_credits_v173 import lettering, restore_ink_background
from build_bonus_card_letters_v172 import ARCHIVE, HEIGHT, WIDTH, card_extents, get_face
from build_bonus_text_v169 import FONT, encoded_art
from build_practice_v30 import replace_pixels, rgb_palette
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha


MASTER = 'a3f328314c4cd666d65949f963b92b80d3e5c14136b634a43e965a419cc83373'
COPY = Path(__file__).resolve().parents[1] / 'translations' / 'bonus_card_designs_en.json'
CARDS = (59, 60)
INK_WINDOWS = {
    59: [(30, 254, 170, 272), (30, 275, 239, 294), (30, 296, 262, 315),
         (30, 316, 239, 336), (30, 338, 281, 357)],
    60: [(132, 251, 259, 268), (132, 270, 300, 288), (132, 289, 300, 307),
         (132, 308, 300, 326), (132, 327, 300, 345), (132, 346, 294, 363)],
}
PLACEMENT = {
    59: (32, 280, [255, 277, 299, 321, 343], 18),
    60: (135, 300, [252, 271, 290, 309, 328, 347], 17),
}


def patch_face(raw, card, copy):
    face = get_face(raw)
    pixels = face['pixels'].copy()
    palette = rgb_palette(face)
    rgb = palette[pixels]
    indices = np.flatnonzero(face['palette'])
    lookup = cKDTree(palette[indices])
    white = (rgb.min(axis=2) >= 192) & (rgb.max(axis=2) >= 221)
    ink = np.zeros(pixels.shape, dtype=bool)
    for x, y, right, bottom in INK_WINDOWS[card]:
        ink[y:bottom, x:right] = white[y:bottom, x:right]
    if ink.sum() < 500:
        raise ValueError(f'Expected the original note lettering on card {card}')
    dirty = binary_dilation(ink, iterations=2 if card == 59 else 4)
    if card == 59:
        # These one-pixel rules belong to the translucent Akira note panel.
        dirty[[272, 294, 315, 337]] = False
    restore_ink_background(rgb, dirty, lookup, indices, pixels)

    left, right, rows, maximum = PLACEMENT[card]
    if len(copy['lines']) != len(rows) - 1:
        raise ValueError(f'Unexpected line count on card {card}')
    title = indices[lookup.query([(255, 255, 255), (25, 23, 50)])[1]]
    body = indices[lookup.query([(255, 255, 255), (33, 28, 49)])[1]]
    for size in range(maximum, 12, -1):
        font = ImageFont.truetype(FONT, size)
        if max(font.getlength(line) for line in copy['lines']) <= right - left - 2:
            break
    else:
        raise ValueError(f'Design note exceeds its caption width on card {card}')
    dirty |= lettering(pixels, copy['heading'], title, left, right, rows[0], 'left', maximum=16)
    for y, line in zip(rows[1:], copy['lines'], strict=True):
        dirty |= lettering(pixels, line, body, left, right, y, 'left', maximum=size, small=True)

    if card == 59:
        footer = np.s_[373:HEIGHT, 212:WIDTH]
        colors = [(238, 238, 238), (24, 24, 41)]
        left, right, align = 212, 298, 'right'
    else:
        footer = np.s_[368:381, 0:108]
        colors = [(24, 24, 41), (156, 197, 255)]
        left, right, align = 8, 108, 'left'
    foreground, background = indices[lookup.query(colors)[1]]
    pixels[footer] = background
    dirty[footer] = True
    dirty |= lettering(pixels, f'CARD NO. {card}', (foreground, background), left, right, 374 if card == 59 else 371,
                       align, maximum=10, small=True)

    _, first, inverse = np.unique(face['palette'], return_index=True, return_inverse=True)
    pixels[dirty] = first[inverse[pixels[dirty]]]
    if np.any(pixels[~dirty] != face['pixels'][~dirty]) or np.any(dirty[:245]):
        raise ValueError(f'Pixel write escaped the caption area on card {card}')
    result = bytearray(raw)
    replace_pixels(result, face, pixels, [(0, 245, WIDTH, HEIGHT - 245)])
    start = face['offset'] + 245 * WIDTH
    end = face['offset'] + HEIGHT * WIDTH
    if result[:start] != raw[:start] or result[end:] != raw[end:]:
        raise ValueError(f'Card {card} change reached the art or TIM metadata outside its caption')
    return bytes(result), Image.fromarray(palette[pixels]), size


def patch_archive(stored, copy, accelerator):
    extents = card_extents(stored)
    if set(copy) != {str(card) for card in CARDS}:
        raise ValueError('Expected exactly cards 59 and 60')
    result, previews, profiles = bytearray(stored), {}, {}
    for card in CARDS:
        start, end = extents[card - 1]
        original = stored[start:end]
        painted, previews[card], size = patch_face(decode(original)[0], card, copy[str(card)])
        try:
            replacement, profile = encoded_art(original, painted, accelerator, fit_tail=True)
        except ValueError as error:
            raise ValueError(f'Card {card}: {error}') from error
        result[start:end] = replacement
        profiles[card] = dict(profile, body_font_px=size)
    changed = [number for number, (start, end) in enumerate(extents, 1) if result[start:end] != stored[start:end]]
    if changed != list(CARDS) or result[:2048] != stored[:2048] or len(result) != len(stored):
        raise ValueError('Unexpected archive changes')
    return bytes(result), previews, profiles


def build(master, output, accelerator):
    if os.environ.get('JG2_MASTER', MASTER).lower() != MASTER:
        raise ValueError('JG2_MASTER must identify v173')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v173 BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    require_catalog(source)
    copy = json.loads(COPY.read_text(encoding='utf-8'))
    archive, previews, profiles = patch_archive(source.record(ARCHIVE), copy, accelerator)
    replacements = {ARCHIVE: archive}
    require_catalog(source, replacements)

    output.mkdir(parents=True)
    for card, image in previews.items():
        image.save(output / f'card-{card}-preview.png')
    target = output / 'justice-gakuen2-v174.bin'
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
    (output / 'bonus-card-designs-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'v174 {report["output_sha256"]}, {len(changed)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator)
