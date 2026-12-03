"""Replace the baked-in Junji Ohno credits on three loading-card illustrations."""

import argparse
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation
from scipy.spatial import cKDTree

from build_bonus_card_credits_v173 import restore_ink_background
from build_bonus_text_v169 import encoded_art
from build_practice_v30 import fitted, replace_pixels, rgb_palette, tim
from build_records_v163 import DISC_SIZE
from loading_card_captions import ARCHIVE, CAPTION_TIM, read_member, write_build
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, file_sha, sha


MASTER = '5c995021bcd20f4508f2124e620637d13f3fd19a3a08c138b3510e0b23719494'
ART_HASHES = {
    35: '3a62cea28ea29e013e549790057b8dadf1b833b139ad5e8a48043471038e8331',
    36: '212ca3d78d637106c550817fe21808c5489321a635230bd7522f62a473807221',
    37: '33e534d8dd5fb77a7855d8909c4b05c5c202da634db8abbf052c823385cffe3d',
}
NAME = 'Junji Ohno'
JOBS = {
    35: [((344, 52, 440, 78), NAME)],
    36: [((398, 24, 488, 49), 'Illustration'), ((398, 62, 495, 87), NAME)],
    37: [((20, 54, 103, 80), NAME)],
}
INK = {35: 165, 36: 90, 37: 37}


def credit_mask(text, width, height, font_path):
    image = Image.new('L', (width, height))
    draw = ImageDraw.Draw(image)
    font, (left, top, _, bottom) = fitted(draw, text, width, height, font_path, maxsize=20)
    draw.text((1 - left, (height - (bottom - top)) // 2 - top), text, fill=255, font=font)
    return np.asarray(image) >= 128


def paint_credit(raw, member, font_path):
    if sha(raw[:CAPTION_TIM]) != ART_HASHES[member]:
        raise ValueError(f'Unexpected illustration for member {member}')
    illustration = tim(raw, 0)
    if (illustration['width'], illustration['height'], illustration['mode']) != (512, 480, 1):
        raise ValueError(f'Unexpected illustration size for member {member}')
    pixels = illustration['pixels'].copy()
    palette = rgb_palette(illustration)
    rgb = palette[pixels]
    indices = np.arange(len(palette))
    lookup = cKDTree(palette)
    claims = []
    for (left, top, right, bottom), text in JOBS[member]:
        region = np.s_[top:bottom, left:right]
        red, green, blue = rgb[region].astype(np.int16).transpose(2, 0, 1)
        if member == 35:
            # These yellow indices are distinct from the surrounding painting.
            old_ink = np.isin(pixels[region], (165, 166, 169))
        else:
            old_ink = (red >= 82) & (red - green >= 24) & (red - blue >= 24)
        if np.count_nonzero(old_ink) < 200:
            raise ValueError(f'Expected old lettering for member {member}')
        dirty = np.zeros(pixels.shape, dtype=bool)
        dirty[region] = binary_dilation(old_ink)
        # Member 36's lettering crosses a hard color boundary. Sample each side
        # separately so restored pixels on the edge retain the intended color.
        regions = (np.s_[:, :455], np.s_[:, 455:]) if member == 36 else (np.s_[:, :],)
        for area in regions:
            restore_ink_background(rgb[area], dirty[area], lookup, indices, pixels[area])
        width, height = right - left, bottom - top
        pixels[region][credit_mask(text, width, height, font_path)] = INK[member]
        claims.append((left, top, width, height))
    edited = bytearray(raw)
    replace_pixels(edited, illustration, pixels, claims)
    if edited[CAPTION_TIM:] != raw[CAPTION_TIM:]:
        raise ValueError(f'Credit edit changed the separate caption for member {member}')
    return bytes(edited)


def prepare_credits(source, font_path, accelerator):
    archive = source.record(ARCHIVE)
    updated = bytearray(archive)
    for member in JOBS:
        start, stored, raw = read_member(archive, member)
        try:
            replacement, _ = encoded_art(stored, paint_credit(raw, member, font_path),
                                         accelerator, fit_tail=True)
        except ValueError as error:
            raise ValueError(f'Loading card {member}: {error}') from error
        updated[start:start + len(stored)] = replacement
    replacements = {ARCHIVE: bytes(updated)}
    require_catalog(source, replacements)
    return replacements


def verify_master(path):
    if os.environ.get('JG2_MASTER', MASTER).lower() != MASTER:
        raise ValueError('JG2_MASTER must identify the verified v186 loading-caption build')
    if path.stat().st_size != DISC_SIZE or file_sha(path) != MASTER:
        raise ValueError('Expected the verified v186 loading-caption BIN')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('disc', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--font', type=Path, default=Path('C:/Windows/Fonts/calibrib.ttf'))
    parser.add_argument('--accelerator', type=Path, required=True, help='practice_lz.dll')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output requires a new folder')
    verify_master(args.disc)
    source = Disc(args.disc)
    replacements = prepare_credits(source, args.font, args.accelerator)
    write_build(source, args.output, replacements, members=tuple(JOBS), part='credits')
