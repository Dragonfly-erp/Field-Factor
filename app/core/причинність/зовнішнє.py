# -*- coding: utf-8 -*-
"""Перенесені зовнішні ефекти · СПРАВЖНЄ джерело або жодного числа.

ЩО ТУТ БУЛО НЕ ТАК. Перша редакція P1 несла «бібліотеку» з сімома
записами на зразок `AGRONOMIC_LITERATURE_SOIL_ACIDITY_YIELD_RESPONSE` зі
частками 0,10 · 0,08 · 0,06 · 0,04 · 0,05 · 0,20 · 0,07. Жодного з цих
джерел не існує: мітка мала вигляд провенансу, а числа були взяті з
голови виконавця. Форма при цьому проходила всі інваріанти — `SourceRef`
вимагає `source_id`, а не те, щоб джерело було справжнім.

ЗАКОН ЦЬОГО МОДУЛЯ ТЕПЕР ОДИН:

    ЧИСЛО ВИХОДИТЬ ЗВІДСИ ЛИШЕ ТОДІ, КОЛИ ЙОГО МОЖНА ПОКАЗАТИ ПАЛЬЦЕМ У
    НАЗВАНОМУ ДЖЕРЕЛІ, ЯКЕ ВЖЕ Є В ПРОДУКТІ.

Тому тут немає жодної власної константи ефекту. Є рівно два шляхи.

ШЛЯХ ПЕРШИЙ · ВОДА. FAO-33 (Doorenbos & Kassam 1979) дає функцію
`1 − Ya/Yx = Ky × (1 − ETa/ETx)` і покультурний Ky у табл. 1. І функція, і
Ky вже живуть у продукті: `app/core/фактор_поля/params/стеля_врожаю.json`
під авторитетом `water_effect_fao33_ky`, а сама функція — в
`app/core/водний_баланс.втрата_фао33`. Другого рушія водної втрати в
продукті немає й не створюється. Ефект тому НЕ є константою з літератури:
він рахується функцією від ETa/ETc саме цього поле-року.

ОБЛАСТЬ ВІДНОШЕННЯ МУСИТЬ ЗБІГАТИСЬ ІЗ ОБЛАСТЮ Ky, І ЦЕ БУЛО ПОРУШЕНО.
Перша редакція множила періодний Ky на відношення ETa/ETc самої КРИТИЧНОЇ
ФАЗИ. FAO-33 публікує Ky і на весь вегетаційний період, і постадійно, а в
параметрах продукту стадії не оголошено жодної — отже збережені 1,25 ·
1,05 · 0,95 · 0,85 · 1,15 є ПЕРІОДНИМИ. Сезонний нахил на фазному
дефіциті — не та величина, яку калібрувало джерело.

Тому форма тут одна: `сезонний Ky × сезонне ETa/ETc`. Критична фаза
лишається видимою як експозиція й доказ ЧАСУ — але множником сезонного Ky
вона не є, і сторожа тримає саме цю межу.

    Де джерело Ky відсутнє — числа немає. `стеля_врожаю.json` каже про
    ріпак і гречку дослівно «ДЖЕРЕЛА НЕМАЄ … число розробника». Такий Ky
    рахує стелю врожаю методу А, але перенесеного ПРИЧИННОГО ефекту з
    нього не виходить: ми повертаємо відмову з назвою причини.

ШЛЯХ ДРУГИЙ · ВСЕ ІНШЕ. Числа немає, і сказано, чому саме. Для показників
ґрунту підстава не наша: авторитет `soil_response` стоїть `PROVISIONAL`, а
саме джерело (`відгук_на_рівень.json`) про свої числа каже — «мають право
розподіляти бюджет сили ґрунту й попереджати, і не мають права нічого
забороняти», і `parameter_authority` додає «за D01 ґрунт money-ready = 0».
Бюджету сили ґрунту в причинному рушії P1 немає, і будувати його тут
означало б другий метод замість одного.

ЩО ЦЕ НЕ ОЗНАЧАЄ. Не означає, що зовнішній доказ із продукту зникає.
Експозиція лишається видимою, клас доказу називається, джерело цитується,
а відмова несе КОД ПРИЧИНИ — читач бачить не порожнє місце, а межу знання.
"""
import decimal

from app.core import evidence_runtime as E
from app.core import parameter_authority as PA
from app.core import водний_баланс as ВБ
from app.core import відгук_ґрунту as ВГ

ВЕРСІЯ = "external-effect-provenance/p1/3.0.0"

# ── ОДНА ОГОЛОШЕНА ФОРМА ВОДНОЇ ФУНКЦІЇ ────────────────────────────────────
# FAO-33, табл. 1 публікує Ky і НА ВЕСЬ ВЕГЕТАЦІЙНИЙ ПЕРІОД, і постадійно.
# Числа, які лежать у `стеля_врожаю.json` (кукурудза 1,25, пшениця 1,05,
# соняшник 0,95, соя 0,85, горох 1,15), — ПЕРІОДНІ: у джерелі немає
# жодного оголошення стадії. Отже множити їх на відношення ОДНІЄЇ фази
# не можна: це не та сама величина, яку калібрувало джерело. Форма тут
# одна, вона названа, і версія методу їде разом із числом.
МЕТОД_ВОДИ = "fao33/seasonal-ky-x-whole-season-eta-etc/1.0.0"
ОБЛАСТЬ_ВІДНОШЕННЯ = "WHOLE_SEASON"
# Явно заборонена область. Сторожа тримає саме її.
ЗАБОРОНЕНА_ОБЛАСТЬ = "CRITICAL_PHASE_ONLY"
ВІДМОВА_НЕ_ТА_ОБЛАСТЬ = "SEASONAL_KY_REQUIRES_WHOLE_SEASON_ET_RATIO"

# ── КЛАСИ ПРОВЕНАНСУ Ky ────────────────────────────────────────────────────
KY_ПРЯМО = "FAO_33_TABLE_1_DIRECT_ROW"
KY_АНАЛОГІЯ = "FAO_33_TABLE_1_BY_NAMED_ANALOGY"
KY_НЕМАЄ = "NO_PUBLISHED_SOURCE"

# ── КОДИ ВІДМОВИ ВІД ЧИСЛА ─────────────────────────────────────────────────
ВІДМОВА_НЕМА_МОДЕЛІ = "NO_SOURCED_EFFECT_MODEL_FOR_THIS_CAUSE"
ВІДМОВА_KY_БЕЗ_ДЖЕРЕЛА = "KY_SOURCE_ABSENT_FOR_CROP"
ВІДМОВА_АВТОРИТЕТ_ПОПЕРЕДНІЙ = "AUTHORITY_PROVISIONAL_EFFECT_SIZE_NOT_PERMITTED"
ВІДМОВА_НЕМА_ВІДНОШЕННЯ = "CRITICAL_PHASE_RATIO_NOT_MEASURED"

_РОДИНА_ВОДИ = "water_effect_fao33_ky"
_РОДИНА_БАЛАНСУ = "water_balance_fao56"
_РОДИНА_ҐРУНТУ = "soil_response"


def _авторитет(parameter_id):
    а = PA.authority(parameter_id)
    return {"authority_id": а.parameter_id,
            "owner_path": а.owner_path,
            "json_pointers": list(а.json_pointers),
            "approval_state": а.approval_state,
            "method_id": а.method_id,
            "authority_note": а.source_note}


def джерело_води(параметри=None):
    """Справжня бібліографія водної функції — прочитана з параметрів продукту."""
    п = параметри or ВБ.параметри()
    метод = п.get("метод") or {}
    return {
        "source_id": "FAO_33_DOORENBOS_KASSAM_1979",
        "source_kind": "PUBLISHED_METHOD",
        "citation": метод.get("водна_функція"),
        "equation": "1 - Ya/Yx = Ky * (1 - ETa/ETx)",
        "ky_scope_in_this_product": "TOTAL_GROWING_PERIOD · the parameter "
                                    "file declares no growth stage for any "
                                    "crop, so the published total-period Ky "
                                    "is what is stored",
        "et_ratio_scope_required_by_that_ky": ОБЛАСТЬ_ВІДНОШЕННЯ,
        "water_balance_citation": метод.get("водний_баланс"),
        "pedotransfer_citation": метод.get("педотрансфер"),
        "runtime_implementation": "app/core/водний_баланс.втрата_фао33",
        "second_water_engine_in_product": False,
        **_авторитет(_РОДИНА_ВОДИ),
        "balance_authority": _авторитет(_РОДИНА_БАЛАНСУ),
    }


def джерело_ґрунту(п_ґрунту=None):
    """Справжня бібліографія кривих відгуку ґрунту — і її власне застереження."""
    п = п_ґрунту or ВГ.параметри()
    return {
        "source_id": "SOIL_RESPONSE_CURVES_PROVISIONAL",
        "source_kind": "EXTERNAL_RESEARCH_SUMMARY",
        "per_indicator_citations": {
            ключ: ВГ.джерела(ключ, п) for ключ in sorted(п["показники"])},
        "source_self_declared_status": п.get("_статус"),
        "source_self_declared_permission": п.get(
            "_чому_це_безпечніше_ніж_здається"),
        **_авторитет(_РОДИНА_ҐРУНТУ),
    }


def клас_ky(ky_джерело):
    """Яким є провенанс Ky цієї культури. Рядок джерела читається дослівно."""
    текст = (ky_джерело or "").strip()
    if not текст:
        return KY_НЕМАЄ
    if "ДЖЕРЕЛА НЕМАЄ" in текст:
        return KY_НЕМАЄ
    if "власного рядка немає" in текст:
        return KY_АНАЛОГІЯ
    if "FAO 33" in текст:
        return KY_ПРЯМО
    return KY_НЕМАЄ


def ky_культури(культура, параметри=None):
    """Ky, його джерело й клас провенансу. Нічого не домислюється."""
    п = параметри or ВБ.параметри()
    к = (п.get("культури") or {}).get(культура)
    if not к or к.get("ky") is None:
        return {"crop": культура, "ky": None, "ky_source": None,
                "provenance_class": KY_НЕМАЄ,
                "crop_declared_in_params": bool(к)}
    джерело = к.get("ky_джерело")
    return {"crop": культура, "ky": float(к["ky"]), "ky_source": джерело,
            "provenance_class": клас_ky(джерело),
            "crop_declared_in_params": True}


# ── ВОДНИЙ ЕФЕКТ · ЄДИНЕ ЧИСЛО, ЯКЕ ЦЕЙ МОДУЛЬ ВЗАГАЛІ ВИДАЄ ──────────────

def частка_води(культура, відношення, параметри=None,
                область=ОБЛАСТЬ_ВІДНОШЕННЯ):
    """Частка втрати врожаю за FAO-33 для ОДНОГО поле-року.

    Повертає `(частка | None, причина, ky)`. Нуль тут СПРАВЖНІЙ: поле, у
    якого ETa/ETc дорівнює одиниці, стояло без водного дефіциту, і це
    вимір, а не брак доказу.

    Той самий код рахує і ціль, і кожне peer-поле еталона: іншого шляху до
    водної частки в продукті немає, тому розійтись методом між ціллю й
    порівнянням неможливо.
    """
    п = параметри or ВБ.параметри()
    ky = ky_культури(культура, п)
    if область != ОБЛАСТЬ_ВІДНОШЕННЯ:
        # Сезонний Ky і відношення однієї фази — різні величини. Тиха
        # підстановка саме тут колись і сталась, тому тут вона падає.
        raise E.InvalidEvidenceState(
            "%s: Ky у параметрах оголошений на ВЕСЬ вегетаційний період, "
            "тому його не можна множити на відношення області «%s»"
            % (ВІДМОВА_НЕ_ТА_ОБЛАСТЬ, область))
    if ky["provenance_class"] == KY_НЕМАЄ:
        return None, ВІДМОВА_KY_БЕЗ_ДЖЕРЕЛА, ky
    if відношення is None:
        return None, ВІДМОВА_НЕМА_ВІДНОШЕННЯ, ky
    стеля = float(п["пороги_розробника"]["максимум_втрати_від_води"])
    частка = ВБ.втрата_фао33(ky["ky"], float(відношення), стеля)
    if частка is None:
        return None, ВІДМОВА_НЕМА_ВІДНОШЕННЯ, ky
    return float(частка), None, ky


def водний_ефект(культура, відношення_сезону, експозиція_claim_id,
                 переносність, параметри=None, контекст_фази=None,
                 область=ОБЛАСТЬ_ВІДНОШЕННЯ):
    """Перенесений ефект водного дефіциту за FAO-33 · СЕЗОННА форма.

    ЩО ТУТ ВИПРАВЛЕНО. Раніше ця функція брала відношення ETa/ETc самої
    КРИТИЧНОЇ ФАЗИ й множила його на Ky з параметрів. Але ті Ky — періодні
    (FAO-33, табл. 1, увесь вегетаційний період), і стадії в джерелі не
    оголошено жодної. Сезонний нахил на фазному дефіциті — не та величина,
    яку калібрувало джерело, тож число виходило не джерельним.

    Тепер форма одна й узгоджена: сезонний Ky × сезонне ETa/ETc, обидва з
    того самого добового балансу FAO-56. Критична фаза лишається ВИДИМОЮ —
    як експозиція й доказ ЧАСУ, — але множником сезонного Ky не є.

    Повертає `(TransferredEffect | None, запис)`. Запис є ЗАВЖДИ: там, де
    числа немає, він несе код відмови й цитату джерела, через яке відмова
    настала.
    """
    п = параметри or ВБ.параметри()
    стеля = float(п["пороги_розробника"]["максимум_втрати_від_води"])
    частка, причина, ky = частка_води(культура, відношення_сезону, п, область)
    основа = {
        "effect_source": джерело_води(п),
        "water_method_id": МЕТОД_ВОДИ,
        "ky": ky,
        "ky_scope": "TOTAL_GROWING_PERIOD",
        "et_ratio_scope": область,
        "scopes_are_consistent": True,
        "max_loss_cap": стеля,
        "effect_is_computed_from_local_whole_season_ratio": True,
        "effect_is_a_literature_constant": False,
        # Критична фаза — доказ ЧАСУ, не множник.
        "critical_phase": dict(контекст_фази or {}),
        "critical_phase_is_the_quantitative_multiplier": False,
    }

    if причина == ВІДМОВА_KY_БЕЗ_ДЖЕРЕЛА:
        return None, dict(основа, numeric_effect=None,
                          refusal_reason=ВІДМОВА_KY_БЕЗ_ДЖЕРЕЛА,
                          refusal_explained=(
                              "джерело параметрів про Ky цієї культури каже "
                              "дослівно: %s. Таке число рахує стелю врожаю "
                              "методу А, але перенесеного причинного ефекту "
                              "з нього не виходить"
                              % (ky["ky_source"] or "оголошення немає")))
    if причина is not None or частка is None:
        return None, dict(основа, numeric_effect=None,
                          refusal_reason=ВІДМОВА_НЕМА_ВІДНОШЕННЯ,
                          refusal_explained=(
                              "водна функція FAO-33 стоїть на сезонному "
                              "ETa/ETc; без нього множити нема що"))

    if not (експозиція_claim_id or "").strip():
        raise E.InvalidEvidenceState(
            "перенесений ефект без локальної експозиції: E5-22 забороняє "
            "атрибуцію поля зовнішнім числом без відомої експозиції")

    if частка <= 0:
        return None, dict(основа, numeric_effect=0.0,
                          whole_season_eta_etc=відношення_сезону,
                          refusal_reason="NO_DEFICIT_NO_EFFECT",
                          refusal_explained=(
                              "сезонне ETa/ETc = %.3f; функція FAO-33 дає "
                              "нульову втрату" % відношення_сезону))

    # Нахил FAO-33 публікується ТОЧКОЮ, а не вилкою. Вигадати діапазон
    # навколо нього означало б повторити рівно ту помилку, яку цей модуль
    # виправляє, тому `low`/`high` лишаються порожні, а причина названа.
    ефект = E.TransferredEffect(
        source=E.SourceRef(
            source_id="FAO_33_DOORENBOS_KASSAM_1979",
            source_kind="PUBLISHED_METHOD",
            source_version=str(п.get("версія")),
            location="/культури/%s/ky" % культура),
        central=decimal.Decimal(str(round(частка, 6))),
        unit="fraction_of_attainable_yield",
        target_context="rainfed cropping; water deficit measured over the "
                       "WHOLE growing period as ETa/ETc of the FAO-56 daily "
                       "balance, matching the total-growing-period Ky the "
                       "parameters declare",
        transferability_state=переносність,
        local_exposure_reference=експозиція_claim_id,
        applicability=(
            "FAO-33 yield response to water applied with the "
            "total-growing-period Ky = %.2f (%s) to the locally computed "
            "whole-season ETa/ETc = %.3f; capped at %.2f by the product loss "
            "ceiling"
            % (ky["ky"], ky["provenance_class"], відношення_сезону, стеля)))
    return ефект, dict(
        основа,
        numeric_effect=float(частка),
        whole_season_eta_etc=відношення_сезону,
        range_declared=False,
        range_absent_reason="FAO_33_PUBLISHES_A_POINT_KY_NOT_A_BAND",
        refusal_reason=None)


# ── ІМЕНОВАНІ ВІДМОВИ · ДЛЯ ВСЬОГО ІНШОГО ─────────────────────────────────

_БЕЗ_ЧИСЛА = {
    "cause.soil_acidity_constraint": ВІДМОВА_АВТОРИТЕТ_ПОПЕРЕДНІЙ,
    "cause.phosphorus_limitation": ВІДМОВА_АВТОРИТЕТ_ПОПЕРЕДНІЙ,
    "cause.potassium_limitation": ВІДМОВА_АВТОРИТЕТ_ПОПЕРЕДНІЙ,
    "cause.magnesium_limitation": ВІДМОВА_АВТОРИТЕТ_ПОПЕРЕДНІЙ,
    "cause.sulfur_limitation": ВІДМОВА_АВТОРИТЕТ_ПОПЕРЕДНІЙ,
    "cause.cold_emergence_delay": ВІДМОВА_НЕМА_МОДЕЛІ,
    "cause.seedbed_moisture_limitation": ВІДМОВА_НЕМА_МОДЕЛІ,
    "cause.rotation_biological_pressure": ВІДМОВА_НЕМА_МОДЕЛІ,
    "cause.inversion_tillage_structure_degradation": ВІДМОВА_НЕМА_МОДЕЛІ,
    "cause.resistance_selection_pressure": ВІДМОВА_НЕМА_МОДЕЛІ,
}

_ПОЯСНЕННЯ = {
    ВІДМОВА_АВТОРИТЕТ_ПОПЕРЕДНІЙ: (
        "крива відгуку цього показника в продукті Є і цитована, але "
        "авторитет `soil_response` стоїть PROVISIONAL, джерело про свої "
        "числа каже «мають право розподіляти бюджет сили ґрунту й "
        "попереджати, і не мають права нічого забороняти», а індекс "
        "авторитету додає «за D01 ґрунт money-ready = 0». Бюджету сили "
        "ґрунту причинний рушій P1 не має, і будувати його тут означало б "
        "другий метод замість одного"),
    ВІДМОВА_НЕМА_МОДЕЛІ: (
        "опублікованої функції «експозиція → частка врожаю» під цю причину "
        "в продукті немає, а вигадати її виконавець права не має. "
        "Експозиція лишається видимою, ефект — невідомим"),
}


def без_числа(cause_id, п_ґрунту=None):
    """Чому ця причина числа не отримує. `None` — причина тут не оголошена."""
    код = _БЕЗ_ЧИСЛА.get(cause_id)
    if код is None:
        return None
    запис = {"cause_id": cause_id, "numeric_effect": None,
             "refusal_reason": код,
             "refusal_explained": _ПОЯСНЕННЯ[код],
             "external_evidence_removed_from_product": False}
    if код == ВІДМОВА_АВТОРИТЕТ_ПОПЕРЕДНІЙ:
        запис["effect_source"] = джерело_ґрунту(п_ґрунту)
    return запис


def провенанс(cause_id, запис=None, п_ґрунту=None):
    """Повний провенанс ефекту цієї причини — з числом або з відмовою."""
    основа = запис or без_числа(cause_id, п_ґрунту) or {
        "cause_id": cause_id, "numeric_effect": None,
        "refusal_reason": ВІДМОВА_НЕМА_МОДЕЛІ,
        "refusal_explained": _ПОЯСНЕННЯ[ВІДМОВА_НЕМА_МОДЕЛІ]}
    return dict(основа,
                cause_id=cause_id,
                library_version=ВЕРСІЯ,
                approval_state=E.ApprovalState.NOT_REVIEWED,
                owner_approved=False,
                is_local_measurement=False,
                placeholder_source_labels_present=False)


def доступні():
    """Причини, для яких цей модуль узагалі вміє порахувати число."""
    return frozenset({"cause.water_stress"})


def специфікація(параметри=None, п_ґрунту=None):
    п = параметри or ВБ.параметри()
    культури = sorted((п.get("культури") or {}))
    return {
        "library_version": ВЕРСІЯ,
        "causes_with_a_sourced_numeric_effect": sorted(доступні()),
        "causes_with_a_named_refusal": sorted(_БЕЗ_ЧИСЛА),
        "placeholder_literature_labels": 0,
        "invented_effect_fractions": 0,
        "every_number_traceable_to_a_named_source": True,
        "effect_class": E.EffectEvidenceClass.TRANSFERRED_EXTERNAL,
        "never_becomes_local_identified": True,
        "requires_known_local_exposure": True,
        "owner_approved": False,
        "approval_state": E.ApprovalState.NOT_REVIEWED,
        "water_method_id": МЕТОД_ВОДИ,
        "ky_scope": "TOTAL_GROWING_PERIOD",
        "et_ratio_scope": ОБЛАСТЬ_ВІДНОШЕННЯ,
        "seasonal_ky_applied_to_phase_only_ratio": False,
        "critical_phase_is_the_quantitative_multiplier": False,
        "critical_phase_remains_visible_as_timing_evidence": True,
        "one_water_loss_engine": "app/core/водний_баланс.втрата_фао33",
        "same_method_for_target_and_every_reference_peer": True,
        "water_effect_source": джерело_води(п),
        "soil_effect_source": джерело_ґрунту(п_ґрунту),
        "ky_provenance_by_crop": {
            культура: ky_культури(культура, п) for культура in культури},
        "crops_without_a_ky_source": sorted(
            культура for культура in культури
            if ky_культури(культура, п)["provenance_class"] == KY_НЕМАЄ),
        "refusal_reason_codes": sorted({
            ВІДМОВА_НЕМА_МОДЕЛІ, ВІДМОВА_KY_БЕЗ_ДЖЕРЕЛА,
            ВІДМОВА_АВТОРИТЕТ_ПОПЕРЕДНІЙ, ВІДМОВА_НЕМА_ВІДНОШЕННЯ}),
    }
