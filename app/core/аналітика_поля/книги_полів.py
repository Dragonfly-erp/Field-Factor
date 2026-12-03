# -*- coding: utf-8 -*-
"""Книга SWAT (програмою, лише читання) для всіх полів П8 — основа й сценарії урожайності; кеш у дані/книги/<поле>.json.

Культури-сценарії для полів можуть обчислюватися паралельно. Кеш лише пришвидшує збирання: реєстр читає книгу
звідси, а `рушій.книга` лишається тим самим розрахунком.
Запуск: runtime/python.exe -X utf8 -B книги_полів.py [поле …]   (без полів — усі з параметрів прогону)
"""
import json, multiprocessing as mp, pathlib, sys, time

ТУТ = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ))
import середовище as С
ДАНІ = С.ДАНІ
КЕШ = ДАНІ / "книги"


def одне(поле):
    sys.path.insert(0, str(ТУТ))
    import рушій as Р
    t = time.time()
    try:
        кн = Р.книга(поле)
        сц = Р.сценарії(поле, кн)
        (КЕШ / f"{поле}.json").write_text(json.dumps({"книга": кн, "сценарії": сц}, ensure_ascii=False), "utf8")
        return поле, round(time.time() - t), None
    except Exception as e:   # падіння поля записується, решта рахується
        import traceback
        return поле, round(time.time() - t), traceback.format_exc()


def прочитати(поле):
    x = json.loads((КЕШ / f"{поле}.json").read_text("utf8"))
    return x["книга"], x["сценарії"]


if __name__ == "__main__":
    КЕШ.mkdir(parents=True, exist_ok=True)
    поля = sys.argv[1:] or С.поля()
    with mp.Pool(10) as пул:
        for поле, с, помилка in пул.imap_unordered(одне, поля):
            print(поле, с, "с", "ПОМИЛКА\n" + помилка if помилка else "ок", flush=True)
