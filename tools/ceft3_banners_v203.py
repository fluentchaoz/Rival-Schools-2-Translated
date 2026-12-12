"""English round announcer banners for the CEFT3 effects archive (DAT2/CEFT3.BIZ TIM 0x19000).

The original CEFT3 banner sheet (256x256, 4-bit, VRAM x 832) is pixel-identical to columns 256-511 of the CEFT1 sheet
(TIM 0x10800), which v157 already repainted (FINAL / ROUND / FIGHT! / FINISH and the numerals 1-5 in place of
最終, 第 戦, 開始!, 決着 and 一二三四五). This build copies that region into the CEFT3 sheet and keeps CEFT3's own palette
(it differs from CEFT1's in only three CLUT rows). The stream keeps its slot size. Runs on the exact v202 BIN.
`--preview PNG` shows the result without writing a disc.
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
from surgical_lz_v143 import surgical_patch

TARGET, SOURCE = 'DAT2/CEFT3.BIZ', 'DAT2/CEFT1.BIZ'
TARGET_TIM, SOURCE_TIM = 0x19000, 0x10800


def sheet(record, offset):
    data = decode(record)[0]
    for t in find_tims(data):
        if t['at'] == offset:
            return data, t
    raise ValueError(f'TIM {offset:#x} not found')


def patch(source):
    _, src = sheet(source.record(SOURCE), SOURCE_TIM)
    encoded = source.record(TARGET)
    data, dst = sheet(encoded, TARGET_TIM)
    if (dst['width'], dst['height'], dst['mode'], dst['x']) != (256, 256, 0, 832) or src['width'] != 768:
        raise ValueError('Unexpected banner sheet geometry')
    region = src['pixels'][:, 256:512]
    if (region == dst['pixels']).all():
        raise ValueError('CEFT1 banners are still Japanese; nothing to copy')
    raw = region.ravel()
    packed = (raw[::2] | (raw[1::2] << 4)).astype(np.uint8).tobytes()
    patched = bytearray(data)
    patched[dst['offset']:dst['offset'] + len(packed)] = packed
    patched = bytes(patched)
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
    print('encoder:', method)
    return result, patched, dst, region


def build(master, output, master_sha):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    stream, _, _, _ = patch(source)
    replacements = {TARGET: stream}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-ceft3-banners.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed}
    (output / 'ceft3-banners-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--master-sha')
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    if args.preview:
        _, patched, _, _ = patch(Disc(args.master))
        for t in find_tims(patched):
            if t['at'] == TARGET_TIM:
                rgb_image(t).resize((512, 512), Image.NEAREST).save(args.preview)
    else:
        build(args.master, args.output, args.master_sha)
