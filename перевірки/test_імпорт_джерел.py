# -*- coding: utf-8 -*-
"""Імпорт зовнішніх баз джерел (план робочого фактора, F1; план атомів §6).

Синтетичні входи трьох форматів: constellation (JSON ревізій), germany
(SQLite source_record), weather (markdown-реєстр). Дублі за DOI зводяться;
кожне джерело — «Дозволено для рішень: ні»; маніфест каже, звідки що
й скільки; пестицидний репозиторій — лише позначка схеми.
"""
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.атоми import імпорт_джерел as ІД  # noqa: E402


class ІмпортДжерел(unittest.TestCase):
    def setUp(self):
        self.т = tempfile.mkdtemp(prefix="ff_імпорт_джерел_")
        архів = os.path.join(self.т, "c", "registries", "revisions", "archive", "SOURCE")
        os.makedirs(архів)
        for ім, версія, назва in (("SRC-000001", "0.1.0", "Стара назва"), ("SRC-000001", "0.2.0", "Нова назва"),
                                  ("SRC-000002", "1.0.0", "Спільне джерело")):
            with open(os.path.join(архів, "%s@%s.json" % (ім, версія)), "w", encoding="utf-8") as ф:
                json.dump({"id": ім, "title": назва, "author_or_body": "Автор А", "publication_date": "2001-01-01",
                           "source_type": "PEER_REVIEWED", "must_not_infer": "не поле",
                           "url_or_doi": "https://doi.org/10.1000/ABC.%s" % ім[-1],
                           "scope": {"crops": ["wheat"], "geography": "not Ukraine"}}, ф)
        self.бд = os.path.join(self.т, "research.db")
        з = sqlite3.connect(self.бд)
        з.execute("create table source_record (id, title, author_or_body, source_type, access_status, url, year, "
                  "access_date, may_extract, must_not_infer)")
        з.execute("insert into source_record values ('DE1','Те саме джерело іншим записом','Автор Б','REGULATORY',"
                  "'open','https://doi.org/10.1000/abc.2',2010,null,null,'не Україна')")
        з.execute("insert into source_record values ('DE2','Німецький довідник','BVL','REGULATORY','open',"
                  "'https://bvl.example',2020,null,null,null)")
        з.commit()
        з.close()
        self.md = os.path.join(self.т, "SOURCE_REGISTRY.md")
        with open(self.md, "w", encoding="utf-8") as ф:
            ф.write("# Реєстр\n\n- Mann 1945 — *Nonparametric tests against trend* — Econometrica 13 —\n"
                    "  doi:10.2307/1907187 — [тренд] — PRIMARY\n"
                    "- ⚠ ENSO для України — **EMPTY** (не вводити).\n")

    def tearDown(self):
        shutil.rmtree(self.т, ignore_errors=True)

    def test_три_бази_в_один_знімок(self):
        з = ІД.зібрати(os.path.join(self.т, "c"), self.бд, self.md)
        м = з["маніфест"]
        self.assertEqual(м["constellation"]["записів"], 2, "береться остання ревізія кожного SRC")
        self.assertEqual(м["germany"]["записів"], 2)
        self.assertEqual(м["weather"]["записів"], 1, "EMPTY-рядок не стає джерелом")
        self.assertEqual(м["pesticides"]["стан"], "SCHEMA_ONLY")
        self.assertEqual(м["зведення"]["дублів"], 1, "той самий DOI з двох баз — один запис")
        назви = [р["назва"] for р in з["записи"]]
        self.assertTrue(any(н.startswith("Нова назва") for н in назви))
        self.assertFalse(any(н.startswith("Стара назва") for н in назви))
        спільне = next(р for р in з["записи"] if р["назва"].startswith("Спільне джерело"))
        self.assertIn("germany", спільне["де_вжито"])
        self.assertTrue(all(р["decision_use_authorized"] == "ні" for р in з["записи"]))
        mann = next(р for р in з["записи"] if "Nonparametric" in р["назва"])
        self.assertEqual(mann["doi_url"], "https://doi.org/10.2307/1907187")

    def test_без_шляху_не_імпортовано(self):
        м = ІД.зібрати(None, None, self.md)["маніфест"]
        self.assertEqual(м["constellation"]["стан"], "NOT_IMPORTED")
        self.assertEqual(м["weather"]["стан"], "IMPORTED")

    def test_знімок_у_репозиторії_чесний(self):
        знімок = ІД.прочитати_знімок()
        if not знімок.get("записи"):
            self.skipTest("знімок ще не зібрано")
        self.assertTrue(all(р["decision_use_authorized"] == "ні" for р in знімок["записи"]))
        self.assertEqual(знімок["маніфест"]["зведення"]["записів"], len(знімок["записи"]))


if __name__ == "__main__":
    unittest.main()
