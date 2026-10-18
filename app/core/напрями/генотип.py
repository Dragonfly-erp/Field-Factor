# -*- coding: utf-8 -*-
"""Ідентичність генотипу й ДЖЕРЕЛЬНІ характеристики · без fuzzy-match.

ЩО ЦЕ ВИПРАВЛЯЄ. Селектор книги перевіряв `NAMED_GENOTYPE_ONLY` на
ПРИСУТНІСТЬ будь-якої задокументованої генетики, а не на ЗБІГ. Тому
рядок `V-K02`, написаний для `LAURO` (ФАО 300), ставав придатним для
поля, засіяного `P9074`, — лише тому, що якась назва гібрида в журналі
взагалі була. Це давало довідкову смугу чужого гібрида.

ЖУРНАЛ НЕСЕ НЕ НАЗВУ, А РЯДОК НАКЛАДНОЇ. У реальних записах стоїть
«Насіння гібриду кукурудзи ЛГ30267 (Пончо)», «насіння кукурудзи П8723
Форс Зеа (UA-17-220/0876-21/5161373)», «Амбасадор Круїзер». Тут три
різні речі в одному полі:

    ЛГ30267          назва гібрида
    Пончо · Круїзер · Форс Зеа   ОБРОБКА НАСІННЯ, не генотип
    UA-17-220/…      складський/партійний код

`Круїзер`, `Форс Зеа` і `Пончо` — торгові назви інсектицидних обробок
насіння. Залишити їх у назві означало б отримати «гібрид Амбасадор
Круїзер», якого не існує, і не збігтися з жодним джерелом.

ДВІ НАЗВИ В ОДНІЙ КЛІТИНЦІ — ЦЕ НЕОДНОЗНАЧНІСТЬ, А НЕ ВИБІР.
«Архітект/Шерпа» і «Архітект, Амбассадор, Атора» означають, що поле
засіяне не одним генотипом або що запис не розділяє події. Додаток
прямо забороняє fuzzy-match ambiguous name до іншого гібрида, тому тут
НЕ обирається перша назва: стан лишається `AMBIGUOUS_MULTIPLE`, і
рядок книги, обмежений названим генотипом, підтвердженого збігу не
отримує.

БЛИЗЬКА НАЗВА — ЦЕ ІНША НАЗВА. Господарство записало `PT 302`; книга
має рядки для `PT305`. Це РІЗНІ гібриди, і жодна нормалізація пробілів
не має права їх зблизити. Збіг тут — лише точна рівність нормалізованих
назв, без відстаней Левенштейна й без префіксів.

ПРОЧИТАНЕ ПЕРВИННЕ ДЖЕРЕЛО ПРОТИ ПЕРЕКАЗУ. Характеристика входить у
ВОРОТА придатності лише тоді, коли первинне джерело справді прочитане
(`primary_source_read: True`). Для `P9074`, `P8723` і `P9610` сторінки
Corteva з цього середовища недосяжні: числа ФАО відомі лише з переказу
пошукового індексу. Такі значення зберігаються як КАНДИДАТИ з власним
станом і воротами НЕ стають — інакше книжковий присуд спирався б на
джерело, якого ніхто не читав.
"""
import hashlib
import json
import os
import re
import unicodedata
from copy import deepcopy

ВЕРСІЯ = "genotype-identity/1.0.0"

# ── СТАНИ ІДЕНТИЧНОСТІ ──────────────────────────────────────────────────
ОДНА = "ONE_GENOTYPE_IDENTIFIED"
БАГАТО = "AMBIGUOUS_MULTIPLE_GENOTYPES_IN_ONE_RECORD"
НЕ_РОЗІБРАТИ = "RECORD_TEXT_YIELDS_NO_GENOTYPE_NAME"
ВІДСУТНЯ = "NO_GENOTYPE_RECORDED"

# ── СТАНИ ЗБІГУ З РЯДКОМ КНИГИ ──────────────────────────────────────────
ЗБІГ = "GENOTYPE_MATCHES_THE_ROW"
НЕ_ТОЙ = "ROW_IS_FOR_A_DIFFERENT_NAMED_GENOTYPE"
НЕ_ВСТАНОВЛЕНО = "GENOTYPE_IDENTITY_IS_NOT_ESTABLISHED_FOR_THIS_RECORD"

# ── КЛАСИ ДЖЕРЕЛА ХАРАКТЕРИСТИК ─────────────────────────────────────────
ПАСПОРТ = "MANUFACTURER_PASSPORT"
КАТАЛОГ = "OFFICIAL_DISTRIBUTOR_CATALOGUE"
ПЕРЕКАЗ = "SEARCH_INDEX_SUMMARY_NOT_PRIMARY_READ"
ВЛАСНИК = "OWNER_DECLARED"

# Обробки насіння й службові слова, які НЕ є частиною назви генотипу.
# Перелік закритий і названий: кожне слово тут — реальна торгова назва
# обробки або складське слово з накладної, а не здогад.
ОБРОБКИ = (
    "круїзер", "cruiser", "форс зеа", "форс", "force zea", "пончо",
    "poncho", "максим", "maxim", "лумісена", "lumisena", "редіго",
    "redigo", "модесто", "modesto", "сідірон", "seedron",
    # LumiGEN — торгова марка обробки насіння Corteva. У записах вона
    # стоїть просто після номера гібрида («P9074 LMG»), тому без цього
    # рядка назва не збігалася з жодним джерелом.
    "lmg", "lumigen",
)
СЛУЖБОВІ = (
    "насіння", "насiння", "гібриду", "гібрида", "гибрида", "гібрид",
    "кукурудзи", "кукурудза", "озимого", "ріпаку", "рiпаку", "ріпак",
    "соняшнику", "соняшника", "пшениці", "сої", "україна", "ukraine",
    "ор", "жита", "протравлене", "протруєне",
)

# Складські/партійні коди: `UA-17-220/0876-21/5161373`, `F0964M037655SM`,
# `3015000`, `1,5М`.
КОД_ПАРТІЇ = re.compile(
    r"\b(?:UA-\d+[-/\d]*|[A-Z]\d{3,}[A-Z0-9]{4,}|\d{6,})\b")
ФАСУВАННЯ = re.compile(r"\b\d+[.,]?\d*\s*[МM]\b")
ДУЖКИ = re.compile(r"\(([^)]*)\)")
РОЗДІЛЬНИКИ = re.compile(r"\s*[/,;]\s*|\s+та\s+")
# Повний опис товару в дужках, а не аліас генотипу. Не прибираємо
# «Лімагрейн» із довільних назв і не відкидаємо невідомий текст у дужках.
# Виробник і наявний паспорт: https://lgseeds.com.ua/product/ripak-ozymyj/ambassador/
ОПИС_НАСІННЯ_ВИРОБНИКА = re.compile(
    r"нас[іi]ння\s+озимого\s+р[іi]паку\s+лімагрейн", re.IGNORECASE)

_ФАЙЛ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "params",
                     "genotype_characteristics_v1.json")
_КЕШ = {}


def бібліотека():
    """Джерельні характеристики наявних генотипів · з диска, без мережі."""
    if "дані" not in _КЕШ:
        with open(_ФАЙЛ, encoding="utf-8") as f:
            _КЕШ["дані"] = json.load(f)
    return _КЕШ["дані"]


def ключ(назва):
    """Нормалізована форма для ПОРІВНЯННЯ · не для показу користувачу.

    Прибирає регістр, пробіли й дефіси всередині коду, щоб `ЛГ 30273`,
    `ЛГ30273` і `лг-30273` були тією самою назвою. Жодної
    транслітерації: `ЛГ30273` і `LG30273` — різні ключі, бо довести
    їхню тожсамість можна лише джерелом, а не правилом заміни літер.
    Зблизити `PT 302` і `PT305` ця функція НЕ може й не повинна.
    """
    т = unicodedata.normalize("NFKC", (назва or "")).strip()
    т = т.replace("’", "'").replace("`", "'")
    т = re.sub(r"[\s\-]+", "", т)
    return т.casefold()


def _прибрати_службове(фрагмент):
    т = " " + фрагмент.strip() + " "
    for слово in ОБРОБКИ + СЛУЖБОВІ:
        т = re.sub(r"(?<![^\W\d_])%s(?![^\W\d_])" % re.escape(слово), " ", т,
                   flags=re.IGNORECASE)
    т = re.sub(r"\b(?:[1-5]|[IVX]+)[-а-яіїє]*\s+репродукці[яїю]\b", " ", т, flags=re.IGNORECASE)
    т = КОД_ПАРТІЇ.sub(" ", т)
    т = ФАСУВАННЯ.sub(" ", т)
    т = re.sub(r'["«»„“]', " ", т)
    т = re.sub(r"\s+", " ", т).strip(" .,;/-")
    return т


def розібрати(сирий):
    """Ідентичність генотипу з рядка журналу · без вигаданого вибору."""
    сирий = (сирий or "").strip()
    основа = {"raw": сирий or None, "layer_version": ВЕРСІЯ,
              "no_fuzzy_match_was_performed": True}
    if not сирий:
        return dict(основа, state=ВІДСУТНЯ, names=[],
                    why="у журналі операції назви генотипу немає")
    # Дужки можуть нести або обробку («(Пончо)»), або код партії, або
    # другу назву. Витягуємо їх окремо, щоб не склеїти з основною.
    у_дужках = [м.group(1) for м in ДУЖКИ.finditer(сирий)]
    без_дужок = ДУЖКИ.sub(" ", сирий)
    # ФАСУВАННЯ ПРИБИРАЄТЬСЯ ДО РОЗБИТТЯ. «1,5М» містить кому, тому
    # роздільник різав його на «1» і «5М» — і одинична «1» виживала як
    # окрема «назва», через що `Inv1266` читався як `Inv1266 1`.
    без_дужок = ФАСУВАННЯ.sub(" ", без_дужок)
    кандидати = [ч for ч in РОЗДІЛЬНИКИ.split(без_дужок) if ч.strip()]
    # Назва в дужках лишається кандидатом лише якщо вона не обробка й не
    # код: «(Пончо)» зникне, «(PR45D03)» лишиться.
    for фрагмент in у_дужках:
        if ОПИС_НАСІННЯ_ВИРОБНИКА.fullmatch(фрагмент.strip()):
            continue
        кандидати.extend(ч for ч in РОЗДІЛЬНИКИ.split(фрагмент) if ч.strip())
    назви, бачені = [], set()
    for к in кандидати:
        чисте = _прибрати_службове(к)
        if not чисте or not any(c.isalpha() or c.isdigit() for c in чисте):
            continue
        if not any(c.isalpha() for c in чисте):
            continue
        к_ключ = ключ(чисте)
        if к_ключ and к_ключ not in бачені:
            бачені.add(к_ключ)
            назви.append(чисте)
    # Exact compound spelling confirmed in the owner closeout decision.
    # Keep both identities: shared type is resolved only from both passports.
    if len(назви) == 1 and ключ(назви[0]) == 'архітектарнольд':
        назви = ['Архітект', 'Арнольд']
    if not назви:
        return dict(основа, state=НЕ_РОЗІБРАТИ, names=[],
                    why="після прибирання обробок насіння, фасування й "
                        "складських кодів у записі не лишилося назви")
    if len(назви) > 1:
        return dict(основа, state=БАГАТО, names=назви,
                    why="запис називає кілька генотипів. Обрати з них "
                        "один означало б вигадати, чим засіяне поле; "
                        "кілька посівних проходів журнал не розділяє")
    return dict(основа, state=ОДНА, names=назви, name=назви[0],
                key=ключ(назви[0]))


def _покажчик():
    """`нормалізована назва → ключ бібліотеки`, включно з АЛІАСАМИ.

    АЛІАС — ОГОЛОШЕНИЙ ФАКТ, А НЕ ПРАВИЛО ЗАМІНИ ЛІТЕР. Українські
    матеріали Pioneer пишуть той самий гібрид кириличною «Р8723», а
    пакування — латинською «P8723». Транслітерувати все автоматично
    небезпечно: так `PT 302` легко зблизився б із `PT305`. Тому
    кожен аліас записаний у бібліотеці поруч зі своїм джерелом, і
    нових аліасів код не вигадує.
    """
    if "покажчик" not in _КЕШ:
        індекс = {}
        for к, запис in (бібліотека().get("genotypes") or {}).items():
            індекс[ключ(к)] = к
            for а in (запис.get("aliases") or ()):
                індекс[ключ(а)] = к
        _КЕШ["покажчик"] = індекс
    return _КЕШ["покажчик"]


def характеристики(ідентичність, crop=None):
    """Джерельні властивості генотипу · або названа відсутність.

    `fao_is_usable_as_a_gate` — єдине, на що має право дивитися
    селектор книги. Воно `True` лише коли первинне джерело прочитане.
    """
    порожньо = {
        "state": "NO_SOURCED_CHARACTERISTICS_FOR_THIS_NAME",
        "fao": None, "fao_is_usable_as_a_gate": False,
        "ear_type": None, "genotype_kind": None,
        "a_missing_passport_does_not_make_the_genotype_wrong": True,
    }
    if not ідентичність or ідентичність.get("state") != ОДНА:
        return dict(порожньо,
                    why="ідентичність генотипу не встановлена, тому "
                        "шукати його паспорт нема за чим")
    к = _покажчик().get(ідентичність["key"])
    запис = (бібліотека().get("genotypes") or {}).get(к) if к else None
    if not запис:
        return dict(порожньо,
                    why="для цієї назви джерельної характеристики в "
                        "бібліотеці немає; офлайн-джерела не знайдено")
    crops = {'Кукурудза': 'MAIZE_GRAIN', 'Кукурудза на зерно': 'MAIZE_GRAIN',
             'Ріпак озимий': 'WINTER_OILSEED_RAPE', 'Жито озиме': 'WINTER_RYE',
             'Пшениця озима': 'WINTER_WHEAT', 'Соя': 'SOYBEAN', 'Соняшник': 'SUNFLOWER',
             'Горох': 'PEA', 'Гречка': 'BUCKWHEAT'}
    if crop is not None and запис.get('crop') != crops.get(crop, crop):
        return dict(порожньо, state='PASSPORT_CROP_MISMATCH',
                    why='Паспорт стосується іншої культури; збіг назви не дозволяє переносу')
    прочитано = bool(запис.get("primary_source_read"))
    def fingerprint(value):
        payload = json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()
    provenance = {
        "library_version": бібліотека().get("library_version"),
        "library_sha256": fingerprint(бібліотека()),
        "record_id": к, "record_sha256": fingerprint(запис),
        "hash_encoding": "CANONICAL_JSON_UTF8_SORTED_KEYS_COMPACT",
        "hash_scope": "LOCAL_EVIDENCE_RECORD_NOT_SOURCE_DOCUMENT",
        "source_document_sha256": None,
        "aliases_for_genotype_kind_only": bool(запис.get("aliases_for_genotype_kind_only")),
    }
    # A type-only alias cannot transfer the other properties of the full name.
    # These are manufacturer declarations, never observations of this field.
    declared_traits = deepcopy(запис.get("declared_traits")) if (
        прочитано and not запис.get("aliases_for_genotype_kind_only")) else None
    if declared_traits:
        declared_traits["record_sha256"] = fingerprint(запис["declared_traits"])
        declared_traits["hash_scope"] = "LOCAL_TRAIT_RECORD_NOT_SOURCE_DOCUMENT"
    return {
        "state": ("SOURCED_AND_PRIMARY_READ" if прочитано
                  else "SOURCED_BUT_PRIMARY_NOT_READ"),
        "display_name": запис.get("display_name"),
        "crop": запис.get("crop"),
        "source_read_on": запис.get("source_read_on"),
        "fao": запис.get("fao"),
        "fao_is_usable_as_a_gate": прочитано and запис.get("fao") is not None,
        "ear_type": запис.get("ear_type"),
        "genotype_kind": запис.get("genotype_kind"),
        "maturity_group": запис.get("maturity_group"),
        "genotype_id": к,
        "provenance": provenance,
        "declared_traits": declared_traits,
        "maturity_assignment": запис.get("maturity_assignment"),
        "ploidy": запис.get("ploidy") if прочитано else None,
        "source_class": запис.get("source_class"),
        "source_url": запис.get("source_url"),
        "primary_source_read": прочитано,
        "what_was_actually_read": запис.get("what_was_actually_read"),
        "why_not_a_gate": (None if прочитано else
                           "первинне джерело з цього середовища недосяжне: "
                           "число відоме лише з переказу пошукового "
                           "індексу, тому воротами придатності воно не "
                           "стає й чекає підтвердження Власником"),
    }


def comparison_identity(raw):
    """One named genotype, with only primary-verified aliases unified.

    Invoice treatment/packaging is not a second genotype. Mixtures never
    enter a single-genotype contrast, even if a component matches.
    """
    identity = розібрати(raw)
    if identity['state'] != ОДНА:
        return dict(identity, comparison_key=None)
    catalog_key = _покажчик().get(identity['key'])
    passport = (бібліотека().get('genotypes') or {}).get(catalog_key) or {}
    verified = bool(passport.get('primary_source_read')) and not passport.get('aliases_for_genotype_kind_only')
    return dict(identity, comparison_key=ключ(catalog_key) if verified else identity['key'],
                verified_alias_used=verified and ключ(catalog_key) != identity['key'],
                alias_source=passport.get('source_url') if verified else None)


def збіг(назви_рядка, ідентичність):
    """Чи цей запис — САМЕ той генотип, для якого написаний рядок книги."""
    назви_рядка = [н for н in (назви_рядка or []) if н]
    if not назви_рядка:
        return {"state": НЕ_ВСТАНОВЛЕНО,
                "why": "рядок книги не називає генотипу"}
    ключі = {ключ(н) for н in назви_рядка}
    стан = (ідентичність or {}).get("state")
    if стан == ОДНА:
        якщо = ідентичність["key"] in ключі
        return {
            "state": ЗБІГ if якщо else НЕ_ТОЙ,
            "row_names": назви_рядка,
            "record_name": ідентичність.get("name"),
            "comparison": "EXACT_EQUALITY_OF_NORMALISED_NAMES",
            "no_transliteration_and_no_edit_distance": True,
        }
    if стан == БАГАТО:
        перетин = sorted(н for н in ідентичність["names"]
                         if ключ(н) in ключі)
        return {
            "state": НЕ_ВСТАНОВЛЕНО,
            "row_names": назви_рядка,
            "record_names": ідентичність["names"],
            "one_of_the_recorded_names_does_match": перетин or None,
            "why": "запис називає кілька генотипів. Навіть коли один із "
                   "них є в рядку книги, підтвердити, що поле засіяне "
                   "саме ним, нічим",
        }
    return {"state": НЕ_ВСТАНОВЛЕНО, "row_names": назви_рядка,
            "why": "ідентичність генотипу цього запису не встановлена"}
