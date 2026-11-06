"""Клієнт ізольованої копії FF_В112 (порт 8773): GET маршруту з параметрами → JSON у файл і короткий друк."""
import json
import sys
import time
import urllib.parse
import urllib.request

БАЗА = "http://127.0.0.1:8773/api/"


def get(дія, **параметри):
    адреса = БАЗА + urllib.parse.quote(дія) + "?" + urllib.parse.urlencode(параметри)
    with urllib.request.urlopen(адреса, timeout=600) as в:
        return json.loads(в.read().decode("utf-8"))


if __name__ == "__main__":
    дія = sys.argv[1]
    параметри = dict(а.split("=", 1) for а in sys.argv[2:] if "=" in а)
    чекати = int(параметри.pop("_чекати", "0"))
    куди = параметри.pop("_у", None)
    т0 = time.time()
    while True:
        в = get(дія, **параметри)
        if в.get("готово", True) or time.time() - т0 > чекати:
            break
        time.sleep(10)
    if куди:
        json.dump(в, open(куди, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({к: (в[к] if not isinstance(в[к], (dict, list)) else type(в[к]).__name__) for к in в},
                     ensure_ascii=False)[:1500], "сек", round(time.time() - т0))
