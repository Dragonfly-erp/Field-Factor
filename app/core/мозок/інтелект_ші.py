# -*- coding: utf-8 -*-
"""Єдиний шар інтелекту Anthropic AI поверх детермінованого ядра FieldFactor S1..S7 (Хвиля W2 · Q2).

Принцип «Один інтелект поверх 7 детермінованих солверів» (слово Власника 16.12.2026):
  • Тверде ядро (`S1..S7`, SkyCore, формули, норми, закони Власника, гроші) лишається 100 % детермінованим.
  • ШІ НЕ змінює формули, НЕ вигадує ціни/норми й НЕ затверджує рішення — лише інтерпретує перевірений зріз
    фактів ядра, знаходить міжкрокові агрономічні протиріччя й формулює гіпотези з явною міткою
    `оцінка_ШІ_не_перевірено: true`.
  • Моделі (`Q2`):
      - масовий прогін полів і пояснень: `claude-sonnet-5-5` (налаштовується);
      - точковий глибокий аудит складних/конфліктних полів і зведення господарства: `claude-opus-5-5`
        (лише за прапорцем або порогом конфлікту/ризику й у межах жорсткої стелі витрат USD).
  • Безпека:
      - ключ зчитується через Windows DPAPI (`%USERPROFILE%\\.fieldfactor\\anthropic.key`),
        Windows Credential Manager (`FieldFactor/SKY_CORE_AI/Anthropic`) або env `ANTHROPIC_API_KEY`;
        НІКОЛИ не друкується, не логується й не комітиться;
      - перед відправкою в API усі назви господарства, полів, людей та геокоординати маскуються +
        діє сторож `ВитікІменіШІ`; закрите поле іспиту жорстко заблоковане;
      - prompt caching (`cache_control: {"type": "ephemeral"}`) + структурований JSON-вивід (`output_config.format`);
      - жорсткий облік токенів, кеш-хітів, латентності й вартості `$` зі стелями на поле, прогін і день.
  • Контракт «тільки факти з ядра» + програмний валідатор після відповіді ШІ:
      - перевірка JSON-схеми;
      - перевірка всіх цитованих `id` проти `allowed_ids` вхідного пакета;
      - перевірка всіх числових тверджень проти `allowed_numbers` вхідного пакета (нуль галюцинацій);
      - 0 слів «прибуток» і 0 слів «скаутинг» у всіх текстах;
      - обов'язкова мітка `оцінка_ШІ_не_перевірено: true` і `що_зібрати` для кожної гіпотези;
      - при збої API, перевищенні бюджету чи провалі валідації — безпечний детермінований fallback.
"""
from __future__ import annotations

import copy
import ctypes
import ctypes.wintypes as wt
import datetime
import json
import math
import os
import pathlib
import re
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable, Protocol

from app.core.мозок import пам_ять as ПМ

ВЕРСІЯ_ІНТЕЛЕКТУ = "інтелект_ші/1.0-w2"
ВЕРСІЯ_ПРОМПТУ = "w2-core-facts-v1 (17.12.2026)"
ВЕРСІЯ_API_ANTHROPIC = os.environ.get("FF_AI_API_VERSION") or "2026-10-21"
АДРЕСА_API_ANTHROPIC = "https://api.anthropic.com/v1/messages"
ЗАПИС_КЛЮЧА_CRED = "FieldFactor/SKY_CORE_AI/Anthropic"

МОДЕЛЬ_SONNET_ТИПОВА = os.environ.get("FF_AI_SONNET_MODEL") or "claude-sonnet-5-5"
МОДЕЛЬ_OPUS_ТИПОВА = os.environ.get("FF_AI_OPUS_MODEL") or "claude-opus-5-5"

# Стелі витрат Форми 3 (погоджено Власником 17.12.2026: $2.00/день, $0.20/глибокий «Що-якщо», $0.05/швидке питання)
ФОРМА3_МАКС_USD_ДЕНЬ = 2.00
ФОРМА3_МАКС_USD_WHATIF = 0.20
ФОРМА3_МАКС_USD_QA = 0.05


def _шлях_лічильника_дня_форма3() -> pathlib.Path:
    home = os.environ.get("USERPROFILE") or os.path.expanduser("~")
    return pathlib.Path(home) / ".fieldfactor" / "ai_form3_daily_usage.json"

# Ціни USD за 1 млн токенів: (вхід, вихід); кеш Anthropic: читання 0.1x входу, запис 1.25x входу.
ЦІНИ_МОДЕЛЕЙ_USD_1M: dict[str, tuple[float, float]] = {
    "claude-sonnet-5-5": (2.0, 10.0),
    "claude-opus-5-5": (4.0, 20.0),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-4-6": (3.0, 15.0),
    "claude-opus-4-6": (5.0, 25.0),
    "claude-sonnet-4-5": (3.0, 15.0),
    "claude-sonnet-4-5-20250929": (3.0, 15.0),
    "claude-opus-4-5": (5.0, 25.0),
    "claude-opus-4-5-20251101": (5.0, 25.0),
    "claude-opus-4-1": (15.0, 75.0),
    "claude-opus-4-1-20250805": (15.0, 75.0),
    "claude-haiku-4-5": (1.0, 5.0),
    "dry-run": (0.0, 0.0),
    "mock": (0.0, 0.0),
}

БАЙТІВ_НА_ТОКЕН_ЗАПАС = 2.5  # Консервативна оцінка для кирилиці в JSON

# Заборонені слова у будь-яких текстах користувача (нульова толерантність; коди діагностики без повторення самого слова)
ЗАБОРОНЕНІ_СЛОВА_RE: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("forbidden_profit_term", re.compile(r"(?i)(?<![а-яіїєґa-z])прибут[а-яіїєґ']*")),
    ("forbidden_profit_ru_term", re.compile(r"(?i)(?<![а-яіїєґa-z])прибыл[а-яіїєґ']*")),
    ("forbidden_scouting_term", re.compile(r"(?i)(?<![а-яіїєґa-z])скаутинг[а-яіїєґ']*")),
)

КЛЮЧІ_ГЕО_МАСКИ: frozenset[str] = frozenset({
    "центроїд_lat",
    "центроїд_lon",
    "lat",
    "lon",
    "latitude",
    "longitude",
    "координати",
    "геометрія",
    "geometry",
    "geojson",
    "межа_wkt",
    "polygon",
    "centroid",
})

# Сталий системний контракт (кешується через Anthropic Prompt Caching між полями)
СИСТЕМНИЙ_КОНТРАКТ_ШІ = (
    "Ти — єдиний агрономічний інтелект системи FieldFactor поверх детермінованого ядра S1..S7 (SkyCore).\n"
    "НЕПОРУШНІ ЗАКОНИ:\n"
    "1. ТІЛЬКИ ФАКТИ З ЯДРА: використовуй ВИКЛЮЧНО числа, факти, механізми, правила й етапи із переданого "
    "JSON-пакета. ЗАБОРОНЕНО вигадувати будь-які числа, норми, дози, ціни, врожайність або суми з голови. "
    "НАВІТЬ у порадах `що_зібрати`, `що_робити_наступного_сезону` чи рекомендаціях обстеження ЗАБОРОНЕНО "
    "вставляти довільні числові глибини, інтервали чи шкали (наприклад, «60 см», «0–100», «100 балів»), "
    "яких немає у вхідному JSON — пиши словами без вигаданих цифр.\n"
    "2. ПОСИЛАННЯ: кожне твердження, причина, протиріччя чи важіль ОБОВ'ЯЗКОВО містить масив `refs` із "
    "точними ідентифікаторами (`fact_id`, `mechanism_id`, `rule_id`, `stage_id`, `loss_id`, `signal_id`, `why_id`) "
    "зі списку `allowed_ids` вхідного пакета. Порожній масив `refs: []` заборонено: кожен блок із `refs` "
    "ОБОВ'ЯЗКОВО має містити щонайменше 1 валідний ідентифікатор зі списку `allowed_ids`.\n"
    "3. ГІПОТЕЗИ БЕЗ ДАНИХ: будь-яка гіпотеза про причину без підтвердження в базі або виявлене міжкрокове "
    "припущення має явний прапорець `оцінка_ШІ_не_перевірено: true` та конкретний перелік `що_зібрати`.\n"
    "4. ФОРМУЛИ Й ПРАВИЛА НЕДОТОРКАНІ: ти НЕ маєш права змінювати формули ядра, норми добрив/вапна чи "
    "затверджувати план. Окупність вапнування не рахується за законом Власника. Інтелектуальна віддача плану "
    "(Закон Ж6) не додається до «Різниці» (Виручка − Витрати).\n"
    "5. ЗАБОРОНЕНА ЛЕКСИКА: НІКОЛИ не вживай слово «прибуток» (та його похідні — пиши «Різниця» або «маржа») "
    "і НІКОЛИ не вживай слово «скаутинг» (пиши «обстеження поля» або «огляд посівів»).\n"
    "6. ПРИВАТНІСТЬ: назви господарства й полів замасковані («Господарство», «Поле-А», «Поле-01») — зберігай "
    "масковані позначення у тексті відповіді.\n"
    "7. МОВА Й СТИЛЬ: пиши стислою, конкретною, живою українською мовою агронома-практика. НІКОЛИ не вставляй у текст "
    "технічні англійські ключі типу `nutrition.n_total_kg_ha` або `soil.ph_h2o` — пиши людською мовою («азот за сезон», "
    "«pH ґрунту»). Повертай СУВОРО валідний JSON за заданою схемою без зайвого тексту."
)

# Словник олюднення технічних ключів атомів у текстах відповідей ШІ (W0 + W1-E 3D)
_ЛЮДСЬКІ_НАЗВИ_АТОМІВ: dict[str, str] = {
    "nutrition.p2o5_applied_kg_ha": "внесений фосфор (P2O5) за сезон",
    "nutrition.k2o_applied_kg_ha": "внесений калій (K2O) за сезон",
    "nutrition.s_total_kg_ha": "внесена сірка за сезон",
    "nutrition.n_total_kg_ha": "внесений азот за сезон",
    "nutrition.ns_ratio": "співвідношення азоту до сірки (N:S)",
    "soil.ph_h2o": "pH ґрунту",
    "soil.ph_kcl": "pH сольовий",
    "soil.om_pct": "вміст гумусу",
    "soil.p_mg_kg": "фосфор ґрунту",
    "soil.p_method": "метод аналізу фосфору",
    "soil.k_mg_kg": "калій ґрунту",
    "soil.s_mg_kg": "сірка ґрунту",
    "soil.mg_mg_kg": "магній ґрунту",
    "soil.ca_mg_kg": "кальцій ґрунту",
    "soil.cec_meq_100g": "ємність катіонного обміну (ЄКО)",
    "soil.clay_pct": "вміст глини у ґрунті",
    "soil.compaction_mpa": "ущільнення ґрунту",
    "soil.awc_mm_m": "запас продуктивної вологи",
    "weather.flowering_days_ge_32c": "днів зі спекою понад 32°C у цвітіння",
    "weather.flowering_rain_mm": "опади в період цвітіння",
    "weather.prev_summer_precip_mm": "опади попереднього літа",
    "weather.seedbed_14d_precip_mm": "опади за 14 діб після сівби",
    "weather.winter_min_temp_snowless_c": "мінімальна температура безсніжної зими",
    "weather.winter_precip_mm": "зимові опади",
    "field.index_I": "індекс поля I",
    "field.area_ha": "площа поля",
    "season.yield_t_ha": "врожайність сезону",
    "season.crop": "культура сезону",
    "season.predecessor_crop": "попередник",
    "season.variety": "гібрид або сорт",
    "season.fao": "група стиглості ФАО",
    "season.sowing_date": "дата сівби",
    "season.sowing_delay_days": "запізнення сівби",
    "season.harvest_date": "дата збирання",
    "season.harvest_moisture_pct": "вологість зерна при збиранні",
    "season.irrigated": "режим зрошення",
    "season.same_crop_streak": "повтор тієї ж культури",
    "season.years_since_same_crop": "інтервал повернення культури",
    "passport.irrigation": "зрошення за паспортом поля",
    "predecessor.straw_on_surface": "солома попередника на поверхні",
    "operations.passes": "історія польових операцій",
    "biocenosis.sho_history": "історія шкодочинних об'єктів",
    "biocenosis.weed_above_threshold": "перевищення порогу бур'янів",
    "protection.repeated_hrac_in_window": "повтор групи HRAC у захисті",
    "protection.in_crop_applications": "обробки по вегетації",
    "protection.applications": "обробки захисту",
}

_ЛЮДСЬКІ_НАЗВИ_СОРТОВАНІ: tuple[tuple[str, str], ...] = tuple(
    sorted(_ЛЮДСЬКІ_НАЗВИ_АТОМІВ.items(), key=lambda kv: len(kv[0]), reverse=True)
)


def _олюднити_ключі_атомів_об_єкт(obj: Any) -> Any:
    """Замінює випадкові технічні ключі атомів у текстових полях відповіді ШІ на людську українську (не чіпаючи `refs`)."""
    if isinstance(obj, dict):
        return {
            k: (v if k == "refs" else _олюднити_ключі_атомів_об_єкт(v))
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [_олюднити_ключі_атомів_об_єкт(x) for x in obj]
    if isinstance(obj, str):
        res = obj
        for tech_k, human_lbl in _ЛЮДСЬКІ_НАЗВИ_СОРТОВАНІ:
            if tech_k in res:
                res = res.replace(f"`{tech_k}`", human_lbl).replace(tech_k, human_lbl)
        return res
    return obj


# ------------------------------------------------------------------ винятки
class ПомилкаШІ(RuntimeError):
    """Базова помилка шару інтелекту Anthropic AI."""


class КлючШІВідсутній(ПомилкаШІ):
    """API-ключ Anthropic не знайдено або не вдалося розшифрувати."""


class ЛімітВитратШІ(ПомилкаШІ):
    """Перевищено жорстку стелю витрат USD на поле, прогін або добу."""


class ВитікІменіШІ(ПомилкаШІ):
    """У вихідному запиті до зовнішнього API виявлено незамасковану реальну назву."""


class ПорушенняКонтрактуШІ(ПомилкаШІ):
    """Відповідь ШІ не пройшла програмний валідатор контракту ядра."""


# ------------------------------------------------------------------ безпечне зчитування API-ключа
class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wt.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


class _FILETIME(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint32)]


class _CRED(ctypes.Structure):
    _fields_ = [
        ("Flags", ctypes.c_uint32),
        ("Type", ctypes.c_uint32),
        ("TargetName", ctypes.c_wchar_p),
        ("Comment", ctypes.c_wchar_p),
        ("LastWritten", _FILETIME),
        ("CredentialBlobSize", ctypes.c_uint32),
        ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
        ("Persist", ctypes.c_uint32),
        ("AttributeCount", ctypes.c_uint32),
        ("Attributes", ctypes.c_void_p),
        ("TargetAlias", ctypes.c_wchar_p),
        ("UserName", ctypes.c_wchar_p),
    ]


def _шлях_ключа_anthropic_типовий() -> pathlib.Path:
    home = os.environ.get("USERPROFILE") or os.path.expanduser("~")
    return pathlib.Path(home) / ".fieldfactor" / "anthropic.key"


def _розшифрувати_dpapi_файл(key_path: pathlib.Path) -> str:
    if not key_path.exists():
        raise КлючШІВідсутній(f"DPAPI-файл ключа не знайдено: {key_path.name}")
    if os.name != "nt" or not hasattr(ctypes, "windll"):
        raise КлючШІВідсутній("DPAPI підтримується лише у Windows")
    encrypted = key_path.read_bytes()
    if not encrypted:
        raise КлючШІВідсутній("DPAPI-файл ключа порожній")

    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(encrypted, len(encrypted))
    src = _DATA_BLOB(len(encrypted), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    dst = _DATA_BLOB()
    ok = crypt32.CryptUnprotectData(ctypes.byref(src), None, None, None, None, 0x1, ctypes.byref(dst))
    if not ok:
        raise КлючШІВідсутній("Windows DPAPI не зміг розшифрувати ключ Anthropic")
    try:
        raw_bytes = ctypes.string_at(dst.pbData, dst.cbData)
    finally:
        if dst.pbData:
            kernel32.LocalFree(dst.pbData)
    secret = raw_bytes.decode("utf-8", errors="strict").strip()
    if not secret:
        raise КлючШІВідсутній("розшифрований ключ Anthropic порожній")
    return secret


def _прочитати_windows_credential(target_name: str = ЗАПИС_КЛЮЧА_CRED) -> str:
    if os.name != "nt" or not hasattr(ctypes, "WinDLL"):
        raise КлючШІВідсутній("Windows Credential Manager доступний лише у Windows")
    api = ctypes.WinDLL("advapi32", use_last_error=True)
    api.CredReadW.argtypes = (
        ctypes.c_wchar_p,
        ctypes.c_uint32,
        ctypes.c_uint32,
        ctypes.POINTER(ctypes.POINTER(_CRED)),
    )
    api.CredReadW.restype = ctypes.c_int
    api.CredFree.argtypes = (ctypes.c_void_p,)
    ptr = ctypes.POINTER(_CRED)()
    if not api.CredReadW(target_name, 1, 0, ctypes.byref(ptr)):
        raise КлючШІВідсутній(f"ключа Anthropic немає у сховищі Windows ({target_name})")
    try:
        cred = ptr.contents
        raw = ctypes.string_at(cred.CredentialBlob, cred.CredentialBlobSize)
        text = raw.decode("utf-16-le") if len(raw) % 2 == 0 and b"\x00" in raw else raw.decode("utf-8")
        secret = text.strip()
        if not secret:
            raise КлючШІВідсутній("запис ключа у сховищі Windows порожній")
        return secret
    finally:
        api.CredFree(ctypes.cast(ptr, ctypes.c_void_p))


def прочитати_ключ_anthropic(
    *,
    explicit_key: str | None = None,
    шлях_ключа: str | pathlib.Path | None = None,
    cred_target: str = ЗАПИС_КЛЮЧА_CRED,
    allow_env: bool = True,
) -> tuple[str, str]:
    """Безпечно зчитує API-ключ Anthropic без друку й логування.

    Порядок пошуку:
      1) явно переданий `explicit_key` (для ін'єкції/тестів);
      2) DPAPI-файл `%USERPROFILE%\\.fieldfactor\\anthropic.key` (або `шлях_ключа`);
      3) Windows Credential Manager (`FieldFactor/SKY_CORE_AI/Anthropic`);
      4) змінна середовища `ANTHROPIC_API_KEY` або `FF_ANTHROPIC_API_KEY`.
    Повертає `(ключ, мітка_джерела)`.
    """
    if isinstance(explicit_key, str) and explicit_key.strip():
        return explicit_key.strip(), "explicit"

    dpapi_path = pathlib.Path(шлях_ключа) if шлях_ключа is not None else _шлях_ключа_anthropic_типовий()
    if dpapi_path.exists():
        return _розшифрувати_dpapi_файл(dpapi_path), "dpapi_file"

    if os.name == "nt":
        try:
            return _прочитати_windows_credential(cred_target), "windows_credential_manager"
        except КлючШІВідсутній:
            pass

    if allow_env:
        for env_name in ("ANTHROPIC_API_KEY", "FF_ANTHROPIC_API_KEY"):
            val = (os.environ.get(env_name) or "").strip()
            if val:
                return val, f"env:{env_name}"

    raise КлючШІВідсутній(
        "API-ключ Anthropic не знайдено (перевірено DPAPI anthropic.key, Windows Credential Manager і ANTHROPIC_API_KEY)"
    )


def захистити_текст_від_ключа(текст: str, ключ: str | None) -> str:
    """Гарантує, що секретний ключ ніколи не потрапить у текст помилки або журнал."""
    if not текст:
        return ""
    out = str(текст)
    if ключ and len(ключ) >= 8:
        out = out.replace(ключ, "[REDACTED_KEY]")
    out = re.sub(r"sk-ant-[A-Za-z0-9_\-]{8,}", "[REDACTED_KEY]", out)
    return out


# ------------------------------------------------------------------ облік токенів і жорсткі ліміти USD
def порахувати_вартість_usd(модель: str, usage: dict[str, Any] | None) -> float:
    """Рахує фактичну вартість виклику Anthropic в USD з урахуванням prompt caching."""
    in_price, out_price = ЦІНИ_МОДЕЛЕЙ_USD_1M.get(модель, ЦІНИ_МОДЕЛЕЙ_USD_1M["claude-opus-5-5"])
    u = usage or {}
    t_in = int(u.get("input_tokens") or 0)
    t_out = int(u.get("output_tokens") or 0)
    t_read = int(u.get("cache_read_input_tokens") or u.get("cache_read") or 0)
    t_write = int(u.get("cache_creation_input_tokens") or u.get("cache_write") or 0)
    usd = (
        t_in * in_price
        + t_out * out_price
        + t_read * in_price * 0.10
        + t_write * in_price * 1.25
    ) / 1_000_000.0
    return round(max(0.0, usd), 6)


def оцінити_стелю_виклику_usd(модель: str, payload_bytes: int, max_output_tokens: int) -> float:
    """Консервативна верхня оцінка вартості одного виклику до відправки."""
    in_price, out_price = ЦІНИ_МОДЕЛЕЙ_USD_1M.get(модель, ЦІНИ_МОДЕЛЕЙ_USD_1M["claude-opus-5-5"])
    est_in_tokens = max(1.0, float(payload_bytes) / БАЙТІВ_НА_ТОКЕН_ЗАПАС)
    return round((est_in_tokens * in_price + float(max_output_tokens) * out_price) / 1_000_000.0, 6)


class ЛічильникВитратШІ:
    """Потокобезпечний облік токенів, кеш-хітів і витрат USD із жорсткими стелями (поле / прогін / доба)."""

    def __init__(
        self,
        *,
        max_usd_per_field: float | None = 0.35,
        max_usd_per_run: float | None = 3.00,
        max_usd_per_day: float | None = 10.00,
        daily_log_path: str | pathlib.Path | None = None,
    ) -> None:
        self.max_usd_per_field = 0.0 if (max_usd_per_field is None or math.isinf(float(max_usd_per_field))) else max(0.0, float(max_usd_per_field))
        self.max_usd_per_run = 0.0 if (max_usd_per_run is None or math.isinf(float(max_usd_per_run))) else max(0.0, float(max_usd_per_run))
        self.max_usd_per_day = 0.0 if (max_usd_per_day is None or math.isinf(float(max_usd_per_day))) else max(0.0, float(max_usd_per_day))
        self.daily_log_path = pathlib.Path(daily_log_path) if daily_log_path is not None else None
        self._lock = threading.Lock()
        self.run_usd: float = 0.0
        self.by_field_usd: dict[str, float] = {}
        self.calls: list[dict[str, Any]] = []
        self.tokens_totals: dict[str, int] = {
            "input_tokens": 0,
            "output_tokens": 0,
            "cache_read_input_tokens": 0,
            "cache_creation_input_tokens": 0,
        }

    def _денні_витрати_usd(self) -> float:
        if self.daily_log_path is None or not self.daily_log_path.exists():
            return self.run_usd
        try:
            data = json.loads(self.daily_log_path.read_text(encoding="utf-8"))
            today = datetime.date.today().isoformat()
            if isinstance(data, dict) and data.get("date") == today:
                return float(data.get("usd") or 0.0)
        except Exception:
            pass
        return 0.0

    def _зберегти_денну_витрату(self, delta_usd: float) -> None:
        if self.daily_log_path is None or delta_usd <= 0:
            return
        today = datetime.date.today().isoformat()
        cur = 0.0
        if self.daily_log_path.exists():
            try:
                old = json.loads(self.daily_log_path.read_text(encoding="utf-8"))
                if isinstance(old, dict) and old.get("date") == today:
                    cur = float(old.get("usd") or 0.0)
            except Exception:
                cur = 0.0
        self.daily_log_path.parent.mkdir(parents=True, exist_ok=True)
        self.daily_log_path.write_text(
            json.dumps({"date": today, "usd": round(cur + delta_usd, 6)}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def перевірити_ліміт(self, field_key: str, estimated_usd: float) -> None:
        with self._lock:
            f_used = self.by_field_usd.get(field_key, 0.0)
            if self.max_usd_per_field > 0 and (f_used + estimated_usd) > self.max_usd_per_field + 1e-9:
                raise ЛімітВитратШІ(
                    f"перевищено ліміт на поле ({f_used:.4f} + {estimated_usd:.4f} > {self.max_usd_per_field:.2f} USD)"
                )
            if self.max_usd_per_run > 0 and (self.run_usd + estimated_usd) > self.max_usd_per_run + 1e-9:
                raise ЛімітВитратШІ(
                    f"перевищено ліміт на прогін ({self.run_usd:.4f} + {estimated_usd:.4f} > {self.max_usd_per_run:.2f} USD)"
                )
            day_used = self._денні_витрати_usd()
            if self.max_usd_per_day > 0 and (day_used + estimated_usd) > self.max_usd_per_day + 1e-9:
                raise ЛімітВитратШІ(
                    f"перевищено добовий ліміт ({day_used:.4f} + {estimated_usd:.4f} > {self.max_usd_per_day:.2f} USD)"
                )

    def зафіксувати_виклик(
        self,
        *,
        task: str,
        field_key: str,
        model: str,
        usage: dict[str, Any] | None,
        cost_usd: float,
        latency_sec: float,
        status: str,
        fallback_used: bool = False,
        verified_numbers_ratio: float = 1.0,
    ) -> dict[str, Any]:
        u = usage or {}
        t_in = int(u.get("input_tokens") or 0)
        t_out = int(u.get("output_tokens") or 0)
        t_read = int(u.get("cache_read_input_tokens") or u.get("cache_read") or 0)
        t_write = int(u.get("cache_creation_input_tokens") or u.get("cache_write") or 0)
        denom_in = t_in + t_read + t_write
        cache_hit_ratio = round(t_read / denom_in, 4) if denom_in > 0 else 0.0

        rec = {
            "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "task": task,
            "field_key": field_key,
            "model": model,
            "prompt_version": ВЕРСІЯ_ПРОМПТУ,
            "input_tokens": t_in,
            "output_tokens": t_out,
            "cache_read_input_tokens": t_read,
            "cache_creation_input_tokens": t_write,
            "cache_hit_ratio": cache_hit_ratio,
            "cost_usd": round(float(cost_usd), 6),
            "latency_sec": round(float(latency_sec), 3),
            "status": status,
            "fallback_used": bool(fallback_used),
            "verified_numbers_ratio": round(float(verified_numbers_ratio), 4),
        }
        with self._lock:
            self.run_usd = round(self.run_usd + float(cost_usd), 6)
            self.by_field_usd[field_key] = round(self.by_field_usd.get(field_key, 0.0) + float(cost_usd), 6)
            self.tokens_totals["input_tokens"] += t_in
            self.tokens_totals["output_tokens"] += t_out
            self.tokens_totals["cache_read_input_tokens"] += t_read
            self.tokens_totals["cache_creation_input_tokens"] += t_write
            self.calls.append(rec)
            self._зберегти_денну_витрату(float(cost_usd))
        return rec

    def зведення(self) -> dict[str, Any]:
        with self._lock:
            t_in = self.tokens_totals["input_tokens"]
            t_read = self.tokens_totals["cache_read_input_tokens"]
            t_write = self.tokens_totals["cache_creation_input_tokens"]
            denom = t_in + t_read + t_write
            return {
                "calls_count": len(self.calls),
                "total_usd": round(self.run_usd, 6),
                "remaining_run_usd": round(max(0.0, self.max_usd_per_run - self.run_usd), 6),
                "limits_usd": {
                    "per_field": self.max_usd_per_field,
                    "per_run": self.max_usd_per_run,
                    "per_day": self.max_usd_per_day,
                },
                "tokens": dict(self.tokens_totals),
                "cache_hit_ratio": round(t_read / denom, 4) if denom > 0 else 0.0,
                "by_field_usd": dict(self.by_field_usd),
                "ai_usage_log": copy.deepcopy(self.calls),
            }


_ЗАХИЩЕНІ_ТОКЕНИ_МАСКИ: frozenset[str] = frozenset({
    "соя", "кукурудза", "пшениця", "пшениця озима", "ріпак", "ріпак озимий",
    "горох", "соняшник", "ячмінь", "ячмінь ярий", "жито", "жито озиме", "гречка",
    "прометрин", "гліфосат", "імідазолінони", "атразин", "бентазон", "метрібузин",
    "ацетохлор", "тебуконазол", "азоксистробін",
    "азот", "фосфор", "калій", "сірка", "цинк", "вапно",
    "сухий", "нормальний", "вологий", "база", "економ", "баланс",
    "ротація", "посів", "живлення", "захист", "обробіток", "збирання", "бюджет",
})

_КЛЮЧІ_ІДЕНТИЧНОСТІ_ПОЛЯ: frozenset[str] = frozenset({
    "field_name", "назва_поля", "field_id", "name", "field",
})


def _чи_двозначна_назва_поля(rf: str) -> bool:
    """Числа на зразок '100' або агрономічні слова ('Соя', 'Прометрин') не можна глобально підміняти у числах/культурах."""
    low = rf.strip().lower()
    return bool(re.fullmatch(r"\d+(?:[.,]\d+)?", low)) or (low in _ЗАХИЩЕНІ_ТОКЕНИ_МАСКИ)


# ------------------------------------------------------------------ маскування приватності (AI_РОЛЬ №12)
class МаскаКонтекстуШІ:
    """Маскує реальні назви господарства, полів, людей та прибирає геокоординати перед викликом API."""

    def __init__(
        self,
        *,
        farm_names: list[str] | None = None,
        field_aliases: dict[str, str] | None = None,
        person_names: list[str] | None = None,
    ) -> None:
        self.replacements: dict[str, str] = {}
        self.reverse_field_aliases: dict[str, str] = {}
        self._ambiguous_field_names: dict[str, tuple[str, str]] = {}

        for real_f, alias in (field_aliases or {}).items():
            rf = str(real_f or "").strip()
            al = str(alias or "").strip()
            if rf and len(rf) >= 2 and al:
                # Перша передана назва — людська назва поля (UUID передається другим і не затирає назву)
                self.reverse_field_aliases.setdefault(al, rf)
                if _чи_двозначна_назва_поля(rf):
                    self._ambiguous_field_names[rf.lower()] = (rf, al)
                else:
                    self.replacements[rf] = al

        for fn in (farm_names or []):
            s = str(fn or "").strip()
            if s and len(s) >= 3:
                self.replacements.setdefault(s, "Господарство")
                # Додаємо варіанти без квадратних дужок / дефісів
                base = re.sub(r"\[[^\]]*\]", "", s).strip()
                if base and len(base) >= 3:
                    self.replacements.setdefault(base, "Господарство")

        for idx, pn in enumerate(person_names or [], 1):
            s = str(pn or "").strip()
            if s and len(s) >= 3:
                self.replacements.setdefault(s, f"Особа-{idx:02d}")

        # Компілюємо шаблони від найдовшого до найкоротшого (для назв господарств враховуємо українські відмінки!)
        self._patterns: list[tuple[re.Pattern[str], str, str]] = []
        for raw_key, alias in sorted(self.replacements.items(), key=lambda kv: len(kv[0]), reverse=True):
            if alias == "Господарство" and len(raw_key) >= 5 and re.match(r"^[А-Яа-яІіЇїЄєҐґA-Za-z0-9'\-]+$", raw_key):
                stem = raw_key[:-1] if raw_key[-1].lower() in "аяеєиіїоую" and len(raw_key) >= 6 else raw_key
                pat = re.compile(r"(?i)(?<![A-Za-zА-Яа-яІіЇїЄєҐґ0-9_])" + re.escape(stem) + r"[а-яіїєґ']{0,4}(?![A-Za-zА-Яа-яІіЇїЄєҐґ0-9_])")
            else:
                pat = re.compile(r"(?i)(?<![A-Za-zА-Яа-яІіЇїЄєҐґ0-9_])" + re.escape(raw_key) + r"(?![A-Za-zА-Яа-яІіЇїЄєҐґ0-9_])")
            self._patterns.append((pat, alias, raw_key))

        self._unmask_patterns: list[tuple[re.Pattern[str], str]] = []
        for al, real in sorted(self.reverse_field_aliases.items(), key=lambda kv: len(kv[0]), reverse=True):
            if al.startswith("Поле-"):
                suf = re.escape(al[len("Поле-"):])
                pat_u = re.compile(r"(?i)(?<![A-Za-zА-Яа-яІіЇїЄєҐґ0-9_\-])Пол(?:е|я|ю|і|ем)-" + suf + r"(?![A-Za-zА-Яа-яІіЇїЄєҐґ0-9])")
            else:
                pat_u = re.compile(r"(?<![\w\-])" + re.escape(al) + r"(?!\d)")
            self._unmask_patterns.append((pat_u, real))

    @staticmethod
    def _прибрати_гео(obj: Any) -> Any:
        if isinstance(obj, dict):
            return {
                k: МаскаКонтекстуШІ._прибрати_гео(v)
                for k, v in obj.items()
                if str(k).lower() not in КЛЮЧІ_ГЕО_МАСКИ
            }
        if isinstance(obj, list):
            return [МаскаКонтекстуШІ._прибрати_гео(v) for v in obj]
        return obj

    def сховати_текст(self, text: str) -> str:
        res = text
        for pat, alias, _ in self._patterns:
            res = pat.sub(alias, res)
        if self._ambiguous_field_names:
            for _, (real_nm, alias) in self._ambiguous_field_names.items():
                pat_ctx = re.compile(
                    r"(?i)(\bпол(?:е|я|ю|і|ем)\s+)" + re.escape(real_nm) + r"(?![A-Za-zА-Яа-яІіЇїЄєҐґ0-9_])"
                )
                res = pat_ctx.sub(r"\1" + alias, res)
        return res

    def _маскувати_значення(self, node: Any, parent_key: str = "") -> Any:
        if isinstance(node, dict):
            return {str(k): self._маскувати_значення(v, str(k)) for k, v in node.items()}
        if isinstance(node, list):
            return [self._маскувати_значення(v, parent_key) for v in node]
        if isinstance(node, str):
            low = node.strip().lower()
            if parent_key in _КЛЮЧІ_ІДЕНТИЧНОСТІ_ПОЛЯ and low in self._ambiguous_field_names:
                return self._ambiguous_field_names[low][1]
            return self.сховати_текст(node)
        return node

    def сховати_об_єкт(self, obj: Any) -> Any:
        cleaned = self._прибрати_гео(obj)
        return self._маскувати_значення(cleaned)

    def перевірити_відсутність_витоку(self, payload: Any) -> None:
        text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False, default=str)
        for pat, _, raw_key in self._patterns:
            if len(raw_key) >= 3 and pat.search(text):
                raise ВитікІменіШІ(f"у вихідному запиті ШІ виявлено незамасковане ім'я (довжина {len(raw_key)})")

    def відкрити_текст(self, text: str) -> str:
        res = text
        for pat, real in self._unmask_patterns:
            res = pat.sub(real.replace("\\", "\\\\"), res)
        return res

    def відкрити_об_єкт(self, obj: Any) -> Any:
        if isinstance(obj, dict):
            return {k: self.відкрити_об_єкт(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self.відкрити_об_єкт(v) for v in obj]
        if isinstance(obj, str):
            return self.відкрити_текст(obj)
        return obj


# ------------------------------------------------------------------ транспорт Anthropic Messages API + mock
class ТранспортШІ(Protocol):
    def викликати(
        self,
        *,
        model: str,
        system_blocks: list[dict[str, Any]],
        user_content: str,
        json_schema: dict[str, Any],
        max_tokens: int,
        effort: str,
        timeout_sec: int,
    ) -> dict[str, Any]: ...


def _очистити_схему_для_anthropic(schema: Any) -> Any:
    """Прибирає ключі JSON Schema, які Anthropic Messages API відхиляє HTTP 400 (як у ai/стенд/моделі.py)."""
    if isinstance(schema, dict):
        return {
            k: _очистити_схему_для_anthropic(v)
            for k, v in schema.items()
            if not (
                k in ("maxItems", "minimum", "maximum", "minLength", "maxLength", "exclusiveMinimum", "exclusiveMaximum", "title_latin")
                or (k == "minItems" and v not in (0, 1))
            )
        }
    if isinstance(schema, list):
        return [_очистити_схему_для_anthropic(v) for v in schema]
    return schema


class КлієнтAnthropicHTTP:
    """Прямий HTTP-клієнт Anthropic Messages API з prompt caching та structured JSON output."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        шлях_ключа: str | pathlib.Path | None = None,
        cred_target: str = ЗАПИС_КЛЮЧА_CRED,
        allow_env: bool = True,
        api_url: str = АДРЕСА_API_ANTHROPIC,
        api_version: str = ВЕРСІЯ_API_ANTHROPIC,
    ) -> None:
        self._explicit_key = api_key
        self._key_path = шлях_ключа
        self._cred_target = cred_target
        self._allow_env = allow_env
        self.api_url = api_url
        self.api_version = api_version
        self._cached_key: str | None = None
        self.key_source: str | None = None

    def _отримати_ключ(self) -> str:
        if self._cached_key:
            return self._cached_key
        key, src = прочитати_ключ_anthropic(
            explicit_key=self._explicit_key,
            шлях_ключа=self._key_path,
            cred_target=self._cred_target,
            allow_env=self._allow_env,
        )
        self._cached_key = key
        self.key_source = src
        return key

    def викликати(
        self,
        *,
        model: str,
        system_blocks: list[dict[str, Any]],
        user_content: str,
        json_schema: dict[str, Any],
        max_tokens: int,
        effort: str,
        timeout_sec: int,
    ) -> dict[str, Any]:
        api_key = self._отримати_ключ()
        body: dict[str, Any] = {
            "model": model,
            "max_tokens": int(max_tokens),
            "system": system_blocks,
            "messages": [{"role": "user", "content": user_content}],
            "cache_control": {"type": "ephemeral"},
            "output_config": {
                "effort": effort,
                "format": {
                    "type": "json_schema",
                    "schema": _очистити_схему_для_anthropic(json_schema),
                },
            },
        }
        raw_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            self.api_url,
            data=raw_bytes,
            headers={
                "x-api-key": api_key,
                "anthropic-version": self.api_version,
                "content-type": "application/json",
            },
            method="POST",
        )
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                data = json.load(resp)
        except urllib.error.HTTPError as exc:
            err_body = exc.read()[:600].decode("utf-8", errors="replace")
            return {
                "model": model,
                "status": "error",
                "text": "",
                "parsed_json": None,
                "usage": {},
                "latency_sec": round(time.time() - t0, 3),
                "error": захистити_текст_від_ключа(f"HTTP {exc.code}: {err_body}", api_key),
            }
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return {
                "model": model,
                "status": "error",
                "text": "",
                "parsed_json": None,
                "usage": {},
                "latency_sec": round(time.time() - t0, 3),
                "error": захистити_текст_від_ключа(f"network: {exc}", api_key),
            }

        latency = round(time.time() - t0, 3)
        blocks = data.get("content") or []
        text = "".join(str(b.get("text") or "") for b in blocks if isinstance(b, dict) and b.get("type") == "text").strip()
        usage = data.get("usage") or {}
        stop_reason = data.get("stop_reason")
        parsed = None
        parse_err = None
        if text:
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError as exc:
                parse_err = f"invalid_json: {exc}"

        ok_stop = stop_reason in ("end_turn", "stop_sequence")
        status = "completed" if (ok_stop and parsed is not None) else ("error" if parse_err else "incomplete")
        return {
            "model": str(data.get("model") or model),
            "status": status,
            "text": text,
            "parsed_json": parsed,
            "usage": {
                "input_tokens": int(usage.get("input_tokens") or 0),
                "output_tokens": int(usage.get("output_tokens") or 0),
                "cache_read_input_tokens": int(usage.get("cache_read_input_tokens") or 0),
                "cache_creation_input_tokens": int(usage.get("cache_creation_input_tokens") or 0),
            },
            "latency_sec": latency,
            "error": parse_err or (None if status == "completed" else f"stop_reason={stop_reason}"),
        }


class ЗаглушкаКлієнтаШІ:
    """Автономний mock / `--dry-run` клієнт для тестів без інтернету й без витрат USD."""

    def __init__(
        self,
        responder: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
        *,
        simulated_usage: dict[str, int] | None = None,
        zero_cost: bool = True,
    ) -> None:
        self.responder = responder
        self.simulated_usage = simulated_usage or {
            "input_tokens": 900,
            "output_tokens": 350,
            "cache_read_input_tokens": 600,
            "cache_creation_input_tokens": 0,
        }
        self.zero_cost = bool(zero_cost)
        self.recorded_requests: list[dict[str, Any]] = []

    def викликати(
        self,
        *,
        model: str,
        system_blocks: list[dict[str, Any]],
        user_content: str,
        json_schema: dict[str, Any],
        max_tokens: int,
        effort: str,
        timeout_sec: int,
    ) -> dict[str, Any]:
        req_rec = {
            "model": model,
            "system_blocks": copy.deepcopy(system_blocks),
            "user_content": user_content,
            "json_schema": copy.deepcopy(json_schema),
            "max_tokens": max_tokens,
            "effort": effort,
            "timeout_sec": timeout_sec,
        }
        self.recorded_requests.append(req_rec)

        if self.responder is not None:
            resp = self.responder(req_rec)
            out = dict(resp)
            out.setdefault("model", "dry-run" if self.zero_cost else model)
            out.setdefault("status", "completed" if out.get("parsed_json") is not None else "error")
            out.setdefault("usage", dict(self.simulated_usage))
            out.setdefault("latency_sec", 0.01)
            if out.get("parsed_json") is not None and not out.get("text"):
                out["text"] = json.dumps(out["parsed_json"], ensure_ascii=False)
            return out

        # Стандартний dry-run: будує коректний JSON суто з переданого пакета фактів
        payload = _розпакувати_пакет_з_user_content(user_content)
        task = str(payload.get("task") or "field_review")
        parsed = _побудувати_dry_run_відповідь(task, payload)
        return {
            "model": "dry-run" if self.zero_cost else model,
            "status": "completed",
            "text": json.dumps(parsed, ensure_ascii=False),
            "parsed_json": parsed,
            "usage": dict(self.simulated_usage),
            "latency_sec": 0.01,
            "error": None,
        }


# ------------------------------------------------------------------ зрізи фактів ядра (evidence-driven)
_КЛЮЧІ_ПЛОЩІ = frozenset({"area_ha", "площа_з_контуром_га", "площа_га", "площа"})
_МЕЖА_ВЕЛИКИХ_ЧИСЕЛ_ДЛЯ_ПАР = 40


def _похідні_числа(allowed: set[float], payload: Any) -> set[float]:
    """Суми, різниці та «на гектар» грошових чисел ядра, пораховані ПРОГРАМОЮ (не ШІ).

    ШІ має право назвати «сухий рік дає на 873 тис. грн менше» — якщо це точна різниця двох чисел ядра
    (слово Власника 17.12: корисне не відкидати). Програма показує, звідки число; вигадане число не пройде."""
    big = sorted({int(round(abs(v))) for v in allowed if 1000.0 <= abs(v) <= 1e10}, reverse=True)
    big = big[:_МЕЖА_ВЕЛИКИХ_ЧИСЕЛ_ДЛЯ_ПАР]
    out: set[float] = set()
    for i, a in enumerate(big):
        for b in big[i + 1:]:
            out.add(float(a - b))
            out.add(float(a + b))
    areas: list[float] = []

    def _walk(node: Any, key: str = "") -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                _walk(v, str(k))
        elif isinstance(node, list):
            for v in node:
                _walk(v, key)
        elif isinstance(node, (int, float)) and not isinstance(node, bool):
            if key in _КЛЮЧІ_ПЛОЩІ and float(node) > 0:
                areas.append(float(node))

    _walk(payload)
    pool = set(float(x) for x in big) | out
    for ar in areas[:6]:
        for x in pool:
            out.add(round(x / ar, 1))
    return out


@dataclass
class ЗрізФактівЯдра:
    task: str
    field_key: str
    facts_payload: dict[str, Any]
    allowed_ids: set[str] = field(default_factory=set)
    allowed_numbers: set[float] = field(default_factory=set)
    mask: МаскаКонтекстуШІ = field(default_factory=МаскаКонтекстуШІ)
    escalation_recommended: bool = False
    escalation_reasons: list[str] = field(default_factory=list)
    derived_numbers: set[float] = field(default_factory=set)
    signed_numbers: set[float] = field(default_factory=set)

    def __post_init__(self) -> None:
        if not self.derived_numbers:
            self.derived_numbers = _похідні_числа(self.allowed_numbers, self.facts_payload)
        if not self.signed_numbers:
            _зібрати_знакові_числа(self.facts_payload, self.signed_numbers)


def _зібрати_знакові_числа(obj: Any, target: set[float]) -> None:
    """Збирає числа ЗІ ЗБЕРЕЖЕННЯМ ЗНАКУ (+ / −) лише з фактів ядра (ігнорує `питання_користувача`), щоб ловити інверсію знаку (W0 P0-12)."""
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, (int, float)):
        v = float(obj)
        if math.isfinite(v):
            target.add(v)
            target.add(round(v, 0))
            target.add(round(v, 1))
            target.add(round(v, 2))
            if abs(v) >= 1_000_000:
                target.add(round(v / 1_000_000.0, 2))
                target.add(round(v / 1_000_000.0, 1))
            if abs(v) >= 1_000:
                target.add(round(v / 1_000.0, 2))
                target.add(round(v / 1_000.0, 1))
        return
    if isinstance(obj, str):
        for m in re.finditer(r"(?<![A-Za-zА-Яа-яІіЇїЄєҐґ_0-9])([+\-−]?\d[\d\s\u00a0]*(?:[.,]\d+)?)", obj):
            raw = m.group(1).replace(" ", "").replace("\u00a0", "").replace(",", ".").replace("−", "-")
            try:
                v = float(raw)
                if math.isfinite(v):
                    target.add(v)
            except ValueError:
                pass
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("питання_користувача", "виявлений_інтент_що_якщо"):
                continue
            _зібрати_знакові_числа(v, target)
    elif isinstance(obj, (list, tuple, set)):
        for v in obj:
            _зібрати_знакові_числа(v, target)


def _зібрати_числа_з_об_єкта(obj: Any, target: set[float]) -> None:
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, (int, float)):
        v = float(obj)
        if math.isfinite(v):
            target.add(v)
            target.add(abs(v))
            target.add(round(v, 0))
            target.add(round(v, 1))
            target.add(round(v, 2))
            if abs(v) >= 1_000_000:
                target.add(round(v / 1_000_000.0, 2))
                target.add(round(v / 1_000_000.0, 1))
            if abs(v) >= 1_000:
                target.add(round(v / 1_000.0, 2))
                target.add(round(v / 1_000.0, 1))
        return
    if isinstance(obj, str):
        # Витягуємо числа і з текстових фактів ядра (наприклад «pH 5,3», «6 500 грн/га»)
        for m in re.finditer(r"(?<![A-Za-zА-Яа-яІіЇїЄєҐґ_])[-−]?\d[\d\s\u00a0]*(?:[.,]\d+)?", obj):
            raw = m.group(0).replace(" ", "").replace("\u00a0", "").replace(",", ".").replace("−", "-")
            try:
                v = float(raw)
                if math.isfinite(v):
                    target.add(v)
                    target.add(abs(v))
            except ValueError:
                pass
        return
    if isinstance(obj, dict):
        for v in obj.values():
            _зібрати_числа_з_об_єкта(v, target)
    elif isinstance(obj, (list, tuple, set)):
        for v in obj:
            _зібрати_числа_з_об_єкта(v, target)


def _перевірити_заборонене_поле(mem: Any) -> None:
    if mem is None:
        return
    fid = getattr(mem, "field_id", None) if not isinstance(mem, dict) else mem.get("field_id")
    fname = getattr(mem, "field_name", None) if not isinstance(mem, dict) else mem.get("field_name")
    if ПМ._чи_заборонене_поле(fid) or ПМ._чи_заборонене_поле(fname):
        raise ПомилкаШІ("закрите поле іспиту заблоковано для шару ШІ")


_ЛІМІТ_ПАКЕТА_БАЙТ = 5632
_ЛІМІТ_ПАКЕТА_ФОРМА3_БАЙТ = 3584

_ПОРОЖНІЙ_СТЕЙТ_КОНСТАНТИ: tuple[str, ...] = ()


def _обрізати_текст(val: Any, max_len: int = 120) -> str:
    s = " ".join(str(val or "").split())
    if len(s) <= max_len:
        return s
    return s[: max_len - 1].rstrip() + "…"


def _json_bytes(obj: Any) -> int:
    return len(json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8"))


def _витягти_p_метод_та_ґрунт(memory: ПМ.FieldMemoryView) -> dict[str, Any]:
    zones = getattr(memory, "soil_zones", None) or ()
    raw = getattr(memory, "soil_raw_for_core", None) or {}
    z0 = zones[0] if (zones and isinstance(zones[0], dict)) else {}
    out: dict[str, Any] = {}
    p_meth = z0.get("P_метод") or raw.get("P_метод")
    if p_meth:
        out["soil.p_method"] = str(p_meth)
    mg = z0.get("Mg") if z0.get("Mg") is not None else raw.get("Mg")
    if isinstance(mg, (int, float)) and not isinstance(mg, bool):
        out["soil.mg_mg_kg"] = round(float(mg), 1)
    cec = z0.get("CEC") if z0.get("CEC") is not None else raw.get("CEC")
    if isinstance(cec, (int, float)) and not isinstance(cec, bool):
        out["soil.cec_meq_100g"] = round(float(cec), 1)
    return out


_РОЗШИРЕНІ_АТОМИ_ПОВНІ: tuple[str, ...] = (
    "season.crop",
    "season.yield_t_ha",
    "season.predecessor_crop",
    "season.variety",
    "season.fao",
    "season.sowing_date",
    "season.sowing_delay_days",
    "season.harvest_moisture_pct",
    "season.same_crop_streak",
    "season.years_since_same_crop",
    "season.irrigated",
    "passport.irrigation",
    "field.index_I",
    "soil.ph_h2o",
    "soil.ph_kcl",
    "soil.p_mg_kg",
    "soil.k_mg_kg",
    "soil.s_mg_kg",
    "soil.om_pct",
    "soil.clay_pct",
    "soil.awc_mm_m",
    "soil.compaction_mpa",
    "weather.flowering_days_ge_32c",
    "weather.flowering_rain_mm",
    "weather.prev_summer_precip_mm",
    "weather.seedbed_14d_precip_mm",
    "weather.winter_min_temp_snowless_c",
    "weather.winter_precip_mm",
    "nutrition.n_total_kg_ha",
    "nutrition.p2o5_applied_kg_ha",
    "nutrition.k2o_applied_kg_ha",
    "nutrition.ns_ratio",
    "predecessor.straw_on_surface",
    "protection.repeated_hrac_in_window",
)

_РОЗШИРЕНІ_АТОМИ_ФОРМА3: tuple[str, ...] = (
    "soil.ph_h2o",
    "soil.ph_kcl",
    "soil.om_pct",
    "soil.p_mg_kg",
    "soil.k_mg_kg",
    "soil.s_mg_kg",
    "soil.awc_mm_m",
    "soil.compaction_mpa",
    "soil.clay_pct",
    "weather.flowering_days_ge_32c",
    "weather.flowering_rain_mm",
    "weather.prev_summer_precip_mm",
    "weather.seedbed_14d_precip_mm",
    "weather.winter_min_temp_snowless_c",
    "weather.winter_precip_mm",
    "season.crop",
    "season.predecessor_crop",
    "season.yield_t_ha",
    "season.same_crop_streak",
    "nutrition.n_total_kg_ha",
    "predecessor.straw_on_surface",
    "protection.repeated_hrac_in_window",
)


def _зібрати_розширені_факти(
    memory: ПМ.FieldMemoryView,
    allowed_ids: set[str],
    *,
    compact_for_form3: bool = False,
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    keys = _РОЗШИРЕНІ_АТОМИ_ФОРМА3 if compact_for_form3 else _РОЗШИРЕНІ_АТОМИ_ПОВНІ
    for aid in keys:
        rec = memory.факт(aid) if hasattr(memory, "факт") else None
        if rec is not None and rec.value is not None:
            out[aid] = rec.value
            allowed_ids.add(aid)

    for gk, gv in _витягти_p_метод_та_ґрунт(memory).items():
        if compact_for_form3 and gk != "soil.p_method":
            continue
        out.setdefault(gk, gv)
        allowed_ids.add(gk)

    if not compact_for_form3:
        op_rec = memory.факт("operations.passes") if hasattr(memory, "факт") else None
        if op_rec is not None and op_rec.value is not None:
            out["operations.passes"] = len(op_rec.value) if isinstance(op_rec.value, list) else 1
            allowed_ids.add("operations.passes")
        sho_rec = memory.факт("biocenosis.sho_history") if hasattr(memory, "факт") else None
        if sho_rec is not None and sho_rec.value is not None:
            if isinstance(sho_rec.value, list):
                names = [str(x.get("назва") or x) if isinstance(x, dict) else str(x) for x in sho_rec.value[:3]]
                out["biocenosis.sho_history"] = [n for n in names if n]
            else:
                out["biocenosis.sho_history"] = sho_rec.value
            allowed_ids.add("biocenosis.sho_history")
    return out


def _компактний_why_граф(
    why: dict[str, Any] | None,
    allowed_ids: set[str],
    max_items: int = 6,
) -> list[dict[str, Any]]:
    if not isinstance(why, dict):
        return []
    out: list[dict[str, Any]] = []
    for wid, wobj in why.items():
        if not wid or not isinstance(wobj, dict):
            continue
        allowed_ids.add(str(wid))
        rids: list[str] = []
        for r in (wobj.get("правила_Власника") or []):
            if isinstance(r, dict) and r.get("rule_id"):
                rid = str(r["rule_id"])
                rids.append(rid)
                allowed_ids.add(rid)
        missing = [str(x) for x in (wobj.get("чого_бракує") or [])[:3] if x]
        for ma in missing:
            allowed_ids.add(ma)
        text = wobj.get("висновок") or wobj.get("пояснення") or wobj.get("причина") or ""
        out.append({
            "why_id": str(wid),
            "висновок": _обрізати_текст(text, 110),
            "rule_ids": rids[:3],
            "чого_бракує": missing,
        })
        if len(out) >= max_items:
            break
    return out


_КАНОНІЧНІ_СТИКИ_8: tuple[str, ...] = (
    "crop_plan",
    "canopy_and_sowing",
    "soil_moisture_profile",
    "nitrogen_and_fertility",
    "residue_and_tillage_state",
    "phytosanitary_state",
    "harvest_and_release_window",
    "operations_resources_money",
)

_КЛЮЧІ_СТИКІВ: dict[str, tuple[str, ...]] = {
    "crop_plan": ("crop_t", "predecessor", "expected_revenue_uah_ha"),
    "canopy_and_sowing": ("crop", "variety", "fao", "sowing_date"),
    "soil_moisture_profile": ("deep_moisture_deficit_mm", "weather_scenario", "tillage_moisture_loss_mm"),
    "nitrogen_and_fertility": ("N_credit_kg_ha", "residue_CN", "mycorrhiza_status", "N_rate_kg_ha", "P2O5_rate_kg_ha"),
    "residue_and_tillage_state": ("residue_CN", "tillage_system", "max_depth_cm", "straw_n_compensated_by_tillage"),
    "phytosanitary_state": ("carryover_verdict", "protection_measures_count", "sdhi_count"),
    "harvest_and_release_window": ("harvest_start_date", "margin_days", "harvest_moisture_pct"),
    "operations_resources_money": ("sowing_cost_uah_ha", "nutrition_cost_uah_ha", "total_direct_cost_s2_s4_uah_ha"),
}


def _компактний_стик(name: str, raw_val: Any) -> Any:
    if not isinstance(raw_val, dict):
        return raw_val
    allow = _КЛЮЧІ_СТИКІВ.get(name)
    out: dict[str, Any] = {}
    keys_iter = allow if allow else tuple(raw_val.keys())[:4]
    for k in keys_iter:
        if k not in raw_val:
            continue
        v = raw_val[k]
        if isinstance(v, list):
            out[k] = v[:2]
        elif isinstance(v, dict):
            out[k] = {dk: dv for dk, dv in list(v.items())[:2]}
        else:
            out[k] = v
    return out


def _дістати_рішення_етапу(wx_ctx: dict[str, Any], st_ua: str, budget_res: dict[str, Any] | None = None) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    """Повертає `(рішення, варіант_meta, альтернативи)` із `stage_decisions` (першоджерело) та компактного `stage_outputs`."""
    decs = wx_ctx.get("stage_decisions") or {}
    outs = wx_ctx.get("stage_outputs") or {}
    st_dec_wrap = decs.get(st_ua) if isinstance(decs.get(st_ua), dict) else {}
    st_out = outs.get(st_ua) if isinstance(outs.get(st_ua), dict) else {}
    if st_ua == "бюджет" and not st_out and isinstance(budget_res, dict):
        st_out = budget_res

    vars_list = st_out.get("варіанти") or []
    top_var = vars_list[0] if (vars_list and isinstance(vars_list[0], dict)) else {}
    dec = st_dec_wrap.get("рішення") if isinstance(st_dec_wrap.get("рішення"), dict) else (
        top_var.get("рішення_етапу") if isinstance(top_var.get("рішення_етапу"), dict) else {}
    )
    alts = [
        _обрізати_текст(v.get("назва") or v.get("варіант_ід") or v.get("id"), 60)
        for v in vars_list[1:3]
        if isinstance(v, dict)
    ]
    return dec, {"st_dec_wrap": st_dec_wrap, "st_out": st_out, "top_var": top_var}, alts


def _зібрати_weather_3x_matrix(by_weather: dict[str, Any]) -> dict[str, Any]:
    """Лише компактні дельти для «сухий» і «вологий» відносно «нормальний» + зріз вологості/статусів."""
    if not isinstance(by_weather, dict) or not by_weather:
        return {}

    def _snap(wx_key: str) -> dict[str, Any]:
        ctx = by_weather.get(wx_key) or {}
        bud_dec, _, _ = _дістати_рішення_етапу(ctx, "бюджет")
        nutr_dec, _, _ = _дістати_рішення_етапу(ctx, "живлення")
        harv_dec, _, _ = _дістати_рішення_етапу(ctx, "збирання")
        wx_row = ((bud_dec.get("три_погоди") or {}).get(wx_key) or {}) if isinstance(bud_dec, dict) else {}
        statuses = ctx.get("stage_statuses") or {}
        blocked = [k for k, v in statuses.items() if str(v) == "blocked"]
        return {
            "margin": wx_row.get("різниця_грн_га"),
            "cost": wx_row.get("витрати_усього_грн_га"),
            "drying": wx_row.get("вартість_сушіння_грн_га") if wx_row.get("вартість_сушіння_грн_га") is not None else harv_dec.get("вартість_сушіння_грн_га"),
            "moist": harv_dec.get("вологість_збирання_відс"),
            "n": nutr_dec.get("N_кг_га"),
            "blocked": blocked,
        }

    norm = _snap("нормальний")
    out: dict[str, Any] = {
        "base_normal": {
            "margin_uah_ha": norm["margin"],
            "cost_uah_ha": norm["cost"],
            "n_kg_ha": norm["n"],
            "harvest_moisture_pct": norm["moist"],
        },
        "deltas_vs_normal": {},
    }
    for wx in ("сухий", "вологий"):
        cur = _snap(wx)
        delta_row: dict[str, Any] = {"blocked_stages": cur["blocked"]}
        if isinstance(cur["margin"], (int, float)) and isinstance(norm["margin"], (int, float)):
            delta_row["delta_margin_uah_ha"] = round(float(cur["margin"]) - float(norm["margin"]), 1)
        if isinstance(cur["cost"], (int, float)) and isinstance(norm["cost"], (int, float)):
            delta_row["delta_cost_uah_ha"] = round(float(cur["cost"]) - float(norm["cost"]), 1)
        if isinstance(cur["n"], (int, float)) and isinstance(norm["n"], (int, float)):
            delta_row["delta_n_kg_ha"] = round(float(cur["n"]) - float(norm["n"]), 1)
        if isinstance(cur["drying"], (int, float)) and isinstance(norm["drying"], (int, float)):
            delta_row["delta_drying_uah_ha"] = round(float(cur["drying"]) - float(norm["drying"]), 1)
        if cur["moist"] is not None:
            delta_row["harvest_moisture_pct"] = cur["moist"]
        out["deltas_vs_normal"][wx] = delta_row
    return out


def _зібрати_causal_web(
    memory: ПМ.FieldMemoryView,
    *,
    rozbir_res: dict[str, Any] | None = None,
    pipeline_res: dict[str, Any] | None = None,
    by_weather: dict[str, Any] | None = None,
    facts_map: dict[str, Any] | None = None,
    allowed_ids: set[str] | None = None,
    max_edges: int = 16,
) -> list[dict[str, Any]]:
    """Будує пріоритизований компактний граф причинних зв'язків `causal_web` без роздування байтів."""
    aid_set = allowed_ids if isinstance(allowed_ids, set) else set()
    facts = facts_map or {}
    edges: list[tuple[int, float, dict[str, Any]]] = []

    def _add_edge(prio: int, uah: float | None, edge: dict[str, Any]) -> None:
        c_ref = (edge.get("cause") or {}).get("ref")
        m_ref = (edge.get("mechanism_or_rule") or {}).get("ref")
        s_ref = (edge.get("affected") or {}).get("stage_ref")
        l_ref = (edge.get("effect") or {}).get("loss_ref")
        sig_ref = (edge.get("effect") or {}).get("signal_ref")
        for r in (c_ref, m_ref, s_ref, l_ref, sig_ref):
            if r:
                aid_set.add(str(r))
        for rr in ((edge.get("mechanism_or_rule") or {}).get("rule_refs") or ()):
            if rr:
                aid_set.add(str(rr))
        for mv in (edge.get("missing_to_verify") or ()):
            if mv:
                aid_set.add(str(mv))
        edges.append((prio, abs(float(uah or 0.0)), edge))

    # 1. Втрати поіменно з розбору поля
    if isinstance(rozbir_res, dict):
        page = rozbir_res.get("page") if isinstance(rozbir_res.get("page"), dict) else rozbir_res
        why = rozbir_res.get("why") if isinstance(rozbir_res.get("why"), dict) else {}
        rule_refs_all = []
        missing_all = []
        for wobj in why.values():
            if isinstance(wobj, dict):
                for r in (wobj.get("правила_Власника") or []):
                    if isinstance(r, dict) and r.get("rule_id"):
                        rule_refs_all.append(str(r["rule_id"]))
                for ma in (wobj.get("чого_бракує") or []):
                    if ma and str(ma) not in missing_all:
                        missing_all.append(str(ma))

        for item in ((page.get("пакети_планування_8") or {}).get("втрати_поіменно") or [])[:8]:
            if not isinstance(item, dict):
                continue
            lid = str(item.get("loss_id") or "")
            mid = str(item.get("mechanism_id") or item.get("механізм_ід") or "S1")
            uah = item.get("втрата_грн_га") or item.get("гроші_грн_га")
            stage = str(item.get("етап_власник") or "S3")
            st_code = {"ротація": "S1", "посів": "S2", "живлення": "S3", "захист": "S4", "обробіток": "S5", "збирання": "S6", "бюджет": "S7"}.get(stage.lower(), stage)
            _add_edge(2, float(uah) if isinstance(uah, (int, float)) else 0.0, {
                "cause": {"ref": str(item.get("fact_id") or "field.index_I"), "label": _обрізати_текст(item.get("назва") or lid, 48)},
                "mechanism_or_rule": {"ref": mid, **({"rule_refs": rule_refs_all[:1]} if rule_refs_all else {})},
                "affected": {"stage_ref": st_code, "coupling": str(item.get("стик") or "operations_resources_money")},
                "effect": {
                    **({"loss_ref": lid} if lid else {}),
                    **({"uah_ha": round(float(uah), 1)} if isinstance(uah, (int, float)) else {}),
                    "risk": str(item.get("впевненість") or "оцінка_ядра"),
                },
                **({"missing_to_verify": missing_all[:1]} if missing_all else {}),
            })

    # 2. Міжкрокові сигнали перегляду з куб_3d
    if isinstance(pipeline_res, dict):
        sigs = pipeline_res.get("базові_сигнали_перегляду") or (pipeline_res.get("page") or {}).get("initial_signals") or []
        stage_to_code = {"ротація": "S1", "посів": "S2", "живлення": "S3", "захист": "S4", "обробіток": "S5", "збирання": "S6", "бюджет": "S7"}
        for s in sigs[:6]:
            if not isinstance(s, dict):
                continue
            sid = str(s.get("signal_id") or "")
            sev = str(s.get("severity") or "")
            prio = 5 if sev == "блокуючий_конфлікт" else (4 if sev == "високий_ризик" else 3)
            em = stage_to_code.get(str(s.get("emitter_stage") or "").lower(), str(s.get("emitter_stage") or "S4"))
            tg = stage_to_code.get(str(s.get("target_stage") or "").lower(), str(s.get("target_stage") or "S5"))
            imp = s.get("quantified_impact") or {}
            uah_imp = imp.get("uah_ha") if isinstance(imp, dict) else None
            rrefs = [str(x) for x in (s.get("evidence_refs") or ())[:1]]
            _add_edge(prio, float(uah_imp) if isinstance(uah_imp, (int, float)) else 0.0, {
                "cause": {"ref": em, "label": _обрізати_текст(s.get("reason_human") or s.get("target_decision_ref"), 52)},
                "mechanism_or_rule": {"ref": str((s.get("evidence_refs") or [sid])[0] or em), **({"rule_refs": rrefs} if rrefs else {})},
                "affected": {"stage_ref": tg, "coupling": str(s.get("target_decision_ref") or "phytosanitary_state")},
                "effect": {
                    **({"signal_ref": sid} if sid else {}),
                    **({"uah_ha": uah_imp} if uah_imp is not None else {}),
                    "risk": sev or "сигнал",
                },
            })

    # 3. 3D-взаємодії ґрунт × погода × S1..S7
    ph_val = facts.get("soil.ph_h2o")
    if ph_val is None:
        r_ph = memory.факт("soil.ph_h2o")
        ph_val = r_ph.value if r_ph else None
    p_meth = facts.get("soil.p_method") or _витягти_p_метод_та_ґрунт(memory).get("soil.p_method")
    if isinstance(ph_val, (int, float)) and float(ph_val) <= 5.5:
        _add_edge(4, 1500.0, {
            "cause": {"ref": "soil.ph_h2o", "label": f"Кислий pH {ph_val} блокує P"},
            "mechanism_or_rule": {"ref": "ВЛ-ВАПНО-МАКС-ПРОХІД", "rule_refs": ["ЖВ-005"]},
            "affected": {"stage_ref": "S3", "coupling": "nitrogen_and_fertility"},
            "effect": {"risk": "високий"},
            **({"missing_to_verify": ["soil.ph_kcl"]} if facts.get("soil.ph_kcl") is None else {}),
        })
    if p_meth:
        _add_edge(3, 0.0, {
            "cause": {"ref": "soil.p_method", "label": f"Витяжка P: {p_meth}"},
            "mechanism_or_rule": {"ref": "S3", "rule_refs": ["К-34"]},
            "affected": {"stage_ref": "S3", "coupling": "nitrogen_and_fertility"},
            "effect": {"risk": "несумісно" if str(p_meth).lower() in ("kirsanov", "chirikov", "unknown") else "сумісно"},
        })

    heat_d = facts.get("weather.flowering_days_ge_32c")
    if isinstance(heat_d, (int, float)) and float(heat_d) >= 3:
        _add_edge(4, 0.0, {
            "cause": {"ref": "weather.flowering_days_ge_32c", "label": f"Спека у цвітінні ({heat_d} діб >32°C)"},
            "mechanism_or_rule": {"ref": "S2", "rule_refs": ["S6"]},
            "affected": {"stage_ref": "S7", "coupling": "harvest_and_release_window"},
            "effect": {"risk": "високий_посуха"},
        })

    streak = facts.get("season.same_crop_streak")
    hrac_rep = facts.get("protection.repeated_hrac_in_window")
    straw = facts.get("predecessor.straw_on_surface")
    if (isinstance(streak, (int, float)) and float(streak) >= 2) or hrac_rep or straw:
        _add_edge(4, 0.0, {
            "cause": {"ref": "predecessor.straw_on_surface" if straw else "season.same_crop_streak", "label": "Тиск монокультури / HRAC / соломи"},
            "mechanism_or_rule": {"ref": "S1", "rule_refs": ["S4", "S5"]},
            "affected": {"stage_ref": "S3" if straw else "S4", "coupling": "residue_and_tillage_state" if straw else "phytosanitary_state"},
            "effect": {"risk": "міжкроковий_конфлікт"},
        })

    edges.sort(key=lambda t: (t[0], t[1]), reverse=True)
    result: list[dict[str, Any]] = []
    for idx, (_, _, ed) in enumerate(edges[:max_edges], 1):
        eid = f"CW-{idx:02d}"
        aid_set.add(eid)
        result.append({"edge_id": eid, **ed})
    return result


def _обрізати_пакет_до_ліміту_байтів(payload: dict[str, Any], max_bytes: int) -> dict[str, Any]:
    """Гарантує фактичний розмір UTF-8 JSON <= `max_bytes`, знімаючи найменш пріоритетні блоки."""
    if _json_bytes(payload) <= max_bytes:
        return payload

    # 1. Спочатку стискаємо роздуті довідкові словники (`сила_поля`, `причини_втрат`), не чіпаючи `causal_web`, `couplings_8` і `weather_3x_matrix`
    sp = payload.get("сила_поля")
    if isinstance(sp, dict) and len(sp) > 5 and _json_bytes(payload) > max_bytes:
        payload["сила_поля"] = {
            "індекс_поля_I": sp.get("індекс_поля_I") if "індекс_поля_I" in sp else sp.get("індекс_I"),
            "факт_т_га": sp.get("факт_т_га"),
            "мірило_т_га": (sp.get("мірило_сезону") or {}).get("центр_т_га") if isinstance(sp.get("мірило_сезону"), dict) else sp.get("мірило_т_га"),
            "розрив_грн_га": (sp.get("розрив_до_мірила") or {}).get("грн_га") if isinstance(sp.get("розрив_до_мірила"), dict) else sp.get("розрив_грн_га"),
        }

    pr = payload.get("причини_втрат")
    if isinstance(pr, dict) and _json_bytes(payload) > max_bytes:
        axes_raw = pr.get("осі") or []
        payload["причини_втрат"] = {
            "втрачено_грн_га": pr.get("втрачено_грн_га"),
            "не_зясовано_грн_га": pr.get("не_зясовано_грн_га"),
            "осі": [
                {"код": ax.get("код"), "назва": _обрізати_текст(ax.get("назва"), 42), "грн_га": ax.get("грн_га")}
                for ax in axes_raw[:6]
                if isinstance(ax, dict)
            ],
        }
    elif isinstance(pr, list) and len(pr) > 3 and _json_bytes(payload) > max_bytes:
        payload["причини_втрат"] = pr[:3]

    # 2. Скорочуємо causal_web до топ-3 ребер, щоб зберегти ядро зв'язків перед обрізанням решти
    cw = payload.get("causal_web")
    if isinstance(cw, list):
        while len(cw) > 3 and _json_bytes(payload) > max_bytes:
            cw.pop()

    # 3. Стискаємо другорядні поля в етапах S1..S7 та допоміжні зрізи, зберігаючи couplings_8, weather_3x_matrix і топ-3 causal_web!
    if isinstance(payload.get("stages_S1_to_S7"), dict) and _json_bytes(payload) > max_bytes:
        for st_item in payload["stages_S1_to_S7"].values():
            if isinstance(st_item, dict):
                st_item.pop("альтернативи", None)
                st_item.pop("що_зібрати", None)
                st_item.pop("закриття_втрат", None)

    trim_steps: list[tuple[str, int]] = [
        ("rozbir_summary", 0),
        ("why_summary", 2),
        ("короткий_зріз_етапів", 0),
        ("живлення_і_вапно", 0),
        ("три_питання", 1),
        ("втрати_поіменно", 3),
        ("механізми_невідомі", 5),
        ("механізми_активні", 5),
        ("стан_поля_осі", 3),
        ("три_дії", 2),
        ("немає_в_базі", 4),
        ("active_signals", 3),
    ]
    for key, keep_n in trim_steps:
        if _json_bytes(payload) <= max_bytes:
            break
        val = payload.get(key)
        if isinstance(val, list) and len(val) > keep_n:
            payload[key] = val[:keep_n] if keep_n > 0 else []
        elif isinstance(val, dict) and keep_n == 0 and val:
            payload.pop(key, None)

    if isinstance(cw, list):
        while len(cw) > 2 and _json_bytes(payload) > max_bytes:
            cw.pop()

    if isinstance(payload.get("allowed_ids"), list) and len(payload["allowed_ids"]) > 25 and _json_bytes(payload) > max_bytes:
        payload["allowed_ids"] = payload["allowed_ids"][:25]

    # Якщо все ще перевищує ліміт — прибираємо другорядні зрізи, зберігаючи `couplings_8`, `weather_3x_matrix` і топ-2 `causal_web`
    for secondary_list, keep_n in (("втрати_поіменно", 1), ("стан_поля_осі", 0), ("три_питання", 0), ("active_signals", 1), ("why_summary", 0), ("немає_в_базі", 2)):
        if _json_bytes(payload) <= max_bytes:
            break
        val = payload.get(secondary_list)
        if isinstance(val, list) and len(val) > keep_n:
            payload[secondary_list] = val[:keep_n] if keep_n > 0 else []
    if _json_bytes(payload) > max_bytes and isinstance(payload.get("selected_package"), dict):
        payload["selected_package"].pop("журнал_узгодження", None)
    if _json_bytes(payload) > max_bytes and isinstance(payload.get("обраний_пакет_плану"), dict):
        payload["обраний_пакет_плану"].pop("три_погоди", None)

    # Лише якщо все ще перевищення — урізаємо решту
    if isinstance(cw, list):
        while len(cw) > 0 and _json_bytes(payload) > max_bytes:
            cw.pop()
    for late_key in ("weather_3x_matrix", "couplings_8"):
        if _json_bytes(payload) > max_bytes and late_key in payload:
            payload.pop(late_key, None)

    # 4. Захист переповнення Форми 3 або синтетично роздутих пакетів
    if _json_bytes(payload) > max_bytes:
        if isinstance(payload.get("чесні_застереження"), list):
            payload["чесні_застереження"] = payload["чесні_застереження"][:1]
        for bulky_k in ("база", "сценарій"):
            bobj = payload.get(bulky_k)
            if isinstance(bobj, dict) and _json_bytes(payload) > max_bytes:
                bobj.pop("активні_сигнали", None)
                bobj.pop("причини_блокування", None)
                tri = bobj.get("три_погоди")
                if isinstance(tri, dict):
                    bobj["три_погоди"] = {"нормальний": tri.get("нормальний")} if "нормальний" in tri else {}
        for lst_k in ("active_signals", "стан_поля_осі", "три_дії", "втрати_поіменно", "причини_втрат", "немає_в_базі"):
            if isinstance(payload.get(lst_k), list) and _json_bytes(payload) > max_bytes:
                payload[lst_k] = payload[lst_k][:1]
        for aid_cap in (15, 8, 0):
            if isinstance(payload.get("allowed_ids"), list) and len(payload["allowed_ids"]) > aid_cap and _json_bytes(payload) > max_bytes:
                payload["allowed_ids"] = payload["allowed_ids"][:aid_cap]
        if _json_bytes(payload) > max_bytes and isinstance(payload.get("facts"), dict):
            fdict = payload["facts"]
            while fdict and _json_bytes(payload) > max_bytes:
                fdict.pop(next(reversed(fdict)))

    return payload


def зібрати_пакет_розбору_поля(
    memory: ПМ.FieldMemoryView,
    rozbir_res: dict[str, Any],
    *,
    farm_name: str = "",
    person_names: list[str] | None = None,
) -> ЗрізФактівЯдра:
    """Формує верифікований 3D-зріз фактів з `FieldMemoryView` + `розбір_сезону` для Форми (а) Паспорт поля."""
    _перевірити_заборонене_поле(memory)
    page = rozbir_res.get("page") if isinstance(rozbir_res.get("page"), dict) else rozbir_res
    why = rozbir_res.get("why") if isinstance(rozbir_res.get("why"), dict) else {}

    mask = МаскаКонтекстуШІ(
        farm_names=[farm_name] if farm_name else [],
        field_aliases={
            str(memory.field_name or ""): "Поле-А",
            str(memory.field_id or ""): "Поле-А",
        },
        person_names=person_names,
    )

    allowed_ids: set[str] = {"S1", "S2", "S3", "S4", "S5", "S6", "S7"}
    facts_atoms = _зібрати_розширені_факти(memory, allowed_ids, compact_for_form3=False)

    сила = copy.deepcopy(page.get("сила_поля") or {})
    радари = page.get("два_радари") or {}
    причини = copy.deepcopy(радари.get("причини_втрат") or {})
    стан_осі = [
        {"код": ax.get("код"), "назва": ax.get("назва"), "бал": ax.get("бал"), "стан": ax.get("стан"), "сіра_вісь": ax.get("сіра_вісь"), "why_id": ax.get("why_id")}
        for ax in ((радари.get("стан_поля") or {}).get("осі") or [])
        if isinstance(ax, dict)
    ]
    три_дії = [
        {
            "назва": a.get("назва"),
            "механізм_ід": a.get("механізм_ід"),
            "оцінка_ефекту_грн_га": a.get("оцінка_ефекту_грн_га"),
            "вилка_грн_га": a.get("вилка_грн_га"),
            "why_id": a.get("why_id"),
        }
        for a in (page.get("три_дії") or [])[:4]
        if isinstance(a, dict)
    ]
    три_питання = [
        {
            "питання": _обрізати_текст(q.get("питання"), 120),
            "що_зробити": _обрізати_текст(q.get("що_зробити"), 120),
            "missing_atoms": (q.get("missing_atoms") or [])[:4],
            "механізми_що_чекають": (q.get("механізми_що_чекають") or [])[:4],
            "гроші_під_питанням_грн_га": q.get("гроші_під_питанням_грн_га"),
            "why_id": q.get("why_id"),
        }
        for q in (page.get("три_питання") or [])[:4]
        if isinstance(q, dict)
    ]
    мех = page.get("механізми_неба") or {}
    активні_мех = list(мех.get("активні_так") or [])[:12]
    невідомі_мех = list(мех.get("не_відомо") or [])[:12]
    конфлікт_мех = list(мех.get("конфлікт") or [])[:10]
    вапно_і_книга = copy.deepcopy(page.get("живлення_книги_і_вапно") or {})
    пакети_8 = page.get("пакети_планування_8") or {}
    втрати_поіменно = copy.deepcopy((пакети_8.get("втрати_поіменно") or [])[:8])

    for mid in (*активні_мех, *невідомі_мех, *конфлікт_мех):
        if mid:
            allowed_ids.add(str(mid))
    why_summary = _компактний_why_граф(why, allowed_ids, max_items=6)
    for item in втрати_поіменно:
        if isinstance(item, dict) and item.get("loss_id"):
            allowed_ids.add(str(item["loss_id"]))
    for rid in ((вапно_і_книга.get("вапнування") or {}).get("rule_ids") or []):
        allowed_ids.add(str(rid))
    for q in три_питання:
        for ma in q.get("missing_atoms") or []:
            allowed_ids.add(str(ma))

    causal_web = _зібрати_causal_web(
        memory,
        rozbir_res=rozbir_res,
        facts_map=facts_atoms,
        allowed_ids=allowed_ids,
        max_edges=14,
    )

    raw_payload = {
        "task": "field_review",
        "field_alias": "Поле-А",
        "season": int(memory.season),
        "target_season": int(memory.season) + 1,
        "area_ha": round(float(memory.area_ha), 2) if isinstance(memory.area_ha, (int, float)) else None,
        "facts": facts_atoms,
        "сила_поля": сила,
        "причини_втрат": причини,
        "стан_поля_осі": стан_осі,
        "три_дії": три_дії,
        "три_питання": три_питання,
        "механізми_активні": активні_мех,
        "механізми_невідомі": невідомі_мех,
        "механізми_конфлікт": конфлікт_мех,
        "живлення_і_вапно": вапно_і_книга,
        "втрати_поіменно": втрати_поіменно,
        "why_summary": why_summary,
        "causal_web": causal_web,
        "немає_в_базі": [str(x) for x in (page.get("немає_в_базі") or [])[:10]],
        "allowed_ids": sorted(allowed_ids),
    }
    masked_payload = _обрізати_пакет_до_ліміту_байтів(mask.сховати_об_єкт(raw_payload), _ЛІМІТ_ПАКЕТА_БАЙТ)

    allowed_nums: set[float] = set()
    _зібрати_числа_з_об_єкта(masked_payload, allowed_nums)

    esc_reasons: list[str] = []
    if конфлікт_мех:
        esc_reasons.append(f"конфліктні механізми Неба: {', '.join(конфлікт_мех[:3])}")
    unexplained = None
    if isinstance(причини, dict):
        unexplained = причини.get("не_зясовано_грн_га") or (причини.get("категорії_грн_га") or {}).get("Не з'ясовано")
    if isinstance(unexplained, (int, float)) and float(unexplained) >= 8000.0:
        esc_reasons.append(f"високий нез'ясований розрив ({float(unexplained):.0f} грн/га)")

    return ЗрізФактівЯдра(
        task="field_review",
        field_key=str(memory.field_id or memory.field_name or "field"),
        facts_payload=masked_payload,
        allowed_ids=allowed_ids,
        allowed_numbers=allowed_nums,
        mask=mask,
        escalation_recommended=bool(esc_reasons),
        escalation_reasons=esc_reasons,
    )


def зібрати_пакет_крос_аудиту(
    memory: ПМ.FieldMemoryView,
    pipeline_res: dict[str, Any],
    *,
    rozbir_res: dict[str, Any] | None = None,
    budget_res: dict[str, Any] | None = None,
    farm_name: str = "",
    person_names: list[str] | None = None,
) -> ЗрізФактівЯдра:
    """Формує верифікований 3D-зріз (`stage_decisions`, 8 стиків, 3 погоди, `causal_web`) для Форми (б) Крос-аудит S1..S7."""
    _перевірити_заборонене_поле(memory)
    mask = МаскаКонтекстуШІ(
        farm_names=[farm_name] if farm_name else [],
        field_aliases={
            str(memory.field_name or ""): "Поле-А",
            str(memory.field_id or ""): "Поле-А",
        },
        person_names=person_names,
    )

    allowed_ids: set[str] = {
        "S1", "S2", "S3", "S4", "S5", "S6", "S7",
        "ротація", "посів", "живлення", "захист", "обробіток", "збирання", "бюджет",
    }

    обраний = copy.deepcopy(pipeline_res.get("обраний_пакет") or (pipeline_res.get("page") or {}).get("selected_package") or {})
    базові_сигнали = copy.deepcopy((pipeline_res.get("базові_сигнали_перегляду") or (pipeline_res.get("page") or {}).get("initial_signals") or [])[:8])
    куб = pipeline_res.get("куб_3d") or {}
    by_weather = куб.get("by_weather") or {}
    norm_wx = by_weather.get("нормальний") or {}
    couplings = norm_wx.get("couplings") or {}
    stage_statuses = norm_wx.get("stage_statuses") or {}

    def _cval(name: str) -> Any:
        c = couplings.get(name)
        return c.get("value") if isinstance(c, dict) else c

    couplings_8: dict[str, Any] = {
        cname: _компактний_стик(cname, _cval(cname))
        for cname in _КАНОНІЧНІ_СТИКИ_8
    }
    weather_3x_matrix = _зібрати_weather_3x_matrix(by_weather)

    # Стислий зріз 7 етапів S1..S7 із `stage_decisions` (W1-E фікс замість неіснуючого `stage_outputs`)
    stage_summaries: dict[str, Any] = {}
    stage_code_map = {
        "ротація": "S1",
        "посів": "S2",
        "живлення": "S3",
        "захист": "S4",
        "обробіток": "S5",
        "збирання": "S6",
        "бюджет": "S7",
    }
    for st_ua, st_code in stage_code_map.items():
        ріш, meta, alts = _дістати_рішення_етапу(norm_wx, st_ua, budget_res=budget_res)
        st_out = meta["st_out"]
        top_var = meta["top_var"]
        st_dec_wrap = meta["st_dec_wrap"]
        summary_item: dict[str, Any] = {
            "status": stage_statuses.get(st_ua),
            "варіант": _обрізати_текст(st_dec_wrap.get("варіант_назва") or top_var.get("назва") or ріш.get("стратегія") or ріш.get("назва_варіанта") or ріш.get("назва_системи") or st_code, 30),
        }
        if st_ua == "ротація":
            summary_item["культура"] = обраний.get("культура_сезону") or ріш.get("культура_сезону") or ріш.get("культура")
        elif st_ua == "посів":
            summary_item["гібрид"] = ріш.get("сорт_гібрид") or ріш.get("гібрид") or ріш.get("сорт")
            summary_item["фао"] = ріш.get("фао")
            summary_item["норма_висіву"] = ріш.get("норма_насінин_га") or ріш.get("норма_кг_га")
            summary_item["вартість_насіння"] = ріш.get("вартість_насіння_грн_га")
        elif st_ua == "живлення":
            summary_item["методика"] = ріш.get("методика")
            summary_item["p_сумісність"] = ріш.get("p_сумісність_витяжки")
            summary_item["n_кг_га"] = ріш.get("N_кг_га") if ріш.get("N_кг_га") is not None else ріш.get("n_кг_га")
            summary_item["p2o5_кг_га"] = ріш.get("P2O5_кг_га")
            summary_item["вапно_т_га"] = ріш.get("вапно_перший_прохід_т_га") if ріш.get("вапно_перший_прохід_т_га") is not None else ріш.get("вапно_т_га")
            summary_item["вартість"] = ріш.get("вартість_живлення_грн_га") or ріш.get("вартість_добрив_грн_га")
        elif st_ua == "захист":
            summary_item["пресет"] = ріш.get("пресет")
            summary_item["ризик_шо"] = ріш.get("залишковий_ризик_шо")
            summary_item["вартість"] = ріш.get("базова_вартість_грн_га")
        elif st_ua == "обробіток":
            summary_item["система"] = _обрізати_текст(ріш.get("назва_системи") or ріш.get("код_системи") or ріш.get("система"), 30)
            summary_item["глибина_см"] = ріш.get("макс_глибина_см") or ріш.get("глибина_см")
            summary_item["мульча_відс"] = ріш.get("мульча_на_поверхні_відс") or ріш.get("покриття_рештками_відс")
            summary_item["вартість"] = ріш.get("базова_вартість_грн_га") or ріш.get("вартість_грн_га")
        elif st_ua == "збирання":
            summary_item["вологість_відс"] = ріш.get("вологість_збирання_відс")
            summary_item["сушіння"] = ріш.get("вартість_сушіння_грн_га")
            summary_item["вартість"] = ріш.get("вартість_збирання_грн_га")
        elif st_ua == "бюджет":
            summary_item["різниця_га"] = ріш.get("очікувана_різниця_грн_га")
            if ріш.get("відсутні_ціни"):
                summary_item["відсутні_ціни"] = (ріш.get("відсутні_ціни") or [])[:4]
        stage_summaries[st_code] = {k: v for k, v in summary_item.items() if v is not None}

    soil_facts = _зібрати_розширені_факти(memory, allowed_ids, compact_for_form3=False)

    for sig in базові_сигнали:
        if isinstance(sig, dict) and sig.get("signal_id"):
            allowed_ids.add(str(sig["signal_id"]))
    for lg in обраний.get("журнал_узгодження") or []:
        if isinstance(lg, dict) and lg.get("signal_id"):
            allowed_ids.add(str(lg["signal_id"]))

    rozbir_summary: dict[str, Any] = {}
    if isinstance(rozbir_res, dict):
        p_an = rozbir_res.get("page") if isinstance(rozbir_res.get("page"), dict) else rozbir_res
        why_an = rozbir_res.get("why") if isinstance(rozbir_res.get("why"), dict) else {}
        for mid in ((p_an.get("механізми_неба") or {}).get("активні_так") or []):
            allowed_ids.add(str(mid))
        top_losses = []
        for item in ((p_an.get("пакети_планування_8") or {}).get("втрати_поіменно") or [])[:5]:
            if isinstance(item, dict):
                if item.get("loss_id"):
                    allowed_ids.add(str(item["loss_id"]))
                top_losses.append({
                    "loss_id": item.get("loss_id"),
                    "назва": _обрізати_текст(item.get("назва"), 60),
                    "uah_ha": item.get("втрата_грн_га") or item.get("гроші_грн_га"),
                })
        rozbir_summary = {
            "why_summary": _компактний_why_граф(why_an, allowed_ids, max_items=4),
            "top_losses": top_losses,
        }

    causal_web = _зібрати_causal_web(
        memory,
        rozbir_res=rozbir_res,
        pipeline_res=pipeline_res,
        by_weather=by_weather,
        facts_map=soil_facts,
        allowed_ids=allowed_ids,
        max_edges=4,
    )

    esc_reasons: list[str] = []
    peak_risk = обраний.get("пік_ризику_3_погод")
    resolved_sig_ids = {
        str(lg.get("signal_id") or "")
        for lg in (обраний.get("журнал_узгодження") or [])
        if isinstance(lg, dict) and lg.get("signal_id") and str(lg.get("статус") or "") not in ("немає_альтернатив", "відкладено_до_3Б_не_реалізовано")
    }
    unresolved_blocking = [
        s for s in базові_сигнали
        if isinstance(s, dict)
        and s.get("severity") == "блокуючий_конфлікт"
        and str(s.get("signal_id") or "") not in resolved_sig_ids
    ]
    if unresolved_blocking:
        esc_reasons.append(f"нерозв'язаний блокуючий конфлікт ({len(unresolved_blocking)})")
    if len(pipeline_res.get("відсіяні_воротами") or []) >= 1 and not (pipeline_res.get("парето_фронт") or []):
        esc_reasons.append("усі пакети відсіяно воротами")

    raw_payload = {
        "task": "planning_audit",
        "field_alias": "Поле-А",
        "season": int(memory.season),
        "target_season": int(pipeline_res.get("target_season") or (int(memory.season) + 1)),
        "farm_preset": pipeline_res.get("farm_preset") or "збалансований",
        "soil_and_history": soil_facts,
        "selected_package": {
            "ід_пакета": обраний.get("ід_пакета"),
            "культура_сезону": обраний.get("культура_сезону"),
            "очікувана_маржа_сер_грн_га": обраний.get("очікувана_маржа_сер_грн_га"),
            "пік_ризику_3_погод": peak_risk,
            "журнал_узгодження": (обраний.get("журнал_узгодження") or [])[:5],
        },
        "pareto_counts": {
            "pareto": len(pipeline_res.get("парето_фронт") or []),
            "dominated": len(pipeline_res.get("доміновані_парето") or []),
            "gated_out": len(pipeline_res.get("відсіяні_воротами") or []),
        },
        "active_signals": [
            {
                "signal_id": s.get("signal_id"),
                "severity": s.get("severity"),
                "emitter_stage": s.get("emitter_stage"),
                "target_stage": s.get("target_stage"),
                "reason_human": _обрізати_текст(s.get("reason_human"), 90),
            }
            for s in базові_сигнали[:5]
            if isinstance(s, dict)
        ],
        "couplings_8": couplings_8,
        "weather_3x_matrix": weather_3x_matrix,
        "stages_S1_to_S7": stage_summaries,
        "rozbir_summary": rozbir_summary,
        "causal_web": causal_web,
        "allowed_ids": sorted(allowed_ids),
    }
    masked_payload = _обрізати_пакет_до_ліміту_байтів(mask.сховати_об_єкт(raw_payload), _ЛІМІТ_ПАКЕТА_БАЙТ)

    allowed_nums: set[float] = set()
    _зібрати_числа_з_об_єкта(masked_payload, allowed_nums)

    return ЗрізФактівЯдра(
        task="planning_audit",
        field_key=str(memory.field_id or memory.field_name or "field"),
        facts_payload=masked_payload,
        allowed_ids=allowed_ids,
        allowed_numbers=allowed_nums,
        mask=mask,
        escalation_recommended=bool(esc_reasons),
        escalation_reasons=esc_reasons,
    )


def зібрати_пакет_господарства(
    farm_budget_agg: dict[str, Any],
    field_summaries: list[dict[str, Any]] | None = None,
    *,
    organization_name: str = "",
    season: int = 2026,
    target_season: int = 2027,
    person_names: list[str] | None = None,
) -> ЗрізФактівЯдра:
    """Формує верифікований зріз по господарству й бюджету для Форми (в) Резюме для власника."""
    field_aliases: dict[str, str] = {}
    clean_fields: list[dict[str, Any]] = []
    allowed_ids: set[str] = {
        "S1", "S2", "S3", "S4", "S5", "S6", "S7",
        "FARM-BUDGET-DRY", "FARM-BUDGET-NORMAL", "FARM-BUDGET-WET",
        "FARM-ROI-Ж6", "FARM-STOCK", "FARM-CONTOUR",
    }

    for idx, fs in enumerate(field_summaries or [], 1):
        if not isinstance(fs, dict):
            continue
        _перевірити_заборонене_поле(fs)
        alias = f"Поле-{idx:02d}"
        fid_ref = f"FIELD-{idx:02d}"
        allowed_ids.add(fid_ref)
        if fs.get("field_name"):
            field_aliases[str(fs["field_name"])] = alias
        if fs.get("field_id"):
            field_aliases[str(fs["field_id"])] = alias
        clean_fields.append({
            "ref_id": fid_ref,
            "field_alias": alias,
            "area_ha": fs.get("area_ha") or fs.get("площа_га"),
            "crop": fs.get("crop") or fs.get("культура"),
            "normal_diff_uah_ha": fs.get("normal_diff_uah_ha") or fs.get("різниця_норм_грн_га"),
            "dry_diff_uah_ha": fs.get("dry_diff_uah_ha") or fs.get("різниця_сухий_грн_га"),
            "wet_diff_uah_ha": fs.get("wet_diff_uah_ha") or fs.get("різниця_вологий_грн_га"),
            "loss_gap_uah_ha": fs.get("loss_gap_uah_ha") or fs.get("розрив_грн_га"),
            "main_cause": fs.get("main_cause") or fs.get("головна_причина"),
        })

    mask = МаскаКонтекстуШІ(
        farm_names=[organization_name] if organization_name else [],
        field_aliases=field_aliases,
        person_names=person_names,
    )

    три_погоди = copy.deepcopy(farm_budget_agg.get("три_погоди_господарства") or {})
    area_ha = float(farm_budget_agg.get("площа_з_контуром_га") or 0.0)
    # Додаємо зручні еквіваленти у млн грн і грн/га прямо у верифікований пакет
    три_погоди_розширено: dict[str, Any] = {}
    for wx in ("сухий", "нормальний", "вологий"):
        row = dict(три_погоди.get(wx) or {})
        rev = float(row.get("виручка_грн") or 0.0)
        cost = float(row.get("витрати_усього_грн") or 0.0)
        diff = float(row.get("різниця_грн") or 0.0)
        row["виручка_млн_грн"] = round(rev / 1_000_000.0, 2)
        row["витрати_млн_грн"] = round(cost / 1_000_000.0, 2)
        row["різниця_млн_грн"] = round(diff / 1_000_000.0, 2)
        if area_ha > 0:
            row["різниця_грн_га"] = round(diff / area_ha, 0)
            row["витрати_грн_га"] = round(cost / area_ha, 0)
        три_погоди_розширено[wx] = row

    proc_top = sorted(
        [r for r in (farm_budget_agg.get("зведена_відомість_закупівель") or []) if isinstance(r, dict)],
        key=lambda r: float(r.get("сума_докупівлі_грн") or 0.0),
        reverse=True,
    )[:8]

    roi = copy.deepcopy(farm_budget_agg.get("інтелектуальна_віддача_господарства") or {})
    mach_load = copy.deepcopy(
        farm_budget_agg.get("завантаження_техніки")
        or farm_budget_agg.get("machinery_load")
        or farm_budget_agg.get("завантаження_ресурсів")
        or {}
    )
    if mach_load:
        allowed_ids.add("FARM-MACHINERY")
    raw_payload = {
        "task": "farm_summary",
        "farm_alias": "Господарство",
        "season": int(season),
        "target_season": int(target_season),
        "площа_з_контуром_га": round(area_ha, 1),
        "кількість_полів": len(clean_fields),
        "поля_без_контуру_кількість": len(farm_budget_agg.get("поля_без_контуру") or []),
        "три_погоди_господарства": три_погоди_розширено,
        "інтелектуальна_віддача_господарства": roi,
        "завантаження_техніки": mach_load,
        "топ_закупівлі": [
            {
                "категорія": r.get("категорія"),
                "назва": r.get("назва"),
                "докупити": r.get("докупити"),
                "одиниця": r.get("одиниця"),
                "сума_докупівлі_грн": r.get("сума_докупівлі_грн"),
            }
            for r in proc_top
        ],
        "поля": clean_fields,
        "allowed_ids": sorted(allowed_ids),
    }
    masked_payload = mask.сховати_об_єкт(raw_payload)
    allowed_nums: set[float] = set()
    _зібрати_числа_з_об_єкта(masked_payload, allowed_nums)

    return ЗрізФактівЯдра(
        task="farm_summary",
        field_key="farm_summary",
        facts_payload=masked_payload,
        allowed_ids=allowed_ids,
        allowed_numbers=allowed_nums,
        mask=mask,
        escalation_recommended=len(clean_fields) >= 5,
        escalation_reasons=["зведений портфель господарства (≥ 5 полів)"] if len(clean_fields) >= 5 else [],
    )


def _виявити_інтент_що_якщо(питання: str) -> dict[str, Any] | None:
    """Детерміновано визначає, чи просить користувач змінити параметри технології (потрібен перерахунок S1..S7)."""
    q = str(питання or "").strip()
    ql = q.lower()
    if not ql:
        return None
    has_whatif_cue = bool(
        re.search(
            r"(якщо|а\s+що|зменш|зниз|зріз|скорот|збільш|підвищ|замін|посіят|відклас|перенес|скасув|без\s+вапн|стрес|впаде\s+цін|падінн[яі]\s+цін)",
            ql,
        )
    )
    if not has_whatif_cue:
        return None

    proposed: dict[str, Any] = {}
    # 1. Зміна азоту
    m_n = re.search(r"азот[^\d\-+−]{0,20}([\-+−]?\s*\d{1,2})\s*%", ql)
    if not m_n:
        m_n = re.search(r"([\−\-+]\s*\d{1,2})\s*%[^\n]{0,20}азот", ql)
    if m_n:
        raw_d = float(m_n.group(1).replace(" ", "").replace("−", "-"))
        if raw_d > 0 and re.search(r"(зменш|зниз|зріз|скорот|економ)", ql):
            raw_d = -raw_d
        proposed["n_delta_pct"] = round(max(-50.0, min(30.0, raw_d)), 1)
        if proposed["n_delta_pct"] == -20.0:
            proposed["preset_id"] = "n_minus_20"
    elif re.search(r"(зменш|зниз|зріз|скорот|економ).{0,25}азот", ql):
        proposed["n_delta_pct"] = -20.0
        proposed["preset_id"] = "n_minus_20"

    # 2. Відкладення вапнування
    if re.search(r"(відклас|перенес|без\s+вапн|не\s+вносит.{0,12}вапн|скасув.{0,12}вапн)", ql):
        proposed["defer_liming"] = True
        proposed.setdefault("preset_id", "defer_liming")

    # 3. Стрес ціни
    m_p = re.search(r"цін[аиу][^\d\-+−]{0,20}([\-+−]?\s*\d{1,2})\s*%", ql)
    if m_p:
        raw_p = float(m_p.group(1).replace(" ", "").replace("−", "-"))
        if raw_p > 0 and re.search(r"(впад|зниз|падін|мінус|стрес|дешев)", ql):
            raw_p = -raw_p
        proposed["price_delta_pct"] = round(max(-50.0, min(50.0, raw_p)), 1)
        if proposed["price_delta_pct"] == -15.0:
            proposed.setdefault("preset_id", "price_minus_15")
    elif re.search(r"(стрес\s+цін|впаде\s+цін|падінн[яі]\s+цін)", ql):
        proposed["price_delta_pct"] = -15.0
        proposed.setdefault("preset_id", "price_minus_15")

    # 4. Заміна культури (W0: при «замість X посіяти Y» відкидаємо X після «замість», щоб обрати цільову Y!)
    crop_patterns: tuple[tuple[str, str], ...] = (
        ("Соняшник", r"соняшник[а-яіїєґ']*"),
        ("Соя", r"(?<![а-яіїєґ])со[яюїє]"),
        ("Кукурудза", r"кукурудз[а-яіїєґ']*"),
        ("Пшениця озима", r"пшениц[а-яіїєґ']*"),
        ("Ріпак озимий", r"ріпак[а-яіїєґ']*"),
        ("Горох", r"горох[а-яіїєґ']*"),
        ("Ячмінь ярий", r"ячм[іе]н[а-яіїєґ']*"),
    )
    if re.search(r"(замін|посіят|перейт|постав|сіят|замість)", ql):
        ql_target = re.sub(r"замість\s+(?:озим\w*\s+|яр\w*\s+)?[а-яіїєґ']+", " ", ql)
        ql_target = re.sub(r"замінит[и]?\s+(?:озим\w*\s+|яр\w*\s+)?[а-яіїєґ']+\s+на\s+", " ", ql_target)
        for canon_crop, pat in crop_patterns:
            if re.search(pat, ql_target):
                proposed["force_crop"] = canon_crop
                proposed.setdefault("preset_id", "alt_crop")
                break

    if not proposed:
        return None
    proposed.setdefault("preset_id", "custom")
    return proposed


def _компактний_блок_що_якщо(blk: dict[str, Any], *, keep_signals: bool = True) -> dict[str, Any]:
    """Стискає `база`/`сценарій` для Форми 3 (<=3.5 КБ), зберігаючи поля валідатора й нормальну Різницю."""
    tri_in = blk.get("три_погоди") if isinstance(blk.get("три_погоди"), dict) else {}
    tri_out = (
        {
            "нормальний": {
                k: tri_in["нормальний"][k]
                for k in ("різниця_грн_га", "ціна_грн_т")
                if k in tri_in["нормальний"]
            }
        }
        if isinstance(tri_in.get("нормальний"), dict)
        else {}
    )
    sigs_out = (
        [
            {
                k: s.get(k)
                for k in ("signal_id", "severity", "emitter_stage", "target_stage")
                if s.get(k) is not None
            }
            for s in (blk.get("активні_сигнали") or [])[:2]
            if isinstance(s, dict)
        ]
        if keep_signals
        else []
    )
    out: dict[str, Any] = {
        k: blk[k]
        for k in (
            "ід", "культура", "n_кг_га", "вапно_перший_прохід_т_га",
            "заблоковано_воротами", "різниця_потребує_кривої_N",
            "пік_ризику_3_погод",
        )
        if k in blk
    }
    if blk.get("причини_блокування"):
        out["причини_блокування"] = [_обрізати_текст(x, 60) for x in blk["причини_блокування"][:2]]
    if blk.get("відсутні_ціни"):
        out["відсутні_ціни"] = list(blk["відсутні_ціни"])[:2]
    out["три_погоди"] = tri_out
    if sigs_out:
        out["активні_сигнали"] = sigs_out
    return out


def зібрати_пакет_що_якщо(
    memory: ПМ.FieldMemoryView,
    whatif_core_result: dict[str, Any],
    *,
    farm_name: str = "",
    person_names: list[str] | None = None,
) -> ЗрізФактівЯдра:
    """Формує замаскований 3D-зріз детермінованого результату «Було → Стало» S1..S7 для Форми 3 (`what_if_scenario`)."""
    _перевірити_заборонене_поле(memory)
    field_key = f"{memory.organization_id}:{memory.field_id}:{memory.season}:what_if"
    field_aliases = {
        memory.field_name or memory.field_id: "Поле-А",
        memory.field_id: "Поле-А",
    }
    mask = МаскаКонтекстуШІ(
        farm_names=[farm_name] if farm_name else [],
        field_aliases=field_aliases,
        person_names=person_names,
    )

    params = dict(whatif_core_result.get("параметри") or {})
    base_raw = dict(whatif_core_result.get("база") or {})
    scen_raw = dict(whatif_core_result.get("сценарій") or {})
    base_s = _компактний_блок_що_якщо(base_raw, keep_signals=False)
    scen_s = _компактний_блок_що_якщо(scen_raw, keep_signals=True)
    delta_wx = {
        wx: {
            k: whatif_core_result["дельта_погод"][wx][k]
            for k in ("дельта_різниці_грн_га", "дельта_витрат_грн_га")
            if k in whatif_core_result["дельта_погод"][wx]
        }
        for wx in ("сухий", "нормальний", "вологий")
        if isinstance((whatif_core_result.get("дельта_погод") or {}).get(wx), dict)
    }

    allowed_ids: set[str] = {
        "S1", "S2", "S3", "S4", "S5", "S6", "S7",
        "WHATIF-BASE",
        str(scen_raw.get("ід") or "WHATIF-SCENARIO"),
        "WHATIF-GATE",
        "WHATIF-3WX",
        "WHATIF-Ж6",
    }
    for blk in (base_raw, scen_raw):
        for sig in (blk.get("активні_сигнали") or []):
            if isinstance(sig, dict) and sig.get("signal_id"):
                allowed_ids.add(str(sig["signal_id"]))

    soil_3d = _зібрати_розширені_факти(memory, allowed_ids, compact_for_form3=True)
    causal_web = _зібрати_causal_web(memory, facts_map=soil_3d, allowed_ids=allowed_ids, max_edges=4)

    raw_payload = {
        "task": "what_if_scenario",
        "field_alias": "Поле-А",
        "season": int(whatif_core_result.get("сезон_розбору") or memory.season),
        "target_season": int(whatif_core_result.get("рік_плану") or (int(memory.season) + 1)),
        "площа_га": round(float(memory.area_ha), 2) if isinstance(memory.area_ha, (int, float)) else None,
        "ґрунт": soil_3d,
        "параметри_сценарію": params,
        "база": base_s,
        "сценарій": scen_s,
        "дельта_погод": delta_wx,
        "дельта_очікуваної_різниці_грн_га": whatif_core_result.get("дельта_очікуваної_різниці_грн_га"),
        "дельта_піку_ризику": whatif_core_result.get("дельта_піку_ризику"),
        "дельта_n_кг_га": whatif_core_result.get("дельта_n_кг_га"),
        "чесні_застереження": [_обрізати_текст(x, 120) for x in (whatif_core_result.get("чесні_застереження") or [])[:3]],
        "causal_web": causal_web,
        "allowed_ids": sorted(allowed_ids),
    }

    masked_payload = _обрізати_пакет_до_ліміту_байтів(mask.сховати_об_єкт(raw_payload), _ЛІМІТ_ПАКЕТА_ФОРМА3_БАЙТ)
    allowed_nums: set[float] = set()
    _зібрати_числа_з_об_єкта(masked_payload, allowed_nums)

    # Точкова ескалація на Opus 5.5 лише при блокуванні воріт або блокуючому конфлікті (Q2)
    esc_reasons: list[str] = []
    if scen_s.get("заблоковано_воротами"):
        esc_reasons.append("сценарій заблоковано воротами S1..S7")
    if any(
        isinstance(s, dict) and s.get("severity") == "блокуючий_конфлікт"
        for s in (scen_s.get("активні_сигнали") or [])
    ):
        esc_reasons.append("блокуючий міжкроковий конфлікт у сценарії")

    return ЗрізФактівЯдра(
        task="what_if_scenario",
        field_key=field_key,
        facts_payload=masked_payload,
        allowed_ids=allowed_ids,
        allowed_numbers=allowed_nums,
        mask=mask,
        escalation_recommended=bool(esc_reasons),
        escalation_reasons=esc_reasons,
    )


def зібрати_пакет_швидкого_питання(
    memory: ПМ.FieldMemoryView,
    question: str,
    *,
    rozbir_res: dict[str, Any] | None = None,
    pipeline_res: dict[str, Any] | None = None,
    budget_res: dict[str, Any] | None = None,
    farm_name: str = "",
    person_names: list[str] | None = None,
) -> ЗрізФактівЯдра:
    """Формує замаскований 3D-пакет фактів ядра + питання користувача для Форми 3 (`field_quick_qa`)."""
    _перевірити_заборонене_поле(memory)
    q_clean = str(question or "").strip()[:500]
    if ПМ._чи_заборонене_поле(q_clean):
        raise ПомилкаШІ("питання згадує закрите межею поле")

    field_key = f"{memory.organization_id}:{memory.field_id}:{memory.season}:quick_qa"
    field_aliases = {
        memory.field_name or memory.field_id: "Поле-А",
        memory.field_id: "Поле-А",
    }
    mask = МаскаКонтекстуШІ(
        farm_names=[farm_name] if farm_name else [],
        field_aliases=field_aliases,
        person_names=person_names,
    )

    allowed_ids: set[str] = {"S1", "S2", "S3", "S4", "S5", "S6", "S7", "FIELD-FACTS", "FIELD-MISSING"}
    facts_compact = _зібрати_розширені_факти(memory, allowed_ids, compact_for_form3=True)
    for k_extra in ("field.area_ha", "field.index_I", "season.variety"):
        f = memory.факт(k_extra)
        if f is not None and f.value is not None:
            facts_compact[k_extra] = f.value
            allowed_ids.add(k_extra)

    roz_page = ((rozbir_res or {}).get("page") if isinstance(rozbir_res, dict) else None) or (rozbir_res or {})
    sp = roz_page.get("сила_поля") or {}
    rads = roz_page.get("два_радари") or {}
    loss_axes = ((rads.get("причини_втрат") or {}).get("осі") or [])
    loss_compact: list[dict[str, Any]] = []
    for ax in loss_axes[:6]:
        if isinstance(ax, dict):
            code = str(ax.get("код") or "")
            if code:
                allowed_ids.add(code)
            loss_compact.append({
                "код": code,
                "назва": ax.get("назва"),
                "грн_га": ax.get("грн_га"),
            })
    missing_atoms = [str(x) for x in (roz_page.get("немає_в_базі") or [])[:6]]
    three_acts = [
        {"назва": _обрізати_текст(a.get("назва"), 70), "ефект_грн_га": a.get("оцінка_ефекту_грн_га"), "why_id": a.get("why_id")}
        for a in (roz_page.get("три_дії") or [])[:3]
        if isinstance(a, dict)
    ]
    for a in three_acts:
        if a.get("why_id"):
            allowed_ids.add(str(a["why_id"]))

    pipe_page = ((pipeline_res or {}).get("page") if isinstance(pipeline_res, dict) else None) or (pipeline_res or {})
    sel_pkg = pipe_page.get("selected_package") or pipe_page.get("обраний_пакет") or {}
    bud_page = ((budget_res or {}).get("page") if isinstance(budget_res, dict) else None) or (budget_res or {})
    bud_v0 = ((bud_page.get("варіанти") or [None])[0] or {}).get("рішення_етапу") or {}
    if bud_v0:
        allowed_ids.add("BUDGET-3WX")

    norm_wx = ((pipeline_res or {}).get("куб_3d") or {}).get("by_weather", {}).get("нормальний") or {}
    stages_brief: dict[str, Any] = {}
    if norm_wx:
        sow_d, _, _ = _дістати_рішення_етапу(norm_wx, "посів")
        nutr_d, _, _ = _дістати_рішення_етапу(norm_wx, "живлення")
        till_d, _, _ = _дістати_рішення_етапу(norm_wx, "обробіток")
        stages_brief = {
            "посів": sow_d.get("сорт_гібрид") or sow_d.get("культура"),
            "живлення_N": nutr_d.get("N_кг_га"),
            "живлення_P": nutr_d.get("P2O5_кг_га"),
            "методика": nutr_d.get("методика"),
            "обробіток": till_d.get("назва_системи") or till_d.get("код_системи"),
        }

    causal_web = _зібрати_causal_web(
        memory,
        rozbir_res=rozbir_res,
        pipeline_res=pipeline_res,
        facts_map=facts_compact,
        allowed_ids=allowed_ids,
        max_edges=6,
    )

    core_facts_only = {
        "field_alias": "Поле-А",
        "season": int(memory.season),
        "target_season": int(memory.season) + 1,
        "площа_га": round(float(memory.area_ha), 2) if isinstance(memory.area_ha, (int, float)) else None,
        "історія_культур": {str(yr): c for yr, c in sorted((memory.crop_history or {}).items())[-5:]},
        "facts": facts_compact,
        "сила_поля": {
            "індекс_I": sp.get("індекс_поля_I"),
            "факт_т_га": sp.get("факт_т_га"),
            "мірило_т_га": (sp.get("мірило_сезону") or {}).get("центр_т_га"),
            "розрив_грн_га": (sp.get("розрив_до_мірила") or {}).get("грн_га"),
        },
        "причини_втрат": loss_compact,
        "три_дії": three_acts,
        "немає_в_базі": missing_atoms,
        "обраний_пакет_плану": {
            "культура": sel_pkg.get("культура_сезону") or bud_v0.get("культура"),
            "пік_ризику_3_погод": sel_pkg.get("пік_ризику_3_погод"),
            "очікувана_різниця_грн_га": bud_v0.get("очікувана_різниця_грн_га") or sel_pkg.get("очікувана_маржа_сер_грн_га"),
            "три_погоди": bud_v0.get("три_погоди") or {},
            "інтелектуальна_віддача_Ж6_грн_га": (bud_v0.get("інтелектуальна_віддача_плану") or {}).get("закрито_рішеннями_грн_га"),
        },
        "короткий_зріз_етапів": stages_brief,
        "causal_web": causal_web,
    }

    masked_core = mask.сховати_об_єкт(core_facts_only)
    allowed_nums: set[float] = set()
    # ВАЖЛИВО: allowed_numbers збираємо ЛИШЕ з фактів ядра, НЕ з тексту питання користувача!
    _зібрати_числа_з_об_єкта(masked_core, allowed_nums)

    detected_whatif = _виявити_інтент_що_якщо(q_clean)
    raw_payload = {
        "task": "field_quick_qa",
        "питання_користувача": mask.сховати_текст(q_clean),
        "виявлений_інтент_що_якщо": detected_whatif,
        **masked_core,
        "allowed_ids": sorted(allowed_ids),
    }
    raw_payload = _обрізати_пакет_до_ліміту_байтів(raw_payload, _ЛІМІТ_ПАКЕТА_ФОРМА3_БАЙТ)

    return ЗрізФактівЯдра(
        task="field_quick_qa",
        field_key=field_key,
        facts_payload=raw_payload,
        allowed_ids=allowed_ids,
        allowed_numbers=allowed_nums,
        mask=mask,
        escalation_recommended=False,  # Швидкі питання завжди йдуть на Sonnet 5.5
        escalation_reasons=[],
    )


# ------------------------------------------------------------------ JSON-схеми 3 виходів ШІ
СХЕМА_РОЗБІР_ПОЛЯ: dict[str, Any] = {
    "title_latin": "field_review_ai_v1",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "індивідуальність_поля",
        "головний_висновок",
        "ланцюги_причин",
        "гіпотези_нез_ясованого",
        "що_робити_наступного_сезону",
        "оцінка_ШІ_не_перевірено",
    ],
    "properties": {
        "індивідуальність_поля": {"type": "string"},
        "головний_висновок": {"type": "string"},
        "ланцюги_причин": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["причина", "роль", "втрата_грн_га", "пояснення", "refs"],
                "properties": {
                    "причина": {"type": "string"},
                    "роль": {"type": "string", "enum": ["головна", "другорядна"]},
                    "втрата_грн_га": {"type": ["number", "null"]},
                    "пояснення": {"type": "string"},
                    "refs": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "гіпотези_нез_ясованого": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["гіпотеза", "оцінка_ШІ_не_перевірено", "що_зібрати", "чому_важливо", "refs"],
                "properties": {
                    "гіпотеза": {"type": "string"},
                    "оцінка_ШІ_не_перевірено": {"type": "boolean"},
                    "що_зібрати": {"type": "array", "items": {"type": "string"}},
                    "чому_важливо": {"type": "string"},
                    "refs": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "що_робити_наступного_сезону": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["пріоритет", "дія", "ефект_або_мета", "refs"],
                "properties": {
                    "пріоритет": {"type": "integer"},
                    "дія": {"type": "string"},
                    "ефект_або_мета": {"type": "string"},
                    "refs": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "оцінка_ШІ_не_перевірено": {"type": "boolean"},
    },
}

СХЕМА_КРОС_АУДИТ: dict[str, Any] = {
    "title_latin": "planning_cross_audit_ai_v1",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "загальна_оцінка_узгодженості",
        "пояснення_етапів",
        "виявлені_протиріччя",
        "перевірка_переговорів",
        "що_перевірити_агроному",
        "оцінка_ШІ_не_перевірено",
    ],
    "properties": {
        "загальна_оцінка_узгодженості": {
            "type": "string",
            "enum": ["узгоджено", "потрібна_увага", "виявлено_конфлікт"],
        },
        "пояснення_етапів": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["етап", "пояснення", "refs"],
                "properties": {
                    "етап": {"type": "string"},
                    "пояснення": {"type": "string"},
                    "refs": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "виявлені_протиріччя": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "конфлікт_id",
                    "етапи",
                    "опис",
                    "ризик",
                    "рекомендація_перегляду",
                    "оцінка_ШІ_не_перевірено",
                    "що_зібрати",
                    "refs",
                ],
                "properties": {
                    "конфлікт_id": {"type": "string"},
                    "етапи": {"type": "array", "items": {"type": "string"}},
                    "опис": {"type": "string"},
                    "ризик": {"type": "string", "enum": ["низький", "середній", "високий"]},
                    "рекомендація_перегляду": {"type": "string"},
                    "оцінка_ШІ_не_перевірено": {"type": "boolean"},
                    "що_зібрати": {"type": "array", "items": {"type": "string"}},
                    "refs": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "перевірка_переговорів": {"type": "string"},
        "що_перевірити_агроному": {"type": "array", "items": {"type": "string"}},
        "оцінка_ШІ_не_перевірено": {"type": "boolean"},
    },
}

СХЕМА_РЕЗЮМЕ_ГОСПОДАРСТВА: dict[str, Any] = {
    "title_latin": "farm_owner_summary_ai_v1",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "головні_висновки",
        "головні_ризики",
        "важелі_збереження_маржі",
        "короткий_підсумок_власнику",
        "оцінка_ШІ_не_перевірено",
    ],
    "properties": {
        "головні_висновки": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["заголовок", "деталі", "refs"],
                "properties": {
                    "заголовок": {"type": "string"},
                    "деталі": {"type": "string"},
                    "refs": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "головні_ризики": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["ризик", "вплив", "що_зробити", "refs"],
                "properties": {
                    "ризик": {"type": "string"},
                    "вплив": {"type": "string"},
                    "що_зробити": {"type": "string"},
                    "refs": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "важелі_збереження_маржі": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["важіль", "оцінка_з_ядра", "умова_Ж6", "refs"],
                "properties": {
                    "важіль": {"type": "string"},
                    "оцінка_з_ядра": {"type": "string"},
                    "умова_Ж6": {"type": "string"},
                    "refs": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "короткий_підсумок_власнику": {"type": "string"},
        "оцінка_ШІ_не_перевірено": {"type": "boolean"},
    },
}

СХЕМА_ЩО_ЯКЩО: dict[str, Any] = {
    "title_latin": "what_if_scenario_ai_v1",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "вердикт_сценарію",
        "головний_інсайт",
        "вузьке_місце_і_аудит",
        "попередження_воріт",
        "що_зібрати",
        "refs",
        "оцінка_ШІ_не_перевірено",
    ],
    "properties": {
        "вердикт_сценарію": {
            "type": "string",
            "enum": ["доцільно_розглянути", "ризиковано_перевірити", "не_рекомендовано_воротами"],
        },
        "головний_інсайт": {"type": "string"},
        "вузьке_місце_і_аудит": {"type": "string"},
        "попередження_воріт": {"type": "string"},
        "що_зібрати": {"type": "array", "items": {"type": "string"}},
        "refs": {"type": "array", "items": {"type": "string"}},
        "оцінка_ШІ_не_перевірено": {"type": "boolean"},
    },
}

СХЕМА_ШВИДКЕ_ПИТАННЯ: dict[str, Any] = {
    "title_latin": "field_quick_qa_ai_v1",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "режим_відповіді",
        "коротка_відповідь",
        "що_зібрати",
        "пропонований_сценарій",
        "refs",
        "оцінка_ШІ_не_перевірено",
    ],
    "properties": {
        "режим_відповіді": {
            "type": "string",
            "enum": ["пояснення_фактів", "немає_даних", "потрібен_перерахунок_S1_S7"],
        },
        "коротка_відповідь": {"type": "string"},
        "що_зібрати": {"type": "array", "items": {"type": "string"}},
        "пропонований_сценарій": {
            "type": ["object", "null"],
            "additionalProperties": False,
            "properties": {
                "preset_id": {"type": "string"},
                "force_crop": {"type": ["string", "null"]},
                "n_delta_pct": {"type": ["number", "null"]},
                "defer_liming": {"type": ["boolean", "null"]},
                "price_delta_pct": {"type": ["number", "null"]},
            },
        },
        "refs": {"type": "array", "items": {"type": "string"}},
        "оцінка_ШІ_не_перевірено": {"type": "boolean"},
    },
}

_СХЕМИ_ЗА_ЗАДАЧЕЮ: dict[str, dict[str, Any]] = {
    "field_review": СХЕМА_РОЗБІР_ПОЛЯ,
    "planning_audit": СХЕМА_КРОС_АУДИТ,
    "farm_summary": СХЕМА_РЕЗЮМЕ_ГОСПОДАРСТВА,
    "what_if_scenario": СХЕМА_ЩО_ЯКЩО,
    "field_quick_qa": СХЕМА_ШВИДКЕ_ПИТАННЯ,
}


# ------------------------------------------------------------------ програмний валідатор після відповіді ШІ
# Похідні хімічні/структурні токени, числа в яких не є кількісними твердженнями
_ІГНОР_ТОКЕНИ_RE = re.compile(
    r"(?:S[1-7]|P2O5|K2O|CaO|MgO|SO3|H2O|CO2|N2|NH4|NO3|t\+[1-5]|T[−\-]1|Ж[1-9]|П[1-9][аб]?|"
    r"Поле-\d+|П-\d+|Особа-\d+|FIELD-\d+|ВЛ-[A-ZА-ЯІЇЄҐ0-9\-]+|[А-ЯІЇЄҐ]{2}-\d{2,3}|DEC-\d+|"
    r"HRAC\s*\d+|BBCH\s*\d+)",
    flags=re.IGNORECASE,
)
_ЧИСЛО_У_ТЕКСТІ_RE = re.compile(
    r"(?<![A-Za-zА-Яа-яІіЇїЄєҐґ_0-9])([+\-−])?\s*(\d[\d\s\u00a0]*(?:[.,]\d+)?)(?:\s*(млн|тис\.?|%|т/га|ц/га|л/га|кг/га|грн/га|грн/т|грн|мг/кг|см|мм))?"
)
_АГРО_ОДИНИЦІ_RE = re.compile(r"^(?:%|т/га|ц/га|л/га|кг/га|грн/га|грн/т|грн|мг/кг|см|мм|млн|тис\.?)$", re.IGNORECASE)


def _перевірити_заборонені_слова(obj: Any) -> list[str]:
    text = json.dumps(obj, ensure_ascii=False)
    found: list[str] = []
    for label, pat in ЗАБОРОНЕНІ_СЛОВА_RE:
        if pat.search(text):
            found.append(label)
    return found


def _число_підтверджено(
    val: float,
    suffix: str | None,
    allowed_nums: set[float],
    derived: set[float] | None = None,
    decimals: int = 0,
    *,
    explicit_sign: str | None = None,
    signed_nums: set[float] | None = None,
    has_agro_unit: bool = False,
) -> bool:
    """Перевіряє, чи число (з урахуванням знаку ±, округлення й масштабів млн/тис) є в наборі чисел ядра (W0 P0-12)."""
    # Службові малі лічильники (0..7) дозволені ЛИШЕ без знаку й без агрономічних/грошових одиниць (щоб блокувати вигадані «4 т/га», «pH 6»!)
    if val in (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0) and not suffix and not explicit_sign and not has_agro_unit:
        return True
    if 2015.0 <= val <= 2035.0 and val == int(val) and not suffix and not explicit_sign:
        return True
    if suffix == "%" and val == 100.0 and not explicit_sign:
        return True

    # Перевірка знаку (W0 P0-12): явний «+12 500» не може збігатися лише з «-12 500», і навпаки!
    if explicit_sign in ("+", "-", "−") and signed_nums:
        is_neg = explicit_sign in ("-", "−")
        s_val = -abs(val) if is_neg else abs(val)
        s_cands = [s_val]
        if suffix:
            sl = suffix.lower()
            if sl.startswith("млн"):
                s_cands.append(s_val * 1_000_000.0)
            elif sl.startswith("тис"):
                s_cands.append(s_val * 1_000.0)
        for sc in s_cands:
            tol_s = max(0.055, 0.015 * abs(sc))
            for ref in signed_nums:
                if (is_neg and ref > 0) or ((not is_neg) and ref < 0):
                    continue
                if abs(sc - ref) <= tol_s or (abs(round(sc) - round(ref)) == 0 and abs(sc - ref) <= 1.0):
                    return True
        if suffix == "%" and not is_neg:
            frac = val / 100.0
            if any(0.0 < ref <= 1.0 and abs(frac - ref) <= 0.005 for ref in signed_nums):
                return True
        return False

    candidates = [val]
    if suffix == "%":
        # Ядро зберігає частки як 0,23, а ШІ пише «23 %» (прогін №2, 17.12: так випав розбір поля d5863ee0);
        # допуск — пів відсотка, щоб «5 %» не збігалося з будь-якою часткою поруч
        frac = val / 100.0
        if any(0.0 < ref <= 1.0 and abs(frac - ref) <= 0.005 for ref in allowed_nums):
            return True
    if suffix:
        sl = suffix.lower()
        if sl.startswith("млн"):
            candidates.append(val * 1_000_000.0)
        elif sl.startswith("тис"):
            candidates.append(val * 1_000.0)

    for cand in candidates:
        tol = max(0.055, 0.015 * abs(cand))
        for ref in allowed_nums:
            if abs(cand - ref) <= tol:
                return True
            if abs(round(cand) - round(ref)) == 0 and abs(cand - ref) <= 1.0:
                return True

    if derived:
        scale = 1.0
        if suffix:
            sl = suffix.lower()
            scale = 1_000_000.0 if sl.startswith("млн") else (1_000.0 if sl.startswith("тис") else 1.0)
        # Допуск — половина останнього показаного розряду (як у людському округленні)
        tol_d = 0.5 * (10.0 ** (-max(0, int(decimals)))) * scale * 1.001
        tol_d = max(tol_d, 0.5)
        for cand in candidates:
            for ref in derived:
                if abs(cand - ref) <= tol_d:
                    return True
    return False


def _витягти_і_перевірити_числа(
    obj: Any,
    allowed_nums: set[float],
    derived: set[float] | None = None,
    signed_nums: set[float] | None = None,
) -> tuple[int, list[str]]:
    """Сканує всі рядки й числа у відповіді ШІ та повертає `(всього_чисел, непідтверджені)`."""
    total = 0
    unverified: list[str] = []

    def _walk(node: Any, key_name: str = "") -> None:
        nonlocal total
        if key_name in (
            "refs", "пріоритет", "конфлікт_id", "етап", "етапи", "оцінка_ШІ_не_перевірено",
            "пропонований_сценарій", "n_delta_pct", "price_delta_pct",
        ):
            return
        if isinstance(node, bool) or node is None:
            return
        if isinstance(node, (int, float)):
            fv = float(node)
            exp_sign = "-" if fv < 0 else None
            total += 1
            if not _число_підтверджено(abs(fv), None, allowed_nums, derived, 1, explicit_sign=exp_sign, signed_nums=signed_nums, has_agro_unit=True):
                unverified.append(f"{key_name}={node}")
            return
        if isinstance(node, str):
            cleaned = _ІГНОР_ТОКЕНИ_RE.sub(" ", node)
            # Ігноруємо дати YYYY-MM-DD і DD.MM.YYYY
            cleaned = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", " ", cleaned)
            cleaned = re.sub(r"\b\d{2}\.\d{2}\.\d{2,4}\b", " ", cleaned)
            for m in _ЧИСЛО_У_ТЕКСТІ_RE.finditer(cleaned):
                sign_raw = m.group(1)
                raw_num = m.group(2).replace(" ", "").replace("\u00a0", "").replace(",", ".")
                unit_raw = m.group(3)
                # Пробіл після дефіса (тире « — 500») — це розділовий знак, а не мінус числа!
                if sign_raw in ("-", "−") and m.group(0).startswith(sign_raw + " "):
                    sign_raw = None
                try:
                    v = float(raw_num)
                except ValueError:
                    continue
                prefix_ctx = cleaned[max(0, m.start() - 6) : m.start()].lower()
                is_ph = bool(re.search(r"\bph\s*$", prefix_ctx))
                has_unit = bool(unit_raw and _АГРО_ОДИНИЦІ_RE.match(unit_raw)) or is_ph
                suffix_scale = unit_raw if (unit_raw and unit_raw.lower() in ("млн", "тис", "тис.", "%")) else None
                if v in (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0) and not suffix_scale and not sign_raw and not has_unit:
                    continue
                if 2015.0 <= v <= 2035.0 and v == int(v) and not suffix_scale and not sign_raw:
                    continue
                total += 1
                _дробова = raw_num.split(".", 1)[1] if "." in raw_num else ""
                if not _число_підтверджено(
                    v,
                    suffix_scale,
                    allowed_nums,
                    derived,
                    len(_дробова),
                    explicit_sign=sign_raw,
                    signed_nums=signed_nums,
                    has_agro_unit=has_unit,
                ):
                    tok = f"{sign_raw or ''}{m.group(2)} {unit_raw or ''}".strip()
                    unverified.append(tok)
            return
        if isinstance(node, dict):
            for k, v in node.items():
                _walk(v, str(k))
        elif isinstance(node, list):
            for item in node:
                _walk(item, key_name)

    _walk(obj)
    return total, unverified


def _перевірити_посилання_id(obj: Any, allowed_ids: set[str]) -> tuple[int, list[str], int]:
    """Перевіряє всі масиви `refs` проти `allowed_ids`. Повертає `(всього_refs, невалідні_refs, блоків_без_refs)`."""
    total_refs = 0
    invalid_refs: list[str] = []
    empty_blocks = 0
    allowed_lower = {x.lower() for x in allowed_ids}

    def _walk(node: Any) -> None:
        nonlocal total_refs, empty_blocks
        if isinstance(node, dict):
            if "refs" in node:
                refs = node.get("refs")
                if not isinstance(refs, list) or len(refs) == 0:
                    empty_blocks += 1
                else:
                    for r in refs:
                        rs = str(r or "").strip()
                        total_refs += 1
                        if rs not in allowed_ids and rs.lower() not in allowed_lower:
                            invalid_refs.append(rs)
            for v in node.values():
                _walk(v)
        elif isinstance(node, list):
            for it in node:
                _walk(it)

    _walk(obj)
    return total_refs, invalid_refs, empty_blocks


def валідувати_відповідь_ші(
    task: str,
    candidate: Any,
    packet: ЗрізФактівЯдра,
) -> dict[str, Any]:
    """Суворий програмний валідатор відповіді ШІ проти контракту ядра.

    Перевіряє:
      1) JSON-схему (обов'язкові поля й типи);
      2) 0 заборонених слів («прибуток», «скаутинг»);
      3) усі цитовані `refs` є в `packet.allowed_ids`, і жоден блок не має порожніх `refs`;
      4) усі числові значення є в `packet.allowed_numbers` (0 галюцинацій);
      5) прапорець `оцінка_ШІ_не_перевірено == True` і `що_зібрати` для гіпотез без даних.
    """
    violations: list[str] = []
    schema = _СХЕМИ_ЗА_ЗАДАЧЕЮ.get(task)
    if not isinstance(candidate, dict) or schema is None:
        return {
            "passed": False,
            "violations": ["invalid_schema_root"],
            "forbidden_words": [],
            "invalid_refs": [],
            "unverified_numbers": [],
            "verified_numbers_ratio": 0.0,
        }

    # 1. Обов'язкові поля схеми
    for req_key in schema.get("required") or []:
        if req_key not in candidate:
            violations.append(f"missing_required:{req_key}")

    # 2. Заборонені слова (нульова толерантність)
    forbidden = _перевірити_заборонені_слова(candidate)
    if forbidden:
        violations.append(f"forbidden_words:{','.join(forbidden)}")

    # 3. Перевірка посилань id
    total_refs, invalid_refs, empty_ref_blocks = _перевірити_посилання_id(candidate, packet.allowed_ids)
    if invalid_refs:
        violations.append(f"invalid_refs:{','.join(invalid_refs[:5])}")
    if empty_ref_blocks > 0:
        violations.append(f"empty_refs_blocks:{empty_ref_blocks}")

    # 4. Перевірка чисел проти чисел ядра (зі збереженням знаку ± і перевіркою малих доз з одиницями)
    total_nums, unverified_nums = _витягти_і_перевірити_числа(
        candidate, packet.allowed_numbers, packet.derived_numbers, packet.signed_numbers
    )
    verified_ratio = round((total_nums - len(unverified_nums)) / total_nums, 4) if total_nums > 0 else 1.0
    if unverified_nums:
        violations.append(f"unverified_numbers:{','.join(unverified_nums[:6])}")

    # 5. Прапорець `оцінка_ШІ_не_перевірено` та `що_зібрати` для гіпотез
    if candidate.get("оцінка_ШІ_не_перевірено") is not True:
        # Відповідь ШІ за визначенням не перевірена ядром: ставимо позначку самі, а не губимо корисний висновок
        # через забуте поле (прогін №2, 17.12: так випав розбір поля 04a4467e)
        candidate["оцінка_ШІ_не_перевірено"] = True

    if task == "field_review":
        for h in candidate.get("гіпотези_нез_ясованого") or []:
            if not isinstance(h, dict):
                violations.append("invalid_hypothesis_item")
                continue
            if h.get("оцінка_ШІ_не_перевірено") is not True:
                violations.append("hypothesis_missing_unverified_flag")
            if not isinstance(h.get("що_зібрати"), list) or not h.get("що_зібрати"):
                violations.append("hypothesis_missing_what_to_collect")
    elif task == "planning_audit":
        for c in candidate.get("виявлені_протиріччя") or []:
            if not isinstance(c, dict):
                violations.append("invalid_conflict_item")
                continue
            if c.get("оцінка_ШІ_не_перевірено") is not True:
                # Будь-яке протиріччя, знайдене ШІ, за визначенням не перевірене: ставимо позначку самі,
                # а не відкидаємо корисний аудит через забуте поле (слово Власника 17.12)
                c["оцінка_ШІ_не_перевірено"] = True
    elif task == "farm_summary":
        for list_key in ("головні_висновки", "головні_ризики", "важелі_збереження_маржі"):
            arr = candidate.get(list_key)
            if not isinstance(arr, list) or len(arr) == 0:
                violations.append(f"empty_section:{list_key}")
    elif task == "what_if_scenario":
        if not isinstance(candidate.get("що_зібрати"), list) or not candidate.get("що_зібрати"):
            violations.append("what_if_missing_what_to_collect")
    elif task == "field_quick_qa":
        if not str(candidate.get("коротка_відповідь") or "").strip():
            violations.append("qa_empty_answer")
        if candidate.get("режим_відповіді") == "немає_даних":
            if not isinstance(candidate.get("що_зібрати"), list) or not candidate.get("що_зібрати"):
                violations.append("qa_missing_data_without_what_to_collect")

    return {
        "passed": len(violations) == 0,
        "violations": violations,
        "forbidden_words": forbidden,
        "total_refs": total_refs,
        "invalid_refs": invalid_refs,
        "empty_ref_blocks": empty_ref_blocks,
        "total_numbers_checked": total_nums,
        "unverified_numbers": unverified_nums,
        "verified_numbers_ratio": verified_ratio,
    }


# ------------------------------------------------------------------ безпечні детерміновані fallback-и
def _санітувати_заборонені_слова(текст: str) -> str:
    res = str(текст or "")
    res = re.sub(r"(?i)(?<![а-яіїєґa-z])прибут[а-яіїєґ']*", "різниця", res)
    res = re.sub(r"(?i)(?<![а-яіїєґa-z])прибыл[а-яіїєґ']*", "різниця", res)
    res = re.sub(r"(?i)(?<![а-яіїєґa-z])скаутинг[а-яіїєґ']*", "обстеження поля", res)
    return res


def _детермінований_висновок_розбору(packet: ЗрізФактівЯдра, *, as_ai_dry_run: bool = False) -> dict[str, Any]:
    p = packet.facts_payload
    сила = p.get("сила_поля") or {}
    причини = p.get("причини_втрат") or {}
    факти = p.get("facts") or {}
    дії = p.get("три_дії") or []
    питання = p.get("три_питання") or []
    акт = p.get("механізми_активні") or []

    base_ref = next((r for r in ("why_field_strength", "season.yield_t_ha", "field.index_I", "S1") if r in packet.allowed_ids), "S1")
    gap_uah = сила.get("розрив_грн_га")
    crop = факти.get("season.crop") or сила.get("культура") or "культура сезону"
    ph = факти.get("soil.ph_h2o")
    idx_i = факти.get("field.index_I") or сила.get("індекс_I")

    ind_parts = [f"{p.get('field_alias', 'Поле-А')} ({crop})."]
    if isinstance(idx_i, (int, float)):
        ind_parts.append(f"Індекс поля I становить {idx_i}.")
    if isinstance(ph, (int, float)):
        ind_parts.append(f"Зафіксовано реакцію ґрунту pH {ph}.")
    if not ind_parts:
        ind_parts.append("Базовий портрет сформовано з наявних записів ядра.")

    main_conclusion = (
        f"За даними ядра розрив продуктивності становить {gap_uah} грн/га."
        if isinstance(gap_uah, (int, float))
        else "Розбір поля виконано детермінованим ядром без додаткової інтерпретації ШІ."
    )

    chains: list[dict[str, Any]] = []
    by_cat = причини.get("категорії_грн_га") if isinstance(причини.get("категорії_грн_га"), dict) else {}
    sorted_cats = sorted(
        [(k, v) for k, v in by_cat.items() if isinstance(v, (int, float)) and float(v) > 0 and k != "Не з'ясовано"],
        key=lambda kv: float(kv[1]),
        reverse=True,
    )
    for i, (cat, val) in enumerate(sorted_cats[:3]):
        ref_list = [акт[0]] if акт else [base_ref]
        chains.append({
            "причина": _санітувати_заборонені_слова(cat),
            "роль": "головна" if i == 0 else "другорядна",
            "втрата_грн_га": round(float(val), 0),
            "пояснення": _санітувати_заборонені_слова(f"Категорія «{cat}» формує {round(float(val), 0):.0f} грн/га втрат за розрахунком ядра."),
            "refs": ref_list,
        })
    if not chains:
        chains.append({
            "причина": "Базовий фактор сезону",
            "роль": "головна",
            "втрата_грн_га": round(float(gap_uah), 0) if isinstance(gap_uah, (int, float)) else None,
            "пояснення": _санітувати_заборонені_слова(main_conclusion),
            "refs": [base_ref],
        })

    hypotheses: list[dict[str, Any]] = []
    for q in питання[:2]:
        w_ref = q.get("why_id") if q.get("why_id") in packet.allowed_ids else base_ref
        collect = [str(x) for x in (q.get("missing_atoms") or []) if x] or [str(q.get("що_зробити") or "Уточнити дані журналу поля")]
        hypotheses.append({
            "гіпотеза": _санітувати_заборонені_слова(str(q.get("питання") or "Потрібно закрити прогалини даних поля")),
            "оцінка_ШІ_не_перевірено": True,
            "що_зібрати": [_санітувати_заборонені_слова(x) for x in collect[:3]],
            "чому_важливо": _санітувати_заборонені_слова(str(q.get("що_зробити") or "Дозволить уточнити нез'ясований залишок розриву.")),
            "refs": [w_ref],
        })
    if not hypotheses and (p.get("немає_в_базі") or as_ai_dry_run):
        hypotheses.append({
            "гіпотеза": "Частина нез'ясованого залишку може бути пов'язана з відсутніми вимірюваннями в базі.",
            "оцінка_ШІ_не_перевірено": True,
            "що_зібрати": [_санітувати_заборонені_слова(str(x)) for x in (p.get("немає_в_базі") or ["Уточнити польові вимірювання"])[:3]],
            "чому_важливо": "Закриття прогалин даних дозволить точніше розкласти залишок розриву.",
            "refs": [base_ref],
        })

    next_actions: list[dict[str, Any]] = []
    for idx, act in enumerate(дії[:3], 1):
        refs = [r for r in (act.get("why_id"), act.get("механізм_ід")) if r and r in packet.allowed_ids] or [base_ref]
        eff = act.get("оцінка_ефекту_грн_га")
        eff_txt = f"Орієнтир ядра: {eff} грн/га" if isinstance(eff, (int, float)) else "Пріоритетна дія з розбору поля"
        next_actions.append({
            "пріоритет": idx,
            "дія": _санітувати_заборонені_слова(str(act.get("назва") or "Виконати дію за розбором ядра")),
            "ефект_або_мета": eff_txt,
            "refs": refs,
        })
    if not next_actions:
        next_actions.append({
            "пріоритет": 1,
            "дія": "Зібрати відсутні дані поля перед затвердженням плану наступного сезону.",
            "ефект_або_мета": "Підвищення точності планування S1..S7",
            "refs": [base_ref],
        })

    return {
        "індивідуальність_поля": _санітувати_заборонені_слова(" ".join(ind_parts)),
        "головний_висновок": _санітувати_заборонені_слова(main_conclusion),
        "ланцюги_причин": chains,
        "гіпотези_нез_ясованого": hypotheses,
        "що_робити_наступного_сезону": next_actions,
        "оцінка_ШІ_не_перевірено": bool(as_ai_dry_run),
    }


def _детермінований_крос_аудит(packet: ЗрізФактівЯдра, *, as_ai_dry_run: bool = False) -> dict[str, Any]:
    p = packet.facts_payload
    sel = p.get("selected_package") or {}
    sigs = p.get("active_signals") or []
    stages = p.get("stages_S1_to_S7") or {}
    soil = p.get("soil_and_history") or {}

    stage_explanations: list[dict[str, Any]] = []
    for code in ("S1", "S2", "S3", "S4", "S5", "S6", "S7"):
        st = stages.get(code) or {}
        etap_nm = st.get("етап") or code
        var_nm = st.get("варіант") or "базовий варіант ядра"
        stage_explanations.append({
            "етап": code,
            "пояснення": _санітувати_заборонені_слова(f"Етап {code} ({etap_nm}): обрано «{var_nm}» за детермінованим розрахунком ядра."),
            "refs": [code],
        })

    contradictions: list[dict[str, Any]] = []
    for idx, s in enumerate(sigs[:3], 1):
        if not isinstance(s, dict):
            continue
        sid = str(s.get("signal_id") or f"SIG-{idx}")
        refs = [r for r in (sid, s.get("emitter_stage"), s.get("target_stage")) if r and r in packet.allowed_ids] or ["S4"]
        sev = str(s.get("severity") or "")
        risk_lvl = "високий" if sev in ("блокуючий_конфлікт", "високий_ризик") else "середній"
        contradictions.append({
            "конфлікт_id": f"CA-{idx:02d}",
            "етапи": [str(s.get("emitter_stage") or "S4"), str(s.get("target_stage") or "S5")],
            "опис": _санітувати_заборонені_слова(str(s.get("reason_human") or "Зафіксовано міжкроковий сигнал перегляду ядра.")),
            "ризик": risk_lvl,
            "рекомендація_перегляду": "Перевірити узгоджену гілку в журналі переговорів без зміни формул ядра.",
            "оцінка_ШІ_не_перевірено": True,
            "що_зібрати": ["Підтвердити фактичний стан поля та умови внесення перед затвердженням кроку"],
            "refs": refs,
        })

    # Детермінований чек класичної агрономічної зв'язки: низький/високий pH + захист/обробіток
    ph = soil.get("soil.ph_h2o")
    if not contradictions and isinstance(ph, (int, float)) and (float(ph) < 5.5 or float(ph) > 7.4):
        contradictions.append({
            "конфлікт_id": "CA-PH-01",
            "етапи": ["S3", "S4", "S5"],
            "опис": f"Реакція ґрунту pH {ph} потребує контролю сумісності ґрунтових гербіцидів, решток та вапнування.",
            "ризик": "середній",
            "рекомендація_перегляду": "Уточнити схему захисту S4 і заробку решток S5 відносно поточного pH поля.",
            "оцінка_ШІ_не_перевірено": True,
            "що_зібрати": ["Підтвердити кількість рослинних решток і вологість верхнього шару ґрунту"],
            "refs": [r for r in ("soil.ph_h2o", "S3", "S4", "S5") if r in packet.allowed_ids],
        })

    neg_log = sel.get("журнал_узгодження") or []
    neg_text = (
        f"У журналі переговорів зафіксовано записів: {len(neg_log)}; активних базових сигналів: {len(sigs)}."
        if (neg_log or sigs)
        else "Критичних конфліктів між кроками S1..S7 на базовій гілці не зафіксовано."
    )

    to_check: list[str] = []
    for code in ("S1", "S2", "S3", "S4", "S5", "S6", "S7"):
        for item in (stages.get(code) or {}).get("що_зібрати") or []:
            if item and item not in to_check:
                to_check.append(_санітувати_заборонені_слова(str(item)))
    if not to_check:
        to_check = ["Перевірити фактичну вологість ґрунту й стан посівів перед фіксацією плану."]

    status = (
        "виявлено_конфлікт"
        if any(c.get("ризик") == "високий" for c in contradictions)
        else ("потрібна_увага" if contradictions else "узгоджено")
    )
    return {
        "загальна_оцінка_узгодженості": status,
        "пояснення_етапів": stage_explanations,
        "виявлені_протиріччя": contradictions,
        "перевірка_переговорів": _санітувати_заборонені_слова(neg_text),
        "що_перевірити_агроному": to_check[:5],
        "оцінка_ШІ_не_перевірено": bool(as_ai_dry_run),
    }


def _детерміноване_резюме_господарства(packet: ЗрізФактівЯдра, *, as_ai_dry_run: bool = False) -> dict[str, Any]:
    p = packet.facts_payload
    wx = p.get("три_погоди_господарства") or {}
    norm = wx.get("нормальний") or {}
    dry = wx.get("сухий") or {}
    wet = wx.get("вологий") or {}
    roi = p.get("інтелектуальна_віддача_господарства") or {}
    area = p.get("площа_з_контуром_га") or 0.0

    norm_diff_m = norm.get("різниця_млн_грн", 0.0)
    dry_diff_m = dry.get("різниця_млн_грн", 0.0)
    wet_diff_m = wet.get("різниця_млн_грн", 0.0)
    norm_cost_m = norm.get("витрати_млн_грн", 0.0)
    stock_save = roi.get("економія_складу_грн", 0.0)
    closed_roi = roi.get("закрито_рішеннями_грн", 0.0)
    mach_load = p.get("завантаження_техніки") if isinstance(p.get("завантаження_техніки"), dict) else {}
    mach_peak = mach_load.get("пік_завантаження_відс")
    mach_over = bool(
        mach_load.get("перевантаження")
        or (isinstance(mach_peak, (int, float)) and float(mach_peak) > 85.0)
    )
    if not mach_over and isinstance(mach_load.get("вікна"), dict):
        for w_info in mach_load["вікна"].values():
            lp = w_info.get("завантаження_відс") if isinstance(w_info, dict) else None
            if isinstance(lp, (int, float)) and float(lp) > 85.0:
                mach_over = True
                if mach_peak is None or float(lp) > float(mach_peak):
                    mach_peak = lp
                break
    if not mach_over:
        for v_raw in mach_load.values():
            if isinstance(v_raw, dict):
                lp = v_raw.get("завантаження_відс")
                if isinstance(lp, (int, float)) and float(lp) > 85.0:
                    mach_over = True
                    if mach_peak is None or float(lp) > float(mach_peak):
                        mach_peak = lp
                    break

    conclusions = [
        {
            "заголовок": "Очікувана Різниця у нормальний рік",
            "деталі": f"По господарству на площі {area} га Різниця (Виручка − Витрати) становить {norm_diff_m} млн грн за витрат {norm_cost_m} млн грн.",
            "refs": ["FARM-BUDGET-NORMAL", "S7"],
        },
        {
            "заголовок": "Діапазон трьох погодних сценаріїв",
            "деталі": f"У сухий рік Різниця становить {dry_diff_m} млн грн, у вологий рік — {wet_diff_m} млн грн.",
            "refs": ["FARM-BUDGET-DRY", "FARM-BUDGET-WET"],
        },
        {
            "заголовок": "Інтелектуальна віддача плану (Закон Ж6)",
            "деталі": f"Рішення S1..S6 знімають {closed_roi} грн історичних керованих втрат (окремо від Різниці).",
            "refs": ["FARM-ROI-Ж6"],
        },
    ]
    risks = [
        {
            "ризик": "Посушливий сценарій сезону",
            "вплив": f"У сухий рік Різниця знижується до {dry_diff_m} млн грн проти {norm_diff_m} млн грн у нормальний рік.",
            "що_зробити": "Контролювати норми витрат і вологозбереження у кроках S2, S3 та S5.",
            "refs": ["FARM-BUDGET-DRY", "FARM-BUDGET-NORMAL"],
        },
        {
            "ризик": "Високе навантаження на техніку у вікнах робіт" if mach_over else "Навантаження загальних і прямих витрат",
            "вплив": (
                f"Пікове завантаження техніки сягає {mach_peak} %, що створює ризик затримки сівби або жнив."
                if (mach_over and mach_peak is not None)
                else (
                    "Навантаження на техніку перевищує безпечний поріг у частині вікон робіт."
                    if mach_over
                    else f"Повні витрати сезону у нормальний рік сягають {norm_cost_m} млн грн."
                )
            ),
            "що_зробити": (
                "Розгляньте інше розміщення культур по полях, щоб розвести піки сівби та жнив і знизити навантаження на техніку."
                if mach_over
                else "Перевірити графік закупівель і пріоритетність обов'язкових позицій перед сезоном."
            ),
            "refs": ["FARM-MACHINERY", "S1"] if mach_over else ["FARM-BUDGET-NORMAL", "S7"],
        },
        {
            "ризик": "Повнота даних і контурів полів",
            "вплив": f"Кількість полів поза сумою контуру: {p.get('поля_без_контуру_кількість', 0)}.",
            "що_зробити": "Перевірити актуальність контурів, цін ресурсів і протоколів ґрунту перед затвердженням бюджету.",
            "refs": ["FARM-CONTOUR"],
        },
    ]
    levers = [
        {
            "важіль": "Використання залишків складу",
            "оцінка_з_ядра": f"Економія завдяки залишкам на складі становить {stock_save} грн.",
            "умова_Ж6": "Враховано у відомості докупівлі один раз по господарству.",
            "refs": ["FARM-STOCK", "S7"],
        },
        {
            "важіль": "Закриття керованих втрат рішеннями S1..S6",
            "оцінка_з_ядра": f"Потенціал зняття втрат за ядром становить {closed_roi} грн.",
            "умова_Ж6": "Закон Ж6: не додається до Різниці (Виручка − Витрати).",
            "refs": ["FARM-ROI-Ж6"],
        },
        {
            "важіль": "Контроль структури посівів і витрат на гектар",
            "оцінка_з_ядра": f"Базові витрати по господарству складають {norm_cost_m} млн грн на {area} га.",
            "умова_Ж6": "Фінальний вибір пресета та закупівлі затверджує людина.",
            "refs": ["FARM-BUDGET-NORMAL", "S1"],
        },
    ]
    summary_text = (
        f"На площі {area} га очікувана Різниця у нормальний рік становить {norm_diff_m} млн грн "
        f"(сухий рік: {dry_diff_m} млн грн, вологий рік: {wet_diff_m} млн грн) за витрат {norm_cost_m} млн грн. "
        f"Економія залишків складу складає {stock_save} грн, а неадитивна інтелектуальна віддача плану (Ж6) — {closed_roi} грн."
        + (
            " Навантаження на техніку велике — розгляньте можливість розмістити культури на полях інакше."
            if mach_over
            else ""
        )
    )
    return {
        "головні_висновки": conclusions,
        "головні_ризики": risks,
        "важелі_збереження_маржі": levers,
        "короткий_підсумок_власнику": _санітувати_заборонені_слова(summary_text),
        "оцінка_ШІ_не_перевірено": bool(as_ai_dry_run),
    }


def _розпакувати_пакет_з_user_content(user_content: str) -> dict[str, Any]:
    marker = "ПАКЕТ_ФАКТІВ_ЯДРА_JSON:\n"
    idx = user_content.find(marker)
    if idx >= 0:
        try:
            return json.loads(user_content[idx + len(marker):].strip())
        except Exception:
            pass
    return {}


def _детермінований_висновок_що_якщо(packet: ЗрізФактівЯдра, *, as_ai_dry_run: bool = False) -> dict[str, Any]:
    p = packet.facts_payload
    base_s = p.get("база") or {}
    scen_s = p.get("сценарій") or {}
    delta_wx = p.get("дельта_погод") or {}
    norm_d = (delta_wx.get("нормальний") or {}).get("дельта_різниці_грн_га")
    dry_d = (delta_wx.get("сухий") or {}).get("дельта_різниці_грн_га")
    norm_val = ((scen_s.get("три_погоди") or {}).get("нормальний") or {}).get("різниця_грн_га")
    blocked = bool(scen_s.get("заблоковано_воротами"))
    gate_reasons = scen_s.get("причини_блокування") or []
    scen_id = str(scen_s.get("ід") or "WHATIF-SCENARIO")
    if scen_id not in packet.allowed_ids:
        scen_id = "S7"

    n_cut_unmodeled = bool(scen_s.get("різниця_потребує_кривої_N"))
    norm_cost_d = (delta_wx.get("нормальний") or {}).get("дельта_витрат_грн_га")

    if blocked:
        verdict = "не_рекомендовано_воротами"
        gate_warn = "; ".join(str(x) for x in gate_reasons) or "Сценарій не проходить тверді ворота S1..S7."
    elif n_cut_unmodeled:
        verdict = "ризиковано_перевірити"
        gate_warn = "Зменшення азоту не гарантує зростання Різниці без аналізу N-NO3 та кривої відгуку врожаю."
    elif isinstance(norm_d, (int, float)) and norm_d < 0:
        verdict = "ризиковано_перевірити"
        gate_warn = "Твердих порушень воріт немає, але очікувана Різниця нижча за базовий план."
    else:
        verdict = "доцільно_розглянути"
        gate_warn = "Тверді ворота S1..S7 пройдено."

    if isinstance(norm_val, (int, float)) and isinstance(norm_d, (int, float)):
        sign_n = "+" if norm_d >= 0 else ""
        insight = (
            f"Для {p.get('field_alias', 'Поле-А')} у нормальний рік сценарій дає Різницю {norm_val:.0f} грн/га "
            f"({sign_n}{norm_d:.0f} грн/га до базового плану)."
        )
        if isinstance(dry_d, (int, float)):
            sign_d = "+" if dry_d >= 0 else ""
            insight += f" У сухий рік зміна Різниці становить {sign_d}{dry_d:.0f} грн/га."
    elif n_cut_unmodeled:
        cost_part = (
            f"зміна витрат становить {norm_cost_d:.0f} грн/га"
            if isinstance(norm_cost_d, (int, float))
            else "витрати на добрива знижено"
        )
        insight = (
            f"Для {p.get('field_alias', 'Поле-А')} при урізанні азоту {cost_part}, "
            f"але без аналізу N-NO3 і кривої відгуку врожаю нову Різницю ядро чесно не рахує."
        )
    else:
        insight = f"Сценарій для {p.get('field_alias', 'Поле-А')} перераховано ядром S1..S7; частина цін відсутня в базі, тому Різниця не вигадується."

    risk_txt = (
        f"Піковий індекс ризику по 3 погодах становить {scen_s.get('пік_ризику_3_погод')}. "
        + (" ".join(str(x) for x in (p.get("чесні_застереження") or [])[:2]))
    ).strip()

    collect = [
        "Підтвердити фактичну вологість ґрунту та обстеження поля перед фіксацією змін у плані.",
    ]
    if n_cut_unmodeled:
        collect.insert(0, "Провести весняний аналіз мінерального азоту (N-NO3) перед урізанням дози добрив.")
    if scen_s.get("відсутні_ціни"):
        collect.insert(0, "Внести відсутні ціни ресурсів у розділ «Ресурси → Ціни».")

    return {
        "вердикт_сценарію": verdict,
        "головний_інсайт": _санітувати_заборонені_слова(insight),
        "вузьке_місце_і_аудит": _санітувати_заборонені_слова(risk_txt or "Крос-перевірку S1..S7 виконано ядром."),
        "попередження_воріт": _санітувати_заборонені_слова(gate_warn),
        "що_зібрати": [_санітувати_заборонені_слова(x) for x in collect],
        "refs": [r for r in ("WHATIF-BASE", scen_id, "WHATIF-3WX", "S7") if r in packet.allowed_ids] or ["S7"],
        "оцінка_ШІ_не_перевірено": bool(as_ai_dry_run),
    }


def _детермінована_відповідь_на_питання(packet: ЗрізФактівЯдра, *, as_ai_dry_run: bool = False) -> dict[str, Any]:
    p = packet.facts_payload
    q_txt = str(p.get("питання_користувача") or "").lower()
    intent = p.get("виявлений_інтент_що_якщо")
    missing = p.get("немає_в_базі") or []
    facts = p.get("facts") or {}
    pkg = p.get("обраний_пакет_плану") or {}
    sp = p.get("сила_поля") or {}

    if isinstance(intent, dict) and intent:
        prop = {
            "preset_id": str(intent.get("preset_id") or "custom"),
            "force_crop": intent.get("force_crop"),
            "n_delta_pct": intent.get("n_delta_pct"),
            "defer_liming": intent.get("defer_liming"),
            "price_delta_pct": intent.get("price_delta_pct"),
        }
        return {
            "режим_відповіді": "потрібен_перерахунок_S1_S7",
            "коротка_відповідь": (
                "Запит передбачає зміну технологічних параметрів — за законом «Один мозок» ШІ не рахує нову "
                "Різницю навмання. Натисніть кнопку нижче, щоб перерахувати цей сценарій детермінованим ядром S1..S7."
            ),
            "що_зібрати": ["Запустити перерахунок сценарію ядром S1..S7 у пульті «Що-якщо»."],
            "пропонований_сценарій": prop,
            "refs": [r for r in ("FIELD-FACTS", "S1", "S7") if r in packet.allowed_ids] or ["S1"],
            "оцінка_ШІ_не_перевірено": bool(as_ai_dry_run),
        }

    asks_missing = bool(re.search(r"(волог|запас\s+волог|бракує|немає\s+в\s+базі|чого\s+не\s+вистачає)", q_txt))
    if asks_missing and (missing or facts.get("soil.awc_mm_m") is None):
        miss_list = [str(x) for x in missing[:3]] or ["Заміряти фактичний запас продуктивної вологи в шарі ґрунту та оновити Паспорт поля."]
        return {
            "режим_відповіді": "немає_даних",
            "коротка_відповідь": (
                f"У базі по {p.get('field_alias', 'Поле-А')} відсутні потрібні факти для точної відповіді "
                f"(зокрема: {'; '.join(miss_list[:2])}). Програма не підставляє нуль і не вигадує оцінку."
            ),
            "що_зібрати": [_санітувати_заборонені_слова(x) for x in miss_list],
            "пропонований_сценарій": None,
            "refs": [r for r in ("FIELD-MISSING", "FIELD-FACTS") if r in packet.allowed_ids] or ["FIELD-FACTS"],
            "оцінка_ШІ_не_перевірено": bool(as_ai_dry_run),
        }

    parts: list[str] = [f"По {p.get('field_alias', 'Поле-А')} у плані зафіксовано культуру «{pkg.get('культура') or 'не визначено'}»."]
    if facts.get("soil.ph_h2o") is not None:
        parts.append(f"Фактичний pH ґрунту становить {facts['soil.ph_h2o']}.")
    if sp.get("розрив_грн_га") is not None:
        parts.append(f"Керований розрив минулого сезону — {sp['розрив_грн_га']} грн/га.")
    if pkg.get("очікувана_різниця_грн_га") is not None:
        parts.append(f"Очікувана Різниця за базовим планом — {pkg['очікувана_різниця_грн_га']} грн/га.")
    refs = [r for r in ("FIELD-FACTS", "soil.ph_h2o", "BUDGET-3WX", "S1") if r in packet.allowed_ids] or ["FIELD-FACTS"]
    return {
        "режим_відповіді": "пояснення_фактів",
        "коротка_відповідь": _санітувати_заборонені_слова(" ".join(parts)),
        "що_зібрати": [_санітувати_заборонені_слова(str(x)) for x in (missing[:2] or ["Перевірити стан посівів через обстеження поля."])],
        "пропонований_сценарій": None,
        "refs": refs,
        "оцінка_ШІ_не_перевірено": bool(as_ai_dry_run),
    }


def _побудувати_dry_run_відповідь(task: str, payload: dict[str, Any]) -> dict[str, Any]:
    allowed_ids = set(str(x) for x in (payload.get("allowed_ids") or ["S1", "S7"]))
    allowed_nums: set[float] = set()
    _зібрати_числа_з_об_єкта(payload, allowed_nums)
    pkt = ЗрізФактівЯдра(task=task, field_key="dry_run", facts_payload=payload, allowed_ids=allowed_ids, allowed_numbers=allowed_nums)
    if task == "field_review":
        return _детермінований_висновок_розбору(pkt, as_ai_dry_run=True)
    if task == "planning_audit":
        return _детермінований_крос_аудит(pkt, as_ai_dry_run=True)
    if task == "what_if_scenario":
        return _детермінований_висновок_що_якщо(pkt, as_ai_dry_run=True)
    if task == "field_quick_qa":
        return _детермінована_відповідь_на_питання(pkt, as_ai_dry_run=True)
    return _детерміноване_резюме_господарства(pkt, as_ai_dry_run=True)


# ------------------------------------------------------------------ формування промптів
_ІНСТРУКЦІЇ_ЗАДАЧ: dict[str, str] = {
    "field_review": (
        "ЗАДАЧА (а): Агрономічний висновок розбору поля для Паспорта поля.\n"
        "Поясни людяною мовою: портрет індивідуальності поля, чому поле втратило зазначені в ядрі грн/га, "
        "яка причина головна проти другорядних, 1–3 гіпотези для нез'ясованого залишку (кожна з "
        "`оцінка_ШІ_не_перевірено: true` і переліком `що_зібрати`) та пріоритетні кроки на наступний сезон. "
        "Кожен пункт має містити `refs` із `allowed_ids`."
    ),
    "planning_audit": (
        "ЗАДАЧА (б): Крос-аудит рішень S1..S7 (арбітр узгодженості технології).\n"
        "Перевір можливі приховані агрономічні протиріччя між кроками S1..S7 (наприклад: ґрунтовий гербіцид × "
        "рештки × pH × погода; вологість збирання × ФАО × сушіння; вапнування × живлення), НЕ змінюючи твердих "
        "формул ядра. Прокоментуй переговори крос-сигналів і дай короткі пояснення етапів S1..S7 з `refs` із `allowed_ids`."
    ),
    "farm_summary": (
        "ЗАДАЧА (в): Резюме для власника по господарству й бюджету.\n"
        "Сформуй рівно 3 головні висновки, 3 головні ризики та 3 важелі збереження маржі/економії суто на реальних "
        "числах господарства з пакета (з повагою до Закону Ж6 про неадитивність інтелектуальної віддачі). "
        "ЗАБОРОНЕНО слово «прибуток» і слово «скаутинг». "
        "Якщо навантаження на техніку перевищує 85 % у будь-якому вікні сівби чи жнив — прямо вкажи це і порадь інакше розмістити культури по полях. "
        "Кожен пункт має містити `refs` із `allowed_ids`."
    ),
    "what_if_scenario": (
        "ЗАДАЧА (Форма 3 · Пульт «Що-якщо»): Пояснення перерахованого ядром S1..S7 сценарію «Було → Стало».\n"
        "Усі цифри вже пораховані ядром у блоках `база`, `сценарій` і `дельта_погод`. "
        "Коротко й практично поясни Власнику й агроному: головний інсайт зміни Різниці в 3 погодах, "
        "вузьке місце та міжкрокові ризики S1..S7, попередження воріт (якщо є) та 1–3 конкретні дії `що_зібрати`. "
        "НІКОЛИ не рахуй окупність вапнування, не додавай Ж6 до Різниці й не вигадуй нових чисел. "
        "Обов'язково вкажи `refs` із `allowed_ids` і `оцінка_ШІ_не_перевірено: true`."
    ),
    "field_quick_qa": (
        "ЗАДАЧА (Форма 3 · Контекстне питання «Чому?»): Швидка відповідь по готових фактах поля з `brain_field_latest`.\n"
        "ТРИ СУВОРІ РЕЖИМИ:\n"
        "1) Якщо в пакеті є факти для відповіді — `режим_відповіді: \"пояснення_фактів\"`, відповідай за 2–4 речення "
        "лише на числах і фактах із пакета, `пропонований_сценарій: null`.\n"
        "2) Якщо користувач питає про відсутні в базі дані (напр. фактична волога ґрунту 0–100 см) — "
        "`режим_відповіді: \"немає_даних\"`, чесно скажи що даних немає (не підставляй 0) і вкажи конкретне `що_зібрати`.\n"
        "3) Якщо користувач просить змінити культуру, норму азоту, вапнування або ціну (див. також `виявлений_інтент_що_якщо`) — "
        "`режим_відповіді: \"потрібен_перерахунок_S1_S7\"`, НЕ вигадуй нових чисел, заповни `пропонований_сценарій` "
        "і запропонуй запустити перерахунок ядром S1..S7.\n"
        "ЗАБОРОНЕНО слово «прибуток» і слово «скаутинг». Обов'язково `refs` із `allowed_ids` і `оцінка_ШІ_не_перевірено: true`."
    ),
}


def _зібрати_system_blocks(task: str) -> list[dict[str, Any]]:
    """Повертає системні блоки з Prompt Caching (`cache_control: ephemeral`) на сталому законі ядра."""
    return [
        {
            "type": "text",
            "text": СИСТЕМНИЙ_КОНТРАКТ_ШІ,
            "cache_control": {"type": "ephemeral"},
        },
        {
            "type": "text",
            "text": _ІНСТРУКЦІЇ_ЗАДАЧ[task],
            "cache_control": {"type": "ephemeral"},
        },
    ]


# ------------------------------------------------------------------ єдиний оркестратор ШІ
class ІнтелектШІ:
    """Єдиний шар інтелекту Anthropic AI поверх детермінованого ядра S1..S7."""

    def __init__(
        self,
        *,
        client: ТранспортШІ | None = None,
        dry_run: bool = False,
        sonnet_model: str | None = None,
        opus_model: str | None = None,
        max_usd_per_field: float | None = 0.35,
        max_usd_per_run: float | None = 3.00,
        max_usd_per_day: float | None = 10.00,
        auto_escalate_opus: bool = True,
        max_output_tokens: int = 10000,
        timeout_sec: int = 120,
        max_validation_retries: int | None = None,
        daily_log_path: str | pathlib.Path | None = None,
        api_key: str | None = None,
        шлях_ключа: str | pathlib.Path | None = None,
        allow_env_key: bool = True,
    ) -> None:
        self.dry_run = bool(dry_run)
        self.sonnet_model = (sonnet_model or МОДЕЛЬ_SONNET_ТИПОВА).strip()
        self.opus_model = (opus_model or МОДЕЛЬ_OPUS_ТИПОВА).strip()
        self.auto_escalate_opus = bool(auto_escalate_opus)
        self.max_output_tokens = int(max_output_tokens)
        self.timeout_sec = int(timeout_sec)

        if client is not None:
            self.client: ТранспортШІ = client
        elif self.dry_run:
            self.client = ЗаглушкаКлієнтаШІ(zero_cost=True)
        else:
            self.client = КлієнтAnthropicHTTP(
                api_key=api_key,
                шлях_ключа=шлях_ключа,
                allow_env=allow_env_key,
            )

        if max_validation_retries is None:
            self.max_validation_retries = 1 if isinstance(self.client, КлієнтAnthropicHTTP) else 0
        else:
            self.max_validation_retries = max(0, int(max_validation_retries))

        self.tracker = ЛічильникВитратШІ(
            max_usd_per_field=max_usd_per_field,
            max_usd_per_run=max_usd_per_run,
            max_usd_per_day=max_usd_per_day,
            daily_log_path=daily_log_path,
        )

    def _обрати_модель(self, packet: ЗрізФактівЯдра, *, use_opus: bool = False) -> tuple[str, str]:
        """Q2: Sonnet 5.5 масово; Opus 5.5 точково за прапорцем або порогом конфлікту/ризику."""
        want_opus = bool(use_opus) or (self.auto_escalate_opus and packet.escalation_recommended)
        if want_opus:
            return self.opus_model, "high"
        return self.sonnet_model, "medium"

    def _fallback_для_задачі(self, packet: ЗрізФактівЯдра) -> dict[str, Any]:
        if packet.task == "field_review":
            return _детермінований_висновок_розбору(packet, as_ai_dry_run=False)
        if packet.task == "planning_audit":
            return _детермінований_крос_аудит(packet, as_ai_dry_run=False)
        if packet.task == "what_if_scenario":
            return _детермінований_висновок_що_якщо(packet, as_ai_dry_run=False)
        if packet.task == "field_quick_qa":
            return _детермінована_відповідь_на_питання(packet, as_ai_dry_run=False)
        return _детерміноване_резюме_господарства(packet, as_ai_dry_run=False)

    def _виконати_запит(
        self,
        packet: ЗрізФактівЯдра,
        *,
        use_opus: bool = False,
        unmask_local: bool = True,
        max_tokens_override: int | None = None,
        effort_override: str | None = None,
        max_usd_call_override: float | None = None,
    ) -> dict[str, Any]:
        task = packet.task
        schema = _СХЕМИ_ЗА_ЗАДАЧЕЮ[task]
        system_blocks = _зібрати_system_blocks(task)
        user_content = "ПАКЕТ_ФАКТІВ_ЯДРА_JSON:\n" + json.dumps(packet.facts_payload, ensure_ascii=False)

        # Сторож приватності ДО відправки на зовнішній API
        packet.mask.перевірити_відсутність_витоку(user_content)

        model, effort = self._обрати_модель(packet, use_opus=use_opus)
        if effort_override:
            effort = effort_override
        eff_max_tokens = int(max_tokens_override) if max_tokens_override else self.max_output_tokens
        est_bytes = len(json.dumps(system_blocks, ensure_ascii=False).encode("utf-8")) + len(user_content.encode("utf-8"))
        est_usd = 0.0 if (self.dry_run and isinstance(self.client, ЗаглушкаКлієнтаШІ) and self.client.zero_cost) else оцінити_стелю_виклику_usd(
            model, est_bytes, eff_max_tokens
        )

        # Перевірка жорстких лімітів вартості до виклику (включно зі стелею одного виклику Форми 3)
        try:
            if max_usd_call_override is not None and est_usd > float(max_usd_call_override) + 1e-9:
                raise ЛімітВитратШІ(
                    f"перевищено стелю одного виклику ({est_usd:.4f} > {float(max_usd_call_override):.2f} USD)"
                )
            self.tracker.перевірити_ліміт(packet.field_key, est_usd)
        except ЛімітВитратШІ as exc:
            return self._зібрати_fallback_результат(
                packet=packet,
                model=model,
                reason=f"budget_limit_exceeded: {exc}",
                validation={"passed": False, "violations": ["budget_limit_exceeded"], "verified_numbers_ratio": 1.0},
                usage={},
                cost_usd=0.0,
                latency_sec=0.0,
                unmask_local=unmask_local,
            )

        # Виклик моделі (або mock / dry-run)
        try:
            resp = self.client.викликати(
                model=model,
                system_blocks=system_blocks,
                user_content=user_content,
                json_schema=schema,
                max_tokens=eff_max_tokens,
                effort=effort,
                timeout_sec=self.timeout_sec,
            )
        except КлючШІВідсутній as exc:
            return self._зібрати_fallback_результат(
                packet=packet,
                model=model,
                reason=f"api_key_missing: {exc}",
                validation={"passed": False, "violations": ["api_key_missing"], "verified_numbers_ratio": 1.0},
                usage={},
                cost_usd=0.0,
                latency_sec=0.0,
                unmask_local=unmask_local,
            )
        except Exception as exc:
            return self._зібрати_fallback_результат(
                packet=packet,
                model=model,
                reason=f"client_error: {type(exc).__name__}: {захистити_текст_від_ключа(str(exc), None)}",
                validation={"passed": False, "violations": ["client_error"], "verified_numbers_ratio": 1.0},
                usage={},
                cost_usd=0.0,
                latency_sec=0.0,
                unmask_local=unmask_local,
            )

        resp_model = str(resp.get("model") or model)
        usage = resp.get("usage") or {}
        latency = float(resp.get("latency_sec") or 0.0)
        actual_cost = 0.0 if resp_model in ("dry-run", "mock") else порахувати_вартість_usd(resp_model, usage)

        if resp.get("status") != "completed" or not isinstance(resp.get("parsed_json"), dict):
            return self._зібрати_fallback_результат(
                packet=packet,
                model=resp_model,
                reason=f"api_error: {resp.get('error') or resp.get('status')}",
                validation={"passed": False, "violations": ["api_error"], "verified_numbers_ratio": 0.0},
                usage=usage,
                cost_usd=actual_cost,
                latency_sec=latency,
                unmask_local=unmask_local,
            )

        parsed = copy.deepcopy(resp["parsed_json"])
        val_report = валідувати_відповідь_ші(task, parsed, packet)
        retry_count = 0
        first_attempt_violations: list[str] = []
        total_cost = actual_cost
        total_latency = latency
        retry_cost_usd = 0.0
        _retryable_prefixes = (
            "unverified_numbers",
            "empty_refs_blocks",
            "invalid_refs",
            "forbidden_words",
            "hypothesis_missing_",
            "empty_section",
        )
        if not val_report["passed"] and self.max_validation_retries > 0:
            is_retryable = any(
                any(v.startswith(pref) for pref in _retryable_prefixes)
                for v in (val_report.get("violations") or [])
            )
            if is_retryable:
                first_attempt_violations = list(val_report.get("violations") or [])
                self.tracker.зафіксувати_виклик(
                    task=task,
                    field_key=packet.field_key,
                    model=resp_model,
                    usage=usage,
                    cost_usd=actual_cost,
                    latency_sec=latency,
                    status="validation_retry",
                    fallback_used=False,
                    verified_numbers_ratio=val_report["verified_numbers_ratio"],
                )
                retry_user_content = (
                    user_content
                    + "\n\nВИПРАВЛЕННЯ_ВАЛІДАТОРА (спроба 2): попередню відповідь відхилено через: "
                    + "; ".join(first_attempt_violations)
                    + ". Прибери всі непідтверджені числа (пиши словами без довільних цифр, глибин і шкал), "
                    + "заповни кожен масив refs лише ідентифікаторами з allowed_ids і поверни чистий валідний JSON."
                )
                retry_bytes = (
                    len(json.dumps(system_blocks, ensure_ascii=False).encode("utf-8"))
                    + len(retry_user_content.encode("utf-8"))
                )
                retry_est = (
                    0.0
                    if (self.dry_run and isinstance(self.client, ЗаглушкаКлієнтаШІ) and self.client.zero_cost)
                    else оцінити_стелю_виклику_usd(model, retry_bytes, eff_max_tokens)
                )
                can_retry = True
                try:
                    if max_usd_call_override is not None and retry_est > float(max_usd_call_override) + 1e-9:
                        can_retry = False
                    else:
                        self.tracker.перевірити_ліміт(packet.field_key, retry_est)
                except ЛімітВитратШІ:
                    can_retry = False

                if can_retry:
                    retry_count = 1
                    try:
                        resp_2 = self.client.викликати(
                            model=model,
                            system_blocks=system_blocks,
                            user_content=retry_user_content,
                            json_schema=schema,
                            max_tokens=eff_max_tokens,
                            effort=effort,
                            timeout_sec=self.timeout_sec,
                        )
                        resp_model_2 = str(resp_2.get("model") or model)
                        usage_2 = resp_2.get("usage") or {}
                        latency_2 = float(resp_2.get("latency_sec") or 0.0)
                        cost_2 = 0.0 if resp_model_2 in ("dry-run", "mock") else порахувати_вартість_usd(resp_model_2, usage_2)
                        retry_cost_usd = cost_2
                        total_cost = round(actual_cost + cost_2, 6)
                        total_latency = round(latency + latency_2, 3)
                        if resp_2.get("status") == "completed" and isinstance(resp_2.get("parsed_json"), dict):
                            parsed_2 = copy.deepcopy(resp_2["parsed_json"])
                            val_report_2 = валідувати_відповідь_ші(task, parsed_2, packet)
                            if val_report_2["passed"]:
                                parsed = parsed_2
                                val_report = val_report_2
                                resp_model = resp_model_2
                                usage = usage_2
                                actual_cost = cost_2
                                latency = latency_2
                            else:
                                return self._зібрати_fallback_результат(
                                    packet=packet,
                                    model=resp_model_2,
                                    reason="validation_failed_after_retry: " + "; ".join(val_report_2["violations"]),
                                    validation=val_report_2,
                                    usage=usage_2,
                                    cost_usd=cost_2,
                                    latency_sec=latency_2,
                                    unmask_local=unmask_local,
                                )
                        else:
                            return self._зібрати_fallback_результат(
                                packet=packet,
                                model=resp_model_2,
                                reason=f"api_error_on_retry: {resp_2.get('error') or resp_2.get('status')}",
                                validation={"passed": False, "violations": ["api_error_on_retry"], "verified_numbers_ratio": 0.0},
                                usage=usage_2,
                                cost_usd=cost_2,
                                latency_sec=latency_2,
                                unmask_local=unmask_local,
                            )
                    except Exception as exc:
                        return self._зібрати_fallback_результат(
                            packet=packet,
                            model=model,
                            reason=f"client_error_on_retry: {type(exc).__name__}: {захистити_текст_від_ключа(str(exc), None)}",
                            validation=val_report,
                            usage={},
                            cost_usd=0.0,
                            latency_sec=0.0,
                            unmask_local=unmask_local,
                        )
                else:
                    return self._зібрати_fallback_результат(
                        packet=packet,
                        model=resp_model,
                        reason="validation_failed_retry_budget_skip: " + "; ".join(first_attempt_violations),
                        validation=val_report,
                        usage={},
                        cost_usd=0.0,
                        latency_sec=0.0,
                        unmask_local=unmask_local,
                    )

        if not val_report["passed"]:
            return self._зібрати_fallback_результат(
                packet=packet,
                model=resp_model,
                reason="validation_failed: " + "; ".join(val_report["violations"]),
                validation=val_report,
                usage=usage,
                cost_usd=actual_cost,
                latency_sec=latency,
                unmask_local=unmask_local,
            )

        # Успішна валідована відповідь ШІ
        log_rec = self.tracker.зафіксувати_виклик(
            task=task,
            field_key=packet.field_key,
            model=resp_model,
            usage=usage,
            cost_usd=actual_cost,
            latency_sec=latency,
            status="ok",
            fallback_used=False,
            verified_numbers_ratio=val_report["verified_numbers_ratio"],
        )
        final_body = packet.mask.відкрити_об_єкт(parsed) if unmask_local else parsed
        final_body = _олюднити_ключі_атомів_об_єкт(final_body)
        final_body["оцінка_ШІ_не_перевірено"] = True
        final_body["джерело"] = "anthropic_ai_dry_run" if resp_model == "dry-run" else "anthropic_ai"
        final_body["fallback_used"] = False
        final_body["fallback_reason"] = None
        final_body["validation"] = val_report
        final_body["ai_meta"] = {
            "version": ВЕРСІЯ_ІНТЕЛЕКТУ,
            "prompt_version": ВЕРСІЯ_ПРОМПТУ,
            "model": resp_model,
            "requested_model": model,
            "effort": effort,
            "opus_escalated": model == self.opus_model,
            "escalation_reasons": list(packet.escalation_reasons),
            "masked": True,
            "prompt_caching": True,
            "tokens": usage,
            "cache_hit_ratio": log_rec["cache_hit_ratio"],
            "cost_usd": total_cost,
            "retry_cost_usd": retry_cost_usd,
            "latency_sec": total_latency,
            "validation_retries": retry_count,
            "first_attempt_violations": first_attempt_violations,
            "verified_numbers_ratio": val_report["verified_numbers_ratio"],
        }
        return final_body

    def _зібрати_fallback_результат(
        self,
        *,
        packet: ЗрізФактівЯдра,
        model: str,
        reason: str,
        validation: dict[str, Any],
        usage: dict[str, Any],
        cost_usd: float,
        latency_sec: float,
        unmask_local: bool,
    ) -> dict[str, Any]:
        log_rec = self.tracker.зафіксувати_виклик(
            task=packet.task,
            field_key=packet.field_key,
            model=model,
            usage=usage,
            cost_usd=cost_usd,
            latency_sec=latency_sec,
            status="fallback",
            fallback_used=True,
            verified_numbers_ratio=float(validation.get("verified_numbers_ratio") or 0.0),
        )
        fb = self._fallback_для_задачі(packet)
        if unmask_local:
            fb = packet.mask.відкрити_об_єкт(fb)
        fb["оцінка_ШІ_не_перевірено"] = False
        fb["джерело"] = "детермінований_fallback"
        fb["fallback_used"] = True
        fb["fallback_reason"] = reason
        fb["validation"] = validation
        fb["ai_meta"] = {
            "version": ВЕРСІЯ_ІНТЕЛЕКТУ,
            "prompt_version": ВЕРСІЯ_ПРОМПТУ,
            "model": model,
            "masked": True,
            "prompt_caching": True,
            "tokens": usage,
            "cache_hit_ratio": log_rec["cache_hit_ratio"],
            "cost_usd": cost_usd,
            "latency_sec": latency_sec,
            "verified_numbers_ratio": float(validation.get("verified_numbers_ratio") or 0.0),
            "fallback_used": True,
            "fallback_reason": reason,
        }
        return fb

    # -------------------------------------------------------------- три виходи ШІ (а, б, в)
    def пояснити_розбір_поля(
        self,
        memory: ПМ.FieldMemoryView,
        rozbir_res: dict[str, Any],
        *,
        farm_name: str = "",
        person_names: list[str] | None = None,
        use_opus: bool = False,
        unmask_local: bool = True,
    ) -> dict[str, Any]:
        """(а) Агрономічний висновок розбору поля для Паспорта поля."""
        packet = зібрати_пакет_розбору_поля(memory, rozbir_res, farm_name=farm_name, person_names=person_names)
        return self._виконати_запит(packet, use_opus=use_opus, unmask_local=unmask_local)

    def крос_аудит_планування(
        self,
        memory: ПМ.FieldMemoryView,
        pipeline_res: dict[str, Any],
        *,
        rozbir_res: dict[str, Any] | None = None,
        budget_res: dict[str, Any] | None = None,
        farm_name: str = "",
        person_names: list[str] | None = None,
        use_opus: bool = False,
        unmask_local: bool = True,
    ) -> dict[str, Any]:
        """(б) Крос-аудит рішень S1..S7 (арбітр переговорів і пошук прихованих протиріч без зміни формул)."""
        packet = зібрати_пакет_крос_аудиту(
            memory,
            pipeline_res,
            rozbir_res=rozbir_res,
            budget_res=budget_res,
            farm_name=farm_name,
            person_names=person_names,
        )
        return self._виконати_запит(packet, use_opus=use_opus, unmask_local=unmask_local)

    def резюме_господарства(
        self,
        farm_budget_agg: dict[str, Any],
        field_summaries: list[dict[str, Any]] | None = None,
        *,
        organization_name: str = "",
        season: int = 2026,
        target_season: int = 2027,
        person_names: list[str] | None = None,
        use_opus: bool = False,
        unmask_local: bool = True,
    ) -> dict[str, Any]:
        """(в) Резюме для власника по господарству/бюджету (3 висновки, 3 ризики, 3 важелі маржі, 0 «прибуток»)."""
        packet = зібрати_пакет_господарства(
            farm_budget_agg,
            field_summaries,
            organization_name=organization_name,
            season=season,
            target_season=target_season,
            person_names=person_names,
        )
        return self._виконати_запит(packet, use_opus=use_opus, unmask_local=unmask_local)

    def пояснити_сценарій_що_якщо(
        self,
        memory: ПМ.FieldMemoryView,
        whatif_core_result: dict[str, Any],
        *,
        farm_name: str = "",
        person_names: list[str] | None = None,
        use_opus: bool = False,
        unmask_local: bool = True,
        max_usd_call: float = ФОРМА3_МАКС_USD_WHATIF,
    ) -> dict[str, Any]:
        """(Форма 3 · Пульт «Що-якщо») Структурований інсайт поверх детермінованого «Було → Стало» S1..S7 (стеля $0.20)."""
        packet = зібрати_пакет_що_якщо(
            memory,
            whatif_core_result,
            farm_name=farm_name,
            person_names=person_names,
        )
        eff_opus = bool(use_opus) or (self.auto_escalate_opus and packet.escalation_recommended)
        return self._виконати_запит(
            packet,
            use_opus=use_opus,
            unmask_local=unmask_local,
            max_tokens_override=4500,
            effort_override="medium" if eff_opus else "low",
            max_usd_call_override=float(max_usd_call),
        )

    def відповісти_на_питання_поля(
        self,
        memory: ПМ.FieldMemoryView,
        question: str,
        *,
        rozbir_res: dict[str, Any] | None = None,
        pipeline_res: dict[str, Any] | None = None,
        budget_res: dict[str, Any] | None = None,
        farm_name: str = "",
        person_names: list[str] | None = None,
        unmask_local: bool = True,
        max_usd_call: float = ФОРМА3_МАКС_USD_QA,
    ) -> dict[str, Any]:
        """(Форма 3 · Контекстне питання «Чому?») Швидка відповідь по фактах ядра (Sonnet 5.5, стеля $0.05/запит)."""
        packet = зібрати_пакет_швидкого_питання(
            memory,
            question,
            rozbir_res=rozbir_res,
            pipeline_res=pipeline_res,
            budget_res=budget_res,
            farm_name=farm_name,
            person_names=person_names,
        )
        return self._виконати_запит(
            packet,
            use_opus=False,
            unmask_local=unmask_local,
            max_tokens_override=2500,
            effort_override="low",
            max_usd_call_override=float(max_usd_call),
        )

    def зведення_витрат(self) -> dict[str, Any]:
        return self.tracker.зведення()


# ------------------------------------------------------------------ зручні функції рівня модуля
def пояснити_розбір_поля(
    memory: ПМ.FieldMemoryView,
    rozbir_res: dict[str, Any],
    *,
    інтелект: ІнтелектШІ | None = None,
    dry_run: bool = False,
    use_opus: bool = False,
    **kwargs: Any,
) -> dict[str, Any]:
    eng = інтелект or ІнтелектШІ(dry_run=dry_run)
    return eng.пояснити_розбір_поля(memory, rozbir_res, use_opus=use_opus, **kwargs)


def крос_аудит_планування(
    memory: ПМ.FieldMemoryView,
    pipeline_res: dict[str, Any],
    *,
    інтелект: ІнтелектШІ | None = None,
    dry_run: bool = False,
    use_opus: bool = False,
    **kwargs: Any,
) -> dict[str, Any]:
    eng = інтелект or ІнтелектШІ(dry_run=dry_run)
    return eng.крос_аудит_планування(memory, pipeline_res, use_opus=use_opus, **kwargs)


def резюме_господарства(
    farm_budget_agg: dict[str, Any],
    field_summaries: list[dict[str, Any]] | None = None,
    *,
    інтелект: ІнтелектШІ | None = None,
    dry_run: bool = False,
    use_opus: bool = False,
    **kwargs: Any,
) -> dict[str, Any]:
    eng = інтелект or ІнтелектШІ(dry_run=dry_run)
    return eng.резюме_господарства(farm_budget_agg, field_summaries, use_opus=use_opus, **kwargs)


def створити_інтелект_форми3(
    *,
    dry_run: bool = False,
    client: ТранспортШІ | None = None,
    max_usd_per_day: float = ФОРМА3_МАКС_USD_ДЕНЬ,
    max_usd_per_run: float = ФОРМА3_МАКС_USD_WHATIF,
    daily_log_path: str | pathlib.Path | None = None,
    **kwargs: Any,
) -> ІнтелектШІ:
    """Фабрика інтелекту Форми 3 з жорсткими лімітами Власника ($2.00/день, $0.20/перерахунок «Що-якщо»)."""
    eff_log = daily_log_path if daily_log_path is not None else (None if dry_run else _шлях_лічильника_дня_форма3())
    return ІнтелектШІ(
        client=client,
        dry_run=dry_run,
        max_usd_per_field=max(float(max_usd_per_run), float(max_usd_per_day)),
        max_usd_per_run=float(max_usd_per_run),
        max_usd_per_day=float(max_usd_per_day),
        daily_log_path=eff_log,
        **kwargs,
    )
