# -*- coding: utf-8 -*-
"""Хвиля 3 · Пакет W3-A: Автотести Довідників, Ресурсів і Картки поля.

Перевіряє:
  1. Відсутність пасток `Number(null)` та фейкових нулів у `directories.js`,
     `field-card*.js`, `resources.php`, `field-factor.php`.
  2. Відсутність зашитих років сезону у PHP/JS файлах W3-A.
  3. Read-only підключення `plan_execution_log` у `field-card.php`.
  4. Живий Node-рендер модулів `field-card-brain.js` (поля W2-A..W2-E:
     `розумний_підбір_сорту`, `COBORU` зі `статус_мосту`, `VPD`,
     `павутина_ззр`, `протруйник_матриця`, `plan_execution_log`, «Що зібрати»)
     та `field-card-zones.js` (`area_ha: null` ≠ `0`).
  5. Валідний синтаксис JS (`node --check`) і 0 забороненої лексики.

100% офлайн ($0.00), 0 пропусків (`skipTest` заборонено).
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT.parent / "FieldFactor_сайт_Antigravity" / "код"
if not SITE.is_dir():
    SITE = ROOT.parent / "FieldFactor_сайт" / "код"

W3A_JS = [
    "directories.js",
    "field-card.js",
    "field-card-core.js",
    "field-card-brain.js",
    "field-card-more.js",
    "field-card-soil.js",
    "field-card-zones.js",
    "field-card-whatif.js",
    "field-card-register.js",
]

W3A_PHP = [
    "directories.php",
    "dir-substance.php",
    "dir-pest.php",
    "dir-screens.php",
    "resources.php",
    "field-card.php",
    "field-factor.php",
]


class TestWave3DirectoriesAndFieldCard(unittest.TestCase):
    def test_01_no_number_null_traps_or_fake_zeros(self) -> None:
        # directories.js: nf має перевіряти isNum перед Number(n)
        djs = (SITE / "directories.js").read_text(encoding="utf-8")
        self.assertIn("isNum(n)", djs)
        self.assertNotIn("const nf = n => Number(n).toLocaleString", djs)

        # field-card.js: fmt має перевіряти isNum перед Number(value)
        fcjs = (SITE / "field-card.js").read_text(encoding="utf-8")
        self.assertIn("const fmt = (value, digits=2) => isNum(value)", fcjs)

        # field-card-soil.js: nf має перевіряти isNum перед Number(v)
        fsjs = (SITE / "field-card-soil.js").read_text(encoding="utf-8")
        self.assertIn("const nf = (v, n=0) => isNum(v)", fsjs)

        # field-card-zones.js: allAreas має перевіряти !empty(...) перед Number(...)
        fzjs = (SITE / "field-card-zones.js").read_text(encoding="utf-8")
        self.assertIn("const isNumVal = v => !empty(v) && Number.isFinite(Number(v))", fzjs)

        # field-card-whatif.js: не підставляти '0 т/га', коли вапно невідоме
        fwjs = (SITE / "field-card-whatif.js").read_text(encoding="utf-8")
        self.assertNotIn(": '0 т/га'", fwjs)

    def test_02_no_hardcoded_season_years_in_w3a_files(self) -> None:
        # Перевіряємо відсутність зашитих років у кодових рядках (без коментарів)
        checks = {
            "resources.php": [r"ціни\s+202\d"],
            "field-card.php": [r"\?\?\s*['\"]202\d['\"]"],
            "field-factor.php": [
                r"\?\?\s*202\d",
                r"\|\|\s*202\d",
                r"years\s*:\s*\[202\d",
                r"планування\s+202\d",
                r"Сезон\s+202\d",
            ],
            "field-card-brain.js": [r"\|\|\s*202\d"],
            "field-card.js": [r"year\s*=\s*['\"]202\d['\"]", r"Урожай\s+202\d", r"КУЛЬТУРА\s+202\d"],
            "field-card-more.js": [r"Культура\s+202\d", r"Попередник\s*\(202\d\)"],
        }
        for fname, patterns in checks.items():
            txt = (SITE / fname).read_text(encoding="utf-8")
            for pat in patterns:
                self.assertIsNone(
                    re.search(pat, txt),
                    msg=f"{fname} містить зашитий рік за шаблоном {pat!r}",
                )

    def test_03_field_card_php_reads_plan_execution_log_safely(self) -> None:
        php = (SITE / "field-card.php").read_text(encoding="utf-8")
        self.assertIn("/rest/v1/plan_execution_log?", php)
        self.assertIn("'organization_id' => 'eq.'.$farm", php)
        self.assertIn("'field_id' => 'eq.'.$fieldId", php)
        self.assertIn("'executionLog' => []", php)
        # Жодних змін / видалень у plan_execution_log із картки поля
        self.assertNotRegex(php, r"(POST|PATCH|DELETE).*plan_execution_log")

    def test_04_node_render_w2_fields_execution_log_and_zones_honesty(self) -> None:
        brain_url = (SITE / "field-card-brain.js").resolve().as_uri()
        zones_url = (SITE / "field-card-zones.js").resolve().as_uri()
        script = f"""
import {{ wave2TechInsightsHtml, executionFactsSection, whatToCollectWidget, passportBrainSummary }} from {json.dumps(brain_url)};
import {{ zonesView }} from {json.dumps(zones_url)};

globalThis.location = {{ href: 'https://test.field-factor.com/cabinet/field-card.php?farm=org1&field=f1', hostname: 'test.field-factor.com', pathname: '/cabinet/field-card.php', search: '?farm=org1&field=f1' }};

const dSow = {{
  'культура': 'Кукурудза',
  'сорт_гібрид': 'ДКС 3972',
  'фао': 300,
  'розумний_підбір_сорту': {{
    'агрозона': 'Лісостеп',
    'джерело_зони': 'координати поля',
    'обраний': {{
      'назва': 'ДКС 3972',
      'фао': 300,
      'бал_підбору': 84,
      'придатний_зоні': true,
      'є_в_ресурсах_господарства': true,
      'ризик_досушування_дуваль': {{ 'статус': 'низький', 'оцінка_вологості_відс': 18.4 }},
      'coboru_докази': {{
        'назва_coboru': 'DKC 3972',
        'відносний_урожай_до_еталону_відс': 103.5,
        'статус_мосту': 'кандидат за назвою, не доказ генотипу',
      }},
    }},
  }},
  'модель_фао_спека_vpd': {{
    'рекомендований_фао_мін': 260,
    'рекомендований_фао_макс': 310,
    'gdd_безпечний': 1240,
    'vpd_flowering_p80_kpa': 2.65,
    'flowering_days_ge_32c': 6.0,
    'зсув_фао_через_спеку': -30,
  }},
}};

const dProt = {{
  'базова_вартість_грн_га': 4200,
  'павутина_ззр': {{
    'підтверджено_матрицею': 5,
    'підтверджено_протруйником': 1,
    'невідомо_в_матриці': 1,
    'дір_покриття': 0,
    'суперечностей_джерел': 0,
    'унікальні_moa': ['HRAC-2', 'FRAC-11', 'IRAC-3A'],
  }},
  'протруйник_матриця': {{
    'статус': 'підібрано',
    'рекомендовані_др': ['tefluthrin'],
    'пари_протруйників': [{{ 'др': 'tefluthrin', 'ціль': 'Agriotes spp.' }}],
  }},
}};

const dNutr = {{
  'N_кг_га': 130,
  'вапно_перший_прохід_т_га': 2.5,
  'рушій_кошика': 'LP (HiGHS)',
  'економія_лп_грн_га': 410,
  'мікроелементи_і_mg': {{ 'торф_правило_Mn_Cu': true, 'внесено_листково': [{{ 'елемент': 'Zn', 'продукт': 'Реаком-Хелат Цинку 100', 'норма_кг_га': 5 }}, 'B'] }},
  'vra_зони': {{ 'статус': 'активно', 'кількість_зон': 3 }},
}};

const w2Html = wave2TechInsightsHtml({{ dSow, dNutr, dProt }});

const input = {{ farmId: 'org1', year: '2027', field: {{ id: 'f1', name: 'Поле 12', area: 65, geometry: null, geometries: [] }} }};
const more = {{
  full: true,
  admin: true,
  soil: null,
  soilError: false,
  weather: null,
  executionError: false,
  executionLog: [
    {{ season: 2027, step: 'посів', task_ref: 'Сівба кукурудзи', status: 'за_планом', date_event: '2027-04-24', source: 'excel', fact: {{ 'матеріал': 'ДКС 3972', 'норма': 75, 'одиниця': 'тис./га' }}, notes: 'У вікно' }},
    {{ season: 2027, step: 'захист', task_ref: 'Ґрунтовий гербіцид', status: 'зі_змінами', date_event: '2027-04-27', source: 'клік', fact: {{ 'препарат': 'Примекстра', 'норма': 4.0, 'одиниця': 'л/га' }}, notes: 'Норма +10%' }},
  ],
  brain: {{
    'розбір_сезону': {{
      season: 2026,
      created_at: '2026-12-18T10:00:00Z',
      page: {{
        'сила_поля': {{ 'індекс_поля_I': 0.94, 'факт_т_га': 8.1, 'мірило_сезону': {{ 'центр_т_га': 9.2 }}, 'розрив_до_мірила': {{ 'грн_га': 5400 }} }},
        'немає_в_базі': ['Аналіз ґрунту на бор (B)'],
        'висновок_ші': {{
          'оцінка_ШІ_не_перевірено': true,
          'індивідуальність_поля': 'Середнє поле за вологістю.',
          'гіпотези_нез_ясованого': [{{ 'гіпотеза': 'Підплужне ущільнення', 'що_зібрати': ['Замір пенетрометром по зонах'] }}],
        }},
      }},
    }},
    'посів_варіанти': {{ page: {{ 'варіанти': [{{ 'рішення_етапу': dSow }}] }} }},
    'захист_варіанти': {{ page: {{ 'варіанти': [{{ 'рішення_етапу': dProt }}] }} }},
    'живлення_варіанти': {{ page: {{ 'варіанти': [{{ 'рішення_етапу': dNutr }}] }} }},
  }},
}};

const execHtml = executionFactsSection(input, more);
const execEmptyHtml = executionFactsSection(input, {{ ...more, executionLog: [] }});
const collectHtml = whatToCollectWidget(input, more);
const passHtml = passportBrainSummary(input, more);

// Перевірка фіксу Number(null) у zonesView: якщо area_ha === null, сума має бути «немає даних», не 0
const zonesHtml = zonesView(
  {{ farmId: 'org1', field: {{ id: 'f1', area: 65, geometries: [] }} }},
  {{
    full: true,
    admin: false,
    soil: {{
      zoning_name: 'Тест зон',
      features: [{{ properties: {{ zone: 1 }}, geometry: {{ type: 'Polygon', coordinates: [[[30,50],[30.01,50],[30.01,50.01],[30,50]]] }} }}],
      passports: [{{ zone: 1, area_ha: null }}],
      zone_samples: [],
    }},
  }}
);

console.log(JSON.stringify({{ w2Html, execHtml, execEmptyHtml, collectHtml, passHtml, zonesHtml }}));
"""
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        out = json.loads(proc.stdout)

        # W2-A..W2-E поля
        w2 = out["w2Html"]
        for needle in (
            "ДКС 3972",
            "кандидат за назвою, не доказ генотипу",
            "COBORU",
            "VPD",
            "2,65",
            "Павутина ЗЗР",
            "tefluthrin",
            "LP (HiGHS)",
            "Mn / Cu",
            "VRA",
        ):
            self.assertIn(needle, w2, msg=f"У W2-блоці бракує {needle!r}")
        self.assertNotIn("NaN", w2)
        self.assertNotIn("[object Object]", w2)
        self.assertIn("Реаком-Хелат Цинку 100", w2)

        # plan_execution_log
        self.assertIn("Сівба кукурудзи", out["execHtml"])
        self.assertIn("За планом", out["execHtml"])
        self.assertIn("Зі змінами", out["execHtml"])
        self.assertIn("planning.php?step=execution", out["execHtml"])
        self.assertIn("немає даних", out["execEmptyHtml"])

        # Що зібрати
        self.assertIn("Замір пенетрометром по зонах", out["collectHtml"])
        self.assertIn("Оцінка ШІ, не перевірено", out["collectHtml"])
        self.assertIn("Контур (межа) поля", out["collectHtml"])

        # Паспорт містить гібрид із сорт_гібрид та W2 + execution
        self.assertIn("ДКС 3972", out["passHtml"])
        self.assertIn("Сівба кукурудзи", out["passHtml"])

        # zonesView: area_ha=null -> 'немає даних', НЕ '0 га'
        self.assertIn("Сума площ зон (паспорти зон)", out["zonesHtml"])
        self.assertNotIn(">0 га<", out["zonesHtml"])

    def test_05_js_syntax_and_zero_forbidden_vocabulary(self) -> None:
        forbidden = re.compile(r"прибут|скаут", re.IGNORECASE)
        for name in W3A_JS:
            p = SITE / name
            self.assertTrue(p.is_file(), msg=f"Не знайдено {p}")
            res = subprocess.run(["node", "--check", str(p)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(res.returncode, 0, msg=f"node --check {name}: {res.stderr}")
            txt = p.read_text(encoding="utf-8")
            self.assertIsNone(forbidden.search(txt), msg=f"Заборонена лексика в {name}")
        for name in W3A_PHP:
            p = SITE / name
            self.assertTrue(p.is_file(), msg=f"Не знайдено {p}")
            txt = p.read_text(encoding="utf-8")
            self.assertIsNone(forbidden.search(txt), msg=f"Заборонена лексика в {name}")


if __name__ == "__main__":
    unittest.main()
