"""Missing inputs must be explained before dependent context; horizons stay separate."""
import unittest
from app.core.напрями import норма_відгук as R, гібрид_d1 as D, наука as N

class AbsenceReasons(unittest.TestCase):
    def matrix(self, record=None, **axes):
        context={'owner_matrix_v2':dict(matrix_crop='Кукурудза',
                 past_missing_reason='Не встановлено: група поля',
                 future_missing_reason='Не встановлено: група поля', **axes)}
        sign={'actual_yield_t_ha':6,'season':2025}
        expert=R.оцінити('Кукурудза',context,record,sign,{})
        return D.дві_на_дві({'subtype':N.ГУСТОТА},sign,context,{},{},{},експертний=expert)

    def test_missing_record_is_first_reason_in_both_horizons(self):
        m=self.matrix()
        for horizon in ('past','future'):
            cell=m[horizon][D.ЗОВНІШНІЙ]
            self.assertIn('Норму висіву не записано',cell['why_absent'])
            self.assertIsNone(cell['signed_t_ha'])
            self.assertEqual(cell['owner_context_missing_reason'],'Не встановлено: група поля')

    def test_unreadable_unit_is_not_a_context_or_missing_record(self):
        m=self.matrix({'value':70,'unit_class':'UNKNOWN'})
        for horizon in ('past','future'):
            self.assertIn('Одиницю',m[horizon][D.ЗОВНІШНІЙ]['why_absent'])

    def test_future_reason_uses_its_own_assessment(self):
        m=self.matrix({'value':40,'unit_class':N.ТИС_НАСІНИН_ГА},
                      past_rule_id='D1-M-D-VERY_WEAK',future_rule_id='D1-M-T-VERY_WEAK')
        cell=m['future'][D.ЗОВНІШНІЙ]
        self.assertEqual(cell['owner_expert_assessment']['state'],'OWNER_LOW_RESPONSE_ESTIMATED')
        self.assertEqual(cell['owner_expert_assessment']['response_extension']['decision'],'DEC-050')
        self.assertTrue(cell['why_absent'])  # still no independent future yield baseline
        self.assertNotIn('OUTSIDE_',cell['why_absent'])
        self.assertIsNone(cell['signed_t_ha'])

    def test_context_reason_is_kept_when_it_is_the_blocker(self):
        m=self.matrix({'value':70,'unit_class':N.ТИС_НАСІНИН_ГА})
        for horizon in ('past','future'):
            self.assertEqual(m[horizon][D.ЗОВНІШНІЙ]['why_absent'],'Не встановлено: група поля')

    def test_seed_resource_names_missing_record_before_missing_context(self):
        for rule in (None,'D1-M-T-MEDIUM'):
            ctx={'owner_matrix_v2':{'past_rule_id':rule,'past_missing_reason':'Не встановлено: група поля'}}
            for record,words in ((None,'Норму висіву не записано'),
                                 ({'value':70,'unit_class':'UNKNOWN'},'Одиницю')):
                count=R._кількість_v2('Кукурудза',record)
                r=R.ресурсна_втрата_v2('Кукурудза',ctx,count,record)
                self.assertIn(words,r['why_absent'])
                self.assertIsNone(r['loss_uah_ha'])
                if rule:self.assertEqual(r['upper_bound_seeds_ha'],65000)

if __name__=='__main__':unittest.main()
