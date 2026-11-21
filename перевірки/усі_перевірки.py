# -*- coding: utf-8 -*-
"""Усі перевірки FieldFactor одним запуском (план гігієни 2, 21.11.2026).

Один запуск перед «перевірено» і перед відправкою на GitHub. Друкує перелік охоплення:
що запущено, що пройшло, що пропущено і чого ця команда НЕ перевіряє.

Що запускає:
  1. Програма — усі модулі з тестами в tests/ і перевірки/ (той самий перелік, що
     setup/run_tests.py --all), паралельно, кожен в окремому процесі.
  2. Запобіжник — tests/check_guard.py (на пробному сховищі).
  3. Дослідне ядро — робота/_дослідне_ядро/перевірки_інтеграції.py (з переходами й 47 КВ).
  4. Книга SWAT Власника — робота/_дослідне_ядро/перевірки_живлення.py (вапно, Zn, пороги).
  5. Сторожі відправки — дані_в_git.py, база_прийом.py, журнал_база.py (як у гачку pre-push).

Чого НЕ перевіряє: Node- і браузерні перевірки екранів (tests/*.js — GitHub Actions),
прогнозну придатність і користь порад, агрономічний зміст. Зелене тут — це «перевірено»
виконавцем, а не «прийнято» (правило 1).

Запуск (з кореня проєкту):
    runtime/python.exe -X utf8 -B перевірки/усі_перевірки.py [--швидко] [--потоків N]
  --швидко — без повного набору тестів програми (лише технічні регресії setup/run_tests.py).
Звіт: робота/_стан/усі_перевірки_<дата_час>.json (приватний, не в Git).
Код виходу: 0 — немає падінь (пропуски дозволені, але названі); 1 — є падіння або не запущено обов'язкове.
"""
import argparse
import concurrent.futures
import datetime
import json
import os
import subprocess
import sys
import time
from pathlib import Path

КОРІНЬ = Path(__file__).resolve().parent.parent
PY = sys.executable
ЯДРО = КОРІНЬ / "робота" / "_дослідне_ядро"
ПРЕФІКС = "FIELDFACTOR_TEST_RESULT="
БЕЗ_ВІКНА = getattr(subprocess, "CREATE_NO_WINDOW", 0)

sys.path.insert(0, str(КОРІНЬ / "setup"))
import run_tests  # noqa: E402  — той самий пошук модулів, що й у setup/run_tests.py


def середовище():
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    env.setdefault("FF_PRIVATE_ROOT", str(КОРІНЬ / "робота"))
    # «python» у гачках і дочірніх скриптах — справжній, а не заглушка Windows
    env["PATH"] = str(Path(PY).parent) + os.pathsep + env.get("PATH", "")
    return env


def запустити(команда, тайм_аут=900, cwd=КОРІНЬ):
    поч = time.time()
    try:
        р = subprocess.run(команда, cwd=cwd, env=середовище(), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=тайм_аут, creationflags=БЕЗ_ВІКНА)
        return р.returncode, р.stdout + р.stderr, round(time.time() - поч, 1)
    except subprocess.TimeoutExpired:
        return None, f"перевищено {тайм_аут} с", round(time.time() - поч, 1)


def модуль_програми(назва):
    код, вивід, сек = запустити([PY, "-X", "utf8", "-B", str(КОРІНЬ / "setup" / "run_tests.py"), "--child", назва], 600)
    рядки = [л[len(ПРЕФІКС):] for л in вивід.splitlines() if л.startswith(ПРЕФІКС)]
    ряд = json.loads(рядки[-1]) if рядки else {"file": назва, "tests": 0, "failures": 0, "errors": 1, "skipped": 0}
    ряд["код"] = код
    ряд["впав"] = код is None or ряд["failures"] > 0 or ряд["errors"] > 0 or ряд["tests"] == 0 or (код != 0 and not ряд["skipped"])
    ряд["сек"] = сек
    if ряд["впав"]:
        ряд["хвіст"] = вивід[-3000:]
    return ряд


def програма(швидко, потоків):
    назви = run_tests.DEFAULT if швидко else run_tests.discover()
    поч = time.time()
    with concurrent.futures.ThreadPoolExecutor(потоків) as пул:
        ряди = list(пул.map(модуль_програми, назви))
    # Модуль, що впав під паралельним навантаженням, проганяється ще раз сам; якщо пройшов — він «нестійкий»,
    # і це називається окремо, а не ховається.
    нестійкі = []
    for н, р in enumerate(ряди):
        if р["впав"]:
            повтор = модуль_програми(р["file"])
            if not повтор["впав"]:
                нестійкі.append(р["file"])
                ряди[н] = повтор
    впали = [р for р in ряди if р["впав"]]
    пропуски = [р for р in ряди if р.get("skipped")]
    return {
        "назва": "Програма" + (" (лише технічні регресії)" if швидко else " (усі модулі з тестами)"),
        "стан": "впало" if впали else ("пропуски" if пропуски else "пройшло"),
        "підсумок": f"{sum(р['tests'] for р in ряди)} тестів у {len(ряди)} модулях; падінь {sum(р['failures'] for р in ряди)}, "
                    f"помилок {sum(р['errors'] for р in ряди)}, пропущено {sum(р['skipped'] for р in ряди)} "
                    f"(у {len(пропуски)} модулях)" + (f"; впали лише паралельно й пройшли повторно: {', '.join(нестійкі)}" if нестійкі else ""),
        "сек": round(time.time() - поч, 1),
        "впали": [{"file": р["file"], "хвіст": р.get("хвіст", "")} for р in впали],
        "пропуски": [р["file"] for р in пропуски],
        "нестійкі": нестійкі,
    }


def окрема(назва, команда, cwd=КОРІНЬ, нема_входу=None):
    if нема_входу and not нема_входу.exists():
        return {"назва": назва, "стан": "не запущено", "підсумок": f"немає входу: {нема_входу}", "сек": 0}
    код, вивід, сек = запустити(команда, cwd=cwd)
    рядки = [л.strip() for л in вивід.strip().splitlines() if л.strip()]
    ключ = ("відхилень", "розбіжностей", "не так", "червоних", "PASS", "FAIL", "знайдено", "повторів")
    хвіст = [л for л in рядки if any(к in л for к in ключ) and "Warning" not in л][:3] or рядки[-3:]
    return {"назва": назва, "стан": "пройшло" if код == 0 else "впало",
            "підсумок": " | ".join(хвіст)[-400:], "сек": сек, **({"хвіст": вивід[-3000:]} if код != 0 else {})}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    п = argparse.ArgumentParser(description="Усі перевірки FieldFactor одним запуском")
    п.add_argument("--швидко", action="store_true")
    п.add_argument("--потоків", type=int, default=max(2, (os.cpu_count() or 4) - 1))
    а = п.parse_args()
    поч = time.time()
    книга = Path(r"C:/WORK D/99_Особисте/Золота нива/04_Агрохімія_3_відбір/Золота Нива SWAT.xlsm")
    з = lambda скрипт, *арг: [PY, "-X", "utf8", "-B", str(скрипт), *арг]  # noqa: E731
    with concurrent.futures.ThreadPoolExecutor(4) as пул:
        інші = [
            пул.submit(окрема, "Запобіжник", з(КОРІНЬ / "tests" / "check_guard.py", "--лише-зле")),
            пул.submit(окрема, "Дослідне ядро (інтеграція, переходи, 47 КВ)", з(ЯДРО / "перевірки_інтеграції.py"),
                       нема_входу=ЯДРО / "перевірки_інтеграції.py"),
            пул.submit(окрема, "Книга SWAT Власника (живлення)", з(ЯДРО / "перевірки_живлення.py"), нема_входу=книга),
            пул.submit(окрема, "Сторожа: дані господарств не в Git", з(КОРІНЬ / "перевірки" / "дані_в_git.py")),
            пул.submit(окрема, "Сторожа: квитанції прийому бази", з(КОРІНЬ / "перевірки" / "база_прийом.py")),
            пул.submit(окрема, "Сторожа: журнал рішень = база", з(КОРІНЬ / "перевірки" / "журнал_база.py")),
        ]
        прог = програма(а.швидко, а.потоків)
        частини = [прог] + [ф.result() for ф in інші]
    не_охоплено = [
        "Node- і браузерні перевірки екранів (tests/*.js) — запускає GitHub Actions після відправки",
        "прогнозна придатність і користь порад; агрономічний зміст — не тести, а рецензія й поле",
    ]
    впало = [ч for ч in частини if ч["стан"] in ("впало", "не запущено")]
    звіт = {"коли": datetime.datetime.now().isoformat(timespec="seconds"), "сек": round(time.time() - поч, 1),
            "підсумок": "є падіння" if впало else "падінь немає", "частини": частини, "не_охоплено": не_охоплено}
    тека = КОРІНЬ / "робота" / "_стан"
    тека.mkdir(parents=True, exist_ok=True)
    файл = тека / f"усі_перевірки_{datetime.datetime.now():%Y-%m-%d_%H%M%S}.json"
    файл.write_text(json.dumps(звіт, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\nУСІ ПЕРЕВІРКИ · охоплення")
    for ч in частини:
        print(f"  [{ч['стан']:^11}] {ч['назва']} — {ч['підсумок']} ({ч['сек']} с)")
        for в in ч.get("впали", []):
            print(f"      впав: {в['file']}")
    print("  Не охоплено:")
    for н in не_охоплено:
        print("    · " + н)
    print(f"Підсумок: {звіт['підсумок']} · {звіт['сек']} с · звіт {файл.relative_to(КОРІНЬ).as_posix()}")
    return 1 if впало else 0


if __name__ == "__main__":
    raise SystemExit(main())
