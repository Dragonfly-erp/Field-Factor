"""Звірка чотирьох приватних прогонів checkpoint c07420e. Працює лише на читання.

Аргументи: приватна тека R13_механізми_20261205 і репозиторій, що містить
коміт. Стандартний вихід має лише агрегати й SHA. Повні файли лишаються на місці.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import subprocess


COMMIT = "c07420e4467fd2f3f14e16106ad0be7dc5f16c4c"
PROTOCOL = "перевірки/протокол_R13_вода_калій_20261205.md"
FACTORS = ("вода.фази_і_ґрунт", "живлення.K_ЄКО_історичний_контекст",
           "погода.календарна_експозиція", "вода.історичний_контраст_групи")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def canonical_hash(value):
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8"))


def files_under(directory):
    return {p.relative_to(directory).as_posix(): file_hash(p)
            for p in sorted(directory.rglob("*")) if p.is_file()}


def leaves(value, path=()):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from leaves(item, path + (key,))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from leaves(item, path + (index,))
    else:
        yield path, value


def book_values(directory):
    return {(p.name, path): value for p in directory.glob("*.json")
            for path, value in leaves(read(p)) if type(value) in (int, float)}


def verify_inputs(params, manifest):
    farm = Path(params["знімок"]) / params["господарство"]
    for key, expected in manifest["sha256"].items():
        if key.startswith("вхід:"):
            role, _, child = key[5:].partition("/")
            path = Path(params["входи"][role])
            if child:
                path = path / child
        else:
            path = farm / key
        check(file_hash(path) == expected, "Відбиток входу не збігся")
    check(len(manifest["sha256"]) == manifest["файлів"]
          and canonical_hash(manifest["sha256"]) == manifest["sha_знімка"], "Маніфест входів")
    return manifest["файлів"]


def compare_control(before, after, expected_keys):
    check(before.keys() == after.keys() and
          [key for key in before if before[key] != after[key]] == ["знімок"], "Змінено параметри крім шляху знімка")
    a, b = Path(before["знімок"]), Path(after["знімок"])
    am, bm = files_under(a), files_under(b)
    check(am.keys() == bm.keys(), "Змінено набір файлів")
    changed = [key for key in am if am[key] != bm[key]]
    check(len(changed) == 1 and changed[0].endswith(".json"), "Змінено більше одного входу")
    left, right = dict(leaves(read(a / changed[0]))), dict(leaves(read(b / changed[0])))
    check(left.keys() == right.keys(), "Змінено структуру входу")
    edits = {path for path in left if left[path] != right[path]}
    check(edits == {("роки", "2025", key) for key in expected_keys}, "Інший семантичний факт")
    if "посів" in expected_keys:
        from datetime import date
        for path in edits:
            check((date.fromisoformat(left[path]) - date.fromisoformat(right[path])).days == 20, "Зсув дати")
    return {"файлів": len(am), "змінених_файлів": 1, "змінені_листки": sorted("/".join(p) for p in edits)}


def verify(archive, repo):
    @lru_cache(maxsize=None)
    def blob(path):
        return subprocess.check_output(["git", "show", COMMIT + ":" + path], cwd=repo)

    labels = {"full": "Позитивне поле", "sowing": "Зміна сівби",
              "neutral": "Нейтральний контроль", "sparse": "Неповний контекст"}
    published = dict(re.findall(r"^\| ([^|]+?) \|[^\n]*?`([a-f0-9]{64})` \|$",
                                blob(PROTOCOL).decode("utf-8").replace("\r\n", "\n"), re.M))
    report = {"коміт": COMMIT, "прогони": {}, "контролі": {}}
    previous = read(archive / "звірка_остаточних_прогонів.json")
    projections, bases = {}, {}
    for case, label in labels.items():
        run = archive / (case + "_delivery")
        req = archive / (case + ".json")
        result = read(run / "результат.json")
        manifest = result["маніфест"]
        sha_result = file_hash(run / "результат.json")
        check(sha_result == published[label], "SHA результату відрізняється від опублікованого")
        check(result["статус_запуску"]["код_виходу"] == 0 and not result["падіння"], "Неповний запуск")
        check(file_hash(req) == manifest["параметри_sha256"], "Відбиток параметрів")
        for path, expected in manifest["код_ядра_sha256"].items():
            src = path if "/" in path else "app/core/аналітика_поля/" + path
            check(digest(blob(src)) == expected, "Код відрізняється від коміту")
        check(canonical_hash(manifest["код_ядра_sha256"]) == manifest["код_ядра"], "Відбиток модуля")
        field, = result["поля"].values()
        bases[case] = tuple(field["гроші_база"].get(key) for key in ("урожай", "площа", "ціна"))
        findings = read(run / "висновки.json")
        records = findings["факти"] + findings["висновки"]
        index = {record["id"]: record["revision"] for record in records}
        check(len(index) == len(records) and index == findings["індекс"], "Канонічний індекс")
        for record in records:
            for ref in record["залежності"]["факти"]:
                fid, rev = ref.split("@")
                check(index.get(fid) == rev, "Обірвана ревізія первинного факту")
        selected = {f["factor_id"]: f for f in field["фактори_поля"] if f["factor_id"] in FACTORS}
        handoff = {f["factor_id"]: f for f in field["канонічні_знання"]["записи"]}
        projections[case] = {}
        for key, factor in selected.items():
            check(index.get(factor["finding_id"]) == factor["revision"], "Ревізія чинника")
            projections[case][key] = (factor["revision"], handoff[key]["revision"])
        recorded = previous["прогони"][case]
        check(recorded["sha256"] == sha_result, "Архівна звірка посилається на інший результат")
        group = selected.get(FACTORS[3])
        group_ref = group["finding_id"] + "@" + group["revision"] if group else None
        check(group_ref == recorded["A18_відмова_ref"], "Архівна адреса A1.8")
        questions = field["релевантність_до_рішень"]["відкриті_питання"]
        check(sum(q.get("factor_id") == FACTORS[3] for q in questions) == recorded["A18_відкриті_питання"],
              "Архівна кількість відкритих питань A1.8")
        passport = run / field["паспорт"]["паспорт_md"]
        check(len(field["комплексний_паспорт"]["розділи"]) == 11 and passport.stat().st_size > 0, "Паспорт")
        row = {"результат_sha256": sha_result, "паспорт_sha256": file_hash(passport),
               "висновки_sha256": file_hash(run / "висновки.json"),
               "конфігурація_sha256": file_hash(req), "ефективні_параметри_sha256": file_hash(run / "параметри.json"),
               "файлів_коду": len(manifest["код_ядра_sha256"]), "код_sha256": manifest["код_ядра"],
               "перевірених_входів": verify_inputs({**read(run / "параметри.json"), "знімок": read(req)["знімок"]},
                                                    manifest["знімок"]),
               "знімок_sha256": manifest["знімок"]["sha_знімка"], "адресних_записів": len(index),
               "використаний_після_відсічки_sha256": canonical_hash(files_under(run / "знімок_сезону"))}
        # Окремо від вузького маніфесту ядра: усі файли поданого на вхід знімка,
        # у тому числі щоденна погода та історії решти полів когорти.
        all_files = files_under(Path(read(req)["знімок"]))
        row.update(файлів_повного_входу=len(all_files), повний_вхід_sha256=canonical_hash(all_files))
        if case in ("full", "sparse"):
            prev = archive.parent / ("R13_HARVEST_ZN_" + case + "_20261205") / "дані/книги"
            old, new = book_values(prev), book_values(run / "дані/книги")
            check(old and new == old, "Зміна числового виходу книги")
            row["листків_книги"] = len(old)
        report["прогони"][case] = row
    check(all(type(x) in (int, float) and x > 0 for x in bases["full"]), "Відсутня база врожаю, площі або ціни")
    check(bases["full"] == bases["sowing"] == bases["neutral"], "Різна база врожаю, площі або ціни")
    report["сталі_врожай_площа_ціна"] = True
    check(projections["full"] == projections["neutral"], "Нейтральний контроль змінив ревізію")
    check(projections["full"][FACTORS[0]] != projections["sowing"][FACTORS[0]], "Водний відгук відсутній")
    for key in FACTORS[1:]:
        check(projections["full"][key] == projections["sowing"][key], "Змінилася стороння ревізія")
    for case, keys in [("sowing", ("посів", "дата_посіву_у_джерелі")), ("neutral", ("гібрид",))]:
        report["контролі"][case] = compare_control(read(archive / "full.json"), read(archive / (case + ".json")), keys)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("repo", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, args.repo), ensure_ascii=False, indent=2))
