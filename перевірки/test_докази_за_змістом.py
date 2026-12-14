# -*- coding: utf-8 -*-
"""Докази й факти «Фактора поля» — за змістом, а не першим у списку (аудит 26.10.2026, К1 і К2).

Після повного перерахунку 26.10 доказом ущільнення стали операції обробітку, а фактом «повернення
культури» — кількість відомих попередників: збирач брав «перший факт напряму», а порядок ключів у
виробника й в архіві оцінок різний. Тепер:
- кошик той самий, хоч би в якому порядку прийшли ключі (повний перерахунок і архів дають одне);
- пункт оцінки стоїть на своїх фактах (щільність ґрунту — для ущільнення, сезони з оранкою — для оранки);
- факт картки береться за назвою показника; невідомий інтервал повернення — «не було за N років історії»."""
import json
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.атоми import збирач as ЗБ  # noqa: E402
from app.core.атоми import картки_поля as КП  # noqa: E402
from app.core.атоми import види_оцінок as ВО  # noqa: E402

ПІЛОТ = os.path.join(КОРІНЬ, "робота")


def _навпаки(о):
    """Той самий запис з ключами в зворотному порядку — як інший виробник того самого payload."""
    if isinstance(о, dict):
        return {к: _навпаки(о[к]) for к in reversed(list(о))}
    if isinstance(о, list):
        return [_навпаки(х) for х in о]
    return о


ІНДИКАТОРИ_ПОВЕРНЕННЯ = {"indicator.crop_return_interval": None, "predecessor_horizon_seasons": 3,
                         "declared_predecessors": 3, "measures": "DISTANCE_TO_PREVIOUS_APPEARANCE"}
ІНДИКАТОРИ_РЯДУ = {"indicator.consecutive_crop_years": 0, "predecessor_horizon_seasons": 3,
                   "declared_predecessors": 3, "measures": "LENGTH_OF_UNBROKEN_SAME_CROP_RUN"}
PAYLOAD = {
    "farm": "Тест", "canonical_field_id": "П1", "data_snapshot_id": "знімок-1", "version": "метод-1",
    "seasons": [{"season": 2025, "crop": "Горох", "directions": [
        {"direction_key": "rotation", "evidence_strength": "LOW", "evidence_origin": "OBSERVED_RECORD",
         "observations": [{"what": "crop sequence of this field", "crop": "Горох",
                           "predecessors_most_recent_first": ["Пшениця озима", "Кукурудза", "Соя"],
                           "declared_predecessors": 3, "same_crop_as_predecessor": False,
                           "origin_type": "OBSERVED_RECORD"}],
         "positive_evidence": [{"what": "unbroken run of the same crop", "state": "STATE_ABSENT",
                                "indicators": ІНДИКАТОРИ_РЯДУ}],
         "unknown_evidence": [{"what": "distance back to the previous appearance", "state": "STATE_UNKNOWN",
                               "indicators": ІНДИКАТОРИ_ПОВЕРНЕННЯ, "why": "horizon"}]},
        {"direction_key": "tillage", "evidence_strength": "LOW", "evidence_origin": "OBSERVED_RECORD",
         "observations": [{"what": "tillage operations recorded in this field-season",
                           "operations": ["чизель", "культивація"],
                           "seasons_with_a_tillage_record_up_to_this_season": 5,
                           "bulk_density_measured": None, "slope_deg": 1.2, "origin_type": "OBSERVED_RECORD"}],
         "positive_evidence": [{"what": "frequent inversion tillage across recorded history", "state": "STATE_ABSENT",
                                "ploughing_share": 0.2, "seasons_with_record": 5, "inversion_seasons": [2022]}],
         "unknown_evidence": [{"what": "actual soil compaction", "why": "no physical measurement"},
                              {"what": "machinery traffic intensity and load", "why": "no traffic layer"}],
         "missing_inputs": ["measured_bulk_density_or_penetration", "field_traffic_record"]}]}]}


def _зібрати(payload):
    return ЗБ.зібрати(json.loads(json.dumps(payload, ensure_ascii=False)))


def _тлумачення(зібране, код):
    за_ід = {а["id"]: а for а in зібране["atoms"]}
    for т in зібране["interpretations"]:
        if ВО.вид(т)[0] == код:
            return т, [за_ід[і] for і in т["atoms"] if і in за_ід]
    raise AssertionError("немає тлумачення %s" % код)


class Порядок(unittest.TestCase):
    def test_порядок_ключів_не_змінює_кошика(self):
        а = json.dumps(_зібрати(PAYLOAD), ensure_ascii=False)
        б = json.dumps(_зібрати(_навпаки(PAYLOAD)), ensure_ascii=False)
        self.assertEqual(а, б, "кошик залежить від порядку ключів виробника")

    def test_посилання_лише_на_записані_атоми(self):
        з = _зібрати(PAYLOAD)
        ід = {а["id"] for а in з["atoms"]}
        for т in з["interpretations"]:
            self.assertTrue(set(т["atoms"]) <= ід, т["condition"])


class Зміст(unittest.TestCase):
    def setUp(self):
        self.з = _зібрати(PAYLOAD)

    def test_ущільнення_на_щільності_ґрунту(self):
        _, атоми = _тлумачення(self.з, "обробіток_ущільнення")
        назви = {а["name"] for а in атоми}
        self.assertEqual(назви, {"bulk_density_measured"})
        self.assertIn("bulk_density_measured", назви)

    def test_оранка_на_сезонах_з_оранкою(self):
        т, атоми = _тлумачення(self.з, "обробіток_оранка")
        назви = [а["name"] for а in атоми]
        self.assertEqual(назви[0], "inversion_seasons")
        self.assertIn("seasons_with_a_tillage_record_up_to_this_season", назви)
        факт, _, _ = КП._факт_і_база("обробіток_оранка", т, атоми, ВО.вид(т)[2])
        self.assertEqual(факт, "оранка в 1 з 5 сезонів")
        self.assertEqual(КП._множина(21, "сезону", "сезонів", "сезонів"), "сезону")

    def test_повернення_невідоме_не_число(self):
        т, атоми = _тлумачення(self.з, "ротація_повернення")
        факт, _, _ = КП._факт_і_база("ротація_повернення", т, атоми, ВО.вид(т)[2])
        self.assertEqual(факт, "не було за 3 роки історії")
        інтервал = [а for а in атоми if а["name"] == "indicator.crop_return_interval"]
        self.assertEqual([а["state"] for а in інтервал], ["UNKNOWN"])

    def test_років_поспіль_за_показником(self):
        т, атоми = _тлумачення(self.з, "ротація_ряд_культури")
        факт, _, _ = КП._факт_і_база("ротація_ряд_культури", т, атоми, ВО.вид(т)[2])
        self.assertEqual(факт, "0 років поспіль")


@unittest.skipUnless(os.path.isdir(os.path.join(ПІЛОТ, "Агроінвест")) and os.path.isdir(os.path.join(ПІЛОТ, "_screen03_history")),
                     "NOT RUN: немає даних пілота або архіву збережених оцінок старої програми (_screen03_history) — це не PASS")
class Пілот(unittest.TestCase):
    def test_архів_і_пам_ять_дають_один_кошик(self):
        """Архів оцінок зберігає ключі за абеткою, виробник — у своєму порядку: кошик мусить бути той самий."""
        from app.core.напрями import api as API
        from app.core.атоми import перерахунок as П
        тека = os.path.join(ПІЛОТ, "Агроінвест", П.ТЕКА_АТОМІВ)
        поле = sorted(і[:-5] for і in os.listdir(тека) if і.endswith(".json") and not і.startswith("_"))[0]
        р = API._збережене_поле(ПІЛОТ, поле, "Агроінвест")
        payload = р["екран_03"]
        а = json.dumps(ЗБ.зібрати(json.loads(json.dumps(payload))), ensure_ascii=False)
        б = json.dumps(ЗБ.зібрати(_навпаки(payload)), ensure_ascii=False)
        self.assertEqual(а, б)


if __name__ == "__main__":
    unittest.main(verbosity=2)
