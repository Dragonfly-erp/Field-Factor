# -*- coding: utf-8 -*-
"""Тести C1 (контракт розв'язувача), C2.1 («ротація_варіанти») та Хвилі 2 «Неба ротації v3»."""
from __future__ import annotations

import ast
import pathlib
import unittest

from app.core import контракт_розвязувача as КР
from app.core.мозок import небо_ротації as НР
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import ротація_варіанти as РВар


def _тестова_память(порожня: bool = False) -> ПМ.FieldMemoryView:
    return ПМ.FieldMemoryView(
        organization_id="org-test",
        farm_name="Тестове господарство",
        field_id="field-rot-1",
        field_name="Поле 1 (Тест)",
        season=2026,
        as_of_date="2026-12-15",
        memory_revision=1,
        area_ha=120.0,
        atoms={},
        crop_history={} if порожня else {2024: "Пшениця озима", 2025: "Соняшник", 2026: "Кукурудза"},
        yield_history={} if порожня else {2024: {"yield_t_ha": 5.5}, 2025: {"yield_t_ha": 2.8}, 2026: {"yield_t_ha": 8.0}},
        peer_yields_by_year={},
        peer_records_by_year={},
        soil_zones=[] if порожня else [{"зона": "1", "площа_га": 120.0, "pH": 6.2}],
        soil_raw_for_core=None,
        daily_weather_for_core={},
        weather_summary={},
        satellite_for_core={},
        farm_prices={"Кукурудза": 7500, "Пшениця озима": 7500, "Соняшник": 17000, "Соя": 18000, "Ріпак озимий": 21000, "Горох": 10000},
    )


class TestC1ТаРотаціяВаріанти(unittest.TestCase):
    def test_контракт_розвязувача_та_відтворюваність(self) -> None:
        mem = _тестова_память(порожня=False)
        res1 = РВар.оцінити_варіанти_ротації(mem, target_season=2027)
        res2 = РВар.оцінити_варіанти_ротації(mem, target_season=2027)

        self.assertEqual(res1["profile"], "ротація_варіанти")
        self.assertEqual(res1["відбиток"], res2["відбиток"])
        self.assertGreaterEqual(len(res1["варіанти"]), 1)
        self.assertLessEqual(len(res1["варіанти"]), 3)
        self.assertIn("page", res1)
        self.assertIn("why", res1)

        for var in res1["варіанти"]:
            self.assertEqual(КР.бракує_запису(var), [])
            self.assertIn("радар_неба", var)
            self.assertEqual(len(var["радар_неба"]), 17)
            self.assertIn("ризики", var)
            self.assertIn("упевненість", var)
            self.assertIn("що_зібрати", var)
            self.assertIn("передбачено_не_підключено", var)
            self.assertIn("стан_у_часі", var)
            self.assertGreater(var["кількість_релевантних_шо"], 0)
            self.assertIn("жертва_коня", var)

    def test_порожня_історія_не_падає(self) -> None:
        mem = _тестова_память(порожня=True)
        res = РВар.оцінити_варіанти_ротації(mem, target_season=2027)
        self.assertEqual(res["profile"], "ротація_варіанти")
        self.assertIn("допуск", res)
        self.assertIn("ворота", res)

    def test_хвиля2_а_ґрунтовий_шо_перерва_більша_за_роки_виживання(self) -> None:
        """(а) Ґрунтовий ШО з перервою більшою за роки виживання -> ризик істотно падає."""
        # 1) Склеротиніоз (виживання склероцій до 8 р.) на соняшнику: повтор vs перерва 1 р. vs перерва > 8 р.
        оц_повтор = НР.оцінити_ризики_неба(
            культура="Соняшник",
            попередник="Ріпак озимий",
            історія={2026: "Ріпак озимий"},
            рік_плану=2027,
        )
        оц_у_межах = НР.оцінити_ризики_неба(
            культура="Соняшник",
            попередник="Пшениця озима",
            історія={2024: "Соя", 2025: "Кукурудза", 2026: "Пшениця озима"},
            рік_плану=2027,
        )
        оц_після_виживання = НР.оцінити_ризики_неба(
            культура="Соняшник",
            попередник="Пшениця озима",
            історія={
                2017: "Соняшник",
                2018: "Пшениця озима",
                2019: "Кукурудза",
                2020: "Ячмінь",
                2021: "Кукурудза",
                2022: "Пшениця озима",
                2023: "Кукурудза",
                2024: "Пшениця озима",
                2025: "Кукурудза",
                2026: "Пшениця озима",
            },
            рік_плану=2027,
        )

        def _бал_склеротинії(оц: dict) -> float:
            for item in оц["усі_оцінені_шо"]:
                if "sclerotinia" in str(item.get("латина") or "").lower():
                    return float(item["ризик_бал"])
            self.fail("Картку Sclerotinia sclerotiorum не знайдено серед оцінених ШО соняшнику")

        b_rep = _бал_склеротинії(оц_повтор)
        b_mid = _бал_склеротинії(оц_у_межах)
        b_long = _бал_склеротинії(оц_після_виживання)
        self.assertGreater(b_rep, b_mid)
        self.assertGreater(b_mid, b_long)
        self.assertLess(b_long, 0.18, "Після перерви >8 років не-хазяїв ризик білої гнилі має впасти до незначного")

    def test_хвиля2_б_нема_історії_низька_упевненість_та_що_зібрати(self) -> None:
        """(б) Нема історії поля -> упевненість 'низька', а відсутні свідчення записані в 'що_зібрати'."""
        оц = НР.оцінити_ризики_неба(
            культура="Пшениця озима",
            попередник=None,
            історія={},
            рік_плану=2027,
            ph_ґрунту=None,
            журнал_ззр=None,
        )
        self.assertEqual(оц["упевненість"], "низька")
        self.assertLess(оц["упевненість_частка"], 0.40)
        канали_зібрати = {x["канал"] for x in оц["що_зібрати"]}
        self.assertIn("історія_культур", канали_зібрати)
        self.assertIn("ґрунт_pH_аналіз", канали_зібрати)
        self.assertIn("журнал_ззр", канали_зібрати)
        self.assertGreaterEqual(len(оц["передбачено_не_підключено"]), 3)

    def test_хвиля2_в_сухий_вологий_сценарій_змінює_ризик_за_карткою(self) -> None:
        """(в) Сухий/вологий сценарій змінює ризик протилежно для вологолюбних і посухолюбних ШО за умовами їхніх карток."""
        іст = {2024: "Соя", 2025: "Пшениця озима", 2026: "Ріпак озимий"}
        оц_вол = НР.оцінити_ризики_неба(
            культура="Соя",
            попередник="Ріпак озимий",
            історія=іст,
            рік_плану=2027,
            сценарій_погоди="вологий",
        )
        оц_сух = НР.оцінити_ризики_неба(
            культура="Соя",
            попередник="Ріпак озимий",
            історія=іст,
            рік_плану=2027,
            сценарій_погоди="сухий",
        )

        мапа_вол = {str(x["латина"]).lower(): float(x["ризик_бал"]) for x in оц_вол["усі_оцінені_шо"]}
        мапа_сух = {str(x["латина"]).lower(): float(x["ризик_бал"]) for x in оц_сух["усі_оцінені_шо"]}

        # Вологолюбна біла гниль (Sclerotinia sclerotiorum): у вологий рік ризик вищий, ніж у сухий
        scl_key = next(k for k in мапа_вол if "sclerotinia" in k)
        self.assertGreater(мапа_вол[scl_key], мапа_сух[scl_key])

        # Посухолюбна вугільна гниль (Macrophomina phaseolina) та павутинний кліщ (Tetranychus): у сухий рік ризик вищий!
        dry_keys = [k for k in мапа_сух if (k == "macrophomina phaseolina" or "tetranychus" in k)]
        self.assertGreaterEqual(len(dry_keys), 2, "Серед ШО сої мають бути Macrophomina phaseolina та Tetranychus")
        for dk in dry_keys:
            self.assertGreater(мапа_сух[dk], мапа_вол[dk])

    def test_хвиля2_г_жодних_захардкоджених_культур_хазяїв_чи_років_у_коді(self) -> None:
        """(г) AST-сканування коду двигуна `небо_ротації.py` та `ротація_варіанти.py`: нуль захардкоджених культур/хазяїв/років."""
        мозок_тека = pathlib.Path(НР.__file__).resolve().parent
        заборонені_слова = (
            "кукурудз",
            "пшениц",
            "соняшник",
            "соя",
            "ріпак",
            "ячмін",
            "горох",
            "люцерн",
            "буряк",
            "sclerotinia",
            "fusarium",
            "orobanche",
            "diabrotica",
            "gaeumannomyces",
        )
        заборонені_роки = {2027, 2028, 2029}

        for fname in ("небо_ротації.py", "ротація_варіанти.py"):
            src = (мозок_тека / fname).read_text(encoding="utf-8")
            tree = ast.parse(src, filename=fname)
            # Ігноруємо лише модульний docstring (перший Expr у тілі модуля)
            body_nodes = tree.body[1:] if (tree.body and isinstance(tree.body[0], ast.Expr)) else tree.body
            for node in ast.walk(ast.Module(body=body_nodes, type_ignores=[])):
                if isinstance(node, ast.Constant):
                    if isinstance(node.value, str):
                        low = node.value.lower()
                        for bad in заборонені_слова:
                            self.assertNotIn(
                                bad,
                                low,
                                f"У {fname} знайдено захардкоджену назву культури/ШО {bad!r} у рядку {node.value!r}",
                            )
                    elif isinstance(node.value, int) and not isinstance(node.value, bool):
                        self.assertNotIn(
                            node.value,
                            заборонені_роки,
                            f"У {fname} знайдено захардкоджений рік плану {node.value}",
                        )


if __name__ == "__main__":
    unittest.main()
