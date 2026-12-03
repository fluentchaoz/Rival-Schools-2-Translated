"""Translate all five Fundamentals Exam 2 lessons on the v182 disc."""

import argparse
from pathlib import Path

from build_exam_one_v182 import LessonBatch, build


EXAM_TWO = LessonBatch(
    version=183,
    master_sha256='2f80a4eaa18ee6eca03c4c6e710f863ceb77a7966d220bb7352b95cebb9eb131',
    copy_path=Path(__file__).resolve().parents[1] / 'translations' / 'exam_two_en.json',
    overlay_hashes=(
        '7562f710f19b0c6fbebcab520dd6b2b37e135622508cc5138c4f68d90d0cd2d9',
        'c6b58f25e3569aa6ee5747e669222a4b80a453b45aa21256290e59e88481ce1d',
    ),
    first_member=5,
    count=5,
    report_name='exam-two-report.json',
)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--accelerator', type=Path)
    args = parser.parse_args()
    build(args.master, args.output, args.accelerator, EXAM_TWO)
