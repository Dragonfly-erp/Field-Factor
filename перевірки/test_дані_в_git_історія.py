# -*- coding: utf-8 -*-
"""Сторожа приватності бачить дані в історії Git, а не лише на диску (аудит 22.10, F19).

Штучний репозиторій: коміт із маркером коду поля → `--усе` червоне; коміт, що
видаляє файл → `--усе` усе одно червоне (маркер лишився в старому об'єкті), а
`--дерево` — зелене і назване саме перевіркою дерева.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
СТОРОЖА = os.path.join(КОРІНЬ, "перевірки", "дані_в_git.py")


def git(тека, *аргументи):
    subprocess.run(["git", "-C", тека, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", *аргументи],
                   check=True, capture_output=True)


class ІсторіяGit(unittest.TestCase):
    def setUp(self):
        self.т = tempfile.mkdtemp(prefix="ff_git_історія_")
        os.makedirs(os.path.join(self.т, "перевірки"))
        shutil.copy(СТОРОЖА, os.path.join(self.т, "перевірки", "дані_в_git.py"))
        git(self.т, "init", "-q")
        # Сама сторожа несе зразки кодів для самоперевірки — у тестовий репозиторій її не кладемо.
        with open(os.path.join(self.т, ".git", "info", "exclude"), "a", encoding="utf-8") as ф:
            ф.write("перевірки/\n")
        with open(os.path.join(self.т, "чисте.md"), "w", encoding="utf-8") as ф:
            ф.write("звичайний текст\n")
        with open(os.path.join(self.т, "маркер.md"), "w", encoding="utf-8") as ф:
            # Вигаданий код у форматі коду поля; складається з частин, щоб сам тест його не ніс.
            ф.write("поле " + "ZH_" + "99_9999" + " у переліку\n")
        git(self.т, "add", ".")
        git(self.т, "commit", "-q", "-m", "маркер")

    def tearDown(self):
        shutil.rmtree(self.т, ignore_errors=True)

    def прогін(self, режим):
        оточення = dict(os.environ, FF_PRIVATE_ROOT=os.path.join(self.т, "немає"))
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(self.т, "перевірки", "дані_в_git.py"), режим],
                           cwd=self.т, capture_output=True, text=True, encoding="utf-8", env=оточення)
        return r.returncode, r.stdout

    def test_видалений_маркер_лишається_в_історії(self):
        self.assertEqual(self.прогін("--усе")[0], 1, "поточний маркер має зупинити")
        git(self.т, "rm", "-q", "маркер.md")
        git(self.т, "commit", "-q", "-m", "видалено")
        код, вивід = self.прогін("--усе")
        self.assertEqual(код, 1, "маркер у старому коміті — історія не чиста")
        self.assertIn("уся історія Git", вивід)
        код, вивід = self.прогін("--дерево")
        self.assertEqual(код, 0)
        self.assertIn("поточне дерево (диск), НЕ історія", вивід)

    def test_знахідка_без_значення_у_виводі(self):
        """Вивід називає шлях і тип знахідки, але не саме значення (слово Власника 09.12)."""
        _, вивід = self.прогін("--усе")
        self.assertIn("маркер.md", вивід)
        self.assertIn("код поля", вивід)
        self.assertNotIn("99_9999", вивід)

    def test_додано_в_одному_коміті_вилучено_в_наступному_знаходиться(self):
        """Синтетичне значення, що жило лише в одному проміжному коміті, знаходиться за --усе."""
        з = "ZH_" + "98_9876"
        шлях = os.path.join(self.т, "проміжне.md")
        git(self.т, "rm", "-q", "маркер.md")
        git(self.т, "commit", "-q", "-m", "без маркера")
        self.assertEqual(self.прогін("--усе")[0], 1)  # стара версія маркера ще в історії
        with open(шлях, "w", encoding="utf-8") as ф:
            ф.write("поле " + з + " тут\n")
        git(self.т, "add", "проміжне.md")
        git(self.т, "commit", "-q", "-m", "додано")
        git(self.т, "rm", "-q", "проміжне.md")
        git(self.т, "commit", "-q", "-m", "вилучено")
        код, вивід = self.прогін("--усе")
        self.assertEqual(код, 1)
        self.assertIn("проміжне.md", вивід)
        self.assertNotIn(з, вивід)
        self.assertEqual(self.прогін("--дерево")[0], 0)


if __name__ == "__main__":
    unittest.main()
