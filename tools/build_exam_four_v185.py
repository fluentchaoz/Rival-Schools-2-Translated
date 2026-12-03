"""Translate all five Fundamentals Exam 4 lessons on the v184 disc."""

import argparse
from pathlib import Path

from build_exam_one_v182 import LessonBatch, build


EXAM_FOUR = LessonBatch(
    version=185,
    master_sha256='ffab97682534db18395f137c9ef3011411ebe1b56bd7149201add7a39ad3c015',
    copy_path=Path(__file__).resolve().parents[1] / 'translations' / 'exam_four_en.json',
    overlay_hashes=(
        'a850b906db2467cbb42da712c4b3980b1799100caf99dc37ad216518b6ca60ef',
        'f78bc2367b3986314238dcde46f9df92a91065f3a8b73af0519a53f3d78156ed',
    ),
    first_member=15,
    count=5,
    report_name='exam-four-report.json',
)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator, EXAM_FOUR)
