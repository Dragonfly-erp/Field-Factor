"""DEC-040/041: signed conditional genotype money, outside strict ledgers."""
from copy import deepcopy
from .гроші import умовна_вартість

STREAM = 'GENOTYPE_CONDITIONAL_DIFFERENCE_VALUE'
LABEL = 'Умовна вартість різниці врожаю'


def attach(matrix, gate, crop):
    result = deepcopy(matrix)
    price_gate = deepcopy(gate or {})
    if price_gate.get('crop') != crop:
        price_gate.update(eligible=False, state='Ціна належить іншій культурі або культура ціни не встановлена')
    for horizon in ('past', 'future'):
        for origin, cell in result.get(horizon, {}).items():
            # The current external models are source-trial demonstrations.
            # M04 cannot qualify them for the farm by pricing their numbers.
            admissible = (origin == 'INTERNAL_FARM_EVIDENCE'
                          and not cell.get('is_a_declared_test_or_future_example'))
            valuation = умовна_вартість(
                cell.get('signed_t_ha') if admissible else None,
                cell.get('signed_low_t_ha'), cell.get('signed_high_t_ha'),
                price_gate, stream=STREAM, modelled_input=False)
            valuation.update(label_uk=LABEL, horizon=horizon, owner_approval='DEC-040/041',
                             causal_attribution=False, additive_with_rate=False,
                             is_a_validated_forecast=False,
                             meaning_uk=('Вартісний масштаб минулого діагностичного порівняння.' if horizon == 'past'
                                         else 'Вартісний масштаб умовної майбутньої можливості або ризику.'))
            if not admissible:
                valuation['money_withheld_because'] = 'Для цього поля немає допущеного виробничого зовнішнього генотипного ефекту; дослідну демонстрацію не оцінюємо як гроші поля.'
            cell['conditional_money_valuation'] = valuation
            cell['strict_money_withheld_because'] = cell.get('money_withheld_because')
            cell['money_withheld_because'] = valuation['money_withheld_because']
            # Keep signed_uah_per_ha reserved for its existing strict contract.
            cell['strict_money_and_conditional_money_are_separate'] = True
    result['conditional_money_policy'] = {'approval':'DEC-040/041', 'horizons':['past','future'],
                                          'label_uk':LABEL, 'summable':False}
    return result
