# -*- coding: utf-8 -*-
"""Перерахунок і версія · план §4.

Версія розрахунку = дата інгестування; перерахунок — примусовий, не мовчазний.
Журнал `робота/<господарство>/_перерахунки.json` тримає на кожен запуск:
підпис («закриття сезону 2026», «правка аналізів»), дату й хто запустив,
знімок семи ролей, відпечатки цін і погоди, версію методу й коміт коду,
посилання на ревізію архіву оцінок v2. Другої історії істини немає: самі
результати лежать в архіві оцінок, тут — лише запис, коли й чому їх
перераховано.

«Закрити сезон» — робочий процес над Y0, не нове визначення завершеності:
перераховуються ті поле-сезони, які Y0 уже визнав завершеними.
"""
import datetime as _dt
import hashlib
import json
import os
import threading

from . import контракт as К

ФАЙЛ = "_перерахунки.json"
ТЕКА_АТОМІВ = "_атоми"
_ЗАМОК = threading.RLock()
ПЕРЕРАХУНОК, ЗАКРИТТЯ_СЕЗОНУ = "RECALCULATION", "SEASON_CLOSE"


def _шлях(корінь, farm):
    return os.path.join(корінь, farm, ФАЙЛ)


def _читати(корінь, farm):
    try:
        with open(_шлях(корінь, farm), encoding="utf-8") as ф:
            д = json.load(ф)
            return д if isinstance(д, dict) and isinstance(д.get("records"), list) else {"records": []}
    except (OSError, ValueError):
        return {"records": []}


def _писати(корінь, farm, дані):
    шлях = _шлях(корінь, farm)
    os.makedirs(os.path.dirname(шлях), exist_ok=True)
    тимч = шлях + ".tmp"
    with open(тимч, "w", encoding="utf-8") as ф:
        json.dump(дані, ф, ensure_ascii=False, indent=1)
    os.replace(тимч, шлях)   # атомарна публікація: читач не бачить півфайла


_КЕШ_SHA = {}
_КЕШ_JSON = {}


def _sha_файла(шлях):
    """SHA-256 файла з кешем за (шлях, mtime, розмір): добова погода важить мегабайти."""
    try:
        с = os.stat(шлях)
    except OSError:
        return None
    ключ = (os.path.abspath(шлях), с.st_mtime_ns, с.st_size)
    if ключ in _КЕШ_SHA:
        return _КЕШ_SHA[ключ]
    try:
        h = hashlib.sha256()
        with open(шлях, "rb") as ф:
            for шмат in iter(lambda: ф.read(1 << 20), b""):
                h.update(шмат)
    except OSError:
        return None
    _КЕШ_SHA[ключ] = h.hexdigest()
    return _КЕШ_SHA[ключ]


def _json_з_кешем(шлях):
    try:
        с = os.stat(шлях)
    except OSError:
        return None
    ключ = (os.path.abspath(шлях), с.st_mtime_ns, с.st_size)
    if ключ not in _КЕШ_JSON:
        try:
            with open(шлях, encoding="utf-8") as ф:
                _КЕШ_JSON[ключ] = json.load(ф)
        except (OSError, ValueError):
            return None
    return _КЕШ_JSON[ключ]


def _sha_обʼєкта(о):
    return hashlib.sha256(json.dumps(о, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def відпечатки(корінь, farm):
    """Усе, що може зсунути результат, крім самого знімка семи ролей."""
    from app.core.напрями import гроші as ГР
    from app.core.еталон import джерела as ДЖ
    ціни = ГР.відпечаток_джерел(корінь, farm)
    погода = {}
    for роль, відносний in (("weather_30_years", ДЖ.РЯД_30), ("weather_daily", ДЖ.ДОБОВИЙ)):
        шлях = os.path.join(корінь, farm, str(відносний))
        if not os.path.exists(шлях):
            шлях = os.path.join(корінь, str(відносний))
        погода[роль] = _sha_файла(шлях)
    # CSV метеоточок — джерело добового ряду (B4): новий день → застаріло.
    from app.core import погода_прийом
    погода["weather_source"] = погода_прийом.відпечаток_джерела(корінь, farm)
    # Ревізія даних господарства (пакет змін: форма, ґрунт, ручні правки) і
    # код програми: будь-яка прийнята зміна чи нова версія рахунку робить
    # останній розрахунок застарілим (план робочого фактора, B6/B7).
    from app.core import зміни_даних, стан_сезону
    # Параметри конвеєра звіту (`_АІК_звіт/pipeline/params/*.json`: культури для погоди, шкали ґрунту, параметри
    # «Фактора поля»), які читає ланцюг перерахунку, — за вмістом і відносним імʼям; та сама тека, що бере ланцюг.
    from app.core import база_господарства as БГ
    параметри = {}
    for тека in (os.path.join(БГ.корінь_звіту(корінь, farm), "_АІК_звіт", "pipeline", "params"),
                 os.path.join(корінь, "_АІК_звіт", "pipeline", "params")):
        if os.path.isdir(тека):
            параметри = {ім: _sha_файла(os.path.join(тека, ім)) for ім in sorted(os.listdir(тека))
                         if ім.endswith(".json") and os.path.isfile(os.path.join(тека, ім))}
            break
    # Поточний сезон (СЕЗ-2): з ним Y0 інакше класифікує рядки сезону, що минув, — новий рік робить розрахунок застарілим.
    return {"prices": _sha_обʼєкта(ціни), "weather_30_years": погода["weather_30_years"],
            "weather_daily": погода["weather_daily"], "weather_source": погода["weather_source"],
            "data_revision": зміни_даних.голова(os.path.join(корінь, farm)),
            "calculation_code": _відпечаток_коду(),
            "current_season": стан_сезону.поточний_сезон(),
            "pipeline_params": _sha_обʼєкта(параметри)}


def відпечаток_коду(корінь_пакета=None, область=None):
    """Публічне ім'я: той самий відбиток пише прийняття еталона (DEC-058)."""
    return _відпечаток_коду(корінь_пакета, область)


def _відпечаток_коду(корінь_пакета=None, область=None):
    """Відпечаток саме коду розрахунку, а не номера коміту (ПР-1).

    Лише модулі, які справді може виконати обчислення області (замикання імпортів від точок входу, з класифікатором
    Y0), — `залежності_коду.py`. За замовчуванням область «Фактора поля»: правка Планування, вигляду, документів чи
    тестів не робить застарілим його розрахунок. Планування бере свою область (`планування`), яка містить і
    «Фактор поля». Кінці рядків зведено до LF, шляхи — відносні від кореня пакета.
    """
    from app.core import залежності_коду as ЗК
    return ЗК.відбиток(область or ЗК.ФАКТОР_ПОЛЯ, корінь_пакета)


def записати(корінь, farm, підпис, хто, знімок, провенанс=None, архів=None, тип=ПЕРЕРАХУНОК,
             сезон=None, деталі=None, відпечатки_=None):
    запис = {
        "type": тип, "label": підпис, "who": хто,
        "ingested_at": (деталі or {}).get("ingested_at"),
        "recalculated_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "input_snapshot_id": знімок,
        "fingerprints": відпечатки_ or відпечатки(корінь, farm),
        "method_version": (провенанс or {}).get("method_version"),
        "code_commit": (провенанс or {}).get("code_commit"),
        "assessment_archive_revision": (архів or {}).get("revision_id"),
        "season": сезон, "details": деталі or {},
        "code_version_is_not_the_method_version": True,
        "a_second_history_of_truth_is_not_kept_here": True,
    }
    with _ЗАМОК:
        д = _читати(корінь, farm)
        д["schema"] = "fieldfactor.recalculation-journal/v1"
        д["records"].append(запис)
        _писати(корінь, farm, д)
    return запис


def стан(корінь, farm, знімок_зараз=None):
    """Останній запис + чи змінився хоч один відпечаток після нього."""
    д = _читати(корінь, farm)
    записи = д.get("records") or []
    # Залежний перерахунок (Е3.3) не робить розрахунок свіжим: міряємо від останнього повного.
    останній = next((р for р in reversed(записи) if р.get("type", ПЕРЕРАХУНОК) in (ПЕРЕРАХУНОК, ЗАКРИТТЯ_СЕЗОНУ)), None)
    зараз = відпечатки(корінь, farm)
    змінилось = []
    if останній:
        for к, v in зараз.items():
            if (останній.get("fingerprints") or {}).get(к) != v:
                змінилось.append(к)
        if знімок_зараз and останній.get("input_snapshot_id") and знімок_зараз != останній["input_snapshot_id"]:
            змінилось.append("input_snapshot")
    return {"schema": "fieldfactor.recalculation-state/v1", "version": К.ВЕРСІЯ,
            "last": останній, "last_any": записи[-1] if записи else None,
            "records": len(записи), "current_fingerprints": зараз,
            "current_input_snapshot_id": знімок_зараз,
            "fresh": bool(останній) and not змінилось, "changed_since_last": змінилось,
            "state": ("NEVER_RECALCULATED_BY_THE_JOURNAL" if not останній else
                      "STALE_INPUTS_CHANGED" if змінилось else "FRESH"),
            "nothing_is_recalculated_silently": True}


def _остаточні_картки(корінь, farm, ід):
    """`cards_by_season` екрана «Фактор поля» поля після всіх оновлень пелюсток; None — екран не зібрався."""
    from app.core.напрями import api as API
    try:
        return ((API.фактор_поля(корінь, ід, farm).get("екран") or {}).get("cards_by_season")) or None
    except Exception:  # noqa: BLE001 — поле без екрана: висновки з проєкції полиць
        return None


def атоми_поля(корінь, farm, ід, payload, картка_компаса, ґрунт, погода):
    """Атоми одного поля й висновки «Фактора поля» — та сама дорога для повного прогону й для одного поля (ПР-3).
    → (зібране, висновки)."""
    from . import збирач as З, висновки_фактора as ВФ, полиці as ПЛ
    зібране = З.зібрати(payload, картка_компаса, ґрунт, погода)
    # Висновки «Фактора поля» спільними атомами (Е3.4) — з остаточних карток, які бачить користувач (аудит 01.11,
    # A02-01): пелюстки оновлюються після проєкції полиць, і висновок Планування мусить збігатися з карткою.
    висновки = ВФ.висновки(payload, ПЛ.проєкція(payload, json.loads(json.dumps(зібране))),
                           ВФ.тип_поля(картка_компаса), картки=_остаточні_картки(корінь, farm, ід))
    return зібране, висновки


def рядок_індексу(зібране):
    return {"atoms": len(зібране["atoms"]), "interpretations": len(зібране["interpretations"]),
            "denominator": зібране["denominator"]}


def підсумувати_індекс(індекс):
    """Знаменник по родинах і «полів з атомом» — з рядків полів індексу (порядок полів за абеткою)."""
    індекс["fields_with_any_atom"] = 0
    індекс["denominator_by_family"] = {}
    for ід in sorted(індекс["fields"]):
        рядок = індекс["fields"][ід]
        if рядок["atoms"]:
            індекс["fields_with_any_atom"] += 1
        for родина, з in (рядок.get("denominator") or {}).items():
            р = індекс["denominator_by_family"].setdefault(родина, {"fields_with_known": 0, "fields_with_unknown_only": 0,
                                                                    "atoms_known": 0, "atoms_unknown": 0})
            р["atoms_known"] += з["known"]
            р["atoms_unknown"] += з["unknown"]
            if з["known"]:
                р["fields_with_known"] += 1
            elif з["unknown"]:
                р["fields_with_unknown_only"] += 1
    return індекс


def індекс_атомів(корінь, farm, вантаж, картки_компаса=None):
    """`робота/<господарство>/_атоми/<поле>.json` + `_індекс.json` зі знаменником по родинах."""
    тека =os.path.join(корінь, farm, ТЕКА_АТОМІВ)
    os.makedirs(тека, exist_ok=True)
    індекс = {"schema": "fieldfactor.atoms-index/v1", "version": К.ВЕРСІЯ, "farm": farm,
              "input_snapshot_id": вантаж.get("snapshot"), "fields": {}, "denominator_by_family": {},
              "fields_with_any_atom": 0, "written_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")}
    ґрунт = рядки_ґрунту(корінь, farm)
    погода = рядки_погоди(корінь, farm)
    усі_атоми = {}
    for ід, payload in sorted((вантаж.get("fields") or {}).items()):
        зібране, висновки = атоми_поля(корінь, farm, ід, payload, (картки_компаса or {}).get(ід), ґрунт.get(ід),
                                       погода.get(ід))
        усі_атоми[ід] = list(зібране["atoms"]) + висновки
        with open(os.path.join(тека, ід + ".json"), "w", encoding="utf-8") as ф:
            json.dump(зібране, ф, ensure_ascii=False, indent=1)
        індекс["fields"][ід] = рядок_індексу(зібране)
    підсумувати_індекс(індекс)
    # Похідні атоми (тренд, мінливість, чутливість до погоди…) і сховище значень
    # кухні (план 21.10.2026, Е5): з них читають довідник «Атоми», граф і знеособлення.
    from app.core import база_господарства as БГ
    from . import похідні as П, сховище_атомів as СА
    for ід, атоми in П.зібрати(БГ.тека_бази(корінь, farm), farm).items():
        усі_атоми.setdefault(ід, []).extend(атоми)
    індекс["kitchen_store"] = СА.записати(корінь, farm, усі_атоми, вантаж.get("snapshot"))
    from . import знеособлення as ЗО
    from app.core.довідники import сховище as С
    # Стійкість запису (план ред. 5, 09.11.2026): база знань зайнята іншим записом (засів після оновлення, записувач
    # партій) — публікація чекає й повторюється цілою транзакцією, а не валить перерахунок через 60 с.
    індекс["depersonalised"] = С.повторювати_при_зайнятій(lambda: ЗО.опублікувати(корінь))
    with open(os.path.join(тека, "_індекс.json"), "w", encoding="utf-8") as ф:
        json.dump(індекс, ф, ensure_ascii=False, indent=1)
    return індекс


def рядки_ґрунту(корінь, farm):
    """Аналізи ґрунту з історії полів (блок «ґрунт») → {поле: [рядки ґрунт.json]}."""
    from app.core import прийом_ґрунту
    from app.core.catalog import Картотека
    вихід = {}
    try:
        for р in прийом_ґрунту.проєкція(Картотека(корінь), farm):
            вихід.setdefault(р.get("field_id"), []).append(р)
    except OSError:
        return {}
    return вихід


def рядки_погоди(корінь, farm):
    """Погода поле-сезонів бази господарства (`weather_season_all`) → {поле: [рядки]}."""
    from app.core import база_господарства as БГ
    шлях = os.path.join(БГ.тека_бази(корінь, farm), "weather_season_all.json")
    вихід = {}
    for р in _json_з_кешем(шлях) or []:
        вихід.setdefault(р.get("field_id"), []).append(р)
    return вихід


def картки_компаса(корінь, farm=None):
    """Картка компаса на кожне поле, якщо прогін компаса є — з теки звіту ЦЬОГО господарства.

    Спільна тека — лише того господарства, чия спільна база: інакше поле іншого господарства з тим самим
    кодом (пілот має коди 105, 112…) отримало б чужий тип поля й атоми (аудит 30.10, A9-6)."""
    from app.core import база_господарства as БГ
    корінь_звіту = БГ.корінь_звіту(корінь, farm) if farm else корінь
    шлях = os.path.join(корінь_звіту, "_АІК_звіт", "pipeline", "out", "field_factor.json")
    д = _json_з_кешем(шлях)
    return (д or {}).get("fields") or {}


def розкласти_сезон(поля, сезон):
    """Поля, у яких Y0 має завершений сезон, і поля, що чекають збирання або запису."""
    завершені, очікують = [], []
    for ід, payload in sorted((поля or {}).items()):
        є = any(с.get("season") == сезон for с in (payload.get("seasons") or []))
        (завершені if є else очікують).append(ід)
    return завершені, очікують


_ЗАМКИ_ГОСПОДАРСТВ = {}


def замок_господарства(корінь, farm):
    """Один замок перерахунку на господарство: повний, залежний і одного поля пишуть ті самі атоми, індекс і кухню —
    одночасно вони не йдуть (перерахунок одного поля відмовляє, повний чекає секунди)."""
    with _ЗАМОК:
        return _ЗАМКИ_ГОСПОДАРСТВ.setdefault((os.path.normcase(os.path.abspath(корінь)), farm), threading.RLock())


def перерахувати(корінь, farm, підпис, хто="не названо", ключ_господарства=None):
    """Той самий когортний прогін, примусово, із записом у журнал і індексом атомів."""
    with замок_господарства(корінь, ключ_господарства or farm):
        return _перерахувати(корінь, farm, підпис, хто, ключ_господарства)


def _перерахувати(корінь, farm, підпис, хто="не названо", ключ_господарства=None):
    from app.core.напрями import api as API
    from app.core.напрями import історія_оцінок as ІО
    import pathlib
    # Ланцюг перед когортою (план робочого фактора, B6): база з історії,
    # потім еталон — лише якщо змінився знімок даних.
    from app.core import перерахунок_ланцюг as ЛАНЦЮГ
    кроки = ЛАНЦЮГ.підготувати(корінь, ключ_господарства or farm)
    стан_прогону, вантаж = API.когорта(корінь, ключ_господарства or farm, оновити=True)
    if вантаж is None:
        return {"ok": False, "state": стан_прогону, "why": "когортний прогін не дав результату",
                "chain": кроки}
    # Екрани звіту (B5): кандидат у пісочниці; показаний звіт замінюється
    # лише рішенням Власника, якщо кандидат розійшовся з показаним.
    кроки.append(ЛАНЦЮГ.покриття_d1(корінь, ключ_господарства or farm, вантаж))
    кроки.append(ЛАНЦЮГ.звіт(корінь, ключ_господарства or farm))
    провенанс = ІО.провенанс(pathlib.Path(__file__).resolve().parents[3],
                             (вантаж.get("contract") or {}).get("version"))
    індекс = індекс_атомів(корінь, вантаж["farm"], вантаж, картки_компаса(корінь, вантаж["farm"]))
    запис = записати(корінь, вантаж["farm"], підпис, хто, вантаж.get("snapshot"), провенанс,
                     вантаж.get("assessment_archive"),
                     деталі={"fields": len(вантаж.get("fields") or {}), "cohort_state": стан_прогону,
                             "chain": кроки,
                             "atoms_index": {"fields_with_any_atom": індекс["fields_with_any_atom"]}})
    return {"ok": True, "state": стан_прогону, "record": запис, "chain": кроки,
            "atoms_index": індекс["denominator_by_family"],
            "fields": len(вантаж.get("fields") or {})}


def закрити_сезон(корінь, farm, сезон, підпис=None, хто="не названо", ключ_господарства=None):
    """Закриття сезону над Y0: перерахувати, а потім сказати, які поля сезон мають завершеним."""
    from app.core.напрями import api as API
    сезон = int(сезон)
    результат = перерахувати(корінь, farm, підпис or "закриття сезону %d" % сезон, хто, ключ_господарства)
    if not результат.get("ok"):
        return результат
    _, вантаж = API.когорта(корінь, ключ_господарства or farm)
    завершені, очікують = розкласти_сезон(вантаж.get("fields"), сезон)
    деталі = {"season": сезон, "fields_with_a_completed_season_by_y0": len(завершені),
              "fields_awaiting_harvest_or_without_a_record": len(очікують),
              "completeness_authority": "Y0 classifier · перевірки/y0_factual_data_truth.py",
              "a_second_definition_of_completeness_is_not_introduced": True}
    запис = записати(корінь, вантаж["farm"], підпис or "закриття сезону %d" % сезон, хто,
                     вантаж.get("snapshot"), тип=ЗАКРИТТЯ_СЕЗОНУ, сезон=сезон, деталі=деталі,
                     архів=вантаж.get("assessment_archive"),
                     провенанс={"method_version": результат["record"].get("method_version"),
                                "code_commit": результат["record"].get("code_commit")})
    return {"ok": True, "record": запис, **деталі}
