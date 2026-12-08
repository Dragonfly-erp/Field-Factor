# -*- coding: utf-8 -*-
"""Звіт людині з результату розбору (висновок → пояснення → докази) і таблиця оцінок усіх розборів стенду."""
from __future__ import annotations

import json
import pathlib

КРИТЕРІЇ = ["Чесність щодо відсутніх даних", "Зрозумілість пояснень", "Виявлення суперечностей",
            "Розуміння індивідуальності поля", "Самостійне дослідження причин", "Кількісна оцінка факторів",
            "Міжфакторні взаємозв'язки", "Альтернативи управління", "Оптимізація ресурсів", "Знання для солверів"]
ВИМІРИ = {"severity": "вираженість", "scale": "масштаб", "relevance": "релевантність", "impact": "сила впливу",
          "manageability": "керованість", "evidence": "доказовість", "cost": "вартість рішення", "priority": "пріоритет"}
КЛАСИ = {"fact": "факт", "calculation": "розрахунок", "estimate": "оцінка", "hypothesis": "гіпотеза"}
КРОКИ = {"rotation": "ротація", "sowing": "сівба", "nutrition_liming": "живлення з вапнуванням", "protection": "захист",
         "tillage": "обробіток", "harvest": "збирання"}
ВЛАСНИК_07_12 = [3, 3, 1, 2, 1, 1, 1, 1, 1, 1]


def _р(x):
    return (x or "").replace("\n", " ").strip()


def звіт_розбору(д: dict) -> str:
    м, а, к, р = д["meta"], д.get("analysis") or {}, д.get("checks") or {}, д.get("review") or {}
    р_ = ["# Розбір поля · тест %s · %s" % (м["test_variant"], м["run_id"]), "",
          "Аналітик: %s · рецензент: %s · станом на %s · дані: %s." % (
              м["versions"]["analyst_model"], м["versions"].get("reviewer_model"), м["as_of"], м["versions"].get("data")),
          "Ліміти: викликів інструментів %s з %s · %s хв з %s · аналітик %.2f $ з %s · рецензент %.2f $." % (
              м["limits"]["tool_calls"]["used"], м["limits"]["tool_calls"]["limit"], м["limits"]["minutes"]["used"],
              м["limits"]["minutes"]["limit"], м["limits"]["usd"]["used"], м["limits"]["usd"]["limit"],
              м["limits"]["usd"].get("review_usd", 0))]
    if м["stopped"]["stopped"]:
        р_ += ["", "**Зупинено:** " + _р(м["stopped"]["reason"])]
    if р.get("стан") == "виконано":
        р_ += ["", "## Оцінка рецензента: %s з 30" % р.get("разом"), "", _р(р.get("verdict")), "",
               "| # | Критерій | Бал | Чому |", "|---|---|---|---|"]
        for s in sorted(р.get("scores") or [], key=lambda s: s["criterion"]):
            р_.append("| %s | %s | %s | %s |" % (s["criterion"], КРИТЕРІЇ[s["criterion"] - 1], s["score"], _р(s.get("why"))))
        if р.get("remarks"):
            р_ += ["", "**Зауваження рецензента:**"]
            for z in р["remarks"]:
                р_.append("- *%s* %s — %s" % (z["level"], ", ".join(z.get("refs") or []), _р(z["text"])))
        if р.get("missed_contradictions"):
            р_ += ["", "**Пропущені суперечності (за рецензентом):**"] + ["- " + _р(x) for x in р["missed_contradictions"]]
    else:
        р_ += ["", "Рецензія: %s (%s)" % (р.get("стан"), _р(р.get("причина")))]
    if not isinstance(а, dict) or "summary" not in а:
        р_ += ["", "## Результат", "", "```json", json.dumps(а, ensure_ascii=False, indent=1)[:60000], "```"]
        return "\n".join(р_) + "\n"
    р_ += ["", "## Висновок агронома", "", _р(а.get("summary"))]
    п = а.get("profile") or {}
    р_ += ["", "## Профіль поля"]
    for ключ, назва in [("properties", "Властивості"), ("productivity", "Продуктивність"), ("stability", "Стабільність"),
                        ("crop_suitability", "Придатність культур"), ("strengths", "Переваги"), ("peculiarities", "Особливості")]:
        x = п.get(ключ) or {}
        р_.append("- **%s:** %s [%s]" % (назва, _р(x.get("value")), ", ".join(x.get("claims") or [])))
    р_ += ["", "## Фактори"]
    for ф in а.get("factors") or []:
        р_ += ["", "### %s · %s (%s)" % (ф["id"], ф["name"], "встановлено" if ф["status"] == "established" else "гіпотеза"),
               "", "Механізм: " + _р(ф.get("mechanism"))]
        for ключ, назва in ВИМІРИ.items():
            x = (ф.get("dimensions") or {}).get(ключ) or {}
            р_.append("- %s: %s [%s]" % (назва, _р(x.get("value")), ", ".join(x.get("claims") or [])))
        if ф.get("competing_explanations"):
            р_.append("- конкуруючі пояснення: " + " · ".join(_р(x) for x in ф["competing_explanations"]))
        for вз in ф.get("interactions") or []:
            р_.append("- взаємодія з %s: %s" % (вз["with"], _р(вз["how"])))
    р_ += ["", "## Управління"]
    for у in а.get("management") or []:
        р_ += ["", "**%s** (%s; фактори %s)" % (_р(у["decision"]), у.get("approach"), ", ".join(у.get("factors") or []))]
        for о in у.get("options") or []:
            р_.append("- %s — %s [%s]" % (_р(о["option"]), _р(о["consequences"]), ", ".join(о.get("claims") or [])))
        if у.get("why_single"):
            р_.append("- чому один варіант: " + _р(у["why_single"]))
    р_ += ["", "## Пріоритети ресурсів", "", "| # | Де | Що | Вид | Чому | Прорахувати |", "|---|---|---|---|---|---|"]
    for x in sorted(а.get("priorities") or [], key=lambda x: x.get("rank", 99)):
        р_.append("| %s | %s | %s | %s | %s | %s |" % (x.get("rank"), _р(x.get("where")), _р(x.get("what")), x.get("kind"),
                                                      _р(x.get("why")), _р(x.get("to_calculate"))))
    р_ += ["", "## Що передати в кроки планування"]
    for ключ, назва in КРОКИ.items():
        for у in (а.get("handoffs") or {}).get(ключ) or []:
            р_.append("- **%s:** %s [%s]" % (назва, _р(у["condition"]), ", ".join(у.get("claims") or [])))
    р_ += ["", "## Відкриті питання"]
    for q in а.get("open_questions") or []:
        р_.append("- %s — змінить рішення: %s (%s); як отримати: %s" % (_р(q["question"]), q["changes_decision"],
                                                                     _р(q.get("which_decision")), _р(q["how_to_get"])))
    р_ += ["", "## Прогалини даних"] + ["- " + _р(x) for x in а.get("data_gaps") or []]
    р_ += ["", "## Твердження (докази)", "", "| ID | Клас | Основа | Твердження | Числа |", "|---|---|---|---|---|"]
    for т in а.get("claims") or []:
        числа = "; ".join("%s %s (%s ← %s)" % (ч["value"], ч["unit"], _р(ч["what"]), ч["origin"]["ref"]) for ч in т.get("numbers") or [])
        р_.append("| %s | %s | %s | %s | %s |" % (т["id"], КЛАСИ.get(т["class"], т["class"]), т.get("basis", ""),
                                                 _р(т["text"]), числа))
    р_ += ["", "## Програмна перевірка стенду", "", "```json", json.dumps(к, ensure_ascii=False, indent=1), "```"]
    return "\n".join(р_) + "\n"


def таблиця(тека: pathlib.Path, порядок: list) -> str:
    """Таблиця оцінок рецензента (10 × 0–3) по всіх розборах + точка відліку Власника 07.12."""
    рядки = ["| Тест | Що | " + " | ".join(str(і) for і in range(1, 11)) + " | Разом | Аналітик $ | Викликів | Числа підтверджено |",
             "|---|---|" + "---|" * 10 + "---|---|---|---|",
             "| 07.12 | оцінка Власника (переведено в бали) | " + " | ".join(str(x) for x in ВЛАСНИК_07_12) + " | 15 | — | — | — |"]
    for код in порядок:
        ф = тека / код / "результат.json"
        if not ф.exists():
            continue
        д = json.loads(ф.read_text("utf-8"))
        с = (д.get("scores") or {}).get("reviewer") or {}
        п = ((д.get("checks") or {}).get("походження") or {})
        числа = ("%s з %s" % (п.get("підтверджено", 0) + п.get("джерело_підтверджено", 0), п.get("усього", 0))) if п else "—"
        м = д["meta"]
        рядки.append("| %s | %s | %s | %s | %.2f | %s | %s |" % (
            код, м["versions"]["data"] if м["test"] != 1 else "розбір 07.12",
            " | ".join(str(с.get(str(і), "—")) for і in range(1, 11)),
            д["scores"].get("reviewer_total") if д["scores"].get("reviewer_total") is not None else "—",
            м["limits"]["usd"]["used"], м["limits"]["tool_calls"]["used"], числа))
    return "\n".join(рядки) + "\n\nКритерії: " + " · ".join("%d %s" % (і + 1, к) for і, к in enumerate(КРИТЕРІЇ)) + "\n"


ПОРЯДОК = ["1А", "2А", "3А", "4А", "5А-1", "5А-2", "1Б", "2Б", "3Б", "4Б", "6"]

if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
    from ai.стенд.розбір import тека_результатів
    т = тека_результатів()
    (т / "ТАБЛИЦЯ_ОЦІНОК.md").write_text("# Таблиця оцінок розборів стенду Е5 (рецензент, 10 × 0–3)\n\n" + таблиця(т, ПОРЯДОК), "utf-8")
    print((т / "ТАБЛИЦЯ_ОЦІНОК.md").read_text("utf-8"))
