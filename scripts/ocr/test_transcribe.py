"""Run with python3 -m unittest discover -s scripts/ocr."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import transcribe


class TranscriptionTest(unittest.TestCase):
    @patch.object(transcribe, 'PAGES', (12,))
    def test_raw_keeps_margins_and_only_the_draft_uses_corrections(self):
        rows = [
            {'text': text, 'boundingBox': [[x, 0], [x, 20], [x + 2, 0], [x + 2, 20]]}
            for x, text in [(2, '欄外'), (80, '誤字'), (70, '')]
        ]
        data = {'imginfo': {'img_width': 100}, 'contents': [rows]}
        edit = {'offset': 0, 'before': ['誤字'], 'after': ['訂正']}
        corrections = {'pages': {}, 'edits': {'12': [edit]}}
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / 'page-012.json').write_text(json.dumps(data), encoding='utf-8')
            self.assertEqual(transcribe.raw_text(directory), '【PDF第12コマ】\n欄外\n誤字\n\n')
            self.assertTrue(transcribe.assemble(directory, corrections).endswith('】\n訂正\n\n'))
            edit['before'] = ['認識結果が違う']
            with self.assertRaisesRegex(ValueError, 'PDF第12コマ'):
                transcribe.assemble(directory, corrections)
