"""English staff-credit role titles for the staff roll sheets (DAT2/EDSR.BIZ and DAT2/MGSTAFF1.BIZ).

Both files hold 4-bit credit text sheets made of 256-pixel columns of 20-pixel lines. Role titles are green and are
followed or preceded by white names in flowing lines. v201 keeps every name exactly as drawn and repaints only the green
role titles (and two white company labels) in English: the line is rebuilt with the names moved sideways to make room.
Sheets: EDSR 0xa0000 (1024x256) and 0xc0800 (512x256); MGSTAFF1 holds 20 members, each with the same 0xa0000 (1024x256)
and 0xc0800 (768x256) sheets. Every stream keeps its slot size. Runs on the exact v200 BIN.
`--preview PNG` writes the four patched sheets without writing a disc.
"""

import argparse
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

FONT = Path('C:/Windows/Fonts/arialbd.ttf')
LINE, COLUMN, LIMIT, GAP = 20, 256, 254, 4
BG, GREEN_RAMP, WHITE_RAMP = 7, [7, 1, 2, 3, 4, 5, 6], [7, 8, 9, 10, 11, 12, 13, 14, 15]
SQUEEZES = (1.0, 0.92, 0.84, 0.76)

# role key -> English alternatives, longest first
T = {
    'COMMITTEE': ['JUSTICE GAKUEN PRODUCTION COMMITTEE', 'JUSTICE GAKUEN PRODUCTION COMM.', 'JUSTICE GAKUEN COMMITTEE'],
    'PLANNING': ['PLANNING', 'PLAN'],
    'PROGRAM': ['PROGRAMMING', 'PROGRAM'],
    'CHARA': ['CHARACTER ILLUSTRATION', 'CHARACTER ART', 'CHARA. ART'],
    'PROGSUP': ['PROGRAM SUPPORT', 'PROGRAM HELP', 'PRG SUPPORT'],
    'DIARYPROG': ['NEKKETSU SEISHUN NIKKI PROGRAM', 'NEKKETSU DIARY PROGRAM', 'DIARY PROGRAM'],
    'ASSIST': ['ASSISTANT', 'ASST.'],
    'SFX': ['SOUND EFFECTS', 'SOUND FX', 'SFX'],
    'REC': ['RECORDING', 'REC.'],
    'MUSICARR': ['MUSIC & ARRANGEMENT', 'COMPOSE/ARRANGE', 'MUSIC/ARR.'],
    'MODEL3D': ['3D MODEL DESIGN', '3D MODELS', '3D MODEL'],
    'MOTION': ['MOTION DESIGN', 'MOTION'],
    'SCROLL': ['SCROLL DESIGN', 'SCROLL'],
    'OPDEMO': ['OPENING DEMO', 'OP. DEMO'],
    'MANUAL': ['MANUAL DESIGN', 'MANUAL'],
    'PSTAFF': ['PROJECT STAFF', 'STAFF'],
    'THANKS': ['SPECIAL THANKS', 'THANKS'],
    'VOICE': ['VOICE CAST', 'VOICES', 'VOICE'],
    'RARE': ['RARE NEKKETSU CARD', 'RARE CARDS', 'RARE CARD'],
    'HAYATO': ['NEKKETSU HAYATO DESIGN HELP', 'HAYATO DESIGN HELP', 'HAYATO DESIGN'],
    'THEME1': ['THEME SONG "BURNING BEAT"', 'THEME SONG', 'THEME'],
    'THEME2': ['"WHERE TOMORROW LEADS"', '"TOMORROW\'S PATH"'],
    'LYRMUS': ['LYRICS/MUSIC', 'LYR/MUS'],
    'ARR': ['ARRANGED', 'ARR.'],
    'VOCALS': ['VOCALS', 'VOX'],
    'PRODUCER': ['PRODUCER', 'PROD.'],
    'GENPROD': ['GENERAL PRODUCER', 'GEN. PRODUCER'],
    'ANIMPROD': ['ANIMATION PRODUCTION', 'ANIMATION PROD.'],
    'DIRECTOR': ['DIRECTOR', 'DIR.'],
    'STORYBOARD': ['STORYBOARD', 'STORYBD.'],
    'ANIMCHARA': ['ANIMATION CHARACTERS', 'ANIM. CHARACTERS'],
    'ART': ['ART'],
    'SOUNDDIR': ['SOUND DIRECTOR', 'SOUND DIR.'],
    'OPKEY': ['OPENING KEY ANIMATION', 'OPENING KEY ANIM.'],
    'EDKEYA': ['ENDING KEY ANIMATION A', 'ENDING KEY ANIM. A'],
    'EDKEYB': ['ENDING KEY ANIMATION B', 'ENDING KEY ANIM. B'],
    'PRODSUP': ['PRODUCTION SUPPORT', 'PROD. HELP'],
    'DIGIWORK': ['DIGITAL WORK'],
    'DIGIPAINT': ['DIGITAL PAINT'],
    'SCHOOLSONG': ['"JUSTICE GAKUEN SCHOOL SONG"', '"SCHOOL SONG"'],
    'LYRICS': ['LYRICS'],
    'MUSIC': ['MUSIC'],
    'VOCAL': ['VOCAL'],
}
# sheet -> {(column, line, ordinal): role key}; ordinals count green spans left to right in the line
ROLES = {
    'EDSR_A': {(0, 0, 0): 'COMMITTEE', (0, 1, 0): 'PLANNING', (0, 3, 0): 'PROGRAM', (0, 6, 0): 'CHARA', (0, 10, 0): 'PROGSUP',
               (1, 1, 0): 'SFX', (1, 2, 0): 'REC', (1, 3, 0): 'MUSICARR', (1, 4, 0): 'MODEL3D', (1, 6, 0): 'MOTION',
               (1, 9, 0): 'SCROLL', (2, 1, 0): 'OPDEMO', (2, 3, 0): 'MANUAL', (2, 5, 0): 'PSTAFF', (2, 9, 0): 'THANKS',
               (3, 0, 0): 'VOICE', (3, 5, 0): 'VOICE', (3, 10, 0): 'RARE'},
    'EDSR_B': {(0, 0, 0): 'HAYATO', (0, 3, 0): 'THEME1', (0, 4, 0): 'THEME2', (0, 5, 0): 'LYRMUS', (0, 5, 1): 'ARR',
               (0, 6, 0): 'VOCALS', (0, 7, 0): 'PRODUCER', (0, 9, 0): 'GENPROD'},
    'MGS_A': {(0, 0, 0): 'COMMITTEE', (0, 1, 0): 'PLANNING', (0, 3, 0): 'ASSIST', (0, 6, 0): 'CHARA', (0, 8, 0): 'PROGRAM',
              (0, 11, 0): 'DIARYPROG', (1, 1, 0): 'PROGSUP', (1, 4, 0): 'MOTION', (1, 11, 0): 'MODEL3D', (2, 0, 0): 'SFX',
              (2, 1, 0): 'MUSICARR', (2, 2, 0): 'MANUAL', (2, 4, 0): 'SCROLL', (2, 10, 0): 'PSTAFF', (3, 1, 0): 'THANKS',
              (3, 4, 0): 'VOICE'},
    'MGS_B': {(0, 0, 0): 'ANIMPROD', (0, 1, 0): 'DIRECTOR', (0, 2, 0): 'STORYBOARD', (0, 4, 0): 'ANIMCHARA', (0, 5, 0): 'ART',
              (0, 7, 0): 'SOUNDDIR', (0, 8, 0): 'OPKEY', (0, 11, 0): 'EDKEYA', (1, 1, 0): 'EDKEYB', (1, 2, 0): 'SFX',
              (1, 3, 0): 'PRODSUP', (1, 4, 0): 'DIGIWORK', (1, 6, 0): 'DIGIPAINT', (1, 8, 0): 'THEME1', (1, 9, 0): 'THEME2',
              (1, 10, 0): 'LYRMUS', (1, 10, 1): 'ARR', (1, 11, 0): 'VOCALS', (2, 0, 0): 'SCHOOLSONG', (2, 1, 0): 'LYRICS',
              (2, 1, 1): 'MUSIC', (2, 2, 0): 'VOCAL', (2, 3, 0): 'HAYATO', (2, 6, 0): 'PRODUCER', (2, 8, 0): 'GENPROD'},
}
# white company labels repainted as whole lines: sheet -> {(column, line): English}
WHITE = {'MGS_B': {(0, 6): '(KOBAYASHI PRODUCTION)', (1, 7): 'VISUAL WORKSHOP'}}
# EDSR 0xc0800 column 1, line 0: the small "(gojuon order)" note beside ALL STAFF
NOTE = ('EDSR_B', 1, (153, 246), '(KANA ORDER)')
SHEETS = {'EDSR_A': 0xa0000, 'EDSR_B': 0xc0800, 'MGS_A': 0xa0000, 'MGS_B': 0xc0800}


def classes(tim_):
    palette = rgb_palette(tim_, 0).astype(int)
    kinds = np.full(256, '.', dtype='U1')
    for i, (r, g, b) in enumerate(palette):
        kinds[i] = 'g' if g - r > 30 else ('w' if r >= 100 else ('.' if r < 40 else 'n'))
    return kinds


def setup(t):
    """Pick the background index and the green and white ramps from this sheet's palette (they differ per sheet)."""
    global BG, GREEN_RAMP, WHITE_RAMP
    palette = rgb_palette(t, 0).astype(int)[:16]
    BG = int(np.bincount(t['pixels'].ravel()).argmax())
    green = sorted((i for i, (r, g, b) in enumerate(palette) if g - r > 30), key=lambda i: palette[i][1])
    grey = sorted((i for i, (r, g, b) in enumerate(palette) if abs(r - g) < 12 and abs(g - b) < 12 and r > palette[BG][0]),
                  key=lambda i: palette[i][0])
    GREEN_RAMP, WHITE_RAMP = [BG] + green, [BG] + grey


def green_spans(sl, kinds):
    """Green role spans in one 20-pixel line: tokens at least 14 wide, merged when within 24 pixels."""
    c = kinds[sl]
    g, w = (c == 'g').sum(axis=0), (c == 'w').sum(axis=0)
    ink = (c != '.').any(axis=0)
    tokens, cur = [], None
    for x in range(sl.shape[1]):
        if not ink[x]:
            continue
        k = 'g' if g[x] > w[x] else 'w'
        if g[x] == 0 and w[x] == 0:
            k = cur[0] if cur else 'w'
        if cur and cur[0] == k and x - cur[2] <= 6:
            cur[2] = x
        else:
            if cur:
                tokens.append(cur)
            cur = [k, x, x]
    if cur:
        tokens.append(cur)
    spans = []
    for k, a, b in tokens:
        if k == 'g' and b - a + 1 >= 14:
            if spans and a - spans[-1][1] <= 24:
                spans[-1][1] = b
            else:
                spans.append([a, b])
    return spans


def render(text, ramp, size=17, squeeze=1.0, rows=LINE):
    font = ImageFont.truetype(str(FONT), size * 4)
    box = font.getbbox(text)
    ink = Image.new('L', (box[2] - box[0] + 8, size * 6), 0)
    ImageDraw.Draw(ink).text((4 - box[0], size), text, fill=255, font=font)
    cap = font.getbbox('H')
    centre = size + (cap[1] + cap[3]) / 2
    shift = int(round(rows * 4 / 2 - centre))
    canvas = Image.new('L', (ink.width, rows * 4), 0)
    canvas.paste(ink, (0, shift))
    width = max(1, int(round(canvas.width / 4 * squeeze)))
    small = canvas.resize((width, rows), Image.LANCZOS)
    levels = np.round(np.asarray(small) / 255 * (len(ramp) - 1)).astype(int)
    out = np.full((rows, width), BG, np.uint8)
    out[levels > 0] = np.array(ramp)[levels[levels > 0]]
    cols = np.where((out != BG).any(axis=0))[0]
    return out[:, cols[0]:cols[-1] + 1]


def fit(key, ramp, allowed):
    for text in T[key]:
        for squeeze in SQUEEZES:
            image = render(text, ramp, squeeze=squeeze)
            if image.shape[1] <= allowed:
                return text, image
    return T[key][-1], render(T[key][-1], ramp, squeeze=SQUEEZES[-1])


def last_ink(sl, start):
    cols = np.where((sl[:, start:] != BG).any(axis=0))[0]
    return start + cols[-1] if len(cols) else start - 1


def rebuild_line(sl, spans, keys):
    new = np.full_like(sl, BG)
    shift, prev, chosen = 0, 0, []
    for n, ((a, b), key) in enumerate(zip(spans, keys)):
        chunk = sl[:, prev:a]
        before = GAP if (chunk != BG).any() else 0
        if before:
            width = max(0, min(chunk.shape[1], COLUMN - prev - shift))
            new[:, prev + shift:prev + shift + width] = chunk[:, :width]
        has_after = (sl[:, b + 1:] != BG).any()
        right = last_ink(sl, b + 1)
        later = len(spans) - n - 1
        reserve = (GAP if has_after else 0) + 14 * later
        allowed = (b - a + 1) + max(0, LIMIT - (right + shift + before) - reserve)
        text, image = fit(key, GREEN_RAMP, allowed)
        x = a + shift + before
        new[:, x:x + image.shape[1]] = image[:, :max(0, COLUMN - x)]
        shift += before + image.shape[1] - (b - a + 1) + (GAP if has_after else 0)
        prev = b + 1
        chosen.append(text)
    tail = sl[:, prev:]
    if tail.shape[1] and (tail != BG).any():
        x = prev + shift
        width = max(0, min(tail.shape[1], COLUMN - x))
        new[:, x:x + width] = tail[:, :width]
    return new, chosen


def patch_sheet(name, pixels, kinds):
    out = pixels.copy()
    log = []
    by_line = {}
    for (col, line, ordinal), key in ROLES.get(name, {}).items():
        by_line.setdefault((col, line), {})[ordinal] = key
    for (col, line), keys in sorted(by_line.items()):
        top, left = line * LINE, col * COLUMN
        sl = pixels[top:top + LINE, left:left + COLUMN]
        spans = green_spans(sl, kinds)
        if len(spans) != len(keys):
            raise ValueError(f'{name} column {col} line {line}: found {len(spans)} green spans, expected {len(keys)}')
        new, chosen = rebuild_line(sl, spans, [keys[i] for i in range(len(keys))])
        out[top:top + LINE, left:left + COLUMN] = new
        log.append((col, line, chosen))
    for (col, line), text in WHITE.get(name, {}).items():
        top, left = line * LINE, col * COLUMN
        sl = pixels[top:top + LINE, left:left + COLUMN]
        cols = np.where((sl != BG).any(axis=0))[0]
        if not len(cols):
            raise ValueError(f'{name} column {col} line {line} is empty')
        allowed = LIMIT - cols[0]
        for squeeze in SQUEEZES:
            image = render(text, WHITE_RAMP, squeeze=squeeze)
            if image.shape[1] <= allowed:
                break
        new = np.full_like(sl, BG)
        new[:, cols[0]:cols[0] + image.shape[1]] = image
        out[top:top + LINE, left:left + COLUMN] = new
        log.append((col, line, [text]))
    if NOTE[0] == name:
        _, col, (x0, x1), text = NOTE
        left = col * COLUMN
        out[0:LINE, left + x0:left + x1 + 1] = BG
        image = render(text, WHITE_RAMP, size=12, squeeze=1.0)
        image = image[:, :x1 - x0 + 1]
        out[0:LINE, left + x0:left + x0 + image.shape[1]] = image
        log.append((col, 0, [text]))
    return out, log


def tim_at(data, offset, name):
    t = parse_tim(data, offset)
    if (t['width'], t['height']) != {'EDSR_A': (1024, 256), 'EDSR_B': (512, 256), 'MGS_A': (1024, 256), 'MGS_B': (768, 256)}[name]:
        raise ValueError(f'{name}: unexpected sheet size {t["width"]}x{t["height"]}')
    return t


def write_pixels(data, t, pixels):
    raw = pixels.ravel()
    packed = (raw[::2] | (raw[1::2] << 4)).astype(np.uint8).tobytes()
    out = bytearray(data)
    out[t['offset']:t['offset'] + len(packed)] = packed
    return bytes(out)


def patch_stream(encoded, names, sheets_out):
    original, _ = decode(encoded)
    patched = original
    for name in names:
        t = tim_at(patched, SHEETS[name], name)
        setup(t)
        pixels, log = patch_sheet(name, t['pixels'], classes(t))
        sheets_out[name] = (pixels, t, log)
        patched = write_pixels(patched, t, pixels)
    try:
        stream, _ = surgical_patch(encoded, patched, equalize_size=True)
        if len(stream) > len(encoded) or decode(stream + bytes(8))[0] != patched:
            raise ValueError('surgical stream does not fit')
        result, method = stream + bytes(len(encoded) - len(stream)), 'surgical'
    except ValueError:
        result, _ = compress(patched, encoded, allow_previous_page=True)
        method = 'encoder'
        if len(result) != len(encoded) or decode(result)[0] != patched:
            raise ValueError('stream did not re-encode inside its slot')
    return result, method


def patch_records(source):
    sheets = {}
    edsr, m1 = patch_stream(source.record('DAT2/EDSR.BIZ'), ('EDSR_A', 'EDSR_B'), sheets)
    archive = source.record('DAT2/MGSTAFF1.BIZ')
    rebuilt, methods = bytearray(archive), [m1]
    for index in range(20):
        start, size = struct.unpack_from('<II', archive, index * 8)
        stream, method = patch_stream(archive[start:start + size], ('MGS_A', 'MGS_B'), sheets)
        rebuilt[start:start + size] = stream
        methods.append(method)
    print('encoders:', {m: methods.count(m) for m in set(methods)})
    return {'DAT2/EDSR.BIZ': edsr, 'DAT2/MGSTAFF1.BIZ': bytes(rebuilt)}, sheets


def preview(sheets, path):
    rows = []
    for name in ('EDSR_A', 'EDSR_B', 'MGS_A', 'MGS_B'):
        pixels, t, _ = sheets[name]
        rows.append(Image.fromarray(rgb_palette(t, 0)[pixels]))
    image = Image.new('RGB', (1024, sum(r.height + 6 for r in rows)))
    y = 0
    for r in rows:
        image.paste(r, (0, y))
        y += r.height + 6
    image.save(path)


def build(master, output, master_sha):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    replacements, sheets = patch_records(source)
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-staff-credits.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    roles = {name: [[c, l, t] for c, l, t in sheets[name][2]] for name in sheets}
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed, 'roles': roles}
    (output / 'staff-credits-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--master-sha')
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    if args.preview:
        _, sheets = patch_records(Disc(args.master))
        preview(sheets, args.preview)
        for name in sheets:
            print(name, sheets[name][2])
    else:
        build(args.master, args.output, args.master_sha)
