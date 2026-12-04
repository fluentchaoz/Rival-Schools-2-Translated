"""Install English for the remaining character-select prompts (ready, controller, confirm, play again, shuffle, yes/no)."""

import argparse
import json
from pathlib import Path

from build_practice_v30 import replace_pixels, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from charselect_v145 import BOLD, paint, place, render_mask
from img_label import learn_style
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha, sha

TIM_OFFSET = 0x17800
RECORDS = tuple(f'DAT2/SELP{index}.BIZ' for index in range(1, 6))
CAPTIONS = (
    ('Ready', (608, 148, 42, 20), '903a70a619865ec9c73257e3e76b7ab0bd4c666829cbe0822319ba2960d8143d', 13, 0),
    ('?', (651, 148, 16, 20), 'e406bcaffa965c122ba2abeecd8ade8c97e2d2a3466199b6461cdc3842b680d0', 13, 0),
    ('Controller to use:', (512, 177, 200, 19), 'dbffcb4073f8e6647f3e23c4a6486dd1904742ac0dc1a7f3ec6a2ef1963c49b2', 12, 0),
    ('Press START', (512, 197, 200, 20), '811f0cb82fc432db47e943d9401653b93ab91ed12aab501c9b27518142775c07', 12, 0),
    ('Is this lineup OK?', (514, 217, 198, 18), 'cb644964f92f2a01338ac10f7ef9e247fca6b82544b6e0a1b35f193bacecd8d7', 13, 0),
    ('Play again?', (514, 236, 161, 19), '961b4cbe34824841af60d7972d30fb1d1371bc416861f05e3272bfd9dffbd89a', 13, 0),
    ('Shuffle team order?', (768, 73, 199, 26), '0a08d40503d2dd2b5ace54e0d1ccc3e989dfcc31206e065337aac220bdbb9385', 14, 0),
    ('Yes', (807, 43, 36, 19), 'f590980b4143e8ff4e095784a4937700ba45477b43be953ac9ac0b472d26b0ad', 11, 6),
    ('No', (885, 43, 54, 19), 'ff461fa16e67ffa4358745aaba1fdccd622d619771272b33fc163c383a477b08', 11, 6),
)


def replace_captions(raw, font):
    texture = tim(raw, TIM_OFFSET)
    if (texture['mode'], texture['width'], texture['height']) != (0, 1024, 256):
        raise ValueError('Unexpected selection atlas')
    pixels = texture['pixels']
    for name, box, expected, cap, bg in CAPTIONS:
        x, y, width, height = box
        if sha(pixels[y:y + height, x:x + width].tobytes()) != expected:
            raise ValueError(f'Unexpected source caption for {name}')
        style = learn_style(pixels[y:y + height, x:x + width], bg)
        ink = place(render_mask(name, width - 2, cap, font=str(font)), width, height)
        pixels = paint(pixels, box, ink, 1, style, bg=bg)
    changed = bytearray(raw)
    replace_pixels(changed, texture, pixels, [item[1] for item in CAPTIONS])
    return bytes(changed)


def build(master, output, master_sha, font):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    replacements = {}
    profiles = {}
    for record in RECORDS:
        stored = source.record(record)
        raw, _ = decode(stored)
        encoded, compression = compress(replace_captions(raw, font), stored)
        if encoded[:4] != stored[:4]:
            raise ValueError(f'Loader signature changed for {record}')
        replacements[record] = encoded
        profiles[record] = compression
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-charselect-prompts.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    if file_sha(master) != master_sha:
        raise ValueError('Master BIN changed during the build')
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n'
        '    INDEX 01 00:00:00\r\n'.encode('ascii')
    )
    report = {
        'master_sha256': master_sha,
        'output_sha256': file_sha(target),
        'captions': {item[0]: item[1] for item in CAPTIONS},
        'compression': profiles,
        'changed_sectors': changed,
    }
    (output / 'charselect-prompts-report.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8'
    )
    print(f'{len(replacements)} atlases, {len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    parser.add_argument('--font', type=Path, default=Path(BOLD))
    args = parser.parse_args()
    build(args.master, args.output, args.master_sha, args.font)
