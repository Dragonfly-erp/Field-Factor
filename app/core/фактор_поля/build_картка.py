# -*- coding: utf-8 -*-
"""Крок 5. Дані для картки поля — все, що картка показує, і нічого більше.

    pipeline/out/картка.json

Картка малюється лише з цього файлу: жодного числа в HTML. Поля всі 133 —
22 з агрохімією і 111 без; поле без агрохімії теж має картку, з ядрами,
шапкою і радаром А «даних немає».

Перед записом скрипт доводить дві речі, на яких тримається вся картка:
  1) жодна вісь не має порожнього значення БЕЗ статусу — інакше рендер
     намалював би нуль там, де даних немає;
  2) кожна вісь несе `decision` і `limit` — пункти 5 і 6 розгортання
     беруться з даних, не з розмітки.

Запуск:  python pipeline/build_картка.py
"""
import io
import json
import pathlib
import sys
from collections import Counter

from . import середовище as СР


# ── крок 4 правила v1.1 (Р9, Р10): концентрат і профіль «N з 16» ──────────
# 16 сигналів закону — каркас під картою. Для кожного поля рахуємо, що з них
# відомо з даних господарства: «виміряно» — лабораторія чи історія; «оцінено» —
# модель або оцінка з журналу; «невідомо» — даних немає ні в кого. Слова —
# ті самі, що на осях (крок 3). Число не рахується як бал і ніде не сумується
# в оцінку поля: це лічильник чесності, не якості.
СИГНАЛИ_16 = (
    ("текстура і фізика 0–30", "ґрунт"),
    ("вода 0–30", "ґрунт-модель"),
    ("кислотність", "ґрунт"),
    ("обмінний комплекс", "ґрунт"),
    ("органічна речовина", "ґрунт"),
    ("елементи P·K·Mg·S", "ґрунт"),
    ("пакет аналізів", "ґрунт"),
    ("рельєф", "немає"),
    ("операбельність", "немає"),
    ("сівозміна · факти", "історія"),
    ("хвороби", "немає"),
    ("шкідники", "немає"),
    ("бурʼяни", "немає"),
    ("гербіцидна спадщина", "журнал-оцінка"),
    ("спостережена продуктивність", "індекс"),
    ("відгук на менеджмент", "журнал-оцінка"),
)
ЕЛЕМЕНТ = {"P": "фосфор", "K": "калій", "S": "сірка", "Mg": "магній"}
ЩО_ПРИНЕСТИ = {
    "рельєф": "рельєф — можна з DEM без господарства",
    "операбельність": "операбельність — журнал операцій",
    "текстура і фізика 0–30": "агрохімія по зонах",
    "вода 0–30": None, "кислотність": None, "обмінний комплекс": None,
    "органічна речовина": None, "елементи P·K·Mg·S": None, "пакет аналізів": None,
    "сівозміна · факти": "історія культур",
    "хвороби": "хвороби, шкідники, бурʼяни — скаутинг",
    "шкідники": None, "бурʼяни": None,
    "гербіцидна спадщина": "журнал ЗЗР",
    "спостережена продуктивність": "урожаї за 3+ сезони",
    "відгук на менеджмент": None,
}


def _число(x, знаків=1):
    return ("%.*f" % (знаків, x)).replace(".", ",")


def _відс(x):
    return "%d %%" % round(x * 100)


def _профіль(поле):
    ґрунт = поле["radar_A"]["buffer"].get("score") is not None
    журнал = поле["radar_B"]["protection"].get("score") is not None
    історія = bool(поле["header"].get("seasons"))
    індекс = поле["core_A"].get("index") is not None
    стан = []
    for назва, тип in СИГНАЛИ_16:
        if тип == "ґрунт":
            с = "виміряно" if ґрунт else "невідомо"
        elif тип == "ґрунт-модель":
            с = "оцінено" if ґрунт else "невідомо"
        elif тип == "історія":
            с = "виміряно" if історія else "невідомо"
        elif тип == "індекс":
            с = "виміряно" if індекс else "невідомо"
        elif тип == "журнал-оцінка":
            с = "оцінено" if журнал else "невідомо"
        else:
            с = "невідомо"
        стан.append({"signal": назва, "state": с})
    лік = Counter(с["state"] for с in стан)
    return {"of": 16, "known": 16 - лік["невідомо"],
            "measured": лік["виміряно"], "estimated": лік["оцінено"],
            "unknown": лік["невідомо"], "signals": стан}


def _концентрат(поле, профіль):
    h, A, B = поле["header"], поле["radar_A"], поле["radar_B"]
    ґрунт = A["buffer"].get("score") is not None
    # 1 · яке це поле
    яке = []
    тип = h["soil_type"]
    if тип.get("value"):
        яке.append("%s · %s" % (тип["value"], тип.get("origin") or "—"))
    if ґрунт:
        a = A["acidity"]["atoms"]
        частка = a["area_share"].get("< 5,0", 0) or 0
        яке.append("pH KCl %s" % _число(a["ph_kcl"], 2) +
                   (" · нижче 5,0 на %s площі" % _відс(частка) if частка else ""))
        яке.append("ЄКО %s" % _число(A["buffer"]["atoms"]["cec"], 1))
        яке.append("органіка %s %%" % _число(A["organic_matter"]["atoms"]["om_pct"], 2))
        яке.append("зон відбору: %d" % a["zones"])
    else:
        яке.append("агрохімічного обстеження немає")
    # 2 · як воно працює
    як = []
    if поле["core_A"].get("index") is not None:
        як.append("індекс спостереженої продуктивності %s" % _число(поле["core_A"]["index"], 2))
        sb = поле["core_B"].get("stability_pct")
        if sb is not None:
            як.append("стабільність ±%s %%" % _число(sb, 0))
        як.append("%d сезонів" % поле["core_A"]["seasons"])
        р = (поле["core_B"].get("atoms") or {}).get("hard_year_reaction") or {}
        if р.get("value") is not None:
            як.append("у важкий рік %s%s %%" % ("+" if р["value"] >= 0 else "", _число(р["value"], 0)))
    else:
        як.append(поле["core_A"].get("status") or "історії замало")
    for a in h.get("affinity_line") or []:
        if a.get("status") in ("схильне", "несхильне") and a.get("delta_pct") is not None:
            як.append("%s: поле %s, %s%s %%" % (a["crop"].lower(), a["status"],
                                               "+" if a["delta_pct"] >= 0 else "−",
                                               _число(abs(a["delta_pct"]), 1)))
    # 3 · де його межі
    межі = []
    if ґрунт:
        a = A["acidity"]["atoms"]
        частка = a["area_share"].get("< 5,0", 0) or 0
        if частка >= 0.2:
            межі.append("кислотність на %s площі" % _відс(частка))
        for е, x in (A["limiting_elements"]["atoms"].get("elements") or {}).items():
            if x.get("class") == "низький":
                межі.append("%s низький на %s площі · %s"
                            % (ЕЛЕМЕНТ.get(е, е), _відс(x.get("area_below_threshold") or 0),
                               x.get("verdict") or "—"))
        межі.append("запас води 0–30 — %s · оцінка" % _число(A["buffer"]["atoms"]["awc"], 2))
    if B["protection"].get("score") is not None:
        for м, r in (B["protection"]["atoms"].get("runs") or {}).items():
            if (r.get("longest_run") or 0) >= (r.get("threshold") or 3):
                межі.append("%s %d сезони поспіль" % (м, r["longest_run"]))
    if not межі:
        межі.append("без агрохімії й журналу межі не видно")
    # 4 · що потребує уваги — поки з компаса як є; крок 5 замінить на дії
    увага = list(поле.get("first_steps") or []) or ["важелів поля з доказом немає"]
    # 5 · чого не знаємо
    не = []
    for с in профіль["signals"]:
        if с["state"] == "невідомо":
            п = ЩО_ПРИНЕСТИ.get(с["signal"])
            if п and п not in не:
                не.append(п)
    if B["protection"].get("score") is not None and any(
            п.get("дата_внесення_оцінена") for п in B["protection"]["atoms"].get("herbicide_carryover") or []):
        не.append("дати внесення ЗЗР — оцінені")
    return {"what": " · ".join(яке), "how": " · ".join(як), "limits": " · ".join(межі),
            "attention": " · ".join(увага), "unknown": " · ".join(не) or "—"}
# Усі поля реєстру: 22 з агрохімією і 111 без. Поле без агрохімії теж має
# картку — з ядрами, шапкою, радаром А «даних немає» і компасом з одним
# променем «обстежити». Ховати його означало б сказати, що його немає.
ПОЛЯ = None
БЛОКИ = ("radar_A", "radar_B", "compass")


def зібрати(поля=None):
    ff = json.load(io.open(СР.поточне().вихід / "field_factor.json", encoding="utf-8"))
    картка = {
        "method": ff["method"], "params_version": ff["params_version"],
        "data_snapshot": ff["data_snapshot"], "farm": ff["farm"],
        "reference": ff["reference"],
        "soil_reference": ff["soil_reference"],
        "journal_reference": ff["journal_reference"],
        "порядок": {
            "radar_A": ["buffer", "acidity", "limiting_elements",
                        "organic_matter", "zone_uniformity"],
            "radar_B": ["rotation", "nutrition", "protection", "tillage", "sowing"],
            "compass": ["rotation", "nutrition", "protection", "tillage", "sowing"]},
        "назви": {
            "buffer": "Запас води й ємність · оцінка 0–30", "acidity": "Кислотність",
            "limiting_elements": "Забезпеченість P·K·Mg·S",
            "organic_matter": "Органічна речовина",
            "zone_uniformity": "Однорідність зон",
            "rotation": "Сівозміна", "nutrition": "Живлення",
            "protection": "Захист", "tillage": "Обробіток ґрунту",
            "sowing": "Сівба"},
        "ядра": {
            "core_A": {"назва": "Індекс спостереженої продуктивності",
                       "підпис": "геометричне середнє відносного урожаю за сезонами; "
                                 "факт біографії поля, не оцінка його якості"},
            "core_B": {"назва": "Стабільність",
                       "підпис": "типове відхилення від власного рівня, ряд LOO"}},
        "горизонти": {"сезон": "цей сезон", "2–3 роки": "2–3 роки",
                      "5+ років": "5+ років"},
        "fields": {f: полегшити(п) for f, п in ff["fields"].items()
                   if (поля or ПОЛЯ) is None or f in (поля or ПОЛЯ)},
    }
    for п in картка["fields"].values():
        п["profile"] = _профіль(п)
        п["concentrate"] = _концентрат(п, п["profile"])
    return картка


def полегшити(поле):
    """Викидає з поля те, чого картка не показує.

    133 поля з повним `field_factor.json` дають 5,8 МБ — стільки екран важити
    не може. Викидаємо три речі, і жодна з них не про поле:
      · інструменти компаса з доказом 0 і без статусу — розгортання їх не
        показує взагалі («ознаки немає» — це не рядок для власника);
      · `weight_source` — літературні посилання на вагу, вони живуть у
        `params/priority_04.json`, а не в картці;
      · контрольні двійники `*_farm_row` — вони для СТОПу архітектора, не
        для екрана; у `field_factor.json` лишаються.
    """
    for вісь in поле["compass"].values():
        інструменти = вісь.get("atoms", {}).get("tools")
        if not інструменти:
            continue
        вісь["atoms"]["tools"] = [
            {к: v for к, v in і.items() if к != "weight_source"}
            for і in інструменти if і.get("priority") or і.get("status")]
    поле["header"].pop("affinity_farm_row", None)
    поле["core_B"].pop("stability_pct_farm_row", None)
    поле["core_B"]["atoms"].pop("hard_year_reaction_farm_row", None)
    return поле


def перевірити(картка):
    провали = []
    for fid, поле in картка["fields"].items():
        for блок in БЛОКИ:
            for вісь, в in поле[блок].items():
                якщо_нуль_без_статусу = (в.get("score") is None
                                         and not в.get("status"))
                if якщо_нуль_без_статусу:
                    провали.append("%s · %s · %s: порожньо без статусу"
                                   % (fid, блок, вісь))
                if not в.get("decision") or not в.get("limit"):
                    провали.append("%s · %s · %s: немає decision або limit"
                                   % (fid, блок, вісь))
        for ядро in ("core_A", "core_B"):
            я = поле[ядро]
            ключ = "index" if ядро == "core_A" else "stability_pct"
            if я.get(ключ) is None and not я.get("status"):
                провали.append("%s · %s: порожньо без статусу" % (fid, ядро))
            if not я.get("decision") or not я.get("limit"):
                провали.append("%s · %s: немає decision або limit" % (fid, ядро))
    return провали


def записати():
    """Зібрати картку, перевірити й покласти два шари у теку виходу.

    Повертає (картка, атлас, провали). Якщо провали є — нічого не пишеться:
    неповна картка гірша за її відсутність, бо виглядає як повна.
    """
    картка = зібрати()
    провали = перевірити(картка)
    if провали:
        return картка, None, провали
    вихід = СР.поточне().вихід
    вихід.mkdir(parents=True, exist_ok=True)
    # Компактно, без відступів: це машинні дані, які їдуть у розмітку, а
    # читабельна форма лишається у `field_factor.json`. Відступи на сотні
    # полів коштують понад мегабайт.
    io.open(вихід / "картка.json", "w", encoding="utf-8").write(
        json.dumps(картка, ensure_ascii=False, separators=(",", ":")))
    # Атлас показує картку лише під сторінкою поля з агрохімією: у нього
    # своїх два мегабайти, і порожні картки там ні до чого.
    лише_ґрунт = {f: п for f, п in картка["fields"].items()
                  if п["radar_A"]["buffer"]["score"] is not None}
    атлас = dict(картка, fields=лише_ґрунт)
    io.open(вихід / "картка_атлас.json", "w", encoding="utf-8").write(
        json.dumps(атлас, ensure_ascii=False, separators=(",", ":")))
    return картка, атлас, []
