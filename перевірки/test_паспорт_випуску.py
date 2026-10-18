# -*- coding: utf-8 -*-
"""Паспорт випуску мусить ЛОВИТИ розбіжність, а не звірятися сам із собою.

Регресія, заради якої цей файл існує: паспорт від 16.10.2026 пінив коміт
`c7882ec`, код поїхав далі, і `code_commit` далі спокійно віддавав старий
коміт — бо перевіряв лише, що маркер збігається з полем `commit` усередині
самого паспорта. Жоден тест не питав головного: чи паспорт узагалі ще
описує ті файли, що лежать на диску.
"""
import hashlib
import json
import os
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core import release_identity as РІ  # noqa: E402

КОМІТ = 'c7882ece82a3cf96dfb0fc275ccb364e8bae9508'


class Паспорт(unittest.TestCase):
    def створити(self, файли, commit=КОМІТ, files_sha256=None):
        тека = tempfile.mkdtemp()
        for імʼя, вміст in файли.items():
            шлях = os.path.join(тека, імʼя)
            os.makedirs(os.path.dirname(шлях), exist_ok=True)
            with open(шлях, 'wb') as ф:
                ф.write(вміст.encode('utf-8'))
        if files_sha256 is None:
            files_sha256 = {
                імʼя: hashlib.sha256(вміст.encode('utf-8')).hexdigest()
                for імʼя, вміст in файли.items()}
        with open(os.path.join(тека, 'RELEASE_COMMIT.txt'), 'w', encoding='utf-8') as ф:
            ф.write(commit + '\n')
        with open(os.path.join(тека, 'RELEASE_MANIFEST.json'), 'w', encoding='utf-8') as ф:
            json.dump({'schema_version': 2, 'commit': commit,
                       'files_sha256': files_sha256}, ф)
        return тека

    def test_незмінений_код_дає_збіг(self):
        тека = self.створити({'app/main.py': 'print(1)\n'})
        звіт = РІ.знос_паспорта(тека)
        self.assertEqual(звіт['стан'], РІ.ПАСПОРТ_ЗБІГАЄТЬСЯ)
        self.assertEqual(звіт['розійшлося'], [])
        self.assertEqual(звіт['перевірено'], 1)

    def test_змінений_байт_ловиться(self):
        тека = self.створити({'app/main.py': 'print(1)\n'})
        with open(os.path.join(тека, 'app', 'main.py'), 'w', encoding='utf-8') as ф:
            ф.write('print(2)\n')
        звіт = РІ.знос_паспорта(тека)
        self.assertEqual(звіт['стан'], РІ.ПАСПОРТ_РОЗІЙШОВСЯ)
        self.assertEqual(звіт['змінені'], ['app/main.py'])

    def test_зниклий_файл_ловиться(self):
        тека = self.створити({'app/main.py': 'print(1)\n'})
        os.remove(os.path.join(тека, 'app', 'main.py'))
        звіт = РІ.знос_паспорта(тека)
        self.assertEqual(звіт['стан'], РІ.ПАСПОРТ_РОЗІЙШОВСЯ)
        self.assertEqual(звіт['зниклі'], ['app/main.py'])

    def test_згоди_маркера_з_полем_НЕ_досить(self):
        """Серце регресії: паспорт внутрішньо узгоджений, код інший."""
        тека = self.створити({'app/main.py': 'print(1)\n'})
        with open(os.path.join(тека, 'app', 'main.py'), 'w', encoding='utf-8') as ф:
            ф.write('# 47 файлів попереду\nprint(2)\n')
        # `code_commit` і далі спокійно віддає старий коміт…
        self.assertEqual(РІ.code_commit(тека), КОМІТ)
        # …а знос показує, що цей підпис уже нічого не описує.
        self.assertEqual(РІ.знос_паспорта(тека)['стан'], РІ.ПАСПОРТ_РОЗІЙШОВСЯ)

    def test_без_паспорта_нема_чим_брехати(self):
        тека = tempfile.mkdtemp()
        звіт = РІ.знос_паспорта(тека)
        self.assertEqual(звіт['стан'], РІ.ПАСПОРТА_НЕМАЄ)
        self.assertEqual(звіт['розійшлося'], [])

    def test_нечитний_паспорт_не_видається_за_збіг(self):
        тека = self.створити({'app/main.py': 'print(1)\n'})
        with open(os.path.join(тека, 'RELEASE_MANIFEST.json'), 'w', encoding='utf-8') as ф:
            ф.write('{ламаний json')
        self.assertEqual(РІ.знос_паспорта(тека)['стан'], РІ.ПАСПОРТ_НЕЧИТНИЙ)

    def test_паспорт_без_переліку_файлів_не_є_збігом(self):
        тека = self.створити({'app/main.py': 'print(1)\n'})
        with open(os.path.join(тека, 'RELEASE_MANIFEST.json'), 'w', encoding='utf-8') as ф:
            json.dump({'schema_version': 2, 'commit': КОМІТ}, ф)
        self.assertEqual(РІ.знос_паспорта(тека)['стан'], РІ.ПАСПОРТ_НЕЧИТНИЙ)

    def test_новий_виконуваний_файл_поза_паспортом_ловиться(self):
        """Старий перелік не може бути межею перевірки.

        Модуль, якого в паспорті просто немає, міняє розрахунок так само,
        як змінений байт у вже перелічених файлах. Якщо дивитись лише на
        `files_sha256`, такий файл не трапиться жодній перевірці.
        """
        тека = self.створити({'app/main.py': 'print(1)\n'})
        новий = os.path.join(тека, 'app', 'core', 'новий_модуль.py')
        os.makedirs(os.path.dirname(новий), exist_ok=True)
        with open(новий, 'w', encoding='utf-8') as ф:
            ф.write('ВАГА = 0.42\n')
        звіт = РІ.знос_паспорта(тека)
        self.assertEqual(звіт['стан'], РІ.ПАСПОРТ_РОЗІЙШОВСЯ)
        self.assertEqual(звіт['поза_паспортом'], ['app/core/новий_модуль.py'])
        self.assertEqual(звіт['змінені'], [])

    def test_новий_модуль_у_перевірках_теж_ловиться(self):
        """`перевірки/` — такий самий виконуваний шлях екрана 03."""
        тека = self.створити({'app/main.py': 'print(1)\n'})
        новий = os.path.join(тека, 'перевірки', 'новий_прогін.py')
        os.makedirs(os.path.dirname(новий), exist_ok=True)
        with open(новий, 'w', encoding='utf-8') as ф:
            ф.write('# прогін\n')
        self.assertEqual(РІ.знос_паспорта(тека)['поза_паспортом'],
                         ['перевірки/новий_прогін.py'])

    def test_pycache_не_рахується_розбіжністю(self):
        тека = self.створити({'app/main.py': 'print(1)\n'})
        кеш = os.path.join(тека, 'app', '__pycache__')
        os.makedirs(кеш, exist_ok=True)
        with open(os.path.join(кеш, 'main.cpython-312.pyc'), 'wb') as ф:
            ф.write(b'\x00')
        self.assertEqual(РІ.знос_паспорта(тека)['стан'], РІ.ПАСПОРТ_ЗБІГАЄТЬСЯ)

    def test_функція_нічого_не_виправляє(self):
        тека = self.створити({'app/main.py': 'print(1)\n'})
        with open(os.path.join(тека, 'app', 'main.py'), 'w', encoding='utf-8') as ф:
            ф.write('print(2)\n')
        РІ.знос_паспорта(тека)
        паспорт = json.load(open(os.path.join(тека, 'RELEASE_MANIFEST.json'), encoding='utf-8'))
        self.assertEqual(паспорт['commit'], КОМІТ)
        self.assertEqual(РІ.знос_паспорта(тека)['стан'], РІ.ПАСПОРТ_РОЗІЙШОВСЯ)


if __name__ == '__main__':
    unittest.main(verbosity=2)
