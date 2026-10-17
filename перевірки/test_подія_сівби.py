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


def _контекст(урожай_рядки, журнал_рядки=(), поля=(ПОЛЕ,), погода=None,
              узгодження=None):
    """`Контекст` без файлів: тут перевіряється селектор, не читач файлів.

    `узгодження` — погоджені виправлення культури ПО НОМЕРУ сирого рядка,
    саме так, як їх несе робочий список цілей.
    """
    узгодження = узгодження or {}
    сутності = РП.побудувати(
        [{"field_id": п, "площа_га": 40.0} for п in поля], "SYNTH")
    рядки, сирі, статуси_рядка, статуси = [], {}, {}, {}
    for номер, сирий in enumerate(урожай_рядки, 1):
        статус, _ = _статус(сирий)
        сирі[номер] = сирий
        статуси_рядка[номер] = статус
        статуси[статус] = статуси.get(статус, 0) + 1
        if статус == "COMPLETED" and сирий.get("field_id") in сутності:
            виправлення = узгодження.get(номер)
            рядок = {"field": сирий["field_id"],
                     "crop": (виправлення or {}).get("crop")
                             or сирий["культура"],
                     "season": сирий["рік"], "source_row": номер,
                     "yield_c_ha": сирий["врожайність_ц_га"],
                     "area_ha": 40.0}
            if виправлення:
                рядок["crop_reconciliation"] = виправлення
            рядки.append(рядок)
    # Канонічні ознаки сезонів тримають ОДНУ культуру на (поле, рік) —
    # саме той згорнутий контекст, який селектор не має права вважати
    # виправленням культури окремої події.
    ознаки_сезонів = {}
    for сирий in урожай_рядки:
        ознаки_сезонів[(сирий["field_id"], сирий["рік"])] = {
            "crop": сирий["культура"]}
    return ДЖ.Контекст("SYNTH", сутності, рядки, {}, ознаки_сезонів,
                       погода or {}, {}, "еталон-synthetic", статуси,
                       сирі, статуси_рядка)


def _дані(урожай_рядки, журнал_рядки=(), поля=(ПОЛЕ,), погода=None,
          передати_сирі=True, узгодження=None):
    контекст = _контекст(урожай_рядки, журнал_рядки, поля, погода, узгодження)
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
        # Без записаної дати збирання, щоб спрацювала саме сезонна
        # перевірка: записана дата збирання має власну, конкретнішу.
        дані = _дані([_рядок(рік=2025, збирання=None)],
                     [_журнал(рік=2025, дата="2026-04-01")])
        вибір = ПС.вибрати(ПОЛЕ, дані)
        подія = вибір["latest_terminal_event"]
        self.assertIsNone(подія["sowing_year"])
        self.assertEqual(подія["sowing_year_state"],
                         "NOT_ESTABLISHED_UNUSABLE_RECORD")
        self.assertEqual(подія["date_usability"]["date_value_state"],
                         ПС.ПІЗНІШЕ_СЕЗОНУ)
        self.assertFalse(вибір["factual_sowing_date_is_available"])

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
            """Номер рядка — провенанс, він має право змінитися.

            `sowing_event_id` НЕ видаляється: саме він мусить лишитися
            тим самим, інакше той самий посів отримує дві тожсамості.
            """
            текст = json.dumps(вибір, ensure_ascii=False, sort_keys=True,
                               default=str)
            значення = json.loads(текст)
            значення["latest_terminal_event"].pop("source_row_in_snapshot")
            значення["latest_event_with_a_recorded_date"].pop(
                "is_the_same_event_as_the_main_card", None)
            return значення

        прямо = без_позицій(ПС.вибрати(ПОЛЕ, _дані(рядки, журнал)))
        навпаки = без_позицій(ПС.вибрати(ПОЛЕ, _дані(рядки[::-1], журнал)))
        self.assertEqual(прямо, навпаки)
        self.assertEqual(прямо["latest_terminal_event"]["sowing_event_id"],
                         навпаки["latest_terminal_event"]["sowing_event_id"])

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

    def test_сире_значення_джерела_зберігається(self):
        р = ПС.походження_дати(_журнал(дата="2025-04-20",
                                       у_джерелі="2025-04-18–2025-04-22"))
        self.assertEqual(р["recorded_date_as_in_source"],
                         "2025-04-18–2025-04-22")
        self.assertTrue(р["source_value_differs_from_normalised_date"])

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


class ПридатністьЗапису(unittest.TestCase):
    """Дефект 1 · походження запису не може підміняти перевірку дати."""

    def вибір(self, дата, збирання="2025-07-20", сезон=2025, у_джерелі=None):
        рядки = [_рядок(рік=сезон, збирання=збирання)]
        журнал = [_журнал(рік=сезон, дата=дата, у_джерелі=у_джерелі)]
        return ПС.вибрати(ПОЛЕ, _дані(рядки, журнал))

    def test_невалідна_календарна_дата_не_відкриває_ворота(self):
        вибір = self.вибір("2025-02-30")
        self.assertFalse(вибір["factual_sowing_date_is_available"])
        self.assertEqual(вибір["factual_date_value_state"], ПС.НЕ_КАЛЕНДАРНА)
        self.assertIn(ПС.ЗАПИС_НЕПРИДАТНИЙ, вибір["no_factual_date_reason"])
        # Сирий запис і походження збережені, а не стерті.
        походження = вибір["latest_terminal_event"]["date_provenance"]
        self.assertEqual(походження["recorded_date"], "2025-02-30")
        self.assertEqual(походження["provenance_class"], ПС.З_ТАБЛИЦІ)

    def test_нечитабельний_запис_не_відкриває_ворота(self):
        вибір = self.вибір("невідомо", у_джерелі="невідомо")
        self.assertFalse(вибір["factual_sowing_date_is_available"])
        self.assertEqual(вибір["factual_date_value_state"], ПС.НЕ_ЧИТАЄТЬСЯ)
        подія = вибір["latest_terminal_event"]
        self.assertEqual(подія["date_provenance"]["recorded_date"], "невідомо")
        self.assertIsNone(подія["sowing_year"])
        self.assertEqual(подія["sowing_year_state"],
                         "NOT_ESTABLISHED_UNUSABLE_RECORD")

    def test_сівба_пізніша_за_збирання_не_відкриває_ворота(self):
        вибір = self.вибір("2025-10-01", збирання="2025-07-20")
        self.assertFalse(вибір["factual_sowing_date_is_available"])
        self.assertEqual(вибір["factual_date_value_state"],
                         ПС.ПІЗНІШЕ_ЗБИРАННЯ)

    def test_сівба_пізніша_за_сезон_не_відкриває_ворота(self):
        вибір = self.вибір("2027-04-20", сезон=2025, збирання=None)
        self.assertFalse(вибір["factual_sowing_date_is_available"])
        self.assertEqual(вибір["factual_date_value_state"], ПС.ПІЗНІШЕ_СЕЗОНУ)

    def test_нормальна_дата_проходить(self):
        вибір = self.вибір("2024-09-20")
        self.assertTrue(вибір["factual_sowing_date_is_available"])
        self.assertEqual(вибір["factual_date_value_state"], ПС.ОДИН_ДЕНЬ)
        подія = вибір["latest_terminal_event"]
        self.assertEqual(подія["date_usability"]["record_single_day"],
                         "2024-09-20")
        self.assertFalse(подія["date_usability"]
                         ["single_day_is_not_established"])
        self.assertEqual(подія["sowing_year"], 2024)

    def test_непридатний_запис_не_змінює_актуальної_події(self):
        """Актуальний сезон той самий; відступу на старішу подію немає."""
        рядки = [_рядок(рік=2024, урожай=55.0, збирання="2024-07-10"),
                 _рядок(рік=2025, збирання="2025-07-20")]
        журнал = [_журнал(рік=2024, дата="2023-09-20"),
                  _журнал(рік=2025, дата="2025-02-30")]
        вибір = ПС.вибрати(ПОЛЕ, _дані(рядки, журнал))
        self.assertEqual(вибір["latest_terminal_event"]["harvest_season"], 2025)
        self.assertEqual(вибір["selection_state"],
                         "SELECTED_SINGLE_TERMINAL_EVENT")
        self.assertFalse(вибір["factual_sowing_date_is_available"])
        self.assertTrue(вибір["an_older_dated_event_never_replaces_this_one"])
        # Службовий покажчик бачить придатну дату 2024 року й НЕ підміняє
        # нею головну картку.
        службовий = вибір["latest_event_with_a_recorded_date"]
        self.assertEqual(службовий["harvest_season"], 2024)
        self.assertFalse(службовий["is_the_same_event_as_the_main_card"])

    def test_непридатний_запис_не_збільшує_покриття(self):
        рядки = [_рядок(поле=ПОЛЕ, рік=2025, збирання="2025-07-20"),
                 _рядок(поле=ІНШЕ, рік=2025, культура="Горох", урожай=25.0,
                        збирання="2025-07-01")]
        журнал = [_журнал(поле=ПОЛЕ, рік=2025, дата="2025-02-30"),
                  _журнал(поле=ІНШЕ, рік=2025, культура="Горох",
                          дата="2025-03-28")]
        зведення = ПС.покриття(_дані(рядки, журнал, поля=(ПОЛЕ, ІНШЕ)))
        self.assertEqual(зведення["latest_events_with_a_factual_sowing_date"],
                         1)
        self.assertEqual(зведення["factual_date_crops"], {"Горох": 1})
        self.assertEqual(зведення["factual_date_value_states"],
                         {ПС.ОДИН_ДЕНЬ: 1})
        причини = зведення["no_factual_date_reasons"]
        self.assertEqual(sum(причини.values()), 1)
        self.assertTrue(any(ПС.ЗАПИС_НЕПРИДАТНИЙ in к for к in причини))

    def test_три_стани_запису_розрізнені(self):
        """Один день, підтверджений інтервал і непридатний запис."""
        один = self.вибір("2024-09-20")
        інтервал = self.вибір("2024-09-20",
                              у_джерелі="2024-09-18–2024-09-22")
        непридатний = self.вибір("2024-13-45")  # форма є, дня немає
        стани = {
            один["factual_date_value_state"],
            інтервал["factual_date_value_state"],
            непридатний["factual_date_value_state"],
        }
        self.assertEqual(стани, {ПС.ОДИН_ДЕНЬ, ПС.ІНТЕРВАЛ, ПС.НЕ_КАЛЕНДАРНА})
        # «Форма є, дня немає» і «це взагалі не дата» — різні стани.
        self.assertEqual(self.вибір("невідомо", у_джерелі="невідомо")
                         ["factual_date_value_state"], ПС.НЕ_ЧИТАЄТЬСЯ)

    def test_підтверджений_інтервал_лишається_фактом(self):
        """Справжній інтервал не відкидається за те, що він не один день."""
        вибір = self.вибір("2024-09-20", у_джерелі="2024-09-18–2024-09-22")
        self.assertTrue(вибір["factual_sowing_date_is_available"])
        self.assertEqual(вибір["factual_date_value_state"], ПС.ІНТЕРВАЛ)
        придатність = вибір["latest_terminal_event"]["date_usability"]
        self.assertEqual(придатність["record_interval"],
                         {"from": "2024-09-18", "to": "2024-09-22",
                          "days": 5})
        # Жодного фактичного одиничного дня тут немає.
        self.assertIsNone(придатність["record_single_day"])
        self.assertTrue(придатність["single_day_is_not_established"])
        self.assertTrue(придатність
                        ["the_middle_of_an_interval_is_never_a_factual_day"])
        # Рік сівби з інтервалу встановлюється, бо обидва кінці в одному році.
        self.assertEqual(вибір["latest_terminal_event"]["sowing_year"], 2024)

    def test_день_поза_інтервалом_джерела_непридатний(self):
        вибір = self.вибір("2024-10-30", у_джерелі="2024-09-18–2024-09-22")
        self.assertFalse(вибір["factual_sowing_date_is_available"])
        self.assertEqual(вибір["factual_date_value_state"],
                         ПС.ІНТЕРВАЛ_НЕОДНОЗНАЧНИЙ)

    def test_інтервал_через_дві_календарні_роки_не_дає_року_сівби(self):
        вибір = self.вибір("2024-12-28", у_джерелі="2024-12-28–2025-01-04",
                           збирання="2025-07-20")
        self.assertTrue(вибір["factual_sowing_date_is_available"])
        подія = вибір["latest_terminal_event"]
        self.assertIsNone(подія["sowing_year"])
        self.assertEqual(подія["sowing_year_state"],
                         "NOT_ESTABLISHED_INTERVAL_SPANS_TWO_CALENDAR_YEARS")

    def test_джерело_суперечить_без_оголошеного_виправлення(self):
        вибір = self.вибір("2024-09-20", у_джерелі="2024-09-02")
        self.assertFalse(вибір["factual_sowing_date_is_available"])
        self.assertEqual(вибір["factual_date_value_state"],
                         ПС.ДЖЕРЕЛО_СУПЕРЕЧИТЬ)

    def test_оголошене_виправлення_має_право_відрізнятись(self):
        рядки = [_рядок(рік=2025, збирання="2025-07-20")]
        # Форма справжнього зрізу: обидва значення — валідні календарні
        # дні, і вони різні саме тому, що день і місяць переставлено.
        журнал = [_журнал(рік=2025, дата="2024-09-03",
                          у_джерелі="2024-03-09",
                          джерело="виправлено, перестановка день/місяць")]
        вибір = ПС.вибрати(ПОЛЕ, _дані(рядки, журнал))
        self.assertTrue(вибір["factual_sowing_date_is_available"])
        self.assertEqual(вибір["factual_date_value_state"],
                         ПС.ОДИН_ДЕНЬ_ПО_ВИПРАВЛЕННІ)
        походження = вибір["latest_terminal_event"]["date_provenance"]
        self.assertEqual(походження["correction_evidence_state"],
                         "STATED_NOT_DOCUMENTED")
        self.assertEqual(походження["recorded_date_as_in_source"],
                         "2024-03-09")

    def test_та_сама_розбіжність_без_виправлення_непридатна(self):
        """Той самий зсув без оголошеного виправлення воріт не відкриває."""
        рядки = [_рядок(рік=2025, збирання="2025-07-20")]
        журнал = [_журнал(рік=2025, дата="2024-09-03",
                          у_джерелі="2024-03-09", джерело="з таблиці")]
        вибір = ПС.вибрати(ПОЛЕ, _дані(рядки, журнал))
        self.assertFalse(вибір["factual_sowing_date_is_available"])
        self.assertEqual(вибір["factual_date_value_state"],
                         ПС.ДЖЕРЕЛО_СУПЕРЕЧИТЬ)


class ІнтервалиЗапису(unittest.TestCase):
    """E1a · межі, альтернативи й сезон цілого інтервалу."""

    def придатність(self, норм, дж, сезон=2025, збирання="2025-07-20"):
        походження = ПС.походження_дати(
            _журнал(рік=сезон, дата=норм, у_джерелі=дж))
        return ПС.придатність_дати(
            походження, {"harvest_season": сезон,
                         "recorded_harvest_date": збирання})

    def test_некоректна_межа_не_відкидається_мовчки(self):
        for дж in ("2024-09-18–2024-09-32", "2024-09-00–2024-09-22"):
            with self.subTest(джерело=дж):
                пр = self.придатність("2024-09-20", дж)
                self.assertEqual(пр["date_value_state"],
                                 ПС.МЕЖА_НЕ_КАЛЕНДАРНА)
                self.assertFalse(пр["is_usable_record"])
                self.assertTrue(пр["invalid_interval_boundaries"])

    def test_зіпсована_межа_не_скорочується_до_другої(self):
        """Друга межа випадково дорівнює нормалізованому дню."""
        пр = self.придатність("2024-09-20", "2024-09-20–2024-09-32")
        self.assertEqual(пр["date_value_state"], ПС.МЕЖА_НЕ_КАЛЕНДАРНА)
        self.assertFalse(пр["is_usable_record"])
        self.assertIsNone(пр["record_single_day"])
        self.assertIsNone(пр["record_interval"])

    def test_дві_альтернативні_дати_не_стають_інтервалом(self):
        for дж in ("2024-09-18 або 2024-09-22", "2024-09-18, 2024-09-22",
                   "2024-09-18/2024-09-22", "2024-09-18 чи 2024-09-22"):
            with self.subTest(джерело=дж):
                пр = self.придатність("2024-09-20", дж)
                self.assertEqual(пр["date_value_state"], ПС.ДВІ_АЛЬТЕРНАТИВИ)
                self.assertFalse(пр["is_usable_record"])
                self.assertIsNone(пр["record_interval"])
                self.assertEqual(пр["alternative_dates"],
                                 ["2024-09-18", "2024-09-22"])

    def test_нерозпізнана_звʼязка_не_стає_інтервалом(self):
        пр = self.придатність("2024-09-20", "2024-09-18 ~ 2024-09-22")
        self.assertEqual(пр["date_value_state"], ПС.ЗВʼЯЗКА_НЕ_РОЗПІЗНАНА)
        self.assertFalse(пр["is_usable_record"])

    def test_оголошені_звʼязки_інтервалу_працюють(self):
        for звʼязка in ("–", "—", "-", "..", "по", "до"):
            дж = "2024-09-18%s2024-09-22" % (
                звʼязка if звʼязка not in ("по", "до") else " %s " % звʼязка)
            with self.subTest(звʼязка=звʼязка):
                пр = self.придатність("2024-09-20", дж)
                self.assertEqual(пр["date_value_state"], ПС.ІНТЕРВАЛ)
                self.assertTrue(пр["is_usable_record"])

    def test_увесь_інтервал_перевіряється_щодо_сезону(self):
        """Хвіст за врожайним сезоном — така сама суперечність."""
        пр = self.придатність("2025-12-28", "2025-12-28–2026-01-04",
                              сезон=2025, збирання=None)
        self.assertEqual(пр["date_value_state"], ПС.ПІЗНІШЕ_СЕЗОНУ)
        self.assertFalse(пр["is_usable_record"])
        self.assertEqual(пр["boundaries_after_the_harvest_season"],
                         ["2026-01-04"])
        self.assertTrue(пр["whole_interval_was_checked"])

    def test_коректний_інтервал_через_новий_рік_лишається_фактом(self):
        пр = self.придатність("2024-12-28", "2024-12-28–2025-01-04",
                              сезон=2025)
        self.assertEqual(пр["date_value_state"], ПС.ІНТЕРВАЛ)
        self.assertTrue(пр["is_usable_record"])
        self.assertTrue(пр["interval_is_a_fact_not_a_defect"])
        self.assertEqual(пр["record_interval"]["from"], "2024-12-28")
        self.assertEqual(пр["record_interval"]["to"], "2025-01-04")
        self.assertEqual(пр["record_interval"]["days"], 8)

    def test_середина_інтервалу_не_стає_фактичним_днем(self):
        пр = self.придатність("2024-09-20", "2024-09-18–2024-09-22")
        self.assertIsNone(пр["record_single_day"])
        self.assertTrue(пр["single_day_is_not_established"])
        self.assertTrue(пр["the_middle_of_an_interval_is_never_a_factual_day"])
        # Нормалізований день збережений як запис, але не як фактичний день.
        self.assertNotEqual(пр["record_interval"], None)

    def test_однакові_межі_це_один_день(self):
        пр = self.придатність("2024-09-20", "2024-09-20–2024-09-20")
        self.assertEqual(пр["date_value_state"], ПС.ОДИН_ДЕНЬ)
        self.assertEqual(пр["record_single_day"], "2024-09-20")
        self.assertIsNone(пр["record_interval"])

    def test_три_дати_неоднозначні(self):
        пр = self.придатність("2024-09-20",
                              "2024-09-18–2024-09-20–2024-09-22")
        self.assertEqual(пр["date_value_state"], ПС.ІНТЕРВАЛ_НЕОДНОЗНАЧНИЙ)
        self.assertFalse(пр["is_usable_record"])

    def test_інтервал_у_нормалізованій_колонці(self):
        пр = self.придатність("2024-09-18–2024-09-22", "2024-09-18–2024-09-22")
        self.assertEqual(пр["date_value_state"], ПС.ІНТЕРВАЛ)
        self.assertTrue(пр["is_usable_record"])

    def test_інтервал_не_змінює_вибору_події(self):
        рядки = [_рядок(рік=2024, урожай=55.0, збирання="2024-07-10"),
                 _рядок(рік=2025, збирання="2025-07-20")]
        журнал = [_журнал(рік=2025, дата="2024-09-20",
                          у_джерелі="2024-09-18 або 2024-09-22")]
        вибір = ПС.вибрати(ПОЛЕ, _дані(рядки, журнал))
        self.assertEqual(вибір["latest_terminal_event"]["harvest_season"], 2025)
        self.assertFalse(вибір["factual_sowing_date_is_available"])
        self.assertIn(ПС.ДВІ_АЛЬТЕРНАТИВИ, вибір["no_factual_date_reason"])


class ІдентичністьПодії(unittest.TestCase):
    """Дефект 2 · номер рядка не є тожсамістю посіву."""

    def test_ідентичність_не_містить_номера_рядка(self):
        подія = ПС.вибрати(ПОЛЕ, _дані([_рядок()], []))["latest_terminal_event"]
        self.assertEqual(подія["sowing_event_id"],
                         "SYNTH|%s|Пшениця озима|2025" % ПОЛЕ)
        self.assertEqual(подія["sowing_event_id_state"],
                         ПС.ІДЕНТИЧНІСТЬ_ОДНОЗНАЧНА)
        self.assertNotIn("row", подія["sowing_event_id"])
        self.assertTrue(подія["sowing_event_id_has_no_source_row_number"])
        self.assertTrue(подія["source_row_number_is_positional_not_an_identity"])

    def test_перестановка_не_змінює_ідентичності(self):
        рядки = [_рядок(рік=2024, культура="Соя", урожай=30.0,
                        збирання="2024-09-10"),
                 _рядок(рік=2025, збирання="2025-07-20")]
        прямо = ПС.вибрати(ПОЛЕ, _дані(рядки, []))["latest_terminal_event"]
        навпаки = ПС.вибрати(ПОЛЕ, _дані(рядки[::-1], []))[
            "latest_terminal_event"]
        self.assertEqual(прямо["sowing_event_id"], навпаки["sowing_event_id"])
        self.assertNotEqual(прямо["source_row_in_snapshot"],
                            навпаки["source_row_in_snapshot"])

    def test_та_сама_культура_сезону_розрізняється_збиранням(self):
        рядки = [_рядок(рік=2025, збирання="2025-07-05"),
                 _рядок(рік=2025, збирання="2025-07-25")]
        події = ПС.події_поля(ПОЛЕ, _дані(рядки, []))
        ід = [ПС.ідентичність_події(п, події, "SYNTH") for п in події]
        self.assertEqual({і["sowing_event_id_state"] for і in ід},
                         {ПС.ІДЕНТИЧНІСТЬ_ЗА_ЗБИРАННЯМ})
        self.assertEqual(len({і["sowing_event_id"] for і in ід}), 2)
        for і in ід:
            self.assertNotIn("row", і["sowing_event_id"])

    def test_без_підтриманої_ознаки_ідентичність_не_вигадується(self):
        рядки = [_рядок(рік=2025, збирання=None),
                 _рядок(рік=2025, збирання=None)]
        події = ПС.події_поля(ПОЛЕ, _дані(рядки, []))
        ід = [ПС.ідентичність_події(п, події, "SYNTH") for п in події]
        for і in ід:
            self.assertIsNone(і["sowing_event_id"])
            self.assertEqual(і["sowing_event_id_state"],
                             ПС.ІДЕНТИЧНІСТЬ_НЕОДНОЗНАЧНА)


class ДвіКультуриСезону(unittest.TestCase):
    """Дефект 3 · згорнутий контекст поле×рік не є виправленням культури."""

    def test_культура_береться_з_власного_рядка(self):
        рядки = [_рядок(рік=2025, культура="Пшениця озима", урожай=60.0,
                        збирання="2025-07-05"),
                 _рядок(рік=2025, культура="Соя", урожай=30.0,
                        збирання="2025-09-25")]
        for порядок in (рядки, рядки[::-1]):
            with self.subTest(порядок=[р["культура"] for р in порядок]):
                події = ПС.події_поля(ПОЛЕ, _дані(порядок, []))
                культури = {п["crop"] for п in події}
                self.assertEqual(культури, {"Пшениця озима", "Соя"})
                for п in події:
                    self.assertEqual(п["crop"], п["crop_recorded_in_source"])
                    self.assertFalse(п["crop_was_reconciled"])
                    self.assertTrue(п["crop_came_from_this_row_"
                                      "not_from_a_collapsed_context"])

    def test_погоджене_виправлення_культури_збережене(self):
        """Підтримане виправлення ПО РЯДКУ й далі діє."""
        виправлення = {"crop": "Ріпак озимий",
                       "статус_розвʼязання": "SOURCE_CONFLICT_RESOLVED"}
        дані = _дані([_рядок(рік=2025, культура="Соя")], [],
                     узгодження={1: виправлення})
        подія = ПС.вибрати(ПОЛЕ, дані)["latest_terminal_event"]
        self.assertEqual(подія["crop"], "Ріпак озимий")
        self.assertEqual(подія["crop_recorded_in_source"], "Соя")
        self.assertTrue(подія["crop_was_reconciled"])
        self.assertEqual(подія["crop_correction"], виправлення)

    def test_кілька_подій_сезону_не_приєднують_журнал_за_ключем(self):
        рядки = [_рядок(рік=2025, культура="Пшениця озима", урожай=60.0,
                        збирання="2025-07-05"),
                 _рядок(рік=2025, культура="Соя", урожай=30.0,
                        збирання="2025-09-25")]
        журнал = [_журнал(рік=2025, культура="Пшениця озима",
                          дата="2024-09-20")]
        for порядок in (рядки, рядки[::-1]):
            with self.subTest(порядок=[р["культура"] for р in порядок]):
                вибір = ПС.вибрати(ПОЛЕ, _дані(порядок, журнал))
                подія = вибір["latest_terminal_event"]
                self.assertEqual(подія["crop"], "Соя")
                self.assertEqual(подія["date_link"]["link_state"],
                                 "BLOCKED_CROP_MISMATCH")
                self.assertFalse(вибір["factual_sowing_date_is_available"])
                self.assertEqual(вибір["no_factual_date_reason"],
                                 ПС.ЗВʼЯЗОК_ЗАБЛОКОВАНО)
                # Пшеничній події того ж сезону журнал теж не належить
                # однозначно: ключ поле×рік її не адресує.
                події = ПС.події_поля(ПОЛЕ, _дані(порядок, журнал))
                пшениця = next(п for п in події
                               if п["crop"] == "Пшениця озима")
                зв = ПС._звʼязок_дати(ПОЛЕ, пшениця,
                                      _дані(порядок, журнал), події)
                self.assertEqual(зв["link_state"],
                                 "AMBIGUOUS_EVENT_TO_OPERATION_LINK")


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

    def _прочитати(self, історія, журнал):
        база = self.root / "_АІК_база" / "проміжне"
        (база / "yields_all.json").write_text(
            json.dumps(історія, ensure_ascii=False), encoding="utf-8")
        (база / "agronomy.json").write_text(
            json.dumps(журнал, ensure_ascii=False), encoding="utf-8")
        контекст = ДЖ.прочитати(self.root, "SYNTH",
                                y0=SimpleNamespace(factual_status=_статус))
        журнал_словник, колонки = НД.журнал_операцій(self.root)
        сирі, _ = НД.журнал_операцій_сирі(self.root)
        return НД.Дані(контекст, журнал=журнал_словник,
                       журнал_колонки=колонки, журнал_сирі=сирі)

    def test_дві_культури_сезону_в_обох_порядках_рядків(self):
        """Дефект 3 · через чинний читач і чинний Y0, обидва порядки.

        Журнал має лише пшеницю цього сезону. Згорнутий контекст
        `поле × рік` залежить від порядку рядків, тому раніше соєва подія
        у зворотному порядку ставала «пшеницею» і приєднувала пшеничний
        журнал. Тепер культура приходить із власного рядка, і результат
        однаковий в обох порядках.
        """
        пшениця = _рядок(рік=2025, культура="Пшениця озима", урожай=60.0,
                         збирання="2025-07-05")
        соя = _рядок(рік=2025, культура="Соя", урожай=30.0,
                     збирання="2025-09-25")
        журнал = [_журнал(рік=2025, культура="Пшениця озима",
                          дата="2024-09-20", джерело="з таблиці")]
        результати = []
        for порядок in ([пшениця, соя], [соя, пшениця]):
            дані = self._прочитати(порядок, журнал)
            вибір = ПС.вибрати(ПОЛЕ, дані)
            подія = вибір["latest_terminal_event"]
            self.assertEqual(подія["crop"], "Соя")
            self.assertEqual(подія["crop_recorded_in_source"], "Соя")
            self.assertFalse(подія["crop_was_reconciled"])
            self.assertEqual(подія["date_link"]["link_state"],
                             "BLOCKED_CROP_MISMATCH")
            self.assertFalse(вибір["factual_sowing_date_is_available"])
            self.assertEqual(вибір["no_factual_date_reason"],
                             ПС.ЗВʼЯЗОК_ЗАБЛОКОВАНО)
            текст = json.dumps(вибір, ensure_ascii=False, sort_keys=True,
                               default=str)
            значення = json.loads(текст)
            значення["latest_terminal_event"].pop("source_row_in_snapshot")
            значення.pop("input_snapshot")
            результати.append(значення)
        self.assertEqual(результати[0], результати[1])
        self.assertEqual(
            результати[0]["latest_terminal_event"]["sowing_event_id"],
            "SYNTH|%s|Соя|2025" % ПОЛЕ)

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


class ПідключенняДоПелюстки(unittest.TestCase):
    """E1b · перевірений контекст доходить до серверного потоку D2."""

    ЦІЛЬ = {"field": ПОЛЕ, "crop": "Пшениця озима", "season": 2025}

    def оцінка(self, рядки=None, журнал=(), погода=None):
        from app.core.напрями import оцінювачі as ОЦ
        дані = _дані(рядки if рядки is not None else [_рядок(рік=2025)],
                     журнал, погода=погода)
        return ОЦ.сівба(dict(self.ЦІЛЬ), дані).як_словник()

    @property
    def медіана(self):
        return {(ПОЛЕ, "Пшениця озима", 2025): {
            "дата_посіву": "2024-09-15",
            "джерело_вікна": "медіана по культурі"}}

    def test_погодна_реконструкція_не_стає_датою_події(self):
        о = self.оцінка(погода=self.медіана)
        запис = о["observations"][0]
        self.assertIsNone(запис["sowing_date"])
        self.assertFalse(запис["sowing_date_is_recorded_fact"])
        # Реконструйована дата лишається видимою, але названою чужою.
        реконструкція = next(з for з in о["observations"]
                             if "reconstructed_date" in з)
        self.assertEqual(реконструкція["reconstructed_date"], "2024-09-15")
        self.assertTrue(реконструкція["it_is_not_the_sowing_date_of_this_event"])

    def test_присуд_вікна_не_стоїть_на_реконструйованій_даті(self):
        ціль = dict(self.ЦІЛЬ, crop="Ріпак озимий")
        from app.core.напрями import оцінювачі as ОЦ
        погода = {(ПОЛЕ, "Ріпак озимий", 2025): {
            "дата_посіву": "2024-08-20",
            "джерело_вікна": "медіана по культурі"}}
        без = ОЦ.сівба(ціль, _дані([_рядок(рік=2025, культура="Ріпак озимий")],
                                   [], погода=погода)).як_словник()
        self.assertNotIn("sowing_date_vs_sourced_windows",
                         без["component_assessments"])
        зі = ОЦ.сівба(ціль, _дані(
            [_рядок(рік=2025, культура="Ріпак озимий")],
            [_журнал(рік=2025, культура="Ріпак озимий", дата="2024-08-20")],
            погода=погода)).як_словник()
        self.assertIn("sowing_date_vs_sourced_windows",
                      зі["component_assessments"])

    def test_подія_доходить_до_пелюстки_без_втрат(self):
        о = self.оцінка(журнал=[_журнал(рік=2025)])
        блок = о["component_assessments"]["d2_sowing_event"]
        self.assertTrue(блок["factual_sowing_date_is_available"])
        self.assertEqual(блок["factual_single_day"], "2024-09-20")
        self.assertEqual(блок["factual_date_value_state"], ПС.ОДИН_ДЕНЬ)
        подія = блок["target_event"]
        self.assertEqual(подія["date_provenance"]["provenance_class"],
                         ПС.З_ТАБЛИЦІ)
        self.assertEqual(подія["date_usability"]["date_value_state"],
                         ПС.ОДИН_ДЕНЬ)
        self.assertEqual(подія["sowing_year"], 2024)
        self.assertEqual(подія["predecessor"]["state"],
                         "UNKNOWN_NO_ADJACENT_SEASON_ROW")
        self.assertEqual(подія["area"]["event_area_state"],
                         "AREA_NOT_RECORDED_FOR_EVENT")

    def test_версії_входу_й_механізму_читання_простежувані(self):
        блок = self.оцінка(журнал=[_журнал(рік=2025)])[
            "component_assessments"]["d2_sowing_event"]
        self.assertEqual(блок["method_version"], ПС.ВЕРСІЯ_ЧИТАННЯ)
        self.assertEqual(блок["input_snapshot"], "еталон-synthetic")
        адреса = блок["address"]
        self.assertEqual(адреса["harvest_season"], 2025)
        self.assertEqual(адреса["sowing_year"], 2024)
        self.assertEqual(адреса["input_snapshot"], "еталон-synthetic")
        self.assertEqual(адреса["method_version"], ПС.ВЕРСІЯ_ЧИТАННЯ)
        self.assertTrue(адреса["winter_crops_keep_sowing_and_harvest_years_"
                               "apart"])
        тожсамість = блок["assessment_identity"]
        self.assertTrue(тожсамість["assessment_id"].startswith(
            "d2-sowing-event-"))
        self.assertTrue(тожсамість["no_parallel_fact_store_or_ledger_was_"
                                   "created"])

    def test_пелюстка_знає_чи_ціль_є_актуальною_подією(self):
        from app.core.напрями import оцінювачі as ОЦ
        рядки = [_рядок(рік=2025),
                 _рядок(рік=2026, культура="Соя", урожай=30.0,
                        збирання="2026-09-10")]
        дані = _дані(рядки, [_журнал(рік=2025)])
        стара = ОЦ.сівба(dict(self.ЦІЛЬ), дані).як_словник()
        блок = стара["component_assessments"]["d2_sowing_event"]
        self.assertFalse(блок["this_target_is_the_latest_terminal_event"])
        self.assertEqual(блок["latest_terminal_event_address"]
                         ["harvest_season"], 2026)
        актуальна = ОЦ.сівба({"field": ПОЛЕ, "crop": "Соя", "season": 2026},
                             дані).як_словник()
        self.assertTrue(актуальна["component_assessments"]["d2_sowing_event"]
                        ["this_target_is_the_latest_terminal_event"])

    def test_новий_урожай_дає_нову_тожсамість_а_стара_лишається(self):
        """T28 на рівні підключення: оцінка не перезаписується безслідно."""
        рядки = [_рядок(рік=2025)]
        нові = рядки + [_рядок(рік=2026, культура="Соя", урожай=30.0,
                               збирання="2026-09-10")]
        від = ПС.для_цілі(ПОЛЕ, "Пшениця озима", 2025,
                          _дані(рядки, [_журнал(рік=2025)]))
        до = ПС.для_цілі(ПОЛЕ, "Пшениця озима", 2025,
                         _дані(нові, [_журнал(рік=2025)]))
        # Та сама ціль, той самий механізм читання — отже та сама тожсамість
        # оцінки, бо знімок у синтетичному контексті оголошений однаковим.
        self.assertEqual(від["assessment_identity"]["reading_mechanism_version"],
                         до["assessment_identity"]["reading_mechanism_version"])
        # Але актуальна подія поля вже інша, і це видно з самої оцінки.
        self.assertTrue(від["this_target_is_the_latest_terminal_event"])
        self.assertFalse(до["this_target_is_the_latest_terminal_event"])
        self.assertEqual(до["latest_terminal_event_address"]["harvest_season"],
                         2026)
        self.assertTrue(від["assessment_identity"]
                        ["a_new_confirmed_harvest_yields_a_new_assessment_id"])
        self.assertTrue(від["assessment_identity"]
                        ["the_previous_assessment_keeps_its_own_snapshot_and_id"])

    def test_тожсамість_оцінки_змінюється_разом_зі_знімком(self):
        дані = _дані([_рядок(рік=2025)], [_журнал(рік=2025)])
        перша = ПС.для_цілі(ПОЛЕ, "Пшениця озима", 2025, дані)
        дані.контекст.знімок = "еталон-інший"
        друга = ПС.для_цілі(ПОЛЕ, "Пшениця озима", 2025, дані)
        self.assertNotEqual(перша["assessment_identity"]["assessment_id"],
                            друга["assessment_identity"]["assessment_id"])

    def test_кількісний_адаптер_без_нового_входу_не_змінився(self):
        from app.core.напрями import кількісно as КВ
        старий = КВ.сівба_кількісно("2024-09-20", "з таблиці", 4.2, True)
        нові_ключі = {"sowing_date_value_state", "why_no_factual_sowing_date",
                      "sowing_date_interval", "d2_numeric_eligibility",
                      "this_target_is_the_latest_terminal_event"}
        self.assertFalse(нові_ключі & set(старий))
        з_контекстом = КВ.сівба_кількісно(
            "2024-09-20", "з таблиці", 4.2, True,
            придатність={"factual_date_value_state": ПС.ОДИН_ДЕНЬ,
                         "no_factual_date_reason": None,
                         "factual_interval": None,
                         "this_target_is_the_latest_terminal_event": True,
                         "numeric_eligibility": "NOT_EVALUATED"})
        self.assertEqual(з_контекстом["sowing_date_value_state"],
                         ПС.ОДИН_ДЕНЬ)
        self.assertEqual(з_контекстом["d2_numeric_eligibility"],
                         "NOT_EVALUATED")
        # Числа не зʼявилось: ті самі заблоковані величини, що й були.
        self.assertEqual(старий["sowing_response_delta_y"],
                         з_контекстом["sowing_response_delta_y"])
        self.assertEqual(старий["agronomic_window"],
                         з_контекстом["agronomic_window"])

    def test_підключення_не_створює_грошей_і_приписів(self):
        о = self.оцінка(журнал=[_журнал(рік=2025)])
        текст = json.dumps(о, ensure_ascii=False, default=str).lower()
        for токен in ("recommended_date", "optimal_window",
                      "shift_days", "solver", "planning_private"):
            with self.subTest(токен=токен):
                self.assertNotIn(токен, текст)
        self.assertEqual(о["conditional_scenarios"], [])
        self.assertFalse(о["has_a_computed_numeric_effect"])
        self.assertEqual(о["component_assessments"]["d2_sowing_event"]
                         ["numeric_eligibility"], "NOT_EVALUATED")

    def test_контекст_без_сирих_рядків_має_названий_стан(self):
        """Стислий контекст не валить напрям і не робить медіану фактом."""
        дані = _дані([_рядок(рік=2025)], [_журнал(рік=2025)])
        дані.контекст.сирі_рядки = {}
        блок = ПС.для_цілі(ПОЛЕ, "Пшениця озима", 2025, дані)
        self.assertEqual(блок["snapshot_rows_state"],
                         "SNAPSHOT_ROWS_NOT_AVAILABLE_IN_THIS_CONTEXT")
        self.assertIsNone(блок["this_target_is_the_latest_terminal_event"])
        # Походження дати однаково перевірене.
        self.assertTrue(блок["factual_sowing_date_is_available"])
        дані.журнал[(ПОЛЕ, 2025)]["джерело_дати_посіву"] = "медіана культури"
        блок = ПС.для_цілі(ПОЛЕ, "Пшениця озима", 2025, дані)
        self.assertFalse(блок["factual_sowing_date_is_available"])
        self.assertEqual(блок["no_factual_date_reason"],
                         ПС.ПОХОДЖЕННЯ_НЕ_ФАКТ)


def _шляхи_зі_значенням(o, значення, шлях=()):
    """Усі місця результату, де взагалі лежить це сире значення."""
    if isinstance(o, dict):
        for k, v in o.items():
            for p in _шляхи_зі_значенням(v, значення, шлях + (str(k),)):
                yield p
    elif isinstance(o, list):
        for i, v in enumerate(o):
            for p in _шляхи_зі_значенням(v, значення, шлях + ("[%d]" % i,)):
                yield p
    elif isinstance(o, str) and значення in o:
        yield шлях


# Де сире значення запису лежати ПОВИННО: сам запис, його походження,
# придатність, явно названий інтервал і вхід порівняння з його причиною.
ХВОСТИ_ЗАПИСУ = ("recorded_date", "recorded_date_as_in_source",
                 "record_single_day", "recorded_value_in_the_source",
                 "дата_посіву", "дата_посіву_у_джерелі",
                 "interval_source_text")
ГІЛКИ_ЗАПИСУ = ("date_provenance", "date_usability", "sowing_date_interval",
                "factual_interval", "recorded_interval",
                "window_comparison_input")
# Оголошена спільна адреса контексту D1 існувала до D2, її склад і ключ
# кешу є тожсамістю D1 і цим етапом не змінюються. Вона має бути явно
# позначена як сирий запис — це перевіряється окремо.
ГІЛКА_D1 = "d1_shared_context_adapter"


class НаскрізноЧерезПелюстку(unittest.TestCase):
    """E1b · справжня `оцінювачі.сівба`, не лише селектор.

    Перевіряються саме кінцеві `observations`, `quantities` і присуд
    вікна: саме там споживач обходив обмеження перевіреного контексту.
    """

    # Ріпак озимий вибраний навмисно: канонічна книга має для нього
    # джерельні вікна з датами, тому недопустимий присуд вікна тут
    # справді МОЖЕ зʼявитись, і його відсутність є змістовною.
    КУЛЬТУРА = "Ріпак озимий"

    def оцінити(self, журнал=(), погода=None):
        from app.core.напрями import оцінювачі as ОЦ
        дані = _дані([_рядок(рік=2025, культура=self.КУЛЬТУРА)], журнал,
                     погода=погода)
        ціль = {"field": ПОЛЕ, "crop": self.КУЛЬТУРА, "season": 2025}
        return ОЦ.сівба(ціль, дані).як_словник(), дані

    def журнал(self, **зміни):
        return [_журнал(рік=2025, культура=self.КУЛЬТУРА, **зміни)]

    def test_книга_справді_має_вікна_для_цієї_культури(self):
        """Інакше відсутність присуду нічого не доводила б."""
        from app.core.напрями import норма_книга as КНИГА
        вікна = КНИГА.дата_у_вікнах(self.КУЛЬТУРА, "2024-08-20")
        self.assertTrue([в for в in вікна if в["state"] == "EXTRACTED"])

    def test_1_одиничний_фактичний_день(self):
        о, _ = self.оцінити(self.журнал(дата="2024-08-20"))
        спост = о["observations"][0]
        self.assertEqual(спост["sowing_date"], "2024-08-20")
        self.assertTrue(спост["sowing_date_is_recorded_fact"])
        self.assertIsNone(спост["sowing_date_interval"])
        self.assertEqual(о["quantities"]["sowing_date"]["value"], "2024-08-20")
        self.assertEqual(о["quantities"]["sowing_date"]["status"],
                         "COMPUTED")
        # Один день — єдиний випадок, коли присуд вікна дозволений.
        self.assertIn("sowing_date_vs_sourced_windows",
                      о["component_assessments"])
        self.assertEqual(о["component_assessments"]
                         ["window_comparison_input_state"], ПС.ВХІД_ОДИН_ДЕНЬ)

    def test_2_підтверджений_інтервал(self):
        о, _ = self.оцінити(self.журнал(
            дата="2024-08-20", у_джерелі="2024-08-18–2024-08-22"))
        спост = о["observations"][0]
        # Інтервал лишається інтервалом; жодна його межа не стає датою.
        self.assertIsNone(спост["sowing_date"])
        self.assertEqual(спост["sowing_date_interval"],
                         {"from": "2024-08-18", "to": "2024-08-22",
                          "days": 5})
        self.assertTrue(спост["sowing_date_is_recorded_fact"])
        self.assertIsNone(о["quantities"]["sowing_date"]["value"])
        self.assertEqual(о["quantities"]["sowing_date"]["status"],
                         "BLOCKED_WITH_REASON")
        # Присуду вікна немає, і причина названа саме інтервалом.
        self.assertNotIn("sowing_date_vs_sourced_windows",
                         о["component_assessments"])
        self.assertEqual(о["component_assessments"]
                         ["window_comparison_input_state"], ПС.ВХІД_ІНТЕРВАЛ)
        причини = [р for р in о["missing_model_reasons"]
                   if р.get("window_comparison_state") == ПС.ВХІД_ІНТЕРВАЛ]
        self.assertTrue(причини)
        self.assertIn("single recorded sowing day",
                      причини[0]["what_is_missing"])
        # Межі не просочились у жодне інше поле результату.
        for межа in ("2024-08-18", "2024-08-22"):
            шляхи = [".".join(ш) for ш
                     in _шляхи_зі_значенням(о, межа)]
            недозволені = [ш for ш in шляхи
                           if not any(ш.endswith(х) for х in ХВОСТИ_ЗАПИСУ)
                           and not any(г in ш for г in ГІЛКИ_ЗАПИСУ)
                           and ГІЛКА_D1 not in ш]
            self.assertEqual(недозволені, [], межа)

    def test_3_реконструкція_в_журналі(self):
        о, _ = self.оцінити(self.журнал(
            дата="2024-08-20", джерело="реконструкція за аналогією",
            впевненість="низька"))
        спост = о["observations"][0]
        self.assertIsNone(спост["sowing_date"])
        self.assertFalse(спост["sowing_date_is_recorded_fact"])
        # Вихідний запис і причина збережені.
        self.assertEqual(спост["recorded_value_in_the_source"], "2024-08-20")
        self.assertEqual(спост["why_no_factual_sowing_date"],
                         ПС.ПОХОДЖЕННЯ_НЕ_ФАКТ)
        self.assertIsNone(о["quantities"]["sowing_date"]["value"])
        self.assertNotIn("sowing_date_vs_sourced_windows",
                         о["component_assessments"])
        self.assertEqual(о["component_assessments"]
                         ["window_comparison_input_state"],
                         ПС.ВХІД_НЕМА_ДАТИ)

    def test_4_непридатна_дата(self):
        о, _ = self.оцінити(self.журнал(дата="2025-02-30"))
        спост = о["observations"][0]
        self.assertIsNone(спост["sowing_date"])
        self.assertEqual(спост["recorded_value_in_the_source"], "2025-02-30")
        self.assertEqual(спост["sowing_date_value_state"], ПС.НЕ_КАЛЕНДАРНА)
        self.assertIn(ПС.ЗАПИС_НЕПРИДАТНИЙ, спост["why_no_factual_sowing_date"])
        self.assertIsNone(о["quantities"]["sowing_date"]["value"])
        self.assertNotIn("sowing_date_vs_sourced_windows",
                         о["component_assessments"])

    def test_5_відсутня_дата(self):
        о, _ = self.оцінити([])
        спост = о["observations"][0]
        self.assertIsNone(спост["sowing_date"])
        self.assertEqual(спост["sowing_date_value_state"], ПС.ДАТИ_НЕМАЄ)
        self.assertEqual(спост["why_no_factual_sowing_date"],
                         ПС.БЕЗ_ЖУРНАЛУ_ПОЛЯ)
        self.assertNotIn("sowing_date_vs_sourced_windows",
                         о["component_assessments"])
        self.assertEqual(о["evaluation_state"], "NOT_EVALUATED_REQUIRED_INPUT_MISSING")

    def test_медіана_погоди_не_проходить_жодним_полем(self):
        погода = {(ПОЛЕ, self.КУЛЬТУРА, 2025): {
            "дата_посіву": "2024-08-15",
            "джерело_вікна": "медіана по культурі"}}
        о, _ = self.оцінити([], погода=погода)
        self.assertIsNone(о["observations"][0]["sowing_date"])
        self.assertNotIn("sowing_date_vs_sourced_windows",
                         о["component_assessments"])
        шляхи = [".".join(ш) for ш in _шляхи_зі_значенням(о, "2024-08-15")]
        # Реконструйована дата живе ЛИШЕ у своєму названому спостереженні.
        self.assertTrue(шляхи)
        for ш in шляхи:
            self.assertTrue(ш.endswith("reconstructed_date"), ш)

    def test_спільна_адреса_d1_позначена_як_сирий_запис(self):
        """Адресу D1 цей етап не змінює, але її роль має бути названа."""
        о, _ = self.оцінити(self.журнал(
            дата="2024-08-20", джерело="реконструкція за аналогією",
            впевненість="низька"))
        блок = о["component_assessments"][ГІЛКА_D1]
        self.assertEqual(блок["recorded_sowing_date"], "2024-08-20")
        self.assertTrue(блок["recorded_sowing_date_is_the_raw_journal_record"])
        self.assertTrue(блок["recorded_sowing_date_is_not_the_d2_admitted_"
                             "factual_day"])
        self.assertEqual(блок["the_d2_verdict_on_this_record_is_in"],
                         "component_assessments.d2_sowing_event")

    def test_усі_споживачі_контексту_тримають_те_саме_обмеження(self):
        """Прохід споживачами: обмеження не губиться в іншому полі."""
        from app.core.напрями import оцінювачі as ОЦ
        for опис, журнал in (
            ("інтервал", self.журнал(дата="2024-08-20",
                                     у_джерелі="2024-08-18–2024-08-22")),
            ("реконструкція", self.журнал(
                дата="2024-08-20", джерело="реконструкція за аналогією",
                впевненість="низька")),
            ("недопущене", self.журнал(дата="2024-08-20",
                                       джерело="взято з пошти")),
        ):
            дані = _дані([_рядок(рік=2025, культура=self.КУЛЬТУРА)], журнал)
            ціль = {"field": ПОЛЕ, "crop": self.КУЛЬТУРА, "season": 2025}
            споживачі = {
                "петал": ОЦ.сівба(ціль, дані).як_словник(),
                "для_цілі": ПС.для_цілі(ПОЛЕ, self.КУЛЬТУРА, 2025, дані),
                "вибрати": ПС.вибрати(ПОЛЕ, дані),
                "покриття": ПС.покриття(дані),
            }
            for імʼя, вихід in споживачі.items():
                with self.subTest(випадок=опис, споживач=імʼя):
                    шляхи = [".".join(ш) for ш
                             in _шляхи_зі_значенням(вихід, "2024-08-20")]
                    недозволені = [
                        ш for ш in шляхи
                        if not any(ш.endswith(х) for х in ХВОСТИ_ЗАПИСУ)
                        and not any(г in ш for г in ГІЛКИ_ЗАПИСУ)
                        and ГІЛКА_D1 not in ш]
                    self.assertEqual(недозволені, [])

    def test_жодного_числа_й_жодної_гривні_в_усіх_пʼяти_випадках(self):
        from app.core.напрями import оцінювачі as ОЦ
        випадки = [[], self.журнал(дата="2024-08-20"),
                   self.журнал(дата="2024-08-20",
                               у_джерелі="2024-08-18–2024-08-22"),
                   self.журнал(дата="2024-08-20",
                               джерело="реконструкція за аналогією",
                               впевненість="низька"),
                   self.журнал(дата="2025-02-30")]
        for журнал in випадки:
            дані = _дані([_рядок(рік=2025, культура=self.КУЛЬТУРА)], журнал)
            ціль = {"field": ПОЛЕ, "crop": self.КУЛЬТУРА, "season": 2025}
            о = ОЦ.сівба(ціль, дані).як_словник()
            with self.subTest(журнал=bool(журнал)):
                текст = json.dumps(о, ensure_ascii=False, default=str).lower()
                for токен in ("recommended_date",
                              "optimal_window", "shift_days", "solver",
                              "planning_private"):
                    self.assertNotIn(токен, текст)
                for cell in о["component_assessments"]["d2_client_projection"]["cells"].values():
                    self.assertIsNone(cell["value_t_ha"])
                    self.assertIsNone(cell["value_uah_per_ha"])
                self.assertFalse(о["has_a_computed_numeric_effect"])
                self.assertEqual(о["conditional_scenarios"], [])


if __name__ == "__main__":
    unittest.main()
