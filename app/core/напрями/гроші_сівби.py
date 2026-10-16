# -*- coding: utf-8 -*-
"""D2 E6 · АДАПТЕР до чинного грошового сервісу. Другого сервісу немає.

ЩО РОБИТЬ ЦЕЙ МОДУЛЬ. Передає підтриманий фізичний контраст строку в
чинну `гроші.оцінити_контраст_практики` і дописує до результату
інваріанти, які D2 зобов'язана тримати. Усе.

ЧОГО ВІН НЕ РОБИТЬ. Не має власної ціни, не має другої формули, не
множить тонни на щось своє, не бронює нічого в canonical money ledger і
не обрізає себе до розриву Y4. Чинна функція вже знакова, вже бере ціну
ТІЄЇ САМОЇ культури й уже відмовляє без придатної ціни — переписувати це
означало б завести другий грошовий авторитет.

ПОРЯДОК ВОРІТ, І ВІН НЕ КОСМЕТИЧНИЙ.

    1. профіль: без підписаного `S` або `F` немає навіть фізики;
    2. фізика: `ΔY` мусить бути скінченним числом, інакше гривень немає,
       а причина названа; відсутнє число нулем не стає;
    3. ціна: вирок чинних воріт ціни, без жодного fallback на іншу
       культуру;
    4. площа: сума по події множиться на ПІДТВЕРДЖЕНІ гектари події, а
       не на контур реєстру й не на всю площу пересіву.

ЩО ЦЕ НЕ Є — і це головне: умовна валова різниця виручки. Не чистий
прибуток, не маржа, не ROI, не бухгалтерський збиток і не причинна
частка розриву врожайності.
"""
import math

from app.core.напрями import гроші as ГР
from app.core.напрями import профіль_сівби as ПРОФ

ВЕРСІЯ = "d2-sowing-money-adapter/v1.0"

ПРОФІЛЬ_ЗАКРИТИЙ = "PROFILE_PATHWAY_NOT_APPROVED"
БЕЗ_ФІЗИКИ = "NO_PHYSICAL_CONTRAST_SO_NO_MONEY"
ПЛОЩА_НЕ_ЗАПИСАНА = "EVENT_AREA_NOT_RECORDED"
ОЦІНЕНО = "ADAPTED_THROUGH_THE_EXISTING_MONEY_SERVICE"


def _число(значення):
    if isinstance(значення, bool) or значення is None:
        return None
    try:
        як = float(значення)
    except (TypeError, ValueError):
        return None
    return як if math.isfinite(як) else None


ІНВАРІАНТИ = {
    "is_a_conditional_gross_revenue_difference": True,
    "is_net_profit_or_margin_or_roi": False,
    "is_an_accounting_loss": False,
    "is_a_canonical_ledger_booking": False,
    "reduces_the_unattributed_remainder": False,
    "is_capped_to_the_y4_gap": False,
    "why_not_capped": ("Y4 — інший еталон із власною базою; обрізати умовний "
                       "контраст строку до його розриву означало б прирівняти "
                       "дві різні опори"),
    "summable_with_d1": False,
    "summable_between_s_and_f": False,
    "summable_between_local_and_external": False,
    "why_not_summable": ("чотири читання є різними доказовими контурами того "
                         "самого факту, а не чотирма доходами"),
    "second_price_authority_used": False,
    "no_fallback_price_from_another_crop": True,
}


def оцінити(культура, шлях, delta_y_t_ha, ворота_ціни,
            площа_події_га=None, роль_події=None):
    """Фізичний контраст строку → умовна валова різниця виручки, або відмова.

    Повертає ЗАВЖДИ повний блок: або гроші з провенансом ціни, або
    названу причину їхньої відсутності. Фізика при відмові зберігається:
    брак ціни — це про гривню, не про тонни.
    """
    дозвіл = ПРОФ.дозвіл(культура, шлях)
    основа = dict(ІНВАРІАНТИ, **{
        "module_version": ВЕРСІЯ,
        "crop": культура,
        "pathway": шлях,
        "profile_gate": дозвіл,
        "delta_y_t_ha": _число(delta_y_t_ha),
        "signed_uah_per_ha": None,
        "signed_uah_for_the_event": None,
        "event_area_ha": _число(площа_події_га),
        "reuses": "app/core/напрями/гроші.оцінити_контраст_практики",
        "creates_no_second_money_engine": True,
    })
    if not дозвіл.get("allowed"):
        return dict(основа, state=ПРОФІЛЬ_ЗАКРИТИЙ, why=дозвіл.get("why"),
                    the_physical_quantity_is_not_invented_either=True)
    дельта = _число(delta_y_t_ha)
    if дельта is None:
        return dict(основа, state=БЕЗ_ФІЗИКИ,
                    why=("без підтриманого фізичного контрасту гривень немає; "
                         "невідоме нулем не стає"),
                    unknown_was_not_replaced_by_zero=True)
    # ЧИННИЙ сервіс · знак, ціна тієї самої культури, його власні ворота.
    оцінка = ГР.оцінити_контраст_практики({"signed_t_ha": дельта},
                                          ворота_ціни or {})
    вихід = dict(основа, state=ОЦІНЕНО,
                 money_service_state=оцінка.get("valuation_state"),
                 signed_uah_per_ha=оцінка.get("signed_uah_per_ha"),
                 price_uah_t=оцінка.get("price_uah_t"),
                 price_gate=оцінка.get("price_gate"),
                 missing_price_fields=оцінка.get("missing_price_fields"),
                 sign_survived_the_multiplication=оцінка.get(
                     "sign_survived_the_multiplication"),
                 the_physical_quantity_is_unchanged_by_the_price=True)
    на_га = _число(оцінка.get("signed_uah_per_ha"))
    площа = _число(площа_події_га)
    if на_га is None:
        return вихід
    if площа is None or площа <= 0:
        return dict(вихід, event_sum_state=ПЛОЩА_НЕ_ЗАПИСАНА,
                    why_no_event_sum=("площа події не записана; контур "
                                      "реєстру й повна площа пересіву "
                                      "засіяними гектарами не є"))
    return dict(вихід, signed_uah_for_the_event=round(на_га * площа, 2),
                event_sum_state="MULTIPLIED_BY_THE_CONFIRMED_EVENT_AREA")


def специфікація():
    return {
        "module_version": ВЕРСІЯ,
        "role": "адаптер, не грошовий сервіс",
        "reuses": "app/core/напрями/гроші.py і app/core/напрями/ціни.py",
        "gate_order": ["профіль", "фізика", "ціна", "площа події"],
        "invariants": sorted(ІНВАРІАНТИ),
        "refusal_states": [ПРОФІЛЬ_ЗАКРИТИЙ, БЕЗ_ФІЗИКИ, ПЛОЩА_НЕ_ЗАПИСАНА],
    }
