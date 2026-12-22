# -*- coding: utf-8 -*-
"""Клієнт шлюзу `brain-worker` та обробник черги `brain_job` (Крок 1 пакту «мозок поля», завдання 2).

Підтримує:
  • зчитування секрету пристрою з `%USERPROFILE%\\.fieldfactor\\brain_device.key` через Windows DPAPI
    (`CryptUnprotectData` + `LocalFree`) без жодного друку секрету й без службового ключа бази на комп'ютері;
  • HTTP-клієнт шлюзу `ШлюзМозкуHTTP` (заголовок `X-FieldFactor-Device`, дії `bindings`, `export_field`,
    `weather_series`, `reference`, `owner_rules`, `claim`, `write_run`, `finish`);
  • збирання Неба та `snapshot_sha256` СУТО з наборів `reference` і `owner_rules` шлюзу (без читання
    локальних файлів довідників комп'ютера);
  • двоступеневий вибірковий розворот загальних завдань `brain_job` (`organization_id = NULL` + `trigger_ref`):
      1) змінене дане → зачеплені механізми й профілі Неба за зворотним індексом;
      2) зачеплені механізми й тригер → ЛИШЕ ті прив'язані поля, які використовують це правило, препарат,
         діючу речовину або гібрид;
  • окрему команду «перерахувати всі прив'язані поля» (`перерахувати_всі_прив_язані`) для першого наповнення `brain_run`;
  • підставний шлюз у пам'яті `ПідставнийШлюзЗіЗнімка` поверх локального вивантаження `знімок_бази` для
    автоматичних наскрізних перевірок без мережі.
"""
from __future__ import annotations

import argparse
import copy
import ctypes
import ctypes.wintypes as wt
import datetime
import hashlib
import json
import math
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Protocol

from app.core.мозок import контекст_плану as КП
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import правила_власника as ПВ
from app.core.мозок import розбір as РЗ
from app.core.мозок import живлення_правила as ЖПр
from app.core.мозок import посів_правила as ПП
from app.core.мозок import ротація_варіанти as РВар
from app.core.мозок import ротація_ворота as РВ
from app.core.мозок import схема_механізму as СМ

АДРЕСА_ШЛЮЗУ_ТИПОВА = "https://wcgcikeeovzrjedgmrjp.supabase.co/functions/v1/brain-worker"
МАКС_ЛІМІТ_ДОВІДНИКА = 5000

НАБОРИ_ДОВІДНИКІВ: tuple[str, ...] = (
    "препарати",
    "склад_препаратів",
    "реєстрація_препаратів",
    "діючі_речовини",
    "механізми_дії",
    "сорти",
    "інтервали_сівозміни",
    "культури",
    "культури_реєстру",
    "фази_розвитку",
    "суми_температур",
    "пороги",
    "шкідливі_обєкти",
    "добрива",
    "моделі_техніки",
    "правила_резистентності",
    "вікна_вибірковості",
    "типи_ґрунтів",
    "методи_аналізу",
    "агрозони",
    "метеоточки",
    "стрес_за_фазами",
    "поглинання_за_фазами",
    "календар_культур",
    "мінералізація_ОР",
    "одиниці_виміру",
    "одиниці",
)

НАБОРИ_ТРИГЕРА_ПРЕПАРАТІВ: frozenset[str] = frozenset({
    "препарати",
    "склад_препаратів",
    "діючі_речовини",
    "інтервали_сівозміни",
    "механізми_дії",
})
НАБОРИ_ТРИГЕРА_ГІБРИДІВ: frozenset[str] = frozenset({"сорти"})

УСІ_ПРОФІЛІ_ЗАПИСУ: tuple[str, ...] = (
    "розбір_сезону",
    "ротація",
    "ротація_варіанти",
    "посів",
    "посів_варіанти",
    "живлення",
    "живлення_варіанти",
    "захист_варіанти",
    "обробіток_варіанти",
    "збирання_варіанти",
    "бюджет_варіанти",
    "пайплайн_технології",
)

ПРОФІЛІ_ПОВНОГО_СЕЗОНУ: tuple[str, ...] = (
    "розбір_сезону",
    "ротація",
    "посів",
    "живлення",
    "пайплайн_технології",
    "ротація_варіанти",
    "посів_варіанти",
    "живлення_варіанти",
    "захист_варіанти",
    "обробіток_варіанти",
    "збирання_варіанти",
    "бюджет_варіанти",
)


ПСЕВДОНІМИ_ПРОФІЛІВ_ШІ: dict[str, str] = {
    "розбір_сезону_ші": "розбір_сезону",
    "пайплайн_ші": "пайплайн_технології",
    "резюме_господарства_ші": "бюджет_варіанти",
}


def _чи_запитано_ші(
    req_profile: str | None,
    trigger_ref: dict[str, Any] | None,
    *,
    worker_ai_enabled: bool = False,
) -> bool:
    """Повертає True лише якщо ШІ явно увімкнено у завданні (`with_ai`, профіль `*_ші`) або на обробнику."""
    if worker_ai_enabled:
        return True
    tref = trigger_ref if isinstance(trigger_ref, dict) else {}
    if bool(tref.get("with_ai")):
        return True
    raw_list = tref.get("profiles")
    if isinstance(raw_list, (list, tuple)) and any(isinstance(p, str) and p in ПСЕВДОНІМИ_ПРОФІЛІВ_ШІ for p in raw_list):
        return True
    target = (req_profile or "").strip() or str(tref.get("goal") or "").strip()
    return target in ПСЕВДОНІМИ_ПРОФІЛІВ_ШІ


def _розгорнути_запитані_профілі(
    req_profile: str | None,
    trigger_ref: dict[str, Any] | None,
) -> tuple[str, ...] | None:
    """Повертає впорядкований кортеж валідних профілів для запису в `brain_run` (W0 Г2 + W2 AI псевдоніми)."""
    tref = trigger_ref if isinstance(trigger_ref, dict) else {}
    raw_list = tref.get("profiles")
    if isinstance(raw_list, (list, tuple)) and raw_list:
        mapped: list[str] = []
        for p in raw_list:
            if not isinstance(p, str):
                continue
            canon = ПСЕВДОНІМИ_ПРОФІЛІВ_ШІ.get(p, p)
            if canon in УСІ_ПРОФІЛІ_ЗАПИСУ and canon not in mapped:
                mapped.append(canon)
        if mapped:
            return tuple(mapped)
    goal = str(tref.get("goal") or "").strip()
    target = (req_profile or "").strip() or goal
    if target == "повний_сезон":
        return ПРОФІЛІ_ПОВНОГО_СЕЗОНУ
    canon_target = ПСЕВДОНІМИ_ПРОФІЛІВ_ШІ.get(target, target)
    if canon_target in УСІ_ПРОФІЛІ_ЗАПИСУ:
        return (canon_target,)
    return None

_HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")


_ФОРМА3_МАКС_ПОВІДОМЛЕННЯ_БАЙТ = 14336


def _упакувати_повідомлення_форми3(
    f3_res: dict[str, Any],
    max_bytes: int = _ФОРМА3_МАКС_ПОВІДОМЛЕННЯ_БАЙТ,
) -> str:
    """Гарантує компактний (<= max_bytes) та валідний JSON для `brain_job.message` Форми 3."""
    payload = copy.deepcopy(f3_res) if isinstance(f3_res, dict) else {"value": f3_res}

    def _b_len(obj: Any) -> int:
        return len(json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8"))

    if _b_len(payload) <= max_bytes:
        raw = json.dumps(payload, ensure_ascii=False, default=str)
        json.loads(raw)
        return raw

    trimmed: list[str] = []

    def _pop_nested(container: Any, path: tuple[str, ...]) -> bool:
        cur = container
        for p in path[:-1]:
            if not isinstance(cur, dict) or p not in cur:
                return False
            cur = cur[p]
        if isinstance(cur, dict) and path[-1] in cur:
            cur.pop(path[-1], None)
            return True
        return False

    drop_paths: tuple[tuple[str, ...], ...] = (
        ("куб_3d",),
        ("raw_packet",),
        ("core", "куб_3d"),
        ("core", "raw_packet"),
        ("ai", "raw_text"),
        ("ai", "validation_details"),
        ("деталі_етапів",),
        ("core", "деталі_етапів"),
    )
    for dp in drop_paths:
        if _b_len(payload) <= max_bytes:
            break
        if _pop_nested(payload, dp):
            trimmed.append(".".join(dp))

    # Скорочуємо довгі списки й рядки у базовому та сценарному блоках (зберігаючи головний інсайт і гроші)
    for path in (
        ("core", "чесні_застереження"),
        ("core", "база", "активні_сигнали"),
        ("core", "сценарій", "активні_сигнали"),
        ("база", "активні_сигнали"),
        ("сценарій", "активні_сигнали"),
    ):
        if _b_len(payload) <= max_bytes:
            break
        cur = payload
        for p in path[:-1]:
            cur = cur.get(p) if isinstance(cur, dict) else None
        if isinstance(cur, dict) and isinstance(cur.get(path[-1]), list) and len(cur[path[-1]]) > 4:
            cur[path[-1]] = cur[path[-1]][:4]
            trimmed.append(".".join(path) + "[:4]")

    if _b_len(payload) > max_bytes:
        def _shorten_strings(node: Any, limit: int = 300) -> Any:
            if isinstance(node, dict):
                return {k: _shorten_strings(v, limit) for k, v in node.items()}
            if isinstance(node, list):
                return [_shorten_strings(x, limit) for x in node]
            if isinstance(node, str) and len(node) > limit:
                return node[: limit - 1] + "…"
            return node

        for root_k in ("база", "сценарій"):
            if isinstance(payload.get(root_k), dict):
                payload[root_k] = _shorten_strings(payload[root_k], 300)
                trimmed.append(f"{root_k}.strings<=300")
            if isinstance(payload.get("core"), dict) and isinstance(payload["core"].get(root_k), dict):
                payload["core"][root_k] = _shorten_strings(payload["core"][root_k], 300)
                trimmed.append(f"core.{root_k}.strings<=300")

    if _b_len(payload) > max_bytes and isinstance(payload.get("core"), dict):
        for extra_k in list(payload["core"].keys()):
            if extra_k not in ("параметри", "дельта_погод", "дельта_очікуваної_різниці_грн_га", "база", "сценарій"):
                payload["core"].pop(extra_k, None)
                trimmed.append(f"core.{extra_k}")
            if _b_len(payload) <= max_bytes:
                break

    if _b_len(payload) > max_bytes and isinstance(payload.get("core"), dict):
        for root_k in ("база", "сценарій"):
            if isinstance(payload["core"].get(root_k), dict):
                payload["core"][root_k] = {
                    k: payload["core"][root_k].get(k)
                    for k in ("ід", "три_погоди", "n_кг_га", "вапно_перший_прохід_т_га", "заблоковано_воротами")
                    if k in payload["core"][root_k]
                }
                trimmed.append(f"core.{root_k}.compact")
            if _b_len(payload) <= max_bytes:
                break

    if trimmed:
        payload["обрізано"] = trimmed
        while _b_len(payload) > max_bytes and isinstance(payload.get("ai"), dict):
            drop_ai = next((k for k in ("validation", "ai_meta", "ланцюги_причин", "що_зібрати") if k in payload["ai"]), None)
            if drop_ai is None:
                break
            payload["ai"].pop(drop_ai, None)
            if f"ai.{drop_ai}" not in trimmed:
                trimmed.append(f"ai.{drop_ai}")

    raw = json.dumps(payload, ensure_ascii=False, default=str)
    json.loads(raw)
    return raw


class ПомилкаШлюзуМозку(RuntimeError):
    """Помилка доступу до ключа пристрою або виклику шлюзу `brain-worker`."""


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wt.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _шлях_ключа_пристрою_типовий() -> pathlib.Path:
    home = os.environ.get("USERPROFILE") or os.path.expanduser("~")
    return pathlib.Path(home) / ".fieldfactor" / "brain_device.key"


def прочитати_секрет_пристрою(шлях_ключа: str | pathlib.Path | None = None) -> str:
    """Розшифровує 64-шістнадцятковий секрет пристрою з `brain_device.key` через Windows DPAPI.
    Ніколи не друкує секрет і не створює новий ключ мовчки під час роботи черги."""
    key_path = pathlib.Path(шлях_ключа) if шлях_ключа is not None else _шлях_ключа_пристрою_типовий()
    if not key_path.exists():
        raise ПомилкаШлюзуМозку(f"файл ключа пристрою не знайдено: {key_path}")
    if os.name != "nt" or not hasattr(ctypes, "windll"):
        raise ПомилкаШлюзуМозку("розшифрування ключа пристрою через DPAPI підтримується лише у Windows")

    encrypted = key_path.read_bytes()
    if not encrypted:
        raise ПомилкаШлюзуМозку("файл ключа пристрою порожній")

    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(encrypted, len(encrypted))
    src = _DATA_BLOB(len(encrypted), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    dst = _DATA_BLOB()
    # CRYPTPROTECT_UI_FORBIDDEN = 0x1
    ok = crypt32.CryptUnprotectData(ctypes.byref(src), None, None, None, None, 0x1, ctypes.byref(dst))
    if not ok:
        raise ПомилкаШлюзуМозку("Windows DPAPI не зміг розшифрувати ключ пристрою")
    try:
        raw_bytes = ctypes.string_at(dst.pbData, dst.cbData)
    finally:
        if dst.pbData:
            kernel32.LocalFree(dst.pbData)

    secret = raw_bytes.decode("utf-8", errors="strict").strip()
    if not _HEX64_RE.match(secret):
        raise ПомилкаШлюзуМозку("розшифрований секрет пристрою має некоректний формат (очікується 64 шістнадцяткові символи)")
    return secret.lower()


def відбиток_ключа_пристрою(шлях_ключа: str | pathlib.Path | None = None) -> str:
    """Повертає відкритий SHA-256 відбиток секрету пристрою (для звірки в `brain_device`)."""
    sec = прочитати_секрет_пристрою(шлях_ключа)
    return hashlib.sha256(sec.encode("utf-8")).hexdigest()


class КлієнтШлюзуМозку(Protocol):
    """Протокол шлюзу `brain-worker` (реальний HTTP або підставний зі знімка бази)."""

    def викликати(self, action: str, payload: dict[str, Any] | None = None) -> Any: ...


class ШлюзМозкуHTTP:
    """HTTP-клієнт функції бази `brain-worker` із заголовком `X-FieldFactor-Device`."""

    def __init__(
        self,
        *,
        url: str | None = None,
        device_secret: str | None = None,
        шлях_ключа: str | pathlib.Path | None = None,
        timeout_sec: int = 180,
    ) -> None:
        self.url = (url or os.environ.get("FF_BRAIN_WORKER_URL") or АДРЕСА_ШЛЮЗУ_ТИПОВА).strip()
        self._secret = device_secret.strip().lower() if isinstance(device_secret, str) and device_secret.strip() else None
        self._key_path = шлях_ключа
        self.timeout_sec = int(timeout_sec)

    def _отримати_секрет(self) -> str:
        if self._secret:
            if not _HEX64_RE.match(self._secret):
                raise ПомилкаШлюзуМозку("переданий device_secret має містити 64 шістнадцяткові символи")
            return self._secret
        self._secret = прочитати_секрет_пристрою(self._key_path)
        return self._secret

    def викликати(self, action: str, payload: dict[str, Any] | None = None) -> Any:
        def _у_json(o: Any) -> Any:
            # Об'єкти ядра (напр. СигналПерегляду) віддають словник; інше — помилка, а не мовчазна втрата
            for name in ("to_dict", "у_словник"):
                f = getattr(o, name, None)
                if callable(f):
                    return f()
            if isinstance(o, (set, frozenset, tuple)):
                return list(o)
            raise TypeError(f"Object of type {type(o).__name__} is not JSON serializable")

        body = json.dumps({"action": action, "payload": payload or {}}, ensure_ascii=False, default=_у_json).encode("utf-8")
        req = urllib.request.Request(
            self.url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "X-FieldFactor-Device": self._отримати_секрет(),
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw.strip() else {}
        except urllib.error.HTTPError as exc:
            err_txt = exc.read().decode("utf-8", errors="replace")[:400]
            raise ПомилкаШлюзуМозку(f"шлюз brain-worker відповів HTTP {exc.code} на дію {action!r}: {err_txt}") from None
        except urllib.error.URLError as exc:
            raise ПомилкаШлюзуМозку(f"немає зв'язку зі шлюзом brain-worker ({action!r}): {exc.reason}") from None

    def bindings(self) -> list[dict[str, Any]]:
        res = self.викликати("bindings", {})
        if isinstance(res, list):
            return res
        if isinstance(res, dict) and isinstance(res.get("bindings"), list):
            return res["bindings"]
        return []

    def export_field(self, organization_id: str, field_id: str) -> dict[str, Any]:
        res = self.викликати("export_field", {"organization_id": organization_id, "field_id": field_id})
        if not isinstance(res, dict):
            raise ПомилкаШлюзуМозку(f"неочікувана відповідь export_field для {field_id!r}")
        return res

    def weather_series(self, organization_id: str, zone_id: str) -> dict[str, Any]:
        res = self.викликати("weather_series", {"organization_id": organization_id, "zone_id": zone_id})
        return res if isinstance(res, dict) else {"zone_id": zone_id, "csv": ""}

    def reference(self, dataset: str, *, offset: int = 0, limit: int = МАКС_ЛІМІТ_ДОВІДНИКА) -> dict[str, Any]:
        eff_limit = max(1, min(int(limit), МАКС_ЛІМІТ_ДОВІДНИКА))
        res = self.викликати("reference", {"dataset": dataset, "offset": int(offset), "limit": eff_limit})
        if isinstance(res, list):
            return {"rows": res}
        return res if isinstance(res, dict) else {"rows": []}

    def owner_rules(self) -> list[dict[str, Any]]:
        res = self.викликати("owner_rules", {})
        if isinstance(res, list):
            return res
        if isinstance(res, dict) and isinstance(res.get("rules"), list):
            return res["rules"]
        return []

    def claim(self) -> dict[str, Any] | None:
        res = self.викликати("claim", {})
        if not res:
            return None
        if isinstance(res, dict):
            if "job" in res:
                return res["job"] if isinstance(res["job"], dict) else None
            if res.get("id") is not None:
                return res
        return None

    def write_run(self, payload: dict[str, Any]) -> dict[str, Any]:
        res = self.викликати("write_run", payload)
        return res if isinstance(res, dict) else {"ok": True}

    def finish(self, job_id: int, *, message: str | None = None, problem: str | None = None) -> dict[str, Any]:
        pl: dict[str, Any] = {"job_id": int(job_id)}
        if problem is not None:
            pl["problem"] = str(problem)
        elif message is not None:
            pl["message"] = str(message)
        res = self.викликати("finish", pl)
        return res if isinstance(res, dict) else {"ok": True}


def завантажити_всі_довідники_зі_шлюзу(
    шлюз: КлієнтШлюзуМозку,
    *,
    набори: tuple[str, ...] | list[str] = НАБОРИ_ДОВІДНИКІВ,
    page_limit: int = МАКС_ЛІМІТ_ДОВІДНИКА,
) -> dict[str, list[dict[str, Any]]]:
    """Вивантажує всі набори `reference` зі шлюзу сторінками по `<= 5000` рядків."""
    eff_limit = max(1, min(int(page_limit), МАКС_ЛІМІТ_ДОВІДНИКА))
    out: dict[str, list[dict[str, Any]]] = {}
    for ds in набори:
        rows_all: list[dict[str, Any]] = []
        offset = 0
        while True:
            resp = шлюз.викликати("reference", {"dataset": ds, "offset": offset, "limit": eff_limit})
            page_rows = resp if isinstance(resp, list) else (resp.get("rows") if isinstance(resp, dict) else [])
            if not isinstance(page_rows, list) or not page_rows:
                break
            rows_all.extend(page_rows)
            offset += len(page_rows)
            if len(page_rows) < eff_limit:
                break
        out[ds] = rows_all
    return out


_FIELD_WX_CODE_RE = re.compile(r"\b([A-Za-z]{2}_\d{2}_\d+)\b")


def _зібрати_токени_поля(field_obj: dict[str, Any]) -> tuple[str, ...]:
    """Збирає токени ідентифікації поля (id, sourceKey, name, код AA_NN_NNN, коротка назва після «·»)."""
    out: list[str] = []
    seen: set[str] = set()

    def _add(v: Any) -> None:
        s = str(v or "").strip()
        if not s or len(s) < 2:
            return
        kl = s.lower()
        if kl not in seen:
            seen.add(kl)
            out.append(s)

    _add(field_obj.get("id"))
    _add(field_obj.get("code"))
    si = field_obj.get("sourceImport") if isinstance(field_obj.get("sourceImport"), dict) else {}
    _add(si.get("sourceKey"))
    _add(si.get("unit"))
    name = str(field_obj.get("name") or "").strip()
    _add(name)
    for txt in (name, str(si.get("sourceKey") or ""), str(si.get("unit") or "")):
        for m in _FIELD_WX_CODE_RE.finditer(txt):
            _add(m.group(1))
    if "·" in name:
        _add(name.split("·", 1)[1])
    return tuple(out)


def _центроїд_поля_latlon(field_obj: dict[str, Any]) -> tuple[float, float] | None:
    """Повертає приблизний центроїд `(lat, lon)` першого полігона геометрії поля."""
    pts: list[tuple[float, float]] = []

    def _collect_ring(node: Any) -> None:
        if not isinstance(node, (list, tuple)):
            return
        if len(node) >= 2 and isinstance(node[0], (int, float)) and isinstance(node[1], (int, float)):
            lon, lat = float(node[0]), float(node[1])
            if -180.0 <= lon <= 180.0 and -90.0 <= lat <= 90.0:
                pts.append((lat, lon))
            return
        for ch in node:
            _collect_ring(ch)

    for key in ("geometry", "geojson"):
        g = field_obj.get(key)
        if isinstance(g, dict) and g.get("coordinates"):
            _collect_ring(g["coordinates"])
            if pts:
                break
    if not pts:
        for g_item in (field_obj.get("geometries") or []):
            if not isinstance(g_item, dict):
                continue
            geo = g_item.get("geometry") or g_item.get("geojson") or g_item
            if isinstance(geo, dict) and geo.get("coordinates"):
                _collect_ring(geo["coordinates"])
                if pts:
                    break
    if not pts:
        return None
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def _відстань_км(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def _підібрати_погодну_зону_поля(field_obj: dict[str, Any], weather_zones: list[dict[str, Any]] | None) -> list[str]:
    """Підбирає `zone_id` погодних зон для поля (точний id → sourceKey/код/назва → порожні fields → центроїд ≤ 60 км)."""
    zones = [z for z in (weather_zones or []) if isinstance(z, dict) and str(z.get("zone_id") or z.get("id") or "").strip()]
    if not zones:
        return []
    fid = str(field_obj.get("id") or "").strip()
    exact_hits: list[str] = []
    empty_fields_hits: list[str] = []
    for z in zones:
        zid = str(z.get("zone_id") or z.get("id") or "").strip()
        z_fields = z.get("fields")
        if not z_fields:
            empty_fields_hits.append(zid)
            continue
        zf_json = json.dumps(z_fields, ensure_ascii=False)
        if fid and fid in zf_json:
            exact_hits.append(zid)
    if exact_hits:
        return exact_hits

    # Крок 2: фолбек після перенумерації UUID (sourceKey, код ZH_01_172, назва поля)
    tokens_other = [t.lower() for t in _зібрати_токени_поля(field_obj) if t != fid and len(t) >= 3]
    if tokens_other:
        tok_hits: list[str] = []
        for z in zones:
            zid = str(z.get("zone_id") or z.get("id") or "").strip()
            z_fields = z.get("fields")
            if not z_fields:
                continue
            zf_low = json.dumps(z_fields, ensure_ascii=False).lower()
            if any(tk in zf_low for tk in tokens_other):
                tok_hits.append(zid)
        if tok_hits:
            return tok_hits

    # Крок 3: зони без обмеження fields (підходять усім полям господарства)
    if empty_fields_hits:
        return empty_fields_hits

    # Крок 4: найближча зона за центроїдом полігона (≤ 60 км)
    centroid = _центроїд_поля_latlon(field_obj)
    if centroid is not None:
        c_lat, c_lon = centroid
        best: tuple[float, str] | None = None
        for z in zones:
            zid = str(z.get("zone_id") or z.get("id") or "").strip()
            z_lat = z.get("lat")
            z_lon = z.get("lon")
            try:
                lat_f, lon_f = float(z_lat), float(z_lon)
            except (TypeError, ValueError):
                continue
            dist = _відстань_км(c_lat, c_lon, lat_f, lon_f)
            if dist <= 60.0 and (best is None or dist < best[0]):
                best = (dist, zid)
        if best is not None:
            return [best[1]]
    return []


class ОбробникЧергиМозку:
    """Обробник черги `brain_job` через шлюз `brain-worker`.

    Збирає Небо (`snapshot_sha256`) СУТО з даних шлюзу (`reference` + `owner_rules`) і виконує
    вибірковий перерахунок зачеплених прив'язаних полів за двоступеневим зворотним покажчиком.
    """

    def __init__(
        self,
        шлюз: КлієнтШлюзуМозку,
        *,
        default_season: int = 2026,
        as_of_date: str | None = None,
        ai_enabled: bool = False,
        ai_dry_run: bool = False,
        ai_client: Any = None,
        ai_engine: Any = None,
        ai_max_usd_per_field: float | None = 0.35,
        ai_max_usd_per_run: float | None = 3.00,
        ai_max_usd_per_day: float | None = 10.00,
        ai_use_opus: bool = False,
        claim_organization_id: str | None = None,
        claim_modes: tuple[str, ...] | list[str] | None = None,
    ) -> None:
        self.шлюз = шлюз
        self.default_season = int(default_season)
        self.as_of_date = as_of_date
        self.ai_enabled = bool(ai_enabled)
        self.ai_dry_run = bool(ai_dry_run)
        self.ai_client = ai_client
        self._ai_engine = ai_engine
        self._injected_ai_engine = ai_engine is not None
        self.ai_max_usd_per_field = None if ai_max_usd_per_field is None else float(ai_max_usd_per_field)
        self.ai_max_usd_per_run = None if ai_max_usd_per_run is None else float(ai_max_usd_per_run)
        self.ai_max_usd_per_day = None if ai_max_usd_per_day is None else float(ai_max_usd_per_day)
        self.ai_use_opus = bool(ai_use_opus)
        self.claim_organization_id = str(claim_organization_id).strip() if claim_organization_id else None
        self.claim_modes: tuple[str, ...] | None = (
            tuple(str(m).strip().lower() for m in claim_modes if str(m).strip())
            if claim_modes
            else None
        )
        self._довідники_шлюзу: dict[str, list[dict[str, Any]]] | None = None
        self._правила: ПВ.РеєстрПравилВласника | None = None
        self._небо: СМ.ЗібранеНебо | None = None
        self._експорти_полів: dict[tuple[str, str], dict[str, Any]] = {}
        self.журнал_виконання: list[dict[str, Any]] = []

    def _отримати_інтелект_ші(
        self,
        *,
        dry_run: bool | None = None,
        max_usd_per_run: float | None = None,
    ) -> Any:
        """Ліниво створює єдиний екземпляр `ІнтелектШІ` (лише при явному запиті ШІ)."""
        if self._ai_engine is not None:
            return self._ai_engine
        from app.core.мозок import інтелект_ші as ШІ

        eff_dry = self.ai_dry_run if dry_run is None else bool(dry_run)
        eff_max_run = self.ai_max_usd_per_run if max_usd_per_run is None else float(max_usd_per_run)
        self._ai_engine = ШІ.ІнтелектШІ(
            client=self.ai_client,
            dry_run=eff_dry,
            max_usd_per_field=self.ai_max_usd_per_field,
            max_usd_per_run=eff_max_run,
            max_usd_per_day=self.ai_max_usd_per_day,
        )
        return self._ai_engine

    @property
    def небо(self) -> СМ.ЗібранеНебо:
        if self._небо is None:
            self.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)
        assert self._небо is not None
        return self._небо

    @property
    def правила(self) -> ПВ.РеєстрПравилВласника:
        if self._правила is None:
            self.оновити_знання_зі_шлюзу(оновити_довідники=False, оновити_правила=True)
        assert self._правила is not None
        return self._правила

    def оновити_знання_зі_шлюзу(
        self,
        *,
        оновити_довідники: bool = True,
        оновити_правила: bool = True,
        лише_набори: list[str] | set[str] | None = None,
    ) -> СМ.ЗібранеНебо:
        """Синхронізує `owner_rules` та `reference` зі шлюзу і перезбирає Небо з новим `snapshot_sha256`."""
        if оновити_правила or self._правила is None:
            raw_rules = self.шлюз.викликати("owner_rules", {})
            rows_rules = (
                raw_rules
                if isinstance(raw_rules, list)
                else (raw_rules.get("rules") if isinstance(raw_rules, dict) and isinstance(raw_rules.get("rules"), list) else [])
            )
            if rows_rules:
                self._правила = ПВ.РеєстрПравилВласника.зі_рядків_бази(rows_rules)
            else:
                # До накатування міграції 01_seed_brain_owner_rules.sql таблиця порожня — беремо базові правила пакета
                self._правила = ПВ.РеєстрПравилВласника.завантажити_типові()

        if self._довідники_шлюзу is None:
            self._довідники_шлюзу = завантажити_всі_довідники_зі_шлюзу(self.шлюз)
        elif оновити_довідники:
            цільові = tuple(ds for ds in НАБОРИ_ДОВІДНИКІВ if (not лише_набори or ds in лише_набори))
            оновлені = завантажити_всі_довідники_зі_шлюзу(self.шлюз, набори=цільові)
            self._довідники_шлюзу.update(оновлені)

        self._небо = СМ.завантажити_небо_зі_шлюзу(
            self._довідники_шлюзу,
            owner_rules=self._правила.для_таблиць_рушія(),
        )
        return self._небо

    def _прив_язки(self) -> list[dict[str, Any]]:
        raw = self.шлюз.викликати("bindings", {})
        items = raw if isinstance(raw, list) else (raw.get("bindings") if isinstance(raw, dict) else [])
        out: list[dict[str, Any]] = []
        for b in items or []:
            if not isinstance(b, dict):
                continue
            org_id = str(b.get("organization_id") or "").strip()
            fid = str(b.get("field_id") or "").strip()
            if not org_id or not fid or ПМ._чи_заборонене_поле(fid):
                continue
            out.append({"organization_id": org_id, "field_id": fid, "farm": b.get("farm")})
        return out

    def _отримати_експорт_поля(self, org_id: str, field_id: str, *, примусово: bool = False) -> dict[str, Any]:
        key = (org_id, field_id)
        if not примусово and key in self._експорти_полів:
            return self._експорти_полів[key]
        bundle = self.шлюз.викликати("export_field", {"organization_id": org_id, "field_id": field_id})
        if not isinstance(bundle, dict) or not isinstance(bundle.get("field"), dict):
            raise ПомилкаШлюзуМозку(f"шлюз повернув некоректний export_field для {org_id}/{field_id}")
        if ПМ._чи_заборонене_поле(bundle["field"]):
            raise ПомилкаШлюзуМозку("спроба експорту закритого межею поля заблокована")
        if not bundle.get("weather_series"):
            wx_series: list[dict[str, Any]] = []
            matched_zids = _підібрати_погодну_зону_поля(bundle["field"], bundle.get("weather_zones") or [])
            for zid in matched_zids:
                ws = self.шлюз.викликати("weather_series", {"organization_id": org_id, "zone_id": zid})
                if isinstance(ws, dict) and ws.get("csv"):
                    wx_series.append(ws)
            bundle["weather_series"] = wx_series
        self._експорти_полів[key] = bundle
        return bundle

    def _побудувати_пам_ять(self, org_id: str, field_id: str, season: int, *, примусово_експорт: bool = False) -> ПМ.FieldMemoryView:
        bundle = self._отримати_експорт_поля(org_id, field_id, примусово=примусово_експорт)
        mem = ПМ.експорт_шлюзу_у_пам_ять(
            bundle,
            season=int(season),
            таблиці_неба=self.небо.таблиці_для_рушія(),
            as_of_date=self.as_of_date,
        )
        # Прокидаємо ціни реалізації продукції (`farm_resource`, kind='product') у пам'ять поля,
        # щоб усі солвери (ротація, посів, живлення, збирання, бюджет) бачили ціни господарства (17.12).
        prod_prices = self._ціни_продукції_господарства(org_id)
        if prod_prices:
            merged_prices = dict(prod_prices)
            for k_ex, v_ex in (mem.farm_prices or {}).items():
                if isinstance(v_ex, (int, float)) and not isinstance(v_ex, bool) and float(v_ex) > 0:
                    merged_prices[k_ex] = float(v_ex)
            mem.farm_prices = merged_prices
        return mem

    @staticmethod
    def _зібрати_загальні_витрати_з_рядків(
        cost_items: list[dict[str, Any]],
        target_season: int | None = None,
    ) -> dict[str, float]:
        """Агрегує рядки `farm_cost_item` у словник `{стаття: грн_га}` (без дублювання років; 0 рядків -> {})."""
        by_art: dict[str, tuple[int, int, float]] = {}
        for row in cost_items or []:
            if not isinstance(row, dict):
                continue
            art = str(row.get("article") or row.get("name") or "").strip()
            raw_v = row.get("uah_per_ha")
            if not art or not isinstance(raw_v, (int, float)) or isinstance(raw_v, bool) or float(raw_v) <= 0:
                continue
            yr = int(row.get("year") or 0) if str(row.get("year") or "").isdigit() else 0
            is_exact = 1 if (target_season is not None and yr == int(target_season)) else 0
            prev = by_art.get(art)
            if prev is None or (is_exact, yr) > (prev[0], prev[1]):
                by_art[art] = (is_exact, yr, round(float(raw_v), 2))
        return {art: val for art, (_, _, val) in by_art.items()}

    @staticmethod
    def _зібрати_ціни_продукції_з_ресурсів(resources: list[dict[str, Any]]) -> dict[str, float]:
        """Витягує ціни продукції (`kind='product'`) із `farm_resource` (пріоритет рядків господарства над глобальними)."""
        picked: dict[str, tuple[int, float]] = {}
        for r in resources or []:
            if not isinstance(r, dict):
                continue
            if str(r.get("kind") or "").strip().lower() != "product":
                continue
            nm = str(r.get("name") or "").strip()
            raw_p = r.get("price_uah") if r.get("price_uah") is not None else r.get("price")
            if not nm or not isinstance(raw_p, (int, float)) or isinstance(raw_p, bool) or float(raw_p) <= 0:
                continue
            prio = 1 if r.get("organization_id") else 0
            p_val = float(raw_p)
            keys = {nm}
            norm_nm = ПМ.нормалізувати_культуру(nm)
            if norm_nm:
                keys.add(norm_nm)
            for k in keys:
                prev = picked.get(k)
                if prev is None or prio >= prev[0]:
                    picked[k] = (prio, p_val)
        return {k: v for k, (_, v) in picked.items()}

    def _ціни_продукції_господарства(self, organization_id: str) -> dict[str, float]:
        self._ресурси_для_живлення(organization_id)
        кеш_цін = self.__dict__.setdefault("_кеш_цін_продукції", {})
        return dict(кеш_цін.get(organization_id) or {})

    def _ресурси_для_живлення(self, organization_id: str) -> dict[str, Any]:
        """Ціни ресурсів, склад, техніка, тарифи й загальні витрати господарства зі шлюзу (дія farm_resources; 17.12).
        Немає відповіді — порожньо: мозок тоді чесно пише «ціна не вказана» / «не вказано»."""
        кеш = self.__dict__.setdefault("_кеш_ресурсів", {})
        кеш_цін = self.__dict__.setdefault("_кеш_цін_продукції", {})
        if organization_id not in кеш:
            try:
                r = self.шлюз.викликати("farm_resources", {"organization_id": organization_id}) or {}
            except Exception:
                r = {}
            моделі = [
                (x.get("data") or {}) | {"rec_id": x.get("rec_id")}
                for x in (getattr(self, "_довідники_шлюзу", None) or {}).get("моделі_техніки") or []
                if isinstance(x, dict)
            ]
            назва_за_id = {str(m.get("rec_id")): m.get("name") for m in моделі}
            машини = []
            for m in r.get("machines") or []:
                if isinstance(m, dict):
                    mm = dict(m)
                    if mm.get("model_id") and назва_за_id.get(str(mm["model_id"])):
                        mm["model_name"] = назва_за_id[str(mm["model_id"])]
                    машини.append(mm)
            resources_list = list(r.get("resources") or [])
            cost_items = list(r.get("cost_items") or r.get("farm_cost_items") or [])
            oh_map = self._зібрати_загальні_витрати_з_рядків(cost_items)
            кеш_цін[organization_id] = self._зібрати_ціни_продукції_з_ресурсів(resources_list)
            entry: dict[str, Any] = {
                "farm_resources": resources_list,
                "farm_machines": машини,
                "machine_models": моделі,
                "op_rates": list(r.get("op_rates") or []),
                "farm_cost_items": cost_items,
            }
            if oh_map:
                entry["загальні_витрати_грн_га"] = oh_map
            кеш[organization_id] = entry
        return кеш[organization_id]

    def записати_знімки_ротації_господарства(
        self,
        organization_id: str,
        memories: list[ПМ.FieldMemoryView],
        *,
        target_season: int | None = None,
        area_limits: dict[str, tuple[float, float]] | None = None,
        manual_crops: dict[str, str] | None = None,
        default_max_share_pct: float = 40.0,
        default_portfolio: dict[str, Any] | None = None,
        exclude_crops: list[str] | tuple[str, ...] = (),
    ) -> dict[str, Any]:
        """Рахує 4 пресети ротації господарства (міграція 08) через MILP і пише їх у `planning_farm_rotation_snapshots`
        через шлюз (дія write_rotation_snapshots). Типова межа на культуру — 40 %, пресет «збалансований» узгоджено з портфелем."""
        res_kw = self._ресурси_для_живлення(organization_id)
        знімки = РВар.побудувати_знімки_ротації_4_пресетів(
            memories,
            target_season=target_season,
            area_limits=area_limits,
            manual_crops=manual_crops,
            exclude_crops=tuple(str(c) for c in (exclude_crops or ()) if c),
            snapshot_sha256=self.небо.snapshot_sha256,
            реєстр_правил=self.правила,
            farm_resources=res_kw.get("farm_resources"),
            farm_machines=res_kw.get("farm_machines"),
            default_max_share_pct=default_max_share_pct,
            default_portfolio=default_portfolio,
        )
        if not знімки:
            return {"written": 0}
        return self.шлюз.викликати(
            "write_rotation_snapshots", {"organization_id": organization_id, "snapshots": знімки}
        )

    def _спланувати_портфель_організації(
        self,
        farm_mems: list[tuple[str, str, ПМ.FieldMemoryView]],
        *,
        target_season: int,
        trigger_ref: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """Запускає портфельний оптимізатор `спланувати_господарство` (MILP) один раз для господарства,
        щоб усунути монокультуру (напр. 92 % кукурудзи при поодинокому розв'язуванні полів)."""
        valid_mems = [
            m for _, _, m in farm_mems
            if isinstance(m.area_ha, (int, float)) and float(m.area_ha) > 0 and not ПМ._чи_заборонене_поле(m.field_id)
        ]
        if len(valid_mems) < 2:
            return None
        org_id = str(valid_mems[0].organization_id or "")
        res_kw = self._ресурси_для_живлення(org_id)
        t_ref = trigger_ref if isinstance(trigger_ref, dict) else {}
        farm_preset = str(t_ref.get("farm_preset") or "збалансований")
        if farm_preset not in КП.ПРЕСЕТИ_ГОСПОДАРСТВА:
            farm_preset = "збалансований"
        raw_cap = t_ref.get("макс_частка_культури", 0.40)
        max_share: float | None = float(raw_cap) if isinstance(raw_cap, (int, float)) and 0.05 < float(raw_cap) <= 1.0 else 0.40
        dryer_cap_raw = t_ref.get("потужність_сушарки_т_добу")
        if dryer_cap_raw is None:
            dryer_cap_raw = res_kw.get("потужність_сушарки_т_добу")
        if dryer_cap_raw is None:
            sum_dryer = 0.0
            for _m in (res_kw.get("farm_machines") or []):
                if not isinstance(_m, dict):
                    continue
                _mtxt = f"{_m.get('kind') or ''} {_m.get('category') or ''} {_m.get('name') or ''} {_m.get('operation') or ''}".lower()
                if any(_k in _mtxt for _k in ("сушар", "dryer")):
                    _cap_v = _m.get("capacity_t_day") or _m.get("productivity_t_day") or _m.get("потужність_т_добу")
                    if isinstance(_cap_v, (int, float)) and float(_cap_v) > 0:
                        sum_dryer += float(_cap_v)
            if sum_dryer > 0:
                dryer_cap_raw = sum_dryer
        dryer_cap_t_day: float | None = float(dryer_cap_raw) if isinstance(dryer_cap_raw, (int, float)) and float(dryer_cap_raw) > 0 else None
        dryer_days_raw = t_ref.get("днів_роботи_сушарки") or res_kw.get("днів_роботи_сушарки") or 20
        dryer_days = max(1, int(dryer_days_raw)) if isinstance(dryer_days_raw, (int, float)) else 20
        mach_src_arg = t_ref.get("джерело_техніки") or res_kw.get("джерело_техніки")
        from app.core.мозок import менеджер_планування as МПл
        mgr = МПл.МенеджерПланування(реєстр_правил=self.правила, extra_kwargs=res_kw)
        port_res = mgr.спланувати_господарство(
            valid_mems,
            target_season=target_season,
            farm_preset=farm_preset,  # type: ignore[arg-type]
            макс_частка_культури=max_share,
            використати_обмеження_парку_техніки=bool(res_kw.get("farm_machines")),
            потужність_сушарки_т_добу=dryer_cap_t_day,
            днів_роботи_сушарки=dryer_days,
            джерело_техніки=str(mach_src_arg) if mach_src_arg else None,
        )
        crop_by_field: dict[str, str] = {}
        for row_f in (port_res.get("поля") or []):
            pkg = row_f.get("обраний_пакет") if isinstance(row_f, dict) else None
            c_sel = (pkg or {}).get("культура_сезону") if isinstance(pkg, dict) else None
            if row_f.get("field_id") and c_sel:
                crop_by_field[str(row_f["field_id"])] = str(c_sel)
        summary = {
            "target_season": port_res.get("target_season"),
            "farm_preset": port_res.get("farm_preset"),
            "рушій_оптимізації": port_res.get("рушій_оптимізації"),
            "статус_оптимізації": port_res.get("статус_оптимізації"),
            "макс_частка_культури": max_share,
            "усього_полів": port_res.get("усього_полів"),
            "загальна_площа_га": port_res.get("загальна_площа_га"),
            "площа_за_культурою_га": port_res.get("площа_за_культурою_га"),
            "структура_посівів_відс": port_res.get("структура_посівів_відс"),
            "структура_посівів_3_роки_відс": port_res.get("структура_посівів_3_роки_відс"),
            "примітка_цін_3р": port_res.get("примітка_цін_3р"),
            "поля_без_площі_не_враховано": port_res.get("поля_без_площі_не_враховано"),
            "жертва_коня": port_res.get("жертва_коня"),
            "завантаження_ресурсів": port_res.get("завантаження_ресурсів"),
            "порушені_обмеження": port_res.get("порушені_обмеження"),
            "попередження": port_res.get("попередження"),
        }
        return {
            "crop_by_field": crop_by_field,
            "summary": summary,
            "_norm_ctx_by_field": port_res.get("_norm_ctx_by_field") or {},
        }

    def звірити_підсумки_сезону(
        self,
        plan_profiles: dict[str, Any],
        execution_summary: dict[str, Any],
        *,
        actual_yield_t_ha: float | None = None,
        actual_price_uah_t: float | None = None,
        actual_moisture_pct: float | None = None,
        actual_weather_type: str | None = None,
    ) -> dict[str, Any]:
        """Точка входу для навчання з сезону («прогноз → факт» через `навчання_сезону.py`)."""
        from app.core.мозок import навчання_сезону as НС
        return НС.звірити_прогноз_і_факт_сезону(
            plan_profiles,
            execution_summary,
            actual_yield_t_ha=actual_yield_t_ha,
            actual_price_uah_t=actual_price_uah_t,
            actual_moisture_pct=actual_moisture_pct,
            actual_weather_type=actual_weather_type,
        )

    def _записати_профіль(
        self,
        mem: ПМ.FieldMemoryView,
        profile: str,
        *,
        job_id: int | None = None,
        job_cache: dict[tuple[str, str, int, str], Any] | None = None,
        with_ai: bool = False,
        ai_use_opus: bool = False,
        ai_dry_run: bool | None = None,
        ai_farm_name: str = "",
        ai_engine: Any = None,
    ) -> dict[str, Any]:
        cache_dict = job_cache if isinstance(job_cache, dict) else {}
        field_key = (mem.organization_id, mem.field_id, int(mem.season))
        res_kw = self._ресурси_для_живлення(mem.organization_id)
        cached_rozbir = cache_dict.get((*field_key, "розбір_сезону"))
        cached_pipe_ctx = cache_dict.get((*field_key, "_pipe_norm_ctx"))
        farm_portfolio = cache_dict.get((mem.organization_id, "__farm__", int(mem.season) + 1, "_farm_portfolio"))
        portfolio_crop = (
            (farm_portfolio.get("crop_by_field") or {}).get(str(mem.field_id))
            if isinstance(farm_portfolio, dict)
            else None
        )
        portfolio_init_patches = {"ротація": {"force_crop": portfolio_crop}} if portfolio_crop else None

        # W7-B4 (002): обчислюємо спільний `cross_ctx` пайплайна ОДИН раз ДО першого `*_варіанти`,
        # щоб усі кроки S1..S7 (ротація, посів, живлення, захист, обробіток, збирання, бюджет)
        # працювали під одну узгоджену культуру з пайплайна / портфельного оптимізатора господарства.
        _pipe_ctx_profiles = (
            "ротація_варіанти",
            "посів_варіанти",
            "живлення_варіанти",
            "захист_варіанти",
            "обробіток_варіанти",
            "збирання_варіанти",
            "бюджет_варіанти",
        )
        if cached_pipe_ctx is None and profile in _pipe_ctx_profiles:
            from app.core.мозок import менеджер_планування as МПл
            mgr_b = МПл.МенеджерПланування(
                реєстр_правил=self.правила,
                extra_kwargs={**res_kw, **({"розбір_поля": cached_rozbir} if cached_rozbir else {})},
            )
            run_n = mgr_b.прогнати_сценарій_поля(
                mem,
                target_season=mem.season + 1,
                weather_scenario="нормальний",
                initial_patches=portfolio_init_patches,
                snapshot_sha256=self.небо.snapshot_sha256,
            )
            cached_pipe_ctx = run_n["базовий_контекст"]
            cache_dict[(*field_key, "_pipe_norm_ctx")] = cached_pipe_ctx

        if profile == "розбір_сезону":
            calc = РЗ.розібрати_сезон_поля(mem, sky=self.небо, реєстр_правил=self.правила)
            cache_dict[(*field_key, "розбір_сезону")] = calc
        elif profile == "ротація":
            calc = РВ.оцінити_ворота_сівозміни(mem, sky=self.небо, target_season=mem.season + 1)
        elif profile == "ротація_варіанти":
            calc = РВар.оцінити_варіанти_ротації(
                mem,
                target_season=mem.season + 1,
                snapshot_sha256=self.небо.snapshot_sha256,
                реєстр_правил=self.правила,
                cross_ctx=cached_pipe_ctx,
                farm_resources=res_kw.get("farm_resources"),
                constraint_patch=({"force_crop": portfolio_crop} if portfolio_crop else None),
            )
        elif profile == "посів":
            calc = ПП.оцінити_правила_посіву(mem, target_season=mem.season + 1, snapshot_sha256=self.небо.snapshot_sha256)
        elif profile == "живлення":
            calc = ЖПр.оцінити_правила_живлення(mem, target_season=mem.season + 1, snapshot_sha256=self.небо.snapshot_sha256)
        elif profile == "пайплайн_технології":
            from app.core.мозок import менеджер_планування as МПл
            calc = МПл.оцінити_пайплайн_технології(
                mem,
                target_season=mem.season + 1,
                snapshot_sha256=self.небо.snapshot_sha256,
                реєстр_правил=self.правила,
                розбір_поля=cached_rozbir,
                initial_patches=portfolio_init_patches,
                **res_kw,
            )
            cache_dict[(*field_key, "пайплайн_технології")] = calc
        elif profile == "посів_варіанти":
            from app.core.мозок import посів_варіанти as ПВар
            calc = ПВар.оцінити_варіанти_посіву(
                mem,
                target_season=mem.season + 1,
                реєстр_правил=self.правила,
                cross_ctx=cached_pipe_ctx,
                **res_kw,
            )
        elif profile == "живлення_варіанти":
            from app.core.мозок import живлення_варіанти as ЖВар
            calc = ЖВар.оцінити_варіанти_живлення(
                mem,
                target_season=mem.season + 1,
                реєстр_правил=self.правила,
                cross_ctx=cached_pipe_ctx,
                **res_kw,
            )
        elif profile == "захист_варіанти":
            from app.core.мозок import захист_варіанти as ЗВар
            calc = ЗВар.оцінити_варіанти_захисту(
                mem,
                target_season=mem.season + 1,
                реєстр_правил=self.правила,
                cross_ctx=cached_pipe_ctx,
                **res_kw,
            )
        elif profile == "обробіток_варіанти":
            from app.core.мозок import обробіток_варіанти as ОВар
            calc = ОВар.оцінити_варіанти_обробітку(
                mem,
                target_season=mem.season + 1,
                реєстр_правил=self.правила,
                cross_ctx=cached_pipe_ctx,
                **res_kw,
            )
        elif profile == "збирання_варіанти":
            from app.core.мозок import збирання_варіанти as ЗбВар
            calc = ЗбВар.оцінити_варіанти_збирання(
                mem,
                target_season=mem.season + 1,
                реєстр_правил=self.правила,
                cross_ctx=cached_pipe_ctx,
                **res_kw,
            )
        elif profile == "бюджет_варіанти":
            from app.core.мозок import бюджет_варіанти as БВар
            calc = (cached_pipe_ctx.stage_outputs.get("бюджет") if cached_pipe_ctx else None) or БВар.оцінити_бюджет_поля(
                mem,
                target_season=mem.season + 1,
                реєстр_правил=self.правила,
                cross_ctx=cached_pipe_ctx,
                **res_kw,
            )
            cache_dict[(*field_key, "бюджет_варіанти")] = calc
        else:
            raise ValueError(f"непідтримуваний профіль для запису в brain_run: {profile!r}")

        page_obj = copy.deepcopy(calc["page"] if "page" in calc else {k: v for k, v in calc.items() if k != "why"})
        if isinstance(farm_portfolio, dict) and profile in ("ротація_варіанти", "пайплайн_технології", "бюджет_варіанти"):
            page_obj["портфель_господарства"] = copy.deepcopy(farm_portfolio["summary"])
        why_obj = copy.deepcopy(calc.get("why") or {})
        ai_usage_entry: dict[str, Any] | None = None

        if with_ai and profile in ("розбір_сезону", "пайплайн_технології"):
            eng = ai_engine or self._отримати_інтелект_ші(dry_run=ai_dry_run)
            eff_opus = bool(ai_use_opus or self.ai_use_opus)
            if profile == "розбір_сезону":
                ai_res = eng.пояснити_розбір_поля(
                    mem,
                    calc,
                    farm_name=ai_farm_name,
                    use_opus=eff_opus,
                )
                page_obj["висновок_ші"] = ai_res
                why_obj["ai_field_review"] = {
                    "джерело": ai_res.get("джерело"),
                    "оцінка_ШІ_не_перевірено": ai_res.get("оцінка_ШІ_не_перевірено"),
                    "fallback_used": ai_res.get("fallback_used"),
                    "fallback_reason": ai_res.get("fallback_reason"),
                    "ai_meta": ai_res.get("ai_meta"),
                    "validation": ai_res.get("validation"),
                }
                ai_usage_entry = eng.tracker.calls[-1] if eng.tracker.calls else None
            elif profile == "пайплайн_технології":
                ai_res = eng.крос_аудит_планування(
                    mem,
                    calc,
                    rozbir_res=cached_rozbir,
                    farm_name=ai_farm_name,
                    use_opus=eff_opus,
                )
                page_obj["крос_аудит_ші"] = ai_res
                why_obj["ai_planning_audit"] = {
                    "джерело": ai_res.get("джерело"),
                    "оцінка_ШІ_не_перевірено": ai_res.get("оцінка_ШІ_не_перевірено"),
                    "fallback_used": ai_res.get("fallback_used"),
                    "fallback_reason": ai_res.get("fallback_reason"),
                    "ai_meta": ai_res.get("ai_meta"),
                    "validation": ai_res.get("validation"),
                }
                ai_usage_entry = eng.tracker.calls[-1] if eng.tracker.calls else None

            if ai_usage_entry is not None:
                why_obj.setdefault("ai_usage_log", []).append(ai_usage_entry)

        if isinstance(page_obj, dict):
            from app.core.мозок import аудит_чисел_поля as АЧП
            budget_recs = [
                *(res_kw.get("farm_resources") if isinstance(res_kw.get("farm_resources"), list) else []),
                *(res_kw.get("op_rates") if isinstance(res_kw.get("op_rates"), list) else []),
                *(res_kw.get("farm_cost_items") if isinstance(res_kw.get("farm_cost_items"), list) else []),
            ]
            if budget_recs or "походження_даних" not in page_obj:
                _b_page = page_obj if profile == "бюджет_варіанти" else (
                    (cache_dict.get((*field_key, "бюджет_варіанти")) or {}).get("page")
                    if isinstance(cache_dict.get((*field_key, "бюджет_варіанти")), dict)
                    else None
                )
                page_obj["походження_даних"] = АЧП.підсумувати_походження_даних(
                    mem,
                    extra_records=budget_recs if budget_recs else None,
                    budget_records=budget_recs if budget_recs else None,
                    budget_page=_b_page if isinstance(_b_page, dict) else None,
                    farm_resources=res_kw.get("farm_resources") if isinstance(res_kw.get("farm_resources"), list) else None,
                    op_rates=res_kw.get("op_rates") if isinstance(res_kw.get("op_rates"), list) else None,
                    farm_cost_items=res_kw.get("farm_cost_items") if isinstance(res_kw.get("farm_cost_items"), list) else None,
                    area_ha=getattr(mem, "area_ha", None),
                )
            if profile == "посів_варіанти":
                from app.core.мозок import календар_вікон as КВ
                rot_p = (
                    ((cache_dict.get((*field_key, "ротація_варіанти")) or {}).get("page") if isinstance(cache_dict.get((*field_key, "ротація_варіанти")), dict) else None)
                    or (cached_pipe_ctx.stage_outputs.get("ротація") if cached_pipe_ctx else None)
                )
                hrv_p = (
                    ((cache_dict.get((*field_key, "збирання_варіанти")) or {}).get("page") if isinstance(cache_dict.get((*field_key, "збирання_варіанти")), dict) else None)
                    or (cached_pipe_ctx.stage_outputs.get("збирання") if cached_pipe_ctx else None)
                )
                page_obj["світлофор_вікон"] = КВ.оцінити_світлофор_вікон_поля(
                    mem.field_id,
                    mem.field_name,
                    as_of_date=mem.as_of_date,
                    rot_page=rot_p,
                    sow_page=page_obj,
                    harv_page=hrv_p,
                )
                cache_dict[(*field_key, "посів_варіанти")] = calc
            elif profile == "пайплайн_технології":
                from app.core.мозок import календар_вікон as КВ
                # Зберігаємо вже порахований `спланувати_поле_3d` світлофор із реальними датами S1/S2/S6;
                # перераховуємо лише якщо він відсутній.
                if not isinstance(page_obj.get("світлофор_вікон"), dict):
                    _p_st = (cached_pipe_ctx.stage_outputs if cached_pipe_ctx else {}) or {}
                    page_obj["світлофор_вікон"] = КВ.оцінити_світлофор_вікон_поля(
                        mem.field_id,
                        mem.field_name,
                        as_of_date=mem.as_of_date,
                        rot_page=_p_st.get("ротація"),
                        sow_page=_p_st.get("посів"),
                        harv_page=_p_st.get("збирання"),
                    )
                # Реальність даних по блоку «кроки_планування» (S1..S6)
                _profs_pipe: dict[str, Any] = {}
                if isinstance(cached_rozbir, dict):
                    _profs_pipe["розбір_сезону"] = cached_rozbir
                _sel_by_wx = ((calc.get("куб_3d") or {}).get("by_weather") or {}).get("нормальний") or {}
                _st_out_pipe = (cached_pipe_ctx.stage_outputs if cached_pipe_ctx else {}) or _sel_by_wx.get("stage_outputs") or {}
                _st_map = {
                    "ротація": "ротація_варіанти",
                    "посів": "посів_варіанти",
                    "живлення": "живлення_варіанти",
                    "захист": "захист_варіанти",
                    "обробіток": "обробіток_варіанти",
                    "збирання": "збирання_варіанти",
                    "бюджет": "бюджет_варіанти",
                }
                for _sk, _pk in _st_map.items():
                    if isinstance(_st_out_pipe.get(_sk), dict):
                        _profs_pipe[_pk] = _st_out_pipe[_sk]
                    elif isinstance(cache_dict.get((*field_key, _pk)), dict):
                        _profs_pipe[_pk] = cache_dict[(*field_key, _pk)]
                if _profs_pipe:
                    _blocks_pipe = АЧП.обчислити_реальність_даних_по_блоках(mem, _profs_pipe)
                    _blocks_pipe["діри_даних"] = АЧП.визначити_діри_даних_поля(
                        mem,
                        _profs_pipe,
                        farm_resources=res_kw.get("farm_resources") if isinstance(res_kw.get("farm_resources"), list) else None,
                        op_rates=res_kw.get("op_rates") if isinstance(res_kw.get("op_rates"), list) else None,
                        farm_cost_items=res_kw.get("farm_cost_items") if isinstance(res_kw.get("farm_cost_items"), list) else None,
                    )
                    if "кроки_планування" in _blocks_pipe:
                        page_obj["реальність_даних_блоку"] = _blocks_pipe["кроки_планування"]
                    page_obj["реальність_даних_по_блоках"] = _blocks_pipe
            elif profile == "бюджет_варіанти":
                _profs_bud: dict[str, Any] = {"бюджет_варіанти": calc}
                if isinstance(cached_rozbir, dict):
                    _profs_bud["розбір_сезону"] = cached_rozbir
                for _pk in (
                    "ротація_варіанти",
                    "посів_варіанти",
                    "живлення_варіанти",
                    "захист_варіанти",
                    "обробіток_варіанти",
                    "збирання_варіанти",
                ):
                    if isinstance(cache_dict.get((*field_key, _pk)), dict):
                        _profs_bud[_pk] = cache_dict[(*field_key, _pk)]
                _blocks_bud = АЧП.обчислити_реальність_даних_по_блоках(mem, _profs_bud)
                _blocks_bud["діри_даних"] = АЧП.визначити_діри_даних_поля(
                    mem,
                    _profs_bud,
                    farm_resources=res_kw.get("farm_resources") if isinstance(res_kw.get("farm_resources"), list) else None,
                    op_rates=res_kw.get("op_rates") if isinstance(res_kw.get("op_rates"), list) else None,
                    farm_cost_items=res_kw.get("farm_cost_items") if isinstance(res_kw.get("farm_cost_items"), list) else None,
                )
                if "бюджет" in _blocks_bud:
                    page_obj["реальність_даних_блоку"] = _blocks_bud["бюджет"]
                page_obj["реальність_даних_по_блоках"] = _blocks_bud
            elif profile in ("ротація_варіанти", "живлення_варіанти", "захист_варіанти", "обробіток_варіанти", "збирання_варіанти"):
                cache_dict[(*field_key, profile)] = calc

        write_payload = {
            "organization_id": mem.organization_id,
            "field_id": mem.field_id,
            "season": int(mem.season),
            "profile": profile,
            "page": page_obj,
            "why": why_obj,
            "snapshot_sha256": self.небо.snapshot_sha256,
            "code_version": РЗ.ВЕРСІЯ_МОЗКУ,
            "as_of_date": mem.as_of_date,
            "memory_revision": int(mem.memory_revision),
            "job_id": job_id,
        }
        resp = self.шлюз.викликати("write_run", write_payload)
        return {
            "organization_id": mem.organization_id,
            "field_id": mem.field_id,
            "field_name": mem.field_name,
            "season": int(mem.season),
            "profile": profile,
            "with_ai": bool(with_ai and profile in ("розбір_сезону", "пайплайн_технології")),
            "ai_cost_usd": ai_usage_entry.get("cost_usd") if isinstance(ai_usage_entry, dict) else 0.0,
            "snapshot_sha256": self.небо.snapshot_sha256,
            "code_version": РЗ.ВЕРСІЯ_МОЗКУ,
            "gateway_response": resp,
        }

    def збудувати_резюме_господарства_ші(
        self,
        *,
        farm_budgets: list[dict[str, Any]],
        field_summaries: list[dict[str, Any]] | None = None,
        organization_name: str = "",
        season: int | None = None,
        use_opus: bool = False,
        dry_run: bool | None = None,
        ai_engine: Any = None,
    ) -> dict[str, Any]:
        """Агрегує бюджети полів і формує вихід (в) «Резюме для власника по господарству/бюджету»."""
        from app.core.мозок import бюджет_варіанти as БВар

        eff_season = int(season or self.default_season)
        farm_agg = БВар.звести_бюджет_господарства(farm_budgets)
        eng = ai_engine or self._отримати_інтелект_ші(dry_run=dry_run)
        return eng.резюме_господарства(
            farm_agg,
            field_summaries or [],
            organization_name=organization_name,
            season=eff_season,
            target_season=eff_season + 1,
            use_opus=bool(use_opus or self.ai_use_opus),
        )

    def записати_резюме_господарства_у_бюджет(
        self,
        mem: ПМ.FieldMemoryView,
        budget_calc: dict[str, Any],
        ai_farm_summary: dict[str, Any],
        *,
        job_id: int | None = None,
    ) -> dict[str, Any]:
        """Зберігає збудоване `резюме_господарства_ші` у `brain_run` (`бюджет_варіанти`) якірного поля господарства."""
        page_obj = copy.deepcopy(
            budget_calc["page"]
            if "page" in budget_calc
            else {k: v for k, v in budget_calc.items() if k != "why"}
        )
        why_obj = copy.deepcopy(budget_calc.get("why") or {})
        page_obj["резюме_господарства_ші"] = copy.deepcopy(ai_farm_summary)
        why_obj["ai_farm_summary"] = {
            "джерело": ai_farm_summary.get("джерело"),
            "оцінка_ШІ_не_перевірено": ai_farm_summary.get("оцінка_ШІ_не_перевірено"),
            "fallback_used": ai_farm_summary.get("fallback_used"),
            "fallback_reason": ai_farm_summary.get("fallback_reason"),
            "ai_meta": ai_farm_summary.get("ai_meta"),
            "validation": ai_farm_summary.get("validation"),
        }
        write_payload = {
            "organization_id": mem.organization_id,
            "field_id": mem.field_id,
            "season": int(mem.season),
            "profile": "бюджет_варіанти",
            "page": page_obj,
            "why": why_obj,
            "snapshot_sha256": self.небо.snapshot_sha256,
            "code_version": РЗ.ВЕРСІЯ_МОЗКУ,
            "as_of_date": mem.as_of_date,
            "memory_revision": int(mem.memory_revision),
            "job_id": job_id,
        }
        resp = self.шлюз.викликати("write_run", write_payload)
        return {
            "organization_id": mem.organization_id,
            "field_id": mem.field_id,
            "field_name": mem.field_name,
            "season": int(mem.season),
            "profile": "бюджет_варіанти",
            "with_ai": True,
            "ai_farm_summary_saved": True,
            "snapshot_sha256": self.небо.snapshot_sha256,
            "code_version": РЗ.ВЕРСІЯ_МОЗКУ,
            "gateway_response": resp,
        }

    def виконати_сценарій_що_якщо(
        self,
        mem: ПМ.FieldMemoryView,
        scenario: dict[str, Any] | None,
        *,
        farm_name: str = "",
        with_ai: bool = True,
        use_opus: bool = False,
        dry_run: bool | None = None,
        ai_engine: Any = None,
    ) -> dict[str, Any]:
        """Форма 3 · Пульт «Що-якщо»: детермінований перерахунок S1..S7 («Було → Стало») + пояснення ШІ ($0.20/виклик, $2/день).
        Базові записи `brain_run` поля НЕ перезаписуються."""
        from app.core.мозок import інтелект_ші as ШІ
        from app.core.мозок import сценарій_що_якщо as ЩЯ

        res_kw = self._ресурси_для_живлення(mem.organization_id)
        rozbir = РЗ.розібрати_сезон_поля(mem, sky=self.небо, реєстр_правил=self.правила)
        core_res = ЩЯ.порахувати_сценарій_що_якщо(
            mem,
            scenario,
            target_season=int(mem.season) + 1,
            snapshot_sha256=self.небо.snapshot_sha256,
            реєстр_правил=self.правила,
            розбір_поля=rozbir,
            **res_kw,
        )
        ai_res: dict[str, Any] | None = None
        if with_ai:
            eff_dry = self.ai_dry_run if dry_run is None else bool(dry_run)
            eng = ai_engine or ШІ.створити_інтелект_форми3(
                dry_run=eff_dry,
                max_usd_per_day=ШІ.ФОРМА3_МАКС_USD_ДЕНЬ,
                max_usd_per_run=ШІ.ФОРМА3_МАКС_USD_WHATIF,
            )
            ai_res = eng.пояснити_сценарій_що_якщо(
                mem,
                core_res,
                farm_name=farm_name,
                use_opus=bool(use_opus or self.ai_use_opus),
            )
        return {
            "form3_version": "1.0",
            "mode": "what_if_scenario",
            "field_id": mem.field_id,
            "field_name": mem.field_name,
            "season": int(mem.season),
            "target_season": int(mem.season) + 1,
            "core": core_res,
            "ai": ai_res,
        }

    def відповісти_на_питання_поля(
        self,
        mem: ПМ.FieldMemoryView,
        question: str,
        *,
        farm_name: str = "",
        dry_run: bool | None = None,
        ai_engine: Any = None,
    ) -> dict[str, Any]:
        """Форма 3 · Контекстне питання «Чому?» (Варіант В): швидка відповідь по фактах ядра (Sonnet 5.5, $0.05/запит, $2/день)."""
        from app.core.мозок import інтелект_ші as ШІ
        from app.core.мозок import менеджер_планування as МПл

        res_kw = self._ресурси_для_живлення(mem.organization_id)
        rozbir = РЗ.розібрати_сезон_поля(mem, sky=self.небо, реєстр_правил=self.правила)
        mgr = МПл.МенеджерПланування(
            реєстр_правил=self.правила,
            extra_kwargs={**res_kw, "розбір_поля": rozbir},
        )
        run_n = mgr.прогнати_сценарій_поля(
            mem,
            target_season=int(mem.season) + 1,
            weather_scenario="нормальний",
            snapshot_sha256=self.небо.snapshot_sha256,
        )
        ctx_n = run_n["базовий_контекст"]
        bud_res = ctx_n.stage_outputs.get("бюджет") or {}
        crop_t = ((ctx_n.couplings.get("crop_plan").value if ctx_n.couplings.get("crop_plan") else None) or {}).get("crop_t")
        pipe_brief = {"selected_package": {"культура_сезону": crop_t}}

        eff_dry = self.ai_dry_run if dry_run is None else bool(dry_run)
        eng = ai_engine or ШІ.створити_інтелект_форми3(
            dry_run=eff_dry,
            max_usd_per_day=ШІ.ФОРМА3_МАКС_USD_ДЕНЬ,
            max_usd_per_run=ШІ.ФОРМА3_МАКС_USD_QA,
        )
        ai_res = eng.відповісти_на_питання_поля(
            mem,
            question,
            rozbir_res=rozbir,
            pipeline_res=pipe_brief,
            budget_res=bud_res,
            farm_name=farm_name,
        )
        return {
            "form3_version": "1.0",
            "mode": "field_quick_qa",
            "field_id": mem.field_id,
            "field_name": mem.field_name,
            "season": int(mem.season),
            "question": str(question or "").strip()[:500],
            "ai": ai_res,
        }

    def перерахувати_всі_прив_язані(
        self,
        *,
        season: int | None = None,
        profiles: tuple[str, ...] = ("розбір_сезону", "ротація", "посів", "живлення"),
        organization_id: str | None = None,
        with_ai: bool | None = None,
        ai_use_opus: bool = False,
        ai_dry_run: bool | None = None,
    ) -> dict[str, Any]:
        """Команда «перерахувати всі прив'язані поля» для першого наповнення `brain_run`."""
        self.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)
        bindings = self._прив_язки()
        if organization_id:
            bindings = [b for b in bindings if b["organization_id"] == organization_id]
        eff_season = int(season or self.default_season)
        eff_ai = self.ai_enabled if with_ai is None else bool(with_ai)
        ai_eng = self._отримати_інтелект_ші(dry_run=ai_dry_run) if eff_ai else None
        записані: list[dict[str, Any]] = []
        job_cache: dict[tuple[str, str, int, str], Any] = {}
        _plan_profs = {
            "пайплайн_технології",
            "ротація_варіанти",
            "посів_варіанти",
            "живлення_варіанти",
            "захист_варіанти",
            "обробіток_варіанти",
            "збирання_варіанти",
            "бюджет_варіанти",
        }
        canon_profs_set = {ПСЕВДОНІМИ_ПРОФІЛІВ_ШІ.get(p, p) for p in profiles}
        by_org: dict[str, list[tuple[dict[str, Any], ПМ.FieldMemoryView]]] = {}
        for b in bindings:
            mem = self._побудувати_пам_ять(b["organization_id"], b["field_id"], eff_season, примусово_експорт=True)
            by_org.setdefault(str(b["organization_id"]), []).append((b, mem))

        rot_snap_written = 0
        rot_snap_errors: list[str] = []
        if canon_profs_set & _plan_profs:
            for b_org, b_list in by_org.items():
                if len(b_list) >= 2:
                    port = self._спланувати_портфель_організації(
                        [(b_org, str(m.field_id), m) for _, m in b_list],
                        target_season=eff_season + 1,
                    )
                    if port is not None:
                        job_cache[(b_org, "__farm__", eff_season + 1, "_farm_portfolio")] = port
                        _cached_ctxs = port.get("_norm_ctx_by_field") or {}
                        _crop_map = port.get("crop_by_field") or {}
                        for _fid_c, (_sel_c, _ctx_c) in _cached_ctxs.items():
                            if _crop_map.get(str(_fid_c)) and str(_crop_map.get(str(_fid_c))) == str(_sel_c):
                                job_cache[(b_org, str(_fid_c), eff_season, "_pipe_norm_ctx")] = _ctx_c
                    try:
                        sn_res = self.записати_знімки_ротації_господарства(
                            b_org,
                            [m for _, m in b_list],
                            target_season=eff_season + 1,
                            default_portfolio=port,
                        )
                        rot_snap_written += int((sn_res or {}).get("written") or 0)
                    except ПомилкаШлюзуМозку as exc:
                        rot_snap_errors.append(f"{b_org}: {exc}")

        for b_org, b_list in by_org.items():
            for b, mem in b_list:
                for prof in profiles:
                    canon_prof = ПСЕВДОНІМИ_ПРОФІЛІВ_ШІ.get(prof, prof)
                    prof_ai = eff_ai or (prof in ПСЕВДОНІМИ_ПРОФІЛІВ_ШІ)
                    rec = self._записати_профіль(
                        mem,
                        canon_prof,
                        job_id=None,
                        job_cache=job_cache,
                        with_ai=prof_ai,
                        ai_use_opus=ai_use_opus,
                        ai_dry_run=ai_dry_run,
                        ai_farm_name=str(b.get("farm") or ""),
                        ai_engine=ai_eng,
                    )
                    записані.append(rec)

        підсумок: dict[str, Any] = {
            "дія": "перерахувати_всі_прив_язані",
            "сезон": eff_season,
            "прив_язаних_полів": len(bindings),
            "записано_прогонів": len(записані),
            "rotation_snapshots_written": rot_snap_written,
            "rotation_snapshots_errors": rot_snap_errors,
            "snapshot_sha256": self.небо.snapshot_sha256,
            "code_version": РЗ.ВЕРСІЯ_МОЗКУ,
            "прогони": записані,
        }
        if ai_eng is not None:
            підсумок["ai_usage_summary"] = ai_eng.зведення_витрат()
        self.журнал_виконання.append(підсумок)
        return підсумок

    def _збагатити_trigger_ref_із_довідників(self, trigger_ref: dict[str, Any]) -> dict[str, Any]:
        """Доповнює `trigger_ref` (який від SQL-тригера може містити лише `dataset` і `rec_id`)
        назвами препаратів, діючих речовин і гібридів зі свіжозавантажених довідників шлюзу."""
        out = copy.deepcopy(trigger_ref)
        if not self._довідники_шлюзу:
            return out

        prep_by_id = {
            str(r.get("rec_id")): (r.get("data") or {})
            for r in (self._довідники_шлюзу.get("препарати") or [])
            if isinstance(r, dict) and r.get("rec_id")
        }
        ai_by_id = {
            str(r.get("rec_id")): (r.get("data") or {})
            for r in (self._довідники_шлюзу.get("діючі_речовини") or [])
            if isinstance(r, dict) and r.get("rec_id")
        }
        sklad_by_id = {
            str(r.get("rec_id")): (r.get("data") or {})
            for r in (self._довідники_шлюзу.get("склад_препаратів") or [])
            if isinstance(r, dict) and r.get("rec_id")
        }
        inter_by_id = {
            str(r.get("rec_id")): (r.get("data") or {})
            for r in (self._довідники_шлюзу.get("інтервали_сівозміни") or [])
            if isinstance(r, dict) and r.get("rec_id")
        }
        sorty_by_id = {
            str(r.get("rec_id")): (r.get("data") or {})
            for r in (self._довідники_шлюзу.get("сорти") or [])
            if isinstance(r, dict) and r.get("rec_id")
        }

        def _enrich_one(item: dict[str, Any]) -> None:
            ds = str(item.get("dataset") or "")
            rid = str(item.get("rec_id") or "")
            if not ds or not rid:
                return
            if ds == "препарати" and rid in prep_by_id:
                nm = prep_by_id[rid].get("назва")
                if nm:
                    item.setdefault("product", nm)
            elif ds == "склад_препаратів" and rid in sklad_by_id:
                sk = sklad_by_id[rid]
                p_rid = str(sk.get("препарат") or sk.get("препарат_rec_id") or "")
                a_rid = str(sk.get("речовина") or sk.get("діюча_речовина_rec_id") or "")
                if p_rid in prep_by_id and prep_by_id[p_rid].get("назва"):
                    item.setdefault("product", prep_by_id[p_rid]["назва"])
                if a_rid in ai_by_id:
                    ad = ai_by_id[a_rid]
                    ae = ad.get("назва_англ") or ad.get("active_en") or ad.get("назва")
                    if ae:
                        item.setdefault("ai_id", str(ae).strip().lower())
            elif ds == "діючі_речовини" and rid in ai_by_id:
                ad = ai_by_id[rid]
                ae = ad.get("назва_англ") or ad.get("active_en") or ad.get("назва")
                if ae:
                    item.setdefault("ai_id", str(ae).strip().lower())
                if ad.get("назва"):
                    item.setdefault("aliases", [str(ad["назва"]).strip().lower()])
            elif ds == "інтервали_сівозміни" and rid in inter_by_id:
                idn = inter_by_id[rid]
                sub = str(idn.get("речовина") or idn.get("active_en") or "")
                if sub in ai_by_id:
                    ad = ai_by_id[sub]
                    ae = ad.get("назва_англ") or ad.get("active_en") or ad.get("назва")
                    if ae:
                        item.setdefault("ai_id", str(ae).strip().lower())
                elif sub:
                    item.setdefault("ai_id", sub.strip().lower())
            elif ds == "сорти" and rid in sorty_by_id:
                sd = sorty_by_id[rid]
                if sd.get("назва"):
                    item.setdefault("variety", sd["назва"])

        _enrich_one(out)
        for sub_it in out.get("items") or []:
            if isinstance(sub_it, dict):
                _enrich_one(sub_it)
        return out

    def _визначити_зачеплені_профілі_й_поля(
        self,
        *,
        reason: str,
        trigger_ref: dict[str, Any],
        target_season: int,
    ) -> tuple[list[tuple[ПМ.FieldMemoryView, tuple[str, ...]]], list[tuple[str, str]]]:
        """Двоступеневий зворотний покажчик для загального `brain_job` (`organization_id = NULL`):
          Ступінь 1: `trigger_ref` → ключі інвалідації → зачеплені механізми Неба → зачеплені профілі (`розбір_сезону`, `ротація`);
          Ступінь 2: перевірка кожного прив'язаного поля проти зміненого правила / препарату / д.р. / гібрида."""
        trigger_ref = self._збагатити_trigger_ref_із_довідників(trigger_ref)
        r_low = reason.strip().lower()
        datasets: set[str] = set()
        if isinstance(trigger_ref.get("dataset"), str):
            datasets.add(trigger_ref["dataset"])
        for ds_i in trigger_ref.get("datasets") or []:
            if isinstance(ds_i, str):
                datasets.add(ds_i)
        for it in trigger_ref.get("items") or []:
            if isinstance(it, dict) and isinstance(it.get("dataset"), str):
                datasets.add(it["dataset"])

        is_rule = r_low in ("правило", "owner_rule", "rule") or ("rule_id" in trigger_ref and not datasets)
        is_hybrid = (
            r_low in ("гібрид", "сорт", "hybrid", "variety", "сорти")
            or bool(datasets & НАБОРИ_ТРИГЕРА_ГІБРИДІВ and not (datasets & НАБОРИ_ТРИГЕРА_ПРЕПАРАТІВ))
        )
        is_product = (
            r_low in ("препарат", "діюча_речовина", "product", "active_ingredient", "reference")
            or bool(datasets & НАБОРИ_ТРИГЕРА_ПРЕПАРАТІВ)
        )

        # Ступінь 1: ключі інвалідації → зачеплені механізми → профілі `brain_run`
        inv_keys: set[str] = set()
        rule_id = str(trigger_ref.get("rule_id") or "").strip()
        цільові_культури_ціни: set[str] = set()

        if is_rule and rule_id:
            inv_keys.add(f"rule:{rule_id}")
            цільові_культури_ціни = {к for к, р_ід in ПВ.КУЛЬТУРА_ДО_ПРАВИЛА_ЦІНИ.items() if р_ід == rule_id}
        elif is_hybrid:
            inv_keys.update({"ref:hybrid_fao", "ref:hybrid_herbicide_tech"})
        elif is_product:
            inv_keys.update({
                "ref:ai_carryover_group",
                "ref:ai_crop_hard_months",
                "ref:ai_crop_cond_months",
                "ref:ai_tech_tolerance",
            })

        зачеплені_мех = self.небо.зачеплені_механізми(inv_keys) if inv_keys else set(self.небо.mechanisms_by_id.keys())
        if is_rule and rule_id:
            for m in self.небо.mechanisms:
                if f"owner_rules:{rule_id}" in m["response_refs"]:
                    зачеплені_мех.add(m["id"])

        дозволені_профілі_run = ("розбір_сезону", "ротація", "посів")
        профілі_мех = {
            prof
            for mid in зачеплені_мех
            for prof in self.небо.mechanisms_by_id[mid]["profiles"]
            if prof in дозволені_профілі_run
        }
        if цільові_культури_ціни or (is_rule and rule_id.startswith(("ВЛ-ВАПНО-", "ВЛ-РІВНОЦІННІСТЬ-", "ВЛ-СУШІННЯ-", "ВЛ-N-MAX-"))):
            профілі_мех.add("розбір_сезону")
        if is_product:
            профілі_мех.update({"розбір_сезону", "ротація"})
        if is_hybrid and not профілі_мех:
            профілі_мех.update({"розбір_сезону", "посів"})

        впорядковані_профілі = tuple(p for p in дозволені_профілі_run if p in профілі_мех)

        # Ступінь 2: перевірка прив'язаних полів
        зачеплені_поля: list[tuple[ПМ.FieldMemoryView, tuple[str, ...]]] = []
        недоторкані_поля: list[tuple[str, str]] = []

        for b in self._прив_язки():
            org_id, fid = b["organization_id"], b["field_id"]
            mem = self._побудувати_пам_ять(org_id, fid, target_season, примусово_експорт=False)
            if not впорядковані_профілі:
                недоторкані_поля.append((org_id, fid))
                continue

            if is_rule and rule_id:
                if цільові_культури_ціни:
                    c_f = mem.факт("season.crop")
                    залежить = bool(c_f and str(c_f.value) in цільові_культури_ціни)
                elif rule_id.startswith("ВЛ-ВАПНО-"):
                    залежить = mem.факт("soil.ph_h2o") is not None
                elif rule_id.startswith("ВЛ-N-MAX-"):
                    залежить = mem.факт("nutrition.n_total_kg_ha") is not None
                elif rule_id.startswith("ВЛ-СУШІННЯ-"):
                    c_f = mem.факт("season.crop")
                    залежить = bool(c_f and str(c_f.value) in ("Кукурудза", "Кукурудза на зерно"))
                else:
                    залежить = True
                # Якщо змінилося правило вапнування / ціни / сушіння / стелі N — оновлюємо лише ті профілі, де воно бере участь
                профілі_поля = tuple(
                    p for p in впорядковані_профілі
                    if not (p == "ротація" and (цільові_культури_ціни or rule_id.startswith(("ВЛ-СУШІННЯ-", "ВЛ-N-MAX-", "ВЛ-ВАПНО-ЦІНА-", "ВЛ-ВАПНО-ВНЕСЕННЯ-", "ВЛ-ВАПНО-МАКС-", "ВЛ-ВАПНО-МІН-"))))
                )
            elif is_hybrid or is_product:
                залежить = mem.залежить_від_сутності(trigger_ref)
                профілі_поля = впорядковані_профілі
            else:
                залежить = True
                профілі_поля = впорядковані_профілі

            if залежить and профілі_поля:
                зачеплені_поля.append((mem, профілі_поля))
            else:
                недоторкані_поля.append((org_id, fid))

        return зачеплені_поля, недоторкані_поля

    def надіслати_пульс_слухача(self, *, worker_name: str = "form3_listener") -> bool:
        """Необов'язковий пульс слухача (не падає, якщо шлюз ще не має окремої таблиці пульсу)."""
        try:
            self.шлюз.викликати(
                "heartbeat",
                {
                    "worker_name": str(worker_name or "form3_listener"),
                    "organization_id": self.claim_organization_id,
                    "modes": list(self.claim_modes or ()),
                    "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                },
            )
            return True
        except Exception:
            return False

    def обробити_одне_завдання(self) -> dict[str, Any] | None:
        """Забирає одне завдання через `claim` (з необов'язковим фільтром за `organization_id` і `modes`),
        виконує вибірковий перерахунок, записує `write_run` або JSON Форми 3 і закриває `finish`."""
        claim_pl: dict[str, Any] = {}
        if self.claim_organization_id:
            claim_pl["organization_id"] = self.claim_organization_id
        if self.claim_modes:
            claim_pl["modes"] = list(self.claim_modes)
        raw_claim = self.шлюз.викликати("claim", claim_pl)
        job: dict[str, Any] | None = None
        if isinstance(raw_claim, dict):
            if "job" in raw_claim:
                job = raw_claim["job"] if isinstance(raw_claim["job"], dict) else None
            elif raw_claim.get("id") is not None:
                job = raw_claim
        if not job:
            return None

        job_id = int(job["id"])
        reason = str(job.get("reason") or "вручну")
        trigger_ref = job.get("trigger_ref") if isinstance(job.get("trigger_ref"), dict) else {}
        org_id = str(job.get("organization_id") or "").strip() or None
        field_id = str(job.get("field_id") or "").strip() or None
        target_season = int(job.get("season") or self.default_season)
        req_profile = str(job.get("profile") or trigger_ref.get("profile") or "").strip() or None  # 16.12: сторінки планування кладуть профіль у trigger_ref

        # Подвійний запобіжник ізоляції: якщо на обробнику задано фільтр господарства/режиму,
        # НІКОЛИ не виконувати загальне (organization_id=None) або чуже завдання навіть при старому шлюзі!
        if self.claim_organization_id and org_id != self.claim_organization_id:
            raise ПомилкаШлюзуМозку(
                f"запобіжник ізоляції: очікувано organization_id={self.claim_organization_id}, отримано {org_id!r} (job #{job_id}); оновіть фільтр claim у brain-worker"
            )
        if self.claim_modes:
            got_mode = str(trigger_ref.get("mode") or "").strip().lower()
            if got_mode not in self.claim_modes:
                raise ПомилкаШлюзуМозку(
                    f"запобіжник ізоляції: очікувано mode in {self.claim_modes}, отримано {got_mode!r} (job #{job_id}); оновіть фільтр claim у brain-worker"
                )

        try:
            # Оновлюємо правила та/або змінені набори довідників зі шлюзу перед перерахунком
            ds_to_refresh: set[str] = set()
            if isinstance(trigger_ref.get("dataset"), str):
                ds_to_refresh.add(trigger_ref["dataset"])
            for ds_i in trigger_ref.get("datasets") or []:
                if isinstance(ds_i, str):
                    ds_to_refresh.add(ds_i)
            for it in trigger_ref.get("items") or []:
                if isinstance(it, dict) and isinstance(it.get("dataset"), str):
                    ds_to_refresh.add(it["dataset"])

            r_low = reason.strip().lower()
            refresh_rules = r_low in ("правило", "owner_rule", "rule", "вручну", "manual") or "rule_id" in trigger_ref
            refresh_refs = bool(ds_to_refresh) or r_low in ("препарат", "гібрид", "сорт", "product", "hybrid", "active_ingredient", "reference")
            if refresh_refs and not ds_to_refresh:
                ds_to_refresh = set(НАБОРИ_ТРИГЕРА_ПРЕПАРАТІВ | НАБОРИ_ТРИГЕРА_ГІБРИДІВ)

            self.оновити_знання_зі_шлюзу(
                оновити_довідники=refresh_refs,
                оновити_правила=refresh_rules,
                лише_набори=ds_to_refresh if ds_to_refresh else None,
            )

            # W12 (відновлено при прийманні 19.12): оцінка ручного розкладу ротації — лише відповідь у завданні,
            # без запису brain_run і без ШІ.
            if str(trigger_ref.get("mode") or "").strip().lower() == "evaluate_manual_rotation":
                if not org_id:
                    raise ПомилкаШлюзуМозку("ручна оцінка ротації потребує organization_id")
                manual_raw = trigger_ref.get("manual") if isinstance(trigger_ref.get("manual"), dict) else {}
                ts_raw = trigger_ref.get("target_season")
                рік_оц = int(ts_raw) if isinstance(ts_raw, (int, float)) else target_season + 1
                mems_m = []
                for b in self._прив_язки():
                    if str(b.get("organization_id") or "") != org_id:
                        continue
                    fid_m = str(b.get("field_id") or "")
                    if not fid_m or ПМ._чи_заборонене_поле(fid_m):
                        continue
                    mems_m.append(self._побудувати_пам_ять(org_id, fid_m, target_season, примусово_експорт=True))
                manual_m = {str(k): str(v) for k, v in manual_raw.items() if str(v or "").strip()}
                res_kw_m = self._ресурси_для_живлення(org_id)
                оцінка = РВар.оцінити_ручний_розклад_ротації(
                    mems_m,
                    manual_m,
                    target_season=рік_оц,
                    snapshot_sha256=self.небо.snapshot_sha256,
                    реєстр_правил=self.правила,
                    farm_resources=res_kw_m.get("farm_resources"),
                    farm_machines=res_kw_m.get("farm_machines"),
                )
                msg_m = json.dumps(оцінка, ensure_ascii=False, default=str)
                self.шлюз.викликати("finish", {"job_id": job_id, "message": msg_m})
                підсумок_m: dict[str, Any] = {
                    "job_id": job_id,
                    "reason": reason,
                    "trigger_ref": copy.deepcopy(trigger_ref),
                    "status": "готово",
                    "recalculated_runs": [],
                    "recalculated_fields": [],
                    "untouched_fields": [],
                    "snapshot_sha256": self.небо.snapshot_sha256,
                    "message": msg_m,
                }
                self.журнал_виконання.append(підсумок_m)
                return підсумок_m

            # W14: цикл «Прогноз → Факт» (`season_calibration` / `forecast_vs_fact`) —
            # повертає пропозиції для `plan_calibration_decision` БЕЗ автозміни правил Власника і без ШІ.
            if str(trigger_ref.get("mode") or "").strip().lower() in ("season_calibration", "forecast_vs_fact"):
                if not org_id or not field_id:
                    raise ПомилкаШлюзуМозку("режим season_calibration потребує organization_id і field_id")
                if ПМ._чи_заборонене_поле(field_id):
                    raise ПомилкаШлюзуМозку("завдання вказує на закрите межею поле")
                latest_cal = self.шлюз.отримати_brain_field_latest(org_id, field_id, season=target_season)
                exec_cal = trigger_ref.get("execution_summary") if isinstance(trigger_ref.get("execution_summary"), dict) else None
                cal_res = self.звірити_підсумки_сезону(
                    latest_cal if isinstance(latest_cal, dict) else {},
                    exec_cal,
                    actual_yield_t_ha=trigger_ref.get("actual_yield_t_ha"),
                    actual_price_uah_t=trigger_ref.get("actual_price_uah_t"),
                    actual_moisture_pct=trigger_ref.get("actual_moisture_pct"),
                    actual_weather_type=trigger_ref.get("actual_weather_type"),
                )
                if isinstance(cal_res, dict):
                    cal_res["потребує_підтвердження_консультанта"] = True
                    cal_res["автозміна_правил_власника"] = False
                    cal_res["цільова_таблиця"] = "plan_calibration_decision"
                msg_cal = json.dumps(cal_res, ensure_ascii=False, default=str)
                self.шлюз.викликати("finish", {"job_id": job_id, "message": msg_cal})
                підсумок_cal: dict[str, Any] = {
                    "job_id": job_id,
                    "reason": reason,
                    "trigger_ref": copy.deepcopy(trigger_ref),
                    "status": "готово",
                    "recalculated_runs": [],
                    "recalculated_fields": [],
                    "untouched_fields": [],
                    "snapshot_sha256": self._небо.snapshot_sha256 if self._небо is not None else "",
                    "message": msg_cal,
                }
                self.журнал_виконання.append(підсумок_cal)
                return підсумок_cal

            записані_прогони: list[dict[str, Any]] = []
            недоторкані: list[tuple[str, str]] = []
            job_cache: dict[tuple[str, str, int, str], Any] = {}
            explicit_profs = _розгорнути_запитані_профілі(req_profile, trigger_ref)
            job_with_ai = _чи_запитано_ші(req_profile, trigger_ref, worker_ai_enabled=self.ai_enabled)
            job_ai_opus = bool(trigger_ref.get("ai_use_opus") or self.ai_use_opus)
            job_ai_dry = trigger_ref.get("ai_dry_run") if "ai_dry_run" in trigger_ref else None
            job_ai_max_usd = trigger_ref.get("ai_max_usd")
            form3_mode_top = str(trigger_ref.get("mode") or "").strip().lower()
            is_form3_job = form3_mode_top in ("what_if_scenario", "field_quick_qa")
            job_ai_engine = (
                self._отримати_інтелект_ші(
                    dry_run=bool(job_ai_dry) if job_ai_dry is not None else None,
                    max_usd_per_run=float(job_ai_max_usd) if isinstance(job_ai_max_usd, (int, float)) else None,
                )
                if (job_with_ai and not is_form3_job)
                else None
            )
            ai_farm_summary: dict[str, Any] | None = None
            farm_name_for_ai = ""
            farm_field_summaries: list[dict[str, Any]] = []

            if org_id and field_id:
                if ПМ._чи_заборонене_поле(field_id):
                    raise ПомилкаШлюзуМозку("завдання вказує на закрите межею поле")
                bindings_all = self._прив_язки()
                прив_ключі = {(str(b.get("organization_id") or ""), str(b.get("field_id") or "")) for b in bindings_all}
                if (org_id, field_id) not in прив_ключі:
                    raise ПомилкаШлюзуМозку("поле не відкрите обробнику")
                farm_name_for_ai = next(
                    (str(b.get("farm") or "") for b in bindings_all if b["organization_id"] == org_id and b["field_id"] == field_id),
                    "",
                )
                mem = self._побудувати_пам_ять(org_id, field_id, target_season, примусово_експорт=True)
                form3_mode = str(trigger_ref.get("mode") or "").strip().lower()
                if form3_mode in ("what_if_scenario", "field_quick_qa"):
                    # W0 P0-11: для Форми 3 НІКОЛИ не передаємо загальний $10/день job_ai_engine без денного журналу!
                    # Передаємо лише явно ін'єктований тестовий self._ai_engine (якщо є), інакше створюється
                    # `створити_інтелект_форми3()` із жорсткою стелею $2.00/день і стійким файлом обліку.
                    f3_eng = self._ai_engine if self._injected_ai_engine else None
                    if form3_mode == "what_if_scenario":
                        f3_res = self.виконати_сценарій_що_якщо(
                            mem,
                            trigger_ref.get("scenario") if isinstance(trigger_ref.get("scenario"), dict) else {},
                            farm_name=farm_name_for_ai,
                            with_ai=bool(trigger_ref.get("with_ai", True)),
                            use_opus=job_ai_opus,
                            dry_run=job_ai_dry,
                            ai_engine=f3_eng,
                        )
                    else:
                        f3_res = self.відповісти_на_питання_поля(
                            mem,
                            str(trigger_ref.get("question") or ""),
                            farm_name=farm_name_for_ai,
                            dry_run=job_ai_dry,
                            ai_engine=f3_eng,
                        )
                    msg_f3 = _упакувати_повідомлення_форми3(f3_res)
                    self.шлюз.викликати("finish", {"job_id": job_id, "message": msg_f3})
                    підсумок_f3: dict[str, Any] = {
                        "job_id": job_id,
                        "reason": reason,
                        "trigger_ref": copy.deepcopy(trigger_ref),
                        "status": "готово",
                        "recalculated_runs": [],
                        "recalculated_fields": [],
                        "untouched_fields": [],
                        "snapshot_sha256": self.небо.snapshot_sha256,
                        "message": msg_f3,
                        "form3_result": f3_res,
                    }
                    self.журнал_виконання.append(підсумок_f3)
                    return підсумок_f3

                profs = explicit_profs or ("розбір_сезону", "ротація")
                for prof in profs:
                    записані_прогони.append(
                        self._записати_профіль(
                            mem,
                            prof,
                            job_id=job_id,
                            job_cache=job_cache,
                            with_ai=job_with_ai,
                            ai_use_opus=job_ai_opus,
                            ai_dry_run=job_ai_dry,
                            ai_farm_name=farm_name_for_ai,
                            ai_engine=job_ai_engine,
                        )
                    )
            elif org_id and not field_id:
                # Масове завдання на конкретне господарство (W0 Г2 + W2 AI): підтримуємо всі 12 профілів і `повний_сезон`,
                # суворо фільтруємо за `org_id` та опційним `trigger_ref.field_ids`, не чіпаючи інші господарства!
                req_fids = trigger_ref.get("field_ids")
                sel_fids = {str(x).strip() for x in req_fids if str(x).strip()} if (isinstance(req_fids, list) and req_fids) else None
                farm_profs = explicit_profs or ("розбір_сезону", "ротація")
                farm_mems: list[tuple[str, str, ПМ.FieldMemoryView]] = []
                for b in self._прив_язки():
                    b_org, b_fid = str(b.get("organization_id") or ""), str(b.get("field_id") or "")
                    if b_org != org_id:
                        недоторкані.append((b_org, b_fid))
                        continue
                    if ПМ._чи_заборонене_поле(b_fid):
                        недоторкані.append((b_org, b_fid))
                        continue
                    if sel_fids is not None and b_fid not in sel_fids:
                        недоторкані.append((b_org, b_fid))
                        continue
                    if not farm_name_for_ai and b.get("farm"):
                        farm_name_for_ai = str(b.get("farm") or "")
                    mem = self._побудувати_пам_ять(b_org, b_fid, target_season, примусово_експорт=True)
                    farm_mems.append((b_org, b_fid, mem))

                # W9 / Аудит B #1: спочатку портфельна оптимізація господарства (баланс культур + техніка),
                # потім попольні профілі S1..S7 під узгоджений портфель!
                _plan_set = {
                    "пайплайн_технології",
                    "ротація_варіанти",
                    "посів_варіанти",
                    "живлення_варіанти",
                    "захист_варіанти",
                    "обробіток_варіанти",
                    "збирання_варіанти",
                    "бюджет_варіанти",
                }
                port_org = None
                if len(farm_mems) >= 2 and (set(farm_profs) & _plan_set):
                    port_org = self._спланувати_портфель_організації(
                        farm_mems,
                        target_season=target_season + 1,
                        trigger_ref=trigger_ref,
                    )
                    if port_org is not None:
                        job_cache[(org_id, "__farm__", target_season + 1, "_farm_portfolio")] = port_org
                    if (
                        reason == "ротація_межі"
                        or str(trigger_ref.get("mode") or "").strip().lower() == "rotation_bounds"
                        or "ротація_варіанти" in farm_profs
                    ):
                        _u_limits = trigger_ref.get("limits") if isinstance(trigger_ref.get("limits"), dict) else None
                        _u_manual = trigger_ref.get("manual") if isinstance(trigger_ref.get("manual"), dict) else None
                        # W12 (приймання): галочки «Дозволені культури господарства» з екрана Ротації
                        _u_excl = [str(c) for c in (trigger_ref.get("exclude_crops") or []) if isinstance(c, str) and c.strip()]
                        try:
                            self.записати_знімки_ротації_господарства(
                                org_id,
                                [m for _, _, m in farm_mems],
                                target_season=target_season + 1,
                                area_limits=_u_limits,
                                manual_crops=_u_manual,
                                default_portfolio=port_org if (not _u_limits and not _u_manual and not _u_excl) else None,
                                exclude_crops=_u_excl,
                            )
                        except ПомилкаШлюзуМозку:
                            pass

                for b_org, b_fid, mem in farm_mems:
                    for prof in farm_profs:
                        записані_прогони.append(
                            self._записати_профіль(
                                mem,
                                prof,
                                job_id=job_id,
                                job_cache=job_cache,
                                with_ai=job_with_ai,
                                ai_use_opus=job_ai_opus,
                                ai_dry_run=job_ai_dry,
                                ai_farm_name=farm_name_for_ai,
                                ai_engine=job_ai_engine,
                            )
                        )
                    if job_with_ai:
                        b_calc = job_cache.get((b_org, b_fid, int(mem.season), "бюджет_варіанти"))
                        an_calc = job_cache.get((b_org, b_fid, int(mem.season), "розбір_сезону"))
                        if isinstance(b_calc, dict):
                            vs = b_calc.get("варіанти") or []
                            ріш = vs[0].get("рішення_етапу") if vs and isinstance(vs[0], dict) else {}
                            w3 = ріш.get("три_погоди") or {}
                            farm_field_summaries.append({
                                "field_id": mem.field_id,
                                "field_name": mem.field_name,
                                "area_ha": mem.area_ha,
                                "crop": ріш.get("культура"),
                                "normal_diff_uah_ha": (w3.get("нормальний") or {}).get("різниця_грн_га"),
                                "dry_diff_uah_ha": (w3.get("сухий") or {}).get("різниця_грн_га"),
                                "wet_diff_uah_ha": (w3.get("вологий") or {}).get("різниця_грн_га"),
                                "loss_gap_uah_ha": ((an_calc or {}).get("page") or {}).get("сила_поля", {}).get("розрив_грн_га"),
                            })
                if job_with_ai and "бюджет_варіанти" in farm_profs:
                    farm_budgets = [
                        v
                        for (k_org, _k_fid, _k_seas, k_prof), v in job_cache.items()
                        if k_org == org_id and k_prof == "бюджет_варіанти" and isinstance(v, dict)
                    ]
                    if farm_budgets:
                        ai_farm_summary = self.збудувати_резюме_господарства_ші(
                            farm_budgets=farm_budgets,
                            field_summaries=farm_field_summaries,
                            organization_name=farm_name_for_ai,
                            season=target_season,
                            use_opus=job_ai_opus,
                            dry_run=job_ai_dry,
                            ai_engine=job_ai_engine,
                        )
                        if isinstance(ai_farm_summary, dict):
                            for (_m_org, _m_fid, m_obj) in farm_mems:
                                b_anchor = job_cache.get((_m_org, _m_fid, int(m_obj.season), "бюджет_варіанти"))
                                if isinstance(b_anchor, dict):
                                    записані_прогони.append(
                                        self.записати_резюме_господарства_у_бюджет(
                                            m_obj,
                                            b_anchor,
                                            ai_farm_summary,
                                            job_id=job_id,
                                        )
                                    )
                                    break
            else:
                зачеплені, недоторкані = self._визначити_зачеплені_профілі_й_поля(
                    reason=reason,
                    trigger_ref=trigger_ref,
                    target_season=target_season,
                )
                for mem, profs in зачеплені:
                    if explicit_profs:
                        eff_profs = explicit_profs
                    else:
                        eff_profs = tuple(p for p in profs if (not req_profile or p == req_profile))
                    for prof in eff_profs:
                        записані_прогони.append(
                            self._записати_профіль(
                                mem,
                                prof,
                                job_id=job_id,
                                job_cache=job_cache,
                                with_ai=job_with_ai,
                                ai_use_opus=job_ai_opus,
                                ai_dry_run=job_ai_dry,
                                ai_engine=job_ai_engine,
                            )
                        )

            зачеплені_назви = sorted({r["field_name"] for r in записані_прогони})
            msg = (
                f"готово: перераховано {len(записані_прогони)} прогонів на {len(зачеплені_назви)} полях "
                f"({', '.join(зачеплені_назви) if зачеплені_назви else 'жодне привʼязане поле не зачеплене'}); "
                f"недоторканих полів: {len(недоторкані)}"
            )
            self.шлюз.викликати("finish", {"job_id": job_id, "message": msg})
            підсумок: dict[str, Any] = {
                "job_id": job_id,
                "reason": reason,
                "trigger_ref": copy.deepcopy(trigger_ref),
                "status": "готово",
                "recalculated_runs": записані_прогони,
                "recalculated_fields": sorted({(r["organization_id"], r["field_id"]) for r in записані_прогони}),
                "untouched_fields": недоторкані,
                "snapshot_sha256": self.небо.snapshot_sha256,
                "message": msg,
            }
            if job_ai_engine is not None:
                підсумок["ai_usage_summary"] = job_ai_engine.зведення_витрат()
            if ai_farm_summary is not None:
                підсумок["ai_farm_summary"] = ai_farm_summary
            self.журнал_виконання.append(підсумок)
            return підсумок
        except Exception as exc:
            prob = "поле не відкрите обробнику" if (isinstance(exc, ПомилкаШлюзуМозку) and "поле не відкрите обробнику" in str(exc)) else f"{type(exc).__name__}: {exc}"
            self.шлюз.викликати("finish", {"job_id": job_id, "problem": prob})
            підсумок_пом = {
                "job_id": job_id,
                "reason": reason,
                "trigger_ref": copy.deepcopy(trigger_ref),
                "status": "помилка",
                "problem": prob,
            }
            self.журнал_виконання.append(підсумок_пом)
            raise

    def обробити_чергу(self, *, макс_завдань: int = 50) -> list[dict[str, Any]]:
        """Вичерпує всі наявні завдання `brain_job` у черзі (до `макс_завдань`)."""
        виконані: list[dict[str, Any]] = []
        for _ in range(max(1, int(макс_завдань))):
            res = self.обробити_одне_завдання()
            if res is None:
                break
            виконані.append(res)
        return виконані


class ПідставнийШлюзЗіЗнімка:
    """Повноцінний підставний шлюз `brain-worker` у пам'яті поверх локальної теки `знімок_бази`.

    Точно відтворює:
      • усі 8 дій шлюзу (`bindings`, `export_field`, `weather_series`, `reference`, `owner_rules`,
        `claim`, `write_run`, `finish`);
      • незмінну таблицю `brain_run` та подання `brain_field_latest`;
      • дії адміністратора на тестовому сайті (`сайт_оновити_правило_власника`, `сайт_додати_препарат`,
        `сайт_додати_гібрид`) із записом історії `brain_owner_rule_history` («було → стало») та
        злиттям (коалесценцією) тригерів `reference_records` в ОДНЕ завдання `brain_job`.
    Жодного файлу на диску не змінює і до мережі не звертається.
    """

    def __init__(
        self,
        тека_знімка: str | pathlib.Path,
        *,
        засіяти_типові_правила_якщо_порожньо: bool = True,
        додаткові_теки_господарств: list[str | pathlib.Path] | tuple[str | pathlib.Path, ...] | None = None,
    ) -> None:
        self.тека_знімка = pathlib.Path(тека_знімка)
        if not self.тека_знімка.exists():
            raise FileNotFoundError(f"теку знімка бази не знайдено: {self.тека_знімка}")

        self._bindings: list[dict[str, Any]] = []
        self._exports: dict[tuple[str, str], dict[str, Any]] = {}
        self._weather_by_org_zone: dict[tuple[str, str], dict[str, Any]] = {}
        self.reference_datasets: dict[str, list[dict[str, Any]]] = {}
        self.owner_rules_table: dict[str, dict[str, Any]] = {}
        self.owner_rule_history: list[dict[str, Any]] = []
        self.brain_jobs: list[dict[str, Any]] = []
        self.brain_runs: list[dict[str, Any]] = []
        self.brain_field_latest: dict[tuple[str, str, int, str], dict[str, Any]] = {}
        self.farm_resources_by_org: dict[str, dict[str, Any]] = {}
        self.журнал_запитів_шлюзу: list[tuple[str, dict[str, Any]]] = []

        self._завантажити_поля_зі_знімка()
        for extra in (додаткові_теки_господарств or ()):
            self._завантажити_додаткову_теку_господарства(pathlib.Path(extra))
        self._завантажити_довідники_зі_знімка()
        self._завантажити_правила_зі_знімка(засіяти_типові_правила_якщо_порожньо)

    def _завантажити_поля_зі_знімка(self) -> None:
        for fp in sorted(self.тека_знімка.glob("поле_*.json")):
            bundle = json.loads(fp.read_text(encoding="utf-8"))
            f_obj = bundle.get("field") or {}
            if ПМ._чи_заборонене_поле(f_obj):
                continue
            org_obj = bundle.get("organization") or {}
            org_id = str(org_obj.get("id") or "")
            fid = str(f_obj.get("id") or "")
            if not org_id or not fid:
                continue
            for ws in bundle.get("weather_series") or []:
                if isinstance(ws, dict) and ws.get("zone_id"):
                    self._weather_by_org_zone[(org_id, str(ws["zone_id"]))] = copy.deepcopy(ws)
            # Імітуємо реальний `export_field`, де `weather_series` запитується окремою дією `weather_series`
            bundle_no_csv = {k: copy.deepcopy(v) for k, v in bundle.items() if k != "weather_series"}
            self._exports[(org_id, fid)] = bundle_no_csv
            self._bindings.append({
                "organization_id": org_id,
                "field_id": fid,
                "farm": str(org_obj.get("name") or ""),
            })

    def _завантажити_додаткову_теку_господарства(self, тека: pathlib.Path) -> None:
        """Завантажує розкладену теку господарства (спільне.json + погода.json + поля/поле_*.json)."""
        if not тека.exists():
            raise FileNotFoundError(f"теку господарства не знайдено: {тека}")
        спільне = json.loads((тека / "спільне.json").read_text(encoding="utf-8"))
        org_obj = спільне.get("organization") or {}
        org_id = str(org_obj.get("id") or "")
        if not org_id:
            return
        wx_path = тека / "погода.json"
        if wx_path.exists():
            wx_raw = json.loads(wx_path.read_text(encoding="utf-8"))
            wx_items = wx_raw if isinstance(wx_raw, list) else (wx_raw.values() if isinstance(wx_raw, dict) else [])
            for ws in wx_items:
                if isinstance(ws, dict) and ws.get("zone_id"):
                    self._weather_by_org_zone[(org_id, str(ws["zone_id"]))] = copy.deepcopy(ws)
        seen_keys = set(self._exports.keys())
        for fp in sorted((тека / "поля").glob("поле_*.json")):
            f_obj = json.loads(fp.read_text(encoding="utf-8"))
            if ПМ._чи_заборонене_поле(f_obj):
                continue
            fid = str(f_obj.get("id") or "")
            if not fid:
                continue
            bundle = dict(спільне)
            bundle["field"] = f_obj
            self._exports[(org_id, fid)] = bundle
            if (org_id, fid) not in seen_keys:
                seen_keys.add((org_id, fid))
                self._bindings.append({
                    "organization_id": org_id,
                    "field_id": fid,
                    "farm": str(org_obj.get("name") or ""),
                })

    def _завантажити_довідники_зі_знімка(self) -> None:
        ref_dir = self.тека_знімка / "довідники"
        for ds in НАБОРИ_ДОВІДНИКІВ:
            p = ref_dir / f"{ds}.json"
            self.reference_datasets[ds] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []

    def _завантажити_правила_зі_знімка(self, засіяти_якщо_порожньо: bool) -> None:
        p_db = self.тека_знімка / "правила_власника_з_бази.json"
        rows = json.loads(p_db.read_text(encoding="utf-8")) if p_db.exists() else []
        if not rows and засіяти_якщо_порожньо:
            типові = ПВ.РеєстрПравилВласника.завантажити_типові()
            for r in типові.для_таблиць_рушія().values():
                rid = r["rule_id"]
                is_prov = bool(r.get("provisional"))
                self.owner_rules_table[rid] = {
                    "rule_id": rid,
                    "title": r["title"],
                    "value": copy.deepcopy(r["value"]),
                    "unit": r["unit"],
                    "said_on": r["said_on"],
                    "source": r["source"],
                    "effective_from": r.get("effective_from") or r["said_on"],
                    "status": "кандидат" if is_prov else "чинне",
                    "revision": int(r.get("revision") or 1),
                    "updated_at": "2026-12-15T00:00:00+00:00",
                }
        else:
            for r in rows:
                if isinstance(r, dict) and r.get("rule_id"):
                    self.owner_rules_table[str(r["rule_id"])] = copy.deepcopy(r)

    def викликати(self, action: str, payload: dict[str, Any] | None = None) -> Any:
        pl = copy.deepcopy(payload or {})
        self.журнал_запитів_шлюзу.append((action, pl))

        if action == "bindings":
            return copy.deepcopy(self._bindings)

        if action == "farm_resources":
            org_k = str(pl.get("organization_id") or "")
            stored = self.farm_resources_by_org.get(org_k)
            if isinstance(stored, dict):
                return copy.deepcopy(stored)
            return {"resources": [], "machines": [], "op_rates": [], "cost_items": []}

        if action == "write_rotation_snapshots":
            return {"written": len(pl.get("snapshots") or {})}

        if action == "export_field":
            key = (str(pl.get("organization_id") or ""), str(pl.get("field_id") or ""))
            if key not in self._exports:
                raise ПомилкаШлюзуМозку(f"поле {key} не прив'язане до цього пристрою")
            return copy.deepcopy(self._exports[key])

        if action == "weather_series":
            key = (str(pl.get("organization_id") or ""), str(pl.get("zone_id") or ""))
            return copy.deepcopy(self._weather_by_org_zone.get(key) or {"zone_id": key[1], "csv": ""})

        if action == "reference":
            ds = str(pl.get("dataset") or "")
            off = max(0, int(pl.get("offset") or 0))
            lim = max(1, min(int(pl.get("limit") or МАКС_ЛІМІТ_ДОВІДНИКА), МАКС_ЛІМІТ_ДОВІДНИКА))
            all_rows = [r for r in (self.reference_datasets.get(ds) or []) if not r.get("archived")]
            slice_rows = copy.deepcopy(all_rows[off : off + lim])
            return {"rows": slice_rows, "count": len(all_rows)}

        if action == "owner_rules":
            return [copy.deepcopy(v) for _, v in sorted(self.owner_rules_table.items())]

        if action == "claim":
            want_org = str(pl.get("organization_id") or "").strip() or None
            raw_modes = pl.get("modes")
            want_modes = (
                {str(m).strip().lower() for m in raw_modes if str(m).strip()}
                if isinstance(raw_modes, (list, tuple)) and raw_modes
                else None
            )
            for j in self.brain_jobs:
                if j["status"] != "чекає":
                    continue
                if want_org is not None and str(j.get("organization_id") or "").strip() != want_org:
                    continue
                if want_modes is not None:
                    jt = j.get("trigger_ref") if isinstance(j.get("trigger_ref"), dict) else {}
                    jm = str(jt.get("mode") or "").strip().lower()
                    if jm not in want_modes:
                        continue
                j["status"] = "рахується"
                j["started_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
                return {"job": copy.deepcopy(j)}
            return {"job": None}

        if action == "write_run":
            run_id = len(self.brain_runs) + 1
            row = {
                "id": run_id,
                "organization_id": str(pl["organization_id"]),
                "field_id": str(pl["field_id"]),
                "season": int(pl["season"]),
                "profile": str(pl["profile"]),
                "page": copy.deepcopy(pl["page"]),
                "why": copy.deepcopy(pl["why"]),
                "snapshot_sha256": str(pl["snapshot_sha256"]),
                "code_version": str(pl["code_version"]),
                "as_of_date": str(pl.get("as_of_date") or ""),
                "memory_revision": int(pl.get("memory_revision") or 1),
                "job_id": pl.get("job_id"),
                "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            self.brain_runs.append(row)
            latest_key = (row["organization_id"], row["field_id"], row["season"], row["profile"])
            self.brain_field_latest[latest_key] = copy.deepcopy(row)
            return {"run_id": run_id}

        if action == "finish":
            jid = int(pl["job_id"])
            for j in self.brain_jobs:
                if int(j["id"]) == jid:
                    j["finished_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
                    if pl.get("problem"):
                        j["status"] = "помилка"
                        j["message"] = str(pl["problem"])
                    else:
                        j["status"] = "готово"
                        j["message"] = str(pl.get("message") or "готово")
                    return {"ok": True}
            raise ПомилкаШлюзуМозку(f"завдання brain_job #{jid} не знайдено")

        raise ПомилкаШлюзуМозку(f"невідома дія шлюзу: {action!r}")

    def _поставити_або_злити_глобальне_завдання(self, reason: str, item_ref: dict[str, Any]) -> dict[str, Any]:
        """Точно відтворює SQL-тригер коалесценції `brain_job`: якщо в черзі ВЖЕ є завдання
        в стані `чекає` з `organization_id IS NULL` і тією самою причиною `reason` — дописує
        змінений запис у `trigger_ref`, НЕ плодячи дублікатів завдань."""
        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        for j in self.brain_jobs:
            if j["status"] == "чекає" and j["organization_id"] is None and j["reason"] == reason:
                tref = j["trigger_ref"]
                items = tref.setdefault("items", [])
                items.append(copy.deepcopy(item_ref))
                ds_set = set(tref.get("datasets") or [])
                if item_ref.get("dataset"):
                    ds_set.add(str(item_ref["dataset"]))
                if ds_set:
                    tref["datasets"] = sorted(ds_set)
                for k_merge in ("product", "ai_id", "variety", "rule_id"):
                    if item_ref.get(k_merge) and not tref.get(k_merge):
                        tref[k_merge] = item_ref[k_merge]
                return copy.deepcopy(j)

        tref_new = copy.deepcopy(item_ref)
        tref_new["items"] = [copy.deepcopy(item_ref)]
        if item_ref.get("dataset"):
            tref_new["datasets"] = [str(item_ref["dataset"])]
        new_job = {
            "id": len(self.brain_jobs) + 1,
            "organization_id": None,
            "field_id": None,
            "season": None,
            "reason": reason,
            "trigger_ref": tref_new,
            "status": "чекає",
            "created_at": now_iso,
            "started_at": None,
            "finished_at": None,
            "message": None,
        }
        self.brain_jobs.append(new_job)
        return copy.deepcopy(new_job)

    def сайт_оновити_правило_власника(
        self,
        rule_id: str,
        new_value: Any,
        *,
        said_on: str | None = None,
        source: str | None = None,
    ) -> dict[str, Any]:
        """Імітує форму редагування `brain_owner_rule` адміністратором на тестовому сайті."""
        if rule_id not in self.owner_rules_table:
            raise KeyError(f"правило {rule_id!r} відсутнє в brain_owner_rule")
        cur = self.owner_rules_table[rule_id]
        old_val = copy.deepcopy(cur["value"])
        if old_val == new_value and (said_on is None or said_on == cur["said_on"]):
            return {"changed": False, "rule": copy.deepcopy(cur), "history": None, "job": None}

        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        new_rev = int(cur.get("revision") or 1) + 1
        cur["value"] = copy.deepcopy(new_value)
        if said_on:
            cur["said_on"] = said_on
        if source:
            cur["source"] = source
        # Якщо Власник сам затвердив ціну на сайті — знімаємо статус кандидата
        if cur.get("status") == "кандидат" and source and "Власник" in source:
            cur["status"] = "чинне"
        cur["revision"] = new_rev
        cur["updated_at"] = now_iso

        hist_row = {
            "id": len(self.owner_rule_history) + 1,
            "rule_id": rule_id,
            "revision": new_rev,
            "value_before": old_val,
            "value_after": copy.deepcopy(new_value),
            "changed_at": now_iso,
        }
        self.owner_rule_history.append(hist_row)
        job = self._поставити_або_злити_глобальне_завдання(
            "правило",
            {
                "rule_id": rule_id,
                "revision": new_rev,
                "value_before": old_val,
                "value_after": copy.deepcopy(new_value),
            },
        )
        return {"changed": True, "rule": copy.deepcopy(cur), "history": copy.deepcopy(hist_row), "job": job}

    def _upsert_reference_record(self, dataset: str, rec_id: str, data: dict[str, Any], *, source_flag: str = "admin_brain") -> dict[str, Any]:
        rows = self.reference_datasets.setdefault(dataset, [])
        row_obj = {
            "rec_id": rec_id,
            "data": copy.deepcopy(data),
            "archived": False,
            "source_flag": source_flag,
        }
        for i, existing in enumerate(rows):
            if str(existing.get("rec_id") or "") == rec_id:
                rows[i] = row_obj
                break
        else:
            rows.append(row_obj)
        reason = "гібрид" if dataset == "сорти" else "препарат"
        tref: dict[str, Any] = {"dataset": dataset, "rec_id": rec_id}
        if dataset == "сорти":
            tref["variety"] = data.get("назва")
            tref["crop"] = data.get("культура_назва")
        elif dataset == "препарати":
            tref["product"] = data.get("назва")
        elif dataset == "діючі_речовини":
            tref["ai_id"] = str(data.get("назва_англ") or data.get("active_en") or "").strip().lower()
            if data.get("назва"):
                tref["aliases"] = [str(data["назва"]).strip().lower()]
        return self._поставити_або_злити_глобальне_завдання(reason, tref)

    def сайт_додати_препарат(
        self,
        *,
        назва: str,
        діюча_речовина_en: str,
        діюча_речовина_ua: str | None = None,
        концентрація_г_л: float | None = None,
        група_дії_hrac: str | None = None,
        група_післядії: str = "ЗХ-001",
        післядія_місяців: dict[str, float | int] | None = None,
        препаративна_форма: str = "К.С.",
        тип_препарату: str = "Гербіциди",
    ) -> dict[str, Any]:
        """Імітує форму «Додати препарат (д.р., г/л, група дії, післядія)» на тестовому сайті (`reference_records`)
        у точній українській схемі наборів `діючі_речовини`, `механізми_дії`, `препарати`, `склад_препаратів`, `інтервали_сівозміни`."""
        p_clean = назва.strip()
        ai_en = діюча_речовина_en.strip().lower()
        ai_ua = (діюча_речовина_ua or ai_en).strip()
        slug_p = hashlib.sha1(p_clean.lower().encode("utf-8")).hexdigest()[:12]
        slug_ai = hashlib.sha1(ai_en.encode("utf-8")).hexdigest()[:12]

        ai_rec_id = f"діючі_речовини-admin-{slug_ai}"
        moa_rec_id = f"механізми_дії-admin-{slug_ai}"
        prod_rec_id = f"препарати-admin-{slug_p}"
        comp_rec_id = f"склад_препаратів-admin-{slug_p}-{slug_ai}"

        if група_дії_hrac:
            hrac_code = str(група_дії_hrac).strip()
            self._upsert_reference_record(
                "механізми_дії",
                moa_rec_id,
                {
                    "класифікація": "HRAC",
                    "код": hrac_code,
                    "назва": f"HRAC {hrac_code}",
                    "джерело_мозку": True,
                },
            )
        self._upsert_reference_record(
            "діючі_речовини",
            ai_rec_id,
            {
                "назва": ai_ua,
                "назва_укр": ai_ua,
                "назва_англ": ai_en,
                "active_en": ai_en,
                "hrac_group": str(група_дії_hrac).strip() if група_дії_hrac else None,
                "механізми": [moa_rec_id] if група_дії_hrac else [],
                "група_післядії": група_післядії,
                "джерело_мозку": True,
            },
        )
        job = self._upsert_reference_record(
            "препарати",
            prod_rec_id,
            {
                "назва": p_clean,
                "тип": тип_препарату,
                "препаративна_форма": препаративна_форма,
                "діючі_речовини_текст": f"{ai_ua}, {концентрація_г_л or ''} г/л".strip(", "),
                "джерело_мозку": True,
            },
        )
        self._upsert_reference_record(
            "склад_препаратів",
            comp_rec_id,
            {
                "препарат": prod_rec_id,
                "речовина": ai_rec_id,
                "назва_як_написано": ai_ua,
                "вміст": концентрація_г_л,
                "одиниця": "г/л",
                "джерело_мозку": True,
            },
        )
        for crop_ua, months_v in (післядія_місяців or {}).items():
            c_slug = hashlib.sha1(crop_ua.lower().encode("utf-8")).hexdigest()[:8]
            job = self._upsert_reference_record(
                "інтервали_сівозміни",
                f"інтервали_сівозміни-admin-{slug_ai}-{c_slug}",
                {
                    "речовина": ai_rec_id,
                    "наступна_культура": crop_ua,
                    "інтервал_міс_мін": float(months_v),
                    "інтервал_умовний_міс": float(months_v),
                    "група_післядії": група_післядії,
                    "джерело_мозку": True,
                },
            )
        return {"prod_rec_id": prod_rec_id, "ai_rec_id": ai_rec_id, "job": job}

    def сайт_додати_гібрид(
        self,
        *,
        назва: str,
        культура: str,
        фао: int | None = None,
        технологія: str | None = None,
        заявник: str | None = None,
    ) -> dict[str, Any]:
        """Імітує форму «Додати гібрид (культура, ФАО, технологія)» на тестовому сайті (`reference_records`)."""
        v_clean = назва.strip()
        slug_v = hashlib.sha1(f"{культура}:{v_clean}".lower().encode("utf-8")).hexdigest()[:12]
        rec_id = f"сорти-admin-{slug_v}"
        ознаки: dict[str, Any] = {"культура_каталогу": культура}
        if фао is not None:
            ознаки["фао"] = int(фао)
        if технологія:
            ознаки["технологія_гербіциду"] = технологія.strip()
        job = self._upsert_reference_record(
            "сорти",
            rec_id,
            {
                "назва": v_clean,
                "культура_назва": культура,
                "заявник": заявник or "Внесено через адмінку тестового сайту",
                "ознаки": ознаки,
            },
        )
        return {"rec_id": rec_id, "job": job}

    def отримати_brain_field_latest(
        self,
        organization_id: str,
        field_id: str,
        *,
        season: int | None = None,
    ) -> dict[str, dict[str, Any]]:
        """Повертає останні `brain_run` за профілями поля (аналог SQL view `brain_field_latest`)."""
        out: dict[str, dict[str, Any]] = {}
        for (org, fid, seas, prof), row in self.brain_field_latest.items():
            if org == organization_id and fid == field_id and (season is None or seas == int(season)):
                if prof not in out or int(row["id"]) > int(out[prof]["id"]):
                    out[prof] = copy.deepcopy(row)
        return out


def _cli() -> int:
    parser = argparse.ArgumentParser(
        description="Обробник черги мозку поля через шлюз brain-worker (Крок 1 пакту 14.12.2026)"
    )
    grp = parser.add_mutually_exclusive_group(required=True)
    grp.add_argument("--черга", action="store_true", help="Обробити всі наявні завдання brain_job із черги шлюзу")
    grp.add_argument("--усі", action="store_true", help="Перерахувати всі прив'язані поля для першого наповнення brain_run")
    grp.add_argument("--відбиток", action="store_true", help="Показати лише SHA-256 відбиток ключа пристрою")
    parser.add_argument("--сезон", type=int, default=2026, help="Сезон розбору (типово 2026)")
    parser.add_argument("--організація", type=str, default=None, help="Обмежити (--усі або --черга) одним organization_id")
    parser.add_argument("--лише-форма3", action="store_true", help="У режимі --черга брати лише завдання Форми 3 (what_if_scenario, field_quick_qa)")
    parser.add_argument("--слухати", action="store_true", help="У режимі --черга безперервно слухати нові завдання до Ctrl+C")
    parser.add_argument("--інтервал-сек", type=float, default=2.5, help="Пауза опитування у режимі --слухати (типово 2.5 с)")
    parser.add_argument("--ключ", type=str, default=None, help="Нетиповий шлях до brain_device.key")
    parser.add_argument("--шлюз-url", type=str, default=None, help="Нетипова адреса функції brain-worker")
    parser.add_argument(
        "--знімок",
        type=str,
        default=None,
        help="Запустити без мережі на підставному шлюзі з локальної теки знімка бази",
    )
    parser.add_argument("--з-ші", action="store_true", help="Увімкнути шар Anthropic AI (W2; типово вимкнено)")
    parser.add_argument("--dry-run", action="store_true", help="Автономний режим ШІ без мережі та витрат USD (mock-клієнт)")
    parser.add_argument("--ai-max-usd", type=float, default=3.0, help="Жорстка стеля витрат ШІ на запуск у USD (типово 3.0)")
    parser.add_argument("--ai-opus", action="store_true", help="Використати claude-opus-5-5 для глибокого аудиту (Q2)")
    args = parser.parse_args()

    if args.відбиток:
        print(відбиток_ключа_пристрою(args.ключ))
        return 0

    if args.знімок:
        gw: КлієнтШлюзуМозку = ПідставнийШлюзЗіЗнімка(args.знімок)
    else:
        gw = ШлюзМозкуHTTP(url=args.шлюз_url, шлях_ключа=args.ключ)

    claim_modes = ("what_if_scenario", "field_quick_qa") if args.лише_форма3 else None
    worker = ОбробникЧергиМозку(
        gw,
        default_season=args.сезон,
        ai_enabled=bool(args.з_ші or args.dry_run),
        ai_dry_run=bool(args.dry_run),
        ai_max_usd_per_run=float(args.ai_max_usd),
        ai_use_opus=bool(args.ai_opus),
        claim_organization_id=args.організація if args.черга else None,
        claim_modes=claim_modes if args.черга else None,
    )
    if args.усі:
        res = worker.перерахувати_всі_прив_язані(season=args.сезон, organization_id=args.організація)
        print(
            json.dumps(
                {
                    "дія": res["дія"],
                    "сезон": res["сезон"],
                    "прив_язаних_полів": res["прив_язаних_полів"],
                    "записано_прогонів": res["записано_прогонів"],
                    "snapshot_sha256": res["snapshot_sha256"],
                    "code_version": res["code_version"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.слухати:
        poll_s = max(1.0, float(args.інтервал_сек))
        print(
            json.dumps(
                {
                    "режим": "слухач_черги",
                    "organization_id": worker.claim_organization_id,
                    "modes": list(worker.claim_modes) if worker.claim_modes else None,
                    "poll_sec": poll_s,
                },
                ensure_ascii=False,
            ),
            flush=True,
        )
        try:
            while True:
                one = worker.обробити_одне_завдання()
                if one is not None:
                    print(
                        json.dumps(
                            {
                                "job_id": one["job_id"],
                                "status": one["status"],
                                "mode": (one.get("trigger_ref") or {}).get("mode"),
                            },
                            ensure_ascii=False,
                        ),
                        flush=True,
                    )
                else:
                    time.sleep(poll_s)
        except KeyboardInterrupt:
            return 0

    done = worker.обробити_чергу()
    print(
        json.dumps(
            {
                "оброблено_завдань": len(done),
                "завдання": [
                    {
                        "job_id": d["job_id"],
                        "reason": d["reason"],
                        "status": d["status"],
                        "message": d.get("message"),
                        "snapshot_sha256": d.get("snapshot_sha256"),
                    }
                    for d in done
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(_cli())
