# -*- coding: utf-8 -*-
# ЗАМОРОЖЕНО (аудит 15.12.2026, слово Власника «один мозок»): поза робочим шляхом мозку поля. Не розвивати й не підключати до мозку; не видаляти. Рішення — в Е4 (docs/КАРТА_ОДНОГО_МОЗКУ.md).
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

ОДИНИЦІ · ДЖЕРЕЛО ПЕРЕРАХУНКУ ОФІЦІЙНЕ

ISRIC SoilGrids documentation, SoilGrids layers / "What do the filename
codes mean?", explicitly sets conversion factor **10** for pH_H2O
(map stores pH ×10), sand and clay (g/kg to %). The model uses
physical plausibility checks as a SECONDARY guard, not as a substitute
for units documentation:
https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_01.html

The producer's `uncertainty` raster is not pH-error or percent
uncertainty: it stores `10 × (Q0.95-Q0.05)/Q0.50`.
The normalized dimensionless ratio is reported, NEVER mislabelled as
a ±pH interval. Point sampling remains a 250m, 0–5cm modeled estimate,
not observed root-zone chemistry.
"""
import argparse
import hashlib
import json
import math
import pathlib
import sys
import urllib.parse
import urllib.request

КОРІНЬ_РЕПО = next(п for п in pathlib.Path(__file__).resolve().parents if (п / "app" / "core").is_dir() and (п / "перевірки").is_dir())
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
ПОСИЛАННЯ_НА_ОДИНИЦІ = (
    "https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_01.html")
НЕВИЗНАЧЕНІСТЬ_МАСШТАБ = 10.0
НЕВИЗНАЧЕНІСТЬ_ФОРМУЛА = "(Q0.95-Q0.05)/Q0.50"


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


def нормувати_невизначеність(сире):
    """Official ISRIC 10x ratio, NOT a symmetric error or field pH delta."""
    if сире is None or not math.isfinite(float(сире)) or float(сире) < 0:
        return None
    return round(float(сире) / НЕВИЗНАЧЕНІСТЬ_МАСШТАБ, 6)


def _вибірка(шлях, точки, припустимий_нуль=False):
    """Sample locally; 0% sand/clay and 0 model uncertainty are valid 0s."""
    import rasterio

    with rasterio.open(шлях) as джерело:
        # WCS requests EPSG:4326. A response in a different CRS
        # MUST NOT be sampled with geographic longitude/latitude.
        if джерело.crs is None or джерело.crs.to_epsg() != 4326:
            raise ValueError("ISRIC_TILE_CRS_NOT_EPSG_4326")
        вибрані = list(джерело.sample(
            [(lon, lat) for _, lat, lon in точки]))
        nodata = джерело.nodata
    вихід = {}
    for (ід, _, _), знач in zip(точки, вибрані):
        v = float(знач[0])
        if not math.isfinite(v):
            v = None
        elif nodata is not None and v == float(nodata):
            v = None
        elif v < 0 or (v == 0 and not припустимий_нуль):
            # pH=0 is physically invalid. Zero clay/sand or uncertainty
            # MAY be a genuine measured model prediction, not missing.
            v = None
        вихід[ід] = v
    return вихід


def точки_полів(реєстр, геометрія):
    """Sample EVERY registered field with a documented centroid.

    Source geometry covers only fields with measured contours (45);
    the canonical 133-field registry already has centroid coordinates
    for its non-contoured fields. Missing contour does NOT mean missing
    geolocation or imply a fabricated polygon.
    """
    точки, пропущені, джерела = [], [], {
        "measured_geometry_centroid": 0,
        "canonical_registry_centroid": 0,
    }
    провенанс_точки = {}
    for ід in sorted(реєстр):
        запис = (реєстр or {}).get(ід) or {}
        гео = (геометрія or {}).get(ід) or {}
        lat = гео.get("центроїд_lat")
        lon = гео.get("центроїд_lon")
        джерело = "measured_geometry_centroid"
        if lat is None or lon is None:
            lat, lon = запис.get("центроїд_lat"), запис.get("центроїд_lon")
            джерело = "canonical_registry_centroid"
        # ЦЕНТРОЇД РЕЄСТРУ НЕ ЗАВЖДИ Є ЦЕНТРОЇДОМ ПОЛЯ.
        #
        # Реєстр сам каже, звідки взято координату, у `джерело_координат`.
        # На справжніх даних 47 полів несуть «геокод масиву (OSM
        # Nominatim, центр села)»: це ЦЕНТР СЕЛА, спільний для багатьох
        # полів — лише 9 унікальних точок на 47 полів, одна з них на 19.
        # Такій точці не можна приписувати ґрунт конкретного поля.
        #
        # Растр відмовив 43 із них сам (центр села припадає на забудову,
        # де ґрунту в SoilGrids немає), але ЧОТИРИ значення все ж узялись
        # — тобто чотири поля отримали б ґрунт із центру села. Покладатись
        # на випадкову відмову растра не можна: провенанс точки мусить
        # вирішувати прямо.
        підпис = str(запис.get("джерело_координат") or "")
        центр_села = "центр села" in підпис.lower()
        провенанс_точки[ід] = {
            "centroid_source": джерело,
            "registry_coordinate_provenance": підпис or None,
            "is_a_village_centre_shared_by_many_fields": центр_села,
            "usable_for_field_level_soil_attribution": not центр_села,
        }
        if центр_села:
            пропущені.append({
                "field": ід,
                "why": "CENTROID_IS_A_VILLAGE_CENTRE_NOT_A_FIELD_CENTROID"})
            continue
        try:
            lat, lon = float(lat), float(lon)
        except (TypeError, ValueError):
            пропущені.append({"field": ід,
                              "why": "FIELD_CENTROID_NOT_RECORDED"})
            continue
        if not math.isfinite(lat) or not math.isfinite(lon):
            пропущені.append({"field": ід,
                              "why": "FIELD_CENTROID_NOT_FINITE"})
            continue
        if not (РАМКА_ОБЛАСТІ["lat"][0] <= lat <= РАМКА_ОБЛАСТІ["lat"][1]
                and РАМКА_ОБЛАСТІ["long"][0] <= lon <= РАМКА_ОБЛАСТІ["long"][1]):
            пропущені.append({"field": ід,
                              "why": "FIELD_CENTROID_OUTSIDE_PUBLIC_REGION_TILE"})
            continue
        точки.append((ід, lat, lon))
        джерела[джерело] += 1
    # Провенанс точки їде у ТОМУ САМОМУ словнику, а не четвертим
    # значенням: підпис `точки_полів` уже має читачів, і ламати
    # його через додаткове поле було б непотрібним зламом.
    джерела["per_field"] = провенанс_точки
    return точки, пропущені, джерела


def побудувати(корінь, farm_id, тека_плиток=None, вихід=None):
    """Приватний шар: значення, невизначеність, провенанс, перевірка."""
    from app.core.напрями import дані as НД

    корінь = pathlib.Path(корінь)
    # The tile is public, but sampling at private centroids belongs to
    # ONE farm. Never permit a shared or traversing output path to become
    # a cross-farm soil authority.
    if (not isinstance(farm_id, str) or not farm_id.strip()
            or farm_id != farm_id.strip() or farm_id.startswith((".", "_"))
            or any(char in farm_id for char in ("/", "\\", "\x00"))
            or not (корінь / farm_id).is_dir()):
        return None, {"state": "BLOCKED_INVALID_FARM_SCOPE",
                      "why": "the farm must have an existing safe private "
                             "directory before field-centroid soil sampling"}
    тека_плиток = pathlib.Path(тека_плиток or (корінь / "_ґрунт_плитки"))
    плитки, проблеми = завантажити_плитки(тека_плиток)
    if not плитки:
        return None, {"state": "BLOCKED",
                      "why": "жодної плитки не завантажено",
                      "problems": проблеми}

    from app.core.еталон import джерела as ДЖ

    реєстр = НД.реєстр_полів(корінь)
    # Raw registry bytes bind each field's private SoilGrids point to
    # THIS farm and THIS registry version. A different farm can reuse an
    # internal field number; exact ID alone is not enough to stop leakage.
    файл_реєстру = корінь / ДЖ.ДЖЕРЕЛА["field_registry"][0]
    if not файл_реєстру.is_file():
        return None, {"state": "BLOCKED_MISSING_FIELD_REGISTRY",
                      "why": "canonical registry is required for private "
                             "field-specific soil-layer identity"}
    відпечаток_реєстру = hashlib.sha256(
        файл_реєстру.read_bytes()).hexdigest()
    # Геометрія лежить у тому самому джерелі, що й для решти конвеєра.
    # Файл ключований КОДОМ поля, а не полем `field_id` у записі.
    шлях_гео = корінь / ДЖ.ДЖЕРЕЛА["geometry_index"][0]
    геометрія = {}
    if шлях_гео.exists():
        сире = json.loads(шлях_гео.read_text(encoding="utf-8"))
        if isinstance(сире, dict):
            геометрія = {str(к): в for к, в in сире.items()
                         if isinstance(в, dict)}
    точки, без_центроїда, джерела_координат = точки_полів(
        реєстр, геометрія)
    провенанс_точки = (джерела_координат or {}).get("per_field") or {}
    if not точки:
        return None, {"state": "BLOCKED",
                      "why": "жодного центроїда поля не знайдено",
                      "fields_without_centroid": len(без_центроїда)}

    шар = {ід: {} for ід, _, _ in точки}
    for (імʼя, роль), шлях in sorted(плитки.items()):
        опис = ВЛАСТИВОСТІ[імʼя]
        значення = _вибірка(
            шлях, точки, припустимий_нуль=(
                роль == "uncertainty" or імʼя in ("sand", "clay")))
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
                    "conversion_factor_source": ПОСИЛАННЯ_НА_ОДИНИЦІ,
                    "value_within_plausible_range": правдоподібно,
                })
            else:
                запис["producer_uncertainty_raw"] = сире
                запис["producer_uncertainty_ratio"] = (
                    нормувати_невизначеність(сире))
                запис["producer_uncertainty_unit"] = "DIMENSIONLESS_RATIO"
                запис["producer_uncertainty_definition"] = (
                    НЕВИЗНАЧЕНІСТЬ_ФОРМУЛА)
                запис["uncertainty_is_not_a_symmetric_error_bar"] = True
    провенанс = {
        "state": "BUILT",
        "farm_id": farm_id,
        "field_registry_sha256": відпечаток_реєстру,
        "farm_scoped_private_soil_layer": True,
        "field_registry_identity_exact_no_aliases": True,
        "centroid_provenance_per_field": провенанс_точки,
        "village_centre_centroids_refused": sum(
            1 for в in провенанс_точки.values()
            if в["is_a_village_centre_shared_by_many_fields"]),
        "village_centre_refusal_does_not_rely_on_raster_nodata": True,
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
        "spatial_support": "ONE_RASTER_CELL_AT_FIELD_CENTROID",
        "not_a_field_area_mean": True,
        "soil_lab_sampling_depth_in_normalized_source": "NOT_RECORDED",
        "soil_lab_comparison_is_not_an_equal_depth_validation": True,
        "properties": sorted(ВЛАСТИВОСТІ),
        "runtime_network_fetch": False,
        "fields_sampled": len(точки),
        "fields_without_centroid": len(без_центроїда),
        "centroid_sources": джерела_координат,
        "fields_outside_tile_or_with_invalid_centroids": len(без_центроїда),
        "units_documentation": ПОСИЛАННЯ_НА_ОДИНИЦІ,
        "soilgrids_producer_uncertainty": НЕВИЗНАЧЕНІСТЬ_ФОРМУЛА,
        "soilgrids_uncertainty_is_not_symmetric_error": True,
        "problems": проблеми,
        "what_this_is_not": [
            "laboratory measurement", "measured here",
            "within-field zoning", "canonical Y4 or P2 input"],
    }
    # Source completeness gate: a TIFF of only "uncertainty" is not a
    # numerical soil estimate. Do not report a successful build if no
    # sample contains a real modelled mean value.
    число_полів_із_середнім = sum(
        1 for ознаки in шар.values()
        if any((ознаки.get(назва) or {}).get("value") is not None
               for назва in ВЛАСТИВОСТІ))
    провенанс["fields_with_modelled_mean_value"] = число_полів_із_середнім
    if число_полів_із_середнім == 0:
        return None, dict(провенанс,
                          state="BLOCKED_NO_MEAN_SOIL_VALUES",
                          why="the public tiles contained no valid mean "
                              "soil predictions at registered centroids")

    # ЗВІРКА ЗБЕРІГАЄТЬСЯ РАЗОМ ІЗ ШАРОМ.
    #
    # Інакше якість лишилась би в консолі того, хто будував, а продукт
    # показував би число без його власної похибки. Шар і його звірка —
    # одна річ, і їдуть разом.
    провенанс["lab_comparison"] = звірити_з_лабораторією(корінь, шар)
    # By default every farm gets its OWN private layer. Old common-root
    # layers lacking farm+registry identity will be rejected by the reader,
    # not silently assigned to any farm or copied into Git.
    шлях_виходу = pathlib.Path(вихід or (
        корінь / farm_id / "_АІК_звіт" / "ґрунт" / ІМʼЯ_ШАРУ))
    шлях_виходу.parent.mkdir(parents=True, exist_ok=True)
    шлях_виходу.write_text(json.dumps(
        {"provenance": провенанс, "fields": шар},
        ensure_ascii=False, indent=1), encoding="utf-8")
    провенанс["output_path"] = str(шлях_виходу)
    return шар, провенанс


def звірити_з_лабораторією(корінь, шар):
    """Centroid 0–5cm pixel versus LAB field/zone aggregation.

    The normalized laboratory source does NOT declare its sampling DEPTH.
    Its observation may be a field-weighted mean across separate zones;
    SoilGrids is ONE 250m centroid pixel from 0–5cm. The signed numerical
    difference can be reported, but is NOT an identified model bias,
    calibration correction, equivalent-depth RMSE, or causal soil error.
    It MUST NOT become a fit-for-decision green signal.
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
    межі_порівняння = {
        "soilgrids_depth": "0-5cm",
        "laboratory_depth": "UNKNOWN_IN_NORMALIZED_INPUT",
        "soilgrids_spatial_support": "CENTROID_250M_PIXEL",
        "laboratory_spatial_support": "FIELD_OR_ZONAL_AGGREGATE",
        "depth_and_spatial_support_are_not_equivalent": True,
        "is_an_unbiased_estimate_of_source_model_error": False,
        "must_not_calibrate_field_soil_from_this_difference": True,
    }
    if not пари:
        return dict(межі_порівняння, state="NOT_RUN",
                    why="немає поля, де є і модельоване, і лабораторне pH")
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
        "comparison_is_the_only_credibility_evidence_here": False,
        **межі_порівняння,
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
