"""Translate the five Game System help sheets and their native sprite scripts."""

import argparse
import json
import os
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from build_practice_v30 import replace_pixels, rgb_palette, tim
from build_records_v163 import DISC_SIZE, encode_atlas, install_records, verify_disc
from native_resource_catalog import require_catalog
from options_v162 import BASE
from practice_disc_v30 import Disc, decode, file_sha, sha


MASTER = '00d75063379ace3b9f926e01c4d9154437002cbd98c0c272c69350953adaf07b'
ATLAS = 'DAT2/OPTINFO.TIZ'
OVERLAY = 'DAT1/NEWOPT.BIN'
TEXT = Path(__file__).resolve().parent.parent / 'translations' / 'options_help_en.json'
FONT = Path('C:/Windows/Fonts/calibrib.ttf')
SCRIPT_START = 0x174
POINTER_START = 0x294
TABLE_START = 0x2EC
SOURCE_SCRIPT_SHA = '5c8990859898916cca8a15828e4ad93a63ee5761c2127669d9fd44908f9f6368'
TIM_STEP = 0x8800
CELL_WIDTH = 20
BAND_HEIGHT = 24
CELLS_PER_BAND = 12
BANDS = 10
LINE_LIMIT = 440
NEWLINE = 0xFE
END = 0xFF
OPTIONS = {
    'TECH': ('NORMAL', 'COND', 'LAND', 'OFF'),
    'GUTS': ('NORMAL', '5 START', '9 START', '0 START', 'MAX', '0 FIX'),
    'GUARD': ('AUTO', 'MANUAL'),
    'BACKDASH': ('ON', 'OFF'),
    'BACKJUMP': ('NORMAL', 'SMALL', 'OFF'),
}


def render_line(text, font):
    left, top, right, bottom = font.getbbox(text)
    width = right - left + 4
    cells = (width + CELL_WIDTH - 1) // CELL_WIDTH
    if cells * CELL_WIDTH > LINE_LIMIT or top < 0 or bottom > BAND_HEIGHT - 2:
        raise ValueError(f'Help line exceeds native text bounds: {text!r}')
    canvas = Image.new('L', (cells * CELL_WIDTH, BAND_HEIGHT))
    ImageDraw.Draw(canvas).text((2 - left, 0), text, font=font, fill=255)
    ink = np.asarray(canvas, dtype=np.uint16)
    pixels = ((ink * 14 + 127) // 255).astype(np.uint8)
    shadow = np.asarray(canvas.filter(ImageFilter.MaxFilter(3))) != 0
    pixels[shadow & (pixels == 0)] = 1
    return pixels


def pack_sheet(copy, atlas, font):
    if (atlas['mode'], atlas['width'], atlas['height'], atlas['x'], atlas['y']) != (0, 256, 256, 768, 256):
        raise ValueError('Unexpected Game System TIM geometry')
    pixels = atlas['pixels'].copy()
    pixels[:BANDS * BAND_HEIGHT, :] = 0
    cursor = 0
    scripts = []
    rendered = []
    for option, lines in copy.items():
        limit = 1 if option == 'help' else 3
        if not isinstance(lines, list) or not 1 <= len(lines) <= limit:
            raise ValueError(f'Incorrect line count for {option}')
        script = bytearray()
        rendered_lines = []
        for index, text in enumerate(lines):
            if not isinstance(text, str) or not text.strip() or not text.isascii():
                raise ValueError(f'Invalid help line: {text!r}')
            if index:
                script.append(NEWLINE)
            line = render_line(text, font)
            rendered_lines.append(line)
            cells = line.shape[1] // CELL_WIDTH
            if cursor + cells > CELLS_PER_BAND * BANDS:
                raise ValueError(f'Help sheet ran out of space during {option}')
            left = 0
            while cells:
                band, col = divmod(cursor, CELLS_PER_BAND)
                count = min(cells, CELLS_PER_BAND - col)
                width = count * CELL_WIDTH
                y, x = band * BAND_HEIGHT, col * CELL_WIDTH
                pixels[y:y + BAND_HEIGHT, x:x + width] = line[:, left:left + width]
                script.extend((cursor, count))
                cursor += count
                cells -= count
                left += width
        script.append(END)
        scripts.append(bytes(script))
        rendered.append(rendered_lines)
    return pixels, scripts, rendered


def script_pointers(overlay, row):
    table = struct.unpack_from('<I', overlay, TABLE_START + row * 4)[0] - BASE
    size = len(tuple(OPTIONS.values())[row]) + 1
    if not POINTER_START <= table <= TABLE_START - size * 4:
        raise ValueError('Help pointer table outside its native range')
    return table, size


def replace_scripts(overlay, groups):
    if sha(overlay[0x16C:0x300]) != SOURCE_SCRIPT_SHA:
        raise ValueError('Unknown Game System help scripts')
    patched = bytearray(overlay)
    patched[SCRIPT_START:POINTER_START] = bytes(POINTER_START - SCRIPT_START)
    cursor = SCRIPT_START
    for row, scripts in enumerate(groups):
        table, size = script_pointers(overlay, row)
        if len(scripts) != size:
            raise ValueError('Help script count differs from the native menu')
        for index, script in enumerate(scripts):
            end = cursor + len(script)
            if end > POINTER_START:
                raise ValueError('Help scripts exceed the native allocation')
            struct.pack_into('<I', patched, table + 4 * index, BASE + cursor)
            patched[cursor:end] = script
            cursor = end
    return bytes(patched)


def read_help(overlay, pixels, row):
    table, size = script_pointers(overlay, row)
    for idx in range(size):
        cursor = struct.unpack_from('<I', overlay, table + idx * 4)[0] - BASE
        fragments = []
        lines = []
        while SCRIPT_START <= cursor < POINTER_START:
            command = overlay[cursor]
            cursor += 1
            if command in (NEWLINE, END):
                lines.append(np.hstack(fragments))
                fragments = []
                if command == END:
                    break
                continue
            count = overlay[cursor]
            cursor += 1
            band, col = divmod(command, CELLS_PER_BAND)
            if not 0 <= band < BANDS or not 0 < count <= CELLS_PER_BAND - col:
                raise ValueError('Help script points outside its TIM band')
            y, x = band * BAND_HEIGHT, col * CELL_WIDTH
            fragments.append(pixels[y:y + BAND_HEIGHT, x:x + count * CELL_WIDTH])
        else:
            raise ValueError('Unterminated help script')
        yield lines


def preview_group(overlay, atlas, row, expected, output):
    assembled = list(read_help(overlay, atlas['pixels'], row))
    if len(assembled) != len(expected):
        raise ValueError('Help script readback count mismatch')
    variants = tuple(OPTIONS.values())[row]
    preview = Image.new('RGB', (480, len(variants) * 138), (0, 20, 70))
    draw = ImageDraw.Draw(preview)
    palette = rgb_palette(atlas)
    for index, (actual, target) in enumerate(zip(assembled, expected)):
        if len(actual) != len(target) or any(not np.array_equal(a, b) for a, b in zip(actual, target)):
            raise ValueError('Native help sprite readback differs from the English line')
        if index == 0:
            continue
        top = (index - 1) * 138
        draw.text((16, top + 2), variants[index - 1], fill=(255, 212, 87))
        line_positions = [top + 20] + [top + 52 + i * BAND_HEIGHT for i in range(len(actual))]
        for y, line in zip(line_positions, [assembled[0][0], *actual]):
            mask = Image.fromarray(np.where(line != 0, 255, 0).astype(np.uint8))
            preview.paste(Image.fromarray(palette[line]), (16, y), mask)
    preview.save(output)


def build(master, output, accelerator):
    if os.environ.get('JG2_MASTER', MASTER).lower() != MASTER:
        raise ValueError('JG2_MASTER must identify v165')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v165 BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    require_catalog(source)
    stored = source.record(ATLAS)
    decoded, profile = decode(stored)
    copy = json.loads(TEXT.read_text(encoding='utf-8'))
    if list(copy) != list(OPTIONS) or len(decoded) != TIM_STEP * len(OPTIONS):
        raise ValueError('Expected five Game System help sheets')
    font = ImageFont.truetype(str(FONT), 19)
    patched = bytearray(decoded)
    scripts = []
    expected = []
    for row, (group, variants) in enumerate(OPTIONS.items()):
        if list(copy[group]) != ['help', *variants]:
            raise ValueError(f'Unexpected help text order for {group}')
        atlas = tim(decoded, row * TIM_STEP)
        pixels, group_scripts, rendered = pack_sheet(copy[group], atlas, font)
        replace_pixels(patched, atlas, pixels, [(0, 0, 256, BANDS * BAND_HEIGHT)])
        scripts.append(group_scripts)
        expected.append(rendered)
    overlay = replace_scripts(source.record(OVERLAY), scripts)
    encoded, compression = encode_atlas(stored, bytes(patched), profile, accelerator)
    replacements = {ATLAS: encoded, OVERLAY: overlay}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    installed_atlas, _ = decode(encoded)
    for row, name in enumerate(OPTIONS):
        preview_group(overlay, tim(installed_atlas, row * TIM_STEP), row, expected[row],
                      output / f'help-{name.lower()}.png')
    target = output / 'justice-gakuen2-v166.bin'
    changed_sectors = install_records(source, target, replacements)
    catalog = verify_disc(source, target, replacements, changed_sectors)
    if file_sha(master) != MASTER:
        raise ValueError('Master BIN changed during the build')
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii')
    )
    report = {
        'master_sha256': MASTER,
        'output_sha256': file_sha(target),
        'help_text': OPTIONS,
        'changed_sectors': changed_sectors,
        'catalog_entries': catalog['bound_entries'],
        'compression': compression,
        'native_gameplay': 'pending',
    }
    (output / 'options-help-v166-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'v166 {report["output_sha256"]}, {len(changed_sectors)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path, required=True)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator)
