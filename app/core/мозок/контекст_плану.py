# -*- coding: utf-8 -*-
"""Хвиля 3А (§4.1): Типізований Контракт v5 на всі 7 етапів планування, 8 стикових змінних,
шина `СигналПерегляду`, `ПланКонтекстПоля` та `КубКросКонтексту3D`.

Проєктується одразу на всі 7 етапів (`ротація`, `посів`, `живлення`, `захист`, `обробіток`, `збирання`, `бюджет`),
щоб етапи Хвилі 3Б (`обробіток`, `збирання`, `бюджет`) підключалися без зміни контракту.
"""
from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Literal

StageId = Literal["ротація", "посів", "живлення", "захист", "обробіток", "збирання", "бюджет"]
CouplingStatus = Literal["known", "partial", "unknown", "conflict", "not_implemented"]
StageStatus = Literal["ok", "partial", "blocked", "not_implemented"]
WeatherScenario = Literal["сухий", "нормальний", "вологий"]
FarmPreset = Literal["збалансований", "мінімум_ризику_в_посуху", "максимум_маржі", "оздоровлення_поля"]
SignalSeverity = Literal["блокуючий_конфлікт", "високий_ризик", "економічний_перекіс", "оптимізація"]

ВЕРСІЯ_КОНТРАКТУ_V5 = "контракт_розвязувача/5"

УСІ_ЕТАПИ_7: tuple[StageId, ...] = (
    "ротація",
    "посів",
    "живлення",
    "захист",
    "обробіток",
    "збирання",
    "бюджет",
)

ЖИВІ_ЕТАПИ_3А: tuple[StageId, ...] = ("ротація", "посів", "живлення", "захист", "обробіток", "збирання", "бюджет")
АДАПТЕРИ_3Б: tuple[StageId, ...] = ()
СЦЕНАРІЇ_ПОГОДИ_3: tuple[WeatherScenario, ...] = ("сухий", "нормальний", "вологий")

STAGE_DAG: dict[StageId, tuple[StageId, ...]] = {
    "ротація":   ("посів", "живлення", "захист", "обробіток", "збирання", "бюджет"),
    "посів":     ("живлення", "захист", "збирання", "бюджет"),
    "живлення":  ("захист", "обробіток", "бюджет"),
    "захист":    ("обробіток", "бюджет"),          # + зворотний вплив на S1(t+1) через післядію
    "обробіток": ("посів", "живлення", "захист", "бюджет"),
    "збирання":  ("бюджет",),                      # + зворотний вплив на S1(t+1) через дату звільнення поля
    "бюджет":    (),
}

КАНОНІЧНІ_СТИКИ_8: tuple[str, ...] = (
    "crop_plan",
    "canopy_and_sowing",
    "soil_moisture_profile",
    "nitrogen_and_fertility",
    "residue_and_tillage_state",
    "phytosanitary_state",
    "harvest_and_release_window",
    "operations_resources_money",
)

ВЛАСНИКИ_СТИКІВ_ЗА_ЗАМОВЧУВАННЯМ: dict[str, StageId] = {
    "crop_plan": "ротація",
    "canopy_and_sowing": "посів",
    "soil_moisture_profile": "ротація",
    "nitrogen_and_fertility": "живлення",
    "residue_and_tillage_state": "ротація",
    "phytosanitary_state": "захист",
    "harvest_and_release_window": "посів",
    "operations_resources_money": "бюджет",
}

# Зв'язок 4 стратегічних пресетів (погоджено Власником 15.12) із 3 осями Власника (слово 19.11: гроші · стабільність · потенціал)
ПРЕСЕТИ_ГОСПОДАРСТВА: dict[FarmPreset, dict[str, Any]] = {
    "максимум_маржі": {
        "назва": "Максимум маржі",
        "порядок_осей_власника": ("гроші", "стабільність", "потенціал"),
        "ваги_осей": {"гроші": 0.72, "стабільність": 0.16, "потенціал": 0.12},
    },
    "мінімум_ризику_в_посуху": {
        "назва": "Мінімум ризику в посуху",
        "порядок_осей_власника": ("стабільність", "гроші", "потенціал"),
        "ваги_осей": {"гроші": 0.14, "стабільність": 0.72, "потенціал": 0.14},
    },
    "оздоровлення_поля": {
        "назва": "Оздоровлення поля",
        "порядок_осей_власника": ("потенціал", "стабільність", "гроші"),
        "ваги_осей": {"гроші": 0.12, "стабільність": 0.16, "потенціал": 0.72},
    },
    "збалансований": {
        "назва": "Збалансований",
        "порядок_осей_власника": ("гроші", "стабільність", "потенціал"),
        "ваги_осей": {"гроші": 0.34, "стабільність": 0.33, "потенціал": 0.33},
    },
}

РЕЧЕННЯ_ЗВЯЗКУ_ПРЕСЕТІВ_І_ОСЕЙ = (
    "Усі чотири пресети задають порядок пріоритету трьох осей Власника («гроші · стабільність · потенціал», слово 19.11) "
    "на Парето-фронті недомінованих технологій: «Максимум маржі» ставить першим гроші, «Мінімум ризику в посуху» — "
    "стабільність у трьох погодах, «Оздоровлення поля» — потенціал (спадковий стан t+1..t+3: інокулюм, pH, резистентність), "
    "а «Збалансований» тримає паритет усіх трьох осей без провалу по жодній."
)


def стабільний_sha256(payload: Any, length: int = 16) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:length]


def залежні_етапи_dag(
    start_stage: StageId,
    *,
    нереалізовані_етапи: frozenset[StageId] | set[StageId] = frozenset(АДАПТЕРИ_3Б),
) -> list[StageId]:
    """Повертає впорядкований список етапів (починаючи зі `start_stage`), які прямо або транзитивно
    залежать від `start_stage` за `STAGE_DAG`. Нереалізовані адаптери оновлюють свій чесний статус,
    але не розгортають фіктивних зворотних ребер до попередніх живих етапів."""
    visited: set[StageId] = {start_stage}
    queue: list[StageId] = [start_stage]
    while queue:
        cur = queue.pop(0)
        if cur != start_stage and cur in нереалізовані_етапи:
            continue
        for nxt in STAGE_DAG.get(cur, ()):
            if nxt not in visited:
                visited.add(nxt)
                queue.append(nxt)
    return [start_stage] + [st for st in УСІ_ЕТАПИ_7 if st in visited and st != start_stage]


@dataclass(frozen=True)
class СтиковаЗмінна:
    key: str                          # Один із 8 канонічних стиків
    value: Any
    status: CouplingStatus
    owner_stage: StageId
    version: str
    provenance: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.key not in КАНОНІЧНІ_СТИКИ_8:
            raise ValueError(f"невідома стикова змінна {self.key!r}; дозволені: {КАНОНІЧНІ_СТИКИ_8}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "value": copy.deepcopy(self.value),
            "status": self.status,
            "owner_stage": self.owner_stage,
            "version": self.version,
            "provenance": list(self.provenance),
        }


@dataclass(frozen=True)
class СигналПерегляду:
    signal_id: str                    # Стабільний SHA-256 суті (не timestamp)
    severity: SignalSeverity
    emitter_stage: StageId
    target_stage: StageId             # Солвер-власник рішення, що потребує перегляду
    target_decision_ref: str          # Напр. "crop", "hybrid.fao", "sowing_date", "N_rate", "tillage.system"
    reason_human: str                 # Чітке пояснення українською
    evidence_refs: tuple[str, ...]    # Коди механізмів, записи журналу/БД, джерела
    quantified_impact: dict[str, Any] # {"risk_delta", "margin_delta_uah_ha", "days_shift", "moa_violation"}
    constraint_patch: dict[str, Any]  # Машиночитана інструкція власнику: {"exclude_crops": [...], "require_trait": ...}

    def to_dict(self) -> dict[str, Any]:
        return {
            "signal_id": self.signal_id,
            "severity": self.severity,
            "emitter_stage": self.emitter_stage,
            "target_stage": self.target_stage,
            "target_decision_ref": self.target_decision_ref,
            "reason_human": self.reason_human,
            "evidence_refs": list(self.evidence_refs),
            "quantified_impact": copy.deepcopy(self.quantified_impact),
            "constraint_patch": copy.deepcopy(self.constraint_patch),
        }


def створити_сигнал_перегляду(
    *,
    severity: SignalSeverity,
    emitter_stage: StageId,
    target_stage: StageId,
    target_decision_ref: str,
    reason_human: str,
    evidence_refs: tuple[str, ...] | list[str] = (),
    quantified_impact: dict[str, Any] | None = None,
    constraint_patch: dict[str, Any] | None = None,
) -> СигналПерегляду:
    patch = copy.deepcopy(constraint_patch or {})
    ev_tuple = tuple(str(x) for x in evidence_refs)
    sig_id = стабільний_sha256(
        {
            "emitter": emitter_stage,
            "target": target_stage,
            "ref": target_decision_ref,
            "severity": severity,
            "patch": patch,
        },
        length=16,
    )
    return СигналПерегляду(
        signal_id=sig_id,
        severity=severity,
        emitter_stage=emitter_stage,
        target_stage=target_stage,
        target_decision_ref=target_decision_ref,
        reason_human=reason_human,
        evidence_refs=ev_tuple,
        quantified_impact=copy.deepcopy(quantified_impact or {}),
        constraint_patch=patch,
    )


def початкові_стики_8() -> dict[str, СтиковаЗмінна]:
    out: dict[str, СтиковаЗмінна] = {}
    for k in КАНОНІЧНІ_СТИКИ_8:
        owner = ВЛАСНИКИ_СТИКІВ_ЗА_ЗАМОВЧУВАННЯМ[k]
        init_status: CouplingStatus = "not_implemented" if owner in АДАПТЕРИ_3Б else "unknown"
        out[k] = СтиковаЗмінна(
            key=k,
            value=None,
            status=init_status,
            owner_stage=owner,
            version="init/0",
            provenance=(),
        )
    return out


@dataclass
class ПланКонтекстПоля:
    field_id: str
    season: int
    weather_scenario: WeatherScenario = "нормальний"
    farm_preset: FarmPreset = "збалансований"
    memory_snapshot_sha: str = ""
    sky_snapshot_sha: str = ""
    stage_versions: dict[StageId, str] = field(default_factory=dict)
    stage_statuses: dict[StageId, StageStatus] = field(
        default_factory=lambda: {st: ("not_implemented" if st in АДАПТЕРИ_3Б else "partial") for st in УСІ_ЕТАПИ_7}
    )
    stage_decisions: dict[StageId, dict[str, Any]] = field(default_factory=dict)
    couplings: dict[str, СтиковаЗмінна] = field(default_factory=початкові_стики_8)
    state_over_time: dict[int, dict[str, Any]] = field(default_factory=dict)
    active_signals: list[СигналПерегляду] = field(default_factory=list)
    negotiation_log: list[dict[str, Any]] = field(default_factory=list)
    stage_outputs: dict[StageId, dict[str, Any]] = field(default_factory=dict)
    applied_patches: dict[StageId, dict[str, Any]] = field(default_factory=dict)
    analysis_packets_8: dict[str, Any] = field(default_factory=dict)
    loss_remaining_by_id: dict[str, dict[str, Any]] = field(default_factory=dict)

    def ініціалізувати_втрати_з_розбору(self, пакети_8: dict[str, Any] | None) -> None:
        """Ініціалізує поіменний залишок втрат поля (`loss_remaining_by_id`) з 8 пакетів розбору."""
        if not пакети_8:
            return
        self.analysis_packets_8 = copy.deepcopy(пакети_8)
        self.loss_remaining_by_id = {}
        for item in (пакети_8.get("втрати_поіменно") or []):
            lid = str(item.get("loss_id") or "")
            if not lid:
                continue
            val = item.get("грн_га")
            self.loss_remaining_by_id[lid] = {
                **copy.deepcopy(item),
                "початково_грн_га": float(val) if isinstance(val, (int, float)) else None,
                "залишок_грн_га": float(val) if isinstance(val, (int, float)) else None,
                "закрито_грн_га": 0.0,
                "закрито_етапом": None,
                "пояснення_закриття": "",
            }

    def зафіксувати_закриття_втрати(
        self,
        loss_id: str,
        *,
        етап: StageId,
        знято_грн_га: float | None = None,
        опис: str = "",
    ) -> dict[str, Any] | None:
        """Фіксує зняття втрати етапом планування без подвійного рахунку між кроками."""
        rec = self.loss_remaining_by_id.get(loss_id)
        if not rec:
            return None
        prev_owner = rec.get("закрито_етапом")
        if prev_owner and prev_owner != етап:
            return {
                "loss_id": loss_id,
                "назва": rec.get("назва"),
                "додатково_грн_га": 0.0,
                "статус": f"закрито {prev_owner} — 0 грн додатково",
                "вилка_грн_га": rec.get("вилка_грн_га"),
                "упевненість": rec.get("упевненість"),
                "окупність_рахується": rec.get("окупність_рахується", True),
            }
        rem = rec.get("залишок_грн_га")
        if rem is None:
            taken = 0.0
        else:
            req = float(rem) if знято_грн_га is None else float(знято_грн_га)
            taken = round(max(0.0, min(float(rem), req)), 0)
            rec["залишок_грн_га"] = round(max(0.0, float(rem) - taken), 0)
            rec["закрито_грн_га"] = round(float(rec.get("закрито_грн_га") or 0.0) + taken, 0)
        rec["закрито_етапом"] = етап
        rec["пояснення_закриття"] = опис or f"Знято на етапі «{етап}»"
        return {
            "loss_id": loss_id,
            "назва": rec.get("назва"),
            "додатково_грн_га": taken,
            "статус": rec["пояснення_закриття"],
            "вилка_грн_га": rec.get("вилка_грн_га"),
            "упевненість": rec.get("упевненість"),
            "окупність_рахується": rec.get("окупність_рахується", True),
        }

    def зведення_закриття_для_етапу(
        self,
        етап: StageId,
        попередні_мітки: tuple[str, ...] = ("ротація",),
    ) -> dict[str, Any]:
        """Повертає неадитивний підсумок «Закрито втрат поля» для етапу + перелік вже знятих угорі."""
        total_raw = sum(
            float(r["початково_грн_га"])
            for r in self.loss_remaining_by_id.values()
            if isinstance(r.get("початково_грн_га"), (int, float))
        )
        closed_here = 0.0
        lo_sum, hi_sum = 0.0, 0.0
        has_fork = False
        деталі: list[dict[str, Any]] = []
        confs: list[str] = []
        for lid, r in self.loss_remaining_by_id.items():
            owner = r.get("закрито_етапом")
            if owner == етап:
                val = float(r.get("закрито_грн_га") or 0.0)
                closed_here += val
                fork = r.get("вилка_грн_га")
                if isinstance(fork, (list, tuple)) and len(fork) == 2:
                    lo_sum += float(fork[0] or 0.0)
                    hi_sum += float(fork[1] or 0.0)
                    has_fork = True
                else:
                    lo_sum += val
                    hi_sum += val
                if r.get("упевненість"):
                    confs.append(str(r["упевненість"]))
                деталі.append({
                    "loss_id": lid,
                    "назва": r.get("назва"),
                    "знято_грн_га": val,
                    "вилка_грн_га": fork,
                    "упевненість": r.get("упевненість"),
                    "статус": r.get("пояснення_закриття") or f"знято ({етап})",
                    "окупність_рахується": r.get("окупність_рахується", True),
                })
            elif owner in попередні_мітки and owner != етап:
                # Анти-подвійний рахунок: видно на наступних кроках як вже зняте нагорі з 0 грн додатково
                деталі.append({
                    "loss_id": lid,
                    "назва": r.get("назва"),
                    "знято_грн_га": 0.0,
                    "статус": (
                        "закрито ротацією — 0 грн додатково"
                        if owner == "ротація"
                        else f"закрито етапом «{owner}» — 0 грн додатково"
                    ),
                    "упевненість": r.get("упевненість"),
                    "окупність_рахується": r.get("окупність_рахується", True),
                })
        return {
            "етап": етап,
            "закрито_грн_га": round(closed_here, 0) if self.loss_remaining_by_id else None,
            "усього_втрат_поля_грн_га": round(total_raw, 0) if self.loss_remaining_by_id else None,
            "вилка_грн_га": [round(lo_sum, 0), round(hi_sum, 0)] if (has_fork or closed_here > 0) else None,
            "упевненість": confs[0] if confs else ("середня" if closed_here > 0 else "немає даних"),
            "деталі": деталі,
            "неадитивно_з_грошима_кроку": True,
        }

    def опублікувати_стик(
        self,
        key: str,
        value: Any,
        *,
        status: CouplingStatus,
        owner_stage: StageId,
        version: str,
        provenance: tuple[str, ...] | list[str] = (),
    ) -> СтиковаЗмінна:
        var = СтиковаЗмінна(
            key=key,
            value=copy.deepcopy(value),
            status=status,
            owner_stage=owner_stage,
            version=version,
            provenance=tuple(str(p) for p in provenance),
        )
        self.couplings[key] = var
        return var

    def прочитати_стик(self, key: str) -> СтиковаЗмінна:
        if key not in self.couplings:
            raise KeyError(f"невідомий стик {key!r}")
        return self.couplings[key]

    def відбиток_стану_sha256(self) -> str:
        """Анти-циклічний SHA-256 відбиток рішень етапів та застосованих патчів."""
        return стабільний_sha256(
            {
                "field_id": self.field_id,
                "season": self.season,
                "wx": self.weather_scenario,
                "decisions": self.stage_decisions,
                "patches": self.applied_patches,
            },
            length=24,
        )

    def клонувати(self) -> ПланКонтекстПоля:
        return copy.deepcopy(self)

    @staticmethod
    def _компактний_вихід_етапу(out: Any) -> dict[str, Any]:
        if not isinstance(out, dict):
            return {}
        vars_raw = [v for v in (out.get("варіанти") or []) if isinstance(v, dict)][:3]
        compact_vars = []
        for v in vars_raw:
            compact_vars.append({
                "ід": v.get("ід"),
                "назва": v.get("назва"),
                "стан": v.get("стан"),
                "гроші": copy.deepcopy(v.get("гроші")),
                "рішення_етапу": copy.deepcopy(v.get("рішення_етапу")),
                "радар_ризиків": copy.deepcopy(v.get("радар_ризиків")),
                "радар_цінності": copy.deepcopy(v.get("радар_цінності")),
                "сигнали_перегляду": [
                    s.to_dict() if hasattr(s, "to_dict") else copy.deepcopy(s)
                    for s in (v.get("сигнали_перегляду") or [])
                ],
                "що_зібрати": copy.deepcopy(v.get("що_зібрати") or []),
            })
        return {
            "profile": out.get("profile"),
            "ворота": copy.deepcopy(out.get("ворота")),
            "статус": out.get("статус"),
            "закриття_втрат_поля": copy.deepcopy(out.get("закриття_втрат_поля")),
            "варіанти": compact_vars,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "field_id": self.field_id,
            "season": self.season,
            "weather_scenario": self.weather_scenario,
            "farm_preset": self.farm_preset,
            "memory_snapshot_sha": self.memory_snapshot_sha,
            "sky_snapshot_sha": self.sky_snapshot_sha,
            "state_hash_sha256": self.відбиток_стану_sha256(),
            "stage_versions": dict(self.stage_versions),
            "stage_statuses": dict(self.stage_statuses),
            "stage_decisions": copy.deepcopy(self.stage_decisions),
            "stage_outputs": {str(st): self._компактний_вихід_етапу(out) for st, out in self.stage_outputs.items()},
            "couplings": {k: v.to_dict() for k, v in self.couplings.items()},
            "state_over_time": copy.deepcopy(self.state_over_time),
            "active_signals": [s.to_dict() for s in self.active_signals],
            "negotiation_log": copy.deepcopy(self.negotiation_log),
            "applied_patches": copy.deepcopy(self.applied_patches),
            "analysis_packets_8": copy.deepcopy(self.analysis_packets_8),
            "loss_remaining_by_id": copy.deepcopy(self.loss_remaining_by_id),
        }


@dataclass
class КубКросКонтексту3D:
    """Тривимірний зріз поля `M(X, Y, Z)` по 3 погодних сценаріях (`сухий`, `нормальний`, `вологий`)."""
    field_id: str
    field_name: str
    target_season: int
    farm_preset: FarmPreset
    by_weather: dict[WeatherScenario, ПланКонтекстПоля] = field(default_factory=dict)
    pareto_packages: list[dict[str, Any]] = field(default_factory=list)
    dominated_packages: list[dict[str, Any]] = field(default_factory=list)
    gated_out_packages: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "field_id": self.field_id,
            "field_name": self.field_name,
            "target_season": self.target_season,
            "farm_preset": self.farm_preset,
            "owner_axes_link": РЕЧЕННЯ_ЗВЯЗКУ_ПРЕСЕТІВ_І_ОСЕЙ,
            "by_weather": {wx: ctx.to_dict() for wx, ctx in self.by_weather.items()},
            "pareto_packages": copy.deepcopy(self.pareto_packages),
            "dominated_packages": copy.deepcopy(self.dominated_packages),
            "gated_out_packages": copy.deepcopy(self.gated_out_packages),
        }
