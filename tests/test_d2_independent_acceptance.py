"""Regression cases from independent acceptance; all data are synthetic."""
import datetime as dt
import importlib.util
import json
from pathlib import Path
import unittest
from перевірки import d2_legacy_fixture


def setUpModule():
    global _legacy_state
    _legacy_state = d2_legacy_fixture.install()


def tearDownModule():
    d2_legacy_fixture.restore(_legacy_state)
from app.core.напрями import клієнт_сівби as client
from app.core.напрями import оцінювачі as evals
from app.core.напрями import присуд_сівби as j
from app.core.напрями import контраст_сівби as contrasts
from app.core.напрями import профіль_сівби as profiles
from app.core.напрями import зведення_сівби as assembly

ROOT=Path(__file__).resolve().parents[1]
def helper(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'перевірки'/name)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module
E=helper('test_подія_сівби.py')
G=helper('test_ворота_сівби.py')
J=helper('test_зведення_сівби.py')

class IndependentD2(unittest.TestCase):
    def test_public_boundary_drops_legacy_and_unlisted_siblings(self):
        data=E._дані([E._рядок()],[E._журнал()])
        raw=evals.сівба({'field':E.ПОЛЕ,'crop':G.КУЛЬТУРА,'season':2025},data).як_словник()
        raw['leaked_sibling']={'recommended_date':'2026-10-20'}
        raw['missing_model_reasons']=['recommended_date=2026-10-20']
        raw['component_assessments']['candidate_windows']=['2026-09-01']
        public=client.напрям(raw)
        text=json.dumps(public)
        for key in ('recommended_date','candidate_windows','d2_sowing_event','source_row_in_snapshot','reconstructed_date','sourced_sowing_windows','action.adjust_sowing_date'):
            self.assertNotIn(key,text)
        self.assertEqual(public['possible_actions'],[])
        self.assertTrue(public['missing_model_reasons'],'The shared named-absence contract must survive serialization')
        # Screen 03's shared producer aggregates reason objects using .get().
        for reason in public['missing_model_reasons']:
            self.assertIsInstance(reason,dict)
            self.assertTrue(reason.get('reason'))
            self.assertTrue(reason.get('what_is_missing'))
        self.assertEqual(public['component_assessments']['d2_client_projection']['sowing_date']['factual_single_day'],'2024-09-20')
    def test_other_directions_are_not_changed(self):
        d={'direction_key':'hybrid','canonical_money':42}
        self.assertIs(client.напрям(d),d)
    def test_latest_completed_precedes_date_availability(self):
        data=E._дані([E._рядок(рік=2024),E._рядок(рік=2025),E._рядок(рік=2026,урожай=None,збирання=None)],[E._журнал(рік=2024,дата='2023-09-20')])
        p=client.актуальне(E.ПОЛЕ,data,[])['projection']
        self.assertEqual(p['context']['harvest_season'],2025)
        self.assertFalse(p['sowing_date']['factual_sowing_date_is_available'])
        self.assertNotIn('factual_single_day',p['sowing_date'])
    def test_no_completed_event_has_four_explicit_null_cells(self):
        data=E._дані([E._рядок(рік=2026,урожай=None,збирання=None)])
        p=client.актуальне(E.ПОЛЕ,data,[])
        self.assertEqual(p['selection_state'],'NO_TERMINAL_EVENT_FOR_FIELD')
        self.assertTrue(p['privacy']['passed'])
        self.assertEqual(len(p['projection']['cells']),4)
        for c in p['projection']['cells'].values():
            self.assertIsNone(c['value_t_ha']);self.assertIsNone(c['value_uah_per_ha'])
    def test_interval_is_not_a_day_and_winter_years_stay_separate(self):
        data=E._дані([E._рядок()],[E._журнал(у_джерелі='2024-09-18–2024-09-22')])
        p=client.актуальне(E.ПОЛЕ,data,[])['projection']
        self.assertNotIn('factual_single_day',p['sowing_date'])
        self.assertEqual(p['sowing_date']['factual_interval'],{'from':'2024-09-18','to':'2024-09-22'})
        self.assertEqual(p['context']['sowing_year'],2024)
        self.assertEqual(p['context']['harvest_season'],2025)
    def test_signed_wrong_version_is_rejected_without_explicit_profile(self):
        with G.підписано(('J',),профіль=dict(G.ПРОФІЛЬ,version='other')):
            self.assertFalse(profiles.дозвіл(G.КУЛЬТУРА,'J')['allowed'])
    def test_j_uses_actual_sowing_year_and_excludes_that_year_from_history(self):
        result=j.присуд(G.КУЛЬТУРА,'2024-09-20',J.ряд([2022,2023,2024]),[2022,2023,2024],параметри=J.ЗИМОВІ_ПАРАМЕТРИ,статус='SYNTHETIC')
        self.assertEqual(result['boundaries']['target_year'],2024)
        self.assertEqual(result['boundaries']['horizon_years'],[2022,2023])
        self.assertIn('2024-09-20',result['boundaries']['zone_by_day'])
    def test_acceptable_has_no_automatic_penalty_and_out_of_support_is_unknown(self):
        b={'state':j.МЕЖІ_ВСТАНОВЛЕНО,'zone_by_day':{'2024-09-20':j.ДОПУСТИМО}}
        self.assertEqual(j.клас('2024-09-20',b)['penalty_flag'],'NO')
        self.assertEqual(j.клас('2024-11-20',b)['class'],'UNKNOWN')
    def test_thermal_runs_must_be_consecutive_calendar_days(self):
        days={dt.date(2023,9,n):2 for n in (10,12,14)}
        self.assertIsNone(j._кінець_осені(days,2023,{'mean_below_c':5,'consecutive_days':3,'after_doy':250}))
        self.assertIsNone(j._перетин_ярий(days,2023,1,3))
    def test_spring_search_is_within_declared_candidate_frame(self):
        days={dt.date(2023,1,n):15 for n in (1,2,3)}
        self.assertIsNone(j._перетин_ярий(days,2023,10,3,{'from_month_day':'03-01','to_month_day':'05-31'}))
    def test_association_pool_cannot_open_s_or_f(self):
        contour={'origin':'LOCAL','evidence_class':'ASSOCIATION_ONLY'}
        with G.підписано(('S','F')):
            for result in (contrasts.умовний_контраст(G.контраст(contour=contour)),contrasts.умовне_майбутнє(G.майбутнє(contour=contour))):
                self.assertIsNone(result['delta_y_t_ha'])
                self.assertEqual(result['state'],'EVIDENCE_DOES_NOT_SUPPORT_A_NUMERIC_CONTRAST')
    def test_future_base_and_scenario_cannot_see_later_information(self):
        with G.підписано(('F',)):
            b=G.база_f();b['as_of']='2026-01-15'
            self.assertEqual(contrasts.умовне_майбутнє(G.майбутнє(future_base=b))['state'],'FUTURE_BASE_NOT_AVAILABLE_AT_DECISION')
            f=G.майбутнє();f['scenarios'][0]['weather_year']=2024
            self.assertEqual(contrasts.умовне_майбутнє(f)['state'],'SCENARIO_YEAR_NOT_COMPLETED_BEFORE_DECISION')
    def test_future_does_not_require_historical_day(self):
        with G.підписано(('F',)):
            f=G.майбутнє();f['context']['sowing_event_id']='SYNTH-CONDITIONAL-DECISION'
            result=contrasts.умовне_майбутнє(f)
            self.assertAlmostEqual(result['delta_y_t_ha'],0.28)
    def test_negative_response_and_negative_year_base_are_rejected(self):
        with G.підписано(('F',)):
            f=G.майбутнє();f['scenarios'][0]['q_policy0']=-1
            self.assertIsNone(contrasts.умовне_майбутнє(f)['delta_y_t_ha'])
            f=G.майбутнє();f['future_base']['per_year'][2022]=-7
            self.assertIsNone(contrasts.умовне_майбутнє(f)['delta_y_t_ha'])
    def test_external_negative_remains_eligible(self):
        with G.підписано(('S',)):
            c=G.контраст(contour={'origin':'EXTERNAL','evidence_class':'CONTROLLED_SYNTHETIC_CONTRAST'})
            self.assertLess(contrasts.умовний_контраст(c)['delta_y_t_ha'],0)
    def test_approval_alone_does_not_connect_production_cells(self):
        with G.підписано(('J','S','F')):
            data=E._дані([E._рядок()],[E._журнал()])
            p=assembly.зведення({'field':E.ПОЛЕ,'crop':G.КУЛЬТУРА,'season':2025},data)['projection']
            self.assertEqual(p['J']['class'],'UNKNOWN')
            for cell in p['cells'].values():
                self.assertIsNone(cell['value_t_ha'])
                self.assertIn('CONTRAST_EVALUATOR_NOT_CONNECTED',cell['blockers'])
            self.assertNotIn('NO_FACTUAL_SOWING_DATE',p['cells']['F_local']['blockers'])
            self.assertNotIn('EXTERNAL_HISTORICAL_PLUS_IS_NOT_ALLOWED_IN_V1',p['cells']['S_external']['blockers'])


if __name__ == "__main__":
    unittest.main()
