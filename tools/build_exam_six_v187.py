"""Inspect Fundamentals Exam 6 or build it with a supplied English JSON file."""

import argparse
import json
from pathlib import Path

from build_exam_one_v182 import (
    COPY, COUNTER_SPANS, OVERLAYS, TILE_WIDTH, LessonBatch, build, read_drill,
)
from build_records_v163 import DISC_SIZE
from practice_disc_v30 import Disc, file_sha, sha


MASTER = '54009cb6adb6acb11ef7669b5ed18d4ab2ab22c16b0ebd823a6d5d7095c84227'  # v191 BIN (was v186 6ac6a02d...)
OVERLAY_HASHES = (
    '65489e0a61bd9de4bee2ecb4173d8ca4d469bd4409848c8f5218df36e05b9f60',
    'bada7a915164733ca1b636e4aa9995997fcd1b90e03f32d20a1a4a283eb3fac6',
)
FIRST_MEMBER = 25
COUNT = 5
COUNTER_MEMBER = 29


def read_layout(master):
    if master.stat().st_size != DISC_SIZE or file_sha(master) != MASTER:
        raise ValueError('Expected the exact v191 BIN')
    source = Disc(master)
    overlays = [source.record(name) for name, _, _ in OVERLAYS]
    if tuple(map(sha, overlays)) != OVERLAY_HASHES:
        raise ValueError('Unexpected practical-exam overlays')

    titles = json.loads(COPY.with_name('fundamentals_en.json').read_text(encoding='utf-8'))['subjects']
    layout = []
    for index in range(FIRST_MEMBER, FIRST_MEMBER + COUNT):
        first, second = [read_drill(data, base, index)
                         for data, (_, base, _) in zip(overlays, OVERLAYS, strict=True)]
        if first != second:
            raise ValueError(f'Exam overlays disagree on drill {index + 1}')
        rows, commands, order = first
        layout.append({
            'drill': index + 1,
            'title': titles[index],
            'intro_widths': [sum(count for _, count in row) * 32 for row in rows],
            'command_widths': [
                [sum(span.count for span in row) * 32 for row in command.rows]
                if slot in order and command.rows else None
                for slot, command in enumerate(commands)
            ],
        })
        if index == COUNTER_MEMBER:
            layout[-1]['counter_widths'] = {
                field: count * TILE_WIDTH for field, (_, count) in COUNTER_SPANS.items()
            }
    return layout


def copy_template(layout):
    return [
        {
            'title': drill['title'],
            'intro': [None] * len(drill['intro_widths']),
            'commands': [
                None if widths is None else [None] * len(widths)
                for widths in drill['command_widths']
            ],
            **({'counter': dict.fromkeys(drill['counter_widths'])}
               if 'counter_widths' in drill else {}),
        }
        for drill in layout
    ]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path, nargs='?', help='new folder for the build')
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--layout', action='store_true', help='print the five drills’ line widths')
    modes.add_argument('--template', action='store_true', help='print a blank English copy template')
    modes.add_argument('--copy', type=Path, help='English JSON in the same format as Exam 5')
    parser.add_argument('--accelerator', type=Path)
    parser.add_argument('--check', action='store_true', help='validate supplied copy without writing a disc')
    args = parser.parse_args()
    if args.layout or args.template:
        if args.output is not None or args.accelerator is not None or args.check:
            parser.error('--layout and --template take only the master BIN')
        layout = read_layout(args.master)
        print(json.dumps(copy_template(layout) if args.template else layout, indent=2))
    else:
        if args.check and args.output is not None:
            parser.error('--check does not take an output folder')
        if not args.check and args.output is None:
            parser.error('--copy requires an output folder or --check')
        batch = LessonBatch(187, MASTER, args.copy, OVERLAY_HASHES, FIRST_MEMBER, COUNT,
                            'exam-six-report.json', share_command_tiles=True,
                            counter_member=COUNTER_MEMBER)
        build(args.master, args.output, args.accelerator, batch, check_only=args.check)
