# -*- coding: utf-8 -*-
"""Хвиля 7 · Пакет W7-B3: запобіжник аномальної ціни насіння, чесне None замість 0 грн/га
у 5 розв'язувачах та людський Звіт розбору поля і плану сезону для Власника.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.мозок import живлення_варіанти as ЖВ  # noqa: E402
from app.core.мозок import захист_варіанти as ЗХ  # noqa: E402
from app.core.мозок import збирання_варіанти as ЗБ  # noqa: E402
from app.core.мозок import звіт_поля_власника as ЗВ  # noqa: E402
from app.core.мозок import обробіток_варіанти as ОБ  # noqa: E402
from app.core.мозок import пам_ять as ПМ  # noqa: E402
from app.core.мозок import посів_варіанти as ПС  # noqa: E402

SITE_CODE = Path(r"C:\WORK D\FieldFactor_сайт_Antigravity\код")


def _make_memory(*, with_soil: bool = True) -> ПМ.FieldMemoryView:
    ring = [[[30.0, 50.0], [30.01, 50.0], [30.01, 50.01], [30.0, 50.01], [30.0, 50.0]]]
    zones = (
        [
            {"назва": "Зона 1", "площа_га": 20.0, "pH_H2O": 6.4, "OM": 2.8, "CEC": 15.0, "P_bray": 20.0, "P_метод": "bray1", "K": 140.0, "S": 10.0},
            {"назва": "Зона 2", "площа_га": 20.0, "pH_H2O": 5.5, "OM": 2.5, "CEC": 14.0, "P_bray": 15.0, "P_метод": "bray1", "K": 110.0, "S": 8.0},
        ]
        if with_soil
        else []
    )
    raw = {
        "organization": {"id": "org_w7b3", "name": "Тест W7-B3"},
        "field": {
            "id": "fld_w7b3",
            "name": "Тестове поле",
            "area_ha": 40.0,
            "geometry": {"type": "Polygon", "coordinates": ring},
            "soil": {"zones": zones, "pH_H2O": 6.0, "OM": 2.6} if with_soil else {},
            "seasons": {"2024": {"crop": "Пшениця озима", "yield": 5.5}, "2025": {"crop": "Кукурудза", "yield": 8.2}},
        },
    }
    mem = ПМ.експорт_шлюзу_у_пам_ять(raw, season=2025)
    mem.area_ha = 40.0
    mem.soil_zones = list(zones)
    mem.peer_yields_by_year = {2024: {"Пшениця озима": [5.5]}, 2025: {"Кукурудза": [8.2]}}
    return mem


class TestWave7B3OwnerReportAndMoneyGuards(unittest.TestCase):
    def test_01_seed_price_unit_sanity_guard_blocks_797k_uah_t(self) -> None:
        mem = _make_memory(with_soil=True)
        # Аномальна ціна (упаковка/п.о. помилково помічена як «кг» → 797 530 грн/т)
        bad_res = ПС.оцінити_варіанти_посіву(
            mem,
            культура="Соя",
            farm_resources=[
                {"name": "АСУКА", "kind": "seed", "price_uah": 797.53, "unit": "кг", "m1000_g": 170.0},
            ],
        )
        v_bad = bad_res["варіанти"][0]
        d_bad = v_bad["рішення_етапу"]
        self.assertIsNone(d_bad["ціна_т_грн"])
        self.assertIsNone(d_bad["вартість_насіння_грн_га"])
        self.assertIsNone(v_bad["гроші"]["базова_грн_га"])
        self.assertTrue(v_bad["гроші"]["без_ціни"])
        self.assertIn("перевірки одиниці", d_bad["статус_ціни"])

        # Реальна ціна сої 38 грн/кг → 38 000 грн/т (рахується коректно)
        ok_res = ПС.оцінити_варіанти_посіву(
            mem,
            культура="Соя",
            farm_resources=[
                {"name": "АСУКА", "kind": "seed", "price_uah": 38.0, "unit": "кг", "m1000_g": 170.0},
            ],
        )
        v_ok = ok_res["варіанти"][0]
        d_ok = v_ok["рішення_етапу"]
        self.assertEqual(d_ok["ціна_т_грн"], 38000.0)
        self.assertIsNotNone(d_ok["вартість_насіння_грн_га"])
        self.assertGreater(d_ok["вартість_насіння_грн_га"], 2000.0)
        self.assertIsNotNone(v_ok["гроші"]["базова_грн_га"])
        self.assertEqual(v_ok["гроші"]["без_ціни"], [])

    def test_02_step_solvers_never_output_zero_when_prices_missing(self) -> None:
        mem = _make_memory(with_soil=True)
        # 1. Посів без цін
        s2 = ПС.оцінити_варіанти_посіву(mem, культура="Кукурудза", farm_resources=[], op_rates=[])["варіанти"][0]
        self.assertIsNone(s2["гроші"]["базова_грн_га"])
        self.assertTrue(s2["гроші"]["без_ціни"])

        # 2. Живлення без цін добрив
        s3 = ЖВ.оцінити_варіанти_живлення(mem, культура="Кукурудза", методика="WARD", farm_resources=[])["варіанти"][0]
        self.assertIsNone(s3["гроші"]["базова_грн_га"])
        self.assertTrue(s3["гроші"]["без_ціни"])

        # 3. Захист без цін препаратів
        s4 = ЗХ.оцінити_варіанти_захисту(mem, культура="Кукурудза", farm_resources=[])["варіанти"][0]
        self.assertIsNone(s4["гроші"]["базова_грн_га"])
        self.assertTrue(s4["гроші"]["без_ціни"])

        # 4. Обробіток без тарифів робіт
        s5 = ОБ.оцінити_варіанти_обробітку(mem, культура="Кукурудза", op_rates=[])["варіанти"][0]
        self.assertIsNone(s5["гроші"]["базова_грн_га"])
        self.assertTrue(s5["гроші"]["без_ціни"])

        # 5. Збирання без тарифів робіт
        s6 = ЗБ.оцінити_варіанти_збирання(mem, культура="Кукурудза", op_rates=[])["варіанти"][0]
        self.assertIsNone(s6["гроші"]["базова_грн_га"])
        self.assertTrue(s6["гроші"]["без_ціни"])

    def test_03_owner_report_grouped_causes_and_weather_decomposition(self) -> None:
        profs = {
            "розбір_сезону": {
                "поле": {"field_name": "Карпівці", "crop": "Пшениця озима", "season": 2026, "area_ha": 100.0},
                "сила_поля": {
                    "факт_т_га": 4.24,
                    "ціна_культури": {"ціна_грн_т": 7500},
                    "щорічний_тягар_кислотності_в_мірилі": {
                        "втрата_в_мірилі_т_га": 1.21,
                        "втрата_в_мірилі_грн_га": 9075,
                        "рівень_за_поточного_ph_т_га": 4.76,
                        "рівень_за_некислого_ph_т_га": 5.97,
                    },
                },
                "особливості_поля": [{"текст": "Кисла реакція ґрунту — pH 5,2"}],
                "три_дії": [{"місце": 1, "назва": "Вапнування кислих зон", "опис": "1-й прохід 0,8 т/га", "вартість_грн_га": 6339}],
            },
            "ротація_варіанти": {"варіанти": [{"рішення_етапу": {"культура_сезону": "Кукурудза", "попередник": "Пшениця озима"}}]},
            "посів_варіанти": {"варіанти": [{"рішення_етапу": {"культура": "Кукурудза", "вартість_посіву_грн_га": 5100}, "гроші": {"базова_грн_га": 5100, "без_ціни": []}}]},
            "живлення_варіанти": {"варіанти": [{"рішення_етапу": {"N_кг_га": 85, "P2O5_кг_га": 10, "K2O_кг_га": 90, "вартість_живлення_грн_га": 13800}, "гроші": {"базова_грн_га": 13800, "без_ціни": []}}]},
            "бюджет_варіанти": {"варіанти": [{"рішення_етапу": {
                "культура": "Кукурудза",
                "три_погоди": {
                    "сухий": {"виручка_грн_га": 43000, "витрати_усього_грн_га": 30000, "різниця_грн_га": 13000},
                    "нормальний": {"виручка_грн_га": 52000, "витрати_усього_грн_га": 32000, "різниця_грн_га": 20000},
                    "вологий": {"виручка_грн_га": 56000, "витрати_усього_грн_га": 33000, "різниця_грн_га": 23000},
                },
                "інтелектуальна_віддача_плану": {"вилка_грн_га": [7200, 9000]},
            }}]},
        }
        wx_asm = {
            "мірило_звичайного_року_т_га": 5.45,
            "факт_т_га": 4.24,
            "мірило_сезону": {
                "центр": 4.76, "низ": 3.01, "верх": 5.61,
                "джерело": "коло 2 — таблиця клімату",
                "упевненість": "низька",
                "погода_року": {"центр": 0.69, "низ": 0.65, "верх": 0.79, "режим": "фазна модель"},
            },
        }
        rep = ЗВ.побудувати_звіт_поля_власника("Карпівці", profs, господарство="Агроінвест", площа_га=100.0, має_аналіз_ґрунту=True, збірка_погоди=wx_asm)
        self.assertEqual(rep["головне"]["мірило_т_га"], "4,76 т/га")
        self.assertEqual(rep["головне"]["розрив_т_га"], "0,52 т/га")
        groups = [c["група"] for c in rep["причини_втрат_групи"]]
        self.assertEqual(len(groups), 5)
        self.assertTrue(any("Погода року" in g for g in groups))
        self.assertTrue(any("Агрохімія" in g for g in groups))
        self.assertTrue(any("Фізика" in g for g in groups))
        self.assertTrue(any("Технологія" in g for g in groups))
        self.assertTrue(any("Не з'ясовано" in g for g in groups))
        self.assertIn("до Різниці не додається", rep["план_і_бюджет"]["інтелектуальна_віддача"])

    def test_04_owner_report_zero_jargon_and_zero_forbidden_vocab(self) -> None:
        dirty = {
            "розбір_сезону": {
                "поле": {"crop": "Кукурудза", "season": 2026},
                "сила_поля": {"факт_т_га": 6.0},
                "особливості_поля": [{"текст": "Норма за правилом (ЖВ-001) з живлення_лп.py та ref:ai_requires_hybrid_tech[florasulam|Пшениця]"}],
                "три_дії": [{"місце": 1, "назва": "Дія (DEC-145)", "опис": "Перевірити ref:hybrid_herbicide_tech[Емеріко]"}],
            },
            "ротація_варіанти": {
                "варіанти": [{
                    "рішення_етапу": {"культура_сезону": "Кукурудза"},
                    "що_зібрати": [{"як": "Внести історію культур", "код_E": "E1", "VoI_біт": 259.26, "коли": "до сівби"}],
                }],
            },
        }
        rep = ЗВ.побудувати_звіт_поля_власника("Поле тест", dirty, господарство="Тест")
        html_doc = ЗВ.рендерити_html_звіт_власника([rep])
        vis = re.sub(r"<style[^>]*>.*?</style>", "", html_doc, flags=re.DOTALL | re.IGNORECASE)
        vis = re.sub(r"<script[^>]*>.*?</script>", "", vis, flags=re.DOTALL | re.IGNORECASE)
        vis = re.sub(r"<details[^>]*>.*?</details>", "", vis, flags=re.DOTALL | re.IGNORECASE)
        vis_txt = re.sub(r"<[^>]+>", " ", vis)
        for bad in (r"\{", r"\}", r"VoI[_\s-]*біт", r"ref:", r"\bЖВ-\d+\b", r"\.py\b", r"прибут", r"скаут"):
            self.assertIsNone(re.search(bad, vis_txt, flags=re.IGNORECASE), msg=f"Знайдено сміття {bad!r} у видимому HTML")

    def test_05_owner_report_partial_data_honest_unknowns(self) -> None:
        profs = {
            "розбір_сезону": {"поле": {"season": 2026}, "сила_поля": {}},
            "живлення_варіанти": {"варіанти": [{"рішення_етапу": {"торф_правило_Mn_Cu": True}, "гроші": {"базова_грн_га": 0, "без_ціни": []}}]},
            "обробіток_варіанти": {"варіанти": [{"рішення_етапу": {"операції": [{"назва": "Лущення"}]}, "гроші": {"базова_грн_га": 0, "без_ціни": []}}]},
            "збирання_варіанти": {"варіанти": [{"рішення_етапу": {"назва_варіанта": "Власний комбайн"}, "гроші": {"базова_грн_га": 0, "без_ціни": []}}]},
        }
        rep = ЗВ.побудувати_звіт_поля_власника("Воронів 1", profs, господарство="Королівське агро", архетип="торфове", має_аналіз_ґрунту=True)
        self.assertTrue(rep["план_і_бюджет"]["частковий_бюджет"])
        costs = {r["крок"]: r["вартість"] for r in rep["план_і_бюджет"]["рядки_плану"]}
        for step_lbl in ("2. Посів", "3. Живлення і вапнування", "4. Захист", "5. Обробіток", "6. Збирання"):
            self.assertEqual(costs[step_lbl], "немає даних", msg=f"{step_lbl} показав {costs[step_lbl]} замість «немає даних»")

    def test_06_live_and_release_boundaries_untouched(self) -> None:
        books = json.loads((ROOT / "app" / "core" / "довідники" / "живлення_книги.json").read_text(encoding="utf-8"))
        rows = books["таблиці"]["crops"]["рядки"]
        cap_by_crop = {str(r[0]).lower(): r[12] for r in rows if len(r) > 12}
        self.assertEqual(cap_by_crop.get("corn"), 90)
        self.assertEqual(cap_by_crop.get("wheat"), 90)
        site_repo = SITE_CODE.parent
        if (site_repo / ".git").exists():
            r_git = subprocess.run(
                ["git", "-C", str(site_repo), "status", "--short", "--", "код/release"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(r_git.returncode, 0, msg=r_git.stderr)
            self.assertEqual(r_git.stdout.strip(), "", msg=f"Зміни в код/release/: {r_git.stdout}")


if __name__ == "__main__":
    unittest.main()
