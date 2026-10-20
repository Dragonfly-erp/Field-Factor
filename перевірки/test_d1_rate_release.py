import copy
import hashlib
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.core.напрями import уточнення_норми as U, оголошена_практика as OP, api
from app.core.напрями.дані import Дані
from types import SimpleNamespace


class RateClarifications(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.base = self.root / '_АІК_база' / 'проміжне'
        self.base.mkdir(parents=True)
        self.registry = self.base / 'fields_all.json'
        self.registry.write_text('[{"field_id":"F1"},{"field_id":"F2"}]', encoding='utf-8')
        (self.root / 'Farm').mkdir()
        # Поля господарства — теки картотеки; спільна база належить йому (B1).
        for field in ('F1', 'F2'):
            (self.root / 'Farm' / field).mkdir()
        self.row = {'field_id': 'F1', 'рік': 2022, 'культура': 'Кукурудза',
                    'норма_висіву': '77 мішків', 'одиниця': '', 'N_кг_га': 90}
        self.operation = self.base / 'agronomy.json'
        self.operation.write_text(json.dumps([self.row], ensure_ascii=False), encoding='utf-8')
        self.original_bytes = self.operation.read_bytes()
        self.request = {'action': 'save', 'value': 77, 'unit': 'тис. насінин/га',
                        'source_locator': 'Journal 2022, row 8, unit correction',
                        'author': 'Agronomist', 'expected_revision': None,
                        'source_operation_sha256': U.fingerprint(self.row)}

    def save(self, **changes):
        return U.write(self.root, 'Farm', 'F1', 'Кукурудза', 2022, self.row,
                       dict(self.request, **changes))

    def carrier(self):
        return OP.прочитати(self.root, 'Farm')[0]

    def test_save_read_apply_and_original_bytes(self):
        record = self.save()
        saved = self.carrier()
        result = U.apply(self.row, saved[U.KEY], 'F1', 'Кукурудза', 2022)
        self.assertEqual((result['норма_висіву'], result['одиниця']), (77, 'тис. насінин/га'))
        self.assertEqual(result['N_кг_га'], 90)
        self.assertEqual(self.operation.read_bytes(), self.original_bytes)
        self.assertEqual(saved[U.KEY][0]['source_locator'], self.request['source_locator'])
        self.assertEqual(saved[U.KEY][0]['revision'], record['revision'])

    def test_same_source_on_another_field_crop_season_is_not_inherited(self):
        self.save()
        for field, crop, season in [('F2', 'Кукурудза', 2022), ('F1', 'Соняшник', 2022), ('F1', 'Кукурудза', 2023)]:
            self.assertEqual(U.apply(self.row, self.carrier()[U.KEY], field, crop, season), self.row)
        self.assertEqual(OP.прочитати(self.root, 'OtherFarm')[0], {})

    def test_changed_import_requires_reconfirmation(self):
        self.save()
        changed = dict(self.row, норма_висіву=80)
        self.assertEqual(U.apply(changed, self.carrier()[U.KEY], 'F1', 'Кукурудза', 2022), changed)
        self.assertEqual(U.describe(changed, self.carrier()[U.KEY], 'F1', 'Кукурудза', 2022)['state'], 'SOURCE_CHANGED_RECHECK_REQUIRED')

    def test_stale_revision_cannot_overwrite(self):
        self.save()
        before = copy.deepcopy(self.carrier())
        with self.assertRaises(ValueError):
            self.save(value=75)
        self.assertEqual(self.carrier(), before)

    def test_restore_preserves_both_revisions(self):
        first = self.save()
        self.save(action='restore', expected_revision=first['revision'])
        history = self.carrier()[U.KEY]
        self.assertEqual(len(history), 2)
        self.assertEqual(U.apply(self.row, history, 'F1', 'Кукурудза', 2022), self.row)
        self.assertEqual(history[-1]['supersedes_revision'], first['revision'])

    def test_bad_values_unknown_units_and_missing_provenance_never_write(self):
        for change in [{'value': n} for n in (0, -1, None, True, math.nan, math.inf)] + [
                {'unit': 'мішки'}, {'author': ''}, {'source_locator': ' '},
                {'source_operation_sha256': 'old'}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.save(**change)
        self.assertEqual(self.carrier(), {})

    def test_foreign_registry_and_invalid_carrier_are_not_overwritten(self):
        self.save()
        target = self.root / 'Farm/_АІК_звіт/практика' / OP.ІМʼЯ_ФАЙЛУ
        before = target.read_bytes()
        self.registry.write_text('[]', encoding='utf-8')
        with self.assertRaises(ValueError):
            self.save()
        self.assertEqual(target.read_bytes(), before)

    def test_existing_permissions_prices_and_assumptions_preserved(self):
        self.save()
        target = self.root / 'Farm/_АІК_звіт/практика' / OP.ІМʼЯ_ФАЙЛУ
        data = json.loads(target.read_text(encoding='utf-8'))
        data['conditional_genotype_scenarios'] = [{'opaque': 'keep'}]
        data['modelled_seed_weights'] = {'opaque': 'keep'}
        data['seed_price_records'] = [{'opaque': 'keep'}]
        target.write_text(json.dumps(data), encoding='utf-8')
        self.save(value=75, expected_revision=data[U.KEY][0]['revision'])
        current = json.loads(target.read_text(encoding='utf-8'))
        for key in ('conditional_genotype_scenarios', 'modelled_seed_weights', 'seed_price_records', 'provenance'):
            self.assertEqual(current[key], data[key])

    def test_data_consumer_uses_correction_without_altering_journal(self):
        self.save()
        context = SimpleNamespace(ознаки_сезонів={('F1', 2022): {'crop': 'Кукурудза'}})
        data = Дані(context, журнал={('F1', 2022): self.row}, практика=self.carrier())
        self.assertEqual(data.операція('F1', 2022)['одиниця'], 'тис. насінин/га')
        self.assertEqual(data.журнал[('F1', 2022)], self.row)

    def test_api_save_and_cache_invalidation_are_farm_scoped(self):
        payload = {'є': True, 'поле': 'F1', 'екран_03': {'seasons': [{'season': 2022, 'crop': 'Кукурудза'}]}}
        request = {'господарство': 'Farm', 'поле': 'F1', 'сезон': 2022, 'культура': 'Кукурудза', 'clarification': self.request}
        with patch.object(api, 'поле', return_value=payload), patch.object(api, 'скинути_кеш', return_value={}) as clear:
            result = api.уточнити_норму(str(self.root), request)
            self.assertTrue(result['гаразд'], result)
            clear.assert_called_once_with(str(self.root), 'Farm')
            clear.reset_mock()
            result = api.уточнити_норму(str(self.root), dict(request, сезон=2023))
            self.assertFalse(result['гаразд'])
            clear.assert_not_called()

    def test_api_rejects_unknown_field_and_injected_facts(self):
        with patch.object(api, 'поле', return_value={'є': False, 'чому': 'Unknown field'}):
            request = {'господарство': 'Farm', 'поле': 'F2', 'сезон': 2022, 'культура': 'Кукурудза', 'clarification': self.request}
            self.assertFalse(api.уточнити_норму(str(self.root), request)['гаразд'])
        with self.assertRaises(ValueError):
            self.save(yield_t_ha=99)
        self.assertEqual(self.carrier(), {})

    def test_unsafe_farm_path_is_rejected(self):
        with self.assertRaises(ValueError):
            U.write(self.root, '../escape', 'F1', 'Кукурудза', 2022, self.row, self.request)
        # A junction may point into another farm while staying inside the root.
        with patch.object(Path, 'lstat', return_value=SimpleNamespace(st_file_attributes=0x400, st_mode=0o040755)):
            with self.assertRaises(ValueError):
                U._safe(self.root, self.root / 'Farm' / 'carrier.json')

    def test_real_evaluator_publishes_scope_and_correction_contract(self):
        from перевірки.test_напрями_екрана_03 import дані, ЦІЛЬ
        from app.core.напрями import оцінювачі as E
        result = E.гібрид(ЦІЛЬ, дані()).як_словник()['component_assessments']
        self.assertEqual(result['product_scope']['active_components'], ['SEEDING_DENSITY'])
        self.assertEqual(result['rate_clarification']['state'], 'ORIGINAL_OPERATION')
        self.assertEqual(result['rate_clarification']['allowed_units'], list(U.UNITS))
        self.assertIn('genotype_bipolar_2x2', result)  # preserved, deferred evidence

    def test_stale_pair_form_cannot_silently_switch_recorded_a(self):
        payload = {'є': True, 'поле': 'F1', 'знімок': 'same-source-snapshot',
                   'екран_03': {'seasons': [{'season': 2022, 'crop': 'Кукурудза',
                    'directions': [{'direction_key': 'hybrid', 'component_assessments': {
                        'rate_clarification': {'revision': 'new-correction'}}}]}]}}
        request = {'господарство': 'Farm', 'поле': 'F1', 'сезон': 2022,
                   'культура': 'Кукурудза', 'rate_revision': None}
        with patch.object(api, 'поле', return_value=payload):
            result = api.порівняння_норми(str(self.root), request)
        self.assertEqual(result['стан'], 'RATE_CLARIFICATION_CHANGED')
        self.assertFalse(result['є'])


if __name__ == '__main__':
    unittest.main()
