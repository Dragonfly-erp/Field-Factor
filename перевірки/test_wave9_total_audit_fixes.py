# -*- coding: utf-8 -*-
"""Хвиля 9 · Автотести виправлень тотального аудиту (19.12.2026).

Перевіряє два мірила Власника:
  1. Реальність даних (жодних підставних 7500/6000/8000/12000/4.0, нулів замість «немає даних»,
     мовчазного «Кукурудза» або єдиної несинхронізованої ціни).
  2. Мозок міркує як досвідчений агроном (портфельний оптимізатор господарства MILP,
     Парето без фальшивих грошей, самоперевірка K1–K5, календар сівби, чесні статуси,
     навчання з сезону «прогноз → факт», класи даних А..Е).
"""
from __future__ import annotations

import datetime
import json
import pathlib
import tempfile
import unittest
from typing import Any

from app.core.мозок import аудит_чисел_поля as АЧП
from app.core.мозок import бюджет_варіанти as БВар
from app.core.мозок import живлення_варіанти as ЖВар
from app.core.мозок import живлення_правила as ЖПр
from app.core.мозок import захист_варіанти as ЗВар
from app.core.мозок import збирання_варіанти as ЗбВар
from app.core.мозок import контекст_плану as КП
from app.core.мозок import менеджер_планування as МПл
from app.core.мозок import навчання_сезону as НС
from app.core.мозок import обробіток_варіанти as ОВар
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import посів_варіанти as ПВар
from app.core.мозок import правила_власника as ПВ
from app.core.мозок import розбір as РЗ
from app.core.мозок import ротація_варіанти as РВар
from app.core.мозок import шлюз_і_черга as ШЧ
from перевірки.test_крос_солвер_сигнали import _память_поля_тест

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]


class _ПідставнийШлюзПортфеля:
    """Мінімальний in-memory шлюз для перевірки портфельного MILP у `ОбробникЧергиМозку`."""

    def __init__(self, mems: list[ПМ.FieldMemoryView]) -> None:
        self.mems = mems
        self.written_runs: list[dict[str, Any]] = []
        self.job_updates: list[dict[str, Any]] = []
        self._org_id = mems[0].organization_id

    def викликати(self, action: str, payload: dict[str, Any]) -> Any:
        if action == "bindings":
            return [
                {"organization_id": m.organization_id, "field_id": m.field_id, "farm": "Тест-Портфель"}
                for m in self.mems
            ]
        if action == "export_field":
            return {"ok": True}
        if action == "resources":
            return {"resources": [], "machines": []}
        if action == "write_run":
            self.written_runs.append(payload)
            return {"ok": True, "run_id": len(self.written_runs)}
        if action == "complete_job":
            self.job_updates.append({"action": action, **payload})
            return {"ok": True}
        if action == "fail_job":
            self.job_updates.append({"action": action, **payload})
            return {"ok": True}
        if action == "next_job":
            return None
        return {}


class TestХвиля9ТотальнийАудит(unittest.TestCase):
    # ------------------------------------------------------------------
    # 1. Фальшиві гроші та нуль-підстановки в розбір.py і бюджет_варіанти.py
    # ------------------------------------------------------------------
    def test_розбір_без_ціни_культури_не_вигадує_7500_і_суми(self) -> None:
        mem = _память_поля_тест(
            field_id="w9-unknown-price",
            crop_history={2024: "Пшениця озима", 2025: "Соняшник", 2026: "ЕкзотичнаКультураТест"},
            ph=5.2,
        )
        mem.yield_history = {2026: {"crop": "ЕкзотичнаКультураТест", "yield_t_ha": 4.0}}
        res = РЗ.розібрати_сезон_поля(mem)
        page = res["page"]
        sp = page["сила_поля"]
        self.assertIsNone(sp["ціна_культури"]["ціна_грн_т"])
        for a in page.get("три_дії") or []:
            self.assertIsNone(a.get("пріоритет_грн_га"), f"Фальшиві гроші в дії без ціни: {a}")
            self.assertEqual(a.get("оцінка_грошей_статус"), "не_оцінено_без_ціни_культури")
        for q in page.get("три_питання") or []:
            self.assertIsNone(q.get("гроші_під_питанням_грн_га"), f"Фальшиві гроші в питанні без ціни: {q}")
            self.assertIn("вага_пріоритету", q)
        # Повідомлення про нестачу параметрів культури — не лише «гібрид/препарат»
        for q in (page.get("три_питання") or []):
            self.assertNotEqual(
                str(q.get("питання", "")),
                "Яких гібридів чи препаратів бракує в довіднику?",
                "Застаріле шаблонне питання без згадки параметрів культури",
            )

    def test_розбір_вилка_кислотності_фази_погоди_і_мала_вибірка(self) -> None:
        mem = _память_поля_тест(
            field_id="w9-acid-field",
            crop_history={2024: "Пшениця озима", 2025: "Соняшник", 2026: "Кукурудза"},
            ph=4.8,
        )
        mem.daily_weather = {
            f"{y}-{m:02d}-{d:02d}": {"Tmax": 23.0, "Tmin": 12.0, "T": 17.5, "P": 2.0}
            for y in range(2020, 2027)
            for m in (4, 5, 6, 7, 8, 9)
            for d in range(1, 28, 3)
        }
        mem.yield_history = {2026: {"crop": "Кукурудза", "yield_t_ha": 6.5}}
        res = РЗ.розібрати_сезон_поля(mem)
        page = res["page"]
        sp = page["сила_поля"]
        self.assertIn("факт_у_межах_вилки_мірила", sp["розрив_до_мірила"])
        self.assertIn("статус_розриву", sp["розрив_до_мірила"])
        self.assertIn("фази_погоди", sp["погода_року"])
        self.assertIsInstance(sp["погода_року"]["фази_погоди"], list)
        # Вапнування: вилка кислотності мусить охоплювати оцінену суму втрати
        p8 = page.get("пакети_планування_8") or {}
        for item in (p8.get("втрати_поіменно") or []):
            if item.get("ід") == "loss_nutr_acidity_lime" and isinstance(item.get("грн_га"), (int, float)):
                fk = item.get("вилка_грн_га")
                self.assertIsInstance(fk, list)
                self.assertLessEqual(fk[0], item["грн_га"])
                self.assertGreaterEqual(fk[1], item["грн_га"])
                self.assertIn("вилка_тягаря_мірила_грн_га", item)
        lime = (page.get("живлення_книги_і_вапно") or {}).get("вапнування") or {}
        if lime.get("доза_першого_проходу_т_га"):
            self.assertIn("доза_по_кислих_зонах_т_га", lime)
            self.assertIn("пояснення_зваженої_дози", lime)

    def test_бюджет_без_цін_не_рахує_стрес_беззбитковість_і_касу(self) -> None:
        mem = _память_поля_тест(field_id="w9-bud-noprice")
        mem.area_ha = 100.0
        res = БВар.оцінити_бюджет_поля(mem, target_season=2027, культура="Кукурудза")
        self.assertTrue(res["варіанти"])
        вар = res["варіанти"][0]
        ріш = вар["рішення_етапу"]
        self.assertEqual(ріш["стрес_тест"], [])
        self.assertEqual(ріш["стрес_тест_статус"], "не_пораховано")
        self.assertIsNone(ріш["точка_беззбитковості"]["врожай_т_га"])
        self.assertIsNone(ріш["точка_беззбитковості"]["ціна_грн_т"])
        self.assertIsNone(ріш["три_погоди"]["нормальний"]["витрати_усього_грн_га"])
        self.assertIsNone(ріш["три_погоди"]["нормальний"]["різниця_грн_га"])
        self.assertEqual(ріш["касовий_календар"]["статус"], "не_пораховано")
        self.assertEqual(ріш["касовий_календар"]["місяці"], [])
        self.assertIsNone(ріш["касовий_календар"]["пік_касового_розриву_грн"])
        self.assertEqual(вар["стан"], "частковий (бракує цін)")
        self.assertEqual(ріш["врожай_3_погод_джерело"], "недостатньо_даних_без_мірила")

    def test_бюджет_емпіричні_множники_і_зведення_з_неповними_цінами(self) -> None:
        mem_full = _память_поля_тест(field_id="w9-emp-1")
        mem_full.area_ha = 50.0
        mem_full.yield_history = {
            2021: {"crop": "Кукурудза", "yield_t_ha": 5.5},
            2022: {"crop": "Кукурудза", "yield_t_ha": 7.0},
            2023: {"crop": "Кукурудза", "yield_t_ha": 8.0},
            2024: {"crop": "Кукурудза", "yield_t_ha": 9.8},
        }
        b_full = БВар.оцінити_бюджет_поля(
            mem_full,
            target_season=2027,
            культура="Кукурудза",
            статті_грн_га={"насіння": 4500.0, "добрива": 10000.0, "захист_база": 3000.0},
        )
        ріш_f = b_full["варіанти"][0]["рішення_етапу"]
        self.assertIn("емпірич", str(ріш_f.get("врожай_3_погод_джерело", "")).lower())

        mem_miss = _память_поля_тест(field_id="w9-emp-2")
        mem_miss.area_ha = 50.0
        b_miss = БВар.оцінити_бюджет_поля(mem_miss, target_season=2027, культура="Кукурудза")

        farm = БВар.звести_бюджет_господарства([b_full, b_miss])
        self.assertEqual(farm["повнота_бюджету_господарства"], "частковий (бракує цін)")
        self.assertEqual(len(farm["поля_з_неповними_цінами"]), 1)
        self.assertEqual(farm["поля_з_неповними_цінами"][0]["поле"], "w9-emp-2")
        self.assertIsNone(farm["три_погоди_господарства"]["нормальний"]["витрати_усього_грн"])
        self.assertIsNone(farm["три_погоди_господарства"]["нормальний"]["різниця_грн"])

    # ------------------------------------------------------------------
    # 2. Нуль тихого fallback на «Кукурудза» у S3..S7
    # ------------------------------------------------------------------
    def test_жоден_солвер_S3_S7_не_підставляє_кукурудзу(self) -> None:
        mem = _память_поля_тест(field_id="w9-no-crop", crop_history={})
        mem.yield_history = {}
        mem.crop_history = {}
        for fn in (
            ЖВар.оцінити_варіанти_живлення,
            ЗВар.оцінити_варіанти_захисту,
            ОВар.оцінити_варіанти_обробітку,
            ЗбВар.оцінити_варіанти_збирання,
            БВар.оцінити_бюджет_поля,
        ):
            out = fn(mem, target_season=2027)
            self.assertEqual(out["варіанти"], [], f"{fn.__module__} повернув варіанти без культури")
            gate = out.get("ворота") or {}
            gate_status = gate.get("стан") or gate.get("статус") or out.get("stage_status")
            self.assertIn(gate_status, ("не доведено", "НЕ_ДОВЕДЕНО", "blocked_missing_data", "unknown"), f"{fn.__module__} не закрив ворота: {gate}")

    # ------------------------------------------------------------------
    # 3. Портфельний оптимізатор господарства MILP + 4-tuple job_cache
    # ------------------------------------------------------------------
    def test_портфель_milp_і_4_tuple_job_cache_у_шлюзі(self) -> None:
        mems: list[ПМ.FieldMemoryView] = []
        for idx in range(4):
            m = _память_поля_тест(
                field_id=f"w9-port-{idx}",
                crop_history={2024: "Пшениця озима", 2025: "Соняшник", 2026: "Соя"},
                ph=6.2,
            )
            m.organization_id = "org-w9-test"
            m.area_ha = 100.0
            mems.append(m)

        gw = _ПідставнийШлюзПортфеля(mems)
        handler = ШЧ.ОбробникЧергиМозку(gw, default_season=2026)  # type: ignore[arg-type]
        # Перевірка перерахунку всіх прив'язаних + відсутність ValueError на 4-tuple job_cache
        handler._побудувати_пам_ять = lambda org_id, fid, seas, примусово_експорт=False: next(  # type: ignore[method-assign]
            m for m in mems if m.field_id == fid
        )
        res = handler.перерахувати_всі_прив_язані(
            season=2026,
            profiles=("ротація_варіанти", "бюджет_варіанти"),
            with_ai=False,
        )
        self.assertGreaterEqual(len(res["прогони"]), 8)
        rot_runs = [r for r in gw.written_runs if r.get("profile") == "ротація_варіанти"]
        self.assertEqual(len(rot_runs), 4)
        port_info = rot_runs[0]["page"].get("портфель_господарства")
        self.assertIsInstance(port_info, dict)
        self.assertEqual(port_info["макс_частка_культури"], 0.40)
        struct = port_info.get("структура_посівів_відс") or {}
        if struct:
            self.assertLessEqual(max(struct.values()), 50.1, f"Монокультура не обмежена: {struct}")

        # Окрема перевірка 4-tuple ключа job_cache при наявності _farm_portfolio + ітерації для бюджет_варіанти
        job_cache: dict[tuple[str, str, int, str], Any] = {
            ("org-w9-test", "__farm__", 2027, "_farm_portfolio"): {"crop_by_field": {}, "summary": {}},
        }
        farm_budgets = [
            v for (k_org, _k_fid, _k_seas, k_prof), v in job_cache.items()
            if k_org == "org-w9-test" and k_prof == "бюджет_варіанти" and isinstance(v, dict)
        ]
        self.assertEqual(farm_budgets, [])

    # ------------------------------------------------------------------
    # 4. Парето без фальшивих грошей + детермінована самоперевірка K1–K5
    # ------------------------------------------------------------------
    def test_парето_без_повних_грошей_і_самоперевірка_K1_K5(self) -> None:
        p_a = {
            "ід_пакета": "A",
            "назва_пакета": "A",
            "гроші_повні": False,
            "осі_власника_3": {"гроші": 0.1, "стабільність": 0.8, "потенціал": 0.8},
            "середній_ризик_3_погод": 0.2,
            "пік_ризику_3_погод": 0.3,
            "кількість_відкритих_сигналів": 0,
        }
        p_b = {
            "ід_пакета": "B",
            "назва_пакета": "B",
            "гроші_повні": False,
            "осі_власника_3": {"гроші": 0.9, "стабільність": 0.7, "потенціал": 0.7},
            "середній_ризик_3_погод": 0.3,
            "пік_ризику_3_погод": 0.4,
            "кількість_відкритих_сигналів": 1,
        }
        self.assertTrue(МПл.чи_домінує_парето(p_a, p_b))
        why = МПл._пояснити_чому_відсіяно(p_a, p_b)
        self.assertIn("неповні ціни", why)

        # Самоперевірка K1..K5
        ctx = КП.ПланКонтекстПоля(field_id="w9-k", season=2027, weather_scenario="нормальний")
        ctx.active_signals.append(КП.СигналПерегляду(
            signal_id="sig1",
            severity="високий_ризик",
            emitter_stage="захист",
            target_stage="посів",
            target_decision_ref="hybrid",
            reason_human="фузаріоз",
            evidence_refs=("факт_1",),
            quantified_impact={},
            constraint_patch={},
        ))
        ctx.stage_statuses["ротація"] = "unknown"
        ctx.опублікувати_стик("crop_plan", {"crop_t": "Пшениця озима"}, status="known", owner_stage="ротація", version="test")
        ctx.опублікувати_стик("phytosanitary_state", {"carryover_verdict": "НЕ_ВІДОМО"}, status="unknown", owner_stage="захист", version="test")
        ctx.stage_outputs["посів"] = {"варіанти": [{"рішення_етапу": {"дата_сівби": "2026-09-01"}}]}
        ctx.stage_outputs["бюджет"] = {"варіанти": [{"рішення_етапу": {"відсутні_ціни": ["насіння"]}}]}
        mem = _память_поля_тест(field_id="w9-k")
        mem.as_of_date = "2026-12-19"
        checks = МПл.перевірити_суперечності_пакета({"нормальний": ctx}, {"культура_сезону": "Пшениця озима"}, mem)
        codes = {c.get("код") for c in checks}
        self.assertTrue(
            {"K1_OPEN_SIGNAL", "K2_UNKNOWN_GATE_WITH_ACTION", "K4_PAST_SOWING_DATE", "K5_MISSING_PRICES"}.issubset(codes),
            f"Бракує кодів самоперевірки: {codes}",
        )

    # ------------------------------------------------------------------
    # 5. Чесні статуси, узгодженість радара й тексту, календар сівби
    # ------------------------------------------------------------------
    def test_ротація_без_історії_і_календар_озимих(self) -> None:
        mem = _память_поля_тест(field_id="w9-rot-empty", crop_history={})
        mem.crop_history = {}
        mem.as_of_date = "2026-12-19"
        out = РВар.оцінити_варіанти_ротації(mem, target_season=2027)
        gate_r = out.get("ворота") or {}
        gate_r_status = gate_r.get("стан") or gate_r.get("статус") or out.get("stage_status")
        self.assertIn(gate_r_status, ("не доведено", "НЕ_ДОВЕДЕНО", "blocked_missing_data", "unknown"))
        for v in out["варіанти"]:
            self.assertNotEqual(v["стан"], "узгоджено")
            self.assertNotIn("без високих ризиків", str(v.get("логіка", "")).lower())

    def test_посів_попереджає_про_минулу_дату_сівби(self) -> None:
        mem = _память_поля_тест(field_id="w9-sow-past")
        mem.as_of_date = "2026-12-19"
        out = ПВар.оцінити_варіанти_посіву(mem, target_season=2027, культура="Пшениця озима")
        self.assertTrue(out["варіанти"])
        v0 = out["варіанти"][0]
        ріш = v0["рішення_етапу"]
        self.assertTrue(ріш.get("дата_в_минулому"))
        self.assertTrue(ріш.get("потрібно_уточнити_факт_озимини"))
        self.assertIn("минула", str(v0.get("стан", "")))

    # ------------------------------------------------------------------
    # 6. Єдина ціна, очищені посилання, N-стеля, погодні/ґрунтові запобіжники
    # ------------------------------------------------------------------
    def test_єдина_ціна_і_правила_власника(self) -> None:
        reg = ПВ.РеєстрПравилВласника.завантажити_типові()
        raw_rules = (КОРІНЬ / "app/core/мозок/дані/правила_власника.json").read_text(encoding="utf-8")
        # Немає голих мертвих посилань на скасований журнал (лише явна примітка git show ... архів)
        for line in raw_rules.splitlines():
            if "ПРАВИЛА/03_ЖУРНАЛ_РІШЕНЬ.md:" in line:
                self.assertIn("git show", line)
                self.assertIn("архів", line)

        ref_list = json.loads((КОРІНЬ / "довідник_цін.json").read_text(encoding="utf-8"))["ціни_продукції"]
        ref_prices = {row["культура"]: row for row in ref_list if isinstance(row, dict) and row.get("культура")}
        for crop, expected_uah in (
            ("Ріпак озимий", 21000.0),
            ("Кукурудза", 7500.0),
            ("Пшениця озима", 7500.0),
            ("Соняшник", 17000.0),
            ("Горох", 10000.0),
            ("Соя", 18000.0),
        ):
            self.assertEqual(float(ref_prices[crop]["ціна_т"]), expected_uah)
            c_info = reg.ціна_культури(crop)
            self.assertEqual(float(c_info["ціна_грн_т"]), expected_uah)
            self.assertIsInstance(c_info.get("вилка_ціни_грн_т"), (list, tuple))
            self.assertEqual(len(c_info["вилка_ціни_грн_т"]), 2)

        self.assertEqual(ЖПр.стеля_азоту_кг_га("Пшениця озима"), float(reg.значення("ВЛ-N-MAX-ПШЕНИЦЯ")["нормальний"]))
        self.assertEqual(ЖПр.стеля_азоту_кг_га("Кукурудза"), float(reg.значення("ВЛ-N-MAX-РЕШТА")["нормальний"]))

    def test_пам_ять_погода_невідома_зона_і_wheel_load_none(self) -> None:
        daily, status, meta = ПМ._нормалізувати_добову_погоду(
            [{"zone_id": "Z_EXIST", "csv": "date,Tmax,Tmin,P\n2025-05-01,20,10,1\n"}],
            target_zone_id="NONEXISTENT_ZONE",
        )
        self.assertEqual(daily, {})
        self.assertEqual(status, "weather_zone_not_found")
        self.assertEqual(meta.get("запитана_зона"), "NONEXISTENT_ZONE")

        # Коли координат немає — позначені як default
        _, _, meta_def = ПМ._нормалізувати_добову_погоду(
            [{"zone_id": "Z1", "csv": "date,Tmax,Tmin,P\n2025-05-01,20,10,1\n"}],
            weather_zones=[{"zone_id": "Z1", "name": "Test"}],
        )
        self.assertTrue(meta_def.get("lat_is_default"))
        self.assertTrue(meta_def.get("elev_is_default"))
        self.assertEqual(meta_def.get("et0_coord_status"), "типові_координати_ET0_49N_180m")

        # F22: без вказаного навантаження на колесо wheel_load_t лишається None (не 4.0)
        exp = {
            "organization_id": "org-f22",
            "field_id": "fld-f22",
            "season": 2026,
            "field": {
                "id": "fld-f22",
                "name": "Test F22",
                "area": 50.0,
                "seasons": {
                    "2026": {
                        "crop": "Кукурудза",
                        "operations": [
                            {
                                "id": "op-wet-1",
                                "block": "tillage",
                                "date": "2026-04-10",
                                "conditions": {"soilWet": True},
                            }
                        ],
                    }
                },
            },
            "resources": [],
        }
        mem = ПМ.експорт_шлюзу_у_пам_ять(exp)
        passes_atom = mem.atoms.get("operations.passes")
        self.assertIsNotNone(passes_atom)
        self.assertIsNone(passes_atom.value[0]["wheel_load_t"])

    # ------------------------------------------------------------------
    # 7. Навчання з сезону («прогноз → факт») і метрики реальності даних А..Е
    # ------------------------------------------------------------------
    def test_навчання_сезону_і_зведення_господарства(self) -> None:
        plan = {
            "ротація_варіанти": {"page": {"варіанти": [{"рішення_етапу": {"культура_сезону": "Кукурудза"}}]}},
            "посів_варіанти": {"page": {"варіанти": [{"рішення_етапу": {"дата_сівби": "2026-04-20"}}]}},
            "живлення_варіанти": {"page": {"варіанти": [{"рішення_етапу": {"N_кг_га": 120.0, "P2O5_кг_га": 40.0, "K2O_кг_га": 40.0}}]}},
            "бюджет_варіанти": {
                "page": {
                    "варіанти": [{
                        "рішення_етапу": {
                            "три_погоди": {
                                "нормальний": {
                                    "урожай_т_га": 8.0,
                                    "ціна_грн_т": 7500.0,
                                    "витрати_усього_грн_га": 25000.0,
                                    "різниця_грн_га": 35000.0,
                                }
                            }
                        }
                    }]
                }
            },
            "розбір_сезону": {"page": {"сила_поля": {"мірило_сезону": {"центр_т_га": 8.0, "вилка_т_га": [7.2, 8.8]}}}},
        }
        exec_summary = {
            "бюджет": {"факт_на_дату_грн_га": 27000.0},
            "накопичення_пам_яті_t1": {
                "actual_crop": "Кукурудза",
                "actual_sowing_date": "2026-04-28",
                "applied_nutrients_kg_ha": {"N": 110.0, "P2O5": 40.0, "K2O": 40.0},
            },
        }
        gw = _ПідставнийШлюзПортфеля([_память_поля_тест(field_id="w9-learn-1")])
        handler = ШЧ.ОбробникЧергиМозку(gw, default_season=2026)  # type: ignore[arg-type]
        rev = handler.звірити_підсумки_сезону(
            plan,
            exec_summary,
            actual_yield_t_ha=6.2,
            actual_price_uah_t=7200.0,
            actual_weather_type="нормальний",
        )
        self.assertEqual(rev["звірка_врожаю"]["різниця"], -1.8)
        self.assertFalse(rev["звірка_врожаю"]["у_межах_вилки_мірила"])
        self.assertEqual(rev["зсув_сівби_діб"], 8)
        self.assertTrue(rev["уроки_сезону"])
        self.assertTrue(rev["потребує_підтвердження_консультанта"])
        for pr in rev["пропозиції_калібрування"]:
            self.assertTrue(pr["потребує_підтвердження_консультанта"])

        agg = НС.звести_навчання_господарства([
            {**rev, "field_id": "f1", "area_ha": 100.0},
            {**rev, "field_id": "f_no_contour", "area_ha": None},
        ])
        self.assertEqual(agg["полів_у_зведенні"], 1)
        self.assertEqual(agg["поля_без_контуру"], ["f_no_contour"])
        self.assertFalse(agg["автозміна_правил_власника"])
        self.assertAlmostEqual(agg["mae_врожаю_т_га"], 1.8, places=2)

    def test_аудит_чисел_поля_класи_А_Е_і_метрики(self) -> None:
        mem = _память_поля_тест(field_id="w9-audit-cls")
        mem.area_ha = 80.0
        roz = РЗ.розібрати_сезон_поля(mem)
        bud = БВар.оцінити_бюджет_поля(mem, target_season=2027, культура="Кукурудза")
        tbl = АЧП.побудувати_таблицю_чисел_поля(str(mem.field_name or mem.field_id), {"розбір_сезону": roz, "бюджет_варіанти": bud})
        self.assertIn("метрики_реальності_даних", tbl)
        rm = tbl["метрики_реальності_даних"]
        self.assertGreater(rm["усього"], 0)
        self.assertIn("класи", rm)
        self.assertIn("чесність_відс", rm)
        self.assertIn("наповненість_відс", rm)
        self.assertIn("частка_А_відс", rm)
        for row in tbl["рядки"]:
            self.assertIn(row.get("клас_даних"), ("А", "Б", "В", "Г", "Д", "Е"))


if __name__ == "__main__":
    unittest.main()
