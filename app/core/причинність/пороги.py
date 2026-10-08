# -*- coding: utf-8 -*-
"""Авторитет порогів ВИЯВЛЕННЯ · хто поставив кожне число і чи його ухвалено.

НАВІЩО ЦЕ ОКРЕМИЙ МОДУЛЬ. У першій редакції P1 пороги стояли літералом у
словнику `ПОРОГИ` всередині оцінювача. Форма виглядала нормально, а числа
були нічиї: ні джерела, ні стану ухвалення, ні звʼязку з уже наявними
параметрами продукту. Одне з них — «p_bray_low = 80 мг/кг» — було просто
неправильне: авторитет продукту (`відгук_на_рівень.json`, Tri-State ·
Ohioline AGF-518) ставить критичний рівень Bray-1 на 15 мг/кг, а для
колосових на 25. Поріг 80 оголосив би дефіцит фосфору майже всюди.

ТРИ ЗАКОНИ ЦЬОГО МОДУЛЯ.

    ПОРІГ ВИЯВЛЕННЯ — НЕ РОЗМІР ЕФЕКТУ. Він вирішує лише, чи стан
    виражений. Жоден поріг звідси не множиться на врожай і не стає
    втратою; кожен запис несе це полем `used_for_effect_size`.

    ЧИСЛО БЕЗ АВТОРА НЕ ЧИСЛО. Кожен поріг оголошує або РОДИНУ
    АВТОРИТЕТУ продукту (`app/core/parameter_authority.py`), або прямо
    зізнається, що автор — виконавець, і тоді несе `DRAFT`.

    ДРУГОГО ОГОЛОШЕННЯ ПОРОГА НЕ БУВАЄ. Там, де продукт уже має поріг із
    джерелом, причинний рушій його ЧИТАЄ, а не переписує своїм числом.
    Саме тому пороги ґрунту тут не константи, а виклик
    `відгук_ґрунту.критичний_рівень()` на ємності обміну конкретного
    поля, а поріг холодного ґрунту — покультурний `ґрунт_поріг_C`.

ЧОМУ ПОРІГ ВИКОНАВЦЯ ВЗАГАЛІ ДОПУСКАЄТЬСЯ. Кілька порогів автора в
продукті не мають: скільки сезонів поспіль тієї самої культури вважати
монокультурою, яку частку сезонів з оранкою вважати частою оранкою, і де
проходить межа видимості водного дефіциту. Кожен із них позначений
`DRAFT` і `authored_by = IMPLEMENTER`. Жоден не задає РОЗМІРУ ефекту:
розмір водної втрати рахує функція FAO-33 від самого відношення ETa/ETc,
а причини, що йдуть через порушення, у P1 ефекту не отримують узагалі.
"""
from app.core import parameter_authority as PA
from app.core import водний_баланс as ВБ
from app.core import відгук_ґрунту as ВГ

ВЕРСІЯ = "cause-detection-thresholds/p1/2.0.0"

# Роль, яку виконує будь-яке число з цього модуля. Інших ролей тут немає.
РОЛЬ = "DETECTION_ONLY"

АВТОР_ПРОДУКТ = "PRODUCT_PARAMETER_AUTHORITY"
АВТОР_ВИКОНАВЕЦЬ = "IMPLEMENTER"


class Поріг:
    """Один поріг виявлення з повним провенансом. Незмінний за побудовою."""

    __slots__ = ("key", "value", "unit", "authored_by", "authority_id",
                 "json_pointer", "citation", "approval_state", "comparison",
                 "note", "per_crop", "per_field")

    def __init__(self, key, value, unit, authored_by, approval_state,
                 comparison, authority_id=None, json_pointer=None,
                 citation=None, note=None, per_crop=False, per_field=False):
        self.key = key
        self.value = value
        self.unit = unit
        self.authored_by = authored_by
        self.authority_id = authority_id
        self.json_pointer = json_pointer
        self.citation = citation
        self.approval_state = approval_state
        self.comparison = comparison
        self.note = note
        self.per_crop = per_crop
        self.per_field = per_field

    def як_словник(self):
        return {
            "threshold_key": self.key,
            "value": self.value,
            "unit": self.unit,
            "comparison": self.comparison,
            "role": РОЛЬ,
            "used_for_effect_size": False,
            "authored_by": self.authored_by,
            "authority_id": self.authority_id,
            "authority_json_pointer": self.json_pointer,
            "source_citation": self.citation,
            "approval_state": self.approval_state,
            "owner_approved": (
                self.approval_state == PA.ApprovalState.OWNER_APPROVED),
            "varies_by_crop": self.per_crop,
            "varies_by_field": self.per_field,
            "thresholds_version": ВЕРСІЯ,
            "note": self.note,
        }


def _стан(parameter_id):
    """Стан ухвалення — з індексу авторитету продукту, не з нашого слова."""
    return PA.authority(parameter_id).approval_state


# ── ПОРОГИ, ЩО ЖИВУТЬ У ПАРАМЕТРАХ ПРОДУКТУ ────────────────────────────────
# Жодного числа нижче виконавець не вибирав: усі читаються з файлів, за які
# відповідає `parameter_authority`.

_ҐРУНТ_ПОКАЗНИК = {
    # канонічний механізм → (ключ показника у `відгук_на_рівень.json`,
    #                        колонка лабораторії, канонічний показник)
    "cause.soil_acidity_constraint": ("pH", "pH_KCl", "indicator.ph_kcl"),
    "cause.phosphorus_limitation": ("P", "P_Bray_норм",
                                    "indicator.soil_phosphorus"),
    "cause.potassium_limitation": ("K", "K", "indicator.soil_potassium"),
    "cause.magnesium_limitation": ("Mg", "Mg", "indicator.soil_magnesium"),
    "cause.sulfur_limitation": ("S", "S", "indicator.soil_sulfur"),
    "state.soil_organic_matter": ("органіка", "орг_речовина",
                                  "indicator.organic_matter"),
}


def ґрунтовий_ключ(canonical_id):
    return _ҐРУНТ_ПОКАЗНИК.get(canonical_id)


def ґрунтовий(canonical_id, культура=None, ЄКО=None, п=None):
    """Поріг достатності показника ґрунту — з авторитету `soil_response`.

    Для калію й магнію це НЕ константа: поріг рахується від ємності обміну
    саме цього поля (правка Власника 29.09.2026, яка живе в джерелі). Для
    фосфору він залежить від групи культури. Повертається `None`, коли
    джерело порога для цього показника не оголошує — і тоді стан лишається
    невідомим, а не «нормальним».
    """
    запис = _ҐРУНТ_ПОКАЗНИК.get(canonical_id)
    if запис is None:
        return None
    ключ = запис[0]
    п = п or ВГ.параметри()
    цитати = ВГ.джерела(ключ, п) or []
    стан = _стан("soil_response")
    цитата = "; ".join(цитати) or None

    if ключ == "органіка":
        пок = п["показники"]["органіка"]
        return Поріг("organic_matter_plateau", float(пок["плато_ор_відс"]),
                     "%", АВТОР_ПРОДУКТ, стан, "below",
                     authority_id="soil_response",
                     json_pointer="/показники/органіка/плато_ор_відс",
                     citation=цитата,
                     note="межа «низький / середній» за ДСТУ 4362:2004; "
                          "нижче 1,5 % джерело називає критичним")

    if ключ == "pH":
        # Перший тригер джерела — ВІЛЬНИЙ ВОДЕНЬ У ЄМНОСТІ, а не сам pH.
        # Цієї колонки канонічні ознаки поля не несуть, тому причинний
        # рушій користується другим штампом — самим pH — і каже про це
        # вголос, бо витяжки різні: джерело калібрувало водну, лабораторія
        # дала KCl. Поріг тому лишається порогом ВИЯВЛЕННЯ, і підвищеної
        # переносності з нього не виростає.
        лужний = (п["показники"]["pH"].get("лужний_бік") or {})
        return Поріг("ph_alkaline_side_starts",
                     float(лужний.get("починається_з")), "pH units",
                     АВТОР_ПРОДУКТ, стан, "above",
                     authority_id="soil_response",
                     json_pointer="/показники/pH/лужний_бік/починається_з",
                     citation=цитата,
                     note="кислий бік джерело веде вільним воднем ємності "
                          "(поріг 15 % ЄКО), і цієї колонки канонічні "
                          "ознаки поля не містять")

    рівень, звідки = ВГ.критичний_рівень(ключ, культура, ЄКО, None, п)
    if рівень is None:
        return None
    return Поріг("%s_critical_level" % ключ.lower(), float(рівень), "mg/kg",
                 АВТОР_ПРОДУКТ, стан, "below",
                 authority_id="soil_response",
                 json_pointer="/показники/%s/критичний" % ключ,
                 citation=цитата, per_crop=ключ == "P",
                 per_field=ключ in ("K", "Mg"), note=звідки)


def холодний_ґрунт(культура, параметри=None):
    """Покультурний поріг температури ґрунту на сівбі. Одного числа немає."""
    п = параметри or ВБ.параметри()
    к = (п.get("культури") or {}).get(культура) or {}
    поріг = к.get("ґрунт_поріг_C")
    if поріг is None:
        return None
    return Поріг("cold_soil_c", float(поріг), "°C", АВТОР_ПРОДУКТ,
                 _стан("water_balance_fao56"), "below",
                 authority_id="water_balance_fao56",
                 json_pointer="/культури/*/ґрунт_поріг_C",
                 citation=к.get("ґрунт_поріг_джерело"),
                 per_crop=True,
                 note="погодний реєстр культур · рішення Власника "
                      "28.09.2026: поріг свій у кожної культури")


def сухий_старт(параметри=None):
    """Два числа ознаки «сухий старт» — з того самого авторитету, що й баланс."""
    п = параметри or ВБ.параметри()
    пр = п["пороги_розробника"]
    return (
        Поріг("start_window_days", int(пр["діб_старту"]), "days",
              АВТОР_ПРОДУКТ, _стан("field_loss_envelope"), "window",
              authority_id="field_loss_envelope",
              json_pointer="/пороги_розробника/діб_старту",
              citation=пр.get("чому_старт"),
              note="джерело називає себе НЕ ПІДТВЕРДЖЕНИМ"),
        Поріг("wetting_rain_mm", float(пр["дощ_змочує_мм"]), "mm",
              АВТОР_ПРОДУКТ, _стан("field_loss_envelope"), "below",
              authority_id="field_loss_envelope",
              json_pointer="/пороги_розробника/дощ_змочує_мм",
              citation=пр.get("чому_старт"),
              note="джерело називає себе НЕ ПІДТВЕРДЖЕНИМ"),
    )


def стеля_водної_втрати(параметри=None):
    """Стеля частки врожаю, яку водний дефіцит може забрати. Не поріг виявлення."""
    п = параметри or ВБ.параметри()
    пр = п["пороги_розробника"]
    return Поріг("max_water_loss_fraction",
                 float(пр["максимум_втрати_від_води"]),
                 "fraction_of_attainable_yield", АВТОР_ПРОДУКТ,
                 _стан("field_loss_envelope"), "cap",
                 authority_id="field_loss_envelope",
                 json_pointer="/пороги_розробника/максимум_втрати_від_води",
                 note="стеля, яку водна функція FAO-33 не переступає; той "
                      "самий авторитет, яким користується метод А")


# ── ПОРОГИ, АВТОР ЯКИХ — ВИКОНАВЕЦЬ, І ЦЕ СКАЗАНО ─────────────────────────

_ВИКОНАВЦЯ = (
    Поріг("consecutive_same_crop_seasons", 2, "seasons", АВТОР_ВИКОНАВЕЦЬ,
          PA.ApprovalState.DRAFT, "at_least",
          note="скільки сезонів тієї самої культури поспіль називати "
               "монокультурою. Авторитету в продукті цей поріг не має; "
               "він вирішує лише ВИДИМІСТЬ порушення Т3 і до грошей не "
               "доходить, бо залочений crosswalk веде Т3 через порушення, "
               "а не через експозицію"),
    Поріг("crop_return_interval_seasons", 3, "seasons", АВТОР_ВИКОНАВЕЦЬ,
          PA.ApprovalState.DRAFT, "below",
          note="КОРОТКИЙ інтервал повернення культури на те саме поле. Це "
               "ІНШЕ порушення, ніж монокультура: Т3 питає «скільки разів "
               "поспіль», Т4 питає «через скільки сезонів повернулись». "
               "Поріг виконавця, і горизонт журналу тут усього три "
               "попередники — тому довший інтервал не вимірюється, а не "
               "оголошується нормальним"),
    Поріг("inversion_tillage_share", 0.5, "fraction_of_recorded_seasons",
          АВТОР_ВИКОНАВЕЦЬ, PA.ApprovalState.DRAFT, "at_least",
          note="яку частку записаних сезонів з оранкою називати ЧАСТОЮ "
               "оранкою. Канонічне порушення зветься "
               "`violation.frequent_inversion_tillage`, тобто частота — "
               "частина самої тожсамості, а не додаток до неї. Авторитету "
               "в продукті немає; поріг оголошений чернеткою"),
    Поріг("inversion_tillage_min_seasons", 3, "seasons", АВТОР_ВИКОНАВЕЦЬ,
          PA.ApprovalState.DRAFT, "at_least",
          note="менше трьох записаних сезонів обробітку — частоту міряти "
               "нема на чому: механізм лишається НЕ ПЕРЕВІРЯЄТЬСЯ, а не "
               "«оранки немає»"),
    Поріг("critical_phase_eta_etc_deficit", 0.80, "ratio",
          АВТОР_ВИКОНАВЕЦЬ, PA.ApprovalState.DRAFT, "below",
          note="ETa/ETc у КРИТИЧНІЙ ФАЗІ, нижче якого дефіцит вважається "
               "вираженим. FAO-33 порога не публікує: вона публікує НАХИЛ "
               "(Ky), а не межу «є / немає». Тому межа ВИДИМОСТІ оголошена "
               "виконавцем і позначена чернеткою, тоді як РОЗМІР ефекту "
               "рахується функцією FAO-33 від самого відношення, а не від "
               "цього порога"),
    Поріг("critical_phase_half_rule", 0.5, "fraction_of_critical_phase",
          АВТОР_ВИКОНАВЕЦЬ, PA.ApprovalState.DRAFT, "at_least",
          note="ПРАВИЛО ПОЛОВИНИ ФАЗИ, одне на два рядки: П5 називає "
               "розподіл нерівним, коли найдовша суха смуга займає щонайменше "
               "половину критичної фази, а П4 називає опади низькими, коли "
               "вони покрили менше за половину водного попиту тієї самої "
               "фази. Абсолютна кількість діб тут була б неправильна за "
               "побудовою: критична фаза на цих культурах триває від 43 до "
               "66 діб, і десять діб означають у них різні речі — на "
               "когорті поріг «10 діб» виражався на 114 поле-роках зі 118, "
               "тобто не розрізняв нічого. Половина — СТРУКТУРНА частка, а "
               "не підігнане число: під неї не калібрувався жоден лічильник, "
               "і чутливість до інших відсічок подана в звіті окремо. Обидва "
               "рядки ефекту не отримують: П4 — показник, П5 — "
               "підтверджувальний рядок водного вузла"),
    Поріг("seedbed_soil_moisture", 0.20, "m3/m3", АВТОР_ВИКОНАВЕЦЬ,
          PA.ApprovalState.DRAFT, "below",
          note="обʼємна вологість верхнього шару у вікні старту, нижче "
               "якої посівне ложе називається сухим. Поріг виконавця"),
)

ВИКОНАВЦЯ = {п.key: п for п in _ВИКОНАВЦЯ}


def виконавця(ключ):
    return ВИКОНАВЦЯ[ключ]


def значення(ключ):
    return ВИКОНАВЦЯ[ключ].value


def специфікація(параметри=None, п_ґрунту=None):
    """Повний машиночитний опис порогів виявлення — для звіту й сторожі."""
    п = параметри or ВБ.параметри()
    пг = п_ґрунту or ВГ.параметри()
    ґрунтові = []
    for canonical_id in sorted(_ҐРУНТ_ПОКАЗНИК):
        # Показується на НЕЙТРАЛЬНІЙ ємності: сам факт, що поріг залежить
        # від поля, видно полем `varies_by_field`, а не підставленим числом.
        поріг = ґрунтовий(canonical_id, None, None, пг)
        if поріг is None:
            # Поріг, який залежить від ємності, на нейтральній ємності
            # числа не має — і це теж правда про нього.
            ґрунтові.append({"cause_id": canonical_id,
                             "value_without_field_cec": None,
                             "authority_id": "soil_response",
                             "approval_state": _стан("soil_response"),
                             "role": РОЛЬ,
                             "used_for_effect_size": False,
                             "varies_by_field": True})
            continue
        ґрунтові.append(dict(поріг.як_словник(), cause_id=canonical_id))
    культури = sorted((п.get("культури") or {}))
    холод = {}
    for культура in культури:
        т = холодний_ґрунт(культура, п)
        холод[культура] = т.як_словник() if т else None
    return {
        "thresholds_version": ВЕРСІЯ,
        "role_of_every_threshold_here": РОЛЬ,
        "no_threshold_here_sets_effect_size": True,
        "soil": ґрунтові,
        "water_loss_cap": стеля_водної_втрати(п).як_словник(),
        "dry_start": [т.як_словник() for т in сухий_старт(п)],
        "cold_soil_by_crop": холод,
        "implementer_authored": [т.як_словник() for т in _ВИКОНАВЦЯ],
        "implementer_authored_count": len(_ВИКОНАВЦЯ),
        "product_authority_families_consumed": sorted(
            {"soil_response", "water_balance_fao56", "field_loss_envelope"}),
        "authority_snapshot_source": "app/core/parameter_authority.py",
        "missing_threshold_means_state_unknown_not_absent": True,
    }
