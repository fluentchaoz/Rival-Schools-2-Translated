"""English for the password screens (DAT1/PASS.BIN) and the memory-card save title (SLPS_021.20, DAT1/MGAME.BIN).

Password strings are a u16 count and u16 glyph codes into the menu font (MENU.BIZ TIM 0, 12 cells per row, code =
row*16 + column; on this screen kanji pages start every 16 rows; 0x0fff = blank). Each English line keeps the Japanese
cell count, so positions and the button/column alignment stay. The save title is a full-width Shift-JIS string.
"""

import argparse
import json
import struct
from pathlib import Path

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, file_sha

PASS, EXE, MGAME = 'DAT1/PASS.BIN', 'SLPS_021.20', 'DAT1/MGAME.BIN'
BLANK = 0x0FFF
BASE = 0x8017A000
# string offset -> (cells in the original, English of exactly that many cells)
TEXT = {
    0x00C: (5, ' Stop'),
    0x018: (14, 'Fwd Bck OK End'),
    0x038: (18, 'Name      OK No Lv'),
    0x060: (11, ' Wrong code'),
    0x078: (9, 'Start: OK'),
    0x08C: (9, 'Sel: Quit'),
    0x0A0: (12, 'Press button'),
    0x0BC: (13, 'Fighter saved'),
    0x0D8: (18, 'Enter another one?'),
    0x100: (8, 'Yes  No '),
    0x114: (6, 'Save? '),
}
# Second set (code menu and fighter status): offset -> (original cells, cells that fit before the next string, English)
MORE = {
    0x3BC: (5, 5, 'Stats'), 0x3C8: (5, 5, 'Show'), 0x3D4: (5, 5, 'Enter'), 0x3E0: (2, 3, 'Bck'),
    0x408: (3, 3, 'Atk'), 0x410: (3, 3, 'Def'),
    0x4A4: (9, 9, 'Set up a'), 0x4B8: (6, 7, 'fighter'),
    0x4C8: (9, 9, 'Show your'), 0x4DC: (13, 13, 'fighter code'),
    0x4F8: (9, 9, 'Enter a'), 0x50C: (11, 11, 'code'),
    0x56C: (5, 5, 'Awful'), 0x578: (2, 3, 'Low'), 0x580: (3, 3, 'Avg'), 0x588: (2, 3, 'Hi'), 0x590: (5, 5, 'Great'),
}
# Three left-aligned gauge labels share 0x3e8-0x408; repacked so each gets four letters. original -> (record, new, text)
GAUGES = {0x3E8: (0x454, 0x3E8, 'Life'), 0x3F4: (0x460, 0x3F2, 'Soul'), 0x400: (0x46C, 0x3FC, 'Guts')}
# The kana grid's confirm button is two glyphs (the kanji for "decide").
CONFIRM = 0x368
TITLE_JP = '私立ジャスティス学園熱血青春日記２のセーブデータです'.encode('cp932')
TITLE = 'ＲＩＶＡＬ　ＳＣＨＯＯＬＳ　２　ＳＡＶＥ　ＤＡＴＡ'.encode('cp932')
TITLES = {EXE: 0x74C50, MGAME: 0x28AF4}


def glyph(character):
    special = {' ': BLANK, '?': 0x55, ':': 0x73}
    if character in special:
        return special[character]
    order = '1234567890ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    index = order.index(character)
    return (index // 12) * 16 + index % 12


def patch_pass(data):
    result = bytearray(data)
    for at, (cells, english) in TEXT.items():
        if struct.unpack_from('<H', data, at)[0] != cells or len(english) != cells:
            raise ValueError(f'Unexpected length at {at:#x}')
        struct.pack_into(f'<{cells}H', result, at + 2, *(glyph(c) for c in english))
    for at, (cells, room, english) in MORE.items():
        if struct.unpack_from('<H', data, at)[0] != cells or len(english) > room:
            raise ValueError(f'Unexpected length at {at:#x}')
        struct.pack_into(f'<{len(english) + 1}H', result, at, len(english), *(glyph(c) for c in english))
    for old, (pointer, new, english) in GAUGES.items():
        if struct.unpack_from('<I', data, pointer)[0] != BASE + old:
            raise ValueError(f'Unexpected gauge record at {pointer:#x}')
        struct.pack_into(f'<{len(english) + 1}H', result, new, len(english), *(glyph(c) for c in english))
        struct.pack_into('<I', result, pointer, BASE + new)
    if struct.unpack_from('<2H', data, CONFIRM) != (0x1A8, 0x1A9):
        raise ValueError('Unexpected confirm button glyphs')
    struct.pack_into('<2H', result, CONFIRM, glyph('O'), glyph('K'))
    return bytes(result)


def patch_title(data, at):
    if data[at:at + len(TITLE_JP)] != TITLE_JP or len(TITLE) > len(TITLE_JP):
        raise ValueError(f'Unexpected save title at {at:#x}')
    result = bytearray(data)
    result[at:at + len(TITLE_JP)] = TITLE.ljust(len(TITLE_JP), b'\0')
    return bytes(result)


def build(master, output, master_sha):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    replacements = {PASS: patch_pass(source.record(PASS))}
    replacements.update({name: patch_title(source.record(name), at) for name, at in TITLES.items()})
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-password-text.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed,
              'strings': {hex(at): v[-1] for at, v in (*TEXT.items(), *MORE.items(), *GAUGES.items())},
              'save_title': TITLE.decode('cp932')}
    (output / 'password-text-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    args = parser.parse_args()
    build(args.master, args.output, args.master_sha)
