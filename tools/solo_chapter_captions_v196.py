"""English story subtitles and location captions for the eight Solo Play chapter cards (DAT2/TITLE.BIN).

Each of the eight nested TIMs (256 px wide, 4-bit, CLUT at VRAM 512,0) holds the chapter heading (already English since
v186, strip (0,0,120,40)), a large Japanese subtitle from y=45 and a small `於 <place>` caption from y=85 (a second
caption line at y~108 where the original wrapped). v196 clears everything below the heading strip to the black index
and sets English with the same palette ramp the heading builder uses. Runs on the exact v195b BIN.
"""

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
BLACK = 15
WIDTH = 256
TOP = 40
# (subtitle, location, caption lines allowed). Heights of the eight textures: 144 112 128 112 128 176 128 112.
CHAPTERS = (
    ('Holder of the Clue', 'At Taiyo Academy High School Rooftop', 2),
    ('Framed', 'At Gedo High, Rear Construction Site', 1),
    ('Blood Ties', 'At Taiyo Academy Middle School Grounds', 2),
    ('Severed Friendship', 'At Taiyo Academy High, Classroom', 1),
    ('No Answer Returns', 'At Pacific High School, Rear Gate', 2),
    ('Justice Academy', 'At Justice Academy Front Gate', 2),
    ('Friendship and Blood', 'At Justice Academy Library', 2),
    ('Brother or Demon?', 'At the Phantom Space', 1),
)
SUBTITLE_Y, SUBTITLE_H = 45, 34
CAPTION_Y, CAPTION_H, CAPTION_GAP = 85, 18, 5


def fit(text, font_path, size, limit, minimum):
    while True:
        font = ImageFont.truetype(str(font_path), size)
        if font.getlength(text) <= limit or size <= minimum:
            return font
        size -= 1


def line_image(text, font, height):
    left, top, right, bottom = font.getbbox(text)
    ink = Image.new('L', (right - left, bottom - top))
    ImageDraw.Draw(ink).text((-left, -top), text, fill=255, font=font)
    return ink


def wrap(text, font, limit):
    words, lines, current = text.split(), [], ''
    for word in words:
        trial = f'{current} {word}'.strip()
        if font.getlength(trial) <= limit or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def render(texture, subtitle, caption, caption_lines, font_path):
    height = texture['height']
    mask = Image.new('L', (WIDTH, height))
    margin = 6
    limit = WIDTH - 2 * margin
    big = fit(subtitle, font_path, 34, limit, 22)
    ink = line_image(subtitle, big, SUBTITLE_H)
    if ink.height > SUBTITLE_H:
        raise ValueError(f'Subtitle too tall: {subtitle}')
    mask.paste(ink, (margin, SUBTITLE_Y + (SUBTITLE_H - ink.height) // 2))
    small = fit(caption, font_path, 17, limit, 13)
    lines = wrap(caption, small, limit)
    if len(lines) > caption_lines:
        raise ValueError(f'Caption needs {len(lines)} lines: {caption}')
    for index, line in enumerate(lines):
        ink = line_image(line, small, CAPTION_H)
        y = CAPTION_Y + index * (CAPTION_H + CAPTION_GAP) + (CAPTION_H - ink.height) // 2
        if y + ink.height > height:
            raise ValueError(f'Caption runs off the texture: {caption}')
        mask.paste(ink, (margin + 2, y))
    shades = rgb_palette(texture)[1:BLACK + 1].mean(axis=1)
    distance = np.abs(np.asarray(mask)[:, :, None] - shades)
    return distance.argmin(axis=2).astype(np.uint8) + 1


def patch_archive(archive, font_path):
    rebuilt = bytearray(archive)
    reports = []
    for chapter, (subtitle, caption, lines) in enumerate(CHAPTERS):
        start, size = struct.unpack_from('<II', archive, chapter * 8)
        encoded = archive[start:start + size]
        original, profile = decode(encoded)
        texture = tim(original, 0)
        if (texture['width'], texture['mode'], texture['x'], texture['y'], len(texture['palette'])) != (256, 0, 512, 0, 16):
            raise ValueError(f'Unexpected title texture {chapter}')
        pixels = texture['pixels'].copy()
        area = (0, TOP, WIDTH, texture['height'] - TOP)
        rendered = render(texture, subtitle, caption, lines, font_path)
        pixels[TOP:, :] = rendered[TOP:, :]
        updated = bytearray(original)
        replace_pixels(updated, texture, pixels, [area])
        compressed, info = compress(bytes(updated), encoded)
        if len(compressed) != size:
            raise ValueError(f'Compressed extent changed for chapter {chapter + 1}: {len(compressed)} vs slot {size}')
        rebuilt[start:start + size] = compressed
        reports.append({'chapter': chapter + 1, 'subtitle': subtitle, 'caption': caption, 'extent': start})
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
    target = output / 'justice-gakuen2-chapter-captions.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    report = {'master_sha256': master_sha, 'output_sha256': file_sha(target), 'chapters': chapters,
              'changed_sectors': changed}
    (output / 'chapter-captions-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{len(chapters)} chapters, {len(changed)} sectors, SHA-256 {report["output_sha256"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--master-sha', required=True)
    parser.add_argument('--font', type=Path, default=Path('C:/Windows/Fonts/times.ttf'))
    args = parser.parse_args()
    build(args.master, args.output, args.master_sha, args.font)
