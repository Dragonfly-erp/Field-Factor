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
import dataclasses
import functools
import json
import math
import pathlib
import re
from typing import Any

from app.core.мозок import рушій as Р

_ШЛЯХ_ДОШУК = pathlib.Path(__file__).resolve().parents[1] / "довідники" / "засів" / "дошук"
_ШЛЯХ_ЗАСІВ = pathlib.Path(__file__).resolve().parents[1] / "довідники" / "засів"
_ШЛЯХ_ЗВІРЕНІ_ПРЕПАРАТИ = pathlib.Path(__file__).resolve().parents[1] / "довідники" / "звірені_препарати.json"
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_MONTH_RE = re.compile(r"^(\d{4})-(\d{2})$")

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
    явні_діючі: list[str] | None = None,
    moa_code: str | None = None,
    таблиці_неба: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Повертає список діючих речовин `[{"ai_id": ..., "hrac_group": ..., "resolved": bool}]`."""
    табл = таблиці_неба or {}
    аліаси = табл.get("ai_name_aliases") or {}
    дин_преп = табл.get("product_active_ingredients") or {}
    ai_hrac_tbl = табл.get("ai_hrac_group") or {}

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

    raw_low = назва_препарату.strip().lower()
    if raw_low in дин_преп:
        for a in дин_преп[raw_low]:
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

    ключ = _ключ_назви_препарату(назва_препарату)
    idx = _індекс_препаратів_дошуку()
    знайдені = idx.get(ключ)
    if знайдені is None and ключ:
        # Спробуємо без числових концентрацій у кінці (напр. «пропоніт 720» -> «пропоніт»)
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
        if kind == "exact" and _DATE_RE.match(val):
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
    if блок == "protection":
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
        if "ai_id" in trigger_ref:
            ai = str(trigger_ref["ai_id"]).strip().lower()
            if ai in self.used_ai_ids:
                return True
            aliases = [str(a).strip().lower() for a in (trigger_ref.get("aliases") or [])]
            if any(a in self.used_ai_ids or a in self.used_products for a in aliases):
                return True
            return False
        if "product" in trigger_ref:
            p = _ключ_назви_препарату(str(trigger_ref["product"]))
            return p in self.used_products
        if "variety" in trigger_ref:
            v = str(trigger_ref["variety"]).strip().lower()
            return v in self.used_varieties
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
) -> dict[str, Any]:
    """Обчислює базові кліматичні агрегати з добового ряду погоди для атомів Неба."""
    if not добові:
        return {}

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

    # Мінімальна температура зими БЕЗ достатнього снігу (лише коли висота снігового покриву відома в ряді!)
    w_from, w_to = f"{рік - 1}-12-01", f"{рік}-03-15"
    є_канал_снігу = any(
        w_from <= dt_s <= w_to and ("snow_cm" in row or "SD" in row)
        for dt_s, row in добові.items()
    )
    if є_канал_снігу:
        tmin_snowless = [
            float(row["Tmin"])
            for dt_s, row in добові.items()
            if w_from <= dt_s <= w_to
            and row.get("Tmin") is not None
            and ("snow_cm" in row or "SD" in row)
            and float(row.get("snow_cm", row.get("SD")) or 0.0) < 5.0
            and (row.get("Tsoil") is None or float(row["Tsoil"]) < -5.0)
        ]
        # Якщо канал снігу є за всю зиму і жодного безсніжного морозного дня не було -> мінімум без снігу = 0.0 °C (ПЛ-008 -> ні)
        out["weather.winter_min_temp_snowless_c"] = round(min(tmin_snowless), 1) if tmin_snowless else 0.0

    # Опади посівного шару [-10; +7] діб навколо дати сівби (якщо точна дата відома)
    if isinstance(дата_сівби, str) and _DATE_RE.match(дата_сівби):
        import datetime as _dt

        d0 = _dt.date.fromisoformat(дата_сівби)
        s_lo = (d0 - _dt.timedelta(days=10)).isoformat()
        s_hi = (d0 + _dt.timedelta(days=7)).isoformat()
        sb_p = _сума_опадів(s_lo, s_hi)
        if sb_p is not None:
            out["weather.seedbed_14d_precip_mm"] = sb_p

    return out


def _нормалізувати_добову_погоду(weather_payload: Any) -> tuple[dict[str, dict[str, Any]], str]:
    """Перетворює формат погоди сайту (`daily[]` або словник дат) на канонічний словник `{YYYY-MM-DD: {T, Tmin, Tmax, P, ET0}}`."""
    if not weather_payload:
        return {}, "weather_station"

    station_ref = "weather_station"
    rows = weather_payload
    if isinstance(weather_payload, dict):
        station_ref = str(
            weather_payload.get("station_id")
            or weather_payload.get("source")
            or weather_payload.get("point_id")
            or "weather_station"
        )
        if "daily" in weather_payload and isinstance(weather_payload["daily"], (list, dict)):
            rows = weather_payload["daily"]
        elif "days" in weather_payload and isinstance(weather_payload["days"], (list, dict)):
            rows = weather_payload["days"]

    out: dict[str, dict[str, Any]] = {}
    if isinstance(rows, dict):
        for dt_s, r in rows.items():
            if not isinstance(dt_s, str) or not _DATE_RE.match(dt_s) or not isinstance(r, dict):
                continue
            tmin = r.get("Tmin", r.get("tmin", r.get("temp_min")))
            tmax = r.get("Tmax", r.get("tmax", r.get("temp_max")))
            tmean = r.get("T", r.get("tmean", r.get("temp_avg")))
            if tmean is None and tmin is not None and tmax is not None:
                tmean = round((float(tmin) + float(tmax)) / 2.0, 2)
            prec = r.get("P", r.get("precip", r.get("precipitation_mm", r.get("rain_mm"))))
            et0 = r.get("ET0", r.get("et0", r.get("et0_fao_mm")))
            entry: dict[str, Any] = {}
            if tmean is not None:
                entry["T"] = float(tmean)
            if tmin is not None:
                entry["Tmin"] = float(tmin)
            if tmax is not None:
                entry["Tmax"] = float(tmax)
            if prec is not None:
                entry["P"] = float(prec)
            if et0 is not None:
                entry["ET0"] = float(et0)
            if r.get("snow_cm") is not None or r.get("SD") is not None:
                entry["snow_cm"] = float(r.get("snow_cm", r.get("SD")) or 0.0)
            if r.get("Tsoil") is not None or r.get("tsoil_0_7") is not None:
                entry["Tsoil"] = float(r.get("Tsoil", r.get("tsoil_0_7")))
            out[dt_s] = entry
    elif isinstance(rows, list):
        for r in rows:
            if not isinstance(r, dict):
                continue
            dt_s = str(r.get("date") or r.get("дата") or "").strip()
            if not _DATE_RE.match(dt_s):
                continue
            tmin = r.get("Tmin", r.get("tmin", r.get("temp_min")))
            tmax = r.get("Tmax", r.get("tmax", r.get("temp_max")))
            tmean = r.get("T", r.get("tmean", r.get("temp_avg")))
            if tmean is None and tmin is not None and tmax is not None:
                tmean = round((float(tmin) + float(tmax)) / 2.0, 2)
            prec = r.get("P", r.get("precip", r.get("precipitation_mm", r.get("rain_mm"))))
            et0 = r.get("ET0", r.get("et0", r.get("et0_fao_mm")))
            entry = {}
            if tmean is not None:
                entry["T"] = float(tmean)
            if tmin is not None:
                entry["Tmin"] = float(tmin)
            if tmax is not None:
                entry["Tmax"] = float(tmax)
            if prec is not None:
                entry["P"] = float(prec)
            if et0 is not None:
                entry["ET0"] = float(et0)
            if r.get("snow_cm") is not None or r.get("SD") is not None:
                entry["snow_cm"] = float(r.get("snow_cm", r.get("SD")) or 0.0)
            if r.get("Tsoil") is not None or r.get("tsoil_0_7") is not None:
                entry["Tsoil"] = float(r.get("Tsoil", r.get("tsoil_0_7")))
            out[dt_s] = entry
    return out, station_ref


def запис_сайту_у_пам_ять(
    intake_row: dict[str, Any],
    *,
    field_id: str,
    season: int,
    soil_campaign_rows: list[dict[str, Any]] | dict[str, Any] | None = None,
    weather_payload: Any = None,
    satellite_payload: dict[str, Any] | None = None,
    farm_prices: dict[str, Any] | None = None,
    таблиці_неба: dict[str, Any] | None = None,
    as_of_date: str | None = None,
    provenance_tag: str = "site_db",
) -> FieldMemoryView:
    """Перетворює запис поля з бази сайту (`farm_intake_state` + `soil_campaign_fields` + погода)
    на типізований `FieldMemoryView` із двома датами кожного факту."""
    if not isinstance(intake_row, dict):
        raise ПомилкаПам_ятіПоля("intake_row має бути словником")

    payload = intake_row.get("payload") if isinstance(intake_row.get("payload"), dict) else intake_row
    org_id = str(intake_row.get("organization_id") or payload.get("id") or "org_unknown")
    farm_name = str(payload.get("name") or "Господарство")
    revision = int(intake_row.get("revision") or payload.get("revision") or 1)
    updated_at_raw = str(intake_row.get("updated_at") or payload.get("updatedAt") or f"{season}-12-31")
    table_known_date = updated_at_raw[:10] if _DATE_RE.match(updated_at_raw[:10]) else f"{season}-12-31"
    eff_as_of = as_of_date or max(table_known_date, f"{season}-12-31")
    _перевірити_дату(eff_as_of, "as_of_date")

    fields = payload.get("fields")
    if not isinstance(fields, list):
        raise ПомилкаПам_ятіПоля("у payload.fields очікується список полів")

    target_field: dict[str, Any] | None = None
    peer_yields_by_year: dict[int, dict[str, list[float]]] = {}
    peer_records_by_year: dict[int, dict[str, list[dict[str, Any]]]] = {}

    for f_obj in fields:
        if not isinstance(f_obj, dict):
            continue
        fid = str(f_obj.get("id") or f_obj.get("code") or f_obj.get("name") or "")
        if fid == field_id or str(f_obj.get("name") or "") == field_id:
            target_field = f_obj
        f_ph = _оцінити_ph_поля_з_об_єкта(f_obj)
        f_is_group = bool(f_obj.get("groupField", False)) or fid.upper().startswith("СВ")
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
                if fid != field_id:
                    peer_yields_by_year.setdefault(y_int, {}).setdefault(c_norm, []).append(float(y_val))

    if target_field is None:
        raise ПомилкаПам_ятіПоля(f"поле {field_id!r} не знайдено у payload.fields")

    field_name = str(target_field.get("name") or field_id)
    raw_area = target_field.get("area")
    area_ha = float(raw_area) if isinstance(raw_area, (int, float)) and raw_area > 0 else None

    mem = FieldMemoryView(
        organization_id=org_id,
        farm_name=farm_name,
        field_id=str(target_field.get("id") or field_id),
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
                source_kind="contour_gis" if target_field.get("geometry") else "farm_summary",
                source_ref=f"farm_intake_state:{mem.field_id}.area",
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
            d_val, d_event, d_approx = _розпарсити_дату_операції(
                op.get("date"), рік_сезону=y_int, культура=c_norm, блок=block, слот=slot
            )
            op_known_raw = str(op.get("dateKnown") or op.get("recordedAt") or table_known_date)[:10]
            if not _DATE_RE.match(op_known_raw):
                op_known_raw = table_known_date
            d_known = max(d_event, op_known_raw)

            if block == "protection":
                mats = op.get("materials") if isinstance(op.get("materials"), list) else []
                if not mats and op.get("name"):
                    mats = [{"name": op["name"], "amount": op.get("amount"), "unit": op.get("unit")}]
                for m_idx, mat in enumerate(mats, 1):
                    if not isinstance(mat, dict):
                        continue
                    m_type = str(mat.get("type") or op.get("work") or "гербіцид").lower()
                    if any(skip_w in m_type for skip_w in ("ад'ювант", "адʼювант", "пар", "прилипач")):
                        continue
                    p_name = str(mat.get("name") or op.get("name") or "").strip()
                    if not p_name:
                        continue
                    mem.used_products.add(_ключ_назви_препарату(p_name))
                    explicit_ais = mat.get("activeIngredients") if isinstance(mat.get("activeIngredients"), list) else None
                    moa_str = str(mat.get("moa") or op.get("moa") or "")
                    # Якщо не гербіцид (фунгіцид / інсектицид), не додаємо до гербіцидної післядії
                    is_herb = ("гербіцид" in m_type or "herbicide" in m_type or "hrac" in moa_str.lower()) and not any(
                        w in m_type for w in ("фунгіцид", "інсектицид", "протруйник")
                    )
                    if not is_herb:
                        continue
                    ais = розпізнати_діючі_речовини_препарату(
                        p_name,
                        явні_діючі=explicit_ais,
                        moa_code=moa_str,
                        таблиці_неба=таблиці_неба,
                    )
                    for ai_info in ais:
                        ai_id = ai_info["ai_id"]
                        if ai_id:
                            mem.used_ai_ids.add(ai_id)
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
                            "amount": mat.get("amount"),
                            "unit": mat.get("unit"),
                        }
                        if d_known <= eff_as_of:
                            усі_внесення_ззр.append(ev_entry)
                            if y_int == season:
                                внесення_поточного_сезону.append(ev_entry)

            if y_int == season and block in ("tillage", "harvest", "fertilizer", "protection", "sowing"):
                cond = op.get("conditions") if isinstance(op.get("conditions"), dict) else {}
                if cond.get("soilWet") is not None or cond.get("wheelLoadT") is not None:
                    проходи_техніки_сезону.append({
                        "op_id": op_id,
                        "date": d_event,
                        "soil_wet": bool(cond.get("soilWet", False)),
                        "wheel_load_t": float(cond["wheelLoadT"]) if cond.get("wheelLoadT") is not None else 4.0,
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
    n_sum, p_sum, k_sum, s_sum = 0.0, 0.0, 0.0, 0.0
    has_fert_records = False
    straw_on_surface: bool | None = None

    for op in cur_ops:
        if not isinstance(op, dict):
            continue
        blk = str(op.get("block") or "").lower()
        d_val, d_ev, d_app = _розпарсити_дату_операції(
            op.get("date"), рік_сезону=season, культура=cur_crop, блок=blk, слот=op.get("slot")
        )
        d_kn = max(d_ev, min(str(op.get("dateKnown") or table_known_date)[:10], eff_as_of))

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
                mem.used_varieties.add(var_name.lower())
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
            if op.get("fao") is not None:
                mem.записати_атом(
                    AtomRecord(
                        atom_key="season.fao",
                        value=int(op["fao"]),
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
            if op.get("moisture") is not None:
                mem.записати_атом(
                    AtomRecord(
                        atom_key="season.harvest_moisture_pct",
                        value=float(op["moisture"]),
                        status="known",
                        unit="%",
                        date_event=d_ev,
                        date_known=d_kn,
                        source_kind="farm_journal",
                        source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.moisture",
                    )
                )
            if op.get("yield") is not None:
                mem.записати_атом(
                    AtomRecord(
                        atom_key="season.yield_t_ha",
                        value=float(op["yield"]),
                        status="known",
                        unit="т/га",
                        date_event=d_ev,
                        date_known=d_kn,
                        source_kind="farm_journal",
                        source_ref=f"farm_intake_state:{mem.field_id}.seasons.{season}.yield",
                    )
                )

        elif blk == "fertilizer":
            has_fert_records = True
            for mat in op.get("materials") or []:
                if not isinstance(mat, dict):
                    continue
                amt = float(mat.get("amount") or 0.0)
                unit = str(mat.get("unit") or "кг/га").lower()
                mult_kg = 1000.0 if unit.startswith("т") else 1.0
                comp = mat.get("composition") if isinstance(mat.get("composition"), dict) else {}
                # Якщо склад у % діючої речовини
                if comp:
                    n_sum += amt * mult_kg * float(comp.get("N") or 0.0) / 100.0
                    p_sum += amt * mult_kg * float(comp.get("P2O5") or comp.get("P") or 0.0) / 100.0
                    k_sum += amt * mult_kg * float(comp.get("K2O") or comp.get("K") or 0.0) / 100.0
                    s_sum += amt * mult_kg * float(comp.get("S") or comp.get("SO3", 0.0) * 0.4 or 0.0) / 100.0
                elif mat.get("n_kg_ha") is not None:
                    n_sum += float(mat.get("n_kg_ha") or 0.0)
                    p_sum += float(mat.get("p2o5_kg_ha") or 0.0)
                    k_sum += float(mat.get("k2o_kg_ha") or 0.0)
                    s_sum += float(mat.get("s_kg_ha") or 0.0)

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

    if has_fert_records or ((cur_s.get("absence") or {}).get("fertilizer") is True):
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
        # Повтор однієї групи HRAC у поточному сезоні або ≥ 3 роки поспіль
        cur_hrac_counts: dict[str, int] = {}
        years_by_hrac: dict[str, set[int]] = {}
        for ev in усі_внесення_ззр:
            hg = ev.get("hrac_group")
            if hg:
                years_by_hrac.setdefault(hg, set()).add(int(ev["season"]))
                if int(ev["season"]) == season:
                    # Рахуємо окремі події (за op_id без суфікса матеріалу, якщо бакова суміш мала дві д.р. однієї групи — теж повтор навантаження!)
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
    добові, station_ref = _нормалізувати_добову_погоду(weather_payload)
    mem.daily_weather_for_core = добові
    if добові:
        max_w_date = min(max(добові.keys()), eff_as_of)
        w_atoms = _обчислити_показники_погоди_для_атомів(
            добові, рік=season, культура=cur_crop, дата_сівби=sow_date_exact
        )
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
                    if pr.get("поле") == field_id and pr.get("pH") is None:
                        pr["pH"] = float(ph_rec.value)

    # 5. Багаторічний індекс сили поля I відносно господарства (ПЛ-002)
    _обчислити_індекс_поля_з_історії(mem, table_known_date=table_known_date)

    return mem


def _оцінити_ph_поля_з_об_єкта(f_obj: dict[str, Any]) -> float | None:
    za = f_obj.get("zoneAnalysis")
    if isinstance(za, dict) and isinstance(za.get("zones"), list):
        vals: list[tuple[float, float]] = []
        for z in za["zones"]:
            if not isinstance(z, dict):
                continue
            v = z.get("values") if isinstance(z.get("values"), dict) else z
            ph = v.get("ph_h2o_1_1", v.get("ph"))
            kcl = v.get("ph_kcl", v.get("phSalt"))
            eff = float(ph) if isinstance(ph, (int, float)) else (float(kcl) + 0.85 if isinstance(kcl, (int, float)) else None)
            if eff is not None:
                vals.append((float(z.get("area") or 1.0), eff))
        if vals:
            s_w = sum(w for w, _ in vals) or 1.0
            return round(sum(w * x for w, x in vals) / s_w, 2)
    s_obj = f_obj.get("soil")
    if isinstance(s_obj, dict):
        ph = s_obj.get("ph_h2o_1_1", s_obj.get("ph"))
        kcl = s_obj.get("ph_kcl", s_obj.get("phSalt"))
        if isinstance(ph, (int, float)):
            return float(ph)
        if isinstance(kcl, (int, float)):
            return round(float(kcl) + 0.85, 2)
    return None


def _витягти_урожай_сезону(s_obj: dict[str, Any]) -> float | None:
    if isinstance(s_obj.get("yield"), (int, float)) and s_obj["yield"] > 0:
        return float(s_obj["yield"])
    for op in s_obj.get("operations") or []:
        if isinstance(op, dict) and str(op.get("block") or "").lower() == "harvest":
            yv = op.get("yield")
            if isinstance(yv, (int, float)) and yv > 0:
                return float(yv)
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
        p_val = vals.get("p_bray_mg_kg", vals.get("p_olsen_mg_kg", vals.get("phosphorus", vals.get("P_bray"))))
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
            if isinstance(p_val, (int, float)):
                z_core["P_bray"] = float(p_val)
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
            if isinstance(p_val, (int, float)):
                z_core["P_bray"] = float(p_val)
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
