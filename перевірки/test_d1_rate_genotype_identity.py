"""Rate comparisons share the existing exact genotype identity policy."""
import unittest

from app.core.напрями import гібрид_d1 as D, порівняння_норми as P
from перевірки.d1_контекст_норми import fixture, rate


class RateGenotypeIdentity(unittest.TestCase):
    def context(self, target, peer):
        result = fixture()
        result['recorded_hybrid'] = target
        for row in result['peers']:
            row['hybrid'] = peer
        return result

    def test_treatment_and_invoice_words_do_not_drop_numeric_rate_contrast(self):
        baseline = rate(self.context('P9074', 'P9074'))
        for name in ('P9074 LMG', 'Насіння гібриду кукурудзи P9074 LMG'):
            with self.subTest(name=name):
                ctx = self.context('P9074', name)
                actual = rate(ctx)
                self.assertEqual(actual['status'], D.ОЦІНЕНО_ЧИСЛОМ)
                self.assertEqual(actual['ratio_alternative_over_recorded'],
                                 baseline['ratio_alternative_over_recorded'])
                self.assertEqual(actual['strength'], 'LOW')
                quality = P._peer_quality(ctx['peers'][0], ctx)
                self.assertIn('GENOTYPE', quality['matches'])
                self.assertNotIn('GENOTYPE', quality['conflicts'])

    def test_primary_verified_alias_uses_same_identity_in_both_consumers(self):
        ctx = self.context('Арнольд', 'ЛГ Арнольд')
        self.assertEqual(rate(ctx)['status'], D.ОЦІНЕНО_ЧИСЛОМ)
        self.assertIn('GENOTYPE', P._peer_quality(ctx['peers'][0], ctx)['matches'])

    def test_different_names_suffixes_and_unverified_aliases_stay_distinct(self):
        for target, peer in (('PT302', 'PT305'), ('PT302', 'PT302 CL'),
                             ('P9074', 'П9074')):
            with self.subTest(target=target, peer=peer):
                ctx = self.context(target, peer)
                actual = rate(ctx)
                self.assertEqual(actual['status'], D.НЕ_ОЦІНЕНО_СКЛАДОВА)
                self.assertEqual(actual['matched_context_peer_count'], 0)
                self.assertIn('GENOTYPE', P._peer_quality(ctx['peers'][0], ctx)['conflicts'])

    def test_unknown_and_mixed_names_never_become_proven_matches(self):
        for target, peer in (('P9074', None),
                             ('Архітект/Шерпа', 'Архітект/Шерпа'),
                             ('Архітект', 'Архітект/Шерпа')):
            with self.subTest(target=target, peer=peer):
                ctx = self.context(target, peer)
                actual = rate(ctx)
                self.assertEqual(actual['status'], D.НЕ_ОЦІНЕНО_СКЛАДОВА)
                self.assertIsNone(actual.get('ratio_alternative_over_recorded'))
                quality = P._peer_quality(ctx['peers'][0], ctx)
                self.assertIn('GENOTYPE', quality['unknown'])
                self.assertNotIn('GENOTYPE', quality['matches'])


    def test_two_unrecorded_names_keep_low_association_without_identity_match(self):
        for name in (None, ''):
            ctx = self.context(name, name)
            actual = rate(ctx)
            self.assertEqual(actual['status'], D.ОЦІНЕНО_ЧИСЛОМ)
            self.assertEqual(actual['strength'], 'LOW')
            quality = P._peer_quality(ctx['peers'][0], ctx)
            self.assertIn('GENOTYPE', quality['unknown'])
            self.assertNotIn('GENOTYPE', quality['matches'])


if __name__ == '__main__':
    unittest.main()
