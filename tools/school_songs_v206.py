"""English school-song lyric sheets (DAT2/KOUKA00-04.BIZ, 4-bit TIM 0x3c800).

Each Japanese sheet is a set of vertical columns (title, writer, verse 1, verse 2, read left to right). The English
sheet keeps the same size and palette and lists the same entries as horizontal lines, one per column, from
translations/school_songs_en.json. Index 15 is transparent; 0-14 are a grey ramp. Runs on the exact v205 BIN.
`--preview PNG` shows all five sheets without writing a disc.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from build_records_v163 import DISC_SIZE, install_records, verify_disc
from check_lz_v205 import zero_fills
from inventory_sweep import find_tims
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha
from surgical_lz_v143 import surgical_patch

RECORDS = [f'DAT2/KOUKA0{n}.BIZ' for n in range(5)]
TIM_AT, CLEAR = 0x3c800, 15
TEXT = Path(__file__).resolve().parent.parent / 'translations' / 'school_songs_en.json'
FONT = 'C:/Windows/Fonts/arialbd.ttf'
MARGIN = 6


def fit(text, width, size):
    while size > 8 and ImageFont.truetype(FONT, size).getlength(text) > width:
        size -= 1
    font = ImageFont.truetype(FONT, size)
    if font.getlength(text) > width:
        raise ValueError(f'Line too long: {text}')
    return font


def paint(tim, lines):
    width, height = tim['width'], tim['height']
    mask = Image.new('L', (width, height), 0)
    draw = ImageDraw.Draw(mask)
    step = height // len(lines)
    y = (height - step * len(lines)) // 2
    for line in lines:
        font = fit(line, width - 2 * MARGIN, min(12, step))
        draw.text((MARGIN, y + step // 2), line, font=font, fill=255, anchor='lm')
        y += step
    alpha = np.array(mask)
    greys = []
    for value in tim['palette'][:CLEAR]:
        v = int(value)
        greys.append(((v & 31) + (v >> 5 & 31) + (v >> 10 & 31)) * 255 // 93)
    greys = np.array(greys)
    lookup = np.array([int(np.abs(greys - a).argmin()) for a in range(256)], np.uint8)
    pixels = np.full((height, width), CLEAR, np.uint8)
    shadow = np.zeros_like(alpha, bool)
    shadow[1:, 1:] = alpha[:-1, :-1] > 100
    pixels[shadow] = lookup[40]
    ink = alpha > 60
    pixels[ink] = lookup[alpha[ink]]
    return pixels


def sheet(data):
    for tim in find_tims(data):
        if tim['at'] == TIM_AT:
            if tim['mode'] != 0 or tim['height'] != 256:
                raise ValueError('Unexpected lyric sheet')
            return tim
    raise ValueError('Lyric sheet not found')


def patch(source, index, lines):
    encoded = source.record(RECORDS[index])
    data = decode(encoded)[0]
    tim = sheet(data)
    new = paint(tim, lines)
    raw = new.ravel()
    packed = (raw[::2] | (raw[1::2] << 4)).astype(np.uint8).tobytes()
    patched = bytearray(data)
    patched[tim['offset']:tim['offset'] + len(packed)] = packed
    patched = bytes(patched)
    errors = []
    for method in ('encoder', 'encoder-previous-page', 'surgical'):
        try:
            if method == 'surgical':
                stream, _ = surgical_patch(encoded, patched, equalize_size=True)
            else:
                stream, _ = compress(patched, encoded, allow_previous_page=method != 'encoder')
                stream = stream.rstrip(b'\0') + bytes(8)
            stream += bytes(max(0, len(encoded) - len(stream)))
            while len(stream) > len(encoded) and stream[-1] == 0:
                stream = stream[:-1]
            if len(stream) != len(encoded) or decode(stream)[0] != patched or zero_fills(stream) != 0:
                raise ValueError('does not fit its slot cleanly')
            print(RECORDS[index], method)
            return stream, tim, new
        except (ValueError, IndexError) as error:
            errors.append(f'{method}: {error}')
    raise ValueError(f'{RECORDS[index]}: ' + '; '.join(errors))


def load_text():
    text = json.loads(TEXT.read_text(encoding='utf-8'))
    return [text[str(n)] for n in range(5)]


def build(master, output, master_sha):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    replacements = {RECORDS[n]: patch(source, n, lines)[0] for n, lines in enumerate(load_text())}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-school-songs.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed}
    (output / 'school-songs-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}')


def preview(source, path):
    sheets = []
    for n, lines in enumerate(load_text()):
        tim = sheet(decode(source.record(RECORDS[n]))[0])
        pixels = paint(tim, lines)
        lut = []
        for value in tim['palette']:
            v = int(value)
            lut.append([(v & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v >> 10 & 31) * 255 // 31])
        lut = np.array(lut, np.uint8)
        lut[CLEAR] = (0, 0, 60)
        sheets.append(Image.fromarray(lut[pixels]))
    canvas = Image.new('RGB', (384 * 3 + 20, 256 * 2 + 10), (80, 80, 80))
    for i, im in enumerate(sheets):
        canvas.paste(im, ((i % 3) * 394, (i // 3) * 266))
    canvas.save(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--master-sha')
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    if args.preview:
        preview(Disc(args.master), args.preview)
    else:
        build(args.master, args.output, args.master_sha)
