# -*- coding: utf-8 -*-
"""Оголошена Власником технологія — третій клас факту, не тихий default.

Що стережуть ці перевірки:

· порядок чотирьох класів із R1 §3.1 дотриманий буквально. Запис
  операції сильніший за оголошення, оголошення сильніше за сценарій,
  сценарій сильніший за `UNKNOWN` — і витіснене оголошення лишається
  ВИДИМИМ, а не зникає без слідів;
· оригінал не переписується. `recorded_value` і `value` живуть
  окремими ключами, і жодна функція цього шару не торкається журналу;
· чуже господарство не успадковує нічого. Перевірка власності та сама,
  що в модельованого ґрунту: `farm_id` плюс точний SHA-256 сирих
  байтів канонічного реєстру;
· неоднозначне речення Власника не стає числом. Про соняшник сказано
  «не 70» — це не значення, і воно дає `UNKNOWN` з причиною;
· культура, про яку не оголошували, не бере оголошення сусідньої;
· оголошення не є приписом на майбутнє: `is_a_future_prescription`
  лишається `False` в кожній відповіді цього шару;
· шар несе ЗАКРИТИЙ перелік вимірів. Це не чорний хід, яким у контекст
  заходить довільне поле.
"""
import hashlib
import io
import json
import pathlib
import sys
import tempfile
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import оголошена_практика as ОП  # noqa: E402
from app.core.еталон import джерела as ДЖ              # noqa: E402

ФЕРМА = "ТестГосподарство"
РЕЄСТР = [{"field_id": "F-001", "площа_га": 10.0},
          {"field_id": "F-002", "площа_га": 20.0}]


def _побудувати(корінь, farm_id=ФЕРМА, реєстр_sha=None, культури=None,
                неоднозначні=None, під_фермою=True, реєстр=РЕЄСТР):
    """Приватний носій оголошення у тимчасовій теці · без господарських даних."""
    корінь = pathlib.Path(корінь)
    шлях_реєстру = корінь / ДЖ.ДЖЕРЕЛА["field_registry"][0]
    шлях_реєстру.parent.mkdir(parents=True, exist_ok=True)
    сирі = json.dumps(реєстр, ensure_ascii=False).encode("utf-8")
    шлях_реєстру.write_bytes(сирі)
    документ = {
        "provenance": {
            "farm_id": farm_id,
            "field_registry_sha256": (реєстр_sha
                                      or hashlib.sha256(сирі).hexdigest()),
            "version": "owner-practice/1.0",
            "declared_on": "2026-10-11",
            "source_locator": "тестове оголошення",
        },
        "crops": культури if культури is not None else {
            "Кукурудза на зерно": {"row_spacing_cm": 70.0},
            "Ріпак озимий": {"row_spacing_cm": 12.5},
        },
        "ambiguous": неоднозначні if неоднозначні is not None else {
            "Соняшник": {"dimension": "row_spacing_cm",
                         "why": "речення містить «не 70» і не називає числа"},
        },
    }
    тека = ((корінь / ФЕРМА) if під_фермою else корінь)
    тека = тека / "_АІК_звіт" / "практика"
    тека.mkdir(parents=True, exist_ok=True)
    (тека / ОП.ІМʼЯ_ФАЙЛУ).write_text(
        json.dumps(документ, ensure_ascii=False), encoding="utf-8")
    return корінь


class ЧитанняНосія(unittest.TestCase):

    def test_власність_підтверджено(self):
        with tempfile.TemporaryDirectory() as т:
            _побудувати(т)
            ог, пров = ОП.прочитати(т, ФЕРМА)
            self.assertEqual(пров["state"], ОП.НОСІЙ_ОК)
            self.assertEqual(пров["origin"], "FARM_SCOPED")
            self.assertTrue(пров["farm_matches"])
            self.assertTrue(пров["registry_sha256_matches"])
            self.assertIn("Кукурудза на зерно", ог["crops"])
            self.assertFalse(пров["is_a_future_prescription"])

    def test_інше_господарство_не_успадковує(self):
        """Збіг назви культури не підтягує оголошення чужої ферми."""
        with tempfile.TemporaryDirectory() as т:
            _побудувати(т, farm_id="ЧужеГосподарство")
            ог, пров = ОП.прочитати(т, ФЕРМА)
            self.assertEqual(ог, {})
            self.assertEqual(пров["state"], ОП.НОСІЙ_ВІДХИЛЕНО)
            self.assertIn("PRACTICE_CARRIER_DIFFERENT_OR_UNDECLARED_FARM",
                          пров["rejected_reason_codes"])

    def test_інший_реєстр_відхилено(self):
        """Оголошення, яке не назвало ТОЧНІ байти реєстру, не доказ."""
        with tempfile.TemporaryDirectory() as т:
            _побудувати(т, реєстр_sha="0" * 64)
            ог, пров = ОП.прочитати(т, ФЕРМА)
            self.assertEqual(ог, {})
            self.assertIn("PRACTICE_CARRIER_DIFFERENT_OR_UNDECLARED_REGISTRY",
                          пров["rejected_reason_codes"])

    def test_немає_носія_це_не_default(self):
        with tempfile.TemporaryDirectory() as т:
            шлях = pathlib.Path(т) / ДЖ.ДЖЕРЕЛА["field_registry"][0]
            шлях.parent.mkdir(parents=True, exist_ok=True)
            шлях.write_text(json.dumps(РЕЄСТР), encoding="utf-8")
            ог, пров = ОП.прочитати(т, ФЕРМА)
            self.assertEqual(пров["state"], ОП.НОСІЙ_НЕМА)
            self.assertTrue(пров["missing_is_not_a_default"])

    def test_небезпечна_назва_ферми(self):
        with tempfile.TemporaryDirectory() as т:
            for погане in ("", " ", "../втеча", "_службова", "a/b"):
                ог, пров = ОП.прочитати(т, погане)
                self.assertEqual(ог, {})
                self.assertEqual(пров["state"], ОП.НОСІЙ_ФЕРМА, погане)

    def test_без_реєстру_немає_підтвердження(self):
        with tempfile.TemporaryDirectory() as т:
            ог, пров = ОП.прочитати(т, ФЕРМА)
            self.assertEqual(пров["state"], ОП.НОСІЙ_РЕЄСТР)

    def test_спільний_шлях_теж_перевіряється(self):
        """LEGACY_SHARED розташування не звільняє від перевірки власності."""
        with tempfile.TemporaryDirectory() as т:
            _побудувати(т, під_фермою=False)
            ог, пров = ОП.прочитати(т, ФЕРМА)
            self.assertEqual(пров["state"], ОП.НОСІЙ_ОК)
            self.assertEqual(пров["origin"], "LEGACY_SHARED")


class МодельнаМасаПриватногоНосія(unittest.TestCase):
    def test_tsw_cannot_cross_farm_or_registry_and_does_not_write_sources(self):
        with tempfile.TemporaryDirectory() as temp:
            _побудувати(temp)
            path=pathlib.Path(temp)/ФЕРМА/'_АІК_звіт'/'практика'/ОП.ІМʼЯ_ФАЙЛУ
            doc=json.loads(path.read_text('utf8'))
            doc['modelled_seed_weights']={'Пшениця озима':{
                'value_g':40,'status':'OWNER_APPROVED_LOW',
                'applies_until':'OWNER_REPLACES_OR_REVOKES',
                'source_locator':'owner test','declared_on':'2026-10-14'}}
            for farm,sha,expected in [(ФЕРМА,doc['provenance']['field_registry_sha256'],40),
                                      ('AnotherFarm',doc['provenance']['field_registry_sha256'],None),
                                      (ФЕРМА,'0'*64,None)]:
                doc['provenance'].update(farm_id=farm,field_registry_sha256=sha)
                path.write_text(json.dumps(doc),encoding='utf8')
                before=path.read_bytes()
                data,_=ОП.прочитати(temp,ФЕРМА)
                result=ОП.модельна_м1000('Пшениця озима',data)
                self.assertEqual((result or {}).get('value_g'),expected)
                self.assertEqual(before,path.read_bytes())


class ПорядокКласів(unittest.TestCase):

    def setUp(self):
        self.тека = tempfile.TemporaryDirectory()
        _побудувати(self.тека.name)
        self.ог, _ = ОП.прочитати(self.тека.name, ФЕРМА)

    def tearDown(self):
        self.тека.cleanup()

    def test_оголошення_дає_число_з_походженням(self):
        r = ОП.розвʼязати("row_spacing_cm", "Кукурудза на зерно", 2024,
                          оголошення=self.ог)
        self.assertEqual(r["value"], 70.0)
        self.assertEqual(r["origin"], ОП.ОГОЛОШЕНО)
        self.assertEqual(r["source_class"], "OWNER_STATEMENT")
        self.assertFalse(r["is_a_measurement"])
        self.assertFalse(r["is_a_manufacturer_passport"])
        self.assertEqual(r["scope"]["applies_to"],
                         "HISTORICAL_REPLAY_OF_THE_RECORDED_SEASONS")
        self.assertFalse(r["is_a_future_prescription"])

    def test_запис_операції_сильніший_і_витіснення_видно(self):
        r = ОП.розвʼязати("row_spacing_cm", "Кукурудза на зерно", 2024,
                          записане=45.0, оголошення=self.ог)
        self.assertEqual(r["value"], 45.0)
        self.assertEqual(r["origin"], ОП.ЗАПИС)
        self.assertEqual(r["recorded_value"], 45.0)
        витіснене = r["declaration_present_but_overridden"]
        self.assertEqual(витіснене["declared_value"], 70.0)
        self.assertEqual(витіснене["why"], ОП.ВИТІСНЕНО)

    def test_оригінал_не_переписується(self):
        """`value` і `recorded_value` — різні ключі, і це не косметика."""
        r = ОП.розвʼязати("row_spacing_cm", "Кукурудза на зерно", 2024,
                          оголошення=self.ог)
        self.assertEqual(r["value"], 70.0)
        self.assertIsNone(r["recorded_value"])

    def test_неоднозначне_речення_не_стає_числом(self):
        r = ОП.розвʼязати("row_spacing_cm", "Соняшник", 2022,
                          оголошення=self.ог)
        self.assertIsNone(r["value"])
        self.assertEqual(r["origin"], ОП.НЕВІДОМО)
        self.assertEqual(r["reason"], ОП.НЕОДНОЗНАЧНО)
        self.assertTrue(r["owner_sentence_is_quoted_not_interpreted"])

    def test_культура_без_оголошення_не_бере_чужого(self):
        r = ОП.розвʼязати("row_spacing_cm", "Горох", 2021,
                          оголошення=self.ог)
        self.assertIsNone(r["value"])
        self.assertEqual(r["reason"], ОП.НЕМА_КУЛЬТУРИ)
        self.assertNotIn("Горох", r["declared_crops"])

    def test_без_шару_причина_названа(self):
        r = ОП.розвʼязати("row_spacing_cm", "Кукурудза на зерно", 2024,
                          оголошення={})
        self.assertIsNone(r["value"])
        self.assertEqual(r["reason"], ОП.НЕМА_ШАРУ)

    def test_оголошення_без_цього_виміру(self):
        with tempfile.TemporaryDirectory() as т:
            _побудувати(т, культури={"Кукурудза на зерно": {"щось": 1}})
            ог, _ = ОП.прочитати(т, ФЕРМА)
            r = ОП.розвʼязати("row_spacing_cm", "Кукурудза на зерно", 2024,
                              оголошення=ог)
            self.assertEqual(r["reason"], ОП.НЕМА_ВИМІРУ)

    def test_scope_років_звужує(self):
        with tempfile.TemporaryDirectory() as т:
            _побудувати(т, культури={"Кукурудза на зерно": {
                "row_spacing_cm": 70.0, "applies_to_seasons": [2023, 2024]}})
            ог, _ = ОП.прочитати(т, ФЕРМА)
            у = ОП.розвʼязати("row_spacing_cm", "Кукурудза на зерно", 2024,
                              оголошення=ог)
            поза = ОП.розвʼязати("row_spacing_cm", "Кукурудза на зерно", 2019,
                                 оголошення=ог)
            self.assertEqual(у["value"], 70.0)
            self.assertIsNone(поза["value"])
            self.assertEqual(поза["reason"], ОП.ПОЗА_SCOPE)

    def test_невідомий_сезон_при_scope_років(self):
        with tempfile.TemporaryDirectory() as т:
            _побудувати(т, культури={"Кукурудза на зерно": {
                "row_spacing_cm": 70.0, "applies_to_seasons": [2024]}})
            ог, _ = ОП.прочитати(т, ФЕРМА)
            r = ОП.розвʼязати("row_spacing_cm", "Кукурудза на зерно", None,
                              оголошення=ог)
            self.assertIsNone(r["value"])
            self.assertEqual(r["scope_kind"],
                             "SEASON_UNKNOWN_SO_A_YEAR_SCOPE_CANNOT_BE_VERIFIED")


class Сценарій(unittest.TestCase):

    def test_сценарій_має_власний_ідентифікатор(self):
        r = ОП.сценарний("row_spacing_cm", "Соняшник", 2022, 70.0,
                         "SCN-sunflower-70")
        self.assertEqual(r["value"], 70.0)
        self.assertEqual(r["origin"], ОП.СЦЕНАРІЙ)
        self.assertEqual(r["scenario_id"], "SCN-sunflower-70")
        self.assertFalse(r["counts_towards_factual_coverage"])
        self.assertFalse(r["enters_p2"])

    def test_сценарій_без_ідентифікатора_не_існує(self):
        with self.assertRaises(ValueError):
            ОП.сценарний("row_spacing_cm", "Соняшник", 2022, 70.0, "")


class ЗакритийПерелік(unittest.TestCase):

    def test_чужий_вимір_відхилено(self):
        """Шар — не чорний хід для довільного поля контексту."""
        for вимір in ("seeding_rate_value", "thousand_seed_weight",
                      "recorded_sowing_date", "yield_t_ha"):
            with self.assertRaises(ValueError, msg=вимір):
                ОП.розвʼязати(вимір, "Кукурудза на зерно", 2024,
                              оголошення={})
            with self.assertRaises(ValueError, msg=вимір):
                ОП.сценарний(вимір, "Кукурудза на зерно", 2024, 1.0, "S1")

    def test_перелік_класів_саме_такий(self):
        self.assertEqual(ОП.ПОРЯДОК,
                         (ОП.ЗАПИС, ОП.ОГОЛОШЕНО, ОП.СЦЕНАРІЙ, ОП.НЕВІДОМО))


class ДоходитьДоКниги(unittest.TestCase):
    """Оголошене міжряддя мусить реально рухати ПРИДАТНІСТЬ рядків книги."""

    def test_сімдесят_відкриває_рядки_і_відхиляє_пʼятдесят(self):
        from app.core.напрями import матриця as М
        факти = {"recorded_basis": М.ПОСІЯНІ, "cec": 18.0,
                 "organic_matter": 3.4}
        без = М.підібрати("Кукурудза на зерно", dict(факти,
                                                     row_spacing_cm=None))
        із = М.підібрати("Кукурудза на зерно", dict(факти,
                                                    row_spacing_cm=70.0))

        def причини(підбір, ід):
            for р in підбір["rejected"]:
                if р["rule_id"] == ід:
                    return р["reasons"]
            return []

        def придатні(підбір):
            return {р["rule_id"] for р in підбір["applicable"]}

        # Без факту книга казала «рядок обмежує, а факту немає» — і жоден
        # із чотирьох комбінаційних рядків не доходив до розгляду.
        for ід in ("G-C01", "G-C02", "G-C03", "G-C04"):
            self.assertIn(М.ПР_СПЕЙС_НЕМА, причини(без, ід), ід)
            self.assertNotIn(ід, придатні(без))

        # З оголошеними 70 см цей вимір більше не блокує нічого.
        for ід in ("G-C01", "G-C02", "G-C03", "G-C04"):
            self.assertNotIn(М.ПР_СПЕЙС_НЕМА, причини(із, ід), ід)

        # Два рядки дійшли до розгляду й лишаються УМОВНИМИ: їх
        # розрізняє ФАО, якого паспорт цього гібрида не дає. Придатними
        # вони не стали — і не повинні були.
        умовні = {c["rule_id"] for c in із["conditional_scenarios"]}
        self.assertTrue({"G-C02", "G-C03"} <= умовні)
        self.assertNotIn(М.ПР_СПЕЙС_НЕМА,
                         із["what_is_unknown_blocks_these_rows"])

        # Рядок на 50 см тепер відхилений ПО ФАКТУ, не через незнання.
        self.assertIn(М.ПР_СПЕЙС, причини(із, "G-C04"))

        # G-C01 лишається відхиленим своєю ВЛАСНОЮ умовою ЄКО, і
        # оголошене міжряддя цього не змінює: один вимір не закриває
        # інший.
        self.assertIn(М.ПР_ЄКО, причини(із, "G-C01"))

    def test_смуги_видимі_але_присудом_не_стали(self):
        """Оголошене міжряддя не «покращує» відповідь автоматично.

        Воно робить відповідь ЧЕСНІШОЮ: замість єдиної точки 40 000,
        яку книга сама позначила «не межа», продукт тепер БАЧИТЬ два
        доречні інтервали — 72–82 тис. і 65–70 тис. Але жоден не стає
        довідкою, бо розрізняє їх ФАО й тип качана, яких журнал не
        несе. Видимість ≠ присуд, і середнього цих двох смуг немає.
        """
        from app.core.напрями import матриця as М
        підбір = М.підібрати("Кукурудза на зерно", {
            "recorded_basis": М.ПОСІЯНІ, "cec": 18.0,
            "organic_matter": 3.4, "row_spacing_cm": 70.0})
        смуги = {(р["rate_from"], р["rate_to"])
                 for р in підбір["conditional_scenarios"]
                 if р["rule_id"] in ("G-C02", "G-C03")}
        self.assertEqual(смуги, {(72000.0, 82000.0), (65000.0, 70000.0)})
        self.assertTrue(підбір["nothing_was_averaged"])
        self.assertTrue(підбір["an_unknown_is_not_a_match_and_not_a_refusal"])
        # Жодна з двох смуг не стала присудом, і середнього немає НІДЕ.
        self.assertIsNone(підбір["selected"])
        текст = repr(підбір)
        for вигадане in ("68500", "76000", "73500"):
            self.assertNotIn(вигадане, текст)


if __name__ == "__main__":
    unittest.main(verbosity=2)
