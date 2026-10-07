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

ВЕРСІЯ_МЕТОДУ = "sources/1.0.0"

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
    `шкали`            робустні шкали ознак на цьому знімку даних
    `стан_джерел`      що зчиталося, що відсутнє, з хешами
    """

    def __init__(self, farm_id, поля, рядки, ознаки_полів, ознаки_сезонів,
                 погода, стан_джерел, знімок, усі_рядки_статуси):
        self.farm_id = farm_id
        self.поля = поля
        self.рядки = рядки
        self.ознаки_полів = ознаки_полів
        self.ознаки_сезонів = ознаки_сезонів
        self.погода = погода
        self.стан_джерел = стан_джерел
        self.знімок = знімок
        self.статуси_рядків = усі_рядки_статуси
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
              зайві_коди=(), y0=None):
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
    статуси, рядки = {}, []
    for індекс, сирий in enumerate(прочитане["yield_history"], 1):
        статус, _ = y0.factual_status(сирий)
        статуси[статус] = статуси.get(статус, 0) + 1
        ц_га = _число(сирий.get("врожайність_ц_га"))
        ключ = сирий.get("field_id")
        if статус != ЗАВЕРШЕНИЙ or ц_га is None or ключ not in поля:
            continue
        рядки.append({"field": ключ, "crop": сирий.get("культура"),
                      "season": сирий.get("рік"), "yield_c_ha": ц_га,
                      "source_row": індекс,
                      "area_ha": поля[ключ].area_ha})
    ознаки_полів = _ознаки_полів(поля, прочитане.get("soil_field"),
                                 прочитане.get("soil_zones"), рельєф,
                                 зайві_коди)
    ознаки_сезонів = _ознаки_сезонів(прочитане["yield_history"],
                                     прочитане.get("operations"))
    погода = {}
    for рядок in прочитане.get("weather_season") or ():
        ключ = (рядок.get("field_id"), рядок.get("культура"), рядок.get("рік"))
        if None in ключ:
            continue
        погода[ключ] = рядок
    знімок = "еталон-" + hashlib.sha256(
        json.dumps({роль: з.get("sha256") for роль, з in sorted(стан.items())},
                   sort_keys=True).encode("utf-8")).hexdigest()[:20]
    return Контекст(farm_id, поля, рядки, ознаки_полів, ознаки_сезонів,
                    погода, стан, знімок, статуси)
