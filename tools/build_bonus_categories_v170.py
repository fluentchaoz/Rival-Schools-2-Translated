"""Build the English Bonus hub, collection menus and PocketStation prompts."""

import argparse
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing, binary_dilation, binary_fill_holes
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.spatial import cKDTree

from build_bonus_text_v169 import BOLD, VIDEOS, VIDEOS_ART, encode, encoded_art, entries
from build_bonus_text_v169 import outlined_label, replace_instruction, string_at, write_strings
from build_practice_v30 import replace_pixels, rgb_palette, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from endings_v156 import gray_lut
from img_label import text_mask
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha


MASTER = '6ff482bec4efbc0f8030ff04967cf6cf5be6c3ec872cca6d84528e6e9dcfd827'
COPY = Path(__file__).resolve().parents[1] / 'translations' / 'bonus_categories_en.json'
HUB = 'DAT2/KOUBAI0.TIZ'
TITLE_RECT = (171, 54, 170, 76)
PAGE_RECT = (828, 20, 60, 20)
VIEW_HINT_RECT = (512, 217, 91, 14)
TEXT_ROOM = (0x15FE4, 0x171F0)
CATEGORY_LABELS = 0x1308


def patch_categories(overlay, copy):
    tracks, messages, posters = (copy[key] for key in ('tracks', 'messages', 'posters'))
    if (len(tracks), len(messages), len(posters)) != (13, 55, 4):
        raise ValueError('Bonus copy must match the native category tables')
    if messages[7] != 'YES  NO ' or len(messages[47]) > 8:
        raise ValueError('Bonus choices or card number spacing changed')
    changes = entries(0x11E4, [copy['soundtrack']], 0x11E0, 11, 1)
    changes.update(entries(0x12F8, posters, 0x11E0, 11, 1))
    changes.update(entries(CATEGORY_LABELS, tracks, 0x11E0, 11, 1))
    start = CATEGORY_LABELS + len(tracks) * 4
    for index, message in enumerate(messages):
        # The first four prompts also appear in the narrow category panel.
        width = 11 if index < 4 else 20
        changes.update(entries(start + index * 4, [message], 0x11E0, width, 3))
    # The GPU lists assign 13 sprite packets to each consecutive text slot.
    # Spaces advance the cursor without drawing. Preserve the native number
    # of occupied slots even when a caption uses more than one line.
    def sprites(value):
        return sum(len(row) // 3 - row.count(b'ccc') for row in value[:-1].split(b'\x80'))

    for pointer, (limit, value) in changes.items():
        _, original = string_at(overlay, pointer, limit)
        slots = (sprites(original) + 12) // 13
        if sprites(value) > slots * 13:
            raise ValueError(f'Bonus message at {pointer:#x} exceeds its sprite slots')
    patched, used = write_strings(overlay, changes, [TEXT_ROOM], padding=True)
    # Match the Videos row origin so the longest CD titles stay in the panel.
    for offset in (0x6E24, 0x7730):
        replace_instruction(patched, offset, 0x2416011A, 0x24160114)
    patch_card_grid(patched, copy['cards'])
    return patched, len(changes), used


def patch_card_grid(overlay, copy):
    old_page = bytes.fromhex('03 09 0a 07 04 08 04 06 05 09 05 06')
    if overlay[0x1670:0x167C] != old_page:
        raise ValueError('Unexpected card page sprites')
    # The previous two sprites draw the page number and slash at runtime.
    overlay[0x1670:0x167C] = bytes((3, 11, 3, 1, 4, 11, 4, 1, 5, 11, 5, 1))

    captions = (
        (0x167C, '07 02 0a 0b 02 0b 0b 00 03 08 00 0a 09 00 04 08 00 09 07 00 05 05', 'exit'),
        (0x1694, '0e 00 01 08 00 04 09 01 05 02 00 04 06 01 01 07 01 03 00 '
         '00 05 0a 00 0a 0a 00 03 08 00 05 07 01 03 00 00 04 08 00 09 07 00 05 05', 'give'),
        (0x16C0, '00 05 09 00 05 07 00 05 07 00 05 07 00 07 07', 'choices'),
    )
    for offset, encoded, label in captions:
        original = bytes.fromhex(encoded)
        end = offset + len(original)
        if overlay[offset:end] != original:
            raise ValueError(f'Unexpected card prompt at {offset:#x}')
        if label == 'choices':
            value = encode('YESNO', 5)[:-1]
        else:
            caption = copy[label]
            value = bytes([len(caption)]) + encode(caption, original[0])[:-1]
        overlay[offset:end] = value.ljust(len(original), b'\0')

    # Keep the original button origins after changing from 2/3 to 3/2 letters.
    replace_instruction(overlay, 0x8ED4, 0x24020001, 0x24020002)
    replace_instruction(overlay, 0x8EE0, 0x26730028, 0x26730014)
    # The old width was 44+20*choice. XOR with 63 gives 63 for Yes and 43 for No.
    replace_instruction(overlay, 0x8FBC, 0x2442002C, 0x3842003F)


def paint_card_grid(decoded, copy):
    result = bytearray(decoded)
    ui = tim(decoded, 0)
    pixels = ui['pixels'].copy()
    outlined_label(pixels, VIEW_HINT_RECT, copy['view_hint'], 15, 4, 13)
    replace_pixels(result, ui, pixels, [VIEW_HINT_RECT])

    atlas = tim(decoded, 0x21000)
    pixels = atlas['pixels'].copy()
    x, y, width, height = PAGE_RECT
    if pixels[y:y + height, x:x + width].any():
        raise ValueError('Card page glyph cells are already in use')
    letters = text_mask(copy['page'], width, height, BOLD, pad=2, align='left', max_size=19)
    pixels[y:y + height, x:x + width] = gray_lut(atlas, 0)[letters.astype(np.uint8) * 255]
    replace_pixels(result, atlas, pixels, [PAGE_RECT])
    return bytes(result)


def paint_title(decoded, title):
    atlas = tim(decoded, 0)
    if (atlas['mode'], atlas['width'], atlas['height']) != (1, 512, 480):
        raise ValueError('Unexpected Bonus background geometry')
    x, y, width, height = TITLE_RECT
    pixels = atlas['pixels'].copy()
    section = pixels[y:y + height, x:x + width]
    palette = rgb_palette(atlas)
    colors = palette[section].astype(float)

    # The old logo owns the saturated rainbow colors and its dark shadow.
    # Fill its enclosed white letters, then reconstruct the sky underneath.
    old_paint = (colors.max(axis=2) - colors.min(axis=2) > 125) | (colors.max(axis=2) < 105)
    mask = binary_dilation(binary_fill_holes(binary_closing(old_paint)))
    if not 8000 <= mask.sum() <= 8500 or mask[[0, -1]].any() or mask[:, [0, -1]].any():
        raise ValueError('Unexpected Bonus title mask')
    nearest = distance_transform_edt(mask, return_distances=False, return_indices=True)
    background = colors[tuple(nearest)]
    for _ in range(100):
        softened = gaussian_filter(background, (1.25, 1.25, 0))
        background[mask] = softened[mask]
    background_palette = np.unique(section[~mask])
    section[mask] = background_palette[cKDTree(palette[background_palette]).query(background[mask])[1]]

    letters = text_mask(title, width, height - 6, BOLD, pad=7, align='center', max_size=48)
    letters = np.pad(letters, ((0, 6), (0, 0)))
    outline = binary_dilation(letters, iterations=4)
    shadow = np.zeros_like(outline)
    shadow[4:, 2:] = outline[:-4, :-2]
    section[shadow] = 0
    rainbow = np.array([[142, 0, 255], [0, 148, 255], [0, 255, 143],
                        [128, 255, 0], [255, 220, 0], [255, 71, 0]])
    gradient = np.column_stack([
        np.interp(np.arange(width), np.linspace(7, width - 7, len(rainbow)), channel)
        for channel in rainbow.T
    ])
    palette_columns = cKDTree(palette).query(gradient)[1]
    section[outline] = np.broadcast_to(palette_columns, section.shape)[outline]
    section[letters] = 255

    result = bytearray(decoded)
    replace_pixels(result, atlas, pixels, [TITLE_RECT])
    return bytes(result), Image.fromarray(palette[pixels])


def build(master, output, accelerator):
    if os.environ.get('JG2_MASTER', MASTER).lower() != MASTER:
        raise ValueError('JG2_MASTER must identify v169')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v169 BIN')
    if output.exists():
        raise ValueError('Choose a new output folder')

    source = Disc(master)
    require_catalog(source)
    copy = json.loads(COPY.read_text(encoding='utf-8'))
    overlay, category_labels, string_bytes = patch_categories(source.record(VIDEOS), copy)
    stored = source.record(HUB)
    painted, preview = paint_title(decode(stored)[0], copy['hub'])
    texture, profile = encoded_art(stored, painted, accelerator, fit_tail=True)
    stored_grid = source.record(VIDEOS_ART)
    painted_grid = paint_card_grid(decode(stored_grid)[0], copy['cards'])
    grid, grid_profile = encoded_art(stored_grid, painted_grid, accelerator, fit_tail=True)
    replacements = {VIDEOS: bytes(overlay), HUB: texture, VIDEOS_ART: grid}
    require_catalog(source, replacements)

    output.mkdir(parents=True)
    preview.save(output / 'bonus-hub-preview.png')
    target = output / 'justice-gakuen2-v170.bin'
    changed = install_records(source, target, replacements)
    catalog = verify_disc(source, target, replacements, changed)
    if file_sha(master) != MASTER:
        raise ValueError('Master changed during the build')
    target.with_suffix('.cue').write_bytes(
        f'FILE "{target.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii')
    )
    report = dict(master_sha256=MASTER, output_sha256=file_sha(target), string_bytes=string_bytes,
                  records={VIDEOS: category_labels, HUB: profile, VIDEOS_ART: grid_profile},
                  catalog_entries=catalog['bound_entries'],
                  changed_sectors=changed, native_gameplay='pending')
    (output / 'bonus-category-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'v170 {report["output_sha256"]}, {len(changed)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator)
