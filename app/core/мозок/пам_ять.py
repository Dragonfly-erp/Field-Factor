# -*- coding: utf-8 -*-
"""Пам'ять поля (`FieldMemoryView`) з двома датами кожного факту та перетворювач із бази сайту.

Виконує п. 5 завдання Кроку 1:
  • кожен факт поля (`AtomRecord`) має дві дати: `date_event` (коли сталась подія/відбір)
    і `date_known` (коли система дізналась про факт; суворий інваріант `date_known >= date_event`);
  • фільтр «машини часу» `as_of_date`: у розрахунок потрапляють лише факти з `date_known <= as_of_date`;
  • перетворювач `запис_сайту_у_пам_ять` приймає точний формат таблиць бази сайту:
      - `public.farm_intake_state` (`payload.fields[]`, `seasons`, `operations[]`, `materials[]`, `soil`, `zoneAnalysis`);
      - `public.soil_campaign_fields` (`detail.protocols`, `detail.zone_samples`, `detail.grid_samples`);
      - добові ряди погоди (`cabinet/private/weather/*.php` або масив діб);
      - опційні спостереження знімків і ціни культур господарства;
  • правило Власника 14.12 (К-53): сезон аналізу ґрунту визначається за датою відбору проти
    збирання та типом культури (озима / яра); для минулого сезону після збирання рухомі показники
    не переносяться назад, сталі переносяться з явною позначкою.
"""
from __future__ import annotations

import calendar
import copy
import csv
import dataclasses
import functools
import hashlib
import json
import math
import pathlib
import re
from typing import Any

from app.core.мозок import рушій as Р
from app.core.мозок import сніг as СН

_ШЛЯХ_ДОШУК = pathlib.Path(__file__).resolve().parents[1] / "довідники" / "засів" / "дошук"
_ШЛЯХ_ЗАСІВ = pathlib.Path(__file__).resolve().parents[1] / "довідники" / "засів"
_ШЛЯХ_ЗВІРЕНІ_ПРЕПАРАТИ = pathlib.Path(__file__).resolve().parents[1] / "довідники" / "звірені_препарати.json"
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_MONTH_RE = re.compile(r"^(\d{4})-(\d{2})$")
_SLOT_RE = re.compile(r"(?:обробка|внесення|прохід)\s*№?\s*(\d+)", flags=re.IGNORECASE)
# SHA-256 відбитки закритих полів іспиту (без запису кодів полів господарств у відкритому коді)
_ВІДБИТКИ_ЗАКРИТИХ_ПОЛІВ = frozenset({
    "14c397191145fd1af58b08bfd177f8a34167b0e1db49db5e332fc80b570c6125",
    "6070ba33f834a3dac6436c0a69697e70458efd0022ff837bda6fa9d35517216f",
})


def _чи_заборонене_поле(f_obj: Any) -> bool:
    """Сувора огорожа меж: закрите поле іспиту ніколи не береться навіть у зріз сусідів господарства."""

    def _рядок_закритий(val: Any) -> bool:
        if not val:
            return False
        s = str(val).strip().upper()
        tokens = {s, *re.split(r"[\s/\\,;:|·()-]+", s)}
        return any(
            t and hashlib.sha256(t.encode("utf-8")).hexdigest() in _ВІДБИТКИ_ЗАКРИТИХ_ПОЛІВ
            for t in tokens
        )

    if isinstance(f_obj, str):
        return _рядок_закритий(f_obj)
    if not isinstance(f_obj, dict):
        return False
    for raw in (
        f_obj.get("id"),
        f_obj.get("code"),
        f_obj.get("name"),
        (f_obj.get("sourceImport") or {}).get("sourceKey") if isinstance(f_obj.get("sourceImport"), dict) else None,
        ((f_obj.get("sourceImport") or {}).get("passport") or {}).get("field_id")
        if isinstance(f_obj.get("sourceImport"), dict) and isinstance((f_obj.get("sourceImport") or {}).get("passport"), dict)
        else None,
    ):
        if _рядок_закритий(raw):
            return True
    return False


_EARTH_RADIUS_M = 6371008.8


def _площа_кільця_га(coords: Any) -> float:
    """Сферична площа одного замкненого кільця GeoJSON [lon, lat] у гектарах (формула Chamberlain-Duquette)."""
    if not isinstance(coords, (list, tuple)) or len(coords) < 3:
        return 0.0
    pts: list[tuple[float, float]] = []
    for p in coords:
        if isinstance(p, (list, tuple)) and len(p) >= 2:
            lon = _число_або_none(p[0])
            lat = _число_або_none(p[1])
            if lon is not None and lat is not None:
                pts.append((math.radians(lon), math.radians(lat)))
    if len(pts) < 3:
        return 0.0
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    total = 0.0
    n = len(pts)
    for i in range(n - 1):
        lon1, lat1 = pts[i]
        lon2, lat2 = pts[i + 1]
        total += (lon2 - lon1) * (2.0 + math.sin(lat1) + math.sin(lat2))
    area_m2 = abs(total) * (_EARTH_RADIUS_M * _EARTH_RADIUS_M) / 2.0
    return area_m2 / 10000.0


def _площа_полігону_га(rings: Any) -> float:
    if not isinstance(rings, (list, tuple)) or not rings:
        return 0.0
    outer = _площа_кільця_га(rings[0])
    holes = sum(_площа_кільця_га(h) for h in rings[1:])
    return max(0.0, outer - holes)


def _площа_з_геометрії_га(raw_geom: Any) -> float | None:
    """Обчислює чесну площу (га) з GeoJSON Polygon / MultiPolygon / Feature / GeometryCollection."""
    if raw_geom is None:
        return None
    if isinstance(raw_geom, str):
        try:
            raw_geom = json.loads(raw_geom)
        except ValueError:
            return None
    if isinstance(raw_geom, (list, tuple)):
        vals = [v for v in (_площа_з_геометрії_га(g) for g in raw_geom) if isinstance(v, (int, float)) and v > 0]
        return round(sum(vals), 2) if vals else None
    if not isinstance(raw_geom, dict):
        return None
    gtype = str(raw_geom.get("type") or "").strip()
    if gtype == "Feature":
        return _площа_з_геометрії_га(raw_geom.get("geometry"))
    if gtype == "FeatureCollection":
        vals = [v for v in (_площа_з_геометрії_га(f) for f in (raw_geom.get("features") or [])) if isinstance(v, (int, float)) and v > 0]
        return round(sum(vals), 2) if vals else None
    if gtype == "GeometryCollection":
        vals = [v for v in (_площа_з_геометрії_га(g) for g in (raw_geom.get("geometries") or [])) if isinstance(v, (int, float)) and v > 0]
        return round(sum(vals), 2) if vals else None
    if gtype == "Polygon":
        ha = _площа_полігону_га(raw_geom.get("coordinates"))
        return round(ha, 2) if ha > 0 else None
    if gtype == "MultiPolygon":
        coords = raw_geom.get("coordinates")
        if not isinstance(coords, (list, tuple)):
            return None
        ha = sum(_площа_полігону_га(poly) for poly in coords)
        return round(ha, 2) if ha > 0 else None
    if "geometry" in raw_geom:
        return _площа_з_геометрії_га(raw_geom.get("geometry"))
    return None


def _число_або_none(val: Any) -> float | None:
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, (int, float)):
        f = float(val)
        return f if math.isfinite(f) else None
    if isinstance(val, str):
        s = val.strip().replace(" ", "").replace(",", ".")
        if not s:
            return None
        try:
            f = float(s)
            return f if math.isfinite(f) else None
        except ValueError:
            return None
    return None

КАНОН_КУЛЬТУР: dict[str, str] = {
    "пшениця озима": "Пшениця озима",
    "озима пшениця": "Пшениця озима",
    "winter_wheat": "Пшениця озима",
    "wheat_winter": "Пшениця озима",
    "пшениця яра": "Пшениця яра",
    "яра пшениця": "Пшениця яра",
    "кукурудза": "Кукурудза",
    "кукурудза на зерно": "Кукурудза",
    "maize": "Кукурудза",
    "corn": "Кукурудза",
    "соняшник": "Соняшник",
    "sunflower": "Соняшник",
    "соя": "Соя",
    "soybean": "Соя",
    "soy": "Соя",
    "ріпак озимий": "Ріпак озимий",
    "озимий ріпак": "Ріпак озимий",
    "rapeseed": "Ріпак озимий",
    "winter_rapeseed": "Ріпак озимий",
    "ріпак ярий": "Ріпак ярий",
    "горох": "Горох",
    "field_pea": "Горох",
    "pea": "Горох",
    "гречка": "Гречка",
    "buckwheat": "Гречка",
    "ячмінь озимий": "Ячмінь озимий",
    "озимий ячмінь": "Ячмінь озимий",
    "ячмінь ярий": "Ячмінь ярий",
    "ярий ячмінь": "Ячмінь ярий",
    "ячмінь": "Ячмінь ярий",
    "жито озиме": "Жито озиме",
    "озиме жито": "Жито озиме",
    "просо": "Просо",
    "овес": "Овес",
    "цукровий буряк": "Буряк цукровий",
    "буряк цукровий": "Буряк цукровий",
}

ОЗИМІ_КУЛЬТУРИ = frozenset({"Пшениця озима", "Ріпак озимий", "Ячмінь озимий", "Жито озиме"})

# Типові кінець оптимального вікна сівби озимих (MM-DD) для оцінки затримки сівби за відсутності зональної моделі
_КІНЕЦЬ_ОПТИМУМУ_ОЗИМИХ: dict[str, tuple[int, int]] = {
    "Ріпак озимий": (9, 5),
    "Пшениця озима": (9, 25),
    "Ячмінь озимий": (10, 1),
    "Жито озиме": (9, 25),
}


class ПомилкаПам_ятіПоля(ValueError):
    """Порушення інваріантів `FieldMemoryView` (зокрема `date_known < date_event`)."""


def нормалізувати_культуру(назва: Any) -> str | None:
    if not isinstance(назва, str) or not назва.strip():
        return None
    s = re.sub(r"\s+", " ", назва.strip())
    return КАНОН_КУЛЬТУР.get(s.lower(), s)


def _перевірити_дату(d: str, поле: str) -> str:
    if not isinstance(d, str) or not _DATE_RE.match(d):
        raise ПомилкаПам_ятіПоля(f"{поле}: очікується дата YYYY-MM-DD, отримано {d!r}")
    return d


@dataclasses.dataclass(frozen=True)
class AtomRecord:
    """Одиничний факт у пам'яті поля з двома обов'язковими датами (`date_event`, `date_known`)."""

    atom_key: str
    value: Any
    status: str
    date_event: str
    date_known: str
    source_kind: str
    source_ref: str
    unit: str | None = None
    zone_id: str | None = None
    notes: str | None = None

    def __post_init__(self) -> None:
        _перевірити_дату(self.date_event, f"[{self.atom_key}].date_event")
        _перевірити_дату(self.date_known, f"[{self.atom_key}].date_known")
        if self.date_known < self.date_event:
            raise ПомилкаПам_ятіПоля(
                f"[{self.atom_key}] порушено інваріант двох дат: date_known ({self.date_known}) < date_event ({self.date_event})"
            )
        Р.норм_стан(self.status)

    def у_значення_рушія(self) -> Any:
        if isinstance(self.value, (list, dict)) and not (
            isinstance(self.value, dict) and ("нижня" in self.value or "low" in self.value)
        ):
            return copy.deepcopy(self.value)
        if isinstance(self.value, dict) and ("нижня" in self.value or "low" in self.value):
            low = self.value.get("нижня", self.value.get("low"))
            high = self.value.get("верхня", self.value.get("high"))
            return Р.зробити_значення(
                None,
                стан=self.status,
                нижня=low,
                верхня=high,
                джерело=self.source_ref,
                позначка=self.notes,
            )
        return Р.зробити_значення(
            self.value,
            стан=self.status,
            джерело=self.source_ref,
            позначка=self.notes,
        )

    def у_словник(self) -> dict[str, Any]:
        return Р._у_чистий_json(dataclasses.asdict(self))


@functools.lru_cache(maxsize=2)
def _індекс_препаратів_дошуку() -> dict[str, list[dict[str, str]]]:
    """Будує словник `нормалізована_назва_препарату -> [{"назва": ..., "група_механізму": ...}]`."""
    idx: dict[str, list[dict[str, str]]] = {}
    if _ШЛЯХ_ЗВІРЕНІ_ПРЕПАРАТИ.exists():
        raw_zv = json.loads(_ШЛЯХ_ЗВІРЕНІ_ПРЕПАРАТИ.read_text(encoding="utf-8"))
        for rec in raw_zv.get("препарати") or []:
            if not isinstance(rec, dict):
                continue
            др_список = rec.get("др")
            if not isinstance(др_список, list) or not др_список:
                continue
            елементи = []
            for d_it in др_список:
                if not isinstance(d_it, dict):
                    continue
                nm = str(d_it.get("назва") or "").strip().lower()
                if not nm or "антидот" in nm or "етоксилат" in nm:
                    continue
                елементи.append({"назва": nm, "hrac": ""})
            if елементи:
                for raw_n in (rec.get("назва"), rec.get("справжня_назва")):
                    if isinstance(raw_n, str) and raw_n.strip():
                        clean_n = _ключ_назви_препарату(raw_n)
                        if clean_n:
                            idx.setdefault(clean_n, елементи)

    шляхи = [
        _ШЛЯХ_ЗАСІВ / "препарати.json",
        _ШЛЯХ_ДОШУК / "препарати.json",
    ]
    for p in шляхи:
        if not p.exists():
            continue
        raw = json.loads(p.read_text(encoding="utf-8"))
        for rec in raw.get("записи") or []:
            dn = rec.get("дані") or {}
            склад = dn.get("склад")
            if not isinstance(склад, list) or not склад:
                continue
            елементи: list[dict[str, str]] = []
            for s in склад:
                if not isinstance(s, dict):
                    continue
                nm = str(s.get("назва") or s.get("зіставлено_з") or "").strip().lower()
                if not nm or "антидот" in nm or "амінокислот" in nm:
                    continue
                елементи.append({
                    "назва": nm,
                    "hrac": str(s.get("група_механізму") or ""),
                })
            if not елементи:
                continue
            назви = [str(dn.get("назва") or "")]
            син = str((dn.get("властивості") or {}).get("синоніми") or "")
            if син:
                назви.extend(re.split(r"[;,/]", син))
            for raw_n in назви:
                clean_n = _ключ_назви_препарату(raw_n)
                if clean_n:
                    idx.setdefault(clean_n, елементи)
    return idx


def _ключ_назви_препарату(назва: str) -> str:
    s = назва.lower().strip()
    s = s.replace("®", "").replace("™", "").replace("*", "")
    # Відкидаємо типові суфікси препаративних форм для надійного зіставлення з журналом господарства
    s = re.sub(
        r"\b(к\.?\s*е\.?|к\.?\s*с\.?|в\.?\s*г\.?|в\.?\s*р\.?|р\.?\s*к\.?|м\.?\s*д\.?|с\.?\s*е\.?|"
        r"sc|od|ec|wg|sl|se|cs|ew|бт)\b",
        " ",
        s,
    )
    s = re.sub(r"[^a-zа-яіїєґ0-9+-]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def розпізнати_діючі_речовини_препарату(
    назва_препарату: str,
    *,
    identified_as: str | None = None,
    явні_діючі: list[str] | None = None,
    moa_code: str | None = None,
    таблиці_неба: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Повертає список діючих речовин `[{"ai_id": ..., "hrac_group": ..., "resolved": bool}]`."""
    табл = таблиці_неба or {}
    аліаси = табл.get("ai_name_aliases") or {}
    дин_преп = табл.get("product_active_ingredients") or {}
    ai_hrac_tbl = табл.get("ai_hrac_group") or {}
    лише_шлюз = "_gateway_reference_digests" in табл

    def _канон_ai(raw_ai: str) -> str:
        low = raw_ai.strip().lower()
        return str(аліаси.get(low, low))

    def _витягти_hrac(рядок: str | None, ai_id: str | None = None) -> str | None:
        if ai_id and ai_id in ai_hrac_tbl and ai_hrac_tbl[ai_id]:
            return str(ai_hrac_tbl[ai_id])
        if isinstance(рядок, str):
            m = re.search(r"HRAC\s*([0-9]{1,2}[A-Z]?)", рядок, flags=re.IGNORECASE)
            if m:
                return m.group(1)
        return None

    результат: list[dict[str, Any]] = []
    if явні_діючі:
        for a in явні_діючі:
            if isinstance(a, str) and a.strip():
                cid = _канон_ai(a)
                результат.append({
                    "ai_id": cid,
                    "hrac_group": _витягти_hrac(moa_code, cid),
                    "resolved": True,
                })
        if результат:
            return результат

    кандидати_назв = [x for x in (назва_препарату, identified_as) if isinstance(x, str) and x.strip()]
    for cand_n in кандидати_назв:
        raw_low = cand_n.strip().lower()
        norm_k = _ключ_назви_препарату(cand_n)
        stripped_k = re.sub(r"\s+\d+(\s+[a-zа-яіїєґ]{1,4})?$", "", norm_k).strip() if norm_k else ""
        for probe_k in (raw_low, norm_k, stripped_k):
            if probe_k and probe_k in дин_преп:
                for a in дин_преп[probe_k]:
                    cid = _канон_ai(str(a))
                    результат.append({
                        "ai_id": cid,
                        "hrac_group": _витягти_hrac(moa_code, cid),
                        "resolved": True,
                    })
                if результат:
                    return результат

        # Якщо сама назва препарату вже є назвою діючої речовини
        if raw_low in аліаси or raw_low in (табл.get("ai_carryover_group") or {}):
            cid = _канон_ai(raw_low)
            return [{
                "ai_id": cid,
                "hrac_group": _витягти_hrac(moa_code, cid),
                "resolved": True,
            }]

    if not лише_шлюз:
        idx = _індекс_препаратів_дошуку()
        for cand_n in кандидати_назв:
            ключ = _ключ_назви_препарату(cand_n)
            знайдені = idx.get(ключ)
            if знайдені is None and ключ:
                база = re.sub(r"\s+\d+(\s+[a-zа-яіїєґ]{1,4})?$", "", ключ).strip()
                знайдені = idx.get(база)
            if знайдені:
                for el in знайдені:
                    cid = _канон_ai(el["назва"])
                    результат.append({
                        "ai_id": cid,
                        "hrac_group": _витягти_hrac(el.get("hrac") or moa_code, cid),
                        "resolved": True,
                    })
                return результат

    return [{
        "ai_id": None,
        "hrac_group": _витягти_hrac(moa_code, None),
        "resolved": False,
    }]


def _розпарсити_дату_операції(
    date_obj: Any,
    *,
    рік_сезону: int,
    культура: str | None,
    блок: str,
    слот: int | None = None,
) -> tuple[Any, str, bool]:
    """Повертає `(значення_для_рушія, date_event_iso, приблизна)`."""
    озима = культура in ОЗИМІ_КУЛЬТУРИ
    if isinstance(date_obj, str) and _DATE_RE.match(date_obj.strip()):
        d = date_obj.strip()
        return d, d, False

    if isinstance(date_obj, dict):
        kind = str(date_obj.get("kind") or "exact")
        val = str(date_obj.get("value") or "").strip()
        end = str(date_obj.get("end") or "").strip()
        approx = bool(date_obj.get("approximate", False))
        if kind in ("exact", "day") and _DATE_RE.match(val):
            return val, val, approx
        if kind == "range" and _DATE_RE.match(val) and _DATE_RE.match(end):
            lo, hi = (val, end) if val <= end else (end, val)
            return Р.зробити_значення(None, стан=Р.ВІДОМО, нижня=lo, верхня=hi), lo, True
        if kind == "month":
            m = _MONTH_RE.match(val[:7])
            if m:
                y, mo = int(m.group(1)), int(m.group(2))
                last_d = calendar.monthrange(y, mo)[1]
                lo, hi = f"{y:04d}-{mo:02d}-01", f"{y:04d}-{mo:02d}-{last_d:02d}"
                return Р.зробити_значення(None, стан=Р.ВІДОМО, нижня=lo, верхня=hi), lo, True
        if _DATE_RE.match(val):
            return val, val, True

    # Якщо в журналі захисту чи робіт є лише рік і порядковий слот (як в імпорті історії ЗЗР)
    if блок in ("protection", "care"):
        s = int(слот or 1)
        if озима:
            вікна = {
                1: (f"{рік_сезону}-04-01", f"{рік_сезону}-05-10"),
                2: (f"{рік_сезону}-04-25", f"{рік_сезону}-06-05"),
                3: (f"{рік_сезону}-05-15", f"{рік_сезону}-06-25"),
            }
        else:
            вікна = {
                1: (f"{рік_сезону}-04-20", f"{рік_сезону}-05-31"),
                2: (f"{рік_сезону}-05-15", f"{рік_сезону}-06-25"),
                3: (f"{рік_сезону}-06-10", f"{рік_сезону}-07-25"),
            }
        lo, hi = вікна.get(s, (f"{рік_сезону}-04-15", f"{рік_сезону}-06-30"))
        return Р.зробити_значення(None, стан=Р.ВІДОМО, нижня=lo, верхня=hi), lo, True

    if блок == "sowing":
        if озима:
            lo, hi = f"{рік_сезону - 1}-09-10", f"{рік_сезону - 1}-10-25"
        else:
            lo, hi = f"{рік_сезону}-04-15", f"{рік_сезону}-05-20"
        return Р.зробити_значення(None, стан=Р.ВІДОМО, нижня=lo, верхня=hi), lo, True

    fallback = f"{рік_сезону}-07-01"
    return Р.зробити_значення(None, стан=Р.НЕВІДОМО), fallback, True


@dataclasses.dataclass
class FieldMemoryView:
    """Незмінний за змістом зріз пам'яті поля на дату `as_of_date` для розбору та планування."""

    organization_id: str
    farm_name: str
    field_id: str
    field_name: str
    season: int
    as_of_date: str
    memory_revision: int
    area_ha: float | None
    atoms: dict[str, AtomRecord]
    crop_history: dict[int, str]
    yield_history: dict[int, dict[str, Any]]
    peer_yields_by_year: dict[int, dict[str, list[float]]]
    peer_records_by_year: dict[int, dict[str, list[dict[str, Any]]]]
    soil_zones: list[dict[str, Any]]
    soil_raw_for_core: dict[str, Any] | None
    daily_weather_for_core: dict[str, dict[str, Any]]
    weather_summary: dict[str, Any]
    satellite_for_core: dict[str, Any]
    farm_prices: dict[str, Any]
    provenance_tag: str = "site_db"
    warnings: list[str] = dataclasses.field(default_factory=list)
    missing_in_db: list[str] = dataclasses.field(default_factory=list)
    weather_meta: dict[str, Any] = dataclasses.field(default_factory=dict)
    used_ai_ids: set[str] = dataclasses.field(default_factory=set)
    used_products: set[str] = dataclasses.field(default_factory=set)
    used_varieties: set[str] = dataclasses.field(default_factory=set)

    def записати_атом(self, rec: AtomRecord) -> None:
        if rec.date_known <= self.as_of_date:
            self.atoms[rec.atom_key] = rec

    def на_дату(self, нова_дата: str) -> "FieldMemoryView":
        """Повертає копію `FieldMemoryView`, відфільтровану за `date_known <= нова_дата`."""
        _перевірити_дату(нова_дата, "as_of_date")
        відфільтровані = {
            k: v for k, v in self.atoms.items() if v.date_known <= нова_дата
        }
        копія = copy.deepcopy(self)
        копія.as_of_date = нова_дата
        копія.atoms = відфільтровані
        if "protection.applications" in копія.atoms:
            apps = [
                ev for ev in (копія.atoms["protection.applications"].value or [])
                if str(ev.get("date_known") or "0000-01-01") <= нова_дата
            ]
            old_rec = копія.atoms["protection.applications"]
            копія.atoms["protection.applications"] = dataclasses.replace(old_rec, value=apps)
        return копія

    def атоми_для_рушія(self) -> dict[str, Any]:
        return {k: rec.у_значення_рушія() for k, rec in self.atoms.items()}

    def факт(self, atom_key: str) -> AtomRecord | None:
        return self.atoms.get(atom_key)

    def залежить_від_сутності(self, trigger_ref: dict[str, Any]) -> bool:
        """Перевіряє, чи зачіпає зміна довідника або правила саме це поле (для вибіркового перерахунку)."""
        if not isinstance(trigger_ref, dict) or not trigger_ref:
            return True
        if isinstance(trigger_ref.get("items"), list) and trigger_ref["items"]:
            dict_items = [it for it in trigger_ref["items"] if isinstance(it, dict)]
            entity_keys = ("rule_id", "variety", "product", "препарат_назва", "ai_id", "ai_en", "речовина", "name", "назва")
            named_items = [it for it in dict_items if any(it.get(k) for k in entity_keys)]
            check_items = named_items if named_items else dict_items
            return any(self.залежить_від_сутності(it) for it in check_items)

        if "rule_id" in trigger_ref:
            rid = str(trigger_ref["rule_id"]).strip()
            if rid.startswith("ВЛ-ВАПНО-"):
                return self.факт("soil.ph_h2o") is not None
            if rid.startswith("ВЛ-PH-БЕЗ-АНАЛІЗУ"):
                return self.факт("soil.ph_h2o") is None
            if rid.startswith("ВЛ-N-MAX-"):
                return self.факт("nutrition.n_total_kg_ha") is not None
            if rid.startswith("ВЛ-СУШІННЯ-"):
                cf = self.факт("season.crop")
                return bool(cf and str(cf.value) in ("Кукурудза", "Кукурудза на зерно"))
            if rid.startswith("ВЛ-ЦІНА-"):
                from app.core.мозок import правила_власника as ПВ

                target_crops = {c for c, r_code in ПВ.КУЛЬТУРА_ДО_ПРАВИЛА_ЦІНИ.items() if r_code == rid}
                if target_crops:
                    cf = self.факт("season.crop")
                    return bool(cf and str(cf.value) in target_crops)
            return True

        ds = str(trigger_ref.get("dataset") or trigger_ref.get("kind") or "").strip().lower()
        if ds in ("сорти", "hybrid", "variety") or "variety" in trigger_ref:
            v_cands = [
                str(x).strip().lower()
                for x in (trigger_ref.get("variety"), trigger_ref.get("name"), trigger_ref.get("назва"))
                if isinstance(x, str) and x.strip()
            ]
            if not v_cands:
                return False
            for vc in v_cands:
                if vc in self.used_varieties:
                    return True
                for uv in self.used_varieties:
                    if vc in uv or uv in vc:
                        return True
            return False

        if ds in ("препарати", "склад_препаратів", "діючі_речовини", "інтервали_сівозміни", "механізми_дії", "product", "active_ingredient") or "ai_id" in trigger_ref or "product" in trigger_ref:
            if not self.used_products and not self.used_ai_ids:
                return False
            matched_any_key = False
            for pk in ("product", "препарат_назва"):
                if trigger_ref.get(pk):
                    matched_any_key = True
                    p_norm = _ключ_назви_препарату(str(trigger_ref[pk]))
                    if p_norm and p_norm in self.used_products:
                        return True
            for p_item in (trigger_ref.get("products") or []):
                if isinstance(p_item, str) and p_item.strip():
                    matched_any_key = True
                    p_norm = _ключ_назви_препарату(p_item)
                    if p_norm and p_norm in self.used_products:
                        return True
            ai_cands: list[str] = []
            for ak in ("ai_id", "ai_en", "речовина", "name", "назва"):
                if isinstance(trigger_ref.get(ak), str) and trigger_ref[ak].strip():
                    ai_cands.append(trigger_ref[ak].strip().lower())
            for al in [*(trigger_ref.get("aliases") or []), *(trigger_ref.get("ai_ids") or [])]:
                if isinstance(al, str) and al.strip():
                    ai_cands.append(al.strip().lower())
            if ai_cands:
                matched_any_key = True
                for ac in ai_cands:
                    if ac in self.used_ai_ids:
                        return True
                    ac_prod = _ключ_назви_препарату(ac)
                    if ac_prod and ac_prod in self.used_products:
                        return True
            if matched_any_key:
                return False
            return bool(self.used_products or self.used_ai_ids)

        if "crop" in trigger_ref:
            c = нормалізувати_культуру(trigger_ref["crop"])
            cur_c = self.atoms.get("season.crop")
            return bool(c and cur_c and cur_c.value == c)
        return True


def _обчислити_показники_погоди_для_атомів(
    добові: dict[str, dict[str, Any]],
    *,
    рік: int,
    культура: str | None,
    дата_сівби: str | None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Обчислює базові кліматичні агрегати з добового ряду погоди для атомів Неба
    та фізику снігового покриву для `ПЛ-008` (`сніг.py`)."""
    if not добові:
        return {}, {}

    def _сума_опадів(d_from: str, d_to: str) -> float | None:
        vals = [
            float(row["P"])
            for dt_s, row in добові.items()
            if d_from <= dt_s <= d_to and row.get("P") is not None
        ]
        return round(math.fsum(vals), 1) if vals else None

    out: dict[str, Any] = {}
    # Літні опади попереднього й поточного року (червень-серпень)
    prev_sum = _сума_опадів(f"{рік - 1}-06-01", f"{рік - 1}-08-31")
    cur_sum = _сума_опадів(f"{рік}-06-01", f"{рік}-08-31")
    if культура in ОЗИМІ_КУЛЬТУРИ:
        if prev_sum is not None:
            out["weather.prev_summer_precip_mm"] = prev_sum
    else:
        if prev_sum is not None:
            out["weather.prev_summer_precip_mm"] = prev_sum
        elif cur_sum is not None:
            out["weather.prev_summer_precip_mm"] = cur_sum

    # Зимові опади (листопад попереднього — березень поточного)
    w_prec = _сума_опадів(f"{рік - 1}-11-01", f"{рік}-03-31")
    if w_prec is not None:
        out["weather.winter_precip_mm"] = w_prec

    # Спека >= 32 C у вікно цвітіння/наливу
    if культура in ОЗИМІ_КУЛЬТУРИ:
        fl_from, fl_to = f"{рік}-05-15", f"{рік}-06-30"
        rain_fl = _сума_опадів(f"{рік}-05-15", f"{рік}-06-10")
        if rain_fl is not None:
            out["weather.flowering_rain_mm"] = rain_fl
    else:
        fl_from, fl_to = f"{рік}-07-01", f"{рік}-08-20"
    hot_days = [
        dt_s
        for dt_s, row in добові.items()
        if fl_from <= dt_s <= fl_to and row.get("Tmax") is not None and float(row["Tmax"]) >= 32.0
    ]
    if any(fl_from <= dt_s <= fl_to for dt_s in добові):
        out["weather.flowering_days_ge_32c"] = len(hot_days)

    # Твердий фізичний розрахунок висоти снігового покриву й безсніжного морозу (ПЛ-008) ДО рушія умов
    сніг_рез = СН.обчислити_сніговий_покрив_і_промерзання(добові, рік_сезону=рік)
    if сніг_рез.get("winter_days_count", 0) > 0 and сніг_рез.get("winter_min_temp_snowless_c") is not None:
        out["weather.winter_min_temp_snowless_c"] = float(сніг_рез["winter_min_temp_snowless_c"])

    # Опади посівного шару [-10; +7] діб навколо дати сівби (якщо точна дата відома)
    if isinstance(дата_сівби, str) and _DATE_RE.match(дата_сівби):
        import datetime as _dt

        d0 = _dt.date.fromisoformat(дата_сівби)
        s_lo = (d0 - _dt.timedelta(days=10)).isoformat()
        s_hi = (d0 + _dt.timedelta(days=7)).isoformat()
        sb_p = _сума_опадів(s_lo, s_hi)
        if sb_p is not None:
            out["weather.seedbed_14d_precip_mm"] = sb_p

    return out, сніг_рез


def _розпарсити_csv_погоди(
    csv_text: str,
    *,
    широта: float = 49.0,
    висота_м: float = 180.0,
) -> dict[str, dict[str, Any]]:
    """Розбирає обидва формати CSV погоди з бази сайту (`weather_zone_series.csv`):
      1) `;`-розділений український CSV ERA5/ECMWF (`Дата;Температура середня °C;Мінімум °C;...`)
         з автоматичним розрахунком `ET0` за FAO-56 Penman-Monteith (`copernicus.et0_fao56`);
      2) `,`-розділений CSV Open-Meteo / Copernicus ERA5-Land із шапкою метаданих та 15 колонками."""
    import datetime as _dt
    import io
    from app.core.copernicus import et0_fao56

    if not isinstance(csv_text, str) or not csv_text.strip():
        return {}

    lines = [ln.strip() for ln in csv_text.replace("\r\n", "\n").split("\n") if ln.strip()]
    if not lines:
        return {}

    lat_eff = float(широта)
    elev_eff = float(висота_м)
    out: dict[str, dict[str, Any]] = {}
    wind_10m_to_2m = 4.87 / math.log(67.8 * 10.0 - 5.42)

    # Формат 1: `;`-розділений український CSV (`МОЗОК_П1`)
    if ";" in lines[0] and lines[0].lower().startswith("дата"):
        reader = csv.DictReader(io.StringIO("\n".join(lines)), delimiter=";")
        for row in reader:
            dt_s = str(row.get("Дата") or "").strip()[:10]
            if not _DATE_RE.match(dt_s):
                continue
            tmean = _число_або_none(row.get("Температура середня °C"))
            tmin = _число_або_none(row.get("Мінімум °C"))
            tmax = _число_або_none(row.get("Максимум °C"))
            if tmean is None and tmin is not None and tmax is not None:
                tmean = round((tmin + tmax) / 2.0, 2)
            prec = _число_або_none(row.get("Опади мм"))
            rad = _число_або_none(row.get("Радіація МДж/м²"))
            wind_ms = _число_або_none(row.get("Вітер м/с"))
            rh = _число_або_none(row.get("Вологість повітря %"))
            et0 = _число_або_none(row.get("ET0 мм") or row.get("ET0"))
            if et0 is None and tmax is not None and tmin is not None and rad is not None:
                # FAO-56 розд. 3 (Eq. 48, p. 63): якщо вітер чи вологість відсутні у добовому CSV,
                # беремо стандартні оцінки FAO-56 `u2 = 2.0 м/с` та `Tdew ≈ Tmin`.
                u2 = max(0.0, wind_ms) * wind_10m_to_2m if wind_ms is not None else 2.0
                doy = _dt.date.fromisoformat(dt_s).timetuple().tm_yday
                if rh is not None:
                    et0 = round(et0_fao56(tmax, tmin, rh, u2, rad, lat_eff, elev_eff, doy), 2)
                else:
                    et0 = round(et0_fao56(tmax, tmin, 0.0, u2, rad, lat_eff, elev_eff, doy, tdew=tmin), 2)

            entry: dict[str, Any] = {}
            if tmean is not None:
                entry["T"] = tmean
            if tmin is not None:
                entry["Tmin"] = tmin
            if tmax is not None:
                entry["Tmax"] = tmax
            if prec is not None:
                entry["P"] = prec
            if rad is not None:
                entry["радіація"] = rad
            if wind_ms is not None:
                entry["вітер_макс"] = round(wind_ms * 3.6, 2)
            if rh is not None:
                entry["RH"] = rh
            if et0 is not None:
                entry["ET0"] = et0
            out[dt_s] = entry
        return out

    # Формат 2: `,`-розділений CSV Open-Meteo / Copernicus (`ПЗ_03`)
    header_idx = 0
    for idx, ln in enumerate(lines[:10]):
        low = ln.lower()
        if low.startswith("latitude,longitude") and idx + 1 < len(lines):
            meta_cols = [c.strip() for c in ln.split(",")]
            meta_vals = [c.strip() for c in lines[idx + 1].split(",")]
            meta_map = dict(zip(meta_cols, meta_vals))
            lat_parsed = _число_або_none(meta_map.get("latitude"))
            elev_parsed = _число_або_none(meta_map.get("elevation"))
            if lat_parsed is not None:
                lat_eff = lat_parsed
            if elev_parsed is not None:
                elev_eff = elev_parsed
        if low.startswith(("time,", "date,", "дата,")):
            header_idx = idx
            break

    reader = csv.DictReader(io.StringIO("\n".join(lines[header_idx:])), delimiter=",")
    for row in reader:
        dt_s = str(row.get("time") or row.get("date") or row.get("дата") or "").strip()[:10]
        if not _DATE_RE.match(dt_s):
            continue
        tmax = _число_або_none(row.get("temperature_2m_max (°C)"))
        tmin = _число_або_none(row.get("temperature_2m_min (°C)"))
        tmean = _число_або_none(row.get("temperature_2m_mean (°C)"))
        if tmean is None and tmin is not None and tmax is not None:
            tmean = round((tmin + tmax) / 2.0, 2)
        prec = _число_або_none(row.get("precipitation_sum (mm)"))
        rain = _число_або_none(row.get("rain_sum (mm)"))
        snow_cm = _число_або_none(row.get("snowfall_sum (cm)"))
        rad = _число_або_none(row.get("shortwave_radiation_sum (MJ/m²)"))
        et0 = _число_або_none(row.get("et0_fao_evapotranspiration (mm)"))
        wind_kmh = _число_або_none(row.get("wind_speed_10m_max (km/h)"))
        rh = _число_або_none(row.get("relative_humidity_2m_mean (%)"))
        tdew = _число_або_none(row.get("dew_point_2m_mean (°C)"))
        s_moist = _число_або_none(row.get("soil_moisture_0_to_7cm_mean (m³/m³)"))
        tsoil = _число_або_none(row.get("soil_temperature_0_to_7cm_mean (°C)"))
        vpd = _число_або_none(row.get("vapour_pressure_deficit_max (kPa)"))

        if (
            et0 is None
            and tmax is not None
            and tmin is not None
            and rh is not None
            and wind_kmh is not None
            and rad is not None
        ):
            u2 = max(0.0, wind_kmh / 3.6) * wind_10m_to_2m
            doy = _dt.date.fromisoformat(dt_s).timetuple().tm_yday
            et0 = round(et0_fao56(tmax, tmin, rh, u2, rad, lat_eff, elev_eff, doy, tdew=tdew), 2)

        entry = {}
        if tmean is not None:
            entry["T"] = tmean
        if tmin is not None:
            entry["Tmin"] = tmin
        if tmax is not None:
            entry["Tmax"] = tmax
        if prec is not None:
            entry["P"] = prec
        if rain is not None:
            entry["дощ"] = rain
        if snow_cm is not None:
            entry["сніг_см"] = snow_cm
            entry["snowfall_cm"] = snow_cm
        if rad is not None:
            entry["радіація"] = rad
        if et0 is not None:
            entry["ET0"] = et0
        if wind_kmh is not None:
            entry["вітер_макс"] = wind_kmh
        if rh is not None:
            entry["RH"] = rh
        if tdew is not None:
            entry["Tроси"] = tdew
        if s_moist is not None:
            entry["волога_ґ"] = s_moist
        if tsoil is not None:
            entry["Tґ"] = tsoil
            entry["Tsoil"] = tsoil
        if vpd is not None:
            entry["VPD"] = vpd
        out[dt_s] = entry
    return out


def _центроїд_геометрії(raw_geom: Any) -> tuple[float, float] | None:
    """Повертає (lat, lon) центроїд вершин GeoJSON-контуру поля для точного ET0 без підстановки 49°."""
    if not raw_geom:
        return None
    if isinstance(raw_geom, str):
        try:
            raw_geom = json.loads(raw_geom)
        except Exception:
            return None
    lats: list[float] = []
    lons: list[float] = []

    def _walk(node: Any) -> None:
        if isinstance(node, (list, tuple)):
            if len(node) >= 2 and isinstance(node[0], (int, float)) and isinstance(node[1], (int, float)) and not isinstance(node[0], bool) and not isinstance(node[1], bool):
                ln, lt = float(node[0]), float(node[1])
                if -180.0 <= ln <= 180.0 and -90.0 <= lt <= 90.0:
                    lons.append(ln)
                    lats.append(lt)
            else:
                for ch in node:
                    _walk(ch)
        elif isinstance(node, dict):
            if "geometry" in node:
                _walk(node.get("geometry"))
            elif "geometries" in node:
                _walk(node.get("geometries"))
            elif "coordinates" in node:
                _walk(node.get("coordinates"))

    _walk(raw_geom)
    if not lats:
        return None
    return round(sum(lats) / len(lats), 5), round(sum(lons) / len(lons), 5)


def _нормалізувати_добову_погоду(
    weather_payload: Any,
    *,
    weather_zones: list[dict[str, Any]] | None = None,
    target_zone_id: str | None = None,
    target_field_id: str | None = None,
    field_match_tokens: tuple[str, ...] = (),
    field_centroid: tuple[float, float] | None = None,
) -> tuple[dict[str, dict[str, Any]], str, dict[str, Any]]:
    """Перетворює погоду з бази сайту (`weather_series` CSV, `daily[]` або словник дат)
    на канонічний словник `{YYYY-MM-DD: {...}}`, посилання на станцію та метадані джерела погоди."""
    zones_by_id: dict[str, dict[str, Any]] = {}
    field_zone_id: str | None = None
    fallback_zone_id: str | None = None
    toks_low = [str(t).strip().lower() for t in (field_match_tokens or ()) if str(t or "").strip() and len(str(t).strip()) >= 3]
    for z in weather_zones or []:
        if not isinstance(z, dict):
            continue
        zid = str(z.get("zone_id") or z.get("id") or "").strip()
        if zid:
            zones_by_id[zid] = z
            if z.get("fields"):
                zf_json = json.dumps(z["fields"], ensure_ascii=False)
                if target_field_id and target_field_id in zf_json:
                    field_zone_id = zid
                elif fallback_zone_id is None and toks_low:
                    zf_low = zf_json.lower()
                    if any(tk in zf_low for tk in toks_low):
                        fallback_zone_id = zid

    chosen_zone_id = str(target_zone_id or field_zone_id or fallback_zone_id or "")
    csv_text: str | None = None

    if isinstance(weather_payload, str):
        csv_text = weather_payload
    elif isinstance(weather_payload, list) and weather_payload and isinstance(weather_payload[0], dict) and "csv" in weather_payload[0]:
        chosen_item = None
        if chosen_zone_id:
            for item in weather_payload:
                if isinstance(item, dict) and item.get("csv") and str(item.get("zone_id") or "") == chosen_zone_id:
                    chosen_item = item
                    break
            if chosen_item is None:
                return {}, "weather_zone_not_found", {
                    "статус": "зона_не_знайдена",
                    "запитана_зона": chosen_zone_id,
                    "попередження": f"Погодну зону «{chosen_zone_id}» не знайдено — чужу станцію не підставлено.",
                }
        elif len(weather_payload) == 1 and isinstance(weather_payload[0], dict) and weather_payload[0].get("csv"):
            chosen_item = weather_payload[0]
        if chosen_item is not None:
            chosen_zone_id = str(chosen_item.get("zone_id") or chosen_zone_id or "weather_zone")
            csv_text = str(chosen_item.get("csv") or "")
    elif isinstance(weather_payload, dict) and isinstance(weather_payload.get("csv"), str):
        chosen_zone_id = str(weather_payload.get("zone_id") or chosen_zone_id or "weather_zone")
        csv_text = weather_payload["csv"]

    z_meta_raw = zones_by_id.get(chosen_zone_id)
    if z_meta_raw is None and len(zones_by_id) == 1:
        z_meta_raw = next(iter(zones_by_id.values()))
        if not chosen_zone_id:
            chosen_zone_id = str(z_meta_raw.get("zone_id") or z_meta_raw.get("id") or "")

    weather_meta: dict[str, Any] = {}
    lat_for_et0 = 49.0
    elev_for_et0 = 180.0
    lat_is_default = True
    elev_is_default = True
    if isinstance(z_meta_raw, dict):
        src_info = z_meta_raw.get("source") if isinstance(z_meta_raw.get("source"), dict) else {}
        is_neigh = bool(src_info.get("neighbour_point", False))
        lat_val = _число_або_none(z_meta_raw.get("lat"))
        lon_val = _число_або_none(z_meta_raw.get("lon"))
        elev_val = _число_або_none(src_info.get("висота_клітинки_м") or src_info.get("elevation_m"))
        if lat_val is not None:
            lat_for_et0 = lat_val
            lat_is_default = False
            lat_src = "зона"
        elif field_centroid is not None:
            lat_for_et0 = float(field_centroid[0])
            lat_val = lat_for_et0
            lon_val = lon_val if lon_val is not None else float(field_centroid[1])
            lat_is_default = False
            lat_src = "центроїд_поля"
        else:
            lat_src = "типова_49N"
        if elev_val is not None:
            elev_for_et0 = elev_val
            elev_is_default = False
        if not lat_is_default and lat_src == "центроїд_поля":
            et0_status = "центроїд_контуру_поля"
        elif not lat_is_default and not elev_is_default:
            et0_status = "координати_зони"
        elif not lat_is_default or not elev_is_default:
            et0_status = "частково_типові_координати_ET0"
        else:
            et0_status = "типові_координати_ET0_49N_180m"
        weather_meta = {
            "zone_id": str(z_meta_raw.get("zone_id") or z_meta_raw.get("id") or chosen_zone_id or "weather_zone"),
            "name": str(z_meta_raw.get("name") or chosen_zone_id or ""),
            "lat": lat_val,
            "lon": lon_val,
            "elevation_m": elev_val,
            "lat_is_default": lat_is_default,
            "elev_is_default": elev_is_default,
            "et0_coord_status": et0_status,
            "series_from": z_meta_raw.get("series_from"),
            "series_to": z_meta_raw.get("series_to"),
            "provider": src_info.get("provider") or src_info.get("постачальник"),
            "dataset": src_info.get("dataset") or src_info.get("назва"),
            "grid_note": src_info.get("grid_note") or src_info.get("сітка"),
            "neighbour_point": is_neigh,
            "помітка_сусідньої_точки": "Погода з сусідньої точки (~25–40 км)" if is_neigh else None,
        }

    if csv_text is not None:
        station_ref = f"weather_zone_series:{chosen_zone_id or 'zone'}"
        if weather_meta.get("neighbour_point"):
            station_ref += " (сусідня точка ~25-40 км)"
        parsed = _розпарсити_csv_погоди(csv_text, широта=lat_for_et0, висота_м=elev_for_et0)
        return parsed, station_ref, weather_meta

    if not weather_payload:
        return {}, (f"weather_zone:{chosen_zone_id}" if chosen_zone_id else "weather_station"), weather_meta

    station_ref = "weather_station"
    rows = weather_payload
    if isinstance(weather_payload, dict):
        station_ref = str(
            weather_payload.get("station_id")
            or weather_payload.get("source")
            or weather_payload.get("point_id")
            or (f"weather_zone:{chosen_zone_id}" if chosen_zone_id else "weather_station")
        )
        if isinstance(weather_payload.get("neighbour_point"), bool) and not weather_meta:
            is_n = bool(weather_payload["neighbour_point"])
            weather_meta = {
                "zone_id": station_ref,
                "neighbour_point": is_n,
                "помітка_сусідньої_точки": "Погода з сусідньої точки (~25–40 км)" if is_n else None,
            }
        if "daily" in weather_payload and isinstance(weather_payload["daily"], (list, dict)):
            rows = weather_payload["daily"]
        elif "days" in weather_payload and isinstance(weather_payload["days"], (list, dict)):
            rows = weather_payload["days"]

    out: dict[str, dict[str, Any]] = {}
    if isinstance(rows, dict):
        for dt_s, r in rows.items():
            if not isinstance(dt_s, str) or not _DATE_RE.match(dt_s) or not isinstance(r, dict):
                continue
            tmin = _число_або_none(r.get("Tmin", r.get("tmin", r.get("temp_min"))))
            tmax = _число_або_none(r.get("Tmax", r.get("tmax", r.get("temp_max"))))
            tmean = _число_або_none(r.get("T", r.get("tmean", r.get("temp_avg"))))
            if tmean is None and tmin is not None and tmax is not None:
                tmean = round((tmin + tmax) / 2.0, 2)
            prec = _число_або_none(r.get("P", r.get("precip", r.get("precipitation_mm", r.get("rain_mm")))))
            et0 = _число_або_none(r.get("ET0", r.get("et0", r.get("et0_fao_mm"))))
            entry: dict[str, Any] = {}
            if tmean is not None:
                entry["T"] = tmean
            if tmin is not None:
                entry["Tmin"] = tmin
            if tmax is not None:
                entry["Tmax"] = tmax
            if prec is not None:
                entry["P"] = prec
            if et0 is not None:
                entry["ET0"] = et0
            if r.get("snow_cm") is not None or r.get("SD") is not None:
                entry["snow_cm"] = float(r.get("snow_cm", r.get("SD")) or 0.0)
            if r.get("snowfall_cm") is not None or r.get("сніг_см") is not None:
                sv = float(r.get("snowfall_cm", r.get("сніг_см")) or 0.0)
                entry["snowfall_cm"] = sv
                entry["сніг_см"] = sv
            if r.get("Tsoil") is not None or r.get("tsoil_0_7") is not None or r.get("Tґ") is not None:
                tsv = float(r.get("Tsoil", r.get("tsoil_0_7", r.get("Tґ"))))
                entry["Tsoil"] = tsv
                entry["Tґ"] = tsv
            out[dt_s] = entry
    elif isinstance(rows, list):
        for r in rows:
            if not isinstance(r, dict):
                continue
            dt_s = str(r.get("date") or r.get("дата") or "").strip()
            if not _DATE_RE.match(dt_s):
                continue
            tmin = _число_або_none(r.get("Tmin", r.get("tmin", r.get("temp_min"))))
            tmax = _число_або_none(r.get("Tmax", r.get("tmax", r.get("temp_max"))))
            tmean = _число_або_none(r.get("T", r.get("tmean", r.get("temp_avg"))))
            if tmean is None and tmin is not None and tmax is not None:
                tmean = round((tmin + tmax) / 2.0, 2)
            prec = _число_або_none(r.get("P", r.get("precip", r.get("precipitation_mm", r.get("rain_mm")))))
            et0 = _число_або_none(r.get("ET0", r.get("et0", r.get("et0_fao_mm"))))
            entry = {}
            if tmean is not None:
                entry["T"] = tmean
            if tmin is not None:
                entry["Tmin"] = tmin
            if tmax is not None:
                entry["Tmax"] = tmax
            if prec is not None:
                entry["P"] = prec
            if et0 is not None:
                entry["ET0"] = et0
            if r.get("snow_cm") is not None or r.get("SD") is not None:
                entry["snow_cm"] = float(r.get("snow_cm", r.get("SD")) or 0.0)
            if r.get("snowfall_cm") is not None or r.get("сніг_см") is not None:
                sv = float(r.get("snowfall_cm", r.get("сніг_см")) or 0.0)
                entry["snowfall_cm"] = sv
                entry["сніг_см"] = sv
            if r.get("Tsoil") is not None or r.get("tsoil_0_7") is not None or r.get("Tґ") is not None:
                tsv = float(r.get("Tsoil", r.get("tsoil_0_7", r.get("Tґ"))))
                entry["Tsoil"] = tsv
                entry["Tґ"] = tsv
            out[dt_s] = entry
    return out, station_ref, weather_meta


_ТИПОВИЙ_СКЛАД_ДОБРИВ: dict[str, dict[str, float]] = {
    "карбамід": {"N": 46.0},
    "urea": {"N": 46.0},
    "сечовина": {"N": 46.0},
    "кас-32": {"N": 32.0},
    "кас 32": {"N": 32.0},
    "кас": {"N": 32.0},
    "uan-32": {"N": 32.0},
    "аміачна селітра": {"N": 34.4},
    "селітра аміачна": {"N": 34.4},
    "ammonium nitrate": {"N": 34.4},
    "сульфат амонію": {"N": 21.0, "S": 24.0},
    "ammonium sulfate": {"N": 21.0, "S": 24.0},
    "амофос": {"N": 12.0, "P2O5": 52.0},
    "map": {"N": 12.0, "P2O5": 52.0},
    "діамофос": {"N": 18.0, "P2O5": 46.0},
    "dap": {"N": 18.0, "P2O5": 46.0},
    "хлористий калій": {"K2O": 60.0},
    "калій хлористий": {"K2O": 60.0},
    "kcl": {"K2O": 60.0},
}


def запис_сайту_у_пам_ять(
    intake_row: dict[str, Any],
    *,
    field_id: str | None = None,
    season: int,
    soil_campaign_rows: list[dict[str, Any]] | dict[str, Any] | None = None,
    weather_payload: Any = None,
    weather_zones: list[dict[str, Any]] | None = None,
    satellite_payload: dict[str, Any] | None = None,
    farm_prices: dict[str, Any] | None = None,
    таблиці_неба: dict[str, Any] | None = None,
    as_of_date: str | None = None,
    provenance_tag: str = "site_db",
) -> FieldMemoryView:
    """Перетворює запис поля з бази сайту (`farm_intake_state` або пакет `export_field` шлюзу
    `brain-worker` + `soil_campaign_fields` + погода) на типізований `FieldMemoryView` із двома датами кожного факту."""
    if not isinstance(intake_row, dict):
        raise ПомилкаПам_ятіПоля("intake_row має бути словником")

    # Підтримка як повного `farm_intake_state`, так і відповіді `export_field` шлюзу `brain-worker`
    is_gateway_export = isinstance(intake_row.get("field"), dict) and "payload" not in intake_row
    if is_gateway_export:
        org_obj = intake_row.get("organization") if isinstance(intake_row.get("organization"), dict) else {}
        org_id = str(intake_row.get("organization_id") or org_obj.get("id") or "org_unknown")
        farm_name = str(org_obj.get("name") or intake_row.get("name") or "Господарство")
        revision = int(intake_row.get("state_revision") or intake_row.get("revision") or 1)
        updated_at_raw = str(intake_row.get("state_updated_at") or intake_row.get("updated_at") or f"{season}-12-31")
        exp_field = intake_row["field"]
        if _чи_заборонене_поле(exp_field):
            raise ПомилкаПам_ятіПоля("це поле закрите межею завдання й не підлягає читанню чи розбору")
        if field_id is None:
            field_id = str(exp_field.get("id") or exp_field.get("code") or exp_field.get("name") or "")
        peers_raw = intake_row.get("farm_fields_without_geometries")
        if isinstance(peers_raw, list) and peers_raw:
            fields = []
            replaced = False
            exp_fid = str(exp_field.get("id") or "")
            for pf in peers_raw:
                if not isinstance(pf, dict) or _чи_заборонене_поле(pf):
                    continue
                if exp_fid and str(pf.get("id") or "") == exp_fid:
                    fields.append(exp_field)
                    replaced = True
                else:
                    fields.append(pf)
            if not replaced:
                fields.append(exp_field)
        else:
            fields = [exp_field]
        if soil_campaign_rows is None:
            soil_campaign_rows = intake_row.get("soil_campaign_fields")
        if weather_payload is None:
            weather_payload = intake_row.get("weather_series")
        if weather_zones is None and isinstance(intake_row.get("weather_zones"), list):
            weather_zones = intake_row["weather_zones"]
    else:
        payload = intake_row.get("payload") if isinstance(intake_row.get("payload"), dict) else intake_row
        org_id = str(intake_row.get("organization_id") or payload.get("id") or "org_unknown")
        farm_name = str(payload.get("name") or "Господарство")
        revision = int(intake_row.get("revision") or payload.get("revision") or 1)
        updated_at_raw = str(intake_row.get("updated_at") or payload.get("updatedAt") or f"{season}-12-31")
        raw_fields = payload.get("fields")
        if not isinstance(raw_fields, list):
            raise ПомилкаПам_ятіПоля("у payload.fields очікується список полів")
        fields = [f for f in raw_fields if isinstance(f, dict) and not _чи_заборонене_поле(f)]
        if weather_zones is None and isinstance(payload.get("weatherZones"), list):
            weather_zones = payload["weatherZones"]

    if not field_id:
        raise ПомилкаПам_ятіПоля("не передано field_id поля")
    if _чи_заборонене_поле(field_id):
        raise ПомилкаПам_ятіПоля("це поле закрите межею завдання й не підлягає читанню чи розбору")

    table_known_date = updated_at_raw[:10] if _DATE_RE.match(updated_at_raw[:10]) else f"{season}-12-31"
    eff_as_of = as_of_date or max(table_known_date, f"{season}-12-31")
    _перевірити_дату(eff_as_of, "as_of_date")

    target_field: dict[str, Any] | None = None
    peer_yields_by_year: dict[int, dict[str, list[float]]] = {}
    peer_records_by_year: dict[int, dict[str, list[dict[str, Any]]]] = {}

    for f_obj in fields:
        if not isinstance(f_obj, dict) or _чи_заборонене_поле(f_obj):
            continue
        fid = str(f_obj.get("id") or f_obj.get("code") or f_obj.get("name") or "")
        fname_str = str(f_obj.get("name") or "")
        fcode_str = str(f_obj.get("code") or "")
        is_target = fid == field_id or fname_str == field_id or (fcode_str and fcode_str == field_id)
        if is_target:
            target_field = f_obj
        f_ph = _оцінити_ph_поля_з_об_єкта(f_obj)
        f_is_group = (
            bool(f_obj.get("groupField", False))
            or fid.strip().upper().startswith("СВ")
            or fname_str.strip().upper().startswith("СВ")
        )
        for y_str, s_obj in (f_obj.get("seasons") or {}).items():
            try:
                y_int = int(y_str)
            except (TypeError, ValueError):
                continue
            if not isinstance(s_obj, dict):
                continue
            c_norm = нормалізувати_культуру(s_obj.get("crop"))
            if not c_norm:
                continue
            y_val = _витягти_урожай_сезону(s_obj)
            if y_val is not None and y_val > 0:
                is_grp = bool(s_obj.get("groupYield", f_is_group))
                peer_records_by_year.setdefault(y_int, {}).setdefault(c_norm, []).append({
                    "поле": fid,
                    "урожай_т_га": float(y_val),
                    "pH": f_ph,
                    "груповий": is_grp,
                })
                if not is_target:
                    peer_yields_by_year.setdefault(y_int, {}).setdefault(c_norm, []).append(float(y_val))

    if target_field is None:
        raise ПомилкаПам_ятіПоля(f"поле {field_id!r} не знайдено у payload.fields")

    canon_field_id = str(target_field.get("id") or field_id)
    field_name = str(target_field.get("name") or field_id)
    if target_field.get("code") and str(target_field["code"]) not in field_name:
        field_name = f"{target_field['code']} · {field_name}"
    raw_geom = target_field.get("geometry") if target_field.get("geometry") is not None else target_field.get("geometries")
    has_geom = bool(raw_geom)
    area_parsed = _число_або_none(target_field.get("area"))
    area_source = "farm_summary"
    if area_parsed is not None and area_parsed > 0:
        area_ha = area_parsed
        if has_geom:
            area_source = "contour_gis"
    else:
        geom_ha = _площа_з_геометрії_га(raw_geom)
        if geom_ha is not None and geom_ha > 0:
            area_ha = geom_ha
            area_source = "геометрія_межі"
        else:
            area_ha = None

    mem = FieldMemoryView(
        organization_id=org_id,
        farm_name=farm_name,
        field_id=canon_field_id,
        field_name=field_name,
        season=int(season),
        as_of_date=eff_as_of,
        memory_revision=revision,
        area_ha=area_ha,
        atoms={},
        crop_history={},
        yield_history={},
        peer_yields_by_year=peer_yields_by_year,
        peer_records_by_year=peer_records_by_year,
        soil_zones=[],
        soil_raw_for_core=None,
        daily_weather_for_core={},
        weather_summary=copy.deepcopy(weather_payload.get("summary") or {}) if isinstance(weather_payload, dict) else {},
        satellite_for_core=copy.deepcopy(satellite_payload or {}),
        farm_prices=copy.deepcopy(farm_prices or {}),
        provenance_tag=provenance_tag,
    )

    if area_ha is not None:
        ev_d = f"{season}-01-01"
        mem.записати_атом(
            AtomRecord(
                atom_key="field.area_ha",
                value=round(area_ha, 2),
                status="known",
                unit="га",
                date_event=ev_d,
                date_known=max(ev_d, min(table_known_date, eff_as_of)),
                source_kind="contour_gis" if (has_geom or area_source == "геометрія_межі") else "farm_summary",
                source_ref=f"geometry:{mem.field_id}" if area_source == "геометрія_межі" else f"farm_intake_state:{mem.field_id}.area",
            )
        )
    else:
        mem.warnings.append("контур і площа поля відсутні в записі бази сайту")

    # 1. Історія сезонів, попередники, повтори, операції, живлення та захист
    seasons_map = target_field.get("seasons") or {}
    sorted_years = sorted(int(y) for y in seasons_map.keys() if str(y).isdigit())

    усі_внесення_ззр: list[dict[str, Any]] = []
    внесення_поточного_сезону: list[dict[str, Any]] = []
    проходи_техніки_сезону: list[dict[str, Any]] = []
    нерозпізнані_препарати: list[str] = []

    for y_int in sorted_years:
        if y_int > season:
            continue
        s_obj = seasons_map.get(str(y_int)) or {}
        c_norm = нормалізувати_культуру(s_obj.get("crop"))
        if c_norm:
            mem.crop_history[y_int] = c_norm
        y_ton = _витягти_урожай_сезону(s_obj)
        if y_ton is not None:
            mem.yield_history[y_int] = {
                "рік": y_int,
                "культура": c_norm,
                "урожай_т_га": float(y_ton),
                "груповий": bool(s_obj.get("groupYield", False)),
            }

        # Розбір операцій сезону y_int
        ops = s_obj.get("operations") if isinstance(s_obj.get("operations"), list) else []
        for op_idx, op in enumerate(ops, 1):
            if not isinstance(op, dict):
                continue
            block = str(op.get("block") or "").strip().lower()
            op_id = str(op.get("id") or f"op_{y_int}_{op_idx}")
            slot = op.get("slot")
            if slot is None:
                m_slot = re.search(r"обробка\s*(\d+)", str(op.get("name") or ""), re.IGNORECASE)
                if m_slot:
                    slot = int(m_slot.group(1))
            d_val, d_event, d_approx = _розпарсити_дату_операції(
                op.get("date"), рік_сезону=y_int, культура=c_norm, блок=block, слот=slot
            )
            op_known_raw = str(op.get("dateKnown") or op.get("recordedAt") or table_known_date)[:10]
            if not _DATE_RE.match(op_known_raw):
                op_known_raw = table_known_date
            d_known = max(d_event, op_known_raw)

            if block == "sowing":
                v_hist = str(op.get("variety") or "").strip()
                if v_hist:
                    mem.used_varieties.add(v_hist.lower())
                    v_key = _ключ_назви_препарату(v_hist)
                    if v_key:
                        mem.used_varieties.add(v_key)

            is_prot_block = block == "protection"
            if block == "care":
                care_t = str(op.get("careType") or op.get("work") or "").lower()
                mats_peek = op.get("materials") if isinstance(op.get("materials"), list) else []
                is_prot_block = "захист" in care_t or any(
                    isinstance(m, dict)
                    and any(
                        w in f"{m.get('type') or ''} {m.get('purpose') or ''}".lower()
                        for w in ("захист", "гербіцид", "фунгіцид", "інсектицид", "десикант")
                    )
                    for m in mats_peek
                )

            if is_prot_block:
                mats = op.get("materials") if isinstance(op.get("materials"), list) else []
                if not mats and op.get("name"):
                    mats = [{"name": op["name"], "amount": op.get("amount"), "unit": op.get("unit")}]
                for m_idx, mat in enumerate(mats, 1):
                    if not isinstance(mat, dict):
                        continue
                    m_purpose = str(mat.get("purpose") or "").strip().lower()
                    m_type_raw = str(mat.get("type") or "").strip().lower()
                    m_kind = f"{m_purpose} {m_type_raw} {op.get('work') or ''}".strip().lower()
                    if any(skip_w in m_kind for skip_w in ("ад'ювант", "адʼювант", "пар", "прилипач")):
                        continue
                    p_name = str(mat.get("name") or op.get("name") or "").strip()
                    if not p_name:
                        continue
                    src_imp = mat.get("sourceImport") if isinstance(mat.get("sourceImport"), dict) else {}
                    identified_as = str(src_imp.get("identifiedAs") or "").strip()
                    mem.used_products.add(_ключ_назви_препарату(p_name))
                    if identified_as:
                        mem.used_products.add(_ключ_назви_препарату(identified_as))

                    explicit_ais = mat.get("activeIngredients") if isinstance(mat.get("activeIngredients"), list) else None
                    moa_str = str(mat.get("moa") or op.get("moa") or "")
                    if m_purpose:
                        is_herb = any(w in m_purpose for w in ("гербіцид", "herbicide", "десикант"))
                    else:
                        default_kind = m_kind or "гербіцид"
                        is_herb = (
                            "гербіцид" in default_kind
                            or "herbicide" in default_kind
                            or "десикант" in default_kind
                            or "hrac" in moa_str.lower()
                        ) and not any(
                            w in default_kind for w in ("фунгіцид", "інсектицид", "протруйник", "добрив", "мікродобрив")
                        )
                    if not is_herb:
                        continue
                    ais = розпізнати_діючі_речовини_препарату(
                        p_name,
                        явні_діючі=explicit_ais,
                        moa_code=moa_str,
                        таблиці_неба=таблиці_неба,
                    )
                    if (not ais or ais[0].get("ai_id") is None) and identified_as:
                        ais_alt = розпізнати_діючі_речовини_препарату(
                            identified_as,
                            явні_діючі=explicit_ais,
                            moa_code=moa_str,
                            таблиці_неба=таблиці_неба,
                        )
                        if ais_alt and ais_alt[0].get("ai_id") is not None:
                            ais = ais_alt
                    for ai_info in ais:
                        ai_id = ai_info["ai_id"]
                        if ai_id:
                            mem.used_ai_ids.add(ai_id)
                        elif p_name not in нерозпізнані_препарати:
                            нерозпізнані_препарати.append(p_name)
                        amt_num = _число_або_none(mat.get("amount"))
                        ev_entry = {
                            "event_id": f"{op_id}_m{m_idx}",
                            "season": y_int,
                            "crop": c_norm,
                            "product": p_name,
                            "ai_id": ai_id if ai_id else Р.зробити_значення(None, стан=Р.НЕВІДОМО, позначка=f"невідома д.р. препарату {p_name}"),
                            "hrac_group": ai_info["hrac_group"],
                            "date": d_val,
                            "date_event": d_event,
                            "date_known": d_known,
                            "date_approximate": d_approx,
                            "amount": amt_num if amt_num is not None else mat.get("amount"),
                            "unit": mat.get("unit"),
                        }
                        if d_known <= eff_as_of:
                            усі_внесення_ззр.append(ev_entry)
                            if y_int == season:
                                внесення_поточного_сезону.append(ev_entry)

            if y_int == season and block in ("tillage", "harvest", "fertilizer", "protection", "care", "sowing"):
                cond = op.get("conditions") if isinstance(op.get("conditions"), dict) else {}
                if cond.get("soilWet") is not None or cond.get("wheelLoadT") is not None:
                    wl = _число_або_none(cond.get("wheelLoadT"))
                    проходи_техніки_сезону.append({
                        "op_id": op_id,
                        "date": d_event,
                        "soil_wet": bool(cond.get("soilWet", False)),
                        "wheel_load_t": wl,
                    })

    # Поточний сезон
    cur_s = seasons_map.get(str(season)) or {}
    cur_crop = нормалізувати_культуру(cur_s.get("crop")) or mem.crop_history.get(season)
    season_ev_default = f"{season}-05-01" if cur_crop not in ОЗИМІ_КУЛЬТУРИ else f"{season - 1}-10-01"
    season_kn_default = max(season_ev_default, min(table_known_date, eff_as_of))

    mem.записати_атом(
        AtomRecord(
            atom_key="season.year",
            value=int(season),
            status="known",
            date_event=season_ev_default,
            date_known=season_kn_default,
            source_kind="farm_journal",
            source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}",
        )
    )
    if cur_crop:
        mem.записати_атом(
            AtomRecord(
                atom_key="season.crop",
                value=cur_crop,
                status="known",
                date_event=season_ev_default,
                date_known=season_kn_default,
                source_kind="farm_journal",
                source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.crop",
            )
        )

    irrigated = cur_s.get("irrigated")
    mem.записати_атом(
        AtomRecord(
            atom_key="season.irrigated",
            value=bool(irrigated) if irrigated is not None else False,
            status="known",
            date_event=season_ev_default,
            date_known=season_kn_default,
            source_kind="farm_journal",
            source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.irrigated",
        )
    )

    # Попередник, повтор культури поспіль (РТ-001) і роки повернення (РТ-002)
    pred_crop = нормалізувати_культуру(cur_s.get("predecessor")) or mem.crop_history.get(season - 1)
    if pred_crop:
        mem.записати_атом(
            AtomRecord(
                atom_key="season.predecessor_crop",
                value=pred_crop,
                status="known",
                date_event=f"{season - 1}-09-01",
                date_known=season_kn_default,
                source_kind="farm_journal",
                source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season - 1}",
            )
        )

    if cur_crop and mem.crop_history:
        streak = 1
        y_cursor = season - 1
        while mem.crop_history.get(y_cursor) == cur_crop:
            streak += 1
            y_cursor -= 1
        if (season - 1) in mem.crop_history or pred_crop is not None:
            if pred_crop == cur_crop and streak == 1:
                streak = 2
            mem.записати_атом(
                AtomRecord(
                    atom_key="season.same_crop_streak",
                    value=streak,
                    status="known",
                    unit="років",
                    date_event=season_ev_default,
                    date_known=season_kn_default,
                    source_kind="farm_journal",
                    source_ref=f"farm_intake_state:{mem.field_id}.seasons",
                )
            )
        prev_same_years = [y for y, c in mem.crop_history.items() if y < season and c == cur_crop]
        if prev_same_years:
            gap_years = season - max(prev_same_years)
            mem.записати_атом(
                AtomRecord(
                    atom_key="season.years_since_same_crop",
                    value=gap_years,
                    status="known",
                    unit="років",
                    date_event=season_ev_default,
                    date_known=season_kn_default,
                    source_kind="farm_journal",
                    source_ref=f"farm_intake_state:{mem.field_id}.seasons",
                )
            )
        elif len([y for y in mem.crop_history if y < season]) >= 4:
            mem.записати_атом(
                AtomRecord(
                    atom_key="season.years_since_same_crop",
                    value=99,
                    status="known",
                    unit="років",
                    date_event=season_ev_default,
                    date_known=season_kn_default,
                    source_kind="farm_journal",
                    source_ref=f"farm_intake_state:{mem.field_id}.seasons",
                    notes="культура не висівалась протягом відомих ≥ 4 попередніх сезонів",
                )
            )

    # Розбір операцій поточного сезону: сівба, сорт/гібрид, ФАО, збирання, вологість, живлення N/P/K/S
    cur_ops = cur_s.get("operations") if isinstance(cur_s.get("operations"), list) else []
    sow_date_exact: str | None = None
    harv_date_exact: str | None = None
    cur_variety_name: str | None = None
    n_sum, p_sum, k_sum, s_sum = 0.0, 0.0, 0.0, 0.0
    has_confirmed_fert_rates = False
    has_unconfirmed_fert_pass = False
    straw_on_surface: bool | None = None
    fert_catalog = (таблиці_неба or {}).get("fertilizer_composition") or {}

    for op in cur_ops:
        if not isinstance(op, dict):
            continue
        blk = str(op.get("block") or "").lower()
        d_val, d_ev, d_app = _розпарсити_дату_операції(
            op.get("date"), рік_сезону=season, культура=cur_crop, блок=blk, слот=op.get("slot")
        )
        op_kn_s = str(op.get("dateKnown") or table_known_date)[:10]
        if not _DATE_RE.match(op_kn_s):
            op_kn_s = table_known_date
        d_kn = max(d_ev, min(op_kn_s, eff_as_of))

        if blk == "sowing":
            if isinstance(d_val, str):
                sow_date_exact = d_val
            mem.записати_атом(
                AtomRecord(
                    atom_key="season.sowing_date",
                    value={"нижня": str(d_val.нижня), "верхня": str(d_val.верхня)}
                    if isinstance(d_val, Р.Значення) and d_val.нижня is not None
                    else d_val,
                    status="known" if not (isinstance(d_val, Р.Значення) and d_val.стан != Р.ВІДОМО) else "unknown",
                    date_event=d_ev,
                    date_known=d_kn,
                    source_kind="farm_journal",
                    source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.sowing",
                )
            )
            var_name = str(op.get("variety") or "").strip()
            if var_name:
                cur_variety_name = var_name
                mem.used_varieties.add(var_name.lower())
                vk = _ключ_назви_препарату(var_name)
                if vk:
                    mem.used_varieties.add(vk)
                mem.записати_атом(
                    AtomRecord(
                        atom_key="season.variety",
                        value=var_name,
                        status="known",
                        date_event=d_ev,
                        date_known=d_kn,
                        source_kind="farm_journal",
                        source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.variety",
                    )
                )
            fao_num = _число_або_none(op.get("fao"))
            if fao_num is not None and fao_num > 0:
                mem.записати_атом(
                    AtomRecord(
                        atom_key="season.fao",
                        value=int(round(fao_num)),
                        status="known",
                        date_event=d_ev,
                        date_known=d_kn,
                        source_kind="farm_journal",
                        source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.fao",
                    )
                )

        elif blk == "harvest":
            if isinstance(d_val, str):
                harv_date_exact = d_val
                mem.записати_атом(
                    AtomRecord(
                        atom_key="season.harvest_date",
                        value=d_val,
                        status="known",
                        date_event=d_ev,
                        date_known=d_kn,
                        source_kind="farm_journal",
                        source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.harvest",
                    )
                )
            moist_num = _число_або_none(op.get("moisture"))
            if moist_num is not None and moist_num > 0:
                mem.записати_атом(
                    AtomRecord(
                        atom_key="season.harvest_moisture_pct",
                        value=float(moist_num),
                        status="known",
                        unit="%",
                        date_event=d_ev,
                        date_known=d_kn,
                        source_kind="farm_journal",
                        source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.moisture",
                    )
                )
            y_op_num = _число_або_none(op.get("yield"))
            if y_op_num is not None and y_op_num > 0:
                mem.записати_атом(
                    AtomRecord(
                        atom_key="season.yield_t_ha",
                        value=float(y_op_num),
                        status="known",
                        unit="т/га",
                        date_event=d_ev,
                        date_known=d_kn,
                        source_kind="farm_journal",
                        source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.yield",
                    )
                )

        elif blk == "fertilizer":
            for mat in op.get("materials") or []:
                if not isinstance(mat, dict):
                    continue
                amt = _число_або_none(mat.get("amount"))
                n_direct = _число_або_none(mat.get("n_kg_ha"))
                if amt is None and n_direct is None:
                    has_unconfirmed_fert_pass = True
                    continue
                amt_v = amt if amt is not None else 0.0
                unit = str(mat.get("unit") or "кг/га").lower()
                mult_kg = 1000.0 if unit.startswith("т") else 1.0
                comp = mat.get("composition") if isinstance(mat.get("composition"), dict) else {}
                m_name_raw = str(mat.get("name") or "").strip()
                m_elem = (
                    m_name_raw.upper()
                    .replace("₂", "2")
                    .replace("₅", "5")
                    .replace("₃", "3")
                    .replace(" ", "")
                )
                if comp:
                    has_confirmed_fert_rates = True
                    n_sum += amt_v * mult_kg * float(_число_або_none(comp.get("N")) or 0.0) / 100.0
                    p_sum += amt_v * mult_kg * float(_число_або_none(comp.get("P2O5", comp.get("P"))) or 0.0) / 100.0
                    k_sum += amt_v * mult_kg * float(_число_або_none(comp.get("K2O", comp.get("K"))) or 0.0) / 100.0
                    so3_v = float(_число_або_none(comp.get("SO3")) or 0.0) * 0.4
                    s_sum += amt_v * mult_kg * float(_число_або_none(comp.get("S")) or so3_v or 0.0) / 100.0
                elif n_direct is not None:
                    has_confirmed_fert_rates = True
                    n_sum += float(n_direct)
                    p_sum += float(_число_або_none(mat.get("p2o5_kg_ha")) or 0.0)
                    k_sum += float(_число_або_none(mat.get("k2o_kg_ha")) or 0.0)
                    s_sum += float(_число_або_none(mat.get("s_kg_ha")) or 0.0)
                elif m_elem in ("N", "P2O5", "K2O", "S", "SO3", "MG", "MGO"):
                    # Зведений рядок елементів живлення з бази сайту (`Внесено за рік (сума елементів живлення)`)
                    has_confirmed_fert_rates = True
                    kg_elem = amt_v * mult_kg
                    if m_elem == "N":
                        n_sum += kg_elem
                    elif m_elem == "P2O5":
                        p_sum += kg_elem
                    elif m_elem == "K2O":
                        k_sum += kg_elem
                    elif m_elem == "S":
                        s_sum += kg_elem
                    elif m_elem == "SO3":
                        s_sum += kg_elem * 0.4
                else:
                    m_low = m_name_raw.lower()
                    cat_comp = fert_catalog.get(m_low) or _ТИПОВИЙ_СКЛАД_ДОБРИВ.get(m_low)
                    if isinstance(cat_comp, dict):
                        has_confirmed_fert_rates = True
                        n_sum += amt_v * mult_kg * float(cat_comp.get("N") or 0.0) / 100.0
                        p_sum += amt_v * mult_kg * float(cat_comp.get("P2O5") or 0.0) / 100.0
                        k_sum += amt_v * mult_kg * float(cat_comp.get("K2O") or 0.0) / 100.0
                        s_sum += amt_v * mult_kg * float(cat_comp.get("S") or 0.0) / 100.0
                    else:
                        has_unconfirmed_fert_pass = True

        elif blk == "tillage":
            work_low = str(op.get("work") or op.get("name") or "").lower()
            if "оранка" in work_low:
                straw_on_surface = False
            elif any(w in work_low for w in ("no-till", "прямий посів", "strip-till", "дискування", "лущення")):
                if straw_on_surface is None:
                    straw_on_surface = True

        elif blk == "scouting":
            if op.get("weedAboveThreshold") is not None:
                mem.записати_атом(
                    AtomRecord(
                        atom_key="biocenosis.weed_above_threshold",
                        value=bool(op["weedAboveThreshold"]),
                        status="known",
                        date_event=d_ev,
                        date_known=d_kn,
                        source_kind="farm_journal",
                        source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.scouting",
                    )
                )

    # Історія шкодочинних об'єктів (з журналу операцій або позначена `sandbox_sho_history` пісочниці W1)
    sho_hist_items: list[dict[str, Any]] = []
    for op in cur_ops:
        if isinstance(op, dict) and isinstance(op.get("записи_шо"), list):
            for it in op["записи_шо"]:
                if isinstance(it, dict) and (it.get("назва") or it.get("sho_id")):
                    sho_hist_items.append(dict(it))
    if isinstance(target_field.get("sandbox_sho_history"), list):
        for it in target_field["sandbox_sho_history"]:
            if isinstance(it, dict) and (it.get("назва") or it.get("sho_id")):
                rec_s = dict(it)
                rec_s.setdefault("data_origin", "sandbox_model")
                sho_hist_items.append(rec_s)
    if sho_hist_items:
        mem.записати_атом(
            AtomRecord(
                atom_key="biocenosis.sho_history",
                value=sho_hist_items,
                status="known",
                date_event=season_ev_default,
                date_known=season_kn_default,
                source_kind="sandbox_model" if any(x.get("data_origin") == "sandbox_model" for x in sho_hist_items) else "farm_journal",
                source_ref=f"farm_intake_state:{mem.field_id}.sho_history",
            )
        )

    # Якщо дата сівби відома й культура озима — обчислюємо затримку сівби у днях (СВ-002)
    if sow_date_exact and cur_crop in _КІНЕЦЬ_ОПТИМУМУ_ОЗИМИХ:
        import datetime as _dt

        mo_opt, day_opt = _КІНЕЦЬ_ОПТИМУМУ_ОЗИМИХ[cur_crop]
        sow_dt = _dt.date.fromisoformat(sow_date_exact)
        opt_end_dt = _dt.date(sow_dt.year, mo_opt, day_opt)
        delay_days = max(0, (sow_dt - opt_end_dt).days)
        mem.записати_атом(
            AtomRecord(
                atom_key="season.sowing_delay_days",
                value=delay_days,
                status="known",
                unit="діб",
                date_event=sow_date_exact,
                date_known=max(sow_date_exact, season_kn_default),
                source_kind="farm_journal",
                source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.sowing",
            )
        )
    elif "season.sowing_date" not in mem.atoms:
        # Типовий орієнтир вікна сівби як інтервал, якщо журнал сівби відсутній
        d_val, d_ev, _ = _розпарсити_дату_операції(None, рік_сезону=season, культура=cur_crop, блок="sowing")
        if isinstance(d_val, Р.Значення) and d_val.нижня is not None:
            mem.записати_атом(
                AtomRecord(
                    atom_key="season.sowing_date",
                    value={"нижня": str(d_val.нижня), "верхня": str(d_val.верхня)},
                    status="known",
                    date_event=d_ev,
                    date_known=season_kn_default,
                    source_kind="farm_summary",
                    source_ref="вікно_культури_без_журналу",
                    notes="точна дата сівби відсутня в журналі — використано календарне вікно культури",
                )
            )

    if season in mem.yield_history and "season.yield_t_ha" not in mem.atoms:
        ev_h = harv_date_exact or (f"{season}-07-25" if cur_crop in ОЗИМІ_КУЛЬТУРИ else f"{season}-10-15")
        mem.записати_атом(
            AtomRecord(
                atom_key="season.yield_t_ha",
                value=mem.yield_history[season]["урожай_т_га"],
                status="known",
                unit="т/га",
                date_event=ev_h,
                date_known=max(ev_h, season_kn_default),
                source_kind="farm_summary",
                source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}",
                notes="груповий урожай відділку" if mem.yield_history[season].get("груповий") else None,
            )
        )

    if has_confirmed_fert_rates or ((cur_s.get("absence") or {}).get("fertilizer") is True):
        ev_f = sow_date_exact or season_ev_default
        kn_f = max(ev_f, season_kn_default)
        mem.записати_атом(
            AtomRecord(
                atom_key="nutrition.n_total_kg_ha",
                value=round(n_sum, 2),
                status="known",
                unit="кг N/га",
                date_event=ev_f,
                date_known=kn_f,
                source_kind="farm_journal",
                source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.fertilizer",
            )
        )
        mem.записати_атом(
            AtomRecord(
                atom_key="nutrition.p2o5_applied_kg_ha",
                value=round(p_sum, 2),
                status="known",
                unit="кг P2O5/га",
                date_event=ev_f,
                date_known=kn_f,
                source_kind="farm_journal",
                source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.fertilizer",
            )
        )
        mem.записати_атом(
            AtomRecord(
                atom_key="nutrition.k2o_applied_kg_ha",
                value=round(k_sum, 2),
                status="known",
                unit="кг K2O/га",
                date_event=ev_f,
                date_known=kn_f,
                source_kind="farm_journal",
                source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.fertilizer",
            )
        )
        mem.записати_атом(
            AtomRecord(
                atom_key="nutrition.s_total_kg_ha",
                value=round(s_sum, 2),
                status="known",
                unit="кг S/га",
                date_event=ev_f,
                date_known=kn_f,
                source_kind="farm_journal",
                source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.fertilizer",
            )
        )
        if n_sum > 0:
            ns_ratio = round(n_sum / s_sum, 2) if s_sum > 0.5 else 99.0
            mem.записати_атом(
                AtomRecord(
                    atom_key="nutrition.ns_ratio",
                    value=ns_ratio,
                    status="known",
                    unit="N:S",
                    date_event=ev_f,
                    date_known=kn_f,
                    source_kind="farm_journal",
                    source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.fertilizer",
                )
            )

    if straw_on_surface is not None:
        mem.записати_атом(
            AtomRecord(
                atom_key="predecessor.straw_on_surface",
                value=straw_on_surface,
                status="known",
                date_event=season_ev_default,
                date_known=season_kn_default,
                source_kind="farm_journal",
                source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.tillage",
            )
        )

    if проходи_техніки_сезону:
        mem.записати_атом(
            AtomRecord(
                atom_key="operations.passes",
                value=проходи_техніки_сезону,
                status="known",
                date_event=проходи_техніки_сезону[-1]["date"],
                date_known=max(проходи_техніки_сезону[-1]["date"], season_kn_default),
                source_kind="farm_journal",
                source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.operations",
            )
        )

    # Внесення ЗЗР та перевірка повторів HRAC (ЗХ-006)
    has_prot_journal = bool(усі_внесення_ззр) or ((cur_s.get("absence") or {}).get("protection") is True)
    if has_prot_journal:
        last_ev_d = max((e["date_event"] for e in усі_внесення_ззр), default=season_ev_default)
        last_kn_d = max((e["date_known"] for e in усі_внесення_ззр), default=season_kn_default)
        mem.записати_атом(
            AtomRecord(
                atom_key="protection.applications",
                value=усі_внесення_ззр,
                status="known",
                date_event=last_ev_d,
                date_known=min(max(last_ev_d, last_kn_d), eff_as_of),
                source_kind="farm_journal",
                source_ref=f"farm_intake_state:{mem.field_id}.protection",
            )
        )
        mem.записати_атом(
            AtomRecord(
                atom_key="protection.in_crop_applications",
                value=внесення_поточного_сезону,
                status="known",
                date_event=max((e["date_event"] for e in внесення_поточного_сезону), default=season_ev_default),
                date_known=min(max(season_ev_default, last_kn_d), eff_as_of),
                source_kind="farm_journal",
                source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.protection",
            )
        )
        cur_hrac_counts: dict[str, int] = {}
        years_by_hrac: dict[str, set[int]] = {}
        for ev in усі_внесення_ззр:
            hg = ev.get("hrac_group")
            if hg:
                years_by_hrac.setdefault(hg, set()).add(int(ev["season"]))
                if int(ev["season"]) == season:
                    cur_hrac_counts[hg] = cur_hrac_counts.get(hg, 0) + 1
        repeated_hrac = any(cnt >= 2 for cnt in cur_hrac_counts.values()) or any(
            len([y for y in yrs if season - 2 <= y <= season]) >= 3 for yrs in years_by_hrac.values()
        )
        mem.записати_атом(
            AtomRecord(
                atom_key="protection.repeated_hrac_in_window",
                value=repeated_hrac,
                status="known",
                date_event=last_ev_d,
                date_known=min(max(last_ev_d, last_kn_d), eff_as_of),
                source_kind="farm_journal",
                source_ref=f"farm_intake_state:{mem.field_id}.protection.hrac",
            )
        )

    # 2. Аналіз ґрунту з `soil_campaign_fields` або `field.zoneAnalysis` / `field.soil`
    _заповнити_ґрунт_із_сайту(
        mem,
        target_field=target_field,
        soil_campaign_rows=soil_campaign_rows,
        cur_crop=cur_crop,
        harv_date_exact=harv_date_exact,
        table_known_date=table_known_date,
    )

    # 3. Погода
    target_wx_zone_id = str(target_field.get("weatherZoneId") or "") or None
    _si_f = target_field.get("sourceImport") if isinstance(target_field.get("sourceImport"), dict) else {}
    _f_name_raw = str(target_field.get("name") or "")
    _wx_toks_raw: list[str] = [
        canon_field_id,
        str(target_field.get("code") or ""),
        str(_si_f.get("sourceKey") or ""),
        _f_name_raw,
    ]
    for _m_wx in re.finditer(r"\b([A-Za-z]{2}_\d{2}_\d+)\b", f"{_f_name_raw} {_si_f.get('sourceKey') or ''}"):
        _wx_toks_raw.append(_m_wx.group(1))
    if "·" in _f_name_raw:
        _wx_toks_raw.append(_f_name_raw.split("·", 1)[1].strip())
    _raw_geom_wx = target_field.get("geometry") if target_field.get("geometry") is not None else target_field.get("geometries")
    добові, station_ref, wx_meta = _нормалізувати_добову_погоду(
        weather_payload,
        weather_zones=weather_zones,
        target_zone_id=target_wx_zone_id,
        target_field_id=canon_field_id,
        field_match_tokens=tuple(x for x in _wx_toks_raw if x),
        field_centroid=_центроїд_геометрії(_raw_geom_wx),
    )
    mem.daily_weather_for_core = добові
    mem.weather_meta = dict(wx_meta)
    if wx_meta.get("neighbour_point"):
        mem.warnings.append("погода прив'язана із сусідньої точки (~25–40 км)")
    if добові:
        max_w_date = min(max(добові.keys()), eff_as_of)
        w_atoms, сніг_рез = _обчислити_показники_погоди_для_атомів(
            добові, рік=season, культура=cur_crop, дата_сівби=sow_date_exact
        )
        if сніг_рез:
            mem.weather_meta["сніг_зими"] = {
                k: v for k, v in сніг_рез.items() if k != "daily_snow_cm"
            }
        for wk, wv in w_atoms.items():
            mem.записати_атом(
                AtomRecord(
                    atom_key=wk,
                    value=wv,
                    status="known",
                    unit="мм" if wk.endswith("_mm") else ("°C" if wk.endswith("_c") else "діб"),
                    date_event=max_w_date,
                    date_known=max_w_date,
                    source_kind="weather_station",
                    source_ref=station_ref,
                )
            )
    elif mem.weather_summary:
        w_ev = str(mem.weather_summary.get("date_event") or f"{season}-09-30")[:10]
        w_kn = max(w_ev, min(table_known_date, eff_as_of))
        for src_k, atom_k, unit_k in (
            ("flowering_days_ge_32c", "weather.flowering_days_ge_32c", "діб"),
            ("prev_summer_precip_mm", "weather.prev_summer_precip_mm", "мм"),
            ("winter_precip_mm", "weather.winter_precip_mm", "мм"),
            ("winter_min_temp_snowless_c", "weather.winter_min_temp_snowless_c", "°C"),
            ("seedbed_14d_precip_mm", "weather.seedbed_14d_precip_mm", "мм"),
            ("flowering_rain_mm", "weather.flowering_rain_mm", "мм"),
        ):
            if mem.weather_summary.get(src_k) is not None:
                mem.записати_атом(
                    AtomRecord(
                        atom_key=atom_k,
                        value=mem.weather_summary[src_k],
                        status="known",
                        unit=unit_k,
                        date_event=w_ev,
                        date_known=w_kn,
                        source_kind="weather_station",
                        source_ref=str(mem.weather_summary.get("source_ref") or station_ref),
                    )
                )
    else:
        mem.warnings.append("добовий ряд погоди відсутній")

    # 4. Супутникові спостереження (якщо наявні)
    if isinstance(satellite_payload, dict) and "linear_machinery_stripes" in satellite_payload:
        s_date = str(satellite_payload.get("last_scene_date") or f"{season}-06-15")[:10]
        if _DATE_RE.match(s_date):
            mem.записати_атом(
                AtomRecord(
                    atom_key="satellite.linear_machinery_stripes",
                    value=bool(satellite_payload["linear_machinery_stripes"]),
                    status="known",
                    date_event=s_date,
                    date_known=max(s_date, min(table_known_date, eff_as_of)),
                    source_kind="satellite_sentinel2",
                    source_ref=str(satellite_payload.get("source_ref") or "Sentinel-2"),
                )
            )

    # Оновлюємо pH поточного поля у peer_records_by_year, якщо аналіз прийшов із soil_campaign_fields
    ph_rec = mem.факт("soil.ph_h2o")
    if ph_rec is not None and isinstance(ph_rec.value, (int, float)):
        for by_crop in mem.peer_records_by_year.values():
            for plist in by_crop.values():
                for pr in plist:
                    if pr.get("поле") in (field_id, canon_field_id) and pr.get("pH") is None:
                        pr["pH"] = float(ph_rec.value)

    # 5. Багаторічний індекс сили поля I відносно господарства (ПЛ-002)
    _обчислити_індекс_поля_з_історії(mem, table_known_date=table_known_date)

    # 6. Чесний перелік «немає в базі: …» для сторінки поля на сайті
    missing_db: list[str] = []
    if not has_geom and area_ha is None:
        missing_db.append("немає в базі: контуру та площі поля")
    elif not has_geom:
        missing_db.append("немає в базі: геометрії контуру поля (є лише облікова площа)")
    elif area_ha is None:
        missing_db.append("немає в базі: площі поля")

    if "season.yield_t_ha" not in mem.atoms:
        missing_db.append(f"немає в базі: врожайності поля за сезон {season}")

    if not mem.soil_zones:
        missing_db.append("немає в базі: лабораторного аналізу ґрунту")
    elif "soil.awc_mm_m" not in mem.atoms:
        missing_db.append("немає в базі: гранулометричного складу й запасу доступної вологи (AWC) у протоколі ґрунту")

    if not cur_ops:
        missing_db.append(f"немає в базі: журналу операцій за сезон {season} (сівба, живлення, захист, обробіток)")
    else:
        if "nutrition.n_total_kg_ha" not in mem.atoms:
            if has_unconfirmed_fert_pass:
                missing_db.append(f"немає в базі: норм внесення добрив за сезон {season} (є лише прохід без норми)")
            else:
                missing_db.append(f"немає в базі: даних про внесення добрив за сезон {season}")
        if "protection.applications" not in mem.atoms:
            missing_db.append(f"немає в базі: журналу внесення ЗЗР за сезон {season}")
        if sow_date_exact is None:
            missing_db.append(f"немає в базі: точної дати сівби за сезон {season}")

    if not добові and not mem.weather_summary:
        missing_db.append("немає в базі: добового ряду погоди")

    if not (mem.farm_prices and cur_crop and mem.farm_prices.get(cur_crop)):
        missing_db.append(
            f"немає в базі: ціни господарства для культури «{cur_crop or 'невідомо'}» (вжито ціну з правил Власника)"
        )

    for unres_p in нерозпізнані_препарати:
        missing_db.append(f"немає в базі: складу діючих речовин у довіднику препаратів для «{unres_p}»")

    if cur_variety_name and таблиці_неба is not None:
        hyb_fao_tbl = таблиці_неба.get("hybrid_fao") or {}
        hyb_tech_tbl = таблиці_неба.get("hybrid_herbicide_tech") or {}
        has_fao = ("season.fao" in mem.atoms) or any(
            k in hyb_fao_tbl for k in (cur_variety_name, cur_variety_name.lower(), cur_variety_name.upper())
        )
        has_tech = any(
            k in hyb_tech_tbl for k in (cur_variety_name, cur_variety_name.lower(), cur_variety_name.upper())
        )
        if cur_crop in ("Кукурудза", "Кукурудза на зерно") and not has_fao:
            missing_db.append(
                f"немає в базі: характеристик гібрида «{cur_variety_name}» (ФАО, технологія) у довіднику сортів"
            )
        elif cur_crop == "Соняшник" and not has_tech:
            missing_db.append(
                f"немає в базі: гербіцидної технології гібрида «{cur_variety_name}» у довіднику сортів"
            )

    mem.missing_in_db = missing_db
    return mem


def експорт_шлюзу_у_пам_ять(
    export_bundle: dict[str, Any],
    *,
    season: int | None = None,
    weather_series: Any = None,
    таблиці_неба: dict[str, Any] | None = None,
    as_of_date: str | None = None,
) -> FieldMemoryView:
    """Зручна обгортка для пакета `export_field` зі шлюзу `brain-worker` (або файлу `поле_<uuid>.json`).
    Якщо `season` не задано — бере останній наявний сезон у записі поля (або 2026)."""
    if not isinstance(export_bundle, dict) or not isinstance(export_bundle.get("field"), dict):
        raise ПомилкаПам_ятіПоля("очікується словник формату export_field зі ключем 'field'")
    f_obj = export_bundle["field"]
    if _чи_заборонене_поле(f_obj):
        raise ПомилкаПам_ятіПоля("це поле закрите межею завдання й не підлягає читанню чи розбору")
    eff_season = season
    if eff_season is None:
        yrs = sorted(int(y) for y in (f_obj.get("seasons") or {}).keys() if str(y).isdigit())
        eff_season = yrs[-1] if yrs else 2026
    return запис_сайту_у_пам_ять(
        export_bundle,
        field_id=str(f_obj.get("id") or f_obj.get("code") or f_obj.get("name") or ""),
        season=int(eff_season),
        weather_payload=weather_series if weather_series is not None else export_bundle.get("weather_series"),
        таблиці_неба=таблиці_неба,
        as_of_date=as_of_date,
        provenance_tag="site_gateway",
    )


def _оцінити_ph_поля_з_об_єкта(f_obj: dict[str, Any]) -> float | None:
    za = f_obj.get("zoneAnalysis")
    if isinstance(za, dict) and isinstance(za.get("zones"), list):
        vals: list[tuple[float, float]] = []
        for z in za["zones"]:
            if not isinstance(z, dict):
                continue
            v = z.get("values") if isinstance(z.get("values"), dict) else z
            ph = _число_або_none(v.get("ph_h2o_1_1", v.get("ph")))
            kcl = _число_або_none(v.get("ph_kcl", v.get("phSalt")))
            eff = ph if ph is not None else (kcl + 0.85 if kcl is not None else None)
            if eff is not None:
                vals.append((_число_або_none(z.get("area")) or 1.0, eff))
        if vals:
            s_w = sum(w for w, _ in vals) or 1.0
            return round(sum(w * x for w, x in vals) / s_w, 2)
    s_obj = f_obj.get("soil")
    if isinstance(s_obj, dict):
        ph = _число_або_none(s_obj.get("ph_h2o_1_1", s_obj.get("ph")))
        kcl = _число_або_none(s_obj.get("ph_kcl", s_obj.get("phSalt")))
        if ph is not None:
            return ph
        if kcl is not None:
            return round(kcl + 0.85, 2)
    return None


def _витягти_урожай_сезону(s_obj: dict[str, Any]) -> float | None:
    ys = _число_або_none(s_obj.get("yield"))
    if ys is not None and ys > 0:
        return ys
    for op in s_obj.get("operations") or []:
        if isinstance(op, dict) and str(op.get("block") or "").lower() == "harvest":
            yv = _число_або_none(op.get("yield"))
            if yv is not None and yv > 0:
                return yv
    return None


def _заповнити_ґрунт_із_сайту(
    mem: FieldMemoryView,
    *,
    target_field: dict[str, Any],
    soil_campaign_rows: list[dict[str, Any]] | dict[str, Any] | None,
    cur_crop: str | None,
    harv_date_exact: str | None,
    table_known_date: str,
) -> None:
    rows: list[dict[str, Any]] = []
    if isinstance(soil_campaign_rows, dict):
        rows = [soil_campaign_rows]
    elif isinstance(soil_campaign_rows, list):
        rows = [r for r in soil_campaign_rows if isinstance(r, dict)]

    # Шукаємо протокол із `soil_campaign_fields`
    zone_samples: list[dict[str, Any]] = []
    protocols: dict[str, Any] = {}
    for r in rows:
        det = r.get("detail") if isinstance(r.get("detail"), dict) else r
        if isinstance(det.get("protocols"), dict):
            protocols.update(det["protocols"])
        for zs in det.get("zone_samples") or []:
            if isinstance(zs, dict) and isinstance(zs.get("values"), dict):
                zone_samples.append(zs)

    # Фолбек на `field.zoneAnalysis` або `field.soil` із `farm_intake_state.payload`
    if not zone_samples:
        za = target_field.get("zoneAnalysis")
        if isinstance(za, dict) and isinstance(za.get("zones"), list):
            for z in za["zones"]:
                if isinstance(z, dict):
                    zone_samples.append({
                        "zone": z.get("id") or z.get("name") or "Z1",
                        "date": za.get("sampleDate") or za.get("date"),
                        "received_date": za.get("receivedDate") or za.get("protocolDate") or za.get("date"),
                        "zone_area_ha": z.get("area"),
                        "values": z.get("values") if isinstance(z.get("values"), dict) else z,
                    })
        elif isinstance(target_field.get("soil"), dict) and target_field["soil"]:
            s_dict = target_field["soil"]
            if any(s_dict.get(k) is not None for k in ("ph", "phSalt", "ph_h2o_1_1", "ph_kcl", "om_pct", "organicMatter")):
                zone_samples.append({
                    "zone": "Поле",
                    "date": s_dict.get("sampleDate") or s_dict.get("date"),
                    "received_date": s_dict.get("receivedDate") or s_dict.get("date"),
                    "zone_area_ha": mem.area_ha or 1.0,
                    "values": s_dict,
                })

    if not zone_samples:
        mem.warnings.append("лабораторний аналіз ґрунту відсутній")
        return

    # Визначаємо дві дати аналізу ґрунту (відбір `date_event` та протокол `date_known`)
    sample_dates: list[str] = []
    known_dates: list[str] = []
    for zs in zone_samples:
        sd = str(zs.get("date") or "").strip()[:10]
        proto_no = str(zs.get("protocol") or "")
        p_meta = protocols.get(proto_no) if isinstance(protocols.get(proto_no), dict) else {}
        kd = str(
            zs.get("received_date")
            or p_meta.get("received_date")
            or p_meta.get("protocol_date")
            or sd
            or table_known_date
        ).strip()[:10]
        if _DATE_RE.match(sd):
            sample_dates.append(sd)
        if _DATE_RE.match(kd):
            known_dates.append(kd)

    d_event = min(sample_dates) if sample_dates else f"{mem.season}-04-01"
    d_known = max(known_dates) if known_dates else max(d_event, table_known_date)
    if d_known < d_event:
        d_known = d_event
    if d_known > mem.as_of_date:
        mem.warnings.append(f"аналіз ґрунту отримано {d_known} після as_of_date ({mem.as_of_date}) — не застосовано")
        return

    # Правило Власника 14.12 (К-53): чи відбір був ПІСЛЯ збирання досліджуваного сезону
    harv_cutoff = harv_date_exact or (f"{mem.season}-07-31" if cur_crop in ОЗИМІ_КУЛЬТУРИ else f"{mem.season}-10-31")
    post_season = d_event > harv_cutoff

    зони_для_ядра: list[dict[str, Any]] = []
    w_total = 0.0
    agg: dict[str, float] = {}
    agg_w: dict[str, float] = {}
    ph_only_kcl = False

    for zs in zone_samples:
        vals = zs.get("values") or {}
        w = float(zs.get("zone_area_ha") or 1.0)
        if w <= 0:
            w = 1.0
        w_total += w

        ph_h2o = vals.get("ph_h2o_1_1", vals.get("ph", vals.get("pH_H2O")))
        ph_kcl = vals.get("ph_kcl", vals.get("phSalt", vals.get("pH_KCl")))
        ph_buf = vals.get("ph_buffer", vals.get("phBuffer", vals.get("pH_буф")))
        om = vals.get("om_pct", vals.get("organicMatter", vals.get("OM")))
        p_bray_val = vals.get("p_bray_mg_kg", vals.get("P_bray"))
        p_olsen_val = vals.get("p_olsen_mg_kg", vals.get("P_olsen"))
        p_m3_val = vals.get("p_m3_mg_kg", vals.get("p_mehlich3_mg_kg", vals.get("P_m3")))
        p_cal_val = vals.get("p_cal_mg_kg", vals.get("P_cal"))
        p_kirs_val = vals.get("p_kirsanov_mg_kg", vals.get("P_kirsanov"))
        p_chir_val = vals.get("p_chirikov_mg_kg", vals.get("P_chirikov"))
        p_generic_val = vals.get("phosphorus", vals.get("P"))
        p_val = p_bray_val if isinstance(p_bray_val, (int, float)) else (
            p_olsen_val if isinstance(p_olsen_val, (int, float)) else (
                p_m3_val if isinstance(p_m3_val, (int, float)) else (
                    p_cal_val if isinstance(p_cal_val, (int, float)) else (
                        p_kirs_val if isinstance(p_kirs_val, (int, float)) else (
                            p_chir_val if isinstance(p_chir_val, (int, float)) else p_generic_val
                        )
                    )
                )
            )
        )
        k_val = vals.get("k_mg_kg", vals.get("potassium", vals.get("K")))
        s_val = vals.get("s_mg_kg", vals.get("sulfur", vals.get("S")))
        mg_val = vals.get("mg_mg_kg", vals.get("magnesium", vals.get("Mg")))
        ca_val = vals.get("ca_mg_kg", vals.get("calcium", vals.get("Ca")))
        cec_val = vals.get("cec_meq_100g", vals.get("cec", vals.get("CEC")))
        h_pct = vals.get("h_pct", vals.get("hydrogenPct", vals.get("Hp")))
        k_pct = vals.get("k_pct", vals.get("potassiumPct", vals.get("Kp")))
        mg_pct = vals.get("mg_pct", vals.get("magnesiumPct", vals.get("Mgp")))
        ca_pct = vals.get("ca_pct", vals.get("calciumPct", vals.get("Cap")))
        bd_val = vals.get("bulk_density", vals.get("BD", vals.get("щільність")))
        no3_val = vals.get("n_no3_mg_kg", vals.get("NO3", vals.get("нітрати")))
        b_val = vals.get("b_mg_kg", vals.get("B"))
        zn_val = vals.get("zn_mg_kg", vals.get("Zn"))
        mn_val = vals.get("mn_mg_kg", vals.get("Mn"))
        cu_val = vals.get("cu_mg_kg", vals.get("Cu"))
        fe_val = vals.get("fe_mg_kg", vals.get("Fe"))
        clay_pct = vals.get("clay_pct")
        awc_val = vals.get("awc_mm_m")

        eff_ph_h2o = None
        if isinstance(ph_h2o, (int, float)):
            eff_ph_h2o = float(ph_h2o)
        elif isinstance(ph_kcl, (int, float)):
            # Ядро ред. 4.2 Г.2 крок 2: лише сольовий pH -> центр +0,85 із позначкою
            eff_ph_h2o = round(float(ph_kcl) + 0.85, 2)
            ph_only_kcl = True

        z_core: dict[str, Any] = {
            "назва": str(zs.get("zone") or "Z1"),
            "площа": w,
            "площа_га": w,
            "дата_відбору": d_event,
            "дата_проведення": d_known,
            "аналіз_після_сезону": post_season,
        }
        if isinstance(zs.get("texture_usda"), str) and zs["texture_usda"].strip():
            z_core["текстура"] = zs["texture_usda"].strip()
        if isinstance(ph_h2o, (int, float)):
            z_core["pH"] = float(ph_h2o)
            z_core["pH_тип"] = "водний"
            z_core["pH_H2O"] = float(ph_h2o)
        elif isinstance(ph_kcl, (int, float)):
            z_core["pH"] = float(ph_kcl)
            z_core["pH_тип"] = "сольовий"
            z_core["pH_H2O"] = eff_ph_h2o
        if isinstance(ph_kcl, (int, float)):
            z_core["pH_KCl"] = float(ph_kcl)
        if isinstance(ph_buf, (int, float)):
            z_core["pH_буф"] = float(ph_buf)
        if isinstance(om, (int, float)):
            z_core["OM"] = float(om)
        if isinstance(cec_val, (int, float)):
            z_core["CEC"] = float(cec_val)
        if isinstance(h_pct, (int, float)):
            z_core["Hp"] = float(h_pct)
        if isinstance(k_pct, (int, float)):
            z_core["Kp"] = float(k_pct)
        if isinstance(mg_pct, (int, float)):
            z_core["Mgp"] = float(mg_pct)
        if isinstance(ca_pct, (int, float)):
            z_core["Cap"] = float(ca_pct)
        if isinstance(bd_val, (int, float)):
            z_core["BD"] = float(bd_val)
        for micro_k, micro_v in (("B", b_val), ("Zn", zn_val), ("Mn", mn_val), ("Cu", cu_val), ("Fe", fe_val)):
            if isinstance(micro_v, (int, float)):
                z_core[micro_k] = float(micro_v)
        if isinstance(awc_val, (int, float)):
            z_core["awc"] = float(awc_val)
            z_core["awc_мм_м"] = float(awc_val)
        if not post_season:
            if isinstance(no3_val, (int, float)):
                z_core["NO3"] = float(no3_val)
            # Чесне розведення витяжок фосфору без підміни Olsen -> Bray (W0 P0-3)
            if isinstance(p_bray_val, (int, float)):
                z_core["P_bray"] = float(p_bray_val)
                z_core["P_метод"] = "bray1"
            if isinstance(p_olsen_val, (int, float)):
                z_core["P_olsen"] = float(p_olsen_val)
                z_core.setdefault("P_метод", "olsen")
            if isinstance(p_m3_val, (int, float)):
                z_core["P_m3"] = float(p_m3_val)
                z_core.setdefault("P_метод", "mehlich3")
            if isinstance(p_cal_val, (int, float)):
                z_core["P_cal"] = float(p_cal_val)
                z_core.setdefault("P_метод", "cal")
            if isinstance(p_kirs_val, (int, float)):
                z_core["P_kirsanov"] = float(p_kirs_val)
                z_core.setdefault("P_метод", "kirsanov")
            if isinstance(p_chir_val, (int, float)):
                z_core["P_chirikov"] = float(p_chir_val)
                z_core.setdefault("P_метод", "chirikov")
            if "P_метод" not in z_core and isinstance(p_generic_val, (int, float)):
                z_core["P_unknown"] = float(p_generic_val)
                z_core["P_метод"] = "unknown"
            if isinstance(k_val, (int, float)):
                z_core["K"] = float(k_val)
            if isinstance(s_val, (int, float)):
                z_core["S"] = float(s_val)
            if isinstance(mg_val, (int, float)):
                z_core["Mg"] = float(mg_val)
            if isinstance(ca_val, (int, float)):
                z_core["Ca"] = float(ca_val)
        else:
            # Сталі або малорухомі фосфор/калій тільки якщо дозволено, рухомі S/NO3 не переносяться назад (К-53)
            if isinstance(p_bray_val, (int, float)):
                z_core["P_bray"] = float(p_bray_val)
                z_core["P_метод"] = "bray1"
            if isinstance(p_olsen_val, (int, float)):
                z_core["P_olsen"] = float(p_olsen_val)
                z_core.setdefault("P_метод", "olsen")
            if isinstance(p_m3_val, (int, float)):
                z_core["P_m3"] = float(p_m3_val)
                z_core.setdefault("P_метод", "mehlich3")
            if isinstance(p_cal_val, (int, float)):
                z_core["P_cal"] = float(p_cal_val)
                z_core.setdefault("P_метод", "cal")
            if isinstance(p_kirs_val, (int, float)):
                z_core["P_kirsanov"] = float(p_kirs_val)
                z_core.setdefault("P_метод", "kirsanov")
            if isinstance(p_chir_val, (int, float)):
                z_core["P_chirikov"] = float(p_chir_val)
                z_core.setdefault("P_метод", "chirikov")
            if "P_метод" not in z_core and isinstance(p_generic_val, (int, float)):
                z_core["P_unknown"] = float(p_generic_val)
                z_core["P_метод"] = "unknown"
            if isinstance(k_val, (int, float)):
                z_core["K"] = float(k_val)
            if isinstance(mg_val, (int, float)):
                z_core["Mg"] = float(mg_val)
            if isinstance(ca_val, (int, float)):
                z_core["Ca"] = float(ca_val)
        зони_для_ядра.append(z_core)

        for key_a, raw_v, is_mobile in (
            ("soil.ph_h2o", eff_ph_h2o, False),
            ("soil.ph_kcl", ph_kcl, False),
            ("soil.om_pct", om, False),
            ("soil.clay_pct", clay_pct, False),
            ("soil.awc_mm_m", awc_val, False),
            ("soil.p_mg_kg", p_val, False),
            ("soil.k_mg_kg", k_val, False),
            ("soil.s_mg_kg", s_val, True),
        ):
            if post_season and is_mobile:
                continue
            if isinstance(raw_v, (int, float)):
                agg[key_a] = agg.get(key_a, 0.0) + float(raw_v) * w
                agg_w[key_a] = agg_w.get(key_a, 0.0) + w

    mem.soil_zones = зони_для_ядра
    mem.soil_raw_for_core = {
        "дата_відбору": d_event,
        "дата_проведення": d_known,
        "шар_см": 20,
        "зони": зони_для_ядра,
    }

    одиниці = {
        "soil.ph_h2o": "pH H2O",
        "soil.ph_kcl": "pH KCl",
        "soil.om_pct": "%",
        "soil.clay_pct": "%",
        "soil.awc_mm_m": "мм/м",
        "soil.p_mg_kg": "мг/кг",
        "soil.k_mg_kg": "мг/кг",
        "soil.s_mg_kg": "мг/кг",
    }
    proto_ref = f"soil_campaign_fields:{mem.field_id} ({','.join(sorted(protocols.keys())) or d_event})"
    for key_a, total_v in agg.items():
        avg_v = round(total_v / agg_w[key_a], 2)
        note_parts: list[str] = []
        if key_a == "soil.ph_h2o" and ph_only_kcl:
            note_parts.append("перераховано із сольового pH KCl (+0,85 за ядром Г.2)")
        if post_season:
            note_parts.append("відбір після збирання сезону — перенесено сталу властивість (К-53)")
        # Для кислотності й калію беремо найбільш обмежувальну (мінімальну) зону, якщо її площа істотна (≥ 20 %),
        # щоб усереднення не ховало сильнокислу чи виснажену зону поля!
        val_for_atom = avg_v
        if key_a in ("soil.ph_h2o", "soil.k_mg_kg", "soil.p_mg_kg"):
            zone_key_map = {"soil.ph_h2o": "pH_H2O", "soil.k_mg_kg": "K", "soil.p_mg_kg": "P_bray"}
            zk = zone_key_map[key_a]
            sig_vals = [
                float(z[zk])
                for z in зони_для_ядра
                if z.get(zk) is not None and (w_total <= 0 or float(z["площа"]) / w_total >= 0.20)
            ]
            if sig_vals and min(sig_vals) < avg_v:
                # Зберігаємо середньозважене для книги, а якщо є різкі зони — фіксуємо в нотатці
                note_parts.append(f"діапазон значущих зон: {min(sig_vals):.2f}..{max(sig_vals):.2f} (середньозважене {avg_v:.2f})")
                if key_a == "soil.k_mg_kg":
                    val_for_atom = round(min(sig_vals), 2)
        mem.записати_атом(
            AtomRecord(
                atom_key=key_a,
                value=val_for_atom,
                status="known",
                unit=одиниці.get(key_a),
                date_event=d_event,
                date_known=d_known,
                source_kind="protocol_lab",
                source_ref=proto_ref,
                notes="; ".join(note_parts) if note_parts else None,
            )
        )


def _обчислити_індекс_поля_з_історії(mem: FieldMemoryView, *, table_known_date: str) -> None:
    """Обчислює багаторічний відносний індекс поля `I` проти медіан господарства тих самих культур і років."""
    відношення: list[float] = []
    останній_рік = mem.season
    for y_int, y_rec in sorted(mem.yield_history.items()):
        if y_int > mem.season:
            continue
        crop = y_rec.get("культура")
        y_val = y_rec.get("урожай_т_га")
        peers = (mem.peer_yields_by_year.get(y_int) or {}).get(crop or "") or []
        if isinstance(y_val, (int, float)) and y_val > 0 and len(peers) >= 2:
            all_vals = sorted([*peers, float(y_val)])
            mid = len(all_vals) // 2
            med = all_vals[mid] if len(all_vals) % 2 == 1 else (all_vals[mid - 1] + all_vals[mid]) / 2.0
            if med > 0:
                відношення.append(float(y_val) / med)
                останній_рік = y_int

    if len(відношення) >= 2:
        s_rat = sorted(відношення)
        mid = len(s_rat) // 2
        idx_i = round(s_rat[mid] if len(s_rat) % 2 == 1 else (s_rat[mid - 1] + s_rat[mid]) / 2.0, 3)
        ev_d = f"{останній_рік}-11-01"
        kn_d = max(ev_d, min(table_known_date, mem.as_of_date))
        mem.записати_атом(
            AtomRecord(
                atom_key="field.index_I",
                value=idx_i,
                status="known",
                unit="частка",
                date_event=ev_d,
                date_known=kn_d,
                source_kind="farm_summary",
                source_ref=f"farm_intake_state:{mem.field_id}.yield_history ({len(відношення)} сез.)",
            )
        )
        # Стала природна перевага Ж6 П1: щонайменше 3 сезони стабільно вище медіани господарства (I >= 1.08 і кожен рік >= 1.02)
        adv_confirmed = len(відношення) >= 3 and idx_i >= 1.08 and min(відношення) >= 1.02
        mem.записати_атом(
            AtomRecord(
                atom_key="field.chronic_advantage_confirmed",
                value=adv_confirmed,
                status="known",
                date_event=ev_d,
                date_known=kn_d,
                source_kind="farm_summary",
                source_ref=f"farm_intake_state:{mem.field_id}.J6_P1",
            )
        )
