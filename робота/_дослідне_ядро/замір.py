"""Замір швидкодії спільного польового шляху: 1, 5, 20, 50, 181 польових запитів (копії одного реального поля — повторення).

Команда (з кореня проєкту):
    runtime/python.exe -B "робота/_дослідне_ядро/замір.py"
Кожен розмір вимірюється в окремому процесі (щоб пік пам'яті не накопичувався між розмірами). Для 1 і 181 — холодний запуск
з початковим завантаженням і ще три тепло-повтори. Виходи: виходи/замір.json і виходи/замір.md.
Вимірювання: time.perf_counter; підготовка = завантаження/типізація/кандидати/граф; обчислення = ворота/ротація/гроші/вибір;
запис = побудова передач і тексту + фактичний запис файла результату на диск (тимчасова тека). Пам'ять — PeakWorkingSetSize
процесу з Windows (psapi), байти; це робочий набір усього процесу Python, а не лише шляху.
Це вихідний рівень швидкодії дослідного запуску, а не приймання промислової швидкості. Господарський розподіл не запускається.
"""
import ctypes
import hashlib
import json
import platform
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes
from pathlib import Path

КОРІНЬ = Path(__file__).resolve().parent
sys.path.insert(0, str(КОРІНЬ))
from run_path import ПРОЄКТ  # noqa: E402

РОЗМІРИ = [1, 5, 20, 50, 181]


def пам_ять() -> dict:
    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
    п = PMC()
    п.cb = ctypes.sizeof(PMC)
    ctypes.windll.kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    ctypes.windll.psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(п), п.cb)
    return {"пік_робочого_набору_байт": п.PeakWorkingSetSize, "робочий_набір_байт": п.WorkingSetSize}


def дочірній(n: int, повторів: int) -> dict:
    import copy
    t0 = time.perf_counter()
    from yadro import pakety, rushiy
    from yadro.rushiy_model import Запит, Хід
    t_імпорт = time.perf_counter() - t0
    t1 = time.perf_counter()
    шлях = next((ПРОЄКТ / "робота" / "_розрахункова_специфікація").glob("підготовка_поля_58/входи_й_очікування_*.json"))
    пакет = pakety.пакет_з_додатком_витрат(pakety.пакет_з_замороженого(шлях), шлях_входу=шлях)   # з додатком джерел витрат (шлях і SHA256)
    t_завантаження = time.perf_counter() - t1
    ітерації, хеші = [], set()
    мех = None
    with tempfile.TemporaryDirectory() as тека:
        for i in range(повторів):
            етапи = {"підготовка": 0.0, "обчислення": 0.0, "запис_побудова": 0.0}
            t_диск = t_копія = 0.0
            w0 = time.perf_counter()
            for q in range(n):
                a = time.perf_counter()
                п = copy.deepcopy(пакет)
                t_копія += time.perf_counter() - a
                х = Хід()
                р = rushiy.виконати(Запит("запит-копія", "замір", повторення=q), п, х)
                for e in х.етапи:
                    етапи[{"підготовка": "підготовка", "обчислення": "обчислення", "запис": "запис_побудова"}[e["етап"]]] += e["секунд"]
                a = time.perf_counter()
                rushiy.записати(р, Path(тека) / f"р{q}.json")
                t_диск += time.perf_counter() - a
                хеші.add(р["хеш_змісту"])
                мех = {"кандидатів": len(р["кандидати"]), "механізмів_у_замиканні": len(р["механізми"]["у_замиканні_графа"]), "механізмів_реєстру": р["механізми"]["усього"],
                       "виконано_функцій": sum(х.виклики.values()), "світів": 1, "статус_пошуку": р["статус_пошуку"][0]}
            ітерації.append({"повтор": i + 1, "тип": "холодний (з початковим завантаженням)" if i == 0 else "тепло-повтор", "всього_с": time.perf_counter() - w0,
                             "підготовка_с": етапи["підготовка"], "обчислення_с": етапи["обчислення"], "запис_побудова_с": етапи["запис_побудова"],
                             "копіювання_входу_с": t_копія, "запис_на_диск_с": t_диск, "помилок": 0})
    return {"n": n, "імпорт_модулів_с": t_імпорт, "завантаження_й_типізація_пакета_с": t_завантаження, "ітерації": ітерації, "унікальних_хешів_змісту": len(хеші),
            "склад": мех, "пам_ять": пам_ять()}


def версія_коду() -> dict:
    h = hashlib.sha256()
    for p in sorted((КОРІНЬ / "yadro").glob("*.py")):
        h.update(p.name.encode() + p.read_bytes())
    try:
        гіт = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ПРОЄКТ).stdout.strip()
    except OSError:
        гіт = "?"
    return {"git_HEAD": гіт, "sha256_yadro": h.hexdigest()[:16], "примітка": "незакомічені зміни коду відбиває sha256_yadro"}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 1 and sys.argv[1] == "--один":
        print(json.dumps(дочірній(int(sys.argv[2]), int(sys.argv[3])), ensure_ascii=False))
        return 0
    результати = []
    for n in РОЗМІРИ:
        повторів = 4 if n in (1, 181) else 1
        пр = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--один", str(n), str(повторів)], capture_output=True, text=True, encoding="utf-8")
        if пр.returncode != 0:
            результати.append({"n": n, "помилка": пр.stderr[-500:]})
            print(f"N={n}: ПОМИЛКА\n{пр.stderr[-500:]}")
            break
        результати.append(json.loads(пр.stdout.strip().splitlines()[-1]))
        i0 = результати[-1]["ітерації"][0]
        print(f"N={n}: холодний {i0['всього_с']:.2f} с; на запит {i0['всього_с'] / n * 1000:.1f} мс; пік {результати[-1]['пам_ять']['пік_робочого_набору_байт'] / 1e6:.0f} МБ")
    ок = all("помилка" not in р for р in результати)
    вих = КОРІНЬ / "виходи"
    вих.mkdir(exist_ok=True)
    мета = {"машина": {"ОС": platform.platform(), "процесор": platform.processor(), "логічних_ядер": __import__("os").cpu_count(), "python": sys.version.split()[0]},
            "версія_коду": версія_коду(),
            "склад_навантаження": "1 реальне поле (заморожений вхід); запити 2…N — копії того самого запиту (повторення), не незалежні господарські спостереження; "
                                  "кожна копія — окремий deepcopy входу й окремий запис результату на диск; результати всіх копій мають один хеш змісту",
            "межі": "поле незалежних польових запитів; господарський розподіл, спільна оптимізація й господарські КВ не запускались; "
                    "виконано лише робочі механізми шляху (не 193 механізми реєстру); простір кандидатів не зменшувався ради часу"}
    (вих / "замір.json").write_text(json.dumps({"мета": мета, "результати": результати}, ensure_ascii=False, indent=1), encoding="utf-8")
    md = ["# Замір швидкодії спільного польового шляху", "", f"Машина: {мета['машина']['ОС']}, {мета['машина']['процесор']}, ядер {мета['машина']['логічних_ядер']}, Python {мета['машина']['python']}.",
          f"Версія коду: git {мета['версія_коду']['git_HEAD']}, sha256 теки yadro {мета['версія_коду']['sha256_yadro']}.", "", f"Склад: {мета['склад_навантаження']}.", f"Межі: {мета['межі']}.", "",
          "| N запитів | повтор | тип | всього, с | підготовка, с | обчислення, с | запис (побудова), с | копіювання входу, с | запис на диск, с | мс/запит | помилок |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for р in результати:
        for it in р.get("ітерації", []):
            md.append(f"| {р['n']} | {it['повтор']} | {it['тип']} | {it['всього_с']:.3f} | {it['підготовка_с']:.3f} | {it['обчислення_с']:.3f} | {it['запис_побудова_с']:.3f} | "
                      f"{it['копіювання_входу_с']:.3f} | {it['запис_на_диск_с']:.3f} | {it['всього_с'] / р['n'] * 1000:.1f} | {it['помилок']} |")
    md += ["", "| N | імпорт модулів, с | завантаження й типізація пакета, с | пік робочого набору процесу, МБ | унікальних хешів змісту | склад (кандидатів / механізмів у замиканні з реєстру / викликів функцій / статус пошуку) |", "|---|---|---|---|---|---|"]
    for р in результати:
        if "ітерації" in р:
            с = р["склад"]
            md.append(f"| {р['n']} | {р['імпорт_модулів_с']:.3f} | {р['завантаження_й_типізація_пакета_с']:.3f} | {р['пам_ять']['пік_робочого_набору_байт'] / 1e6:.0f} | {р['унікальних_хешів_змісту']} | "
                      f"{с['кандидатів']} / {с['механізмів_у_замиканні']} з {с['механізмів_реєстру']} / {с['виконано_функцій']} / {с['статус_пошуку']} |")
    (вих / "замір.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0 if ок else 1


if __name__ == "__main__":
    sys.exit(main())
