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
# Еталон, відтворений із доступного джерела, але з іншим відпечатком, ніж
# прийнятий. Фізична діагностика лишається; канонічні гроші — ні.
ЕТАЛОН_ПОПЕРЕДНІЙ = "REFERENCE_IS_A_PROVISIONAL_REPLAY_NOT_THE_ACCEPTED_SNAPSHOT"
ЕТАЛОН_НЕ_ПЕРЕВІРЕНИЙ = "ACCEPTED_Y4_NOT_VERIFIED"
ФАКТИЧНИЙ_КОНФЛІКТ = "Y0_FACTUAL_YIELD_CONTRADICTS_THE_Y4_SEAM"
# ЄДИНИЙ КЛАС ЕТАЛОНА, ЩО ВІДКРИВАЄ КАНОНІЧНІ ГРОШІ.
#
# Перелік дозволених, а не перелік заборонених. Раніше ворота
# закривались на ОДИН відомий рядок відтвореного еталона, тому будь-який
# новий або невідомий клас проходив як придатний: ворота відмовляли
# ВІДКРИТИМИ. Тепер відкриває лише позитивна звірка з прийнятим
# знімком, а все інше — зокрема невідоме — лишається закритим.
ЕТАЛОН_ДЛЯ_КАНОНІЧНИХ_ГРОШЕЙ = "ACCEPTED_Y4_SNAPSHOT"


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

    Для оцінювання береться РОБОЧА ціна з ПДВ (К.9; DEC-186 п. 7, БЮД-66):
    подача без ПДВ 2026-10-08 — замінено. Активний рядок на культуру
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
        # К.9 (БЮД-61, 64, 66; DEC-186 п. 7): робоча ціна — З ПДВ; подача «без ПДВ» 2026-10-08 — замінено.
        робоча, подача = Ц.робоча_ціна(рядок)
        вихід[культура] = {
            "crop": культура,
            # Оцінюємо РОБОЧОЮ ціною з ПДВ, і саме вона їде в леджер.
            "price_uah_t": робоча,
            "quoted_price_uah_t": рядок.get("price_uah_t"),
            "as_of_date": рядок.get("quote_date"),
            "source": рядок.get("source"),
            "source_url": рядок.get("source_url"),
            "vat_status": ("VAT inclusive (working presentation)" if робоча is not None
                           else None),
            "working_price_basis": подача.get("basis"),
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
        "fingerprint": відпечаток(спроби, корінь),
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
    return відпечаток(спроби, корінь)


def _шлях_у_відпечатку(шлях, корінь):
    """Шлях відносно кореня картотеки, з «/» (ПР-1): той самий корінь, записаний інакше (відносний `робота`,
    коротке імʼя Windows), — той самий відпечаток, тож написання шляху не робить ціни застарілими."""
    if корінь is None:
        return шлях
    try:
        return os.path.relpath(шлях, корінь).replace(os.sep, "/")
    except ValueError:      # інший диск — лишається повний шлях
        return шлях


def відпечаток(спроби, корінь=None):
    """Відпечаток джерел ціни · щоб кеш не віддавав стару ціну як свіжу.

    ЗА ВМІСТОМ, А НЕ ЗА ЧАСОМ ПРАВКИ. Час правки має роздільність секунди,
    і правка в межах тієї ж секунди лишалась невидимою; розмір теж не
    змінюється, коли 7000 стає 9500. Тому тут хеш САМОГО ВМІСТУ.
    Шлях у відпечатку — відносно кореня картотеки (`корінь`), не рядок повного шляху.
    """
    import hashlib

    частини = []
    for с in спроби:
        шлях = _шлях_у_відпечатку(с["path"], корінь)
        if not с.get("exists"):
            частини.append("%s:absent" % шлях)
            continue
        try:
            with open(с["path"], "rb") as ф:
                вміст = ф.read()
            частини.append("%s:%d:%s" % (
                шлях, len(вміст),
                hashlib.sha256(вміст).hexdigest()[:32]))
        except OSError:
            частини.append("%s:unreadable" % шлях)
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
            # ── СЦЕНАРНА ЦІНА · ОКРЕМО Й ПІДПИСАНО ───────────────────
            #
            # Координатор #6114777182 §3 дозволяє показувати умовну
            # гривню ОКРЕМИМ сценарієм, доки канонічна лишається
            # `null`. Котирування тут УЖЕ прочитане — воно просто не
            # належить цьому господарству доведено. Тому воно віддається
            # НЕ як гроші, а як сценарний вхід із власним підписом.
            #
            # Канонічні гроші від цього не зрушуються: `eligible` вище
            # лишається `False`, і жоден канонічний конверт цього числа
            # не бачить.
            "hypothetical_price_scenario": {
                "price_class": "HYPOTHETICAL_PRICE_SCENARIO",
                "price_uah_t": запис.get("price_uah_t"),
                "as_of_date": запис.get("as_of_date"),
                "source": запис.get("source"),
                "source_kind": запис.get("source_kind"),
                "crop": культура,
                "is_farm_actual_money": False,
                "is_canonical_envelope_money": False,
                "is_money_eligible": False,
                "may_not_be_booked_in_p2": True,
                "why_it_is_only_a_scenario": (
                    "the quote exists and was read, but nothing establishes "
                    "that it belongs to this farm. It may scale a scenario "
                    "and it may never stand as this farm's realised price"),
                "no_fallback_crop_used": True,
                "no_web_fetch_performed": True,
            },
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
        "source_url": запис.get("source_url"),
        "quoted_price_uah_t": запис.get("quoted_price_uah_t"),
        "vat_status": запис["vat_status"],
        "source_vat_treatment": запис.get("source_vat_treatment"),
        "ex_vat_basis": запис.get("ex_vat_basis"),
        "ex_vat_assumption": запис.get("ex_vat_assumption"),
        "vat_rate": запис.get("vat_rate"),
        "delivery_basis": запис["delivery_basis"],
        "price_class": запис["price_class"],
        "quality_terms": запис.get("quality_terms"),
        "is_an_actual_farm_sale": запис.get("is_an_actual_farm_sale"),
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
        # СХЕМА НЕ ЗАЛЕЖИТЬ ВІД ТОГО, ЯКІ ВОРОТА ЗАКРИЛИСЬ.
        #
        # Раніше ключі леджера зʼявлялись ЛИШЕ на оціненому шляху, тому
        # читач, який питав `ledger_identity_holds`, отримував KeyError
        # рівно тоді, коли гроші були закриті — тобто в найчастішому
        # реальному стані. Числа немає → ключ є й дорівнює None: «невідомо»
        # має імʼя, а не виняток.
        "strict_attributed_value_uah_per_ha": None,
        "unattributed_value_uah_per_ha": None,
        "strict_attributed_t_ha": None,
        "unattributed_t_ha": None,
        "price_uah_t": None,
        "ledger_identity_holds": None,
        "ledger_identity_is_asserted_only_when_valued": True,
    }
    if (перевищення or 0) > 0 and not (недобір or 0) > 0:
        вихід["state"] = ПЕРЕВИЩЕННЯ
        вихід["why"] = ("the field performed above its reference: there is no "
                        "shortfall to value, and outperformance is not a "
                        "negative loss")
        return вихід
    # A stored canonical Y4 shortfall that materially contradicts the
    # recomputed Y0-vs-Y4-reference shortfall is never money-authoritative.
    # This is an explicit, typed failure independent from mere low evidence.
    if знак.get("y4_stored_shortfall_conflict") is True:
        вихід["state"] = "Y4_STORED_SHORTFALL_CONFLICT"
        вихід["why"] = (
            "the stored Y4 physical shortfall conflicts with the shortfall "
            "recomputed from canonical Y0 yield and the Y4 reference: "
            "historical money is blocked, while physical values survive")
        вихід["stored_shortfall_t_ha"] = знак.get(
            "stored_physical_shortfall_t_ha")
        вихід["physical_estimate_preserved"] = True
        вихід["strict_attribution_disabled_due_to_conflict"] = True
        return вихід
    # ВІДТВОРЕНИЙ ЕТАЛОН НЕ СТАЄ АВТОРИТЕТОМ. Якщо прогін відтворив еталон
    # із доступного джерела й відпечаток не збігся з прийнятим, канонічна
    # історична вартість не рахується: фізичне число лишається, гроші — ні.
    if not придатний:
        вихід["state"] = НЕПРИДАТНИЙ_ЕТАЛОН
        вихід["why"] = ("the reference of this field-season is diagnostic only "
                        "or its shortfall is not money-ready: a diagnostic "
                        "reference does not become canonical historical money")
        return вихід
    # ПОРЯДОК ВОРІТ НЕ ВИПАДКОВИЙ.
    #
    # Обидві перевірки закривають гроші, тому порядок вирішує лише те,
    # ЯКУ причину побачить читач. Конкретна фізична причина («еталон
    # цього поле-сезону діагностичний») корисніша за глобальний стан
    # прогону, тому вона йде першою. Звірка прийнятого знімка стоїть
    # далі — але однаково ПЕРЕД будь-якою оцінкою, тому канонічні
    # гроші без позитивної звірки не відкриваються жодним шляхом.
    # СУПЕРЕЧЛИВИЙ ФАКТ НЕ ОЦІНЮЄТЬСЯ ГРОШИМА.
    #
    # Якщо шов Y4 цього рядка каже одне, а фактичний урожай Y0 — інше,
    # невідомо, на якому з двох чисел стоїть недобір. Фізичний факт
    # лишається (він Y0), діагностика лишається, канонічна історична
    # вартість — ні: вона не вгадує, яке джерело істинне.
    if знак.get("historical_money_blocked_due_to_factual_conflict"):
        вихід["state"] = ФАКТИЧНИЙ_КОНФЛІКТ
        вихід["y0_actual_t_ha"] = знак.get("y0_actual_t_ha")
        вихід["y4_embedded_actual_t_ha"] = знак.get(
            "y4_embedded_actual_t_ha")
        вихід["physical_estimate_preserved"] = True
        вихід["why"] = ("the Y0 factual yield of this row contradicts the "
                        "Y4 seam actual: the factual authority is Y0 and "
                        "stays on screen, but canonical historical money is "
                        "not computed on a contradicted row")
        return вихід
    клас_еталона = знак.get("reference_class")
    if клас_еталона != ЕТАЛОН_ДЛЯ_КАНОНІЧНИХ_ГРОШЕЙ:
        вихід["state"] = (
            ЕТАЛОН_ПОПЕРЕДНІЙ
            if клас_еталона == "PROVISIONAL_REPLAY_NOT_THE_ACCEPTED_SNAPSHOT"
            else ЕТАЛОН_НЕ_ПЕРЕВІРЕНИЙ)
        вихід["reference_class"] = клас_еталона
        вихід["reference_snapshot"] = знак.get("reference_snapshot")
        вихід["physical_estimate_preserved"] = True
        вихід["only_a_verified_accepted_snapshot_opens_this_gate"] = True
        вихід["why"] = (
            "the reference of this run was reproduced from the available "
            "source and its fingerprint is not the accepted one: the "
            "physical shortfall stays, the canonical historical value does "
            "not"
            if клас_еталона == "PROVISIONAL_REPLAY_NOT_THE_ACCEPTED_SNAPSHOT"
            else "no accepted Y4 snapshot identity was verified for this "
                 "run: canonical historical money is reachable only through "
                 "a positively verified accepted snapshot, so the physical "
                 "shortfall stays and the money gate does not open")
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
    валова = (т * ціна).quantize(decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP)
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


def оцінити_діагностичний_внесок(внесок, ворота):
    """Орієнтовна гривня діагностичного кандидата D1 · НЕ бронь і НЕ P2.

    ЧОМУ ОКРЕМА ФУНКЦІЯ, А НЕ ГІЛКА В `оцінити_недобір`. Валова вартість
    недобору — це КАНОНІЧНЕ історичне число конверта Y4: його знаменник —
    весь придатний недобір, а його розклад належить P2. Діагностичний
    кандидат напряму — інша семантична роль: це ОРІЄНТОВНЕ пояснення
    частини того самого конверта, і воно не має права ні додаватись до
    канонічного числа, ні зменшувати нічию P2. Щоб ці дві ролі не злились
    в одну цифру, вони й рахуються окремо — тією САМОЮ ціною того самого
    господарства й тієї самої культури. Другого авторитету ціни немає.
    """
    дельта = внесок.get("effect_t_ha")
    вихід = dict(внесок)
    вихід.update({
        "currency": ВАЛЮТА,
        "valuation_method": МЕТОД_ОЦІНЮВАННЯ,
        "price_gate": ворота,
        "orientative_diagnostic_uah_per_ha": None,
        "semantic_role": "ORIENTATIVE_DIAGNOSTIC_CONTRIBUTION",
        "is_strict_historical_attribution": False,
        "is_a_p2_booking": False,
        "reduces_p2_unattributed": False,
        "adds_to_the_canonical_historical_value": False,
        "includes_input_cost": False,
        "is_a_net_budget": False,
        "second_price_authority_used": False,
        "no_fallback_crop_used": True,
        "no_web_fetch_performed": True,
    })
    if дельта is None:
        вихід["valuation_state"] = "NO_DIAGNOSTIC_PHYSICAL_ESTIMATE"
        return вихід
    # An orientative Y4-based RED amount cannot bypass the very Y4
    # reference-eligibility gate that prevents diagnostic-only comparisons
    # from being sold as actual historical money. Physical t/ha survives.
    # Той самий перелік ДОЗВОЛЕНИХ, що й у канонічних воріт: орієнтовне
    # число стоїть на тому самому еталоні, тому не може спиратись на
    # авторитет, якого канонічне число не має.
    клас = внесок.get("y4_reference_class")
    if клас is not None and клас != ЕТАЛОН_ДЛЯ_КАНОНІЧНИХ_ГРОШЕЙ:
        вихід["valuation_state"] = (
            ЕТАЛОН_ПОПЕРЕДНІЙ
            if клас == "PROVISIONAL_REPLAY_NOT_THE_ACCEPTED_SNAPSHOT"
            else ЕТАЛОН_НЕ_ПЕРЕВІРЕНИЙ)
        вихід["reference_class"] = клас
        вихід["why"] = ("the Y4 reference behind this diagnostic is not a "
                        "verified accepted snapshot: the physical effect "
                        "stays, an orientative UAH on an unaccepted "
                        "reference does not")
        вихід["physical_estimate_preserved"] = True
        вихід["canonical_reference_gate_was_respected"] = True
        return вихід
    if (внесок.get("y4_reference_money_eligible") is not True
            or внесок.get("y4_shortfall_money_ready") is not True):
        вихід["valuation_state"] = НЕПРИДАТНИЙ_ЕТАЛОН
        вихід["why"] = ("Y4 reference is not eligible for historical "
                        "monetary valuation; physical diagnostic estimate "
                        "is preserved but UAH is not calculated")
        вихід["physical_estimate_preserved"] = True
        вихід["canonical_reference_gate_was_respected"] = True
        return вихід
    if not ворота.get("eligible"):
        вихід["valuation_state"] = ворота["state"]
        вихід["missing_price_fields"] = ворота.get("missing_fields")
        вихід["physical_estimate_preserved"] = True
        вихід["why"] = ворота.get("why")
        return вихід
    ціна = decimal.Decimal(ворота["price_uah_t"])
    валова = (decimal.Decimal(str(дельта)) * ціна).quantize(
        decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP)
    вихід["valuation_state"] = ОЦІНЕНО
    вихід["orientative_diagnostic_uah_per_ha"] = str(валова)
    вихід["price_uah_t"] = str(ціна)
    return вихід


КОНТРАСТ_БЕЗ_КОМПАРАТОРА = "NO_IDENTIFIED_FEASIBLE_COMPARATOR"
КОНТРАСТ_БЕЗ_ЧИСЛА = "NO_SIGNED_PRACTICE_CONTRAST_ESTABLISHED"
СПРИЯТЛИВИЙ_КОНТРАСТ = "FAVOURABLE_PRACTICE_CONTRIBUTION_POSSIBLE_AVOIDED_LOSS"
НЕСПРИЯТЛИВИЙ_КОНТРАСТ = "UNFAVOURABLE_PRACTICE_CONTRIBUTION_POSSIBLE_NEGATIVE"


def оцінити_контраст_практики(контраст, ворота, *, площа_події_га=None):
    """ЧЕТВЕРТА семантика · ЗНАКОВИЙ контраст записаної практики.

    ЧОМУ ОКРЕМА ФУНКЦІЯ, А НЕ ГІЛКА В `оцінити_діагностичний_внесок`.
    Діагностичний кандидат відповідає на питання «яка частина недобору
    Y4 може об'яснюватись цим вибором» — його стеля і його знаменник
    належать конверту Y4, тому він і стоїть за воротами прийнятого
    еталона. Контраст практики відповідає на ІНШЕ питання: «наскільки
    записаний вибір виявився кращим або гіршим за названу здійсненну
    альтернативу». Його знаменник — ЗМІРЯНИЙ урожай цього поле-сезону,
    а не еталон, тому ворота прийнятого еталона до нього не стосуються:
    вони стережуть, щоб неприйнятий ЕТАЛОН не продавався як гроші, а тут
    еталон не бере участі взагалі.

    ЩО ЦЕ НЕ Є — і це головне.
    · НЕ канонічна історична втрата і НЕ бронь P2;
    · НЕ зменшує й НЕ збільшує недобір Y4 і НЕ виправляє еталон;
    · НЕ перевищення еталона: перевищення Y4 лишається своїм числом;
    · НЕ чистий результат, НЕ ROI, вартості насіння тут немає;
    · НЕ сумується ні з канонічним конвертом, ні з орієнтовним
      масштабом, ні з майбутнім сценарієм.

    ЗНАК ОГОЛОШЕНИЙ СЛОВАМИ, А НЕ ВИВЕДЕНИЙ З КОЛЬОРУ. Плюс означає, що
    записана практика виявилась КРАЩОЮ за названу альтернативу —
    «можливо уникнена втрата». Мінус означає, що вона виявилась гіршою.
    """
    дельта = контраст.get("signed_t_ha")
    вихід = dict(контраст)
    вихід.update({
        "currency": ВАЛЮТА,
        "valuation_method": "signed_practice_contrast_times_same_crop_price",
        "price_gate": ворота,
        "signed_uah_per_ha": None,
        "semantic_role": "PRACTICE_VS_COUNTERFACTUAL_DIAGNOSTIC",
        "stream": "SIGNED_PRACTICE_CONTRAST",
        "is_strict_historical_attribution": False,
        "is_a_p2_booking": False,
        "reduces_p2_unattributed": False,
        "adds_to_the_canonical_historical_value": False,
        "changes_the_attainable_reference": False,
        "changes_the_y4_shortfall": False,
        "changes_the_y4_outperformance": False,
        "is_a_y4_outperformance": False,
        "includes_input_cost": False,
        "is_a_net_budget": False,
        "is_a_return_on_investment": False,
        "second_price_authority_used": False,
        "no_fallback_crop_used": True,
        "no_web_fetch_performed": True,
        "summable_with_any_other_stream": False,
    })
    if дельта is None:
        вихід["valuation_state"] = КОНТРАСТ_БЕЗ_ЧИСЛА
        вихід["unknown_was_not_replaced_by_zero"] = True
        return вихід
    if not ворота.get("eligible"):
        # Фізичне число ЛИШАЄТЬСЯ: ціна відсутня — це про гривню, не про
        # тонни. Причина названа тією самою мовою, що й усюди.
        вихід["valuation_state"] = ворота["state"]
        вихід["missing_price_fields"] = ворота.get("missing_fields")
        вихід["physical_estimate_preserved"] = True
        вихід["why"] = ворота.get("why")
        return вихід
    ціна = decimal.Decimal(ворота["price_uah_t"])
    # ЗНАК ПЕРЕЖИВАЄ МНОЖЕННЯ. Жодного `abs`, жодного `max(0, …)`:
    # мінус мусить доїхати до читача мінусом.
    без_округлення = decimal.Decimal(str(дельта)) * ціна
    валова = без_округлення.quantize(
        decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP)
    вихід["valuation_state"] = ОЦІНЕНО
    вихід["signed_uah_per_ha"] = str(валова)
    вихід["price_uah_t"] = str(ціна)
    вихід["sign_survived_the_multiplication"] = True
    if площа_події_га is not None:
        # The caller owns event-area admission. Round each displayed amount
        # once; multiplying rounded UAH/ha accumulates a spurious area error.
        площа = decimal.Decimal(str(площа_події_га))
        if площа.is_finite() and площа > 0:
            вихід["signed_uah_for_the_event"] = str((без_округлення * площа).quantize(
                decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP))
    return вихід


def оцінити_орієнтовний_масштаб(знак, ворота, атрибуція=None):
    """ТРЕТІЙ економічний потік · орієнтовна вартість МОЖЛИВОГО недобору.

    ЧОМУ ВІН ІСНУЄ. Фізичний недобір буває встановлений навіть тоді, коли
    канонічні історичні гроші закриті: еталон діагностичний, або відтворений
    із доступного джерела й не той, що прийнятий. Господарство має право
    бачити ПОРЯДОК ВЕЛИЧИНИ того, про що йдеться, а не лише тонни.

    ЧИМ ВІН НЕ Є — і це головне.
    · НЕ доведена історична втрата і НЕ бронь P2;
    · НЕ причина: він нічого не атрибутує;
    · НЕ майбутній відгук на дію;
    · НЕ додається до канонічного конверта й НЕ сумується ні з чим.
    Це рівно `недобір × ціна тієї самої культури` з явною позначкою
    «орієнтовно» і з оголошеним класом доказу. Ціна — той самий єдиний
    авторитет господарства; другого джерела грошей не виникає.
    """
    недобір = знак.get("shortfall_t_ha")
    вихід = {
        "currency": ВАЛЮТА,
        "valuation_method": МЕТОД_ОЦІНЮВАННЯ,
        "stream": "INDICATIVE_GAP_ECONOMIC_SCALE",
        "label_uk": "Орієнтовна вартість можливого недобору",
        "what_this_is": ("indicative economic scale of a possible physical "
                         "shortfall at the same-crop farm price"),
        "what_this_is_not": [
            "established historical loss", "P2 strict attribution",
            "a cause", "a future action response", "net profit"],
        "price_gate": ворота,
        "physical_gap_t_ha": недобір,
        "reference_class": знак.get("reference_class"),
        "reference_snapshot": знак.get("reference_snapshot"),
        "indicative_gap_uah_per_ha": None,
        "is_canonical_historical_value": False,
        "is_strict_historical_attribution": False,
        "is_a_p2_booking": False,
        "is_a_cause": False,
        "is_a_future_action_response": False,
        "reduces_p2_unattributed": False,
        "adds_to_the_canonical_historical_value": False,
        "summable_with_any_other_stream": False,
        "includes_input_cost": False,
        "is_a_net_budget": False,
        "second_price_authority_used": False,
        "no_fallback_crop_used": True,
        "no_web_fetch_performed": True,
        "confidence": "WEAK_INDICATIVE",
    }
    # ── КОЖЕН БЛОКЕР НАЗВАНИЙ, А НЕ ЛИШЕ ПЕРШИЙ ──────────────────────
    #
    # ЗНАЙДЕНО ВЛАСНИМ ПРОГОНОМ ПРИЙМАННЯ на справжніх даних. Коли
    # недобору немає І носій ціни не встановлює господарства, старий
    # код повертав лише «немає недобору» і виходив. Блокер ціни при
    # цьому жив у `price_gate.state`, але верхній стан про нього
    # мовчав — тому читач, який усуне недобір, дізнається про проблему
    # з ціною тільки наступним прогоном.
    #
    # Блокери НЕЗАЛЕЖНІ: усунення одного не знімає другого. Тому тут
    # перелічуються всі названі блокери одразу, а `valuation_state`
    # лишається ПЕРШИМ із них — щоб не змінити зміст поля, на яке
    # спирається решта продукту.
    блокери = []
    if (знак.get("outperformance_t_ha") or 0) > 0 and not (недобір or 0) > 0:
        блокери.append((ПЕРЕВИЩЕННЯ,
                        "the field performed above its reference: there is "
                        "no possible shortfall to scale"))
    elif not (недобір or 0) > 0:
        блокери.append((НЕМА_НЕДОБОРУ, "no physical shortfall to scale"))
    if not ворота.get("eligible"):
        блокери.append((ворота["state"], ворота.get("why")))
    if блокери:
        перший, чому = блокери[0]
        вихід["valuation_state"] = перший
        вихід["why"] = чому
        вихід["all_named_blockers"] = [
            {"state": с, "why": ч} for с, ч in блокери]
        вихід["every_blocker_is_named_not_only_the_first"] = True
        вихід["blockers_are_independent_removing_one_does_not_clear_another"]\
            = len(блокери) > 1
        if not ворота.get("eligible"):
            вихід["price_blocker_state"] = ворота["state"]
            вихід["missing_price_fields"] = ворота.get("missing_fields")
            вихід["owner_decision_required"] = ворота.get(
                "owner_decision_required")
            вихід["physical_estimate_preserved"] = True
        return вихід
    ціна = decimal.Decimal(ворота["price_uah_t"])
    валова = (decimal.Decimal(str(недобір)) * ціна).quantize(
        decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP)
    вихід["valuation_state"] = ОЦІНЕНО
    вихід["indicative_gap_uah_per_ha"] = str(валова)
    вихід["price_uah_t"] = str(ціна)
    вихід["price_class"] = ворота.get("price_class")
    # ТОЙ САМИЙ НЕДОБІР, ІНША СЕМАНТИКА. Якщо канонічна оцінка теж
    # відбулась, це ОДНЕ І ТЕ САМЕ число у двох ролях, і складати їх
    # означало б порахувати недобір двічі.
    вихід["same_physical_quantity_as_the_canonical_value_when_both_exist"] = True
    return вихід


def оцінити_сценарій(сцен, ворота):
    """Валова прогнозна вартість умовного ΔY · для планування, не для бюджету.

    СУВОРО ОКРЕМО ВІД ІСТОРІЇ. Це не повернення історичної втрати, а
    вартість приросту, який МОЖЕ дати названа дія за названою моделлю.
    Витрат, норм і чистого прибутку тут немає — вони в шарі планування.
    """
    дельта = сцен.get("conditional_delta_y")
    вихід = dict(сцен)
    вихід["preplanning_gross_uah_per_ha"] = None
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
        if сцен.get("money_withheld_because"):
            вихід["why"] = сцен["money_withheld_because"]
        elif (сцен.get("signed_conditional_delta_y") is not None
                and decimal.Decimal(str(
                    сцен["signed_conditional_delta_y"])) < 0):
            вихід["why"] = ("the compared alternative has a negative signed "
                            "result; the clipped positive zero is not a "
                            "monetary assessment of that downside")
        elif сцен.get("method_compatible") is False:
            вихід["why"] = ("the scenario is a marked hypothesis: its response "
                            "is not method-compatible, so it is not valued")
        elif сцен.get("is_an_assessment_of_the_recorded_rate") is False:
            вихід["why"] = ("the model-band sensitivity does not assess the "
                            "recorded rate or an actionable change, so it "
                            "has no canonical monetary value")
        else:
            вихід["why"] = ("this scenario is not eligible for canonical "
                            "monetary valuation")
        вихід["physical_estimate_preserved"] = True
        return вихід
    if not ворота.get("eligible"):
        вихід["preplanning_state"] = ворота["state"]
        вихід["preplanning_missing_price_fields"] = ворота.get("missing_fields")
        вихід["physical_estimate_preserved"] = True
        return вихід
    ціна = decimal.Decimal(ворота["price_uah_t"])
    валова = (decimal.Decimal(str(дельта)) * ціна).quantize(
        decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP)
    вихід["preplanning_state"] = ОЦІНЕНО
    вихід["preplanning_gross_uah_per_ha"] = str(валова)
    вихід["preplanning_price_uah_t"] = str(ціна)
    return вихід




def умовна_вартість(central, low, high, gate, *, stream, modelled_input=False,
                   allow_range_only=False):
    """Signed gross scale only; zero is preserved and missingness is not priced."""
    import math
    from decimal import Decimal, ROUND_HALF_UP

    out = {"signed_uah_per_ha": None, "signed_low_uah_per_ha": None,
           "signed_high_uah_per_ha": None, "money_stream": stream,
           "money_is_modelled_not_proven": True, "is_a_p2_booking": False,
           "is_canonical_envelope_money": False, "is_net_profit": False,
           "summable_with_any_other_stream": False, "modelled_input": modelled_input,
           "evidence_strength": "LOW", "price_provenance": gate or {},
           "money_withheld_because": None}
    def valid(value):
        try:
            return value is not None and not isinstance(value, bool) and math.isfinite(float(value))
        except (ValueError, TypeError, OverflowError):
            return False
    range_only = (allow_range_only and central is None and valid(low) and valid(high)
                  and float(low) <= float(high))
    if not valid(central) and not range_only:
        out["money_withheld_because"] = "Немає придатної оцінки в тоннах; це невідоме, не нуль"
    elif not (gate or {}).get("eligible"):
        out["money_withheld_because"] = (gate or {}).get("state") or "Немає придатної ціни цієї культури господарства"
    elif not valid(gate.get("price_uah_t")) or float(gate["price_uah_t"]) <= 0:
        out["money_withheld_because"] = "Ціна не є додатним скінченним числом"
    elif not range_only and ((low is not None and (not valid(low) or float(low) > float(central))) or (
            high is not None and (not valid(high) or float(high) < float(central)))):
        out["money_withheld_because"] = "Межі інтервалу не узгоджені з центральним значенням"
    else:
        for key, value in (("signed_uah_per_ha", central),
                           ("signed_low_uah_per_ha", low),
                           ("signed_high_uah_per_ha", high)):
            if valid(value):
                amount = (Decimal(str(value)) * Decimal(str(gate["price_uah_t"]))).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP)
                out[key] = str(amount.copy_abs() if amount == 0 else amount)
    return out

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
        "preplanning_requires_method_compatibility": True,
        "gross_shortfall_is_lost_net_profit": False,
        "outperformance_valued_as_negative_loss": False,
        "diagnostic_reference_becomes_canonical_money": False,
        "historical_and_prospective_are_separate_calculations": True,
        "ledger_identity_required": ("strict attributed + unattributed = "
                                     "eligible historical shortfall"),
        # ── ТРЕТЯ СЕМАНТИЧНА РОЛЬ, ЯКА НЕ Є ТРЕТІМ ДЖЕРЕЛОМ ГРОШЕЙ ──────
        # Орієнтовний діагностичний внесок напряму рахується ТІЄЮ САМОЮ
        # ціною того самого господарства, але окремим числом: інакше
        # пояснення частини конверта злилося б із канонічним числом
        # конверта або з'їло б нічию P2.
        "orientative_diagnostic_valuation_exists": True,
        "orientative_diagnostic_is_a_strict_attribution": False,
        "orientative_diagnostic_is_a_p2_booking": False,
        "orientative_diagnostic_reduces_p2_unattributed": False,
        "orientative_diagnostic_adds_to_the_canonical_historical_value":
            False,
        "orientative_diagnostic_uses_the_same_single_price_authority": True,
        "third_price_source_created": False,
        # ── ТРИ РІЗНІ ЕКОНОМІЧНІ СЕМАНТИКИ · НІКОЛИ НЕ СУМУЮТЬСЯ ───────
        "economic_streams": [
            "CANONICAL_HISTORICAL_SHORTFALL",
            "INDICATIVE_GAP_ECONOMIC_SCALE",
            "FUTURE_ACTION_OPPORTUNITY",
            # ЧЕТВЕРТА семантика: наскільки записаний вибір виявився
            # кращим або гіршим за названу здійсненну альтернативу.
            # Знаменник — зміряний урожай, не еталон. Ні з чим не
            # сумується, канонічного конверта не торкається.
            "SIGNED_PRACTICE_CONTRAST",
            # ПʼЯТА семантика · Owner GO 2026-10-11. Умовна ВАЛОВА
            # гривня від ЕКСПЕРТНОЇ моделі відгуку норми висіву. Вона
            # підписана модельованою й низькодоказовою, живе у власному
            # потоці й не сумується ні з канонічним конвертом, ні з
            # орієнтовним масштабом, ні з майбутньою дією, ні зі
            # знаковим контрастом практики.
            "EXPERT_MODELLED_CONDITIONAL_GROSS"],
        "economic_streams_are_summable": False,
        "expert_modelled_conditional_gross_stream_exists": True,
        "expert_modelled_conditional_gross_is_modelled_not_proven": True,
        "expert_modelled_conditional_gross_is_canonical_historical_value":
            False,
        "expert_modelled_conditional_gross_is_a_p2_booking": False,
        "expert_modelled_conditional_gross_changes_the_y4_shortfall": False,
        "expert_modelled_conditional_gross_is_a_return_on_investment": False,
        "signed_practice_contrast_stream_exists": True,
        "signed_practice_contrast_is_canonical_historical_value": False,
        "signed_practice_contrast_is_a_p2_booking": False,
        "signed_practice_contrast_changes_the_y4_shortfall": False,
        "signed_practice_contrast_is_a_y4_outperformance": False,
        "signed_practice_contrast_uses_the_same_single_price_authority": True,
        "indicative_gap_stream_exists": True,
        "indicative_gap_is_canonical_historical_value": False,
        "indicative_gap_is_a_p2_booking": False,
        "indicative_gap_is_a_cause": False,
        "indicative_gap_is_a_future_action_response": False,
        "indicative_gap_uses_the_same_single_price_authority": True,
        "provisional_replay_reference_blocks_canonical_money": True,
        "provisional_replay_reference_blocks_the_physical_estimate": False,
        "valuation_states_extra": [ЕТАЛОН_ПОПЕРЕДНІЙ, ЕТАЛОН_НЕ_ПЕРЕВІРЕНИЙ,
                                  ФАКТИЧНИЙ_КОНФЛІКТ],
    }
