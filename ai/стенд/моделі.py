# -*- coding: utf-8 -*-
"""Одна точка заміни постачальника моделі для стенду Е5.

`запит(роль, повідомлення, інструменти, схема, …)` → `Відповідь`. Хто відповідає за роль — `ПОСТАЧАЛЬНИКИ`
(змінна середовища `FF_AI_<РОЛЬ>` = «openai:<модель>» | «заглушка» перекриває). Слово Власника 08.12 «Поки GPT»:
аналітик тимчасово — GPT; з ключем Anthropic (`FieldFactor/SKY_CORE_AI/Anthropic`) — аналітик Claude, розбори
повторити. Рецензент — окремий виклик з іншою роллю й підказкою, без міркувань аналітика.

Повідомлення — у форматі елементів Responses API (role/content, function_call, function_call_output); так само
їх приймає заглушка. Кожен виклик: стеля вартості → перевірка ліміту стенду ($100, `робота/_ai_стенд/витрати.json`)
→ виклик → фактична вартість → рядок журналу JSONL (вхід, вихід, токени, $, час). Ключ читається зі сховища
Windows і ніде не друкується.
"""
from __future__ import annotations

import ctypes
import datetime as _dt
import json
import os
import pathlib
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

from ai.інструменти.ядро import тека_стенду

# $ за 1 млн токенів (вхід, вихід). Джерело — проба 06.12 (виклик.py); офіційну сторінку цін не звірено.
# Кешований вхід рахуємо за повною ціною — облік із запасом (справжні витрати можуть бути нижчими).
ЦІНИ = {"gpt-6.2-astra": (8.0, 40.0), "gpt-6.2-sol": (2.0, 10.0), "заглушка": (0.0, 0.0),
        # Anthropic, $ за 1 млн токенів (вхід, вихід); довідка Anthropic, кеш від 03.11.2026 — перед вмиканням звірити з живою сторінкою цін
        "claude-opus-5-6": (4.0, 20.0),   # слово Власника 24.12
        "claude-opus-5-5": (4.0, 20.0), "claude-sonnet-5-5": (2.0, 10.0), "claude-haiku-5-5": (0.10, 0.50),
        "claude-fable-5-2": (8.0, 40.0)}
ВЕРСІЯ_API_ANTHROPIC = "2026-10-21"
ПОСТАЧАЛЬНИКИ = {"аналітик": "openai:gpt-6.2-astra", "рецензент": "openai:gpt-6.2-astra"}
МЕЖА_СТЕНДУ_USD = 100.0
БАЙТІВ_НА_ТОКЕН = 2.5          # стеля входу: кирилиця в JSON ≈ 3 байти на токен (07.12: 206 КБ → 70 тис.); беремо із запасом
ЗАПИС_КЛЮЧА = {"openai": "FieldFactor/SKY_CORE_AI/OpenAI", "anthropic": "FieldFactor/SKY_CORE_AI/Anthropic"}
_ЗАМОК = threading.Lock()


class ЛімітСтенду(Exception):
    """Наступний виклик міг би перевищити $100 стенду — зупинка; сказати Власнику."""


@dataclass
class Відповідь:
    модель: str
    стан: str                       # completed | incomplete | помилка
    текст: str = ""
    виклики: list = field(default_factory=list)   # [{"name", "arguments", "call_id"}]
    елементи: list = field(default_factory=list)  # елементи виходу, які треба повернути в історію (store: false)
    токени: dict = field(default_factory=dict)
    вартість_usd: float = 0.0
    стеля_usd: float = 0.0
    сек: float = 0.0
    причина: str | None = None


# ---------------------------------------------------------------- облік і журнал
def файл_витрат() -> pathlib.Path:
    return тека_стенду() / "витрати.json"


def облік() -> dict:
    ф = файл_витрат()
    if ф.exists():
        return json.loads(ф.read_text("utf-8"))
    return {"_про": "Витрати стенду Е5 (приватно). Кешований вхід — за повною ціною.", "межа_usd": МЕЖА_СТЕНДУ_USD,
            "фактично_usd": 0.0, "викликів": 0}


def _додати_витрату(usd: float):
    with _ЗАМОК:
        о = облік()
        о["фактично_usd"] = round(о["фактично_usd"] + usd, 4)
        о["викликів"] = о.get("викликів", 0) + 1
        файл_витрат().parent.mkdir(parents=True, exist_ok=True)
        файл_витрат().write_text(json.dumps(о, ensure_ascii=False, indent=1), "utf-8")


def журнал_рядок(шлях: pathlib.Path | None, рядок: dict):
    if шлях is None:
        return
    шлях = pathlib.Path(шлях)
    шлях.parent.mkdir(parents=True, exist_ok=True)
    with _ЗАМОК, open(шлях, "a", encoding="utf-8") as f:
        f.write(json.dumps(рядок, ensure_ascii=False, default=str) + "\n")


# ---------------------------------------------------------------- ключ (сховище Windows)
class _FILETIME(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint32)]


class _CRED(ctypes.Structure):
    _fields_ = [("Flags", ctypes.c_uint32), ("Type", ctypes.c_uint32), ("TargetName", ctypes.c_wchar_p),
                ("Comment", ctypes.c_wchar_p), ("LastWritten", _FILETIME), ("CredentialBlobSize", ctypes.c_uint32),
                ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)), ("Persist", ctypes.c_uint32),
                ("AttributeCount", ctypes.c_uint32), ("Attributes", ctypes.c_void_p),
                ("TargetAlias", ctypes.c_wchar_p), ("UserName", ctypes.c_wchar_p)]


def ключ(постачальник: str) -> str:
    api = ctypes.WinDLL("advapi32", use_last_error=True)
    api.CredReadW.argtypes = (ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(ctypes.POINTER(_CRED)))
    api.CredReadW.restype = ctypes.c_int
    api.CredFree.argtypes = (ctypes.c_void_p,)
    p = ctypes.POINTER(_CRED)()
    if not api.CredReadW(ЗАПИС_КЛЮЧА[постачальник], 1, 0, ctypes.byref(p)):
        raise RuntimeError("ключа %s немає у сховищі Windows" % постачальник)
    try:
        c = p.contents
        сирі = ctypes.string_at(c.CredentialBlob, c.CredentialBlobSize)
        # Вікно Windows «Додати загальні облікові дані» зберігає пароль у UTF-16; записане програмою — у UTF-8.
        текст = сирі.decode("utf-16-le") if len(сирі) % 2 == 0 and b"\x00" in сирі else сирі.decode("utf-8")
        return текст.strip()
    finally:
        api.CredFree(ctypes.cast(p, ctypes.c_void_p))


# ---------------------------------------------------------------- вибір постачальника
_ЗАГЛУШКИ: dict = {}


def поставити_заглушку(роль: str, функція):
    """Для тестів і сухих прогонів: функція(повідомлення, інструменти, схема, вибір) → Відповідь."""
    _ЗАГЛУШКИ[роль] = функція


def хто(роль: str) -> tuple[str, str]:
    з = os.environ.get("FF_AI_" + роль.upper()) or ("заглушка" if роль in _ЗАГЛУШКИ else ПОСТАЧАЛЬНИКИ[роль])
    if з == "заглушка":
        return "заглушка", "заглушка"
    постачальник, _, модель = з.partition(":")
    return постачальник, модель


def стеля(модель: str, тіло_байтів: int, межа_виходу: int) -> float:
    вх, вих = ЦІНИ.get(модель, ЦІНИ["gpt-6.2-astra"])
    return round((тіло_байтів / БАЙТІВ_НА_ТОКЕН * вх + межа_виходу * вих) / 1e6, 4)


def запит(роль: str, повідомлення: list, інструменти: list | None = None, схема: dict | None = None,
          вибір_інструмента=None, межа_виходу: int = 6000, журнал: pathlib.Path | None = None,
          мітка: dict | None = None, міркування: str = "medium") -> Відповідь:
    """Один виклик моделі для ролі. `схема` — JSON Schema відповіді текстом (strict); `інструменти` — функції."""
    постачальник, модель = хто(роль)
    тіло = {"model": модель, "store": False, "input": повідомлення, "max_output_tokens": межа_виходу,
            "reasoning": {"effort": міркування}, "include": ["reasoning.encrypted_content"]}
    if інструменти:
        тіло["tools"] = інструменти
        тіло["parallel_tool_calls"] = True
        if вибір_інструмента:
            тіло["tool_choice"] = вибір_інструмента
    if схема:
        тіло["text"] = {"format": {"type": "json_schema", "name": схема.get("title_latin", "result"), "strict": True,
                                   "schema": {k: v for k, v in схема.items() if k != "title_latin"}}}
    байтів = len(json.dumps(тіло, ensure_ascii=False).encode("utf-8"))
    ст = стеля(модель, байтів, межа_виходу)
    if облік()["фактично_usd"] + ст > МЕЖА_СТЕНДУ_USD:
        raise ЛімітСтенду("наступний виклик (стеля %.2f $) перевищив би $%.0f стенду; витрачено %.2f $"
                          % (ст, МЕЖА_СТЕНДУ_USD, облік()["фактично_usd"]))
    поч = time.time()
    if постачальник == "заглушка":
        в = _ЗАГЛУШКИ[роль](повідомлення, інструменти, схема, вибір_інструмента)
    elif постачальник == "openai":
        в = _openai(тіло)
    elif постачальник == "anthropic":
        в = _anthropic(модель, повідомлення, інструменти, схема, вибір_інструмента, межа_виходу, міркування)
    else:
        raise RuntimeError("невідомий постачальник %s" % постачальник)
    в.сек = round(time.time() - поч, 2)
    в.стеля_usd = ст
    в.вартість_usd = вартість(модель, в.токени)
    if в.стан == "помилка" and (в.причина or "").startswith("мережа"):
        в.вартість_usd = ст   # відповіді немає, а постачальник міг порахувати — облік із запасом: стеля
    if постачальник != "заглушка":
        _додати_витрату(в.вартість_usd)
    журнал_рядок(журнал, {"час": _dt.datetime.now().isoformat(timespec="seconds"), "вид": "модель", "роль": роль,
                          "постачальник": постачальник, "модель": модель, **(мітка or {}),
                          "вхід": повідомлення, "інструментів": len(інструменти or []), "схема": bool(схема),
                          "вибір": вибір_інструмента, "межа_виходу": межа_виходу, "стеля_usd": ст,
                          "стан": в.стан, "причина": в.причина, "текст": в.текст, "виклики": в.виклики,
                          "токени": в.токени, "вартість_usd": в.вартість_usd, "сек": в.сек})
    return в


def вартість(модель: str, токени: dict) -> float:
    вх, вих = ЦІНИ.get(модель, ЦІНИ["gpt-6.2-astra"])
    т = токени or {}
    # кеш Anthropic: читання — 0,1 ціни входу, запис — 1,25 (довідка Anthropic); у OpenAI цих ключів немає
    return round((т.get("input_tokens", 0) * вх + т.get("output_tokens", 0) * вих
                  + т.get("cache_read", 0) * вх * 0.1 + т.get("cache_write", 0) * вх * 1.25) / 1e6, 4)


def _openai(тіло: dict) -> Відповідь:
    r = urllib.request.Request("https://api.openai.com/v1/responses",
                               data=json.dumps(тіло, ensure_ascii=False).encode("utf-8"),
                               headers={"Authorization": "Bearer " + ключ("openai"), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=900) as відп:
            d = json.load(відп)
    except urllib.error.HTTPError as е:
        return Відповідь(модель=тіло["model"], стан="помилка",
                         причина="HTTP %s: %s" % (е.code, е.read()[:800].decode("utf-8", "replace")))
    except (urllib.error.URLError, TimeoutError) as е:
        return Відповідь(модель=тіло["model"], стан="помилка", причина="мережа: %s" % е)
    елементи = d.get("output") or []
    текст = "".join(c.get("text", "") for e in елементи if e.get("type") == "message"
                    for c in e.get("content", []) if c.get("type") == "output_text")
    виклики = [{"name": e.get("name"), "arguments": e.get("arguments") or "{}", "call_id": e.get("call_id")}
               for e in елементи if e.get("type") == "function_call"]
    стан = d.get("status") or "?"
    return Відповідь(модель=d.get("model") or тіло["model"], стан=стан, текст=текст, виклики=виклики,
                     елементи=елементи, токени=d.get("usage") or {},
                     причина=json.dumps(d.get("incomplete_details"), ensure_ascii=False) if стан != "completed" else None)


# ---------------------------------------------------------------- Anthropic (Messages API, сирий HTTP як і OpenAI вище)
def _в_anthropic(повідомлення: list) -> tuple[str, list]:
    """Елементи стенду (формат Responses API) → (system, messages) для Anthropic.

    Початкові `system` зливаються в `system`; `function_call_output` поспіль — один user-хід із `tool_result`
    (усі результати одного ходу — в одному повідомленні); асистентські елементи, які повернув сам `_anthropic`
    (`{"role": "assistant", "content": [блоки]}`), передаються як є — разом із блоками міркування, без змін."""
    система, рез = [], []
    for е in повідомлення:
        if е.get("type") == "function_call_output":
            блок = {"type": "tool_result", "tool_use_id": е["call_id"], "content": е.get("output") or ""}
            if рез and рез[-1]["role"] == "user" and isinstance(рез[-1]["content"], list) \
                    and рез[-1]["content"] and рез[-1]["content"][-1].get("type") == "tool_result":
                рез[-1]["content"].append(блок)
            else:
                рез.append({"role": "user", "content": [блок]})
        elif е.get("role") == "system" and not рез:
            система.append(е["content"])
        elif е.get("role") in ("user", "assistant"):
            рез.append({"role": е["role"], "content": е["content"]})
        else:
            raise RuntimeError("елемент історії, якого Anthropic-шар не знає: %s" % (е.get("type") or е.get("role")))
    return "\n\n".join(система), рез


def _anthropic(модель: str, повідомлення: list, інструменти: list | None, схема: dict | None, вибір_інструмента,
               межа_виходу: int, міркування: str) -> Відповідь:
    система, msgs = _в_anthropic(повідомлення)
    тіло = {"model": модель, "max_tokens": межа_виходу, "messages": msgs,
            "output_config": {"effort": міркування}}      # міркування увімкнене завжди (Opus 5.5): керуємо лише глибиною
    if інструменти:
        тіло["tools"] = [{"name": т["name"], "description": т.get("description", ""), "input_schema": т["parameters"]}
                         for т in інструменти]
        # Примусовий вибір інструмента Opus 5.5 відхиляє (400): лишаємо auto, а вимогу кажемо словами.
        # Системне повідомлення між ходами НЕ міняємо: міркування Claude прив'язане до початку розмови (інакше HTTP 400);
        # вимогу «виклич submit_result» стенд уже каже в повідомленні користувача.
    if схема:
        тіло["output_config"]["format"] = {"type": "json_schema", "schema": _схема_для_anthropic(
            {k: v for k, v in схема.items() if k != "title_latin"})}
    if система:
        тіло["system"] = система
    тіло["cache_control"] = {"type": "ephemeral"}   # повторне читання того самого початку (ядро, інструменти) — у рази дешевше
    r = urllib.request.Request("https://api.anthropic.com/v1/messages",
                               data=json.dumps(тіло, ensure_ascii=False).encode("utf-8"),
                               headers={"x-api-key": ключ("anthropic"), "anthropic-version": ВЕРСІЯ_API_ANTHROPIC,
                                        "content-type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=900) as відп:
            d = json.load(відп)
    except urllib.error.HTTPError as е:
        return Відповідь(модель=модель, стан="помилка", причина="HTTP %s: %s" % (е.code, е.read()[:800].decode("utf-8", "replace")))
    except (urllib.error.URLError, TimeoutError) as е:
        return Відповідь(модель=модель, стан="помилка", причина="мережа: %s" % е)
    блоки = d.get("content") or []
    текст = "".join(b.get("text", "") for b in блоки if b.get("type") == "text")
    виклики = [{"name": b.get("name"), "arguments": json.dumps(b.get("input") or {}, ensure_ascii=False), "call_id": b.get("id")}
               for b in блоки if b.get("type") == "tool_use"]
    зупинка = d.get("stop_reason")
    стан = "completed" if зупинка in ("end_turn", "tool_use", "stop_sequence") else "incomplete"
    u = d.get("usage") or {}
    вхід = u.get("input_tokens", 0)
    return Відповідь(модель=d.get("model") or модель, стан=стан, текст=текст, виклики=виклики,
                     елементи=[{"role": "assistant", "content": блоки}] if блоки else [],
                     токени={"input_tokens": вхід, "output_tokens": u.get("output_tokens", 0),
                             "cache_read": u.get("cache_read_input_tokens", 0), "cache_write": u.get("cache_creation_input_tokens", 0)},
                     причина=None if стан == "completed" else "stop_reason=%s %s" % (зупинка, json.dumps(d.get("stop_details"), ensure_ascii=False)))


def _схема_для_anthropic(x):
    """Anthropic приймає не всі обмеження схеми (minItems > 1, maxItems, межі чисел і довжин — 400): знімаємо їх;
    змістову відповідність схемі стенд перевіряє сам (валідатор), а не постачальник."""
    if isinstance(x, dict):
        return {k: _схема_для_anthropic(v) for k, v in x.items()
                if not (k in ("maxItems", "minimum", "maximum", "minLength", "maxLength", "exclusiveMinimum", "exclusiveMaximum")
                        or (k == "minItems" and v not in (0, 1)))}
    if isinstance(x, list):
        return [_схема_для_anthropic(v) for v in x]
    return x
