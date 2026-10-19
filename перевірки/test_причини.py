# -*- coding: utf-8 -*-
"""Кожна причина, яку продукт віддає, мусить мати КЛАС.

Інакше повертається те, заради чого модуль і писався: чотири різні
відповіді («посіяно вчасно», «бракує групи поля», «поза моделлю»,
«нема з чим порівняти») знову зливаються в однакове сіре «Не оцінено».

Перелік кодів нижче зібрано з ФАКТИЧНОГО виходу на справжніх даних
господарства (133 поля, 569 подій) плюс оголошений контракт напрямів.
"""
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.напрями import причини as П  # noqa: E402
from app.core.напрями import специфікація  # noqa: E402

# Коди, які реально трапились у прогоні по господарству.
ЗІБРАНІ_КОДИ = (
    "ABSENT_NO_OPERATION_JOURNAL_FOR_FIELD",
    "APPLICATION_RATE_RECONSTRUCTED_FROM_A_CATALOGUE",
    "AUTHORITY_PROVISIONAL_EFFECT_SIZE_NOT_PERMITTED",
    "INSUFFICIENT_INDEPENDENT_PEERS",
    "KY_SOURCE_ABSENT_FOR_CROP",
    "LOCAL_CONTEXT_MISMATCH",
    "LOCAL_CRITICAL_UNKNOWNS",
    "LOCAL_DATE_CLASS_UNSUPPORTED",
    "LOCAL_NO_REFERENCE_CLUSTER",
    "LOCAL_REQUIRED_CONTEXT_UNKNOWN",
    "MEASUREMENT_LATER_THAN_THE_TARGET_SEASON",
    "NOT_TESTABLE_REQUIRED_INPUT_MISSING",
    "NO_CONTRAST_NO_PENALTY",
    "NO_EXCESS_OVER_SAME_SEASON_REFERENCE_PEERS",
    "NO_INDEPENDENT_BF_SCALE",
    "NO_MEASURED_ZONAL_YIELD_RESPONSE",
    "NO_SOURCE_BACKED_RESPONSE_MODEL",
    "NO_THREE_CONSECUTIVE_COMPLETE_YEARS",
    "OBSERVED_CONTRAST_IS_NOT_A_CAUSAL_IDENTIFICATION",
    "OUT_OF_EXPERT_DOMAIN",
    "RATE_RESPONSE_INSUFFICIENT_MATCHED_PEER_ARMS",
    "REFERENCE_NOT_MONEY_READY",
    "REQUIRED_INPUT_NOT_RECORDED",
    "SEEDING_RATE_NOT_READABLE",
    "SEEDING_RATE_NOT_RECORDED",
    "STATE_NOT_PRESENT",
    "TRANSFERABILITY_NOT_PERMITTED",
    "UNCERTAINTY_RANGE_INCOMPLETE",
    "WATER_EVIDENCE_QUALITY_BELOW_CANONICAL_GATE",
    "ZERO_ENVELOPE",
)

# Текстові причини D1 — так само з реального виходу.
ЗІБРАНІ_ТЕКСТИ = (
    "Норму висіву не записано; її не виводимо з урожайності",
    "Немає придатного власного порівняння норм у завершеному сезоні. "
    "Норму висіву не записано.",
    "Немає придатного власного порівняння норм у завершеному сезоні. "
    "Бракує зіставних полів у двох групах норм.",
    "Не встановлено: група поля",
    "Не встановлено: гібридний чи сортовий тип насіння",
    "Не встановлено: погодні/стартові умови",
    "Не встановлено: група поля, гібридний чи сортовий тип насіння",
    "Відхилення норми поза погодженими опорними точками; відгук не продовжуємо",
    "Норма всередині погодженої смуги; окремий ефект у тоннах не встановлено",
    "Норма близька до межі погодженої смуги; числовий відгук для такого "
    "відхилення не задано",
    "Кількість насінин залежить від модельної М1000; умовну оцінку показано окремо",
    "Одиницю не можна ототожнити з фізично посіяним насінням",
    "Дата допустима; окремого контрасту для грошової оцінки немає.",
    "Недостатньо незалежних зіставних полів у порівнюваних групах.",
    "Відхилення виходить за область погодженої кривої відгуку.",
    "Для потрібних класів строку немає локальної реакції з незалежних сезонів.",
    "Історії врожаїв недостатньо для незалежного масштабу майбутнього сценарію.",
    "Немає придатної другої групи посівів у погодженій області порівняння.",
    "Бракує послідовних повних погодних років.",
    "Забагато невідомих критичних умов для локального числового порівняння.",
    "Відомі умови посівів не відповідають допускам локального порівняння.",
)


class КожнаПричинаМаєКлас(unittest.TestCase):
    def test_зібрані_коди_класифіковано(self):
        без_класу = [к for к in ЗІБРАНІ_КОДИ if П.клас(к) == П.НЕВІДОМО]
        self.assertEqual(без_класу, [], "ці коди знову зіллються в «Не оцінено»")

    def test_зібрані_тексти_класифіковано(self):
        без_класу = [т for т in ЗІБРАНІ_ТЕКСТИ if П.клас(т) == П.НЕВІДОМО]
        self.assertEqual(без_класу, [], "ці причини знову зіллються в «Не оцінено»")

    def test_контрактні_причини_класифіковано(self):
        оголошені = специфікація()["missing_number_reasons"]
        без_класу = [к for к in оголошені if П.клас(к) == П.НЕВІДОМО]
        self.assertEqual(без_класу, [], "контракт називає причину, якої модуль не знає")


class КласиРозрізняютьРізнеПоСуті(unittest.TestCase):
    def test_правильна_практика_це_результат_а_не_порожнеча(self):
        """Головний випадок: посіяно вчасно — це ВІДПОВІДЬ."""
        self.assertEqual(П.клас("NO_CONTRAST_NO_PENALTY"), П.РЕЗУЛЬТАТ)
        self.assertEqual(
            П.клас("Норма всередині погодженої смуги; окремий ефект у тоннах "
                   "не встановлено"), П.РЕЗУЛЬТАТ)
        опис = П.пояснення("NO_CONTRAST_NO_PENALTY")
        self.assertTrue(опис["a_result_without_loss_is_an_answer_not_a_gap"])
        self.assertIsNone(опис["what_to_do"])

    def test_брак_даних_відрізняється_від_межі_моделі(self):
        self.assertEqual(П.клас("Не встановлено: група поля"), П.БРАКУЄ_ДАНИХ)
        self.assertEqual(П.клас("OUT_OF_EXPERT_DOMAIN"), П.ПОЗА_МЕТОДОМ)
        self.assertNotEqual(П.ЗАГОЛОВОК[П.БРАКУЄ_ДАНИХ],
                            П.ЗАГОЛОВОК[П.ПОЗА_МЕТОДОМ])

    def test_немає_бази_порівняння_це_окремий_клас(self):
        self.assertEqual(П.клас("LOCAL_CONTEXT_MISMATCH"), П.НЕМАЄ_БАЗИ)
        self.assertEqual(П.клас("RATE_RESPONSE_INSUFFICIENT_MATCHED_PEER_ARMS"),
                         П.НЕМАЄ_БАЗИ)

    def test_усі_заголовки_різні(self):
        заголовки = [П.ЗАГОЛОВОК[к] for к in П.КЛАСИ]
        self.assertEqual(len(заголовки), len(set(заголовки)),
                         "однакові заголовки знову склеять різні причини")

    def test_невідоме_не_вгадується(self):
        self.assertEqual(П.клас("ЦІЛКОМ_НОВИЙ_КОД_2027"), П.НЕВІДОМО)
        self.assertEqual(П.клас(None), П.НЕВІДОМО)
        self.assertEqual(П.клас(""), П.НЕВІДОМО)

    def test_вихідну_причину_не_втрачено(self):
        опис = П.пояснення("Не встановлено: група поля")
        self.assertEqual(опис["source_reason"], "Не встановлено: група поля")
        self.assertTrue(опис["an_absent_estimate_is_not_a_zero"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
