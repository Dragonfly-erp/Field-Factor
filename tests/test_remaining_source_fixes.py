import unittest
from unittest.mock import patch
from app.core.напрями import генотип as G
from app.core.напрями.розрахунок_сівби import Evaluator

class RemainingSources(unittest.TestCase):
    def test_exact_invoice_type_aliases_preserve_identity(self):
        for raw in ('Inv1266 CL CR', 'ІНВ1188 CR', 'Конструктор КЛ Круїзер'):
            identity=G.розібрати(raw)
            card=G.характеристики(identity,'Ріпак озимий')
            self.assertTrue(card['primary_source_read'])
            self.assertEqual(card['genotype_kind'],'HYBRID')
            self.assertTrue(card['provenance']['aliases_for_genotype_kind_only'])
            self.assertIsNone(card['declared_traits'])
        self.assertIn('CR',G.розібрати('Inv1266 CL CR')['name'])
        self.assertEqual(G.розібрати('Inv1266 CL CR/ІНВ1188 CR')['state'],G.БАГАТО)

    def test_no_fuzzy_type_or_other_crop(self):
        for raw,crop in [('Inv1267 CL CR','Ріпак озимий'),('Конструктор','Ріпак озимий'),('Конструктор КЛ','Кукурудза на зерно'),('Круїзер','Ріпак озимий')]:
            self.assertIsNone(G.характеристики(G.розібрати(raw),crop)['genotype_kind'])

    def test_rejected_window_reports_its_cause_without_admitting_horizon(self):
        engine=Evaluator();engine._horizon_cache.clear()
        weather={y:[{'date':f'{y}-01-01','tmean':10}] for y in (2020,2021,2022)}
        def window(crop,rows,*args):
            year=int(rows[0]['date'][:4])
            if year==2020:raise ValueError('G01_WINDOW_CENSORED_BY_DOMAIN')
            return {'year':year,'bounds':[100,110,120,130]}
        with patch.object(engine,'year_window',side_effect=window):
            with self.assertRaisesRegex(ValueError,'G01_WINDOW_CENSORED_BY_DOMAIN'):
                engine.horizon('SOY',weather,'2023-05-10')
        engine._horizon_cache.clear()
        del weather[2020]
        with patch.object(engine,'year_window',side_effect=window):
            with self.assertRaisesRegex(ValueError,'NO_THREE_CONSECUTIVE_COMPLETE_YEARS'):
                engine.horizon('SOY',weather,'2023-05-10')

if __name__=='__main__':unittest.main()
