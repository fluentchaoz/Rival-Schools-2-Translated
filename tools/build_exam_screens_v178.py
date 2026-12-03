"""Localize Skill 99 menus, scorecards and outcome stamps on the v177 disc."""

import argparse
import json
import os
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation

from build_exam_dance_v35 import ink, stamp_pixels
from build_bonus_text_v169 import BOLD, FONT, encoded_art
from build_practice_v30 import replace_pixels, rgb_image, rgb_palette, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha


MASTER = '87cda68b9dc5939062557e8d3b90f8bc4b8f3c7b83529a1e5efa11d9841a14a1'

# Boxes stay inside the original cells. Numbers and grades drawn by the
# game are independent of this paper texture.
REPORTS = {
    'SIKEN1': (0x55000, (84, 88), (82, 16, 164), [
        ((106, 103, 286, 36), 'FUNDAMENTALS REPORT', 25),
        ((193, 140, 95, 34), 'COMPLETION', 16),
        ((77, 182, 93, 29), 'EXAM / SUBJECT', 13),
        ((353, 411, 72, 21), 'BACK', 15),
    ]),
    'SIKEN10': (0x55000, (80, 159), (78, 32, 188), [
        ((103, 187, 312, 36), '1999 EXAM REPORT', 26),
        ((78, 246, 119, 28), 'EXAM', 19),
        ((207, 246, 173, 28), 'BEST RECORD', 19),
        ((385, 246, 49, 28), 'RESULT', 14),
        ((77, 279, 120, 27), 'FIRST TERM', 18),
        ((77, 311, 120, 27), 'SECOND TERM', 17),
        ((77, 343, 120, 27), 'YEAR-END', 18),
        ((202, 279, 41, 13), 'TIME', 13),
        ((202, 292, 41, 14), 'LEFT', 13),
        ((296, 311, 34, 27), 'BLOCKS', 10),
        ((360, 383, 75, 21), 'BACK', 15),
    ]),
    'SIKEN2': (0x8800, (88, 62), (133, 32, 8), [
        ((157, 43, 201, 36), 'EXAM RESULTS', 25),
        ((78, 84, 118, 29), 'EXAM', 17),
        ((201, 84, 55, 29), 'ACTION', 14),
        ((260, 84, 55, 29), 'ACCURACY', 10),
        ((320, 84, 55, 29), 'SPEED', 14),
        ((379, 84, 55, 29), 'GRADE', 14),
        ((195, 150, 100, 25), 'COMPLETION', 15),
        ((77, 181, 93, 30), 'EXAM / SUBJECT', 13),
    ]),
}


MENU_TEXT = {
    'SKILL 99': (0, 128, 248, 32),
    'WHICH EXAM WILL YOU PRACTICE?': (0, 160, 252, 20),
    'FIRST TERM FINAL': (0, 180, 120, 20),
    'SECOND TERM FINAL': (121, 180, 135, 20),
    'YEAR-END EXAM': (0, 200, 106, 20),
    'REVIEW THE BASICS': (107, 200, 149, 20),
    'CHOOSE A SUBJECT': (0, 220, 145, 20),
    'TAKE EXAM': (146, 220, 110, 20),
    'VIEW REPORT': (0, 240, 120, 16),
}
RETRY_TEXT = {
    'TRY AGAIN': (0, 145, 160, 20),
    'CHOOSE ANOTHER TASK': (0, 168, 190, 20),
    'BACK': (162, 145, 40, 20),
}
# The renderer advances through 32×16 tiles, breaking at the native row
# counts confirmed by the Japanese instruction panels.
INSTRUCTIONS = {
    31: ('SECOND TERM EXAM', (8, 9, 12, 12), (
        "Keep blocking Kyoko's attacks!",
        'Use a standing guard',
        'against mid attacks.',
        'Watch which attack is coming!',
    )),
    32: ('YEAR-END EXAM', (10, 9, 11, 11, 8), (
        'Chain your moves into a combo.',
        'Drain my health past',
        'the passing mark!',
        "Don't hold back.",
        'Give me all you got!',
    )),
}
# Retry text is loaded from the result atlas. Its descriptor format includes
# the two modulation flags and the draw mode before the UV rectangle.
MENUS = {
    'SIKEN': {
        0x0a4: (1, 'SKILL 99'), 0x0ac: (5, 'WHICH EXAM WILL YOU PRACTICE?'),
        0x128: (4, 'CHOOSE A SUBJECT'), 0x3e8: (4, 'VIEW REPORT'), 0x400: (4, 'REVIEW THE BASICS'),
    },
    'SIKEN2': {
        0x158: (2, 'SKILL 99'), 0x164: (4, 'TAKE EXAM'), 0x17c: (4, 'VIEW REPORT'),
        0x19c: (5, 'WHICH EXAM WILL YOU PRACTICE?'), 0x1b8: (6, 'FIRST TERM FINAL'),
        0x1d8: (6, 'SECOND TERM FINAL'), 0x1f8: (4, 'YEAR-END EXAM'),
    },
}


def patch_overlay(stored, name):
    updated = bytearray(stored)
    for at, (count, caption) in MENUS[name].items():
        if stored[at] != count or any(stored[at + 1 + 5 * i] not in (12, 13, 14) for i in range(count)):
            raise ValueError(f'Unexpected exam menu descriptor at {at:#x}')
        updated[at:at + 1 + count * 5] = bytes((1, 14, *MENU_TEXT[caption])).ljust(1 + count * 5, b'\0')
    for at, count, caption in ((0x458, 1, 'TRY AGAIN'), (0x464, 4, 'CHOOSE ANOTHER TASK'),
                               (0x524, 2, 'BACK')):
        at += 0x2b4 if name == 'SIKEN' else 0
        if stored[at:at + 5] != bytes((count, 14, 1, 1, 3)):
            raise ValueError(f'Unexpected exam result descriptor at {at:#x}')
        updated[at:at + 1 + count * 9] = bytes((1, 14, 1, 1, 3, *RETRY_TEXT[caption])).ljust(1 + count * 9, b'\0')
    return bytes(updated)


def patch_atlas(raw, at, *, wide):
    updated = bytearray(raw)
    texture = tim(raw, at)
    pixels = texture['pixels'].copy()
    left = 512 if wide else 0
    claims = []
    for caption, (x, y, width, height) in (MENU_TEXT if wide else RETRY_TEXT).items():
        x += left
        region = pixels[y:y + height, x:x + width]
        if region.any():
            raise ValueError(f'Exam lettering area already occupied by {caption}')
        title = caption == 'SKILL 99'
        core = ink(caption, width, height, BOLD, 26 if title else 17, pad=2)
        if title:
            region[binary_dilation(core, iterations=2)] = 13
        region[core] = 9 if title else 14
        claims.append((x, y, width, height))
    if wide:
        # Replace the two labels inside the native checkerboard legend.
        for y, caption in ((71, 'CONFIRM'), (97, 'BACK')):
            x, width, height = left + 55, 43, 20
            region = pixels[y:y + height, x:x + width]
            tile = pixels[117:119, left + 97:left + 99].copy()
            region[:] = np.tile(tile, (10, 22))[:, :width]
            region[ink(caption, width, height, BOLD, 15)] = 1
            claims.append((x, y, width, height))
    else:
        # The native second-term score prints a count followed by 回.
        unit = pixels[112:132, :20]
        visible = unit[unit != 0]
        fill = int(np.argmax(np.bincount(visible)))
        unit[:] = 0
        unit[ink('x', 20, 20, BOLD, 18)] = fill
        claims.append((0, 112, 20, 20))
    replace_pixels(updated, texture, pixels, claims)
    return bytes(updated)


def patch_instruction(raw, title, row_counts, lines):
    updated = bytearray(raw)
    texture = tim(raw, 0)
    if (texture['width'], texture['height'], texture['mode']) != (256, 256, 0):
        raise ValueError('Unexpected exam instruction texture')
    pixels = texture['pixels'].copy()
    claims = [(0, 0, 256, 16)]
    font = ImageFont.truetype(FONT, 14)
    tile = 8
    for capacity, line in zip((8, *row_counts), (title, *lines), strict=True):
        width = capacity * 32
        row = Image.new('L', (width, 16))
        draw = ImageDraw.Draw(row)
        draw.fontmode = '1'
        left, top, right, bottom = draw.textbbox((0, 0), line, font=font)
        if right - left > width - 4 or bottom - top > 14:
            raise ValueError(f'Exam instruction does not fit: {line}')
        draw.text((2 - left, 1 - top), line, font=font, fill=1)
        strip = np.asarray(row)
        if line == title:
            pixels[:16] = strip
            continue
        for col in range(capacity):
            x, y = (tile % 8) * 32, (tile // 8) * 16
            pixels[y:y + 16, x:x + 32] = strip[:, col * 32:(col + 1) * 32]
            claims.append((x, y, 32, 16))
            tile += 1
    replace_pixels(updated, texture, pixels, claims)
    return bytes(updated)


def patch_record(raw, name):
    wide = name != 'SIKEN2'
    after = bytearray(patch_atlas(raw, 0x3c800 if wide else 0, wide=wide))
    at, (sample_x, sample_y), color, labels = REPORTS[name]
    report = tim(raw, at)
    palette = rgb_palette(report).astype(np.int16)
    fill = int(np.argmin(np.square(palette.astype(np.int32) - color).sum(axis=1)))
    pixels = report['pixels'].copy()
    paper = pixels[sample_y:sample_y + 12, sample_x:sample_x + 32].copy()
    claims = []
    for (x, y, width, height), wording, size in labels:
        mask = ink(wording, width, height, BOLD, size)
        region = pixels[y:y + height, x:x + width]
        background = np.tile(paper, ((height + 11) // 12, (width + 31) // 32))
        region[:] = background[:height, :width]
        region[mask] = fill
        claims.append((x, y, width, height))
    replace_pixels(after, report, pixels, claims)
    textures = {'report': at, 'atlas': 0x3c800 if wide else 0}
    if name == 'SIKEN2':
        for stamp_at, wording in ((0x45000, 'PASS'), (0x58800, 'FAIL')):
            stamp = tim(raw, stamp_at)
            pixels = stamp_pixels(stamp, wording, BOLD)
            replace_pixels(after, stamp, pixels, [(0, 0, stamp['width'], stamp['height'])])
            textures[wording.lower()] = stamp_at
    return bytes(after), textures


def build(master, output, accelerator):
    if os.environ.get('JG2_MASTER', MASTER).lower() != MASTER:
        raise ValueError('JG2_MASTER must identify v177')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v177 BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    require_catalog(source)
    replacements, previews, profiles = {}, {}, {}
    for name in REPORTS:
        path = f'DAT2/{name}.BIZ'
        stored = source.record(path)
        raw, _ = decode(stored)
        edited, textures = patch_record(raw, name)
        replacements[path], profiles[name] = encoded_art(stored, edited, accelerator, fit_tail=True)
        for kind, at in textures.items():
            previews[f'{name}-{kind}'] = rgb_image(tim(edited, at))
    results_path = 'DAT2/SIKEN20.BIZ'
    stored = source.record(results_path)
    result = bytearray(stored)
    for member in range(2):
        start, size = struct.unpack_from('<II', stored, member * 8)
        stream = stored[start:start + size]
        raw, _ = decode(stream)
        edited = patch_atlas(raw, 0, wide=False)
        result[start:start + size], profiles[f'SIKEN20:{member}'] = encoded_art(
            stream, edited, accelerator, fit_tail=True)
    replacements[results_path] = bytes(result)
    instructions_path = 'DAT2/TESTMJ.TIZ'
    stored = source.record(instructions_path)
    result = bytearray(stored)
    for member, text in INSTRUCTIONS.items():
        start, size = struct.unpack_from('<II', stored, member * 8)
        stream = stored[start:start + size]
        raw, _ = decode(stream)
        edited = patch_instruction(raw, *text)
        result[start:start + size], profiles[f'TESTMJ:{member}'] = encoded_art(
            stream, edited, accelerator, fit_tail=True)
        previews[f'TESTMJ-{member}'] = rgb_image(tim(edited, 0))
    replacements[instructions_path] = bytes(result)
    for name in MENUS:
        path = f'DAT1/{name}.BIN'
        replacements[path] = patch_overlay(source.record(path), name)
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    for name, preview in previews.items():
        preview.save(output / f'{name}.png')
    target = output / 'justice-gakuen2-v178.bin'
    changed = install_records(source, target, replacements)
    catalog = verify_disc(source, target, replacements, changed)
    if file_sha(master) != MASTER:
        raise ValueError('Master changed during the build')
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = dict(master_sha256=MASTER, output_sha256=file_sha(target), records=profiles,
                  changed_sectors=changed, catalog_entries=catalog['bound_entries'], native_gameplay='pending')
    (output / 'exam-screens-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'v178 {report["output_sha256"]}, {len(changed)} changed sectors')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator)
