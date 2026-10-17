"""Deterministic synthetic navigation examples; numeric cells are UI controls.

Run from repository root. No farm files, model recalculation or design approval.
The event selector, event bindings, factual reader and portrait are production.
"""
import copy
import json
from pathlib import Path
from перевірки import test_подія_сівби as fixture
from app.core.напрями import контекст_події as shared, портрет_поля as portrait
from app.core.напрями import подія_сівби as events, проєкція_сівби as projection

FILE = Path(__file__).parent/'fixtures/d2_r2_3_visual_contract.json'


def navigation_examples(controls):
    crop='Соя'
    payloads={}
    for name,completed in [('before_new_harvest',False),('after_new_harvest',True)]:
        rows=[fixture._рядок(рік=y,культура=crop,збирання=f'{y}-10-01') for y in (2024,2025)]
        rows.append(fixture._рядок(рік=2026,культура=crop,урожай=60 if completed else None,
                                  збирання='2026-10-01' if completed else None))
        data=fixture._дані(rows,[fixture._журнал(рік=2025,культура=crop,дата='2025-05-01',
                           норма_висіву=500,одиниця='тис/га')])
        data.знімок='SYNTHETIC-VISUAL-'+name
        selection=shared.select(fixture.ПОЛЕ,data)
        seasons=[]
        for event in selection['events']:
            context=events.для_цілі(fixture.ПОЛЕ,crop,event['harvest_season'],data)
            draft=copy.deepcopy(controls)
            draft['context']={**context['address'],'crop':crop}
            draft['date']={k:context.get(k) for k in projection.ДАТА_БЛОК}
            if not context.get('factual_single_day'):
                draft['J']={'class':'UNKNOWN','penalty_flag':'UNKNOWN','blockers':['NO_FACTUAL_DATE']}
                for key in ('S_local','S_external'):
                    draft['cells'][key]={'state':'NOT_EVALUATED','numeric_eligibility':'NOT_EVALUATED',
                        'reason':'NO_FACTUAL_DATE','blockers':['NO_FACTUAL_DATE'],
                        'value_t_ha':None,'value_uah_per_ha':None,'low':None,'central':None,'high':None,'units':'NONE'}
            typed=projection.проєкція(draft)
            assert projection.перевірити_приватність(typed)['passed']
            seasons.append({'crop':crop,'season':event['harvest_season'],
                'directions':[{'direction_key':'sowing','component_assessments':{'d2_client_projection':typed}}]})
        payloads[name]={'farm':'SYNTH','canonical_field_id':fixture.ПОЛЕ,'data_snapshot_id':data.знімок,
            'shared_selection':selection,'event_bindings':shared.bind(selection,seasons),
            'seasons':seasons,'historical_portrait':portrait.build(fixture.ПОЛЕ,data,selection,seasons)}
    old=payloads['before_new_harvest']['shared_selection']['context']['production_event_id']
    zero=copy.deepcopy(controls['cells']['S_local'])
    zero.update(value_t_ha=0,value_uah_per_ha=0,physical_low_t_ha=0,physical_high_t_ha=0,
                low=0,central=0,high=0,conflict_state='NO_SIGN_CONFLICT')
    missing=copy.deepcopy(payloads['after_new_harvest']['seasons'][0]['directions'][0]['component_assessments']['d2_client_projection']['cells']['S_external'])
    return {'synthetic':True,'minimal_consumer_contract_not_full_nine_direction_payload':True,
        'numbers_are_ui_controls_not_computed_effects':True,
        'generated_by':'tests/build_d2_visual_navigation.py', 'payloads':payloads,
        'cases':[
            {'id':'LATEST_BEFORE','payload':'before_new_harvest','mode':'AUTO_LATEST_TERMINAL','expected_year':2025},
            {'id':'LATEST_AFTER','payload':'after_new_harvest','mode':'AUTO_LATEST_TERMINAL','expected_year':2026,'expected_date':None},
            {'id':'EXPLICIT_OLD_AFTER_UPDATE','payload':'after_new_harvest','mode':'EXPLICIT_EVENT','event_id':old,'expected_year':2025,'expected_date':'2025-05-01'},
            {'id':'INVALID_EVENT','payload':'after_new_harvest','mode':'EXPLICIT_EVENT','event_id':'SYNTHETIC-ABSENT','expected_state':'INVALID_SELECTED_EVENT'},
            {'id':'PORTRAIT_AND_RETURN','payload':'after_new_harvest','mode':'EXPLICIT_EVENT','event_id':old,'expected_year':2025,'expected_portrait_events':3}],
        'value_semantics':{'zero':zero,'missing':missing},
        'slow_reply_sequence':{'requests':[{'generation':1,'payload':'before_new_harvest'},{'generation':2,'payload':'after_new_harvest'}],
                               'reply_order':[2,1],'accepted_generation':2},
        'archive_contract':{'read_route':'/api/екран-03-історія','revision_is_not_a_production_event':True,
                            'forms_are_read_only':True,'recorded_at_means_assessment_archive_time':True}}


if __name__ == '__main__':
    content=json.loads(FILE.read_text('utf8'))
    content['navigation_examples']=navigation_examples(content['four_computed_readings'])
    FILE.write_bytes((json.dumps(content,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
