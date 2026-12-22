# -*- coding: utf-8 -*-
"""Хвиля 3А (§4.3): Оркестратор `МенеджерПланування` крос-солверного пайплайна `S1..S7`,
шина `СигналПерегляду`, селективний DAG-перерахунок (`max_rounds = 3` + SHA-256 анти-цикл),
подвійні радари та 4-рівнева Парето-оптимізація за пресетом господарства (`гроші · стабільність · потенціал`).
"""
from __future__ import annotations

import copy
from typing import Any

from app.core import контракт_розвязувача as КР
from app.core.мозок import бюджет_варіанти as БВар
from app.core.мозок import живлення_варіанти as ЖВар
from app.core.мозок import захист_варіанти as ЗВар
from app.core.мозок import збирання_варіанти as ЗбВар
from app.core.мозок import контекст_плану as КП
from app.core.мозок import небо_ротації as НР
from app.core.мозок import обробіток_варіанти as ОВар
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import портфель_мілп as ПМілп
from app.core.мозок import посів_варіанти as ПВар
from app.core.мозок import правила_власника as ПВ
from app.core.мозок import радари_етапів as РЕ
from app.core.мозок import розвязувач_база as РБ
from app.core.мозок import ротація_варіанти as РВар

ВЕРСІЯ_МЕНЕДЖЕРА = "менеджер_планування/1.0-v5"

_ВАГА_ВАЖЛИВОСТІ_СИГНАЛУ: dict[str, int] = {
    "блокуючий_конфлікт": 4,
    "високий_ризик": 3,
    "економічний_перекіс": 2,
    "оптимізація": 1,
}


def типові_солвери_7() -> dict[КП.StageId, РБ.БазовийРозвязувач]:
    """Реєстр усіх 7 живих солверів (`S1..S7`: ротація → посів → живлення → захист → обробіток → збирання → бюджет)."""
    return {
        "ротація": РВар.РотаціяРозвязувач(),
        "посів": ПВар.ПосівРозвязувач(),
        "живлення": ЖВар.ЖивленняРозвязувач(),
        "захист": ЗВар.ЗахистРозвязувач(),
        "обробіток": ОВар.ОбробітокРозвязувач(),
        "збирання": ЗбВар.ЗбиранняРозвязувач(),
        "бюджет": БВар.БюджетРозвязувач(),
    }


def чи_домінує_парето(пакет_a: dict[str, Any], пакет_b: dict[str, Any], eps: float = 1e-4) -> bool:
    """Перевіряє, чи пакет технології `A` Парето-домінує пакет `B` у просторі осей Власника
    (`гроші` ↑ лише коли обидва пакети мають повні ціни!, `стабільність` ↑, `потенціал` t+3 ↑,
    середній ризик ↓, кількість відкритих сигналів перегляду ↓)."""
    oa = пакет_a["осі_власника_3"]
    ob = пакет_b["осі_власника_3"]
    both_money_complete = bool(пакет_a.get("гроші_повні", True) and пакет_b.get("гроші_повні", True))
    vec_a_list: list[float] = []
    vec_b_list: list[float] = []
    if both_money_complete:
        vec_a_list.append(float(oa["гроші"]))
        vec_b_list.append(float(ob["гроші"]))
    vec_a_list.extend([
        float(oa["стабільність"]),
        float(oa["потенціал"]),
        -float(пакет_a.get("середній_ризик_3_погод", пакет_a["пік_ризику_3_погод"])),
        -float(пакет_a.get("кількість_відкритих_сигналів", len(пакет_a.get("активні_сигнали") or []))),
    ])
    vec_b_list.extend([
        float(ob["стабільність"]),
        float(ob["потенціал"]),
        -float(пакет_b.get("середній_ризик_3_погод", пакет_b["пік_ризику_3_погод"])),
        -float(пакет_b.get("кількість_відкритих_сигналів", len(пакет_b.get("активні_сигнали") or []))),
    ])
    не_гірший = all(a >= b - eps for a, b in zip(vec_a_list, vec_b_list))
    строго_кращий = any(a > b + eps for a, b in zip(vec_a_list, vec_b_list))
    return bool(не_гірший and строго_кращий)


def _пояснити_чому_відсіяно(кращий: dict[str, Any], гірший: dict[str, Any]) -> str:
    oa = кращий["осі_власника_3"]
    ob = гірший["осі_власника_3"]
    both_money = bool(кращий.get("гроші_повні", True) and гірший.get("гроші_повні", True))
    переваги: list[str] = []
    if both_money and float(oa["гроші"]) > float(ob["гроші"]) + 1e-4:
        переваги.append(f"гроші {oa['гроші']:.3f} > {ob['гроші']:.3f}")
    if float(oa["стабільність"]) > float(ob["стабільність"]) + 1e-4:
        переваги.append(f"стабільність {oa['стабільність']:.3f} > {ob['стабільність']:.3f}")
    if float(oa["потенціал"]) > float(ob["потенціал"]) + 1e-4:
        переваги.append(f"потенціал {oa['потенціал']:.3f} > {ob['потенціал']:.3f}")
    ra = float(кращий.get("середній_ризик_3_погод", кращий["пік_ризику_3_погод"]))
    rb = float(гірший.get("середній_ризик_3_погод", гірший["пік_ризику_3_погод"]))
    if ra < rb - 1e-4:
        переваги.append(f"середній ризик {ra:.3f} < {rb:.3f}")
    sa = int(кращий.get("кількість_відкритих_сигналів", len(кращий.get("активні_сигнали") or [])))
    sb = int(гірший.get("кількість_відкритих_сигналів", len(гірший.get("активні_сигнали") or [])))
    if sa < sb:
        переваги.append(f"закриває сигнали ({sa} < {sb})")
    note_no_money = "" if both_money else " (вісь «гроші» не враховувалась через неповні ціни)"
    return (
        f"Відсіяно пакетом «{кращий.get('назва_пакета') or кращий.get('ід_пакета')}»: "
        + (", ".join(переваги) if переваги else "не гірший за всіма осями")
        + note_no_money
    )


def перевірити_суперечності_пакета(
    by_wx: dict[КП.WeatherScenario, КП.ПланКонтекстПоля],
    selected_pkg: dict[str, Any] | None,
    memory: ПМ.FieldMemoryView,
) -> list[dict[str, Any]]:
    """Детермінована самоперевірка пакета S1..S7 без ШІ (K1–K5, перенесені з крос-аудиту)."""
    import datetime as _dt
    findings: list[dict[str, Any]] = []
    ctx_n = by_wx.get("нормальний")
    if ctx_n is None:
        return findings

    # K1: Відкриті сигнали перегляду (напр., фузаріоз без стійкого сорту)
    open_sigs = list(ctx_n.active_signals or [])
    if open_sigs:
        findings.append({
            "код": "K1_OPEN_SIGNAL",
            "рівень": "високий",
            "питання": f"Лишились незакритими {len(open_sigs)} сигнал(ів) перегляду між кроками: {open_sigs[0].reason_human}",
            "де": f"{open_sigs[0].emitter_stage} → {open_sigs[0].target_stage}",
        })

    # K2: Післядія або історія НЕ_ВІДОМО, але є активна культура плану
    phyto_val = (ctx_n.couplings.get("phytosanitary_state").value if ctx_n.couplings.get("phytosanitary_state") else None) or {}
    crop_t = ((ctx_n.couplings.get("crop_plan").value if ctx_n.couplings.get("crop_plan") else None) or {}).get("crop_t")
    if crop_t and (phyto_val.get("carryover_verdict") == "НЕ_ВІДОМО" or not memory.crop_history):
        findings.append({
            "код": "K2_UNKNOWN_GATE_WITH_ACTION",
            "рівень": "помірний",
            "питання": f"Для «{crop_t}» відсутня історія попередників або післядія гербіцидів (НЕ_ВІДОМО) — потрібна перевірка журналу ЗЗР.",
            "де": "ротація → захист",
        })

    # K3: Сценарії погоди не відрізняються (ризик посухи/вологи не передався у збирання чи бюджет)
    if all(w in by_wx for w in ("сухий", "нормальний", "вологий")):
        y_vals = []
        h_dates = []
        for w in ("сухий", "нормальний", "вологий"):
            b_vs = (by_wx[w].stage_outputs.get("бюджет") or {}).get("варіанти") or []
            b_w = ((b_vs[0].get("рішення_етапу") if b_vs else None) or {}).get("три_погоди", {}).get(w) or {}
            if b_w.get("урожай_т_га") is not None:
                y_vals.append(b_w.get("урожай_т_га"))
            h_vs = (by_wx[w].stage_outputs.get("збирання") or {}).get("варіанти") or []
            h_d = ((h_vs[0].get("рішення_етапу") if h_vs else None) or {}).get("старт_збирання_дата")
            if h_d:
                h_dates.append(h_d)
        if (len(y_vals) == 3 and len(set(y_vals)) == 1) or (len(h_dates) == 3 and len(set(h_dates)) == 1):
            findings.append({
                "код": "K3_WEATHER_INSENSITIVE",
                "рівень": "помірний",
                "питання": "Сценарії «сухий / нормальний / вологий» дають однакову дату збирання або врожай — ризик погоди не передався між кроками.",
                "де": "погода → збирання / бюджет",
            })

    # K4: Рекомендована дата сівби вже минула відносно ефективної дати «сьогодні»
    from app.core.мозок import календар_вікон as _КВ
    ref_date = _КВ.ефективна_дата_сьогодні(getattr(memory, "as_of_date", None)).isoformat()
    sow_vs = (ctx_n.stage_outputs.get("посів") or {}).get("варіанти") or []
    sow_date = str(((sow_vs[0].get("рішення_етапу") if sow_vs else None) or {}).get("дата_сівби") or "")[:10]
    if len(sow_date) == 10 and sow_date[4] == "-" and len(ref_date) == 10 and sow_date < ref_date:
        findings.append({
            "код": "K4_PAST_SOWING_DATE",
            "рівень": "високий",
            "питання": f"Рекомендована дата сівби ({sow_date}) вже минула станом на {ref_date} — уточніть факт осінньої сівби або перегляньте культуру.",
            "де": "посів",
        })

    # K5: Відсутні прямі ціни матеріалів блокують маржу та стрес-тест
    b_vs_n = (ctx_n.stage_outputs.get("бюджет") or {}).get("варіанти") or []
    miss_p = ((b_vs_n[0].get("рішення_етапу") if b_vs_n else None) or {}).get("відсутні_ціни") or []
    if miss_p:
        findings.append({
            "код": "K5_MISSING_PRICES",
            "рівень": "помірний",
            "питання": f"Бракує цін ({', '.join(str(x) for x in miss_p)}) — різниця, стрес-тест і касовий календар не пораховані.",
            "де": "бюджет",
        })

    return findings


def побудувати_чекліст_узгодженості(
    findings: list[dict[str, Any]],
    *,
    memory: ПМ.FieldMemoryView | None = None,
) -> dict[str, Any]:
    """Збирає 5-пунктовий чекліст узгодженості плану простою господарською мовою (без ШІ)."""
    by_code: dict[str, dict[str, Any]] = {}
    for f in (findings or []):
        if isinstance(f, dict) and f.get("код"):
            by_code[str(f["код"])] = f

    def _clean_reason(raw_text: str) -> str:
        t = str(raw_text or "").strip()
        for bad_from, good_to in (
            ("сигналів перегляду", "неузгоджень"),
            ("сигнал(ів) перегляду", "неузгоджень"),
            ("сигнал перегляду", "неузгодження"),
            ("сигналів", "неузгоджень"),
            ("сигнал", "зауваження"),
            ("НЕ_ВІДОМО", "немає даних"),
            ("стрес-тест", "перевірку бюджету на міцність"),
        ):
            t = t.replace(bad_from, good_to)
        return t

    spec = [
        (
            "узгодження_кроків",
            "K1_OPEN_SIGNAL",
            "Збіг усіх кроків технології",
            "Усі кроки від вибору культури до збирання узгоджені між собою.",
            "Є неузгодження між сусідніми кроками плану — варто переглянути обрану технологію перед затвердженням.",
            ["rotation", "sowing", "nutrition", "protection", "tillage", "harvest"],
        ),
        (
            "попередник_і_захист",
            "K2_UNKNOWN_GATE_WITH_ACTION",
            "Попередники та післядія засобів захисту",
            "Історія попередників і обмеження післядії перевірені.",
            "Бракує історії попередників або записів про внесені гербіциди — перевірте журнал робіт по полю перед сівбою.",
            ["rotation", "protection"],
        ),
        (
            "стійкість_до_погоди",
            "K3_WEATHER_INSENSITIVE",
            "Перевірка на посуху й вологу",
            "Посушливий, звичайний і вологий роки по-різному відображаються у строках та врожайності.",
            "Посуха й волога зараз дають однаковий результат — перевірте врожайність і строки збирання по полю.",
            ["harvest", "budget"],
        ),
        (
            "строки_сівби",
            "K4_PAST_SOWING_DATE",
            "Актуальність строків сівби",
            "Запланована сівба відповідає поточній даті.",
            "Рекомендована дата сівби вже минула — уточніть, чи посіяно культуру восени, або перегляньте вибір.",
            ["sowing"],
        ),
        (
            "ціни_і_гроші",
            "K5_MISSING_PRICES",
            "Повнота цін для бюджету",
            "Наявні ціни дозволяють порахувати витрати й грошову різницю.",
            "Бракує частини цін — грошова різниця й перевірка бюджету на міцність пораховані не повністю.",
            ["budget"],
        ),
    ]

    items: list[dict[str, Any]] = []
    passed = 0
    warn_cnt = 0
    crit_cnt = 0
    for item_id, code, title, ok_msg, default_issue_msg, stages in spec:
        hit = by_code.get(code)
        if hit is None:
            passed += 1
            items.append({
                "ід": item_id,
                "код": code,
                "назва": title,
                "статус": "ок",
                "рівень": "норма",
                "пояснення": ok_msg,
                "етапи": stages,
            })
        else:
            lvl = str(hit.get("рівень") or "помірний")
            if lvl not in ("високий", "помірний"):
                lvl = "помірний"
            warn_cnt += 1
            if lvl == "високий":
                crit_cnt += 1
            msg = _clean_reason(hit.get("питання") or "") or default_issue_msg
            if item_id == "узгодження_кроків" and "неузгоджень" not in msg.lower() and "перевір" not in msg.lower():
                msg = f"{default_issue_msg} {msg}"
            items.append({
                "ід": item_id,
                "код": code,
                "назва": title,
                "статус": "увага",
                "рівень": lvl,
                "пояснення": msg,
                "етапи": stages,
            })

    overall = "критично" if crit_cnt > 0 else ("попередж" if warn_cnt > 0 else "ок")
    return {
        "перевірено_всього": len(items),
        "пройдено": passed,
        "зауважень": warn_cnt,
        "критичних": crit_cnt,
        "стан": overall,
        "пункти": items,
    }


def відфільтрувати_та_ранжувати_парето(
    пакети: list[dict[str, Any]],
    farm_preset: КП.FarmPreset = "збалансований",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Виконує 4-рівневий Парето-відбір (§4.3 Постанови):
      Рівень 0: Тверді ворота (`blocked` / `НЕПРИДАТНО` -> у `відсіяні_воротами`, видимі з поясненням).
      Рівень 1–2: Парето-фронт недомінованих цілісних технологій `S1..S4` у 3 погодах + t+3.
      Рівень 3: Ранжування за `farm_preset` у просторі `гроші · стабільність · потенціал`.
    """
    допустимі: list[dict[str, Any]] = []
    відсіяні_воротами: list[dict[str, Any]] = []

    for p in пакети:
        if p.get("заблоковано_воротами"):
            відсіяні_воротами.append(p)
        else:
            допустимі.append(p)

    недоміновані: list[dict[str, Any]] = []
    доміновані: list[dict[str, Any]] = []

    for i, cand in enumerate(допустимі):
        dom_by: str | None = None
        dom_obj: dict[str, Any] | None = None
        for j, other in enumerate(допустимі):
            if i == j:
                continue
            if чи_домінує_парето(other, cand):
                dom_by = str(other["ід_пакета"])
                dom_obj = other
                break
        if dom_by:
            cand_copy = copy.deepcopy(cand)
            cand_copy["ким_доміновано"] = dom_by
            cand_copy["чому_відсіяно"] = _пояснити_чому_відсіяно(dom_obj, cand) if dom_obj else ""
            доміновані.append(cand_copy)
        else:
            недоміновані.append(copy.deepcopy(cand))

    пр_інфо = КП.ПРЕСЕТИ_ГОСПОДАРСТВА.get(farm_preset) or КП.ПРЕСЕТИ_ГОСПОДАРСТВА["збалансований"]
    ваги = пр_інфо["ваги_осей"]
    порядок = пр_інфо["порядок_осей_власника"]

    def _бал_пресета(p: dict[str, Any]) -> tuple[float, float, float, float]:
        о3 = p["осі_власника_3"]
        g = float(о3["гроші"])
        s = float(о3["стабільність"])
        pot = float(о3["потенціал"])
        penalty_collapse = 0.12 if (farm_preset == "збалансований" and min(g, s, pot) < 0.35) else 0.0
        weighted = round(ваги["гроші"] * g + ваги["стабільність"] * s + ваги["потенціал"] * pot - penalty_collapse, 4)
        p["бал_пресета"] = weighted
        p["пресет"] = farm_preset
        return (
            weighted,
            float(о3[порядок[0]]),
            float(о3[порядок[1]]),
            float(о3[порядок[2]]),
        )

    недоміновані.sort(key=_бал_пресета, reverse=True)
    return недоміновані, доміновані, відсіяні_воротами


class МенеджерПланування:
    """Оркестратор крос-солверного пайплайна `S1..S7` із селективним DAG-перерахунком та Парето-оптимізацією."""

    _ЗАРЕЗЕРВОВАНІ_КЛЮЧІ_ВИКОНАННЯ: frozenset[str] = frozenset({
        "cross_ctx",
        "target_season",
        "сценарій_погоди",
        "реєстр_правил",
        "розбір_поля",
    })

    def __init__(
        self,
        *,
        override_solvers: dict[КП.StageId, РБ.БазовийРозвязувач] | None = None,
        max_rounds: int = 3,
        реєстр_правил: ПВ.РеєстрПравилВласника | None = None,
        extra_kwargs: dict[str, Any] | None = None,
    ) -> None:
        self.solvers = типові_солвери_7()
        if override_solvers:
            self.solvers.update(override_solvers)
        self.max_rounds = max(1, min(int(max_rounds), 3))
        self.реєстр_правил = реєстр_правил
        raw_ex = extra_kwargs if isinstance(extra_kwargs, dict) else {}
        self._розбір_поля_зовнішній: dict[str, Any] | None = (
            raw_ex.get("розбір_поля") if isinstance(raw_ex.get("розбір_поля"), dict) else None
        )
        # Прокидаємо ресурси, техніку, тарифи робіт і загальні витрати господарства у всі 7 солверів S1..S7 (W0 Г1)
        self.extra_kwargs: dict[str, Any] = {
            k: v for k, v in raw_ex.items() if k not in self._ЗАРЕЗЕРВОВАНІ_КЛЮЧІ_ВИКОНАННЯ
        }

    def _додаткові_параметри_виконання(self) -> dict[str, Any]:
        out = dict(self.extra_kwargs)
        if self.реєстр_правил is not None:
            out["реєстр_правил"] = self.реєстр_правил
        return out

    def _отримати_пакети_8(
        self,
        memory: ПМ.FieldMemoryView,
        *,
        analysis_packets_8: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if isinstance(analysis_packets_8, dict) and analysis_packets_8:
            return analysis_packets_8
        if isinstance(self.extra_kwargs.get("analysis_packets_8"), dict) and self.extra_kwargs["analysis_packets_8"]:
            return self.extra_kwargs["analysis_packets_8"]
        if isinstance(self._розбір_поля_зовнішній, dict):
            p8 = (self._розбір_поля_зовнішній.get("page") or {}).get("пакети_планування_8") or self._розбір_поля_зовнішній.get("пакети_планування_8")
            if isinstance(p8, dict) and p8:
                return p8
        if memory.season and (memory.yield_history or memory.soil_zones or memory.crop_history):
            try:
                from app.core.мозок import розбір as РЗ
                res = РЗ.розібрати_сезон_поля(memory, реєстр_правил=self.реєстр_правил)
                return ((res.get("page") or {}).get("пакети_планування_8") or {})
            except Exception:
                return {}
        return {}

    def _нереалізовані_етапи(self) -> frozenset[КП.StageId]:
        return frozenset(
            st for st, slv in self.solvers.items() if isinstance(slv, РБ.НеРеалізованийАдаптерЕтапу)
        )

    def _збирати_активні_сигнали(self, ctx: КП.ПланКонтекстПоля) -> list[КП.СигналПерегляду]:
        сигнали: list[КП.СигналПерегляду] = []
        seen_ids: set[str] = set()
        for st in КП.УСІ_ЕТАПИ_7:
            out = ctx.stage_outputs.get(st) or {}
            for s in out.get("сигнали_перегляду") or []:
                if isinstance(s, КП.СигналПерегляду) and s.signal_id not in seen_ids:
                    seen_ids.add(s.signal_id)
                    сигнали.append(s)
        сигнали.sort(key=lambda s: (-_ВАГА_ВАЖЛИВОСТІ_СИГНАЛУ.get(s.severity, 0), КП.УСІ_ЕТАПИ_7.index(s.target_stage)))
        ctx.active_signals = сигнали
        return сигнали

    def прогнати_сценарій_поля(
        self,
        memory: ПМ.FieldMemoryView,
        *,
        target_season: int | None = None,
        weather_scenario: КП.WeatherScenario = "нормальний",
        farm_preset: КП.FarmPreset = "збалансований",
        initial_patches: dict[КП.StageId, dict[str, Any]] | None = None,
        snapshot_sha256: str = "",
    ) -> dict[str, Any]:
        """Виконує початковий прогін `S1..S7`, маршрутизацію `СигналПерегляду` з генерацією 2–3 альтернатив
        у солвері-власнику та селективним перерахунком підграфа `STAGE_DAG` (до `max_rounds = 3`)."""
        рік_плану = int(target_season or (int(memory.season) + 1))
        небо_sha = str(НР.завантажити_небо().get("sky_snapshot_sha") or "")
        mem_sha = snapshot_sha256 or КП.стабільний_sha256({"fid": memory.field_id, "rev": memory.memory_revision, "hist": memory.crop_history})

        ctx_base = КП.ПланКонтекстПоля(
            field_id=memory.field_id,
            season=рік_плану,
            weather_scenario=weather_scenario,
            farm_preset=farm_preset,
            memory_snapshot_sha=mem_sha,
            sky_snapshot_sha=небо_sha,
            applied_patches=copy.deepcopy(initial_patches or {}),
        )
        пакети_8 = self._отримати_пакети_8(memory, analysis_packets_8=None)
        ctx_base.ініціалізувати_втрати_з_розбору(пакети_8)

        дод_кв = self._додаткові_параметри_виконання()
        лічильник_запусків_база: dict[КП.StageId, int] = {st: 0 for st in КП.УСІ_ЕТАПИ_7}
        for st in КП.УСІ_ЕТАПИ_7:
            self.solvers[st].виконати(memory, cross_ctx=ctx_base, target_season=рік_плану, сценарій_погоди=weather_scenario, **дод_кв)
            лічильник_запусків_база[st] += 1

        self._збирати_активні_сигнали(ctx_base)
        гілки_результати: list[tuple[КП.ПланКонтекстПоля, dict[КП.StageId, int], str]] = [
            (ctx_base, dict(лічильник_запусків_база), "базова_гілка")
        ]

        # Раунди узгодження за шиною СигналПерегляду (max_rounds <= 3 + SHA-256 анти-цикл)
        нереал = self._нереалізовані_етапи()
        фронт_гілок: list[tuple[КП.ПланКонтекстПоля, dict[КП.StageId, int], set[str]]] = [
            (ctx_base, dict(лічильник_запусків_база), {ctx_base.відбиток_стану_sha256()})
        ]

        for round_idx in range(1, self.max_rounds + 1):
            наступний_фронт: list[tuple[КП.ПланКонтекстПоля, dict[КП.StageId, int], set[str]]] = []
            for cur_ctx, cur_counts, seen_hashes in фронт_гілок:
                сигнали = self._збирати_активні_сигнали(cur_ctx)
                обраний_сигнал: КП.СигналПерегляду | None = None
                for sig in сигнали:
                    if sig.target_stage in нереал:
                        cur_ctx.negotiation_log.append({
                            "раунд": round_idx,
                            "signal_id": sig.signal_id,
                            "emitter": sig.emitter_stage,
                            "target": sig.target_stage,
                            "статус": "відкладено_до_3Б_не_реалізовано",
                            "причина": sig.reason_human,
                        })
                        continue
                    обраний_сигнал = sig
                    break

                if обраний_сигнал is None:
                    continue

                owner_solver = self.solvers[обраний_сигнал.target_stage]
                альтернативи = owner_solver.запропонувати_альтернативи_за_сигналом(memory, cur_ctx, обраний_сигнал)[:3]
                if not альтернативи:
                    cur_ctx.negotiation_log.append({
                        "раунд": round_idx,
                        "signal_id": обраний_сигнал.signal_id,
                        "emitter": обраний_сигнал.emitter_stage,
                        "target": обраний_сигнал.target_stage,
                        "статус": "немає_альтернатив",
                    })
                    continue

                підграф = КП.залежні_етапи_dag(обраний_сигнал.target_stage, нереалізовані_етапи=нереал)
                пропущені_етапи = [st for st in КП.УСІ_ЕТАПИ_7 if st not in підграф]

                for alt in альтернативи:
                    branch_ctx = cur_ctx.клонувати()
                    branch_counts = dict(cur_counts)
                    prev_p = dict(branch_ctx.applied_patches.get(обраний_сигнал.target_stage) or {})
                    prev_p.update(alt.get("constraint_patch") or {})
                    branch_ctx.applied_patches[обраний_сигнал.target_stage] = prev_p

                    # Перевірка анти-циклу ДО/ПІСЛЯ селективного перерахунку підграфа
                    for st_sub in підграф:
                        self.solvers[st_sub].виконати(
                            memory,
                            cross_ctx=branch_ctx,
                            target_season=рік_плану,
                            сценарій_погоди=weather_scenario,
                            **дод_кв,
                        )
                        branch_counts[st_sub] += 1

                    new_hash = branch_ctx.відбиток_стану_sha256()
                    is_cycle = new_hash in seen_hashes
                    branch_ctx.negotiation_log.append({
                        "раунд": round_idx,
                        "signal_id": обраний_сигнал.signal_id,
                        "severity": обраний_сигнал.severity,
                        "emitter": обраний_сигнал.emitter_stage,
                        "target": обраний_сигнал.target_stage,
                        "альтернатива_ід": alt.get("ід"),
                        "альтернатива_назва": alt.get("назва"),
                        "перерахований_підграф_dag": list(підграф),
                        "не_перераховані_етапи_dag": list(пропущені_етапи),
                        "state_hash_sha256": new_hash,
                        "статус": "зупинено_антицикл_sha256" if is_cycle else (
                            "досягнуто_max_rounds" if round_idx == self.max_rounds else "перераховано_підграф"
                        ),
                    })
                    self._збирати_активні_сигнали(branch_ctx)
                    гілки_результати.append((branch_ctx, branch_counts, str(alt.get("ід") or f"alt_r{round_idx}")))

                    if not is_cycle and len(наступний_фронт) < 3:
                        наступний_фронт.append((branch_ctx, branch_counts, seen_hashes | {new_hash}))

            if not наступний_фронт:
                break
            фронт_гілок = наступний_фронт

        return {
            "базовий_контекст": ctx_base,
            "гілки": гілки_результати,
        }

    def _зібрати_пакет_технології_у_3_погодах(
        self,
        memory: ПМ.FieldMemoryView,
        *,
        ід_пакета: str,
        назва_пакета: str,
        patches: dict[КП.StageId, dict[str, Any]],
        рік_плану: int,
        farm_preset: КП.FarmPreset = "збалансований",
        pre_normal_ctx: КП.ПланКонтекстПоля | None = None,
        recalc_counts_norm: dict[КП.StageId, int] | None = None,
    ) -> dict[str, Any]:
        """Оцінює фіксований пакет рішень технології у всіх 3 погодних сценаріях (`сухий`, `нормальний`, `вологий`)
        та обчислює Зведений подвійний радар і 3 осі Власника (`гроші · стабільність · потенціал`)."""
        by_wx: dict[КП.WeatherScenario, КП.ПланКонтекстПоля] = {}
        radars_by_wx: dict[КП.WeatherScenario, tuple[dict[str, Any], dict[str, Any]]] = {}
        margins_wx: list[float] = []
        peaks_wx: dict[КП.WeatherScenario, float] = {}
        avgs_wx: dict[КП.WeatherScenario, float] = {}
        заблоковано = False
        причини_блоку: list[str] = []

        for wx in КП.СЦЕНАРІЇ_ПОГОДИ_3:
            if wx == "нормальний" and pre_normal_ctx is not None:
                ctx_w = pre_normal_ctx
            else:
                ctx_w = КП.ПланКонтекстПоля(
                    field_id=memory.field_id,
                    season=рік_плану,
                    weather_scenario=wx,
                    farm_preset=farm_preset,
                    applied_patches=copy.deepcopy(patches),
                )
                ctx_w.ініціалізувати_втрати_з_розбору(
                    pre_normal_ctx.analysis_packets_8 if pre_normal_ctx is not None else self._отримати_пакети_8(memory)
                )
                for st in КП.УСІ_ЕТАПИ_7:
                    self.solvers[st].виконати(
                        memory,
                        cross_ctx=ctx_w,
                        target_season=рік_плану,
                        сценарій_погоди=wx,
                        **self._додаткові_параметри_виконання(),
                    )
                self._збирати_активні_сигнали(ctx_w)

            by_wx[wx] = ctx_w
            st_radars: dict[КП.StageId, tuple[dict[str, Any], dict[str, Any]]] = {
                st: (
                    ctx_w.stage_outputs[st]["радар_ризиків"],
                    ctx_w.stage_outputs[st]["радар_цінності"],
                )
                for st in КП.УСІ_ЕТАПИ_7
                if st in ctx_w.stage_outputs
            }
            зв_р1, зв_р2 = РЕ.звести_радари_технології(st_radars)
            radars_by_wx[wx] = (зв_р1, зв_р2)
            peaks_wx[wx] = float(зв_р1.get("пік_ризику") or 0.5)
            avgs_wx[wx] = float(зв_р1.get("середній_ризик") or 0.5)

            for st_live in КП.ЖИВІ_ЕТАПИ_3А:
                if ctx_w.stage_statuses.get(st_live) == "blocked":
                    заблоковано = True
                    msg_g = ((ctx_w.stage_outputs.get(st_live) or {}).get("ворота") or {}).get("підстава")
                    if msg_g and msg_g not in причини_блоку:
                        причини_блоку.append(str(msg_g))

            m_coup = (ctx_w.couplings.get("operations_resources_money").value if ctx_w.couplings.get("operations_resources_money") else None) or {}
            wx_diff_key = {
                "сухий": "budget_dry_diff_uah_ha",
                "нормальний": "budget_normal_diff_uah_ha",
                "вологий": "budget_wet_diff_uah_ha",
            }.get(wx, "budget_normal_diff_uah_ha")
            bud_missing = m_coup.get("budget_missing_prices")
            wx_diff = None
            # Фаза 0 + W0: ніколи не рахуємо «маржу» з порожніх (нульових) витрат, коли бракує прямих цін матеріалів!
            if not bud_missing:
                wx_diff = m_coup.get(wx_diff_key)
                if not isinstance(wx_diff, (int, float)):
                    wx_diff = m_coup.get("budget_expected_diff_uah_ha")
            if not isinstance(wx_diff, (int, float)):
                wx_diff = m_coup.get("expected_margin_partial_uah_ha")
            if isinstance(wx_diff, (int, float)):
                # Чесна різниця (Виручка − Витрати) по погоді з S7 Бюджет або повних цін S2..S4 (W0 Г4)
                margins_wx.append(float(wx_diff))

        ctx_norm = by_wx["нормальний"]
        зв_р1_норм, зв_р2_норм = radars_by_wx["нормальний"]
        crop_t = ((ctx_norm.couplings.get("crop_plan").value if ctx_norm.couplings.get("crop_plan") else None) or {}).get("crop_t")

        # Обчислення 3 осей Власника: `гроші`, `стабільність`, `потенціал` у [0..1]
        avg_margin = round(sum(margins_wx) / len(margins_wx), 0) if margins_wx else None
        гроші_бал = (
            round(max(0.05, min(1.0, (float(avg_margin) + 5000.0) / 45000.0)), 4)
            if avg_margin is not None
            else float(((зв_р2_норм["осі"].get("економічна_ефективність_маржа") or {}).get("значення")) or 0.50)
        )
        avg_risk_dry = avgs_wx["сухий"]
        avg_risk_3wx = sum(avgs_wx.values()) / len(avgs_wx)
        max_peak_3wx = max(peaks_wx.values())
        spread_3wx = max(avgs_wx.values()) - min(avgs_wx.values())
        стабільність_бал = round(max(0.05, min(1.0, 1.0 - (0.50 * avg_risk_dry + 0.35 * avg_risk_3wx + 0.15 * spread_3wx))), 4)

        t3_legacy_val = ((зв_р2_норм["осі"].get("спадкова_користь_t3") or {}).get("значення"))
        потенціал_бал = round(float(t3_legacy_val if isinstance(t3_legacy_val, (int, float)) else 0.50), 4)

        радари_етапів_норм = {
            st: {
                "stage_status": ctx_norm.stage_statuses.get(st),
                "радар_ризиків": ctx_norm.stage_outputs[st]["радар_ризиків"],
                "радар_цінності": ctx_norm.stage_outputs[st]["радар_цінності"],
            }
            for st in КП.УСІ_ЕТАПИ_7
            if st in ctx_norm.stage_outputs
        }

        bud_norm_vars = ((ctx_norm.stage_outputs.get("бюджет") or {}).get("варіанти") or [])
        bud_norm_dec = (bud_norm_vars[0].get("рішення_етапу") if bud_norm_vars else None) or {}
        bud_norm_missing = [str(x) for x in (bud_norm_dec.get("відсутні_ціни") or [])]
        bud_norm_wx = (bud_norm_dec.get("три_погоди") or {}).get("нормальний") or {}
        cost_norm_ha = bud_norm_wx.get("витрати_усього_грн_га") if not bud_norm_missing else None
        yield_norm_t = bud_norm_wx.get("урожай_т_га")
        harv_norm_vars = ((ctx_norm.stage_outputs.get("збирання") or {}).get("варіанти") or [])
        harv_norm_dec = (harv_norm_vars[0].get("рішення_етапу") if harv_norm_vars else None) or {}

        return {
            "ід_пакета": ід_пакета,
            "назва_пакета": назва_пакета,
            "культура_сезону": crop_t,
            "застосовані_патчі": copy.deepcopy(patches),
            "заблоковано_воротами": заблоковано,
            "причини_блоку": причини_блоку,
            "очікувана_маржа_сер_грн_га": avg_margin,
            "гроші_повні": bool(avg_margin is not None and not bud_norm_missing),
            "витрати_усього_грн_га": cost_norm_ha,
            "відсутні_ціни": bud_norm_missing,
            "кількість_відкритих_сигналів": len(ctx_norm.active_signals),
            "урожай_т_га": yield_norm_t,
            "зняти_вологи_пп": harv_norm_dec.get("зняти_вологи_пп"),
            "пік_ризику_за_погодами": peaks_wx,
            "середній_ризик_за_погодами": avgs_wx,
            "пік_ризику_3_погод": round(max_peak_3wx, 3),
            "середній_ризик_3_погод": round(avg_risk_3wx, 3),
            "осі_власника_3": {
                "гроші": гроші_бал,
                "стабільність": стабільність_бал,
                "потенціал": потенціал_бал,
            },
            "закриття_втрат_поля": {
                st: (
                    ctx_norm.stage_outputs[st].get("закриття_втрат_поля")
                    or ((ctx_norm.stage_outputs[st].get("варіанти") or [{}])[0]).get("закриття_втрат_поля")
                )
                for st in КП.ЖИВІ_ЕТАПИ_3А
                if st in ctx_norm.stage_outputs
            },
            "зведений_радар_ризиків": зв_р1_норм,
            "зведений_радар_цінності": зв_р2_норм,
            "радари_етапів": радари_етапів_норм,
            "лічильник_перерахунків_dag": recalc_counts_norm or {},
            "активні_сигнали": [s.to_dict() for s in ctx_norm.active_signals],
            "журнал_узгодження": copy.deepcopy(ctx_norm.negotiation_log),
            "by_weather_contexts": by_wx,
        }

    def спланувати_поле_3d(
        self,
        memory: ПМ.FieldMemoryView,
        *,
        target_season: int | None = None,
        farm_preset: КП.FarmPreset = "збалансований",
        initial_patches: dict[КП.StageId, dict[str, Any]] | None = None,
        додаткові_пакети_патчів: list[tuple[str, str, dict[КП.StageId, dict[str, Any]]]] | None = None,
        snapshot_sha256: str = "",
    ) -> dict[str, Any]:
        """Повний 3D крос-солверний розрахунок поля: прогін + сигнали + альтернативи + 3 погоди + Парето-фронт."""
        рік_плану = int(target_season or (int(memory.season) + 1))
        прогін_норм = self.прогнати_сценарій_поля(
            memory,
            target_season=рік_плану,
            weather_scenario="нормальний",
            farm_preset=farm_preset,
            initial_patches=initial_patches,
            snapshot_sha256=snapshot_sha256,
        )

        унікальні_гілки: dict[str, tuple[str, dict[КП.StageId, dict[str, Any]], КП.ПланКонтекстПоля | None, dict[КП.StageId, int] | None]] = {}
        for idx_b, (b_ctx, b_cnt, b_label) in enumerate(прогін_норм["гілки"]):
            p_key = КП.стабільний_sha256(b_ctx.applied_patches, length=12)
            if p_key not in унікальні_гілки:
                crop_b = ((b_ctx.couplings.get("crop_plan").value if b_ctx.couplings.get("crop_plan") else None) or {}).get("crop_t")
                title_b = f"Базова технологія ({crop_b})" if idx_b == 0 else f"Узгоджена альтернатива {b_label} ({crop_b})"
                унікальні_гілки[p_key] = (b_label, b_ctx.applied_patches, b_ctx, b_cnt)
                # Зберігаємо людиночитану назву в ключі кортежу
                унікальні_гілки[p_key] = (f"{b_label}::{title_b}", b_ctx.applied_patches, b_ctx, b_cnt)

        for ext_id, ext_title, ext_patches in (додаткові_пакети_патчів or []):
            p_key = КП.стабільний_sha256(ext_patches, length=12)
            if p_key not in унікальні_гілки:
                унікальні_гілки[p_key] = (f"{ext_id}::{ext_title}", ext_patches, None, None)

        усі_пакети: list[dict[str, Any]] = []
        for _, (id_and_title, patches_b, pre_ctx, cnt_b) in унікальні_гілки.items():
            pid, ptitle = id_and_title.split("::", 1)
            pkg = self._зібрати_пакет_технології_у_3_погодах(
                memory,
                ід_пакета=pid,
                назва_пакета=ptitle,
                patches=patches_b,
                рік_плану=рік_плану,
                farm_preset=farm_preset,
                pre_normal_ctx=pre_ctx,
                recalc_counts_norm=cnt_b,
            )
            усі_пакети.append(pkg)

        парето, доміновані, відсіяні = відфільтрувати_та_ранжувати_парето(усі_пакети, farm_preset=farm_preset)
        обраний_пакет = парето[0] if парето else (усі_пакети[0] if усі_пакети else None)

        куб = КП.КубКросКонтексту3D(
            field_id=memory.field_id,
            field_name=memory.field_name,
            target_season=рік_плану,
            farm_preset=farm_preset,
            by_weather=(обраний_пакет["by_weather_contexts"] if обраний_пакет else {}),
            pareto_packages=[{k: v for k, v in p.items() if k != "by_weather_contexts"} for p in парето],
            dominated_packages=[{k: v for k, v in p.items() if k != "by_weather_contexts"} for p in доміновані],
            gated_out_packages=[{k: v for k, v in p.items() if k != "by_weather_contexts"} for p in відсіяні],
        )

        куб_словник = куб.to_dict()
        баз_ctx: КП.ПланКонтекстПоля = прогін_норм["базовий_контекст"]
        ctx_norm_live = ((обраний_пакет or {}).get("by_weather_contexts") or {}).get("нормальний") or баз_ctx
        self._last_norm_ctx = (
            str((обраний_пакет or {}).get("культура_сезону") or ""),
            ctx_norm_live,
        )
        from app.core.мозок import календар_вікон as КВ
        ctx_sel = ctx_norm_live
        rot_p_sel = ctx_sel.stage_outputs.get("ротація") if ctx_sel else None
        sow_p_sel = ctx_sel.stage_outputs.get("посів") if ctx_sel else None
        hrv_p_sel = ctx_sel.stage_outputs.get("збирання") if ctx_sel else None
        traffic_light = КВ.оцінити_світлофор_вікон_поля(
            memory.field_id,
            memory.field_name,
            as_of_date=memory.as_of_date,
            rot_page=rot_p_sel,
            sow_page=sow_p_sel,
            harv_page=hrv_p_sel,
        )
        самоперевірка = перевірити_суперечності_пакета(
            (обраний_пакет or {}).get("by_weather_contexts") or {"нормальний": баз_ctx},
            обраний_пакет,
            memory,
        )
        чекліст = побудувати_чекліст_узгодженості(самоперевірка, memory=memory)
        return {
            "profile": "пайплайн_технології",
            "версія_менеджера": ВЕРСІЯ_МЕНЕДЖЕРА,
            "контракт": КП.ВЕРСІЯ_КОНТРАКТУ_V5,
            "field_id": memory.field_id,
            "field_name": memory.field_name,
            "season": int(memory.season),
            "target_season": рік_плану,
            "farm_preset": farm_preset,
            "звязок_пресетів_і_осей_власника": КП.РЕЧЕННЯ_ЗВЯЗКУ_ПРЕСЕТІВ_І_ОСЕЙ,
            "snapshot_sha256": snapshot_sha256 or баз_ctx.sky_snapshot_sha,
            "sky_snapshot_sha": баз_ctx.sky_snapshot_sha,
            "memory_snapshot_sha": баз_ctx.memory_snapshot_sha,
            "базові_сигнали_перегляду": [s.to_dict() for s in баз_ctx.active_signals],
            "самоперевірка_ядра": самоперевірка,
            "чекліст_узгодженості": чекліст,
            "світлофор_вікон": traffic_light,
            "обраний_пакет": {k: v for k, v in обраний_пакет.items() if k != "by_weather_contexts"} if обраний_пакет else None,
            "парето_фронт": куб_словник["pareto_packages"],
            "доміновані_парето": куб_словник["dominated_packages"],
            "відсіяні_воротами": куб_словник["gated_out_packages"],
            "куб_3d": куб_словник,
            "page": {
                "field_id": memory.field_id,
                "field_name": memory.field_name,
                "target_season": рік_плану,
                "farm_preset": farm_preset,
                "owner_axes_link": КП.РЕЧЕННЯ_ЗВЯЗКУ_ПРЕСЕТІВ_І_ОСЕЙ,
                "selected_package": {k: v for k, v in обраний_пакет.items() if k != "by_weather_contexts"} if обраний_пакет else None,
                "pareto_packages": куб_словник["pareto_packages"],
                "dominated_packages": куб_словник["dominated_packages"],
                "gated_out_packages": куб_словник["gated_out_packages"],
                "initial_signals": [s.to_dict() for s in баз_ctx.active_signals],
                "самоперевірка_ядра": самоперевірка,
                "чекліст_узгодженості": чекліст,
                "світлофор_вікон": traffic_light,
            },
            "why": {
                "pipeline_3d": {
                    "висновок": (
                        f"Побудовано Парето-фронт із {len(парето)} узгоджених технологій S1..S7 (ротація → збирання → бюджет); "
                        f"відсіяно воротами: {len(відсіяні)}, доміновано: {len(доміновані)}."
                    ),
                    "рівень_твердості": "hard",
                    "факти": [
                        f"Поле: {memory.field_name}",
                        f"Пресет господарства: {farm_preset}",
                        f"Сигналів перегляду на базовій гілці: {len(баз_ctx.active_signals)}",
                    ],
                    "тверді_правила_й_джерела": [
                        "контракт_розвязувача/5",
                        "небо_ротації/2.5-evidence",
                        "ваги.py",
                        "ЖВ-040 / ЖВ-005 / ЖВ-006 / ЖВ-010 / НП-03",
                    ],
                    "оцінка_ШІ_не_перевірено": False,
                    "чого_бракує": [
                        str(x.get("що") or x.get("назва") or x.get("канал") or "")
                        for x in ((обраний_пакет or {}).get("by_weather_contexts", {}).get("нормальний") or баз_ctx).stage_outputs.get("захист", {}).get("що_зібрати", [])[:3]
                    ],
                }
            },
        }

    def _альтернативи_культур_s1(
        self,
        memory: ПМ.FieldMemoryView,
        рік_плану: int,
        *,
        ліміт: int = 4,
    ) -> list[str]:
        """Повертає до `ліміт` допустимих (не заблокованих воротами) культур із S1 для портфельної оптимізації."""
        дод_кв = dict(self._додаткові_параметри_виконання())
        cp = dict(дод_кв.get("constraint_patch") or {})
        cp["max_variants"] = max(6, int(cp.get("max_variants") or 6))
        дод_кв["constraint_patch"] = cp
        try:
            s1_res = self.solvers["ротація"].виконати(
                memory,
                cross_ctx=None,
                target_season=рік_плану,
                сценарій_погоди="нормальний",
                **дод_кв,
            )
        except Exception:
            return []
        crops: list[str] = []
        seen: set[str] = set()
        for var in (s1_res.get("варіанти") or []):
            if not isinstance(var, dict) or var.get("заблоковано_воротами"):
                continue
            ріш = var.get("рішення_етапу") or {}
            if str(ріш.get("вердикт_післядії") or "") == "ЗАБОРОНЕНО":
                continue
            crop = str(ріш.get("культура_сезону") or "").strip()
            ck = ПМілп._канон_культури(crop)
            if crop and ck and ck not in seen:
                seen.add(ck)
                crops.append(crop)
            if len(crops) >= ліміт:
                break
        return crops

    def спланувати_господарство(
        self,
        fields_memories: list[ПМ.FieldMemoryView],
        *,
        target_season: int = 2027,
        farm_preset: КП.FarmPreset = "збалансований",
        макс_частка_культури: float | None = 0.40,
        квоти_культур: dict[str, dict[str, float]] | None = None,
        ліміт_бюджету_грн: float | None = None,
        ліміти_техніки: dict[str, float] | None = None,
        використати_обмеження_парку_техніки: bool = False,
        потужність_сушарки_т_добу: float | None = None,
        днів_роботи_сушарки: int = 20,
        джерело_техніки: str | None = None,
        забезпечити_альтернативи_культур: bool = True,
    ) -> dict[str, Any]:
        """Портфельне планування господарства (`господарство × рік`) через глобальний MILP-оптимізатор."""
        clean_memories = [
            mem for mem in fields_memories
            if not (ПМ._чи_заборонене_поле(mem.field_id) or ПМ._чи_заборонене_поле(mem.field_name))
        ]
        valid_areas = [
            float(m.area_ha)
            for m in clean_memories
            if isinstance(m.area_ha, (int, float)) and float(m.area_ha) > 0
        ]
        has_extra_caps = bool(
            квоти_культур
            or ліміт_бюджету_грн is not None
            or ліміти_техніки
            or використати_обмеження_парку_техніки
            or потужність_сушарки_т_добу is not None
        )
        need_alt_crops = bool(забезпечити_альтернативи_культур and (len(valid_areas) >= 2 or has_extra_caps))

        farm_machines_raw = self.extra_kwargs.get("farm_machines")
        if ліміти_техніки is None and використати_обмеження_парку_техніки:
            ліміти_техніки = ПМілп.обчислити_ліміти_техніки_з_парку(farm_machines_raw)
        if джерело_техніки is None:
            if ліміти_техніки and isinstance(farm_machines_raw, list) and any(
                isinstance(m, dict) and (
                    m.get("is_test")
                    or m.get("test")
                    or "тестов" in f"{m.get('source') or ''} {m.get('name') or ''} {m.get('notes') or ''}".lower()
                )
                for m in farm_machines_raw
            ):
                джерело_техніки = "тестова техніка"
            elif ліміти_техніки:
                джерело_техніки = "дані_господарства"
            else:
                джерело_техніки = "не_задано"

        candidates_by_field: dict[str, dict[str, Any]] = {}
        pipeline_meta_by_field: dict[str, dict[str, Any]] = {}
        norm_ctx_by_field: dict[str, tuple[str, Any]] = {}

        for mem in clean_memories:
            area_f: float | None = float(mem.area_ha) if (isinstance(mem.area_ha, (int, float)) and float(mem.area_ha) > 0) else None
            if area_f is None:
                candidates_by_field[mem.field_id] = {
                    "field_name": mem.field_name,
                    "area_ha": None,
                    "packages": [],
                }
                continue

            extra_crop_patches: list[tuple[str, str, dict[КП.StageId, dict[str, Any]]]] | None = None
            if need_alt_crops:
                alt_crops = self._альтернативи_культур_s1(mem, target_season, ліміт=4)
                if alt_crops:
                    extra_crop_patches = [
                        (f"CROP_{i}", f"Альтернативна культура ({c})", {"ротація": {"force_crop": c}})
                        for i, c in enumerate(alt_crops, 1)
                    ]

            res_f = self.спланувати_поле_3d(
                mem,
                target_season=target_season,
                farm_preset=farm_preset,
                додаткові_пакети_патчів=extra_crop_patches,
            )
            куб_норм_пог = ((res_f.get("куб_3d") or {}).get("by_weather") or {})
            last_ctx_pair = getattr(self, "_last_norm_ctx", None)
            if isinstance(last_ctx_pair, tuple) and len(last_ctx_pair) == 2 and last_ctx_pair[0] and last_ctx_pair[1] is not None:
                norm_ctx_by_field[str(mem.field_id)] = last_ctx_pair
            фронт = list(res_f.get("парето_фронт") or [])
            доміновані = list(res_f.get("доміновані_парето") or [])
            відсіяні = list(res_f.get("відсіяні_воротами") or [])

            pool = [copy.deepcopy(p) for p in (фронт + доміновані)]
            if not pool and res_f.get("обраний_пакет"):
                pool = [copy.deepcopy(res_f["обраний_пакет"])]
            elif not pool and відсіяні:
                pool = [copy.deepcopy(p) for p in відсіяні]

            # Для першого (обраного базового) пакета прикріплюємо 3-погодні контексти для точного витягу витрат і вологості
            if pool and res_f.get("обраний_пакет") and куб_норм_пог:
                if pool[0].get("ід_пакета") == res_f["обраний_пакет"].get("ід_пакета"):
                    pool[0]["by_weather_contexts"] = куб_норм_пог

            candidates_by_field[mem.field_id] = {
                "field_name": mem.field_name,
                "area_ha": area_f,
                "packages": pool,
            }
            pipeline_meta_by_field[mem.field_id] = {
                "кількість_парето_пакетів": len(фронт),
                "кількість_сигналів": len(res_f.get("базові_сигнали_перегляду") or []),
            }

        milp_res = ПМілп.оптимізувати_портфель_мілп(
            candidates_by_field,
            farm_preset=farm_preset,
            обмеження={
                "макс_частка_культури": макс_частка_культури,
                "квоти_культур": квоти_культур or {},
                "ліміт_бюджету_грн": ліміт_бюджету_грн,
                "ліміти_техніки": ліміти_техніки,
                "потужність_сушарки_т_добу": потужність_сушарки_т_добу,
                "днів_роботи_сушарки": днів_роботи_сушарки,
                "джерело_техніки": джерело_техніки,
            },
        )

        результати_полів: list[dict[str, Any]] = []
        chosen_map = milp_res["обрано_за_полем"]
        for mem in clean_memories:
            area_f = float(mem.area_ha) if (isinstance(mem.area_ha, (int, float)) and float(mem.area_ha) > 0) else None
            chosen_cand = chosen_map.get(mem.field_id)
            meta = pipeline_meta_by_field.get(mem.field_id, {})
            результати_полів.append({
                "field_id": mem.field_id,
                "field_name": mem.field_name,
                "площа_га": area_f,
                "причина_не_пораховано": "немає_площі" if area_f is None else None,
                "обраний_пакет": chosen_cand.raw_package if chosen_cand else None,
                "кількість_парето_пакетів": int(meta.get("кількість_парето_пакетів") or 0),
                "кількість_сигналів": int(meta.get("кількість_сигналів") or 0),
            })

        структура_відс = milp_res["структура_посівів_відс"]
        return {
            "target_season": target_season,
            "farm_preset": farm_preset,
            "рушій_оптимізації": milp_res["рушій_оптимізації"],
            "статус_оптимізації": milp_res["статус_оптимізації"],
            "усього_полів": len(результати_полів),
            "загальна_площа_га": milp_res["загальна_площа_га"],
            "площа_за_культурою_га": milp_res["площа_за_культурою_га"],
            "структура_посівів_відс": структура_відс,
            "поля_без_площі_не_враховано": milp_res["поля_без_площі_не_враховано"],
            "жертва_коня": milp_res["жертва_коня"],
            "завантаження_ресурсів": milp_res["завантаження_ресурсів"],
            "джерело_техніки": milp_res.get("джерело_техніки", джерело_техніки),
            "порушені_обмеження": milp_res["порушені_обмеження"],
            "попередження": milp_res["попередження"],
            "зведення_портфеля": milp_res["зведення_портфеля"],
            "поля": результати_полів,
            "snapshot_sha256": КП.стабільний_sha256(
                {"s": target_season, "p": farm_preset, "str": структура_відс, "st": milp_res["статус_оптимізації"]},
                length=24,
            ),
            "_norm_ctx_by_field": norm_ctx_by_field,
        }


def оцінити_пайплайн_технології(
    memory: ПМ.FieldMemoryView,
    *,
    target_season: int | None = None,
    farm_preset: КП.FarmPreset = "збалансований",
    initial_patches: dict[КП.StageId, dict[str, Any]] | None = None,
    snapshot_sha256: str = "",
    **kwargs: Any,
) -> dict[str, Any]:
    """Точка входу профілю «пайплайн_технології» для `розбір.py` та `шлюз_і_черга.py`.
    Усі ресурси, техніка, тарифи робіт і загальні витрати господарства (farm_resources, farm_machines,
    machine_models, op_rates, fertilizer_catalog, загальні_витрати_грн_га, include_ops_in_budget)
    прокидаються через `МенеджерПланування.extra_kwargs` у всі 7 солверів S1..S7 (W0 Г1)."""
    реєстр_правил = kwargs.get("реєстр_правил") if isinstance(kwargs.get("реєстр_правил"), ПВ.РеєстрПравилВласника) else None
    менеджер = МенеджерПланування(реєстр_правил=реєстр_правил, extra_kwargs=kwargs)
    return менеджер.спланувати_поле_3d(
        memory,
        target_season=target_season,
        farm_preset=farm_preset,
        initial_patches=initial_patches,
        snapshot_sha256=snapshot_sha256,
    )
