import os
import tempfile
import unittest
from pathlib import Path

from workspace_audit import classify, read_keep_list, referenced


class WorkspaceAuditTests(unittest.TestCase):
    def test_marker_folders(self):
        self.assertEqual(classify('C:/w/1-KEEP/v155/a.bin'), 'KEEP')
        self.assertEqual(classify('C:/w/screenshots/KEEP/008-win/a.png'), 'KEEP')
        self.assertEqual(classify('C:/w/screenshots/SCRATCH/run-1/a.png'), 'SCRATCH')
        self.assertEqual(classify('C:/w/2-CAN-DELETE/old/a.bin'), 'SCRATCH')
        self.assertEqual(classify('C:/w/qa/v190-test/a.bin'), 'UNCLASSIFIED')

    def test_keep_list_wins_over_unmarked_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'KEEP-LIST.txt').write_text('# builds\nqa/v186\n', encoding='utf-8')
            entries = read_keep_list([root])
            self.assertEqual(classify(root / 'qa' / 'v186' / 'a.bin', entries), 'KEEP')
            self.assertEqual(classify(root / 'qa' / 'v186-other' / 'a.bin', entries), 'UNCLASSIFIED')

    def test_reference_check_uses_folder_name(self):
        docs = 'see c:/work/v186-roster-captions-qa/x.cue'
        self.assertTrue(referenced(Path('C:/work/v186-roster-captions-qa/x.bin'), docs))
        self.assertFalse(referenced(Path('C:/work/v165-options-test/x.bin'), docs))


if __name__ == '__main__':
    unittest.main()
