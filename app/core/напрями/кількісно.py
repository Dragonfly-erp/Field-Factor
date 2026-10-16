# -*- coding: utf-8 -*-
"""Кількісний шар девʼяти напрямів · рахує все, що можна захистити.

ЩО ЦЕ ТАКЕ. Місце, де напрям перестає бути якісною карткою й віддає числа:
факти поля, діагностичні оцінки за джерельними моделями й умовні
прогнозні сценарії. Кожне число несе свій СТАТУС, свій РІВЕНЬ доказу й
причину, якщо його немає.

ТРИ РІВНІ ДОКАЗУ — НІКОЛИ НЕ ЗЛИВАЮТЬСЯ.

    A · ФАКТ ПОЛЯ          виміряно або задокументовано: врожай, pH, P, K,
                           внесене, обробки, зони, дати. Рахуємо все, що
                           можна порахувати.
    B · ДІАГНОСТИКА АБО    що агрономічна наука каже про такий стан. Крива
        СЦЕНАРІЙ           відгуку, перенесена з чужих дослідів, сценарій
                           «що буде, якщо». ОГОЛОШУЄ своє джерело,
                           переносність і невизначеність.
    C · СУВОРА АТРИБУЦІЯ   те, що пройшло замок контракту атрибуції. Живе
                           в P2 і тільки там.

РІВЕНЬ B НЕ СТАЄ НЕВАЛІДНИМ ЧЕРЕЗ ТЕ, ЩО НЕ ДОРІС ДО C. Відмова на одному
щаблі не вбиває інших: заблокована сувора атрибуція не блокує діагностику,
відсутня ціна не блокує фізичний ΔY, відсутня модель відгуку не блокує
фактичних показників.

ДЕВʼЯТЬ ЕФЕКТІВ НЕ СУМУЮТЬСЯ ДО ЗНАКОВОГО РОЗРИВУ — і не мають. Поле це
відкрита система: обмежувальний фактор міняє відгук на інший, сприятливий
частково компенсує несприятливий. Нерозкладений залишок — честний
результат. Єдина тожсамість, яка тут обовʼязкова, — грошова:
`сувора атрибуція + нічия = придатний недобір`, і вона живе в леджері.

ЧОГО ТУТ НЕ З'ЯВЛЯЄТЬСЯ. Друга онтологія причин. Другий еталон. Другий
водний рушій. Другий калькулятор вапна. Вигаданий нуль. Вигадана точність.
"""
import statistics as st

from app.core import evidence_runtime as E
from app.core import відгук_ґрунту as ВГ

ВЕРСІЯ = "screen03-quantities/1.0.0"

# ── СТАТУС РЕЗУЛЬТАТУ · що саме сталося з цим числом ──────────────────────
ПОРАХОВАНО = "COMPUTED"
ПОРАХОВАНО_НУЛЬ = "COMPUTED_ZERO"
ПЕРЕНЕСЕНА_МОДЕЛЬ = "MODELLED_TRANSFERRED"
ЛИШЕ_ДІАГНОСТИКА = "DIAGNOSTIC_ONLY"
# ЛОКАЛЬНЕ СПІВВІДНОШЕННЯ — ЦЕ ГІПОТЕЗА, А НЕ ПЕРЕНЕСЕНА МОДЕЛЬ.
#
# `MODELLED_TRANSFERRED` означає, що число прийшло з ДЖЕРЕЛЬНОЇ, придатної
# до переносу моделі відгуку: опублікованої або каліброваної, з трактуванням
# і умовами. Співвідношення врожаїв між полями того самого господарства —
# не модель: воно нічого не контролює, крім сезону, і не обіцяє результату
# дії. Такий сценарій лишається КІЛЬКІСНОЮ ПОШУКОВОЮ гіпотезою: число видно,
# підпису «модель» на ньому немає, і майбутньої гривні з нього не виходить.
ЛОКАЛЬНИЙ_СЦЕНАРІЙ = "LOCAL_ASSOCIATION_EXPLORATORY_SCENARIO"
ЗАБЛОКОВАНО = "BLOCKED_WITH_REASON"
НЕ_ЗАСТОСОВНО_РЕЗУЛЬТАТ = "NOT_APPLICABLE"
СТАТУСИ = (ПОРАХОВАНО, ПОРАХОВАНО_НУЛЬ, ПЕРЕНЕСЕНА_МОДЕЛЬ, ЛИШЕ_ДІАГНОСТИКА,
           ЛОКАЛЬНИЙ_СЦЕНАРІЙ, ЗАБЛОКОВАНО, НЕ_ЗАСТОСОВНО_РЕЗУЛЬТАТ)

# ── РІВЕНЬ ДОКАЗУ ─────────────────────────────────────────────────────────
РІВЕНЬ_ФАКТ = "A_ESTABLISHED_FIELD_FACT"
РІВЕНЬ_ДІАГНОЗ = "B_AGRONOMIC_DIAGNOSTIC_OR_SCENARIO"
РІВЕНЬ_СУВОРО = "C_STRICT_HISTORICAL_ATTRIBUTION"
РІВНІ = (РІВЕНЬ_ФАКТ, РІВЕНЬ_ДІАГНОЗ, РІВЕНЬ_СУВОРО)

# ── ЧОМУ ЧИСЛА НЕМАЄ · точні перешкоди, не «невідомо» ────────────────────
НЕМА_ВИМІРУ = "MISSING_PRIMARY_MEASUREMENT"
НЕМА_МЕТОДУ = "MISSING_SOURCE_COMPATIBLE_METHOD"
ЧАС_НЕСУМІСНИЙ = "TEMPORALLY_INCOMPATIBLE_EVIDENCE"
ПЕРЕНОС_НЕ_ПЕРЕВІРЕНИЙ = "UNVALIDATED_EXTERNAL_TRANSFER"
РИЗИК_ПОДВІЙНОГО = "OVERLAP_OR_DOUBLE_COUNTING_RISK"
НЕМА_ВІДГУКУ_ДІЇ = "MISSING_ACTION_RESPONSE_MODEL"
НЕМА_ПРОВЕНАНСУ_ЦІНИ = "MISSING_PRICE_PROVENANCE"
НЕМА_ВИХОДУ_ВРОЖАЮ = "MISSING_BASELINE_YIELD"
ЗАМОК_КОНТРАКТУ = "LOCKED_CONTRACT_PROHIBITS_THIS_OUTPUT"
ВИТЯЖКА_НЕСУМІСНА = "EXTRACTION_METHOD_COMPATIBILITY_UNKNOWN"
НЕМА_ГОРИЗОНТУ = "MISSING_SCENARIO_HORIZON"
ПЕРЕШКОДИ = (НЕМА_ВИМІРУ, НЕМА_МЕТОДУ, ЧАС_НЕСУМІСНИЙ,
             ПЕРЕНОС_НЕ_ПЕРЕВІРЕНИЙ, РИЗИК_ПОДВІЙНОГО, НЕМА_ВІДГУКУ_ДІЇ,
             НЕМА_ПРОВЕНАНСУ_ЦІНИ, ЗАМОК_КОНТРАКТУ, ВИТЯЖКА_НЕСУМІСНА,
             НЕМА_ГОРИЗОНТУ, НЕМА_ВИХОДУ_ВРОЖАЮ)

# ── СУМІСНІСТЬ МЕТОДУ ВИТЯЖКИ · словник чинного авторитету лабораторії ───
# Слова ті самі, що в `app/core/lab.py`: другого правила методу тут немає.
МЕТОД_ЧИННИЙ = "чинний"
МЕТОД_ПІД_ПИТАННЯМ = "під питанням"
МЕТОД_НЕПРИДАТНИЙ = "непридатний метод"
МЕТОД_НЕМАЄ = "немає"
# Витяжки, які сам авторитет відгуку оголошує невідомими.
НЕВІДОМА_ВИТЯЖКА_МАРКЕРИ = ("невідом", "не вказал", "unknown")

# ── ЩО КАЛІБРУВАННЯ КРИВОЇ СПРАВДІ ВИМІРЯЛО ──────────────────────────────
#
# ВІДОМИЙ МЕТОД І СУМІСНИЙ МЕТОД — РІЗНІ РЕЧІ. Перша редакція вважала, що
# непорожня назва витяжки вже дає сумісність: мовляв, лабораторія метод
# назвала — значить, число можна кладти на криву. Це неправда. Крива
# калібрована на КОНКРЕТНІЙ витяжці, і число з іншої витяжки лежить на
# іншій шкалі, навіть коли обидві назви відомі.
#
# Найгостріше це видно на сірці. Протокол Агроінвесту називає витяжку
# `P500ppm` (фосфатна, 500 ppm P). Критичний рівень 12 мг/кг у самому
# авторитеті виведений із Penn State, де мова про **Mehlich-3 S**. Це
# різні витяжки, і перевідного правила між ними авторитет не наводить.
# Отже метод ЗАПИСАНИЙ, але з калібруванням кривої не зведений — і
# вигадувати коефіцієнт переводу тут нема права.
#
# Таблиця нижче — не нове наукове твердження, а перелік того, що вже
# оголошено: `витяжка` кожного показника плюс гармонізації, які вже живуть
# у продукті (`Olsen→Bray` робить крок нормалізації ґрунту, і його
# результат уже лежить на шкалі Bray).
МЕТОД_ЗАПИСАНИЙ = "записаний, але не зведений із калібруванням"

КАЛІБРУВАННЯ = {
    "P": {
        "calibration_extraction": "Bray-1",
        "calibration_source": "Tri-State Fertilizer Recommendations · "
                              "Ohioline AGF-518",
        # Прямий збіг шкали.
        "accepts": ("bray-1", "bray1", "bray 1", "bray"),
        # Уже оголошені гармонізації: число переведене в шкалу калібрування.
        "harmonised": {"olsen→bray": "the soil normalisation step converts "
                                     "Olsen to the Bray scale and labels the "
                                     "result Olsen→Bray"},
    },
    "K": {
        "calibration_extraction": "NH₄Ac",
        "calibration_source": "відгук_на_рівень.json · _витяжка",
        "accepts": ("nh4ac", "nh₄ac", "nh4oac", "ammonium acetate",
                    "амоній-ацетат", "амонійацетат"),
        "harmonised": {},
    },
    "Mg": {
        "calibration_extraction": "NH₄Ac",
        "calibration_source": "відгук_на_рівень.json · _витяжка",
        "accepts": ("nh4ac", "nh₄ac", "nh4oac", "ammonium acetate",
                    "амоній-ацетат", "амонійацетат"),
        "harmonised": {},
    },
    "S": {
        # Критичний рівень 12 мг/кг виведений із роботи про Mehlich-3 S.
        "calibration_extraction": "Mehlich-3 S",
        "calibration_source": ("Penn State Extension · критичний рівень "
                               "Mehlich-3 S близько 15 ppm; NDSU про межі "
                               "сульфатного тесту"),
        "accepts": ("mehlich-3", "mehlich3", "mehlich 3", "m3", "м3"),
        "harmonised": {},
        "why_strict": ("the authority itself calls sulfur the weakest of the "
                       "six indicators and notes that the sulfate test "
                       "barely predicts response in a humid climate"),
    },
}


def _нормалізувати_метод(текст):
    return " ".join(str(текст or "").strip().lower().split())


def калібрування(ключ):
    """Що саме калібрувало криву цього показника. Без вигадок."""
    return КАЛІБРУВАННЯ.get(ключ) or {}


def сумісність_витяжки(пок, оголошена=None, ключ=None):
    """ДВА різні питання, які раніше були одним.

        METHOD_RECORDED        чи відомо, ЧИМ міряли це число;
        CALIBRATION_COMPATIBLE чи це та сама шкала, на якій калібрована
                               крива відгуку.

    Перше не дає другого. Протокол може чесно назвати витяжку, і вона все
    одно буде іншою шкалою: сірка Агроінвесту виміряна `P500ppm`, а
    критичний рівень кривої виведений із роботи про Mehlich-3 S. Поки між
    ними немає оголошеного правила зведення, відповідь — «метод записаний,
    з калібруванням не зведений», і коефіцієнта переводу тут ніхто не
    вигадує.

    Записаний метод НІКУДИ не зникає: він лишається виміряним фактом
    джерела, а фізичний сценарій — попереднім. Він лише не стає
    застосовним і не отримує гривні.
    """
    калібр = калібрування(ключ) if ключ else {}
    калібрувальна = калібр.get("calibration_extraction")
    приймає = tuple(калібр.get("accepts") or ())
    гармонізації = dict(калібр.get("harmonised") or {})

    def вихід(записаний, сумісний, стан, чому, джерело=None, правило=None):
        # «Метод записаний» означає, що хтось НАЗВАВ витяжку. Примітка
        # авторитету «невідома — лабораторія не вказала» назвою методу не
        # є, тому такий стан записаним не рахується.
        записано = (записаний is not None
                    and стан not in (МЕТОД_ПІД_ПИТАННЯМ, МЕТОД_НЕМАЄ))
        return {
            "declared_extraction": записаний,
            "method_recorded": записано,
            "calibration_extraction": калібрувальна,
            "calibration_source": калібр.get("calibration_source"),
            "calibration_compatible": сумісний,
            # Ворота нижче за течією читають саме це поле; ім'я збережено.
            "method_compatible": сумісний,
            "method_compatibility": стан,
            "harmonisation_rule": правило,
            "conversion_factor_invented": False,
            "measurement_preserved": True,
            "declared_by": джерело,
            "why": чому,
            "authority_vocabulary": "app/core/lab.py",
        }

    # ── 1 · метод, НАЗВАНИЙ протоколом господарства ──────────────────────
    якщо = _нормалізувати_метод(оголошена)
    if якщо:
        if not калібрувальна:
            return вихід(оголошена.strip(), False, МЕТОД_ЗАПИСАНИЙ,
                         "the farm protocol states the extraction, but this "
                         "indicator declares no calibration extraction to "
                         "match it against",
                         джерело="farm laboratory protocol")
        # Гармонізації СПЕРШУ: позначка «olsen→bray» несе слово «bray» як
        # підрядок, і простий збіг проковтнув би саме правило зведення.
        for правило, опис in гармонізації.items():
            if правило in якщо:
                return вихід(оголошена.strip(), True, МЕТОД_ЧИННИЙ,
                             "the value is already harmonised to the "
                             "calibration scale: %s" % опис,
                             джерело="farm laboratory protocol",
                             правило=правило)
        if any(а in якщо for а in приймає):
            return вихід(оголошена.strip(), True, МЕТОД_ЧИННИЙ,
                         "the farm protocol states %r, which is the "
                         "extraction the curve is calibrated on (%s)"
                         % (оголошена.strip(), калібрувальна),
                         джерело="farm laboratory protocol")
        # Метод відомий, шкала інша, правила зведення немає.
        return вихід(
            оголошена.strip(), False, МЕТОД_ЗАПИСАНИЙ,
            "the farm protocol states %r, but the curve is calibrated on %s "
            "and no declared rule converts one scale into the other; the "
            "measurement stays a source fact and the response stays "
            "provisional%s"
            % (оголошена.strip(), калібрувальна,
               " (" + калібр["why_strict"] + ")" if калібр.get("why_strict")
               else ""),
            джерело="farm laboratory protocol")

    # ── 2 · метод із примітки самого авторитету ──────────────────────────
    витяжка = str((пок or {}).get("витяжка") or "").strip()
    if not витяжка:
        return вихід(None, False, МЕТОД_НЕМАЄ,
                     "the response authority declares no extraction for this "
                     "indicator")
    низ = _нормалізувати_метод(витяжка)
    if any(м in низ for м in НЕВІДОМА_ВИТЯЖКА_МАРКЕРИ):
        return вихід(витяжка, False, МЕТОД_ПІД_ПИТАННЯМ,
                     "the laboratory did not state the extraction method, so "
                     "the measured level cannot be matched to the calibration "
                     "scale of the response curve")
    if приймає and not any(а in низ for а in приймає):
        return вихід(витяжка, False, МЕТОД_ЗАПИСАНИЙ,
                     "the authority notes %r while the curve is calibrated "
                     "on %s" % (витяжка, калібрувальна))
    return вихід(витяжка, True, МЕТОД_ЧИННИЙ,
                 "the authority declares the extraction the curve is "
                 "calibrated on")

# Авторитет кривої відгуку ґрунту · статус оголошений у самому файлі.
АВТОРИТЕТ_ҒРУНТУ = "app/core/фактор_поля/params/відгук_на_рівень.json"
СТАТУС_АВТОРИТЕТУ = "PROVISIONAL"
ПЕРЕНОСНІСТЬ_КРИВОЇ = (
    "transferred: the response levels come from trials at other latitudes and "
    "on other soils; the file declares this itself")


def величина(значення, одиниця, статус=None, рівень=РІВЕНЬ_ФАКТ, метод=None,
             джерело=None, невизначеність=None, перешкода=None, чому=None,
             **додатково):
    """Одне число з усім, що робить його перевірюваним.

    `None` НІКОЛИ не стає нулем: якщо значення невідоме, статус каже, чому.
    """
    if статус is None:
        if значення is None:
            статус = ЗАБЛОКОВАНО if перешкода else НЕ_ЗАСТОСОВНО_РЕЗУЛЬТАТ
        elif isinstance(значення, (int, float)) and abs(float(значення)) <= 1e-12:
            статус = ПОРАХОВАНО_НУЛЬ
        else:
            статус = ПОРАХОВАНО
    вихід = {
        "value": значення,
        "unit": одиниця,
        "status": статус,
        "evidence_level": рівень,
        "method": метод,
        "source": джерело,
        "uncertainty": невизначеність,
        "obstruction": перешкода,
        "why": чому,
        "null_is_not_zero": True,
    }
    вихід.update(додатково)
    return вихід


def заблоковано(одиниця, перешкода, чому, рівень=РІВЕНЬ_ФАКТ, **додатково):
    """Числа немає — і причина названа точно, а не словом «невідомо»."""
    return величина(None, одиниця, ЗАБЛОКОВАНО, рівень,
                    перешкода=перешкода, чому=чому, **додатково)


# ── СЦЕНАРІЙ МАЙБУТНЬОЇ ДІЇ ───────────────────────────────────────────────

def сценарій(дія, базова_лінія, альтернатива, дельта, одиниця="t/ha",
             застосовність=None, доказ=None, невизначеність=None, ризик=None,
             статус=None, рівень=РІВЕНЬ_ДІАГНОЗ, модель=None, **додатково):
    """Умовний сценарій: дія · база · альтернатива · ΔY · доказ · ризик.

    ЦЕ НЕ ІСТОРИЧНА ВТРАТА. Історична втрата каже, що СТАЛОСЬ; сценарій
    каже, що МОЖЕ дати зміна управління. Історичний недобір сюда не
    переписується: сценарій стоїть на власній моделі відгуку або не
    існує взагалі.
    """
    вихід = {
        "action_id": дія,
        "baseline": базова_лінія,
        "alternative": альтернатива,
        "conditional_delta_y": дельта,
        "unit": одиниця,
        "applicability": застосовність,
        "evidence": доказ,
        "uncertainty": невизначеність,
        "risk": ризик,
        "response_model": модель,
        "status": статус or (ЗАБЛОКОВАНО if дельта is None
                             else ПЕРЕНЕСЕНА_МОДЕЛЬ),
        "evidence_level": рівень,
        "is_a_historical_loss": False,
        "is_recovered_historical_shortfall": False,
        "is_a_confirmed_prescription": False,
        "preplanning_gross_uah_per_ha": None,
    }
    вихід.update(додатково)
    return вихід


# ── ЖИВЛЕННЯ · ДІАГНОСТИКА Й СЦЕНАРІЙ НА ЧИННІЙ КРИВІЙ ───────────────────

# Показники кривої відгуку → канонічні дії корекції.
ЕЛЕМЕНТ_ДІЯ = {
    "P": "action.correct_phosphorus",
    "K": "action.correct_potassium",
    "Mg": "action.correct_magnesium",
    "S": "action.correct_sulfur",
    "pH": "action.liming",
    "N": "action.adjust_nitrogen_rate",
}


def методи_поля(ознаки, хімія=None):
    """Методи, які НАЗВАВ протокол цього поля · з носія ґрунту, не з довідника."""
    вихід = {}
    for джерело in (ознаки or {}, хімія or {}):
        for ключ, значення in джерело.items():
            if str(ключ).endswith("_method") and значення:
                вихід[str(ключ)] = значення
    return вихід


def проба_поля(ознаки, хімія):
    """Рядок протоколу у вигляді, який читає авторитет відгуку ґрунту.

    Імена колонок задає сам авторитет (`колонка` кожного показника), тому
    тут вони беруться з нього, а не вгадуються.
    """
    проба = {
        "P_Bray": ознаки.get("P_Bray_норм"),
        "K": ознаки.get("K"),
        "Mg": ознаки.get("Mg"),
        "S": ознаки.get("S"),
        "ЄКО": ознаки.get("ЄКО"),
        "орг_вуглець": ознаки.get("орг_вуглець"),
        "H_percent": хімія.get("H_percent"),
        "pH_H2O": хімія.get("pH_H2O"),
        "pH_буф": хімія.get("pH_буф"),
        "pH_KCl": ознаки.get("pH_KCl"),
        "N_мін": ознаки.get("N_мін"),
    }
    if ознаки.get("орг_речовина") is not None and проба["орг_вуглець"] is None:
        # Органічний вуглець ≈ органічна речовина / 1,724 (Van Bemmelen).
        проба["орг_вуглець"] = round(float(ознаки["орг_речовина"]) / 1.724, 4)
    return проба


def відгук_елемента(ключ, проба, культура, врожай_ц_га, методи=None):
    """Що чинна крива відгуку каже про цей елемент на цьому полі.

    Віддає три різні числа й не плутає їх:

        relative_yield     частка досяжного при ТАКОМУ рівні
        diagnostic_loss    скільки врожаю коштує цей рівень · ДІАГНОСТИКА
        prospective_gain   що дала б корекція до критичного рівня · СЦЕНАРІЙ

    Обидва останніх — рівень B: крива перенесена з чужих дослідів, і її
    статус у файлі оголошений як попередній. Суворою історичною причиною
    вона не стає й грошей не отримує.
    """
    try:
        ry = ВГ.відносний_урожай(ключ, проба, культура)
        частка = ВГ.втрата(ключ, проба, культура)
        недобір_ц = ВГ.недобір_ц_га(ключ, проба, врожай_ц_га, культура)
        рівень_кр, звідки = ВГ.критичний_рівень(ключ, культура,
                                                проба.get("ЄКО"))
        стеля = ВГ.стеля_спрацювала(ключ, проба, культура)
    except Exception as біда:               # noqa: BLE001 — причина їде читачеві
        return {"indicator": ключ, "error": "%s: %s" % (type(біда).__name__,
                                                        біда)}
    пок = (ВГ.параметри()["показники"] or {}).get(ключ) or {}
    виміряне = проба.get(пок.get("колонка"))
    джерела = ВГ.джерела(ключ) if hasattr(ВГ, "джерела") else None
    сумісність = сумісність_витяжки(
        пок, (методи or {}).get("%s_method" % ключ), ключ)
    # Втрата на ОГОЛОШЕНОМУ цільовому рівні — тією самою функцією й тим
    # самим ланцюгом множників, що й втрата на поточному рівні.
    цільова_частка, цільовий_рівень = _втрата_на_цілі(ключ, проба, культура,
                                                     пок, рівень_кр)
    return {
        "indicator": ключ,
        "indicator_name": пок.get("назва"),
        "measured": виміряне,
        "measured_unit": пок.get("одиниця"),
        "extraction": пок.get("витяжка"),
        "critical_level": рівень_кр,
        "critical_level_origin": звідки,
        "relative_yield": None if ry is None else round(float(ry), 4),
        "loss_fraction": None if частка is None else round(float(частка), 4),
        "diagnostic_loss_c_ha": None if недобір_ц is None else round(
            float(недобір_ц), 3),
        "curve": пок.get("крива"),
        "curve_ceiling_hit": стеля,
        "response_frequency": пок.get("частота_відгуку"),
        "sources": джерела,
        "authority_status": СТАТУС_АВТОРИТЕТУ,
        "transferability": ПЕРЕНОСНІСТЬ_КРИВОЇ,
        # Сумісність методу · блокує ВІДГУК, не вимір.
        "extraction_compatibility": сумісність,
        "measurement_preserved": True,
        # Те саме, що лягає в альтернативу сценарію.
        "target_level": цільовий_рівень,
        "loss_fraction_at_target": цільова_частка,
    }


def _втрата_на_цілі(ключ, проба, культура, пок, рівень_кр):
    """Частка втрати, якби показник стояв на ОГОЛОШЕНОМУ цільовому рівні.

    НАВІЩО. Сценарій оголошує перехід «поточний рівень → цільовий рівень».
    Якщо ΔY рахувати як повне знімання втрати, це означає перехід до
    РЕЛЯТИВНОГО УРОЖАЮ 1,0 — тобто обіцянку, якої оголошена ціль не давала.
    Тому втрата на цілі рахується ТОЮ САМОЮ функцією на пробі, де замінено
    лише цей показник: частота відгуку, стеля й балансування застосовуються
    однаково по обидва боки контрасту.
    """
    колонка = пок.get("колонка")
    if not колонка:
        return None, None
    ціль = рівень_кр
    if пок.get("крива") == "кислотність_три_кроки":
        # Кислотність: цільова точка — поріг самого авторитету, а не нуль.
        ціль = ((пок.get("водень") or {}).get("поріг_відс"))
    if ціль is None:
        return None, None
    проба_цілі = dict(проба)
    проба_цілі[колонка] = float(ціль)
    try:
        частка = ВГ.втрата(ключ, проба_цілі, культура)
    except Exception:                       # noqa: BLE001
        return None, float(ціль)
    return (None if частка is None else round(float(частка), 6)), float(ціль)


ГОРИЗОНТ_СЦЕНАРІЮ = "NEXT_COMPLETED_SEASON_OF_THE_SAME_CROP"
ЧИННА_МОДЕЛЬ_ВАПНА = "app/core/liming.py · потреба()"


def живлення_кількісно(ознаки, хімія, культура, врожай_ц_га, елементи=None,
                       сезон=None, горизонт=ГОРИЗОНТ_СЦЕНАРІЮ, методи=None):
    """Повний кількісний розбір живлення: факт · діагностика · сценарій."""
    проба = проба_поля(ознаки, хімія)
    # Методи беруться з НОСІЯ, якщо виклик їх не передав: поле `S_method`
    # у рядку ґрунту — це відповідь протоколу, і вона мусить діяти всюди.
    if методи is None:
        методи = методи_поля(ознаки, хімія)
    елементи = елементи or ("P", "K", "Mg", "S", "pH")
    рядки, сценарії = [], []
    діагностика_всього = 0.0
    порахованих = 0
    for ключ in елементи:
        р = відгук_елемента(ключ, проба, культура, врожай_ц_га, методи)
        рядки.append(р)
        недобір = р.get("diagnostic_loss_c_ha")
        if недобір is not None:
            порахованих += 1
            діагностика_всього += float(недобір)
            if недобір > 0:
                сценарії.append(сценарій_елемента(
                    ключ, р, культура, врожай_ц_га, сезон, горизонт))
    # Числа кривої — СПРАВЖНІ пораховані величини, і вони мусять потрапити
    # в покриття як числа, а не лишитись усередині довідкового рядка.
    величини = {}
    for р in рядки:
        ключ = р["indicator"]
        сум = (р.get("extraction_compatibility") or {})
        рівень_доказу = (РІВЕНЬ_ФАКТ if сум.get("method_compatible")
                         else РІВЕНЬ_ДІАГНОЗ)
        величини["%s_measured" % ключ] = величина(
            р.get("measured"), р.get("measured_unit"), рівень=рівень_доказу,
            метод=р.get("extraction"), джерело="laboratory protocol",
            чому=None if р.get("measured") is not None
            else "this indicator is not in the protocol")
        величини["%s_critical_level" % ключ] = величина(
            р.get("critical_level"), р.get("measured_unit"),
            рівень=РІВЕНЬ_ДІАГНОЗ, метод=р.get("critical_level_origin"),
            джерело=АВТОРИТЕТ_ҒРУНТУ)
        величини["%s_relative_yield" % ключ] = величина(
            р.get("relative_yield"), "fraction", рівень=РІВЕНЬ_ДІАГНОЗ,
            статус=(ПЕРЕНЕСЕНА_МОДЕЛЬ if р.get("relative_yield") is not None
                    else None),
            метод=р.get("curve"), джерело=АВТОРИТЕТ_ҒРУНТУ,
            невизначеність=ПЕРЕНОСНІСТЬ_КРИВОЇ)
        недобір = р.get("diagnostic_loss_c_ha")
        величини["%s_diagnostic_loss" % ключ] = (
            величина(недобір, "c/ha", рівень=РІВЕНЬ_ДІАГНОЗ,
                     статус=(ЛИШЕ_ДІАГНОСТИКА if недобір else None),
                     метод=р.get("curve"), джерело=АВТОРИТЕТ_ҒРУНТУ,
                     невизначеність=ПЕРЕНОСНІСТЬ_КРИВОЇ)
            if сум.get("method_compatible", True) or недобір is None
            else заблоковано("c/ha", ВИТЯЖКА_НЕСУМІСНА, сум.get("why"),
                             рівень=РІВЕНЬ_ДІАГНОЗ,
                             measured_value_preserved=р.get("measured"),
                             hypothetical_value=недобір))
    return {
        "indicators": рядки,
        "values": величини,
        "sample": {к: в for к, в in проба.items() if в is not None},
        "diagnostic_total_c_ha": (round(діагностика_всього, 3)
                                  if порахованих else None),
        "indicators_with_a_computed_loss": порахованих,
        "indicators_examined": len(рядки),
        # Сума діагностик НЕ дорівнює розриву врожаю — і не мусить.
        "diagnostic_total_equals_the_yield_gap": False,
        "diagnostic_total_is_strictly_attributed": False,
        "why_not_strictly_attributed":
            "the response authority is PROVISIONAL and transferred: it may "
            "split the soil-force budget, but it may not book a historical "
            "cause",
        "scenarios": сценарії,
        "authority": АВТОРИТЕТ_ҒРУНТУ,
        "authority_status": СТАТУС_АВТОРИТЕТУ,
    }


def сценарій_елемента(ключ, рядок, культура, врожай_ц_га=None,
                      сезон=None, горизонт=None):
    """Приріст від переходу «поточний рівень → ОГОЛОШЕНИЙ цільовий рівень».

    ЯК САМЕ, І ЧОМУ НЕ ІНАКШЕ.

        Y_x  = Y / (1 − в_тепер)        досяжний при нульовій втраті
        Y_ц  = Y_x × (1 − в_ціль)       урожай при показнику на цілі
        ΔY   = Y_ц − Y                  = Y_x × (в_тепер − в_ціль)

    `в_ціль` — це втрата, яку та сама крива з тим самим ланцюгом множників
    дає, коли показник стоїть на оголошеній цілі. Тому ΔY — це РІВНО
    оголошений контраст управління, а не повне знімання теоретичної
    втрати: перехід до RY = 1,0 крива нікому не обіцяла.

    ΔY = 0, якщо ціль не дає поліпшення (показник уже на цілі або вище).
    """
    дія = ЕЛЕМЕНТ_ДІЯ.get(ключ)
    в_тепер = рядок.get("loss_fraction")
    в_ціль = рядок.get("loss_fraction_at_target")
    сумісність = рядок.get("extraction_compatibility") or {}
    база_врожаю = врожай_ц_га if врожай_ц_га is not None else None
    спільне = {
        "baseline_crop": культура,
        "baseline_season": сезон,
        "baseline_yield_c_ha": база_врожаю,
        "horizon": горизонт,
        "is_historical_yield_recovery": False,
        "additive_with_other_scenarios": False,
        "extraction_compatibility": сумісність,
    }
    if дія is None or в_тепер is None or в_ціль is None or база_врожаю is None:
        бракує = (НЕМА_ВИМІРУ if (в_тепер is None or в_ціль is None)
                  else НЕМА_ВИХОДУ_ВРОЖАЮ)
        return сценарій(
            дія or "action.soil_sampling",
            базова_лінія=dict(спільне, indicator=ключ,
                              measured=рядок.get("measured")),
            альтернатива={"target_level": рядок.get("target_level")},
            дельта=None, статус=ЗАБЛОКОВАНО, доказ=АВТОРИТЕТ_ҒРУНТУ,
            застосовність="the response curve returned no usable value for "
                          "this indicator on this field",
            horizon=горизонт, baseline_crop=культура, baseline_season=сезон,
            baseline_yield_c_ha=база_врожаю,
            is_historical_yield_recovery=False,
            additive_with_other_scenarios=False,
            method_compatible=сумісність.get("method_compatible"),
            valuation_eligible=False,
            blocked_reason=бракує)
    в_тепер, в_ціль = float(в_тепер), float(в_ціль)
    якщо_повна = в_тепер >= 1.0
    досяжний = None if якщо_повна else float(база_врожаю) / (1.0 - в_тепер)
    приріст_ц = (None if досяжний is None
                 else max(0.0, досяжний * (в_тепер - в_ціль)))
    дельта = None if приріст_ц is None else round(приріст_ц / 10.0, 4)
    # Нуль — це результат: оголошена ціль не дає поліпшення.
    статус = (ЗАБЛОКОВАНО if дельта is None else
              ПОРАХОВАНО_НУЛЬ if дельта == 0.0 else ПЕРЕНЕСЕНА_МОДЕЛЬ)
    # Сумісність методу блокує ВІДГУК як застосовний, не сам вимір.
    гіпотеза = not сумісність.get("method_compatible", True)
    return сценарій(
        дія,
        базова_лінія=dict(спільне, indicator=ключ,
                          measured=рядок.get("measured"),
                          unit=рядок.get("measured_unit"),
                          relative_yield_now=рядок.get("relative_yield"),
                          loss_fraction_now=в_тепер,
                          attainable_yield_c_ha=(None if досяжний is None
                                                 else round(досяжний, 3))),
        альтернатива={"target": ("authority threshold"
                                 if рядок.get("curve")
                                 == "кислотність_три_кроки"
                                 else "authority critical level"),
                      "target_level": рядок.get("target_level"),
                      "unit": рядок.get("measured_unit"),
                      "loss_fraction_at_target": в_ціль,
                      "target_removes_the_whole_theoretical_loss":
                          abs(в_ціль) <= 1e-12},
        дельта=дельта,
        одиниця="t/ha",
        застосовність=("a corrective application is a decision for the next "
                       "season; the curve describes the level, not the "
                       "product or the rate"),
        доказ={"authority": АВТОРИТЕТ_ҒРУНТУ,
               "authority_status": СТАТУС_АВТОРИТЕТУ,
               "curve": рядок.get("curve"),
               "sources": рядок.get("sources"),
               "response_frequency": рядок.get("response_frequency"),
               "multipliers_applied_on_both_sides": True},
        невизначеність={
            "loss_fraction_removed": round(max(0.0, в_тепер - в_ціль), 6),
            "transferability": ПЕРЕНОСНІСТЬ_КРИВОЇ,
            "ceiling_hit": рядок.get("curve_ceiling_hit"),
            "bounded_range_supported": False,
            "why_no_range": "the authority publishes one response level per "
                            "indicator, not a distribution",
            "method_compatibility_hypothesis": гіпотеза},
        ризик=("correcting one element while another stays limiting may give "
               "no measurable response"),
        модель="відгук_ґрунту · %s" % (рядок.get("curve") or "level curve"),
        статус=статус,
        horizon=горизонт,
        baseline_crop=культура,
        baseline_season=сезон,
        baseline_yield_c_ha=база_врожаю,
        is_historical_yield_recovery=False,
        additive_with_other_scenarios=False,
        # ВОРОТА МЕТОДУ. Відгук на незрозумілій витяжці лишається
        # ЯВНО ПОЗНАЧЕНОЮ ГІПОТЕЗОЮ: ні застосовним, ні придатним до оцінки.
        method_compatible=not гіпотеза,
        is_a_marked_hypothesis=гіпотеза,
        hypothesis_assumption=(
            "assumes the laboratory value is on the same extraction scale the "
            "curve was calibrated on; the laboratory did not state the method"
            if гіпотеза else None),
        applicable=not гіпотеза,
        valuation_eligible=not гіпотеза and дельта not in (None,),
        blocked_reason=(ВИТЯЖКА_НЕСУМІСНА if гіпотеза else None))


# ── ВАПНУВАННЯ · ТЕОРЕТИЧНА ПОТРЕБА ЧИННОЇ МОДЕЛІ ───────────────────────

def вапнування_кількісно(застосовність, рядок_pH, культура=None,
                         врожай_ц_га=None, сезон=None,
                         горизонт=ГОРИЗОНТ_СЦЕНАРІЮ):
    """Числа вапнування — з ЧИННОЇ моделі, без другого калькулятора."""
    статус = застосовність.get("liming_model_status")
    потрібно = застосовність.get("liming_is_required")
    потреба_кг = застосовність.get("liming_requirement_caco3_kg_ha")
    вихід = {
        "liming_model_status": статус,
        "liming_model_basis": застосовність.get("liming_model_basis"),
        "liming_required": потрібно,
        "theoretical_requirement_caco3_kg_ha": потреба_кг,
        "requirement_interval_caco3_kg_ha": застосовність.get(
            "liming_requirement_interval"),
        "rate_source": застосовність.get("liming_model_rate_source"),
        "rate_is_computed_here": False,
        "rate_authority": ЧИННА_МОДЕЛЬ_ВАПНА,
        # Числа вапнування як ВЕЛИЧИНИ · щоб вони потрапили в покриття.
        "values": {
            "theoretical_requirement": величина(
                потреба_кг, "kg CaCO3/ha", рівень=РІВЕНЬ_ДІАГНОЗ,
                метод=ЧИННА_МОДЕЛЬ_ВАПНА,
                джерело=застосовність.get("liming_requirement_authority"),
                чому=None if потреба_кг is not None
                else застосовність.get("liming_model_basis")),
            "measured_exchangeable_acidity": величина(
                (рядок_pH or {}).get("measured"),
                (рядок_pH or {}).get("measured_unit"),
                джерело="laboratory protocol"),
            "authority_threshold": величина(
                (рядок_pH or {}).get("target_level"),
                (рядок_pH or {}).get("measured_unit"),
                рівень=РІВЕНЬ_ДІАГНОЗ, джерело=АВТОРИТЕТ_ҒРУНТУ),
            "relative_yield_now": величина(
                (рядок_pH or {}).get("relative_yield"), "fraction",
                рівень=РІВЕНЬ_ДІАГНОЗ,
                статус=(ПЕРЕНЕСЕНА_МОДЕЛЬ
                        if (рядок_pH or {}).get("relative_yield") is not None
                        else None),
                джерело=АВТОРИТЕТ_ҒРУНТУ,
                невизначеність=ПЕРЕНОСНІСТЬ_КРИВОЇ),
            "diagnostic_loss": величина(
                (рядок_pH or {}).get("diagnostic_loss_c_ha"), "c/ha",
                рівень=РІВЕНЬ_ДІАГНОЗ,
                статус=(ЛИШЕ_ДІАГНОСТИКА
                        if (рядок_pH or {}).get("diagnostic_loss_c_ha")
                        else None),
                джерело=АВТОРИТЕТ_ҒРУНТУ,
                невизначеність=ПЕРЕНОСНІСТЬ_КРИВОЇ),
        },
    }
    if потрібно and рядок_pH and рядок_pH.get("loss_fraction") is not None:
        # ТОЙ САМИЙ КОНТРАСТ, що в елементах: перехід до ПОРОГА авторитету,
        # а не до нульової кислотності. Поріг — 15 % ємності, і на ньому
        # крива сама обіцяє 0,9 відносного урожаю, а не 1,0.
        сцен = сценарій_елемента("pH", рядок_pH, культура, врожай_ц_га,
                                 сезон, горизонт)
        сцен["action_id"] = "action.liming"
        сцен["applicability"] = (
            "the existing liming model concludes %r for this field" % статус)
        доказ = сцен.get("evidence")
        сцен["evidence"] = (dict(доказ, liming_model=ЧИННА_МОДЕЛЬ_ВАПНА)
                            if isinstance(доказ, dict)
                            else {"authority": доказ,
                                  "liming_model": ЧИННА_МОДЕЛЬ_ВАПНА})
        невизн = сцен.get("uncertainty")
        сцен["uncertainty"] = (dict(невизн, lime_reaction_is_not_instant=True)
                               if isinstance(невизн, dict)
                               else {"lime_reaction_is_not_instant": True})
        сцен["risk"] = ("over-liming raises pH beyond the band and can "
                        "depress micronutrient availability")
        вихід["scenario"] = сцен
    else:
        вихід["scenario"] = None
        вихід["why_no_scenario"] = (
            "the existing liming model does not require liming on this field"
            if статус else "the existing liming model returned no status")
    return вихід


# ── РОТАЦІЯ · ФАКТИЧНІ ІНТЕРВАЛИ ────────────────────────────────────────

def ротація_кількісно(культура, попередники, сезони, сезон):
    """Факти послідовності: інтервал повернення, повтор, частка культури."""
    свої = [с for с in сезони if с.get("crop") == культура]
    роки = sorted(int(с["season"]) for с in свої if с.get("season"))
    інтервали = [b - a for a, b in zip(роки, роки[1:])] if len(роки) > 1 else []
    попередні = [п for п in (попередники or ()) if п]
    поспіль = 0
    for п in попередні:
        if п == культура:
            поспіль += 1
        else:
            break
    усіх = len([с for с in сезони if с.get("season")])
    return {
        "crop": культура,
        "seasons_of_this_crop": величина(len(свої), "seasons"),
        "share_of_the_recorded_rotation": величина(
            round(len(свої) / усіх, 4) if усіх else None, "fraction"),
        "return_interval_years": величина(
            min(інтервали) if інтервали else None, "years",
            чому=None if інтервали else "this crop appears once in the record"),
        "mean_return_interval_years": величина(
            round(st.mean(інтервали), 2) if інтервали else None, "years"),
        "consecutive_years_of_this_crop": величина(поспіль + 1, "years"),
        "declared_predecessors": величина(len(попередні), "seasons"),
        "recorded_horizon_years": величина(усіх, "seasons"),
        "rotation_rule_verdict_owner": "Cause Engine P1 · Т3/Т4",
    }


# ── ОБРОБІТОК · ЧАСТОТА І ОБЕРТАННЯ ПЛАСТА ──────────────────────────────

ОБЕРТАЛЬНІ = ("оранка", "плуг", "оборот")


def обробіток_кількісно(історія, сезон):
    """Факти обробітку: скільки операцій, скільки обертальних, яка частка."""
    усі = [з for з in історія if з.get("season") is not None]
    операцій = sum(len(з.get("tillage") or ()) for з in усі)
    обертальних = 0
    сезонів_з_обертанням = 0
    for з in усі:
        свої = [о for о in (з.get("tillage") or ())
                if any(с in str(о).lower() for с in ОБЕРТАЛЬНІ)]
        обертальних += len(свої)
        if свої:
            сезонів_з_обертанням += 1
    цей = next((з for з in усі if int(з["season"]) == int(сезон)), None)
    return {
        "seasons_with_a_tillage_record": величина(len(усі), "seasons"),
        "tillage_operations_recorded": величина(операцій, "operations"),
        "inversion_operations": величина(обертальних, "operations"),
        "seasons_with_inversion": величина(сезонів_з_обертанням, "seasons"),
        "inversion_frequency": величина(
            round(сезонів_з_обертанням / len(усі), 4) if усі else None,
            "fraction"),
        "this_season_operations": величина(
            len((цей or {}).get("tillage") or ()), "operations"),
        "this_season_tillage": list((цей or {}).get("tillage") or ()),
    }


# ── ЗАХИСТ · НАВАНТАЖЕННЯ Й ПОВТОРИ ─────────────────────────────────────

def захист_кількісно(події, діючі, moa_рядки):
    """Факти захисту: обробки за класами, діюча речовина, повтори MoA."""
    за_класом = {}
    for п in події:
        клас = str(п.get("клас") or "невідомо").strip()
        за_класом[клас] = за_класом.get(клас, 0) + 1
    грами = [float(р["г_д_р_на_га"]) for р in діючі
             if р.get("г_д_р_на_га") is not None]
    реконструйовані = sum(1 for р in діючі
                          if float(р.get("частка_реконструйована") or 0) > 0)
    повтори = {str(р.get("moa_group") or р.get("moa_code")):
               р.get("кількість_обробок_цим_moa_за_рік")
               for р in moa_рядки}
    return {
        "application_events": величина(len(події), "events"),
        "events_by_class": за_класом,
        "distinct_modes_of_action": величина(
            len({str(п.get("moa_code")) for п in події if п.get("moa_code")}),
            "modes"),
        "active_ingredient_load_g_ha": величина(
            round(sum(грами), 3) if грами else None, "g/ha",
            рівень=РІВЕНЬ_ДІАГНОЗ,
            статус=ПЕРЕНЕСЕНА_МОДЕЛЬ if грами else None,
            метод="product catalogue rate reconstruction",
            невизначеність="rate reconstructed for %d of %d rows"
                           % (реконструйовані, len(діючі)) if діючі else None,
            чому=None if грами else "no active ingredient row for this season"),
        "rate_is_a_measured_applied_dose": False,
        "applications_per_mode_of_action_this_season": повтори,
        "modes_applied_twice_or_more": величина(
            sum(1 for в in повтори.values() if (в or 0) >= 2), "modes"),
        "per_season_application_limit": заблоковано(
            "applications", НЕМА_МЕТОДУ,
            "no sourced per-season application limit for these modes of "
            "action on these crops"),
        "efficacy_percent": заблоковано(
            "percent", НЕМА_ВИМІРУ,
            "no scouting record of actual pressure and no efficacy function "
            "for these products on these crops"),
    }


# ── ТОЧНІСТЬ · ЗОНАЛЬНИЙ РОЗКИД І МЕЖІ СЦЕНАРІЮ ─────────────────────────

def точність_кількісно(зони, конфлікти, площа_га, розкид):
    """Факти простору плюс чесна межа змінної норми."""
    суттєві = [імʼя for імʼя, р in (розкид or {}).items()
               if (р.get("relative_spread") or 0) >= 0.30]
    return {
        "measured_zones": величина(len(зони), "zones"),
        "zone_conflicts": величина(len(конфлікти), "conflicts"),
        "field_area_ha": величина(площа_га, "ha"),
        "hectares_per_measured_zone": величина(
            round(float(площа_га) / len(зони), 3)
            if (площа_га and зони) else None, "ha/zone"),
        "indicators_with_material_spread": величина(len(суттєві), "indicators"),
        "spread_by_indicator": розкид,
        "variable_rate_delta_y": заблоковано(
            "t/ha", НЕМА_ВІДГУКУ_ДІЇ,
            "no measured per-zone yield and no uniform-versus-variable "
            "management contrast on this field: the gain from differentiating "
            "cannot be estimated, and soil variation alone does not establish "
            "it", рівень=РІВЕНЬ_ДІАГНОЗ),
        "zonal_correction_scenario_requires": [
            "measured per-zone yield OR a zonal management contrast",
            "a per-zone response model tied to the zonal indicator"],
    }


# ── ГІБРИД І СІВБА · ФАКТИ Й ЧЕСНІ МЕЖІ ─────────────────────────────────

def гібрид_кількісно(культура, історія, сезон, гібрид_назва):
    """Факти врожайної історії культури на полі. Контраст — не причинність."""
    свої = [(int(р["season"]), float(р["yield_c_ha"])) for р in історія
            if р.get("crop") == культура and р.get("yield_c_ha") is not None]
    свої.sort()
    цей = next((в for р, в in свої if р == int(сезон)), None)
    інші = [в for р, в in свої if р != int(сезон)]
    return {
        "hybrid_recorded": гібрид_назва,
        "seasons_of_this_crop_with_yield": величина(len(свої), "seasons"),
        "this_season_yield_c_ha": величина(цей, "c/ha"),
        "median_of_other_seasons_c_ha": величина(
            round(st.median(інші), 3) if інші else None, "c/ha"),
        "spread_of_other_seasons_c_ha": величина(
            round(max(інші) - min(інші), 3) if len(інші) > 1 else None, "c/ha"),
        "relative_to_own_median": величина(
            round(цей / st.median(інші), 4)
            if (цей and інші and st.median(інші)) else None, "ratio",
            рівень=РІВЕНЬ_ДІАГНОЗ, метод="own-field across-season contrast",
            невизначеність="confounded by weather and by every other "
                           "management decision of those seasons"),
        "contrast_is_a_causal_identification": False,
        "hybrid_response_delta_y": заблоковано(
            "t/ha", НЕМА_МЕТОДУ,
            "no catalogue of maturity group, drought or disease tolerance for "
            "the recorded hybrids, and no trial comparing them on this field",
            рівень=РІВЕНЬ_ДІАГНОЗ),
    }


def d1_кількісно(d1):
    """Числа D1 з їхніми статусами · `null` лишається `null`.

    ДВА ЧИСЛА, ЯКІ НІКОЛИ НЕ СКЛАДАЮТЬСЯ. Орієнтовний історичний внесок
    усередині конверта Y4 і умовний майбутній приріст — це різні
    твердження про різні періоди. Тут вони стоять поруч як два окремі
    показники, і третього «разом» не буває.
    """
    іст = d1["historical_diagnostic"]
    сцен = d1["future_opportunity"]
    контекст = d1["agronomic_context"]
    ген = d1["components"]["gene"]
    норма = d1["components"]["rate"]
    обрана = (d1["direction_level_selection"].get("selected") or {})

    def _величина_складової(складова):
        r = складова.get("ratio_alternative_over_recorded")
        if r is None:
            return заблоковано(
                "ratio", НЕМА_МЕТОДУ, складова.get("reason")
                or "no applicable contrast for this component",
                рівень=РІВЕНЬ_ДІАГНОЗ,
                component=складова.get("subtype"),
                evidence_absence_is_not_a_zero_effect=True)
        return величина(
            r, "ratio", рівень=РІВЕНЬ_ДІАГНОЗ,
            метод=складова.get("evidence_class"),
            джерело=(складова.get("transfer_match") or {}).get("provenance"),
            невизначеність=складова.get("strength"),
            component=складова.get("subtype"),
            ratio_is_alternative_over_recorded=True)

    іст_величина = (
        величина(іст.get("effect_t_ha"), "t/ha", рівень=РІВЕНЬ_ДІАГНОЗ,
                 метод=іст.get("evidence_class"),
                 невизначеність=іст.get("strength"),
                 semantic_role=іст.get("semantic_role"),
                 is_strict_historical_attribution=False,
                 is_a_p2_booking=False,
                 bounded_by_the_y4_envelope=True)
        if іст.get("effect_t_ha") is not None else
        заблоковано("t/ha", НЕМА_МЕТОДУ,
                    іст.get("reason") or іст.get("why")
                    or "no applicable contrast for this field-season",
                    рівень=РІВЕНЬ_ДІАГНОЗ,
                    evidence_absence_is_not_a_zero_effect=True))
    return {
        "d1_crop_group": величина(контекст.get("crop_group"), "crop group",
                                  статус=ПОРАХОВАНО
                                  if контекст.get("crop_group")
                                  else ЗАБЛОКОВАНО,
                                  перешкода=None if контекст.get("crop_group")
                                  else НЕМА_МЕТОДУ),
        "d1_water_regime": величина(контекст.get("water_regime"),
                                    "water regime class"),
        "d1_critical_phase_water_deficit": величина(
            контекст.get("critical_phase_water_deficit"),
            "deficit class", метод="canonical P1 state assessment"),
        "d1_recorded_hybrid": величина(
            контекст.get("recorded_hybrid"), "hybrid name",
            статус=ПОРАХОВАНО if контекст.get("recorded_hybrid")
            else ЗАБЛОКОВАНО,
            перешкода=None if контекст.get("recorded_hybrid") else НЕМА_ВИМІРУ,
            чому=None if контекст.get("recorded_hybrid")
            else "no hybrid or variety in the operation journal"),
        "d1_recorded_seeding_rate": величина(
            контекст.get("seeding_rate_value"),
            контекст.get("seeding_rate_unit_class") or "unit not recorded",
            чому=(контекст.get("seeding_rate_record") or {}).get("why"),
            seed_count_is_not_a_plant_stand=True,
            kg_per_ha_was_not_converted_to_seeds=True),
        "d1_established_plant_population": величина(
            контекст.get("established_plant_population_per_ha"), "plants/ha",
            статус=None if контекст.get("established_plant_population_per_ha")
            else ЗАБЛОКОВАНО,
            перешкода=None if контекст.get(
                "established_plant_population_per_ha") else НЕМА_ВИМІРУ,
            чому=None if контекст.get("established_plant_population_per_ha")
            else "the journal records a seeding rate, not an established "
                 "stand; emergence is not assumed to be complete"),
        "d1_local_practice_rank": величина(
            контекст.get("local_practice_rank"), "practice rank",
            метод="the farm's OWN records of the same crop in the same "
                  "recorded unit",
            external_regional_benchmark_used=False),
        "d1_gene_ratio": _величина_складової(ген),
        "d1_rate_ratio": _величина_складової(норма),
        "d1_selected_component": величина(обрана.get("subtype"), "component",
                                          метод=обрана.get("evidence_class")),
        "d1_historical_diagnostic_t_ha": іст_величина,
        "d1_y4_shortfall_t_ha": величина(
            іст.get("y4_shortfall_t_ha"), "t/ha",
            # This is a calculated reference GAP, not a primary measured
            # field fact, and an available replay is NOT necessarily the
            # owner-accepted Y4. Keep its actual reference provenance.
            рівень=РІВЕНЬ_ДІАГНОЗ,
            статус=(ЛИШЕ_ДІАГНОСТИКА
                    if іст.get("y4_shortfall_t_ha") is not None and
                    (d1.get("signed_yield") or {}).get("reference_class")
                    != "ACCEPTED_Y4_SNAPSHOT"
                    else None),
            джерело="Y4 field×crop×season reference, not a primary Y0 yield",
            reference_class=(d1.get("signed_yield") or {}).get(
                "reference_class"),
            is_accepted_reference=(
                (d1.get("signed_yield") or {}).get("reference_class")
                == "ACCEPTED_Y4_SNAPSHOT"),
            physical_gap_may_be_provisional=True,
            not_a_canonical_historical_money_claim=True),
        "d1_share_of_the_y4_shortfall": величина(
            іст.get("percent_of_the_y4_shortfall_explained"), "fraction",
            рівень=РІВЕНЬ_ДІАГНОЗ,
            метод="bounded diagnostic candidate divided by the Y4 shortfall",
            percent_of_yield_and_fraction_of_the_gap_are_different=True),
        "d1_future_opportunity_t_ha": величина(
            сцен.get("conditional_delta_y"), "t/ha", рівень=РІВЕНЬ_ДІАГНОЗ,
            метод=сцен.get("response_model"),
            статус=None if сцен.get("conditional_delta_y") is not None
            else ЗАБЛОКОВАНО,
            перешкода=None if сцен.get("conditional_delta_y") is not None
            else НЕМА_ВІДГУКУ_ДІЇ,
            чому=сцен.get("why_absent") or сцен.get("blocked_reason"),
            component=сцен.get("d1_component") or сцен.get("blocking_component"),
            evidence_strength=сцен.get("strength"),
            is_conditional_scenario=True,
            is_historical_yield_recovery=False),
        "d1_two_numbers_are_additive": False,
        "d1_component_effects_are_additive": False,
        "d1_null_is_never_zero": True,
    }


def сівба_кількісно(дата, джерело, норма, фактична, вікно=None,
                    придатність=None):
    """Факти сівби плюс точна причина, чому вікна немає.

    `придатність` — перевірений контекст події D2 (E1b). Він НЕ додає
    жодного числа: лише називає типований стан самого запису дати й
    причину, чому фактичної дати немає. Без нього вихід точно такий, як
    був, тому старі читачі нічого не втрачають.
    """
    подія = придатність or {}
    типований = {
        "sowing_date_value_state": подія.get("factual_date_value_state"),
        "why_no_factual_sowing_date": подія.get("no_factual_date_reason"),
        "sowing_date_interval": подія.get("factual_interval"),
        "this_target_is_the_latest_terminal_event": подія.get(
            "this_target_is_the_latest_terminal_event"),
        "d2_numeric_eligibility": подія.get("numeric_eligibility"),
    } if подія else {}
    return {
        "sowing_date": величина(дата, "date",
                                статус=ПОРАХОВАНО if дата else ЗАБЛОКОВАНО,
                                метод=джерело,
                                перешкода=None if дата else НЕМА_ВИМІРУ),
        "sowing_date_is_a_recorded_fact": фактична,
        "sowing_date_source": джерело,
        **типований,
        # НОРМА ВИСІВУ ЛИШАЄТЬСЯ ТУТ ЯК ІСТОРИЧНИЙ ФАКТ ЗАПИСУ — і лише.
        # Її ефект на урожай належить напряму «Гібрид / сорт і норма
        # висіву», і подвійного власника в одного числа не буває.
        "seeding_rate": величина(норма, "units as recorded",
                                 чому=None if норма is not None
                                 else "no seeding rate in the record",
                                 is_a_recorded_fact_only=True,
                                 yield_effect_owner="hybrid"),
        "agronomic_window": вікно or заблоковано(
            "day of year", НЕМА_МЕТОДУ,
            "no sourced optimal sowing window (date range and rate band) for "
            "this crop in this zone"),
        "timing_deviation_days": заблоковано(
            "days", НЕМА_МЕТОДУ,
            "a deviation needs a window to deviate from"),
        "sowing_response_delta_y": заблоковано(
            "t/ha", НЕМА_ВІДГУКУ_ДІЇ,
            "no published function mapping the SOWING DATE to a yield "
            "fraction for these crops in this agronomic context",
            рівень=РІВЕНЬ_ДІАГНОЗ,
            seeding_rate_effect_is_not_evaluated_here=True,
            seeding_rate_effect_owner="hybrid"),
    }


def специфікація():
    """Машиночитний контракт кількісного шару."""
    return {
        "version": ВЕРСІЯ,
        "result_statuses": list(СТАТУСИ),
        "evidence_levels": list(РІВНІ),
        "obstruction_reasons": list(ПЕРЕШКОДИ),
        "soil_response_authority": АВТОРИТЕТ_ҒРУНТУ,
        "soil_response_authority_status": СТАТУС_АВТОРИТЕТУ,
        "soil_response_transferability": ПЕРЕНОСНІСТЬ_КРИВОЇ,
        "provisional_curve_may_book_a_historical_cause": False,
        "provisional_curve_may_support_a_diagnostic_or_scenario": True,
        "nine_direction_effects_sum_to_the_signed_gap": False,
        "diagnostic_total_is_not_the_yield_gap": True,
        "historical_shortfall_is_not_recoverable_opportunity": True,
        "null_is_never_zero": True,
        "scenario_delta_y_is_the_declared_contrast": True,
        "scenario_delta_y_is_full_theoretical_loss_removal": False,
        "scenario_multipliers_applied_on_both_sides": True,
        "scenario_horizon": ГОРИЗОНТ_СЦЕНАРІЮ,
        "scenario_requires_a_horizon_to_be_valued": True,
        "scenarios_are_additive": False,
        "extraction_compatibility_gates_the_response_not_the_measurement":
            True,
        "method_compatibility_states": [МЕТОД_ЧИННИЙ, МЕТОД_ЗАПИСАНИЙ,
                                        МЕТОД_ПІД_ПИТАННЯМ,
                                        МЕТОД_НЕПРИДАТНИЙ, МЕТОД_НЕМАЄ],
        "method_recorded_implies_calibration_compatible": False,
        "calibration_by_indicator": {
            к: {"calibration_extraction": в["calibration_extraction"],
                "calibration_source": в["calibration_source"],
                "harmonisations": sorted(в.get("harmonised") or {})}
            for к, в in КАЛІБРУВАННЯ.items()},
        "conversion_factor_invented": False,
        "method_authority_vocabulary": "app/core/lab.py",
        "second_sulfur_rule_created": False,
        "second_response_authority_created": False,
        "second_liming_calculator_created": False,
    }
