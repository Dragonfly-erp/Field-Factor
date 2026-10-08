# -*- coding: utf-8 -*-
"""Каталог механізмів причинного рушія · що кожен вимагає і чим він є.

ГОЛОВНА ІДЕЯ. Механізм не є «пунктом списку, який треба заповнити». Він є
ОГОЛОШЕНИМ КОНТРАКТОМ: яка канонічна тожсамість за ним стоїть, який
причинний шлях веде до врожаю, і які саме дані потрібні, щоб його взагалі
можна було перевірити. Немає потрібних даних — механізм лишається
`NOT TESTABLE`, і це відповідь, а не порожнеча.

УСІ 19 LEGACY-РЯДКІВ ОБЛІКОВАНІ. Залочений crosswalk
(`FIELDFACTOR_CANONICAL_CATALOG_V1_0` §6) каже прямо: список механізмів
НЕ МОЖЕ лишатися списком CAUSE. Тут він і не лишається:

    П1 · холодний старт       exposure → cause           (SPLIT)
    П2 · сухий старт          exposure → cause           (SPLIT)
    П3 · посуха в критичну    exposure → cause           (SPLIT)
    П4 · мало опадів          exposure                   (RENAME, не причина)
    П5 · опади нерівно        exposure → можлива причина (SPLIT)
    Т1 · невідповідність      signal                     (SIGNAL_ONLY)
    Т2 · провали під слабкою  signal                     (SIGNAL_ONLY)
    Т3 · монокультура         indicator → violation → cause
    Т4 · повернення соняшнику indicator → violation → cause
    Т5 · відʼємний баланс     indicator (P і K окремо)
    Т6 · тріазоли за сезон    indicator → violation → cause
    Т7 · оранка               indicator → violation → cause
    Г1 · pH                   indicator → state → cause
    Г2 · N                    indicator + practice + violation ·
                              legacy cause-role RETIRE ·
                              ПРЯМОГО відображення в `cause.nitrogen_limitation`
                              НЕМАЄ
    Г3 · P                    indicator → state → cause
    Г4 · K                    indicator → state → cause
    Г5 · Mg                   indicator → state → cause
    Г6 · S                    indicator → state → cause
    Г7 · органіка             indicator → state → каскади (вода / структура)

19 рядків · 19 обліковано · 0 загублено.
"""
from app.core import canonical_registry as R

# ── РОЛІ МЕХАНІЗМУ В ПРОДУКТІ ──────────────────────────────────────────────
# Три РІЗНІ ролі, і плутати їх не можна. Причина може володіти ефектом;
# сигнал — ніколи; показник описує, але не пояснює.
РОЛЬ_ПРИЧИНА = "CAUSE_CANDIDATE"
РОЛЬ_СИГНАЛ = "SIGNAL_ONLY"
РОЛЬ_ПОКАЗНИК = "INDICATOR_ONLY"
РОЛІ = (РОЛЬ_ПРИЧИНА, РОЛЬ_СИГНАЛ, РОЛЬ_ПОКАЗНИК)

# ── ВИДИ ВХІДНИХ ДАНИХ ─────────────────────────────────────────────────────
# Кожен механізм оголошує, що саме йому потрібно. Перелік закритий, бо
# «потрібні якісь дані» не є вимогою.
ВХІД_ПОГОДА_СЕЗОНУ = "target_season_weather"
ВХІД_ЛАБОРАТОРІЯ = "soil_laboratory_measurement"
ВХІД_ОПЕРАЦІЇ = "operation_record"
# Журнал операцій УСІХ записаних сезонів цього поля — окремий вид входу.
# Один сезон із оранкою не є ЧАСТОЮ оранкою, і канонічне порушення
# зветься `violation.frequent_inversion_tillage`: частота сидить у самій
# тожсамості. Міряти її на одному сезоні нема на чому.
ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ = "operation_history"
# Журнал обробок із діючими речовинами — ОКРЕМИЙ вид запису.
# Казати «немає журналу операцій» там, де журнал є, а MOA в
# ньому не оголошені, означало б назвати відсутність не тим.
ВХІД_ЖУРНАЛ_MOA = "protection_moa_journal"
ВХІД_ДАТА_СІВБИ = "actual_sowing_date"
ВХІД_НОРМА_N = "actual_nitrogen_rate"
ВХІД_РОТАЦІЯ = "crop_sequence_history"
ВХІД_ТЕКСТУРА = "soil_texture"
ВХІД_РЕЛЬЄФ = "terrain_context"
ВХІД_ФАЗА = "critical_phase_window"
ВХІД_ВІДГУК_ПОЛЯ = "own_field_dry_vs_wet_response"
ВХІД_PEER_ВІДГУК = "same_farm_peer_response"

# ── КЛАС ЧАСОВОЇ ПОВЕДІНКИ ВХОДУ ───────────────────────────────────────────
# Та сама межа, що в шарі еталона: стійка структура описує поле, набутий
# стан описує момент. Вимір 2026 року не стає виміряним станом 2022-го.
СТІЙКА_СТРУКТУРА = "STABLE_STRUCTURAL"
НАБУТИЙ_СТАН = "ACQUIRED_STATE"
ЗАПИС_СЕЗОНУ = "SEASON_RECORD"
# Історія поля описує НЕ момент і НЕ стійку властивість, а послідовність
# сезонів. Класти її в `ЗАПИС_СЕЗОНУ` означало б злити частоту з фактом.
ІСТОРІЯ_ПОЛЯ = "FIELD_HISTORY"

КЛАС_ВХОДУ = {
    ВХІД_ПОГОДА_СЕЗОНУ: ЗАПИС_СЕЗОНУ,
    ВХІД_ЛАБОРАТОРІЯ: НАБУТИЙ_СТАН,
    ВХІД_ОПЕРАЦІЇ: ЗАПИС_СЕЗОНУ,
    ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ: ІСТОРІЯ_ПОЛЯ,
    ВХІД_ЖУРНАЛ_MOA: ЗАПИС_СЕЗОНУ,
    ВХІД_ДАТА_СІВБИ: ЗАПИС_СЕЗОНУ,
    ВХІД_НОРМА_N: ЗАПИС_СЕЗОНУ,
    ВХІД_РОТАЦІЯ: ЗАПИС_СЕЗОНУ,
    ВХІД_ТЕКСТУРА: СТІЙКА_СТРУКТУРА,
    ВХІД_РЕЛЬЄФ: СТІЙКА_СТРУКТУРА,
    ВХІД_ФАЗА: ЗАПИС_СЕЗОНУ,
    ВХІД_ВІДГУК_ПОЛЯ: ЗАПИС_СЕЗОНУ,
    ВХІД_PEER_ВІДГУК: ЗАПИС_СЕЗОНУ,
}


class Механізм:
    """Оголошений контракт одного механізму. Незмінний за побудовою."""

    __slots__ = ("legacy_code", "canonical_id", "роль", "шлях", "обовʼязкові",
                 "корисні", "каскад_від", "каскад_до", "нотатка", "первинний")

    def __init__(self, legacy_code, canonical_id, роль, шлях, обовʼязкові,
                 корисні=(), каскад_від=(), каскад_до=(), нотатка=None,
                 первинний=True):
        self.legacy_code = legacy_code
        self.canonical_id = canonical_id
        self.роль = роль
        # Повний шлях тожсамостей: показник → стан/експозиція → причина.
        self.шлях = tuple(шлях)
        self.обовʼязкові = tuple(обовʼязкові)
        self.корисні = tuple(корисні)
        # Каскад: ВІД кого цей механізм успадковує ефект і ДО кого передає.
        # Саме це поле не дає порахувати ту саму втрату двічі в P2.
        self.каскад_від = tuple(каскад_від)
        self.каскад_до = tuple(каскад_до)
        self.нотатка = нотатка
        # ОДИН причинний вузол — ОДНА первинна оцінка ефекту. Коли до того
        # самого `cause.*` ведуть кілька legacy-рядків, первинним є рівно
        # один; решта лишаються ПІДТВЕРДЖУВАЛЬНИМИ: їхня експозиція видима,
        # але другого ефекту того самого вузла вони не створюють. Інакше та
        # сама втрата порахувалась би двічі ще до грошей.
        self.первинний = первинний

    @property
    def має_канонічну_експозицію(self):
        """Чи є у ЗАЛОЧЕНОМУ шляху крок типу експозиції або стану.

        Це не дрібниця провенансу. Блок 4 A4 / E5-17 вимагають, щоб оцінка
        ефекту посилалась на стан або експозицію: без них немає того, ПІД
        ЧИМ поле стояло. Порушення правила експозицією не є — воно описує
        технологію. Тому причина, чий залочений шлях іде лише через
        порушення, до історичних грошей у P1 дійти не може, і це стан
        каталогу, а не збій реалізації.
        """
        from app.core import canonical_registry as _R
        дозволені = {_R.SemanticType.EXPOSURE, _R.SemanticType.STATE,
                     _R.SemanticType.CONDITION}
        return any(_R.get_entity(крок).semantic_type in дозволені
                   for крок in self.шлях[:-1])

    @property
    def semantic_type(self):
        """Тип береться з реєстру. Другого оголошення типу не існує."""
        return R.get_entity(self.canonical_id).semantic_type

    @property
    def historical_money_role(self):
        return R.get_entity(self.canonical_id).historical_money_role

    def як_словник(self):
        return {
            "legacy_code": self.legacy_code,
            "cause_id": self.canonical_id,
            "semantic_type": self.semantic_type,
            "historical_money_role": self.historical_money_role,
            "mechanism_role": self.роль,
            "causal_path": list(self.шлях),
            "required_inputs": list(self.обовʼязкові),
            "optional_inputs": list(self.корисні),
            "cascade_upstream": list(self.каскад_від),
            "cascade_downstream": list(self.каскад_до),
            "primary_for_cause_node": self.первинний,
            "has_canonical_exposure_step": self.має_канонічну_експозицію,
            "note": self.нотатка,
        }


# ── КАТАЛОГ ────────────────────────────────────────────────────────────────
# Порядок — пріоритет реалізації з §9 ТЗ: спершу механізми з найсильнішим
# реальним швом даних.
КАТАЛОГ = (
    # 1 · вода ---------------------------------------------------------------
    Механізм(
        "П3", "cause.water_stress", РОЛЬ_ПРИЧИНА,
        ("indicator.critical_phase_precipitation",
         "exposure.critical_phase_water_deficit", "cause.water_stress"),
        обовʼязкові=(ВХІД_ПОГОДА_СЕЗОНУ, ВХІД_ФАЗА),
        корисні=(ВХІД_ТЕКСТУРА, ВХІД_РЕЛЬЄФ, ВХІД_ВІДГУК_ПОЛЯ,
                 ВХІД_PEER_ВІДГУК),
        каскад_від=("state.soil_organic_matter",
                    "state.soil_water_holding_capacity"),
        нотатка="операції для водного стресу НЕ є обовʼязковими"),
    Механізм(
        "П5", "cause.water_stress", РОЛЬ_ПРИЧИНА,
        ("indicator.critical_phase_precipitation",
         "exposure.irregular_precipitation", "cause.water_stress"),
        обовʼязкові=(ВХІД_ПОГОДА_СЕЗОНУ, ВХІД_ФАЗА),
        корисні=(ВХІД_ТЕКСТУРА,),
        первинний=False,
        нотатка="той самий причинний вузол, інша експозиція · РОЗПОДІЛ "
                "опадів УСЕРЕДИНІ критичної фази, а не перекіс осінь/весна "
                "по сезону · ПІДТВЕРДЖУВАЛЬНИЙ рядок, другого ефекту не "
                "створює"),
    Механізм(
        "П4", "exposure.critical_phase_low_precipitation", РОЛЬ_ПОКАЗНИК,
        ("indicator.critical_phase_precipitation",
         "exposure.critical_phase_low_precipitation"),
        обовʼязкові=(ВХІД_ПОГОДА_СЕЗОНУ, ВХІД_ФАЗА),
        нотатка="RENAME · експозиція, не причина; власного ефекту не має"),
    # 2 · старт сезону --------------------------------------------------------
    Механізм(
        "П1", "cause.cold_emergence_delay", РОЛЬ_ПРИЧИНА,
        ("indicator.soil_temperature_at_sowing",
         "exposure.cold_soil_at_sowing", "cause.cold_emergence_delay"),
        обовʼязкові=(ВХІД_ПОГОДА_СЕЗОНУ, ВХІД_ДАТА_СІВБИ),
        нотатка="без фактичної дати сівби не перевіряється"),
    Механізм(
        "П2", "cause.seedbed_moisture_limitation", РОЛЬ_ПРИЧИНА,
        ("indicator.precipitation", "exposure.dry_start",
         "cause.seedbed_moisture_limitation"),
        обовʼязкові=(ВХІД_ПОГОДА_СЕЗОНУ, ВХІД_ДАТА_СІВБИ),
        корисні=(ВХІД_ТЕКСТУРА,)),
    # 3 · кислотність і елементи ---------------------------------------------
    Механізм(
        "Г1", "cause.soil_acidity_constraint", РОЛЬ_ПРИЧИНА,
        ("indicator.ph_kcl", "state.soil_acidity",
         "cause.soil_acidity_constraint"),
        обовʼязкові=(ВХІД_ЛАБОРАТОРІЯ,),
        корисні=(ВХІД_ТЕКСТУРА,),
        каскад_до=("cause.phosphorus_limitation",),
        нотатка="кислотність обмежує доступність P · ефект не подвоюється"),
    Механізм(
        "Г3", "cause.phosphorus_limitation", РОЛЬ_ПРИЧИНА,
        ("indicator.soil_phosphorus", "state.soil_phosphorus_supply",
         "cause.phosphorus_limitation"),
        обовʼязкові=(ВХІД_ЛАБОРАТОРІЯ,),
        каскад_від=("cause.soil_acidity_constraint",)),
    Механізм(
        "Г4", "cause.potassium_limitation", РОЛЬ_ПРИЧИНА,
        ("indicator.soil_potassium", "state.soil_potassium_supply",
         "cause.potassium_limitation"),
        обовʼязкові=(ВХІД_ЛАБОРАТОРІЯ,)),
    Механізм(
        "Г5", "cause.magnesium_limitation", РОЛЬ_ПРИЧИНА,
        ("indicator.soil_magnesium", "state.soil_magnesium_supply",
         "cause.magnesium_limitation"),
        обовʼязкові=(ВХІД_ЛАБОРАТОРІЯ,)),
    Механізм(
        "Г6", "cause.sulfur_limitation", РОЛЬ_ПРИЧИНА,
        ("indicator.soil_sulfur", "state.soil_sulfur_supply",
         "cause.sulfur_limitation"),
        обовʼязкові=(ВХІД_ЛАБОРАТОРІЯ,)),
    Механізм(
        "Г7", "state.soil_organic_matter", РОЛЬ_ПОКАЗНИК,
        ("indicator.organic_matter", "state.soil_organic_matter"),
        обовʼязкові=(ВХІД_ЛАБОРАТОРІЯ,),
        каскад_до=("cause.water_stress",),
        нотатка="органіка працює КАСКАДОМ через воду й структуру, "
                "власної причинної тожсамості не має"),
    # Г2 · азот — окремий випадок, і він названий вголос.
    Механізм(
        "Г2", "violation.nitrogen_rate_rule", РОЛЬ_ПОКАЗНИК,
        ("indicator.nitrogen_rate", "indicator.nitrogen_rate_reference",
         "violation.nitrogen_rate_rule"),
        обовʼязкові=(ВХІД_НОРМА_N,),
        нотатка="legacy cause-role RETIRE · порушення норми НЕ є "
                "`cause.nitrogen_limitation` і автоматично ним не стає"),
    # 4 · ротація -------------------------------------------------------------
    Механізм(
        "Т3", "cause.rotation_biological_pressure", РОЛЬ_ПРИЧИНА,
        ("indicator.consecutive_crop_years", "violation.consecutive_same_crop",
         "cause.rotation_biological_pressure"),
        обовʼязкові=(ВХІД_РОТАЦІЯ,),
        нотатка="МОНОКУЛЬТУРА · скільки сезонів ПОСПІЛЬ та сама культура"),
    Механізм(
        "Т4", "cause.rotation_biological_pressure", РОЛЬ_ПРИЧИНА,
        ("indicator.crop_return_interval", "violation.crop_return_interval",
         "cause.rotation_biological_pressure"),
        обовʼязкові=(ВХІД_РОТАЦІЯ,),
        первинний=False,
        нотатка="ІНТЕРВАЛ ПОВЕРНЕННЯ · через скільки сезонів культура "
                "повернулась на те саме поле. Це ІНШЕ порушення, ніж "
                "монокультура: Т3 міряє довжину поспіль, Т4 — відстань до "
                "попередньої появи, і два поле-роки можуть порушити одне з "
                "них без другого · ПІДТВЕРДЖУВАЛЬНИЙ рядок того самого "
                "причинного вузла, другого ефекту не створює"),
    # 5 · сигнали — грошей не бувають ----------------------------------------
    Механізм(
        "Т1", "signal.crop_field_mismatch", РОЛЬ_СИГНАЛ,
        ("signal.crop_field_mismatch",),
        обовʼязкові=(ВХІД_РОТАЦІЯ,),
        нотатка="SIGNAL_ONLY · привід подивитись, не причина втрати"),
    Механізм(
        "Т2", "signal.crop_massif_underperformance", РОЛЬ_СИГНАЛ,
        ("signal.crop_massif_underperformance",),
        обовʼязкові=(),
        нотатка="SIGNAL_ONLY · привід подивитись, не причина втрати"),
    # 6 · баланс і захист -----------------------------------------------------
    Механізм(
        "Т5", "indicator.phosphorus_balance", РОЛЬ_ПОКАЗНИК,
        ("indicator.phosphorus_balance", "indicator.potassium_balance"),
        обовʼязкові=(ВХІД_ОПЕРАЦІЇ,),
        нотатка="баланс винесення — показник, не причина"),
    Механізм(
        "Т6", "cause.resistance_selection_pressure", РОЛЬ_ПРИЧИНА,
        ("indicator.same_moa_applications_per_season",
         "violation.moa_rotation_rule",
         "cause.resistance_selection_pressure"),
        обовʼязкові=(ВХІД_ЖУРНАЛ_MOA,),
        нотатка="вимагає журналу захисту з оголошеними MOA"),
    Механізм(
        "Т7", "cause.inversion_tillage_structure_degradation", РОЛЬ_ПРИЧИНА,
        ("indicator.ploughing_share", "violation.frequent_inversion_tillage",
         "cause.inversion_tillage_structure_degradation"),
        обовʼязкові=(ВХІД_ОПЕРАЦІЇ, ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ),
        нотатка="ЧАСТА оранка · частка сезонів з оранкою в записаній "
                "історії поля; один записаний сезон частоти не міряє"),
)

# Скільки legacy-рядків мусить бути обліковано. Якщо каталог розійдеться з
# залоченим crosswalk, це помилка побудови, а не дрібниця.
LEGACY_РЯДКІВ = 19


def перевірити_каталог():
    """Твердий інваріант: усі 19 рядків на місці, типи збігаються з реєстром."""
    коди = [м.legacy_code for м in КАТАЛОГ]
    if len(set(коди)) != LEGACY_РЯДКІВ:
        raise ValueError(
            "crosswalk загублено: очікувалось %d legacy-рядків, у каталозі %d "
            "(%s)" % (LEGACY_РЯДКІВ, len(set(коди)), sorted(set(коди))))
    for м in КАТАЛОГ:
        if м.роль not in РОЛІ:
            raise ValueError("невідома роль механізму: %s" % м.роль)
        if not R.has_entity(м.canonical_id):
            raise ValueError("механізм поза канонічним реєстром: %s"
                             % м.canonical_id)
        for крок in м.шлях:
            if not R.has_entity(крок):
                raise ValueError("крок причинного шляху поза реєстром: %s"
                                 % крок)
        # Сигнал і показник НІКОЛИ не бувають причиною. Реєстр це вже знає,
        # і каталог не має права сказати інше.
        якщо_причина = м.semantic_type == R.SemanticType.CAUSE
        if якщо_причина != (м.роль == РОЛЬ_ПРИЧИНА):
            raise ValueError(
                "роль механізму %s (%s) розходиться з канонічним типом %s"
                % (м.legacy_code, м.роль, м.semantic_type))
        for вхід in м.обовʼязкові + м.корисні:
            if вхід not in КЛАС_ВХОДУ:
                raise ValueError("невідомий вид входу: %s" % вхід)
    первинні = {}
    for м in КАТАЛОГ:
        if м.роль != РОЛЬ_ПРИЧИНА or not м.первинний:
            continue
        первинні.setdefault(м.canonical_id, []).append(м.legacy_code)
    для_багатьох = {к: v for к, v in первинні.items() if len(v) > 1}
    if для_багатьох:
        raise ValueError(
            "на один причинний вузол більше ніж один первинний рядок: %s — "
            "та сама втрата порахувалась би двічі" % для_багатьох)
    return True


перевірити_каталог()


def за_legacy(код):
    return tuple(м for м in КАТАЛОГ if м.legacy_code == код)


def причини():
    """Лише механізми, які взагалі можуть володіти ефектом."""
    return tuple(м for м in КАТАЛОГ if м.роль == РОЛЬ_ПРИЧИНА)


def crosswalk():
    """Повний облік 19 legacy-рядків — для звіту й для сторожі."""
    return {
        "legacy_rows_declared": LEGACY_РЯДКІВ,
        "legacy_rows_accounted": len({м.legacy_code for м in КАТАЛОГ}),
        "lost": 0,
        "by_role": {
            роль: sorted({м.legacy_code for м in КАТАЛОГ if м.роль == роль})
            for роль in РОЛІ},
        "rows": [м.як_словник() for м in КАТАЛОГ],
        "all_nineteen_are_independent_causes": False,
        "source_contract": "FIELDFACTOR_CANONICAL_CATALOG_V1_0 §6",
    }


def специфікація():
    return {
        "mechanisms": len(КАТАЛОГ),
        "cause_candidates": len(причини()),
        "signal_only": sum(1 for м in КАТАЛОГ if м.роль == РОЛЬ_СИГНАЛ),
        "indicator_only": sum(1 for м in КАТАЛОГ if м.роль == РОЛЬ_ПОКАЗНИК),
        "legacy_crosswalk": crosswalk(),
        "input_kinds": {в: КЛАС_ВХОДУ[в] for в in sorted(КЛАС_ВХОДУ)},
        "missing_input_becomes_zero": False,
        "every_mechanism_must_answer_positively": False,
    }
