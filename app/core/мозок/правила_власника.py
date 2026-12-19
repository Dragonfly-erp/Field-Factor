# -*- coding: utf-8 -*-
"""Правила й числа Власника як записи (`brain_owner_rule` + історія `було → стало`).

Виконує п. 3 завдання Кроку 1 та розд. 6 п. 2 пакту «мозок поля» (14.12.2026):
  • кожне число й обмеження Власника зберігається як запис із датою слова (`said_on`)
    та точним посиланням на `ПРАВИЛА/03_ЧИННІ_РІШЕННЯ.md` (або архів скасованого журналу `git show d216407b^`);
  • тверді записи (`tier: "hard"`) — лише гроші, заборони/стелі та пороги рівноцінності;
  • м'які підручникові нотатки (`tier: "soft_textbook"`) завжди несуть позначку
    «оцінка ШІ, не перевірено» і ніколи не входять у гроші чи жорсткі заборони;
  • зміна запису породжує незмінний рядок історії «було → стало» (`brain_owner_rule_history`)
    і повертає точний ключ інвалідації `rule:<rule_id>` для вибіркового перерахунку лише залежного.
"""
from __future__ import annotations

import copy
import dataclasses
import datetime
import json
import pathlib
import re
from typing import Any

from app.core.мозок import рушій as Р

_ШЛЯХ_ПРАВИЛ = pathlib.Path(__file__).resolve().parent / "дані" / "правила_власника.json"
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_LAW_REF_RE = re.compile(r"^(ЯДРО|DEC)-[А-ЯІЇЄҐA-Z0-9-]+$")

ДОЗВОЛЕНІ_КАТЕГОРІЇ_ТВЕРДИХ = frozenset({
    "money",
    "ban_limit",
    "equivalence",
    "default_bound",
})
ДОЗВОЛЕНІ_СТАТУСИ_ПРАВИЛ = frozenset({"чинне", "кандидат", "архів"})

# Відповідність канонічної назви культури ідентифікатору запису ціни Власника
КУЛЬТУРА_ДО_ПРАВИЛА_ЦІНИ: dict[str, str] = {
    "Пшениця озима": "ВЛ-ЦІНА-ПШЕНИЦЯ",
    "Пшениця яра": "ВЛ-ЦІНА-ПШЕНИЦЯ",
    "Кукурудза": "ВЛ-ЦІНА-КУКУРУДЗА",
    "Кукурудза на зерно": "ВЛ-ЦІНА-КУКУРУДЗА",
    "Ріпак озимий": "ВЛ-ЦІНА-РІПАК",
    "Ріпак ярий": "ВЛ-ЦІНА-РІПАК",
    "Горох": "ВЛ-ЦІНА-ГОРОХ",
    "Соняшник": "ВЛ-ЦІНА-СОНЯШНИК-ОРІЄНТИР",
    "Соя": "ВЛ-ЦІНА-СОЯ-ОРІЄНТИР",
}


class ПомилкаПравилаВласника(ValueError):
    """Помилка структури або інваріантів запису правила Власника."""


@dataclasses.dataclass(frozen=True)
class ЗаписІсторіїПравила:
    """Рядок таблиці `brain_owner_rule_history` (лише дописується: було → стало)."""

    id: int
    rule_id: str
    revision: int
    value_before: Any
    value_after: Any
    said_on_before: str
    said_on_after: str
    source_after: str
    changed_at: str
    changed_by: str
    summary_uk: str

    def у_словник(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def перевірити_запис_правила(rec: dict[str, Any]) -> dict[str, Any]:
    """Перевіряє запис правила Власника перед внесенням у реєстр."""
    if not isinstance(rec, dict):
        raise ПомилкаПравилаВласника("запис правила Власника має бути словником")
    обов = (
        "rule_id",
        "title",
        "law_ref",
        "value",
        "unit",
        "tier",
        "category",
        "said_on",
        "source",
        "effective_from",
        "status",
        "revision",
    )
    відсутні = [k for k in обов if k not in rec]
    if відсутні:
        raise ПомилкаПравилаВласника(f"[{rec.get('rule_id', '?')}] бракує полів: {відсутні}")

    rid = rec["rule_id"]
    if not isinstance(rid, str) or len(rid.strip()) < 3:
        raise ПомилкаПравилаВласника(f"некоректний rule_id: {rid!r}")
    if not isinstance(rec["title"], str) or len(rec["title"].strip()) < 5:
        raise ПомилкаПравилаВласника(f"[{rid}] коротка назва правила")
    law_ref = rec.get("law_ref")
    if not isinstance(law_ref, str) or not _LAW_REF_RE.match(law_ref.strip()):
        raise ПомилкаПравилаВласника(
            f"[{rid}] обов'язкове поле 'law_ref' має бути стабільним ключем ЯДРО-… або DEC-…, отримано {law_ref!r}"
        )
    if not isinstance(rec["unit"], str) or not rec["unit"].strip():
        raise ПомилкаПравилаВласника(f"[{rid}] порожня одиниця виміру 'unit'")

    tier = rec["tier"]
    cat = rec["category"]
    if tier == "hard":
        if cat not in ДОЗВОЛЕНІ_КАТЕГОРІЇ_ТВЕРДИХ:
            raise ПомилкаПравилаВласника(
                f"[{rid}] тверде правило Власника може належати лише до грошей/заборон/рівноцінності, отримано {cat!r}"
            )
    elif tier == "soft_textbook":
        if cat in ("money", "ban_limit"):
            raise ПомилкаПравилаВласника(
                f"[{rid}] м'яка підручникова нотатка не може керувати грошима чи заборонами ({cat!r})"
            )
    else:
        raise ПомилкаПравилаВласника(f"[{rid}] невідомий tier: {tier!r}")

    for dk in ("said_on", "effective_from"):
        dv = rec[dk]
        if not isinstance(dv, str) or not _DATE_RE.match(dv):
            raise ПомилкаПравилаВласника(f"[{rid}] поле {dk} має бути датою YYYY-MM-DD, отримано {dv!r}")

    src = rec["source"]
    if not isinstance(src, str) or len(src.strip()) < 3:
        raise ПомилкаПравилаВласника(
            f"[{rid}] поле 'source' має містити джерело правила або запис слова Власника"
        )

    if rec["status"] not in ДОЗВОЛЕНІ_СТАТУСИ_ПРАВИЛ:
        raise ПомилкаПравилаВласника(f"[{rid}] невідомий статус: {rec['status']!r}")
    if not isinstance(rec["revision"], int) or rec["revision"] < 1:
        raise ПомилкаПравилаВласника(f"[{rid}] revision має бути цілим ≥ 1")

    clean = copy.deepcopy(rec)
    if tier == "soft_textbook":
        clean["ai_badge"] = Р.ПОЗНАЧКА_М_ЯКОГО_ЗНАННЯ
    return clean


def _формат_значення(val: Any, unit: str) -> str:
    if isinstance(val, dict):
        if "min" in val and "max" in val:
            return f"{val['min']}–{val['max']} {unit}"
        return f"{json.dumps(val, ensure_ascii=False)} {unit}"
    return f"{val} {unit}"


class РеєстрПравилВласника:
    """Живий реєстр правил Власника зі збереженням історії `було → стало` та індексацією змін."""

    def __init__(self, записи: list[dict[str, Any]]) -> None:
        self._правила: dict[str, dict[str, Any]] = {}
        self._історія: list[ЗаписІсторіїПравила] = []
        for raw in записи:
            clean = перевірити_запис_правила(raw)
            rid = clean["rule_id"]
            if rid in self._правила:
                raise ПомилкаПравилаВласника(f"дублікат rule_id: {rid!r}")
            self._правила[rid] = clean

    @classmethod
    def завантажити_типові(cls, шлях: pathlib.Path | None = None) -> "РеєстрПравилВласника":
        target = шлях or _ШЛЯХ_ПРАВИЛ
        data = json.loads(target.read_text(encoding="utf-8"))
        return cls(data.get("rules") or [])

    @classmethod
    def зі_рядків_бази(
        cls,
        рядки_бази: list[dict[str, Any]] | None,
        *,
        шлях_типових: pathlib.Path | None = None,
    ) -> "РеєстрПравилВласника":
        """Створює реєстр із рядків таблиці `public.brain_owner_rule` шлюзу сайту.

        Таблиця бази зберігає колонки `rule_id, title, value, unit, said_on, source, effective_from, status, revision`.
        Метадані `tier`, `category`, `provisional`, `notes` доповнюються з базового опису (або визначаються за
        статусом: `status == 'кандидат'` чи суфікс `-ОРІЄНТИР` завжди позначаються `provisional = True` —
        тимчасовий орієнтир довідника, не слово Власника). Якщо таблиця в базі ще порожня, повертає типові правила.
        """
        базові_дані = json.loads((шлях_типових or _ШЛЯХ_ПРАВИЛ).read_text(encoding="utf-8"))
        базові_за_ід: dict[str, dict[str, Any]] = {
            str(r["rule_id"]): copy.deepcopy(r)
            for r in (базові_дані.get("rules") or [])
            if isinstance(r, dict) and r.get("rule_id")
        }
        if not рядки_бази:
            return cls(list(базові_за_ід.values()))

        зібрані: dict[str, dict[str, Any]] = copy.deepcopy(базові_за_ід)
        for row in рядки_бази:
            if not isinstance(row, dict) or not row.get("rule_id"):
                continue
            rid = str(row["rule_id"]).strip()
            status = str(row.get("status") or "чинне").strip()
            if status == "архів" and rid not in зібрані:
                continue
            основа = copy.deepcopy(базові_за_ід.get(rid) or {})
            unit = str(row.get("unit") or основа.get("unit") or "од.").strip()
            said_on = str(row.get("said_on") or основа.get("said_on") or "2026-12-14")[:10]
            eff_from = str(row.get("effective_from") or said_on)[:10]
            is_prov = bool(
                row.get("provisional")
                if "provisional" in row
                else (status == "кандидат" or "ОРІЄНТИР" in rid.upper() or основа.get("provisional", False))
            )
            cat = str(
                row.get("category")
                or основа.get("category")
                or ("money" if "грн" in unit.lower() else ("equivalence" if "частка" in unit.lower() else "ban_limit"))
            )
            tier = str(row.get("tier") or основа.get("tier") or "hard")
            зібрані[rid] = {
                **основа,
                "rule_id": rid,
                "title": str(row.get("title") or основа.get("title") or rid),
                "law_ref": str(row.get("law_ref") or основа.get("law_ref") or f"DEC-{rid}"),
                "value": copy.deepcopy(row["value"]) if "value" in row else основа.get("value"),
                "unit": unit,
                "tier": tier,
                "category": cat,
                "said_on": said_on,
                "source": str(row.get("source") or основа.get("source") or f"база сайту ({said_on})"),
                "effective_from": eff_from,
                "status": status if status in ДОЗВОЛЕНІ_СТАТУСИ_ПРАВИЛ else "чинне",
                "provisional": is_prov,
                "revision": max(1, int(row.get("revision") or основа.get("revision") or 1)),
            }
        return cls(list(зібрані.values()))

    def усі(self) -> dict[str, dict[str, Any]]:
        return copy.deepcopy(self._правила)

    def отримати(self, rule_id: str) -> dict[str, Any]:
        if rule_id not in self._правила:
            raise KeyError(f"правило Власника {rule_id!r} не знайдено")
        return copy.deepcopy(self._правила[rule_id])

    def значення(self, rule_id: str) -> Any:
        return copy.deepcopy(self._правила[rule_id]["value"])

    def історія(self, rule_id: str | None = None) -> list[dict[str, Any]]:
        rows = self._історія if rule_id is None else [r for r in self._історія if r.rule_id == rule_id]
        return [r.у_словник() for r in rows]

    def для_таблиць_рушія(self) -> dict[str, dict[str, Any]]:
        """Словник `owner_rules` для передачі в `ЗібранеНебо` та `рушій.evaluate_mechanism`."""
        return copy.deepcopy(self._правила)

    def оновити_правило(
        self,
        rule_id: str,
        new_value: Any,
        *,
        said_on: str | None = None,
        source: str | None = None,
        changed_by: str = "owner",
        changed_at: str | None = None,
        notes: str | None = None,
    ) -> dict[str, Any]:
        """Оновлює запис правила Власника, дописує рядок `було → стало` і повертає ключ інвалідації.

        Повертає:
          • `changed`: bool — чи змінилося значення/метадані;
          • `invalidation_keys`: `{"rule:<rule_id>"}` (порожній, якщо нічого не змінилось);
          • `history_entry`: новий запис історії `було → стало` (або `None`, якщо значення тотожне).
        """
        if rule_id not in self._правила:
            raise KeyError(f"правило Власника {rule_id!r} не знайдено")

        поточне = self._правила[rule_id]
        старе_зн = copy.deepcopy(поточне["value"])
        стара_дата = поточне["said_on"]
        нова_дата = said_on or стара_дата
        нове_джерело = source or поточне["source"]

        if старе_зн == new_value and нова_дата == стара_дата and нове_джерело == поточне["source"]:
            return {
                "changed": False,
                "rule_id": rule_id,
                "invalidation_keys": set(),
                "history_entry": None,
            }

        нов_рев = int(поточне["revision"]) + 1
        кандидат = {
            **copy.deepcopy(поточне),
            "value": copy.deepcopy(new_value),
            "said_on": нова_дата,
            "effective_from": нова_дата if said_on else поточне["effective_from"],
            "source": нове_джерело,
            "revision": нов_рев,
        }
        if notes is not None:
            кандидат["notes"] = notes
        перевірений = перевірити_запис_правила(кандидат)
        self._правила[rule_id] = перевірений

        ts = changed_at or datetime.datetime.now(datetime.timezone.utc).isoformat()
        unit = перевірений["unit"]
        summary = (
            f"{rule_id}: було {_формат_значення(старе_зн, unit)} "
            f"→ стало {_формат_значення(new_value, unit)} (слово {нова_дата})"
        )
        запис_іст = ЗаписІсторіїПравила(
            id=len(self._історія) + 1,
            rule_id=rule_id,
            revision=нов_рев,
            value_before=старе_зн,
            value_after=copy.deepcopy(new_value),
            said_on_before=стара_дата,
            said_on_after=нова_дата,
            source_after=нове_джерело,
            changed_at=ts,
            changed_by=changed_by,
            summary_uk=summary,
        )
        self._історія.append(запис_іст)
        return {
            "changed": True,
            "rule_id": rule_id,
            "revision": нов_рев,
            "invalidation_keys": {f"rule:{rule_id}"},
            "history_entry": запис_іст.у_словник(),
        }

    def ціна_культури(
        self,
        культура: str,
        ціни_господарства: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Визначає ціну культури з повним провенансом:
          1) ціна з картки господарства (якщо подана й додатна);
          2) твердий або орієнтовний запис Власника (`ВЛ-ЦІНА-*`).
        """
        if ціни_господарства:
            raw_farm = ціни_господарства.get(культура)
            val_farm = raw_farm.get("value") if isinstance(raw_farm, dict) else raw_farm
            if isinstance(val_farm, (int, float)) and val_farm > 0:
                return {
                    "ціна_грн_т": float(val_farm),
                    "джерело_тип": "ціна_господарства",
                    "rule_id": None,
                    "орієнтовна": False,
                    "посилання": (
                        raw_farm.get("source", "ціни господарства")
                        if isinstance(raw_farm, dict)
                        else "ціни господарства"
                    ),
                }

        rid = КУЛЬТУРА_ДО_ПРАВИЛА_ЦІНИ.get(культура)
        if rid and rid in self._правила:
            rec = self._правила[rid]
            val = float(rec["value"])
            is_prov = bool(rec.get("provisional", False))
            raw_fork = rec.get("price_fork_uah_t")
            if isinstance(raw_fork, (list, tuple)) and len(raw_fork) == 2:
                fork = [float(raw_fork[0]), float(raw_fork[1])]
            else:
                pct = 0.15 if is_prov else 0.10
                fork = [round(val * (1.0 - pct), 0), round(val * (1.0 + pct), 0)]
            return {
                "ціна_грн_т": val,
                "вилка_ціни_грн_т": fork,
                # Вилку ±10 % (орієнтир ±15 %) поставлено технічно у W9 (Antigravity), не словом Власника.
                "вилка_джерело": "технічна оцінка W9 (±10 %, орієнтир ±15 %), не слово Власника",
                "джерело_тип": "правило_власника" if not is_prov else "орієнтир_довідника",
                "rule_id": rid,
                "said_on": rec["said_on"],
                "дата_актуальності": rec.get("effective_from") or rec["said_on"],
                "орієнтовна": is_prov,
                "посилання": rec["source"],
            }

        return {
            "ціна_грн_т": None,
            "джерело_тип": "відсутня",
            "rule_id": None,
            "орієнтовна": True,
            "посилання": None,
        }

    def поріг_рівноцінності_грн_га(self, виручка_грн_га: float, *, стратегічний: bool = False) -> dict[str, Any]:
        """Обчислює поріг рівноцінності варіантів за записами Власника (Р-5 від 13.12.2026)."""
        if стратегічний:
            rec = self._правила["ВЛ-РІВНОЦІННІСТЬ-СТРАТ"]
            частка = float(rec["value"])
            поріг = round(max(0.0, float(виручка_грн_га)) * частка, 2)
            return {
                "поріг_грн_га": поріг,
                "режим": "стратегічний",
                "rule_ids": ["ВЛ-РІВНОЦІННІСТЬ-СТРАТ"],
                "пояснення": f"{частка * 100:.1f} % від виручки ({поріг:.0f} грн/га)",
            }
        r_pct = self._правила["ВЛ-РІВНОЦІННІСТЬ-ТАКТ-ЧАСТКА"]
        r_min = self._правила["ВЛ-РІВНОЦІННІСТЬ-ТАКТ-МІН-ГРН"]
        частка = float(r_pct["value"])
        мін_грн = float(r_min["value"])
        поріг = round(max(мін_грн, max(0.0, float(виручка_грн_га)) * частка), 2)
        return {
            "поріг_грн_га": поріг,
            "режим": "тактичний",
            "rule_ids": ["ВЛ-РІВНОЦІННІСТЬ-ТАКТ-ЧАСТКА", "ВЛ-РІВНОЦІННІСТЬ-ТАКТ-МІН-ГРН"],
            "пояснення": f"max({частка * 100:.1f} % виручки, {мін_грн:.0f} грн/га) = {поріг:.0f} грн/га",
        }

    def розрахувати_дію_вапнування(self, сира_потреба_т_га: float | None) -> dict[str, Any]:
        """Застосовує тверді правила Власника до потреби у вапні (без розрахунку окупності!)."""
        if сира_потреба_т_га is None or сира_потреба_т_га <= 0:
            return {
                "потрібно": False,
                "сира_потреба_т_га": сира_потреба_т_га,
                "доза_першого_проходу_т_га": 0.0,
                "залишок_на_наступні_роки_т_га": 0.0,
                "вартість_першого_проходу_грн_га": 0.0,
                "окупність_рахується": False,
                "rule_ids": ["ВЛ-ВАПНО-МІН-ДОЗА", "ВЛ-ВАПНО-МАКС-ПРОХІД"],
            }
        мін_доза = float(self._правила["ВЛ-ВАПНО-МІН-ДОЗА"]["value"])
        макс_прохід = float(self._правила["ВЛ-ВАПНО-МАКС-ПРОХІД"]["value"])
        ціна_т = float(self._правила["ВЛ-ВАПНО-ЦІНА-Т"]["value"])
        внесення_га = float(self._правила["ВЛ-ВАПНО-ВНЕСЕННЯ-ГА"]["value"])

        if float(сира_потреба_т_га) < мін_доза:
            return {
                "потрібно": False,
                "сира_потреба_т_га": round(float(сира_потреба_т_га), 3),
                "доза_першого_проходу_т_га": 0.0,
                "залишок_на_наступні_роки_т_га": 0.0,
                "вартість_першого_проходу_грн_га": 0.0,
                "окупність_рахується": False,
                "причина_нуля": f"менше мінімальної дози {мін_доза} т/га (слово Власника 10.12)",
                "rule_ids": ["ВЛ-ВАПНО-МІН-ДОЗА"],
            }

        прохід_1 = round(min(float(сира_потреба_т_га), макс_прохід), 3)
        залишок = round(max(0.0, float(сира_потреба_т_га) - прохід_1), 3)
        вартість = round(прохід_1 * ціна_т + внесення_га, 2)
        return {
            "потрібно": True,
            "сира_потреба_т_га": round(float(сира_потреба_т_га), 3),
            "доза_першого_проходу_т_га": прохід_1,
            "залишок_на_наступні_роки_т_га": залишок,
            "вартість_першого_проходу_грн_га": вартість,
            "окупність_рахується": False,
            "пояснення_окупності": "Окупність вапнування не розраховується за словом Власника 30.11 [114] — лише норма книги з вартістю.",
            "rule_ids": [
                "ВЛ-ВАПНО-МІН-ДОЗА",
                "ВЛ-ВАПНО-МАКС-ПРОХІД",
                "ВЛ-ВАПНО-ЦІНА-Т",
                "ВЛ-ВАПНО-ВНЕСЕННЯ-ГА",
            ],
        }

    def правила_захисту(self) -> dict[str, Any]:
        """Повертає чинні тверді закони Власника для етапу S4 «Захист» із `brain_owner_rule` (DEC-223)."""
        raw_imi = self._правила["ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ"]["value"] if "ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ" in self._правила else []
        if isinstance(raw_imi, (list, tuple)):
            imi_markers = tuple(str(x).strip().lower() for x in raw_imi if str(x).strip())
        elif raw_imi:
            imi_markers = tuple(s.strip().lower() for s in str(raw_imi).split(",") if s.strip())
        else:
            imi_markers = ()

        raw_sdhi = self._правила["ВЛ-ЗАХИСТ-SDHI-МАКС-СЕЗОН"]["value"] if "ВЛ-ЗАХИСТ-SDHI-МАКС-СЕЗОН" in self._правила else 1
        sdhi_max = int(raw_sdhi) if isinstance(raw_sdhi, (int, float)) and not isinstance(raw_sdhi, bool) else 1

        raw_sun = self._правила["ВЛ-ЗАХИСТ-СОНЯШНИК-ҐРУНТОВИЙ"]["value"] if "ВЛ-ЗАХИСТ-СОНЯШНИК-ҐРУНТОВИЙ" in self._правила else True
        sunflower_soil_required = bool(raw_sun)

        raw_t1 = self._правила["ВЛ-ЗАХИСТ-ПШЕНИЦЯ-T1-БАЗА"]["value"] if "ВЛ-ЗАХИСТ-ПШЕНИЦЯ-T1-БАЗА" in self._правила else {}
        if isinstance(raw_t1, dict):
            t1_always_base = bool(raw_t1.get("t1_always_base", True))
            t2_normal_planned = bool(raw_t1.get("t2_normal_planned", True))
            no_prob_mult = bool(raw_t1.get("no_probability_multiply", True))
        else:
            t1_always_base = bool(raw_t1)
            t2_normal_planned = True
            no_prob_mult = True

        raw_hrac = self._правила["ВЛ-ЗАХИСТ-HRAC-ПОВТОРИ-СЕЗОН"]["value"] if "ВЛ-ЗАХИСТ-HRAC-ПОВТОРИ-СЕЗОН" in self._правила else {}
        if isinstance(raw_hrac, dict):
            hrac_moderate_from = max(1, int(raw_hrac.get("moderate_from", 2)))
            hrac_high_from = max(hrac_moderate_from + 1, int(raw_hrac.get("high_from", 3)))
        else:
            hrac_moderate_from = 2
            hrac_high_from = 3

        return {
            "заборонені_маркери": imi_markers,
            "sdhi_макс_сезон": sdhi_max,
            "соняшник_ґрунтовий_обов_язковий": sunflower_soil_required,
            "пшениця_t1_завжди_база": t1_always_base,
            "пшениця_t2_план_нормальний_рік": t2_normal_planned,
            "не_множити_на_ймовірність": no_prob_mult,
            "hrac_помірний_від": hrac_moderate_from,
            "hrac_високий_від": hrac_high_from,
            "rule_ids": [
                "ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ",
                "ВЛ-ЗАХИСТ-SDHI-МАКС-СЕЗОН",
                "ВЛ-ЗАХИСТ-СОНЯШНИК-ҐРУНТОВИЙ",
                "ВЛ-ЗАХИСТ-ПШЕНИЦЯ-T1-БАЗА",
                "ВЛ-ЗАХИСТ-HRAC-ПОВТОРИ-СЕЗОН",
            ],
        }

    def правила_обробітку(self) -> dict[str, Any]:
        """Повертає чинні тверді закони Власника для етапу S5 «Обробіток» із `brain_owner_rule` (ОБР-121, В-11, ОБР-125, DEC-145)."""
        raw_cls = self._правила["ВЛ-ОБРОБІТОК-КЛАС-ҐРУНТУ"]["value"] if "ВЛ-ОБРОБІТОК-КЛАС-ҐРУНТУ" in self._правила else {}
        cls_cfg = raw_cls if isinstance(raw_cls, dict) else {}

        raw_sub = self._правила["ВЛ-ОБРОБІТОК-РОЗПУШУВАННЯ-ДОКАЗ"]["value"] if "ВЛ-ОБРОБІТОК-РОЗПУШУВАННЯ-ДОКАЗ" in self._правила else {}
        sub_cfg = raw_sub if isinstance(raw_sub, dict) else {}
        add_cm = sub_cfg.get("add_below_layer_cm") if isinstance(sub_cfg.get("add_below_layer_cm"), (list, tuple)) and len(sub_cfg.get("add_below_layer_cm")) == 2 else [2.5, 5.0]

        raw_lime = self._правила["ВЛ-ОБРОБІТОК-ВАПНО-ЗАРОБКА-СМ"]["value"] if "ВЛ-ОБРОБІТОК-ВАПНО-ЗАРОБКА-СМ" in self._правила else {}
        lime_cfg = raw_lime if isinstance(raw_lime, dict) else {}

        raw_cost = self._правила["ВЛ-ОБРОБІТОК-ОБЛІК-РОБІТ"]["value"] if "ВЛ-ОБРОБІТОК-ОБЛІК-РОБІТ" in self._правила else {}
        cost_cfg = raw_cost if isinstance(raw_cost, dict) else {}

        return {
            "легкий_макс_глина_відс": float(cls_cfg.get("light_max_clay_pct", 15.0)),
            "легкий_макс_єко": float(cls_cfg.get("light_max_cec", 8.0)),
            "важкий_мін_глина_відс": float(cls_cfg.get("heavy_min_clay_pct", 25.0)),
            "важкий_мін_єко": float(cls_cfg.get("heavy_min_cec", 20.0)),
            "заборона_плуга_на_легкому": bool(cls_cfg.get("forbid_plow_on_light", True)),
            "вимагати_вимір_консультанта": bool(sub_cfg.get("require_consultant_measurement", True)),
            "мін_пенетрометр_мпа": float(sub_cfg.get("min_penetrometer_mpa", 2.0)),
            "мін_vess_sq": int(sub_cfg.get("min_vess_sq", 4)),
            "додати_нижче_шару_см": (float(add_cm[0]), float(add_cm[1])),
            "відхиляти_сухий_пенетрометр": bool(sub_cfg.get("reject_dry_penetrometer", True)),
            "вапно_заробка_мін_см": float(lime_cfg.get("min_cm", 10.0)),
            "вапно_заробка_макс_см": float(lime_cfg.get("max_cm", 15.0)),
            "заборона_оранки_заради_вапна": bool(lime_cfg.get("forbid_plow_for_lime", True)),
            "поза_бюджетом_за_замовчуванням": bool(cost_cfg.get("off_budget_default", False)),
            "брати_тариф_господарства": bool(cost_cfg.get("use_farm_operation_rate", True)),
            "rule_ids": [
                "ВЛ-ОБРОБІТОК-КЛАС-ҐРУНТУ",
                "ВЛ-ОБРОБІТОК-РОЗПУШУВАННЯ-ДОКАЗ",
                "ВЛ-ОБРОБІТОК-ВАПНО-ЗАРОБКА-СМ",
                "ВЛ-ОБРОБІТОК-ОБЛІК-РОБІТ",
            ],
        }

    def правила_збирання(self) -> dict[str, Any]:
        """Повертає чинні тверді закони Власника для етапу S6 «Збирання» із `brain_owner_rule`
        (включно з наявними `ВЛ-СУШІННЯ-ВЛАСНА` і `ВЛ-СУШІННЯ-ЕЛЕВАТОР`)."""
        own_dry = float(self._правила["ВЛ-СУШІННЯ-ВЛАСНА"]["value"]) if "ВЛ-СУШІННЯ-ВЛАСНА" in self._правила else 80.0
        elev_dry = float(self._правила["ВЛ-СУШІННЯ-ЕЛЕВАТОР"]["value"]) if "ВЛ-СУШІННЯ-ЕЛЕВАТОР" in self._правила else 160.0

        raw_basis = self._правила["ВЛ-ЗБИРАННЯ-БАЗИС-ВОЛОГОСТІ"]["value"] if "ВЛ-ЗБИРАННЯ-БАЗИС-ВОЛОГОСТІ" in self._правила else {}
        basis_map = {str(k).lower(): float(v) for k, v in raw_basis.items()} if isinstance(raw_basis, dict) else {
            "кукурудза": 14.0, "пшениця": 14.0, "ячмінь": 14.0, "горох": 14.0, "соняшник": 8.0, "ріпак": 8.0, "соя": 12.0,
        }

        raw_wet = self._правила["ВЛ-ЗБИРАННЯ-ВОЛОГИЙ-ҐРУНТ-ЗЕРНОВОЗ"]["value"] if "ВЛ-ЗБИРАННЯ-ВОЛОГИЙ-ҐРУНТ-ЗЕРНОВОЗ" in self._правила else {}
        wet_cfg = raw_wet if isinstance(raw_wet, dict) else {}

        raw_cost = self._правила["ВЛ-ЗБИРАННЯ-ОБЛІК-РОБІТ"]["value"] if "ВЛ-ЗБИРАННЯ-ОБЛІК-РОБІТ" in self._правила else {}
        cost_cfg = raw_cost if isinstance(raw_cost, dict) else {}

        return {
            "сушіння_власна_грн_т_п": own_dry,
            "сушіння_елеватор_грн_т_п": elev_dry,
            "базис_вологості": basis_map,
            "заборона_зерновоза_у_вологе_поле": bool(wet_cfg.get("forbid_truck_in_wet_field", True)),
            "приріст_темпу_бункера_відс": float(wet_cfg.get("chaser_bin_pace_boost_pct", 24.0)),
            "поза_бюджетом_за_замовчуванням": bool(cost_cfg.get("off_budget_default", False)),
            "брати_тариф_господарства": bool(cost_cfg.get("use_farm_operation_rate", True)),
            "очищення_грн_т_відс": float(cost_cfg.get("cleaning_uah_ton_pct", 31.0)),
            "rule_ids": [
                "ВЛ-СУШІННЯ-ВЛАСНА",
                "ВЛ-СУШІННЯ-ЕЛЕВАТОР",
                "ВЛ-ЗБИРАННЯ-БАЗИС-ВОЛОГОСТІ",
                "ВЛ-ЗБИРАННЯ-ВОЛОГИЙ-ҐРУНТ-ЗЕРНОВОЗ",
                "ВЛ-ЗБИРАННЯ-ОБЛІК-РОБІТ",
            ],
        }

    def правила_бюджету(self) -> dict[str, Any]:
        """Повертає чинні тверді закони Власника для етапу S7 «Бюджет» (`DEC-128..211`, `DEC-145`)."""
        raw_3w = self._правила["ВЛ-БЮДЖЕТ-ТРИ-ПОГОДИ"]["value"] if "ВЛ-БЮДЖЕТ-ТРИ-ПОГОДИ" in self._правила else {}
        cfg_3w = raw_3w if isinstance(raw_3w, dict) else {}
        probs = cfg_3w.get("default_probabilities") if isinstance(cfg_3w.get("default_probabilities"), dict) else {"сухий": 0.25, "нормальний": 0.50, "вологий": 0.25}

        raw_ops = self._правила["ВЛ-БЮДЖЕТ-ЗАГАЛЬНІ-І-РОБОТИ"]["value"] if "ВЛ-БЮДЖЕТ-ЗАГАЛЬНІ-І-РОБОТИ" in self._правила else {}
        cfg_ops = raw_ops if isinstance(raw_ops, dict) else {}

        return {
            "порядок_погод": tuple(cfg_3w.get("weather_order") or ("сухий", "нормальний", "вологий")),
            "ймовірності_погод": {str(k): float(v) for k, v in probs.items()},
            "не_множити_витрати_на_ймовірність": bool(cfg_3w.get("no_probability_multiply_costs", True)),
            "виключати_поля_без_контуру": bool(cfg_3w.get("exclude_fields_without_contour", True)),
            "без_назви_прибуток": bool(cfg_3w.get("no_profit_label", True)),
            "включати_роботи_й_сушіння_типово": bool(cfg_ops.get("include_ops_and_drying_default", False)),
            "загальні_лише_з_господарства": bool(cfg_ops.get("overhead_from_farm_only", True)),
            "ціни_з_пдв": bool(cfg_ops.get("vat_included", True)),
            "rule_ids": [
                "ВЛ-БЮДЖЕТ-ТРИ-ПОГОДИ",
                "ВЛ-БЮДЖЕТ-ЗАГАЛЬНІ-І-РОБОТИ",
            ],
        }
