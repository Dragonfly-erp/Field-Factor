# -*- coding: utf-8 -*-
"""D2 «Строки сівби» · ФАКТИЧНА актуальна подія поля та походження дати.

ЩО РОБИТЬ ЦЕЙ МОДУЛЬ. Відповідає на два питання і ні на яке більше:

    1. ЯКУ подію поля зараз оцінює друга пелюстка;
    2. ЧИ є в неї фактична дата сівби, і якщо немає — ЧОМУ саме.

ЧОГО ВІН НЕ РОБИТЬ. Не класифікує завершеність сезону — це робить чинний
`перевірки/y0_factual_data_truth.py`, і другого визначення «завершеного
сезону» не буває. Не оцінює строку, не має вікон, порогів, відсотків,
т/га, грн/га і рекомендацій. Числова придатність події тут завжди
`NOT_EVALUATED`: право на число дають інші, окремо погоджені ворота.

ГОЛОВНЕ ПРАВИЛО ВИБОРУ. Остання завершена подія обирається РАНІШЕ, ніж
хтось питає про дату, модель або ціну. Поле зі свіжим завершеним урожаєм
без записаної дати лишається на своєму свіжому урожаї; старіший сезон із
гарною датою не стає «актуальним» заради того, щоб вийшло число.

ЧОМУ ДОКУМЕНТОВАНА ЗАГИБЕЛЬ ТУТ Є. Робочий список цілей еталона
відфільтрований до `COMPLETED`, і подія з документованим нулем у нього не
попадає. Якби селектор дивився лише туди, остання подія такого поля тихо
відкотилася б на старий успішний посів — тобто загибель зникла б із
картки. Тому події збираються із СИРИХ рядків знімка, а статус кожного
читається з чинного Y0.

Метод про розташування даних нічого не припускає: усе приходить входом.
"""

ВЕРСІЯ_ЧИТАННЯ = "d2-sowing-event/v1.0"

# ── роль події для D2 над ЧИННИМИ статусами Y0 ──────────────────────────
#
# Це НЕ друга класифікація завершеності. Це відповідь на інше питання:
# «чи може ця подія бути поточним об'єктом оцінки строку». Y0 лишається
# єдиним джерелом самого статусу, і жоден статус тут не переназивається.
ЗАВЕРШЕНА = "TERMINAL_COMPLETED"
ЗАГИБЕЛЬ = "TERMINAL_DOCUMENTED_FAILURE"
НЕЗАВЕРШЕНА = "NOT_TERMINAL_UNFINISHED"
НЕВІДОМА = "NOT_TERMINAL_UNKNOWN"

РОЛІ_Y0 = {
    "COMPLETED": ЗАВЕРШЕНА,
    "DOCUMENTED_ZERO_OR_FAILURE": ЗАГИБЕЛЬ,
    "UNFINISHED": НЕЗАВЕРШЕНА,
    "UNKNOWN": НЕВІДОМА,
}
ТЕРМІНАЛЬНІ = (ЗАВЕРШЕНА, ЗАГИБЕЛЬ)

# ── походження записаної дати · ТИПОВАНЕ, з відмовою за замовчуванням ───
#
# ЧОМУ НЕ СЛОВО «З ТАБЛИЦІ» В УМОВІ. Чинний діагностичний предикат
# пелюстки вважає фактичною лише дату з джерелом «факт», «фактична» або
# «журнал», і через це ЖОДНА записана дата цього господарства не є для
# нього фактом. Додати до того переліку ще один рядок означало б зробити
# наступне джерело таким самим невидимим.
#
# Тому тут оголошений перелік ДОПУЩЕНИХ КЛАСІВ, а не слів, і все, що в
# нього не входить, отримує ім'я `PROVENANCE_NOT_ADMITTED` разом із
# збереженим сирим описом. Відмова за замовчуванням безпечна в потрібний
# бік: нове невідоме джерело не стає фактом само собою. Розширення цього
# переліку — окреме рішення, а не правка в адаптері.
#
# Глобальний класифікатор стану дати у звіті цей модуль НЕ змінює: він
# обслуговує й D1, і має власну відповідальність.
З_ТАБЛИЦІ = "RECORDED_IN_SOURCE_TABLE"
ЯК_ФАКТ_У_ДЖЕРЕЛІ = "RECORDED_AS_FACT_IN_SOURCE"
З_ВИПРАВЛЕННЯМ = "RECORDED_WITH_STATED_CORRECTION"
БЕЗ_ПОХОДЖЕННЯ = "RECORDED_WITHOUT_STATED_PROVENANCE"
НИЗЬКА_ВПЕВНЕНІСТЬ = "RECORDED_WITH_LOW_STATED_CONFIDENCE"
РЕКОНСТРУКЦІЯ = "RECONSTRUCTED_BY_ANALOGY"
НЕ_ДОПУЩЕНЕ = "PROVENANCE_NOT_ADMITTED"

# Точні рядки опису, допущені як ЗАПИС. Перші три — ті самі, що вже
# вважає фактичними чинний діагностичний предикат пелюстки: D2 не має
# бути СУВОРІШОЮ за наявну поведінку без причини. Четвертий — опис цього
# знімка, якого тому предикатові бракувало.
ТОЧНІ_КЛАСИ = {
    "факт": ЯК_ФАКТ_У_ДЖЕРЕЛІ,
    "фактична": ЯК_ФАКТ_У_ДЖЕРЕЛІ,
    "журнал": ЯК_ФАКТ_У_ДЖЕРЕЛІ,
    "з таблиці": З_ТАБЛИЦІ,
}
# Родини опису: префікс оголошений, а не вгаданий підрядком «десь усередині».
РОДИНИ_КЛАСІВ = (
    ("реконструкц", РЕКОНСТРУКЦІЯ),
    ("аналог", РЕКОНСТРУКЦІЯ),
    ("виправл", З_ВИПРАВЛЕННЯМ),
)
# Класи, які D2 приймає як ЗАПИСАНУ фактичну дату.
#
# `З_ВИПРАВЛЕННЯМ` тут є, бо це дата з тієї самої таблиці джерела. Але
# саме слово «виправлено» нічого не доводить: стан доказовості
# виправлення лишається `STATED_NOT_DOCUMENTED`, опис і сире значення
# зберігаються дослівно, і жодного документального підтвердження модуль
# не вигадує.
ДОПУЩЕНІ_ЯК_ФАКТ = frozenset({З_ТАБЛИЦІ, ЯК_ФАКТ_У_ДЖЕРЕЛІ, З_ВИПРАВЛЕННЯМ})

НИЗЬКА = "низька"


def роль_події(статус_y0):
    """Статус чинного Y0 → роль події для D2. Невідоме не стає завершеним."""
    return РОЛІ_Y0.get(статус_y0, НЕВІДОМА)


def _текст(значення):
    return str(значення or "").strip()


def походження_дати(рядок_журналу):
    """Клас записаної дати сівби, її сире значення й опис — без домислів.

    Повертає стан навіть тоді, коли дати немає: «немає» має причину, а не
    порожнє місце. Погодну реконструкцію дати цей модуль не читає взагалі:
    дата, відтворена з погоди, не є записом про сівбу.
    """
    рядок = рядок_журналу or {}
    дата = _текст(рядок.get("дата_посіву")) or None
    опис = _текст(рядок.get("джерело_дати_посіву")) or None
    впевненість = _текст(рядок.get("впевненість_дати_посіву")) or None
    у_джерелі = _текст(рядок.get("дата_посіву_у_джерелі")) or None

    основа = {
        "recorded_date": дата,
        "recorded_date_as_in_source": у_джерелі,
        "stated_provenance": опис,
        "stated_confidence": впевненість,
        "date_was_never_reconstructed_from_weather_here": True,
    }
    if not дата:
        return dict(основа, provenance_class=None, is_recorded_fact=False,
                    why="у записі цієї події дати сівби немає")

    зразок = (опис or "").lower()
    низький = (впевненість or "").lower() == НИЗЬКА
    if not опис:
        клас = БЕЗ_ПОХОДЖЕННЯ
    else:
        клас = ТОЧНІ_КЛАСИ.get(зразок)
        if клас is None:
            for префікс, родина in РОДИНИ_КЛАСІВ:
                if зразок.startswith(префікс):
                    клас = родина
                    break
        if клас is None:
            клас = НЕ_ДОПУЩЕНЕ
    # Низька ОГОЛОШЕНА джерелом впевненість сильніша за назву класу:
    # джерело саме сказало, що не впевнене в цій даті.
    if низький and клас in ДОПУЩЕНІ_ЯК_ФАКТ:
        клас = НИЗЬКА_ВПЕВНЕНІСТЬ

    вихід = dict(основа, provenance_class=клас,
                 is_recorded_fact=клас in ДОПУЩЕНІ_ЯК_ФАКТ)
    if клас == З_ВИПРАВЛЕННЯМ:
        вихід["correction_evidence_state"] = "STATED_NOT_DOCUMENTED"
        вихід["why"] = ("опис називає виправлення, але документального "
                        "підтвердження в записі немає; опис і сире "
                        "значення збережені дослівно")
    elif клас == НЕ_ДОПУЩЕНЕ:
        вихід["why"] = ("цей опис походження не входить до оголошеного "
                        "переліку допущених класів D2; розширення переліку "
                        "є окремим рішенням, а не правкою в адаптері")
    elif клас == РЕКОНСТРУКЦІЯ:
        вихід["why"] = "дата відтворена за аналогією, це не запис про сівбу"
    elif клас == НИЗЬКА_ВПЕВНЕНІСТЬ:
        вихід["why"] = "джерело саме оголосило низьку впевненість у цій даті"
    elif клас == БЕЗ_ПОХОДЖЕННЯ:
        вихід["why"] = "у записі немає ні джерела дати, ні впевненості"

    # ІНТЕРВАЛ НЕ СТАЄ ОДНИМ ДНЕМ.
    #
    # Коли в сирому значенні джерела стоїть не той самий одиничний день,
    # що в нормалізованій колонці, одноденність факту НЕ встановлена.
    # Середину інтервалу цей модуль не рахує й не підставляє.
    if у_джерелі and дата and у_джерелі != дата:
        вихід["single_day_is_not_established"] = True
        вихід["source_value_differs_from_normalised_date"] = True
        вихід["why_interval"] = ("сире значення джерела не збігається з "
                                 "нормалізованою датою; одноденність події "
                                 "не доведена, середина не рахується")
    return вихід


def _рік_із_дати(дата):
    try:
        return int(str(дата)[:4])
    except (TypeError, ValueError):
        return None


def рік_сівби(подія_, походження):
    """Рік сівби — ЛИШЕ з фактичної дати. Без дати він не встановлений.

    Для озимих рік сівби і врожайний сезон різні, і вони не зливаються.
    Але біологічну форму культури цей модуль не оголошує: єдиний перелік
    озимих культур у коді лежить у параметрах зі статусом `provisional`
    в коробці «політика консультанта», і канонічна адреса події не має
    на ньому стояти. Тому без записаної дати рік сівби лишається
    невідомим із названою причиною; назвати форму культури — окреме
    погоджене завдання.
    """
    якщо = {"sowing_year": None,
            "sowing_year_state": "NOT_ESTABLISHED_WITHOUT_RECORDED_DATE",
            "winter_sowing_and_harvest_years_are_not_merged": True,
            "crop_biological_form_was_not_asserted_here": True}
    if not походження.get("is_recorded_fact"):
        return якщо
    рік = _рік_із_дати(походження.get("recorded_date"))
    сезон = подія_.get("harvest_season")
    if рік is None:
        return dict(якщо, sowing_year_state="RECORDED_DATE_IS_NOT_PARSABLE")
    якщо = {"sowing_year": рік,
            "sowing_year_state": "ESTABLISHED_FROM_RECORDED_DATE",
            "winter_sowing_and_harvest_years_are_not_merged": True,
            "crop_biological_form_was_not_asserted_here": True}
    if isinstance(сезон, int):
        якщо["seasons_between_sowing_and_harvest"] = сезон - рік
        if рік > сезон:
            якщо["sowing_year_state"] = "RECORDED_DATE_IS_AFTER_HARVEST_SEASON"
            якщо["sowing_year"] = None
            якщо["why"] = ("записана дата сівби пізніша за врожайний сезон; "
                           "це суперечність джерела, а не нова хронологія")
    return якщо


def подія_з_рядка(номер, сирий, статус_y0, вирішена_культура=None):
    """Один сирий рядок знімка → подія поля з її роллю для D2."""
    сирий = сирий or {}
    записана = сирий.get("культура")
    return {
        "canonical_field_id": сирий.get("field_id"),
        "harvest_season": сирий.get("рік"),
        "crop_recorded_in_source": записана,
        "crop": вирішена_культура or записана,
        "crop_was_reconciled": bool(вирішена_культура
                                    and записана
                                    and вирішена_культура != записана),
        "recorded_harvest_date": сирий.get("дата_збирання") or None,
        "recorded_yield_c_ha": сирий.get("врожайність_ц_га"),
        "y0_status": статус_y0,
        "d2_event_role": роль_події(статус_y0),
        "source_row_in_snapshot": номер,
        "source_row_number_is_positional_not_an_identity": True,
    }


def події_поля(поле, дані):
    """УСІ події цього поля зі знімка, у стабільному порядку.

    Беруться сирі рядки, а не робочий список цілей: інакше документована
    загибель і незавершений сезон зникли б із історії поля.
    """
    вихід = []
    for номер in дані.номери_рядків_урожайності():
        сирий = дані.сирий_рядок_урожайності(номер) or {}
        if сирий.get("field_id") != поле:
            continue
        рік = сирий.get("рік")
        вирішена = (дані.сезон(поле, рік) or {}).get("crop")
        вихід.append(подія_з_рядка(
            номер, сирий, дані.статус_рядка_урожайності(номер), вирішена))
    вихід.sort(key=lambda п: (п["harvest_season"] if isinstance(
        п["harvest_season"], int) else -1,
        str(п.get("crop") or ""), п["source_row_in_snapshot"]))
    return вихід


def _попередник(поле, сезон, події):
    """Попередник — культура СУСІДНЬОГО сезону, не «щось рік тому».

    Пропуск у історії не дозволяє назвати давніший відомий запис
    безпосереднім попередником, а відсутня дата збирання лишається
    невідомою: без неї час звільнення поля не встановлений.
    """
    if not isinstance(сезон, int):
        return {"state": "NOT_ESTABLISHED_WITHOUT_HARVEST_SEASON"}
    сусідні = [п for п in події if п.get("harvest_season") == сезон - 1]
    if not сусідні:
        return {"state": "UNKNOWN_NO_ADJACENT_SEASON_ROW",
                "why": ("рядка сезону %s у цього поля немає; рік−1 не "
                        "підміняє доведену послідовність" % (сезон - 1,))}
    if len(сусідні) > 1:
        return {"state": "AMBIGUOUS_SEVERAL_ROWS_IN_ADJACENT_SEASON",
                "harvest_season": сезон - 1,
                "crops": sorted({str(п.get("crop")) for п in сусідні})}
    п = сусідні[0]
    дата = п.get("recorded_harvest_date")
    return {
        "state": "ESTABLISHED_FROM_ADJACENT_SEASON_ROW",
        "harvest_season": сезон - 1,
        "crop": п.get("crop"),
        "y0_status": п.get("y0_status"),
        "recorded_harvest_date": дата,
        "field_release_state": ("RECORDED" if дата
                                else "UNKNOWN_NO_RECORDED_HARVEST_DATE"),
        "a_late_release_does_not_cancel_a_late_sowing": True,
    }


def _площа(поле, дані):
    """Площа ПОДІЇ не вигадується з контуру поля.

    У джерелі врожайності площі події немає. Контур реєстру існує, але
    він не є площею посіву: частковий пересів або часткове збирання
    зробили б із нього завищену базу. Тому контур віддається окремим
    названим числом, а площа події лишається незаписаною.
    """
    сутність = (дані.контекст.поля or {}).get(поле)
    контур = getattr(сутність, "area_ha", None)
    return {
        "event_area_ha": None,
        "event_area_state": "AREA_NOT_RECORDED_FOR_EVENT",
        "registry_contour_ha": контур,
        "registry_contour_is_not_the_event_area": True,
        "why": ("джерело врожайності не містить площі події; контур "
                "реєстру не прирівнюється до засіяної площі"),
    }


def _звʼязок_дати(поле, подія_, дані):
    """Валідований звʼязок події з рядком журналу операцій.

    Join робить ЧИННА перевірка культури з `дані.операція`: розбіжність
    записаної й вирішеної культури лишається блокуванням звʼязку, а не
    приводом приєднати рядок за схожим написанням. Сирі рядки того самого
    ключа перевіряються окремо: дубль ключа — це невизначеність звʼязку,
    а не тихий вибір одного з рядків.
    """
    сезон = подія_.get("harvest_season")
    сирі = дані.операції_сирі(поле, сезон)
    рядок = дані.операція(поле, сезон) or {}
    конфлікт = рядок.get("source_conflict")

    якщо = {
        "journal_rows_state": сирі.get("state"),
        "journal_rows_for_this_key": сирі.get("count",
                                              сирі.get(
                                                  "count_in_deduplicated_view")),
        "crop_gate_is_the_existing_validated_join": True,
    }
    if конфлікт:
        return dict(якщо, link_state="BLOCKED_CROP_MISMATCH",
                    source_conflict=конфлікт,
                    recorded_crop=рядок.get("recorded_crop"),
                    resolved_crop=рядок.get("resolved_crop"),
                    provenance=походження_дати(None),
                    why=("культура журналу не збігається з вирішеною "
                         "культурою цього сезону; звʼязок заблокований"))
    if сирі.get("state") == "RAW_ROWS_AVAILABLE" and (сирі.get("count") or 0) > 1:
        return dict(якщо, link_state="AMBIGUOUS_DUPLICATE_JOURNAL_KEY",
                    provenance=походження_дати(None),
                    why=("на ключ (поле, сезон) у джерелі більше одного "
                         "рядка; жоден із них не обирається тихо"))
    if not рядок:
        return dict(якщо, link_state="NO_OPERATION_JOURNAL_ROW_FOR_THIS_KEY",
                    provenance=походження_дати(None))
    return dict(якщо, link_state="LINKED", provenance=походження_дати(рядок),
                recorded_seeding_rate=рядок.get("норма_висіву"),
                seeding_rate_is_a_recorded_fact_only=True,
                seeding_rate_yield_effect_owner="hybrid")


def поле_має_журнал(поле, дані):
    """Чи є в цього поля журнал операцій ХОЧ НА ОДИН сезон.

    ЧОМУ ЦЕ ОКРЕМА ПРИЧИНА. «Дати немає» буває двох різних походжень:
    журналу операцій для цього поля немає взагалі, або рядок є, а дати в
    ньому немає чи її походження не допущене. Одна спільна причина
    сховала б від читача, що для частини полів бракує самого джерела, а
    не однієї колонки.
    """
    if дані.журнал_сирі:
        return any(р.get("field_id") == поле for р in дані.журнал_сирі
                   if isinstance(р, dict))
    return any(ключ[0] == поле for ключ in (дані.журнал or {}))


# Причини відсутності фактичної дати · кожна названа окремо.
БЕЗ_ЖУРНАЛУ_ПОЛЯ = "ABSENT_NO_OPERATION_JOURNAL_FOR_FIELD"
БЕЗ_РЯДКА_КЛЮЧА = "ABSENT_NO_JOURNAL_ROW_FOR_THIS_KEY"
БЕЗ_ДАТИ_В_РЯДКУ = "ABSENT_NO_DATE_IN_THE_EXISTING_ROW"
ПОХОДЖЕННЯ_НЕ_ФАКТ = "PRESENT_BUT_PROVENANCE_NOT_ADMITTED"
ЗВʼЯЗОК_ЗАБЛОКОВАНО = "BLOCKED_LINK"


def _причина_без_дати(поле, звʼязок, дані):
    стан = звʼязок.get("link_state")
    if стан in ("BLOCKED_CROP_MISMATCH", "AMBIGUOUS_DUPLICATE_JOURNAL_KEY"):
        return ЗВʼЯЗОК_ЗАБЛОКОВАНО
    if стан == "NO_OPERATION_JOURNAL_ROW_FOR_THIS_KEY":
        return (БЕЗ_РЯДКА_КЛЮЧА if поле_має_журнал(поле, дані)
                else БЕЗ_ЖУРНАЛУ_ПОЛЯ)
    походження = звʼязок.get("provenance") or {}
    if not походження.get("recorded_date"):
        return БЕЗ_ДАТИ_В_РЯДКУ
    return ПОХОДЖЕННЯ_НЕ_ФАКТ


def вибрати(поле, дані):
    """Актуальна подія поля для D2 · ДО питання про дату, модель і ціну.

    Повертає три РОЗДІЛЬНІ покажчики. Головний — остання завершена
    подія. Другий і третій є службовою інформацією про покриття, а не
    прихованим fallback: головна картка не переїжджає на них ніколи.
    """
    події = події_поля(поле, дані)
    термінальні = [п for п in події if п["d2_event_role"] in ТЕРМІНАЛЬНІ
                   and isinstance(п.get("harvest_season"), int)]

    вихід = {
        "canonical_field_id": поле,
        "farm_id": дані.контекст.farm_id,
        "method_version": ВЕРСІЯ_ЧИТАННЯ,
        "input_snapshot": дані.контекст.знімок,
        "accepted_reference_snapshot": дані.прийнятий_знімок,
        "y0_classifier_is_the_only_completeness_authority": True,
        "events_examined": len(події),
        "terminal_events": len(термінальні),
        "numeric_eligibility": "NOT_EVALUATED",
        # Цей етап не виробляє жодної числової оцінки ефекту строку:
        # ні відповідності, ні тонн, ні гривень, ні порад.
        "this_stage_produces_no_numeric_effect": True,
        "selection_ignored_date_price_model_by_construction": True,
    }

    if not термінальні:
        return dict(вихід, latest_terminal_event=None,
                    selection_state="NO_TERMINAL_EVENT_FOR_FIELD",
                    latest_event_with_a_recorded_date=None,
                    latest_numerically_eligible_event="NOT_EVALUATED",
                    why=("у цього поля немає ні завершеної події, ні "
                         "документованої загибелі; незавершений сезон "
                         "завершеним не стає"))

    сезон = max(п["harvest_season"] for п in термінальні)
    кандидати = [п for п in термінальні if п["harvest_season"] == сезон]
    дати = [п.get("recorded_harvest_date") for п in кандидати]

    if len(кандидати) > 1:
        if all(дати) and len(set(дати)) == len(дати):
            обрана = max(кандидати, key=lambda п: п["recorded_harvest_date"])
            стан = "SEVERAL_TERMINAL_EVENTS_ORDERED_BY_RECORDED_HARVEST_DATE"
        else:
            # СТАРІШИЙ СЕЗОН СЮДИ НЕ ПІДСТАВЛЯЄТЬСЯ.
            #
            # Неоднозначність актуального сезону — це невизначеність
            # саме цього висновку. Відкотитися на попередній сезон
            # означало б показати старий результат як актуальний.
            return dict(
                вихід, latest_terminal_event=None,
                selection_state="AMBIGUOUS_LATEST_EVENT",
                ambiguous_harvest_season=сезон,
                ambiguous_candidates=len(кандидати),
                ambiguous_crops=sorted({str(п.get("crop")) for п in кандидати}),
                latest_event_with_a_recorded_date=None,
                latest_numerically_eligible_event="NOT_EVALUATED",
                did_not_fall_back_to_an_older_season=True,
                why=("у цьому сезоні більше однієї термінальної події, а "
                     "підтвердженої хронології збирання для їхнього "
                     "впорядкування немає; пересів і дубль не обираються "
                     "за порядком рядків"))
    else:
        обрана = кандидати[0]
        стан = "SELECTED_SINGLE_TERMINAL_EVENT"

    звʼязок = _звʼязок_дати(поле, обрана, дані)
    походження = звʼязок.get("provenance") or {}
    факт_дати = bool(походження.get("is_recorded_fact"))

    подія_повна = dict(обрана)
    подія_повна["date_link"] = звʼязок
    подія_повна["date_provenance"] = походження
    подія_повна.update(рік_сівби(обрана, походження))
    подія_повна["predecessor"] = _попередник(поле, сезон, події)
    подія_повна["area"] = _площа(поле, дані)
    подія_повна["sowing_event_id"] = "%s|%s|%s|row%s" % (
        поле, обрана.get("crop"), сезон, обрана["source_row_in_snapshot"])
    if обрана["d2_event_role"] == ЗАГИБЕЛЬ:
        подія_повна["ratio_contrast_is_not_applicable"] = True
        подія_повна["why_ratio_blocked"] = (
            "документований нуль або загибель не є знаменником відносного "
            "контрасту; це окремий маршрут, а не доказ нульових втрат")

    # Службові покажчики покриття.
    з_датою = None
    for п in sorted(термінальні, key=lambda п: -п["harvest_season"]):
        зв = _звʼязок_дати(поле, п, дані)
        if (зв.get("provenance") or {}).get("is_recorded_fact"):
            з_датою = {"harvest_season": п["harvest_season"],
                       "crop": п.get("crop"),
                       "provenance_class": зв["provenance"]["provenance_class"],
                       "is_the_same_event_as_the_main_card":
                           п["source_row_in_snapshot"]
                           == обрана["source_row_in_snapshot"]}
            break

    return dict(
        вихід,
        selection_state=стан,
        latest_terminal_event=подія_повна,
        factual_sowing_date_is_available=факт_дати,
        no_factual_date_reason=(None if факт_дати
                                else _причина_без_дати(поле, звʼязок, дані)),
        latest_event_with_a_recorded_date=з_датою,
        latest_numerically_eligible_event="NOT_EVALUATED",
        an_older_dated_event_never_replaces_this_one=True,
    )


def покриття(дані):
    """Агрегати покриття по всьому знімку · БЕЗ ідентифікаторів полів.

    Рахує те саме й тим самим чинним Y0, що й валідатор знімка: другої
    класифікації завершеності тут немає.
    """
    поля = дані.поля()
    статуси, роли = {}, {}
    for номер in дані.номери_рядків_урожайності():
        статус = дані.статус_рядка_урожайності(номер)
        статуси[статус] = статуси.get(статус, 0) + 1
        роль = роль_події(статус)
        роли[роль] = роли.get(роль, 0) + 1

    сезони, причини, класи, культури_дат = {}, {}, {}, {}
    стани, з_подією, з_датою = {}, 0, 0
    без_журналу_поля = 0
    for поле in поля:
        вибір = вибрати(поле, дані)
        стан = вибір["selection_state"]
        стани[стан] = стани.get(стан, 0) + 1
        if not поле_має_журнал(поле, дані):
            без_журналу_поля += 1
        подія_ = вибір.get("latest_terminal_event")
        if not подія_:
            continue
        з_подією += 1
        сезон = подія_["harvest_season"]
        сезони[сезон] = сезони.get(сезон, 0) + 1
        if вибір.get("factual_sowing_date_is_available"):
            з_датою += 1
            клас = подія_["date_provenance"]["provenance_class"]
            класи[клас] = класи.get(клас, 0) + 1
            культура = подія_.get("crop")
            культури_дат[культура] = культури_дат.get(культура, 0) + 1
        else:
            причина = вибір["no_factual_date_reason"]
            причини[причина] = причини.get(причина, 0) + 1

    return {
        "method_version": ВЕРСІЯ_ЧИТАННЯ,
        "farm_id": дані.контекст.farm_id,
        "input_snapshot": дані.контекст.знімок,
        "fields_in_registry": len(поля),
        "yield_rows_in_snapshot": len(дані.номери_рядків_урожайності()),
        "y0_status_counts": статуси,
        "d2_event_role_counts": роли,
        "fields_with_a_latest_terminal_event": з_подією,
        "latest_terminal_event_by_harvest_season": сезони,
        "selection_states": стани,
        "fields_without_any_operation_journal_row": без_журналу_поля,
        "latest_events_with_a_factual_sowing_date": з_датою,
        "factual_date_provenance_classes": класи,
        "factual_date_crops": культури_дат,
        "no_factual_date_reasons": причини,
        "journal_duplicate_keys": дані.дублікати_журналу(),
        "numeric_eligibility": "NOT_EVALUATED",
        "these_counts_are_source_coverage_not_a_promise_of_numbers": True,
    }
