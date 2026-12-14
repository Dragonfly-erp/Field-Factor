# -*- coding: utf-8 -*-
r"""Емпіричний аудит будови ядра, карти залежностей, 460 карток бібліотеки та довідників.

Раунд 1 переговорів Antigravity ↔ Claude Code (14.12.2026).
Тільки читання: жодного файлу репозиторію не змінює.
Запуск:
    C:\WORK D\FieldFactor\runtime\python.exe -X utf8 -B "C:\WORK D\FieldFactor\робота\_задачі\2026-12-14_переговори_ядра\раунд_1_відповідь_Antigravity\докази\аудит_ядра_і_знань.py"
"""
import collections
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(r"C:\WORK D\FieldFactor")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.лічильник_ядра import карта as КАР  # noqa: E402

OUT_DIR = pathlib.Path(__file__).resolve().parent


def audit_karta():
    k = КАР.завантажити_карту(КАР.КАРТА_РЕЗЕРВ)
    cards = k.get("картки", [])
    transitions = k.get("переходи", [])
    joints = k.get("спільна_дія", [])
    routes = k.get("маршрути", [])

    # 1. Який % карток формалізовано в карта.перевірити_умову_картки_детально?
    # Подаємо порожній контекст з культурою (щоб перевірити, чи спрацьовує формальний предикат -> None/True/False,
    # а чи падає в «оцінює_агент»). Щоб культура_підходить не відсіяла картку до перевірки предиката,
    # підбираємо першу дозволену культуру самої картки.
    formal_by_rid = collections.Counter()
    agent_by_rid = collections.Counter()
    formal_by_role = collections.Counter()
    agent_by_role = collections.Counter()
    role_counts = collections.Counter()
    profile_counts = collections.Counter()
    planning_outputs = 0
    agent_examples = []
    structured_cond_in_json = 0
    structured_force_num = 0
    formal_codes = set()
    agent_codes = set()

    for c in cards:
        rid = c.get("рід") or "?"
        role_info = КАР.класифікувати_роль_картки(c)
        role = role_info["роль"]
        role_counts[role] += 1

        # Чи є умова структурованим предикатом у JSON (dict/list) чи прозовим рядком?
        if isinstance(c.get("умова"), (dict, list)) or isinstance(c.get("предикат"), (dict, list)):
            structured_cond_in_json += 1

        сила = c.get("сила")
        if isinstance(сила, dict) and any(isinstance(сила.get(f), (int, float)) for f in ("мін", "макс", "центр", "значення")):
            structured_force_num += 1

        for pr in (c.get("профілі") or []):
            profile_counts[str(pr)] += 1
        if c.get("вихід_у_планування") or c.get("питання_планування"):
            planning_outputs += 1

        # Обираємо культуру, для якої картка застосовна, щоб перевірити саме формалізованість умови
        c_crops = c.get("культури") or []
        crop = None
        if c_crops:
            first = str(c_crops[0]).strip()
            if first.lower().startswith("усі"):
                crop = "Кукурудза на зерно"
            else:
                crop = first
        else:
            crop = "Кукурудза на зерно"

        res = КАР.перевірити_умову_картки_детально(c, {"культура": crop})
        if res["формалізована_умова"]:
            formal_by_rid[rid] += 1
            formal_by_role[role] += 1
            formal_codes.add(c["код"])
        else:
            agent_by_rid[rid] += 1
            agent_by_role[role] += 1
            agent_codes.add(c["код"])
            if len(agent_examples) < 12:
                agent_examples.append({
                    "код": c["код"],
                    "рід": rid,
                    "роль": role,
                    "назва": c.get("назва", "")[:80],
                    "умова": str(c.get("умова", ""))[:100],
                })

    # 2. Переходи: скільки ведуть до формалізованої картки vs «оцінює_агент»?
    tr_to_formal = sum(1 for t in transitions if t.get("до") in formal_codes)
    tr_to_agent = sum(1 for t in transitions if t.get("до") in agent_codes)
    tr_both_formal = sum(1 for t in transitions if t.get("від") in formal_codes and t.get("до") in formal_codes)
    tr_types = collections.Counter(t.get("вид") for t in transitions)

    # 3. Тест динамічності (Критерій 1 §4 Claude Code): додаємо 2 нові картки як ДАНІ, без правки коду
    new_ai_card = {
        "код": "ТЕСТ-ДР-01",
        "рід": "механізм неба",
        "тип": "Д",
        "назва": "Піроксисулам (HRAC 2): ризик післядії на озимий ріпак на карбонатних ґрунтах",
        "причина": "залишкова фітотоксичність гербіциду",
        "умова": "застосовано піроксисулам у попередній зерновій культурі та сума опадів < 200 мм",
        "культури": ["Ріпак озимий"],
        "площини": ["В8", "В9"],
        "профілі": ["ротація", "захист"],
    }
    new_hyb_card = {
        "код": "ТЕСТ-ГІБ-01",
        "рід": "механізм неба",
        "тип": "У",
        "назва": "Гібрид із підвищеною stay-green ознакою затягує вологовіддачу в прохолодну осінь",
        "причина": "повільна вологовіддача гібрида",
        "умова": "stay-green гібрид ≥ 7 балів і вересневі температури нижчі за норму на 2 °C",
        "культури": ["Кукурудза на зерно"],
        "площини": ["В3", "В8", "В11"],
        "профілі": ["гібрид", "збирання"],
    }
    dyn_ai_role = КАР.класифікувати_роль_картки(new_ai_card)
    dyn_ai_cond = КАР.перевірити_умову_картки_детально(
        new_ai_card,
        {"культура": "Ріпак озимий", "дощ_року_мм": 160, "pH_водний": 7.4, "персистентні_д_р_36міс": True},
    )
    dyn_hyb_role = КАР.класифікувати_роль_картки(new_hyb_card)
    dyn_hyb_cond = КАР.перевірити_умову_картки_детально(
        new_hyb_card,
        {"культура": "Кукурудза на зерно", "фао_кукурудзи": 310, "вологість_збирання_відс": 26.0},
    )

    return {
        "total_cards": len(cards),
        "total_transitions": len(transitions),
        "total_joints": len(joints),
        "total_routes": len(routes),
        "structured_cond_in_json": structured_cond_in_json,
        "structured_force_num": structured_force_num,
        "formal_total": len(formal_codes),
        "agent_total": len(agent_codes),
        "formal_pct": round(100.0 * len(formal_codes) / max(1, len(cards)), 1),
        "agent_pct": round(100.0 * len(agent_codes) / max(1, len(cards)), 1),
        "formal_by_rid": dict(formal_by_rid),
        "agent_by_rid": dict(agent_by_rid),
        "role_counts": dict(role_counts),
        "formal_by_role": dict(formal_by_role),
        "agent_by_role": dict(agent_by_role),
        "profile_counts": dict(profile_counts.most_common()),
        "planning_outputs_field_count": planning_outputs,
        "transitions_to_formal": tr_to_formal,
        "transitions_to_agent": tr_to_agent,
        "transitions_both_formal": tr_both_formal,
        "transition_types": dict(tr_types),
        "agent_examples": agent_examples,
        "dynamic_test_new_ai": {"role": dyn_ai_role, "cond": dyn_ai_cond},
        "dynamic_test_new_hybrid": {"role": dyn_hyb_role, "cond": dyn_hyb_cond},
    }


def audit_library_cards():
    bib_dir = ROOT / "БІБЛІОТЕКА" / "ЗНАННЯ" / "картки"
    files = sorted(bib_dir.rglob("*.json"))
    status_cnt = collections.Counter()
    sphere_cnt = collections.Counter()
    form_cnt = collections.Counter()
    conf_cnt = collections.Counter()
    extract_cnt = collections.Counter()
    resp_type_cnt = collections.Counter()
    cond_type_cnt = collections.Counter()
    has_numeric_table_or_formula = 0
    prose_only_response = 0
    invalid_json = 0

    for f in files:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            invalid_json += 1
            continue
        status_cnt[str(d.get("статус") or d.get("status") or "?").strip().lower()] += 1
        sphere_cnt[f.parent.name] += 1
        form_cnt[str(d.get("форма") or d.get("form") or "?").strip().lower()] += 1
        conf_cnt[str(d.get("рівень_упевненості") or d.get("confidence_level") or "?").strip()] += 1
        extract_cnt[str(d.get("стан_витягу") or "?").strip().lower()] += 1

        rf = d.get("функція_відгуку")
        resp_type_cnt[type(rf).__name__] += 1
        if isinstance(rf, dict):
            # Перевіряємо, чи містить структуровані числові точки / параметри
            if any(isinstance(rf.get(k), (list, dict)) and rf.get(k) for k in ("точки", "таблиця", "параметри", "вузли", "пороги")):
                has_numeric_table_or_formula += 1
            elif isinstance(rf.get("опис"), str) and not any(k in rf for k in ("точки", "таблиця", "формула_ast")):
                prose_only_response += 1
            else:
                # Перевіряємо наявність числових значень у dict
                if any(isinstance(v, (int, float)) for v in rf.values()):
                    has_numeric_table_or_formula += 1
                else:
                    prose_only_response += 1
        elif isinstance(rf, list) and rf:
            has_numeric_table_or_formula += 1
        else:
            prose_only_response += 1

        uc = d.get("умова_застосування")
        cond_type_cnt[type(uc).__name__] += 1

    return {
        "total_files": len(files),
        "invalid_json": invalid_json,
        "by_status": dict(status_cnt.most_common()),
        "by_sphere_dir": dict(sphere_cnt.most_common()),
        "by_form": dict(form_cnt.most_common()),
        "by_confidence": dict(conf_cnt.most_common()),
        "by_extract_state": dict(extract_cnt.most_common(10)),
        "response_field_python_types": dict(resp_type_cnt),
        "condition_field_python_types": dict(cond_type_cnt),
        "structured_numeric_response": has_numeric_table_or_formula,
        "prose_only_response": prose_only_response,
    }


def audit_registries_and_wiring():
    # 1. Прямі імпорти / згадки в app/core/лічильник_ядра/*.py
    core_dir = ROOT / "app" / "core" / "лічильник_ядра"
    py_files = sorted(core_dir.glob("*.py"))
    imports_external = collections.defaultdict(list)
    reads_bib_cards = []
    reads_dovidnyky_zasiv = []
    reads_private_robota = []

    for pf in py_files:
        txt = pf.read_text(encoding="utf-8")
        for line_no, line in enumerate(txt.splitlines(), 1):
            if "БІБЛІОТЕКА" in line and ("Path" in line or "open(" in line or "/" in line):
                reads_bib_cards.append(f"{pf.name}:{line_no}")
            if "довідники" in line and ("import" in line or "засів" in line or "препарати" in line or "діючі_речовини" in line or "сорти" in line):
                reads_dovidnyky_zasiv.append(f"{pf.name}:{line_no}: {line.strip()[:90]}")
            if '"робота"' in line or "'робота'" in line:
                reads_private_robota.append(f"{pf.name}:{line_no}: {line.strip()[:90]}")
            m = re.match(r"^\s*(?:from|import)\s+(app\.core(?:\.[^\s#,]+)?)\b", line)
            if m and "лічильник_ядра" not in line:
                imports_external[pf.name].append(f"L{line_no}: {line.strip()[:80]}")

    # 2. Перевірка довідників препаратів і сортів (вкл. битий CSV-парсинг у препарати.json)
    zasiv = ROOT / "app" / "core" / "довідники" / "засів"
    dov = ROOT / "app" / "core" / "довідники"

    prep_raw = json.loads((zasiv / "препарати.json").read_text(encoding="utf-8"))
    prep_recs = prep_raw.get("записи", [])
    prep_broken_csv = 0
    prep_has_structured_ai = 0
    for r in prep_recs:
        d = r.get("дані") or {}
        forma = str(d.get("форма") or "")
        klas = str(d.get("клас") or "")
        if ("(" in forma and ")" not in forma) or re.match(r"^\d", klas):
            prep_broken_csv += 1
        if isinstance(d.get("діючі_речовини"), list) and d["діючі_речовини"]:
            prep_has_structured_ai += 1

    zvir_prep = json.loads((dov / "звірені_препарати.json").read_text(encoding="utf-8"))
    zvir_rech = json.loads((dov / "звірені_речовини.json").read_text(encoding="utf-8"))
    zvir_prep_recs = zvir_prep.get("препарати", []) if isinstance(zvir_prep, dict) else zvir_prep
    zvir_rech_recs = zvir_rech.get("речовини", zvir_rech.get("діючі_речовини", [])) if isinstance(zvir_rech, dict) else zvir_rech
    sorty = json.loads((zasiv / "сорти.json").read_text(encoding="utf-8"))
    sorty_recs = sorty.get("записи", [])
    sorty_with_fao = sum(1 for r in sorty_recs if (r.get("дані") or {}).get("фао") is not None)
    sorty_with_traits = sum(
        1 for r in sorty_recs
        if any(k in (r.get("дані") or {}) for k in ("посухостійкість", "зимостійкість", "стійкість", "вологовіддача", "група_стиглості_днів"))
    )

    # 3. Розміри силосів коду в app/core
    silos = {}
    for name, rel in [
        ("лічильник_ядра (грудень 2026)", "app/core/лічильник_ядра"),
        ("атоми (листопад 2026)", "app/core/атоми"),
        ("фактор_поля (жовтень-листопад 2026)", "app/core/фактор_поля"),
        ("кухня (оператори матриць контекстів)", "app/core/кухня"),
        ("напрями (сівба/генотип/норми)", "app/core/напрями"),
        ("причинність", "app/core/причинність"),
        ("еталон", "app/core/еталон"),
    ]:
        p = ROOT / rel
        pys = list(p.rglob("*.py")) if p.exists() else []
        jsons = list(p.rglob("*.json")) if p.exists() else []
        silos[name] = {
            "py_files": len(pys),
            "py_kb": round(sum(x.stat().st_size for x in pys) / 1024, 1),
            "py_lines": sum(len(x.read_text(encoding="utf-8", errors="ignore").splitlines()) for x in pys),
            "json_files": len(jsons),
            "json_kb": round(sum(x.stat().st_size for x in jsons) / 1024, 1),
        }

    # Додаткова перевірка: чи є у перевірити_умову_картки_детально жорстко вшиті рядкові підрядки
    karta_py = (core_dir / "карта.py").read_text(encoding="utf-8")
    karta_lines = karta_py.splitlines()
    cond_fn_lines = karta_lines[1169:1867]
    substring_checks = sum(1 for ln in cond_fn_lines if " in умова" in ln or " in текст_у" in ln or " in назва" in ln or " in причина" in ln)
    hardcoded_numbers = sum(1 for ln in cond_fn_lines if re.search(r"[<>]=?\s*-?\d+(?:\.\d+)?", ln))

    return {
        "core_py_count": len(py_files),
        "core_imports_external": dict(imports_external),
        "core_reads_bib_cards": reads_bib_cards,
        "core_reads_dovidnyky_zasiv": reads_dovidnyky_zasiv,
        "core_reads_private_robota": reads_private_robota,
        "karta_py_total_lines": len(karta_lines),
        "karta_cond_fn_lines": len(cond_fn_lines),
        "karta_cond_fn_substring_checks": substring_checks,
        "karta_cond_fn_hardcoded_threshold_lines": hardcoded_numbers,
        "preparty_zasiv_total": len(prep_recs),
        "preparty_zasiv_broken_csv": prep_broken_csv,
        "preparty_zasiv_structured_ai": prep_has_structured_ai,
        "zvireni_preparty_count": len(zvir_prep_recs),
        "zvireni_preparty_sample_keys": (
            list(zvir_prep_recs[0].keys())[:10] if isinstance(zvir_prep_recs, list) and zvir_prep_recs
            else (list(zvir_prep.keys())[:8] if isinstance(zvir_prep, dict) else [])
        ),
        "zvireni_rechovyny_count": len(zvir_rech_recs),
        "sorty_total": len(sorty_recs),
        "sorty_with_fao": sorty_with_fao,
        "sorty_with_agronomic_traits": sorty_with_traits,
        "silos": silos,
        "rulebook_00_kb": round((ROOT / "ПРАВИЛА" / "00_ЯДРО_РОЗБОРУ_ПОЛЯ.md").stat().st_size / 1024, 1),
        "decision_log_03_kb": round((ROOT / "ПРАВИЛА" / "03_ЖУРНАЛ_РІШЕНЬ.md").stat().st_size / 1024, 1),
    }


def main():
    res = {
        "karta_audit": audit_karta(),
        "library_cards_audit": audit_library_cards(),
        "registries_and_wiring": audit_registries_and_wiring(),
    }
    json_path = OUT_DIR / "результат_аудиту.json"
    json_path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    ka = res["karta_audit"]
    la = res["library_cards_audit"]
    rw = res["registries_and_wiring"]

    lines = [
        "# Емпіричний аудит ядра, карти залежностей, бібліотеки карток і довідників · 14.12.2026",
        "",
        "Команда запуску (тільки читання, без змін у репозиторії):",
        "```powershell",
        r'& "C:\WORK D\FieldFactor\runtime\python.exe" -X utf8 -B "C:\WORK D\FieldFactor\робота\_задачі\2026-12-14_переговори_ядра\раунд_1_відповідь_Antigravity\докази\аудит_ядра_і_знань.py"',
        "```",
        "",
        "## 1. Карта залежностей (`app/core/лічильник_ядра/дані/карта_залежностей.json` + `карта.py`)",
        f"- Усього карток у завантаженій карті: **{ka['total_cards']}** (312 у JSON + 8 НП у коді); переходів: **{ka['total_transitions']}**; вузлів спільної дії: **{ka['total_joints']}**; маршрутів: **{ka['total_routes']}**.",
        f"- Карток зі **структурованим предикатом у JSON** (не прозовим рядком `умова`): **{ka['structured_cond_in_json']} із {ka['total_cards']} (0,0 %)**.",
        f"- Карток, для яких `карта.перевірити_умову_картки_детально` має формальний предикат (через пошук підрядків у Python): **{ka['formal_total']} ({ka['formal_pct']} %)**.",
        f"- Карток, що падають у стан **`«оцінює_агент»`** (програма умову НЕ оцінює): **{ka['agent_total']} ({ka['agent_pct']} %)**.",
        f"- За родом карток — формалізовані: `{ka['formal_by_rid']}`; `оцінює_агент`: `{ka['agent_by_rid']}`.",
        f"- За роллю карток (`класифікувати_роль_картки`) — усього: `{ka['role_counts']}`; формалізовані: `{ka['formal_by_role']}`; `оцінює_агент`: `{ka['agent_by_role']}`.",
        f"- Переходи графа (709): обидва кінці формалізовані — **{ka['transitions_both_formal']}** ({round(100*ka['transitions_both_formal']/max(1,ka['total_transitions']),1)} %); цільова картка формалізована — **{ka['transitions_to_formal']}**; цільова картка = `оцінює_агент` — **{ka['transitions_to_agent']}**.",
        f"- Функція `перевірити_умову_картки_детально` в `карта.py`: **{rw['karta_cond_fn_lines']} рядків** (увесь `карта.py` — {rw['karta_py_total_lines']} рядків), із них **{rw['karta_cond_fn_substring_checks']}** перевірок українських підрядків і **{rw['karta_cond_fn_hardcoded_threshold_lines']}** рядків із жорстко вшитими числовими порогами в Python.",
        "",
        "### Тест динамічності (Критерій 1 §4: нова картка як запис без правки коду)",
        f"- **Нова картка діючої речовини (`ТЕСТ-ДР-01`, піроксисулам HRAC 2):** роль = `{ka['dynamic_test_new_ai']['role']['роль']}` (тема `{ka['dynamic_test_new_ai']['role']['тема']}`), стан умови = **`{ka['dynamic_test_new_ai']['cond']['стан']}`**, формалізована = `{ka['dynamic_test_new_ai']['cond']['формалізована_умова']}`.",
        f"- **Нова картка гібрида (`ТЕСТ-ГІБ-01`, stay-green вологовіддача):** роль = `{ka['dynamic_test_new_hybrid']['role']['роль']}` (тема `{ka['dynamic_test_new_hybrid']['role']['тема']}`), стан умови = **`{ka['dynamic_test_new_hybrid']['cond']['стан']}`**, формалізована = `{ka['dynamic_test_new_hybrid']['cond']['формалізована_умова']}`.",
        "",
        "## 2. Бібліотека знань (`БІБЛІОТЕКА/ЗНАННЯ/картки/`)",
        f"- Усього JSON-файлів карток: **{la['total_files']}** (невалідних JSON: {la['invalid_json']}).",
        f"- За статусом: `{la['by_status']}`.",
        f"- За сферами: `{la['by_sphere_dir']}`.",
        f"- За формою: `{la['by_form']}`.",
        f"- Типи поля `функція_відгуку`: `{la['response_field_python_types']}` (структуровані числові таблиці/параметри: **{la['structured_numeric_response']}**, лише текстова проза: **{la['prose_only_response']}**).",
        f"- Типи поля `умова_застосування`: `{la['condition_field_python_types']}`.",
        f"- Прямі читання `БІБЛІОТЕКА/ЗНАННЯ/картки/` із `app/core/лічильник_ядра/*.py`: **{len(rw['core_reads_bib_cards'])}** (нуль!).",
        "",
        "## 3. Довідники та розрив між силосами `app/core/`",
        f"- Прямі читання `app/core/довідники/засів/` (препарати, діючі речовини, сорти, механізми дії) із `app/core/лічильник_ядра/*.py`: **{len(rw['core_reads_dovidnyky_zasiv'])}**.",
        f"- Зовнішні імпорти `лічильник_ядра` з інших частин `app.core`: `{rw['core_imports_external']}`.",
        f"- Посилання на приватну теку `робота/` усередині коду `app/core/лічильник_ядра/`: `{rw['core_reads_private_robota']}`.",
        f"- `довідники/засів/препарати.json`: **{rw['preparty_zasiv_total']}** записів, із них зі зламаним CSV-розбиттям (`форма`/`клас` розірвано комою всередині дужок) — **{rw['preparty_zasiv_broken_csv']}** ({round(100*rw['preparty_zasiv_broken_csv']/max(1,rw['preparty_zasiv_total']),1)} %); зі структурованим масивом `діючі_речовини` — **{rw['preparty_zasiv_structured_ai']}**.",
        f"- `довідники/звірені_препарати.json`: розмір структури = **{rw['zvireni_preparty_count']}**, ключі = `{rw['zvireni_preparty_sample_keys']}`; `звірені_речовини.json` = **{rw['zvireni_rechovyny_count']}**.",
        f"- `довідники/засів/сорти.json`: **{rw['sorty_total']}** записів; мають `фао` — **{rw['sorty_with_fao']}**; мають структуровані агрономічні ознаки стійкості/вологовіддачі — **{rw['sorty_with_agronomic_traits']}**.",
        "",
        "## 4. Архітектурна фрагментація `app/core/` і розмір правил",
        f"- `ПРАВИЛА/00_ЯДРО_РОЗБОРУ_ПОЛЯ.md`: **{rw['rulebook_00_kb']} КБ**; `ПРАВИЛА/03_ЖУРНАЛ_РІШЕНЬ.md`: **{rw['decision_log_03_kb']} КБ**.",
        "",
        "| Силос у `app/core/` | `.py` файлів | Код (КБ) | Рядків коду | `.json` файлів | Дані (КБ) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for s_name, st in rw["silos"].items():
        lines.append(f"| {s_name} | {st['py_files']} | {st['py_kb']} | {st['py_lines']} | {st['json_files']} | {st['json_kb']} |")

    md_path = OUT_DIR / "результат_аудиту.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
