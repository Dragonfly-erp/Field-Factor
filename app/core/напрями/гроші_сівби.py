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
ПЛОЩА_БЕЗ_ПРОВЕНАНСУ = "EVENT_AREA_PROVENANCE_IS_NOT_DECLARED"
НЕ_ГРОШОВИЙ_ШЛЯХ = "PATHWAY_PRODUCES_NO_MONEY"
ЦІНА_ІНШОЇ_КУЛЬТУРИ = "PRICE_GATE_IS_FOR_ANOTHER_CROP"
ОЦІНЕНО = "ADAPTED_THROUGH_THE_EXISTING_MONEY_SERVICE"

# Гроші має рівно два шляхи. `J` — агрономічний присуд строку, і він не
# виробляє ні тонн, ні гривень: нуль пенальті не є виміряним нулем грошей.
ГРОШОВІ_ШЛЯХИ = ("S", "F")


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


def площа_події(оголошення):
    """Підтверджена площа події · із ПРОСТЕЖУВАНИМ підтвердженням.

    Додатне число саме по собі площею події не є: воно нічим не
    відрізняється від контуру реєстру або від усієї площі пересіву.
    Тому площа приходить оголошенням: скільки гектарів, з якого джерела,
    чим підтверджено й станом на коли.
    """
    о = оголошення if isinstance(оголошення, dict) else None
    якщо = _число(оголошення) if о is None else _число(о.get("ha"))
    основа = {"declared_ha": якщо,
              "a_positive_number_alone_is_not_a_confirmed_event_area": True}
    if якщо is None or якщо <= 0:
        return dict(основа, passed=False, state=ПЛОЩА_НЕ_ЗАПИСАНА,
                    why=("площа події не записана; контур реєстру й повна "
                         "площа пересіву засіяними гектарами не є"))
    if о is None or not (о.get("source") and о.get("confirmed_by")
                         and о.get("as_of")):
        return dict(основа, passed=False, state=ПЛОЩА_БЕЗ_ПРОВЕНАНСУ,
                    declared=(dict(о) if о else None),
                    why=("площа мусить назвати джерело, чим підтверджено й "
                         "станом на коли; інакше її не відрізнити від "
                         "контуру поля"))
    return dict(основа, passed=True, state="CONFIRMED_WITH_PROVENANCE",
                ha=якщо, source=о.get("source"),
                confirmed_by=о.get("confirmed_by"), as_of=о.get("as_of"))


def оцінити(культура, шлях, delta_y_t_ha, ворота_ціни,
            площа_події_га=None, роль_події=None, профіль=None):
    """Фізичний контраст строку → умовна валова різниця виручки, або відмова.

    Повертає ЗАВЖДИ повний блок: або гроші з провенансом ціни, або
    названу причину їхньої відсутності. Фізика при відмові зберігається:
    брак ціни — це про гривню, не про тонни.
    """
    дозвіл = ПРОФ.дозвіл(культура, шлях, профіль)
    площа = площа_події(площа_події_га)
    основа = dict(ІНВАРІАНТИ, **{
        "module_version": ВЕРСІЯ,
        "crop": культура,
        "pathway": шлях,
        "declared_profile": профіль,
        "profile_gate": дозвіл,
        "delta_y_t_ha": _число(delta_y_t_ha),
        "signed_uah_per_ha": None,
        "signed_uah_for_the_event": None,
        "event_area": площа,
        "reuses": "app/core/напрями/гроші.оцінити_контраст_практики",
        "creates_no_second_money_engine": True,
    })
    if шлях not in ГРОШОВІ_ШЛЯХИ:
        return dict(основа, state=НЕ_ГРОШОВИЙ_ШЛЯХ,
                    money_pathways=list(ГРОШОВІ_ШЛЯХИ),
                    why=("гроші має рівно два шляхи, S і F; агрономічний "
                         "присуд строку не виробляє ні тонн, ні гривень"))
    ціна_культура = (ворота_ціни or {}).get("crop")
    if ціна_культура is not None and str(ціна_культура) != str(культура):
        return dict(основа, state=ЦІНА_ІНШОЇ_КУЛЬТУРИ,
                    price_gate_crop=ціна_культура,
                    why=("ворота ціни відкриті на іншу культуру; ціна "
                         "чужої культури цю фізику не оцінює"))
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
        ворота_ціни or {}, **({'площа_події_га': площа['ha']} if площа['passed'] else {}))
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
    if на_га is None:
        return вихід
    if not площа["passed"]:
        return dict(вихід, event_sum_state=площа["state"],
                    why_no_event_sum=площа.get("why"))
    return dict(вихід,
                signed_uah_for_the_event=_число(оцінка.get('signed_uah_for_the_event')),
                event_sum_state="MULTIPLIED_BY_THE_CONFIRMED_EVENT_AREA",
                event_area_provenance={к: площа.get(к) for к in
                                       ("ha", "source", "confirmed_by",
                                        "as_of")})


def специфікація():
    return {
        "module_version": ВЕРСІЯ,
        "role": "адаптер, не грошовий сервіс",
        "reuses": "app/core/напрями/гроші.py і app/core/напрями/ціни.py",
        "gate_order": ["профіль", "фізика", "ціна", "площа події"],
        "invariants": sorted(ІНВАРІАНТИ),
        "refusal_states": [ПРОФІЛЬ_ЗАКРИТИЙ, БЕЗ_ФІЗИКИ, ПЛОЩА_НЕ_ЗАПИСАНА],
    }
