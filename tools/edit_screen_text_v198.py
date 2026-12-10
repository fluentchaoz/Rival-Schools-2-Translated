"""English text for the Edit mode screens (DAT1/KANRI.BIN, loaded at 0x800a2000).

Strings are a u16 count followed by u16 glyph codes into the menu font (MENU.BIZ TIM 0: 12 cells per row of 20 px,
code = row*16 + column; 0x0fff = blank; 0xffNN = special kanji). Each on-screen line is a record whose s16 x, y sit
just before its u32 string pointer. v198 repacks every string into the original string areas, updates the pointers
and moves x so each line stays centred where the Japanese was. Runs on the exact v197 BIN.
"""

import argparse
import json
import struct
from pathlib import Path

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, file_sha

RECORD = 'DAT1/KANRI.BIN'
BASE = 0x800a2000
PITCH = 20
BLANK, PERIOD_SOURCE, QUESTION = 0x0fff, 0xa1c, 0x55
# String storage, with holes left for the strings at 0x308-0x317 and 0x450-0x473.
AREAS = ((0x2d0, 0x308), (0x318, 0x450), (0x474, 0x4cc), (0x64c, 0x824), (0x92c, 0x95c), (0x9a4, 0x9d4))
RECORD_TABLES = (0x4cc, 0xa1c)
# original string offset -> (English, maximum cells on screen). The string areas are nearly full, so wording is
# short and repeated words are stored once. 0x308, 0x450 and 0x45c are already English and referenced by code.
TEXT = {
    # side buttons, first menu
    0x2d0: ('Data', 6), 0x2e0: ('Load', 6), 0x2e8: ('Save', 6), 0x2f0: ('Code', 6), 0x300: ('Exit', 6),
    # load and memory card messages
    0x318: ('Not loaded', 16), 0x330: ('Press to exit', 16), 0x34c: ('Loading', 16),
    0x35c: ('Load failed', 16), 0x374: ('Memory card', 16), 0x388: ('not found', 16),
    0x39c: ('unformatted', 16), 0x3b4: ('damaged', 16), 0x3c4: ('Press a button', 16),
    0x3e0: ('Load data?', 16), 0x3f4: ('Yes No ', 7),
    # status panel labels
    0x404: ('Health', 7), 0x410: ('Spirit', 7), 0x41c: ('Attack', 7), 0x424: ('Defense', 7),
    0x42c: ('Guts', 7), 0x434: ('Friend', 7), 0x444: ('Rival', 7),
    0x474: ('No EDIT data', 16), 0x490: ('Data error', 16),
    0x4a4: ('No save data', 16), 0x4c0: ('for this mode', 16),
    # side buttons, fighter menu
    0x64c: ('AI', 6), 0x65c: ('Stats', 6), 0x668: ('Moves', 6), 0x674: ('Code', 6), 0x684: ('Delete', 6),
    0x690: ('Back', 6),
    # help lines
    0x698: ('OK    NO', 8), 0x6ac: ('Pick a', 16), 0x6cc: ('fighter', 16),
    0x6dc: ('Set how the', 16), 0x6f8: ('CPU plays this', 16), 0x710: ('fighter', 16),
    0x720: ('View fighter', 16), 0x740: ('Stats', 16),
    0x750: ('View special', 16), 0x770: ('Moves', 16),
    0x77c: ('Make a', 16), 0x798: ('password', 16),
    0x7b4: ('Delete saved', 16), 0x7d4: ('fighter', 16),
    0x7e8: ('Main menu', 16), 0x808: ('Are you sure?', 16),
    # profile labels and ratings
    0x92c: ('Name', 7), 0x934: ('School', 7), 0x93c: ('Sex', 7), 0x944: ('Friend', 7),
    0x954: ('Boy', 6), 0x958: ('Girl', 6),
    0x9a4: ('Awful', 7), 0x9b0: ('Low', 7), 0x9b8: ('Normal', 7), 0x9c0: ('High', 7), 0x9c8: ('Great', 7),
}
# The side buttons share one column; the Japanese x values differ per label, so centre them all here.
BUTTONS = {0x2d0, 0x2e0, 0x2e8, 0x2f0, 0x300, 0x64c, 0x65c, 0x668, 0x674, 0x684, 0x690}
BUTTON_CENTRE = 440
# Lists drawn from a fixed left edge rather than centred.
LEFT_ALIGNED = {0x92c, 0x934, 0x93c, 0x944, 0x954, 0x958}


def glyph(character, period):
    if character == ' ':
        return BLANK
    if character == '.':
        return period
    if character == '?':
        return QUESTION
    order = '1234567890ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
    index = order.index(character)
    return (index // 12) * 16 + index % 12


def read_string(data, at):
    count = struct.unpack_from('<H', data, at)[0]
    return list(struct.unpack_from(f'<{count}H', data, at + 2))


def find_records(data):
    """(pointer offset, string offset) for every on-screen record that uses one of the translated strings."""
    found = []
    for at in range(RECORD_TABLES[0], RECORD_TABLES[1], 4):
        value = struct.unpack_from('<I', data, at)[0] - BASE
        if value in TEXT:
            found.append((at, value))
    return found


def patch_overlay(overlay):
    period = read_string(overlay, PERIOD_SOURCE)[1]
    originals = {at: read_string(overlay, at) for at in TEXT}
    encoded = {}
    for at, (english, limit) in TEXT.items():
        codes = [glyph(c, period) for c in english]
        if len(codes) > limit:
            raise ValueError(f'{english!r} is {len(codes)} cells, limit {limit}')
        encoded[at] = codes
    records = find_records(overlay)
    missing = set(TEXT) - {value for _, value in records}
    if missing:
        raise ValueError(f'Strings without a record: {sorted(map(hex, missing))}')

    patched = bytearray(overlay)
    for start, end in AREAS:
        patched[start:end] = bytes(end - start)
    free = [[start, end] for start, end in AREAS]
    placed, shared = {}, {}
    # Longest first so the small areas take the short strings.
    for at in sorted(encoded, key=lambda key: (-len(encoded[key]), key)):
        codes = encoded[at]
        if tuple(codes) in shared:
            placed[at] = shared[tuple(codes)]
            continue
        blob = struct.pack(f'<{len(codes) + 1}H', len(codes), *codes)
        need = (len(blob) + 3) & ~3
        slot = next((area for area in free if area[1] - area[0] >= need), None)
        if slot is None:
            raise ValueError(f'Out of string space at {TEXT[at][0]!r}')
        patched[slot[0]:slot[0] + len(blob)] = blob
        placed[at] = shared[tuple(codes)] = slot[0]
        slot[0] += need

    for pointer, at in records:
        struct.pack_into('<I', patched, pointer, BASE + placed[at])
        if at in LEFT_ALIGNED:
            continue
        x = struct.unpack_from('<h', overlay, pointer - 4)[0]
        if at in BUTTONS:
            # Two records reuse the first button string away from the button column; leave those in place.
            if not 360 <= x <= 420:
                continue
            new_x = BUTTON_CENTRE - len(encoded[at]) * PITCH // 2
        else:
            new_x = x + (len(originals[at]) - len(encoded[at])) * PITCH // 2
        struct.pack_into('<h', patched, pointer - 4, new_x)
    return bytes(patched), sum(end - start for start, end in free)


def build(master, output, master_sha):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    overlay, spare = patch_overlay(source.record(RECORD))
    replacements = {RECORD: overlay}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-edit-text.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'spare_bytes': spare,
              'strings': {hex(at): english for at, (english, _) in TEXT.items()},
              'changed_sectors': changed}
    (output / 'edit-text-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(report["strings"])} strings, {spare} spare bytes, {len(changed)} sectors, '
          f'SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    args = parser.parse_args()
    build(args.master, args.output, args.master_sha)
