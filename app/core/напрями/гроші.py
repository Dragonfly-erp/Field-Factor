# -*- coding: utf-8 -*-
"""Історична оцінка недобору в гривні · і тільки через ворота провенансу.

ДВА РІЗНІ ГРОШОВІ ПИТАННЯ, ЯКІ ТУТ НЕ ЗМІШУЮТЬСЯ.

    A · ІСТОРИЧНЕ    скільки коштував фактичний недобір проти еталона.
                     Фізика × ціна тієї самої культури. Це ВАРТІСТЬ
                     НЕДОБОРУ ВРОЖАЮ, а не втрачений чистий прибуток.
    B · МАЙБУТНЄ     скільки могла б дати зміна управління. Стоїть на
                     власній моделі відгуку дії, а не на історичній втраті.

ЩО ТУТ НЕ З'ЯВЛЯЄТЬСЯ. Ціна кукурудзи замість відсутньої ціни культури.
Автоматичне качання цін із мережі. Нуль замість невідомої ціни. Чистий
прибуток. Бюджет. Норма внесення. Вартість дії.

ВОРОТА ПРОВЕНАНСУ. Ціна без оголошеного ПДВ, базису поставки, класу й
версії знімка — це не ціна для леджера, а число з невідомим змістом. Такий
стан віддається назвою перешкоди, а не прихованим множенням.

СТАРИЙ ДОВІДНИК НЕ Є АВТОРИТЕТОМ. `app/core/money.py` і
`довідник_цін.json` обслуговують бюджетний шар (матеріали, роботи,
техніка). Авторитет ціни продукції для екрана 03 — ПОГОСПОДАРСТВЕННА
таблиця цін, і другого тут не зʼявляється.
"""
import decimal
import io
import json
import os

ВЕРСІЯ = "screen03-historical-valuation/1.0.0"
ВАЛЮТА = "UAH"
МЕТОД_ОЦІНЮВАННЯ = "physical_shortfall_times_same_crop_reference_price"

# ── ОБОВʼЯЗКОВИЙ ПРОВЕНАНС ЦІНИ ───────────────────────────────────────────
# Перелік не наш винахід: його задає підстава оцінювання канонічного
# леджера плюс вимога власника до джерела ціни.
ОБОВʼЯЗКОВІ_ПОЛЯ = (
    "crop", "price_uah_t", "as_of_date", "source", "vat_status",
    "delivery_basis", "price_class", "snapshot_version",
)
# Як ці поля називаються в погосподарственній таблиці.
ВІДПОВІДНІСТЬ = {
    "crop": ("культура",),
    "price_uah_t": ("ціна_грн_т",),
    "as_of_date": ("дата",),
    "source": ("джерело",),
    "vat_status": ("ПДВ", "пдв", "vat_status"),
    "delivery_basis": ("базис", "базис_поставки", "delivery_basis"),
    "price_class": ("клас_ціни", "price_class"),
    "snapshot_version": ("версія", "знімок", "snapshot_version"),
}

# Статуси оцінювання.
ОЦІНЕНО = "VALUED"
НЕМА_ЦІНИ = "NO_PRICE_RECORD_FOR_THIS_CROP"
ПРОВЕНАНС_НЕПОВНИЙ = "PRICE_PROVENANCE_INCOMPLETE"
ВЛАСНІСТЬ_НЕ_ДОВЕДЕНА = "PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED"
ЗНАЧЕННЯ_НЕПРИДАТНЕ = "PRICE_VALUE_INVALID"
НЕМА_ГОРИЗОНТУ = "MISSING_SCENARIO_HORIZON"
КЛАС_НЕВІДОМИЙ = "UNKNOWN_PRICE"
НЕПРИДАТНИЙ_ЕТАЛОН = "REFERENCE_NOT_MONEY_ELIGIBLE"
НЕМА_НЕДОБОРУ = "NO_ELIGIBLE_PHYSICAL_SHORTFALL"
ПЕРЕВИЩЕННЯ = "OUTPERFORMANCE_IS_NOT_VALUED_AS_LOSS"

# ── G1 · ДІАПАЗОН ЧУТЛИВОСТІ В ГРИВНІ ────────────────────────────────────
#
# НАВІЩО. Екран показує гривню першою. Доки в грошах жив лише ЦЕНТР, а
# діапазон лишався в тоннах, читач бачив одну суму й читав її як точність
# — або, що гірше, екран сам множив межу на ціну. Клієнтської арифметики
# тут бути не повинно: межі рахує той самий і ЄДИНИЙ ціновий авторитет,
# тією самою ціною, тим самим округленням.
#
# ЧОГО ДІАПАЗОН НЕ ОЗНАЧАЄ. Не ймовірність. Не довірчий інтервал на це
# поле. Не «мінімум, який точно буде». Це чутливість сценарію до
# припущення моделі — і вона підписана саме так.
НЕМА_ДІАПАЗОНУ = "NO_SUPPORTED_SENSITIVITY_INTERVAL"
МЕЖА_НЕ_ОЦІНЕНА = "BOUND_NOT_VALUED"


def _число(x):
    try:
        return None if x in (None, "") else decimal.Decimal(str(x))
    except (decimal.InvalidOperation, TypeError, ValueError):
        return None


# Де шукається ціна ЦЬОГО господарства, у порядку переваги. Перший шлях —
# власна тека господарства: там файл належить йому за розташуванням.
# Другий — спільна таблиця бази, і вона належить господарству ЛИШЕ коли
# сама це оголошує полем `господарство`/`farm`.
ШЛЯХИ_ЦІН = (
    ("farm_price_authority", ("{farm}", "ціни.json")),
    ("farm_directory", ("{farm}", "prices.json")),
    ("shared_database", ("_АІК_база", "проміжне", "prices.json")),
)
# СТАРІ носії, з яких імпортують ОДИН раз. Канонічного серед них немає й не
# може бути: інакше другий засів прочитав би власний вихід як «спадок» і
# перекласифікував уже виправлені рядки.
LEGACY_ШЛЯХИ = tuple(с for с in ШЛЯХИ_ЦІН
                     if с[0] != "farm_price_authority")


def _рядок_у_запис(р, farm_id, джерело, шлях, власність):
    запис = {}
    for полe, імена in ВІДПОВІДНІСТЬ.items():
        for імʼя in імена:
            if р.get(імʼя) not in (None, ""):
                запис[полe] = р[імʼя]
                break
    запис["source_file"] = os.path.basename(шлях)
    запис["source_kind"] = джерело
    запис["declared_farm"] = (р.get("господарство") or р.get("farm")
                              or р.get("farm_id"))
    запис["farm_ownership"] = власність
    запис["farm"] = farm_id if власність == "ESTABLISHED" else None
    return запис


def _з_авторитету(корінь, farm_id):
    """Таблиця цін із ОДНОГО авторитету · `app/core/напрями/ціни.py`.

    Для оцінювання береться РОБОЧА ціна без ПДВ: робоча економічна подача
    без ПДВ — рішення Власника 2026-10-08. Активний рядок на культуру
    вибирає сам авторитет, а не цей модуль.
    """
    from app.core.напрями import ціни as Ц

    таблиця, де = Ц.прочитати(корінь, farm_id)
    if not де.get("exists") or де.get("rejected"):
        return None, де
    вихід = {}
    стани = {}
    for культура in sorted({р["crop"] for р in (таблиця.get("records") or ())}):
        рядок, стан = Ц.активний(таблиця, культура)
        стани[культура] = стан["state"]
        if рядок is None:
            continue
        робоча = рядок.get("working_price_ex_vat_uah_t")
        вихід[культура] = {
            "crop": культура,
            # Оцінюємо РОБОЧОЮ ціною без ПДВ, і саме вона їде в леджер.
            "price_uah_t": робоча,
            "quoted_price_uah_t": рядок.get("price_uah_t"),
            "as_of_date": рядок.get("quote_date"),
            "source": рядок.get("source"),
            "source_url": рядок.get("source_url"),
            "vat_status": ("ex VAT (working presentation)" if робоча is not None
                           else None),
            "source_vat_treatment": рядок.get("source_vat_treatment"),
            "ex_vat_basis": рядок.get("ex_vat_basis"),
            "ex_vat_assumption": рядок.get("ex_vat_assumption"),
            "vat_rate": рядок.get("vat_rate"),
            "delivery_basis": рядок.get("delivery_basis"),
            "price_class": рядок.get("price_class"),
            "snapshot_version": рядок.get("snapshot_version"),
            "is_an_actual_farm_sale": рядок.get("is_an_actual_farm_sale"),
            "quality_terms": рядок.get("quality_terms"),
            "note": рядок.get("note"),
            # Власність за РОЗТАШУВАННЯМ носія в теці господарства.
            "farm_ownership": "ESTABLISHED",
            "declared_farm": таблиця.get("farm"),
            "source_kind": "farm_price_authority",
            "farm": farm_id,
            "source_file": де.get("path"),
        }
    де = dict(де)
    де.update({
        "authority": "app/core/напрями/ціни.py",
        "active_reference_states": стани,
        "revisions": len(таблиця.get("revisions") or ()),
    })
    return вихід, де


def прочитати_спадок(корінь, farm_id=None):
    """ТІЛЬКИ старі носії · канонічний авторитет тут не читається.

    НАВІЩО ОКРЕМА ФУНКЦІЯ. Імпорт спадку мусить дивитись у те, що було ДО
    канонічної таблиці. Якщо він викличе загальне читання, то на другому
    прогоні побачить власний результат і «перенесе» його ще раз — із
    класами, які вже виправили руками.
    """
    return _прочитати_шляхами(корінь, farm_id, LEGACY_ШЛЯХИ)


def прочитати_ціни(корінь, farm_id=None):
    """Ціни продукції ЦЬОГО господарства · власність доводиться, не дописується.

    НАВІЩО ТАК СТРОГО. Дописати `farm_id` до рядка спільного файла — це не
    власність, а здогад: та сама культура в іншому господарстві коштує
    інакше, і підставити чужу ціну означало б оцінити недобір чужими
    грошима. Тому власність ВСТАНОВЛЮЄТЬСЯ лише двома способами:

        1 · файл лежить у теці самого господарства;
        2 · рядок спільного файла САМ називає своє господарство.

    Інакше рядок читається, зберігається й позначається
    `NOT_ESTABLISHED` — і до оцінювання не допускається.
    """
    # ОДИН АВТОРИТЕТ СПЕРШУ. Решта шляхів лишається для господарств, яким
    # таблицю ще не завели: вони читаються так само строго.
    з_авторитету, де = _з_авторитету(корінь, farm_id)
    if з_авторитету:
        власності = sorted({з["farm_ownership"] for з in з_авторитету.values()})
        return з_авторитету, {
            "farm": farm_id,
            "source_file": де.get("path"),
            "source_kind": "farm_price_authority",
            "exists": True,
            "rows": де.get("records", 0),
            "crops_with_a_price": sorted(з_авторитету),
            "farm_ownership_states": власності,
            "farm_ownership_established": власності == ["ESTABLISHED"],
            "price_annotated_with_the_requested_farm_is_not_ownership": True,
            "authority": де.get("authority"),
            "active_reference_states": де.get("active_reference_states"),
            "revisions": де.get("revisions"),
            "working_presentation": "ex VAT (Owner decision 2026-10-08)",
            "competing_authority_used": False,
            "old_price_book_used": False,
            "fingerprint": відпечаток_джерел(корінь, farm_id),
        }

    return _прочитати_шляхами(корінь, farm_id, ШЛЯХИ_ЦІН)


def _прочитати_шляхами(корінь, farm_id, шляхи):
    """Обхід носіїв у заданому порядку · ті самі ворота власності."""
    спроби = []
    таблиця = {}
    for джерело, частини in шляхи:
        частини = tuple(ч.format(farm=farm_id or "") for ч in частини)
        if not all(частини):
            continue
        шлях = os.path.join(корінь, *частини)
        наявний = os.path.exists(шлях)
        спроби.append({"kind": джерело, "path": шлях, "exists": наявний})
        if not наявний or таблиця:
            continue
        try:
            with io.open(шлях, encoding="utf-8") as ф:
                рядки = json.load(ф) or []
        except (OSError, ValueError) as біда:
            спроби[-1]["error"] = "%s: %s" % (type(біда).__name__, біда)
            continue
        спроби[-1]["rows"] = len(рядки)
        for р in рядки:
            if not isinstance(р, dict):
                continue
            оголошене = (р.get("господарство") or р.get("farm")
                         or р.get("farm_id"))
            if джерело == "farm_directory":
                власність = "ESTABLISHED"
            elif оголошене and farm_id and str(оголошене) == str(farm_id):
                власність = "ESTABLISHED"
            elif оголошене:
                власність = "BELONGS_TO_ANOTHER_FARM"
            else:
                власність = "NOT_ESTABLISHED"
            запис = _рядок_у_запис(р, farm_id, джерело, шлях, власність)
            культура = запис.get("crop")
            if not культура or _число(запис.get("price_uah_t")) is None:
                continue
            if власність == "BELONGS_TO_ANOTHER_FARM":
                # Чужа ціна не кладеться в таблицю цього господарства взагалі.
                continue
            таблиця[str(культура).strip()] = запис
        спроби[-1]["used"] = bool(таблиця)
    вибране = next((с for с in спроби if с.get("used")), None)
    власності = sorted({з["farm_ownership"] for з in таблиця.values()})
    return таблиця, {
        "farm": farm_id,
        "searched": спроби,
        "source_file": (вибране or {}).get("path"),
        "source_kind": (вибране or {}).get("kind"),
        "exists": bool(вибране),
        "rows": (вибране or {}).get("rows", 0),
        "crops_with_a_price": sorted(таблиця),
        "farm_ownership_states": власності,
        "farm_ownership_established": власності == ["ESTABLISHED"],
        "price_annotated_with_the_requested_farm_is_not_ownership": True,
        "authority": "farm crop price table",
        "competing_authority_used": False,
        "old_price_book_used": False,
        "fingerprint": відпечаток(спроби),
    }


def відпечаток_джерел(корінь, farm):
    """Відпечаток УСІХ шляхів ціни цього господарства · один на всіх.

    НАВІЩО СПІЛЬНИЙ. Провенанс таблиці й ключ кешу мусять рахувати той
    самий відпечаток, інакше читач бачить два різні числа про одне й те
    саме, і жодне не можна перевірити.
    """
    спроби = []
    for джерело, частини in ШЛЯХИ_ЦІН:
        частини = tuple(ч.format(farm=farm or "") for ч in частини)
        if not all(частини):
            continue
        шлях = os.path.join(корінь, *частини)
        спроби.append({"kind": джерело, "path": шлях,
                       "exists": os.path.exists(шлях)})
    return відпечаток(спроби)


def відпечаток(спроби):
    """Відпечаток джерел ціни · щоб кеш не віддавав стару ціну як свіжу.

    ЗА ВМІСТОМ, А НЕ ЗА ЧАСОМ ПРАВКИ. Час правки має роздільність секунди,
    і правка в межах тієї ж секунди лишалась невидимою; розмір теж не
    змінюється, коли 7000 стає 9500. Тому тут хеш САМОГО ВМІСТУ.
    """
    import hashlib

    частини = []
    for с in спроби:
        if not с.get("exists"):
            частини.append("%s:absent" % с["path"])
            continue
        try:
            with open(с["path"], "rb") as ф:
                вміст = ф.read()
            частини.append("%s:%d:%s" % (
                с["path"], len(вміст),
                hashlib.sha256(вміст).hexdigest()[:32]))
        except OSError:
            частини.append("%s:unreadable" % с["path"])
    return hashlib.sha256("|".join(частини).encode("utf-8")).hexdigest()[:16]


def ворота_ціни(запис, культура):
    """Чи ця ціна має право оцінювати недобір. Відмова називає ПОЛЯ.

    Жодного «майже достатньо»: якщо бракує ПДВ або базису, число множити
    не можна, бо невідомо, що саме воно означає.
    """
    if запис is None:
        return {
            "state": НЕМА_ЦІНИ, "eligible": False, "crop": культура,
            "missing_fields": list(ОБОВʼЯЗКОВІ_ПОЛЯ),
            "why": "the farm price table has no record for this crop",
            "no_fallback_crop_used": True,
            "no_web_fetch_performed": True,
        }
    # 1 · ВЛАСНІСТЬ. Анотація запитаним господарством власністю не є.
    власність = запис.get("farm_ownership")
    if власність != "ESTABLISHED":
        return {
            "state": ВЛАСНІСТЬ_НЕ_ДОВЕДЕНА, "eligible": False,
            "crop": культура,
            "farm_ownership": власність,
            "declared_farm": запис.get("declared_farm"),
            "source_kind": запис.get("source_kind"),
            "missing_fields": ["farm ownership of the price record"],
            "why": ("the price record does not establish which farm it "
                    "belongs to: it lies in the shared database and names no "
                    "farm, so attaching it to this farm would be a guess"),
            "no_fallback_crop_used": True,
            "no_web_fetch_performed": True,
            "owner_decision_required": (
                "put the price table in the farm directory, or declare the "
                "farm inside each shared price row"),
        }
    # 2 · ЗНАЧЕННЯ. Ціна мусить бути додатною, дата — названою.
    ціна = _число(запис.get("price_uah_t"))
    негаразди = []
    if ціна is None or ціна <= 0:
        негаразди.append("price_uah_t must be a positive number")
    дата = str(запис.get("as_of_date") or "").strip()
    if len(дата) < 10 or дата[4] != "-" or дата[7] != "-":
        негаразди.append("as_of_date must be an ISO date (YYYY-MM-DD)")
    клас = str(запис.get("price_class") or "").strip()
    if клас.upper() == КЛАС_НЕВІДОМИЙ:
        негаразди.append("price_class is %s: an unknown class is not a "
                         "supported class" % КЛАС_НЕВІДОМИЙ)
    if негаразди:
        return {
            "state": ЗНАЧЕННЯ_НЕПРИДАТНЕ, "eligible": False,
            "crop": культура, "problems": негаразди,
            "missing_fields": [],
            "why": "; ".join(негаразди),
            "no_fallback_crop_used": True,
            "no_web_fetch_performed": True,
        }
    # 3 · ПОВНОТА ПРОВЕНАНСУ.
    бракує = [п for п in ОБОВʼЯЗКОВІ_ПОЛЯ
              if запис.get(п) in (None, "") or not str(запис[п]).strip()]
    if бракує:
        return {
            "state": ПРОВЕНАНС_НЕПОВНИЙ, "eligible": False, "crop": культура,
            "missing_fields": бракує,
            "present_fields": {п: запис.get(п) for п in ОБОВʼЯЗКОВІ_ПОЛЯ
                               if п not in бракує},
            "why": ("the price exists but its provenance is incomplete: a "
                    "number whose VAT status, delivery basis, class or "
                    "snapshot is undeclared cannot be multiplied into a "
                    "canonical historical value"),
            "no_fallback_crop_used": True,
            "no_web_fetch_performed": True,
            "owner_decision_required": (
                "declare %s for the farm crop price table, or state that no "
                "UAH valuation is authorised" % ", ".join(бракує)),
        }
    return {
        "state": ОЦІНЕНО, "eligible": True, "crop": культура,
        "missing_fields": [],
        "price_uah_t": str(_число(запис["price_uah_t"])),
        "as_of_date": запис["as_of_date"],
        "source": запис["source"],
        "vat_status": запис["vat_status"],
        "delivery_basis": запис["delivery_basis"],
        "price_class": запис["price_class"],
        "snapshot_version": запис["snapshot_version"],
        "farm": запис.get("farm"),
        "farm_ownership": власність,
        "source_kind": запис.get("source_kind"),
        "no_fallback_crop_used": True,
        "no_web_fetch_performed": True,
    }


def підстава_оцінювання(ворота):
    """`ValuationBasis` канонічного леджера — із реальної ціни, не з нуля."""
    from app.core import canonical_money_ledger as Л

    if not ворота.get("eligible"):
        return None
    return Л.ValuationBasis(
        currency=ВАЛЮТА,
        valuation_method=МЕТОД_ОЦІНЮВАННЯ,
        price_source="%s · %s · %s" % (ворота["source"],
                                       ворота["delivery_basis"],
                                       ворота["vat_status"]),
        price_date=str(ворота["as_of_date"]),
        price=decimal.Decimal(ворота["price_uah_t"]))


def оцінити_недобір(знак, ворота, атрибуція=None):
    """Валова вартість історичного недобору · фізика × ціна тієї ж культури.

    ЩО ЦЕ НЕ Є. Не втрачений прибуток. Не вартість дії. Не майбутній
    виграш. Перевищення еталона тут НЕ оцінюється відʼємними грошима: воно
    лишається фізичним фактом.

    ТОЖСАМІСТЬ. Якщо атрибуція P2 присутня, суворо атрибутована частина й
    нічия оцінюються тією самою ціною й мусять скластися в придатний
    недобір до копійки. Це єдина сума, яка тут обовʼязкова.
    """
    недобір = знак.get("shortfall_t_ha")
    перевищення = знак.get("outperformance_t_ha")
    придатний = bool(знак.get("reference_money_eligible")
                     and знак.get("shortfall_money_ready"))
    вихід = {
        "currency": ВАЛЮТА,
        "valuation_method": МЕТОД_ОЦІНЮВАННЯ,
        "what_this_is": ("gross value of the physical yield shortfall at the "
                         "same-crop reference price"),
        "what_this_is_not": ["lost net profit", "cost of an action",
                             "expected future gain", "ROI", "payback"],
        "price_gate": ворота,
        "reference_money_eligible": знак.get("reference_money_eligible"),
        "shortfall_money_ready": знак.get("shortfall_money_ready"),
        "eligible_physical_shortfall_t_ha": недобір if придатний else None,
        "physical_shortfall_t_ha": недобір,
        "physical_outperformance_t_ha": перевищення,
        "outperformance_valued_as_negative_loss": False,
        "gross_shortfall_value_uah_per_ha": None,
        "state": None,
    }
    if (перевищення or 0) > 0 and not (недобір or 0) > 0:
        вихід["state"] = ПЕРЕВИЩЕННЯ
        вихід["why"] = ("the field performed above its reference: there is no "
                        "shortfall to value, and outperformance is not a "
                        "negative loss")
        return вихід
    if not придатний:
        вихід["state"] = НЕПРИДАТНИЙ_ЕТАЛОН
        вихід["why"] = ("the reference of this field-season is diagnostic only "
                        "or its shortfall is not money-ready: a diagnostic "
                        "reference does not become canonical historical money")
        return вихід
    if not (недобір or 0) > 0:
        вихід["state"] = НЕМА_НЕДОБОРУ
        вихід["why"] = "no physical shortfall to value"
        return вихід
    if not ворота.get("eligible"):
        вихід["state"] = ворота["state"]
        вихід["why"] = ворота["why"]
        вихід["missing_price_fields"] = ворота.get("missing_fields")
        вихід["physical_estimate_preserved"] = True
        return вихід

    ціна = decimal.Decimal(ворота["price_uah_t"])
    т = decimal.Decimal(str(недобір))
    валова = (т * ціна).quantize(decimal.Decimal("0.01"))
    вихід["state"] = ОЦІНЕНО
    вихід["gross_shortfall_value_uah_per_ha"] = str(валова)
    вихід["price_uah_t"] = str(ціна)
    if атрибуція:
        суворо = атрибуція.get("strict_attributed_t_ha")
        нічия = атрибуція.get("strict_unattributed_t_ha")
        if суворо is not None and нічия is not None:
            # ТОЧНО ДО КОПІЙКИ, І БЕЗ ПРИПИСУВАННЯ ОКРУГЛЕННЯ ПРИЧИНІ.
            #
            # Оголошена політика: кожна частина множиться на ціну й
            # округлюється до копійки ПІВ-ВГОРУ; нічия потім дістається
            # ВІДНІМАННЯМ від валової. Тому сума збігається з валовою
            # ТОЧНО за побудовою, а різниця округлення лишається в нічиїй —
            # там, де вона нічого не стверджує про причину.
            політика = decimal.ROUND_HALF_UP
            с = (decimal.Decimal(str(суворо)) * ціна).quantize(
                decimal.Decimal("0.01"), rounding=політика)
            н = валова - с
            вихід["strict_attributed_value_uah_per_ha"] = str(с)
            вихід["unattributed_value_uah_per_ha"] = str(н)
            вихід["rounding_policy"] = {
                "unit": "0.01 UAH",
                "mode": "ROUND_HALF_UP",
                "attributed_rounded_then_unattributed_by_subtraction": True,
                "rounding_difference_allocated_to_a_cause": False,
                "why": ("a rounding remainder says nothing about a cause, so "
                        "it stays in the unattributed remainder"),
            }
            вихід["ledger_identity_holds"] = (с + н) == валова
            вихід["ledger_identity"] = ("strict attributed + unattributed = "
                                        "eligible historical shortfall")
            вихід["ledger_identity_tolerance_uah"] = "0.00"
            вихід["strict_attributed_t_ha"] = суворо
            вихід["unattributed_t_ha"] = нічия
            # Фізичний розклад лишається авторитетним і недоторканим.
            вихід["physical_decomposition_authority"] = (
                "Cause Attribution P2 · unchanged")
    return вихід


def оцінити_фізичний_ефект(ефект_т_га, ворота, тип, що_це, межа_т_га=None):
    """Валова вартість ОДНОГО фізичного ефекту за ціною тієї ж культури.

    НАВІЩО ОКРЕМО. `оцінити_недобір` оцінює недобір СЕЗОНУ; тут оцінюється
    ефект ОДНОГО напряму — щоб діагностична оцінка мала гривню, не стаючи
    при цьому суворою історичною втратою. Арифметика, валюта й округлення
    ті самі: другого грошового рушія не зʼявляється.

    `тип` приходить від того, хто кличе, і їде в payload як є: цей модуль
    НЕ вирішує, чи ефект суворий, — це знає атрибуція, а не ціна.
    """
    вихід = {
        "currency": ВАЛЮТА,
        "money_type": тип,
        "what_this_is": що_це,
        "what_this_is_not": ["lost net profit", "cost of an action",
                             "a strict historical booking unless the caller "
                             "says so", "ROI", "payback"],
        "valuation_method": МЕТОД_ОЦІНЮВАННЯ,
        "price_gate": ворота,
        "physical_effect_t_ha": ефект_т_га,
        "gross_value_uah_per_ha": None,
        "state": None,
    }
    if ефект_т_га is None:
        вихід["state"] = "NO_PHYSICAL_EFFECT_TO_VALUE"
        вихід["why"] = "the direction reports no computed physical effect"
        return вихід
    величина = _число(ефект_т_га)
    if величина is None:
        вихід["state"] = ЗНАЧЕННЯ_НЕПРИДАТНЕ
        вихід["why"] = "the physical effect is not a number"
        return вихід
    # `_число` цього модуля віддає `Decimal`: допуски теж десяткові, інакше
    # порівняння з float падає замість того, щоб порахувати.
    допуск = decimal.Decimal("1e-9")
    if величина < 0:
        # Відʼємний ефект тут не стає відʼємними грошима автоматично:
        # знак належить напряму, а не ціні.
        вихід["state"] = "NEGATIVE_PHYSICAL_EFFECT_NOT_VALUED_HERE"
        вихід["why"] = ("a negative physical effect is a favorable fact, not "
                        "a negative loss: the sign stays with the direction")
        return вихід
    if abs(величина) <= decimal.Decimal("1e-12"):
        вихід["state"] = "COMPUTED_ZERO"
        вихід["gross_value_uah_per_ha"] = "0.00"
        вихід["why"] = ("a computed zero effect is worth zero, and that is a "
                        "number, not a missing value")
        return вихід
    # КОНВЕРТ. Діагностичний ефект НЕ має права перевищити фізичний
    # недобір сезону: інакше напрям «пояснив» більше, ніж сталося.
    if межа_т_га is not None:
        стеля = _число(межа_т_га)
        if стеля is not None and величина - стеля > допуск:
            вихід["state"] = "EFFECT_EXCEEDS_THE_PHYSICAL_ENVELOPE"
            вихід["why"] = ("the effect is larger than the physical shortfall "
                            "of this field-season: it is not valued, and the "
                            "physical estimate is preserved")
            вихід["physical_envelope_t_ha"] = межа_т_га
            вихід["physical_estimate_preserved"] = True
            return вихід
        вихід["physical_envelope_t_ha"] = межа_т_га
    if not ворота.get("eligible"):
        вихід["state"] = ворота["state"]
        вихід["why"] = ворота["why"]
        вихід["missing_price_fields"] = ворота.get("missing_fields")
        вихід["physical_estimate_preserved"] = True
        return вихід
    ціна = decimal.Decimal(ворота["price_uah_t"])
    валова = (decimal.Decimal(str(величина)) * ціна).quantize(
        decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP)
    вихід["state"] = ОЦІНЕНО
    вихід["gross_value_uah_per_ha"] = str(валова)
    вихід["price_uah_t"] = str(ціна)
    return вихід


def _валова_за_ціною(величина, ціна):
    """Одна й та сама арифметика для центру та для межі діапазону.

    ОКРЕМОЇ ФУНКЦІЇ ТУТ ПОТРЕБУЄ НЕ СТИЛЬ, А МЕЖА. Якщо центр і межі
    рахуються двома різними виразами, зʼявляється другий калькулятор
    грошей — рівно те, що заборонено. Тому множення на ціну й
    квантування живуть в одному місці.

    ОКРУГЛЕННЯ. `ROUND_HALF_UP`, як оголошено в `специфікація()` і як
    вже рахують `оцінити_недобір` та `оцінити_фізичний_ефект`.
    """
    return (decimal.Decimal(str(величина)) * ціна).quantize(
        decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP)


def _діапазон_сценарію(невизначеність, ціна):
    """Межі умовної валової вартості в грн/га · з уже чинних меж моделі.

    НІЧОГО НЕ ВИГАДУЄТЬСЯ. Межа зʼявляється в гривні ЛИШЕ тоді, коли
    модель уже віддала її в тоннах. Немає інтервалу — немає й діапазону
    (а не нуль і не вигадані кінці). Межа є, але не оцінюється
    (не число, відʼємна) — вона лишається `null` із названою причиною,
    бо «не порахували» і «нуль» — різні відповіді.

    НУЛЬ — ЦЕ ЧИСЛО. Якщо модель сама каже, що нижня межа відгуку
    нульова (а для некаліброваної пари культур це чесна нижня
    чутливість), то нижня межа грошей дорівнює `0.00`, і це значення,
    а не відсутність значення.
    """
    інтервал = (невизначеність or {}).get("interval_t_ha")
    if not isinstance(інтервал, dict) or not інтервал:
        return None, НЕМА_ДІАПАЗОНУ
    вихід = {}
    причини = {}
    for межа in ("low", "central", "high"):
        if межа not in інтервал:
            continue
        величина = _число(інтервал[межа])
        if величина is None:
            вихід[межа] = None
            причини[межа] = ("the model's own bound is not a number: the "
                             "money bound is not calculated, and that is "
                             "not zero")
            continue
        if величина < 0:
            # Відʼємна межа відгуку означає «може бути й гірше». Це
            # фізичний факт сценарію, але відʼємної валової вартості
            # приросту тут не буває: знак належить напряму, не ціні.
            вихід[межа] = None
            причини[межа] = ("the model's own bound is negative: a gross "
                             "prospective value is not stated as negative "
                             "money, and the physical bound is preserved")
            continue
        вихід[межа] = str(_валова_за_ціною(величина, ціна))
    if not вихід:
        return None, НЕМА_ДІАПАЗОНУ
    return вихід, причини or None


def оцінити_сценарій(сцен, ворота):
    """Валова прогнозна вартість умовного ΔY · для планування, не для бюджету.

    СУВОРО ОКРЕМО ВІД ІСТОРІЇ. Це не повернення історичної втрати, а
    вартість приросту, який МОЖЕ дати названа дія за названою моделлю.
    Витрат, норм і чистого прибутку тут немає — вони в шарі планування.
    """
    дельта = сцен.get("conditional_delta_y")
    вихід = dict(сцен)
    вихід["preplanning_gross_uah_per_ha"] = None
    # G1 · ДІАПАЗОН ОГОЛОШЕНИЙ ЗАВЖДИ, НАВІТЬ КОЛИ ЙОГО НЕМА. Інакше
    # екран не відрізнив би «діапазону не порахували» від «поля такого
    # не існує» і домалював би межі сам.
    вихід["preplanning_gross_range_uah_per_ha"] = None
    вихід["preplanning_gross_range_state"] = None
    вихід["preplanning_gross_range_is_a_probability"] = False
    вихід["preplanning_gross_range_meaning"] = (
        "sensitivity of this scenario to the response model's own stated "
        "bounds, valued at the SAME crop price as the central amount: it is "
        "not a probability, not a confidence interval for this field, and "
        "not a guaranteed minimum")
    вихід["preplanning_gross_range_computed_by"] = (
        "the single crop-price authority · app/core/напрями/гроші.py")
    вихід["ui_must_not_multiply_bounds_by_price"] = True
    вихід["preplanning_price_gate"] = ворота
    вихід["is_recovered_historical_shortfall"] = False
    вихід["includes_input_cost"] = False
    вихід["is_a_net_budget"] = False
    if дельта is None:
        вихід["preplanning_state"] = "NO_CONDITIONAL_DELTA_Y"
        return вихід
    # ГОРИЗОНТ ОБОВʼЯЗКОВИЙ. Вартість приросту без сказаного «за який
    # період» — це число без змісту; фізичний ΔY при цьому лишається.
    if not (сцен.get("horizon") or "").strip() if isinstance(
            сцен.get("horizon"), str) else not сцен.get("horizon"):
        вихід["preplanning_state"] = НЕМА_ГОРИЗОНТУ
        вихід["why"] = ("the scenario declares no horizon: a gross value "
                        "without a period is not a value")
        вихід["physical_estimate_preserved"] = True
        return вихід
    # МЕТОД МУСИТЬ БУТИ СУМІСНИЙ. Позначена гіпотеза не оцінюється.
    if сцен.get("valuation_eligible") is False:
        вихід["preplanning_state"] = (сцен.get("blocked_reason")
                                     or "SCENARIO_NOT_VALUATION_ELIGIBLE")
        вихід["why"] = ("the scenario is a marked hypothesis: its response "
                        "is not method-compatible, so it is not valued")
        вихід["physical_estimate_preserved"] = True
        return вихід
    if not ворота.get("eligible"):
        вихід["preplanning_state"] = ворота["state"]
        вихід["preplanning_missing_price_fields"] = ворота.get("missing_fields")
        вихід["physical_estimate_preserved"] = True
        return вихід
    ціна = decimal.Decimal(ворота["price_uah_t"])
    валова = _валова_за_ціною(дельта, ціна)
    вихід["preplanning_state"] = ОЦІНЕНО
    вихід["preplanning_gross_uah_per_ha"] = str(валова)
    вихід["preplanning_price_uah_t"] = str(ціна)
    # ── G1 · МЕЖІ МОДЕЛІ ТЕПЕР ЧИТАЮТЬСЯ В ГРИВНІ ───────────────────────
    # Та сама ціна, те саме округлення, той самий авторитет. Ціна не
    # відчинилась — сюда ми не доходимо, і жодної межі в гривні не
    # зʼявляється.
    діапазон, чому = _діапазон_сценарію(сцен.get("uncertainty"), ціна)
    вихід["preplanning_gross_range_uah_per_ha"] = діапазон
    if діапазон is None:
        вихід["preplanning_gross_range_state"] = НЕМА_ДІАПАЗОНУ
        вихід["preplanning_gross_range_why"] = (
            "this response model states no sensitivity interval in t/ha, so "
            "no money bounds are fabricated for it")
    else:
        вихід["preplanning_gross_range_state"] = ОЦІНЕНО
        if isinstance(чому, dict):
            вихід["preplanning_gross_range_blocked_bounds"] = чому
        # ЦЕНТР ДІАПАЗОНУ Й ГОЛОВНА СУМА — ОДНЕ ЧИСЛО. Якщо модель дала
        # інший центр, ніж оцінений `conditional_delta_y`, читач має це
        # побачити, а не здогадуватись.
        вихід["preplanning_gross_range_central_matches_headline"] = (
            діапазон.get("central") == вихід["preplanning_gross_uah_per_ha"])
    return вихід


def специфікація():
    return {
        "version": ВЕРСІЯ,
        "currency": ВАЛЮТА,
        "valuation_method": МЕТОД_ОЦІНЮВАННЯ,
        "required_price_provenance": list(ОБОВʼЯЗКОВІ_ПОЛЯ),
        "price_authority": "farm crop price table (per farm)",
        "old_price_book_is_an_authority_here": False,
        "old_price_book": "app/core/money.py · довідник_цін.json · budget "
                          "layer only: materials, works, machinery",
        "fallback_crop_price_used": False,
        "web_price_fetch_performed": False,
        "zero_substituted_for_an_unknown_price": False,
        "valuation_states": [ОЦІНЕНО, НЕМА_ЦІНИ, ПРОВЕНАНС_НЕПОВНИЙ,
                             ВЛАСНІСТЬ_НЕ_ДОВЕДЕНА, ЗНАЧЕННЯ_НЕПРИДАТНЕ,
                             НЕПРИДАТНИЙ_ЕТАЛОН, НЕМА_НЕДОБОРУ, ПЕРЕВИЩЕННЯ],
        "price_farm_ownership_required": True,
        "annotating_a_shared_price_with_the_farm_is_not_ownership": False,
        "unknown_price_class_is_supported": False,
        "rounding_policy": {"unit": "0.01 UAH", "mode": "ROUND_HALF_UP",
                            "exact_to_the_cent": True,
                            "rounding_difference_allocated_to_a_cause": False},
        "preplanning_requires_a_horizon": True,
        # G1 · діапазон у гривні рахує ЦЕЙ модуль, не екран.
        "preplanning_gross_range_supported": True,
        "preplanning_gross_range_source": ("the response model's own "
                                           "uncertainty.interval_t_ha"),
        "preplanning_gross_range_is_a_probability": False,
        "preplanning_gross_range_is_a_guaranteed_minimum": False,
        "preplanning_gross_range_fabricated_when_absent": False,
        "ui_must_not_multiply_bounds_by_price": True,
        "preplanning_requires_method_compatibility": True,
        "gross_shortfall_is_lost_net_profit": False,
        "outperformance_valued_as_negative_loss": False,
        "diagnostic_reference_becomes_canonical_money": False,
        "historical_and_prospective_are_separate_calculations": True,
        "ledger_identity_required": ("strict attributed + unattributed = "
                                     "eligible historical shortfall"),
    }
