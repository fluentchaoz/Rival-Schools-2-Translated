"""Translate all five Fundamentals Exam 3 lessons on the v183 disc."""

import argparse
from pathlib import Path

from build_exam_one_v182 import LessonBatch, build


EXAM_THREE = LessonBatch(
    version=184,
    master_sha256='9842bc5b0fc80ab0c9621c7d5abf83075a8d002d60749b7c138968c4d5de03b6',
    copy_path=Path(__file__).resolve().parents[1] / 'translations' / 'exam_three_en.json',
    overlay_hashes=(
        'e8f8445290a41b10cfc0a466e8988462a77ee464a4053b7d50eccd5a866e6e90',
        '6bcbf49b9b1d6b5dd63774daf1a997874d9eb68812fa2743af3c298bb1474c42',
    ),
    first_member=10,
    count=5,
    report_name='exam-three-report.json',
)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator, EXAM_THREE)
