"""English for the last Japanese pieces of the normal-fight HUD.

DAT2/CEFT1.BIZ TIM 0x10800: 雹 -> HYO, 流 -> NAGARE, 熱血隼人 -> HAYATO, ロベルト -> ROBERTO, painted like the other name
labels (hud_v160), in the layering of the original art.
DAT2/CEFT1..6.BIZ TIM 0 (the shared effects sheet): the dream-attack burst word 友 / 情 -> TRUE / BOND.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from build_practice_v30 import tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from hud_v160 import _style, render_label
from inventory_sweep import find_tims
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha
from training_labels_v212 import layered, place
from training_menu_v211 import encode

HUD = 'DAT2/CEFT1.BIZ'
EFFECTS = [f'DAT2/CEFT{n}.BIZ' for n in range(1, 7)]
HUD_TIM = 0x10800
NAMES = [((26, 186, 21, 18), 'HYO'), ((49, 186, 22, 17), 'NAGARE'), ((120, 193, 23, 58), 'HAYATO'),
         ((146, 200, 20, 47), 'ROBERTO')]
# cell of each kanji of 友情 on the effects sheet, and its English
BURST = [((382, 33, 38, 14), 'TRUE'), ((382, 113, 38, 14), 'BOND')]
GLYPHS = {
    'T': ('XXXXXX', 'XXXXXX', '..XX..', '..XX..', '..XX..', '..XX..', '..XX..', '..XX..', '..XX..'),
    'R': ('XXXXX.', 'XX..XX', 'XX..XX', 'XX..XX', 'XXXXX.', 'XXXX..', 'XX.XX.', 'XX..XX', 'XX..XX'),
    'U': ('XX..XX', 'XX..XX', 'XX..XX', 'XX..XX', 'XX..XX', 'XX..XX', 'XX..XX', 'XXXXXX', '.XXXX.'),
    'E': ('XXXXXX', 'XXXXXX', 'XX....', 'XX....', 'XXXXX.', 'XX....', 'XX....', 'XXXXXX', 'XXXXXX'),
    'B': ('XXXXX.', 'XX..XX', 'XX..XX', 'XXXXX.', 'XXXXX.', 'XX..XX', 'XX..XX', 'XXXXXX', 'XXXXX.'),
    'O': ('.XXXX.', 'XXXXXX', 'XX..XX', 'XX..XX', 'XX..XX', 'XX..XX', 'XX..XX', 'XXXXXX', '.XXXX.'),
    'N': ('XX..XX', 'XXX.XX', 'XXX.XX', 'XXXXXX', 'XXXXXX', 'XX.XXX', 'XX.XXX', 'XX..XX', 'XX..XX'),
    'D': ('XXXXX.', 'XXXXXX', 'XX..XX', 'XX..XX', 'XX..XX', 'XX..XX', 'XX..XX', 'XXXXXX', 'XXXXX.'),
}


def put(data, texture, pixels):
    raw = pixels.ravel()
    packed = raw if texture['mode'] == 1 else raw[::2] | (raw[1::2] << 4)
    packed = packed.astype(np.uint8).tobytes()
    patched = bytearray(data)
    patched[texture['offset']:texture['offset'] + len(packed)] = packed
    return bytes(patched)


def paint_names(data, original):
    texture = next(t for t in find_tims(data) if t['at'] == HUD_TIM)
    style = tim(original, HUD_TIM)['pixels']
    layers = _style(style, [rect for rect, _ in NAMES])
    pixels = texture['pixels'].copy()
    for rect, text in NAMES:
        x, y, width, height = rect
        if not np.array_equal(pixels[y:y + height, x:x + width], style[y:y + height, x:x + width]):
            raise ValueError(f'{text} cell is not the original art')
        pixels = render_label(pixels, text, rect, layers)
    return put(data, texture, pixels), pixels, texture


def paint_burst(data):
    texture = next(t for t in find_tims(data) if t['at'] == 0)
    if (texture['mode'], texture['width'], texture['height']) != (0, 1024, 128):
        raise ValueError('Unexpected effects sheet')
    pixels = texture['pixels'].copy()
    for (x, y, width, height), text in BURST:
        core = np.hstack([np.pad(np.array([[c == 'X' for c in row] for row in GLYPHS[letter]]), ((0, 0), (0, 1)))
                          for letter in text])[:, :-1]
        pixels[y:y + height, x:x + width] = 0
        art = layered(core, [(7, 1), (6, 1)], [4, 3, 3, 2, 2, 3, 3, 4, 5])
        place(pixels, art, x + (width - art.shape[1]) // 2, y + (height - art.shape[0]) // 2)
    return put(data, texture, pixels), pixels, texture


def build(master, original_bin, output, master_sha):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source, original = Disc(master), Disc(original_bin)
    replacements, methods = {}, {}
    for name in EFFECTS:
        stored = source.record(name)
        data = paint_burst(decode(stored)[0])[0]
        if name == HUD:
            data = paint_names(data, decode(original.record(name))[0])[0]
        replacements[name], methods[name] = encode(stored, data)
        print(name, methods[name], flush=True)
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-fight-names.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed,
              'methods': methods}
    (output / 'fight-names-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}')


def preview(source, original, path):
    from PIL import Image
    data = decode(source.record(HUD))[0]
    out = []
    for pixels, texture, box, clut, size in (
            (*paint_names(data, decode(original.record(HUD))[0])[1:], (20, 180, 175, 256), 0, 256),
            (*paint_burst(data)[1:], (370, 24, 440, 134), 2, 16)):
        colours = np.array([((v & 31) * 8, ((v >> 5) & 31) * 8, ((v >> 10) & 31) * 8) for v in
                            (int(c) for c in texture['palette'][clut * size:(clut + 1) * size])], np.uint8)
        x0, y0, x1, y1 = box
        image = Image.fromarray(colours[pixels[y0:y1, x0:x1]])
        out.append(image.resize((image.width * 6, image.height * 6), Image.NEAREST))
    sheet = Image.new('RGB', (out[0].width + out[1].width + 20, max(i.height for i in out)), (60, 0, 60))
    sheet.paste(out[0], (0, 0))
    sheet.paste(out[1], (out[0].width + 20, 0))
    sheet.save(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--master-sha')
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    if args.preview:
        preview(Disc(args.master), Disc(args.original), args.preview)
    else:
        build(args.master, args.original, args.output, args.master_sha)
