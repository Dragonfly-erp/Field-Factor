# -*- coding: utf-8 -*-
"""Профіль «живлення» головного мозку поля: дефіцити за книгою SWAT, вапнування, винос і тверді правила.

Будується поверх наявних модулів ядра:
  • `app/core/живлення_книги.py` (формули SWAT Власника);
  • `app/core/живлення_поля_книги.py` (мапінг культур, мінімум меліоранту 0,5 т/га);
  • `app/core/liming.py` (стеля вапна за ЄКО).

Усе відсутнє (напр. аналіз ґрунту чи врожай-мірило) повертається чесно як `None` («не з'ясовано»),
без підставних чисел. Інші методики (WARD, Midwest, Німеччина, Польща, Румунія) оголошуються
зі статусом «ще не підключена» до їхньої реалізації на Фазі Б.
"""
from __future__ import annotations

from typing import Any

from app.core import живлення_kansas as ЖВ_KS
from app.core import живлення_книги as ЖК
from app.core import живлення_midwest as ЖВ_MW
from app.core import живлення_midwest_labs as ЖВ_MWL
from app.core import живлення_ontario as ЖВ_ON
from app.core import живлення_poland as ЖВ_PL
from app.core import живлення_vdlufa as ЖВ_DE
from app.core import живлення_ward as ЖВ_WARD
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import ротація_ворота as РВ

# Службові мапінги книги SWAT (без імпорту `живлення_поля_книги -> ціни_база -> money -> причинність`)
_K_МГ = 390.98
_MG_МГ = 121.53
_МІНІМУМ_МЕЛІОРАНТУ_КГ_ГА = 500.0
_ОДИНИЦІ_КНИГИ = {
    "N": "кг N/га", "P2O5": "кг P₂O₅/га", "K2O": "кг K₂O/га", "MgO": "кг MgO/га", "S": "кг S/га",
    "B": "кг B/га", "Zn": "кг Zn/га", "Mn": "кг Mn/га", "Fe": "кг Fe/га", "Cu": "кг Cu/га",
    "вапно": "кг продукту/га", "CaO": "кг CaO/га",
}
_КУЛЬТУРИ_КНИГИ = (
    ("силос", "corn silage"), ("кукурудз", "corn"), ("пшениц", "wheat"), ("ячмін", "barley"),
    ("жито", "rye"), ("тритикал", "triticale"), ("овес", "oats"), ("вівс", "oats"), ("просо", "millet"),
    ("гречк", "buckwheat"), ("соняшник", "sunflower"), ("ріпак", "canola"), ("гірчиц", "Mustard"),
    ("соя", "soy"), ("сої", "soy"), ("горох", "peas"), ("квасол", "Beans"), ("буряк", "beets"),
    ("картопл", "Potato"), ("морк", "Carrot"), ("цибул", "Onion"),
)


def _культура_книги(культура: str) -> str | None:
    к = str(культура or "").lower()
    return next((кн for слово, кн in _КУЛЬТУРИ_КНИГИ if слово in к), None)

ВЕРСІЯ_МОДУЛЯ = "живлення_правила/1.3"

КАНДИДАТИ_ЖИВЛЕННЯ: tuple[str, ...] = (
    "Кукурудза",
    "Пшениця озима",
    "Соняшник",
    "Соя",
    "Ріпак озимий",
    "Горох",
)

МЕТОДИКИ: list[dict[str, Any]] = [
    {"id": "SWAT", "назва": "Методика SWAT (Книга господарства)", "підключено": True, "статус": "активна", "обсяг": "N, P, K, S, Mg, Zn, B, вапно", "джерело": "app/core/живлення_книги.py"},
    {"id": "WARD", "назва": "WARD (Ward Laboratories)", "підключено": True, "статус": "активна", "обсяг": "N, P, K, S, Zn, B", "джерело": "app/core/живлення_ward.py · Ward Guide"},
    {"id": "Midwest", "назва": "Midwest (Tri-State Bull. 974)", "підключено": True, "статус": "активна", "обсяг": "P, K (N частково)", "джерело": "app/core/живлення_midwest.py · OSU/MSU/Purdue"},
    {"id": "Німеччина", "назва": "Німеччина (TLLLR / VDLUFA)", "підключено": True, "статус": "активна", "обсяг": "P, K, Mg", "джерело": "app/core/живлення_vdlufa.py · TLLLR Thüringen PDF"},
    {"id": "MidwestLabs", "назва": "Midwest Labs (Agronomy Handbook)", "підключено": True, "статус": "активна", "обсяг": "N, P, K (BCSR), S", "джерело": "app/core/живлення_midwest_labs.py · Midwest Labs PDF"},
    {"id": "Kansas", "назва": "Kansas State (K-State MF-2586)", "підключено": True, "статус": "активна", "обсяг": "N, P, K (посуха/степ)", "джерело": "app/core/живлення_kansas.py · K-State MF-2586"},
    {"id": "Онтаріо", "назва": "Онтаріо (OMAFRA Pub 611)", "підключено": True, "статус": "активна", "обсяг": "P (Olsen) + винос; N, K — не з'ясовано", "джерело": "app/core/живлення_ontario.py · OMAFRA Pub 611"},
    {"id": "Польща", "назва": "Польща (IUNG-PIB IU 251 + 249)", "підключено": True, "статус": "активна", "обсяг": "P, K, Mg, S, B, Zn", "джерело": "app/core/живлення_poland.py · IUNG-PIB IU 251/249"},
]

_ЕЛ_МАКРО_МІКРО = ("N", "P2O5", "K2O", "S", "MgO", "Zn", "B")

# Коефіцієнти ефективності способів внесення ПО ЕЛЕМЕНТАХ (база = розкидання 1.00)
ЕФЕКТИВНІСТЬ_СПОСОБІВ: dict[str, dict[str, Any]] = {
    "broadcast": {
        "назва": "Розкидання поверхневе",
        "коеф_по_елементах": {e: 1.00 for e in _ЕЛ_МАКРО_МІКРО},
        "підтверджено_джерелом": True,
        "примітка": "База книги SWAT (1,00 для всіх елементів)",
    },
    "disk_inc": {
        "назва": "Розкидання + дискування",
        "коеф_по_елементах": {e: None for e in _ЕЛ_МАКРО_МІКРО},
        "підтверджено_джерелом": False,
        "примітка": "не з'ясовано — потрібне джерело",
    },
    "cult_inc": {
        "назва": "Розкидання + передпосівна культивація",
        "коеф_по_елементах": {e: None for e in _ЕЛ_МАКРО_МІКРО},
        "підтверджено_джерелом": False,
        "примітка": "не з'ясовано — потрібне джерело",
    },
    "sow_1fert": {
        "назва": "Посів з 1 добривом (стрічка 5×5)",
        "коеф_по_елементах": {"N": 1.40, "P2O5": None, "K2O": None, "S": None, "MgO": None, "Zn": None, "B": None},
        "підтверджено_джерелом": False,
        "примітка": "N: 1,40 (орієнтовно, слово Власника 15.12); решта елементів — без поправки, коефіцієнт не з'ясовано",
    },
    "sow_2fert": {
        "назва": "Посів з 2 добривами (стрічка + борозна)",
        "коеф_по_елементах": {"N": 1.40, "P2O5": None, "K2O": None, "S": None, "MgO": None, "Zn": None, "B": None},
        "підтверджено_джерелом": False,
        "примітка": "N: 1,40 (орієнтовно, слово Власника 15.12); решта елементів — без поправки, коефіцієнт не з'ясовано",
    },
    "sidedress": {
        "назва": "Підживлення КАС у міжряддя",
        "коеф_по_елементах": {e: None for e in _ЕЛ_МАКРО_МІКРО},
        "підтверджено_джерелом": False,
        "примітка": "не з'ясовано — потрібне джерело",
    },
    "foliar": {
        "назва": "По листу (бакова суміш із захистом)",
        "коеф_по_елементах": {e: None for e in _ЕЛ_МАКРО_МІКРО},
        "підтверджено_джерелом": False,
        "примітка": "не з'ясовано — потрібне джерело",
    },
    "liming": {
        "назва": "Меліорація під основний обробіток",
        "коеф_по_елементах": {"вапно": 1.00},
        "підтверджено_джерелом": True,
        "примітка": "За буферним pH та ЄКО (liming.py / живлення_книги.py)",
    },
}

ТВЕРДІ_ПРАВИЛА: dict[str, dict[str, Any]] = {
    "ЖВ-040": {
        "код": "ЖВ-040",
        "назва": "Стеля азоту (чинна, слово Власника 15.12)",
        "пшениця": {"сухий": 70.0, "нормальний": 90.0, "вологий": 90.0},
        "решта_культур": {"сухий": 90.0, "нормальний": 110.0, "вологий": 120.0},
        "полив": 140.0,
        "джерело": "Слово Власника 15.12.2026 (чинне, ЖВ-040)",
    },
    "ЖВ-005": {
        "код": "ЖВ-005",
        "назва": "Стеля вапна за ЄКО та мінімальна доза 0,5 т/га",
        "мін_доза_кг_га": float(_МІНІМУМ_МЕЛІОРАНТУ_КГ_ГА),
        "джерело": "liming.py / живлення_поля_книги.py (ЖВ-005)",
    },
    "ЖВ-006": {
        "код": "ЖВ-006",
        "назва": "Несумісність вапна з амонійним азотом і фосфором в одному внесенні",
        "джерело": "правила ядра (ЖВ-006)",
    },
    "ЖВ-010": {
        "код": "ЖВ-010",
        "назва": "Сольова стеля N + K₂O у рядок / борозну",
        "макс_сума_кг_га": 25.0,
        "джерело": "правила ядра (ЖВ-010)",
    },
    "ЖВ-045": {
        "код": "ЖВ-045",
        "назва": "Особливий режим торфових ґрунтів",
        "поріг_om_pct": float(ЖК.S.get("peat_om", 15.0)),
        "джерело": "живлення_книги.py (ЖВ-045)",
    },
}


def стеля_азоту_кг_га(
    культура: str,
    умови: str = "нормальний",
    полив: bool = False,
    *,
    реєстр_правил: Any = None,
) -> float:
    """Чинна стеля азоту (ЖВ-040, слово Власника 15.12.2026) — із безпечним читанням правил БД (`ВЛ-N-MAX-*`)."""
    умова = умови if умови in ("сухий", "нормальний", "вологий") else "нормальний"
    is_wheat = "пшениц" in str(культура or "").lower()

    def _safe_rule(rid: str) -> float | None:
        if реєстр_правил is None or not hasattr(реєстр_правил, "значення"):
            return None
        try:
            v = реєстр_правил.значення(rid)
        except KeyError:
            return None
        if isinstance(v, dict) and isinstance(v.get("max"), (int, float)):
            return float(v["max"])
        if isinstance(v, (int, float)) and not isinstance(v, bool) and float(v) > 0:
            return float(v)
        return None

    if полив:
        v_irr = _safe_rule("ВЛ-N-MAX-ПОЛИВ-ВЕРХ") or _safe_rule("ВЛ-N-MAX-ПОЛИВ")
        return float(v_irr) if v_irr is not None else float(ТВЕРДІ_ПРАВИЛА["ЖВ-040"]["полив"])

    grp = "пшениця" if is_wheat else "решта_культур"
    base_cap = float(ТВЕРДІ_ПРАВИЛА["ЖВ-040"][grp][умова])
    # Якщо у БД змінили загальну стелю богари `ВЛ-N-MAX-БОГАРА` (напр. нижче 120), обмежуємо зверху нею!
    bogara_cap = _safe_rule("ВЛ-N-MAX-БОГАРА")
    if bogara_cap is not None:
        return min(base_cap, bogara_cap)
    return base_cap


def _мірило_для_культури(memory: ПМ.FieldMemoryView, культура: str) -> tuple[float | None, str | None]:
    """Повертає цільове мірило (т/га) з історії поля або господарства без підставних чисел."""
    # 1. Власна історія поля
    vals_field: list[float] = []
    if memory.crop_history:
        y_atom = memory.atoms.get("season.yield_t_ha")
        cur_crop_atom = memory.atoms.get("season.crop")
        if y_atom and cur_crop_atom and ПМ.нормалізувати_культуру(cur_crop_atom.value) == культура:
            if isinstance(y_atom.value, (int, float)) and y_atom.value > 0:
                vals_field.append(float(y_atom.value))
    if vals_field:
        return round(sum(vals_field) / len(vals_field), 2), "історія поля"

    # 2. Історія господарства по культурі (peer_yields_by_year)
    vals_farm: list[float] = []
    for _yr, by_crop in (memory.peer_yields_by_year or {}).items():
        for c_raw, ys in (by_crop or {}).items():
            if ПМ.нормалізувати_культуру(c_raw) == культура:
                vals_farm.extend(float(x) for x in (ys or []) if isinstance(x, (int, float)) and x > 0)
    if vals_farm:
        return round(sum(vals_farm) / len(vals_farm), 2), "середня господарства"

    return None, None


def _вхід_зони_з_памяті(z: dict[str, Any], crop_book: str, yreg: float | None, yplan: float | None) -> dict[str, Any]:
    """Перетворює зону з `FieldMemoryView.soil_zones` у вхід `живлення_книги.розрахунок`."""
    cec = z.get("CEC")
    k_mg = z.get("K")
    mg_mg = z.get("Mg")
    kp = z.get("Kp")
    if kp is None and k_mg is not None and cec:
        kp = float(k_mg) / _K_МГ / float(cec) * 100.0
    mgp = z.get("Mgp")
    if mgp is None and mg_mg is not None and cec:
        mgp = float(mg_mg) / _MG_МГ / float(cec) * 100.0
    return {
        "crop": crop_book,
        "yreg": yreg,
        "yplan": yplan,
        "BD": z.get("BD"),
        "NO3": z.get("NO3"),
        "NH4": z.get("NH4"),
        "P_bray": z.get("P_bray"),
        "P_olsen": z.get("P_olsen"),
        "K": k_mg,
        "Ca": z.get("Ca"),
        "Mg": mg_mg,
        "S": z.get("S"),
        "B": z.get("B"),
        "Cu": z.get("Cu"),
        "Fe": z.get("Fe"),
        "Mn": z.get("Mn"),
        "Zn": z.get("Zn"),
        "OM": z.get("OM"),
        "CEC": cec,
        "Kp": kp,
        "Mgp": mgp,
        "Hp": z.get("Hp"),
        "pH_W": z.get("pH_H2O") if z.get("pH_H2O") is not None else z.get("pH"),
        "pH_buf": z.get("pH_буф"),
    }


def _винос_на_тонну(crop_book: str | None) -> dict[str, float | None]:
    """Витягує коефіцієнти виносу на 1 т з довідника книги SWAT (`живлення_книги`)."""
    if not crop_book or crop_book not in ЖК.КУЛЬТУРИ:
        return {}
    c_row = ЖК.КУЛЬТУРИ[crop_book]
    p_row = ЖК.P_КУЛЬТ.get(crop_book)
    # Колонки таблиці crops у книзі: N винос на 1 т (_YK=7 або формула) та K винос (_FK=11)
    # P винос з p_tbl (_PВИНОС=1)
    out: dict[str, float | None] = {}
    if len(c_row) > 7 and isinstance(c_row[7], (int, float)):
        out["N"] = float(c_row[7])
    if p_row and len(p_row) > 1 and isinstance(p_row[1], (int, float)):
        out["P2O5"] = float(p_row[1])
    if len(c_row) > 11 and isinstance(c_row[11], (int, float)):
        out["K2O"] = float(c_row[11])
    return out


def оцінити_правила_живлення(
    memory: ПМ.FieldMemoryView,
    *,
    target_season: int | None = None,
    snapshot_sha256: str = "",
    сценарій_погоди: str = "нормальний",
) -> dict[str, Any]:
    """Формує профіль «живлення» для `brain_run` на методиці SWAT та 7 методиках без підставних чисел."""
    рік_плану = int(target_season) if target_season is not None else int(memory.season) + 1
    сцен_норм = сценарій_погоди if сценарій_погоди in ("сухий", "нормальний", "вологий") else "нормальний"
    зони = list(memory.soil_zones or [])
    аналіз_є = len(зони) > 0
    дата_протоколу = (memory.soil_raw_for_core or {}).get("дата_відбору") if аналіз_є else None

    # Агреговані ґрунтові показники для швидкого показу на полі
    def _зважено(ключ: str) -> float | None:
        num, den = 0.0, 0.0
        for з in зони:
            v = з.get(ключ)
            w = float(з.get("площа_га") or з.get("площа") or 1.0)
            if isinstance(v, (int, float)):
                num += float(v) * w
                den += w
        return round(num / den, 2) if den > 0 else None

    ґрунт_зведення = {
        "аналіз_є": аналіз_є,
        "кількість_зон": len(зони),
        "дата_відбору": дата_протоколу,
        "pH": _зважено("pH_H2O") if _зважено("pH_H2O") is not None else _зважено("pH"),
        "pH_буф": _зважено("pH_буф"),
        "P_bray": _зважено("P_bray"),
        "K": _зважено("K"),
        "OM": _зважено("OM"),
        "CEC": _зважено("CEC"),
        "S": _зважено("S"),
        "Mg": _зважено("Mg"),
        "Zn": _зважено("Zn"),
        "B": _зважено("B"),
    }

    why_граф: dict[str, Any] = {}
    культури_вихід: dict[str, Any] = {}

    for культура in КАНДИДАТИ_ЖИВЛЕННЯ:
        crop_book = _культура_книги(культура)
        мірило, мірило_джерело = _мірило_для_культури(memory, культура)
        винос = _винос_на_тонну(crop_book)
        why_id = f"живлення:{культура}"

        if not аналіз_є:
            why_граф[why_id] = {
                "висновок": f"{культура} ({рік_плану}): аналізу ґрунту немає — потреби не розраховано",
                "рівень_твердості": "hard",
                "факти": [f"Поле: {memory.field_name}"],
                "тверді_правила_й_джерела": ["app/core/живлення_книги.py"],
                "оцінка_ШІ_не_перевірено": False,
                "чого_бракує": ["лабораторного аналізу ґрунту"],
            }
            культури_вихід[культура] = {
                "культура": культура,
                "культура_книги": crop_book,
                "мірило_т_га": мірило,
                "мірило_джерело": мірило_джерело,
                "винос_на_1_т": винос,
                "стан": "невідомо",
                "чому_немає": "аналізу ґрунту поля немає — книга SWAT без аналізу не рахує",
                "елементи": {},
                "методики": {"WARD": {}, "Midwest": {}, "Німеччина": {}, "MidwestLabs": {}, "Kansas": {}},
                "зони": [],
                "why_id": why_id,
            }
            continue

        if not crop_book:
            why_граф[why_id] = {
                "висновок": f"{культура} ({рік_плану}): культури немає в таблиці книги SWAT",
                "рівень_твердості": "hard",
                "факти": [],
                "тверді_правила_й_джерела": ["app/core/живлення_книги.py"],
                "оцінка_ШІ_не_перевірено": False,
                "чого_бракує": [f"культури «{культура}» у таблиці книги SWAT"],
            }
            культури_вихід[культура] = {
                "культура": культура,
                "культура_книги": None,
                "мірило_т_га": мірило,
                "мірило_джерело": мірило_джерело,
                "винос_на_1_т": {},
                "стан": "невідомо",
                "чому_немає": f"культури «{культура}» немає в книзі SWAT",
                "елементи": {},
                "зони": [],
                "why_id": why_id,
            }
            continue

        ваги = [float(з.get("площа_га") or з.get("площа") or 1.0) for з in зони]
        зони_розрах = []
        for з in зони:
            вх = _вхід_зони_з_памяті(з, crop_book, мірило, мірило)
            р = ЖК.розрахунок(вх, заміни={"mel_min": _МІНІМУМ_МЕЛІОРАНТУ_КГ_ГА}, поле=memory.field_name)
            зони_розрах.append({
                "зона": з.get("назва") or з.get("зона") or "Зона 1",
                "площа_га": float(з.get("площа_га") or з.get("площа") or 1.0),
                "д.р.": р.get("д.р.", {}),
                "продукти": р.get("продукти", {}),
                "позначки": р.get("позначки", []),
            })

        елементи_вихід: dict[str, Any] = {}
        бракує_всього: list[str] = []
        for ел in ЖК.ЕЛЕМЕНТИ:
            зн, причини = [], []
            for зр in зони_розрах:
                rec = (зр["д.р."] or {}).get(ел)
                if not rec or rec.get("знач") is None:
                    причини.append((rec or {}).get("чому") or "не пораховано")
                else:
                    зн.append(float(rec["знач"]))
            if причини:
                бракує_всього.extend(причини)
                елементи_вихід[ел] = {
                    "норма": None,
                    "стан": "невідомо",
                    "одиниця": _ОДИНИЦІ_КНИГИ.get(ел, "кг/га"),
                    "чому": "; ".join(sorted(set(причини))),
                }
            else:
                норма_сер = sum(v * w for v, w in zip(зн, ваги)) / sum(ваги)
                елементи_вихід[ел] = {
                    "норма": round(норма_сер, 2),
                    "стан": "пораховано",
                    "одиниця": _ОДИНИЦІ_КНИГИ.get(ел, "кг/га"),
                    "зони": [round(v, 2) for v in зн],
                }

        n_val = (елементи_вихід.get("N") or {}).get("норма")
        p_val = (елементи_вихід.get("P2O5") or {}).get("норма")
        k_val = (елементи_вихід.get("K2O") or {}).get("норма")
        lime_val = (елементи_вихід.get("вапно") or {}).get("норма")
        why_граф[why_id] = {
            "висновок": (
                f"{культура} ({рік_плану}, SWAT): "
                f"N={n_val if n_val is not None else 'невідомо'}, "
                f"P₂O₅={p_val if p_val is not None else 'невідомо'}, "
                f"K₂O={k_val if k_val is not None else 'невідомо'}, "
                f"вапно={lime_val if lime_val is not None else 'невідомо'}"
            ),
            "рівень_твердості": "hard",
            "факти": [
                f"Зон аналізу: {len(зони)}",
                f"Дата відбору: {дата_протоколу or 'невідомо'}",
                f"Мірило: {мірило} т/га ({мірило_джерело})" if мірило is not None else "Мірило: невідомо",
            ],
            "тверді_правила_й_джерела": [
                "app/core/живлення_книги.py (SWAT)",
                "app/core/liming.py (ЖВ-005)",
            ],
            "оцінка_ШІ_не_перевірено": False,
            "чого_бракує": sorted(set(бракує_всього)),
        }

        # Додатковий розрахунок за методиками WARD, Midwest, Німеччина, MidwestLabs, Kansas, Онтаріо, Польща (стеля N з ЖВ-040)
        полив_поля = bool((memory.atoms.get("passport.irrigation") and memory.atoms["passport.irrigation"].value))
        стелі_сцен = {
            sc: стеля_азоту_кг_га(культура, sc, полив=полив_поля)
            for sc in ("сухий", "нормальний", "вологий")
        }
        max_n_core = стелі_сцен[сцен_норм]
        n_swat_rec = елементи_вихід.get("N") or {}
        if n_swat_rec.get("норма") is not None:
            raw_z_swat = list(n_swat_rec.get("зони") or [float(n_swat_rec["норма"])])
            raw_mean_swat = round(float(n_swat_rec["норма"]), 2)
            swat_by_sc: dict[str, dict[str, Any]] = {}
            for sc, cap_sc in стелі_сцен.items():
                z_cl = [min(float(zv), cap_sc) for zv in raw_z_swat]
                m_cl = round(sum(v * w for v, w in zip(z_cl, ваги)) / sum(ваги), 2) if len(z_cl) == len(ваги) else min(raw_mean_swat, cap_sc)
                swat_by_sc[sc] = {
                    "норма": m_cl,
                    "стеля": cap_sc,
                    "обрізано_ЖВ040": any(float(zv) > cap_sc for zv in raw_z_swat),
                }
            n_swat_rec["потреба_кг_га"] = raw_mean_swat
            n_swat_rec["зони_потреба"] = list(raw_z_swat)
            n_swat_rec["норма"] = swat_by_sc[сцен_норм]["норма"]
            n_swat_rec["зони"] = [round(min(float(zv), max_n_core), 2) for zv in raw_z_swat]
            n_swat_rec["стеля_ЖВ040"] = max_n_core
            n_swat_rec["обрізано_ЖВ040"] = swat_by_sc[сцен_норм]["обрізано_ЖВ040"]
            n_swat_rec["норма_за_сценаріями"] = swat_by_sc

        def _агрегувати_методику(модуль_фн, версія_пр: str, елементи_список: tuple[str, ...]) -> dict[str, Any]:
            by_strat: dict[str, Any] = {}
            lime_core = елементи_вихід.get("вапно")
            w_tot = sum(ваги)
            for страт in ("Достатність", "Підтримання", "Наростання"):
                z_res = [модуль_фн(з, культура, мірило, стратегія=страт, вапно_ядра=lime_core) for з in зони]
                m_el: dict[str, Any] = {}
                for ел in елементи_список:
                    raw_z, miss, srcs = [], [], []
                    for зр in z_res:
                        rec = (зр.get("елементи") or {}).get(ел)
                        if not rec or rec.get("норма") is None:
                            miss.append((rec or {}).get("чому") or "невідомо")
                        else:
                            raw_z.append(float(rec["норма"]))
                            if rec.get("джерело"):
                                srcs.append(str(rec["джерело"]))
                    if miss or w_tot <= 0 or len(raw_z) != len(ваги):
                        m_el[ел] = {"норма": None, "стан": "невідомо", "чому": "; ".join(sorted(set(miss)))}
                    else:
                        raw_mean = round(sum(v * wg for v, wg in zip(raw_z, ваги)) / w_tot, 2)
                        if ел == "N":
                            by_sc: dict[str, dict[str, Any]] = {}
                            for sc, cap_sc in стелі_сцен.items():
                                clipped_z = [min(v, cap_sc) for v in raw_z]
                                norm_sc = round(sum(v * wg for v, wg in zip(clipped_z, ваги)) / w_tot, 2)
                                by_sc[sc] = {
                                    "норма": norm_sc,
                                    "стеля": cap_sc,
                                    "обрізано_ЖВ040": any(v > cap_sc for v in raw_z),
                                }
                            m_el[ел] = {
                                "норма": by_sc[сцен_норм]["норма"],
                                "потреба_кг_га": raw_mean,
                                "стеля_ЖВ040": max_n_core,
                                "обрізано_ЖВ040": by_sc[сцен_норм]["обрізано_ЖВ040"],
                                "норма_за_сценаріями": by_sc,
                                "стан": "пораховано",
                                "джерело": "; ".join(sorted(set(srcs))),
                                "версія_правил": версія_пр,
                            }
                        else:
                            m_el[ел] = {
                                "норма": raw_mean,
                                "стан": "пораховано",
                                "джерело": "; ".join(sorted(set(srcs))),
                                "версія_правил": версія_пр,
                            }
                by_strat[страт] = m_el
            return by_strat

        ward_by_strat = _агрегувати_методику(ЖВ_WARD.розрахунок_зони, ЖВ_WARD.ВЕРСІЯ_ПРАВИЛ, ("N", "P2O5", "K2O", "S", "Zn", "B", "вапно"))
        mw_by_strat = _агрегувати_методику(ЖВ_MW.розрахунок_зони, ЖВ_MW.ВЕРСІЯ_ПРАВИЛ, ("N", "P2O5", "K2O", "вапно"))
        de_by_strat = _агрегувати_методику(ЖВ_DE.розрахунок_зони, ЖВ_DE.ВЕРСІЯ_ПРАВИЛ, ("N", "P2O5", "K2O", "MgO", "вапно"))
        mwl_by_strat = _агрегувати_методику(ЖВ_MWL.розрахунок_зони, ЖВ_MWL.ВЕРСІЯ_ПРАВИЛ, ("N", "P2O5", "K2O", "S", "вапно"))
        ks_by_strat = _агрегувати_методику(ЖВ_KS.розрахунок_зони, ЖВ_KS.ВЕРСІЯ_ПРАВИЛ, ("N", "P2O5", "K2O", "вапно"))
        on_by_strat = _агрегувати_методику(ЖВ_ON.розрахунок_зони, ЖВ_ON.ВЕРСІЯ_ПРАВИЛ, ("N", "P2O5", "K2O", "вапно"))
        pl_by_strat = _агрегувати_методику(ЖВ_PL.розрахунок_зони, ЖВ_PL.ВЕРСІЯ_ПРАВИЛ, ("N", "P2O5", "K2O", "MgO", "S", "B", "Zn", "вапно"))

        культури_вихід[культура] = {
            "культура": культура,
            "культура_книги": crop_book,
            "мірило_т_га": мірило,
            "мірило_джерело": мірило_джерело,
            "винос_на_1_т": винос,
            "потреба_N_ward_на_1_т": ЖВ_WARD.потреба_N_на_тонну(культура),
            "винос_ward_на_1_т": ЖВ_WARD.винос_на_тонну(культура),
            "винос_midwest_на_1_т": ЖВ_MW.винос_на_тонну(культура),
            "стан": "пораховано" if any(x.get("стан") == "пораховано" for x in елементи_вихід.values()) else "невідомо",
            "стеля_N_кг_га": max_n_core,
            "стеля_N_за_сценаріями": {**стелі_сцен, "полив": полив_поля},
            "елементи": елементи_вихід,
            "методики": {
                "WARD": ward_by_strat,
                "Midwest": mw_by_strat,
                "Німеччина": de_by_strat,
                "MidwestLabs": mwl_by_strat,
                "Kansas": ks_by_strat,
                "Онтаріо": on_by_strat,
                "Польща": pl_by_strat,
            },
            "зони": [
                {
                    "зона": зр["зона"],
                    "площа_га": зр["площа_га"],
                    "д.р.": {e: (зр["д.р."].get(e) or {}).get("знач") for e in ЖК.ЕЛЕМЕНТИ},
                }
                for зр in зони_розрах
            ],
            "why_id": why_id,
        }

    return {
        "profile": "живлення",
        "organization_id": memory.organization_id,
        "field_id": memory.field_id,
        "field_name": memory.field_name,
        "season": рік_плану,
        "page": {
            "поле": memory.field_name,
            "рік_плану": рік_плану,
            "сценарій_погоди": сцен_норм,
            "методика_типова": "SWAT",
            "методики": МЕТОДИКИ,
            "ґрунт": ґрунт_зведення,
            "ефективність_способів": ЕФЕКТИВНІСТЬ_СПОСОБІВ,
            "тверді_правила": ТВЕРДІ_ПРАВИЛА,
            "стелі_N_за_сценаріями": {
                к_н: {
                    **{sc: стеля_азоту_кг_га(к_н, sc, полив=bool((memory.atoms.get("passport.irrigation") and memory.atoms["passport.irrigation"].value))) for sc in ("сухий", "нормальний", "вологий")},
                    "полив": bool((memory.atoms.get("passport.irrigation") and memory.atoms["passport.irrigation"].value)),
                }
                for к_н in КАНДИДАТИ_ЖИВЛЕННЯ
            },
            "культури": культури_вихід,
        },
        "why": why_граф,
        "snapshot_sha256": snapshot_sha256,
        "code_version": ВЕРСІЯ_МОДУЛЯ,
        "as_of_date": memory.as_of_date,
        "memory_revision": memory.memory_revision,
    }
