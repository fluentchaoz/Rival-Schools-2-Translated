"""English Training-mode combo counter labels (DAT2/CEFT3.BIZ TIM 0x10800, strip y 112-119).

The strip is a 12-cell mini font (ãƒˆ ãƒ¼ ã‚¿ ãƒ« ã‚³ ãƒ³ ãƒœ ãƒ€ ãƒ¡ ã‚¸ ã‚¹ ã‚¢, about 15.7 px per cell). The game builds
`ãƒˆãƒ¼ã‚¿ãƒ«ã‚³ãƒ³ãƒœãƒ€ãƒ¡ãƒ¼ã‚¸` from cells 0-9 with the long-vowel cell 1 reused before ã‚¸, and `ãƒ€ãƒ¡ãƒ¼ã‚¸` from cells 7, 8, 1, 9.
Cell 1 therefore stays blank, and the new text is laid out so both lines read right:
  line 1 = cells 0..9:  `TTL` _ `COMBO` `DAM` `AGE` _   line 2 = cells 7, 8, 1, 9: `DAM` `AGE` _ _
Cells 10-11 (ã‚¹ ã‚¢) are unused by these labels and are left alone. Core index 15 with an index 1 outline, as the
originals. The sheet's current pixels are the base, so earlier jobs stay. Runs on the exact v203 BIN. The stream is made by the page-aware encoder (see patch()).
`--preview PNG` shows the strip without writing a disc.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from build_practice_v30 import rgb_image
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from inventory_sweep import find_tims
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha

TARGET, TIM_AT = 'DAT2/CEFT3.BIZ', 0x10800
Y0, Y1 = 112, 120
X0, PITCH, CELLS = 2.0, 15.67, 12
CORE, EDGE = 15, 1
# 3x5 capitals, drawn at a 5 px pitch so the words spread across the cells like the Japanese.
FONT = {
    'T': '111 010 010 010 010', 'L': '100 100 100 100 111', 'C': '011 100 100 100 011', 'O': '111 101 101 101 111',
    'M': '101 111 111 101 101', 'B': '110 101 110 101 110', 'D': '110 101 101 101 110', 'A': '010 101 111 101 101',
    'G': '011 100 101 101 011', 'E': '111 100 110 100 111',
}
PITCH_PX, TOP = 5, 114
# (centre x in sheet pixels, text): cell 0 | cell 1 stays blank | cells 2-5 | cells 7-8 (also the whole second line)
WORDS = ((9, 'TTL'), (64, 'COMBO'), (128, 'DAMAGE'))


def cell_x(k):
    return int(round(X0 + PITCH * k))


def word_mask(text):
    width = PITCH_PX * (len(text) - 1) + 3
    mask = np.zeros((5, width), bool)
    for i, ch in enumerate(text):
        rows = FONT[ch].split()
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                mask[y, i * PITCH_PX + x] = c == '1'
    return mask


def paint(px):
    px = px.copy()
    px[Y0:Y1, 0:163] = 0  # cells 0-9 plus the sprite overhang of cell 9 (x 159-162)
    for centre, text in WORDS:
        mask = word_mask(text)
        h, w = mask.shape
        left = centre - w // 2
        edge = np.zeros((h + 2, w + 2), bool)
        for dy in (0, 1, 2):
            for dx in (0, 1, 2):
                edge[dy:dy + h, dx:dx + w] |= mask
        ys, xs = np.nonzero(edge)
        px[TOP - 1 + ys, left - 1 + xs] = EDGE
        ys, xs = np.nonzero(mask)
        px[TOP + ys, left + xs] = CORE
    return px


def sheet(source):
    data = decode(source.record(TARGET))[0]
    for t in find_tims(data):
        if t['at'] == TIM_AT:
            return data, t
    raise ValueError('Training atlas not found')


def patch(source):
    encoded = source.record(TARGET)
    data, tim = sheet(source)
    if (tim['width'], tim['height'], tim['mode']) != (256, 256, 0):
        raise ValueError('Unexpected atlas geometry')
    new = paint(tim['pixels'])
    if (new == tim['pixels']).all():
        raise ValueError('Atlas already painted')
    raw = new.ravel()
    packed = (raw[::2] | (raw[1::2] << 4)).astype(np.uint8).tobytes()
    patched = bytearray(data)
    patched[tim['offset']:tim['offset'] + len(packed)] = packed
    patched = bytes(patched)
    # The plain encoder, not surgical_patch: the game's decoder read the surgical stream differently from ours
    # (gradient junk appeared in the zeroed cells), so the stream must come from the page-aware encoder.
    try:
        result, _ = compress(patched, encoded)
        method = 'encoder'
    except ValueError:
        result, _ = compress(patched, encoded, allow_previous_page=True)
        method = 'encoder (previous page)'
    if len(result) > len(encoded):
        raise ValueError('stream did not fit its slot')
    result = result + bytes(len(encoded) - len(result))
    if decode(result)[0] != patched:
        raise ValueError('stream did not round-trip')
    print('encoder:', method)
    return result, patched


def build(master, output, master_sha):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    stream, _ = patch(source)
    replacements = {TARGET: stream}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-training-hud.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed}
    (output / 'training-hud-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--master-sha')
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    if args.preview:
        _, patched = patch(Disc(args.master))
        for t in find_tims(patched):
            if t['at'] == TIM_AT:
                rgb_image(t).crop((0, 104, 200, 128)).resize((1200, 144), Image.NEAREST).save(args.preview)
    else:
        build(args.master, args.output, args.master_sha)
