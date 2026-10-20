# -*- coding: utf-8 -*-
"""Адаптер API екрана 03 · один вхід, один кеш, жодного розрахунку в JS.

НАВІЩО КЕШ. Девʼять напрямів стоять на повному прогоні P1 і P2 по всій
когорті: це секунди, не мілісекунди. Перерахувати це на кожен клік по
вкладці означало б зробити екран непридатним. Тому когорта оцінюється ОДИН
раз на процес і на знімок даних, а запит одного поля дістає готовий payload.

Не рахує методу. З'єднує прогін і HTTP та зберігає незмінні копії вже
спроєктованих оцінок. Архів не є входом до нового розрахунку.
"""
import json
import hashlib
import os
import threading

_ЗАМОК = threading.Lock()
_КЕШ = {}
_ВИКОНУЄТЬСЯ = {}


def _source_token(fingerprint):
    return hashlib.sha256(json.dumps(fingerprint, ensure_ascii=False,
                                    sort_keys=True).encode('utf-8')).hexdigest()


def стан_джерел(корінь_картотеки, ключ=None):
    """Cheap freshness probe; does not run the cohort or disclose file paths."""
    farm = _господарство(корінь_картотеки, ключ)
    if farm is None:
        return {'є': False, 'стан': 'NO_REPORT_FOR_THIS_FARM'}
    return {'є': True, 'source_revision': _source_token(
        _відпечаток_джерел(корінь_картотеки, farm['ключ']))}


def _прогін():
    """Модуль прогону. Імпортується ліниво: сервер не має його тягнути завжди."""
    import importlib.util
    import pathlib

    корінь = pathlib.Path(__file__).resolve().parents[3]
    шлях = корінь / "перевірки" / "напрями_екрана_03.py"
    spec = importlib.util.spec_from_file_location(
        "fieldfactor_screen03_directions_run", шлях)
    модуль = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(модуль)
    return модуль


def господарства(корінь_картотеки):
    """УСІ господарства картотеки, по яких зібрано звіт.

    НАВІЩО ПЕРЕЛІК. `звіт_дані.господарство_зі_звітом` віддає ПЕРШЕ
    господарство з ознакою «компас» — це логіка однієї фірми, а не
    продукту: друге господарство в тій самій картотеці ніколи б не
    відкрилось. Правило розпізнавання тут те саме, що в спільному модулі
    (щоб не зʼявилось другого визначення «господарство зі звітом»), але
    перебираються всі, а вибір робить сам запит.
    """
    import os

    try:
        імена = sorted(os.listdir(корінь_картотеки))
    except OSError:
        return []
    якщо = []
    for імʼя in імена:
        тека = os.path.join(корінь_картотеки, імʼя)
        if not os.path.isdir(тека) or імʼя.startswith((".", "_")):
            continue
        шлях = os.path.join(тека, "господарство.json")
        if not os.path.exists(шлях):
            continue
        try:
            with open(шлях, encoding="utf-8") as ф:
                паспорт = json.load(ф) or {}
        except (OSError, ValueError):
            continue
        if паспорт.get("компас"):
            якщо.append({"ключ": імʼя,
                         "назва": паспорт.get("назва") or імʼя})
    return якщо


def ключ_це_імʼя(ключ, sep=None, altsep=None):
    """Чи цей ключ — ІМʼЯ теки, а не шлях. Без залежності від поточної ОС.

    ЧОМУ ЦЕ ОКРЕМА НАЗВАНА УМОВА. Тут був дефект, невидимий саме там, де
    продукт перевіряли. Стояло `(os.path.altsep or "") in ключ`; на POSIX
    `os.path.altsep` дорівнює None, вираз зводився до `"" in ключ` —
    правдивого для КОЖНОГО рядка, — і `господарство_картотеки` повертала
    None завжди. Кабінет цін (`/api/ціни-господарства`, GET і PUT)
    відповідав `NO_SUCH_FARM` на будь-яке господарство на всьому, що не
    Windows. На Windows воно працювало, бо там `altsep` дорівнює "/".

    Роздільники приходять аргументами, щоб обидва світи перевірялись на
    будь-якій машині, а не лише той, у якому цієї миті запущено тест.
    """
    import os

    ключ = (ключ or "").strip()
    if not ключ or ключ.startswith((".", "_")):
        return False
    роздільники = [sep if sep is not None else os.path.sep,
                   altsep if altsep is not None else os.path.altsep]
    # Обидва роздільники відхиляються ЗАВЖДИ, а не лише той, що є в цій
    # ОС: `а\б` не має ставати іменем теки на POSIX через те, що там
    # зворотна коса — звичайний символ.
    for р in list(роздільники) + [os.sep, "/", "\\"]:
        if р and р in ключ:
            return False
    return True


def господарство_картотеки(корінь_картотеки, ключ=None):
    """Господарство для КАБІНЕТУ · існує в картотеці, звіту не потребує.

    НАВІЩО ОКРЕМО ВІД `_господарство`. Та функція пускає лише господарства
    з ознакою «компас» у паспорті, а ця ознака означає «аналітичний звіт
    зібрано». Для РОЗРАХУНКОВИХ запитів екрана 03 це правильна вимога: без
    звіту рахувати нічого. Але ціни продукції — це кабінет консультанта, і
    щойно заведене господарство мусить мати право внести свої ціни ДО того,
    як у нього зʼявиться перший звіт. Інакше порядок дій у продукті
    вивернутий навиворіт: спершу звіт, потім ціни, хоча звіт без цін і
    рахує гірше.

    ЩО ТУТ ВСЕ ОДНО НЕ ПРОХОДИТЬ. Вигадане господарство. Вихід із
    картотеки через `..` або абсолютний шлях. Тека без паспорта. Службова
    тека. Порожній або неоднозначний ключ. Тожсамість береться з
    `app/core/catalog.py` — другого переліку господарств не зʼявляється.
    """
    import os

    from app.core.catalog import Картотека
    from app.core.state import безпечна_назва

    ключ = (ключ or "").strip()
    if not ключ:
        return None
    # Ключ мусить бути ІМЕНЕМ теки, а не шляхом: `..`, роздільники й
    # службові знаки сюда не проходять.
    if безпечна_назва(ключ, "") != ключ or ключ.startswith((".", "_")):
        return None
    if not ключ_це_імʼя(ключ):
        return None

    картотека = Картотека(корінь_картотеки)
    свої = [г for г in картотека.господарства() if г.get("ключ") == ключ]
    if len(свої) != 1:
        return None
    # Паспорт мусить існувати ФАЙЛОМ: гола тека господарством не є.
    from app.core.catalog import ПАСПОРТ_ГОСПОДАРСТВА

    if not os.path.isfile(os.path.join(корінь_картотеки, ключ,
                                       ПАСПОРТ_ГОСПОДАРСТВА)):
        return None
    г = dict(свої[0])
    г["має_звіт"] = bool(г.get("компас"))
    return г


def _господарство(корінь_картотеки, ключ=None):
    """Господарство ЦЬОГО запиту. Чуже сюда не підставляється.

    Ключ названий явно → беремо рівно його й лише якщо звіт по ньому
    справді зібрано. Ключа немає → працюємо тільки тоді, коли господарство
    в картотеці одне: інакше запит мусить сказати, яке саме, бо «перше за
    алфавітом» для другого господарства означало б чужі дані на екрані.
    """
    якщо = господарства(корінь_картотеки)
    if ключ:
        return next((г for г in якщо if г["ключ"] == ключ), None)
    if len(якщо) == 1:
        return якщо[0]
    return None


def _відпечаток_джерел(корінь_картотеки, farm, прогін=None):
    """Ціни, приймання й усі файли-джерела, що визначають живий екран.

    Канонічний ідентифікатор знімка не можна знати до повного читання
    джерел. Кеш тому перевіряє їхній стан окремо, не підміняючи ним
    авторитет канонічного ідентифікатора в самому розрахунку.
    """
    from app.core.напрями import гроші as ГР

    ціни = ГР.відпечаток_джерел(корінь_картотеки, farm)
    # НОСІЙ ПРИЙМАННЯ ТЕЖ ЛЕЖИТЬ ПОЗА ЗНІМКОМ ДАНИХ.
    #
    # Коли власник кладе носій прийнятого еталона в картотеку, знімок даних
    # не зсувається — і кеш віддавав би попередній прогін, у якому еталон
    # лишився НЕ звіреним. Тоді канонічні гроші не відкрились би й після
    # появи авторитету. Тому стан носія входить у ключ так само, як ціни.
    # ОДИН ВІДПЕЧАТОК НА ОДИН СТАН — НЕЗАЛЕЖНО ВІД ВИКЛИКАЧА.
    #
    # Тут я поставив `прогін=None → сентинел`: той самий корінь і те саме
    # господарство давали ДВА різні відпечатки залежно від того, чи
    # передав викликач модуль прогону. Ключі кешу з таких викликів ніколи
    # не сходились: свіжий запис не віддавався, застарілий не прибирався.
    # Шлях носія — властивість прогону, а не властивість викликача, тому
    # він читається тут, а сентинел лишається рівно для свого випадку —
    # коли прогін справді не оголошує шляху носія.
    частини = getattr(прогін or _прогін(), "ШЛЯХ_НОСІЯ_ПРИЙНЯТОГО", None)
    if not частини:
        return (ціни, "ACCEPTED_CARRIER_PATH_UNKNOWN_TO_THIS_CACHE",
                _стан_входів_екрана(корінь_картотеки, farm))
    носій = os.path.join(корінь_картотеки, *частини)
    try:
        с = os.stat(носій)
        приймання = (int(с.st_mtime_ns), int(с.st_size))
    except OSError:
        приймання = None
    return (ціни, приймання, _стан_входів_екрана(корінь_картотеки, farm))


def _стан_входів_екрана(корінь_картотеки, farm):
    """Легкий відпечаток файлів, які може прочитати повний прогін.

    Канонічний `data_snapshot_id` з'являється лише ПІСЛЯ читання джерел;
    користуватись ним для пошуку вже готового кешу неможливо. Натомість
    перед кожною віддачею кешу звіряємо наявність, розмір і час правки
    джерел. Включено й носії поза канонічним знімком: погоду, еталон,
    профілі та ґрунт. Зміна або поява файла мусить зняти старий екран.
    """
    from app.core.еталон import джерела as ДЖ

    from app.core import база_господарства as БГ

    корінь = os.path.abspath(корінь_картотеки)
    # Корінь бази — той самий, що читає прогін (B1): власна база
    # господарства або спільна тека, якщо вона саме його.
    корінь_бази = БГ.корінь_бази(корінь, farm)
    база = os.path.join(корінь_бази, "_АІК_база", "проміжне")
    шляхи = [os.path.join(корінь_бази, str(відносний))
              for відносний, _, _ in ДЖ.ДЖЕРЕЛА.values()]
    # Напрям захисту читає ці чотири похідні таблиці окремо від еталона.
    for назва in ("protection_events.json", "ai_load.json",
                  "resistance.json", "resistance_field.json"):
        шляхи.append(os.path.join(база, назва))
    for назва in ("weather_norm_роки.json", "weather_daily_long.json"):
        шляхи.extend((os.path.join(корінь, farm, "_АІК_база", "проміжне", назва),
                      os.path.join(база, назва)))
    шляхи.extend((
        os.path.join(корінь, "_F5", "звірка.json"),
        os.path.join(корінь, farm, "_рельєф", "рельєф_полів.json"),
        os.path.join(корінь, "_АІК_звіт", "pipeline", "out", "еталон_03a.json"),
        os.path.join(корінь, farm, "_АІК_звіт", "ґрунт", "ґрунт_модельований.json"),
        os.path.join(корінь, "_АІК_звіт", "ґрунт", "ґрунт_модельований.json"),
        os.path.join(корінь, farm, "_АІК_звіт", "практика", "оголошена_практика.json"),
        os.path.join(корінь, "_АІК_звіт", "практика", "оголошена_практика.json"),
    ))
    from . import історія_перегляду
    шляхи.append(str(історія_перегляду.source_path(корінь, farm)))
    профілі = os.path.join(корінь, "_АІК_звіт", "validation", "y4")
    if os.path.isdir(профілі):
        for знімок in sorted(os.listdir(профілі)):
            шляхи.append(os.path.join(профілі, знімок,
                                       "comparator_profiles.json"))

    стан = []
    for шлях in шляхи:
        try:
            дані = os.stat(шлях)
            сигнатура = (дані.st_mtime_ns, дані.st_size)
        except OSError:
            сигнатура = None
        стан.append((os.path.relpath(шлях, корінь), сигнатура))
    return tuple(стан)


def _рельєф(корінь_картотеки, ключ):
    шлях = os.path.join(корінь_картотеки, ключ, "_рельєф", "рельєф_полів.json")
    return шлях if os.path.exists(шлях) else None


def когорта(корінь_картотеки, ключ=None, оновити=False):
    """Оцінена когорта на цей знімок. Другий запит бере готове.

    Повертає `(стан, вантаж)`, де `стан` — рядок для читача, а `вантаж` —
    словник із полями, масками й зведенням. Виняток назовні не летить:
    екран мусить побачити причину, а не п'ятисотку.
    """
    г = _господарство(корінь_картотеки, ключ)
    if г is None:
        return "NO_REPORT_FOR_THIS_FARM", None
    farm = г.get("ключ")
    # КЛЮЧ КЕШУ НЕСЕ ГОСПОДАРСТВО Й ВІДПЕЧАТОК ДЖЕРЕЛ.
    #
    # Знімка даних недостатньо: ціни лежать поза відпечатком знімка, тому
    # зміна ціни не зсувала знімок — і кеш віддавав стару ціну, називаючи
    # її свіжою. Тепер у ключі ще й відпечаток файлів ціни, а записаний
    # відпечаток звіряється перед віддачею.
    прогін = _прогін()
    while True:
        відпечаток = _відпечаток_джерел(корінь_картотеки, farm, прогін)
        ключ_кешу = (корінь_картотеки, farm, відпечаток)
        with _ЗАМОК:
            якщо = _КЕШ.get(ключ_кешу)
            if якщо is not None and not оновити:
                if якщо.get("source_fingerprint") == відпечаток:
                    return "CACHED", якщо
                _КЕШ.pop(ключ_кешу, None)
            очікування = _ВИКОНУЄТЬСЯ.get(ключ_кешу)
            if очікування is None:
                очікування = threading.Event()
                _ВИКОНУЄТЬСЯ[ключ_кешу] = очікування
                break
        # Два одночасні відкриття поля не запускають два повні прогони.
        очікування.wait()
    import argparse

    args = argparse.Namespace(
        private_root=корінь_картотеки, farm_id=farm, terrain=_рельєф(
            корінь_картотеки, farm),
        daily_weather=None, reference_artifact=None,
        comparator_profiles=None)
    try:
        try:
            дані, маски, поля, зв = прогін.прогнати(args)
        except Exception as помилка:      # noqa: BLE001 — причина їде читачеві
            return "EVALUATION_FAILED: %s: %s" % (
                type(помилка).__name__, помилка), None
        if _відпечаток_джерел(корінь_картотеки, farm, прогін) != відпечаток:
            return "SOURCES_CHANGED_DURING_EVALUATION", None
        # Payload уже несе канонічний код поля: не вгадуємо його за номером.
        за_кодом = {п["canonical_field_id"]: п for п in поля}
        from . import історія_перегляду
        історія_перегляду.attach(корінь_картотеки, farm, за_кодом)
        if _відпечаток_джерел(корінь_картотеки, farm, прогін) != відпечаток:
            return "SOURCES_CHANGED_DURING_EVALUATION", None
        вантаж = {
            "_analysis_data": дані,
            "farm": farm,
            "snapshot": дані.знімок,
            "masks": маски,
            "fields": за_кодом,
            "by_private_id": за_кодом,
            "by_mask": {маски[ід]: ід for ід in за_кодом if ід in маски},
            "summary": зв,
            "contract": прогін.контракт(),
            "farm_scope": {
                "farm": farm,
                "fields": len(за_кодом),
                "field_ids_belong_to_this_farm_only": True,
                "price_farm_ownership": (дані.ціни_провенанс or {}).get(
                    "farm_ownership_states"),
                "cache_key_includes_farm_source_file_state": True,
                "source_fingerprint": відпечаток,
            },
        }
        вантаж["source_fingerprint"] = відпечаток
        from . import історія_оцінок
        import pathlib as _pathlib
        # Походження береться з того самого джерела, що підписує payload
        # і проходить сторожу паспарта, а не з окремого способу дізнатись SHA.
        _провенанс = історія_оцінок.провенанс(
            _pathlib.Path(__file__).resolve().parents[3],
            (вантаж['contract'] or {}).get('version'))
        try:
            вантаж['assessment_archive'] = {
                'state': 'SAVED',
                **історія_оцінок.save(корінь_картотеки, farm, дані.знімок,
                                      за_кодом, _провенанс)}
        except (OSError, ValueError):
            # Archive failure must be visible without erasing an otherwise
            # valid current calculation or pretending the old revision exists.
            вантаж['assessment_archive'] = {'state': 'ASSESSMENT_ARCHIVE_WRITE_FAILED'}
        with _ЗАМОК:
            for старий in list(_КЕШ):
                if старий[:2] == ключ_кешу[:2] and старий != ключ_кешу:
                    _КЕШ.pop(старий, None)
            _КЕШ[ключ_кешу] = вантаж
        return "EVALUATED", вантаж
    finally:
        with _ЗАМОК:
            _ВИКОНУЄТЬСЯ.pop(ключ_кешу, None)
            очікування.set()


def ціни(корінь_картотеки, ключ=None):
    """GET · таблиця цін ЦЬОГО господарства з провенансом і ревізіями.

    Звіту не потребує: щойно заведене господарство відкриває порожню
    таблицю й вносить ціни відразу.
    """
    from app.core.напрями import ціни as Ц

    г = господарство_картотеки(корінь_картотеки, ключ)
    if г is None:
        return {"є": False,
                "чому": "такого господарства в картотеці немає",
                "стан": "NO_SUCH_FARM"}
    farm = г["ключ"]
    таблиця, де = Ц.прочитати(корінь_картотеки, farm)
    активні = {}
    for культура in sorted({р["crop"] for р in (таблиця.get("records") or ())}):
        рядок, стан = Ц.активний(таблиця, культура)
        активні[культура] = {"state": стан["state"], "record": рядок}
    ревізії = list(таблиця.get("revisions") or ())
    зміни = [з for р in ревізії for з in (р.get("price_changes") or ())]
    return {
        "є": True, "господарство": farm, "стан": "READ",
        "назва": г.get("назва"),
        # Звіт і ціни — різні готовності, і обидві названі.
        "має_звіт": г.get("має_звіт"),
        "ціни_не_потребують_звіту": True,
        "носій": де.get("path"),
        "ревізій": len(ревізії),
        "ціни": таблиця.get("records") or [],
        "активні": активні,
        # ПОВНА історія, а не лічильник: фронтенд мусить мати що показати.
        "історія": ревізії,
        "зміни_цін": зміни,
        "остання_ревізія": (ревізії[-1] if ревізії else None),
        "контракт": Ц.специфікація(),
    }


def записати_ціну(корінь_картотеки, дані, ключ=None):
    """PUT · один рядок ціни. Господарство обовʼязкове й не вгадується.

    ЩО ПЕРЕВІРЯЄТЬСЯ ТУТ. Тільки цілісність запиту; змістові ворота (ПДВ,
    базис, клас, власність) лишаються там, де вони вже є — у
    `гроші.ворота_ціни`. Другої перевірки того самого тут не зʼявляється.
    """
    from app.core.напрями import ціни as Ц

    г = господарство_картотеки(корінь_картотеки,
                               ключ or дані.get("господарство"))
    if г is None:
        return {"гаразд": False,
                "чому": "такого господарства в картотеці немає",
                "стан": "NO_SUCH_FARM"}
    farm = г["ключ"]
    культура = (дані.get("культура") or дані.get("crop") or "").strip()
    ціна = дані.get("ціна_грн_т", дані.get("price_uah_t"))
    дата = (дані.get("дата") or дані.get("quote_date") or "").strip()
    джерело = (дані.get("джерело") or дані.get("source") or "").strip()
    базис = (дані.get("базис") or дані.get("delivery_basis") or "").strip()
    клас = (дані.get("клас") or дані.get("price_class")
            or Ц.ФАКТ_ГОСПОДАРСТВА).strip()
    трактування = (дані.get("пдв") or дані.get("source_vat_treatment")
                   or Ц.ПДВ_НЕ_НАЗВАНО).strip()
    # «Немає» — це None або порожній рядок. Нуль НАЯВНИЙ, просто непридатний,
    # і про це мусить сказати перевірка значення, а не лічильник пропусків.
    бракує = [імʼя for імʼя, значення in (
        ("культура", культура), ("ціна_грн_т", ціна), ("дата", дата),
        ("джерело", джерело), ("базис", базис))
        if значення is None or (isinstance(значення, str)
                                and not значення.strip())]
    if бракує:
        return {"гаразд": False, "стан": "INCOMPLETE_REQUEST",
                "бракує": бракує,
                "чому": "ціна без культури, числа, дати, джерела й базису не "
                        "записується"}
    # ПЕРЕВІРКА ДО ПЕРСИСТЕНТНОСТІ. Нечисло, нуль, нескінченність, крива
    # календарна дата, невідомий клас і невідоме трактування ПДВ
    # відхиляються ДО того, як щось ляже на диск.
    зауваги = Ц.перевірити(культура, ціна, дата, джерело, базис, клас,
                           трактування)
    if зауваги:
        return {"гаразд": False, "стан": "INVALID_PRICE_RECORD",
                "зауваги": зауваги,
                "нічого_не_записано": True,
                "чому": "; ".join(з["why"] for з in зауваги)}
    таблиця, _ = Ц.прочитати(корінь_картотеки, farm)
    новий = Ц.запис(культура, ціна, дата, джерело, базис, клас,
                    трактування_пдв=трактування,
                    url=дані.get("url") or дані.get("source_url"),
                    нотатка=дані.get("нотатка") or дані.get("note"),
                    якість=дані.get("якість") or дані.get("quality_terms"),
                    farm=farm, знімок=дані.get("знімок"))
    Ц.додати(таблиця, новий)
    if дані.get("активна") or дані.get("make_active"):
        Ц.обрати_активну(таблиця, культура, клас, дата, джерело)
    таблиця, де = Ц.записати(
        корінь_картотеки, farm, таблиця,
        дані.get("причина") or "ціну записано через API",
        автор=дані.get("автор") or "api")
    # ЗМІНА ЦІНИ → ПЕРЕРАХУНОК. Кеш цього господарства скидається, чужий
    # лишається недоторканим.
    скинуто = скинути_кеш(корінь_картотеки, farm)
    return {"гаразд": True, "стан": "WRITTEN", "господарство": farm,
            "має_звіт": г.get("має_звіт"),
            "запис": новий, "ревізія": де["revision"], "носій": де["path"],
            "кеш_скинуто": скинуто,
            "перерахунок": "наступний запит когорти цього господарства "
                           "рахується наново"}


def скинути_кеш(корінь_картотеки=None, farm=None):
    """Скидає кеш · за замовчуванням весь, із господарством — лише його.

    НАВІЩО ВИБІРКОВО. Зміна ціни одного господарства не має права
    перераховувати інші: їхні дані не змінились, а прогін коштує секунди.
    """
    with _ЗАМОК:
        if корінь_картотеки is None and farm is None:
            скільки = len(_КЕШ)
            _КЕШ.clear()
            return {"scope": "ALL", "entries_dropped": скільки}
        ключі = [к for к in list(_КЕШ)
                 if к[0] == корінь_картотеки and (farm is None or к[1] == farm)]
        for к in ключі:
            _КЕШ.pop(к, None)
        залишилось = len(_КЕШ)
        return {"scope": "FARM", "farm": farm,
                "entries_dropped": len(ключі),
                "other_farm_entries_kept": залишилось}


def _за_номером(корінь_картотеки, ключ, номер):
    """Видимий номер поля → канонічний ключ. Номер знає зріз звіту."""
    from app.core import звіт_дані

    зріз = звіт_дані.зібрати(корінь_картотеки, ключ)
    е04 = (зріз.get("екрани") or {}).get("04") or {}
    рядок = next((р for р in (е04.get("поля") or [])
                  if str(р.get("н")) == str(номер)), None)
    return (рядок or {}).get("id")


def розвʼязати(вантаж, поле_ід, корінь_картотеки=None):
    """Канонічний код поля з того, що прийшло: код, маска або видимий номер.

    Три входи ведуть до ОДНОГО поля. Повертає `(код, спосіб)`, щоб читач
    бачив, як саме поле знайшли, і щоб розбіжність було видно, а не
    приховано.
    """
    поле_ід = (поле_ід or "").strip()
    if not поле_ід:
        return None, "EMPTY_REQUEST"
    if поле_ід in вантаж["by_private_id"]:
        return поле_ід, "CANONICAL_FIELD_ID"
    за_маскою = вантаж.get("by_mask") or {}
    if поле_ід in за_маскою:
        return за_маскою[поле_ід], "MASKED_REGISTRY_POSITION"
    if корінь_картотеки:
        ід = _за_номером(корінь_картотеки, вантаж["farm"], поле_ід)
        if ід and ід in вантаж["by_private_id"]:
            return ід, "VISIBLE_FIELD_NUMBER"
        if ід:
            return None, "RESOLVED_BUT_OUTSIDE_THE_COHORT"
    return None, "NOT_RESOLVED"


def поле(корінь_картотеки, поле_ід, ключ=None):
    """Payload екрана 03 на одне поле · ЖИВА канонічна тожсамість.

    `поле_ід` приймається канонічним кодом, видимим номером і маскованою
    позицією реєстру: карта знає номер, таблиця — код, а посилання пише
    людина. Усі три ведуть до того самого поля й того самого розрахунку.

    ЩО ВІДДАЄТЬСЯ. Справжній канонічний код поля: це localhost господарства,
    яке дивиться на власні дані. Маскування живе рівно на межі tracked-
    артефакту валідації і до цього виходу не застосовується.
    """
    стан, вантаж = когорта(корінь_картотеки, ключ)
    if вантаж is None:
        return {"є": False, "поле": поле_ід, "чому": стан, "стан": стан}
    код, спосіб = розвʼязати(вантаж, поле_ід, корінь_картотеки)
    знайдене = вантаж["by_private_id"].get(код) if код else None
    if знайдене is None:
        return {
            "є": False, "поле": поле_ід,
            "чому": "такого поля немає в реєстрі цього господарства",
            "стан": "FIELD_NOT_IN_COHORT",
            "як_шукали": спосіб,
            # ЗНАМЕННИК — РЕЄСТР, А НЕ ГЛИБОКА КОГОРТА. Раніше тут стояло
            # лише число глибоких полів, і відмова читалась як «поле не
            # глибоке». Тепер видно обидва знаменники: поле відмовляється
            # тільки тоді, коли його немає в реєстрі господарства взагалі.
            "когорта": {
                "registry_fields": вантаж["summary"].get("registry_fields"),
                "fields_in_the_payload": вантаж["summary"].get(
                    "fields_in_the_payload"),
                "deep_profile_fields": вантаж["summary"][
                    "deep_profile_fields"],
                "deep_profile_is_an_evidence_depth_not_a_field_filter": True,
                "refused_because_it_is_not_deep_profile": False,
                "snapshot": вантаж["snapshot"]}}
    payload = _анотувати_причини(
        dict(знайдене, assessment_revision=вантаж.get('assessment_archive'),
             source_revision=_source_token(вантаж['source_fingerprint'])))
    # ШІСТЬ ПОЛИЦЬ — ПРОЄКЦІЯ НА МЕЖІ ПОДАННЯ, як і класи причин вище:
    # нічого не рахує заново, в архів не пише, девʼять ключів не чіпає.
    payload["atoms_projection"] = _проєкція_атомів(корінь_картотеки, вантаж, payload)
    return {"є": True, "поле": знайдене["canonical_field_id"],
            "стан": стан, "як_знайшли": спосіб,
            "знімок": вантаж["snapshot"],
            "екран_03": payload}


def _проєкція_атомів(корінь_картотеки, вантаж, payload):
    """Атоми → тлумачення → інсайти → шість полиць для одного payload поля."""
    from app.core.атоми import збирач as ЗБ, полиці as ПЛ, перерахунок as ПР
    try:
        картки = ПР.картки_компаса(корінь_картотеки)
        зібране = ЗБ.зібрати(payload, картки.get(payload.get("canonical_field_id")))
        пр = ПЛ.проєкція(payload, зібране)
    except Exception as помилка:      # noqa: BLE001 — екран мусить побачити причину
        return {"state": "PROJECTION_FAILED", "why": "%s: %s" % (type(помилка).__name__, помилка)}
    пр["state"] = "PROJECTED"
    пр["atom_count"] = len(зібране["atoms"])
    пр["interpretation_count"] = len(зібране["interpretations"])
    пр["denominator_by_family"] = зібране["denominator"]
    пр["atoms_endpoint"] = "/api/екран-03-атоми?поле=…"
    пр["recalculation"] = ПР.стан(корінь_картотеки, вантаж["farm"], вантаж.get("snapshot"))
    return пр


def атоми_поля(корінь_картотеки, поле_ід, ключ=None):
    """Усі атоми й тлумачення одного поля · для таблиці доказів у розгортанні."""
    from app.core.атоми import збирач as ЗБ, перерахунок as ПР
    р = поле(корінь_картотеки, поле_ід, ключ)
    if not р.get("є"):
        return р
    payload = р["екран_03"]
    картки = ПР.картки_компаса(корінь_картотеки)
    зібране = ЗБ.зібрати(payload, картки.get(payload.get("canonical_field_id")))
    return {"є": True, "поле": р["поле"], "знімок": р["знімок"], "атоми": зібране}


# ── перерахунок і версія · план §4 ─────────────────────────────────────────
_ПЕРЕРАХУНОК_У_РОБОТІ = {}
_ОСТАННІЙ_ПЕРЕРАХУНОК = {}


def _знімок_з_кешу(корінь_картотеки, farm):
    with _ЗАМОК:
        for ключ_кешу, вантаж in _КЕШ.items():
            if ключ_кешу[:2] == (корінь_картотеки, farm):
                return вантаж.get("snapshot")
    return None


def перерахунок_стан(корінь_картотеки, ключ=None):
    from app.core.атоми import перерахунок as ПР
    г = _господарство(корінь_картотеки, ключ)
    if г is None:
        return {"є": False, "стан": "NO_REPORT_FOR_THIS_FARM"}
    farm = г["ключ"]
    стан = ПР.стан(корінь_картотеки, farm, _знімок_з_кешу(корінь_картотеки, farm))
    потік = _ПЕРЕРАХУНОК_У_РОБОТІ.get(farm)
    стан["running"] = bool(потік and потік.is_alive())
    стан["last_run_result"] = _ОСТАННІЙ_ПЕРЕРАХУНОК.get(farm)
    стан["farm"] = farm
    стан["є"] = True
    return стан


def _запустити_у_фоні(farm, робота):
    """Повний прогін триває хвилини: кнопка не тримає HTTP-запит відкритим."""
    потік = _ПЕРЕРАХУНОК_У_РОБОТІ.get(farm)
    if потік and потік.is_alive():
        return {"є": True, "started": False, "running": True, "чому": "перерахунок уже триває"}

    def _тіло():
        try:
            _ОСТАННІЙ_ПЕРЕРАХУНОК[farm] = робота()
        except Exception as помилка:      # noqa: BLE001 — результат мусить бути видимим
            _ОСТАННІЙ_ПЕРЕРАХУНОК[farm] = {"ok": False, "why": "%s: %s" % (type(помилка).__name__, помилка)}
    потік = threading.Thread(target=_тіло, name="перерахунок-%s" % farm, daemon=True)
    _ПЕРЕРАХУНОК_У_РОБОТІ[farm] = потік
    _ОСТАННІЙ_ПЕРЕРАХУНОК[farm] = {"ok": None, "state": "RUNNING"}
    потік.start()
    return {"є": True, "started": True, "running": True}


def перерахувати(корінь_картотеки, дані):
    """POST · примусовий перерахунок із підписом; результат — у перерахунок_стан."""
    from app.core.атоми import перерахунок as ПР
    дані = дані or {}
    г = _господарство(корінь_картотеки, дані.get("господарство"))
    if г is None:
        return {"є": False, "стан": "NO_REPORT_FOR_THIS_FARM"}
    farm = г["ключ"]
    підпис = str(дані.get("підпис") or "").strip()
    if not підпис:
        return {"є": False, "чому": "Перерахунок потребує підпису: що саме змінилось у даних"}
    хто = str(дані.get("хто") or "не названо")[:80]
    return _запустити_у_фоні(farm, lambda: ПР.перерахувати(корінь_картотеки, farm, підпис, хто, farm))


def закрити_сезон(корінь_картотеки, дані):
    """POST · закриття сезону над Y0: перерахунок + розклад полів за завершеністю."""
    from app.core.атоми import перерахунок as ПР
    дані = дані or {}
    г = _господарство(корінь_картотеки, дані.get("господарство"))
    if г is None:
        return {"є": False, "стан": "NO_REPORT_FOR_THIS_FARM"}
    farm = г["ключ"]
    try:
        сезон = int(дані.get("сезон"))
    except (TypeError, ValueError):
        return {"є": False, "чому": "Сезон має бути цілим роком"}
    хто = str(дані.get("хто") or "не названо")[:80]
    підпис = str(дані.get("підпис") or "").strip() or None
    return _запустити_у_фоні(farm, lambda: ПР.закрити_сезон(корінь_картотеки, farm, сезон, підпис, хто, farm))


def _анотувати_причини(payload):
    """Додати КЛАС причини до кожної порожньої клітини · на виході, не в розрахунку.

    Система знала, чому числа немає, сорока різними способами, а екран
    показував усі ці випадки однаково — «Не оцінено». Тут до кожної
    порожньої клітини додається клас причини: це результат (втрат немає),
    брак названого запису, межа моделі чи відсутня база порівняння.

    ЧОМУ САМЕ ТУТ. Це межа подання, а не розрахунок: анотація нічого не
    рахує, не змінює жодного числа й не може перетворити відсутність на
    нуль. Калькулятори лишаються недоторканими, а архів зберігається до
    анотації, тож збережені оцінки не змінюються.

    Ідемпотентно: повторний виклик нічого не додає.
    """
    from . import причини as П

    if not isinstance(payload, dict) or payload.get("_reasons_annotated"):
        return payload

    def клітина(c, порожня, причина):
        if not isinstance(c, dict) or not порожня:
            return
        c.update({к: в for к, в in П.пояснення(причина).items()
                  if к in ("kind", "headline", "what_to_do")})
        # НАЗВАТИ ЗАПИС, А НЕ КЛАС. «Заповнити названий запис» — це
        # інструкція нікому. Там, де причина назвала, який саме запис
        # відсутній, клітина каже його імʼя, і та сама назва стоїть у
        # списку робіт господарства (`список_робіт.py`). Там, де
        # причина входу не назвала, лишається загальне формулювання:
        # вгаданий запис пішов би господарству як доручення.
        входи = П.входи(причина)
        if входи:
            c["missing_inputs"] = list(входи)
            c["missing_input_labels"] = [П.ВХОДИ.get(в, в) for в in входи]
            названі = [П.ВХОДИ[в] for в in входи if в != П.БЕЗ_ІМЕНІ]
            if названі:
                c["what_to_do"] = "Заповнити: %s." % ", ".join(названі)

    def проєкція(p):
        for c in ((p or {}).get("cells") or {}).values():
            if not isinstance(c, dict):
                continue
            причина = (c.get("reason_text") or "").strip() or None
            if not причина:
                блок = c.get("blockers") or []
                причина = блок[0] if блок else None
            клітина(c, c.get("value_t_ha") is None, причина)

    проєкція(((payload.get("d2_current") or {}).get("projection")))
    for s in payload.get("seasons") or []:
        for d in (s.get("directions") or []):
            ca = d.get("component_assessments") or {}
            проєкція(ca.get("d2_client_projection"))
            матриця = ca.get("rate_bipolar_2x2") or {}
            for полюс in ("past", "future"):
                for c in (матриця.get(полюс) or {}).values():
                    if isinstance(c, dict):
                        клітина(c, c.get("signed_t_ha") is None,
                                c.get("why_absent"))
    # ПІДСУМОК ПО ПОЛЮ · одна відповідь замість шести сіток.
    #
    # Рахується тут, на межі подання, з уже готових чисел: нічого не
    # додає між сезонами, нічого не обирає між незалежними читаннями.
    from . import підсумок_поля as ПП
    payload["petal_field_summary"] = {
        к: ПП.підсумок(payload, к) for к in ("hybrid", "sowing")}
    payload["_reasons_annotated"] = True
    payload["every_empty_cell_names_its_kind"] = True
    return payload


def аналітика_події(корінь, поле_ід, подія, ключ=None, revision=None):
    """Separate observation DTO; the private model context is never serialized."""
    from .аналітика_події import build
    state, cargo = когорта(корінь, ключ)
    if cargo is None:
        return {'є': False, 'стан': state}
    token = _source_token(cargo['source_fingerprint'])
    if not revision or revision != token:
        return {'є': False, 'стан': 'SOURCE_REVISION_MISMATCH'}
    code, _ = розвʼязати(cargo, поле_ід, корінь)
    return build(cargo['_analysis_data'], cargo['by_private_id'], code, подія, cargo['snapshot'], token)


def історія_поля(корінь_картотеки, поле_ід, ключ=None, ревізія=None):
    """Read saved results by canonical field ID; never evaluate or use latest."""
    from . import історія_оцінок
    farm = _господарство(корінь_картотеки, ключ)
    if farm is None:
        return {'є': False, 'стан': 'NO_REPORT_FOR_THIS_FARM'}
    if not isinstance(поле_ід, str) or not поле_ід.strip():
        return {'є': False, 'стан': 'CANONICAL_FIELD_ID_REQUIRED'}
    try:
        if ревізія is None:
            rows = історія_оцінок.revisions(корінь_картотеки, farm['ключ'], поле_ід)
            return {'є': True, 'стан': 'SAVED_ASSESSMENT_REVISIONS', 'поле': поле_ід,
                    'revisions': rows, 'revisions_are_not_additional_production_events': True}
        payload, descriptor = історія_оцінок.read(корінь_картотеки, farm['ключ'], поле_ід, ревізія)
        return {'є': True, 'стан': 'ARCHIVED_ASSESSMENT', 'поле': поле_ід,
                'знімок': descriptor['input_snapshot_id'], 'is_current_evaluation': False,
                'екран_03': _анотувати_причини(
                    dict(payload, assessment_revision=dict(descriptor, state='ARCHIVED')))}
    except FileNotFoundError:
        return {'є': False, 'стан': 'ASSESSMENT_REVISION_NOT_FOUND'}
    except KeyError:
        return {'є': False, 'стан': 'FIELD_NOT_IN_ARCHIVED_REVISION'}
    except (OSError, ValueError):
        return {'є': False, 'стан': 'ASSESSMENT_ARCHIVE_INVALID_OR_UNREADABLE'}


def зведення(корінь_картотеки, ключ=None):
    """Агрегати когорти без ідентичностей — для службових запитів і тестів."""
    стан, вантаж = когорта(корінь_картотеки, ключ)
    if вантаж is None:
        return {"є": False, "чому": стан, "стан": стан}
    return {"є": True, "стан": стан, "знімок": вантаж["snapshot"],
            "зведення": вантаж["summary"], "контракт": вантаж["contract"]}


def порівняння_норми(корінь_картотеки, запит):
    """DEC-043: evaluate on this farm's immutable producer payload, never client facts."""
    from . import норма_пара as P
    if not isinstance(запит, dict) or not all(isinstance(запит.get(k), str) and запит[k].strip()
                                             for k in ('господарство', 'поле', 'культура')):
        return {'є': False, 'стан': 'INCOMPLETE_SCOPE', 'чому': 'Потрібні господарство, поле, культура й сезон'}
    season = запит.get('сезон')
    if isinstance(season, bool) or not isinstance(season, int):
        return {'є': False, 'стан': 'INVALID_SEASON', 'чому': 'Сезон має бути цілим роком'}
    payload = поле(корінь_картотеки, запит['поле'], запит['господарство'])
    if not payload.get('є'):
        return payload
    if запит.get('знімок') is not None and запит['знімок'] != payload['знімок']:
        return {'є': False, 'стан': 'STALE_FIELD_SNAPSHOT', 'чому': 'Дані поля змінилися. Оновіть екран перед порівнянням'}
    seasons = [s for s in payload['екран_03']['seasons']
               if s['season'] == season and s['crop'] == запит['культура']]
    if len(seasons) != 1:
        return {'є': False, 'стан': 'SEASON_NOT_IN_THIS_FIELD', 'чому': 'Цього сезону й культури немає на вибраному полі'}
    directions = [d for d in seasons[0]['directions'] if d['direction_key'] == 'hybrid']
    if len(directions) != 1:
        return {'є': False, 'стан': 'NO_D1_RESULT', 'чому': 'Для цього поля немає результату D1'}
    components = directions[0]['component_assessments']
    current_revision = (components.get('rate_clarification') or {}).get('revision')
    if запит.get('rate_revision') != current_revision:
        return {'є': False, 'стан': 'RATE_CLARIFICATION_CHANGED',
                'чому': 'Записану норму уточнено. Оновіть картку перед порівнянням'}
    prepared = components.get('rate_comparison') or {}
    request = запит.get('comparison')
    if not isinstance(request, dict) or set(request) - {'baseline_kind','rate_a','rate_b','comparator_rationale'}:
        return {'є': False, 'стан': 'INVALID_COMPARISON_REQUEST', 'чому': 'Запит містить невідомі поля або не містить пари'}
    result = P.build(components.get('rate_expert_response') or {},
                     prepared.get('actual_yield_t_ha'), request)
    return {'є': True, 'стан': result['state'], 'господарство': запит['господарство'],
            'поле': payload['поле'], 'культура': запит['культура'], 'сезон': season,
            'знімок': payload['знімок'], 'comparison': result,
            'field_inputs_changed': False}


def уточнити_норму(корінь_картотеки, запит):
    """Persist one documented fact; scenario A/B stays in the read-only route."""
    from . import уточнення_норми as U, дані as D
    if not isinstance(запит, dict) or set(запит) - {
            'господарство', 'поле', 'культура', 'сезон', 'clarification'} or not all(
            isinstance(запит.get(k), str) and запит[k].strip()
            for k in ('господарство', 'поле', 'культура')):
        return {'гаразд': False, 'чому': 'Потрібні господарство, поле, культура та сезон'}
    season = запит.get('сезон')
    if isinstance(season, bool) or not isinstance(season, int):
        return {'гаразд': False, 'чому': 'Сезон має бути цілим роком'}
    payload = поле(корінь_картотеки, запит['поле'], запит['господарство'])
    if not payload.get('є'):
        return {'гаразд': False, 'чому': payload.get('чому', 'Поле не знайдено')}
    crop, field = запит['культура'], payload['поле']
    matches = [s for s in payload['екран_03']['seasons']
               if s['season'] == season and s['crop'] == crop]
    if len(matches) != 1:
        return {'гаразд': False, 'чому': 'Культура й сезон не належать вибраному полю'}
    try:
        with U.LOCK:
            from app.core import база_господарства as БГ
            journal, _ = D.журнал_операцій(БГ.корінь_бази(корінь_картотеки, запит['господарство']))
            row = journal.get((field, season)) or {}
            if row.get('культура') and row['культура'] != crop:
                raise ValueError('Спочатку узгодьте культуру первинного запису з історією поля')
            record = U.write(корінь_картотеки, запит['господарство'], field, crop,
                             season, row, запит.get('clarification'))
    except (ValueError, OSError) as error:
        return {'гаразд': False, 'стан': 'CLARIFICATION_NOT_WRITTEN', 'чому': str(error)}
    скинуто = скинути_кеш(корінь_картотеки, запит['господарство'])
    return {'гаразд': True, 'стан': 'WRITTEN', 'поле': field, 'сезон': season,
            'культура': crop, 'запис': record, 'кеш_скинуто': скинуто,
            'первинний_журнал_збережено': True}
