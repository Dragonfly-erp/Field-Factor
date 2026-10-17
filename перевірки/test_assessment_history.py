"""Saved assessments survive cache eviction; revisions are never extra events."""
import copy
import gzip
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app.core.напрями import історія_оцінок as archive, api
from перевірки import test_господарства_й_кеш as cache_fixture


class AssessmentHistoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='ff_assessment_')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = patch.dict('os.environ', {'FF_SCREEN03_HISTORY_ROOT': str(self.root/'archive')})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.payload = {'canonical_field_id': 'SYNTH_F1', 'farm': 'SYNTH',
                        'historical_portrait': {'terminal_event_count': 1},
                        'seasons': [{'season': 2025, 'money': -800}]}

    def save(self, payload=None, snapshot='s1', farm='SYNTH', catalog=None):
        return archive.save(catalog or self.root, farm, snapshot,
                            {'SYNTH_F1': payload or self.payload})

    def test_old_money_and_counts_survive_price_revision_and_cache_reset(self):
        before = copy.deepcopy(self.payload)
        first = self.save()
        newer = copy.deepcopy(before)
        newer['seasons'][0]['money'] = -1200
        second = self.save(newer)  # Price may change without canonical snapshot.
        self.assertNotEqual(first['revision_id'], second['revision_id'])
        api.скинути_кеш()
        old, descriptor = archive.read(self.root, 'SYNTH', 'SYNTH_F1', first['revision_id'])
        self.assertEqual(old, before)
        self.assertEqual(descriptor, first)
        self.assertEqual(newer['historical_portrait']['terminal_event_count'], 1)
        self.assertEqual(len(archive.revisions(self.root, 'SYNTH', 'SYNTH_F1')), 2)
        self.assertEqual(self.save()['recorded_at'], first['recorded_at'])
        self.assertEqual(self.payload, before, 'Saving must not mutate producer objects')

    def test_catalog_and_farm_are_separate_even_with_same_field_number(self):
        first = self.save()
        self.assertEqual(archive.revisions(self.root/'elsewhere', 'SYNTH', 'SYNTH_F1'), [])
        self.assertEqual(archive.revisions(self.root, 'OTHER', 'SYNTH_F1'), [])
        with self.assertRaises(FileNotFoundError):
            archive.read(self.root, 'OTHER', 'SYNTH_F1', first['revision_id'])
        with self.assertRaisesRegex(ValueError, 'FARM_MISMATCH'):
            self.save(farm='OTHER')

    def test_one_field_read_does_not_need_other_field_objects(self):
        other = dict(self.payload, canonical_field_id='SYNTH_F2')
        r = archive.save(self.root, 'SYNTH', 's1', {'SYNTH_F1': self.payload, 'SYNTH_F2': other})
        scope = archive._root(self.root, 'SYNTH')
        manifest = archive._manifest(scope, r['revision_id'], 'SYNTH')
        (scope/'objects'/(manifest['field_objects']['SYNTH_F2']+'.json.gz')).unlink()
        self.assertEqual(archive.read(self.root, 'SYNTH', 'SYNTH_F1', r['revision_id'])[0], self.payload)

    def test_deep_windows_workspace_can_publish_and_read_archive(self):
        deep = self.root / ('nested-'+'x'*75) / ('nested-'+'y'*75)
        self.assertTrue(deep.resolve().is_relative_to(self.root.resolve()))
        cleanup_path = '\\\\?\\' + str(deep.resolve()) if os.name == 'nt' else str(deep)
        self.addCleanup(shutil.rmtree, cleanup_path)
        with patch.dict('os.environ', {'FF_SCREEN03_HISTORY_ROOT': str(deep)}):
            first = self.save()
            self.assertGreater(len(str(archive._root(self.root, 'SYNTH')/'objects'/('a'*64+'.json.gz'))), 260)
            self.assertEqual(archive.read(self.root, 'SYNTH', 'SYNTH_F1', first['revision_id'])[0], self.payload)
            self.assertEqual(len(archive.revisions(self.root, 'SYNTH', 'SYNTH_F1')), 1)

    def test_invalid_revision_and_modified_content_fail_closed(self):
        first = self.save()
        for invalid in ('../s1', '', 'A'*64, None):
            with self.assertRaises(ValueError):
                archive.read(self.root, 'SYNTH', 'SYNTH_F1', invalid)
        scope = archive._root(self.root, 'SYNTH')
        manifest = archive._manifest(scope, first['revision_id'], 'SYNTH')
        obj = scope/'objects'/(manifest['field_objects']['SYNTH_F1']+'.json.gz')
        obj.write_bytes(gzip.compress(b'{}'))
        with self.assertRaisesRegex(ValueError, 'INTEGRITY'):
            archive.read(self.root, 'SYNTH', 'SYNTH_F1', first['revision_id'])
        obj.write_bytes(b'\x1f\x8b')
        with self.assertRaises(ValueError):
            archive.read(self.root, 'SYNTH', 'SYNTH_F1', first['revision_id'])

    def test_incomplete_publication_is_not_a_saved_revision(self):
        with patch.object(archive, '_publish', side_effect=OSError('synthetic disk failure')):
            with self.assertRaises(OSError):
                self.save()
        self.assertEqual(archive.revisions(self.root, 'SYNTH', 'SYNTH_F1'), [])

    def test_history_api_never_runs_current_producer_or_substitutes_latest(self):
        farm_dir = self.root/'SYNTH'
        farm_dir.mkdir()
        (farm_dir/'господарство.json').write_text(json.dumps({'компас': True}), encoding='utf8')
        revision = self.save()['revision_id']
        with patch.object(api, 'когорта', side_effect=AssertionError('must not recalculate')):
            result = api.історія_поля(str(self.root), 'SYNTH_F1', 'SYNTH', revision)
            self.assertTrue(result['є'])
            self.assertFalse(result['is_current_evaluation'])
            self.assertEqual(result['екран_03']['assessment_revision']['state'], 'ARCHIVED')
            self.assertEqual(api.історія_поля(str(self.root), 'SYNTH_F2', 'SYNTH', revision)['стан'],
                             'FIELD_NOT_IN_ARCHIVED_REVISION')
            self.assertEqual(api.історія_поля(str(self.root), 'SYNTH_F1', 'SYNTH', '0'*64)['стан'],
                             'ASSESSMENT_REVISION_NOT_FOUND')


class AssessmentArchiveIntegration(cache_fixture.КешЗнаєПроЗмінуПольовихДаних):
    def test_freshness_probe_matches_payload_without_running_producer(self):
        with self._run():
            first = api.поле(str(self.корінь), 'field-1', self.farm)
            token = first['екран_03']['source_revision']
            probe = api.стан_джерел(str(self.корінь), self.farm)
            self.assertEqual(token, probe['source_revision'])
            self.assertEqual(self.calls, 1)
            self.джерело.write_text('[{"changed":true}]', encoding='utf8')
            self.assertNotEqual(token, api.стан_джерел(str(self.корінь), self.farm)['source_revision'])
            self.assertEqual(self.calls, 1)

    def test_new_source_preserves_previous_result_after_cache_eviction(self):
        with self._run():
            first = api.поле(str(self.корінь), 'field-1', self.farm)
            revision = first['екран_03']['assessment_revision']
            self.assertEqual(revision['state'], 'SAVED')
            self.джерело.write_text('[{"changed":true}]', encoding='utf8')
            second = api.поле(str(self.корінь), 'field-1', self.farm)
            self.assertNotEqual(revision['revision_id'], second['екран_03']['assessment_revision']['revision_id'])
        api.скинути_кеш()
        old = api.історія_поля(str(self.корінь), 'field-1', self.farm, revision['revision_id'])
        self.assertTrue(old['є'])
        self.assertEqual(old['знімок'], 'snapshot-1')
        self.assertEqual(self.calls, 2)
        self.assertEqual(len(api.історія_поля(str(self.корінь), 'field-1', self.farm)['revisions']), 2)

    def test_archive_write_failure_does_not_erase_current_valid_assessment(self):
        with self._run(), patch.object(archive, 'save', side_effect=OSError('synthetic disk full')):
            result = api.поле(str(self.корінь), 'field-1', self.farm)
        self.assertTrue(result['є'])
        self.assertEqual(result['екран_03']['assessment_revision']['state'], 'ASSESSMENT_ARCHIVE_WRITE_FAILED')


if __name__ == '__main__':
    unittest.main()
