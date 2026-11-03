# -*- coding: utf-8 -*-
"""Спільне для збирачів пакетів: шляхи до джерел, запис JSONL, розбір культур, норм і кратності.

Правило всіх збирачів: нічого не домислювати. Чого джерело не каже — `null` і поруч причина. Кожен запис несе
місце в джерелі (файл, аркуш, рядок). Культуру не зводять префіксом: «пшениця» не дорівнює «пшениця озима»,
сезонність — окреме поле, і якщо джерело її не назвало, вона `null`.
"""

import csv
import datetime
import hashlib
import json
import os
import pathlib
import re

КОРІНЬ = pathlib.Path(__file__).resolve().parents[4]
ВИХІД = КОРІНЬ / "пакети_даних"

# Джерела лежать поза репозиторієм; шлях можна перевизначити змінною оточення.
КНИГА_ВЛАСНИКА = pathlib.Path(os.environ.get(
    "FF_КНИГА_ЗЗР",
    r"C:\WORK D\Agroplace-weather\data\research_inputs\owner_2026-07-06\zzr_catalog_registry_moa_eu_2026-01-30.xlsx"))
АТОМИ_AGROPLACE = pathlib.Path(os.environ.get("FF_AGROPLACE_ATOMI", r"C:\WORK D\Agroplace-weather\data\atom_kb"))
HRAC_ЧУТЛИВІСТЬ_TS = pathlib.Path(os.environ.get(
    "FF_AGROPLACE_HRAC_TS", r"C:\WORK D\Agroplace-weather\lib\data\hrac_crop_sensitivity.ts"))
ПРИВАТНЕ = pathlib.Path(os.environ.get("FF_PRIVATE_ROOT") or r"C:\WORK D\FieldFactor\робота")
ДОСЛІДЖЕННЯ_ЕФЕКТИВНОСТІ = ПРИВАТНЕ / "_дослідження" / "ефективність_2026-10-28"
КЛАСИФІКАЦІЇ_ОФІЦІЙНІ = ПРИВАТНЕ / "_дослідження" / "класифікації_2026-11-03"
ЗВІРЕНІ_ПРЕПАРАТИ = КОРІНЬ / "app" / "core" / "довідники" / "звірені_препарати.json"

СЬОГОДНІ = datetime.date(2026, 11, 3)   # дата збирання пакетів; не «зараз», щоб прогін відтворювався


def sha256(шлях):
    h = hashlib.sha256()
    with open(шлях, "rb") as ф:
        for шматок in iter(lambda: ф.read(1 << 20), b""):
            h.update(шматок)
    return h.hexdigest()


def опис_файла(шлях):
    шлях = pathlib.Path(шлях)
    return {"файл": шлях.name, "шлях": str(шлях), "sha256": sha256(шлях), "байтів": шлях.stat().st_size}


def записати_jsonl(шлях, записи):
    шлях = pathlib.Path(шлях)
    шлях.parent.mkdir(parents=True, exist_ok=True)
    with open(шлях, "w", encoding="utf-8", newline="\n") as ф:
        for з in записи:
            ф.write(json.dumps(з, ensure_ascii=False, sort_keys=False) + "\n")
    return len(записи)


def _клітинка(в):
    if в is None:
        return ""
    if isinstance(в, bool):
        return "true" if в else "false"
    if isinstance(в, (list, dict)):
        return json.dumps(в, ensure_ascii=False)
    return str(в)


def записати_csv(шлях, записи, колонки):
    """Великі пласкі таблиці — CSV (UTF-8, кома, RFC 4180). Порожня клітинка = null; список/словник — JSON."""
    шлях = pathlib.Path(шлях)
    шлях.parent.mkdir(parents=True, exist_ok=True)
    with open(шлях, "w", encoding="utf-8", newline="") as ф:
        п = csv.writer(ф, lineterminator="\n")
        п.writerow(колонки)
        for з in записи:
            зайві = set(з) - set(колонки)
            if зайві:
                raise ValueError(f"{шлях.name}: поля поза колонками: {sorted(зайві)}")
            п.writerow([_клітинка(з.get(к)) for к in колонки])
    return len(записи)


def читати_csv(шлях):
    with open(шлях, encoding="utf-8", newline="") as ф:
        return [{к: (в if в != "" else None) for к, в in р.items()} for р in csv.DictReader(ф)]


def читати_jsonl(шлях):
    with open(шлях, encoding="utf-8") as ф:
        return [json.loads(р) for р in ф if р.strip()]


def записати_json(шлях, дані):
    шлях = pathlib.Path(шлях)
    шлях.parent.mkdir(parents=True, exist_ok=True)
    with open(шлях, "w", encoding="utf-8", newline="\n") as ф:
        json.dump(дані, ф, ensure_ascii=False, indent=1)
        ф.write("\n")


def невідомо(причина):
    """Порожнє значення з причиною — так у пакетах позначено все, чого джерело не дає."""
    return {"значення": None, "причина": причина}


def хеш_ід(префікс, *частини, довжина=12):
    h = hashlib.sha1("\x1f".join(str(ч) for ч in частини).encode("utf-8")).hexdigest()
    return f"{префікс}-{h[:довжина]}"


def чисто(т):
    return re.sub(r"\s+", " ", "" if т is None else str(т)).strip()   # 0 — це значення, не порожнеча


def число(т):
    if т is None:
        return None
    try:
        return float(str(т).strip().replace(",", "."))
    except ValueError:
        return None


def дата(значення):
    """datetime / 'dd/mm/yyyy' / 'dd.mm.yyyy' / 'yyyy-mm-dd' → 'yyyy-mm-dd'; що не розібрано — None."""
    if значення is None or значення == "":
        return None
    if isinstance(значення, datetime.datetime):
        return значення.date().isoformat()
    if isinstance(значення, datetime.date):
        return значення.isoformat()
    т = str(значення).strip()
    м = re.fullmatch(r"(\d{1,2})[./](\d{1,2})[./](\d{4})", т)
    if м:
        try:
            return datetime.date(int(м.group(3)), int(м.group(2)), int(м.group(1))).isoformat()
        except ValueError:
            return None
    м = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})(?:[ T].*)?", т)
    if м:
        return f"{м.group(1)}-{м.group(2)}-{м.group(3)}"
    return None


# ── назви речовин ──────────────────────────────────────────────────────────────────────────────────────────

def ключ_речовини(назва):
    """Ключ порівняння назви речовини: регістр, апостроф, «2.4-Д»=«2,4-Д», ™®, зайві пробіли біля дефіса."""
    s = str(назва or "").lower()
    s = s.replace("’", "'").replace("ʼ", "'").replace("`", "'")
    s = re.sub(r"[™®©]", "", s)
    s = re.sub(r"(\d)\.(\d)-", r"\1,\2-", s)
    s = re.sub(r"\s*-\s*", "-", s)
    s = re.sub(r"\s+", " ", s).strip(" .,;")
    return s


# ── торгові назви (за `робота/_АІК_база/крок6_реєстр.py`, той самий ключ) ─────────────────────────────────

ФОРМИ = (r"(?:к\.?\s?е|к\.?\s?с|в\.?\s?г|в\.?\s?р\.?\s?к|в\.?\s?р|м\.?\s?д|с\.?\s?п|з\.?\s?п|"
         r"т\.?\s?к\.?\s?с|т\.?\s?к|р\.?\s?к|с\.?\s?к|о\.?\s?д|в\.?\s?с\.?\s?к|м\.?\s?к\.?\s?с|"
         r"т\.?\s?н|р\.?\s?г|SC|EC|WG|SL|OD|ZC|WP|SE|FS|CS|SG|EW|ES|TZ)")
ХВОСТИ = r"(?:бт|bt)"


def ключ_препарату(назва):
    """Назва → ключ порівняння: без форми, без чисел, без регістру й розділових, без хвоста «БТ»."""
    s = str(назва or "")
    s = re.sub(r"[™®©]", "", s)
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"[«»\"'`]", " ", s)
    s = re.sub(r"\b" + ФОРМИ + r"\b\.?", " ", s, flags=re.I)
    s = re.sub(r"\d+([.,]\d+)?\s*(г/л|г/кг|%|мл|л|кг)?", " ", s)
    s = re.sub(r"[^\w\s]", " ", s, flags=re.U)
    s = re.sub(r"\s+", " ", s).strip().lower()
    s = re.sub(r"\s+" + ХВОСТИ + r"\s*$", "", s)
    return s.strip()


# ── культури ───────────────────────────────────────────────────────────────────────────────────────────────

# (канонічна назва, зразок основи слова, група?) — порядок важливий: вужчі зразки раніше ширших.
КУЛЬТУРИ = [
    ("зернові колосові", r"зернов\w*\s+колосов|колосов\w*\s+зернов", True),
    ("зернові", r"\bзернов\w*", True),
    ("буряк цукровий", r"буряк\w*\s+цукров|цукров\w*\s+буряк", False),
    ("буряк кормовий", r"буряк\w*\s+кормов|кормов\w*\s+буряк", False),
    ("буряк столовий", r"буряк\w*\s+столов|столов\w*\s+буряк", False),
    ("буряк", r"\bбуряк", False),
    ("пшениця", r"\bпшениц", False),
    ("ячмінь", r"\bячм[еі]н", False),
    ("жито", r"\bжит[оаі]\b", False),
    ("тритикале", r"\bтритик[аі]ле", False),
    ("овес", r"\bов[ес]с|\bвівс|\bовес", False),
    ("кукурудза", r"\bкукурудз", False),
    ("соняшник", r"\bсоняшник", False),
    ("соя", r"\bсо[яїєю]\b|\bсоєю\b|\bсої\b", False),
    ("ріпак", r"\bріпак", False),
    ("гірчиця", r"\bгірчиц", False),
    ("горох", r"\bгоро[хс]", False),
    ("нут", r"\bнут\w*", False),
    ("квасоля", r"\bквасол", False),
    ("сочевиця", r"\bсочевиц", False),
    ("люпин", r"\bлюпин", False),
    ("льон", r"\bль[оо]н|\bльону", False),
    ("сорго", r"\bсорго", False),
    ("просо", r"\bпрос[оа]\b", False),
    ("гречка", r"\bгречк|\bгречан", False),
    ("рис", r"\bрис\w*\b", False),
    ("картопля", r"\bкартопл", False),
    ("томати", r"\bтомат", False),
    ("огірки", r"\bогір", False),
    ("цибуля", r"\bцибул", False),
    ("морква", r"\bморкв", False),
    ("капуста", r"\bкапуст", False),
    ("яблуня", r"\bяблун", False),
    ("груша", r"\bгруш", False),
    ("виноград", r"\bвиноград", False),
    ("люцерна", r"\bлюцерн", False),
    ("конюшина", r"\bконюшин", False),
    ("хміль", r"\bхм[іе]л", False),
    ("полуниця", r"\bполуниц", False),
    ("мак", r"\bмак(?:у)?\b", False),
    ("тютюн", r"\bтютюн", False),
    ("рицина", r"\bрицин", False),
    ("черешня", r"\bчерешн", False),
    ("вишня", r"\bвишн", False),
    ("слива", r"\bслив", False),
    ("персик", r"\bперсик", False),
    ("абрикос", r"\bабрикос", False),
    ("суниця", r"\bсуниц", False),
    ("малина", r"\bмалин", False),
    ("смородина", r"\bсмородин", False),
    ("лохина", r"\bлохин", False),
    ("баклажани", r"\bбаклажан", False),
    ("перець", r"\bпер[еця]ц", False),
    ("кавуни", r"\bкавун", False),
    ("дині", r"\bдин[яі]", False),
    ("часник", r"\bчасник", False),
    ("горіх", r"\bгоріх", False),
    # групи культур і категорії угідь: не культура, а те, що джерело назвало саме так
    ("зернобобові", r"\bзернобобов", True),
    ("овочеві", r"\bовоч", True),
    ("баштанні", r"\bбаштан", True),
    ("плодово-ягідні", r"\bплодово-ягідн", True),
    ("плодові", r"\bплодов", True),
    ("ягідні", r"\bягідн", True),
    ("олійні", r"\bолійн", True),
    ("технічні", r"\bтехнічн", True),
    ("бобові", r"\bбобов", True),
    ("багаторічні трави", r"\bбагаторічн\w*\s+(?:\w+\s+)?трав", True),
    ("трави", r"\bтрав[аиі]?\b", True),
    ("пар (поле під паром)", r"\bпар(?:и|ах|ів|у)?\b", True),
    ("землі несільськогосподарського призначення", r"несільсько", True),
]
_СЕЗОН_ОЗИМ = re.compile(r"\bозим\w*", re.I)
_СЕЗОН_ЯР = re.compile(r"\bяр(?:а|ий|і|е|ого|ої|ому|ій|их|им|у)\b", re.I)
_СТІЙКІ = re.compile(r"стійк\w*\s+до\s+(?:дії\s+)?([^),;]+)", re.I)


def нормалізувати_культуру(текст):
    """Текст культури → {культура, група, сезонність, умова_стійкості}. Що не впізнано — культура None."""
    т = чисто(текст)
    мала = т.lower()
    культура, група = None, None
    for назва, зразок, гр in КУЛЬТУРИ:
        if назва.startswith("пар ") and re.search(r"\bПАР\b", т):
            continue   # «ПАР» великими — поверхнево-активна речовина, не поле під паром
        if re.search(зразок, мала):
            культура, група = назва, гр
            break
    озима, яра = bool(_СЕЗОН_ОЗИМ.search(мала)), bool(_СЕЗОН_ЯР.search(мала))
    сезон = "озима і яра" if озима and яра else "озима" if озима else "яра" if яра else None
    стійкі = _СТІЙКІ.search(мала)
    return {
        "культура": культура,
        "група_культур": None if культура is None else bool(група),
        "сезонність": сезон,
        "лише_стійкі_гібриди_сорти": чисто(стійкі.group(0)) if стійкі else None,
    }


# ── норми, кратність ──────────────────────────────────────────────────────────────────────────────────────

ЧИСЛО = r"\d+(?:[.,]\d+)?"
ОДИНИЦЯ = (r"(?:мл|л|кг|г)\s*/\s*(?:100\s*кг|10\s*кг|1\s*кг|кг|100\s*л|10\s*л|1\s*л|л|100\s*м\s*[2²]|"
           r"м\s*[2²]|м\s*[3³]|тонну|1\s*т|т|га)(?![а-яіїєґa-z])")
НОРМА = re.compile(rf"({ЧИСЛО})(?:\s*(?:[-–—]|до)\s*({ЧИСЛО}))?\s*({ОДИНИЦЯ})", re.I)

_КРАТНІСТЬ_СЛОВА = {"одно": 1, "дво": 2, "три": 3, "чотири": 4, "пяти": 5, "п'яти": 5, "шести": 6}
_КРАТНО = re.compile(r"(одно|дво|три|чотири|п'?яти|шести)(?:\s*[-–]\s*(одно|дво|три|чотири|п'?яти|шести))?кратн",
                     re.I)
_КРАТНО_ЦИФРОЮ = re.compile(r"(\d)\s*(?:[-–]\s*(\d))?\s*(?:-?х\s*)?(?:-?\s*кратн|раз(?:и|ів)?\b|обробк)", re.I)


_КРАТНІСТЬ_ПІСЛЯ = re.compile(r"кратн\w*(?:\s+обробок)?\s*[:-]?\s*(\d)(?!\d)(?:\s*[-–]\s*(\d)(?!\d))?", re.I)


def одиниця_норми(т):
    return re.sub(r"\s+", "", str(т)).replace("м²", "м2").replace("м³", "м3").lower()


def кратність(текст):
    """Найбільша кількість обробок, названа в тексті; None, якщо не названо."""
    т = str(текст or "").lower().replace("’", "'").replace("ʼ", "'")
    знайдено = []
    for м in _КРАТНО.finditer(т):
        знайдено.append(_КРАТНІСТЬ_СЛОВА[(м.group(2) or м.group(1)).replace("'", "")])
    for м in _КРАТНО_ЦИФРОЮ.finditer(т):
        знайдено.append(int(м.group(2) or м.group(1)))
    for м in _КРАТНІСТЬ_ПІСЛЯ.finditer(т):
        знайдено.append(int(м.group(2) or м.group(1)))
    return max(знайдено) if знайдено else None
