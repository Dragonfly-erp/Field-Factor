"""Source provenance survives the approved passport -> matrix -> field path."""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
import unittest
from app.core.напрями import генотип as G, генотип_поле as F, норма_контекст as C

class SourceProvenance(unittest.TestCase):
    def context(self, text):
        identity = G.розібрати(text)
        context = {'recorded_hybrid': text, 'genotype_identity': identity,
            'genotype_characteristics': G.характеристики(identity, 'Ріпак озимий'),
            'recorded_sowing_date': '2025-08-20', 'row_spacing_cm': 35}
        data = SimpleNamespace(ознаки=lambda f: {'ЄКО': 30}, хімія_плюс=lambda f: {},
            контекст=SimpleNamespace(цілі=lambda: [], добовий={}), сезони_поля=lambda f: [])
        with patch.object(C.КВ, 'відгук_елемента', return_value={'measured': 100, 'critical_level': 100,
                    'extraction_compatibility': {'method_compatible': True}}), \
             patch.object(C.КВ, 'проба_поля', return_value={}), \
             patch.object(C.КВ, 'методи_поля', return_value={}), \
             patch.object(C, 'phase_weather', return_value={'class': None}):
            context['owner_matrix_v2'] = C.build({'field': 'SYNTHETIC', 'crop': 'Ріпак озимий', 'season': 2025}, data, context)
        return context

    def test_primary_record_reaches_both_horizons_without_field_transfer(self):
        context = self.context('PT302')
        out = F.build('Ріпак озимий', context, {'owner_matrix_version': '2026-10-13-v2'}, {})
        for h in ('past', 'future'):
            trace = out[h]['type_rule_trace']
            e = trace['evidence']
            self.assertEqual(e['origin'], 'PRIMARY_PASSPORT')
            p = e['passports'][0]
            self.assertEqual(p['genotype_id'], 'pt302')
            self.assertEqual(p['provenance']['record_id'], 'pt302')
            self.assertRegex(p['provenance']['record_sha256'], r'^[0-9a-f]{64}$')
            self.assertEqual(p['source_read_on'], '2026-10-15')
            self.assertEqual(trace['owner_matrix_version'], '2026-10-13-v2')
            self.assertEqual(trace['after_rule_id'], context['owner_matrix_v2'][h+'_rule_id'])
            self.assertFalse(out[h]['joint_genotype_density_model_available'])
            self.assertIsNone(out[h]['signed_t_ha'])
        out['past']['type_rule_trace']['evidence']['passports'][0]['source_url'] = 'changed'
        self.assertNotEqual(out['future']['type_rule_trace']['evidence']['passports'][0]['source_url'], 'changed')
        self.assertNotEqual(context['genotype_characteristics']['source_url'], 'changed')

    def test_mixture_keeps_each_source_and_ambiguous_identity(self):
        context = self.context('Архітект/Шерпа')
        e = context['owner_matrix_v2']['genotype_type_evidence']
        self.assertEqual(e['origin'], 'ALL_RECORDED_NAMES_SHARE_PRIMARY_TYPE')
        self.assertEqual(e['identity_state'], G.БАГАТО)
        self.assertEqual(len(e['passports']), 2)
        self.assertEqual(len({p['provenance']['record_sha256'] for p in e['passports']}), 2)
        self.assertEqual(context['genotype_identity']['state'], G.БАГАТО)

    def test_partial_mixture_does_not_claim_all_names_verified(self):
        e = self.context('PT302/UNKNOWN')['owner_matrix_v2']['genotype_type_evidence']
        self.assertIsNone(e['origin'])
        self.assertEqual(e['passports'], [])
        self.assertIsNone(e['selected_subtype'])

    def test_recorded_type_is_not_misattributed_to_passport(self):
        context = self.context('гібрид UNKNOWN')
        e = context['owner_matrix_v2']['genotype_type_evidence']
        self.assertEqual(e['origin'], 'RECORDED_TYPE_WORDING')
        self.assertEqual(e['recorded_text'], 'гібрид UNKNOWN')
        self.assertEqual(e['selected_subtype'], 'F1')
        self.assertEqual(e['passports'], [])
        self.assertEqual(context['owner_matrix_v2']['genotype_type_sources'], [])

    def test_content_change_changes_fingerprint_without_claiming_web_archive(self):
        identity = G.розібрати('PT302')
        old = G.характеристики(identity, 'Ріпак озимий')['provenance']
        altered = deepcopy(G.бібліотека())
        altered['genotypes']['pt302']['what_was_actually_read'] += ' amended evidence'
        with patch.object(G, 'бібліотека', return_value=altered):
            new = G.характеристики(identity, 'Ріпак озимий')['provenance']
        self.assertNotEqual(old['record_sha256'], new['record_sha256'])
        self.assertNotEqual(old['library_sha256'], new['library_sha256'])
        self.assertEqual(old['library_version'], new['library_version'])
        self.assertIsNone(old['source_document_sha256'])

    def test_wrong_crop_has_no_usable_passport_or_source_fingerprint(self):
        p = G.характеристики(G.розібрати('PT302'), 'Соя')
        self.assertEqual(p['state'], 'PASSPORT_CROP_MISMATCH')
        self.assertIsNone(p.get('provenance'))
        self.assertFalse(p.get('primary_source_read'))

    def test_declared_traits_reach_both_horizons_without_scouting_or_new_yield(self):
        context = self.context('Архітект')
        out = F.build('Ріпак озимий', context, {}, {})
        for horizon in ('past', 'future'):
            p = out[horizon]['passport_evidence']
            traits = p['declared_traits']
            self.assertEqual(len(traits['values']), 6)
            self.assertFalse(traits['is_field_observation'])
            self.assertFalse(traits['establishes_historical_pre_sowing_knowledge'])
            self.assertEqual(traits['effect_role'], 'CONTEXT_ONLY_NO_APPROVED_NUMERIC_COEFFICIENT')
            self.assertRegex(traits['source_snapshot_sha256'], r'^[0-9a-f]{64}$')
            self.assertIsNone(out[horizon]['signed_t_ha'])
        out['past']['passport_evidence']['declared_traits']['values'][0]['value'] = 'mutated'
        self.assertNotEqual(out['future']['passport_evidence']['declared_traits']['values'][0]['value'], 'mutated')
        self.assertNotEqual(G.характеристики(G.розібрати('Архітект'))['declared_traits']['values'][0]['value'], 'mutated')

    def test_type_only_alias_or_unread_source_cannot_supply_other_traits(self):
        library = deepcopy(G.бібліотека())
        sample = library['genotypes']['архітект']['declared_traits']
        library['genotypes']['inv1266']['declared_traits'] = sample
        library['genotypes']['архітект']['primary_source_read'] = False
        with patch.object(G, 'бібліотека', return_value=library):
            for name in ('ІНВ1266', 'Архітект'):
                self.assertIsNone(G.характеристики(G.розібрати(name), 'Ріпак озимий')['declared_traits'])
        self.assertIsNone(G.характеристики(G.розібрати('Архітект/Шерпа'), 'Ріпак озимий').get('declared_traits'))

    def test_missing_snapshot_is_not_a_fake_source_hash(self):
        traits = G.характеристики(G.розібрати('PT302'), 'Ріпак озимий')['declared_traits']
        self.assertIsNone(traits['source_snapshot_sha256'])
        self.assertRegex(traits['record_sha256'], r'^[0-9a-f]{64}$')
        self.assertIn('404', traits['retrieval_note'])

if __name__ == '__main__':
    unittest.main()
