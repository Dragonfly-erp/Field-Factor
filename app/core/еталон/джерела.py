# -*- coding: utf-8 -*-
"""Де рушій еталона бере факти. Шлях приходить зовні — метод його не вгадує.

Правило проєкту: «Крок конвеєра знає, де лежать дані; метод про їхнє
розташування нічого не припускає.» Тому тут немає жодного абсолютного шляху:
корінь приватних даних передається аргументом, а імена логічних джерел
оголошені переліком, щоб відсутнє джерело називалось словом, а не ставало
нулем.

ОДНА ІДЕНТИЧНІСТЬ. Усі джерела ключуються канонічним `canonical_field_id`
реєстру господарства. Жодне джерело не приносить власного ключа поля, і
таблиці відповідності між ключами тут немає.

ЗАВЕРШЕНІСТЬ РЯДКА визначає `перевірки/y0_factual_data_truth.py` —
той самий класифікатор, що вже ухвалений у Y0. Другого визначення
«завершеного сезону» в продукті не заводиться: `MISSING ≠ ZERO`,
`UNFINISHED ≠ ZERO`.
"""
import datetime
import hashlib
import json
import pathlib

from app.core.еталон import реєстр_полів as РП
from app.core.еталон import схожість as СХ

ВЕРСІЯ_МЕТОДУ = "sources/1.1.0-r3"

БАЗА = pathlib.Path("_АІК_база") / "проміжне"

ДЖЕРЕЛА = {
    "field_registry": (БАЗА / "fields_all.json", "CORE_REQUIRED",
                       "реєстр полів господарства, канонічний ключ і площа"),
    "yield_history": (БАЗА / "yields_all.json", "CORE_REQUIRED",
                      "фактична історія результатів"),
    "soil_field": (БАЗА / "soil_field.json", "OPTIONAL_DEPENDENT",
                   "зведений лабораторний ґрунт по полю"),
    "soil_zones": (БАЗА / "ґрунт.json", "OPTIONAL_DEPENDENT",
                   "проби по зонах: дата відбору, метод, текстура"),
    "operations": (БАЗА / "agronomy.json", "OPTIONAL_DEPENDENT",
                   "журнал операцій: живлення, сівба, обробіток"),
    "weather_season": (БАЗА / "weather_season_all.json", "OPTIONAL_DEPENDENT",
                       "погодне вікно сезону поля"),
    "geometry_index": (БАЗА / "поля_з_kml.json", "OPTIONAL_DEPENDENT",
                       "покажчик контурів і зон"),
}

ЗАВЕРШЕНИЙ = "COMPLETED"

# ── 30-РІЧНИЙ РЯД · ПОЗА ВІДПЕЧАТКОМ ЕТАЛОНА, І ЦЕ НАВМИСНО ─────────────
#
# ПОМИЛКА, ЯКУ ЦЕ ВИПРАВЛЯЄ. Спершу цей файл був доданий як ще одна роль
# у `ДЖЕРЕЛА`. Відпечаток знімка даних рахується саме по РОЛЯХ у
# `ДЖЕРЕЛА`, тому поява нової ролі — навіть read-only й потрібної лише
# для ризику майбутнього — ЗСУНУЛА відпечаток усього набору
# (`еталон-71a5895b…` → `еталон-f2dae7da…`). Нижче за течією це зняло
# орієнтовну гривню з 382 поле-сезонів.
#
# Правильна межа тут змістова, а не технічна: еталон урожайності цього
# ряду НЕ ЧИТАЄ. Включити його у відпечаток еталона означало б
# твердити, що еталон стоїть на даних, яких він не торкається. Тому ряд
# читається окремо, з власним хешем, і у `стан_джерел` не потрапляє.
РЯД_30 = БАЗА / "weather_norm_роки.json"
РЯД_30_РОЛЬ = "forward_risk_climatology"


def _прочитати_ряд_30(корінь, farm_id):
    """1991-2020 за роками й місяцями на метеоточку · з власним провенансом.

    Беруться рядки з періодом «місяць»: декадні рядки того самого файлу
    дублюють ту саму воду дрібнішим кроком, і підсумувати обидва набори
    означало б порахувати опади двічі.
    """
    шлях = pathlib.Path(корінь) / farm_id / РЯД_30
    if not шлях.exists():
        шлях = pathlib.Path(корінь) / РЯД_30
    провенанс = {
        "role": РЯД_30_РОЛЬ,
        "file": РЯД_30.as_posix(),
        "is_an_input_to_the_yield_reference": False,
        "is_in_the_data_snapshot_fingerprint": False,
        "why_not": "the yield reference never reads this series; putting it "
                   "in the reference fingerprint would claim the reference "
                   "stands on data it does not touch",
        "used_for": "forward-season precipitation risk only",
    }
    if not шлях.exists():
        return {}, dict(провенанс, state="ABSENT", sha256=None, rows=0)
    сирий = шлях.read_bytes()
    рядки = json.loads(сирий.decode("utf-8"))
    ряд = {}
    for рядок in рядки:
        if рядок.get("період") != "місяць":
            continue
        точка, рік = рядок.get("метеоточка_id"), рядок.get("рік")
        місяць = рядок.get("місяць")
        опади = _число(рядок.get("precipitation_sum (mm)"))
        if None in (точка, рік, місяць) or опади is None:
            continue
        ряд.setdefault(точка, {}).setdefault(int(рік), {})[int(місяць)] = опади
    return ряд, dict(провенанс, state="READ",
                     sha256=hashlib.sha256(сирий).hexdigest(),
                     rows=len(рядки), weather_points=len(ряд))


# ── ДОБОВИЙ РЯД · ТАКОЖ ПОЗА ВІДПЕЧАТКОМ ЕТАЛОНА ────────────────────────
#
# Та сама змістова межа, що й у `РЯД_30`: еталон урожайності добового
# ряду не читає, тому ряд не стає роллю в `ДЖЕРЕЛА` і у відпечаток
# `стан_джерел` не входить. Один раз така роль уже зсунула відпечаток і
# зняла орієнтовну гривню з 382 поле-сезонів — другий раз цього не
# робимо.
#
# НАВІЩО ДОБОВИЙ, КОЛИ Є МІСЯЧНИЙ. Місячний `РЯД_30` не може відповісти
# на питання правил `W02`, `W03` і `D20`: скільки було ОКРЕМИХ дощів,
# скільки з них ≥15 мм і яким був найдовший бездощовий проміжок. Місячна
# сума 45 мм — це або дванадцять дрібних дощів, або один злив. Для
# придатності норми висіву це не те саме.
ДОБОВИЙ = БАЗА / "weather_daily_long.json"
ДОБОВИЙ_РОЛЬ = "pre_sowing_phase_climate"

# `D21` забороняє ET0/ETc, запас води в ґрунті, покриття, рештки й
# обробіток. Ці стовпці у файлі ПРИСУТНІ, тому білий список стоїть уже
# на читанні: заборонений показник не доходить навіть до пам'яті, і
# правило видно в одному місці, а не розсіяне по викликах.
# Уточнення Власника 13.10.2026 дозволяє температуру 0–7 см ОКРЕМО
# для LOW-вікна сівби сої/гороху; вона не входить до водного ряду.
ДОБОВІ_ПОКАЗНИКИ = (
    "precipitation_sum (mm)",
    "rain_sum (mm)",  # Owner 2026-10-13: prefer rain for the 14-day start rule.
    "temperature_2m_mean (°C)",
    "temperature_2m_max (°C)",
    "temperature_2m_min (°C)",  # Owner GO: isolated D1 maize maturity clock
    "shortwave_radiation_sum (MJ/m²)",
)
ДОБОВІ_ЗАБОРОНЕНІ = (
    "et0_fao_evapotranspiration (mm)",
    "soil_moisture_0_to_7cm_mean (m³/m³)",
    "soil_temperature_0_to_7cm_mean (°C)",
)


ДОБОВІ_МОДЕЛЬОВАНІ_LOW = ("soil_temperature_0_to_7cm_mean (°C)",)

def _прочитати_добовий(корінь, farm_id):
    """Добові показники на метеоточку · лише дозволені `D21` стовпці.

    Повертає `{метеоточка: {"дати": [...], "ряди": {показник: [...]}}}`.
    Масиви лишаються ПАРАЛЕЛЬНИМИ до `дати`, і `None` у ряді означає
    пропуск спостереження, а не нуль: `W03` прямо каже, що пропущена
    доба — не сухий день.
    """
    шлях = pathlib.Path(корінь) / farm_id / ДОБОВИЙ
    if not шлях.exists():
        шлях = pathlib.Path(корінь) / ДОБОВИЙ
    провенанс = {
        "role": ДОБОВИЙ_РОЛЬ,
        "file": ДОБОВИЙ.as_posix(),
        "is_an_input_to_the_yield_reference": False,
        "is_in_the_data_snapshot_fingerprint": False,
        "why_not": "the yield reference never reads this series; putting it "
                   "in the reference fingerprint would claim the reference "
                   "stands on data it does not touch",
        "used_for": "pre-sowing phase climate and isolated D1 maize maturity LOW",
        "indicators_read": list(ДОБОВІ_ПОКАЗНИКИ),
        "indicators_present_but_not_read": [x for x in ДОБОВІ_ЗАБОРОНЕНІ
                                             if x not in ДОБОВІ_МОДЕЛЬОВАНІ_LOW],
        "modelled_low_inputs_read_separately": list(ДОБОВІ_МОДЕЛЬОВАНІ_LOW),
        "modelled_low_inputs_use": "Owner 2026-10-13: local thermal sowing window only; not soil water",
        "why_those_are_not_read": "Owner decision D21 excludes ET0/ETc, soil "
                                  "water reservoir, cover, residue and "
                                  "tillage from this package",
        "a_missing_day_stays_missing": True,
    }
    if not шлях.exists():
        return {}, dict(провенанс, state="ABSENT", sha256=None,
                        weather_points=0, days=0)
    сирий = шлях.read_bytes()
    файл = json.loads(сирий.decode("utf-8"))
    ряд = {}
    діб = 0
    for точка, тіло in (файл.get("точки") or {}).items():
        дати = list(тіло.get("дати") or ())
        джерело_рядів = тіло.get("ряди") or {}
        ряди = {}
        for показник in ДОБОВІ_ПОКАЗНИКИ:
            значення = джерело_рядів.get(показник)
            if значення is None:
                continue
            ряди[показник] = [_число(x) for x in значення]
        модельовані = {п: [_число(x) for x in джерело_рядів[п]]
                       for п in ДОБОВІ_МОДЕЛЬОВАНІ_LOW if п in джерело_рядів}
        ряд[точка] = {"дати": дати, "ряди": ряди,
                      "модельовані_ряди": модельовані}
        діб += len(дати)
    межі = файл.get("межі") or {}
    return ряд, dict(провенанс, state="READ",
                     sha256=hashlib.sha256(сирий).hexdigest(),
                     weather_points=len(ряд), days=діб,
                     first_date=межі.get("з"), last_date=межі.get("по"),
                     # Природа ряду названа прямо: це реаналіз на комірці
                     # сітки, а не вимір на полі. Поправка на норму висіву
                     # не має права звучати як польове спостереження.
                     nature=(файл.get("джерело") or {}).get("природа"),
                     splice=(межі.get("стик") or None))


def _читати(шлях):
    return json.loads(pathlib.Path(шлях).read_text(encoding="utf-8"))


def _число(x):
    if x is None or x == "" or isinstance(x, bool):
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _день_року(дата):
    """Дата сівби → день року. Потрібна для схожості строку сівби."""
    if not дата:
        return None
    try:
        return datetime.date.fromisoformat(str(дата)[:10]).timetuple().tm_yday
    except ValueError:
        return None


class Контекст:
    """Усе, що потрібно рушієві, вже на канонічному ключі.

    `рядки`            завершені результати: field · crop · season · ц/га
    `поля`             сутності поля (`реєстр_полів.Поле`)
    `ознаки_полів`     стійкі й повільні ознаки поля (шари 1, 2, 4)
    `ознаки_сезонів`   ознаки `поле × сезон` (шари 3, 5)
    `погода`           погодне вікно `поле × культура × сезон`
    `ряд_30`           1991-2020 за роками й місяцями на метеоточку
    `добовий`          добові опади, тепло й радіація на метеоточку
    `шкали`            робустні шкали ознак на цьому знімку даних
    `стан_джерел`      що зчиталося, що відсутнє, з хешами
    """

    def __init__(self, farm_id, поля, рядки, ознаки_полів, ознаки_сезонів,
                 погода, стан_джерел, знімок, усі_рядки_статуси,
                 сирі_рядки=None, статуси_за_рядком=None, ряд_30=None,
                 ряд_30_провенанс=None, добовий=None,
                 добовий_провенанс=None):
        self.farm_id = farm_id
        self.поля = поля
        self.рядки = рядки
        self.ознаки_полів = ознаки_полів
        self.ознаки_сезонів = ознаки_сезонів
        self.погода = погода
        self.стан_джерел = стан_джерел
        self.знімок = знімок
        self.статуси_рядків = усі_рядки_статуси
        # R3. Сирий рядок джерела й його статус за Y0 лишаються доступними
        # за номером рядка: перевірка цілісності екстремального розриву
        # мусить дивитись на ФАКТ, а не на переказ факту.
        # {метеоточка: {рік: {місяць: опади мм}}} за 1991-2020. НЕ вхід
        # еталона і НЕ частина його відпечатка — лише ризик майбутнього.
        self.ряд_30 = ряд_30 or {}
        self.ряд_30_провенанс = ряд_30_провенанс or {}
        # {метеоточка: {"дати": [...], "ряди": {показник: [...]}}}. Теж НЕ
        # вхід еталона: фазова кліматологія норми висіву, не врожайність.
        self.добовий = добовий or {}
        self.добовий_провенанс = добовий_провенанс or {}
        self.сирі_рядки = сирі_рядки or {}
        self.статуси_за_рядком = статуси_за_рядком or {}
        self.шкали = СХ.шкали(ознаки_полів, ознаки_сезонів)
        self._за_полем = {}
        for р in рядки:
            self._за_полем.setdefault(р["field"], []).append(р)
        for значення in self._за_полем.values():
            значення.sort(key=lambda р: р["season"])

    def сезони_поля(self, поле):
        return self._за_полем.get(поле, ())

    def культури(self):
        return sorted({р["crop"] for р in self.рядки})

    def цілі(self, культура=None):
        """Завершені цілі. Порядок стабільний — відтворюваність не випадкова."""
        відібрані = [р for р in self.рядки
                     if культура is None or р["crop"] == культура]
        return sorted(відібрані,
                      key=lambda р: (р["crop"], р["season"], р["field"]))


def _ознаки_полів(поля, soil_field, soil_zones, рельєф, зайві_коди=()):
    """Стійкі структурні, повільні й набуті ознаки поля — на канонічному ключі."""
    зайві = set(зайві_коди or ())
    ознаки = {ключ: {} for ключ in поля}
    for рядок in soil_field or ():
        ключ = рядок.get("field_id")
        if ключ not in ознаки or ключ in зайві:
            continue
        мета = ознаки[ключ]
        for поле_даних in ("пісок", "мул", "глина", "ЄКО", "pH_KCl",
                           "P_Bray_норм", "K", "Mg", "S", "орг_речовина"):
            мета[поле_даних] = _число(рядок.get(поле_даних))
        мета["USDA_texture"] = рядок.get("USDA_texture_переважна")
        мета["soil_zones"] = рядок.get("n_зон")
        мета["soil_source"] = "laboratory"
    # Темпоральна валідність повільного стану: pH — не вічна властивість поля.
    дати, методи = {}, {}
    for зона in soil_zones or ():
        ключ = зона.get("field_id")
        if ключ not in ознаки:
            continue
        дата = зона.get("дата_відбору")
        if дата:
            дати[ключ] = max(дати.get(ключ) or "", str(дата))
        if зона.get("джерело_протоколу"):
            методи[ключ] = зона["джерело_протоколу"]
    for ключ, мета in ознаки.items():
        дата = дати.get(ключ)
        мета["ph_sampled_at"] = дата
        мета["ph_method"] = методи.get(ключ)
        # Глибина проби в джерелі не оголошена. «Не оголошено» — це стан, а
        # не «0–20 см за звичкою».
        мета["ph_depth"] = "NOT_DECLARED" if дата else None
        мета["ph_temporal_validity"] = ("SAMPLED_AT_DECLARED_DATE"
                                        if дата else "UNKNOWN")
        # R1. Рік виміру НАБУТОГО СТАНУ. Саме він вирішує, для якого
        # цільового сезону хімія взагалі придатна. Немає дати — немає
        # придатності: невідоме не стає безпечним.
        мета["state_as_of_year"] = int(str(дата)[:4]) if дата else None
        мета["state_measured_at"] = дата
        # Гранулометрія і ЄКО приходять тим самим протоколом, але належать
        # класу СТІЙКОЇ СТРУКТУРИ: вони описують поле, а не його сезонний
        # стан. Провенанс цього припущення лишається видимим.
        мета["structural_provenance"] = (
            "persistent field property read from a dated laboratory protocol"
            if дата else None)
    for ключ, значення in (рельєф or {}).items():
        if ключ not in ознаки or not isinstance(значення, dict):
            continue
        мета = ознаки[ключ]
        for поле_даних in ("схил_град", "експозиція_град", "twi_сер",
                           "положення_переважне", "перепад_м"):
            мета[поле_даних] = (значення.get(поле_даних)
                                if поле_даних == "положення_переважне"
                                else _число(значення.get(поле_даних)))
        мета["terrain_source"] = значення.get("статус")
    return ознаки


def _ознаки_сезонів(рядки_історії, operations):
    """Ознаки `поле × сезон`: ротація (шар 3) і менеджмент (шар 5)."""
    за_полем = {}
    for р in рядки_історії:
        if р.get("field_id") and isinstance(р.get("рік"), int):
            за_полем.setdefault(р["field_id"], {})[р["рік"]] = р.get("культура")
    журнал = {}
    for о in operations or ():
        ключ = (о.get("field_id"), о.get("рік"))
        if None in ключ:
            continue
        журнал[ключ] = о
    ознаки = {}
    for поле, за_роком in за_полем.items():
        for рік in за_роком:
            # Попередники — до трьох завершених сезонів назад, найближчий
            # перший. Пропуск у журналі не вигадується.
            попередники = []
            for крок in (1, 2, 3):
                попередники.append(за_роком.get(рік - крок))
            о = журнал.get((поле, рік)) or {}
            if о.get("культура") and о["культура"] != за_роком.get(рік):
                о = {}  # Unresolved crop conflicts cannot supply operations.
            обробіток = tuple(о.get(к) for к in
                              ("обробіток_1", "обробіток_2", "обробіток_3")
                              if о.get(к))
            ознаки[(поле, рік)] = {
                "crop": за_роком.get(рік),
                "predecessors": попередники,
                "same_crop_as_predecessor": (попередники[0] is not None
                                             and попередники[0] == за_роком.get(рік)),
                "N_кг_га": _число(о.get("N_кг_га")),
                "P2O5_кг_га": _число(о.get("P2O5_кг_га")),
                "K2O_кг_га": _число(о.get("K2O_кг_га")),
                "S_кг_га": _число(о.get("S_кг_га")),
                "норма_висіву": _число(о.get("норма_висіву")),
                "день_сівби": _день_року(о.get("дата_посіву")),
                "обробіток": обробіток,
                "management_source": "operation journal" if о else None,
            }
    return ознаки


def прочитати(корінь, farm_id, префікс_поля="", рельєф_шлях=None,
              зайві_коди=(), y0=None, корінь_носіїв=None):
    """Приватний корінь → `Контекст`. Ядро обовʼязкове, решта — опціональна.

    `y0` — модуль `y0_factual_data_truth`; він несе ухвалений класифікатор
    завершеності рядка. Передається аргументом, щоб метод не знав, де лежить
    перевірка.
    """
    if y0 is None:
        raise ValueError("класифікатор завершеності рядка (Y0) обовʼязковий: "
                         "другого визначення «завершеного сезону» не буває")
    корінь = pathlib.Path(корінь)
    стан, прочитане = {}, {}
    for роль, (відносний, вимога, навіщо) in ДЖЕРЕЛА.items():
        шлях = корінь / відносний
        if not шлях.exists():
            стан[роль] = {"logical_source": відносний.as_posix(),
                          "requirement": вимога, "purpose": навіщо,
                          "state": "MISSING"}
            continue
        сирі = шлях.read_bytes()
        прочитане[роль] = json.loads(сирі.decode("utf-8"))
        стан[роль] = {"logical_source": відносний.as_posix(),
                      "requirement": вимога, "purpose": навіщо,
                      "state": "AVAILABLE",
                      "sha256": hashlib.sha256(сирі).hexdigest(),
                      "record_count": len(прочитане[роль])}
    бракує = [роль for роль, (_, вимога, _) in ДЖЕРЕЛА.items()
              if вимога == "CORE_REQUIRED" and стан[роль]["state"] != "AVAILABLE"]
    if бракує:
        raise FileNotFoundError(
            "рушій еталона вимагає ядро фактів: " + ", ".join(бракує))

    рельєф = None
    if рельєф_шлях:
        рельєф_шлях = pathlib.Path(рельєф_шлях)
        if рельєф_шлях.exists():
            сирі = рельєф_шлях.read_bytes()
            вміст = json.loads(сирі.decode("utf-8"))
            рельєф = вміст.get("поля") or {}
            стан["terrain"] = {"logical_source": "terrain derivatives JSON",
                               "requirement": "OPTIONAL_DEPENDENT",
                               "purpose": "схил, експозиція, рельєфний контекст",
                               "state": "AVAILABLE",
                               "sha256": hashlib.sha256(сирі).hexdigest(),
                               "record_count": len(рельєф),
                               "note": вміст.get("джерело")}
    if "terrain" not in стан:
        стан["terrain"] = {"logical_source": "terrain derivatives JSON",
                           "requirement": "OPTIONAL_DEPENDENT",
                           "state": "MISSING"}

    поля = РП.побудувати(прочитане["field_registry"], farm_id, префікс_поля,
                         прочитане.get("geometry_index"))
    from app.core.еталон import узгоджені_культури as УК
    # Носій узгодження культур живе поза базою (`_F5`), у корені картотеки;
    # корінь бази може бути текою господарства (план робочого фактора, B1).
    рішення, носій = УК.прочитати(корінь_носіїв or корінь, прочитане["yield_history"],
                                 прочитане.get("operations"), поля)
    # A used correction changes the reference snapshot. Acceptance of an
    # old crop must not silently carry over to the corrected history.
    if рішення:
        стан["crop_reconciliation"] = dict(носій, state="AVAILABLE")
    історія = [dict(р, культура=рішення[(р.get("field_id"), р.get("рік"))]["crop"])
                if (р.get("field_id"), р.get("рік")) in рішення else р
                for р in прочитане["yield_history"]]
    статуси, рядки = {}, []
    сирі_рядки, статуси_за_рядком = {}, {}
    for індекс, сирий in enumerate(прочитане["yield_history"], 1):
        статус, _ = y0.factual_status(сирий)
        статуси[статус] = статуси.get(статус, 0) + 1
        сирі_рядки[індекс] = сирий
        статуси_за_рядком[індекс] = статус
        ц_га = _число(сирий.get("врожайність_ц_га"))
        ключ = сирий.get("field_id")
        if статус != ЗАВЕРШЕНИЙ or ц_га is None or ключ not in поля:
            continue
        узгодження = рішення.get((ключ, сирий.get("рік")))
        рядки.append({"field": ключ, "crop": (узгодження or {}).get("crop", сирий.get("культура")),
                      "season": сирий.get("рік"), "yield_c_ha": ц_га,
                      "source_row": індекс,
                      **({"crop_reconciliation": узгодження} if узгодження else {}),
                      "area_ha": поля[ключ].area_ha})
    ознаки_полів = _ознаки_полів(поля, прочитане.get("soil_field"),
                                 прочитане.get("soil_zones"), рельєф,
                                 зайві_коди)
    ознаки_сезонів = _ознаки_сезонів(історія,
                                     прочитане.get("operations"))
    погода = {}
    for рядок in прочитане.get("weather_season") or ():
        ключ = (рядок.get("field_id"), рядок.get("культура"), рядок.get("рік"))
        if None in ключ:
            continue
        if (ключ[0], ключ[2]) in рішення:
            # The aggregate was built with the wrong crop/harvest window.
            # D1 may use daily weather; do not relabel the old aggregate.
            continue
        погода[ключ] = рядок
    # Ряд читається ПОЗА станом джерел: див. `_прочитати_ряд_30`.
    ряд_30, ряд_30_провенанс = _прочитати_ряд_30(корінь, farm_id)
    добовий, добовий_провенанс = _прочитати_добовий(корінь, farm_id)
    знімок = "еталон-" + hashlib.sha256(
        json.dumps({роль: з.get("sha256") for роль, з in sorted(стан.items())},
                   sort_keys=True).encode("utf-8")).hexdigest()[:20]
    return Контекст(farm_id, поля, рядки, ознаки_полів, ознаки_сезонів,
                    погода, стан, знімок, статуси, сирі_рядки,
                    статуси_за_рядком, ряд_30, ряд_30_провенанс,
                    добовий, добовий_провенанс)
