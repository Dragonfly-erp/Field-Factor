# -*- coding: utf-8 -*-
"""Міст назв діючих речовин: українська назва → англійська (ISO) назва й CAS.

Держперелік пише речовини українською, база ЄС — англійською. Міст не вгадує переклад: він бере лише пари,
записані в джерелах, і про кожну пару каже, звідки вона.

Джерела пар:
* атоми AgroPlace (`01_atom_entities.csv`: canonical_name_ua ↔ canonical_name_en, CAS; `02_atom_names_aliases.csv`:
  інші написання; `03_atom_relations.csv`: сіль/ефір/ізомер → батьківська речовина);
* аркуш «Заборонені в ЄС» книги Власника (англійська й українська назви поруч).

Якщо два джерела дають для однієї української назви різні англійські — обидві пари лишаються, а назва
потрапляє в перелік конфліктів.
"""

import csv
import re

import openpyxl

from . import спільне as С


def _ключ_en(назва):
    s = С.ключ_речовини(назва)
    s = re.sub(r"\s*\(.*?\)\s*", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def пари_атомів(тека=None):
    тека = тека or С.АТОМИ_AGROPLACE
    сутності = {}
    with open(тека / "01_atom_entities.csv", encoding="utf-8-sig", newline="") as ф:
        for р in csv.DictReader(ф):
            сутності[р["atom_id"]] = р
    батьки = {}
    with open(тека / "03_atom_relations.csv", encoding="utf-8-sig", newline="") as ф:
        for р in csv.DictReader(ф):
            if р["relation_type"] in ("salt_of", "ester_of", "stereoisomer_of") and р["object_atom_id"]:
                батьки[р["subject_atom_id"]] = (р["object_atom_id"], р["relation_type"])
    пари = []
    for ід, р in сутності.items():
        if not р["canonical_name_ua"]:
            continue
        батько = батьки.get(ід)
        пари.append({
            "назва_ua": р["canonical_name_ua"], "назва_en": р["canonical_name_en"] or None,
            "cas": р["cas"] or None, "atom_id": ід, "тип_сутності": р["entity_type"],
            "батьківський_atom_id": батько[0] if батько else None,
            "звʼязок_з_батьківською": батько[1] if батько else None,
            "джерело": "AgroPlace atom_kb/01_atom_entities.csv",
        })
    with open(тека / "02_atom_names_aliases.csv", encoding="utf-8-sig", newline="") as ф:
        for р in csv.DictReader(ф):
            с = сутності.get(р["atom_id"])
            if not с or р["language"] != "uk" or р["status"] != "active" or р["name"] == с["canonical_name_ua"]:
                continue
            пари.append({
                "назва_ua": р["name"], "назва_en": с["canonical_name_en"] or None, "cas": с["cas"] or None,
                "atom_id": р["atom_id"], "тип_сутності": с["entity_type"],
                "батьківський_atom_id": батьки.get(р["atom_id"], (None,))[0],
                "звʼязок_з_батьківською": батьки.get(р["atom_id"], (None, None))[1],
                "джерело": f"AgroPlace atom_kb/02_atom_names_aliases.csv ({р['name_type']})",
            })
    return пари, сутності


def пари_книги(книга=None):
    """Аркуш «Заборонені в ЄС»: пари «англійська | українська» у колонках C/D і F/G."""
    книга = книга or С.КНИГА_ВЛАСНИКА
    wb = openpyxl.load_workbook(книга, read_only=True)
    ws = wb["Заборонені в ЄС"]
    пари = []
    for н, р in enumerate(ws.iter_rows(values_only=True), start=1):
        for en_i, ua_i, кол in ((2, 3, "C/D"), (5, 6, "F/G")):
            en, ua = (р[en_i] if len(р) > en_i else None), (р[ua_i] if len(р) > ua_i else None)
            if not en or not ua or str(en).strip() == "Англійська назва":
                continue
            пари.append({"назва_ua": С.чисто(ua), "назва_en": С.чисто(en), "cas": None, "atom_id": None,
                         "тип_сутності": None, "батьківський_atom_id": None, "звʼязок_з_батьківською": None,
                         "джерело": f"книга Власника, аркуш «Заборонені в ЄС», рядок {н}, колонки {кол}"})
    return пари


СИРІ_ФАЙЛИ_AGROPLACE = (
    ("00_raw_snapshot/active_ingredient_passport.csv", "ingredient_name_ua", "ingredient_name_en", "cas_number"),
    ("00_raw_snapshot/active_ingredient_library.csv", "ingredient_name_ua", "ingredient_name_en", "cas_number"),
    ("00_raw_snapshot/active_ingredients_moa.csv", "name_ua", "name_en", "cas_number"),
    ("00_raw_snapshot/ingredient_regulatory.csv", "name_ua", "name_en", None),
)


def пари_сирих(тека=None):
    """Пари з незмінних копій вихідних таблиць AgroPlace (паспорт, бібліотека, MoA, регуляторна)."""
    тека = тека or С.АТОМИ_AGROPLACE
    пари = []
    for файл, ua, en, cas in СИРІ_ФАЙЛИ_AGROPLACE:
        with open(тека / файл, encoding="utf-8-sig", newline="") as ф:
            for н, р in enumerate(csv.DictReader(ф), start=2):
                if not р.get(ua) or not (р.get(en) or (cas and р.get(cas))):
                    continue
                пари.append({"назва_ua": С.чисто(р[ua]), "назва_en": С.чисто(р.get(en)) or None,
                             "cas": (С.чисто(р.get(cas)) or None) if cas else None, "atom_id": None,
                             "тип_сутності": None, "батьківський_atom_id": None, "звʼязок_з_батьківською": None,
                             "джерело": f"AgroPlace atom_kb/{файл}, рядок {н}"})
    return пари


_ДВІЙНИКИ = str.maketrans("aceiopxyskmthb", "асеіорхускмтнв")


def нестрогий_ключ(назва):
    """Ключ для другого проходу: і/и, ї/и, є/е, без апострофів, дефісів, пробілів і подвоєнь; без «антидот»."""
    s = С.ключ_речовини(назва)
    s = re.sub(r"^(?:антидот|сафенер)\s+", "", s)
    s = s.translate(_ДВІЙНИКИ)   # латинські літери-двійники в кириличних назвах («S-метолахлор»)
    s = s.replace("і", "и").replace("ї", "и").replace("є", "е").replace("'", "")
    s = re.sub(r"[\s\-–—]", "", s)
    s = re.sub(r"(.)\1+", r"\1", s)
    return s


# Родовий відмінок у назві («гліфосату калійна сіль», «дикамби …») → називний; лише для другого проходу.
_ВІДМІНКИ = ((r"ату$", "ат"), (r"ону$", "он"), (r"иду$", "ид"), (r"олу$", "ол"), (r"ину$", "ин"), (r"илу$", "ил"),
             (r"у$", ""), (r"и$", "а"))


class Міст:
    def __init__(self, пари, сутності):
        self.пари = пари
        self.сутності = сутності
        self.за_ua, self.нестрого = {}, {}
        for п in пари:
            self.за_ua.setdefault(С.ключ_речовини(п["назва_ua"]), []).append(п)
            self.нестрого.setdefault(нестрогий_ключ(п["назва_ua"]), []).append(п)

    def знайти(self, назва_ua):
        return self.знайти_з_маршрутом(назва_ua)[0]

    def знайти_з_маршрутом(self, назва_ua):
        """→ (пари, як знайдено). Спершу точний ключ, далі нестроге написання, далі родовий відмінок."""
        точні = self.за_ua.get(С.ключ_речовини(назва_ua))
        if точні:
            return точні, "точна назва"
        к = нестрогий_ключ(назва_ua)
        if к in self.нестрого:
            return self.нестрого[к], "нестроге написання (і/и, дефіси, подвоєння, без «антидот»)"
        for зразок, заміна in _ВІДМІНКИ:
            варіант = re.sub(зразок, заміна, к)
            if варіант != к and варіант in self.нестрого:
                return self.нестрого[варіант], f"родовий відмінок → називний («{к}» → «{варіант}»)"
        return [], None

    def батьківська(self, пара):
        ід = пара.get("батьківський_atom_id")
        с = self.сутності.get(ід) if ід else None
        if not с:
            return None
        return {"назва_ua": с["canonical_name_ua"], "назва_en": с["canonical_name_en"] or None,
                "cas": с["cas"] or None, "atom_id": ід, "звʼязок": пара["звʼязок_з_батьківською"]}

    def конфлікти(self):
        вих = []
        for к, пп in sorted(self.за_ua.items()):
            en = sorted({_ключ_en(п["назва_en"]) for п in пп if п["назва_en"]})
            if len(en) > 1:
                вих.append({"назва_ua": к, "варіанти_en": en,
                            "джерела": sorted({f"{п['назва_en']} ← {п['джерело']}" for п in пп if п["назва_en"]})})
        return вих


def побудувати():
    пари, сутності = пари_атомів()
    return Міст(пари + пари_сирих() + пари_книги(), сутності)


ключ_en = _ключ_en
