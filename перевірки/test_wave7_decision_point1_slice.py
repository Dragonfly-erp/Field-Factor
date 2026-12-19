# -*- coding: utf-8 -*-
"""Хвиля 7 · W7-B1: Автотести підготовки Точки рішення №1 (6 контрольних полів, Варіант 1)."""
from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import openpyxl

CORE_ROOT = Path(__file__).resolve().parents[1]
if str(CORE_ROOT) not in sys.path:
    sys.path.insert(0, str(CORE_ROOT))

from app.core.мозок import аудит_чисел_поля as АЧ  # noqa: E402
from app.core.мозок import виконання_сезону as ВС  # noqa: E402

SITE_CANDIDATES = (
    Path(r"C:\WORK D\FieldFactor_сайт_Antigravity\код"),
    Path(r"C:\WORK D\FieldFactor_сайт\код"),
)


def _find_site() -> Path:
    for p in SITE_CANDIDATES:
        if p.is_dir() and (p / "field-card-brain.js").is_file():
            return p
    raise FileNotFoundError("Не знайдено теку сайту FieldFactor.")


def _sample_six_fields_bundle() -> list[dict]:
    def _full_profiles(
        *,
        crop: str,
        yld: float,
        n: float,
        p: float,
        k: float,
        k_cap: float = 90.0,
        peat: bool = False,
        soil: bool = True,
        partial: bool = False,
    ) -> dict:
        return {
            "розбір_сезону": {
                "сила_поля": {
                    "I": 0.94 if yld >= 7.0 else 0.72,
                    "мірило_сезону": {"центр_т_га": 8.0},
                    "факт_т_га": yld,
                    "керований_розрив": {"грн_га": 4200 if yld < 8.0 else 0},
                    "вплив_погоди": {"грн_га": -1100},
                },
                "немає_в_базі": [] if soil else ["лабораторний аналіз ґрунту"],
            },
            "ротація_варіанти": {
                "варіанти": [{"рішення_етапу": {"культура": crop, "попередник": "Пшениця озима", "ризик_сівозміни": "низький"}}],
            },
            "посів_варіанти": {
                "варіанти": [{
                    "рішення_етапу": {
                        "гібрид": "ДКС 3972",
                        "норма_насінин_га": 75000,
                        "норма_по_га": 0.938,
                        "вартість_посіву_грн_га": 6400,
                    },
                }],
            },
            "живлення_варіанти": {
                "варіанти": [{
                    "рішення_етапу": {
                        "N_кг_га": n if soil else None,
                        "P2O5_кг_га": p if soil else None,
                        "K2O_кг_га": k if soil else None,
                        "вапно_кг_га": 0 if soil else None,
                        "є_аналіз_ґрунту": soil,
                        "мікроелементи_і_mg": {"торф_правило_Mn_Cu": peat, "внесено_листково": []},
                        "vra_зони": {
                            "статус": "готово_до_карти_завдання" if soil else "не_пораховано",
                            "кількість_зон": 4 if soil else 0,
                            "обмеження_стелі": {
                                "N_стеля_кг_га": 110.0,
                                "K2O_стеля_книги_кг_га": k_cap,
                                "K2O_стеля_джерело": "живлення_книги.json → crops._CAPK",
                                "примітка": f"K₂O на стелі книги SWAT ({k_cap:g} кг/га)" if soil and k >= k_cap else None,
                            },
                        },
                        "вартість_живлення_грн_га": 9800 if soil else None,
                    },
                }],
            },
            "захист_варіанти": {
                "варіанти": [{
                    "рішення_етапу": {
                        "заходи_5": [{"назва": "Гербіцид"}, {"назва": "Фунгіцид"}],
                        "базова_вартість_грн_га": 5200,
                        "можлива_вартість_грн_га": 1800,
                        "phi_макс_днів": 60,
                    },
                }],
            },
            "обробіток_варіанти": {
                "варіанти": [{
                    "рішення_етапу": {
                        "кількість_операцій": 3,
                        "вартість_обробітку_грн_га": 4100,
                        "пальне_л_га": 28.5,
                    },
                }],
            },
            "збирання_варіанти": {
                "варіанти": [{
                    "рішення_етапу": {
                        "планова_урожайність_т_га": yld,
                        "вартість_збирання_грн_га": 3900,
                    },
                }],
            },
            "бюджет_варіанти": {
                "варіанти": [{
                    "рішення_етапу": {
                        "частковий_бюджет": partial,
                        "три_погоди": {
                            "нормальний": {
                                "витрати_грн_га": 29400 if not partial else None,
                                "виручка_грн_га": 62000 if not partial else 62000,
                                "різниця_грн_га": 32600 if not partial else None,
                                "причина_неповної_різниці": "немає аналізу ґрунту" if partial else None,
                            },
                            "сухий": {"різниця_грн_га": 18000 if not partial else None},
                            "вологий": {"різниця_грн_га": 36500 if not partial else None},
                        },
                        "інтелектуальна_віддача_плану": {"вилка_грн_га": [1200, 2900]},
                    },
                }],
            },
        }

    return [
        {"назва_поля": "Агроінвест · Макс історія", "господарство": "Агроінвест", "архетип": "макс. історія + аналізи", "площа_га": 104.9, "має_аналіз_ґрунту": True, "профілі": _full_profiles(crop="Кукурудза", yld=8.9, n=85.1, p=15.0, k=90.0)},
        {"назва_поля": "Королівське · Торфове", "господарство": "Королівське Агро", "архетип": "торфове (OM ≥ 15%)", "площа_га": 41.2, "має_аналіз_ґрунту": True, "профілі": _full_profiles(crop="Кукурудза", yld=7.4, n=62.0, p=22.0, k=90.0, peat=True)},
        {"назва_поля": "Королівське · Мінеральне", "господарство": "Королівське Агро", "архетип": "неторфове (мінеральне)", "площа_га": 38.6, "має_аналіз_ґрунту": True, "профілі": _full_profiles(crop="Соя", yld=3.6, n=25.0, p=18.0, k=64.0, peat=False)},
        {"назва_поля": "Дитятки · Сильніше", "господарство": "Дитятки", "архетип": "сильніше поле", "площа_га": 76.0, "має_аналіз_ґрунту": True, "профілі": _full_profiles(crop="Пшениця озима", yld=7.8, n=88.0, p=20.0, k=55.0)},
        {"назва_поля": "Дитятки · Слабше", "господарство": "Дитятки", "архетип": "слабше поле", "площа_га": 64.5, "має_аналіз_ґрунту": True, "профілі": _full_profiles(crop="Соняшник", yld=2.3, n=55.0, p=30.0, k=82.0)},
        {"назва_поля": "Контроль без аналізу ґрунту", "господарство": "Контроль Ворот 1", "архетип": "без аналізу ґрунту", "площа_га": 52.0, "має_аналіз_ґрунту": False, "профілі": _full_profiles(crop="Кукурудза", yld=6.5, n=0.0, p=0.0, k=0.0, soil=False, partial=True)},
    ]


class TestWave7DecisionPoint1Slice(unittest.TestCase):
    def test_01_six_control_field_archetypes_decision_point1(self) -> None:
        bundle = _sample_six_fields_bundle()
        audits = [
            АЧ.побудувати_таблицю_чисел_поля(
                x["назва_поля"],
                x["профілі"],
                господарство=x["господарство"],
                архетип=x["архетип"],
                площа_га=x["площа_га"],
                має_аналіз_ґрунту=x["має_аналіз_ґрунту"],
            )
            for x in bundle
        ]
        self.assertEqual(len(audits), 6)
        self.assertTrue(audits[1]["торф"])
        self.assertFalse(audits[2]["торф"])
        no_soil = audits[5]
        self.assertFalse(no_soil["має_аналіз_ґрунту"])
        self.assertTrue(no_soil["частковий_бюджет"])
        self.assertGreater(no_soil["немає_даних"], 0)
        # Перевіряємо, що K2O містить посилання на crops._CAPK
        k_row = next(r for r in audits[0]["рядки"] if r["показник"] == "Норма K₂O")
        self.assertIn("crops._CAPK", k_row["джерело"])
        # HTML-досьє
        html_doc = АЧ.побудувати_html_досьє_точки1(audits)
        self.assertIn("Точка рішення №1", html_doc)
        self.assertIn("Торфовище (Mn/Cu листково)", html_doc)
        self.assertIn("Без аналізу ґрунту", html_doc)
        self.assertIn("Частковий бюджет", html_doc)
        self.assertIsNone(re.search(r"\bNaN\b|прибут|скаут", html_doc, re.IGNORECASE))

    def test_02_build_decision_point1_pack_cli(self) -> None:
        bundle = _sample_six_fields_bundle()
        with tempfile.TemporaryDirectory(prefix="ff_dp1_") as td:
            tdir = Path(td)
            inp = tdir / "bundle.json"
            out_h = tdir / "dossier.html"
            out_j = tdir / "dossier.json"
            inp.write_text(json.dumps(bundle, ensure_ascii=False), encoding="utf-8")
            proc = subprocess.run(
                [
                    sys.executable, "-X", "utf8", "-B",
                    str(CORE_ROOT / "scripts" / "build_decision_point1_pack.py"),
                    "--input", str(inp),
                    "--out-html", str(out_h),
                    "--out-json", str(out_j),
                    "--strict",
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertTrue(out_h.is_file())
            self.assertTrue(out_j.is_file())
            jdata = json.loads(out_j.read_text(encoding="utf-8"))
            self.assertEqual(len(jdata["поля"]), 6)
            self.assertTrue(jdata["summary"]["ok"])

    def test_03_field_work_sheet_full_columns_parser(self) -> None:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Польові роботи"
        ws.append([
            "ID роботи", "ID поля", "Поле", "Розділ", "Робота", "Дата / початок",
            "Глибина обробітку, см", "Міжряддя, см", "Спосіб внесення",
            "До / після сівби", "Вода, л/га", "Маса 1000 насінин, г",
        ])
        ws.append([
            "w-1", "f-1", "Карпівці", "Посів", "Сівба кукурудзи", "2027-04-20",
            5.0, 70.0, "в рядок", "під час сівби", None, 315.0,
        ])
        ws.append([
            "w-2", "f-1", "Карпівці", "Добрива", "Основне живлення", "2027-03-28",
            None, None, "розкидання", "до сівби", 200.0, None,
        ])
        ws_mat = wb.create_sheet("Матеріали")
        ws_mat.append([
            "ID роботи", "Препарат / добриво", "Кількість", "Одиниця продукту",
            "Внесено N, кг/га", "Внесено P₂O₅, кг/га", "Внесено K₂O, кг/га",
            "Внесено MgO, кг/га", "Внесено S, кг/га",
        ])
        ws_mat.append(["w-2", "NPK 10-26-26", 200.0, "кг/га", 20.0, 52.0, 52.0, 4.0, 6.0])

        buf = io.BytesIO()
        wb.save(buf)
        res = ВС.розібрати_журнал_операцій_excel(
            buf.getvalue(),
            organization_id="org-test",
            season=2027,
            карта_полів={"Карпівці": "f-1"},
            формат="xlsx",
        )
        self.assertEqual(res["аркуш"], "Польові роботи")
        self.assertEqual(res["кількість_розпізнано"], 2, msg=str(res["помилки_рядків"]))
        by_id = {r["task_ref"]: r for r in res["записи"]}
        self.assertEqual(by_id["w-1"]["fact"]["міжряддя_см"], 70.0)
        self.assertEqual(by_id["w-1"]["fact"]["мтн_г"], 315.0)
        self.assertEqual(by_id["w-1"]["fact"]["спосіб_внесення"], "в рядок")
        self.assertEqual(by_id["w-1"]["fact"]["до_після_сівби"], "під час сівби")
        self.assertEqual(by_id["w-2"]["fact"]["вода_л_га"], 200.0)
        self.assertEqual(by_id["w-2"]["fact"]["p2o5_кг_га"], 52.0)
        self.assertEqual(by_id["w-2"]["fact"]["k2o_кг_га"], 52.0)
        self.assertEqual(by_id["w-2"]["fact"]["mgo_кг_га"], 4.0)
        self.assertEqual(by_id["w-2"]["fact"]["s_кг_га"], 6.0)

    def test_04_field_card_brain_numbers_audit_section(self) -> None:
        site = _find_site()
        js_p = site / "field-card-brain.js"
        txt = js_p.read_text(encoding="utf-8")
        for needle in (
            "export function numbersAuditSection(",
            "Звідки кожна цифра",
            "crops._CAPK",
            "немає даних",
            "numbersAuditBlock",
        ):
            self.assertIn(needle, txt, f"Відсутнє {needle!r} у field-card-brain.js")
        chk = subprocess.run(["node", "--check", str(js_p)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(chk.returncode, 0, chk.stderr)
        self.assertIsNone(re.search(r"прибут|скаут", txt, re.IGNORECASE))
        # Перевірка null-safe фіксу в zoning.js (площа зони та ділянки відбору → «—» замість падіння / «null»)
        zjs_p = site / "zoning.js"
        zjs = zjs_p.read_text(encoding="utf-8")
        self.assertIn("f.properties.area_ha!=null&&Number.isFinite(Number(f.properties.area_ha))", zjs)
        self.assertIn("const areaTxt=(z.area_ha!=null&&Number.isFinite(Number(z.area_ha)))", zjs)
        self.assertIn("const unitsTxt=z.sampling_units!=null?String(z.sampling_units):'—';", zjs)
        chk_z = subprocess.run(["node", "--check", str(zjs_p)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(chk_z.returncode, 0, chk_z.stderr)

    def test_05_resources_php_missing_swath_indicator(self) -> None:
        site = _find_site()
        php_p = site / "resources.php"
        txt = php_p.read_text(encoding="utf-8")
        for needle in (
            "mach-geo-banner",
            "mg-filter-missing",
            "Показати без ширини",
            "data-missing-swath=",
            "refreshGeoStats()",
        ):
            self.assertIn(needle, txt, f"Відсутнє {needle!r} у resources.php")
        php_exe = Path(r"C:\WORK D\FieldFactor\runtime\php\php.exe")
        if php_exe.is_file():
            chk = subprocess.run([str(php_exe), "-l", str(php_p)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(chk.returncode, 0, chk.stdout + chk.stderr)
        self.assertIsNone(re.search(r"прибут|скаут", txt, re.IGNORECASE))

    def test_06_variant1_live_site_untouched(self) -> None:
        site = _find_site()
        menu_txt = (site / "menu.js").read_text(encoding="utf-8")
        self.assertNotIn("live: true", menu_txt)
        self.assertNotIn("live:true", menu_txt)


if __name__ == "__main__":
    unittest.main()
