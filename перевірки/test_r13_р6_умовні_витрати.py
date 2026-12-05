# -*- coding: utf-8 -*-
"""Р6: умовні витрати на N не стають доведеною користю для черги."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app.core.аналітика_поля import черговість as Ч


class ConditionalNTests(unittest.TestCase):
    def test_r6_cost_is_visible_but_not_ranked_as_certain_benefit(self):
        for rule in ("Р6", "Р6б"):
            with self.subTest(rule=rule):
                action = Ч.Д(що="синтетична перевірка", площина="Живлення",
                             підстава="синтетична", інсайт="синтетичний",
                             правило=rule, доказ="І", грн=4000,
                             природа="умовні витрати, відповідь урожаю невідома")
                self.assertEqual(action["грн"], 4000)
                self.assertEqual(action["клас"], Ч.НЕВ)
                self.assertEqual(Ч.група(action), 4)

    def test_proven_benefit_of_other_rule_keeps_ordinary_class(self):
        action = Ч.Д(що="синтетична інша дія", площина="Ротація",
                     підстава="синтетична", інсайт="синтетичний",
                     правило="синтетичне", доказ="І", грн=4000)
        self.assertEqual(action["клас"], Ч.ВЕЛ)
        self.assertEqual(Ч.група(action), 1)

    def test_r7_reference_cost_does_not_rank_as_benefit(self):
        action = Ч.Д(що="синтетична перевірка захисту", площина="Захист",
                     підстава="синтетична", інсайт="синтетичний",
                     правило="Р7", доказ="ІІІ", грн=4000,
                     природа="довідкова вартість; зайвість невідома")
        self.assertEqual(action["клас"], Ч.НЕВ)
        self.assertEqual(Ч.група(action), 5)


if __name__ == "__main__":
    unittest.main()
