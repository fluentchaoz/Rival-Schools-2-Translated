"""Import repainted loading-card illustrations (DAT2/ALOAD32.BIZ, 512x480 8-bit TIM at 0x0).

Each job is MEMBER=PNG, a 512x480 picture that equals the exported original except where it was repainted. Only the
differing pixels change; they are matched to the card's own palette. The separate caption TIM is left alone.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from build_bonus_text_v169 import encoded_art
from build_practice_v30 import replace_pixels, rgb_palette, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from check_lz_v205 import zero_fills
from loading_card_captions import ARCHIVE, CAPTION_TIM, read_member
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha
from surgical_lz_v143 import surgical_patch


def paint(raw, png):
    art = tim(raw, 0)
    if (art['width'], art['height'], art['mode']) != (512, 480, 1):
        raise ValueError('Unexpected illustration geometry')
    with Image.open(png) as image:
        if image.size != (512, 480):
            raise ValueError(f'{png}: expected 512x480, got {image.size}')
        wanted = np.asarray(image.convert('RGB'), np.int32)
    palette = rgb_palette(art).astype(np.int32)
    pixels = art['pixels'].copy()
    changed = np.any(wanted != palette[pixels], axis=2)
    if not changed.any():
        raise ValueError(f'{png}: nothing was repainted')
    # Palette value 0 is transparent on the console, so never pick it.
    usable = np.flatnonzero(art['palette'][:256] != 0)
    ys, xs = np.nonzero(changed)
    for y, x in zip(ys, xs):
        pixels[y, x] = usable[((palette[usable] - wanted[y, x]) ** 2).sum(1).argmin()]
    result = bytearray(raw)
    box = (int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1))
    replace_pixels(result, art, pixels, [box])
    if result[CAPTION_TIM:] != raw[CAPTION_TIM:]:
        raise ValueError('The caption TIM changed')
    return bytes(result), len(ys), box


def encode(stored, raw, accelerator):
    errors = []
    for method in ('accelerated', 'accelerated-tail', 'encoder', 'encoder-previous-page', 'surgical'):
        try:
            if method.startswith('accelerated'):
                stream, _ = encoded_art(stored, raw, accelerator, fit_tail=method.endswith('tail'))
            elif method == 'surgical':
                stream, _ = surgical_patch(stored, raw, equalize_size=True)
            else:
                stream, _ = compress(raw, stored, allow_previous_page=method != 'encoder')
                stream = stream.rstrip(b'\0') + bytes(8)
            stream += bytes(max(0, len(stored) - len(stream)))
            while len(stream) > len(stored) and stream[-1] == 0:
                stream = stream[:-1]
            if len(stream) != len(stored) or decode(stream)[0] != raw or zero_fills(stream) != 0:
                raise ValueError('does not fit its slot cleanly')
            return stream, method
        except (ValueError, IndexError) as error:
            errors.append(f'{method}: {error}')
    raise ValueError('; '.join(errors))


def build(master, output, master_sha, jobs, accelerator):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    archive = bytearray(source.record(ARCHIVE))
    cards = {}
    for member, png in jobs.items():
        start, stored, raw = read_member(source.record(ARCHIVE), member)
        painted, count, box = paint(raw, png)
        stream, method = encode(stored, painted, accelerator)
        archive[start:start + len(stored)] = stream
        cards[member] = {'picture_sha256': file_sha(png), 'pixels': count, 'box': box, 'method': method}
        print(f'card {member}: {count} pixels in {box}, {method}')
    replacements = {ARCHIVE: bytes(archive)}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-loading-art.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'changed_sectors': changed,
              'cards': cards}
    (output / 'loading-art-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('cards', nargs='+', help='MEMBER=picture.png')
    parser.add_argument('--master-sha', required=True)
    parser.add_argument('--accelerator', type=Path, required=True, help='practice_lz.dll')
    args = parser.parse_args()
    jobs = {int(k): Path(v) for k, v in (item.split('=', 1) for item in args.cards)}
    build(args.master, args.output, args.master_sha, jobs, args.accelerator)
