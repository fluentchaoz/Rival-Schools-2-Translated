"""Inventory or replace the shared loading caption on eight loading cards."""

import argparse
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from build_practice_v30 import fitted, replace_pixels, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from compress_tail_v36 import compress_tail
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha, sha


ARCHIVE = 'DAT2/ALOAD32.BIZ'
MEMBERS = 50
CAPTION_TIM = 0x3C800
CAPTION_DATA = CAPTION_TIM + 224
CAPTION_HASH = '25dec242d383362212ac9b93d7fb3e947008ceb67a292b49c30af93b7eb71170'
JAPANESE_MEMBERS = (2, 6, 12, 16, 25, 35, 42, 45)
CAPTION_BOX = (3, 4, 232, 27)
FILL = 8
OUTLINE = 12


def read_member(archive, member):
    start, size = struct.unpack_from('<II', archive, member * 8)
    if start < 0x800 or start % 0x800 or not size or start + size > len(archive):
        raise ValueError(f'Invalid extent for loading card {member}')
    stored = archive[start:start + size]
    raw, _ = decode(stored)
    return start, stored, raw


def caption_texture(raw):
    # The header declares a full VRAM page, but the stream only stores its top rows.
    if len(raw) not in (0x3E000, 0x3E800):
        raise ValueError('Unexpected decoded loading-card length')
    texture = tim(raw.ljust(CAPTION_DATA + 32768, b'\0'), CAPTION_TIM)
    geometry = (texture['mode'], texture['width'], texture['height'],
                len(texture['palette']), texture['offset'])
    if geometry != (0, 256, 256, 96, CAPTION_DATA):
        raise ValueError('Unexpected loading-caption TIM geometry')
    return texture


def inventory(archive):
    variants = {}
    for member in range(MEMBERS):
        _, _, raw = read_member(archive, member)
        caption_texture(raw)
        digest = sha(raw[CAPTION_TIM:])
        variants.setdefault(digest, []).append(member)
    return {
        'archive': ARCHIVE,
        'member_count': MEMBERS,
        'caption_tim_offset': hex(CAPTION_TIM),
        'japanese_caption_members': variants.get(CAPTION_HASH, []),
        'japanese_caption_box': dict(zip(('x', 'y', 'width', 'height'), CAPTION_BOX, strict=True)),
        'variants': variants,
    }


def replace_caption(raw, mask):
    x, y, width, height = CAPTION_BOX
    if mask.shape != (height, width):
        raise ValueError(f'Expected a {width}x{height} mask')
    if sha(raw[CAPTION_TIM:]) != CAPTION_HASH:
        raise ValueError('This loading card does not use the mapped Japanese caption')
    texture = caption_texture(raw)
    pixels = texture['pixels'].copy()
    outline = np.asarray(Image.fromarray(mask).filter(ImageFilter.MaxFilter(3)))
    pixels[y:y + height, x:x + width] = np.where(mask, FILL, np.where(outline, OUTLINE, 0))
    result = bytearray(raw.ljust(CAPTION_DATA + 32768, b'\0'))
    replace_pixels(result, texture, pixels, [CAPTION_BOX])
    return bytes(result[:len(raw)])


def read_mask(path):
    with Image.open(path) as image:
        gray = np.asarray(image.convert('L'))
    if not np.all((gray == 0) | (gray == 255)) or not np.any(gray == 255):
        raise ValueError('Use a black-and-white mask with white letters on black')
    return gray == 255


def label_mask(text, font_path):
    if not text.strip() or any(c in text for c in '\r\n'):
        raise ValueError('Supply one nonempty line of text')
    _, _, width, height = CAPTION_BOX
    image = Image.new('L', (width, height))
    draw = ImageDraw.Draw(image)
    draw.fontmode = '1'
    font, (left, top, right, bottom) = fitted(draw, text, width, height, font_path, maxsize=26)
    x = (width - (right - left)) // 2 - left
    y = (height - (bottom - top)) // 2 - top
    draw.text((x, y), text, font=font, fill=255)
    return np.asarray(image) != 0


def prepare_caption(source, mask, accelerator):
    archive = source.record(ARCHIVE)
    if inventory(archive)['japanese_caption_members'] != list(JAPANESE_MEMBERS):
        raise ValueError('Unexpected membership for the Japanese caption')
    updated = bytearray(archive)
    for member in JAPANESE_MEMBERS:
        start, stored, raw = read_member(archive, member)
        try:
            replacement, _ = compress_tail(replace_caption(raw, mask), stored, accelerator)
        except ValueError as error:
            raise ValueError(f'Loading card {member}: {error}') from error
        updated[start:start + len(stored)] = replacement
    replacements = {ARCHIVE: bytes(updated)}
    require_catalog(source, replacements)
    return replacements


def write_build(source, output, replacements, *, members=JAPANESE_MEMBERS, part='captions'):
    if source.path.stat().st_size != DISC_SIZE:
        raise ValueError('Expected a 2352-byte-sector game image')
    output.mkdir(parents=True)
    target = output / f'justice-gakuen2-loading-{part}.bin'
    changed = install_records(source, target, replacements)
    verify_disc(source, target, replacements, changed)
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n'
        '    INDEX 01 00:00:00\r\n'.encode('ascii')
    )
    report_name = 'loading-caption-report.json' if part == 'captions' else 'loading-credit-report.json'
    (output / report_name).write_text(json.dumps({
        'master_sha256': file_sha(source.path),
        'output_sha256': file_sha(target),
        'members': members,
        'changed_sectors': changed,
    }, indent=2) + '\n', encoding='utf-8')
    print(f'{target.name}, {len(changed)} changed sectors')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('disc', type=Path)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument('--mask', '--check-mask', type=Path, help='232x27 black-and-white PNG')
    inputs.add_argument('--label', help='one line of caption text')
    parser.add_argument('--font', type=Path, default=Path('C:/Windows/Fonts/calibrib.ttf'))
    parser.add_argument('--accelerator', type=Path, help='practice_lz_v36.dll')
    parser.add_argument('--output', type=Path, help='write a verified build in a new folder')
    args = parser.parse_args()
    source = Disc(args.disc)
    if args.mask is not None or args.label is not None:
        if args.accelerator is None:
            parser.error('--mask and --label require --accelerator')
        if args.output is not None and args.output.exists():
            parser.error('--output requires a new folder')
        mask = read_mask(args.mask) if args.mask else label_mask(args.label, args.font)
        replacements = prepare_caption(source, mask, args.accelerator)
        if args.output is not None:
            write_build(source, args.output, replacements)
        else:
            print(f'{len(JAPANESE_MEMBERS)} loading cards passed compressed readback and catalog checks')
    else:
        if args.output is not None:
            parser.error('--output requires --mask or --label')
        print(json.dumps(inventory(source.record(ARCHIVE)), indent=2))
