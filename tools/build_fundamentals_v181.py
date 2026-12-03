"""Localize the Skill 99 subject picker, result titles, and movement drill."""

import argparse
import json
import os
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation

from build_bonus_text_v169 import encoded_art
from build_practice_v30 import replace_pixels, rgb_image, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha, sha


MASTER = 'c6266bd4c47a39e414821ff0795aa28213bed1595641c1345c1922d04cdf56e2'
OVERLAY = 'DAT1/SIKEN.BIN'
MENU = 'DAT2/SIKEN1.BIZ'
RESULT_TITLES = 'DAT2/SIKENKK.BIZ'
LESSONS = 'DAT2/TESTMJ.TIZ'
FONT = 'C:/Windows/Fonts/calibrib.ttf'
COPY = Path(__file__).resolve().parents[1] / 'translations' / 'fundamentals_en.json'
SUBJECT_SCRIPTS = (
    0x178, 0x188, 0x198, 0x1B0, 0x1C0, 0x1D0, 0x1E8, 0x1F8, 0x210, 0x220,
    0x238, 0x248, 0x260, 0x278, 0x288, 0x298, 0x2B0, 0x2C0, 0x2D0, 0x2E8,
    0x2F8, 0x310, 0x320, 0x330, 0x348, 0x358, 0x374, 0x398, 0x3BC, 0x3D8,
)


def letters(text, width, height, size, pad=2):
    canvas = Image.new('L', (width, height))
    draw = ImageDraw.Draw(canvas)
    draw.fontmode = '1'
    for point_size in range(size, 5, -1):
        font = ImageFont.truetype(FONT, point_size)
        left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
        if right - left + 2 * pad <= width and bottom - top + 2 * pad <= height:
            draw.text((pad - left, (height - bottom - top) // 2), text, font=font, fill=1)
            return np.asarray(canvas) != 0
    raise ValueError(f'Cannot fit {text!r} in {width}x{height}')


def paint(pixels, box, text, size, background, foreground, outline=None):
    x, y, width, height = box
    mask = letters(text, width, height, size)
    cell = pixels[y:y + height, x:x + width]
    cell[:] = background
    if outline is not None:
        cell[binary_dilation(mask)] = outline
    cell[mask] = foreground


def menu_art(raw, overlay, subjects):
    if sha(overlay) != 'cbc0fc3dfba1a57326f5cfd0f952fe46233f192aae11d558f05573dc843f5690':
        raise ValueError('Unexpected Fundamentals sprite scripts')
    updated = bytearray(overlay)
    result = bytearray(raw)
    texture = tim(raw, 0x3C800)
    if (texture['width'], texture['height'], texture['mode']) != (768, 256, 0):
        raise ValueError('Unexpected Fundamentals menu atlas')
    pixels = texture['pixels'].copy()
    # These fourteen strips contained the 25 unique Japanese subject phrases.
    strips = [(13, y) for y in range(0, 240, 20)] + [(12, 112), (12, 132)]
    claims = [(256 * (page - 12), y, 240, 20) for page, y in strips]
    for x, y, width, height in claims:
        pixels[y:y + height, x:x + width] = 0

    font = ImageFont.truetype(FONT, 15)
    cursor = 0
    for at, title in zip(SUBJECT_SCRIPTS, subjects, strict=True):
        left, _, right, _ = font.getbbox(title)
        width = right - left + 5
        mask = letters(title, width, 20, 15)
        descriptors = bytearray()
        placed = 0
        # The native horizontal compositor joins strips without adding a gap.
        while placed < width and cursor < len(strips) * 240:
            band, x = divmod(cursor, 240)
            page, y = strips[band]
            base = 256 * (page - 12)
            count = min(width - placed, 240 - x)
            cell = pixels[y:y + 20, base + x:base + x + count]
            cell[mask[:, placed:placed + count]] = 14
            descriptors.extend((page, x, y, count, 20))
            placed += count
            cursor += count
        if placed != width or not 1 <= len(descriptors) // 5 <= overlay[at]:
            raise ValueError(f'No room for Fundamentals subject {title}')
        end = at + 1 + 5 * overlay[at]
        updated[at:end] = (bytes([len(descriptors) // 5]) + descriptors).ljust(end - at, b'\0')

    for box, label in (((40, 52, 40, 20), 'EXAM'), ((180, 72, 40, 20), 'DRILL')):
        paint(pixels, box, label, 16, 0, 14)
        claims.append(box)
    replace_pixels(result, texture, pixels, claims)
    return bytes(result), bytes(updated)


def movement_art(raw, title, lesson):
    texture = tim(raw, 0)
    if (texture['width'], texture['height'], texture['mode']) != (256, 256, 0):
        raise ValueError('Unexpected movement drill texture')
    if tuple(texture['palette'][[0, 1, 14]]) != (65535, 39110, 0):
        raise ValueError('Unexpected movement drill palette roles')
    result = bytearray(raw)
    pixels = texture['pixels'].copy()
    header = (0, 0, 128, 16)
    paint(pixels, header, title.upper(), 16, 14, 1, 0)
    claims = [header]

    # Tiles 5–48 hold the five spoken instruction rows. The two commands
    # use tiles 49–50 and 52–53, with a separate punctuation tile between them.
    groups = [(5, (10, 9, 10, 8, 7), lesson['intro']),
              (49, (2,), (lesson['commands'][0],)),
              (52, (2,), (lesson['commands'][1],))]
    for start, widths, lines in groups:
        tile_index = start
        for count, line in zip(widths, lines, strict=True):
            layer = letters(line, count * 32, 16, 16)
            row = np.where(layer, 1, 14).astype(np.uint8)
            for column in range(count):
                tile_y, tile_x = divmod(tile_index, 8)
                x, y = tile_x * 32, tile_y * 16
                box = (x, y, 32, 16)
                pixels[y:y + 16, x:x + 32] = row[:, column * 32:(column + 1) * 32]
                claims.append(box)
                tile_index += 1
    replace_pixels(result, texture, pixels, claims)
    return bytes(result)


def result_art(raw, number, title):
    result = bytearray(raw)
    texture = tim(raw, 0)
    if (texture['width'], texture['height'], texture['mode']) != (124, 28, 0):
        raise ValueError('Unexpected Fundamentals result title texture')
    pixels = texture['pixels'].copy()
    palette = texture['palette']
    counts = np.bincount(pixels.ravel(), minlength=16)
    clear = int(np.argmax(np.where(palette == 0, counts, -1)))
    fill = int(np.flatnonzero(palette == 0xE3BF)[0])
    outline = int(np.flatnonzero(palette == 0x80B9)[0])
    box = (0, 0, 124, 28)
    paint(pixels, box, f'{number}. {title}', 16, clear, fill, outline)
    replace_pixels(result, texture, pixels, [box])
    return bytes(result)


def archive(stored, jobs, accelerator, *, title_slots=False):
    result = bytearray(stored)
    previews = []
    for index, job in enumerate(jobs):
        start, size = struct.unpack_from('<II', stored, index * 8)
        if not (start >= 0x800 and start % 0x800 == 0 and 0 < size <= len(stored) - start):
            raise ValueError(f'Unexpected Fundamentals archive entry {index}')
        member = stored[start:start + size]
        edited = job(decode(member)[0])
        if title_slots:
            next_start = struct.unpack_from('<I', stored, (index + 1) * 8)[0]
            padding = stored[start + size:next_start]
            if next_start != start + 0x800 or size > 0x800 or any(padding):
                raise ValueError(f'Unexpected result title slot {index}')
            rebuilt, profile = encoded_art(member + padding, edited, accelerator)
            result[start:next_start] = rebuilt
            struct.pack_into('<I', result, index * 8 + 4, max(size, profile['stream_bytes']))
        else:
            rebuilt, _ = encoded_art(member, edited, accelerator, fit_tail=True)
            result[start:start + size] = rebuilt
        previews.append(rgb_image(tim(edited, 0)))
    return bytes(result), previews


def build(master, output, accelerator):
    if os.environ.get('JG2_MASTER', MASTER).lower() != MASTER:
        raise ValueError('JG2_MASTER must identify v180')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v180 BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    require_catalog(source)
    copy = json.loads(COPY.read_text(encoding='utf-8'))
    subjects = copy['subjects']
    menu = source.record(MENU)
    ui, overlay = menu_art(decode(menu)[0], source.record(OVERLAY), subjects)
    replacements = {OVERLAY: overlay, MENU: encoded_art(menu, ui, accelerator, fit_tail=True)[0]}
    titles = [lambda data, i=i, text=text: result_art(data, i % 5 + 1, text)
              for i, text in enumerate(subjects)]
    replacements[RESULT_TITLES], results = archive(source.record(RESULT_TITLES), titles, accelerator,
                                                   title_slots=True)
    movement = [lambda data: movement_art(data, subjects[0], copy['movement'])]
    replacements[LESSONS], lessons = archive(source.record(LESSONS), movement, accelerator)
    require_catalog(source, replacements)

    output.mkdir(parents=True)
    rgb_image(tim(ui, 0x3C800)).save(output / 'subject-atlas.png')
    previews = Image.new('RGB', (124 * 3, 28 * 10))
    for i, result in enumerate(results):
        previews.paste(result, (i // 10 * 124, i % 10 * 28))
    previews.save(output / 'result-titles.png')
    lessons[0].save(output / 'movement-tiles.png')

    target = output / 'justice-gakuen2-v181.bin'
    changed = install_records(source, target, replacements)
    catalog = verify_disc(source, target, replacements, changed)
    if file_sha(master) != MASTER:
        raise ValueError('Master changed during the build')
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = dict(master_sha256=MASTER, output_sha256=file_sha(target), subjects=len(subjects),
                  changed_sectors=changed, catalog_entries=catalog['bound_entries'],
                  native_gameplay='pending')
    (output / 'fundamentals-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'v181 {report["output_sha256"]}, {len(changed)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator)
