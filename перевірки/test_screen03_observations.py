"""Safe event observations must not leak the planning contract or invent values."""
import json
from types import SimpleNamespace
import unittest
from app.core.напрями.аналітика_події import build


class Observations(unittest.TestCase):
    def setUp(self):
        self.data=SimpleNamespace(реєстр={'A':{'метеоточка_id':'WX'}},
            контекст=SimpleNamespace(добовий_провенанс={'nature':'MODELLED','sha256':'hash'}),
            добові_ряди={'WX':{'дати':['2020-09-19','2020-09-20'],
              'ряди':{'temperature_2m_mean (°C)':[0,12], 'precipitation_sum (mm)':[None,2]},
              'модельовані_ряди':{'soil_temperature_0_to_7cm_mean (°C)':[10,None]},
              'candidate_windows':['SECRET_DATE'],'recommended_date':'SECRET_DATE'}})
        self.event={'production_event_id':'event-A','crop':'Пшениця озима','harvest_season':2021}
        self.fields={'A':{'historical_portrait':{'events':[{'event':self.event,
            'factual_date':'2020-09-19','recorded_rate':227,'recorded_rate_unit':'кг/га'}]},
            'seasons':[{'crop':'Пшениця озима','season':2021,'signed_yield':{'actual_yield_t_ha':7.01}}]}}

    def run_build(self,event='event-A'):
        return build(self.data,self.fields,'A',event,'snapshot','revision')

    def test_actual_sowing_year_and_missing_are_preserved(self):
        result=self.run_build(); weather=result['weather']
        self.assertEqual(weather['state'],'AVAILABLE')
        self.assertEqual(len(weather['rows']),29)
        self.assertEqual(weather['rows'][14]['date'],'2020-09-19')
        self.assertEqual(weather['rows'][14]['air_c'],0)
        self.assertIsNone(weather['rows'][14]['rain_mm'])
        self.assertIsNone(weather['rows'][0]['air_c'])
        self.assertEqual(weather['rows'][14]['modelled_soil_c'],10)
        self.assertFalse(weather['is_field_sensor_measurement'])
        self.assertEqual(result['peers']['rows'][0]['yield_t_ha'],7.01)

    def test_event_must_belong_to_field(self):
        self.assertEqual(self.run_build('foreign')['стан'],'EVENT_NOT_IN_FIELD')

    def test_no_private_signals_or_model_payload(self):
        value=json.dumps(self.run_build())
        for forbidden in ('SECRET_DATE','candidate_windows','recommended_date','d2_cache'):
            self.assertNotIn(forbidden,value)

    def test_no_weather_point_fallback(self):
        self.data.реєстр={'A':{}}
        self.assertEqual(self.run_build()['weather']['rows'],[])

    def test_duplicate_dates_refuse_graph(self):
        self.data.добові_ряди['WX']['дати']=['2020-09-19']*2
        self.assertEqual(self.run_build()['weather']['state'],'DUPLICATE_WEATHER_DATES')

    def test_ambiguous_date_not_replaced_by_interval_start(self):
        row=self.fields['A']['historical_portrait']['events'][0]
        row['factual_date']=None;row['factual_interval']={'from':'2020-09-19','to':'2020-09-22'}
        self.assertEqual(self.run_build()['weather']['state'],'NO_UNAMBIGUOUS_RECORDED_DATE')

    def test_peers_require_same_crop_and_year(self):
        import copy
        self.fields['B']=copy.deepcopy(self.fields['A'])
        self.fields['B']['historical_portrait']['events'][0]['event']['crop']='Інша культура'
        self.assertEqual(self.run_build()['peers']['n_events'],1)


if __name__=='__main__': unittest.main()
