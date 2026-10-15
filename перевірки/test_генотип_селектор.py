# -*- coding: utf-8 -*-
"""Генетика як ВОРОТА придатності · ідентичність, ФАО, качан, вид.

Що стережуть ці перевірки:

· `NAMED_GENOTYPE_ONLY` перевіряється на ЗБІГ, а не на присутність.
  Доки перевірялася присутність, рядок `V-K02`, написаний для `LAURO`,
  ставав придатним для поля, засіяного `P9074`, — і довідкова смуга
  чужого гібрида виглядала як книжковий присуд;
· близька назва — це ІНША назва. `PT 302` господарства не стає
  `PT305` книги ні транслітерацією, ні відстанню, ні префіксом;
· дві назви в одній клітинці («Архітект/Шерпа») — неоднозначність, а
  не вибір першої. Навіть коли одна з них є в книзі, збіг не
  підтверджений, і це сказано словами;
· обробка насіння не є частиною назви. `Круїзер`, `Форс Зеа`, `Пончо`,
  `LMG` прибираються; складські коди й фасування — теж;
· ФАО, тип качана і вид генотипу — ТРИ НЕЗАЛЕЖНІ ознаки. З ФАО не
  виводиться FIXED/FLEX, з бренду не виводиться вид;
· число з НЕПРОЧИТАНОГО первинного джерела воротами не стає. Для
  `P9074` сторінка виробника з цього середовища недосяжна, тому ФАО 330
  лишається кандидатом, а не умовою придатності;
· `FALSE` відхиляє, `UNKNOWN` стає УМОВНИМ сценарієм і НЕ стає смугою
  (R1 §4.1). Порожнього присуду без переліку того, чого бракує, немає.
"""
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import генотип as Г   # noqa: E402
from app.core.напрями import матриця as М   # noqa: E402

ҒРУНТ = {"cec": 18.0, "organic_matter": 3.4}


def факти(гібрид=None, **інше):
    і = Г.розібрати(гібрид)
    основа = dict({"recorded_basis": М.ПОСІЯНІ, "row_spacing_cm": 70.0,
                   "genotype_identity": і,
                   "genotype_characteristics": Г.характеристики(і)}, **ҒРУНТ)
    основа.update(інше)
    return основа


def хиба(підбір):
    return {р["rule_id"]: р["reasons"]
            for р in підбір["refused_because_a_predicate_is_false"]}


def умовні(підбір):
    return {р["rule_id"]: р for р in підбір["conditional_scenarios"]}


class РозборНазви(unittest.TestCase):

    def test_обробка_насіння_не_частина_назви(self):
        for сирий, очікувано in (
                ("Амбасадор Круїзер", "Амбасадор"),
                ("P9074 LMG", "P9074"),
                ("Насіння гібриду кукурудзи ЛГ30267 (Пончо)", "ЛГ30267"),
                ("насіння кукурудзи ЛГ30273 Форс Зеа Україна", "ЛГ30273"),
                ('Насіння озимого ріпаку "Конструктор КЛ Круїзер"',
                 "Конструктор КЛ")):
            і = Г.розібрати(сирий)
            self.assertEqual(і["state"], Г.ОДНА, сирий)
            self.assertEqual(і["name"], очікувано, сирий)

    def test_складський_код_і_фасування_прибрані(self):
        і = Г.розібрати("Насіння озимого ріпаку Inv1266 CL CR 1,5М")
        # CL/КЛ та невідоме CR не знімаємо як фасування: це може змінити
        # ідентичність генотипу. Прибираємо тільки підтверджену обробку.
        self.assertEqual(і["name"], "Inv1266 CL CR")
        і2 = Г.розібрати("насіння кукурудзи П8723 Форс Зеа "
                         "(UA-17-220/0876-21/5161373)")
        self.assertEqual(і2["name"], "П8723")

    def test_дві_назви_це_неоднозначність(self):
        for сирий, скільки in (("Архітект/Шерпа", 2),
                               ("Архітект, Амбассадор, Атора", 3),
                               ("Архітект/Шерпа", 2)):
            і = Г.розібрати(сирий)
            self.assertEqual(і["state"], Г.БАГАТО, сирий)
            self.assertEqual(len(і["names"]), скільки, сирий)
            self.assertNotIn("name", і)

    def test_відсутня_і_нерозбірна_назва_розрізняються(self):
        self.assertEqual(Г.розібрати(None)["state"], Г.ВІДСУТНЯ)
        self.assertEqual(Г.розібрати("   ")["state"], Г.ВІДСУТНЯ)
        self.assertEqual(Г.розібрати("насіння кукурудзи")["state"],
                         Г.НЕ_РОЗІБРАТИ)


class ЗбігЗаІдентичністю(unittest.TestCase):

    def test_близька_назва_не_збіг(self):
        """`PT 302` ≠ `PT305`. Жодна нормалізація їх не зближує."""
        self.assertEqual(Г.збіг(["PT305"], Г.розібрати("PT 302"))["state"],
                         Г.НЕ_ТОЙ)
        self.assertEqual(Г.збіг(["PT305"], Г.розібрати("PT305"))["state"],
                         Г.ЗБІГ)
        self.assertEqual(Г.збіг(["PT305"], Г.розібрати("PT 305"))["state"],
                         Г.ЗБІГ)

    def test_транслітерація_не_застосовується_автоматично(self):
        """`ЛГ30273` і `LG30273` — різні ключі без оголошеного аліаса."""
        self.assertNotEqual(Г.ключ("ЛГ30273"), Г.ключ("LG30273"))
        self.assertEqual(Г.збіг(["LG30273"],
                                Г.розібрати("ЛГ30273"))["state"], Г.НЕ_ТОЙ)

    def test_оголошений_аліас_працює_і_він_джерельний(self):
        """Кирилична «П8723» — той самий гібрид, і це ОГОЛОШЕНО."""
        і = Г.розібрати("насіння кукурудзи П8723 Форс Зеа")
        self.assertEqual(Г.характеристики(і)["fao"], 280)
        self.assertTrue(Г.бібліотека()[
            "aliases_are_declared_per_name_not_computed"])

    def test_неоднозначний_запис_не_дає_збігу_але_перетин_названо(self):
        з = Г.збіг(["Шерпа"], Г.розібрати("Архітект/Шерпа"))
        self.assertEqual(з["state"], Г.НЕ_ВСТАНОВЛЕНО)
        self.assertEqual(з["one_of_the_recorded_names_does_match"], ["Шерпа"])

    def test_рядок_без_назви_не_дає_збігу(self):
        self.assertEqual(Г.збіг([], Г.розібрати("PT305"))["state"],
                         Г.НЕ_ВСТАНОВЛЕНО)


class ПрочитаноПротиПереказу(unittest.TestCase):

    def test_прочитане_джерело_є_воротами(self):
        для_гейта = ("насіння кукурудзи ЛГ30273 Форс Зеа Україна",
                     "насіння кукурудзи ЛГ30215")
        for сирий in для_гейта:
            х = Г.характеристики(Г.розібрати(сирий))
            self.assertEqual(х["state"], "SOURCED_AND_PRIMARY_READ", сирий)
            self.assertTrue(х["fao_is_usable_as_a_gate"], сирий)
            self.assertEqual(х["source_class"], Г.ПАСПОРТ)
            self.assertTrue(х["what_was_actually_read"])

    def test_переказ_воротами_НЕ_стає(self):
        """ФАО 330 для `P9074` відоме лише з переказу пошукового індексу."""
        х = Г.характеристики(Г.розібрати("P9074 LMG"))
        self.assertEqual(х["fao"], 330)
        self.assertFalse(х["primary_source_read"])
        self.assertFalse(х["fao_is_usable_as_a_gate"])
        self.assertIn("недосяжне", х["why_not_a_gate"])
        self.assertEqual(х["source_class"], Г.ПЕРЕКАЗ)

    def test_відсутній_паспорт_не_робить_гібрид_помилковим(self):
        х = Г.характеристики(Г.розібрати(
            "Насіння гібриду кукурудзи ЛГ30267 (Пончо)"))
        self.assertIsNone(х["fao"])
        self.assertTrue(
            х["a_missing_passport_does_not_make_the_genotype_wrong"])

    def test_тип_качана_не_джерельний_ні_для_кого(self):
        """Морфотип не вгадано ні з ФАО, ні з бренду — його просто немає."""
        for сирий in ("насіння кукурудзи ЛГ30273 Форс Зеа Україна",
                      "P9074 LMG", "насіння кукурудзи ЛГ30215"):
            self.assertIsNone(Г.характеристики(Г.розібрати(сирий))["ear_type"],
                              сирий)

    def test_бібліотека_не_каталог_усього_ринку(self):
        б = Г.бібліотека()
        self.assertTrue(б["no_runtime_network_lookup"])
        self.assertIn("NOT a market-wide hybrid catalogue", б["scope"])
        # Кожен запис мусить казати, що саме прочитано.
        for к, запис in б["genotypes"].items():
            self.assertIn("what_was_actually_read", запис, к)
            self.assertIn("primary_source_read", запис, к)
            self.assertTrue(запис["ear_type_was_not_inferred_from_fao"], к)


class ВоротаКниги(unittest.TestCase):

    def test_чужий_названий_гібрид_відхилено_за_ідентичністю(self):
        """ГОЛОВНА ПОМИЛКА, ЯКУ ЦЕ ЗАКРИВАЄ."""
        п = М.підібрати("Кукурудза на зерно",
                        факти("насіння кукурудзи ЛГ30273 Форс Зеа Україна"))
        for ід in ("V-K01", "V-K02", "V-K03", "V-K04", "V-K05", "V-K06"):
            self.assertIn(М.ПР_ГЕНОТИП_ІНШИЙ, хиба(п).get(ід, []), ід)
        # І такий рядок НЕ лежить ні в придатних, ні в умовних.
        ід_придатних = {a["rule_id"] for a in п["applicable"]}
        self.assertFalse({"V-K01", "V-K02"} & ід_придатних)
        self.assertFalse({"V-K01", "V-K02"} & set(умовні(п)))

    def test_без_назви_рядок_названого_гібрида_УМОВНИЙ_а_не_придатний(self):
        п = М.підібрати("Кукурудза на зерно", факти(None))
        self.assertIn("V-K02", умовні(п))
        self.assertIn(М.ПР_ГЕНОТИП,
                      умовні(п)["V-K02"]["unknown_dimensions"])
        self.assertNotIn("V-K02", {a["rule_id"] for a in п["applicable"]})

    def test_ФАО_поза_умовою_це_FALSE(self):
        п = М.підібрати("Кукурудза на зерно",
                        факти("насіння кукурудзи ЛГ30273 Форс Зеа Україна"))
        self.assertIn(М.ПР_ФАО, хиба(п).get("G-C03", []))

    def test_непрочитане_ФАО_це_UNKNOWN_а_не_FALSE_і_не_TRUE(self):
        п = М.підібрати("Кукурудза на зерно", факти("P9074 LMG"))
        self.assertIn("G-C03", умовні(п))
        self.assertIn(М.ПР_ФАО_НЕМА,
                      умовні(п)["G-C03"]["unknown_dimensions"])
        self.assertNotIn("G-C03", хиба(п))

    def test_ФАО_названого_рядка_не_перевіряється_вдруге(self):
        """Для `NAMED_GENOTYPE_ONLY` ворота — ідентичність, не ФАО.

        `V-K01` каже «LAURO, ФАО 300». Якби ФАО перевірялося й тут,
        правильний рядок відпав би, щойно паспорт гібрида дав інше
        число, — і система питала б про ту саму річ двічі.
        """
        і = Г.розібрати("LAURO")
        ф = факти(None, genotype_identity=і,
                  genotype_characteristics=Г.характеристики(і))
        п = М.підібрати("Кукурудза на зерно", ф)
        причини = (хиба(п).get("V-K02")
                   or (умовні(п).get("V-K02") or {}).get(
                       "unknown_dimensions") or [])
        self.assertNotIn(М.ПР_ФАО, причини)
        self.assertNotIn(М.ПР_ФАО_НЕМА, причини)

    def test_спеціалізація_качана_не_підтверджується_без_морфотипу(self):
        """Правило САМОЇ книги: «UNKNOWN використовує GENERIC»."""
        п = М.підібрати("Кукурудза на зерно",
                        факти("насіння кукурудзи ЛГ30273 Форс Зеа Україна"))
        self.assertIn("G-C02", умовні(п))
        self.assertIn(М.ПР_КАЧАН_НЕМА,
                      умовні(п)["G-C02"]["unknown_dimensions"])
        рядок = [р for р in М.матриця()["maize_rate_rows"]
                 if р["rule_id"] == "G-C02"][0]
        self.assertIn("UNKNOWN використовує GENERIC",
                      рядок["reading_rule_priority"])

    def test_GENERIC_рядок_качаном_не_обмежений(self):
        рядок = [р for р in М.матриця()["maize_rate_rows"]
                 if р["rule_id"] == "G-C03"][0]
        self.assertEqual(рядок["ear_type_model"], "GENERIC")
        ок, чому = М._качан_підходить(рядок, {"ear_type": None})
        self.assertTrue(ок)
        self.assertIsNone(чому)

    def test_ФАО_точка_не_стає_смугою(self):
        """`ДКС 3050 (ФАО 200)` — одне число, а не допуск довкола нього."""
        рядок = [р for р in М.матриця()["maize_rate_rows"]
                 if р["rule_id"] == "C-K22"][0]
        п = рядок["predicates"]["fao"]
        self.assertEqual(п["kind"], "POINT")
        self.assertEqual(п["fao_point"], 200)
        self.assertTrue(п["a_point_is_not_a_band"])
        self.assertIsNone(п["fao_min"])
        self.assertIsNone(п["fao_max"])

    def test_односторонні_межі_ФАО_односторонні(self):
        за_ід = {р["rule_id"]: р["predicates"]["fao"]
                 for р in М.матриця()["maize_rate_rows"]}
        self.assertEqual(за_ід["C-K09"]["kind"], "UPPER_LIMIT")
        self.assertIsNone(за_ід["C-K09"]["fao_min"])
        self.assertEqual(за_ід["C-K09"]["fao_max"], 200)
        self.assertEqual(за_ід["G-C03"]["kind"], "LOWER_LIMIT")
        self.assertEqual(за_ід["G-C03"]["fao_min"], 300)
        self.assertIsNone(за_ід["G-C03"]["fao_max"])

    def test_кожен_рядок_має_маршрут_або_названу_відмову(self):
        """A07 · 37+43 рядки: жоден не лежить без вироку."""
        for культура in ("Кукурудза на зерно", "Ріпак озимий"):
            п = М.підібрати(культура, факти(None, sowing_date="2024-08-20"))
            усі = len(М.нормові_рядки(М.керована(культура)))
            розкладено = (len(п["applicable"])
                          + len(п["conditional_scenarios"])
                          + len(п["refused_because_a_predicate_is_false"])
                          + len(п["rows_that_decline_to_be_a_limit"]))
            # `applicable` і `rows_that_decline_to_be_a_limit` можуть
            # перетинатися у стані БЕЗ_СМУГИ, тому порівнюємо множини.
            ід = ({a["rule_id"] for a in п["applicable"]}
                  | set(умовні(п))
                  | set(хиба(п))
                  | {r["rule_id"] for r in
                     п["rows_that_decline_to_be_a_limit"]})
            self.assertEqual(len(ід), усі,
                             "%s: %d із %d" % (культура, len(ід), усі))
            self.assertGreater(розкладено, 0)

    def test_FALSE_і_UNKNOWN_не_змішані(self):
        п = М.підібрати("Кукурудза на зерно", факти(None))
        for ід, причини in умовні(п).items():
            for пр in причини["unknown_dimensions"]:
                self.assertIn(пр, М.НЕВІДОМІ_ПРИЧИНИ, "%s/%s" % (ід, пр))
        for ід, причини in хиба(п).items():
            self.assertTrue(any(пр not in М.НЕВІДОМІ_ПРИЧИНИ
                                for пр in причини), ід)

    def test_умовний_сценарій_не_присуд_і_не_смуга(self):
        from app.core.напрями import норма_книга as НК
        п = НК.присуд("Кукурудза на зерно", 75000.0,
                      факти("насіння кукурудзи ЛГ30215"), ҒРУНТ)
        self.assertEqual(п["suitability"], НК.НЕ_ОЦІНЮВАНА)
        self.assertIsNone(п.get("rate_from"))
        self.assertTrue(п.get("nothing_was_averaged", True))

    def test_присуд_ніколи_не_падає_на_відсутньому_рядку(self):
        """Саме так воно і впало, коли з'явився стан умовних сценаріїв."""
        from app.core.напрями import норма_книга as НК
        for базис in (М.ПОСІЯНІ, М.СХОЖІ, М.РОСЛИНИ_ЗБИР):
            for гібрид in (None, "P9074 LMG", "LAURO", "Архітект/Шерпа"):
                ф = факти(гібрид)
                ф["recorded_basis"] = базис
                п = НК.присуд("Кукурудза на зерно", 75000.0, ф, ҒРУНТ)
                self.assertIn("suitability", п)
                self.assertIsNotNone(п["state"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
