"""English special-move names for the Edit mode move pictures (DAT2/EDITCE.BIZ).

The archive holds 32 sector-aligned LZ streams, each a 256x256 4-bit TIM without a palette (grey levels 0-15) whose
top rows are 20-pixel lines of centred Japanese move names. `translations/edit_moves_en.json` lists the English line
for every row. v199 clears each translated row, sets the English in the same grey ramp and keeps every stream's slot
size. Runs on the exact v198 BIN. `--preview PNG` shows the first eight sheets without writing a disc.
"""

import argparse
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha
from surgical_lz_v143 import surgical_patch

RECORD = 'DAT2/EDITCE.BIZ'
WIDTH, HEIGHT, ROW = 256, 256, 20
HEADER = 20
FONT = Path('C:/Windows/Fonts/arialbd.ttf')
ENTRIES = 32


def read_pixels(data):
    if data[:8] != bytes.fromhex('1000000000000000') or struct.unpack_from('<HHHH', data, 12) != (512, 0, 64, 256):
        raise ValueError('Unexpected move picture header')
    raw = np.frombuffer(data[HEADER:HEADER + WIDTH * HEIGHT // 2], np.uint8)
    pixels = np.empty(raw.size * 2, np.uint8)
    pixels[::2], pixels[1::2] = raw & 15, raw >> 4
    return pixels.reshape(HEIGHT, WIDTH)


def write_pixels(data, pixels):
    flat = pixels.reshape(-1)
    packed = (flat[::2] | (flat[1::2] << 4)).astype(np.uint8).tobytes()
    out = bytearray(data)
    out[HEADER:HEADER + len(packed)] = packed
    return bytes(out)


def render_row(text):
    """Largest size that fits 250x17 pixels, squeezed a little in width when a name is still too long."""
    for size in range(17, 8, -1):
        font = ImageFont.truetype(str(FONT), size)
        left, top, right, bottom = font.getbbox(text)
        if right - left <= 250 and bottom - top <= 17:
            break
    ink = Image.new('L', (right - left, bottom - top))
    ImageDraw.Draw(ink).text((-left, -top), text, fill=255, font=font)
    if ink.width > 250:
        ink = ink.resize((250, ink.height), Image.LANCZOS)
    row = np.zeros((ROW, WIDTH), np.uint8)
    y, x = (ROW - ink.height) // 2, (WIDTH - ink.width) // 2
    levels = np.round(np.asarray(ink) / 255 * 15).astype(np.uint8)
    levels[levels < 3] = 0
    row[y:y + ink.height, x:x + ink.width] = levels
    return row


def patch_archive(archive, entries):
    rebuilt = bytearray(archive)
    sheets, lines, methods = [], 0, []
    for index in range(ENTRIES):
        start, size = struct.unpack_from('<II', archive, index * 8)
        encoded = archive[start:start + size]
        original, _ = decode(encoded)
        pixels = read_pixels(original)
        for line, item in enumerate(entries[index]):
            if item is None:
                continue
            top = line * ROW
            if not pixels[top:top + ROW].any():
                raise ValueError(f'Sheet {index} row {line} is empty, expected {item["jp"]}')
            pixels[top:top + ROW] = render_row(item['en'])
            lines += 1
        patched = write_pixels(original, pixels)
        # Prefer the original stream layout (as the ending text builders do). A few sheets need more tokens than the
        # original had; those fall back to the full encoder, which may end the stream before the last sector.
        try:
            stream, _ = surgical_patch(encoded, patched, equalize_size=True)
            method = 'surgical'
            if len(stream) > size or decode(stream + bytes(8))[0] != patched:
                raise ValueError('surgical stream does not fit')
            compressed = stream + bytes(size - len(stream))
        except ValueError:
            compressed, _ = compress(patched, encoded, allow_previous_page=True)
            method = 'encoder'
            if len(compressed) != size or decode(compressed)[0] != patched:
                raise ValueError(f'Sheet {index} did not re-encode inside its slot')
        methods.append(method)
        rebuilt[start:start + size] = compressed
        sheets.append(pixels)
    print('encoders:', {m: methods.count(m) for m in set(methods)})
    return bytes(rebuilt), sheets, lines


def preview(sheets, path):
    image = Image.new('L', (WIDTH * 4, 270 * 2))
    for index, pixels in enumerate(sheets[:8]):
        image.paste(Image.fromarray(pixels[:260] * 17), ((index % 4) * WIDTH, (index // 4) * 270))
    image.save(path)


def build(master, output, master_sha, entries):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    archive, _, lines = patch_archive(source.record(RECORD), entries)
    replacements = {RECORD: archive}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-edit-moves.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'rows': lines,
              'changed_sectors': changed}
    (output / 'edit-moves-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{lines} rows, {len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--master-sha')
    parser.add_argument('--copy', type=Path, default=Path(__file__).parent.parent / 'translations' / 'edit_moves_en.json')
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    table = json.loads(args.copy.read_text(encoding='utf-8'))['entries']
    if args.preview:
        _, sheets, _ = patch_archive(Disc(args.master).record(RECORD), table)
        preview(sheets, args.preview)
    else:
        build(args.master, args.output, args.master_sha, table)
