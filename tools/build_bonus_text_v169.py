"""Build the English Bonus Videos list, shared prompts, and live Store UI."""

import argparse
import json
import os
from pathlib import Path
import struct

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation

from build_practice_v30 import replace_pixels, rgb_palette, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from endings_v156 import gray_lut
from img_label import restyle, text_mask
from native_resource_catalog import require_catalog
from options_v162 import LATIN
from practice_disc_v30 import Disc, compress, compress_python, decode, file_sha
from surgical_lz_v143 import parse, replay_len, token_words


MASTER = '4934c7f250a3351dcc3f385c688fa4ed882cbe5be6bb4ebe0f32b398f2bce2f1'
BASE = 0x800A2000
FONT = 'C:/Windows/Fonts/arialn.ttf'
BOLD = 'C:/Windows/Fonts/arialbd.ttf'
COPY = Path(__file__).resolve().parents[1] / 'translations' / 'bonus_en.json'
VIDEOS = 'DAT1/KOUBAI2.BIN'
STORE = 'DAT1/KOUBAI.BIN'
VIDEOS_ART = 'DAT2/KOUBAI1.TIZ'
STORE_ART = 'DAT2/KOUBAI.TIZ'
VIDEO_LABELS = 0x11E8
VIDEO_LABEL_SPACE = (0x15868, 0x16200)
STORE_DESCRIPTIONS = 0x2458
STORE_LABELS = 0x2CBC
STORE_DIALOGUE = 0x371C
OWNED_RECT = (788, 20, 40, 20)


def encode(text, width, rows=1):
    lines = text.split('\n')
    if len(lines) > rows or any(len(line) > width for line in lines):
        raise ValueError(f'String exceeds {width} cells by {rows} rows: {text!r}')
    encoded = []
    for line in lines:
        cells = bytearray()
        for letter in line:
            if letter == ' ':
                cells.extend(b'ccc')
            else:
                row, column = divmod(LATIN[letter], 16)
                cells.extend((0, column, row))
        encoded.append(cells)
    return b'\x80'.join(encoded) + b'\x81'


def string_at(overlay, pointer, limit):
    offset = struct.unpack_from('<I', overlay, pointer)[0] - BASE
    if not 0x10 <= offset < limit:
        raise ValueError(f'Unexpected string pointer at {pointer:#x}')
    end = offset
    while end < limit:
        token = overlay[end]
        if token == 0x81:
            return offset, bytes(overlay[offset:end + 1])
        if token == 0x80:
            end += 1
        elif token in (0, 1, 2, 3, 0x63):
            end += 3
        else:
            break
    raise ValueError(f'Invalid string at {offset:#x}')


def entries(start, values, limit, width, rows):
    return {start + index * 4: (limit, encode(value, width, rows))
            for index, value in enumerate(values)}


def write_strings(source, changes, ranges, *, padding=False):
    patched = bytearray(source)
    for start, end in ranges:
        if padding and any(source[start:end]):
            raise ValueError('Videos string padding is already in use')
        patched[start:end] = bytes(end - start)
    source_addresses = {}
    for pointer, (limit, _) in changes.items():
        start, native = string_at(source, pointer, limit)
        source_addresses.setdefault(start, set()).add(pointer)
        if not padding and not any(a <= start and start + len(native) <= b for a, b in ranges):
            raise ValueError(f'Store string at {start:#x} is outside the declared range')
    if not padding:
        for start, pointers in source_addresses.items():
            token = struct.pack('<I', BASE + start)
            found = {n for n in range(0, len(source) - 3, 4) if source[n:n + 4] == token}
            if found != pointers:
                raise ValueError(f'Unmapped reference to Store string {start:#x}')

    cursors = [start for start, _ in ranges]
    locations = {}
    for pointer, (_, value) in changes.items():
        if value not in locations:
            for index, (_, end) in enumerate(ranges):
                start = cursors[index]
                if start + len(value) <= end:
                    locations[value] = start
                    cursors[index] += len(value)
                    patched[start:cursors[index]] = value
                    break
            else:
                raise ValueError('Native Bonus string bank is full')
        struct.pack_into('<I', patched, pointer, BASE + locations[value])
    for pointer, (_, value) in changes.items():
        if string_at(patched, pointer, max(end for _, end in ranges))[1] != value:
            raise ValueError(f'String readback failed at {pointer:#x}')
    return patched, sum(cursor - start for cursor, (start, _) in zip(cursors, ranges))


def store_copy(copy):
    titles = copy['video_titles']
    formats = copy['description_formats']
    descriptions = list(copy['descriptions'])
    for title in titles[1:]:
        name, suffix = title.rsplit(' ', 1) if ' ' in title else (title, '')
        special = {'AKIRA ALT': 'unmasked', 'EDIT ED1': 'edit_good', 'EDIT ED2': 'edit_bad',
                   'CHRISTMAS': 'christmas', 'RAIZO EXTRA': 'raizo'}
        kind = special.get(title, {'CLUB TOUR': 'clubs', 'SUMMER': 'summer'}.get(name, suffix))
        descriptions.append(formats[kind].format(name=name))
    descriptions.extend([formats['sold'], formats['unavailable']])
    labels = copy['store_items'] + [copy['store_short_titles'].get(title, title) for title in titles]
    labels.extend(copy['store_unavailable'])
    first, second = copy['clerks'][:6], copy['clerks'][6:]
    dialogue = []
    for general, instructions in zip((first, second), copy['costume_instructions']):
        dialogue.extend(general)
        dialogue.extend(instructions.format(name=name) for name in ('HINATA', 'NATSU', 'TIFFANY', 'KYOKO'))
    if (len(descriptions), len(labels), len(dialogue)) != (83, 83, 20):
        raise ValueError('Store copy must match the native item and clerk tables')
    return descriptions, labels, dialogue


def patch_store(overlay, copy):
    descriptions, labels, dialogue = store_copy(copy)
    changes = entries(STORE_DESCRIPTIONS, descriptions, STORE_DESCRIPTIONS, 20, 4)
    changes.update(entries(STORE_LABELS, labels, STORE_LABELS, 10, 1))
    changes.update(entries(STORE_DIALOGUE, dialogue, STORE_DIALOGUE, 20, 4))
    ranges = [(0x10, STORE_DESCRIPTIONS), (0x25A4, STORE_LABELS), (0x2E08, STORE_DIALOGUE)]
    patched, used = write_strings(overlay, changes, ranges)
    # The original Yes highlight is two glyphs wide. Use three for YES.
    replace_instruction(patched, 0x6698, 0x24130002, 0x24130003)
    # Receipts use two length-prefixed captions around the live card numbers.
    native_receipt = (
        (0x3BAC, bytes.fromhex('05 01 05 02 00 01 07 01 01 07 00 0b 01 00 02 04')),
        (0x3BBC, bytes.fromhex('06 00 00 0b 02 01 00 00 01 09 02 02 00 00 09 0a 00 07 08')),
    )
    for (offset, original), caption in zip(native_receipt, copy['receipt'], strict=True):
        end = offset + len(original)
        if overlay[offset:end] != original or not caption.isalpha():
            raise ValueError(f'Unexpected Store receipt caption at {offset:#x}')
        glyphs = encode(caption, original[0])[:-1]
        patched[offset:end] = (bytes([len(caption)]) + glyphs).ljust(len(original), b'\0')
    # Leave one glyph of spacing between the single card number and ADDED.
    replace_instruction(patched, 0x59A0, 0x240600DC, 0x240600F0)
    return patched, used


def replace_instruction(overlay, offset, original, replacement):
    if struct.unpack_from('<I', overlay, offset)[0] != original:
        raise ValueError(f'Unexpected Bonus renderer instruction at {offset:#x}')
    struct.pack_into('<I', overlay, offset, replacement)


def patch_videos(overlay, copy):
    titles = copy['video_titles']
    if len(titles) != 68:
        raise ValueError('Videos copy must cover all 68 native entries')
    changes = entries(VIDEO_LABELS, titles, 0x610, 11, 1)
    patched, used = write_strings(overlay, changes, [VIDEO_LABEL_SPACE], padding=True)
    # The shared counter draws two glyphs by hand. Point them to our 40px
    # English label in the free cells on page 3, leaving the icon and count.
    for offset, original, replacement in (
        (0x66E0, 0x24140007, 0x24140001),  # First glyph row.
        (0x66E4, 0x2411000A, 0x24110002),  # Second glyph column.
        (0x66E8, 0x24140006, 0x24140001),  # Second glyph row.
        (0x673C, 0x24060280, 0x240602C0),  # Page 2 to page 3.
        (0x6EEC, 0x2416011A, 0x24160114),  # Videos row origin, 282 to 276.
    ):
        replace_instruction(patched, offset, original, replacement)
    return patched, used


def outlined_label(pixels, rect, title, fill, outline, size, align='left'):
    x, y, width, height = rect
    letters = text_mask(title, width, height, BOLD, pad=2, align=align, max_size=size)
    pixels[y:y + height, x:x + width] = np.where(
        letters, fill, np.where(binary_dilation(letters), outline, 0)
    )


def paint_art(decoded, name, copy):
    result = bytearray(decoded)
    if name == VIDEOS_ART:
        ui = tim(decoded, 0)
        rectangles = [(31, 208, 111, 16), (158, 208, 96, 16),
                      (16, 224, 96, 16), (16, 240, 161, 16)]
        pixels = ui['pixels'].copy()
        for rect, title in zip(rectangles, copy['footer'], strict=True):
            outlined_label(pixels, rect, title, fill=15, outline=4, size=14)
        rectangles.append((453, 0, 58, 27))
        outlined_label(pixels, rectangles[-1], copy['display_return'],
                       fill=15, outline=6, size=19, align='center')
        replace_pixels(result, ui, pixels, rectangles)
        preview = Image.fromarray(rgb_palette(ui, 3)[pixels[:256, :512]])
        atlas = tim(decoded, 0x21000)
        x, y, width, height = OWNED_RECT
        glyphs = atlas['pixels'].copy()
        if atlas['mode'] != 0 or glyphs[y:y + height, x:x + width].any():
            raise ValueError('Ownership label font cells are already in use')
        wider = text_mask(copy['owned'], 60, height, BOLD, pad=2, align='center', max_size=16)
        letters = Image.fromarray(wider.astype(np.uint8) * 255)
        glyphs[y:y + height, x:x + width] = gray_lut(atlas, 0)[
            np.asarray(letters.resize((width, height), Image.Resampling.LANCZOS))
        ]
        replace_pixels(result, atlas, glyphs, [OWNED_RECT])
        return bytes(result), preview

    ui = tim(decoded, 0x1E000)
    rectangles = [(7, 36, 149, 24), (103, 71, 124, 46)]
    points, title = copy['store_art']
    pixels = restyle(ui['pixels'], rectangles[1], title, FONT, outline_px=2,
                     align='center', max_size=37)
    outlined_label(pixels, rectangles[0], points, fill=15, outline=5, size=19)
    # The Japanese points label overlaps its underline through row 63.
    pixels[60:64, 7:146] = pixels[60:64, 153:154]
    rectangles.append((7, 60, 139, 4))
    replace_pixels(result, ui, pixels, rectangles)
    return bytes(result), Image.fromarray(rgb_palette(ui, 2)[pixels])


def fit_stream_tail(updated, encoded, profile, slot):
    """Extend a short stream to its original final sector with aligned blocks."""
    tokens, length = parse(encoded)
    final_sector = (profile['stream_bytes'] - 1) // 2048
    if (length - 1) // 2048 == final_sector:
        return encoded
    boundary = (length - 1) // 2048 * 2048
    at = consumed = 0
    for start in range(0, len(tokens), 16):
        if at == boundary:
            break
        block = tokens[start:start + 16]
        at += 2 + 2 * sum(map(token_words, block))
        consumed += 2 * sum(map(replay_len, block))
    if at != boundary:
        raise ValueError('Store texture stream tail begins in a partial block')
    tail = updated[consumed:]
    for literal_words in range(len(tail) // 2 + 1):
        stream = compress_python(tail, profile['max_match'], profile['max_block'],
                                 literal_words, profile['max_page'])
        end = boundary + len(stream)
        if final_sector * 2048 < end <= slot and not decode(stream, True)['crossing_blocks']:
            return encoded[:boundary] + stream + bytes(slot - end)
    raise ValueError('Could not fit Store textures in the original final sector')


def encoded_art(stored, updated, accelerator, *, fit_tail=False):
    profile = decode(stored, True)
    encoded, _ = compress(updated, stored, accelerator, allow_previous_page=fit_tail)
    if fit_tail:
        encoded = fit_stream_tail(updated, encoded, profile, len(stored))
    readback, rebuilt = decode(encoded)
    if (readback != updated or len(encoded) != len(stored) or encoded[:4] != stored[:4]
            or rebuilt['max_match'] > profile['max_match'] or rebuilt['max_block'] > profile['max_block']
            or rebuilt['max_page'] > profile['max_page'] or rebuilt['crossing_blocks']
            or (rebuilt['stream_bytes'] - 1) // 2048 != (profile['stream_bytes'] - 1) // 2048):
        raise ValueError('Bonus texture readback, signature or compression bounds failed')
    return encoded, rebuilt


def build(master, output, accelerator):
    if os.environ.get('JG2_MASTER', MASTER).lower() != MASTER:
        raise ValueError('JG2_MASTER must identify v168')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v168 BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    require_catalog(source)
    copy = json.loads(COPY.read_text(encoding='utf-8'))
    replacements = {}
    report = {'master_sha256': MASTER, 'native_gameplay': 'pending', 'records': {}}
    for name, patch in ((VIDEOS, patch_videos), (STORE, patch_store)):
        result, size = patch(source.record(name), copy)
        replacements[name] = bytes(result)
        report['records'][name] = {'string_bytes': size}
    previews = {}
    for name in (VIDEOS_ART, STORE_ART):
        stored = source.record(name)
        updated, previews[name] = paint_art(decode(stored)[0], name, copy)
        replacements[name], profile = encoded_art(stored, updated, accelerator, fit_tail=name == STORE_ART)
        report['records'][name] = profile
        print(f'{name} texture readback passed', flush=True)
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    for name, preview in previews.items():
        preview.save(output / (Path(name).stem + '-preview.png'))
    target = output / 'justice-gakuen2-v169.bin'
    changed = install_records(source, target, replacements)
    catalog = verify_disc(source, target, replacements, changed)
    if file_sha(master) != MASTER:
        raise ValueError('Master changed during the build')
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii')
    )
    report.update(output_sha256=file_sha(target), changed_sectors=changed,
                  catalog_entries=catalog['bound_entries'])
    (output / 'bonus-text-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'v169 {report["output_sha256"]}, {len(changed)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator)
