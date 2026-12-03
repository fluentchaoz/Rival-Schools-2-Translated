"""Build an English Records heading on the exact v162 BIN."""

import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from build_practice_v30 import replace_pixels, tim
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha, regenerate, sha
from surgical_lz_v143 import surgical_patch


MASTER = '1e279219075599e7c7b45d069929a54fe733bb0a929331cf2f27b75eaa0a2546'
DISC_SIZE = 663_216_960
ATLASES = ('DAT2/MENU.BIZ', 'DAT2/MOJI2.TIZ')
# Glyphs 0x368 and 0x36a are 40x40 title sprites drawn side by side.
TITLE_BOX = (928, 120, 80, 40)
LETTERS = {
    'R': ('11110', '11011', '11011', '11110', '11100', '11010', '11011'),
    'E': ('11111', '11000', '11000', '11110', '11000', '11000', '11111'),
    'C': ('01111', '11000', '11000', '11000', '11000', '11000', '01111'),
    'O': ('01110', '11011', '11011', '11011', '11011', '11011', '01110'),
    'D': ('11110', '11011', '11011', '11011', '11011', '11011', '11110'),
    'S': ('01111', '11000', '11000', '01110', '00011', '00011', '11110'),
}
# Keep RECO in the left sprite and RDS in the right. DuckStation shows a
# thin seam when a stroke crosses the boundary at column 40.
LETTER_PLACEMENTS = (
    ('R', 2, (2, 1, 2, 1, 2)),
    ('E', 11, (2, 1, 2, 1, 2)),
    ('C', 20, (2, 1, 2, 1, 2)),
    ('O', 30, (2, 1, 3, 1, 2)),
    ('R', 41, (2, 2, 3, 2, 2)),
    ('D', 54, (2, 2, 2, 2, 2)),
    ('S', 66, (2, 2, 2, 2, 2)),
)


def title_pixels():
    """Draw new English lettering with the existing title palette."""
    _, _, width, height = TITLE_BOX
    pixels = np.zeros((height, width), dtype=np.uint8)
    for letter, x, column_widths in LETTER_PLACEMENTS:
        rows = [[255 if bit == '1' else 0 for bit in row] for row in LETTERS[letter]]
        glyph = np.array(rows, dtype=np.uint8)
        glyph = glyph.repeat(4, axis=0).repeat(column_widths, axis=1)
        pixels[5:33, x:x + glyph.shape[1]] = glyph
    ink = pixels != 0
    seam = width // 2
    if ink[:, seam - 1:seam + 1].any():
        raise ValueError('Records heading ink crosses the title tile boundary')
    return shade_title(pixels)


def shade_title(pixels):
    ink = pixels != 0
    edge = np.array(Image.fromarray(pixels).filter(ImageFilter.MaxFilter(3))) != 0
    tile = np.zeros_like(pixels)
    tile[1:, 1:] = np.where(edge[:-1, :-1], 13, 0)
    tile[edge] = 1
    shade = np.broadcast_to(np.repeat([10, 9, 8], [14, 12, 14])[:, None], ink.shape)
    tile[ink] = shade[ink]
    return tile


def patch_atlas(name, stored, title, accelerator):
    decoded, source_profile = decode(stored)
    atlas = tim(decoded, 0)
    x, y, width, height = TITLE_BOX
    pixels = atlas['pixels'].copy()
    pixels[y:y + height, x:x + width] = title
    changed = bytearray(decoded)
    replace_pixels(changed, atlas, pixels, [TITLE_BOX])
    return encode_atlas(stored, bytes(changed), source_profile, accelerator,
                        preserve_stream_length=name == 'DAT2/MOJI2.TIZ')


def encode_atlas(stored, changed, source_profile, accelerator, *, preserve_stream_length=False):
    if preserve_stream_length:
        # MOJI2 uses the original stream schedule with page-crossing blocks.
        stream, compression = surgical_patch(stored, changed, equalize_size=True)
        if len(stream) != source_profile['stream_bytes']:
            raise ValueError('MOJI2 compressed stream length changed')
        encoded = stream + stored[len(stream):]
    else:
        encoded, compression = compress(changed, stored, accelerator)
    if len(encoded) != len(stored) or encoded[:4] != stored[:4]:
        raise ValueError('Atlas stream extent or signature changed')
    round_trip, profile = decode(encoded)
    if round_trip != changed:
        raise ValueError('Atlas compression readback failed')
    for key in ('max_match', 'max_block', 'max_page', 'crossing_blocks'):
        if profile[key] > source_profile[key]:
            raise ValueError(f'Atlas decoder profile exceeded {key}')
    return encoded, compression


def install_records(source, target, replacements):
    changed_sectors = {}
    shutil.copyfile(source.path, target)
    with target.open('r+b') as output:
        for record, new_data in replacements.items():
            start, size = source.records[record]
            if len(new_data) != size:
                raise ValueError(f'ISO extent changed for {record}')
            for offset in range(0, size, 2048):
                lba = start + offset // 2048
                output.seek(lba * 2352)
                old_sector = output.read(2352)
                new_sector = bytearray(old_sector)
                payload = new_data[offset:offset + 2048]
                new_sector[24:24 + len(payload)] = payload
                if new_sector == old_sector:
                    continue
                if regenerate(old_sector) != old_sector:
                    raise ValueError(f'Invalid master sector checksum at {lba}')
                output.seek(lba * 2352)
                output.write(regenerate(new_sector))
                changed_sectors[lba] = record
    return changed_sectors


def verify_disc(source, target, replacements, changed_sectors):
    actual_sectors = set()
    with source.path.open('rb') as before, target.open('rb') as after:
        lba = 0
        while old_chunk := before.read(2352 * 1024):
            new_chunk = after.read(len(old_chunk))
            if len(old_chunk) != len(new_chunk):
                raise ValueError('Disc size changed')
            if old_chunk != new_chunk:
                for offset in range(0, len(old_chunk), 2352):
                    old_sector = old_chunk[offset:offset + 2352]
                    new_sector = new_chunk[offset:offset + 2352]
                    if old_sector == new_sector:
                        continue
                    changed_lba = lba + offset // 2352
                    if changed_lba not in changed_sectors or regenerate(new_sector) != new_sector:
                        raise ValueError(f'Unexpected or invalid sector {changed_lba}')
                    actual_sectors.add(changed_lba)
            lba += len(old_chunk) // 2352
        if after.read(1) or actual_sectors != set(changed_sectors):
            raise ValueError('Disc extent or sector accounting mismatch')
    candidate = Disc(target)
    if candidate.records != source.records:
        raise ValueError('Disc directory changed')
    for name, data in replacements.items():
        if candidate.record(name) != data:
            raise ValueError(f'Disc readback failed for {name}')
    return require_catalog(candidate)


def build(master, output, accelerator):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v162 BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    require_catalog(source)
    title = title_pixels()
    replacements = {}
    reports = []
    for name in ATLASES:
        stored = source.record(name)
        encoded, compression = patch_atlas(name, stored, title, accelerator)
        replacements[name] = encoded
        reports.append({'path': name, 'rectangle': TITLE_BOX, 'compression': compression,
                        'input_sha256': sha(stored), 'output_sha256': sha(encoded)})
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-v163.bin'
    changed_sectors = install_records(source, target, replacements)
    catalog = verify_disc(source, target, replacements, changed_sectors)
    if file_sha(master) != MASTER:
        raise ValueError('Master BIN changed during the build')
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii')
    )
    report = {'master_sha256': MASTER, 'output_sha256': file_sha(target), 'records': reports,
              'catalog_entries': catalog['bound_entries'], 'changed_sectors': changed_sectors,
              'native_gameplay': 'pending'}
    (output / 'records-v163-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'v163 {report["output_sha256"]}, {len(changed_sectors)} changed sectors')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path, required=True)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator)
