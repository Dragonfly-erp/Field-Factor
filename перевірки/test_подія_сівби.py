# -*- coding: utf-8 -*-
"""D2 E1a · селектор актуальної події сівби · ТІЛЬКИ синтетичні дані.

Ці перевірки не читають даних господарства й нічого в них не пишуть.
Відтворення справжніх агрегатів знімка — окремий раннер
`перевірки/покриття_події_сівби.py`, бо тест, який без приватних даних
пропускається, не є прийманням.
"""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from app.core.еталон import джерела as ДЖ
from app.core.еталон import реєстр_полів as РП
from app.core.напрями import дані as НД
from app.core.напрями import подія_сівби as ПС

ПОЛЕ = "SYNTH_F1"
ІНШЕ = "SYNTH_F2"


def _рядок(поле=ПОЛЕ, рік=2025, культура="Пшениця озима", урожай=60.0,
           збирання="2025-07-20", **решта):
    рядок = {"field_id": поле, "рік": рік, "культура": культура,
             "врожайність_ц_га": урожай, "дата_збирання": збирання}
    рядок.update(решта)
    return рядок


def _журнал(поле=ПОЛЕ, рік=2025, культура="Пшениця озима",
            дата="2024-09-20", джерело="з таблиці", впевненість="висока",
            у_джерелі=None, **решта):
    рядок = {"field_id": поле, "рік": рік, "культура": культура,
             "дата_посіву": дата,
             "дата_посіву_у_джерелі": у_джерелі if у_джерелі is not None else дата,
             "джерело_дати_посіву": джерело,
             "впевненість_дати_посіву": впевненість}
    рядок.update(решта)
    return рядок


def _статус(рядок):
    """Синтетичний Y0 · правила ті самі за змістом, вхід — наш тестовий."""
    if рядок.get("documented_failure"):
        return "DOCUMENTED_ZERO_OR_FAILURE", []
    урожай = рядок.get("врожайність_ц_га")
    if урожай is None:
        return "UNFINISHED", ["null_without_harvest_evidence"]
    if урожай > 0 and рядок.get("дата_збирання"):
        return "COMPLETED", []
    if урожай > 0:
        return "COMPLETED", ["no_harvest_date"]
    return "UNKNOWN", ["zero_without_documented_failure"]


def _контекст(урожай_рядки, журнал_рядки=(), поля=(ПОЛЕ,), погода=None):
    """`Контекст` без файлів: тут перевіряється селектор, не читач файлів."""
    сутності = РП.побудувати(
        [{"field_id": п, "площа_га": 40.0} for п in поля], "SYNTH")
    рядки, сирі, статуси_рядка, статуси = [], {}, {}, {}
    for номер, сирий in enumerate(урожай_рядки, 1):
        статус, _ = _статус(сирий)
        сирі[номер] = сирий
        статуси_рядка[номер] = статус
        статуси[статус] = статуси.get(статус, 0) + 1
        if статус == "COMPLETED" and сирий.get("field_id") in сутності:
            рядки.append({"field": сирий["field_id"], "crop": сирий["культура"],
                          "season": сирий["рік"], "source_row": номер,
                          "yield_c_ha": сирий["врожайність_ц_га"],
                          "area_ha": 40.0})
    ознаки_сезонів = {}
    for сирий in урожай_рядки:
        ознаки_сезонів[(сирий["field_id"], сирий["рік"])] = {
            "crop": сирий["культура"]}
    return ДЖ.Контекст("SYNTH", сутності, рядки, {}, ознаки_сезонів,
                       погода or {}, {}, "еталон-synthetic", статуси,
                       сирі, статуси_рядка)


def _дані(урожай_рядки, журнал_рядки=(), поля=(ПОЛЕ,), погода=None,
          передати_сирі=True):
    контекст = _контекст(урожай_рядки, журнал_рядки, поля, погода)
    журнал = {}
    колонки = set()
    for р in журнал_рядки:
        колонки.update(р.keys())
        журнал[(р["field_id"], р["рік"])] = р
    return НД.Дані(контекст, журнал=журнал, журнал_колонки=sorted(колонки),
                   журнал_сирі=tuple(журнал_рядки) if передати_сирі else None)


ЗАБОРОНЕНІ_ТОКЕНИ = (
    "delta_y_t_ha", "uah", "грн", "penalty", "штраф", "recommended_date",
    "optimal_window", "shift_days", "solver", "planning_private",
    "candidate_date", "t_ha_effect", "money",
)


class ВибірПодії(unittest.TestCase):
    def test_подія_обирається_до_питання_про_дату(self):
        """T03. Новіший завершений сезон без дати лишається актуальним."""
        рядки = [_рядок(рік=2025, збирання="2025-07-20"),
                 _рядок(рік=2026, культура="Кукурудза на зерно", урожай=85.0,
                        збирання="2026-10-01")]
        # Дата є ЛИШЕ на старшому сезоні.
        дані = _дані(рядки, [_журнал(рік=2025)])
        вибір = ПС.вибрати(ПОЛЕ, дані)
        подія = вибір["latest_terminal_event"]
        self.assertEqual(подія["harvest_season"], 2026)
        self.assertFalse(вибір["factual_sowing_date_is_available"])
        self.assertEqual(вибір["no_factual_date_reason"], ПС.БЕЗ_РЯДКА_КЛЮЧА)
        # Службовий покажчик бачить старішу дату й НЕ стає головною карткою.
        self.assertEqual(вибір["latest_event_with_a_recorded_date"]
                         ["harvest_season"], 2025)
        self.assertFalse(вибір["latest_event_with_a_recorded_date"]
                         ["is_the_same_event_as_the_main_card"])

    def test_наявність_дати_не_змінює_вибору(self):
        рядки = [_рядок(рік=2025), _рядок(рік=2026, урожай=85.0,
                                          збирання="2026-10-01")]
        без = ПС.вибрати(ПОЛЕ, _дані(рядки, []))
        зі = ПС.вибрати(ПОЛЕ, _дані(рядки, [_журнал(рік=2026)]))
        self.assertEqual(без["latest_terminal_event"]["harvest_season"],
                         зі["latest_terminal_event"]["harvest_season"])
        self.assertFalse(без["factual_sowing_date_is_available"])
        self.assertTrue(зі["factual_sowing_date_is_available"])

    def test_незавершений_2026_не_витісняє_завершений_2025(self):
        """T01. Незавершений сезон завершеним не стає."""
        рядки = [_рядок(рік=2025),
                 _рядок(рік=2026, культура="Кукурудза на зерно",
                        урожай=None, збирання=None)]
        вибір = ПС.вибрати(ПОЛЕ, _дані(рядки, [_журнал(рік=2025)]))
        self.assertEqual(вибір["latest_terminal_event"]["harvest_season"], 2025)
        self.assertEqual(вибір["d2_event_role_counts"]
                         if "d2_event_role_counts" in вибір else ПС.НЕЗАВЕРШЕНА,
                         ПС.НЕЗАВЕРШЕНА)
        роли = [п["d2_event_role"] for п in ПС.події_поля(ПОЛЕ,
                _дані(рядки, []))]
        self.assertIn(ПС.НЕЗАВЕРШЕНА, роли)

    def test_озима_сівба_2025_має_врожайний_сезон_2026(self):
        """T02. Рік сівби й урожайний сезон не зливаються."""
        рядки = [_рядок(рік=2026, урожай=62.0, збирання="2026-07-15")]
        дані = _дані(рядки, [_журнал(рік=2026, дата="2025-09-20")])
        подія = ПС.вибрати(ПОЛЕ, дані)["latest_terminal_event"]
        self.assertEqual(подія["harvest_season"], 2026)
        self.assertEqual(подія["sowing_year"], 2025)
        self.assertEqual(подія["sowing_year_state"],
                         "ESTABLISHED_FROM_RECORDED_DATE")
        self.assertEqual(подія["seasons_between_sowing_and_harvest"], 1)

    def test_без_дати_рік_сівби_не_встановлений(self):
        подія = ПС.вибрати(ПОЛЕ, _дані([_рядок()], []))["latest_terminal_event"]
        self.assertIsNone(подія["sowing_year"])
        self.assertEqual(подія["sowing_year_state"],
                         "NOT_ESTABLISHED_WITHOUT_RECORDED_DATE")
        self.assertTrue(подія["crop_biological_form_was_not_asserted_here"])

    def test_дата_пізніша_за_сезон_є_суперечністю_джерела(self):
        дані = _дані([_рядок(рік=2025)], [_журнал(рік=2025, дата="2026-04-01")])
        подія = ПС.вибрати(ПОЛЕ, дані)["latest_terminal_event"]
        self.assertIsNone(подія["sowing_year"])
        self.assertEqual(подія["sowing_year_state"],
                         "RECORDED_DATE_IS_AFTER_HARVEST_SEASON")

    def test_документована_загибель_не_зникає(self):
        """T11/X05. Пізніша загибель не відкочується на старий урожай."""
        рядки = [_рядок(рік=2025, урожай=60.0),
                 _рядок(рік=2026, культура="Соя", урожай=0.0, збирання=None,
                        documented_failure=True)]
        вибір = ПС.вибрати(ПОЛЕ, _дані(рядки, []))
        подія = вибір["latest_terminal_event"]
        self.assertEqual(подія["harvest_season"], 2026)
        self.assertEqual(подія["d2_event_role"], ПС.ЗАГИБЕЛЬ)
        self.assertEqual(подія["y0_status"], "DOCUMENTED_ZERO_OR_FAILURE")
        self.assertTrue(подія["ratio_contrast_is_not_applicable"])

    def test_недокументований_нуль_не_стає_подією(self):
        рядки = [_рядок(рік=2025, урожай=60.0),
                 _рядок(рік=2026, урожай=0.0, збирання="2026-10-01")]
        подія = ПС.вибрати(ПОЛЕ, _дані(рядки, []))["latest_terminal_event"]
        self.assertEqual(подія["harvest_season"], 2025)

    def test_поле_без_завершеної_події(self):
        вибір = ПС.вибрати(ПОЛЕ, _дані([_рядок(рік=2026, урожай=None,
                                               збирання=None)], []))
        self.assertIsNone(вибір["latest_terminal_event"])
        self.assertEqual(вибір["selection_state"],
                         "NO_TERMINAL_EVENT_FOR_FIELD")

    def test_перестановка_рядків_не_змінює_результату(self):
        """X03. Порядок рядків джерела не є критерієм вибору."""
        рядки = [_рядок(рік=2023), _рядок(рік=2025),
                 _рядок(рік=2024, культура="Соя", урожай=30.0,
                        збирання="2024-09-10")]
        журнал = [_журнал(рік=2025)]

        def без_позицій(вибір):
            текст = json.dumps(вибір, ensure_ascii=False, sort_keys=True,
                               default=str)
            значення = json.loads(текст)
            значення["latest_terminal_event"].pop("source_row_in_snapshot")
            значення["latest_terminal_event"].pop("sowing_event_id")
            return значення

        прямо = без_позицій(ПС.вибрати(ПОЛЕ, _дані(рядки, журнал)))
        навпаки = без_позицій(ПС.вибрати(ПОЛЕ, _дані(рядки[::-1], журнал)))
        self.assertEqual(прямо, навпаки)

    def test_кілька_подій_сезону_без_хронології_дають_невизначеність(self):
        """X04. Не last-row-wins і не відкат на старіший сезон."""
        рядки = [_рядок(рік=2024, урожай=55.0, збирання="2024-07-10"),
                 _рядок(рік=2025, збирання=None),
                 _рядок(рік=2025, культура="Соя", урожай=30.0, збирання=None)]
        вибір = ПС.вибрати(ПОЛЕ, _дані(рядки, []))
        self.assertEqual(вибір["selection_state"], "AMBIGUOUS_LATEST_EVENT")
        self.assertIsNone(вибір["latest_terminal_event"])
        self.assertEqual(вибір["ambiguous_harvest_season"], 2025)
        self.assertTrue(вибір["did_not_fall_back_to_an_older_season"])

    def test_кілька_подій_сезону_з_хронологією_впорядковуються(self):
        рядки = [_рядок(рік=2025, збирання="2025-07-05"),
                 _рядок(рік=2025, культура="Соя", урожай=30.0,
                        збирання="2025-09-25")]
        вибір = ПС.вибрати(ПОЛЕ, _дані(рядки, []))
        self.assertEqual(
            вибір["selection_state"],
            "SEVERAL_TERMINAL_EVENTS_ORDERED_BY_RECORDED_HARVEST_DATE")
        self.assertEqual(вибір["latest_terminal_event"]["crop"], "Соя")


class ПоходженняДати(unittest.TestCase):
    def test_допущені_й_недопущені_класи(self):
        очікування = {
            "з таблиці": (ПС.З_ТАБЛИЦІ, True),
            "журнал": (ПС.ЯК_ФАКТ_У_ДЖЕРЕЛІ, True),
            "фактична": (ПС.ЯК_ФАКТ_У_ДЖЕРЕЛІ, True),
            "виправлено, перестановка день/місяць": (ПС.З_ВИПРАВЛЕННЯМ, True),
            "реконструкція за аналогією": (ПС.РЕКОНСТРУКЦІЯ, False),
            "взято з електронної пошти": (ПС.НЕ_ДОПУЩЕНЕ, False),
            None: (ПС.БЕЗ_ПОХОДЖЕННЯ, False),
        }
        for опис, (клас, факт) in очікування.items():
            with self.subTest(опис=опис):
                р = ПС.походження_дати(_журнал(джерело=опис))
                self.assertEqual(р["provenance_class"], клас)
                self.assertEqual(р["is_recorded_fact"], факт)
                self.assertEqual(р["stated_provenance"], опис)

    def test_низька_впевненість_знімає_факт(self):
        р = ПС.походження_дати(_журнал(джерело="з таблиці",
                                       впевненість="низька"))
        self.assertEqual(р["provenance_class"], ПС.НИЗЬКА_ВПЕВНЕНІСТЬ)
        self.assertFalse(р["is_recorded_fact"])

    def test_виправлення_не_отримує_документального_підтвердження(self):
        р = ПС.походження_дати(
            _журнал(джерело="виправлено, перестановка день/місяць"))
        self.assertEqual(р["correction_evidence_state"],
                         "STATED_NOT_DOCUMENTED")
        self.assertEqual(р["stated_provenance"],
                         "виправлено, перестановка день/місяць")

    def test_інтервал_не_стає_одним_днем(self):
        """T26. Середина інтервалу не підставляється як факт."""
        р = ПС.походження_дати(_журнал(дата="2025-04-20",
                                       у_джерелі="2025-04-18–2025-04-22"))
        self.assertTrue(р["single_day_is_not_established"])
        self.assertEqual(р["recorded_date_as_in_source"],
                         "2025-04-18–2025-04-22")

    def test_погодна_дата_не_потрапляє_в_подію(self):
        """Дата, відтворена з погоди, не є записом про сівбу."""
        погода = {(ПОЛЕ, "Пшениця озима", 2025): {"дата_посіву": "2024-09-15"}}
        дані = _дані([_рядок(рік=2025)], [], погода=погода)
        подія = ПС.вибрати(ПОЛЕ, дані)["latest_terminal_event"]
        походження = подія["date_provenance"]
        self.assertIsNone(походження["recorded_date"])
        self.assertTrue(походження
                        ["date_was_never_reconstructed_from_weather_here"])
        self.assertNotIn("2024-09-15",
                         json.dumps(подія, ensure_ascii=False, default=str))


class ЗвʼязокІПричини(unittest.TestCase):
    def test_невідповідність_культури_блокує_звʼязок(self):
        """Crop mismatch лишається блокуванням, а не приводом приєднати."""
        дані = _дані([_рядок(рік=2025, культура="Пшениця озима")],
                     [_журнал(рік=2025, культура="Соя")])
        вибір = ПС.вибрати(ПОЛЕ, дані)
        звʼязок = вибір["latest_terminal_event"]["date_link"]
        self.assertEqual(звʼязок["link_state"], "BLOCKED_CROP_MISMATCH")
        self.assertEqual(вибір["no_factual_date_reason"],
                         ПС.ЗВʼЯЗОК_ЗАБЛОКОВАНО)

    def test_дубль_ключа_журналу_не_обирається_тихо(self):
        дані = _дані([_рядок(рік=2025)],
                     [_журнал(рік=2025, дата="2024-09-20"),
                      _журнал(рік=2025, дата="2024-10-02")])
        вибір = ПС.вибрати(ПОЛЕ, дані)
        self.assertEqual(вибір["latest_terminal_event"]["date_link"]
                         ["link_state"], "AMBIGUOUS_DUPLICATE_JOURNAL_KEY")
        self.assertFalse(вибір["factual_sowing_date_is_available"])
        self.assertEqual(дані.дублікати_журналу()["keys"], [(ПОЛЕ, 2025)])

    def test_причини_без_дати_розрізняються(self):
        рядок = [_рядок(рік=2025)]
        # 1. журналу цього поля немає взагалі
        без_журналу = ПС.вибрати(ПОЛЕ, _дані(рядок, []))
        self.assertEqual(без_журналу["no_factual_date_reason"],
                         ПС.БЕЗ_ЖУРНАЛУ_ПОЛЯ)
        # 2. журнал поля є, але не на цей сезон
        інший_рік = ПС.вибрати(ПОЛЕ, _дані(рядок, [_журнал(рік=2021)]))
        self.assertEqual(інший_рік["no_factual_date_reason"],
                         ПС.БЕЗ_РЯДКА_КЛЮЧА)
        # 3. рядок є, дати в ньому немає
        без_дати = ПС.вибрати(ПОЛЕ, _дані(рядок, [_журнал(рік=2025,
                                                          дата=None)]))
        self.assertEqual(без_дати["no_factual_date_reason"],
                         ПС.БЕЗ_ДАТИ_В_РЯДКУ)
        # 4. дата є, походження не допущене
        не_допущене = ПС.вибрати(ПОЛЕ, _дані(рядок, [
            _журнал(рік=2025, джерело="взято з електронної пошти")]))
        self.assertEqual(не_допущене["no_factual_date_reason"],
                         ПС.ПОХОДЖЕННЯ_НЕ_ФАКТ)

    def test_попередник_без_пропуску_і_без_вигаданої_дати(self):
        рядки = [_рядок(рік=2024, культура="Соя", урожай=30.0,
                        збирання=None),
                 _рядок(рік=2025)]
        попередник = ПС.вибрати(ПОЛЕ, _дані(рядки, []))[
            "latest_terminal_event"]["predecessor"]
        self.assertEqual(попередник["state"],
                         "ESTABLISHED_FROM_ADJACENT_SEASON_ROW")
        self.assertEqual(попередник["crop"], "Соя")
        self.assertEqual(попередник["field_release_state"],
                         "UNKNOWN_NO_RECORDED_HARVEST_DATE")

    def test_пропуск_року_не_дає_попередника(self):
        рядки = [_рядок(рік=2022, культура="Соя", урожай=30.0),
                 _рядок(рік=2025)]
        попередник = ПС.вибрати(ПОЛЕ, _дані(рядки, []))[
            "latest_terminal_event"]["predecessor"]
        self.assertEqual(попередник["state"], "UNKNOWN_NO_ADJACENT_SEASON_ROW")

    def test_площа_події_не_дорівнює_контуру(self):
        площа = ПС.вибрати(ПОЛЕ, _дані([_рядок()], []))[
            "latest_terminal_event"]["area"]
        self.assertIsNone(площа["event_area_ha"])
        self.assertEqual(площа["event_area_state"],
                         "AREA_NOT_RECORDED_FOR_EVENT")
        self.assertEqual(площа["registry_contour_ha"], 40.0)
        self.assertTrue(площа["registry_contour_is_not_the_event_area"])


class МежіЕтапу(unittest.TestCase):
    def test_числова_придатність_не_оцінюється(self):
        вибір = ПС.вибрати(ПОЛЕ, _дані([_рядок()], [_журнал()]))
        self.assertEqual(вибір["numeric_eligibility"], "NOT_EVALUATED")
        self.assertEqual(вибір["latest_numerically_eligible_event"],
                         "NOT_EVALUATED")

    def test_на_виході_немає_штрафів_тонн_гривень_і_приписів(self):
        вибір = ПС.вибрати(ПОЛЕ, _дані([_рядок()], [_журнал()]))
        текст = json.dumps(вибір, ensure_ascii=False, default=str).lower()
        for токен in ЗАБОРОНЕНІ_ТОКЕНИ:
            with self.subTest(токен=токен):
                self.assertNotIn(токен, текст)

    def test_старі_читання_журналу_лишаються_сумісними(self):
        """Прогін без сирих рядків працює як раніше й не бреше про дублі."""
        журнал = [_журнал(рік=2025)]
        дані = _дані([_рядок(рік=2025)], журнал, передати_сирі=False)
        self.assertEqual(дані.операція(ПОЛЕ, 2025)["дата_посіву"],
                         "2024-09-20")
        self.assertIn("джерело_дати_посіву", дані.колонки_журналу())
        сирі = дані.операції_сирі(ПОЛЕ, 2025)
        self.assertEqual(сирі["state"], "RAW_ROWS_NOT_SUPPLIED")
        self.assertEqual(дані.дублікати_журналу()["state"],
                         "RAW_ROWS_NOT_SUPPLIED")
        self.assertEqual(дані.дублікати_журналу()["keys"], [])
        # Селектор однаково віддає фактичну дату й на старому вході.
        вибір = ПС.вибрати(ПОЛЕ, дані)
        self.assertTrue(вибір["factual_sowing_date_is_available"])

    def test_покриття_не_містить_ідентифікаторів_полів(self):
        рядки = [_рядок(поле=ПОЛЕ, рік=2025),
                 _рядок(поле=ІНШЕ, рік=2026, культура="Горох", урожай=25.0,
                        збирання="2026-07-01")]
        дані = _дані(рядки, [_журнал(рік=2025)], поля=(ПОЛЕ, ІНШЕ))
        зведення = ПС.покриття(дані)
        текст = json.dumps(зведення, ensure_ascii=False, default=str)
        self.assertNotIn(ПОЛЕ, текст)
        self.assertNotIn(ІНШЕ, текст)
        self.assertEqual(зведення["fields_in_registry"], 2)
        self.assertEqual(зведення["fields_with_a_latest_terminal_event"], 2)
        self.assertEqual(зведення["latest_terminal_event_by_harvest_season"],
                         {2025: 1, 2026: 1})
        self.assertEqual(зведення["latest_events_with_a_factual_sowing_date"], 1)
        self.assertEqual(зведення["factual_date_crops"], {"Пшениця озима": 1})
        self.assertEqual(зведення["numeric_eligibility"], "NOT_EVALUATED")
        self.assertEqual(зведення["fields_without_any_operation_journal_row"], 1)


class ЧерезСправжнійЧитачДжерел(unittest.TestCase):
    """Сирі рядки й статуси доходять до селектора штатним шляхом."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        база = self.root / "_АІК_база" / "проміжне"
        база.mkdir(parents=True)
        історія = [_рядок(рік=2025, урожай=60.0),
                   _рядок(рік=2026, культура="Соя", урожай=0.0, збирання=None,
                          documented_failure=True)]
        журнал = [_журнал(рік=2025)]
        for імʼя, вміст in (("fields_all.json",
                             [{"field_id": ПОЛЕ, "площа_га": 40.0}]),
                            ("yields_all.json", історія),
                            ("agronomy.json", журнал)):
            (база / імʼя).write_text(
                json.dumps(вміст, ensure_ascii=False), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_загибель_є_в_сирих_рядках_і_немає_в_робочому_списку(self):
        контекст = ДЖ.прочитати(
            self.root, "SYNTH",
            y0=SimpleNamespace(factual_status=_статус))
        журнал, колонки = НД.журнал_операцій(self.root)
        сирі, сирі_колонки = НД.журнал_операцій_сирі(self.root)
        self.assertEqual(колонки, сирі_колонки)
        дані = НД.Дані(контекст, журнал=журнал, журнал_колонки=колонки,
                       журнал_сирі=сирі)
        статуси = [дані.статус_рядка_урожайності(н)
                   for н in дані.номери_рядків_урожайності()]
        self.assertIn("DOCUMENTED_ZERO_OR_FAILURE", статуси)
        self.assertEqual([р["season"] for р in контекст.рядки], [2025])
        вибір = ПС.вибрати(ПОЛЕ, дані)
        self.assertEqual(вибір["latest_terminal_event"]["harvest_season"], 2026)
        self.assertEqual(вибір["latest_terminal_event"]["d2_event_role"],
                         ПС.ЗАГИБЕЛЬ)
        self.assertEqual(вибір["input_snapshot"], контекст.знімок)


if __name__ == "__main__":
    unittest.main()
