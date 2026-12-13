"""English heading for the password screen, and corrected code-menu text. Runs on the exact v216 BIN.

The heading is seven 40x40 tiles listed at DAT1/PASS.BIN 0x64c as (texture page, column, row): パ, ワ and 入力 come
from a sheet inside DAT2/EDITMOJI.TIZ (TIM at stream offset 0x21000, VRAM 704,0); ス, ー, ド were borrowed from the
Options heading cells, which now hold English. PASSWORD is painted into the sheet's four heading tiles, and the loop
draws only those four, centred. The same sheet holds the 0xffRC glyphs (R row, C column of 20 px cells), which shows
the code menu is about special-move usage rates, not fighter stats as v216 had it; 男/女 become M/F.
"""

import argparse
import json
import struct
from pathlib import Path

import numpy as np

import build_options_headings_v165 as headings
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from loading_card_art_v207 import encode as encode_fast
from native_resource_catalog import require_catalog
from password_text_v216 import glyph
from practice_disc_v30 import Disc, decode, file_sha

PASS, SHEET = 'DAT1/PASS.BIN', 'DAT2/EDITMOJI.TIZ'
TIM_AT, PIXELS_AT, ROW_BYTES = 0x21000, 0x21014, 128
TABLE, TILES = 0x64C, ((11, 0, 0), (15, 5, 2), (11, 1, 0), (15, 1, 1), (15, 3, 2), (11, 2, 0), (11, 3, 0))
# file offset -> (original word, new word): first tile x 116 -> 176, tile count 7 -> 4.
CODE = {0x1F3C: (0x24160074, 0x241600B0), 0x20B4: (0x2AE20007, 0x2AE20004)}
# string offset -> (cells that fit before the next string, English)
TEXT = {
    0x3BC: (5, 'Rates'), 0x418: (1, 'M'), 0x41C: (1, 'F'),
    0x4A4: (9, 'Set move'), 0x4B8: (7, 'rates'),
    0x4C8: (9, 'Show move'), 0x4DC: (13, 'rate password'),
    0x4F8: (9, 'Enter a'), 0x50C: (11, 'rate code'),
}
headings.GLYPHS['W'] = ('10001', '10001', '10001', '10101', '11111', '11011', '10001')


def patch_pass(data):
    result = bytearray(data)
    if tuple(tuple(data[TABLE + i * 3:TABLE + i * 3 + 3]) for i in range(7)) != TILES:
        raise ValueError('Unexpected heading tile table')
    for column in range(4):
        result[TABLE + column * 3:TABLE + column * 3 + 3] = bytes((11, column, 0))
    for at, (old, new) in CODE.items():
        if struct.unpack_from('<I', data, at)[0] != old:
            raise ValueError(f'Unexpected instruction at {at:#x}')
        struct.pack_into('<I', result, at, new)
    for at, (room, english) in TEXT.items():
        if len(english) > room:
            raise ValueError(f'{english!r} does not fit at {at:#x}')
        struct.pack_into(f'<{len(english) + 1}H', result, at, len(english), *(glyph(c) for c in english))
    return bytes(result)


def heading():
    return np.hstack([headings.letter_tile(pair) for pair in ('PA', 'SS', 'WO', 'RD')])


def patch_sheet(decoded):
    if struct.unpack_from('<IIIHHHH', decoded, TIM_AT) != (0x10, 0, 0x800C, 704, 0, 64, 256):
        raise ValueError('Unexpected word sheet')
    result = bytearray(decoded)
    tile = heading()
    for y in range(40):
        row = tile[y, 0::2] | (tile[y, 1::2] << 4)
        result[PIXELS_AT + y * ROW_BYTES:PIXELS_AT + y * ROW_BYTES + 80] = row.astype(np.uint8).tobytes()
    return bytes(result)


def encode(stored, updated, accelerator):
    stream, method = encode_fast(stored, updated, accelerator)
    return stream, method


def build(master, output, master_sha, accelerator):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    stored = source.record(SHEET)
    updated = patch_sheet(decode(stored)[0])
    sheet, method = encode(stored, updated, accelerator)
    if len(sheet) != len(stored) or decode(sheet)[0] != updated:
        raise ValueError('Sheet did not re-encode into its slot')
    replacements = {PASS: patch_pass(source.record(PASS)), SHEET: sheet}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-password-heading.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed,
              'sheet_method': method, 'strings': {hex(at): english for at, (_, english) in TEXT.items()}}
    (output / 'password-heading-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, {method}, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    parser.add_argument('--accelerator', type=Path, default=Path('C:/Users/Fluent/JG2-Project/build-tools/practice_lz.dll'))
    args = parser.parse_args()
    build(args.master, args.output, args.master_sha, args.accelerator)
