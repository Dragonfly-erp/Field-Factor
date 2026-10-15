"""D1 weather/identity boundaries independent of private farm inputs."""
from datetime import date, timedelta
import unittest
from unittest.mock import patch
from app.core.напрями import погода_матриці as W
from app.core.напрями import погода_фази as P
from app.core.напрями import генотип as G
from app.core.напрями import гібрид_d1 as D


def daily():
    dates, rain = [], []
    d = date(2000, 1, 1)
    while d <= date(2024, 12, 31):
        dates.append(d.isoformat())
        rain.append(float(d.year-2000))
        d += timedelta(days=1)
    return {'дати': dates, 'ряди': {P.ОПАДИ: rain}}


class WeatherGenotype(unittest.TestCase):
    def test_available_rain_reaches_emergence_through_real_loader(self):
        import tempfile, json
        from pathlib import Path
        from app.core.еталон import джерела as S
        row = daily()
        row['ряди'][W.RAIN] = [0.0]*len(row['дати'])
        # Total precipitation can include snow: it is not the rain column.
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder)/'synthetic'/S.ДОБОВИЙ
            file.parent.mkdir(parents=True)
            file.write_text(json.dumps({'точки': {'weather': row}}),encoding='utf-8')
            loaded, provenance = S._прочитати_добовий(folder,'synthetic')
        got = W.dry_start_year(loaded['weather'], '2024-05-01')
        self.assertEqual(got['rain_column'], W.RAIN)
        self.assertTrue(got['dry'])
        self.assertIn(W.RAIN, provenance['indicators_read'])
        del loaded['weather']['ряди'][W.RAIN]
        fallback = W.dry_start_year(loaded['weather'], '2024-05-01')
        self.assertEqual(fallback['rain_column'], P.ОПАДИ)
        self.assertFalse(fallback['dry'])

    def test_thermal_rule_not_applicable_is_not_missing_temperature(self):
        self.assertEqual(W.thermal_sowing_window({}, 'Пшениця озима', 2024, None)['state'],
                         'NOT_APPLICABLE_TO_CROP')

    def test_available_daily_data_does_not_hide_invalid_phase_dates(self):
        from types import SimpleNamespace
        data = SimpleNamespace(контекст=SimpleNamespace(добовий={'w':daily()}),
            погода=lambda *args: {'дата_посіву':'2024-05-01','дата_збирання':'2024-04-01'})
        got = W.build({'field':'demo','crop':'Соняшник','season':2024},data,{'weather_point_id':'w'})
        self.assertIsNone(got['phase'])
        self.assertIn('тривалість -30 діб',got['why'])
        self.assertNotIn('Немає добового',got['why'])
        self.assertIsNotNone(got['future']['phase'])
        self.assertIn('немає параметрів',W.phase_with_reason('unknown',{})[1])
        self.assertIn('дати збирання',W.phase_with_reason('Соняшник',{'дата_посіву':'2024-05-01'})[1])

    def test_phase_does_not_require_or_run_water_balance(self):
        season = {'дата_посіву': '2024-05-01', 'дата_збирання': '2024-09-08',
                  'джерело_вікна': 'факт'}
        with patch.object(W.V, 'прогнати', side_effect=AssertionError('water balance invoked')):
            phase = W.phase('Соняшник', season)
        self.assertEqual(phase['from'], (6, 29))
        self.assertEqual(phase['to'], (8, 14))
        self.assertFalse(phase['is_observed_flowering_date'])
        self.assertEqual(phase['confidence'], 'LOW')
        self.assertIsNone(W.phase('Соняшник', {'дата_посіву': '2024-05-01'}))
        self.assertIsNotNone(W.phase('Соняшник', {'дата_посіву': '2024-05-01'}, future=True))

    def test_future_phase_independent_of_realised_harvest(self):
        a = {'дата_посіву': '2024-05-01', 'дата_збирання': '2024-09-08'}
        b = dict(a, дата_збирання='2024-10-25')
        self.assertEqual(W.phase('Соняшник', a, True), W.phase('Соняшник', b, True))
        self.assertNotEqual(W.phase('Соняшник', a)['from'], W.phase('Соняшник', b)['from'])

    def test_phase_totals_then_quantiles_and_no_future_weather_leak(self):
        row = daily()
        window = {'from': (7, 1), 'to': (7, 10)}
        past = W.rainfall(row, window, 2024)
        future = W.rainfall(row, window, 2024, True)
        self.assertEqual(past['actual_precipitation_mm'], 240)
        self.assertEqual(past['class'], 'Вологий')
        self.assertEqual(future['class'], 'Типовий')
        self.assertEqual(future['candidate_periods'][-1]['n'], 10)
        self.assertEqual(future['candidate_periods'][-1]['median_mm'], 180)
        row['ряди'][P.ОПАДИ] = [None if d.startswith('2024') else x
            for d,x in zip(row['дати'],row['ряди'][P.ОПАДИ])]
        self.assertEqual(W.rainfall(row, window, 2024, True), future)
        self.assertIsNone(W.rainfall(row, window, 2024)['class'])

    def test_unknown_history_never_becomes_typical_by_default(self):
        self.assertIsNone(W.rainfall({}, {'from': (7,1), 'to': (7,10)}, 2024, True)['class'])
        self.assertIsNone(W.rainfall(daily(), {'from': (7,1), 'to': (7,10)}, 2003, True)['class'])

    def test_dry_start_is_fourteen_days_after_not_before_sowing(self):
        row = daily()
        row['ряди'][W.RAIN] = [0.0]*len(row['дати'])
        i = row['дати'].index('2024-05-01')
        # Rain on sowing day and before does not change the 14 AFTER days.
        row['ряди'][W.RAIN][i-1:i+1] = [40,40]
        self.assertTrue(W.dry_start_year(row,'2024-05-01')['dry'])
        row['ряди'][W.RAIN][i+14] = .1
        self.assertFalse(W.dry_start_year(row,'2024-05-01')['dry'])
        row['ряди'][W.RAIN][i+14] = None
        self.assertIsNone(W.dry_start_year(row,'2024-05-01')['dry'])
        # A shower on day 15 does not erase the preceding 14-day dry start.
        row['ряди'][W.RAIN][i+14] = 0
        row['ряди'][W.RAIN][i+15] = 20
        self.assertTrue(W.dry_start_year(row,'2024-05-01')['dry'])

    def test_future_start_uses_history_not_future_rain(self):
        row = daily()
        a = W.emergence(row,'2024-05-01',2024,True)
        self.assertFalse(a['dry'])
        row['ряди'][P.ОПАДИ] = [0 if d.startswith('2024') else x
            for d,x in zip(row['дати'],row['ряди'][P.ОПАДИ])]
        self.assertEqual(W.emergence(row,'2024-05-01',2024,True),a)
        self.assertTrue(W.emergence(row,'2024-05-01',2024)['dry'])

    def test_thermal_window_five_days_and_upper_threshold_sensitivity(self):
        row = daily()
        row.setdefault('модельовані_ряди', {})[W.SOIL_TEMPERATURE] = [
            2 if d[5:] < '04-01' else 11 if d[5:] < '04-11' else 13 for d in row['дати']]
        got = W.thermal_sowing_window(row,'Соя',2024,'2024-04-08')
        self.assertEqual(got['stage'],'Оптимальний')
        self.assertEqual(got['window'], [(4,6),(4,15)])
        self.assertTrue(all(p['sensitivity_window']==[[4,16],[4,25]] for p in got['candidate_periods']))
        row.setdefault('модельовані_ряди', {})[W.SOIL_TEMPERATURE] = [None if d.startswith('2024') else x
            for d,x in zip(row['дати'],row['модельовані_ряди'][W.SOIL_TEMPERATURE])]
        self.assertEqual(W.thermal_sowing_window(row,'Соя',2024,'2024-04-08'),got)
        self.assertEqual(W.thermal_sowing_window({},'Соя',2024,'2024-04-08')['state'], 'TEMPERATURE_SERIES_ABSENT')

    def test_temperature_survives_real_loader_only_in_modelled_channel(self):
        import tempfile, json
        from pathlib import Path
        from app.core.еталон import джерела as S
        row = daily()
        row['ряди'][W.SOIL_TEMPERATURE] = [
            2 if d[5:] < '04-01' else 11 for d in row['дати']]
        row['ряди']['et0_fao_evapotranspiration (mm)'] = [999]*len(row['дати'])
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder)/'synthetic'/S.ДОБОВИЙ
            file.parent.mkdir(parents=True)
            file.write_text(json.dumps({'точки': {'weather': row}}),encoding='utf-8')
            loaded, provenance = S._прочитати_добовий(folder,'synthetic')
        actual = loaded['weather']
        self.assertNotIn(W.SOIL_TEMPERATURE, actual['ряди'])
        self.assertNotIn('et0_fao_evapotranspiration (mm)',actual['ряди'])
        self.assertEqual(list(actual['модельовані_ряди']), [W.SOIL_TEMPERATURE])
        self.assertIn(W.SOIL_TEMPERATURE,provenance['modelled_low_inputs_read_separately'])
        self.assertNotIn(W.SOIL_TEMPERATURE,provenance['indicators_present_but_not_read'])
        self.assertEqual(W.thermal_sowing_window(actual,'Соя',2024,'2024-04-08')['stage'],'Оптимальний')

    def test_rape_categorical_passport_does_not_require_corn_fao(self):
        from app.core.напрями import оцінювачі as A
        result = A._паспорт_генотипу({'crop':'Ріпак озимий'},'Архітект','sand')
        self.assertEqual(result['state'],'SOURCED_CHARACTERISTICS_AVAILABLE')
        self.assertEqual(result['characteristics']['genotype_kind'],'HYBRID')
        self.assertIsNone(result['characteristics']['fao'])
        self.assertTrue(result['produces_no_delta_y'])

    def test_invoice_packaging_and_verified_alias_are_one_genotype(self):
        self.assertEqual(G.comparison_identity('Архітект Круїзер')['comparison_key'],
                         G.comparison_identity('Архітект')['comparison_key'])
        self.assertEqual(G.comparison_identity('ЛГ Арнольд')['comparison_key'],
                         G.comparison_identity('Арнольд')['comparison_key'])
        self.assertNotEqual(G.comparison_identity('PT302')['comparison_key'],
                            G.comparison_identity('PT305')['comparison_key'])
        self.assertIsNone(G.comparison_identity('Архітект/Шерпа')['comparison_key'])

    def test_genotype_suffixes_survive_and_replication_is_not_a_variety(self):
        a = G.розібрати("Насіння жита Пам'ять Худоєрка 1 репродукція, протравлене")
        self.assertEqual(a['name'], "Пам'ять Худоєрка")
        self.assertEqual(a['state'],G.ОДНА)
        self.assertNotEqual(G.comparison_identity('PT302')['comparison_key'],
                            G.comparison_identity('PT302 CL')['comparison_key'])
        self.assertNotEqual(G.comparison_identity('Inv1266')['comparison_key'],
                            G.comparison_identity('Inv1266 CL')['comparison_key'])

    def test_parenthetical_seed_vendor_is_metadata_not_second_genotype(self):
        record = 'Амбассадор (насіння озимого ріпаку Лімагрейн) (UA-17-220/0876-21/5161373)'
        parsed = G.розібрати(record)
        self.assertEqual(parsed['state'], G.ОДНА)
        self.assertEqual(parsed['name'], 'Амбассадор')
        self.assertEqual(G.характеристики(parsed)['genotype_kind'], 'HYBRID')
        self.assertEqual(G.comparison_identity(record)['comparison_key'],
                         G.comparison_identity('Амбасадор')['comparison_key'])

    def test_vendor_metadata_rule_preserves_real_or_unknown_second_names(self):
        for record in ['Амбассадор (Шерпа)',
                       'Амбассадор (насіння озимого ріпаку Лімагрейн, Шерпа)',
                       'Амбассадор (насіння озимого ріпаку невідома назва)',
                       'Амбассадор (Лімагрейн)']:
            with self.subTest(record=record):
                self.assertEqual(G.розібрати(record)['state'], G.БАГАТО)
        suffix = G.розібрати('Амбассадор CL (насіння озимого ріпаку Лімагрейн)')
        self.assertEqual(suffix['name'], 'Амбассадор CL')
        self.assertNotEqual(G.comparison_identity(suffix['raw'])['comparison_key'],
                            G.comparison_identity('Амбассадор')['comparison_key'])

    def test_local_comparison_excludes_mixtures_and_counts_real_zero(self):
        ctx = {'recorded_hybrid': 'Архітект', 'soil_texture_class': 'sand',
               'weather_point_id': 'demo-weather', 'nitrogen_kg_ha': 100, 'peers': []}
        for i, (name,yield_) in enumerate([('Архітект Круїзер', 40), ('Шерпа', 0),
                                          ('Архітект/Шерпа', 100)]):
            ctx['peers'].append({'field': 'synthetic-'+str(i), 'season': 2024,
                'hybrid': name, 'texture': 'sand', 'weather_point_id': 'demo-weather',
                'nitrogen_kg_ha': 100, 'yield_c_ha': yield_})
        result = D.локальний_генотип({'season':2024}, ctx)
        self.assertEqual(result['recorded_arm_fields'], 1)
        self.assertEqual(result['alternative_arm_fields'], 1)
        self.assertEqual(result['excluded_ambiguous_peer_count'], 1)
        self.assertEqual(result['ratio_alternative_over_recorded'], 0)
        self.assertEqual(result['status'], D.ОЦІНЕНО_ЧИСЛОМ)
        ctx['recorded_hybrid'] = 'Архітект/Шерпа'
        self.assertTrue(D.локальний_генотип({'season':2024},ctx)['ambiguous_mixture_is_not_a_single_genotype'])


if __name__ == '__main__':
    unittest.main()
