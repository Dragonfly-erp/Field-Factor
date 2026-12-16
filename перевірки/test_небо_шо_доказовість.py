# -*- coding: utf-8 -*-
"""Обов'язкові тести Хвилі 2.5 (§7.1.1 Постанови `10_матриця_3D/ПОСТАНОВА_ДЛЯ_ВИКОНАВЦЯ.md`).

Перевіряє:
1. Анти-шаблонну сторожу (4 шари `origin_layer`, `taxon_family_prior` не входить у `verified_species_%`,
   нуль шаблонного обстеження, нуль `апріорі_база` та хардкоду в коді двигуна);
2. Біологічну ізоляцію кластерів у `стан_у_часі` (пшениця піднімає `take_all` і знижує `sclerotinia`/`plasmodiophora`);
3. Фізику післядії `DT50 × pH × опади` (сульфонілсечовина при pH 7.6 + сухий рік суворіша за pH 5.8 + вологий рік);
4. Канонічні ваги `ваги.py` (конфлікт свідчень `c_суп >= 0.65` -> `КОНФЛІКТ` з вилкою; відсутність pH не знижує
   упевненість по шкідливій черепашці, але знижує по килі ріпаку);
5. Живу вісь `резистентність` (`HRAC / FRAC / IRAC` на 2–3 поспіль внесеннях однієї групи дії).
"""
from __future__ import annotations

import ast
import pathlib
import unittest

from app.core.мозок import небо_ротації as НР


class TestНебоШОДоказовістьХвиля25(unittest.TestCase):
    def test_1_антишаблонна_сторожа_та_4_шари_провенансу(self) -> None:
        небо = НР.завантажити_небо()
        self.assertEqual(небо["version"], "небо_ротації/2.5-evidence")
        self.assertEqual(len(небо["tables_26_inventory"]), 26)
        self.assertNotIn("апріорі_база", небо["модель_ризику"])

        cov = небо["coverage_4_layers_main7"]["_разом"]
        # `taxon_family_prior` СТРОГО виключено з `verified_species_%`
        expected_ver = round((cov["db_snapshot"] + cov["verified_literature"]) / cov["клітинок"] * 100, 1)
        self.assertEqual(cov["verified_species_%"], expected_ver)
        self.assertGreater(cov["taxon_family_prior"], 0)
        self.assertLess(cov["verified_species_%"], cov["with_taxon_prior_%"])

        # Жодної 103-карткової заглушки «Візуальний діагональний облік рослин/листків...»
        for card in небо["sho_cards"]:
            mon = str((card.get("обстеження_і_фази") or {}).get("моніторинг") or "")
            self.assertNotIn("Візуальний діагональний облік рослин/листків або пастки згідно з методикою IOR-PIB", mon)

        # AST-перевірка: у `небо_ротації.py` немає захардкоджених назв культур або списку років [2027, 2028, 2029]
        src_path = pathlib.Path(НР.__file__).resolve()
        tree = ast.parse(src_path.read_text(encoding="utf-8"), filename=src_path.name)
        body_nodes = tree.body[1:] if (tree.body and isinstance(tree.body[0], ast.Expr)) else tree.body
        заборонені_культури = ("кукурудза", "пшениця озима", "соняшник", "ріпак озимий", "люцерна", "цукровий буряк")
        for node in ast.walk(ast.Module(body=body_nodes, type_ignores=[])):
            if isinstance(node, ast.Constant):
                if isinstance(node.value, str):
                    low = node.value.lower()
                    for bad in заборонені_культури:
                        self.assertNotIn(bad, low)
                elif isinstance(node.value, int) and not isinstance(node.value, bool):
                    self.assertNotIn(node.value, {2027, 2028, 2029})

    def test_2_біологічна_ізоляція_кластерів_у_стані_в_часі(self) -> None:
        # Після ріпаку (2025) й соняшнику (2026) сіємо 3 роки Пшеницю озиму (2027–2029):
        # `take_all` зростає, а `sclerotinia` та `plasmodiophora` МОНОТОННО СПАДАЮТЬ!
        оц = НР.оцінити_ризики_неба(
            культура="Пшениця озима",
            попередник="Соняшник",
            історія={2025: "Ріпак озимий", 2026: "Соняшник"},
            рік_плану=2027,
            роки_плану=[2027, 2028, 2029],
            планові_культури={2027: "Пшениця озима", 2028: "Пшениця озима", 2029: "Пшениця озима"},
        )
        st = оц["стан_у_часі"]
        self.assertEqual(len(st), 3)

        take_27 = st[0]["inoculum_pools"]["take_all"]
        take_28 = st[1]["inoculum_pools"]["take_all"]
        take_29 = st[2]["inoculum_pools"]["take_all"]
        self.assertLess(take_27, take_28)
        self.assertLess(take_28, take_29)

        scl_27 = st[0]["inoculum_pools"]["sclerotinia"]
        scl_28 = st[1]["inoculum_pools"]["sclerotinia"]
        scl_29 = st[2]["inoculum_pools"]["sclerotinia"]
        self.assertGreater(scl_27, scl_28)
        self.assertGreater(scl_28, scl_29)

        pl_27 = st[0]["inoculum_pools"]["plasmodiophora"]
        pl_28 = st[1]["inoculum_pools"]["plasmodiophora"]
        pl_29 = st[2]["inoculum_pools"]["plasmodiophora"]
        self.assertGreater(pl_27, pl_28)
        self.assertGreater(pl_28, pl_29)

    def test_3_фізика_післядії_DT50_pH_опади(self) -> None:
        журнал = [{"речовина": "метсульфурон-метил", "сезон": 2026, "місяців_до_сівби": 11}]
        # Лужний ґрунт pH 7.6 + сухий рік -> повільний розпад сульфонілсечовини
        лужний_сухий = НР.оцінити_післядію_фізико_хімічно(
            журнал_ззр=журнал,
            культура="Соняшник",
            рік_плану=2027,
            ph_ґрунту=7.6,
            ор_відс=1.8,
            сценарій_погоди="сухий",
            обробіток="no_till",
        )
        # Слабокислий ґрунт pH 5.8 + вологий рік + оранка -> швидкий гідроліз та розбавлення
        кислий_вологий = НР.оцінити_післядію_фізико_хімічно(
            журнал_ззр=журнал,
            культура="Соняшник",
            рік_плану=2027,
            ph_ґрунту=5.8,
            ор_відс=3.5,
            сценарій_погоди="вологий",
            обробіток="оранка",
        )
        p_alk = next(iter(лужний_сухий["пули_залишків"].values()))
        p_acid = next(iter(кислий_вологий["пули_залишків"].values()))
        self.assertGreater(p_alk["dt50_еф_днів"], p_acid["dt50_еф_днів"])
        self.assertGreater(p_alk["residual_fraction"], p_acid["residual_fraction"])
        self.assertGreaterEqual(лужний_сухий["ризик_бал"], кислий_вологий["ризик_бал"])

    def test_4_ваги_конфлікт_свідчень_та_незалежність_упевненості_від_нерелевантного_pH(self) -> None:
        # 4а. Суперечливі свідчення по Sclerotinia (візуальний огляд D4 +1 vs незалежний ПЛР-протокол лабораторії D4 -1) -> КОНФЛІКТ із вилкою
        суперечливі_обстеження = [
            {"origin_group_id": "scout_1", "джерело_ід": "scout_field_a", "шо": "sclerotinia", "D": "D4", "sign": 1, "опис": "Виявлено рясні склероції при огляді"},
            {"origin_group_id": "lab_pcr_1", "протокол": "PCR-2026-99", "лабораторія": "АгроЛаб", "шо": "sclerotinia", "D": "D4", "sign": -1, "опис": "ПЛР та промивка ґрунту: життєздатних склероцій 0"},
        ]
        оц_конф = НР.оцінити_ризики_неба(
            культура="Соя",
            попередник="Пшениця озима",
            історія={2025: "Кукурудза", 2026: "Пшениця озима"},
            рік_плану=2027,
            обстеження_поля=суперечливі_обстеження,
        )
        scl = next(x for x in оц_конф["усі_оцінені_шо"] if "sclerotinia" in str(x.get("латина") or "").lower())
        self.assertTrue(scl["конфлікт"])
        self.assertGreaterEqual(scl["індекс_суперечності"], 0.65)
        self.assertEqual(scl["рівень"], "КОНФЛІКТ")
        self.assertIsInstance(scl["вилка_конфлікту"], list)
        self.assertLess(scl["вилка_конфлікту"][0], scl["вилка_конфлікту"][1])

        # 4б. Відсутність pH НЕ знижує впевненість U(p) по шкідливій черепашці (Eurygaster integriceps), але ЗНИЖУЄ по килі ріпаку (Plasmodiophora brassicae)!
        оц_пш_без_ph = НР.оцінити_ризики_неба(культура="Пшениця озима", попередник="Соя", історія={2025: "Кукурудза", 2026: "Соя"}, рік_плану=2027, ph_ґрунту=None)
        оц_пш_з_ph = НР.оцінити_ризики_неба(культура="Пшениця озима", попередник="Соя", історія={2025: "Кукурудза", 2026: "Соя"}, рік_плану=2027, ph_ґрунту=6.5)
        u_eur_no = next(x["упевненість_частка"] for x in оц_пш_без_ph["усі_оцінені_шо"] if "eurygaster integriceps" in str(x.get("латина") or "").lower())
        u_eur_ph = next(x["упевненість_частка"] for x in оц_пш_з_ph["усі_оцінені_шо"] if "eurygaster integriceps" in str(x.get("латина") or "").lower())
        self.assertEqual(u_eur_no, u_eur_ph)

        оц_ріп_без_ph = НР.оцінити_ризики_неба(культура="Ріпак озимий", попередник="Пшениця озима", історія={2025: "Соя", 2026: "Пшениця озима"}, рік_плану=2027, ph_ґрунту=None)
        оц_ріп_з_ph = НР.оцінити_ризики_неба(культура="Ріпак озимий", попередник="Пшениця озима", історія={2025: "Соя", 2026: "Пшениця озима"}, рік_плану=2027, ph_ґрунту=5.2)
        u_pl_no = next(x["упевненість_частка"] for x in оц_ріп_без_ph["усі_оцінені_шо"] if "plasmodiophora" in str(x.get("латина") or "").lower())
        u_pl_ph = next(x["упевненість_частка"] for x in оц_ріп_з_ph["усі_оцінені_шо"] if "plasmodiophora" in str(x.get("латина") or "").lower())
        self.assertLess(u_pl_no, u_pl_ph)

    def test_5_жива_вісь_резистентності_HRAC_FRAC(self) -> None:
        журнал_повтор = [
            {"речовина": "трибенурон-метил", "сезон": 2024},
            {"речовина": "нікосульфурон", "сезон": 2025},
            {"речовина": "імазамокс", "сезон": 2026},
        ]
        журнал_ротація = [
            {"речовина": "гліфосат", "сезон": 2024},
            {"речовина": "бентазон", "сезон": 2026},
        ]
        рез_повт = НР.оцінити_резистентність_moa(журнал_ззр=журнал_повтор, рік_плану=2027)
        рез_рот = НР.оцінити_резистентність_moa(журнал_ззр=журнал_ротація, рік_плану=2027)
        self.assertGreater(рез_повт["ризик_бал"], рез_рот["ризик_бал"])
        self.assertIn("HRAC:2", рез_повт["заборонити_соло_групи"])
        self.assertEqual(рез_рот["заборонити_соло_групи"], [])


if __name__ == "__main__":
    unittest.main()
