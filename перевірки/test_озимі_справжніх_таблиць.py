# -*- coding: utf-8 -*-
"""Озима, записана роком сівби, на справжніх майстер-таблицях господарств (приватні дані, FF_PRIVATE_ROOT): розбір із
перенесенням у сезон урожаю не злипає два записи поля в один сезон; рядок, рік урожаю якого вже є в таблиці, не
переноситься (кнопки «Записати в сезон урожаю» немає). Рецензія П.2, п. 4. Без приватних таблиць — пропуск."""
import os
import pathlib
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core import master_table as МТ  # noqa: E402


class ОзимаНаСправжніхТаблицяхКопії(unittest.TestCase):
    """Обидві справжні майстер-таблиці копії: розбір з перенесенням озимих не злипає два записи в один сезон."""

    def test_справжні_таблиці(self):
        корінь = os.environ.get("FF_PRIVATE_ROOT") or os.environ.get("FIELDFACTOR_WORK_ROOT")
        тека = os.path.join(корінь or "", "_прийом_таблиць")
        файли = sorted(pathlib.Path(тека).glob("*.xlsx")) if корінь and os.path.isdir(тека) else []
        if not файли:
            self.skipTest("немає приватних таблиць (FF_PRIVATE_ROOT)")
        for ф in файли:
            без = МТ.розібрати(str(ф))
            з = МТ.розібрати(str(ф), озимі_в_сезон_урожаю=True)
            роки = lambda р: sorted((з_["поле"], р_) for з_ in р["поля"] for р_ in з_["роки"])
            self.assertEqual(len(роки(без)), len(роки(з)), ф.name)
            for о in з["озимі"]:
                self.assertEqual(bool(о.get("перенесено")), bool(о["можна_перенести"]), (ф.name, о))
            # Перенесені не потрапляють у рік, що вже є в цього поля.
            лічба = {}
            for п, р in роки(з):
                лічба[(п, р)] = лічба.get((п, р), 0) + 1
            лічба_до = {}
            for п, р in роки(без):
                лічба_до[(п, р)] = лічба_до.get((п, р), 0) + 1
            нові_дублі = {к for к, н in лічба.items() if н > 1 and н > лічба_до.get(к, 0)}
            self.assertEqual(нові_дублі, set(), ф.name)


if __name__ == "__main__":
    unittest.main()
