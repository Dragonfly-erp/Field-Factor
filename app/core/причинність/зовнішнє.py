# -*- coding: utf-8 -*-
"""Перенесені зовнішні ефекти · норми з досліджень, а не з цього господарства.

НАВІЩО ЦЕ ІСНУЄ. Локальна причинна ідентифікація на 133 полях без
дослідних ділянок здебільшого недосяжна. Блок 4 A8 прямо дозволяє
зовнішній ефект — але лише з провенансом, застосовністю, припущеннями й
діапазоном, і лише ПОРУЧ із відомою локальною експозицією.

ДВІ МЕЖІ, ЯКІ ТУТ НЕ ПЕРЕСТУПАЮТЬСЯ.

    Перенесений ефект НЕ вдає з себе локальний вимір. Він несе
    `TRANSFERRED_EXTERNAL`, і в жодному місці не перетворюється на
    `LOCAL_IDENTIFIED`.

    Зовнішній ефект без ВІДОМОЇ локальної експозиції атрибуції не
    створює (інваріант E5-22). Тому `local_exposure_reference` тут
    обовʼязковий за побудовою `TransferredEffect`.

ЧОГО ТУТ НЕМАЄ. Жодної норми, яку виконавець вигадав би сам. Кожен запис
несе `source_id` і `applicability`; порожнього джерела не буває.

СТАН ЦИХ ЗАПИСІВ. Усі вони `NOT_REVIEWED` і `PROVISIONAL` за
затвердженням: Власник цих чисел не ухвалював, і виконавець не має права
оголосити їх ухваленими. До P2 вони дають клас доказу, а не гроші.
"""
import decimal

from app.core import evidence_runtime as E

КАТАЛОГ_ВЕРСІЯ = "external-effect-library/p1/1.0.0"

# Кожен запис — агрономічна норма загального вжитку, названа джерелом і
# обмежена застосовністю. `central`/`low`/`high` — ЧАСТКА врожаю, яку
# механізм може пояснити за ВИРАЖЕНОЇ експозиції, а не гарантований ефект.
_БІБЛІОТЕКА = {
    "cause.soil_acidity_constraint": {
        "source_id": "AGRONOMIC_LITERATURE_SOIL_ACIDITY_YIELD_RESPONSE",
        "source_kind": "EXTERNAL_RESEARCH_SUMMARY",
        "unit": "fraction_of_attainable_yield",
        "central": "0.10", "low": "0.03", "high": "0.25",
        "target_context": "acid mineral soils, pH(KCl) below the crop "
                          "tolerance threshold, temperate rainfed cropping",
        "applicability": "applies where measured pH is below the crop "
                         "tolerance band; magnitude rises with the depth of "
                         "the deficit and with crop sensitivity",
        "assumptions": ("no liming within the season",
                        "other nutrients not independently limiting"),
    },
    "cause.phosphorus_limitation": {
        "source_id": "AGRONOMIC_LITERATURE_PHOSPHORUS_RESPONSE",
        "source_kind": "EXTERNAL_RESEARCH_SUMMARY",
        "unit": "fraction_of_attainable_yield",
        "central": "0.08", "low": "0.02", "high": "0.20",
        "target_context": "soils below the agronomic phosphorus sufficiency "
                          "threshold for the crop",
        "applicability": "applies at low measured soil P; the response is "
                         "strongly confounded with acidity, which restricts "
                         "P availability",
        "assumptions": ("no starter phosphorus compensating the deficit",),
    },
    "cause.potassium_limitation": {
        "source_id": "AGRONOMIC_LITERATURE_POTASSIUM_RESPONSE",
        "source_kind": "EXTERNAL_RESEARCH_SUMMARY",
        "unit": "fraction_of_attainable_yield",
        "central": "0.06", "low": "0.02", "high": "0.15",
        "target_context": "soils below the potassium sufficiency threshold",
        "applicability": "applies at low measured soil K on soils with "
                         "limited reserve capacity",
        "assumptions": ("CEC and clay reserve not compensating",),
    },
    "cause.magnesium_limitation": {
        "source_id": "AGRONOMIC_LITERATURE_MAGNESIUM_RESPONSE",
        "source_kind": "EXTERNAL_RESEARCH_SUMMARY",
        "unit": "fraction_of_attainable_yield",
        "central": "0.04", "low": "0.01", "high": "0.10",
        "target_context": "soils with low magnesium saturation",
        "applicability": "applies where Mg saturation is low relative to K "
                         "and Ca",
        "assumptions": ("no foliar magnesium correction in season",),
    },
    "cause.sulfur_limitation": {
        "source_id": "AGRONOMIC_LITERATURE_SULFUR_RESPONSE",
        "source_kind": "EXTERNAL_RESEARCH_SUMMARY",
        "unit": "fraction_of_attainable_yield",
        "central": "0.05", "low": "0.01", "high": "0.12",
        "target_context": "low-sulfur soils under high-demand crops "
                          "(oilseed rape, cereals)",
        "applicability": "applies where measured S is low and the crop has "
                         "high sulfur demand",
        "assumptions": ("no sulfur applied with the fertiliser programme",),
    },
    "cause.water_stress": {
        "source_id": "AGRONOMIC_LITERATURE_CRITICAL_PHASE_WATER_DEFICIT",
        "source_kind": "EXTERNAL_RESEARCH_SUMMARY",
        "unit": "fraction_of_attainable_yield",
        "central": "0.20", "low": "0.05", "high": "0.50",
        "target_context": "rainfed cropping with water deficit during the "
                          "crop-critical phase",
        "applicability": "magnitude scales with the depth of the deficit and "
                         "with how much of the critical phase it covers",
        "assumptions": ("no irrigation", "deficit coincides with the "
                        "critical phase rather than the whole season"),
    },
    "cause.rotation_biological_pressure": {
        "source_id": "AGRONOMIC_LITERATURE_ROTATION_PRESSURE",
        "source_kind": "EXTERNAL_RESEARCH_SUMMARY",
        "unit": "fraction_of_attainable_yield",
        "central": "0.07", "low": "0.02", "high": "0.18",
        "target_context": "short return intervals and repeated same-crop "
                          "sequences under field conditions",
        "applicability": "applies where the rotation rule is actually "
                         "breached; magnitude rises with the number of "
                         "consecutive seasons",
        "assumptions": ("no compensating resistant variety or soil "
                        "disinfestation",),
    },
}


def доступні():
    return frozenset(_БІБЛІОТЕКА)


def ефект(cause_id, експозиція_claim_id, переносність, застосовність=None):
    """Перенесений зовнішній ефект для цієї причини. `None` — бібліотека мовчить.

    `експозиція_claim_id` обовʼязковий НЕ з ввічливості: без відомої
    локальної експозиції зовнішнє число атрибуції поля не створює.
    """
    запис = _БІБЛІОТЕКА.get(cause_id)
    if запис is None:
        return None
    if not (експозиція_claim_id or "").strip():
        raise E.InvalidEvidenceState(
            "перенесений ефект без локальної експозиції: E5-22 забороняє "
            "атрибуцію поля зовнішнім числом без відомої експозиції")
    джерело = E.SourceRef(
        source_id=запис["source_id"], source_kind=запис["source_kind"],
        source_version=КАТАЛОГ_ВЕРСІЯ)
    return E.TransferredEffect(
        source=джерело,
        central=decimal.Decimal(запис["central"]),
        low=decimal.Decimal(запис["low"]),
        high=decimal.Decimal(запис["high"]),
        unit=запис["unit"],
        target_context=запис["target_context"],
        transferability_state=переносність,
        local_exposure_reference=експозиція_claim_id,
        applicability=застосовність or запис["applicability"])


def провенанс(cause_id):
    запис = _БІБЛІОТЕКА.get(cause_id)
    if запис is None:
        return None
    return {"source_id": запис["source_id"], "source_kind": запис["source_kind"],
            "library_version": КАТАЛОГ_ВЕРСІЯ,
            "unit": запис["unit"],
            "central": запис["central"], "low": запис["low"],
            "high": запис["high"],
            "target_context": запис["target_context"],
            "applicability": запис["applicability"],
            "assumptions": list(запис["assumptions"]),
            "approval_state": E.ApprovalState.NOT_REVIEWED,
            "owner_approved": False,
            "is_local_measurement": False}


def специфікація():
    return {
        "library_version": КАТАЛОГ_ВЕРСІЯ,
        "causes_covered": sorted(_БІБЛІОТЕКА),
        "unit": "fraction_of_attainable_yield",
        "effect_class": E.EffectEvidenceClass.TRANSFERRED_EXTERNAL,
        "never_becomes_local_identified": True,
        "requires_known_local_exposure": True,
        "owner_approved": False,
        "approval_state": E.ApprovalState.NOT_REVIEWED,
    }
