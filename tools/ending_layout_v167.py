"""Read the native ending text commands and paint the sprites they display."""

from dataclasses import dataclass
import re
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from build_practice_v30 import rgb_palette, replace_pixels, tim
from endings_v156 import gray_lut


BASE = 0x800A2000
CELL = 16
BAND = 24
CELLS_PER_PAGE = 160
MAX_LINE = 24
FONT = 'C:/Windows/Fonts/arial.ttf'


@dataclass(frozen=True)
class Run:
    offset: int
    start: int
    count: int


@dataclass(frozen=True)
class Panel:
    rows: tuple


def read_panels(overlay, start):
    cursor = start
    panels = []
    while cursor < len(overlay) - 4:
        cursor += 4  # Panel cue and initial reveal delay.
        rows = [[]]
        while cursor < len(overlay) - 2:
            word, = struct.unpack_from('<H', overlay, cursor)
            if word in (0xFFFC, 0xFFFF):
                panels.append(Panel(tuple(tuple(row) for row in rows)))
                cursor += 2
                if word == 0xFFFF:
                    return panels, cursor + 2  # Last panel's hold time.
                break
            if word == 0xFFFD:
                rows[-1].append(None)  # Skip one destination cell.
            elif word == 0xFFFE:
                rows.append([])
            else:
                count, = struct.unpack_from('<H', overlay, cursor + 2)
                if word >= 640 or count > 32:
                    raise ValueError(f'Invalid sprite run at {cursor:#x}')
                rows[-1].append(Run(cursor, word, count))
                cursor += 2
            cursor += 2
        else:
            break
    raise ValueError(f'Unterminated text script at {start:#x}')


def ending_entries(overlay):
    """Find direct calls that pass a script address to the text parser."""
    prologue = bytes.fromhex('b0 ff bd 27 2c 00 b1 af 21 88 80 00 3c 00 b5 af')
    parser = overlay.index(prologue)
    call = struct.pack('<I', 0x0C000000 | ((BASE + parser) >> 2 & 0x3FFFFFF))
    call_sites = []
    for found in re.finditer(re.escape(call), overlay):
        if found.start() % 4 == 0:
            call_sites.append(found.start())
    jump_sites = []
    for call_site in call_sites:
        jump = struct.pack('<I', 0x08000000 | ((BASE + call_site) >> 2 & 0x3FFFFFF))
        jump_sites.extend(found.start() for found in re.finditer(re.escape(jump), overlay)
                          if found.start() % 4 == 0)
    starts = []
    for pos in sorted(call_sites + jump_sites):
        if pos % 4 or pos < 36:
            continue
        words = struct.unpack_from('<11I', overlay, pos - 36)
        addresses = [(word & 0xFFFF) - 0x2000 for before, word in zip(words, words[1:])
                     if before == 0x3C04800A and word >> 16 == 0x2484]
        if addresses and 0 <= addresses[-1] < parser:
            starts.append(addresses[-1])
    return list(dict.fromkeys(starts))


def set_contiguous_pitch(overlay):
    # Following the shift by four, the renderer adds the column again. Skip
    # that add so adjacent 16-pixel slices meet without a one-pixel gap.
    sequence = bytes.fromhex('00 11 03 00 21 10 43 00 40 00 42 24')
    if overlay.count(sequence) != 1:
        raise ValueError('Unexpected ending sprite pitch instruction')
    start = overlay.index(sequence) + 4
    overlay[start:start + 4] = bytes(4)


def split_lines(text, limits, font):
    words = text.split()
    lines = []
    for limit in limits:
        row = []
        while words and font.getlength(' '.join([*row, words[0]])) <= limit * CELL - 4:
            row.append(words.pop(0))
        lines.append(' '.join(row))
    return None if words else lines


def panel_lines(panel, copy, font):
    slots = [i for i, row in enumerate(panel.rows) if any(run is not None for run in row)]
    limits = {i: MAX_LINE - leading_skips(panel.rows[i]) for i in slots}
    lines = [''] * len(panel.rows)
    if len(copy) == 2 and copy[0]:
        speaker = slots.pop(0)
        if font.getlength(copy[0]) > limits[speaker] * CELL - 4:
            return None
        lines[speaker] = copy[0]
    body = split_lines(copy[-1], [limits[i] for i in slots], font)
    if body is None:
        return None
    for i, line in zip(slots, body):
        lines[i] = line
    return lines


def leading_skips(row):
    return next((i for i, run in enumerate(row) if run is not None), len(row))


def render_line(text, font):
    left, top, right, bottom = font.getbbox(text)
    cells = (right - left + 4 + CELL - 1) // CELL
    if cells > MAX_LINE or bottom - top >= BAND:
        raise ValueError(f'Line exceeds ending panel bounds: {text!r}')
    image = Image.new('L', (cells * CELL, BAND))
    ImageDraw.Draw(image).text((2 - left, 18), text, font=font, anchor='ls', fill=255)
    return np.asarray(image)


def cell_slice(index):
    page, cell = divmod(index, CELLS_PER_PAGE)
    row, col = divmod(cell, 16)
    y, x = row * BAND, page * 256 + col * CELL
    return slice(y, y + BAND), slice(x, x + CELL)


def paint_panels(decoded, at, overlay, entries, copy):
    atlas = tim(decoded, at)
    pixels = atlas['pixels'].copy()
    height = min(atlas['height'], BAND * 10) // BAND * BAND
    pages = atlas['width'] // 256
    if atlas['mode'] != 0 or not height or atlas['width'] % 256 or (pages > 1 and height < BAND * 10):
        raise ValueError('Unexpected ending text atlas geometry')
    capacity = pages * 16 * (height // BAND)
    bg = int(np.bincount(pixels.ravel()).argmax())
    lut = gray_lut(atlas, bg)
    panels = [panel for entry in entries for panel in read_panels(overlay, entry)[0]]
    if len(panels) != len(copy):
        raise ValueError(f'Expected {len(panels)} English panels, got {len(copy)}')
    for size in range(18, 12, -1):
        font = ImageFont.truetype(FONT, size)
        lines = [panel_lines(panel, text, font) for panel, text in zip(panels, copy)]
        if any(group is None for group in lines):
            continue
        sprites = {text: lut[render_line(text, font)] for group in lines for text in group if text}
        if sum(tile.shape[1] // CELL for tile in sprites.values()) <= capacity:
            break
    else:
        raise ValueError('English panels exceed the native text atlas')

    pixels[:height, :] = bg
    positions = {}
    cursor = 0
    for text, tile in sprites.items():
        count = tile.shape[1] // CELL
        positions[text] = (cursor, count)
        for index in range(count):
            pixels[cell_slice(cursor + index)] = tile[:, index * CELL:(index + 1) * CELL]
        cursor += count

    patched_overlay = bytearray(overlay)
    for panel, text in zip(panels, lines):
        for row, line in zip(panel.rows, text):
            runs = [part for part in row if part is not None]
            for i, run in enumerate(runs):
                start, count = positions.get(line, (0, 0)) if i == 0 else (0, 0)
                struct.pack_into('<HH', patched_overlay, run.offset, start, count)

    preview = []
    patched_panels = [panel for entry in entries for panel in read_panels(patched_overlay, entry)[0]]
    for panel, group in zip(patched_panels, lines):
        preview_rows = []
        for row, text in zip(panel.rows, group):
            cell_tiles = [pixels[cell_slice(n)] for run in row if run is not None
                          for n in range(run.start, run.start + run.count)]
            rendered = np.hstack(cell_tiles) if cell_tiles else None
            if text and not np.array_equal(rendered, sprites[text]) or not text and rendered is not None:
                raise ValueError('Text readback from native sprite commands failed')
            if rendered is not None:
                margin = leading_skips(row) * CELL
                if margin + rendered.shape[1] > MAX_LINE * CELL:
                    raise ValueError('Text exceeds the native panel width')
                rendered = np.pad(rendered, ((0, 0), (margin, 0)), constant_values=bg)
            preview_rows.append(rendered)
        preview.append(preview_rows)

    buffer = bytearray(decoded)
    replace_pixels(buffer, atlas, pixels, [(0, 0, atlas['width'], height)])
    return bytes(buffer), patched_overlay, preview, rgb_palette(atlas), size


def save_preview(panels, palette, output):
    height = sum((len(rows) + 1) * BAND for rows in panels)
    image = Image.new('RGB', (MAX_LINE * CELL + 28, height))
    draw = ImageDraw.Draw(image)
    y = 0
    for i, rows in enumerate(panels, 1):
        draw.text((0, y + 3), str(i), fill=(180, 180, 100))
        for row in rows:
            if row is not None:
                image.paste(Image.fromarray(palette[row]), (27, y))
            y += BAND
        y += BAND
    image.save(output)
