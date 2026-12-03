"""Build English Solo Play chapter headings from the existing title archive."""

import argparse
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from build_practice_v30 import replace_pixels, rgb_palette, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, compress, decode, file_sha, sha

ARCHIVE = 'DAT2/TITLE.BIN'
ARCHIVE_SHA = 'b39d2b4c36f6bfec7e2c5402677dadd219a1380aaf33cb5d4306e430bb16538e'
HEADINGS = tuple(f'Chapter {n}' for n in range(1, 8)) + ('Final Chapter',)
HEIGHTS = (144, 112, 128, 112, 128, 176, 128, 112)
STRIP = (0, 0, 120, 40)
BLACK = 15


def heading_pixels(label, font, texture):
    _, _, width, height = STRIP
    left, top, right, bottom = font.getbbox(label)
    ink = Image.new('L', (right - left, bottom - top))
    ImageDraw.Draw(ink).text((-left, -top), label, fill=255, font=font)
    if ink.width > width - 8:
        ink = ink.resize((width - 8, ink.height), Image.Resampling.LANCZOS)
    if ink.height > height - 8:
        raise ValueError(f'Chapter heading too tall: {label}')
    mask = Image.new('L', (width, height))
    mask.paste(ink, ((width - ink.width) // 2, (height - ink.height) // 2))
    shades = rgb_palette(texture)[1:BLACK + 1].mean(axis=1)
    # Match the game palette's brightness levels, reserving entry zero.
    distance = np.abs(np.asarray(mask)[:, :, None] - shades)
    return distance.argmin(axis=2).astype(np.uint8) + 1


def patch_archive(archive, font_path):
    if sha(archive) != ARCHIVE_SHA:
        raise ValueError('Unexpected Solo Play title archive')
    font = ImageFont.truetype(str(font_path), 27)
    rebuilt = bytearray(archive)
    reports = []
    for chapter, (label, height) in enumerate(zip(HEADINGS, HEIGHTS, strict=True)):
        start, size = struct.unpack_from('<II', archive, chapter * 8)
        encoded = archive[start:start + size]
        original, profile = decode(encoded)
        texture = tim(original, 0)
        if (texture['width'], texture['height'], texture['mode'], texture['x'], texture['y'],
                len(texture['palette'])) != (256, height, 0, 512, 0, 16):
            raise ValueError(f'Unexpected title texture for {label}')
        x, y, width, rows = STRIP
        pixels = texture['pixels'].copy()
        if np.any(pixels[y:y + rows, x + width:] != BLACK):
            raise ValueError(f'Source lettering crosses the draw strip for {label}')
        pixels[y:y + rows, x:x + width] = heading_pixels(label, font, texture)
        updated = bytearray(original)
        replace_pixels(updated, texture, pixels, [STRIP])
        compressed, info = compress(bytes(updated), encoded)
        if len(compressed) != size or profile['stream_bytes'] != size:
            raise ValueError(f'Unexpected compressed extent for {label}')
        rebuilt[start:start + size] = compressed
        reports.append({'heading': label, 'extent': start, 'slot_bytes': size,
                        'stream_bytes': info['rebuilt']['stream_bytes']})
    return bytes(rebuilt), reports


def build(master, output, master_sha, font):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError('Expected the exact master BIN and SHA-256')
    if output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    archive, chapters = patch_archive(source.record(ARCHIVE), font)
    replacements = {ARCHIVE: archive}
    require_catalog(source, replacements)
    output.mkdir(parents=True)
    target = output / 'justice-gakuen2-solo-chapters.bin'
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
        'record': ARCHIVE,
        'chapters': chapters,
        'changed_sectors': changed,
    }
    (output / 'solo-chapters-report.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8'
    )
    print(f'{len(chapters)} headings, {len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    parser.add_argument('--font', type=Path, default=Path('C:/Windows/Fonts/times.ttf'))
    args = parser.parse_args()
    build(args.master, args.output, args.master_sha, args.font)
