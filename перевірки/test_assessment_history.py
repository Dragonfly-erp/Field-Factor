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
        # А-7: ключ архіву — господарство, а не шлях; різні картотеки розділяє база архіву (своя тека картотеки).
        with patch.dict('os.environ', {}, clear=False):
            os.environ.pop('FF_SCREEN03_HISTORY_ROOT', None)
            self.assertEqual(archive.revisions(self.root/'elsewhere', 'SYNTH', 'SYNTH_F1'), [])
        self.assertEqual(archive.revisions(self.root, 'OTHER', 'SYNTH_F1'), [])
        with self.assertRaises(FileNotFoundError):
            archive.read(self.root, 'OTHER', 'SYNTH_F1', first['revision_id'])
        with self.assertRaisesRegex(ValueError, 'FARM_MISMATCH'):
            self.save(farm='OTHER')

    def test_copied_catalog_sees_its_archive_new_and_legacy(self):
        """А-7: копія картотеки в іншій теці бачить збережену оцінку — і нову (ключ — господарство), і стару (тека за
        відбитком шляху оригіналу, перенесена разом із `_screen03_history`)."""
        with patch.dict('os.environ', {}, clear=False):
            os.environ.pop('FF_SCREEN03_HISTORY_ROOT', None)
            original, copy_ = self.root / 'original', self.root / 'copy'
            new = archive.save(original, 'SYNTH', 's1', {'SYNTH_F1': self.payload})
            legacy_payload = dict(self.payload, seasons=[{'season': 2024, 'money': -5}])
            # Стара тека — так, як писав код до А-7 (відбиток абсолютного шляху оригіналу).
            with patch.object(archive, '_root', archive._root_за_шляхом):
                legacy = archive.save(original, 'SYNTH', 's0', {'SYNTH_F1': legacy_payload})
            self.assertNotEqual(archive._root(original, 'SYNTH'), archive._root_за_шляхом(original, 'SYNTH'))
            shutil.copytree(original / '_screen03_history', copy_ / '_screen03_history')
            for catalog in (original, copy_):
                ids = {r['revision_id'] for r in archive.revisions(catalog, 'SYNTH', 'SYNTH_F1')}
                self.assertEqual(ids, {new['revision_id'], legacy['revision_id']}, catalog)
                self.assertEqual(archive.read(catalog, 'SYNTH', 'SYNTH_F1', legacy['revision_id'])[0], legacy_payload)
                self.assertEqual(archive.read(catalog, 'SYNTH', 'SYNTH_F1', new['revision_id'])[0], self.payload)
            # Інше господарство в тій самій базі старих тек не бачить; нове пишеться лише в нову теку.
            self.assertEqual(archive.revisions(copy_, 'OTHER', 'SYNTH_F1'), [])
            archive.save(copy_, 'SYNTH', 's2', {'SYNTH_F1': self.payload})
            self.assertEqual(len(list((archive._root_за_шляхом(original, 'SYNTH') / 'revisions').glob('*.json'))), 1)
            self.assertEqual(len(archive.revisions(copy_, 'SYNTH', 'SYNTH_F1')), 3)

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


class ПровенансРевізії(unittest.TestCase):
    """Нова оцінка знає, яким кодом її пораховано; стара не бреше про це."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='ff_prov_')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = patch.dict('os.environ',
                              {'FF_SCREEN03_HISTORY_ROOT': str(self.root / 'archive')})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.catalog = self.root / 'catalog'
        self.catalog.mkdir()
        self.fields = {'f-1': {'canonical_field_id': 'f-1', 'farm': 'Ф', 'x': 1}}

    def _save(self, provenance):
        return archive.save(str(self.catalog), 'Ф', 'знімок-1', self.fields, provenance)

    def test_нова_оцінка_несе_код_метод_і_знімок_окремо(self):
        prov = {'code_commit': 'a' * 40, 'method_version': 'screen03/1.2.0',
                'code_commit_state': 'RECORDED'}
        d = self._save(prov)
        self.assertEqual(d['schema'], archive.SCHEMA)
        self.assertEqual(d['provenance']['code_commit'], 'a' * 40)
        self.assertEqual(d['provenance']['method_version'], 'screen03/1.2.0')
        # Знімок даних лишається ОКРЕМИМ полем, не частиною провенансу.
        self.assertEqual(d['input_snapshot_id'], 'знімок-1')
        self.assertNotIn('input_snapshot_id', d['provenance'])

    def test_інший_код_на_тих_самих_даних_дає_іншу_ревізію(self):
        a = self._save({'code_commit': 'a' * 40, 'method_version': 'm',
                        'code_commit_state': 'RECORDED'})
        b = self._save({'code_commit': 'b' * 40, 'method_version': 'm',
                        'code_commit_state': 'RECORDED'})
        self.assertNotEqual(a['revision_id'], b['revision_id'])

    def test_читання_і_повторне_читання_зберігають_провенанс(self):
        prov = {'code_commit': 'c' * 40, 'method_version': 'm',
                'code_commit_state': 'RECORDED'}
        saved = self._save(prov)
        payload, d = archive.read(str(self.catalog), 'Ф', 'f-1', saved['revision_id'])
        self.assertEqual(payload['canonical_field_id'], 'f-1')
        self.assertEqual(d['provenance']['code_commit'], 'c' * 40)
        again = archive.revisions(str(self.catalog), 'Ф', 'f-1')
        self.assertEqual(again[0]['provenance']['code_commit'], 'c' * 40)

    def test_запис_старої_схеми_читається_і_НЕ_отримує_чужої_версії(self):
        """Ревізія v1 лишається читомою, а версія позначається відсутньою."""
        root = archive._root(str(self.catalog), 'Ф')
        objects = {}
        for field, payload in self.fields.items():
            content = archive._bytes(payload)
            digest = archive._sha(content)
            archive._publish(root / 'objects' / (digest + '.json.gz'), content,
                             compressed=True)
            objects[field] = digest
        identity = {'schema': archive.SCHEMA_V1, 'farm': 'Ф',
                    'snapshot': 'старий-знімок', 'field_objects': objects}
        revision = archive._sha(archive._bytes(identity))
        manifest = dict(identity, recorded_at='2026-01-01T00:00:00+00:00')
        archive._publish(root / 'revisions' / (revision + '.json'),
                         archive._bytes(manifest))

        payload, d = archive.read(str(self.catalog), 'Ф', 'f-1', revision)
        self.assertEqual(payload['canonical_field_id'], 'f-1')
        self.assertEqual(d['schema'], archive.SCHEMA_V1)
        self.assertIsNone(d['provenance']['code_commit'])
        self.assertEqual(d['provenance']['code_commit_state'],
                         archive.ПРОВЕНАНС_НЕВІДОМИЙ)
        self.assertTrue(d['not_of_the_application_reading_it_now'])

    def test_провенанс_береться_з_ідентичності_випуску_а_не_вигадується(self):
        корінь = Path(__file__).resolve().parents[1]
        p = archive.провенанс(корінь, 'screen03/1.2.0')
        self.assertEqual(p['method_version'], 'screen03/1.2.0')
        self.assertIn(p['code_commit_state'], ('RECORDED', archive.ПРОВЕНАНС_НЕВІДОМИЙ))
        self.assertTrue(p['code_version_is_not_the_method_version'])

    def test_збереження_без_провенансу_не_вдає_що_версія_відома(self):
        d = archive.save(str(self.catalog), 'Ф', 'знімок-1', self.fields)
        self.assertIsNone(d['provenance']['code_commit'])
        self.assertEqual(d['provenance']['code_commit_state'],
                         archive.ПРОВЕНАНС_НЕВІДОМИЙ)


if __name__ == '__main__':
    unittest.main()
