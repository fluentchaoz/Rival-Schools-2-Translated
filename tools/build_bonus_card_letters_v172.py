"""Localize the 20 letter cards in the Bonus collection."""

import argparse
import json
import os
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree

from build_bonus_text_v169 import encoded_art
from build_practice_v30 import replace_pixels, rgb_palette, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha


MASTER = '7e50ff946ba0edf53b24fa3a1de5877f864662ae08240346cf8b03eee9740210'
COPY = Path(__file__).resolve().parents[1] / 'translations' / 'bonus_card_letters_en.json'
ARCHIVE = 'DAT2/CARD.BIZ'
FONT = Path('C:/Windows/Fonts/segoepr.ttf')
BOLD = Path('C:/Windows/Fonts/segoeprb.ttf')
LETTERS = range(30, 50)
COMPACT_PALETTE_CARDS = {34, 35}
PAPER_Y = 224
WIDTH, HEIGHT = 304, 384
RULE_LEFT, RULE_RIGHT = 17, 288


def card_extents(stored):
    """Read the 60 faces and the four posters that follow them."""
    if len(stored) < 2048 or any(stored[64 * 8:2048]):
        raise ValueError('Unexpected card archive directory')
    ends = []
    previous_end = 2048
    for offset, size in struct.iter_unpack('<II', stored[:64 * 8]):
        end = offset + size
        if offset % 2048 or offset < previous_end or not size or end > len(stored):
            raise ValueError('Invalid card archive extent')
        ends.append((offset, end))
        previous_end = end
    return ends


def get_face(raw):
    face = tim(raw, 0)
    if (face['width'], face['height'], face['mode'], face['x'], face['y']) != (WIDTH, HEIGHT, 1, 768, 0):
        raise ValueError('Unexpected collectible card geometry')
    return face


def rules_for(rgb):
    # The rule lines occupy at least half the width and use mid-tone gray.
    red = rgb[PAPER_Y:, RULE_LEFT:RULE_RIGHT, 0]
    runs = ((red >= 115) & (red <= 189)).sum(axis=1)
    rows = (np.flatnonzero(runs >= 180) + PAPER_Y).tolist()
    if len(rows) != 6 or np.any((np.diff(rows) < 21) | (np.diff(rows) > 25)):
        raise ValueError(f'Unexpected letter ruling at {rows}')
    return rows


def recover_paper(cards, ruled_rows):
    # Paper grain is registered at the same coordinates on all 20 cards.
    # Take a bright sample from the stack, excluding the shifted rule lines.
    # Handwritten ink darkens the grain and can occupy the same spot on several cards.
    samples = np.stack([card[PAPER_Y:] for card in cards]).astype(np.float32)
    for sample, rows in zip(samples, ruled_rows, strict=True):
        sample[np.array(rows) - PAPER_Y, RULE_LEFT:RULE_RIGHT] = np.nan
    return np.nanquantile(samples, 0.65, axis=0, method='higher').astype(np.uint8)


def paper_for_card(rgb, background, rules):
    paper = background.copy()
    original = rgb[PAPER_Y:]
    for row in np.array(rules) - PAPER_Y:
        line = original[row, RULE_LEFT:RULE_RIGHT]
        paper[row, RULE_LEFT:RULE_RIGHT] = np.median(line, axis=0).astype(np.uint8)
    # Leave the source pixel indices alone where the ink has not darkened the paper.
    removed = original[:, :, 0].astype(np.int16) + 11 < paper[:, :, 0]
    return paper, removed


def draw_text(mask, lines, baselines, left, right, font_path, maximum, align):
    if not lines or any(not text or not text.isascii() for text in lines):
        raise ValueError('Expected printable English text')
    draw = ImageDraw.Draw(mask)
    for size in range(maximum, 13, -1):
        font = ImageFont.truetype(str(font_path), size)
        boxes = [draw.textbbox((0, 0), line, font=font, anchor='ls') for line in lines]
        if all(x1 - x0 <= right - left and y1 - y0 <= 23 and y1 <= 6
               and 0 <= baseline + y0 < baseline + y1 <= mask.height
               for baseline, (x0, y0, x1, y1) in zip(baselines, boxes, strict=True)):
            break
    else:
        raise ValueError(f'English text does not fit the letter: {lines}')
    for line, baseline, (x0, _, x1, _) in zip(lines, baselines, boxes, strict=True):
        x = left - x0 if align == 'left' else right - x1
        draw.text((x, baseline), line, font=font, anchor='ls', fill=255)
    return size


def paint_letter(raw, original, background, rules, copy, regular, bold, *, compact_palette):
    face = get_face(raw)
    palette = rgb_palette(face)
    palette_lookup = cKDTree(palette)
    paper, removed = paper_for_card(original, background, rules)
    pixels = face['pixels'].copy()
    panel = pixels[PAPER_Y:]
    panel[removed] = palette_lookup.query(paper[removed])[1].astype(np.uint8)

    mask = Image.new('L', (WIDTH, HEIGHT - PAPER_Y))
    first = copy.get('first_line', 0)
    signature_line = copy.get('signature_line', 5)
    lines = copy['lines']
    if not 0 <= first < first + len(lines) <= signature_line < len(rules):
        raise ValueError('Letter lines and signature overlap')
    baselines = [y - PAPER_Y - 4 for y in rules]
    font_path = bold if copy.get('bold') else regular
    body_size = draw_text(mask, lines, baselines[first:first + len(lines)], 22, 284, font_path, 19, 'left')
    if 'signature' in copy:
        draw_text(mask, [copy['signature']], [baselines[signature_line]], 96,
                  copy.get('signature_right', 284), font_path, 21, 'right')

    alpha = np.asarray(mask).astype(np.float32) / 255
    painted = alpha > 0
    ink = np.array((43, 38, 33), dtype=np.float32)
    colors = (palette[panel[painted]] * (1 - alpha[painted, None]) + ink * alpha[painted, None])
    panel[painted] = palette_lookup.query(colors)[1].astype(np.uint8)
    if compact_palette:
        # Reuse the first index for duplicate PS1 color words. This makes the
        # paper compress into the original slot without changing its colors.
        _, first, inverse = np.unique(face['palette'], return_index=True, return_inverse=True)
        panel[:] = first[inverse[panel]]
    if 'keep' in copy:
        x, y, width, height = copy['keep']
        if not (0 <= x < x + width <= WIDTH and PAPER_Y <= y < y + height <= HEIGHT):
            raise ValueError('Protected card detail outside the letter')
        if np.any(painted[y - PAPER_Y:y - PAPER_Y + height, x:x + width]):
            raise ValueError('English overlaps a protected card detail')
        pixels[y:y + height, x:x + width] = face['pixels'][y:y + height, x:x + width]

    result = bytearray(raw)
    replace_pixels(result, face, pixels, [(0, PAPER_Y, WIDTH, HEIGHT - PAPER_Y)])
    start = face['offset'] + PAPER_Y * WIDTH
    end = face['offset'] + HEIGHT * WIDTH
    if result[:start] != raw[:start] or result[end:] != raw[end:]:
        raise ValueError('Card edit altered the portrait or TIM metadata')
    return bytes(result), Image.fromarray(palette[pixels]), body_size


def patch_letters(stored, copy, accelerator, regular, bold):
    extents = card_extents(stored)
    if set(copy) != {str(card) for card in LETTERS}:
        raise ValueError('Expected English for letter cards 30–49')
    sources = [stored[slice(*extents[card - 1])] for card in LETTERS]
    raws = [decode(source)[0] for source in sources]
    faces = [get_face(raw) for raw in raws]
    cards = [rgb_palette(face)[face['pixels']] for face in faces]
    ruled_rows = [rules_for(card) for card in cards]
    background = recover_paper(cards, ruled_rows)
    result, previews, profiles = bytearray(stored), {}, {}
    for card, source, raw, pixels, rules in zip(LETTERS, sources, raws, cards, ruled_rows, strict=True):
        try:
            updated, preview, size = paint_letter(
                raw, pixels, background, rules, copy[str(card)], regular, bold,
                compact_palette=card in COMPACT_PALETTE_CARDS,
            )
            replacement, profile = encoded_art(source, updated, accelerator, fit_tail=True)
        except ValueError as error:
            raise ValueError(f'Card {card:02}: {error}') from error
        start, end = extents[card - 1]
        result[start:end] = replacement
        previews[card] = preview
        profiles[card] = dict(profile, body_font_px=size)

    start = extents[LETTERS.start - 1][0]
    end = extents[LETTERS.stop - 2][1]
    if len(result) != len(stored) or result[:start] != stored[:start] or result[end:] != stored[end:]:
        raise ValueError('Card archive directory or neighboring entries changed')
    for card in LETTERS:
        _, end = extents[card - 1]
        start, _ = extents[card]
        if result[end:start] != stored[end:start]:
            raise ValueError('Card archive sector padding changed')
    return bytes(result), previews, profiles


def build(master, output, accelerator, regular, bold):
    if os.environ.get('JG2_MASTER', MASTER).lower() != MASTER:
        raise ValueError('JG2_MASTER must identify v171')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v171 BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    require_catalog(source)
    copy = json.loads(COPY.read_text(encoding='utf-8'))
    archive, previews, profiles = patch_letters(source.record(ARCHIVE), copy, accelerator, regular, bold)
    replacements = {ARCHIVE: archive}
    require_catalog(source, replacements)

    output.mkdir(parents=True)
    for card, preview in previews.items():
        preview.save(output / f'card-{card:02}-preview.png')
    target = output / 'justice-gakuen2-v172.bin'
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
    (output / 'bonus-card-letters-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'v172 {report["output_sha256"]}, {len(changed)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    parser.add_argument('--font', type=Path, default=FONT)
    parser.add_argument('--bold-font', type=Path, default=BOLD)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator, args.font, args.bold_font)
