"""English location captions for the Memories gallery backdrops (DAT2/OMOIDE.TZZ).

The archive holds 90 sector-aligned LZ streams. Their 256x244 8-bit backdrops end in a black caption band (rows
222-243) with an italic Japanese place name in the left 96 pixels. Each image keeps its own 256-colour palette, so the
caption is redrawn in that palette's neutral greys. 46 distinct captions are keyed by a hash of the bottom rows, so
every copy of a backdrop is patched alike. Slot sizes are kept. Runs on the exact v201 BIN.
`--preview PNG` shows every distinct caption before and after without writing a disc.
"""

import argparse
import hashlib
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from build_practice_v30 import rgb_palette, tim as parse_tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha
from surgical_lz_v143 import surgical_patch
from inventory_sweep import find_tims

RECORD = 'DAT2/OMOIDE.TZZ'
FONT = Path('C:/Windows/Fonts/arialbi.ttf')
TOP, BOTTOM, MAXW, CENTRE = 222, 244, 94, 46
# first five characters of md5(rows 224-243 of the backdrop) -> English caption
CAPTIONS = {
    '57c23': 'Classroom', 'ca0ed': 'Rooftop', '839ee': 'Schoolyard', 'b6b4e': 'Beach House', 'fe049': 'Festival',
    '71d17': 'Poolside', 'b51e1': 'Rooftop', '930b1': 'Love Shrine', 'e1d2e': '2F Hallway', 'b68bc': 'Poolside',
    '75d44': 'Cafe', 'e93e1': 'Party Hall', '9a4b8': 'Walkway', '49342': 'Poolside', 'b3248': 'Stage',
    'fe8ad': 'Festival', 'b1c66': 'Schoolyard', '7e8cc': 'Front Gate', '8a1cf': 'Plaza', '0cc78': 'Hotel Front',
    'fa40c': 'Gym', 'ff396': 'School Gate', '4de59': 'Beach', '34362': 'Courtyard', 'cbfb2': 'Clubhouse',
    '099da': 'Residential', '5bb98': '2F Hallway', '2ecc7': 'Lobby', '4c20a': 'Classroom', 'c0e98': 'Arcade',
    '9208b': 'Classroom', 'be0de': 'Cafe', '82872': 'Downtown', '587af': 'Infirmary', '429d6': 'Parasol Beach',
    '75197': 'Hallway', 'c24a1': 'Dept. Store', 'e4cb1': 'Schoolyard', '30c62': 'Riverbank', '79cd4': 'Clubhouse',
    '66983': 'Pool', 'c7d14': 'Poolside', 'faf02': 'Love Shrine', '03695': 'Schoolyard', '978d7': 'Sumo Club',
    'a1d90': 'Gym',
}


def key_of(pixels):
    return hashlib.md5(pixels[224:244].tobytes()).hexdigest()[:5]


def render(text):
    """Italic bold caption, as large as fits 94 px (squeezed to 80% at most); returns an 8-bit alpha image."""
    for size in range(20, 12, -1):
        font = ImageFont.truetype(str(FONT), size * 4)
        box = font.getbbox(text)
        width = (box[2] - box[0]) / 4
        if width <= MAXW or (width * 0.8 <= MAXW and size <= 18):
            break
    ink = Image.new('L', (box[2] - box[0] + 16, size * 8), 0)
    ImageDraw.Draw(ink).text((8 - box[0], size * 2), text, fill=255, font=font)
    cap = font.getbbox('H')
    rows = BOTTOM - TOP
    top = int(round(rows * 4 / 2 - (size * 2 + (cap[1] + cap[3]) / 2)))
    canvas = Image.new('L', (ink.width, rows * 4), 0)
    canvas.paste(ink, (0, top))
    squeeze = min(1.0, MAXW / max(1.0, width))
    small = canvas.resize((max(1, int(round(canvas.width / 4 * squeeze))), rows), Image.LANCZOS)
    alpha = np.asarray(small)
    cols = np.where(alpha.max(axis=0) > 20)[0]
    return alpha[:, cols[0]:cols[-1] + 1]


def paint(t, pixels, text):
    palette = rgb_palette(t, 0).astype(int)
    neutral = [i for i, (r, g, b) in enumerate(palette) if abs(r - g) <= 2 and abs(g - b) <= 2]
    black = min(neutral, key=lambda i: palette[i][0])
    grey = np.array([palette[i][0] for i in neutral])
    order = np.array(neutral)
    alpha = render(text)
    levels = order[np.abs(grey[None, None, :] - alpha[:, :, None]).argmin(axis=2)]
    out = pixels.copy()
    out[TOP:BOTTOM, 0:100] = black
    x = max(0, min(100 - alpha.shape[1], CENTRE - alpha.shape[1] // 2))
    out[TOP:BOTTOM, x:x + alpha.shape[1]] = levels
    return out


def patch_archive(archive, preview_rows=None):
    rebuilt = bytearray(archive)
    count, methods, seen = 0, [], {}
    for index in range(90):
        start, size = struct.unpack_from('<II', archive, index * 8)
        encoded = archive[start:start + size]
        original, _ = decode(encoded)
        patched = bytearray(original)
        touched = False
        for t in find_tims(original):
            if (t['width'], t['height']) != (256, 244) or t['mode'] != 1:
                continue
            key = key_of(t['pixels'])
            if key not in CAPTIONS:
                raise ValueError(f'Member {index} TIM {t["at"]:#x}: unknown caption {key}')
            new = paint(t, t['pixels'], CAPTIONS[key])
            patched[t['offset']:t['offset'] + new.size] = new.tobytes()
            touched = True
            count += 1
            seen.setdefault(key, (t, new))
        if not touched:
            methods.append('skip')
            continue
        patched = bytes(patched)
        try:
            stream, _ = surgical_patch(encoded, patched, equalize_size=True)
            if len(stream) > size or decode(stream + bytes(8))[0] != patched:
                raise ValueError('surgical stream does not fit')
            compressed, method = stream + bytes(size - len(stream)), 'surgical'
        except ValueError:
            compressed, _ = compress(patched, encoded, allow_previous_page=True)
            method = 'encoder'
            if len(compressed) != size or decode(compressed)[0] != patched:
                raise ValueError(f'Member {index} did not re-encode inside its slot')
        methods.append(method)
        rebuilt[start:start + size] = compressed
    print('encoders:', {m: methods.count(m) for m in set(methods)})
    return bytes(rebuilt), count, seen


def preview_sheet(source, path):
    """Before and after for every distinct caption, without re-encoding."""
    archive = source.record(RECORD)
    seen = {}
    for index in range(90):
        start, size = struct.unpack_from('<II', archive, index * 8)
        data = decode(archive[start:start + size])[0]
        for t in find_tims(data):
            if (t['width'], t['height']) == (256, 244) and t['mode'] == 1:
                seen.setdefault(key_of(t['pixels']), t)
    rows = []
    for key, t in seen.items():
        new = paint(t, t['pixels'], CAPTIONS[key])
        pal = rgb_palette(t, 0)
        old_im = Image.fromarray(pal[t['pixels']][TOP - 2:BOTTOM, 0:130])
        new_im = Image.fromarray(pal[new][TOP - 2:BOTTOM, 0:130])
        row = Image.new('RGB', (270, old_im.height))
        row.paste(old_im, (0, 0)); row.paste(new_im, (136, 0))
        rows.append(row)
    cols = 4
    h = rows[0].height + 2
    sheet = Image.new('RGB', (cols * 276, ((len(rows) + cols - 1) // cols) * h), (60, 60, 60))
    for i, row in enumerate(rows):
        sheet.paste(row, ((i % cols) * 276, (i // cols) * h))
    sheet.save(path)


def build(master, output, master_sha):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    archive, count, _ = patch_archive(source.record(RECORD))
    replacements = {RECORD: archive}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-gallery-captions.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'captions': count,
              'changed_sectors': changed}
    (output / 'gallery-captions-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{count} captions, {len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--master-sha')
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    if args.preview:
        preview_sheet(Disc(args.master), args.preview)
    else:
        build(args.master, args.output, args.master_sha)
