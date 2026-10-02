# -*- coding: utf-8 -*-
"""Індекс авторитету методів і параметрів · де саме авторується кожне число.

ЧОМУ ЦЕЙ МОДУЛЬ ІСНУЄ. Звірка D01 показала вузький, але точний розрив:
провенанс У ПРОДУКТІ Є — `field_factor.json` несе `method`, `params_version`
із контент-хешем і `data_snapshot`, `фактор_господарства.json` несе повні
цитати FAO-56, FAO-33 з рівнянням Ky і Saxton & Rawls, — але на записі
атрибуції його НЕМА жодного поля з сорока восьми. Провенанс не втрачений, він
не передається. Цей модуль дає одне машинне місце, звідки B6.3 зможе його
протягнути, не вигадуючи ще один реєстр.

ЦЕ КАРТА АВТОРИТЕТУ, А НЕ ЩЕ ОДНЕ СХОВИЩЕ ПАРАМЕТРІВ. Тут НЕМА жодного
значення параметра — лише шлях до єдиного автора, область у ньому, версія,
яку сам файл про себе оголошує, і контент-хеш. Копіювати значення сюди
означало б завести другу правду про те саме число.

ОДИН ПАРАМЕТР — ОДИН АВТОР. Кілька областей (`scope`) можуть указувати на той
самий файл: FAO-56 і FAO-33/Ky справді живуть усередині `стеля_врожаю.json` і
читаються `app/core/водний_баланс.py`. Це не робить їх двома авторитетами,
доки область названа явно й значення не дубльовані. Згенерований знімок і
копія в Report авторитетом НЕ є.

ВЕРСІЮ НЕ ВИГАДУЄМО. Де файл несе внутрішню версію — вона повертається як є.
Де не несе — `version_value = None`. Синтетична семантична версія тут
заборонена: вона видавала б здогад за оголошення.

Статус затвердження також не вигадуємо: якщо джерело каже «чернетка» або
«попереднє», цей стан зберігається дослівно. А якщо всередині області стани
РІЗНІ — родина дістає `MIXED`, і це не рівень затвердження, а ознака «дивись
поіменно». Виправлення R01-C: перша редакція ставила трьом родинам
`OWNER_APPROVED`, чого джерела не дають.

ХЕШ — ЦІЛОГО ФАЙЛА-АВТОРА, НЕ ПІДДЕРЕВА. `content_sha256` рахується по всіх
байтах файла, тому три родини, що живуть у `стеля_врожаю.json`, мають однаковий
хеш. Яка саме частина належить родині — каже `json_pointers`. Плутати одне з
одним не можна: зміна будь-де у файлі зрушить хеш усіх трьох родин.
"""
import hashlib
import io
import json
import pathlib
import types
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

__all__ = [
    "ParameterAuthority", "AuthoritySnapshot", "ApprovalState", "MethodId",
    "AuthorityError", "DuplicateAuthority", "MissingAuthorityFile",
    "VersionDriftError",
    "authority", "all_authorities", "parameter_ids",
    "snapshot_parameter_authorities", "content_sha256", "read_internal_version",
    "validate_authorities", "check_version_drift",
    "ДОЗВОЛЕНІ_СТАНИ", "РОДИНИ_ДОВЕДЕНО_РІЗНОРІДНІ",
]

КОРІНЬ = pathlib.Path(__file__).resolve().parents[2]


class AuthorityError(Exception):
    """Базова помилка індексу авторитету."""


class DuplicateAuthority(AuthorityError):
    """Один parameter_id оголошено двічі — двох авторів бути не може."""


class MissingAuthorityFile(AuthorityError):
    """Оголошений автор не існує на диску."""


class VersionDriftError(AuthorityError):
    """Та сама оголошена версія при іншому вмісті: дрейф, не оновлення."""


class ApprovalState:
    """Стан затвердження, як його оголошує САМЕ джерело.

    OWNER_APPROVED — затверджено Власником, і це стосується ВСІХ значень
                     області. Ставиться лише там, де джерело це справді дає;
    MIXED          — область містить дочірні параметри з РІЗНИМИ станами.
                     Це НЕ рівень затвердження й НЕ дозвіл на використання:
                     це інженерна ознака «всередині різне, дивись поіменно»;
    PROVISIONAL    — попереднє / стартове / не каліброване;
    DRAFT          — джерело прямо зве себе чернеткою;
    UNDECLARED     — джерело про свій стан не каже нічого.

    ЧОМУ ЗʼЯВИВСЯ MIXED (виправлення R01-C). Перша редакція ставила
    родинам `field_factor_params`, `water_balance_fao56` і
    `water_effect_fao33_ky` стан `OWNER_APPROVED`. Джерела цього не дають:
    у `field_factor_params.json` із 28 параметрів верхнього рівня 21
    `provisional`, 5 `false` і лише 2 `true`; у `стеля_врожаю.json` Ky
    ріпаку й гречки прямо позначені «ДЖЕРЕЛА НЕМАЄ … число розробника».
    Затвердження версії ПРАВИЛА не затверджує кожного значення в родині —
    і видавати одне за інше цей модуль більше не має права.
    """
    OWNER_APPROVED = "OWNER_APPROVED"
    MIXED = "MIXED"
    PROVISIONAL = "PROVISIONAL"
    DRAFT = "DRAFT"
    UNDECLARED = "UNDECLARED"


ДОЗВОЛЕНІ_СТАНИ: frozenset = frozenset({
    ApprovalState.OWNER_APPROVED, ApprovalState.MIXED,
    ApprovalState.PROVISIONAL, ApprovalState.DRAFT, ApprovalState.UNDECLARED,
})

# Родини, чиї джерела ДОВЕДЕНО різнорідні. Сторожа падає, якщо котрійсь із
# них присвоїти OWNER_APPROVED: це єдиний спосіб не дати підвищенню
# повернутись тихо.
РОДИНИ_ДОВЕДЕНО_РІЗНОРІДНІ: frozenset = frozenset({
    "field_factor_params",
    "field_loss_envelope",
    "water_balance_fao56",
    "water_effect_fao33_ky",
    # Вапнування: стелі водню `WORKING`, стеля практичної норми й глибина
    # заробки — LOCK Власника ДЛЯ ОДНОГО ГОСПОДАРСТВА, застосовність буфера —
    # методичний референс. Різні речі з різним статусом в одній області, тому
    # `OWNER_APPROVED` їй заборонений механічно. OD-2 відкладено до P8.
    "liming_method",
})


class MethodId:
    """Контрольовані ідентифікатори методів — ТІЛЬКИ вже названих у джерелі.

    Нових методів тут не зʼявляється: `компас-поля` стоїть у
    `pipeline/out/field_factor.json` полем `method`, FAO-56 і FAO-33 названі
    в `стеля_врожаю.json` під ключем `метод` і реалізовані в
    `app/core/водний_баланс.py`.
    """
    FIELD_FACTOR = "field_factor"          # «компас-поля» у виході field_factor
    WATER_BALANCE_FAO56 = "water_balance_fao56"
    WATER_EFFECT_FAO33 = "water_effect_fao33"


@dataclass(frozen=True)
class ParameterAuthority:
    """Оголошення єдиного автора однієї родини параметрів."""
    parameter_id: str
    owner_path: str                   # відносно кореня репозиторію
    scope: str                        # людський опис області
    json_pointers: Tuple[str, ...]    # RFC 6901; порожньо = весь файл
    version_key: Optional[str]        # ключ внутрішньої версії у джерелі
    approval_state: str
    method_id: Optional[str]
    source_note: str


@dataclass(frozen=True)
class AuthoritySnapshot:
    """Знімок авторитету на момент прогону. Саме це протягне B6.3."""
    parameter_id: str
    owner_path: str
    scope: str
    json_pointers: Tuple[str, ...]
    version_value: Optional[str]
    content_sha256: str               # хеш ЦІЛОГО файла-автора, не піддерева
    approval_state: str
    method_id: Optional[str]


_ПАРАМИ = "app/core/фактор_поля/params"

# ── ОГОЛОШЕННЯ АВТОРИТЕТІВ ───────────────────────────────────────────
_ОГОЛОШЕННЯ: Tuple[ParameterAuthority, ...] = (
    ParameterAuthority(
        parameter_id="field_factor_params",
        owner_path=_ПАРАМИ + "/field_factor_params.json",
        scope="правило фактора поля: кроки, картка, класи",
        json_pointers=("",),
        version_key="версія",
        approval_state=ApprovalState.MIXED,
        method_id=MethodId.FIELD_FACTOR,
        source_note="ВЕРСІЯ ПРАВИЛА затверджена 24.09.2026, але ЗНАЧЕННЯ "
                    "різнорідні: із 28 записів /параметри/* — 21 "
                    "approved=provisional, 5 approved=false, 2 approved=true "
                    "(9_штрафи_захисту, 20_розбір_протоколів_по_сірці). "
                    "Глибше по файлу 45 записів: 36/6/3. Крок 5 (класи дії) "
                    "відкрито названий незробленим у самому джерелі",
    ),
    ParameterAuthority(
        parameter_id="priority_04",
        owner_path=_ПАРАМИ + "/priority_04.json",
        scope="контракт інструмента пріоритетів екрана 04",
        json_pointers=("",),
        version_key="version",
        approval_state=ApprovalState.DRAFT,
        method_id=MethodId.FIELD_FACTOR,
        source_note="джерело зве себе чернеткою: version = «чернетка "
                    "2026-09-26 · контракт інструмента»; стан дослівний",
    ),
    ParameterAuthority(
        parameter_id="field_loss_envelope",
        owner_path=_ПАРАМИ + "/стеля_врожаю.json",
        scope="пороги під конверт втрати поля й перевірка стелі",
        json_pointers=("/пороги_розробника", "/атлас_потенціалу"),
        version_key="версія",
        approval_state=ApprovalState.MIXED,
        method_id=MethodId.FIELD_FACTOR,
        source_note="область різнорідна: досяжна_частка_потенціалу 0,8 — "
                    "Owner-approved (Каталог §15: «свій тип + 80 % "
                    "exploitable distance»), тоді як діб_старту 10 і "
                    "дощ_змочує_мм 5,0 несуть у джерелі «НЕ ПІДТВЕРДЖЕНО», "
                    "а решта порогів названі розробницькими. D01/P02 "
                    "забороняє підіймати розробницький поріг молчки",
    ),
    ParameterAuthority(
        parameter_id="soil_response",
        owner_path=_ПАРАМИ + "/відгук_на_рівень.json",
        scope="криві відгуку ґрунту: pH, P, K, Mg, S, органіка, N",
        json_pointers=("",),
        version_key=None,          # внутрішньої версії немає — не вигадуємо
        approval_state=ApprovalState.PROVISIONAL,
        method_id=None,            # метод не названий у джерелі
        source_note="джерело однорідно попереднє: «попереднє. Числа взяті з "
                    "дослідів іншої широти й інших ґрунтів»; за D01 ґрунт "
                    "money-ready = 0",
    ),
    ParameterAuthority(
        parameter_id="liming_method",
        owner_path=_ПАРАМИ + "/вапнування_параметри.json",
        scope="метод вапнування: стелі водню за бендом ЄКО, застосовність "
              "буферного тесту, цілі водного pH правила слабобуферних, маса "
              "шару, стеля практичної норми продукту",
        json_pointers=("/стеля_водню_за_бендом", "/бенди_ЄКО",
                       "/застосовність_буфера", "/правило_слабобуферних",
                       "/класи_текстури", "/маса_шару",
                       "/стеля_практичної_норми", "/вирок_рішення"),
        version_key="версія",
        approval_state=ApprovalState.MIXED,
        method_id=None,            # метод не названий у джерелі — не вигадуємо
        source_note="до P4 ці числа стояли літералами в app/core/liming.py і "
                    "індексові авторитету видні не були. Винесені без зміни "
                    "значень; `перевірки/вапнування.py` доводить рівність "
                    "старим літералам і незмінність виходу методу на реальних "
                    "зонах. Область РІЗНОРІДНА: стелі водню — WORKING на трьох "
                    "полях іншого господарства; стеля практичної норми й "
                    "глибина заробки 20 см — LOCK Власника 2026-09-19 ДЛЯ "
                    "ЦЬОГО господарства; застосовність буфера — Tri-State / "
                    "Delaware-Sikora. Жодне число не є універсальним "
                    "замовчуванням FieldFactor; OD-2 відкладено до P8",
    ),
    ParameterAuthority(
        parameter_id="water_balance_fao56",
        owner_path=_ПАРАМИ + "/стеля_врожаю.json",
        scope="FAO-56: педотрансфер Saxton & Rawls плюс покультурні "
              "Kc, фази, глибина кореня Zr і частка вичерпання p",
        json_pointers=("/педотрансфер", "/культури/*/kc", "/культури/*/фази",
                       "/культури/*/zr", "/культури/*/p"),
        version_key="версія",
        approval_state=ApprovalState.MIXED,
        method_id=MethodId.WATER_BALANCE_FAO56,
        source_note="область різнорідна: kc/фази/zr мають джерела FAO-56 на "
                    "шести культурах, жито взяте за аналогією з озимої "
                    "пшениці, гречка несе явні числа розробника; "
                    "педотрансфер має власне застереження про розбіжність "
                    "коефіцієнтів у переказах. Споживач — "
                    "app/core/водний_баланс.py",
    ),
    ParameterAuthority(
        parameter_id="water_effect_fao33_ky",
        owner_path=_ПАРАМИ + "/стеля_врожаю.json",
        scope="FAO-33: Ky на культуру · 1 − Ya/Yx = Ky × (1 − ETa/ETx)",
        json_pointers=("/культури/*/ky",),
        version_key="версія",
        approval_state=ApprovalState.MIXED,
        method_id=MethodId.WATER_EFFECT_FAO33,
        source_note="область різнорідна: FAO-33 табл. 1 дає Ky кукурудзі, "
                    "пшениці, соняшнику, сої й гороху; жито взяте за "
                    "аналогією з озимої пшениці; РІПАК і ГРЕЧКА несуть у "
                    "джерелі «ДЖЕРЕЛА НЕМАЄ … число розробника» (обидва "
                    "ky=1,0). Ріпак — чинна культура господарства, тому це "
                    "не теоретична дірка. D01 тримає cause.water_stress як "
                    "TRANSFERRED_EXTERNAL_CANDIDATE, не затверджені гроші",
    ),
)


def _індекс() -> Dict[str, ParameterAuthority]:
    вихід: Dict[str, ParameterAuthority] = {}
    for а in _ОГОЛОШЕННЯ:
        if а.parameter_id in вихід:
            raise DuplicateAuthority(
                "parameter_id оголошено двічі: %s" % а.parameter_id)
        вихід[а.parameter_id] = а
    return вихід


_АВТОРИТЕТИ = types.MappingProxyType(_індекс())


# ── ХЕШУВАННЯ ТА ВЕРСІЯ ──────────────────────────────────────────────

def content_sha256(path) -> str:
    """Детермінований хеш ВМІСТУ. Час зміни файла не враховується ніколи.

    Читаємо байтами: жодної нормалізації, жодного перекодування. Ті самі
    байти дають той самий хеш, інші байти — інший.
    """
    шлях = pathlib.Path(path)
    if not шлях.is_file():
        raise MissingAuthorityFile("автор не існує: %s" % шлях)
    h = hashlib.sha256()
    with io.open(шлях, "rb") as ф:
        for блок in iter(lambda: ф.read(1 << 20), b""):
            h.update(блок)
    return h.hexdigest()


def read_internal_version(path, version_key) -> Optional[str]:
    """Внутрішня версія джерела, як вона там записана. Немає — None."""
    if not version_key:
        return None
    with io.open(pathlib.Path(path), encoding="utf-8") as ф:
        д = json.load(ф)
    значення = д.get(version_key)
    return None if значення is None else str(значення)


def _повний(owner_path, корінь=None) -> pathlib.Path:
    return pathlib.Path(корінь or КОРІНЬ) / owner_path


# ── ЧИТАЛЬНЕ API ─────────────────────────────────────────────────────

def authority(parameter_id: str) -> ParameterAuthority:
    try:
        return _АВТОРИТЕТИ[parameter_id]
    except KeyError:
        raise AuthorityError(
            "невідомий parameter_id: %r" % (parameter_id,)) from None


def all_authorities() -> Tuple[ParameterAuthority, ...]:
    return tuple(_АВТОРИТЕТИ[k] for k in sorted(_АВТОРИТЕТИ))


def parameter_ids() -> frozenset:
    return frozenset(_АВТОРИТЕТИ)


def snapshot_parameter_authorities(корінь=None) -> Tuple[AuthoritySnapshot, ...]:
    """Незмінні знімки: id · версія · хеш · шлях автора · область.

    Саме це B6.3 протягне на запис атрибуції. Значень параметрів тут немає
    й не буде.
    """
    вихід = []
    for а in all_authorities():
        шлях = _повний(а.owner_path, корінь)
        вихід.append(AuthoritySnapshot(
            parameter_id=а.parameter_id,
            owner_path=а.owner_path,
            scope=а.scope,
            json_pointers=а.json_pointers,
            version_value=read_internal_version(шлях, а.version_key),
            content_sha256=content_sha256(шлях),
            approval_state=а.approval_state,
            method_id=а.method_id,
        ))
    return tuple(вихід)


def validate_authorities(корінь=None) -> Tuple[str, ...]:
    """Перелік знайдених порушень. Порожньо — усе чисто.

    Файлів НЕ переписуємо: сторожа називає розбіжність, а не лікує її.
    """
    біди = []
    бачені = set()
    for а in _ОГОЛОШЕННЯ:
        if а.parameter_id in бачені:
            біди.append("дубль parameter_id: %s" % а.parameter_id)
        бачені.add(а.parameter_id)
        шлях = _повний(а.owner_path, корінь)
        if not шлях.is_file():
            біди.append("автор не існує: %s" % а.owner_path)
            continue
        if а.version_key:
            try:
                read_internal_version(шлях, а.version_key)
            except (ValueError, json.JSONDecodeError) as e:
                біди.append("джерело не читається як JSON: %s (%s)"
                            % (а.owner_path, e))
        if а.approval_state not in ДОЗВОЛЕНІ_СТАНИ:
            біди.append("невідомий approval_state у %s" % а.parameter_id)
        # ЄДИНИЙ СПОСІБ НЕ ДАТИ ПІДВИЩЕННЮ ПОВЕРНУТИСЬ ТИХО.
        if (а.parameter_id in РОДИНИ_ДОВЕДЕНО_РІЗНОРІДНІ
                and а.approval_state == ApprovalState.OWNER_APPROVED):
            біди.append(
                "родина %s доведено різнорідна, OWNER_APPROVED заборонений"
                % а.parameter_id)
        if not а.json_pointers:
            біди.append("порожній перелік областей у %s" % а.parameter_id)
    return tuple(біди)


def check_version_drift(previous, корінь=None) -> Tuple[str, ...]:
    """Та сама оголошена версія при іншому хеші — це дрейф, а не оновлення.

    `previous` — відображення `parameter_id → (version_value, content_sha256)`,
    записане раніше. Зміна версії РАЗОМ зі зміною хеша дрейфом не є: так
    виглядає чесне оновлення.
    """
    конфлікти = []
    поточні = {s.parameter_id: s for s in snapshot_parameter_authorities(корінь)}
    for pid, (версія, хеш) in dict(previous).items():
        зараз = поточні.get(pid)
        if зараз is None:
            конфлікти.append("parameter_id зник з індексу: %s" % pid)
            continue
        if зараз.version_value == версія and зараз.content_sha256 != хеш:
            конфлікти.append(
                "дрейф вмісту під тією самою версією %r: %s "
                "(було %s, стало %s)"
                % (версія, pid, хеш[:12], зараз.content_sha256[:12]))
    return tuple(конфлікти)
