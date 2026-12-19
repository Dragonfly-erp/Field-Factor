# -*- coding: utf-8 -*-
"""Перекладач legacy → канонічна тожсамість · машинне представлення Блоку 5.

ЩО ЦЕ. Одне місце, яке відповідає: «оцей старий ключ — це що канонічно, з
якою операцією міграції, з якою роллю в грошах і чого йому бракує, щоб
відповідь була однозначною».

ЩО ЦЕ НЕ Є. Це **НЕ** міграція споживачів. Жоден legacy-модуль цей адаптер
не імпортує і в цьому кроці не буде: `механізми.py`, `причини.py`,
`площини_поля.py`, `фактор_господарства.py`, `звіт_дані.py`, `інсайти.py`,
Radar A/B, екрани 03 / 04 і конвеєр Report лишаються незмінними. Адаптер
читає лише власна сторожа. Переключення першого споживача авторизує B6.5.

ВЛАДА МАПИ — ЛИШЕ ЗАЛОЧЕНІ ДОКУМЕНТИ:

    docs/FIELDFACTOR_MIGRATION_MATRIX_CONTRACT_V1_1_DRAFT.md   §7.1–7.8, §9, §10
    docs/FIELDFACTOR_CANONICAL_CATALOG_V1_0.md                 тожсамість цілей
    docs/FIELDFACTOR_CANONICAL_CATALOG_EXTENSION_V1_1_DRAFT.md тожсамість цілей
    docs/FIELDFACTOR_SEMANTIC_CONTRACT_V1_1.md                 типи, §19 площини
    docs/FIELDFACTOR_EVIDENCE_DATA_STATE_CONTRACT_V1_0.md      §D кросвок доказу

Мапа НЕ виводиться з назв. Ні за префіксом, ні за схожістю рядків, ні за
здоровим глуздом виконавця: кожен із 127 рядків стоїть тут рівно тому, що
його оголошує таблиця Блоку 5, і сторожа розбирає ті самі таблиці й
порівнює **множинами квалійфікованих ключів**, а не кількістю.

ГОЛОВНЕ ПРАВИЛО ОДНОЗНАЧНОСТІ (Блок 5 §5, GO §39):

    Мапа «один до багатьох» НЕ обирає перший таргет.

`Г1 / pH` розкладається на пʼять канонічних сутностей — три методи
виміру, стан і причину. Віддати з них «перший» означало б тихо вирішити
за споживача, який саме метод pH він мав на увазі. Тому такий рядок має
стан `CONTEXT_REQUIRED`, а `resolve_canonical_target` без достатнього
контексту **падає**. Функції «взяти перший» у модулі немає.
"""
import types
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from app.core import canonical_registry as R
from app.core import evidence_runtime as E

__all__ = [
    "AdapterError", "UnknownLegacySystem", "UnknownLegacyId",
    "AmbiguousLegacyMapping", "RetiredLegacyIdentity",
    "LegacySystem", "MigrationAction", "AmbiguityState", "MoneyPermission",
    "ДОЗВОЛЕНІ_СИСТЕМИ", "ДОЗВОЛЕНІ_ДІЇ", "ДОЗВОЛЕНІ_СТАНИ_ОДНОЗНАЧНОСТІ",
    "ДІЇ_БЕЗ_ПРИЧИННИХ_ГРОШЕЙ", "ЛЕГАСІ_ПЛОЩИНИ",
    "LegacyResolution", "EvidenceCrosswalk",
    "resolve", "find", "resolve_canonical_target", "resolve_evidence_term",
    "all_resolutions", "all_evidence_terms", "legacy_keys",
    "resolution_counts", "validate_adapter",
]


class AdapterError(Exception):
    """Базова помилка перекладача."""


class UnknownLegacySystem(AdapterError):
    """Система поза переліком Блоку 5 §6."""


class UnknownLegacyId(KeyError):
    """Legacy-ключ не оголошений матрицею. Адаптер НІКОЛИ не вигадує мапи."""


class AmbiguousLegacyMapping(AdapterError):
    """Мапа один-до-багатьох без достатнього контексту.

    Це не збій адаптера, а відмова вирішувати за споживача. Перший таргет
    не віддається (Блок 5 §5, GO §39).
    """


class RetiredLegacyIdentity(AdapterError):
    """Сутність вилучена контрактом і канонічної тожсамості не отримує."""


# ── СИСТЕМИ · Блок 5 §6 і §7 ─────────────────────────────────────────
#
# Кожна система — власний namespace. Блок 5 §16, ворота 4, прямо вимагає
# обліковувати 17 рядків origin Report **у своєму** namespace і не
# вважати локальні 19 origin-перевіреними. Тому `холодний_старт` у Product
# і `холодний_старт` у Report — два різні legacy-ключі, а не один.
class LegacySystem:
    PRODUCT_MECHANISMS = "PRODUCT_MECHANISMS"        # §7.1 · 19
    REPORT_MECHANISMS = "REPORT_MECHANISMS"          # §7.2 · 17
    SCREEN_03_CRITERIA = "SCREEN_03_CRITERIA"        # §7.3 · 25
    RADAR_A = "RADAR_A"                              # §7.4 · 7
    RADAR_B = "RADAR_B"                              # §7.5 · 5
    SCREEN_04_LEVERS = "SCREEN_04_LEVERS"            # §7.6 · 21
    SCREEN_04_PROBLEMS = "SCREEN_04_PROBLEMS"        # §7.7 · 18
    SCREEN_04_TOOLS = "SCREEN_04_TOOLS"              # §7.8 · 15
    PLANES = "PLANES"                                # §10 · 5
    EVIDENCE_VOCABULARY = "EVIDENCE_VOCABULARY"      # §9 · Блок 4 §D


ДОЗВОЛЕНІ_СИСТЕМИ: frozenset = frozenset({
    LegacySystem.PRODUCT_MECHANISMS, LegacySystem.REPORT_MECHANISMS,
    LegacySystem.SCREEN_03_CRITERIA, LegacySystem.RADAR_A,
    LegacySystem.RADAR_B, LegacySystem.SCREEN_04_LEVERS,
    LegacySystem.SCREEN_04_PROBLEMS, LegacySystem.SCREEN_04_TOOLS,
    LegacySystem.PLANES, LegacySystem.EVIDENCE_VOCABULARY,
})


# ── ОПЕРАЦІЇ МІГРАЦІЇ ────────────────────────────────────────────────
#
# Міграція — не `old_id → new_id`. Вона несе операцію, і саме операція
# каже, що з тожсамістю сталося. Точні слова документа зберігаються
# окремо в `source_operation`, тому нічого зі формулювань Блоку 5 не
# губиться при зведенні до цього словника.
class MigrationAction:
    KEEP = "KEEP"
    RENAME = "RENAME"
    REKEY = "REKEY"
    MERGE = "MERGE"
    SPLIT = "SPLIT"
    RECLASSIFY = "RECLASSIFY"
    SIGNAL_ONLY = "SIGNAL_ONLY"
    PRESENTATION_ONLY = "PRESENTATION_ONLY"
    ACTION_ONLY = "ACTION_ONLY"
    DERIVED_ONLY = "DERIVED_ONLY"
    ALIAS = "ALIAS"
    RETIRE = "RETIRE"
    BLOCKED = "BLOCKED"
    REPLACE = "REPLACE"


ДОЗВОЛЕНІ_ДІЇ: frozenset = frozenset({
    MigrationAction.KEEP, MigrationAction.RENAME, MigrationAction.REKEY,
    MigrationAction.MERGE, MigrationAction.SPLIT,
    MigrationAction.RECLASSIFY, MigrationAction.SIGNAL_ONLY,
    MigrationAction.PRESENTATION_ONLY, MigrationAction.ACTION_ONLY,
    MigrationAction.DERIVED_ONLY, MigrationAction.ALIAS,
    MigrationAction.RETIRE, MigrationAction.BLOCKED,
    MigrationAction.REPLACE,
})

# Операції, за яких жодна ціль НЕ МОЖЕ бути власником причинних грошей.
# Блок 3 §22 і Блок 5 §16, ворота 11: T1 / T2 / сигнали / осі радара /
# критерії / дії / domain tags історичної причинної втрати не бронюють.
ДІЇ_БЕЗ_ПРИЧИННИХ_ГРОШЕЙ: frozenset = frozenset({
    MigrationAction.SIGNAL_ONLY, MigrationAction.PRESENTATION_ONLY,
    MigrationAction.ACTION_ONLY, MigrationAction.DERIVED_ONLY,
    MigrationAction.RETIRE, MigrationAction.BLOCKED,
})


class AmbiguityState:
    """Чи відповідь однозначна без додаткового контексту.

    RESOLVED_SINGLE   — рівно одна канонічна ціль;
    CONTEXT_REQUIRED  — цілей кілька; споживач мусить назвати, яку саме;
    NO_CANONICAL_TARGET — цілі немає: роль вилучена контрактом.
    """
    RESOLVED_SINGLE = "RESOLVED_SINGLE"
    CONTEXT_REQUIRED = "CONTEXT_REQUIRED"
    NO_CANONICAL_TARGET = "NO_CANONICAL_TARGET"


ДОЗВОЛЕНІ_СТАНИ_ОДНОЗНАЧНОСТІ: frozenset = frozenset({
    AmbiguityState.RESOLVED_SINGLE, AmbiguityState.CONTEXT_REQUIRED,
    AmbiguityState.NO_CANONICAL_TARGET,
})


class MoneyPermission:
    """Наслідок мапи для права на історичні причинні гроші.

    NONE                  — жодна ціль не буває власником;
    CAUSE_TARGET_PRESENT  — серед цілей є придатна Cause. Це **НЕ** дозвіл
                            бронювати: дозвіл дають гейти доказу Блоку 4 по
                            кожному claim окремо (леджер B6.3).
    """
    NONE = "NONE"
    CAUSE_TARGET_PRESENT = "CAUSE_TARGET_PRESENT"


# ── ЛЕГАСІ-ПЛОЩИНИ · Блок 1 §19, Блок 5 §10, борг D07 ────────────────
#
# Пʼять чинних площин `app/core/площини_поля.py::МЕХ.ПОРЯДОК_ПЛОЩИН`.
# Блок 1 §19: `PLANE IS NOT A CANONICAL SEMANTIC ENTITY`. Блок 5 §10:
# площини можуть лишатись display grouping **без другого грошового
# леджера**.
#
# ЧОМУ ТУТ НЕМА ВІДОБРАЖЕННЯ ПЛОЩИНА → DOMAIN_TAG. Блок 1 §19 називає
# дозволені назви domain tag, але **таблиці «ця площина = цей tag» не
# залочено ніде**. Скласти її тут означало б вигадати мапу, а GO §36
# забороняє виводити мапу з чогось, крім залочених документів. Тому
# площина розвʼязується як `RETIRE` канонічної роли з нулем канонічних
# цілей і прапорцем «групування показу дозволене».
ЛЕГАСІ_ПЛОЩИНИ: Tuple[str, ...] = (
    "сезонне_вікно",
    "ґрунтове_середовище",
    "живлення",
    "культура_сівозміна",
    "виконання_технології",
)


# ── ЗАПИС РОЗВʼЯЗАННЯ ────────────────────────────────────────────────

@dataclass(frozen=True)
class LegacyResolution:
    """Незмінний результат розвʼязання одного legacy-ключа.

    Несе не `old → new`, а все, що потрібно споживачеві, щоб не помилитись:
    операцію, цілі, семантичні ролі цілей, наслідок для грошей, потрібний
    контекст, стан вилучення й **дослівну** операцію з документа.
    """
    legacy_system: str
    legacy_row_id: str
    legacy_id: str
    migration_action: str
    canonical_targets: Tuple[str, ...]
    ambiguity_state: str
    money_permission: str
    requires_context: bool
    source_contract: str
    source_section: str
    source_operation: str
    retired: bool = False
    blocked: bool = False
    presentation_grouping_allowed: bool = False
    forbidden_targets: Tuple[str, ...] = ()
    notes: str = ""

    def __post_init__(self):
        E.ensure_in_vocabulary(self.legacy_system, ДОЗВОЛЕНІ_СИСТЕМИ,
                               "legacy_system")
        E.ensure_in_vocabulary(self.migration_action, ДОЗВОЛЕНІ_ДІЇ,
                               "migration_action")
        E.ensure_in_vocabulary(self.ambiguity_state,
                               ДОЗВОЛЕНІ_СТАНИ_ОДНОЗНАЧНОСТІ,
                               "ambiguity_state")
        if self.money_permission not in (MoneyPermission.NONE,
                                         MoneyPermission.CAUSE_TARGET_PRESENT):
            raise AdapterError("money_permission %r поза словником"
                               % (self.money_permission,))

        # Кожна ціль мусить існувати в канонічному реєстрі. Мапа на
        # неіснуючий ID — це не мапа (Блок 5 §16, ворота 1 і 3).
        for ц in self.canonical_targets:
            R.get_entity(ц)
        for ц in self.forbidden_targets:
            R.get_entity(ц)
        якщо_спільне = set(self.canonical_targets) & set(self.forbidden_targets)
        if якщо_спільне:
            raise AdapterError(
                "ціль одночасно дозволена й заборонена: %s"
                % sorted(якщо_спільне))
        if len(set(self.canonical_targets)) != len(self.canonical_targets):
            raise AdapterError("повторена канонічна ціль у рядку %s"
                               % self.legacy_row_id)

        # Стан однозначності виводиться з КІЛЬКОСТІ цілей, а не
        # оголошується окремо: розійтися нічому.
        очік = (AmbiguityState.NO_CANONICAL_TARGET
                if not self.canonical_targets
                else AmbiguityState.RESOLVED_SINGLE
                if len(self.canonical_targets) == 1
                else AmbiguityState.CONTEXT_REQUIRED)
        if self.ambiguity_state != очік:
            raise AdapterError(
                "рядок %s: цілей %d, а стан оголошено %s замість %s"
                % (self.legacy_row_id, len(self.canonical_targets),
                   self.ambiguity_state, очік))
        if self.requires_context != (
                self.ambiguity_state == AmbiguityState.CONTEXT_REQUIRED):
            raise AdapterError(
                "рядок %s: requires_context розходиться зі станом"
                % self.legacy_row_id)

        # ЖОДНА ЦІЛЬ SIGNAL_ONLY / ACTION_ONLY / PRESENTATION_ONLY НЕ
        # БУВАЄ ВЛАСНИКОМ ПРИЧИННИХ ГРОШЕЙ (Блок 3 §22, Блок 5 ворота 11).
        причинні = [ц for ц in self.canonical_targets
                    if R.get_entity(ц).historical_money_role
                    == R.MoneyRole.CAUSE_ELIGIBLE]
        if self.migration_action in ДІЇ_БЕЗ_ПРИЧИННИХ_ГРОШЕЙ and причинні:
            raise AdapterError(
                "операція %s рядка %s має придатну до грошей ціль %s"
                % (self.migration_action, self.legacy_row_id, причинні))
        очік_гроші = (MoneyPermission.CAUSE_TARGET_PRESENT if причинні
                      else MoneyPermission.NONE)
        if self.money_permission != очік_гроші:
            raise AdapterError(
                "рядок %s: наслідок для грошей оголошено %s замість %s"
                % (self.legacy_row_id, self.money_permission, очік_гроші))

        # Вилучена сутність канонічної тожсамості не отримує (GO §40).
        if self.retired and self.canonical_targets:
            raise AdapterError(
                "рядок %s вилучений, але має канонічні цілі %s"
                % (self.legacy_row_id, list(self.canonical_targets)))

        # `PLANE` не відроджується як семантичний тип НІ ЗА ЯКИХ УМОВ.
        for ц in self.canonical_targets:
            if R.get_entity(ц).semantic_type == "PLANE":
                raise AdapterError("ціль %s має тип PLANE" % ц)

    @property
    def target_semantic_types(self) -> Tuple[str, ...]:
        """Типи цілей — із реєстру, а не оголошені вдруге."""
        return tuple(R.get_entity(ц).semantic_type
                     for ц in self.canonical_targets)

    @property
    def cause_targets(self) -> Tuple[str, ...]:
        return tuple(ц for ц in self.canonical_targets
                     if R.get_entity(ц).semantic_type == R.SemanticType.CAUSE)


# ── КРОСВОК СЛОВНИКА ДОКАЗУ · Блок 5 §9, Блок 4 §D ──────────────────

@dataclass(frozen=True)
class EvidenceCrosswalk:
    """Переклад legacy-слова доказу в координати Блоку 4.

    Найважливіше тут — те, чого НЕМА: жодне legacy-слово не зводиться до
    одного вигаданого enum, якщо воно змішує кілька понять. `оцінено`,
    `за правилом`, `даних немає`, `не розраховується`, `approved=false`,
    `підтверджено на господарстві` і `доведено` віддають **кілька**
    можливих координат зі станом `CONTEXT_REQUIRED` — тобто вимагають
    аудиту фактичного шляху коду, а не пошуку-заміни слів.

    Координати тримаються ОКРЕМИМИ полями. Це не примха: `даних немає`
    стосується доступності, `модель` — походження, `True/False/None` —
    знахідки, `provisional` — затвердження. Звести їх в одне поле означало
    б відтворити той самий універсальний `status`, який Блок 4 §I1
    забороняє.
    """
    legacy_term: str
    migration_action: str
    data_states: Tuple[str, ...] = ()
    origin_types: Tuple[str, ...] = ()
    finding_states: Tuple[str, ...] = ()
    approval_states: Tuple[str, ...] = ()
    missing_reasons: Tuple[str, ...] = ()
    effect_classes: Tuple[str, ...] = ()
    requires_context: bool = False
    retired_as_canonical: bool = False
    is_evidence_class: bool = True
    notes: str = ""

    def __post_init__(self):
        E.ensure_in_vocabulary(self.migration_action, ДОЗВОЛЕНІ_ДІЇ,
                               "migration_action")
        for v in self.data_states:
            E.ensure_in_vocabulary(v, E.ДОЗВОЛЕНІ_СТАНИ_ДАНИХ, "data_state")
        for v in self.origin_types:
            E.ensure_in_vocabulary(v, E.ДОЗВОЛЕНІ_ПОХОДЖЕННЯ, "origin_type")
        for v in self.finding_states:
            E.ensure_in_vocabulary(v, E.ДОЗВОЛЕНІ_ЗНАХІДКИ, "finding_state")
        for v in self.approval_states:
            E.ensure_in_vocabulary(v, E.ДОЗВОЛЕНІ_СТАНИ_ЗАТВЕРДЖЕННЯ,
                                   "approval_state")
        for v in self.missing_reasons:
            E.ensure_in_vocabulary(v, E.ДОЗВОЛЕНІ_ПРИЧИНИ_ВІДСУТНОСТІ,
                                   "missing_reason")
        for v in self.effect_classes:
            E.ensure_in_vocabulary(v, E.ДОЗВОЛЕНІ_КЛАСИ_ЕФЕКТУ,
                                   "effect_evidence_class")
        усі = (self.data_states + self.origin_types + self.finding_states
               + self.approval_states + self.missing_reasons
               + self.effect_classes)
        if self.retired_as_canonical and усі:
            raise AdapterError(
                "%r вилучено як канонічний стан, але має координати"
                % self.legacy_term)
        if not self.retired_as_canonical and not усі:
            raise AdapterError(
                "%r не дає жодної координати і не вилучений" % self.legacy_term)
        # Кілька можливих координат В ОДНІЙ ОСІ — це неоднозначність, і
        # вона мусить бути оголошена, а не тихо розвʼязана першим
        # значенням.
        багато = max((len(self.data_states), len(self.origin_types),
                      len(self.finding_states), len(self.approval_states),
                      len(self.missing_reasons), len(self.effect_classes)))
        if багато > 1 and not self.requires_context:
            raise AdapterError(
                "%r має %d значень в одній осі без requires_context"
                % (self.legacy_term, багато))


# ══ МАТРИЦЯ · 127 рядків, дослівно з Блоку 5 §7.1–7.8 ════════════════
#
# Формат рядка:
#   (система, row_id, legacy_id, цілі, операція, дослівна операція документа)
#
# Рядки не згенеровані з назв і не вгадані: кожен відповідає рядку
# таблиці залоченого контракту, і сторожа доводить збіг МНОЖИНАМИ
# квалійфікованих ключів `(система, row_id, legacy_id)` та множинами
# цілей у кожному рядку.
_МАТРИЦЯ = (
    # ── PRODUCT_MECHANISMS · Блок 5 §7.1
    ("PRODUCT_MECHANISMS", "M01", "П1 / холодний_старт", ("exposure.cold_soil_at_sowing", "cause.cold_emergence_delay"),
     MigrationAction.SPLIT, "SPLIT · Окремо exposure та effect; температура/дата не власники грошей."),
    ("PRODUCT_MECHANISMS", "M02", "П2 / сухий_старт", ("exposure.dry_start", "cause.seedbed_moisture_limitation"),
     MigrationAction.SPLIT, "SPLIT · Вікно старту, spatial support і crop-year не губляться."),
    ("PRODUCT_MECHANISMS", "M03", "П3 / посуха_в_критичну", ("exposure.critical_phase_water_deficit", "cause.water_stress"),
     MigrationAction.SPLIT, "SPLIT · Фазова експозиція не є уже встановленим effect."),
    ("PRODUCT_MECHANISMS", "M04", "П4 / мало_опадів_у_критичну", ("exposure.critical_phase_low_precipitation",),
     MigrationAction.RENAME, "RENAME · Недостатні опади не є автоматично водним стресом."),
    ("PRODUCT_MECHANISMS", "M05", "П5 / опади_нерівно", ("exposure.irregular_precipitation", "cause.water_stress"),
     MigrationAction.SPLIT, "SPLIT · Посилання на water_stress — можливий causal path, не копія finding."),
    ("PRODUCT_MECHANISMS", "M06", "Т1 / невідповідність", ("signal.crop_field_mismatch",),
     MigrationAction.SIGNAL_ONLY, "SIGNAL_ONLY · Прибрати Cause-role; діагностичний contrast зберегти."),
    ("PRODUCT_MECHANISMS", "M07", "Т2 / провали_під_слабкою", ("signal.crop_massif_underperformance",),
     MigrationAction.SIGNAL_ONLY, "SIGNAL_ONLY · Не переносити стару суму в canonical causal ledger."),
    ("PRODUCT_MECHANISMS", "M08", "Т3 / монокультура_3", ("indicator.consecutive_crop_years", "violation.consecutive_same_crop", "cause.rotation_biological_pressure"),
     MigrationAction.SPLIT, "SPLIT · Виявлене порушення не доводить downstream damage."),
    ("PRODUCT_MECHANISMS", "M09", "Т4 / соняшник_повернення", ("indicator.crop_return_interval", "violation.crop_return_interval", "cause.rotation_biological_pressure"),
     MigrationAction.SPLIT, "SPLIT · Crop/host context зберегти; не додавати другий повний ефект до T3."),
    ("PRODUCT_MECHANISMS", "M10", "Т5 / баланс_відємний", ("indicator.phosphorus_balance", "indicator.potassium_balance"),
     MigrationAction.SPLIT, "SPLIT · P та K окремо; зберегти P/P2O5 і K/K2O basis. Не добривна норма."),
    ("PRODUCT_MECHANISMS", "M11", "Т6 / тріазоли_за_сезон", ("indicator.same_moa_applications_per_season", "violation.moa_rotation_rule", "cause.resistance_selection_pressure"),
     MigrationAction.SPLIT, "SPLIT · application/event/MOA dimensions; не підтверджена резистентність."),
    ("PRODUCT_MECHANISMS", "M12", "Т7 / оранка_3", ("indicator.ploughing_season_count", "indicator.ploughing_share", "violation.frequent_inversion_tillage", "cause.inversion_tillage_structure_degradation"),
     MigrationAction.SPLIT, "SPLIT · CW-02: count і share різні; частка лише з явним denominator."),
    ("PRODUCT_MECHANISMS", "M13", "Г1 / pH", ("indicator.ph_kcl", "indicator.ph_h2o", "indicator.buffer_ph", "state.soil_acidity", "cause.soil_acidity_constraint"),
     MigrationAction.SPLIT, "SPLIT · Метод pH KCl/H2O/buffer не взаємозамінний."),
    ("PRODUCT_MECHANISMS", "M14", "Г2 / N", ("indicator.nitrogen_rate", "indicator.nitrogen_rate_reference", "indicator.nitrogen_overspend", "practice.fertilizer_application", "violation.nitrogen_rate_rule"),
     MigrationAction.SPLIT, "SPLIT / RETIRE_CAUSE_ROLE · Не мапити прямо в cause.nitrogen_limitation; окремий resource contour."),
    ("PRODUCT_MECHANISMS", "M15", "Г3 / P", ("indicator.soil_phosphorus", "state.soil_phosphorus_supply", "cause.phosphorus_limitation"),
     MigrationAction.SPLIT, "SPLIT · Вимір/стан/ефект різні; метод аналізу і D1 не губляться."),
    ("PRODUCT_MECHANISMS", "M16", "Г4 / K", ("indicator.soil_potassium", "state.soil_potassium_supply", "cause.potassium_limitation"),
     MigrationAction.SPLIT, "SPLIT · Не дублювати water-stress effect."),
    ("PRODUCT_MECHANISMS", "M17", "Г5 / Mg", ("indicator.soil_magnesium", "state.soil_magnesium_supply", "cause.magnesium_limitation"),
     MigrationAction.SPLIT, "SPLIT · Слот існує незалежно від наявності у Report/origin."),
    ("PRODUCT_MECHANISMS", "M18", "Г6 / S", ("indicator.soil_sulfur", "state.soil_sulfur_supply", "cause.sulfur_limitation"),
     MigrationAction.SPLIT, "SPLIT · Не прирівнювати різні threshold families."),
    ("PRODUCT_MECHANISMS", "M19", "Г7 / органіка", ("indicator.organic_matter", "state.soil_organic_matter"),
     MigrationAction.SPLIT, "SPLIT · Downstream water/structure cascade, а не самостійний повний OM money."),

    # ── REPORT_MECHANISMS · Блок 5 §7.2
    ("REPORT_MECHANISMS", "R01", "холодний_старт", ("exposure.cold_soil_at_sowing", "cause.cold_emergence_delay"),
     MigrationAction.SPLIT, "SPLIT · Окремо exposure та effect; температура/дата не власники грошей."),
    ("REPORT_MECHANISMS", "R02", "сухий_старт", ("exposure.dry_start", "cause.seedbed_moisture_limitation"),
     MigrationAction.SPLIT, "SPLIT · Вікно старту, spatial support і crop-year не губляться."),
    ("REPORT_MECHANISMS", "R03", "посуха_в_критичну", ("exposure.critical_phase_water_deficit", "cause.water_stress"),
     MigrationAction.SPLIT, "SPLIT · Фазова експозиція не є уже встановленим effect."),
    ("REPORT_MECHANISMS", "R04", "мало_опадів_у_критичну", ("exposure.critical_phase_low_precipitation",),
     MigrationAction.RENAME, "RENAME · Недостатні опади не є автоматично водним стресом."),
    ("REPORT_MECHANISMS", "R05", "опади_нерівно", ("exposure.irregular_precipitation", "cause.water_stress"),
     MigrationAction.SPLIT, "SPLIT · Посилання на water_stress — можливий causal path, не копія finding."),
    ("REPORT_MECHANISMS", "R06", "невідповідність", ("signal.crop_field_mismatch",),
     MigrationAction.SIGNAL_ONLY, "SIGNAL_ONLY · Прибрати Cause-role; діагностичний contrast зберегти."),
    ("REPORT_MECHANISMS", "R07", "провали_під_слабкою", ("signal.crop_massif_underperformance",),
     MigrationAction.SIGNAL_ONLY, "SIGNAL_ONLY · Не переносити стару суму в canonical causal ledger."),
    ("REPORT_MECHANISMS", "R08", "монокультура_3", ("indicator.consecutive_crop_years", "violation.consecutive_same_crop", "cause.rotation_biological_pressure"),
     MigrationAction.SPLIT, "SPLIT · Виявлене порушення не доводить downstream damage."),
    ("REPORT_MECHANISMS", "R09", "соняшник_повернення", ("indicator.crop_return_interval", "violation.crop_return_interval", "cause.rotation_biological_pressure"),
     MigrationAction.SPLIT, "SPLIT · Crop/host context зберегти; не додавати другий повний ефект до T3."),
    ("REPORT_MECHANISMS", "R10", "баланс_відємний", ("indicator.phosphorus_balance", "indicator.potassium_balance"),
     MigrationAction.SPLIT, "SPLIT · P та K окремо; зберегти P/P2O5 і K/K2O basis. Не добривна норма."),
    ("REPORT_MECHANISMS", "R11", "тріазоли_за_сезон", ("indicator.same_moa_applications_per_season", "violation.moa_rotation_rule", "cause.resistance_selection_pressure"),
     MigrationAction.SPLIT, "SPLIT · application/event/MOA dimensions; не підтверджена резистентність."),
    ("REPORT_MECHANISMS", "R12", "оранка_3", ("indicator.ploughing_season_count", "indicator.ploughing_share", "violation.frequent_inversion_tillage", "cause.inversion_tillage_structure_degradation"),
     MigrationAction.SPLIT, "SPLIT · CW-02: count і share різні; частка лише з явним denominator."),
    ("REPORT_MECHANISMS", "R13", "pH", ("indicator.ph_kcl", "indicator.ph_h2o", "indicator.buffer_ph", "state.soil_acidity", "cause.soil_acidity_constraint"),
     MigrationAction.SPLIT, "SPLIT · Метод pH KCl/H2O/buffer не взаємозамінний."),
    ("REPORT_MECHANISMS", "R14", "P", ("indicator.soil_phosphorus", "state.soil_phosphorus_supply", "cause.phosphorus_limitation"),
     MigrationAction.SPLIT, "SPLIT · Вимір/стан/ефект різні; метод аналізу і D1 не губляться."),
    ("REPORT_MECHANISMS", "R15", "K", ("indicator.soil_potassium", "state.soil_potassium_supply", "cause.potassium_limitation"),
     MigrationAction.SPLIT, "SPLIT · Не дублювати water-stress effect."),
    ("REPORT_MECHANISMS", "R16", "S", ("indicator.soil_sulfur", "state.soil_sulfur_supply", "cause.sulfur_limitation"),
     MigrationAction.SPLIT, "SPLIT · Не прирівнювати різні threshold families."),
    ("REPORT_MECHANISMS", "R17", "органіка", ("indicator.organic_matter", "state.soil_organic_matter"),
     MigrationAction.SPLIT, "SPLIT · Downstream water/structure cascade, а не самостійний повний OM money."),

    # ── SCREEN_03_CRITERIA · Блок 5 §7.3
    ("SCREEN_03_CRITERIA", "C01", "гранулометрія", ("state.soil_texture", "indicator.soil_sand_fraction", "indicator.soil_clay_fraction"),
     MigrationAction.SPLIT, "SPLIT · grain sample/zone→field; domain tags не force ownership"),
    ("SCREEN_03_CRITERIA", "C02", "органіка", ("indicator.organic_matter", "state.soil_organic_matter"),
     MigrationAction.SPLIT, "SPLIT · метод/дата/coverage"),
    ("SCREEN_03_CRITERIA", "C03", "ЄКО", ("indicator.cec", "state.soil_cec"),
     MigrationAction.SPLIT, "SPLIT · unit+method"),
    ("SCREEN_03_CRITERIA", "C04", "просідання", ("signal.weather_sensitivity",),
     MigrationAction.SIGNAL_ONLY, "SIGNAL_ONLY · сумісні season cohorts"),
    ("SCREEN_03_CRITERIA", "C05", "pH", ("indicator.ph_kcl", "indicator.ph_h2o", "indicator.buffer_ph", "state.soil_acidity"),
     MigrationAction.SPLIT, "SPLIT · pH method explicit"),
    ("SCREEN_03_CRITERIA", "C06", "P", ("indicator.soil_phosphorus", "state.soil_phosphorus_supply"),
     MigrationAction.SPLIT, "SPLIT · laboratory method + threshold family/version; D1"),
    ("SCREEN_03_CRITERIA", "C07", "K", ("indicator.soil_potassium", "state.soil_potassium_supply"),
     MigrationAction.SPLIT, "SPLIT · laboratory method + threshold family/version; D1"),
    ("SCREEN_03_CRITERIA", "C08", "Mg", ("indicator.soil_magnesium", "state.soil_magnesium_supply"),
     MigrationAction.SPLIT, "SPLIT · laboratory method + threshold family/version; D1"),
    ("SCREEN_03_CRITERIA", "C09", "S", ("indicator.soil_sulfur", "state.soil_sulfur_supply"),
     MigrationAction.SPLIT, "SPLIT · laboratory method + threshold family/version; D1"),
    ("SCREEN_03_CRITERIA", "C10", "провали_під_слабкою", ("signal.crop_massif_underperformance",),
     MigrationAction.SIGNAL_ONLY, "SIGNAL_ONLY · field×crop context"),
    ("SCREEN_03_CRITERIA", "C11", "невідповідність", ("signal.crop_field_mismatch",),
     MigrationAction.SIGNAL_ONLY, "SIGNAL_ONLY · field×crop context"),
    ("SCREEN_03_CRITERIA", "C12", "соняшник_повернення", ("violation.crop_return_interval",),
     MigrationAction.RENAME, "RENAME · crop-specific interval + rule"),
    ("SCREEN_03_CRITERIA", "C13", "монокультура_3", ("violation.consecutive_same_crop",),
     MigrationAction.RENAME, "RENAME · valid consecutive history"),
    ("SCREEN_03_CRITERIA", "C14", "тріазоли_років", ("indicator.moa_seasons_with_use",),
     MigrationAction.MERGE, "MERGE_DEFINITION / PRESERVE_DIMENSIONS · CW-01: MOA system+code+version; count window; no count→streak coercion"),
    ("SCREEN_03_CRITERIA", "C15", "тіофанат_років", ("indicator.moa_seasons_with_use",),
     MigrationAction.MERGE, "MERGE_DEFINITION / PRESERVE_DIMENSIONS · CW-01: MOA system+code+version; count window; no count→streak coercion"),
    ("SCREEN_03_CRITERIA", "C16", "стробілурини_років", ("indicator.moa_seasons_with_use",),
     MigrationAction.MERGE, "MERGE_DEFINITION / PRESERVE_DIMENSIONS · CW-01: MOA system+code+version; count window; no count→streak coercion"),
    ("SCREEN_03_CRITERIA", "C17", "accase_років", ("indicator.moa_seasons_with_use",),
     MigrationAction.MERGE, "MERGE_DEFINITION / PRESERVE_DIMENSIONS · CW-01: MOA system+code+version; count window; no count→streak coercion"),
    ("SCREEN_03_CRITERIA", "C18", "als_років", ("indicator.moa_seasons_with_use",),
     MigrationAction.MERGE, "MERGE_DEFINITION / PRESERVE_DIMENSIONS · CW-01: MOA system+code+version; count window; no count→streak coercion"),
    ("SCREEN_03_CRITERIA", "C19", "тріазоли_за_сезон", ("indicator.same_moa_applications_per_season", "violation.moa_rotation_rule"),
     MigrationAction.SPLIT, "SPLIT · season+MOA+application deduplication"),
    ("SCREEN_03_CRITERIA", "C20", "післядія", ("exposure.herbicide_carryover", "cause.herbicide_carryover_phytotoxicity"),
     MigrationAction.SPLIT, "SPLIT · exposure≠effect; current contact separate"),
    ("SCREEN_03_CRITERIA", "C21", "баланс_відємний", ("indicator.phosphorus_balance", "indicator.potassium_balance"),
     MigrationAction.SPLIT, "SPLIT · element+chemical basis+period"),
    ("SCREEN_03_CRITERIA", "C22", "баланс_при_низькому", ("signal.nutrient_balance_at_low_supply",),
     MigrationAction.SIGNAL_ONLY, "SIGNAL_ONLY · element+threshold policy"),
    ("SCREEN_03_CRITERIA", "C23", "фао", ("indicator.hybrid_maturity_group",),
     MigrationAction.RENAME, "RENAME · hybrid identity; no guessed maturity"),
    ("SCREEN_03_CRITERIA", "C24", "оранка_3", ("indicator.ploughing_season_count", "indicator.ploughing_share", "violation.frequent_inversion_tillage"),
     MigrationAction.SPLIT, "SPLIT · CW-02: raw count preserved; share derived explicitly"),
    ("SCREEN_03_CRITERIA", "C25", "оранка_на_легкому", ("state.soil_texture", "practice.tillage_system"),
     MigrationAction.SPLIT, "SPLIT · conjunction detector with explicit rule, not new Cause"),

    # ── RADAR_A · Блок 5 §7.4
    ("RADAR_A", "A01", "water", ("state.soil_water_holding_capacity", "indicator.awc_0_30"),
     MigrationAction.PRESENTATION_ONLY, "PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair."),
    ("RADAR_A", "A02", "physics", ("state.soil_texture", "indicator.soil_sand_fraction", "indicator.soil_clay_fraction", "indicator.soil_bulk_density", "state.soil_structure", "state.soil_compaction"),
     MigrationAction.PRESENTATION_ONLY, "PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair."),
    ("RADAR_A", "A03", "acidity", ("indicator.ph_kcl", "indicator.ph_h2o", "indicator.buffer_ph", "state.soil_acidity"),
     MigrationAction.PRESENTATION_ONLY, "PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair."),
    ("RADAR_A", "A04", "limiting_elements", ("indicator.soil_phosphorus", "state.soil_phosphorus_supply", "indicator.soil_potassium", "state.soil_potassium_supply", "indicator.soil_magnesium", "state.soil_magnesium_supply", "indicator.soil_sulfur", "state.soil_sulfur_supply", "state.soil_cec", "indicator.cec"),
     MigrationAction.PRESENTATION_ONLY, "PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair."),
    ("RADAR_A", "A05", "organic_matter", ("state.soil_organic_matter", "indicator.organic_matter"),
     MigrationAction.PRESENTATION_ONLY, "PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair."),
    ("RADAR_A", "A06", "relief", ("state.field_relief", "indicator.field_slope", "indicator.depression_share", "indicator.elevation_range", "indicator.aspect", "indicator.topographic_wetness", "indicator.flow_accumulation", "indicator.curvature"),
     MigrationAction.PRESENTATION_ONLY, "PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair."),
    ("RADAR_A", "A07", "zone_uniformity", ("state.within_field_soil_heterogeneity", "indicator.zone_variability"),
     MigrationAction.PRESENTATION_ONLY, "PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair."),

    # ── RADAR_B · Блок 5 §7.5
    ("RADAR_B", "B01", "rotation", ("practice.crop_sequence", "practice.predecessor", "indicator.crop_return_interval", "violation.crop_return_interval", "violation.consecutive_same_crop", "violation.rotation_diversity_rule", "violation.predecessor_rule"),
     MigrationAction.PRESENTATION_ONLY, "PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair."),
    ("RADAR_B", "B02", "nutrition", ("practice.fertilizer_application", "practice.liming", "violation.nitrogen_rate_rule", "violation.liming_omission", "indicator.soil_phosphorus", "state.soil_phosphorus_supply", "indicator.soil_potassium", "state.soil_potassium_supply", "indicator.soil_magnesium", "state.soil_magnesium_supply", "indicator.soil_sulfur", "state.soil_sulfur_supply"),
     MigrationAction.PRESENTATION_ONLY, "PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair."),
    ("RADAR_B", "B03", "protection", ("practice.protection_application", "practice.protection_timing", "violation.moa_rotation_rule", "violation.protection_timing_rule", "exposure.herbicide_carryover", "exposure.weed_pressure", "exposure.disease_pressure", "exposure.insect_pressure", "state.pest_resistance"),
     MigrationAction.PRESENTATION_ONLY, "PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair."),
    ("RADAR_B", "B04", "tillage", ("practice.tillage_system", "indicator.ploughing_share", "violation.frequent_inversion_tillage", "state.soil_structure", "state.soil_compaction"),
     MigrationAction.PRESENTATION_ONLY, "PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair."),
    ("RADAR_B", "B05", "sowing", ("practice.sowing_date", "practice.seeding_rate", "practice.seeding_depth", "practice.row_spacing", "practice.hybrid_selection", "indicator.established_plant_population", "indicator.emergence_uniformity", "signal.poor_establishment"),
     MigrationAction.PRESENTATION_ONLY, "PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair."),

    # ── SCREEN_04_LEVERS · Блок 5 §7.6
    ("SCREEN_04_LEVERS", "L01", "w1", ("action.adjust_tillage_system",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L02", "w2", ("action.adjust_seeding_rate",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L03", "w3", ("action.select_hybrid",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L04", "w4", ("action.place_crop",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L05", "w5", ("action.adjust_sowing_date",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L06", "s1", ("action.liming",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L07", "s2", ("state.soil_potassium_supply", "action.correct_potassium"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L08", "s3", ("state.soil_phosphorus_supply", "state.soil_acidity", "action.correct_phosphorus"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L09", "s4", ("state.soil_sulfur_supply", "action.correct_sulfur"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L10", "s5", ("state.soil_magnesium_supply", "action.correct_magnesium"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L11", "s6", ("state.soil_organic_matter", "action.residue_management", "action.adjust_tillage_system"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L12", "s7", ("state.soil_structure", "state.soil_compaction", "action.assess_soil_structure"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L13", "s8", ("action.soil_sampling",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L14", "t1", ("action.place_crop",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L15", "t2", ("action.adjust_rotation",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L16", "t3", ("action.adjust_protection_program",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L17", "t4", ("action.rotate_moa",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L18", "t5", ("exposure.herbicide_carryover", "action.avoid_carryover_conflict"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L19", "t6", (),
     MigrationAction.RETIRE, "RETIRE_AS_DOSE_RATIONALE · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L20", "t7", ("action.select_hybrid",),
     MigrationAction.MERGE, "MERGE_DEFINITION · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_LEVERS", "L21", "t8", ("action.adjust_tillage_system",),
     MigrationAction.MERGE, "MERGE_DEFINITION · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),

    # ── SCREEN_04_PROBLEMS · Блок 5 §7.7
    ("SCREEN_04_PROBLEMS", "P01", "pw1", ("signal.weather_sensitivity",),
     MigrationAction.SIGNAL_ONLY, "SIGNAL_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P02", "pw0", ("state.soil_texture",),
     MigrationAction.PRESENTATION_ONLY, "PRESENTATION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P03", "ps0", ("action.soil_sampling",),
     MigrationAction.RECLASSIFY, "RETIRE_AS_ENTITY / DATA_STATE · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P04", "ps1", ("state.soil_acidity",),
     MigrationAction.RENAME, "RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P05", "ps2", ("state.soil_phosphorus_supply",),
     MigrationAction.RENAME, "RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P06", "ps3", ("state.soil_potassium_supply",),
     MigrationAction.RENAME, "RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P07", "ps4", ("state.soil_sulfur_supply",),
     MigrationAction.RENAME, "RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P08", "ps5", ("state.soil_magnesium_supply",),
     MigrationAction.RENAME, "RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P09", "ps6", ("state.soil_organic_matter",),
     MigrationAction.RENAME, "RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P10", "pt1", ("indicator.consecutive_crop_years", "violation.consecutive_same_crop"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P11", "pt2", ("violation.crop_return_interval",),
     MigrationAction.RENAME, "RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P12", "pt3", ("violation.rotation_diversity_rule",),
     MigrationAction.RENAME, "RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P13", "pt4", ("violation.frequent_inversion_tillage",),
     MigrationAction.RENAME, "RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P14", "pt5", ("violation.moa_rotation_rule",),
     MigrationAction.MERGE, "MERGE_DEFINITION / PRESERVE_RULE_AND_MOA · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P15", "pt6", ("violation.moa_rotation_rule",),
     MigrationAction.MERGE, "MERGE_DEFINITION / PRESERVE_RULE_AND_MOA · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P16", "pt7", ("violation.moa_rotation_rule",),
     MigrationAction.MERGE, "MERGE_DEFINITION / PRESERVE_RULE_AND_MOA · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P17", "pt8", ("exposure.herbicide_carryover",),
     MigrationAction.RENAME, "RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_PROBLEMS", "P18", "pt9", ("indicator.phosphorus_balance", "indicator.potassium_balance"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),

    # ── SCREEN_04_TOOLS · Блок 5 §7.8
    ("SCREEN_04_TOOLS", "T01", "x_seed", ("action.adjust_seeding_rate",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_TOOLS", "T02", "x_hyb", ("action.select_hybrid",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_TOOLS", "T03", "x_win", ("action.adjust_sowing_date", "action.place_crop"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_TOOLS", "T04", "x_lime", ("action.liming",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_TOOLS", "T05", "x_K", ("state.soil_potassium_supply", "action.correct_potassium"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_TOOLS", "T06", "x_P", ("state.soil_phosphorus_supply", "action.correct_phosphorus"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_TOOLS", "T07", "x_SMg", ("state.soil_magnesium_supply", "action.correct_magnesium", "state.soil_sulfur_supply", "action.correct_sulfur"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_TOOLS", "T08", "x_om", ("state.soil_organic_matter", "action.adjust_tillage_system", "action.residue_management"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_TOOLS", "T09", "x_lab", ("action.soil_sampling",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_TOOLS", "T10", "x_rot", ("action.adjust_rotation", "action.place_crop"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_TOOLS", "T11", "x_till", ("action.adjust_tillage_system",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_TOOLS", "T12", "x_fung", ("action.adjust_protection_program",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_TOOLS", "T13", "x_herb", ("exposure.herbicide_carryover", "action.avoid_carryover_conflict"),
     MigrationAction.SPLIT, "SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_TOOLS", "T14", "x_rem", (),
     MigrationAction.RETIRE, "RETIRE_AS_DOSE_RATIONALE · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
    ("SCREEN_04_TOOLS", "T15", "x_moa", ("action.rotate_moa",),
     MigrationAction.ACTION_ONLY, "ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action."),
)

# ── §7.1 M14 · `Г2 / N` · борг D10 ───────────────────────────────────
#
# Блок 5 §7.1 M14 і §14 D10: legacy N **НЕ мапиться прямо** в
# `cause.nitrogen_limitation`. D01 §9 повторює це окремим рядком, а §14
# тримає негативним контролем 15.
#
# Тому мало НЕ ПОСТАВИТИ цю ціль у перелік: відсутність можна дописати
# необережним коммітом і ніхто не помітить. Заборона оголошена ЯВНО, і
# сторожа перевіряє саму заборону, а не її наслідок.
_ЗАБОРОНЕНІ_ЦІЛІ: Dict[Tuple[str, str], Tuple[str, ...]] = {
    (LegacySystem.PRODUCT_MECHANISMS, "M14"): ("cause.nitrogen_limitation",),
    (LegacySystem.REPORT_MECHANISMS, "R14"): (),
}

_ПРИМІТКИ: Dict[Tuple[str, str], str] = {
    (LegacySystem.PRODUCT_MECHANISMS, "M14"):
        "RETIRE_CAUSE_ROLE · norma й перевитрата азоту — окремий ресурсний "
        "контур; права на історичні причинні гроші наявний rule-шлях не дає "
        "(Блок 5 §7.1, D01 §9, борг D10)",
    (LegacySystem.PRODUCT_MECHANISMS, "M06"):
        "T1 · діагностичний contrast зберігається, Cause-role прибрана "
        "(борг D11)",
    (LegacySystem.PRODUCT_MECHANISMS, "M07"):
        "T2 · стара сума в канонічний причинний леджер не переноситься "
        "(борг D11)",
    (LegacySystem.PRODUCT_MECHANISMS, "M12"):
        "CW-02 · кількість сезонів оранки і частка оранки — РІЗНІ показники; "
        "частка лише з явним знаменником",
    (LegacySystem.SCREEN_04_LEVERS, "L19"):
        "RETIRE_AS_DOSE_RATIONALE · канонічної цілі немає; пояснювальні "
        "звʼязки зберігаються поза тожсамістю",
    (LegacySystem.SCREEN_04_TOOLS, "T14"):
        "RETIRE_AS_DOSE_RATIONALE · канонічної цілі немає",
    (LegacySystem.SCREEN_04_PROBLEMS, "P03"):
        "RETIRE_AS_ENTITY / DATA_STATE · `ps0` не є сутністю: це стан даних "
        "плюс дія «взяти пробу»",
}

# Рядки, чия операція в документі прямо містить `RETIRE`, і які через це
# канонічної тожсамості НЕ отримують.
_ВИЛУЧЕНІ = frozenset({
    (LegacySystem.SCREEN_04_LEVERS, "L19"),
    (LegacySystem.SCREEN_04_TOOLS, "T14"),
})


def _площини() -> Tuple[LegacyResolution, ...]:
    """Пʼять legacy-площин · канонічної семантичної роли не отримують."""
    return tuple(
        LegacyResolution(
            legacy_system=LegacySystem.PLANES,
            legacy_row_id="PL%02d" % (n + 1),
            legacy_id=назва,
            migration_action=MigrationAction.RETIRE,
            canonical_targets=(),
            ambiguity_state=AmbiguityState.NO_CANONICAL_TARGET,
            money_permission=MoneyPermission.NONE,
            requires_context=False,
            source_contract="FIELDFACTOR_MIGRATION_MATRIX_CONTRACT_V1_1",
            source_section="§10 · борги D07 / D08",
            source_operation="no semantic entity / second ledger; optional "
                             "display grouping only",
            retired=True,
            presentation_grouping_allowed=True,
            notes="Блок 1 §19: PLANE не є канонічною семантичною сутністю. "
                  "Групування показу дозволене; другого грошового леджера "
                  "площина не створює. Таблиці «площина → domain tag» ніде "
                  "не залочено, тому її тут немає.")
        for n, назва in enumerate(ЛЕГАСІ_ПЛОЩИНИ))


def _зібрати() -> Dict[Tuple[str, str], LegacyResolution]:
    вихід: Dict[Tuple[str, str], LegacyResolution] = {}
    for сис, rid, legacy, цілі, дія, дослівно in _МАТРИЦЯ:
        ключ = (сис, legacy)
        if ключ in вихід:
            raise AdapterError(
                "дубль legacy-ключа в системі %s: %s" % (сис, legacy))
        стан = (AmbiguityState.NO_CANONICAL_TARGET if not цілі
                else AmbiguityState.RESOLVED_SINGLE if len(цілі) == 1
                else AmbiguityState.CONTEXT_REQUIRED)
        причинні = [ц for ц in цілі
                    if R.get_entity(ц).historical_money_role
                    == R.MoneyRole.CAUSE_ELIGIBLE]
        вихід[ключ] = LegacyResolution(
            legacy_system=сис, legacy_row_id=rid, legacy_id=legacy,
            migration_action=дія, canonical_targets=цілі,
            ambiguity_state=стан,
            money_permission=(MoneyPermission.CAUSE_TARGET_PRESENT
                              if причинні else MoneyPermission.NONE),
            requires_context=(стан == AmbiguityState.CONTEXT_REQUIRED),
            source_contract="FIELDFACTOR_MIGRATION_MATRIX_CONTRACT_V1_1",
            source_section=_СЕКЦІЯ[сис],
            source_operation=дослівно,
            retired=(сис, rid) in _ВИЛУЧЕНІ,
            forbidden_targets=_ЗАБОРОНЕНІ_ЦІЛІ.get((сис, rid), ()),
            notes=_ПРИМІТКИ.get((сис, rid), ""))
    for p in _площини():
        вихід[(p.legacy_system, p.legacy_id)] = p
    return вихід


_СЕКЦІЯ: Dict[str, str] = {
    LegacySystem.PRODUCT_MECHANISMS: "§7.1",
    LegacySystem.REPORT_MECHANISMS: "§7.2",
    LegacySystem.SCREEN_03_CRITERIA: "§7.3",
    LegacySystem.RADAR_A: "§7.4",
    LegacySystem.RADAR_B: "§7.5",
    LegacySystem.SCREEN_04_LEVERS: "§7.6",
    LegacySystem.SCREEN_04_PROBLEMS: "§7.7",
    LegacySystem.SCREEN_04_TOOLS: "§7.8",
    LegacySystem.PLANES: "§10",
}

_РОЗВʼЯЗАННЯ = types.MappingProxyType(_зібрати())


# ══ КРОСВОК ДОКАЗУ · Блок 4 §D + Блок 5 §9 ═══════════════════════════

_КРОСВОК: Tuple[EvidenceCrosswalk, ...] = (
    EvidenceCrosswalk(
        legacy_term="вимір / виміряно",
        migration_action=MigrationAction.RENAME,
        origin_types=(E.OriginType.DIRECT_MEASUREMENT,),
        notes="лише для ВИМІРЯНОЇ саме цієї величини; виміряні входи "
              "похідного виходу виміром не роблять"),
    EvidenceCrosswalk(
        legacy_term="модель",
        migration_action=MigrationAction.RENAME,
        origin_types=(E.OriginType.MODELLED_ESTIMATE,),
        notes="MODEL ≠ MEASUREMENT"),
    EvidenceCrosswalk(
        legacy_term="оцінено",
        migration_action=MigrationAction.SPLIT,
        origin_types=(E.OriginType.DERIVED_CALCULATION,
                      E.OriginType.MODELLED_ESTIMATE,
                      E.OriginType.TRANSFERRED_BENCHMARK),
        requires_context=True,
        notes="розкласти ЗА МЕТОДОМ; одного значення це слово не має"),
    EvidenceCrosswalk(
        legacy_term="за правилом",
        migration_action=MigrationAction.SPLIT,
        origin_types=(E.OriginType.NORMATIVE_RULE, E.OriginType.EXPERT_RULE,
                      E.OriginType.OWNER_POLICY),
        requires_context=True,
        notes="зовнішній числовий ефект — окремий TRANSFERRED_EXTERNAL за "
              "гейтами, а не «за правилом»"),
    EvidenceCrosswalk(
        legacy_term="з даних",
        migration_action=MigrationAction.RETIRE,
        retired_as_canonical=True,
        is_evidence_class=False,
        notes="занадто широко: вимір, запис, похідне або асоціація. "
              "RETIRE AS CANONICAL STATE"),
    EvidenceCrosswalk(
        legacy_term="даних немає",
        migration_action=MigrationAction.SPLIT,
        data_states=(E.DataState.NOT_MEASURED, E.DataState.PARTIAL,
                     E.DataState.BLOCKED),
        requires_context=True,
        notes="причина конкретного claim, не загальне «немає»"),
    EvidenceCrosswalk(
        legacy_term="замало даних",
        migration_action=MigrationAction.RENAME,
        data_states=(E.DataState.INSUFFICIENT_SAMPLE,),
        finding_states=(E.FindingState.UNKNOWN,),
        missing_reasons=(E.MissingReason.INSUFFICIENT_SAMPLE,),
        notes="цільова знахідка — UNKNOWN (E5-8); це твердження про "
              "інструмент, не про поле"),
    EvidenceCrosswalk(
        legacy_term="не розраховується",
        migration_action=MigrationAction.SPLIT,
        data_states=(E.DataState.METHOD_UNDEFINED,
                     E.DataState.NOT_APPLICABLE, E.DataState.BLOCKED),
        requires_context=True,
        notes="плюс окремий випадок відсутньої залежності; не «добре» і не "
              "«відсутнє»"),
    EvidenceCrosswalk(
        legacy_term="сигналу немає",
        migration_action=MigrationAction.RENAME,
        missing_reasons=(E.MissingReason.NO_SIGNAL_DETECTED,),
        effect_classes=(E.EffectEvidenceClass.UNKNOWN_EFFECT,),
        notes="NO_SIGNAL_DETECTED != zero effect"),
    EvidenceCrosswalk(
        legacy_term="criterion True",
        migration_action=MigrationAction.RENAME,
        finding_states=(E.FindingState.PRESENT,),
        notes="лише якщо покриття валідне"),
    EvidenceCrosswalk(
        legacy_term="criterion False",
        migration_action=MigrationAction.RENAME,
        finding_states=(E.FindingState.ABSENT,),
        notes="лише якщо справді перевірено; інакше UNKNOWN"),
    EvidenceCrosswalk(
        legacy_term="criterion None",
        migration_action=MigrationAction.SPLIT,
        finding_states=(E.FindingState.UNKNOWN,),
        missing_reasons=(E.MissingReason.NOT_MEASURED,
                         E.MissingReason.BLOCKED_BY_DEPENDENCY,
                         E.MissingReason.METHOD_UNDEFINED,
                         E.MissingReason.NOT_APPLICABLE),
        requires_context=True,
        notes="UNKNOWN плюс ЯВНА причина; булеве None причини не несе"),
    EvidenceCrosswalk(
        legacy_term="кандидат",
        migration_action=MigrationAction.RECLASSIFY,
        effect_classes=(E.EffectEvidenceClass.ASSOCIATION_ONLY,),
        is_evidence_class=False,
        notes="diagnostic hypothesis / candidate signal. НЕ клас доказу, "
              "НЕ причинний ефект, НЕ дозвіл на гроші (Блок 4 D1)"),
    EvidenceCrosswalk(
        legacy_term="підтверджено на господарстві",
        migration_action=MigrationAction.SPLIT,
        origin_types=(E.OriginType.LOCAL_ASSOCIATION,
                      E.OriginType.DERIVED_CALCULATION),
        effect_classes=(E.EffectEvidenceClass.ASSOCIATION_ONLY,
                        E.EffectEvidenceClass.LOCAL_IDENTIFIED),
        requires_context=True,
        notes="чинний радар А вживає це навколо ЛОКАЛЬНИХ АСОЦІАЦІЙ і сам "
              "пише «асоціація, не дослід». Автоматичного відображення в "
              "LOCAL_IDENTIFIED немає (Блок 4 D2)"),
    EvidenceCrosswalk(
        legacy_term="доведено",
        migration_action=MigrationAction.SPLIT,
        effect_classes=(E.EffectEvidenceClass.ASSOCIATION_ONLY,
                        E.EffectEvidenceClass.LOCAL_IDENTIFIED),
        requires_context=True,
        notes="bare word неоднозначне. SPLIT / CONTEXT-AUDIT: гейти "
              "пройдені → LOCAL_IDENTIFIED, стара асоціація → "
              "ASSOCIATION_ONLY (Блок 4 D3)"),
    EvidenceCrosswalk(
        legacy_term="confidence A/B/C/D",
        migration_action=MigrationAction.RETIRE,
        retired_as_canonical=True,
        is_evidence_class=False,
        notes="RETIRE AS CANONICAL: літера залежить від КІЛЬКОСТІ важких "
              "сезонів, тобто від adequacy, не від сили доказу. "
              "Автоматичне A → HIGH заборонене (Блок 4 A9)"),
    EvidenceCrosswalk(
        legacy_term="approved=true",
        migration_action=MigrationAction.RENAME,
        approval_states=(E.ApprovalState.OWNER_APPROVED,),
        notes="лише якщо поле справді означає governance-затвердження"),
    EvidenceCrosswalk(
        legacy_term="provisional / попереднє",
        migration_action=MigrationAction.RENAME,
        approval_states=(E.ApprovalState.PROVISIONAL,),
        notes="це не сила доказу"),
    EvidenceCrosswalk(
        legacy_term="approved=false",
        migration_action=MigrationAction.SPLIT,
        approval_states=(E.ApprovalState.NOT_REVIEWED,
                         E.ApprovalState.REJECTED),
        requires_context=True,
        notes="булеве недостатнє: не переглянуто і відхилено — різне"),
    EvidenceCrosswalk(
        legacy_term="робочий, підтвердити",
        migration_action=MigrationAction.RENAME,
        approval_states=(E.ApprovalState.PROVISIONAL,),
        notes="PROVISIONAL плюс вимога перегляду"),
    EvidenceCrosswalk(
        legacy_term="зовнішній source (рядок)",
        migration_action=MigrationAction.KEEP,
        origin_types=(E.OriginType.EXTERNAL_RESEARCH,),
        notes="лише provenance source. URL сам собою НЕ надає класу доказу "
              "(Блок 4 A7)"),
    EvidenceCrosswalk(
        legacy_term="локальні p / rho / p-value",
        migration_action=MigrationAction.KEEP,
        origin_types=(E.OriginType.LOCAL_ASSOCIATION,),
        effect_classes=(E.EffectEvidenceClass.ASSOCIATION_ONLY,),
        notes="статистичні метадані під LOCAL_ASSOCIATION; причинним класом "
              "не є"),
    EvidenceCrosswalk(
        legacy_term="не оцінюється: немає скаутингу",
        migration_action=MigrationAction.SPLIT,
        data_states=(E.DataState.BLOCKED, E.DataState.NOT_MEASURED),
        missing_reasons=(E.MissingReason.BLOCKED_BY_DEPENDENCY,),
        requires_context=True,
        notes="залежність — обстеження поля; сказати її явно"),
    EvidenceCrosswalk(
        legacy_term="немає агрохімії — кислотність невідома",
        migration_action=MigrationAction.RENAME,
        data_states=(E.DataState.NOT_MEASURED,),
        finding_states=(E.FindingState.UNKNOWN,),
        missing_reasons=(E.MissingReason.NOT_MEASURED,),
        notes="невідоме лишається невідомим, не стає «немає проблеми»"),
    EvidenceCrosswalk(
        legacy_term="rule not available for crop",
        migration_action=MigrationAction.RENAME,
        data_states=(E.DataState.METHOD_UNDEFINED,),
        notes="не «добре» і не «відсутнє»"),
)

_КРОСВОК_ПОКАЖЧИК = types.MappingProxyType(
    {c.legacy_term: c for c in _КРОСВОК})
if len(_КРОСВОК_ПОКАЖЧИК) != len(_КРОСВОК):
    raise AdapterError("дубль legacy-терміна в кросвоку доказу")


# ══ ЧИТАЛЬНЕ API ═════════════════════════════════════════════════════

def resolve(legacy_system: str, legacy_id: str) -> LegacyResolution:
    """Строгий пошук. Невідомий ключ — помилка, а НЕ вигадана мапа."""
    E.ensure_in_vocabulary(legacy_system, ДОЗВОЛЕНІ_СИСТЕМИ, "legacy_system")
    try:
        return _РОЗВʼЯЗАННЯ[(legacy_system, legacy_id)]
    except KeyError:
        raise UnknownLegacyId(
            "legacy-ключ %r у системі %s матрицею не оголошений"
            % (legacy_id, legacy_system)) from None


def find(legacy_system: str, legacy_id: str) -> Optional[LegacyResolution]:
    """Необовʼязковий пошук: явно названий, повертає None."""
    return _РОЗВʼЯЗАННЯ.get((legacy_system, legacy_id))


def resolve_canonical_target(legacy_system: str, legacy_id: str,
                             context=None) -> str:
    """Одна канонічна ціль — або чесна відмова.

    ПЕРШИЙ ТАРГЕТ НЕ ВІДДАЄТЬСЯ НІКОЛИ (Блок 5 §5, GO §39). Якщо цілей
    кілька, споживач мусить назвати в `context` саме ту, яку має на увазі;
    інакше — `AmbiguousLegacyMapping`.

    `context` — перелік канонічних ID, які споживач вважає застосовними в
    своєму випадку. Правил вибору тут немає навмисно: вибір за споживача
    робив би адаптер, а підстав для такого вибору залочені документи не
    дають.
    """
    r = resolve(legacy_system, legacy_id)
    if r.retired:
        raise RetiredLegacyIdentity(
            "%s / %s вилучений контрактом: %s"
            % (legacy_system, legacy_id, r.notes or r.source_operation))
    if not r.canonical_targets:
        raise RetiredLegacyIdentity(
            "%s / %s канонічної цілі не має" % (legacy_system, legacy_id))
    if len(r.canonical_targets) == 1:
        return r.canonical_targets[0]

    можливі = set(r.canonical_targets) & set(context or ())
    if len(можливі) == 1:
        return next(iter(можливі))
    raise AmbiguousLegacyMapping(
        "%s / %s → %d канонічних цілей %s; контекст %s звужує до %d. "
        "Перший таргет не віддається (Блок 5 §5)"
        % (legacy_system, legacy_id, len(r.canonical_targets),
           list(r.canonical_targets), sorted(context or ()), len(можливі)))


def resolve_evidence_term(legacy_term: str) -> EvidenceCrosswalk:
    try:
        return _КРОСВОК_ПОКАЖЧИК[legacy_term]
    except KeyError:
        raise UnknownLegacyId(
            "legacy-терміна доказу %r у кросвоку немає" % (legacy_term,)
        ) from None


def all_resolutions() -> Tuple[LegacyResolution, ...]:
    return tuple(_РОЗВʼЯЗАННЯ[k] for k in sorted(_РОЗВʼЯЗАННЯ))


def all_evidence_terms() -> Tuple[EvidenceCrosswalk, ...]:
    return _КРОСВОК


def legacy_keys(legacy_system: str) -> frozenset:
    E.ensure_in_vocabulary(legacy_system, ДОЗВОЛЕНІ_СИСТЕМИ, "legacy_system")
    return frozenset(lid for сис, lid in _РОЗВʼЯЗАННЯ if сис == legacy_system)


def resolution_counts() -> Dict[str, int]:
    вихід = {с: 0 for с in sorted(ДОЗВОЛЕНІ_СИСТЕМИ)
             if с != LegacySystem.EVIDENCE_VOCABULARY}
    for сис, _ in _РОЗВʼЯЗАННЯ:
        вихід[сис] += 1
    вихід[LegacySystem.EVIDENCE_VOCABULARY] = len(_КРОСВОК)
    вихід["усього"] = len(_РОЗВʼЯЗАННЯ)
    return вихід


def validate_adapter() -> Tuple[str, ...]:
    """Перевірки цілого адаптера. Порожній кортеж — чисто."""
    біди = []
    for r in all_resolutions():
        # Заборонена ціль не має права зʼявитись серед дозволених.
        for ц in r.forbidden_targets:
            if ц in r.canonical_targets:
                біди.append("%s/%s: заборонена ціль %s серед дозволених"
                            % (r.legacy_system, r.legacy_row_id, ц))
        # Операція без причинних грошей не має причинних цілей.
        if r.migration_action in ДІЇ_БЕЗ_ПРИЧИННИХ_ГРОШЕЙ and r.cause_targets:
            біди.append("%s/%s: %s має причинні цілі %s"
                        % (r.legacy_system, r.legacy_row_id,
                           r.migration_action, list(r.cause_targets)))
        # Неоднозначна мапа мусить це оголошувати.
        if len(r.canonical_targets) > 1 and not r.requires_context:
            біди.append("%s/%s: %d цілей без requires_context"
                        % (r.legacy_system, r.legacy_row_id,
                           len(r.canonical_targets)))
    return tuple(біди)
