# -*- coding: utf-8 -*-
"""Безпечні запити й адресація поля (аудит 22.10: F01, F02, F03).

Справжній сервер програми на тимчасовій картотеці:
- F01: ключ господарства чи поля з «..», роздільником чи диском відхиляється до запису;
- F02: запис із чужим Origin, cross-site, text/plain чи чужим Host — 403; локальний JSON — проходить;
- F03: вкладка A обрала поле A, вкладка B — поле B; завантаження файлів від вкладки A
  відхиляється (409) і не потрапляє ні в A, ні в B.
"""
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

import app.main as М  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402
from app.core.installation import read_settings  # noqa: E402
from app.core.state import Сеанс  # noqa: E402


class БезпекаЗапитів(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.тимчасова = tempfile.mkdtemp(prefix="ff_безпека_")
        cls.корінь = os.path.join(cls.тимчасова, "картотека")
        os.makedirs(cls.корінь)
        cls.к = Картотека(cls.корінь)
        cls.г = cls.к.завести_господарство("Тестове")
        cls.а = cls.к.завести_поле(cls.г, "Поле А")
        cls.б = cls.к.завести_поле(cls.г, "Поле Б")
        cls.старі = (М.БАЗА, М.НАЛАШТУВАННЯ, М.СЕАНС, М.КАРТОТЕКА)
        М.БАЗА = КОРІНЬ
        М.НАЛАШТУВАННЯ = read_settings(КОРІНЬ)
        М.СЕАНС = Сеанс(КОРІНЬ, М.НАЛАШТУВАННЯ)
        М.КАРТОТЕКА = cls.к
        cls.сервер = М.Сервер(("127.0.0.1", 0), М.Обробник)
        cls.сервер.daemon_threads = True
        cls.адреса = "http://127.0.0.1:%d" % cls.сервер.server_address[1]
        threading.Thread(target=cls.сервер.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.сервер.shutdown()
        cls.сервер.server_close()
        М.БАЗА, М.НАЛАШТУВАННЯ, М.СЕАНС, М.КАРТОТЕКА = cls.старі
        shutil.rmtree(cls.тимчасова, ignore_errors=True)

    def запит(self, дія, тіло=None, заголовки=None, метод="POST", сирі=None):
        url = self.адреса + "/api/" + urllib.parse.quote(дія)
        дані = сирі if сирі is not None else (json.dumps(тіло or {}).encode() if метод == "POST" else None)
        з = {"Content-Type": "application/json"} if метод == "POST" else {}
        з.update(заголовки or {})
        р = urllib.request.Request(url, data=дані, headers=з, method=метод)
        try:
            with urllib.request.urlopen(р) as в:
                return в.status, json.loads(в.read() or b"{}")
        except urllib.error.HTTPError as п:
            return п.code, json.loads(п.read() or b"{}")

    # ── F01 ──
    def test_ключ_господарства_за_межами_картотеки(self):
        for поганий in ("../outside", "..", "a/b", "a\\b", "C:x", "_службова"):
            код, _ = self.запит("нове-поле", {"господарство": поганий, "назва": "Х"})
            self.assertEqual(код, 400, поганий)
        self.assertFalse(os.path.exists(os.path.join(self.тимчасова, "outside")))
        код, _ = self.запит("нове-поле", {"господарство": self.г, "назва": "Добре поле"})
        self.assertEqual(код, 200)

    # ── F02 ──
    def test_запис_лише_з_цієї_програми(self):
        тіло = {"назва": "Чуже господарство"}
        self.assertEqual(self.запит("господарство", тіло, {"Origin": "https://audit.invalid"})[0], 403)
        self.assertEqual(self.запит("господарство", тіло, {"Sec-Fetch-Site": "cross-site"})[0], 403)
        self.assertEqual(self.запит("господарство", сирі=json.dumps(тіло).encode(),
                                    заголовки={"Content-Type": "text/plain"})[0], 403)
        self.assertEqual(self.запит("господарство", тіло, {"Host": "evil.example"})[0], 403)
        self.assertEqual(self.запит("картотека", метод="GET", заголовки={"Host": "evil.example"})[0], 403)
        self.assertNotIn("Чуже_господарство", os.listdir(self.корінь))
        код, _ = self.запит("господарство", {"назва": "Своє господарство"}, {"Origin": self.адреса})
        self.assertEqual(код, 200)

    # ── F03 ──
    def test_файли_вкладки_не_їдуть_у_поле_іншої_вкладки(self):
        self.assertEqual(self.запит("обрати", {"господарство": self.г, "поле": self.а})[0], 200)   # вкладка A
        self.assertEqual(self.запит("обрати", {"господарство": self.г, "поле": self.б})[0], 200)   # вкладка B
        межа = "----boundary7x"
        тіло = ("--%s\r\nContent-Disposition: form-data; name=\"вид\"\r\n\r\nмонітор\r\n"
                "--%s\r\nContent-Disposition: form-data; name=\"вкладка_господарство\"\r\n\r\n%s\r\n"
                "--%s\r\nContent-Disposition: form-data; name=\"вкладка_поле\"\r\n\r\n%s\r\n"
                "--%s\r\nContent-Disposition: form-data; name=\"файл\"; filename=\"a.csv\"\r\n"
                "Content-Type: text/csv\r\n\r\nx,y\r\n--%s--\r\n") % (межа, межа, self.г, межа, self.а, межа, межа)
        код, відповідь = self.запит("файли", сирі=тіло.encode("utf-8"),
                                    заголовки={"Content-Type": "multipart/form-data; boundary=" + межа})
        self.assertEqual(код, 409, відповідь)
        for поле in (self.а, self.б):
            вхід = os.path.join(self.к.тека_поля(self.г, поле), "1_вхідні_дані", "монітор")
            self.assertFalse(os.path.isdir(вхід) and os.listdir(вхід), поле)
        # Вкладка B зі своїм полем — файл лягає саме в B.
        тіло_б = тіло.replace("\r\n\r\n%s\r\n" % self.а, "\r\n\r\n%s\r\n" % self.б)
        код, відповідь = self.запит("файли", сирі=тіло_б.encode("utf-8"),
                                    заголовки={"Content-Type": "multipart/form-data; boundary=" + межа})
        self.assertEqual(код, 200, відповідь)
        self.assertTrue(os.listdir(os.path.join(self.к.тека_поля(self.г, self.б), "1_вхідні_дані", "монітор")))


if __name__ == "__main__":
    unittest.main()
