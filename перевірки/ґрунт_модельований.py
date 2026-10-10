# -*- coding: utf-8 -*-
"""Модельований ґрунтовий шар · КРУПНА публічна плитка → приватна вибірка.

НАВІЩО ЦЕ ІСНУЄ

110 полів господарства не мають лабораторного ґрунту. Раніше продукт
оголошував їм клас `MODELLED_OR_TRANSFERRED`, хоч жодного перенесеного
числа не існувало — це виправлено, і клас став `NOT_ESTABLISHED`. Але
«не встановлено» — не те саме, що «неможливо»: я помилково назвав цей
шлях закритим, посилаючись на приватність. Координатор мав рацію:
приватність захищає не відмова від даних, а СПОСІБ їх брати.

ЯК САМЕ ЗБЕРЕЖЕНО ПРИВАТНІСТЬ

Зовнішня служба НІКОЛИ не бачить координат поля. Запит іде на КРУПНУ
публічну рамку області (Житомирська), тобто на географію, яка й так
відкрита. Плитка кладеться у приватний робочий корінь, і вже ЛОКАЛЬНО з
неї береться значення в центроїді поля. Отже:

· назовні йде одна рамка області — не 133 точки;
· центроїди не покидають приватного кореня;
· готовий шар лежить ПОЗА Git і має клас `MODELLED_OR_TRANSFERRED`;
· жодного запиту в мережу під час розрахунку: рушій читає лише шар.

ЧОГО ЦЕЙ ШАР НЕ Є

Не лабораторія. Не вимір «тут». Не зональність. Не підстава розширювати
канонічні Y4 чи P2. Це контекст низької впевненості з явним джерелом,
роздільністю, глибиною, віком і власною невизначеністю виробника.

ОДИНИЦІ · ЧОМУ ×0,1 НЕ Є ВГАДУВАННЯМ

Службовий WCS віддає підставний `uom` (`W.m-2.Sr-1`), а сторінка
одиниць ISRIC на час прогону недоступна (HTTP 502). Тому коефіцієнт не
переписаний із документації, а встановлений фізично: сирі значення pH у
плитці лежать у 53–70, що неможливо для pH як такого, а поділені на 10
дають 5,3–7,0 — звичайний діапазон для цієї області. Коефіцієнт
записується в шар разом із тим, ЗВІДКИ він узятий, і перевіряється
проти власної лабораторії господарства.
"""
import argparse
import json
import math
import pathlib
import sys
import urllib.parse
import urllib.request

КОРІНЬ_РЕПО = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(КОРІНЬ_РЕПО))

# КРУПНА ПУБЛІЧНА РАМКА. Житомирська область, не господарство: саме це
# й робить запит безпечним. Вужчої рамки тут бути не може.
РАМКА_ОБЛАСТІ = {"long": (27.2, 30.1), "lat": (49.5, 51.6),
                 "name": "Zhytomyr oblast (public administrative extent)"}
СЛУЖБА = "https://maps.isric.org/mapserv"
ПРОДУКТ = "SoilGrids250m v2.0 (ISRIC)"
РОЗДІЛЬНІСТЬ_М = 250

# Властивості, які справді потрібні D1: реакція ґрунту й текстура.
# Для кожної беремо середнє І невизначеність виробника.
ВЛАСТИВОСТІ = {
    "phh2o": {"map": "phh2o", "depth": "0-5cm", "factor": 0.1,
              "unit": "pH (H2O)", "lab_field": "pH_H2O",
              "plausible": (3.0, 10.0)},
    "clay": {"map": "clay", "depth": "0-5cm", "factor": 0.1,
             "unit": "% clay", "lab_field": None,
             "plausible": (0.0, 100.0)},
    "sand": {"map": "sand", "depth": "0-5cm", "factor": 0.1,
             "unit": "% sand", "lab_field": None,
             "plausible": (0.0, 100.0)},
}
ІМʼЯ_ШАРУ = "ґрунт_модельований.json"


def _url(карта, покриття):
    парам = {
        "map": "/map/%s.map" % карта,
        "SERVICE": "WCS", "VERSION": "2.0.1", "REQUEST": "GetCoverage",
        "COVERAGEID": покриття, "FORMAT": "image/tiff",
        "SUBSETTINGCRS": "http://www.opengis.net/def/crs/EPSG/0/4326",
        "OUTPUTCRS": "http://www.opengis.net/def/crs/EPSG/0/4326",
    }
    запит = urllib.parse.urlencode(парам, safe="/:().,-")
    рамка = "&SUBSET=long(%s,%s)&SUBSET=lat(%s,%s)" % (
        РАМКА_ОБЛАСТІ["long"][0], РАМКА_ОБЛАСТІ["long"][1],
        РАМКА_ОБЛАСТІ["lat"][0], РАМКА_ОБЛАСТІ["lat"][1])
    return "%s?%s%s" % (СЛУЖБА, запит, рамка)


def завантажити_плитки(тека, властивості=None):
    """Крупні плитки області у приватну теку. Назовні — лише рамка."""
    тека = pathlib.Path(тека)
    тека.mkdir(parents=True, exist_ok=True)
    плитки, проблеми = {}, []
    for імʼя, опис in sorted((властивості or ВЛАСТИВОСТІ).items()):
        for роль in ("mean", "uncertainty"):
            покриття = "%s_%s_%s" % (опис["map"], опис["depth"], роль)
            шлях = тека / ("%s.tif" % покриття)
            if шлях.exists() and шлях.stat().st_size > 0:
                плитки[(імʼя, роль)] = шлях
                continue
            try:
                with urllib.request.urlopen(_url(опис["map"], покриття),
                                            timeout=180) as відповідь:
                    дані = відповідь.read()
                if not дані.startswith(b"II") and not дані.startswith(b"MM"):
                    проблеми.append({"coverage": покриття,
                                     "why": "відповідь не є TIFF"})
                    continue
                шлях.write_bytes(дані)
                плитки[(імʼя, роль)] = шлях
            except Exception as біда:               # noqa: BLE001
                проблеми.append({"coverage": покриття,
                                 "why": "%s: %s" % (type(біда).__name__,
                                                    біда)})
    return плитки, проблеми


def _вибірка(шлях, точки):
    """Значення в точках. Читається ЛОКАЛЬНО, координати не виходять."""
    import rasterio

    with rasterio.open(шлях) as джерело:
        вибрані = list(джерело.sample(
            [(lon, lat) for _, lat, lon in точки]))
        nodata = джерело.nodata
    вихід = {}
    for (ід, _, _), знач in zip(точки, вибрані):
        v = float(знач[0])
        if nodata is not None and v == float(nodata):
            v = None
        elif v <= 0:
            # SoilGrids кладе 0 / відʼємне там, де покриття немає.
            v = None
        вихід[ід] = v
    return вихід


def побудувати(корінь, farm_id, тека_плиток=None, вихід=None):
    """Приватний шар: значення, невизначеність, провенанс, перевірка."""
    from app.core.напрями import дані as НД

    корінь = pathlib.Path(корінь)
    тека_плиток = pathlib.Path(тека_плиток or (корінь / "_ґрунт_плитки"))
    плитки, проблеми = завантажити_плитки(тека_плиток)
    if not плитки:
        return None, {"state": "BLOCKED",
                      "why": "жодної плитки не завантажено",
                      "problems": проблеми}

    from app.core.еталон import джерела as ДЖ

    реєстр = НД.реєстр_полів(корінь)
    # Геометрія лежить у тому самому джерелі, що й для решти конвеєра.
    # Файл ключований КОДОМ поля, а не полем `field_id` у записі.
    шлях_гео = корінь / ДЖ.ДЖЕРЕЛА["geometry_index"][0]
    геометрія = {}
    if шлях_гео.exists():
        сире = json.loads(шлях_гео.read_text(encoding="utf-8"))
        if isinstance(сире, dict):
            геометрія = {str(к): в for к, в in сире.items()
                         if isinstance(в, dict)}
    точки = []
    без_центроїда = []
    for ід in sorted(реєстр):
        г = (геометрія or {}).get(ід) or {}
        lat = г.get("центроїд_lat")
        lon = г.get("центроїд_lon")
        if lat is None or lon is None:
            без_центроїда.append(ід)
            continue
        точки.append((ід, float(lat), float(lon)))
    if not точки:
        return None, {"state": "BLOCKED",
                      "why": "жодного центроїда поля не знайдено",
                      "fields_without_centroid": len(без_центроїда)}

    шар = {ід: {} for ід, _, _ in точки}
    for (імʼя, роль), шлях in sorted(плитки.items()):
        опис = ВЛАСТИВОСТІ[імʼя]
        значення = _вибірка(шлях, точки)
        for ід, сире in значення.items():
            запис = шар[ід].setdefault(імʼя, {})
            if роль == "mean":
                перев = None if сире is None else round(
                    сире * опис["factor"], 4)
                межі = опис["plausible"]
                правдоподібно = (перев is not None
                                 and межі[0] <= перев <= межі[1])
                запис.update({
                    "raw_value": сире,
                    "value": перев if правдоподібно else None,
                    "unit": опис["unit"],
                    "conversion_factor": опис["factor"],
                    "conversion_factor_source":
                        "INFERRED_FROM_PHYSICAL_RANGE_NOT_A_CITED_UNITS_TABLE",
                    "value_within_plausible_range": правдоподібно,
                })
            else:
                запис["producer_uncertainty_raw"] = сире
    провенанс = {
        "state": "BUILT",
        "soil_context_class": "MODELLED_OR_TRANSFERRED",
        "is_a_laboratory_measurement": False,
        "is_a_within_field_zoning": False,
        "expands_canonical_y4_or_p2": False,
        "source_product": ПРОДУКТ,
        "source_service": СЛУЖБА,
        "request_extent": РАМКА_ОБЛАСТІ,
        "request_extent_is_a_public_region_not_a_farm": True,
        "field_coordinates_sent_to_the_service": 0,
        "sampling_happened_locally_in_the_private_root": True,
        "spatial_resolution_m": РОЗДІЛЬНІСТЬ_М,
        "depth_interval": "0-5cm",
        "properties": sorted(ВЛАСТИВОСТІ),
        "runtime_network_fetch": False,
        "fields_sampled": len(точки),
        "fields_without_centroid": len(без_центроїда),
        "problems": проблеми,
        "what_this_is_not": [
            "laboratory measurement", "measured here",
            "within-field zoning", "canonical Y4 or P2 input"],
    }
    # ЗВІРКА ЗБЕРІГАЄТЬСЯ РАЗОМ ІЗ ШАРОМ.
    #
    # Інакше якість лишилась би в консолі того, хто будував, а продукт
    # показував би число без його власної похибки. Шар і його звірка —
    # одна річ, і їдуть разом.
    провенанс["lab_comparison"] = звірити_з_лабораторією(корінь, шар)
    шлях_виходу = pathlib.Path(вихід or (корінь / "_АІК_звіт" / "ґрунт"
                                        / ІМʼЯ_ШАРУ))
    шлях_виходу.parent.mkdir(parents=True, exist_ok=True)
    шлях_виходу.write_text(json.dumps(
        {"provenance": провенанс, "fields": шар},
        ensure_ascii=False, indent=1), encoding="utf-8")
    провенанс["output_path"] = str(шлях_виходу)
    return шар, провенанс


def звірити_з_лабораторією(корінь, шар):
    """Модельоване проти ВЛАСНОЇ лабораторії господарства.

    Це і є перевірка правдоподібності шару: там, де в господарства є
    вимір, модельоване число мусить лежати поруч. Згода не робить
    модельоване виміряним — вона лише каже, чи варто його показувати як
    контекст низької впевненості.
    """
    from app.core.напрями import дані as НД

    хімія = НД.додаткові_колонки_протоколу(pathlib.Path(корінь)) or {}
    пари = []
    for ід, властивості in (шар or {}).items():
        модель = ((властивості.get("phh2o") or {}).get("value"))
        лаб = (хімія.get(ід) or {}).get("pH_H2O")
        if модель is None or лаб is None:
            continue
        try:
            лаб = float(лаб)
        except (TypeError, ValueError):
            continue
        пари.append((ід, модель, лаб))
    if not пари:
        return {"state": "NOT_RUN",
                "why": "немає поля, де є і модельоване, і лабораторне pH"}
    різниці = [м - л for _, м, л in пари]
    n = len(різниці)
    середнє = sum(різниці) / n
    абс = sorted(abs(р) for р in різниці)
    медіана_абс = абс[n // 2]
    сер_кв = math.sqrt(sum(р * р for р in різниці) / n)
    return {
        "state": "COMPARED",
        "fields_with_both": n,
        "mean_signed_difference_ph": round(середнє, 3),
        "median_absolute_difference_ph": round(медіана_абс, 3),
        "rmse_ph": round(сер_кв, 3),
        "max_absolute_difference_ph": round(абс[-1], 3),
        "agreement_does_not_make_it_measured": True,
        "comparison_is_the_only_credibility_evidence_here": True,
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--private-root", required=False)
    parser.add_argument("--farm-id", default="АгроІнвест")
    parser.add_argument("--tiles")
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    if not args.private_root or not pathlib.Path(args.private_root).exists():
        print("NOT RUN: потрібен приватний корінь (--private-root). Це НЕ "
              "PASS і не доказ приймання.")
        return 0
    try:
        import rasterio                                    # noqa: F401
    except ImportError:
        print("BLOCKER: немає `rasterio` — локальна вибірка з плитки "
              "неможлива. Це названий технічний блокер, не вигадане "
              "середнє по ґрунту.")
        return 1
    шар, провенанс = побудувати(args.private_root, args.farm_id,
                                args.tiles, args.out)
    print("=== МОДЕЛЬОВАНИЙ ҒРУНТ · КРУПНА ПУБЛІЧНА ПЛИТКА")
    print(json.dumps(провенанс, ensure_ascii=False, indent=1)[:1200])
    if шар is None:
        print("BLOCKER: шар не побудовано.")
        return 1
    звірка = звірити_з_лабораторією(args.private_root, шар)
    print("=== ЗВІРКА З ВЛАСНОЮ ЛАБОРАТОРІЄЮ")
    print(json.dumps(звірка, ensure_ascii=False, indent=1))
    покрито = sum(1 for в in шар.values()
                  if (в.get("phh2o") or {}).get("value") is not None)
    print("полів із модельованим pH: %d із %d" % (покрито, len(шар)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
