"""Translate the remaining four drills in Fundamentals Exam 1."""

import argparse
import json
import os
import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from build_bonus_text_v169 import encoded_art
from build_fundamentals_v181 import LESSONS, letters, paint
from build_practice_v30 import replace_pixels, rgb_palette, tim
from build_records_v163 import DISC_SIZE, install_records, verify_disc
from native_resource_catalog import require_catalog
from practice_disc_v30 import Disc, decode, file_sha, sha


MASTER = '7ebed2b26e109bafc8536c275a207c7069b1da7bc01f47c8fc07c0d7022ebb39'
COPY = Path(__file__).resolve().parents[1] / 'translations' / 'exam_one_en.json'
OVERLAYS = (
    ('DAT1/SIKENGO1.BIN', 0x80152000, 'e37b2bb575da990c89e1b7190d0d9bb74d7b3e6b23efd21324cd4573d99f72e4'),
    ('DAT1/SIKENGO2.BIN', 0x8017A000, 'f1b89881c4b78d0e28f8012435a1a39f60347bea6e97e4dc91071ea13e33a13c'),
)
INTRO_TABLE = 0x530
COMMAND_TABLE = 0xECC
TILE_LIMIT = 128
TILE_WIDTH = 32
COUNTER_SPANS = {'prefix': (63, 3), 'suffix': (76, 1)}


@dataclass(frozen=True)
class LessonBatch:
    version: int
    master_sha256: str
    copy_path: Path
    overlay_hashes: tuple[str, str]
    first_member: int
    count: int
    report_name: str
    share_command_tiles: bool = False
    counter_member: int | None = None


EXAM_ONE = LessonBatch(182, MASTER, COPY, tuple(row[2] for row in OVERLAYS),
                       1, 4, 'exam-one-report.json')


@dataclass(frozen=True)
class CommandSpan:
    offset: int
    tile: int
    count: int


@dataclass(frozen=True)
class Command:
    offset: int
    voice: int
    rows: tuple[tuple[CommandSpan, ...], ...]


def pointer(overlay, base, offset):
    return struct.unpack_from('<I', overlay, offset)[0] - base


def read_drill(overlay, base, index):
    start = pointer(overlay, base, INTRO_TABLE + index * 4)
    end = overlay.index(0xFF, start)
    rows = []
    for row in overlay[start:end].split(b'\xFE'):
        parts = tuple(zip(row[::2], row[1::2], strict=True))
        if not parts or any(not 0 < size <= TILE_LIMIT - tile for tile, size in parts):
            raise ValueError(f'Unexpected introduction script for drill {index + 1}')
        rows.append(parts)
    table = pointer(overlay, base, COMMAND_TABLE + index * 4)
    sequence = pointer(overlay, base, table)
    offsets = []
    for offset in range(table + 4, len(overlay) - 3, 4):
        at = pointer(overlay, base, offset)
        if not sequence < at < table:
            break
        offsets.append(at)
    if not offsets:
        raise ValueError(f'No command scripts for drill {index + 1}')

    commands = []
    for at, end in zip(offsets, offsets[1:] + [table], strict=True):
        voice, count = overlay[at:at + 2]
        command_rows = []
        spans = []
        cursor = at + 2
        for _ in range(count):
            if cursor < end and overlay[cursor] == 0xFF and spans:
                command_rows.append(tuple(spans))
                spans = []
                cursor += 1
            if cursor + 2 > end:
                raise ValueError(f'Truncated command script at {at:#x}')
            tile, size = overlay[cursor:cursor + 2]
            if not 0 < size <= TILE_LIMIT - tile:
                raise ValueError(f'Unexpected command script at {at:#x}')
            spans.append(CommandSpan(cursor, tile, size))
            cursor += 2
        if spans:
            command_rows.append(tuple(spans))
        if any(overlay[cursor:end]):
            raise ValueError(f'Unexpected command padding at {at:#x}')
        commands.append(Command(at, voice, tuple(command_rows)))

    sequence_end = offsets[0] - 2
    order = tuple(overlay[sequence:sequence_end])
    if (len(order) != 30 or max(order) >= len(commands)
            or overlay[sequence_end:offsets[0]] != b'\0\0'):
        raise ValueError(f'Unexpected command sequence for drill {index + 1}')
    return tuple(rows), commands, order


def tile_box(tile):
    y, x = divmod(tile, 8)
    return x * 32, y * 16, 32, 16


def write_row(pixels, claims, image, parts):
    column = 0
    for start, count in parts:
        for i in range(start, start + count):
            box = tile_box(i)
            x, y, width, height = box
            pixels[y:y + height, x:x + width] = image[:, column:column + width]
            claims.append(box)
            column += width
    if image.shape != (16, column):
        raise ValueError('Lesson row length does not match its native tile spans')


def command_slots(pixels, palette, rows, commands, reserved):
    intro_end = max(tile + count for parts in rows for tile, count in parts)
    command_tiles = {tile for parts in commands for start, count in parts
                     for tile in range(start, start + count)}
    needed = sum(count for parts in commands for _, count in parts)
    occupied_end = max(intro_end, max(command_tiles, default=-1) + 1)
    clear = set()
    for tile in range(intro_end, TILE_LIMIT):
        x, y, width, height = tile_box(tile)
        if np.all(palette[pixels[y:y + height, x:x + width]] == 0):
            clear.add(tile)
    clear -= reserved
    suffix = set(range(occupied_end, TILE_LIMIT)) & clear
    if (len(suffix) >= needed
            and suffix == set(range(TILE_LIMIT - len(suffix), TILE_LIMIT))):
        return suffix
    # These original command tiles can be reused because every command is remapped.
    # Keep the introduction and any artwork outside the command spans intact.
    return clear | {tile for tile in command_tiles - reserved if tile >= intro_end}


def place_commands(available, commands):
    widths = [count for parts in commands for _, count in parts]
    order = range(len(widths))
    # Keep existing placements when they fit. On a fragmented sheet, fit the
    # longest spans first so short spans cannot exhaust the large free runs.
    for placement_order in (order, sorted(order, key=widths.__getitem__, reverse=True)):
        free = available.copy()
        spans = [None] * len(widths)
        for index in placement_order:
            count = widths[index]
            start = next((tile for tile in sorted(free)
                          if free.issuperset(range(tile, tile + count))), None)
            if start is None:
                break
            spans[index] = (start, count)
            free.difference_update(range(start, start + count))
        else:
            placed = iter(spans)
            return [[next(placed) for _ in parts] for parts in commands]
    raise ValueError('No layout fits the native lesson command spans')


def place_shared_commands(available, spans_by_row, images):
    """Pack identical tile pixels together while preserving every span width."""
    spans = []
    for parts, image in zip(spans_by_row, images, strict=True):
        column = 0
        for _, count in parts:
            spans.append(tuple(image[:, x:x + 32].tobytes()
                               for x in range(column, column + count * 32, 32)))
            column += count * 32

    occupied = {}
    placements = [None] * len(spans)
    for index in sorted(range(len(spans)), key=lambda i: -len(spans[i])):
        tiles = spans[index]
        candidates = []
        for start in sorted(available):
            keys = range(start, start + len(tiles))
            if available.issuperset(keys) and all(
                occupied.get(key, tile) == tile for key, tile in zip(keys, tiles, strict=True)
            ):
                candidates.append((sum(key not in occupied for key in keys), start))
        if not candidates:
            raise ValueError('Command tiles do not fit, even with shared pixels')
        _, start = min(candidates)
        occupied.update(enumerate(tiles, start))
        placements[index] = (start, len(tiles))

    placed = iter(placements)
    return [[next(placed) for _ in parts] for parts in spans_by_row]


def compact_command_rows(spans_by_row, images, clear):
    """Remove trailing blank tiles while leaving every script span present."""
    compacted = []
    cropped = []
    for parts, image in zip(spans_by_row, images, strict=True):
        ink = np.flatnonzero((image != clear).any(axis=0))
        ink_tiles = int(ink[-1]) // TILE_WIDTH + 1 if len(ink) else 0
        remaining = max(ink_tiles, len(parts))
        row = []
        for index, (tile, count) in enumerate(parts, start=1):
            width = min(count, remaining - (len(parts) - index))
            row.append((tile, width))
            remaining -= width
        columns = sum(count for _, count in row) * TILE_WIDTH
        compacted.append(row)
        cropped.append(image[:, :columns])
    return compacted, cropped


def paint_review_counter(pixels, claims, counter, clear, dark):
    """Replace the words around Hayato's runtime number tiles."""
    if (not isinstance(counter, dict) or counter.keys() != COUNTER_SPANS.keys()
            or any(not isinstance(text, str) for text in counter.values())):
        raise ValueError('Counter needs prefix and suffix strings')

    blocks = {}
    for field, (tile, count) in COUNTER_SPANS.items():
        width = count * TILE_WIDTH
        mask = letters(counter[field], width, 16, 16)
        if field == 'prefix' and mask.any():
            last_ink = np.flatnonzero(mask.any(axis=0))[-1]
            mask = np.roll(mask, width - 3 - last_ink, axis=1)
        image = np.where(mask, dark, clear).astype(np.uint8)
        write_row(pixels, claims, image, [(tile, count)])
        blocks[field] = image

    digits = []
    for tile in (69, 66):
        x, y, width, height = tile_box(tile)
        digits.append(pixels[y:y + height, x:x + width])
    return np.concatenate([blocks['prefix'], *digits, blocks['suffix']], axis=1)


def paint_drill(raw, rows, commands, order, title, copy, *, share_command_tiles=False):
    texture = tim(raw, 0)
    if (texture['width'], texture['height'], texture['mode']) != (256, 256, 0):
        raise ValueError('Unexpected Fundamentals lesson texture')
    pixels = texture['pixels'].copy()
    palette = texture['palette']
    counts = np.bincount(pixels.ravel(), minlength=16)
    clear = int(np.argmax(np.where(palette == 0, counts, -1)))
    colors = rgb_palette(texture).astype(int)
    dark = int(np.argmin(np.where(palette != 0, colors.sum(axis=1), 1000)))
    light = int(np.argmax(colors.sum(axis=1)))
    title_end = rows[0][0][0] * 32
    title_width = int(np.flatnonzero((pixels[:16, :title_end] != clear).any(axis=0))[-1]) + 1
    header = (0, 0, title_width, 16)
    paint(pixels, header, title.upper(), 16, clear, dark, light)
    claims = [header]
    rendered = []

    for line, (parts, text) in enumerate(zip(rows, copy['intro'], strict=True), start=1):
        if not isinstance(text, str):
            raise ValueError(f'Introduction line {line} needs text')
        width = 32 * sum(count for _, count in parts)
        mask = letters(text, width, 16, 16)
        image = np.where(mask, dark, clear).astype(np.uint8)
        write_row(pixels, claims, image, parts)
        rendered.append(image)

    command_lines = []
    reserved = set()
    if 'counter' in copy:
        rendered.append(paint_review_counter(pixels, claims, copy['counter'], clear, dark))
        reserved.update(tile for start, count in COUNTER_SPANS.values()
                        for tile in range(start, start + count))
    for index, (command, text) in enumerate(zip(commands, copy['commands'], strict=True)):
        if text is None:
            if index in order and command.rows:
                raise ValueError(f'Missing translation for active command {index + 1} in {title}')
            reserved.update(tile for row in command.rows for span in row
                            for tile in range(span.tile, span.tile + span.count))
            continue
        lines = [text] if isinstance(text, str) else text
        if not isinstance(lines, list) or any(not isinstance(line, str) for line in lines):
            raise ValueError(f'Command {index + 1} needs text for each line')
        command_lines.extend(zip(command.rows, lines, strict=True))

    spans_by_row = [[(span.tile, span.count) for span in spans] for spans, _ in command_lines]
    available = command_slots(pixels, palette, rows, spans_by_row, reserved)
    command_images = [
        np.where(letters(text, sum(span.count for span in spans) * 32, 16, 16), dark, clear)
        .astype(np.uint8)
        for spans, text in command_lines
    ]
    if share_command_tiles:
        try:
            pointers = place_shared_commands(available, spans_by_row, command_images)
        except ValueError:
            compacted, command_images = compact_command_rows(spans_by_row, command_images, clear)
            pointers = place_shared_commands(available, compacted, command_images)
    else:
        pointers = place_commands(available, spans_by_row)
    edits = {}
    for placed, (spans, _), image in zip(pointers, command_lines, command_images, strict=True):
        write_row(pixels, claims, image, placed)
        for span, (tile, count) in zip(spans, placed, strict=True):
            edits[span.offset] = tile
            if count != span.count:
                edits[span.offset + 1] = count
        rendered.append(image)

    result = bytearray(raw)
    replace_pixels(result, texture, pixels, claims)
    return bytes(result), edits, rendered


def build(master, output, accelerator, batch=EXAM_ONE, *, check_only=False):
    master_sha = batch.master_sha256
    if os.environ.get('JG2_MASTER', master_sha).lower() != master_sha:
        raise ValueError(f'JG2_MASTER must identify v{batch.version - 1}')
    if master.stat().st_size != DISC_SIZE or file_sha(master) != master_sha:
        raise ValueError(f'Expected the exact v{batch.version - 1} BIN')
    if not check_only and output.exists():
        raise ValueError('Choose a new output folder')
    source = Disc(master)
    require_catalog(source)
    stored = source.record(LESSONS)
    patched_archive = bytearray(stored)
    original = [source.record(path) for path, _, _ in OVERLAYS]
    overlays = [bytearray(data) for data in original]
    if any(sha(data) != expected for data, expected in zip(original, batch.overlay_hashes, strict=True)):
        raise ValueError('Unexpected practical-exam overlays')
    copy = json.loads(batch.copy_path.read_text(encoding='utf-8'))
    if len(copy) != batch.count:
        raise ValueError(f'Expected {batch.count} drills')
    titles = json.loads(COPY.with_name('fundamentals_en.json').read_text(encoding='utf-8'))['subjects']
    report = []
    previews = []
    for index, text in enumerate(copy, start=batch.first_member):
        if text['title'] != titles[index]:
            raise ValueError(f'Picker title and lesson title differ for drill {index + 1}')
        if 'counter' in text and index != batch.counter_member:
            raise ValueError(f'Drill {index + 1} does not use the review counter')
        tables = [read_drill(data, base, index)
                  for data, (_, base, _) in zip(original, OVERLAYS, strict=True)]
        rows, commands, order = tables[0]
        if tables[0] != tables[1]:
            raise ValueError(f'Exam overlays disagree on drill {index + 1}')
        start, size = struct.unpack_from('<II', stored, 8 * index)
        if start < 0x800 or start % 0x800 or start + size > len(stored):
            raise ValueError(f'Unexpected lesson archive entry {index}')
        member = stored[start:start + size]
        try:
            edited, edits, rendered = paint_drill(
                decode(member)[0], rows, commands, order, text['title'], text,
                share_command_tiles=batch.share_command_tiles,
            )
            rebuilt, _ = encoded_art(member, edited, accelerator, fit_tail=True)
        except ValueError as error:
            raise ValueError(f'Drill {index + 1} ({text["title"]}): {error}') from error
        patched_archive[start:start + size] = rebuilt
        for overlay in overlays:
            for offset, value in edits.items():
                overlay[offset] = value
        command_layout = []
        for command in commands:
            layout = [
                [(edits.get(span.offset, span.tile), edits.get(span.offset + 1, span.count))
                 for span in row]
                for row in command.rows
            ]
            command_layout.append(layout[0] if len(layout) == 1 else layout)
        report.append(dict(member=index, title=text['title'],
                           rows=[parts[0] if len(parts) == 1 else parts for parts in rows],
                           commands=command_layout))
        previews.append((text['title'], tim(edited, 0), rendered))

    replacements = {LESSONS: bytes(patched_archive),
                    **{path: bytes(data) for data, (path, _, _) in zip(overlays, OVERLAYS, strict=True)}}
    require_catalog(source, replacements)
    if check_only:
        print(f'v{batch.version}: {len(report)} drills passed offline build checks', flush=True)
        return
    output.mkdir(parents=True)
    for index, (title, texture, rendered) in enumerate(previews, start=batch.first_member + 1):
        sheet = Image.new('RGB', (max(row.shape[1] for row in rendered), 24 + 18 * len(rendered)), 'white')
        ImageDraw.Draw(sheet).text((2, 3), title, fill='black')
        colors = rgb_palette(texture)
        for row, image in enumerate(rendered):
            rgb = colors[image]
            rgb[texture['palette'][image] == 0] = 255
            sheet.paste(Image.fromarray(rgb), (0, 24 + 18 * row))
        sheet.save(output / f'drill-{index}.png')

    disc = output / f'justice-gakuen2-v{batch.version}.bin'
    changed = install_records(source, disc, replacements)
    catalog = verify_disc(source, disc, replacements, changed)
    if file_sha(master) != master_sha:
        raise ValueError('Master changed during the build')
    disc.with_suffix('.cue').write_bytes(
        f'FILE "{disc.name}" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n'.encode('ascii'))
    summary = dict(master_sha256=master_sha, output_sha256=file_sha(disc), drills=report,
                   changed_sectors=changed, catalog_entries=catalog['bound_entries'],
                   native_gameplay='pending')
    (output / batch.report_name).write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(f'v{batch.version} {summary["output_sha256"]}, {len(changed)} changed sectors', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator)
