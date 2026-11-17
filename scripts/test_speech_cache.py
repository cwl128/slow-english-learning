"""Cache identity regressions; no model download or synthesis is performed."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import build_speech as build


class SpeechCacheTests(unittest.TestCase):
    def prepare(self, previous, items):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            work = root / '.speech-work'
            work.mkdir()
            (root / 'courses').mkdir()
            (root / 'js').mkdir()
            build.save(work / 'reading-canonical.json', previous)
            build.save(root / 'courses/manifest.json', {'courses': [{'id': 'test', 'data': 'courses/test.json'}]})
            build.save(root / 'courses/test.json', {'items': items, 'slides': []})
            (root / 'js/data.js').write_text('const SOUND_GROUPS = [];')
            with patch.multiple(build, ROOT=root, WORK=work, PUBLIC=root / 'assets/speech'):
                with contextlib.redirect_stdout(io.StringIO()):
                    result = build.corpus()
            return {entry['key']: entry for entry in result}

    def test_new_source_capitalization_reuses_reviewed_sound(self):
        prior = {'use': {'text': 'use', 'spokenText': 'use', 'kind': 'word'}}
        entry = self.prepare(prior, [{'en': 'Use'}])['use']
        self.assertEqual(entry['spokenText'], 'use')
        old = dict(spokenText='use', kind='word')
        self.assertEqual(build.fingerprint(entry, 'fixed-reference'), build.fingerprint(old, 'fixed-reference'))

    def test_explicit_changed_reading_invalidates_old_fingerprint(self):
        prior = {'read-past': {'text': 'read', 'spokenText': 'read', 'kind': 'word'}}
        # The direct word override path is represented by a stable context key.
        result = self.prepare(prior, [{'en': 'read', 'readEn': 'red', 'speechKey': 'read-past'}])
        self.assertEqual(result['read-past']['spokenText'], 'red')
        self.assertNotEqual(build.fingerprint(result['read-past'], 'ref'), build.fingerprint(dict(spokenText='read', kind='word'), 'ref'))

    def test_letter_name_does_not_share_article_cache(self):
        prior = {'a': {'text': 'a', 'spokenText': 'a', 'kind': 'word'}}
        result = self.prepare(prior, [{'en': 'A', 'readEn': 'A', 'kind': 'letter', 'speechKey': 'letter-name:a'}, {'en': 'a'}])
        self.assertEqual(result['letter-name:a']['spokenText'], 'ay')
        self.assertEqual(result['a']['spokenText'], 'a')
        self.assertNotEqual(result['letter-name:a']['id'], result['a']['id'])
        self.assertNotEqual(build.fingerprint(result['letter-name:a'], 'ref'), build.fingerprint(result['a'], 'ref'))


if __name__ == '__main__':
    unittest.main()
