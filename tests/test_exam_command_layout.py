import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))

from build_exam_one_v182 import compact_command_rows, paint_review_counter, place_shared_commands


class ExamCommandLayoutTests(unittest.TestCase):
    def test_compaction_keeps_each_row_and_span_and_removes_only_blank_tiles(self):
        spans = [[(40, 4), (60, 2)], [(80, 1), (90, 2)]]
        first = np.full((16, 192), 7, dtype=np.uint8)
        second = np.full((16, 96), 7, dtype=np.uint8)
        first[6, 95] = 1
        second[8, 31] = 2

        compacted, cropped = compact_command_rows(spans, [first, second], clear=7)

        self.assertEqual(compacted, [[(40, 2), (60, 1)], [(80, 1), (90, 1)]])
        np.testing.assert_array_equal(cropped[0], first[:, :96])
        np.testing.assert_array_equal(cropped[1], second[:, :64])
        self.assertTrue(np.all(first[:, 96:] == 7))
        self.assertTrue(np.all(second[:, 64:] == 7))

    def test_allocator_shares_an_identical_tile_at_the_span_boundary(self):
        first = np.repeat(np.array([[1, 2]], dtype=np.uint8), 32, axis=1)
        second = np.repeat(np.array([[2, 3]], dtype=np.uint8), 32, axis=1)
        spans = [[(40, 2)], [(60, 2)]]
        available = {20, 21, 22}

        self.assertEqual(
            place_shared_commands(available, spans, [first, second]),
            [[(20, 2)], [(21, 2)]],
        )

        conflicting = second.copy()
        conflicting[0, 7] = 4
        with self.assertRaisesRegex(ValueError, 'do not fit'):
            place_shared_commands(available, spans, [first, conflicting])

    def test_review_counter_edits_only_the_tiles_around_the_digits(self):
        initial = np.full((256, 256), 4, dtype=np.uint8)
        pixels = initial.copy()
        claims = []

        preview = paint_review_counter(
            pixels, claims, {'prefix': 'SAMPLE', 'suffix': 'QA'}, clear=7, dark=1,
        )

        self.assertEqual(claims, [(224, 112, 32, 16), (0, 128, 32, 16),
                                  (32, 128, 32, 16), (128, 144, 32, 16)])
        for x, y, width, height in claims:
            initial[y:y + height, x:x + width] = pixels[y:y + height, x:x + width]
        np.testing.assert_array_equal(pixels, initial)
        self.assertEqual(preview.shape, (16, 192))
        self.assertTrue(np.all(preview[:, 96:160] == 4))
        self.assertEqual(np.flatnonzero((preview[:, :96] == 1).any(axis=0))[-1], 93)


if __name__ == '__main__':
    unittest.main()
