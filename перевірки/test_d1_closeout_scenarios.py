"""Owner closeout: no invented identities, no averaged scenario branches."""
import unittest
from copy import deepcopy
from app.core.напрями import генотип as G, неповні_умови as P
from перевірки.test_d1_method_amendments import partial_fixture, price

class Closeout(unittest.TestCase):
    def test_compound_is_two_names_never_comparison_identity(self):
        r=G.розібрати('АрхітектАрнольд')
        self.assertEqual(r['state'],G.БАГАТО)
        self.assertEqual(r['names'],['Архітект','Арнольд'])
        self.assertIsNone(G.comparison_identity('АрхітектАрнольд')['comparison_key'])
        for name in r['names']:
            self.assertEqual(G.характеристики(G.розібрати(name),'Ріпак озимий')['genotype_kind'],'HYBRID')
        self.assertEqual(G.розібрати('АрхітектАрнольдX')['state'],G.ОДНА)

    def test_verified_types_and_crop_boundary(self):
        self.assertEqual(G.характеристики(G.розібрати('Ксенон'),'Ріпак озимий')['genotype_kind'],'HYBRID')
        r=G.характеристики(G.розібрати("Насіння жита Пам'ять Худоєрка 1 репродукція (протравлене)"),'Жито озиме')
        self.assertEqual((r['genotype_kind'],r['ploidy']),('OPEN_POLLINATED',2))
        self.assertEqual(G.характеристики(G.розібрати('Ксенон'),'Соя')['state'],'PASSPORT_CROP_MISMATCH')
        self.assertIsNone(G.характеристики(G.розібрати('Круїзер'),'Ріпак озимий')['genotype_kind'])

    def test_fork_values_each_branch_without_a_common_total(self):
        m,n=partial_fixture(rate=55000);before=deepcopy((m,n))
        r=P.evaluate('Кукурудза',m,'past',n,10,price())
        self.assertEqual(r['state'],'CONTEXT_SCENARIOS_DISAGREE')
        self.assertIsNone(r['signed_t_ha_range'])
        self.assertIsNone(r['central_estimate'])
        self.assertTrue(any(c.get('penalty_not_accrued') for c in r['scenarios']))
        valued=[c for c in r['scenarios'] if c.get('signed_t_ha_range')]
        self.assertTrue(valued)
        for c in valued:
            self.assertLessEqual(c['signed_t_ha_range']['max'],0)
            self.assertIsNone(c['conditional_money_valuation']['signed_uah_per_ha'])
        self.assertEqual((m,n),before)

    def test_future_rejects_unapproved_base_and_wrong_crop_price(self):
        m,n=partial_fixture(rate=85000)
        m['future_yield_baseline']={}
        r=P.evaluate('Кукурудза',m,'future',n,10,price())
        self.assertTrue(all('signed_t_ha_range' not in c for c in r['scenarios']))
        r=P.evaluate('Кукурудза',m,'past',n,10,price('Соя'))
        for c in r['scenarios']:
            self.assertTrue(c['conditional_money_valuation']['money_withheld_because'])

    def test_all_admissible_has_display_only_no_penalty(self):
        m,n=partial_fixture(groups=('Слабкий',),rate=57000)
        r=P.evaluate('Кукурудза',m,'past',n,10,price())
        self.assertTrue(r['penalty_not_accrued_in_all_variants'])
        self.assertIsNone(r['loss_percent_range'])
        self.assertIsNone(r['signed_t_ha_range'])


if __name__ == "__main__":
    unittest.main()
