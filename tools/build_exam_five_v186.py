"""Translate all five Fundamentals Exam 5 lessons on the v185 disc."""

import argparse
from pathlib import Path

from build_exam_one_v182 import LessonBatch, build


EXAM_FIVE = LessonBatch(
    version=186,
    master_sha256='ad89f8a24f011eba6b400a44de868c174bc7829246f5cee641c50c9f57dc229b',
    copy_path=Path(__file__).resolve().parents[1] / 'translations' / 'exam_five_en.json',
    overlay_hashes=(
        '844cc77de0f2427eda443ed3c4d8ed0ce98865837399d34691d4d5924d133fd2',
        '4a3d1da33fc3325e2bc9038eadc6890904da02bc47faed75ea2537230600796d',
    ),
    first_member=20,
    count=5,
    report_name='exam-five-report.json',
)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator, EXAM_FIVE)
