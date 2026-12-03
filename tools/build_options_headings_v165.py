"""Translate the four gold Options headings on the exact v164 BIN."""

import argparse
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

from build_autosave_v164 import EXECUTABLE
from build_practice_v30 import replace_pixels, rgb_palette, tim
from build_records_v163 import (
    ATLASES, DISC_SIZE, LETTERS, encode_atlas, install_records, shade_title, verify_disc,
)
from native_resource_catalog import require_catalog
from options_v162 import BASE, EXE_BASE, EXE_LEN, EXE_OFF, pointer_addrs
from practice_disc_v30 import Disc, decode, file_sha


MASTER = '9046b80750dc6150920a79026d49faf956611175240069ddd80f6ed18b4fc8d8'
OVERLAY = 'DAT1/NEWOPT.BIN'
BLANK = 0xFFF
TITLE_HEIGHT = 40
TITLE_WIDTH = 40

# The string table interleaves each 40-pixel sprite with a blank 20-pixel cell.
# The game gives each heading a fixed starting column. Use a leading 20-pixel
# blank for every 40-pixel tile removed to balance the shorter English titles.
# The original titles share tiles, so each heading gets its own from that group.
HEADINGS = {
    'OPTIONS': (0xC88, (0x300, 0x302, 0x304, 0x306, 0x308),
                ((0x300, 'OP'), (0x302, 'TI'), (0x304, 'ON'), (0x306, 'S'))),
    'KEY CONFIG': (0xC8C, (0x320, 0x322, 0x324, 0x326, 0x328, 0x32A),
                   ((0x320, 'KE'), (0x322, 'Y'), (0x324, 'CO'), (0x326, 'NF'), (0x328, 'IG'))),
    'SOUND TEST': (0xC24, (0x340, 0x342, 0x344, 0x346, 0x348, 0x34A, 0x360),
                   ((0x340, 'SO'), (0x342, 'UN'), (0x344, 'D'), (0x346, 'TE'), (0x348, 'ST'))),
    'GAME SYSTEM': (0xCF8, (0x30A, 0x322, 0x380, 0x304, 0x34A, 0x348, 0x380, 0x328, 0x32A),
                    ((0x308, 'GA'), (0x30A, 'ME'), (0x32A, 'SY'), (0x34A, 'ST'), (0x360, 'EM'))),
}

GLYPHS = {
    **LETTERS,
    'A': ('01110', '11011', '11011', '11111', '11011', '11011', '11011'),
    'F': ('11111', '11000', '11000', '11110', '11000', '11000', '11000'),
    'G': ('01111', '11000', '11000', '11011', '11011', '11011', '01111'),
    'I': ('11111', '00100', '00100', '00100', '00100', '00100', '11111'),
    'K': ('11011', '11011', '11110', '11100', '11110', '11011', '11011'),
    'M': ('10001', '11011', '11111', '10101', '10001', '10001', '10001'),
    'N': ('11001', '11001', '11101', '11101', '10111', '10011', '10011'),
    'P': ('11110', '11011', '11011', '11110', '11000', '11000', '11000'),
    'T': ('11111', '00100', '00100', '00100', '00100', '00100', '00100'),
    'U': ('11011', '11011', '11011', '11011', '11011', '11011', '01110'),
    'Y': ('11011', '11011', '01010', '01110', '00100', '00100', '00100'),
}


def title_codes(tiles):
    return tuple(code for tile in tiles for code in (tile, BLANK))[:-1]


def patch_strings(data, base):
    patched = bytearray(data)
    changed_tiles = {code for _, _, tiles in HEADINGS.values() for code, _ in tiles}
    title_offsets = set()
    for name, (pointer, old_tiles, new_tiles) in HEADINGS.items():
        offset = struct.unpack_from('<I', data, pointer)[0] - base
        title_offsets.add(offset)
        old_codes = title_codes(old_tiles)
        fmt = f'<{len(old_codes) + 1}H'
        if struct.unpack_from(fmt, data, offset) != (len(old_codes), *old_codes):
            raise ValueError(f'Unexpected {name} title string at {offset:#x}')
        leading_cells = len(old_tiles) - len(new_tiles)
        new_codes = (BLANK,) * leading_cells + title_codes([code for code, _ in new_tiles])
        if len(new_codes) > len(old_codes):
            raise ValueError(f'{name} exceeds its allocated string size')
        unused = (BLANK,) * (len(old_codes) - len(new_codes))
        struct.pack_into(fmt, patched, offset, len(new_codes), *new_codes, *unused)

    for offset in set(pointer_addrs(data, base)) - title_offsets:
        count, = struct.unpack_from('<H', data, offset)
        codes = struct.unpack_from(f'<{count}H', data, offset + 2)
        if changed_tiles.intersection(codes):
            raise ValueError(f'Another string at {offset:#x} uses a translated tile')
    return bytes(patched)


def letter_tile(text):
    ink = np.zeros((TITLE_HEIGHT, TITLE_WIDTH), dtype=np.uint8)
    # Pull back the E and inset the S to separate the words in GAME SYSTEM.
    positions = {'ME': (2, 19), 'SY': (6, 22), 'S': (5,)}.get(text, (2, 22))
    for letter, x in zip(text, positions):
        glyph = np.array([[255 if bit == '1' else 0 for bit in row] for row in GLYPHS[letter]],
                         dtype=np.uint8)
        glyph = glyph.repeat(4, axis=0).repeat((3, 3, 2, 3, 3), axis=1)
        ink[5:33, x:x + glyph.shape[1]] = glyph
    return shade_title(ink)


def patch_atlas(stored, tiles, accelerator):
    decoded, source_profile = decode(stored)
    atlas = tim(decoded, 0)
    pixels = atlas['pixels'].copy()
    rectangles = []
    for code, tile in tiles.items():
        x = (code >> 8) * 256 + (code & 0xF) * 20
        y = ((code >> 4) & 0xF) * 20
        pixels[y:y + TITLE_HEIGHT, x:x + TITLE_WIDTH] = tile
        rectangles.append((x, y, TITLE_WIDTH, TITLE_HEIGHT))
    modified = bytearray(decoded)
    replace_pixels(modified, atlas, pixels, rectangles)
    # Re-encode both atlases under the original per-page decoder limits.
    encoded, profile = encode_atlas(stored, bytes(modified), source_profile, accelerator)
    return encoded, profile, rgb_palette(atlas, 1)


def save_preview(output, tiles, palette):
    # Render the tile sequences at double scale so trimming can be checked before playtesting.
    width = max(len(tiles_for_title) for _, _, tiles_for_title in HEADINGS.values()) * TITLE_WIDTH
    pixels = np.zeros((len(HEADINGS) * (TITLE_HEIGHT + 4), width), dtype=np.uint8)
    for row, (_, _, tiles_for_title) in enumerate(HEADINGS.values()):
        tile_row = np.hstack([tiles[code] for code, _ in tiles_for_title])
        y = row * (TITLE_HEIGHT + 4)
        pixels[y:y + TITLE_HEIGHT, :tile_row.shape[1]] = tile_row
    image = Image.fromarray(palette[pixels])
    image.resize((image.width * 2, image.height * 2), Image.Resampling.NEAREST).save(output)


def build(master, output, accelerator):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v164 BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')

    source = Disc(master)
    require_catalog(source)
    overlay = source.record(OVERLAY)
    exe = bytearray(source.record(EXECUTABLE))
    exe_window = bytes(exe[EXE_OFF:EXE_OFF + EXE_LEN])
    if exe_window[0x36C:0xB90] != overlay[0x36C:0xB90]:
        raise ValueError('Options string table copies differ')
    exe[EXE_OFF:EXE_OFF + EXE_LEN] = patch_strings(exe_window, EXE_BASE)
    replacements = {OVERLAY: patch_strings(overlay, BASE), EXECUTABLE: bytes(exe)}
    tiles = {code: letter_tile(text) for _, _, heading in HEADINGS.values() for code, text in heading}
    compression = {}
    for name in ATLASES:
        replacements[name], compression[name], palette = patch_atlas(
            source.record(name), tiles, accelerator,
        )
    require_catalog(source, replacements)

    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-v165.bin'
    changed_sectors = install_records(source, target, replacements)
    catalog = verify_disc(source, target, replacements, changed_sectors)
    if file_sha(master) != MASTER:
        raise ValueError('Master BIN changed during the build')
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii')
    )
    save_preview(output / 'options-v165-preview.png', tiles, palette)
    report = {
        'master_sha256': MASTER,
        'output_sha256': file_sha(target),
        'headings': list(HEADINGS),
        'atlas_compression': compression,
        'changed_sectors': changed_sectors,
        'catalog_entries': catalog['bound_entries'],
        'native_gameplay': 'pending',
    }
    (output / 'options-v165-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'v165 {report["output_sha256"]}, {len(changed_sectors)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path, required=True)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator)
