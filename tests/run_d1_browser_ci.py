"""Live D1 browser gate on entirely invented public inputs.

The real HTTP handlers and producer read temporary source files. The existing
product walk explicitly substitutes two report-shell routes; it does not mock
D1 responses. This gate is NOT the private Windows/report-pipeline acceptance.
Missing browser, missing cases, a NOT RUN, or any assertion is a failing gate.
"""
from datetime import date, timedelta
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

FARM = "SYNTHETIC-D1-CI"
CROPS = ["Кукурудза на зерно", "Ріпак озимий", "Соя", "Соняшник",
         "Гречка", "Пшениця озима", "Жито озиме", "Горох"]


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def fixture(root):
    """Numbers are test inputs, never agronomic recommendations or farm facts."""
    write_json(root / FARM / "господарство.json",
               {"назва": FARM, "компас": True, "synthetic_test_only": True})
    base = root / "_АІК_база" / "проміжне"
    registry, yields, operations, soil, weather = [], [], [], [], []
    for index, crop in enumerate(CROPS, 1):
        field = f"SYNTHETIC-{index:02d}"
        registry.append({"field_id": field, "площа_га": 10,
                         "має_операції": "так", "має_аналіз": "так",
                         "метеоточка_id": "SYNTHETIC-WEATHER"})
        soil.append({"field_id": field, "ЄКО": 22, "пісок": 30,
                     "мул": 45, "глина": 25, "USDA_texture_переважна": "loam",
                     "pH_KCl": 6.2, "P_Bray_норм": 30, "K": 200,
                     "Mg": 200, "S": 20, "орг_речовина": 2.4, "n_зон": 1})
        for year in (2023, 2024):
            sowing = f"{year-1}-09-10" if "озим" in crop else f"{year}-04-25"
            harvested = f"{year}-10-15"
            yields.append({"field_id": field, "рік": year, "культура": crop,
                           "врожайність_ц_га": 60 if index == 1 else 30,
                           "дата_збирання": harvested})
            operations.append({"field_id": field, "рік": year, "культура": crop,
                               "норма_висіву": 77000 if index == 1 else 500000,
                               "одиниця": "насінин/га", "дата_посіву": sowing,
                               "міжряддя_см": 70 if index in (1, 4) else 12.5,
                               "зрошення": "ні", "гібрид": "F1 — synthetic fixture",
                               "джерело": "SYNTHETIC CI INPUT; NOT A FARM RECORD"})
            weather.append({"field_id": field, "рік": year, "культура": crop,
                            "метеоточка_id": "SYNTHETIC-WEATHER",
                            "дата_посіву": sowing, "дата_збирання": harvested,
                            "джерело_вікна": "факт"})
    for name, rows in [("fields_all", registry), ("yields_all", yields),
                       ("agronomy", operations), ("soil_field", soil),
                       ("weather_season_all", weather)]:
        write_json(base / f"{name}.json", rows)
    days = []
    current = date(1991, 1, 1)
    while current < date(2025, 1, 1):
        days.append(current)
        current += timedelta(days=1)
    write_json(base / "weather_daily_long.json", {
        "synthetic_test_only": True,
        "точки": {"SYNTHETIC-WEATHER": {"дати": [str(d) for d in days],
            "ряди": {"precipitation_sum (mm)": [1 + d.year % 3 for d in days]}}}})
    return hashlib.sha256(b"".join(p.read_bytes() for p in sorted(base.glob("*.json")))).hexdigest()


def main():
    from app import main as app
    from app.core.catalog import Картотека
    from app.core.state import Сеанс
    from app.core.напрями import api

    with tempfile.TemporaryDirectory(prefix="fieldfactor-public-d1-") as temporary:
        root = Path(temporary)
        digest = fixture(root)
        # Same handlers as the application, configured for an isolated root.
        app.БАЗА = str(REPO)
        app.НАЛАШТУВАННЯ = {"відкривати_браузер": False}
        app.СЕАНС = Сеанс(str(root), app.НАЛАШТУВАННЯ)
        app.КАРТОТЕКА = Картотека(str(root))
        app.ВЕРСІЯ = "synthetic-browser-test"
        server = app.Сервер(("127.0.0.1", 0), app.Обробник)
        server.daemon_threads = True
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            # Fail before the browser if the public fixture no longer reaches
            # the real producer; never turn missing evidence into a green gate.
            for index, crop in enumerate(CROPS, 1):
                payload = api.поле(str(root), f"SYNTHETIC-{index:02d}", FARM)
                assert payload.get("є"), payload
                seasons = payload["екран_03"]["seasons"]
                assert len(seasons) == 2 and all(s["crop"] == crop for s in seasons)
                for season in seasons:
                    component = next(d for d in season["directions"] if d["direction_key"] == "hybrid")["component_assessments"]
                    assert component["product_scope"]["version"] == "D1_RATE_RELEASE_DEC_049"
            env = dict(os.environ, FF_BROWSER_REQUIRED="1", FF_WALK_REQUIRE_EIGHT_CROPS="1", FF_WALK_FARM=FARM,
                       FF_WALK_MUTABLE_FIXTURE_ROOT=str(root),
                       FF_WALK_BASE=f"http://127.0.0.1:{server.server_port}")
            node = os.environ.get("FF_NODE") or shutil.which("node")
            if not node:
                raise RuntimeError("Node is required for browser acceptance")
            run = subprocess.run([node, str(REPO / "tests/check_screen03_product_walk.js")],
                                 cwd=REPO, env=env, capture_output=True, text=True,
                                 encoding="utf-8", timeout=300)
            print(run.stdout, end="")
            print(run.stderr, end="", file=sys.stderr)
            assert run.returncode == 0 and "PASS: продуктовий прохід" in run.stdout, "Live browser gate failed"
            assert "NOT RUN" not in run.stdout, "A mandatory browser gate cannot be skipped"
            print(json.dumps({"status": "PASS", "data": "PUBLIC_SYNTHETIC_ONLY",
                              "source_sha256": digest, "api_crops": 8,
                              "report_shell_routes_substituted": 2,
                              "d1_routes_substituted": 0,
                              "private_windows_acceptance": "NOT_CLAIMED"}))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=10)


if __name__ == "__main__":
    main()
