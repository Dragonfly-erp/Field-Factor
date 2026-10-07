# -*- coding: utf-8 -*-
"""ОДНА сутність поля на весь продукт.

НАВІЩО ЦЕЙ ФАЙЛ. Доти ідентичність поля жила в кількох місцях: реєстр
господарства знав повний код `<префікс><код>`, payload екрана 02 ніс той
самий код із відрізаним префіксом, а дослідний Y1-шлях не міг їх зшити й
звітував `TYPE_IDENTITY_JOIN_UNAVAILABLE`. Другої ідентичності більше немає:
канонічний ключ — ОДИН, і він приходить із реєстру господарства.

    canonical_field_id   ключ join між усіма шарами продукту
    display_name         те, що бачить агроном (код поля господарства)

ТВЕРДИЙ ІНВАРІАНТ:

    НЕМАЄ КОНТУРУ   ≠   НЕМАЄ ПОЛЯ

Геометрія — АТРИБУТ / шар даних, а не ідентичність. Поле існує як сутність
навіть без контуру, без лабораторії й без журналу операцій: відсутній шар
обмежує висновок, а не участь поля в продукті (`DEC-024`).

Таблиці відповідності `screen02_record → canonical_field_id` тут немає й не
буде: ідентичність не вгадується за схожістю і не зшивається за назвою.
Коротка форма коду отримується з канонічної ОГОЛОШЕНИМ префіксом
господарства (`середовище.коротко`), і це звуження для показу, а не другий
ключ.
"""
import json
import pathlib

# Стан геометрії. Три слова, а не прапорець «так/ні»: «не знаємо» і «немає»
# — різні стани, і мовчазне злиття їх у `False` робило б із незнання факт.
ГЕОМЕТРІЯ_Є = "GEOMETRY_PRESENT"
ГЕОМЕТРІЯ_НЕМАЄ = "GEOMETRY_ABSENT"
ГЕОМЕТРІЯ_НЕВІДОМО = "GEOMETRY_UNKNOWN"

_ТАК = {"так", "yes", "true", "1"}
_НІ = {"ні", "нi", "no", "false", "0"}


def _число(значення):
    if значення is None or значення == "" or isinstance(значення, bool):
        return None
    try:
        return float(значення)
    except (TypeError, ValueError):
        return None


def _стан_геометрії(прапорець, геометрія_індекс, canonical_field_id):
    """Стан геометрії поля з реєстру й необовʼязкового покажчика контурів."""
    якщо_є = (геометрія_індекс or {}).get(canonical_field_id)
    якщо_є = якщо_є if isinstance(якщо_є, dict) else None
    текст = str(прапорець).strip().lower() if прапорець is not None else ""
    if якщо_є or текст in _ТАК:
        return ГЕОМЕТРІЯ_Є, якщо_є
    if текст in _НІ:
        return ГЕОМЕТРІЯ_НЕМАЄ, None
    return ГЕОМЕТРІЯ_НЕВІДОМО, None


class Поле:
    """Сутність поля господарства. Один обʼєкт на один канонічний ключ.

    Геометрія, лабораторія й журнал операцій живуть тут як АТРИБУТИ стану, а
    не як умова існування.
    """

    __slots__ = ("farm_id", "canonical_field_id", "display_name",
                 "source_field_name", "area_ha", "area_role", "massif",
                 "subdivision", "geometry_state", "geometry_reference",
                 "centroid_lat", "centroid_lon", "has_soil_lab",
                 "has_operations", "weather_point_id")

    def __init__(self, farm_id, canonical_field_id, display_name,
                 source_field_name, area_ha, massif, subdivision,
                 geometry_state, geometry_reference, centroid_lat,
                 centroid_lon, has_soil_lab, has_operations,
                 weather_point_id):
        self.farm_id = farm_id
        self.canonical_field_id = canonical_field_id
        self.display_name = display_name
        self.source_field_name = source_field_name
        self.area_ha = area_ha
        # Площа названа роллю, а не «просто площею»: заявлена в реєстрі й
        # обчислена з полігонів — різні числа (див. `farm_identity`).
        self.area_role = "registry_accounting_area_ha"
        self.massif = massif
        self.subdivision = subdivision
        self.geometry_state = geometry_state
        self.geometry_reference = geometry_reference
        self.centroid_lat = centroid_lat
        self.centroid_lon = centroid_lon
        self.has_soil_lab = has_soil_lab
        self.has_operations = has_operations
        self.weather_point_id = weather_point_id

    @property
    def має_геометрію(self):
        return self.geometry_state == ГЕОМЕТРІЯ_Є

    def як_словник(self):
        return {
            "farm_id": self.farm_id,
            "canonical_field_id": self.canonical_field_id,
            "display_name": self.display_name,
            "source_field_name": self.source_field_name,
            "area_ha": self.area_ha,
            "area_role": self.area_role,
            "massif": self.massif,
            "subdivision": self.subdivision,
            "geometry_state": self.geometry_state,
            "geometry_reference": self.geometry_reference,
            "has_soil_lab": self.has_soil_lab,
            "has_operations": self.has_operations,
            "weather_point_id": self.weather_point_id,
        }

    def __repr__(self):
        return "Поле(%s, %s)" % (self.canonical_field_id, self.geometry_state)


def побудувати(реєстр_рядки, farm_id, префікс_поля="",
               геометрія_індекс=None):
    """Рядки реєстру господарства → `{canonical_field_id: Поле}`.

    `реєстр_рядки` — записи реєстру полів (`fields_all`), де ключ поля вже
    канонічний. `префікс_поля` — ОГОЛОШЕНИЙ спільний початок кодів цього
    господарства; він ріжеться тільки для показу людині.

    Кожен рядок реєстру дає рівно одну сутність. Поле без контуру, без
    площі, без масиву й без історії врожайності однаково лишається сутністю.
    """
    поля = {}
    for рядок in реєстр_рядки or ():
        ключ = рядок.get("field_id")
        if ключ in (None, ""):
            # Рядок без ідентичності не вгадується: він не поле.
            continue
        ключ = str(ключ)
        if ключ in поля:
            raise ValueError(
                "реєстр господарства має два рядки на один канонічний ключ "
                "поля; поля не зливаються за схожістю")
        коротке = (ключ[len(префікс_поля):]
                   if префікс_поля and ключ.startswith(префікс_поля) else ключ)
        стан, посилання = _стан_геометрії(
            рядок.get("має_контур"), геометрія_індекс, ключ)
        поля[ключ] = Поле(
            farm_id=farm_id,
            canonical_field_id=ключ,
            # Код поля, під яким його знає агроном господарства. Це та сама
            # ідентичність, звужена для показу, а не другий ключ.
            display_name=коротке,
            source_field_name=коротке,
            area_ha=_число(рядок.get("площа_га")),
            massif=рядок.get("масив"),
            subdivision=рядок.get("підрозділ"),
            geometry_state=стан,
            geometry_reference=посилання,
            centroid_lat=_число(рядок.get("центроїд_lat")),
            centroid_lon=_число(рядок.get("центроїд_lon")),
            has_soil_lab=str(рядок.get("має_аналіз") or "").lower() in _ТАК,
            has_operations=str(рядок.get("має_операції") or "").lower() in _ТАК,
            weather_point_id=рядок.get("метеоточка_id"),
        )
    return поля


def з_файлу(шлях, farm_id, префікс_поля="", геометрія_шлях=None):
    """Те саме з файлу реєстру. Шлях приходить зовні — метод його не знає."""
    шлях = pathlib.Path(шлях)
    рядки = json.loads(шлях.read_text(encoding="utf-8"))
    індекс = None
    if геометрія_шлях:
        геометрія_шлях = pathlib.Path(геометрія_шлях)
        if геометрія_шлях.exists():
            індекс = json.loads(геометрія_шлях.read_text(encoding="utf-8"))
            if not isinstance(індекс, dict):
                індекс = None
    return побудувати(рядки, farm_id, префікс_поля, індекс)


def склад(поля):
    """Склад реєстру словами. Лічильники, не ідентичності."""
    усього = len(поля)
    з_геометрією = sum(1 for п in поля.values() if п.має_геометрію)
    невідомо = sum(1 for п in поля.values()
                   if п.geometry_state == ГЕОМЕТРІЯ_НЕВІДОМО)
    return {
        "product_field_count": усього,
        "fields_with_geometry": з_геометрією,
        "fields_without_geometry": усього - з_геометрією,
        "fields_with_unknown_geometry": невідомо,
        "fields_with_soil_lab": sum(1 for п in поля.values() if п.has_soil_lab),
        "fields_with_operations": sum(1 for п in поля.values()
                                      if п.has_operations),
        "canonical_field_id_source": "farm field registry · field_id",
        "display_name_source": "same canonical key narrowed by declared farm "
                               "field-code prefix",
        "geometry_is_identity": False,
        "permanent_screen02_alias_table": False,
    }
