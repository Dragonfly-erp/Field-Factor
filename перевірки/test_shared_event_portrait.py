"""R2.2 shared context and descriptive history, controlled synthetic Y0 records."""
import copy
import json
import runpy
from pathlib import Path
import unittest
from перевірки import test_подія_сівби as fixture
from app.core.напрями import контекст_події as shared
from app.core.напрями import портрет_поля as portrait


class SharedEventTests(unittest.TestCase):
    def test_visual_navigation_examples_match_current_selector_and_portrait(self):
        root=Path(__file__).resolve().parents[1]
        content=json.loads((root/'tests/fixtures/d2_r2_3_visual_contract.json').read_text('utf8'))
        builder=runpy.run_path(str(root/'tests/build_d2_visual_navigation.py'))['navigation_examples']
        self.assertEqual(content['navigation_examples'],builder(content['four_computed_readings']))

    def data(self, latest=None, rows=None, journals=None):
        return fixture._дані(rows or [fixture._рядок(), latest or fixture._рядок(
            рік=2026, збирання='2026-07-20')], journals or [])

    def test_latest_before_date_rate_price_and_y4(self):
        data=self.data(journals=[fixture._журнал()])
        selection=shared.select(fixture.ПОЛЕ,data)
        self.assertEqual(selection['context']['harvest_season'],2026)
        self.assertEqual(selection['context']['selection_state'],'SELECTED')
        self.assertIsNone(selection['context']['sowing_year'])
        bindings=shared.bind(selection,[{'crop':'Пшениця озима','season':2025}])
        latest=next(b for b in bindings if b['event']['harvest_season']==2026)
        self.assertIsNone(latest['season_index'])
        self.assertEqual(latest['state'],'EVENT_RESULT_NOT_AVAILABLE')

    def test_unfinished_does_not_displace_completed(self):
        selection=shared.select(fixture.ПОЛЕ,self.data(latest=fixture._рядок(
            рік=2026,урожай=None,збирання=None)))
        self.assertEqual(selection['context']['harvest_season'],2025)

    def test_documented_failure_is_selected_and_counted(self):
        data=self.data(latest=fixture._рядок(рік=2026,урожай=0,
            збирання='2026-07-20',documented_failure=True))
        selection=shared.select(fixture.ПОЛЕ,data)
        self.assertEqual(selection['context']['harvest_season'],2026)
        self.assertNotEqual(selection['context']['event_role'],'TERMINAL_COMPLETED')
        self.assertEqual(portrait.build(fixture.ПОЛЕ,data,selection,[])['terminal_event_count'],2)

    def test_unconfirmed_zero_does_not_become_completed(self):
        selection=shared.select(fixture.ПОЛЕ,self.data(latest=fixture._рядок(
            рік=2026,урожай=0,збирання=None)))
        self.assertEqual(selection['context']['harvest_season'],2025)

    def test_explicit_old_event_and_invalid_address_do_not_fallback(self):
        data=self.data()
        original=shared.select(fixture.ПОЛЕ,data)
        old=next(e for e in original['events'] if e['harvest_season']==2025)
        selected=shared.select(fixture.ПОЛЕ,data,old)
        self.assertEqual(selected['context']['harvest_season'],2025)
        self.assertEqual(selected['context']['selection_mode'],'EXPLICIT_EVENT')
        for invalid in ({'harvest_season':2025},dict(old,production_event_id='absent'),dict(old,farm_id='foreign')):
            out=shared.select(fixture.ПОЛЕ,data,invalid)
            self.assertEqual(out['context']['selection_state'],'INVALID_SELECTED_EVENT')
            self.assertNotIn('production_event_id',out['context'])

    def test_ambiguous_same_year_has_no_auto_crop_guess(self):
        data=self.data(rows=[fixture._рядок(рік=2026,збирання=None),
                            fixture._рядок(рік=2026,культура='Соя',збирання=None)])
        out=shared.select(fixture.ПОЛЕ,data)
        self.assertNotEqual(out['context']['selection_state'],'SELECTED')

    def test_duplicate_event_grain_has_no_d1_binding(self):
        data=self.data(rows=[fixture._рядок(рік=2026),fixture._рядок(рік=2026)])
        out=shared.select(fixture.ПОЛЕ,data)
        self.assertEqual(out['events'],[])
        self.assertGreater(out['unresolved_terminal_events'],0)
        self.assertEqual(out['unresolved_reason'],'EVENT_GRAIN_NOT_SUPPORTED_BY_D1')
        history=portrait.build(fixture.ПОЛЕ,data,out,[])
        self.assertEqual(history['harvest_seasons_present'],[2026])

    def test_winter_sowing_year_is_separate(self):
        data=self.data(journals=[fixture._журнал(рік=2026,дата='2025-09-20')])
        out=shared.select(fixture.ПОЛЕ,data)
        self.assertEqual((out['context']['harvest_season'],out['context']['sowing_year']),(2026,2025))

    def test_binding_preserves_ready_d1_y4_bytes(self):
        selection=shared.select(fixture.ПОЛЕ,self.data())
        ready=[{'crop':'Пшениця озима','season':2026,'directions':[{'direction_key':'hybrid','number':123}],'signed_yield':{'value':7}}]
        before=copy.deepcopy(ready)
        binding=shared.bind(selection,ready)
        self.assertEqual(before,ready)
        self.assertEqual(binding[0]['season_index'],0)

    def test_C06_different_computed_evidence_windows_keep_one_target_and_own_methods(self):
        from app.core.напрями import норма_контекст as d1, гібрид_d1
        from app.core.напрями import профіль_сівби as profiles
        from app.core.напрями.розрахунок_сівби import Evaluator
        crop='Соя'
        data=self.data(rows=[fixture._рядок(рік=y,культура=crop,урожай=value,
            збирання=f'{y}-10-01') for y,value in ((2014,40),(2016,60),(2017,80),(2018,1000))],
            journals=[fixture._журнал(рік=2017,культура=crop,дата='2017-05-01')])
        target={'field':fixture.ПОЛЕ,'crop':crop,'season':2017}
        baseline=d1.future_yield_baseline(target,data)
        weather_source=json.loads((Path(__file__).parent/'fixtures/d2_r2_3/synthetic_weather.json').read_text('utf8'))
        self.assertTrue(weather_source['synthetic'])
        horizon=Evaluator().horizon('SOY',{int(y):rows for y,rows in weather_source['years'].items()},'2017-05-01','MEDIUM')
        self.assertEqual(baseline['source_seasons'],[2014,2016,2017])
        self.assertEqual(baseline['yield_t_ha'],6)
        self.assertTrue(all(y<2017 for y in horizon['years']))
        self.assertNotEqual(baseline['source_seasons'],horizon['years'])
        ready=[{'crop':crop,'season':2017,'directions':[
            {'direction_key':'hybrid','method_version':гібрид_d1.ВЕРСІЯ,'future_yield_baseline':baseline},
            {'direction_key':'sowing','method_version':profiles.COMPOSITION_VERSION,'weather_horizon':horizon}]}]
        before=copy.deepcopy(ready)
        catalog=shared.select(fixture.ПОЛЕ,data)
        selected=shared.select(fixture.ПОЛЕ,data,next(e for e in catalog['events'] if e['harvest_season']==2017))
        bound=next(b for b in shared.bind(selected,ready) if b['event']['production_event_id']==selected['context']['production_event_id'])
        self.assertEqual(bound['season_index'],0)
        self.assertEqual(ready,before,'Shared event binding cannot align or recalculate the independent evidence windows')
        self.assertNotEqual(ready[0]['directions'][0]['method_version'],ready[0]['directions'][1]['method_version'])

    def test_portrait_scope_does_not_follow_old_selection(self):
        data=self.data()
        selection=shared.select(fixture.ПОЛЕ,data)
        old=next(e for e in selection['events'] if e['harvest_season']==2025)
        past=shared.select(fixture.ПОЛЕ,data,old)
        a=portrait.build(fixture.ПОЛЕ,data,selection,[])
        b=portrait.build(fixture.ПОЛЕ,data,past,[])
        self.assertEqual(a,b)
        self.assertEqual(a['harvest_seasons_present'],[2025,2026])
        self.assertEqual(a['assessed_event_count'],0)
        self.assertIsNone(a['groups'][0]['j_recurrence']['OUTSIDE']['fraction_of_assessed'])
        self.assertIsNone(a['new_historical_money_total'])

    def test_portrait_rate_units_separate_and_counts_have_denominators(self):
        data=self.data(journals=[fixture._журнал(рік=2025,норма_висіву=100,одиниця='кг/га'),
                                fixture._журнал(рік=2026,норма_висіву=500,одиниця='тис/га')])
        selection=shared.select(fixture.ПОЛЕ,data)
        seasons=[{'crop':'Пшениця озима','season':2025,'directions':[{'direction_key':'sowing',
            'component_assessments':{'d2_client_projection':{'J':{'class':'OUTSIDE'}}}}]}]
        out=portrait.build(fixture.ПОЛЕ,data,selection,seasons)
        group=out['groups'][0]
        self.assertEqual(len(group['rates']),2)
        self.assertTrue(all(r['one_observation'] for r in group['rates']))
        self.assertEqual(group['j_recurrence']['OUTSIDE'],{'count':1,'assessed_events':1,'terminal_events':2,'fraction_of_assessed':1.})

    def test_six_event_coverage_and_one_deviation_do_not_become_a_global_verdict(self):
        years=range(2021,2027)
        data=self.data(rows=[fixture._рядок(рік=y,збирання=str(y)+'-07-20') for y in years],
            journals=[fixture._журнал(рік=y,дата=str(y-1)+'-09-20',норма_висіву=n,одиниця='кг/га')
                      for y,n in zip(range(2021,2025),(2,4,6,4))])
        selection=shared.select(fixture.ПОЛЕ,data)
        seasons=[{'crop':'Пшениця озима','season':y,'directions':[{'direction_key':'sowing',
            'component_assessments':{'d2_client_projection':{'J':{'class':'OUTSIDE' if y==2021 else 'CORE'},
                'cells':{'S_external':{'value_uah_per_ha':999999},'F_external':{'value_uah_per_ha':999999}}}}}]} for y in range(2021,2026)]
        out=portrait.build(fixture.ПОЛЕ,data,selection,seasons);g=out['groups'][0]
        self.assertEqual((g['date_known'],g['terminal_events']),(4,6))
        self.assertEqual(g['j_recurrence']['OUTSIDE'],{'count':1,'assessed_events':5,'terminal_events':6,'fraction_of_assessed':.2})
        self.assertEqual((g['rates'][0]['n'],g['rates'][0]['median'],g['rates'][0]['min'],g['rates'][0]['max']),(4,4,2,6))
        self.assertIsNone(out['new_historical_money_total'])
        self.assertNotIn('999999',str(out))

    def test_no_terminal_event_is_not_a_fallback_to_a_row(self):
        data=self.data(rows=[fixture._рядок(рік=2026,урожай=None,збирання=None)])
        selection=shared.select(fixture.ПОЛЕ,data)
        self.assertNotEqual(selection['context']['selection_state'],'SELECTED')
        self.assertEqual(selection['events'],[])
        self.assertEqual(portrait.build(fixture.ПОЛЕ,data,selection,[])['terminal_event_count'],0)

    def test_E04_missing_rate_does_not_change_target_or_erase_recorded_date(self):
        data=self.data(journals=[fixture._журнал(рік=2026,дата='2025-09-21')])
        selection=shared.select(fixture.ПОЛЕ,data)
        self.assertEqual(selection['context']['harvest_season'],2026)
        result=portrait.build(fixture.ПОЛЕ,data,selection,[])
        row=next(r for r in result['events'] if r['event']['harvest_season']==2026)
        self.assertEqual(row['factual_date'],'2025-09-21')
        self.assertIsNone(row['recorded_rate'])
        self.assertIsNone(row['recorded_genotype'])

    def test_E12_same_field_in_different_farms_keeps_distinct_event_identity(self):
        a=self.data();b=self.data()
        a.farm='SYNTHETIC-FARM-A';b.farm='SYNTHETIC-FARM-B'
        first=shared.select(fixture.ПОЛЕ,a);second=shared.select(fixture.ПОЛЕ,b)
        self.assertNotEqual(first['context']['production_event_id'],second['context']['production_event_id'])
        self.assertEqual(shared.select(fixture.ПОЛЕ,b,first['context'])['context']['selection_state'],'INVALID_SELECTED_EVENT')
        self.assertNotEqual(portrait.build(fixture.ПОЛЕ,a,first,[])['farm_id'],
                            portrait.build(fixture.ПОЛЕ,b,second,[])['farm_id'])

    def test_H06_H07_factual_distributions_do_not_mix_crop_or_unit(self):
        rows=[fixture._рядок(рік=y,культура=c,збирання=str(y)+'-07-20')
              for y,c in [(2022,'Пшениця озима'),(2023,'Пшениця озима'),(2024,'Пшениця озима'),(2025,'Ріпак озимий')]]
        journals=[fixture._журнал(рік=y,культура=c,дата=str(y-1)+'-09-20',норма_висіву=n,одиниця=u)
                  for y,c,n,u in [(2022,'Пшениця озима',2,'кг/га'),(2023,'Пшениця озима',4,'кг/га'),
                                  (2024,'Пшениця озима',6,'кг/га'),(2025,'Ріпак озимий',500,'тис/га')]]
        data=self.data(rows=rows,journals=journals)
        out=portrait.build(fixture.ПОЛЕ,data,shared.select(fixture.ПОЛЕ,data),[])
        groups={g['crop']:g for g in out['groups']}
        wheat=groups['Пшениця озима']['rates'][0]
        self.assertEqual((wheat['n'],wheat['median'],wheat['min'],wheat['max']),(3,4,2,6))
        rape=groups['Ріпак озимий']['rates'][0]
        self.assertEqual((rape['n'],rape['median'],rape['unit']),(1,500,'тис/га'))
        self.assertTrue(rape['one_observation'])

    def test_C10_C11_H12_new_snapshot_revalidates_selection_and_portrait(self):
        before=self.data(rows=[fixture._рядок(рік=2024),fixture._рядок(рік=2025)])
        after=self.data(rows=[fixture._рядок(рік=2024),fixture._рядок(рік=2025),
                             fixture._рядок(рік=2026,збирання='2026-07-20')])
        before.знімок='synthetic-before';after.знімок='synthetic-after'
        old=shared.select(fixture.ПОЛЕ,before)
        old_portrait=portrait.build(fixture.ПОЛЕ,before,old,[])
        saved=copy.deepcopy(old_portrait)
        new=shared.select(fixture.ПОЛЕ,after)
        explicit=shared.select(fixture.ПОЛЕ,after,old['context'])
        self.assertEqual((old['context']['harvest_season'],new['context']['harvest_season']),(2025,2026))
        self.assertEqual(explicit['context']['production_event_id'],old['context']['production_event_id'])
        self.assertNotEqual(explicit['context']['input_snapshot_id'],old['context']['input_snapshot_id'])
        new_portrait=portrait.build(fixture.ПОЛЕ,after,new,[])
        self.assertEqual((old_portrait['terminal_event_count'],new_portrait['terminal_event_count']),(2,3))
        self.assertEqual(new_portrait['period_to'],2026)
        self.assertNotEqual(old_portrait['scope_id'],new_portrait['scope_id'])
        self.assertEqual(old_portrait,saved)
        self.assertEqual(portrait.build(fixture.ПОЛЕ,before,old,[]),saved)

    def test_order_and_snapshot_do_not_replace_logical_explicit_event(self):
        rows=[fixture._рядок(рік=2025),fixture._рядок(рік=2026,збирання='2026-07-20')]
        a=self.data(rows=rows);b=self.data(rows=list(reversed(rows)))
        old=next(e for e in shared.select(fixture.ПОЛЕ,a)['events'] if e['harvest_season']==2025)
        first=shared.select(fixture.ПОЛЕ,a,old);second=shared.select(fixture.ПОЛЕ,b,old)
        self.assertEqual(first['context']['production_event_id'],second['context']['production_event_id'])
        self.assertEqual(first['events'],second['events'])
        self.assertEqual(portrait.build(fixture.ПОЛЕ,b,second,[])['terminal_event_count'],2)


if __name__ == '__main__':
    unittest.main()
