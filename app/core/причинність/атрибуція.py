# -*- coding: utf-8 -*-
"""Фізичний недобір → приписані причини + НЕПРИПИСАНЕ.

ПИТАННЯ, НА ЯКЕ ВІДПОВІДАЄ ЦЕЙ МОДУЛЬ. Екран 03 уже знає, СКІЛЬКИ поле
недобрало. Причинний рушій P1 знає, ЩО на ньому стояло і які з цих
механізмів узагалі мають право на число. P2 робить третю, окрему річ:
розкладає конверт недобору на приписану частину й неприписану — так, щоб
наступний крок міг перевести приписані тонни в червоні історичні гроші.

ЗАКОН, ЯКИЙ ТУТ НЕ ПОРУШУЄТЬСЯ НІКОЛИ:

    G = Σ приписане + неприписане

    приписане ≥ 0 · неприписане ≥ 0 · Σ приписане ≤ G

Нормалізації ВГОРУ не існує. Причину ніколи не збільшують, щоб закрити
арифметику, і причин не вигадують, щоб сума зійшлась. НЕПРИПИСАНЕ — це
валідний результат продукту, а не діра в розрахунку: коли приписати нема
чого, приписане = 0, неприписане = весь недобір, і це PASS.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ЦЕНТРАЛЬНА ПРОБЛЕМА P2 · ПЕРЕКРИТТЯ З САМИМ ЕТАЛОНОМ.

Еталон екрана 03 — це рівень, якого ТОГО САМОГО СЕЗОНУ досягли порівнянні
поля цього ж господарства. Вони стояли під тією ж погодою. Тому
абсолютна втрата за FAO-33 — втрата відносно культури БЕЗ водного стресу —
проти локального недобору не ставиться й бронюванню не підлягає.

    недобір              2,42 т/га
    абсолютна вода FAO   4,62 т/га

Це НЕ означає «вода забрала 2,42 т/га локального недобору». Поля, якими
побудовано ті 2,42, теж стояли під тим самим сезоном.

P2 розводить це ДИФЕРЕНЦІАЛОМ:

    водна складова локального недобору
    =
    НАДЛИШКОВИЙ водний штраф цілі ВІДНОСНО її ж peer-полів еталона

    differential = max(0, target_fraction − peer_fraction)
    raw          = differential × канонічний еталон того самого сезону

ЗВІДКИ БЕРУТЬСЯ PEER-ПОЛЯ. З ТОГО САМОГО складу, яким побудований еталон.
Другої когорти P2 не створює, «кращих» полів не вибирає й еталона не
перебудовує: він відтворює склад тим самим рушієм (`app/core/еталон`) на
ТИХ САМИХ збережених параметрах компаратора — і звіряє відтворені центри з
тими, що вже лежать в артефакті (реплей узгоджений, а не «тожсамість
доведена»: ті самі центри й та сама кількість математично не доводять тих
самих історичних ідентичностей).

І ЩЕ ОДНА РІЧ, ЯКУ R1 ВИПРАВИВ, І ВОНА ВАЖЛИВА. Канонічний еталон — це
`top3_center`, медіана ТРЬОХ НАЙВРОЖАЙНІШИХ придатних peer-полів. Отже
недобір прив'язаний саме до цих трьох полів, а не до всього придатного
пулу. Перша редакція P2 брала медіану водного штрафу по ВСЬОМУ пулу — тобто
порівнювала ціль із населенням, яке еталона не визначає. На пулі з шести
полів з урожаями 9,5 · 9,2 · 9,0 · 8,0 · 7,5 · 7,0 еталон стоїть на перших
трьох, а медіана по шістьох сидить між третім і четвертим. Тепер водний
штраф рахується рівно по тих трьох полях, що дають `top3_center`, і це
перевіряється числом: медіана їхніх урожаїв мусить зійтися зі збереженим
`top3_center_t_ha`.

ЧЕТВЕРТЕ ПОЛЕ НЕ ПІДМІНЯЄ ТРЕТЄ. Коли в одного з трьох членів фронтира
немає придатного водного доказу, його НЕ заміняє peer №4: інше поле — інша
фізична сукупність, і еталон тоді представляв би не те, що представляє.
Потрібні три з трьох; при одному чи двох з трьох диференціал лишається
видимим, але бронь нульова.

    БРАК ДОКАЗУ PEER-ПОЛІВ ≠ НУЛЬОВИЙ СТРЕС PEER-ПОЛІВ.

Коли peer-компаратор побудувати нема на чому, водна частина лишається
НЕПРИПИСАНОЮ зі станом `WATER_REFERENCE_OVERLAP_UNRESOLVED`. Вдавати, що
сусідні поля стояли під нульовим стресом, означало б приписати цілі чужу
погоду.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ЧОМУ СЬОГОДНІ ПРОХОДИТЬ ЛИШЕ ВОДА. Бо лише в неї є справжнє джерело
розміру ефекту (FAO-33, і то не на всіх культурах). Конвеєр побудований
загальним, щоб майбутні числові причини заходили без переписування, але
вигадувати числа ґрунту, ротації, обробітку, азоту чи MOA лише тому, що
конвеєр існує, він не буде. Вони лишаються `UNATTRIBUTED`, і це сказано
кодом причини, а не замовчано.

ГРОШЕЙ ТУТ НЕМА. Жодної валюти, жодної гривні, жодного курсу.
"""
import statistics as st

from app.core import canonical_money_ledger as ЛЕД
from app.core import evidence_runtime as E
from app.core import водний_баланс as ВБ
from app.core.причинність import ЗЕРНО
from app.core.причинність import зовнішнє as З
from app.core.причинність import механізми as М
from app.core.причинність import оцінка as О
from app.core.причинність import фаза as Ф

ВЕРСІЯ = "cause-attribution/p2/3.0.0"
СХЕМА = "fieldfactor.cause-attribution/p2/v1.0"
ГРОШІ_В_ЦЬОМУ_КРОЦІ = False

# Допуск тожсамості. Не «приблизно зійшлось»: це округлення т/га до
# четвертого знака, у якому живуть самі числа конверта.
ДОПУСК_Т_ГА = 1e-6
ЗНАКІВ = 6

# ── СТАНИ АТРИБУЦІЇ ────────────────────────────────────────────────────────
ЗАБРОНОВАНО = "ATTRIBUTED"
НЕ_ЗАБРОНОВАНО = "NOT_ATTRIBUTED"
ДІАГНОСТИЧНО = "DIAGNOSTIC_NOT_ATTRIBUTED"

# ── ПРИЧИНИ, ЧОМУ ПРИЧИНА НЕ ЗАБРОНОВАНА ──────────────────────────────────
# Там, де канонічний леджер уже має ім'я, беремо його: двох словників для
# тієї самої думки в продукті не буває.
НЕ_ПРИЧИНА = ЛЕД.ExclusionReason.NOT_A_CAUSE_MONEY_OWNER
ДОКАЗ_НЕ_ПУСКАЄ = ЛЕД.ExclusionReason.EVIDENCE_NOT_ELIGIBLE
ПЕРЕНОСНІСТЬ_НЕ_ПУСКАЄ = ЛЕД.ExclusionReason.TRANSFERABILITY_NOT_PERMITTED
НЕ_ТЕ_ЗЕРНО = ЛЕД.ExclusionReason.WRONG_GRAIN
ДУБЛЬ_CLAIM = ЛЕД.ExclusionReason.DUPLICATE_EFFECT_CLAIM
ПЕРЕТИН_НЕ_РОЗВЕДЕНИЙ = ЛЕД.ExclusionReason.UNRESOLVED_OVERLAP
РОДОВІД_НЕ_СХОДИТЬСЯ = ЛЕД.ExclusionReason.INVALID_CLAIM_LINEAGE
ПОРОЖНІЙ_КОНВЕРТ = ЛЕД.ExclusionReason.ZERO_ENVELOPE

# Своїх імен лише стільки, скільки канонічних не існує.
БЕЗ_ЧИСЛА = "NO_SOURCED_NUMERIC_EFFECT"
ПЕРЕКРИТТЯ_ЕТАЛОНА = "WATER_REFERENCE_OVERLAP_UNRESOLVED"
БЕЗ_НАДЛИШКУ = "NO_EXCESS_OVER_SAME_SEASON_REFERENCE_PEERS"
ПІДТРИМУВАЛЬНИЙ = "SUPPORTING_ROW_NO_SECOND_ALLOCATION"
КОМПАРАТОР_ДІАГНОСТИЧНИЙ = "PEER_COMPARATOR_DIAGNOSTIC_ONLY"
ЕТАЛОН_НЕ_ГОТОВИЙ = "REFERENCE_NOT_MONEY_READY"
ФРОНТИР_ДОКАЗ_НЕПОВНИЙ = "WATER_REFERENCE_FRONTIER_EVIDENCE_INCOMPLETE"
ФРОНТИР_НЕ_ЗБІГСЯ = "REFERENCE_FRONTIER_CENTER_DOES_NOT_REPLAY"
ЯКІСТЬ_НЕ_ПУСКАЄ = "WATER_EVIDENCE_QUALITY_BELOW_CANONICAL_GATE"
ЯКІСТЬ_KY_АНАЛОГІЯ = "KY_ANALOGY"
ЯКІСТЬ_KY_БЕЗ_ДЖЕРЕЛА = "KY_SOURCE_ABSENT"
НІЧИЯ_НЕ_РОЗВЕДЕНА = "TOP3_IDENTITY_AMBIGUOUS_AT_RANK_3_CUTOFF"
НІЧИЯ_НЕПОВНА = "TOP3_TIE_SET_WITHOUT_SUFFICIENT_WATER_EVIDENCE"
МЕТОД_РОЗІЙШОВСЯ = "WATER_METHOD_DISAGREES_BETWEEN_P1_AND_P2"

# ── FIX 2 · ЯКІ ПРИЧИНИ P1 Є ГРОШОВИМИ ВОРОТАМИ, А ЯКІ ПРИЧИННИМИ ─────────
# P1 позначає придатність до атрибуції одним прапорцем, але причини за ним
# різні за природою. «Стану немає» — причинна межа: без експозиції нема чого
# тлумачити, і діагностика теж не має права існувати. А ось
# `LIMITED_TRANSFER` — межа ГРОШЕЙ: перенесення слабке для бронювання, але
# фізичну оцінку воно не скасовує. Друга редакція відкидала всі 30 таких
# рядків ще до розрахунку діагностики.
ГРОШОВІ_ПРИЧИНИ_P1 = frozenset({
    "TRANSFERABILITY_LIMITED_TRANSFER_NOT_MONEY_ELIGIBLE",
    "TRANSFERABILITY_WEAK_TRANSFER_NOT_MONEY_ELIGIBLE",
})

# ── §6 · ДВА РІЗНІ ШАРИ, І ЇХ БІЛЬШЕ НЕ ПЛУТАЮТЬ ──────────────────────────
# ДІАГНОСТИЧНА ФІЗИЧНА ОЦІНКА існує там, де є джерельна модель і порівняння
# взагалі тлумачиться. Вона НЕ зменшує суворого неприписаного й грошей не
# створює. СУВОРЕ БРОНЮВАННЯ проходить усі ворота й лише воно наповнює
# `booked_physical_loss_t_ha`.
#
# «Еталон не для грошей» НЕ означає «фізичного ефекту немає». Саме це
# змішування перша редакція P2 і зробила.
# ТРИ РІЗНІ ВЕЛИЧИНИ, і друга редакція змішувала першу з другою.
#
# 1 · СИРИЙ МОДЕЛЬНИЙ ВОДНИЙ ТИСК. Контрфакт проти peer-полів еталона. Він
#     існує незалежно від того, чи поле взагалі недобрало: поле може стояти
#     під водним тиском і все одно вийти на рівень сусідів або вище. Це
#     доказ агрономічного тиску, і він корисний.
#
# 2 · ДІАГНОСТИЧНИЙ ВНЕСОК У ФІЗИЧНИЙ НЕДОБІР. Та частина тиску, яка може
#     пояснювати САМЕ ЦЕЙ недобір. Вона обмежена недобором зверху — і
#     дорівнює НУЛЮ там, де недобору немає. Модельний тиск без локального
#     недобору поясненим недобором не є ніколи.
#
# 3 · СУВОРЕ БРОНЮВАННЯ. Лише воно наповнює `booked_physical_loss_t_ha` і
#     лише воно колись піде в гроші.
#
# Друга редакція рахувала 2,129 т/га «діагностики», з яких 1,690 сиділи на
# поле-роках із НУЛЬОВИМ недобором. Як тиск це правда; як пояснений недобір
# це було неправдою.
ШАР_ТИСК = "RAW_MODELLED_WATER_PRESSURE"
ШАР_ДІАГНОСТИЧНИЙ = "DIAGNOSTIC_CONTRIBUTION_TO_YIELD_GAP"
ШАР_СУВОРИЙ = "STRICT_MONEY_ELIGIBLE_PHYSICAL_BOOKING"
ТИСК_БЕЗ_НЕДОБОРУ = "MODELLED_PRESSURE_WITHOUT_LOCAL_YIELD_GAP"

# ── СТАН PEER-КОМПАРАТОРА ─────────────────────────────────────────────────
КОМПАРАТОР_ЯКІСНИЙ = "QUALIFIED"
КОМПАРАТОР_ДІАГНОСТИКА = "DIAGNOSTIC"
КОМПАРАТОР_НЕМАЄ = "NOT_ESTABLISHED"

# Мінімум придатних peer-полів для компаратора НЕ оголошується тут. Це те
# саме число, яким рушій еталона вже вирішує, чи існує центр верхівки
# (`фронтир.МІНІМУМ_ДЛЯ_ЦЕНТРУ`), і воно приходить разом зі СКЛАДОМ. Ні
# скопіювати його сюди, ні імпортувати рушія еталона метод не має права:
# перше створило б друге оголошення того самого порога, друге зламало б
# межу, якою доведено, що еталон тут не перераховується.


# ── ВОДНА ЧАСТКА ОДНОГО ПОЛЕ-РОКУ ─────────────────────────────────────────

class ВодаПоля:
    """Водна частка FAO-33 одного поле-року · з ЯКІСТЮ, а не лише з числом.

    `fraction` — частка втрати відносно врожаю БЕЗ водного стресу:
    `f = 1 − Ya/Yx`. Множник її — СЕЗОННЕ відношення ETa/ETc, бо Ky у
    параметрах оголошений на весь вегетаційний період. Критична фаза
    лишається поруч як доказ ЧАСУ.
    """

    __slots__ = ("field", "crop", "season", "fraction", "season_ratio",
                 "phase_ratio", "reason", "phase_evidence", "ky", "quality",
                 "observed_yield_c_ha")

    def __init__(self, field, crop, season, fraction=None, season_ratio=None,
                 phase_ratio=None, reason=None, phase_evidence=None, ky=None,
                 quality=None, observed_yield_c_ha=None):
        self.field = field
        self.crop = crop
        self.season = season
        self.fraction = fraction
        self.season_ratio = season_ratio
        self.phase_ratio = phase_ratio
        self.reason = reason
        self.phase_evidence = phase_evidence
        self.ky = ky or {}
        self.quality = quality or {}
        self.observed_yield_c_ha = observed_yield_c_ha

    @property
    def є(self):
        return self.fraction is not None

    @property
    def прапорці_якості(self):
        """Прапорці слабкості моделі ПЛЮС обмеження самого джерела Ky."""
        прапорці = list(self.quality.get("water_model_quality_flags") or ())
        клас = self.ky.get("provenance_class")
        if клас == З.KY_АНАЛОГІЯ:
            прапорці.append(ЯКІСТЬ_KY_АНАЛОГІЯ)
        elif клас == З.KY_НЕМАЄ:
            прапорці.append(ЯКІСТЬ_KY_БЕЗ_ДЖЕРЕЛА)
        return прапорці

    @property
    def стан_якості(self):
        прапорці = self.прапорці_якості
        if not прапорці:
            return Ф.ЯКІСТЬ_СИЛЬНА
        # Обмеження джерела важить більше за слабкість вікна: без джерельного
        # Ky число взагалі не має права називатись джерельним.
        for сильніше in (ЯКІСТЬ_KY_БЕЗ_ДЖЕРЕЛА, ЯКІСТЬ_KY_АНАЛОГІЯ):
            if сильніше in прапорці:
                return сильніше
        return self.quality.get("water_model_quality_state") or прапорці[0]

    @property
    def сильна(self):
        """Чи годиться ця модель для СУВОРОГО бронювання."""
        return not self.прапорці_якості

    def як_словник(self, маска=None):
        return {"masked_field": маска, "crop": self.crop,
                "season": self.season,
                "observed_yield_c_ha": self.observed_yield_c_ha,
                "whole_season_eta_etc": self.season_ratio,
                "critical_phase_eta_etc": self.phase_ratio,
                "water_effect_fraction": self.fraction,
                "water_method_id": З.МЕТОД_ВОДИ,
                "et_ratio_scope": З.ОБЛАСТЬ_ВІДНОШЕННЯ,
                "water_model_quality_state": self.стан_якості,
                "water_model_quality_flags": self.прапорці_якості,
                "field_specific_strong": self.сильна,
                "phase_evidence": self.phase_evidence,
                "unusable_reason": self.reason,
                "ky": self.ky.get("ky"),
                "ky_provenance_class": self.ky.get("provenance_class"),
                "water_model_provenance": {
                    к: self.quality.get(к) for к in (
                        "sowing_date_source", "sowing_date_is_recorded_fact",
                        "soil_protocol_present",
                        "soil_water_limits_from_cohort_median",
                        "season_window_suspect", "harvest_date_adjusted",
                        "days_without_weather")}}


def вода_поля(контекст, згорток, field, crop, season, урожай=None):
    """Водна частка цього поле-року — ТИМ САМИМ кодом, що й для цілі.

    Нуль тут СПРАВЖНІЙ: поле, у якого сезонне ETa/ETc дорівнює одиниці,
    стояло без водного дефіциту, і це вимір, а не брак доказу. Брак доказу
    називається окремо й у жоден центр не входить.
    """
    погода = (контекст.погода or {}).get((field, crop, season))
    if not погода:
        return ВодаПоля(field, crop, season, observed_yield_c_ha=урожай,
                        reason="SEASON_WEATHER_ROW_MISSING")
    ознаки = (контекст.ознаки_полів or {}).get(field) or {}
    вікно = Ф.вікно(crop, погода, згорток.ряд(погода.get("метеоточка_id")),
                    {к: ознаки.get(к) for к in
                     ("пісок", "глина", "орг_речовина")},
                    згорток.параметри, згорток.медіана_ґрунту)
    if not вікно.є:
        return ВодаПоля(field, crop, season, reason=вікно.стан,
                        phase_evidence=вікно.стан, observed_yield_c_ha=урожай)
    дані = вікно.як_словник()
    сезонне = дані.get("whole_season_eta_etc")
    спільне = dict(phase_ratio=дані.get("critical_phase_eta_etc"),
                   season_ratio=сезонне, phase_evidence=вікно.стан,
                   quality=вікно.якість, observed_yield_c_ha=урожай)
    частка, причина, ky = З.частка_води(crop, сезонне, згорток.параметри)
    if частка is None:
        return ВодаПоля(field, crop, season, reason=причина, ky=ky, **спільне)
    return ВодаПоля(field, crop, season, fraction=float(частка), ky=ky,
                    **спільне)


# ── PEER-КОМПАРАТОР · ТОЙ САМИЙ СКЛАД, ЯКИЙ ПОБУДУВАВ ЕТАЛОН ──────────────

ПРАВИЛО_ФРОНТИРА = ("per-peer FAO-33 counterfactual against the exact top-3 "
                   "yield peers that define top3_center, combined by the "
                   "median of the three peer penalties")

# §4 · Допуск стабільності результату через нічию на відсічці рангу 3.
# Пʼять кілограмів на гектар. Число виконавцеве й оголошене: під ним
# нічого не калібрувалось, і воно вирішує лише, чи вважати результат
# однаковим на всіх допустимих трійках.
ДОПУСК_НІЧИЄЇ_Т_ГА = 0.005
# FIX 4 · допуск звірки водної частки P1 проти P2. Обидві
# рахує той самий код, тож розбіжність мусить бути рівно
# машинним шумом, а не агрономічною різницею.
ДОПУСК_ЧАСТКИ = 1e-9
# Точність, на якій рівність урожаїв узагалі перевіряється. Пул приходить у
# ц/га; четвертий знак у т/га артефакту — це третій знак у ц/га.
ТОЧНІСТЬ_УРОЖАЮ_Ц_ГА = 1e-3


class Контрфакт:
    """Контрфакт проти ОДНОГО peer-поля фронтира.

    `f` — частка втрати відносно врожаю БЕЗ водного стресу, отже спостережений
    урожай peer-поля вже зменшений його ВЛАСНИМ стресом. Тому порівнювати
    треба не з його врожаєм, а з його неявною базою:

        Yx_j      = Yobs_j / (1 − f_j)
        penalty_j = max(0, f_target − f_j) × Yx_j

    Саме цього в першій редакції не було: вона множила різницю часток на
    спостережений еталон, тобто на вже зменшений урожай.
    """

    __slots__ = ("field", "observed_t_ha", "f_peer", "baseline_t_ha",
                 "penalty_t_ha", "quality_state", "strong")

    def __init__(self, field, observed_t_ha, f_peer, baseline_t_ha,
                 penalty_t_ha, quality_state=None, strong=False):
        self.field = field
        self.observed_t_ha = observed_t_ha
        self.f_peer = f_peer
        self.baseline_t_ha = baseline_t_ha
        self.penalty_t_ha = penalty_t_ha
        self.quality_state = quality_state
        self.strong = strong

    def як_словник(self, маска=None):
        return {"masked_field": маска or self.field,
                "observed_yield_t_ha": _округлити(self.observed_t_ha),
                "peer_water_loss_fraction": self.f_peer,
                "implied_no_water_baseline_t_ha": _округлити(
                    self.baseline_t_ha),
                "excess_water_penalty_t_ha": _округлити(self.penalty_t_ha),
                "formula": "max(0, f_target - f_peer) * Yobs_peer / "
                           "(1 - f_peer)",
                "water_model_quality_state": self.quality_state,
                "field_specific_strong": self.strong}


def _баланс(f, урожай_ц_га):
    """Неявна база peer-поля без водного стресу, у т/га. `None` — порахувати не можна."""
    if f is None or урожай_ц_га is None:
        return None
    # Гарантія джерела: 0 <= f < 1. Стеля втрати в параметрах 0,85, тож
    # знаменник не вироджується; але перевірка стоїть, бо від неї залежить
    # поділ, а не лише гарність.
    if not (0.0 <= float(f) < 1.0):
        raise E.InvalidEvidenceState(
            "водна частка поза [0, 1): %r — контрфакт порахувати неможливо" % f)
    return (float(урожай_ц_га) / 10.0) / (1.0 - float(f))


def _нічия_на_відсічці(поля, скільки):
    """§4 · чи стоїть на відсічці рангу 3 нічия, і які трійки вона допускає.

    Трійку відтворює `sort(-урожай, поле)`. Якщо на межі третього місця
    кілька полів мають РІВНИЙ урожай, вибір між ними робить не доказ, а
    алфавіт — і це мусить бути видно, а не вирішене мовчки.
    """
    import itertools
    впорядковані = sorted(поля.items(), key=lambda п: (-float(п[1]), п[0]))
    якщо = {"cutoff_rank": скільки,
            "pool_count": len(поля),
            "yield_precision_c_ha": ТОЧНІСТЬ_УРОЖАЮ_Ц_ГА,
            "tie_at_cutoff": False,
            "tied_fields": [], "valid_top3_sets": 1,
            "chosen_set_rule": "sort by yield descending, then field id "
                               "ascending"}
    if len(впорядковані) <= скільки:
        return якщо, [tuple(впорядковані)]
    поріг = float(впорядковані[скільки - 1][1])
    рівні = [(поле, в) for поле, в in впорядковані
             if abs(float(в) - поріг) <= ТОЧНІСТЬ_УРОЖАЮ_Ц_ГА]
    вище = [(поле, в) for поле, в in впорядковані
            if float(в) - поріг > ТОЧНІСТЬ_УРОЖАЮ_Ц_ГА]
    треба = скільки - len(вище)
    if len(рівні) <= треба:
        return якщо, [tuple(впорядковані[:скільки])]
    набори = [tuple(вище) + tuple(додати)
              for додати in itertools.combinations(рівні, треба)]
    якщо.update(tie_at_cutoff=True,
                tied_fields=[поле for поле, _ in рівні],
                tied_yield_c_ha=round(поріг, 4),
                slots_to_fill=треба,
                valid_top3_sets=len(набори))
    return якщо, набори


class PeerКомпаратор:
    """Водний контрфакт проти ТИХ САМИХ трьох полів, що визначають еталон.

    Не всього придатного пулу. `top3_center` — медіана трьох найврожайніших
    придатних peer-полів, і недобір прив'язаний саме до них.
    """

    __slots__ = ("state", "effect_t_ha", "frontier", "usable", "unusable",
                 "rule", "identity", "reason", "minimum", "pool_count",
                 "center_replay", "counterfactuals", "tie", "tie_sensitivity",
                 "target")

    def __init__(self, state, effect_t_ha=None, frontier=(), usable=(),
                 unusable=(), rule=None, identity=None, reason=None,
                 minimum=None, pool_count=0, center_replay=None,
                 counterfactuals=(), tie=None, tie_sensitivity=None,
                 target=None):
        self.state = state
        self.effect_t_ha = effect_t_ha
        self.frontier = tuple(frontier)
        self.usable = tuple(usable)
        self.unusable = tuple(unusable)
        self.rule = rule
        self.identity = identity or {}
        self.reason = reason
        self.minimum = minimum
        self.pool_count = pool_count
        self.center_replay = center_replay or {}
        self.counterfactuals = tuple(counterfactuals)
        self.tie = tie or {}
        self.tie_sensitivity = tie_sensitivity or {}
        self.target = target

    @property
    def повний_доказ(self):
        return (len(self.frontier) > 0
                and len(self.usable) == len(self.frontier))

    @property
    def якість_пускає(self):
        """§5 · СУВОРЕ бронювання вимагає сильної моделі в цілі й у всіх трьох."""
        if self.target is not None and not self.target.сильна:
            return False
        return bool(self.usable) and all(в.сильна for в in self.usable)

    @property
    def нічия_повна(self):
        """Чи КОЖЕН допустимий склад трійки взагалі вдалося оцінити.

        Набір, у якого бракує водного доказу, не має права тихо зникнути з
        аналізу чутливості: тоді «стабільно» означало б лише «ми подивились
        на ті склади, що порахувались».
        """
        if not self.tie.get("tie_at_cutoff"):
            return True
        оцінено = self.tie_sensitivity.get("sets_evaluated") or 0
        допустимих = self.tie.get("valid_top3_sets") or 0
        return bool(допустимих) and оцінено == допустимих

    @property
    def нічия_стабільна(self):
        if not self.tie.get("tie_at_cutoff"):
            return True
        return bool(self.tie_sensitivity.get("stable_within_tolerance"))

    @property
    def пускає_до_бронювання(self):
        return (self.state == КОМПАРАТОР_ЯКІСНИЙ
                and self.effect_t_ha is not None
                and self.повний_доказ and self.якість_пускає
                and self.нічия_повна and self.нічия_стабільна)

    def якість_зведено(self):
        return {
            "target_water_model_quality_state": (
                self.target.стан_якості if self.target is not None else None),
            "target_field_specific_strong": (
                self.target.сильна if self.target is not None else None),
            "frontier_quality_states": [в.стан_якості for в in self.usable],
            "frontier_all_field_specific_strong": bool(self.usable) and all(
                в.сильна for в in self.usable),
            "canonical_quality_gate_passed": self.якість_пускає,
            "gate_rule": "target AND all three frontier members must be "
                         "FIELD_SPECIFIC_STRONG with a directly sourced Ky",
            "weak_evidence_may_stay_diagnostic": True,
            "weak_evidence_may_not_book_silently": True,
        }

    def як_словник(self, маски=None):
        маски = маски or {}
        return {
            "comparator_state": self.state,
            "water_method_id": З.МЕТОД_ВОДИ,
            "et_ratio_scope": З.ОБЛАСТЬ_ВІДНОШЕННЯ,
            "same_water_method_for_target_and_peers": True,
            "diagnostic_water_effect_t_ha": _округлити(self.effect_t_ha),
            "aggregation_rule": self.rule,
            # ── пул ≠ фронтир, і це видно двома різними числами ──────────
            "qualifying_peer_pool_count": self.pool_count,
            "reference_frontier_member_count": len(self.frontier),
            "reference_frontier_members": [маски.get(поле, поле)
                                           for поле, _ in self.frontier],
            "reference_frontier_yields_c_ha": [round(float(в), 4)
                                               for _, в in self.frontier],
            "reference_frontier_water_evidence_usable": len(self.usable),
            "reference_frontier_water_evidence_missing": len(self.unusable),
            "reference_frontier_water_effect_fractions": [
                в.fraction for в in self.usable],
            "reference_frontier_water_evidence_complete": self.повний_доказ,
            "per_peer_counterfactuals": [
                к.як_словник(маски.get(к.field)) for к in self.counterfactuals],
            "synthetic_peer_created": False,
            "frontier_member_substituted_by_a_lower_yield_peer": False,
            "missing_peer_water_evidence_treated_as_zero": False,
            "required_usable_frontier_members": self.minimum,
            "top3_center_replay": self.center_replay,
            # Коди полів маскуються ТУТ, бо саме тут словник іде назовні:
            # аудит нічиєї тримає ідентичності полів, і сирий код у
            # tracked-артефакті був би даними господарства.
            "top3_cutoff_tie_audit": dict(
                self.tie, sensitivity=self.tie_sensitivity,
                tied_fields=[маски.get(поле, поле)
                             for поле in (self.tie.get("tied_fields") or ())]),
            "water_evidence_quality": self.якість_зведено(),
            "target_water": (self.target.як_словник(маски.get(self.target.field))
                             if self.target is not None else None),
            "membership_identity": self.identity,
            "not_established_reason": self.reason,
            "frontier_peers": [в.як_словник(маски.get(в.field))
                               for в in self.usable],
            "frontier_peers_without_evidence": [
                {"masked_field": маски.get(в.field, в.field),
                 "season": в.season, "unusable_reason": в.reason}
                for в in self.unusable],
            "second_peer_cohort_created": False,
            "reference_rebuilt_by_p2": False,
        }


def _реплей_центру(фронтир, збережене):
    """Чи дають ці три поля саме той `top3_center`, що лежить в артефакті.

    Це і є доказ, що взято ТУ САМУ сукупність, на якій стоїть еталон: не
    «схожі поля», а ті, чия медіана збігається зі збереженим центром.
    """
    збережений = (збережене or {}).get("top3_center_t_ha")
    відтворений = (round(st.median([float(в) for _, в in фронтир]) / 10.0, 4)
                   if фронтир else None)
    зійшлось = (збережений is not None and відтворений is not None
                and abs(збережений - відтворений) <= 5e-4)
    return {
        "stored_top3_center_t_ha": збережений,
        "reproduced_top3_center_t_ha": відтворений,
        "members_used": len(фронтир),
        "replays": bool(зійшлось),
        "rule": "median of the top-3 member yields must equal the stored "
                "top3_center_t_ha; this is what proves the comparator uses "
                "the population the reference stands on",
    }


def _контрфакти(контекст, згорток, ціль, трійка, f_target):
    """Контрфакт по КОЖНОМУ члену трійки. Синтетичного peer тут не буває."""
    придатні, непридатні, контрфакти = [], [], []
    for поле, урожай in трійка:
        в = вода_поля(контекст, згорток, поле, ціль["crop"], ціль["season"],
                      урожай)
        if not в.є:
            непридатні.append(в)
            continue
        придатні.append(в)
        база = _баланс(в.fraction, урожай)
        штраф = max(0.0, float(f_target) - float(в.fraction)) * база
        контрфакти.append(Контрфакт(поле, float(урожай) / 10.0, в.fraction,
                                    база, штраф, в.стан_якості, в.сильна))
    return придатні, непридатні, контрфакти


class ВоротаЕталона:
    """Що сам екран 03 сказав про придатність ЦЬОГО конверта до грошей.

    P2 цих воріт не вигадує й не послаблює: вони вже стоять в артефакті
    еталона (`reference_status`, `reference_money_eligible`,
    `shortfall_money_ready`, `local_empirical_evidence_state`). Діагностичний
    еталон лишається діагностичним і тут: причина видима, диференціал
    порахований і показаний, але фізичної втрати проти такого конверта не
    бронюється. Інакше наступний крок зробив би з діагностичного еталона
    червоні гроші, а ворота, закриті в шарі еталона, відкрилися б тут.
    """

    __slots__ = ("status", "money_eligible", "shortfall_money_ready",
                 "evidence_state")

    def __init__(self, status=None, money_eligible=None,
                 shortfall_money_ready=None, evidence_state=None):
        self.status = status
        self.money_eligible = money_eligible
        self.shortfall_money_ready = shortfall_money_ready
        self.evidence_state = evidence_state

    @property
    def пускає_до_бронювання(self):
        """Бронюємо лише там, де екран 03 сам визнав конверт готовим.

        Невідоме не стає дозволом: коли артефакт про готовність не сказав,
        відповідь — ні.
        """
        return bool(self.money_eligible) and bool(self.shortfall_money_ready)

    def як_словник(self):
        return {"reference_status": self.status,
                "reference_money_eligible": self.money_eligible,
                "shortfall_money_ready": self.shortfall_money_ready,
                "local_empirical_evidence_state": self.evidence_state,
                "permits_physical_booking": self.пускає_до_бронювання,
                "gate_source": "merged Screen 03 reference artifact",
                "gate_weakened_by_p2": False}


class Склад:
    """Peer-поля, якими побудований еталон цієї цілі — як вони ПРИЙШЛИ.

    P2 не вибирає цей склад і не перебудовує еталона. Склад подає прогін,
    відтворивши його тим самим рушієм еталона на ТИХ САМИХ збережених
    параметрах компаратора, і разом зі складом подає ДОКАЗ тожсамості:
    відтворені емпіричні центри проти тих, що вже лежать в артефакті.
    Зійшлись — склад той самий за побудовою. Розійшлись — P2 не має права
    називати його складом еталона, і не називає.

    `мінімум` — той самий мінімум полів, яким рушій еталона кваліфікує
    центр верхівки. Він приходить звідти, а не оголошується тут другий раз.
    """

    __slots__ = ("поля", "тожсамість", "мінімум", "крок", "локальність")

    def __init__(self, поля=None, тожсамість=None, мінімум=3, крок=None,
                 локальність=None):
        self.поля = dict(поля or {})
        self.тожсамість = dict(тожсамість or {})
        self.мінімум = int(мінімум)
        self.крок = крок
        self.локальність = локальність

    @property
    def реплей_узгоджений(self):
        """Чи відтворений склад дає ті самі центри, що збережені в артефакті.

        Саме «узгоджений реплей», а не «доведена тожсамість»: ті самі центри
        й та сама кількість peer-полів математично не доводять, що це ті
        самі історичні ідентичності. Це сильний детермінований збіг, і
        називається він саме так.
        """
        return bool(self.поля) and bool(self.тожсамість.get("centers_match"))

    def фронтир(self, скільки=None):
        """Ті самі peer-поля, що дають `top3_center` — найврожайніші N.

        Порядок: урожай спадно, за рівних урожаїв — ідентичність полів за
        зростанням, щоб склад фронтира був відтворюваний, а не випадковий.
        """
        скільки = self.мінімум if скільки is None else скільки
        впорядковані = sorted(self.поля.items(),
                             key=lambda п: (-float(п[1]), п[0]))
        return tuple(впорядковані[:скільки])

    def як_словник(self, маски=None):
        маски = маски or {}
        фронтир = self.фронтир()
        члени = {поле for поле, _ in фронтир}
        пул = [{"masked_field": маски.get(поле, поле),
                "yield_c_ha": round(float(урожай), 4),
                "is_reference_frontier_member": поле in члени}
               for поле, урожай in sorted(self.поля.items(),
                                         key=lambda п: (-float(п[1]), п[0]))]
        return {"qualifying_peers": пул,
                "qualifying_peer_pool_count": len(self.поля),
                "peer_field_count": len(self.поля),
                "reference_frontier_member_count": len(фронтир),
                "reference_step": self.крок,
                "same_season_locality": self.локальність,
                "membership_identity": self.тожсамість,
                "membership_replay_consistent": self.реплей_узгоджений,
                "qualifying_pool_is_not_the_reference_frontier": True}


def _реплей_центру(фронтир, збережене):
    """Чи дають ці три поля саме той `top3_center`, що лежить в артефакті.

    Це і є доказ, що взято ТУ САМУ сукупність, на якій стоїть еталон: не
    «схожі поля», а ті, чия медіана збігається зі збереженим центром.
    """
    збережений = (збережене or {}).get("top3_center_t_ha")
    якщо = ([round(st.median([float(в) for _, в in фронтир]) / 10.0, 4)]
            if фронтир else [None])
    відтворений = якщо[0]
    зійшлось = (збережений is not None and відтворений is not None
                and abs(збережений - відтворений) <= 5e-4)
    return {
        "stored_top3_center_t_ha": збережений,
        "reproduced_top3_center_t_ha": відтворений,
        "members_used": len(фронтир),
        "replays": bool(зійшлось),
        "rule": "median of the top-3 member yields must equal the stored "
                "top3_center_t_ha; this is what proves the comparator uses "
                "the population the reference stands on",
    }


def peer_компаратор(контекст, згорток, склад, ціль, збережене=None,
                    f_target=None, вода_цілі=None):
    """Діагностичний водний ефект цілі проти ТРЬОХ полів еталона.

    Робастний центр — МЕДІАНА трьох контрфактів, кожен з яких порахований
    проти СВОГО peer-поля. Медіана врожаю одного поля з медіаною частки
    іншого не змішується: синтетичного peer-поля, якого ніколи не було, тут
    не виникає.
    """
    склад = склад if isinstance(склад, Склад) else Склад(склад)
    пул = len(склад.поля)
    спільне_базове = dict(identity=склад.тожсамість, minimum=склад.мінімум,
                          pool_count=пул, target=вода_цілі,
                          rule=ПРАВИЛО_ФРОНТИРА)
    if not склад.поля:
        return PeerКомпаратор(КОМПАРАТОР_НЕМАЄ,
                              reason="NO_SAME_SEASON_REFERENCE_PEER_SET",
                              **спільне_базове)
    нічия, набори = _нічия_на_відсічці(склад.поля, склад.мінімум)
    фронтир = склад.фронтир()
    реплей = _реплей_центру(фронтир, збережене)
    спільне = dict(спільне_базове, frontier=фронтир, center_replay=реплей,
                   tie=нічия)
    if len(фронтир) < склад.мінімум:
        return PeerКомпаратор(
            КОМПАРАТОР_НЕМАЄ, reason="FEWER_THAN_%d_QUALIFYING_PEER_FIELDS"
                                     % склад.мінімум, **спільне)
    if not реплей["replays"]:
        return PeerКомпаратор(КОМПАРАТОР_НЕМАЄ, reason=ФРОНТИР_НЕ_ЗБІГСЯ,
                              **спільне)
    if f_target is None:
        return PeerКомпаратор(КОМПАРАТОР_НЕМАЄ,
                              reason=З.ВІДМОВА_НЕМА_ВІДНОШЕННЯ, **спільне)

    придатні, непридатні, контрфакти = _контрфакти(
        контекст, згорток, ціль, фронтир, f_target)
    спільне.update(usable=придатні, unusable=непридатні,
                   counterfactuals=контрфакти)
    if not контрфакти:
        return PeerКомпаратор(
            КОМПАРАТОР_НЕМАЄ,
            reason="NO_FRONTIER_MEMBER_HAS_USABLE_CRITICAL_PHASE_WATER"
                   "_EVIDENCE", **спільне)
    ефект = float(st.median([к.penalty_t_ha for к in контрфакти]))

    # §4 · чутливість до нічиєї: той самий розрахунок на кожній допустимій
    # трійці. Нестабільний результат канонічним не стає.
    чутливість = _чутливість_нічиєї(контекст, згорток, ціль, набори, f_target,
                                    нічия, ефект)
    спільне["tie_sensitivity"] = чутливість

    повний = len(придатні) == len(фронтир)
    стан = КОМПАРАТОР_ЯКІСНИЙ if повний else КОМПАРАТОР_ДІАГНОСТИКА
    комп = PeerКомпаратор(стан, effect_t_ha=ефект,
                          reason=None if повний else ФРОНТИР_ДОКАЗ_НЕПОВНИЙ,
                          **спільне)
    # Причина лишається названою навіть там, де стан якісний, але ворота
    # суворого бронювання не пускають.
    if комп.state == КОМПАРАТОР_ЯКІСНИЙ and not комп.нічия_стабільна:
        комп.reason = НІЧИЯ_НЕ_РОЗВЕДЕНА
    elif комп.state == КОМПАРАТОР_ЯКІСНИЙ and not комп.якість_пускає:
        комп.reason = ЯКІСТЬ_НЕ_ПУСКАЄ
    return комп


def _чутливість_нічиєї(контекст, згорток, ціль, набори, f_target, нічия,
                       базовий):
    """Той самий водний результат на всіх трійках, допустимих нічиєю."""
    if not нічия.get("tie_at_cutoff"):
        return {"tie_at_cutoff": False, "sets_evaluated": 1,
                "admissible_sets": 1,
                "sets_without_sufficient_evidence": 0,
                "all_admissible_sets_evaluated": True,
                "stable_within_tolerance": True,
                "tolerance_t_ha": ДОПУСК_НІЧИЄЇ_Т_ГА,
                "note": "no tie at the rank-3 cutoff: the frontier identity "
                        "is not ambiguous at the stored yield precision"}
    значення, неоцінені = [], []
    for набір in набори:
        _п, _н, контрфакти = _контрфакти(контекст, згорток, ціль, набір,
                                         f_target)
        if len(контрфакти) == len(набір) and контрфакти:
            значення.append(float(st.median([к.penalty_t_ha
                                             for к in контрфакти])))
        else:
            # Набір БЕЗ достатнього доказу. Він лишається в обліку: мовчки
            # викинути його означало б оголосити стабільність на підмножині.
            неоцінені.append({"members_with_evidence": len(контрфакти),
                              "members_required": len(набір)})
    if not значення:
        return {"tie_at_cutoff": True, "sets_evaluated": 0,
                "admissible_sets": len(набори),
                "sets_without_sufficient_evidence": len(неоцінені),
                "all_admissible_sets_evaluated": False,
                "stable_within_tolerance": False,
                "tolerance_t_ha": ДОПУСК_НІЧИЄЇ_Т_ГА,
                "note": "no tie-admissible set has complete water evidence"}
    розкид = max(значення) - min(значення)
    return {"tie_at_cutoff": True,
            "sets_evaluated": len(значення),
            "admissible_sets": len(набори),
            "sets_without_sufficient_evidence": len(неоцінені),
            "unevaluated_sets": неоцінені,
            "all_admissible_sets_evaluated": not неоцінені,
            "effect_t_ha_min": round(min(значення), ЗНАКІВ),
            "effect_t_ha_max": round(max(значення), ЗНАКІВ),
            "effect_t_ha_spread": round(розкид, ЗНАКІВ),
            "baseline_effect_t_ha": round(базовий, ЗНАКІВ),
            "tolerance_t_ha": ДОПУСК_НІЧИЄЇ_Т_ГА,
            "stable_within_tolerance": (розкид <= ДОПУСК_НІЧИЄЇ_Т_ГА
                                        and not неоцінені),
            "stability_requires_every_admissible_set": True,
            "note": "canonical booking requires the result to be invariant "
                    "across EVERY top-3 set the tie admits; a set without "
                    "sufficient water evidence cannot silently drop out"}


# ── ОДНА ПРЕТЕНЗІЯ НА ЧАСТИНУ КОНВЕРТА ────────────────────────────────────

class Претензія:
    """Одна причина, що претендує на частину фізичного недобору."""

    __slots__ = ("cause_id", "effect_claim_id", "legacy_code", "raw_absolute",
                 "peer_effect", "differential", "raw_attribution", "booked",
                 "effect_state", "evidence_strength", "transferability",
                 "overlap_state", "state", "reason", "cap_factor",
                 "capped", "provenance", "комп", "diagnostic",
                 "diagnostic_state", "money_exclusion", "raw_pressure",
                 "pressure_state")

    def __init__(self, cause_id, effect_claim_id, legacy_code, **поля):
        self.cause_id = cause_id
        self.effect_claim_id = effect_claim_id
        self.legacy_code = legacy_code
        self.raw_absolute = None
        self.peer_effect = None
        self.differential = None
        self.raw_attribution = 0.0
        self.booked = 0.0
        self.effect_state = None
        self.evidence_strength = None
        self.transferability = None
        self.overlap_state = ЛЕД.OverlapState.UNRESOLVED
        self.state = НЕ_ЗАБРОНОВАНО
        self.reason = None
        self.cap_factor = None
        self.capped = False
        self.provenance = {}
        self.комп = None
        # §6 · ДІАГНОСТИЧНА фізична оцінка живе окремо від суворої броні й
        # суворого неприписаного не зменшує.
        # 1 · сирий модельний тиск · 2 · внесок у недобір · 3 · бронь
        self.raw_pressure = None
        self.pressure_state = None
        self.diagnostic = None
        self.diagnostic_state = None
        self.money_exclusion = None
        for імʼя, значення in поля.items():
            setattr(self, імʼя, значення)

    def як_словник(self, маски=None):
        return {
            "cause_id": self.cause_id,
            "legacy_code": self.legacy_code,
            "effect_claim_id": self.effect_claim_id,
            "raw_absolute_effect_t_ha": _округлити(self.raw_absolute),
            "reference_peer_effect_t_ha": _округлити(self.peer_effect),
            "differential_effect_t_ha": _округлити(self.differential),
            "raw_attribution_t_ha": _округлити(self.raw_attribution),
            # ── 1 · СИРИЙ МОДЕЛЬНИЙ ВОДНИЙ ТИСК ─────────────────────────
            # Існує незалежно від недобору. Поясненим недобором НЕ є.
            "raw_modelled_water_pressure_t_ha": _округлити(self.raw_pressure),
            "pressure_state": self.pressure_state,
            "raw_pressure_is_explained_shortfall": False,
            # ── 2 · ДІАГНОСТИЧНИЙ ВНЕСОК У НЕДОБІР · обмежений недобором ─
            "diagnostic_contribution_to_yield_gap_t_ha": _округлити(
                self.diagnostic),
            "diagnostic_state": self.diagnostic_state,
            "diagnostic_contribution_bounded_by_yield_gap": True,
            "money_exclusion_reason": self.money_exclusion,
            "diagnostic_reduces_strict_unattributed": False,
            "diagnostic_becomes_money_automatically": False,
            # ── СУВОРИЙ ШАР · лише він піде в гроші ──────────────────────
            "booked_physical_loss_t_ha": _округлити(self.booked),
            "effect_state": self.effect_state,
            "evidence_strength": self.evidence_strength,
            "transferability_state": self.transferability,
            "overlap_state": self.overlap_state,
            "cap_factor": self.cap_factor,
            "capped_by_envelope": self.capped,
            "attribution_state": self.state,
            "attribution_reason": self.reason,
            "absolute_effect_booked_directly": False,
            "peer_comparator": (self.комп.як_словник(маски)
                                if self.комп is not None else None),
            "provenance": dict(self.provenance,
                               attribution_method_version=ВЕРСІЯ,
                               money_booked_here=False),
        }


def _округлити(x):
    return None if x is None else round(float(x), ЗНАКІВ)


# ── КОНВЕЄР · §7 A–H ──────────────────────────────────────────────────────

def _зерно_збігається(оцінка_словник):
    return оцінка_словник.get("grain") == ЗЕРНО


def _претензія_з_оцінки(о):
    """Претензія з уже готової оцінки P1 — зі станом «ще не розглянута»."""
    return Претензія(
        о["cause_id"], о["effect_claim_id"], о["legacy_code"],
        effect_state=о["effect_state"],
        evidence_strength=о["evidence_strength"],
        transferability=о["transferability_state"],
        provenance={
            "cause_method_version": (о["provenance"] or {}).get(
                "method_version"),
            "critical_phase_seam_version": (о["provenance"] or {}).get(
                "critical_phase_seam_version"),
            "external_effect": (о["provenance"] or {}).get("external_effect"),
            "shortfall_recomputed_here": False,
            "reference_rebuilt_here": False,
        })


def _відсіяти(претензія, причина, перетин=None):
    """Суворої броні немає. Діагностичне число, якщо воно є, НЕ стирається."""
    претензія.state = НЕ_ЗАБРОНОВАНО
    претензія.reason = причина
    претензія.raw_attribution = 0.0
    претензія.booked = 0.0
    if претензія.diagnostic is not None and претензія.money_exclusion is None:
        претензія.money_exclusion = причина
    if перетин is not None:
        претензія.overlap_state = перетин
    return претензія


def _механізм(legacy_code, cause_id):
    for м in М.КАТАЛОГ:
        if м.legacy_code == legacy_code and м.canonical_id == cause_id:
            return м
    return None


def розглянути(о, профіль_конверт, контекст, згорток, склад, ціль,
               ворота=None):
    """Один прохід над однією оцінкою P1 · ПОРЯДОК ВОРІТ ПЕРЕБУДОВАНО.

        СПІЛЬНІ ПРИЧИННІ Й ДОКАЗОВІ ВОРОТА
            → ДІАГНОСТИЧНА ФІЗИЧНА ОЦІНКА
                → ДОДАТКОВІ СУВОРІ ГРОШОВІ ВОРОТА

    Друга редакція ставила грошові ворота першими: рядок із
    `LIMITED_TRANSFER` відкидався ще до того, як діагностика взагалі
    рахувалась. На когорті це 30 із 43 перенесених оцінок — тобто більшість
    водного знання не доходила навіть до тлумачення.

    Що НЕ переїхало в грошові ворота: відсутня експозиція, нерозвʼязаний
    родовід, не те зерно, несумісний еталон і відмови самого джерела. Це
    причинні межі: без них немає чого тлумачити, і діагностики теж немає.
    """
    п = _претензія_з_оцінки(о)
    м = _механізм(о["legacy_code"], о["cause_id"])
    причина_p1 = о["not_eligible_reason"]
    п.provenance = dict(
        п.provenance, p1_not_eligible_reason=причина_p1,
        p1_attribution_eligible=о["attribution_eligible"],
        p1_reason_is_a_money_gate_only=причина_p1 in ГРОШОВІ_ПРИЧИНИ_P1)

    # ── A · чи це справжня канонічна ПРИЧИНА ─────────────────────────────
    if о["mechanism_role"] != М.РОЛЬ_ПРИЧИНА:
        return _відсіяти(п, НЕ_ПРИЧИНА)

    # ── B · причинні й доказові межі P1 · ГРОШОВІ сюда не входять ────────
    if not о["attribution_eligible"] and причина_p1 not in ГРОШОВІ_ПРИЧИНИ_P1:
        причина = причина_p1 or ДОКАЗ_НЕ_ПУСКАЄ
        if причина == "SUPPORTING_ROW_EFFECT_BELONGS_TO_PRIMARY":
            причина = ПІДТРИМУВАЛЬНИЙ
        return _відсіяти(п, причина)

    # ── C · чи є числова сира оцінка ефекту ──────────────────────────────
    if о["effect_estimate"] is None:
        return _відсіяти(п, БЕЗ_ЧИСЛА)
    п.raw_absolute = float(о["effect_estimate"])

    # ── D · чи сходиться родовід claim ───────────────────────────────────
    if not (о["effect_claim_id"] or "").strip():
        return _відсіяти(п, РОДОВІД_НЕ_СХОДИТЬСЯ)
    if not (о["exposure_claim_id"] or "").strip():
        return _відсіяти(п, РОДОВІД_НЕ_СХОДИТЬСЯ)

    # ── E · чи те саме зерно ─────────────────────────────────────────────
    if not _зерно_збігається(о):
        return _відсіяти(п, НЕ_ТЕ_ЗЕРНО)

    # ── F · чи сумісна область ефекту ────────────────────────────────────
    if м is None:
        return _відсіяти(п, РОДОВІД_НЕ_СХОДИТЬСЯ)
    if not м.первинний:
        return _відсіяти(п, ПІДТРИМУВАЛЬНИЙ)

    # ── G · перетин / каскад — вирішується на рівні цілі
    # ── H · перекриття з ПОБУДОВОЮ самого еталона
    if м.canonical_id == "cause.water_stress":
        return _водний_диференціал(п, о, профіль_конверт, контекст, згорток,
                                   склад, ціль, ворота)

    # Інша числова причина колись зайде сюди ж. Доки її перетин з побудовою
    # еталона не оцінений, спірна частина лишається неприписаною.
    return _відсіяти(п, ПЕРЕТИН_НЕ_РОЗВЕДЕНИЙ,
                     ЛЕД.OverlapState.UNRESOLVED)


def _згода_методу(о, вода_цілі):
    """FIX 4 · СПРАВЖНЯ звірка води цілі: що сказав P1 проти того, що бачить P2.

    Прапорець «той самий метод» нічого не доводить. Тому P2 рахує водну
    частку цілі САМ, тим самим кодом, і порівнює з числом, яке приїхало з
    P1. Розходяться за межею точності — суворого бронювання немає: два
    різні числа тієї самої величини означають, що десь поділись різні
    входи, і вибирати між ними на око не можна.
    """
    пров = (о["provenance"] or {}).get("external_effect") or {}
    p1_частка = пров.get("numeric_effect")
    p1_метод = пров.get("water_method_id")
    p2_частка = вода_цілі.fraction if вода_цілі is not None else None
    p2_метод = З.МЕТОД_ВОДИ
    однакові_методи = (p1_метод == p2_метод)
    різниця = (None if (p1_частка is None or p2_частка is None)
               else abs(float(p1_частка) - float(p2_частка)))
    збіглись = (однакові_методи and різниця is not None
                and різниця <= ДОПУСК_ЧАСТКИ)
    return {
        "p1_target_water_fraction": p1_частка,
        "p2_reconstructed_target_water_fraction": p2_частка,
        "absolute_difference": (None if різниця is None
                                else round(різниця, 9)),
        "tolerance": ДОПУСК_ЧАСТКИ,
        "p1_water_method_id": p1_метод,
        "p2_water_method_id": p2_метод,
        "method_ids_identical": однакові_методи,
        "fractions_agree": збіглись,
        "checked_by_recomputation_not_by_flag": True,
        "rule": "P2 recomputes the target water fraction with the same code "
                "it uses for every peer and compares it with the value P1 "
                "shipped; disagreement blocks strict booking",
    }


def _водний_диференціал(п, о, конверт, контекст, згорток, склад, ціль,
                        ворота=None):
    """Водний тиск цілі проти трьох полів еталона · три величини, не одна.

    ПОРЯДОК: спільні причинні ворота вже пройдені вище. Тут рахується СИРИЙ
    МОДЕЛЬНИЙ ТИСК, із нього виводиться ДІАГНОСТИЧНИЙ ВНЕСОК У НЕДОБІР
    (обмежений недобором і нульовий там, де недобору немає), і лише потім
    стоять СУВОРІ ГРОШОВІ ворота.

    ЩО ЦЕ ЧИСЛО Є І ЧИМ ВОНО НЕ Є. Це сезонна водна функція FAO-33:
    періодний Ky × сезонне ETa/ETc. Воно НЕ є виміряною втратою критичної
    фази й так не називається. Критична фаза виявляє ЕКСПОЗИЦІЮ й каже про
    ЧАС; сезонна функція каже про РОЗМІР. Дві різні ролі, і суперечність між
    ними лишається видимою, а не згладженою.
    """
    пров = (о["provenance"] or {}).get("external_effect") or {}
    цільова_частка = пров.get("numeric_effect")
    еталон = конверт.get("reference_t_ha")
    if еталон is None:
        еталон = конверт.get("reference_central_t_ha")
    основа = конверт.get("reference_basis")
    недобір = конверт.get("central_t_ha") or 0.0
    п.provenance = dict(
        п.provenance,
        target_water_fraction=цільова_частка,
        water_method_id=З.МЕТОД_ВОДИ,
        et_ratio_scope=З.ОБЛАСТЬ_ВІДНОШЕННЯ,
        ky_scope="TOTAL_GROWING_PERIOD",
        quantitative_role="WHOLE_SEASON_WATER_EFFECT_SIZE",
        detection_role="CRITICAL_PHASE_EXPOSURE_AND_TIMING",
        is_an_identified_critical_phase_loss=False,
        reference_basis=основа,
        reference_central_t_ha=еталон,
        physical_yield_gap_t_ha=round(недобір, ЗНАКІВ),
        pressure_rule=(
            "per peer j: max(0, f_target - f_j) * Yobs_j / (1 - f_j); "
            "robust centre = median over the exact three frontier members"),
        contribution_rule=(
            "diagnostic contribution to the yield gap = min(raw modelled "
            "pressure, physical yield gap); it is 0 when the gap is 0"))
    if цільова_частка is None or еталон is None:
        return _відсіяти(п, БЕЗ_ЧИСЛА)
    if основа != "EMPIRICAL_LOCAL_PEER_FRONTIER":
        return _відсіяти(п, ПЕРЕКРИТТЯ_ЕТАЛОНА,
                         ЛЕД.OverlapState.OVERLAP_PRESENT)

    # Вода САМОЇ цілі — тим самим кодом, що й peer-поля.
    вода_цілі = вода_поля(контекст, згорток, ціль["field"], ціль["crop"],
                          ціль["season"])
    згода = _згода_методу(о, вода_цілі)
    комп = peer_компаратор(контекст, згорток, склад, ціль,
                           склад.тожсамість.get("stored_centers_t_ha"),
                           цільова_частка, вода_цілі)
    п.комп = комп
    п.provenance = dict(
        п.provenance,
        p1_p2_water_consistency=згода,
        peer_comparator_state=комп.state,
        peer_aggregation_rule=комп.rule,
        qualifying_peer_pool_count=комп.pool_count,
        reference_frontier_member_count=len(комп.frontier),
        reference_frontier_water_evidence_usable=len(комп.usable),
        top3_center_replay=комп.center_replay,
        top3_cutoff_tie_audit=dict(
            комп.tie, sensitivity=комп.tie_sensitivity,
            tied_fields=len(комп.tie.get("tied_fields") or ())),
        water_evidence_quality=комп.якість_зведено(),
        critical_phase_versus_season=_роль_фази(о, вода_цілі))

    if комп.state == КОМПАРАТОР_НЕМАЄ:
        return _відсіяти(п, комп.reason or ПЕРЕКРИТТЯ_ЕТАЛОНА,
                         ЛЕД.OverlapState.OVERLAP_PRESENT)
    if not комп.identity.get("centers_match"):
        return _відсіяти(п, ПЕРЕКРИТТЯ_ЕТАЛОНА,
                         ЛЕД.OverlapState.UNRESOLVED)

    # ── 1 · СИРИЙ МОДЕЛЬНИЙ ВОДНИЙ ТИСК ──────────────────────────────────
    п.raw_pressure = комп.effect_t_ha
    п.differential = комп.effect_t_ha
    п.peer_effect = (st.median([к.f_peer for к in комп.counterfactuals])
                     if комп.counterfactuals else None)

    # ── 2 · ДІАГНОСТИЧНИЙ ВНЕСОК У НЕДОБІР · обмежений недобором ─────────
    тиск = комп.effect_t_ha or 0.0
    внесок = min(тиск, недобір) if недобір > ДОПУСК_Т_ГА else 0.0
    п.diagnostic = внесок
    п.pressure_state = (ШАР_ТИСК if тиск > 0 else None)
    п.diagnostic_state = (ШАР_ДІАГНОСТИЧНИЙ if внесок > 0 else None)
    п.provenance = dict(
        п.provenance,
        raw_modelled_water_pressure_t_ha=_округлити(тиск),
        diagnostic_contribution_to_yield_gap_t_ha=_округлити(внесок),
        pressure_exceeds_the_gap=(тиск > недобір + ДОПУСК_Т_ГА),
        per_peer_penalties_t_ha=[_округлити(к.penalty_t_ha)
                                 for к in комп.counterfactuals],
        peer_water_fraction_median=п.peer_effect)
    if тиск > 0 and недобір <= ДОПУСК_Т_ГА:
        # Тиск є, недобору немає. Це НЕ пояснений недобір, і сума
        # діагностики його не бачить.
        п.state = ДІАГНОСТИЧНО
        п.pressure_state = ШАР_ТИСК
        п.reason = ТИСК_БЕЗ_НЕДОБОРУ
        п.money_exclusion = ПОРОЖНІЙ_КОНВЕРТ
        п.overlap_state = ЛЕД.OverlapState.RESOLVED_NON_OVERLAPPING
        п.booked = 0.0
        return п

    # ── 3 · СУВОРІ ГРОШОВІ ВОРОТА · кожна названа ────────────────────────
    if not комп.повний_доказ:
        return _діагностично(п, комп.reason or ФРОНТИР_ДОКАЗ_НЕПОВНИЙ,
                             ЛЕД.OverlapState.OVERLAP_PRESENT)
    if not комп.нічия_повна:
        return _діагностично(п, НІЧИЯ_НЕПОВНА, ЛЕД.OverlapState.UNRESOLVED)
    if not комп.нічия_стабільна:
        return _діагностично(п, НІЧИЯ_НЕ_РОЗВЕДЕНА,
                             ЛЕД.OverlapState.UNRESOLVED)
    if not згода["fractions_agree"]:
        return _діагностично(п, МЕТОД_РОЗІЙШОВСЯ, ЛЕД.OverlapState.UNRESOLVED)
    if not комп.якість_пускає:
        return _діагностично(п, ЯКІСТЬ_НЕ_ПУСКАЄ,
                             ЛЕД.OverlapState.RESOLVED_NON_OVERLAPPING)
    # FIX 2 · саме ТУТ, а не на початку, стоїть межа переносності: вона
    # грошова, і діагностику вона вже не скасовує.
    якщо_переносність = о["transferability_state"]
    if якщо_переносність and not E.transferability_permits_money(
            якщо_переносність):
        return _діагностично(п, ПЕРЕНОСНІСТЬ_НЕ_ПУСКАЄ,
                             ЛЕД.OverlapState.RESOLVED_NON_OVERLAPPING)
    п.overlap_state = ЛЕД.OverlapState.RESOLVED_NON_OVERLAPPING
    if тиск <= 0:
        return _відсіяти(п, БЕЗ_НАДЛИШКУ,
                         ЛЕД.OverlapState.RESOLVED_NON_OVERLAPPING)
    п.raw_attribution = тиск
    ворота = ворота if ворота is not None else ВоротаЕталона()
    п.provenance = dict(п.provenance, reference_gate=ворота.як_словник())
    if not ворота.пускає_до_бронювання:
        return _діагностично(п, ЕТАЛОН_НЕ_ГОТОВИЙ)
    п.state = ЗАБРОНОВАНО
    п.reason = None
    return п


def _діагностично(п, причина, перетин=None):
    """Суворої броні немає, фізика лишається видимою. Причина названа."""
    п.state = ДІАГНОСТИЧНО
    п.reason = причина
    п.money_exclusion = причина
    п.booked = 0.0
    if перетин is not None:
        п.overlap_state = перетин
    return п


def _роль_фази(о, вода_цілі):
    """FIX 5 · дві РІЗНІ ролі двох відношень, і суперечність між ними.

    Критична фаза ВИЯВЛЯЄ експозицію: саме в ній вирішується врожай.
    Сезонна функція дає РОЗМІР, бо саме на сезон калібрований Ky. Коли
    перша каже «дефіцит був», а друга «втрати нуль» — це не помилка
    реалізації, а межа сезонної форми: вона часу не бачить. Таку
    суперечність видно числом, а не ховають.
    """
    показники = о["observed_indicators"] or {}
    фазне = показники.get("indicator.crop_water_supply_ratio")
    сезонне = (вода_цілі.season_ratio if вода_цілі is not None else None)
    виявлено = о["state_assessment"] == О.СТАН_ВИРАЖЕНИЙ
    розмір = (вода_цілі.fraction if вода_цілі is not None else None)
    return {
        "detection_scope": "CRITICAL_PHASE",
        "detection_state": о["state_assessment"],
        "critical_phase_eta_etc": фазне,
        "effect_scope": З.ОБЛАСТЬ_ВІДНОШЕННЯ,
        "whole_season_eta_etc": сезонне,
        "whole_season_water_loss_fraction": розмір,
        "is_an_identified_critical_phase_loss": False,
        "quantitative_number_names_the_season_not_the_phase": True,
        # Суперечність: фаза кричить, сезон молчить — або навпаки.
        "phase_detected_but_season_shows_no_loss": bool(
            виявлено and розмір is not None and розмір <= 0),
        "season_shows_loss_but_phase_not_detected": bool(
            (not виявлено) and розмір is not None and розмір > 0),
        "phase_is_drier_than_the_season": bool(
            фазне is not None and сезонне is not None
            and float(фазне) < float(сезонне)),
    }


# ── §7 · ЩО САМЕ ЗНАЄ ПРОДУКТ ПРО ЦЮ ЦІЛЬ ────────────────────────────────
# Суворе бронювання — вузька хвіртка, і майже всі рядки через неї не
# проходять. Якщо в полі видно лише забронювані причини, поле виглядає так,
# ніби система про нього не знає нічого. А вона знає: виміряні стани,
# підтверджені кандидати, порушення правил, механізми, які не перевіряються,
# і причини, чому кожен із них не отримав числа.
#
# Онтологія тут НЕ нова: усе читається з канонічного payload P1.
ЗНАННЯ_СТАН = "KNOWN_STATE"
ЗНАННЯ_КАНДИДАТ = "SUPPORTED_CAUSE_CANDIDATE"
ЗНАННЯ_ДІАГНОСТИКА = "DIAGNOSTIC_QUANTITATIVE_EFFECT"
ЗНАННЯ_СУВОРЕ = "STRICT_ATTRIBUTED_EFFECT"
ЗНАННЯ_НЕВІДОМО = "UNKNOWN"
ЗНАННЯ_НЕ_ПЕРЕВІРЯЄТЬСЯ = "REQUIRED_INPUT_MISSING"
ЗНАННЯ_ПОРУШЕННЯ = "RULE_VIOLATION_OR_PRACTICE"
ЗНАННЯ_СИГНАЛ = "SIGNAL_ONLY"

# ── FIX 3 · ЧОТИРИ РІЗНІ РЕЧІ, ЯКІ ОДНА ЛАБОРАТОРНА ПРОБА МОЖЕ ОЗНАЧАТИ ───
# На цьому господарстві протокол один, датований серпнем-вереснем 2026, а
# сезони під оцінкою — 2021–2026. Повторювати цей вимір по всіх роках як
# «виміряний історичний стан» не можна. Але й викидати його не можна:
# частина властивостей ґрунту справді стала, і для них перенесення назад
# законне, тоді як для рухомих елементів це вже ГІПОТЕЗА.
ҒРУНТ_СЕЗОННО_ЧИННИЙ = "SEASON_VALID_HISTORICAL_EVIDENCE"
ҒРУНТ_ПОТОЧНИЙ_СТАН = "MEASURED_CURRENT_SOIL_STATE"
ҒРУНТ_РЕТРОСПЕКТИВНА_ГІПОТЕЗА = (
    "RETROSPECTIVE_HYPOTHESIS_REQUIRES_TEMPORAL_ASSUMPTION")
ҒРУНТ_СТІЙКА_СТРУКТУРА = "PERSISTENT_STRUCTURAL_TRANSFERABLE"

# Які механізми стоять на НАБУТОМУ стані ґрунту: саме вони й підлягають
# часовій класифікації. Гранулометрія і ємність обміну описують поле, а не
# сезон, і проходять окремим класом.
МЕХАНІЗМИ_НАБУТОГО_ҒРУНТУ = frozenset({
    "cause.soil_acidity_constraint", "cause.phosphorus_limitation",
    "cause.potassium_limitation", "cause.magnesium_limitation",
    "cause.sulfur_limitation", "state.soil_organic_matter",
})
# Стійкі властивості того самого протоколу. Вони живлять водний баланс
# (межі вологи з гранулометрії) і поріг калію й магнію (ємність обміну).
СТІЙКІ_ВЛАСТИВОСТІ = ("texture_sand_silt_clay", "cation_exchange_capacity")


def клас_ґрунтового_часу(о):
    """До чого саме придатна ця лабораторна проба щодо ЦЬОГО сезону.

    Правило не послаблюється й не вигадується: його вже оголосив P1 полем
    `measured_before_target_season`. Тут воно лише розкладається на чотири
    різні відповіді замість однієї двійки.
    """
    if о["cause_id"] not in МЕХАНІЗМИ_НАБУТОГО_ҒРУНТУ:
        return None
    п = о["observed_indicators"] or {}
    дата = п.get("measured_at")
    if not дата:
        return {"soil_evidence_temporal_class": None,
                "measured_at": None,
                "reason": "PROTOCOL_DATE_NOT_DECLARED"}
    рік = int(str(дата)[:4])
    if о.get("season") is None:
        return {"soil_evidence_temporal_class": None,
                "measured_at": дата,
                "reason": "TARGET_SEASON_NOT_DECLARED_ON_THE_ASSESSMENT"}
    сезон = int(о["season"])
    if рік < сезон:
        клас = ҒРУНТ_СЕЗОННО_ЧИННИЙ
        пояснення = ("the protocol predates this season, so it is genuine "
                     "season-valid historical evidence")
    elif рік == сезон:
        клас = ҒРУНТ_ПОТОЧНИЙ_СТАН
        пояснення = ("the protocol is dated inside this season's year: it "
                     "describes the CURRENT soil state, not a state measured "
                     "before the crop grew")
    else:
        клас = ҒРУНТ_РЕТРОСПЕКТИВНА_ГІПОТЕЗА
        пояснення = ("the protocol is LATER than this season: reading it as "
                     "that season's soil state is a retrospective hypothesis "
                     "that requires assuming the state did not change")
    return {"soil_evidence_temporal_class": клас,
            "measured_at": дата,
            "protocol_year": рік,
            "target_season": сезон,
            "years_after_the_season": рік - сезон,
            "explanation": пояснення,
            "measured_historical_evidence_invented": False,
            "persistent_properties_of_the_same_protocol": {
                "properties": list(СТІЙКІ_ВЛАСТИВОСТІ),
                "class": ҒРУНТ_СТІЙКА_СТРУКТУРА,
                "why": "granulometry and cation exchange capacity describe "
                       "the field, not the season; transferring them back is "
                       "legitimate and the water balance already relies on "
                       "them",
                "used_by": ["water balance soil moisture limits",
                            "potassium and magnesium critical levels"]}}


def _рівень_знання(о, претензія):
    """Куди саме ця оцінка P1 потрапляє у продуктовій драбині знання."""
    if претензія is not None and претензія.state == ЗАБРОНОВАНО:
        return ЗНАННЯ_СУВОРЕ
    if претензія is not None and (претензія.diagnostic or 0) > 0:
        return ЗНАННЯ_ДІАГНОСТИКА
    if о["state_assessment"] == О.НЕ_ПЕРЕВІРЯЄТЬСЯ:
        return ЗНАННЯ_НЕ_ПЕРЕВІРЯЄТЬСЯ
    if о["mechanism_role"] == М.РОЛЬ_СИГНАЛ:
        return ЗНАННЯ_СИГНАЛ
    якщо_порушення = any(крок.startswith("violation.")
                         for крок in (о["causal_path"] or ()))
    if о["state_assessment"] == О.СТАН_ВИРАЖЕНИЙ:
        if о["mechanism_role"] == М.РОЛЬ_ПРИЧИНА:
            return ЗНАННЯ_ПОРУШЕННЯ if якщо_порушення else ЗНАННЯ_КАНДИДАТ
        return ЗНАННЯ_ПОРУШЕННЯ if якщо_порушення else ЗНАННЯ_СТАН
    if о["state_assessment"] == О.СТАН_НЕВІДОМИЙ:
        return ЗНАННЯ_НЕВІДОМО
    return None


def знання_цілі(запис, претензії):
    """Повний, не обрізаний грошима опис того, що відомо про цей поле-рік."""
    за_claim = {п.effect_claim_id: п for п in претензії}
    рядки = []
    for о in запис["cause_assessments"]:
        п = за_claim.get(о["effect_claim_id"])
        рівень = _рівень_знання(о, п)
        if рівень is None:
            continue
        рядки.append({
            "knowledge_level": рівень,
            "cause_id": о["cause_id"],
            "legacy_code": о["legacy_code"],
            "semantic_type": о["semantic_type"],
            "mechanism_role": о["mechanism_role"],
            "state_assessment": о["state_assessment"],
            "effect_state": о["effect_state"],
            "evidence_strength": о["evidence_strength"],
            "transferability_state": о["transferability_state"],
            "observed_indicators": о["observed_indicators"],
            "missing_inputs": о["missing_inputs"],
            "effect_refusal_reason": о.get("effect_refusal_reason"),
            "p1_not_eligible_reason": о["not_eligible_reason"],
            "raw_modelled_water_pressure_t_ha": (
                _округлити(п.raw_pressure) if п is not None else None),
            "diagnostic_contribution_to_yield_gap_t_ha": (
                _округлити(п.diagnostic) if п is not None else None),
            "strict_booked_t_ha": (_округлити(п.booked)
                                   if п is not None else None),
            "attribution_reason": (п.reason if п is not None else None),
            "quantified_tonnage_invented_for_a_qualitative_state": False,
            # FIX 3 · до чого придатна ця проба щодо ЦЬОГО сезону
            "soil_evidence_temporal": клас_ґрунтового_часу(о),
        })
    рівні = {}
    for р in рядки:
        рівні[р["knowledge_level"]] = рівні.get(р["knowledge_level"], 0) + 1
    return {"rows": рядки, "by_knowledge_level": dict(sorted(рівні.items())),
            "ontology_source": "canonical P1 cause payload",
            "second_cause_ontology_created": False}


# ── КОНВЕРТ ОДНІЄЇ ЦІЛІ ───────────────────────────────────────────────────

def атрибуція_цілі(запис, контекст, згорток, склад, ціль, ворота=None,
                   маски=None):
    """Повний розклад одного `ПОЛЕ × КУЛЬТУРА × СЕЗОН`."""
    конверт = запис["physical_shortfall"]
    недобір = конверт.get("central_t_ha")
    # Недобору в конверті немає — «невідомо» (МКК-46), не нуль: 0.0 лишається лише для арифметики тотожності
    # нижче за течією, а стан конверта й поле `стан` кажуть правду.
    недобір_відомий = недобір is not None
    недобір = 0.0 if недобір is None else float(недобір)
    склад = склад if isinstance(склад, Склад) else Склад(склад)
    ворота = ворота if ворота is not None else ВоротаЕталона()

    претензії = []
    бачені = set()
    for о in запис["cause_assessments"]:
        п = розглянути(о, конверт, контекст, згорток, склад, ціль,
                       ворота)
        # §8 · та сама claim ефекту не бронюється двічі. Перевірка стоїть
        # ПІСЛЯ розгляду, щоб причина дубля була названа, а не прихована.
        if п.state == ЗАБРОНОВАНО and п.effect_claim_id in бачені:
            _відсіяти(п, ДУБЛЬ_CLAIM, ЛЕД.OverlapState.OVERLAP_PRESENT)
        elif п.state == ЗАБРОНОВАНО:
            бачені.add(п.effect_claim_id)
        претензії.append(п)

    # §10 · порожній конверт. Стани причин існують, але історичної втрати
    # вони не створюють, і перевищення у відʼємну втрату не перетворюється.
    if недобір <= ДОПУСК_Т_ГА:
        for п in претензії:
            if (п.raw_pressure or 0) > 0:
                # Модельний тиск є, недобору немає. Рядок лишається
                # ДІАГНОСТИЧНИМ тиском зі своїм іменем: «порожній конверт»
                # сказав би, чого немає, і змовчав про те, що є.
                п.state = ДІАГНОСТИЧНО
                п.reason = ТИСК_БЕЗ_НЕДОБОРУ
                п.money_exclusion = ПОРОЖНІЙ_КОНВЕРТ
                п.pressure_state = ШАР_ТИСК
                п.diagnostic = 0.0
                п.diagnostic_state = None
            elif п.state in (ЗАБРОНОВАНО, ДІАГНОСТИЧНО):
                _відсіяти(п, ПОРОЖНІЙ_КОНВЕРТ)
            п.booked = 0.0
            п.raw_attribution = 0.0
        приписане = 0.0
        неприписане = 0.0
        cap = None
    else:
        # §9 · низхідне узгодження. Ніколи вгору.
        сира_сума = sum(п.raw_attribution for п in претензії
                        if п.state == ЗАБРОНОВАНО)
        cap = None
        if сира_сума > недобір + ДОПУСК_Т_ГА and сира_сума > 0:
            cap = недобір / сира_сума
        for п in претензії:
            if п.state != ЗАБРОНОВАНО:
                п.booked = 0.0
                continue
            if cap is None:
                п.booked = п.raw_attribution
                п.cap_factor = 1.0
                п.capped = False
            else:
                п.booked = п.raw_attribution * cap
                п.cap_factor = round(cap, ЗНАКІВ)
                п.capped = True
            # §5 · бронь ніколи не більша ні за сиру претензію, ні за конверт.
            п.booked = min(п.booked, п.raw_attribution, недобір)
        приписане = sum(п.booked for п in претензії)
        # Тожсамість рахується ВІДНІМАННЯМ від конверта, а не окремою сумою:
        # так залишок не може розійтись із конвертом через округлення.
        неприписане = недобір - приписане

    приписане = round(приписане, ЗНАКІВ)
    неприписане = round(недобір - приписане, ЗНАКІВ)
    сходиться = abs((приписане + неприписане) - round(недобір, ЗНАКІВ))

    return {
        "schema": СХЕМА,
        "attribution_method_version": ВЕРСІЯ,
        "grain": ЗЕРНО,
        "canonical_field_id": запис["canonical_field_id"],
        "field": запис["canonical_field_id"],
        "crop": запис["crop"],
        "season": запис["season"],
        "physical_shortfall_t_ha": round(недобір, ЗНАКІВ),
        "reference_t_ha": конверт.get("reference_t_ha"),
        "reference_basis": конверт.get("reference_basis"),
        "reference_status": конверт.get("reference_status"),
        "shortfall_recomputed_here": False,
        "reference_rebuilt_here": False,
        "reference_peer_membership": склад.як_словник(маски),
        "reference_gate": ворота.як_словник(),
        "envelope_state": ("UNKNOWN_ENVELOPE" if not недобір_відомий
                           else "ZERO_ENVELOPE" if недобір <= ДОПУСК_Т_ГА
                           else "ENVELOPE_PRESENT"),
        "стан": "невідомо" if not недобір_відомий else "розраховано",
        "стан_причина": (None if недобір_відомий
                         else "недобір у конверті відсутній: еталон чи факт не встановлено"),
        "attributions": [п.як_словник(маски) for п in претензії],
        # ── СУВОРИЙ ШАР · тожсамість тримається рівно на ньому ───────────
        "attributed_total_t_ha": приписане,
        "unattributed_t_ha": неприписане,
        "strict_layer": ШАР_СУВОРИЙ,
        # ── 1 · СИРИЙ МОДЕЛЬНИЙ ТИСК · існує й без недобору ─────────────
        "raw_modelled_pressure": [
            {"cause_id": п.cause_id, "legacy_code": п.legacy_code,
             "raw_modelled_water_pressure_t_ha": _округлити(п.raw_pressure),
             "pressure_state": п.pressure_state,
             "exceeds_the_yield_gap": bool(
                 (п.raw_pressure or 0) > недобір + ДОПУСК_Т_ГА)}
            for п in претензії if (п.raw_pressure or 0) > 0],
        "raw_modelled_pressure_total_t_ha": round(sum(
            (п.raw_pressure or 0) for п in претензії), ЗНАКІВ),
        "raw_pressure_is_explained_shortfall": False,
        # ── 2 · ДІАГНОСТИЧНИЙ ВНЕСОК У НЕДОБІР · обмежений недобором ────
        "diagnostic_physical_effects": [
            {"cause_id": п.cause_id, "legacy_code": п.legacy_code,
             "diagnostic_contribution_to_yield_gap_t_ha": _округлити(
                 п.diagnostic),
             "raw_modelled_water_pressure_t_ha": _округлити(п.raw_pressure),
             "money_exclusion_reason": п.money_exclusion,
             "water_evidence_quality": (
                 п.комп.якість_зведено() if п.комп is not None else None)}
            for п in претензії if (п.diagnostic or 0) > 0],
        "diagnostic_contribution_to_yield_gap_t_ha": round(min(
            sum((п.diagnostic or 0) for п in претензії),
            round(недобір, ЗНАКІВ)), ЗНАКІВ),
        "diagnostic_contribution_bounded_by_yield_gap": True,
        "diagnostic_unresolved_remainder_t_ha": round(max(
            0.0, round(недобір, ЗНАКІВ)
            - min(sum((п.diagnostic or 0) for п in претензії),
                  round(недобір, ЗНАКІВ))), ЗНАКІВ),
        "diagnostic_reduces_strict_unattributed": False,
        "diagnostic_is_not_money": True,
        "reference_not_money_ready_means_no_physical_effect": False,
        # ── §7 · усе, що продукт справді знає про цей поле-рік ───────────
        "cause_knowledge": знання_цілі(запис, претензії),
        "envelope_cap_factor": None if cap is None else round(cap, ЗНАКІВ),
        "capped_by_envelope": cap is not None,
        "upward_normalisation_applied": False,
        "causes_invented_to_close_arithmetic": 0,
        "identity_check": {
            "rule": "attributed_total + unattributed == physical_shortfall",
            "attributed_total_t_ha": приписане,
            "unattributed_t_ha": неприписане,
            "physical_shortfall_t_ha": round(недобір, ЗНАКІВ),
            "absolute_difference": round(сходиться, 12),
            "tolerance": ДОПУСК_Т_ГА,
            "holds": сходиться <= ДОПУСК_Т_ГА,
            "attributed_non_negative": приписане >= 0,
            "unattributed_non_negative": неприписане >= -ДОПУСК_Т_ГА,
            "attributed_within_envelope": приписане <= round(недобір, ЗНАКІВ)
                                          + ДОПУСК_Т_ГА,
        },
        "money_present": ГРОШІ_В_ЦЬОМУ_КРОЦІ,
        "currency_present": False,
    }


# ── §7 · ПРОДУКТОВЕ ЗВЕДЕННЯ ПО ПОЛЮ ─────────────────────────────────────

def зведення_полів(розклади, маски=None, площі=None):
    """Поле, а не 120 окремих поле-сезонів — і НЕ лише забронюване.

    Власник думає полем. Якщо в полі видно лише суворо забронювані причини,
    поле виглядає так, ніби система про нього не знає нічого: суворих
    броней на цьому господарстві одиниці. А знає вона багато — виміряні
    стани, підтверджені кандидати, порушення правил, діагностичні числові
    оцінки, механізми, які не перевіряються, і причину по кожному.

    Тому тут поруч стоять ПʼЯТЬ різних речей, і жодна не підміняє іншу:
    фізичний недобір · суворо приписане · суворо неприписане ·
    діагностичні числові оцінки · якісне знання без тонн.

    ТОННИ НА ГЕКТАР ЗА РОКИ НЕ СКЛАДАЮТЬСЯ В ОДИН СЕЗОН. Сума лишається
    лише як `sum_over_field_seasons_t_ha` і підписана саме так; порівнювати
    поля треба середнім або медіаною. Справжні тонни зʼявляються лише там,
    де є авторитетна площа поле-сезону, і не виводяться з нічого.
    """
    маски = маски or {}
    площі = площі or {}
    за_полем = {}
    for р in розклади:
        ключ = р["canonical_field_id"]
        д = за_полем.setdefault(ключ, {
            "masked_field": маски.get(ключ),
            "seasons_evaluated": 0,
            "seasons_with_physical_shortfall": 0,
            "seasons_with_strict_attributed_cause": 0,
            "seasons_with_diagnostic_quantitative_effect": 0,
            "crops": set(),
            "_недобори": [], "_приписане": [], "_діагностика": [],
            "_тонни": [], "_тиск": [],
            "raw_modelled_pressure_by_cause_t_ha": {},
            "soil_evidence_temporal_classes": {},
            "by_season": {},
            "strict_attributed_by_cause_t_ha": {},
            "diagnostic_effect_by_cause_t_ha": {},
            "knowledge_levels": {},
            "known_states": {},
            "supported_cause_candidates": {},
            "rule_violations_and_practices": {},
            "unknown_effect": {},
            "required_input_missing": {},
            "signals_only": {},
            "excluded_cause_reasons": {},
            "water_evidence_quality_states": {},
            "peer_comparator_states": {},
        })
        д["seasons_evaluated"] += 1
        д["crops"].add(р["crop"])
        недобір = р["physical_shortfall_t_ha"]
        приписане = р["attributed_total_t_ha"]
        діагностика = р.get("diagnostic_contribution_to_yield_gap_t_ha") or 0.0
        тиск = р.get("raw_modelled_pressure_total_t_ha") or 0.0
        if недобір > ДОПУСК_Т_ГА:
            д["seasons_with_physical_shortfall"] += 1
            д["_недобори"].append(недобір)
            д["_приписане"].append(приписане)
            д["_діагностика"].append(діагностика)
            площа = (площі.get((ключ, р["season"]))
                     or площі.get(ключ))
            if площа:
                д["_тонни"].append(недобір * float(площа))
        забронь = [а for а in р["attributions"]
                   if а["attribution_state"] == ЗАБРОНОВАНО]
        if забронь:
            д["seasons_with_strict_attributed_cause"] += 1
        # Тиск рахується НА ВСІХ сезонах, бо він існує й без недобору.
        д["_тиск"].append(тиск)
        if (р.get("diagnostic_physical_effects") or ()):
            д["seasons_with_diagnostic_quantitative_effect"] += 1

        знання = (р.get("cause_knowledge") or {}).get("rows") or ()
        полиці = {
            ЗНАННЯ_СТАН: "known_states",
            ЗНАННЯ_КАНДИДАТ: "supported_cause_candidates",
            ЗНАННЯ_ПОРУШЕННЯ: "rule_violations_and_practices",
            ЗНАННЯ_НЕВІДОМО: "unknown_effect",
            ЗНАННЯ_НЕ_ПЕРЕВІРЯЄТЬСЯ: "required_input_missing",
            ЗНАННЯ_СИГНАЛ: "signals_only",
        }
        for рядок in знання:
            ґ = (рядок.get("soil_evidence_temporal") or {}).get(
                "soil_evidence_temporal_class")
            if ґ:
                д["soil_evidence_temporal_classes"][ґ] = (
                    д["soil_evidence_temporal_classes"].get(ґ, 0) + 1)
            рівень = рядок["knowledge_level"]
            д["knowledge_levels"][рівень] = д["knowledge_levels"].get(
                рівень, 0) + 1
            полиця = полиці.get(рівень)
            if полиця:
                к = рядок["cause_id"]
                д[полиця][к] = д[полиця].get(к, 0) + 1
            причина = (рядок.get("attribution_reason")
                       or рядок.get("effect_refusal_reason")
                       or рядок.get("p1_not_eligible_reason"))
            if причина and рівень not in (ЗНАННЯ_СУВОРЕ,):
                д["excluded_cause_reasons"][причина] = (
                    д["excluded_cause_reasons"].get(причина, 0) + 1)

        for а in р["attributions"]:
            якщо = а["cause_id"]
            if а["attribution_state"] == ЗАБРОНОВАНО:
                д["strict_attributed_by_cause_t_ha"][якщо] = round(
                    д["strict_attributed_by_cause_t_ha"].get(якщо, 0.0)
                    + а["booked_physical_loss_t_ha"], ЗНАКІВ)
            if (а.get("diagnostic_contribution_to_yield_gap_t_ha") or 0) > 0:
                д["diagnostic_effect_by_cause_t_ha"][якщо] = round(
                    д["diagnostic_effect_by_cause_t_ha"].get(якщо, 0.0)
                    + а["diagnostic_contribution_to_yield_gap_t_ha"], ЗНАКІВ)
            if (а.get("raw_modelled_water_pressure_t_ha") or 0) > 0:
                д["raw_modelled_pressure_by_cause_t_ha"][якщо] = round(
                    д["raw_modelled_pressure_by_cause_t_ha"].get(якщо, 0.0)
                    + а["raw_modelled_water_pressure_t_ha"], ЗНАКІВ)
            комп = а.get("peer_comparator") or {}
            if комп:
                с = комп.get("comparator_state")
                д["peer_comparator_states"][с] = (
                    д["peer_comparator_states"].get(с, 0) + 1)
                я = ((комп.get("water_evidence_quality") or {}).get(
                    "target_water_model_quality_state"))
                if я:
                    д["water_evidence_quality_states"][я] = (
                        д["water_evidence_quality_states"].get(я, 0) + 1)

        д["by_season"][str(р["season"])] = {
            "crop": р["crop"],
            "physical_shortfall_t_ha": недобір,
            "strict_attributed_t_ha": приписане,
            "strict_unattributed_t_ha": р["unattributed_t_ha"],
            "strict_attributed_share": (round(приписане / недобір, 4)
                                        if недобір > ДОПУСК_Т_ГА else None),
            "diagnostic_contribution_to_yield_gap_t_ha": діагностика,
            "raw_modelled_water_pressure_t_ha": тиск,
            "diagnostic_share_of_gap": (round(діагностика / недобір, 4)
                                        if недобір > ДОПУСК_Т_ГА else None),
            "pressure_without_a_local_yield_gap": bool(
                тиск > 0 and недобір <= ДОПУСК_Т_ГА),
            "strict_attributed_causes": sorted(
                а["cause_id"] for а in забронь),
            "diagnostic_causes": sorted(
                а["cause_id"] for а in (р.get("diagnostic_physical_effects")
                                        or ())),
            "knowledge_levels": (р.get("cause_knowledge") or {}).get(
                "by_knowledge_level"),
            "reference_status": р.get("reference_status"),
            "reference_permits_booking": (р.get("reference_gate") or {}).get(
                "permits_physical_booking"),
        }

    вихід = {}
    for ключ, д in за_полем.items():
        недобори = д.pop("_недобори")
        приписане = д.pop("_приписане")
        діагностика = д.pop("_діагностика")
        тонни = д.pop("_тонни")
        тиски = д.pop("_тиск")
        д["raw_modelled_pressure_history"] = _історія(
            [в for в in тиски if в > 0])
        д["crops"] = sorted(д["crops"])
        д["physical_shortfall_history"] = _історія(недобори)
        д["strict_attributed_history"] = _історія(приписане)
        д["diagnostic_effect_history"] = _історія(діагностика)
        сума_н = sum(недобори)
        д["strict_attributed_share_of_shortfall"] = (
            round(sum(приписане) / сума_н, 4) if сума_н > 0 else None)
        д["strict_unattributed_share_of_shortfall"] = (
            round((сума_н - sum(приписане)) / сума_н, 4)
            if сума_н > 0 else None)
        д["diagnostic_share_of_shortfall"] = (
            round(sum(діагностика) / сума_н, 4) if сума_н > 0 else None)
        # §9 · справжні тонни лише за авторитетною площею. Площу не виводимо.
        д["total_tonnes"] = (round(sum(тонни), 4) if тонни else None)
        д["total_tonnes_state"] = ("AVAILABLE" if тонни
                                   else "UNKNOWN_NO_AUTHORITATIVE_AREA")
        д["total_tonnes_seasons_covered"] = len(тонни)
        д["tonnes_per_hectare_are_not_summed_across_seasons_as_one_season"] = True
        д["how_to_read_the_sum"] = (
            "sum over FIELD-SEASONS, not a single-season quantity; compare "
            "fields by the mean or the median, not by the sum")
        д["strict_booking_does_not_erase_agronomic_explanation"] = True
        for ім in ("knowledge_levels", "soil_evidence_temporal_classes",
                   "raw_modelled_pressure_by_cause_t_ha", "known_states",
                   "supported_cause_candidates",
                   "rule_violations_and_practices", "unknown_effect",
                   "required_input_missing", "signals_only",
                   "excluded_cause_reasons", "water_evidence_quality_states",
                   "peer_comparator_states", "strict_attributed_by_cause_t_ha",
                   "diagnostic_effect_by_cause_t_ha"):
            д[ім] = dict(sorted(д[ім].items()))
        вихід[д["masked_field"] or ключ] = д
    return dict(sorted(вихід.items()))


def _історія(значення):
    """Статистика по поле-сезонах. Сума підписана сумою поле-сезонів."""
    якщо = [float(в) for в in значення if в is not None]
    if not якщо:
        return {"n": 0, "state": "NO_SEASON_WITH_SHORTFALL"}
    впорядковані = sorted(якщо)

    def q(частка):
        і = (len(впорядковані) - 1) * частка
        низ, верх = int(і), min(int(і) + 1, len(впорядковані) - 1)
        доля = і - низ
        return впорядковані[низ] * (1 - доля) + впорядковані[верх] * доля

    return {"n": len(якщо),
            "sum_over_field_seasons_t_ha": round(sum(якщо), ЗНАКІВ),
            "sum_is_not_a_single_season_quantity": True,
            "mean_t_ha": round(st.mean(якщо), ЗНАКІВ),
            "median_t_ha": round(st.median(якщо), ЗНАКІВ),
            "p25_t_ha": round(q(0.25), ЗНАКІВ),
            "p75_t_ha": round(q(0.75), ЗНАКІВ),
            "min_t_ha": round(min(якщо), ЗНАКІВ),
            "max_t_ha": round(max(якщо), ЗНАКІВ)}


# ── ЗВЕДЕННЯ ПРОГОНУ ──────────────────────────────────────────────────────

def _лічба(значення):
    вихід = {}
    for з in значення:
        if з is None:
            continue
        вихід[з] = вихід.get(з, 0) + 1
    return dict(sorted(вихід.items()))


def зведення(розклади):
    """Неідентифікуючі агрегати прогону P2."""
    усі = [а for р in розклади for а in р["attributions"]]
    з_недобором = [р for р in розклади
                   if р["physical_shortfall_t_ha"] > ДОПУСК_Т_ГА]
    з_приписаним = [р for р in розклади
                    if any(а["attribution_state"] == ЗАБРОНОВАНО
                           for а in р["attributions"])]
    частки = [round(р["attributed_total_t_ha"] / р["physical_shortfall_t_ha"], 4)
              for р in з_недобором]
    тожсамість = [р["identity_check"] for р in розклади]
    забронь = [а for а in усі if а["attribution_state"] == ЗАБРОНОВАНО]
    за_причиною = {}
    for а in усі:
        д = за_причиною.setdefault(а["cause_id"], {
            "raw_candidates": 0, "booked": 0, "excluded": 0, "reasons": {}})
        д["raw_candidates"] += 1
        if а["attribution_state"] == ЗАБРОНОВАНО:
            д["booked"] += 1
        else:
            д["excluded"] += 1
            причина = а["attribution_reason"] or "UNSPECIFIED"
            д["reasons"][причина] = д["reasons"].get(причина, 0) + 1
    for д in за_причиною.values():
        д["reasons"] = dict(sorted(д["reasons"].items()))
    компаратори = [(а.get("peer_comparator") or {}).get("comparator_state")
                   for а in усі if а.get("peer_comparator")]
    return {
        "schema": СХЕМА,
        "attribution_method_version": ВЕРСІЯ,
        "grain": ЗЕРНО,
        "field_seasons": len(розклади),
        "fields": len({р["canonical_field_id"] for р in розклади}),
        "field_seasons_with_physical_shortfall": len(з_недобором),
        "field_seasons_without_physical_shortfall": (
            len(розклади) - len(з_недобором)),
        "field_seasons_with_at_least_one_attributed_cause": len(з_приписаним),
        "field_seasons_with_no_attributable_cause": (
            len(розклади) - len(з_приписаним)),
        # §9 · СУМА ТОНН НА ГЕКТАР ЗА РОКИ — НЕ ФІЗИЧНИЙ ТОТАЛ. Вона
        # лишається лише як сума поле-сезонів і підписана саме так; поруч
        # стоять середнє, медіана й перцентилі, якими й порівнюють.
        "physical_shortfall_over_field_seasons": _історія(
            [р["physical_shortfall_t_ha"] for р in розклади
             if р["physical_shortfall_t_ha"] > ДОПУСК_Т_ГА]),
        "strict_attributed_over_field_seasons": _історія(
            [р["attributed_total_t_ha"] for р in розклади]),
        "strict_unattributed_over_field_seasons": _історія(
            [р["unattributed_t_ha"] for р in розклади]),
        "diagnostic_contribution_over_field_seasons": _історія(
            [(р.get("diagnostic_contribution_to_yield_gap_t_ha") or 0.0)
             for р in розклади]),
        "raw_modelled_pressure_over_field_seasons": _історія(
            [(р.get("raw_modelled_pressure_total_t_ha") or 0.0)
             for р in розклади
             if (р.get("raw_modelled_pressure_total_t_ha") or 0.0) > 0]),
        "sum_over_field_seasons_t_ha": {
            "physical_shortfall": round(
                sum(р["physical_shortfall_t_ha"] for р in розклади), ЗНАКІВ),
            "strict_attributed": round(
                sum(р["attributed_total_t_ha"] for р in розклади), ЗНАКІВ),
            "strict_unattributed": round(
                sum(р["unattributed_t_ha"] for р in розклади), ЗНАКІВ),
            "diagnostic_contribution_to_yield_gap": round(
                sum((р.get("diagnostic_contribution_to_yield_gap_t_ha") or 0.0)
                    for р in розклади), ЗНАКІВ),
            "raw_modelled_water_pressure": round(
                sum((р.get("raw_modelled_pressure_total_t_ha") or 0.0)
                    for р in розклади), ЗНАКІВ),
            "raw_pressure_is_explained_shortfall": False,
            "unit": "sum of t/ha over FIELD-SEASONS",
            "is_a_single_season_physical_total": False,
            "note": "a sum of t/ha across field-seasons is not one physical "
                    "quantity; real tonnes need an authoritative area per "
                    "field-season",
        },
        "total_tonnes_state": "UNKNOWN_NO_AUTHORITATIVE_AREA_AT_THIS_GRAIN",
        "attributed_share_distribution": _розподіл(частки),
        "bookings": len(забронь),
        "attribution_states": _лічба([а["attribution_state"] for а in усі]),
        "attribution_reasons": _лічба([а["attribution_reason"] for а in усі]),
        "overlap_states": _лічба([а["overlap_state"] for а in усі]),
        "peer_comparator_states": _лічба(компаратори),
        "by_cause": dict(sorted(за_причиною.items())),
        "rows_capped_by_envelope": sum(1 for р in розклади
                                       if р["capped_by_envelope"]),
        # ── §6 · ДІАГНОСТИЧНИЙ ШАР окремо від суворого ───────────────────
        "diagnostic_layer": {
            "targets_with_a_diagnostic_contribution_to_the_gap": sum(
                1 for р in розклади if (р.get("diagnostic_physical_effects")
                                        or ())),
            "targets_with_raw_modelled_pressure": sum(
                1 for р in розклади
                if (р.get("raw_modelled_pressure_total_t_ha") or 0.0) > 0),
            "diagnostic_effect_rows": sum(
                len(р.get("diagnostic_physical_effects") or ())
                for р in розклади),
            "contribution_sum_over_field_seasons_t_ha": round(sum(
                (р.get("diagnostic_contribution_to_yield_gap_t_ha") or 0.0)
                for р in розклади), ЗНАКІВ),
            "contribution_distribution_t_ha": _розподіл(
                [(р.get("diagnostic_contribution_to_yield_gap_t_ha") or 0.0)
                 for р in розклади
                 if (р.get("diagnostic_contribution_to_yield_gap_t_ha")
                     or 0.0) > 0]),
            "raw_pressure_sum_over_field_seasons_t_ha": round(sum(
                (р.get("raw_modelled_pressure_total_t_ha") or 0.0)
                for р in розклади), ЗНАКІВ),
            "raw_pressure_on_zero_gap_targets_t_ha": round(sum(
                (р.get("raw_modelled_pressure_total_t_ha") or 0.0)
                for р in розклади
                if р["physical_shortfall_t_ha"] <= ДОПУСК_Т_ГА), ЗНАКІВ),
            "targets_with_pressure_but_no_yield_gap": sum(
                1 for р in розклади
                if (р.get("raw_modelled_pressure_total_t_ha") or 0.0) > 0
                and р["physical_shortfall_t_ha"] <= ДОПУСК_Т_ГА),
            "pressure_without_a_gap_is_not_explained_shortfall": True,
            "money_exclusion_reasons": _лічба(
                [а.get("money_exclusion_reason") for р in розклади
                 for а in р["attributions"]]),
            "diagnostic_reduces_strict_unattributed": False,
            "diagnostic_becomes_money_automatically": False,
            "reference_not_money_ready_means_no_physical_effect": False,
        },
        # ── §5 · ЯКІСТЬ ВОДНОГО ДОКАЗУ, а не «число є» ───────────────────
        "water_evidence_quality": {
            "target_states": _лічба([
                ((а.get("peer_comparator") or {}).get(
                    "water_evidence_quality") or {}).get(
                        "target_water_model_quality_state")
                for р in розклади for а in р["attributions"]]),
            "frontier_states": _лічба([
                стан for р in розклади for а in р["attributions"]
                for стан in (((а.get("peer_comparator") or {}).get(
                    "water_evidence_quality") or {}).get(
                        "frontier_quality_states") or ())]),
            "canonical_quality_gate_passed": sum(
                1 for р in розклади for а in р["attributions"]
                if ((а.get("peer_comparator") or {}).get(
                    "water_evidence_quality") or {}).get(
                        "canonical_quality_gate_passed")),
            "gate_rule": "target AND all three frontier members "
                         "FIELD_SPECIFIC_STRONG with a directly sourced Ky",
        },
        # ── §4 · АУДИТ НІЧИЄЇ на відсічці рангу 3 ────────────────────────
        "top3_cutoff_tie_audit": {
            "comparator_targets": sum(
                1 for р in розклади for а in р["attributions"]
                if (а.get("peer_comparator") or {}).get(
                    "top3_cutoff_tie_audit")),
            "targets_with_a_tie_at_the_cutoff": sum(
                1 for р in розклади for а in р["attributions"]
                if ((а.get("peer_comparator") or {}).get(
                    "top3_cutoff_tie_audit") or {}).get("tie_at_cutoff")),
            "targets_whose_result_is_stable_across_tie_sets": sum(
                1 for р in розклади for а in р["attributions"]
                if (((а.get("peer_comparator") or {}).get(
                    "top3_cutoff_tie_audit") or {}).get("sensitivity")
                    or {}).get("stable_within_tolerance")),
            "targets_where_every_admissible_set_was_evaluated": sum(
                1 for р in розклади for а in р["attributions"]
                if (((а.get("peer_comparator") or {}).get(
                    "top3_cutoff_tie_audit") or {}).get("sensitivity")
                    or {}).get("all_admissible_sets_evaluated")),
            "tolerance_t_ha": ДОПУСК_НІЧИЄЇ_Т_ГА,
            "yield_precision_c_ha": ТОЧНІСТЬ_УРОЖАЮ_Ц_ГА,
            "ambiguous_tie_books_zero": True,
            "incomplete_tie_set_books_zero": True,
            "peer_ids_are_not_persisted_by_the_reference_artifact": True,
        },
        # ── FIX 4 · СПРАВЖНЯ звірка води P1 проти P2 ─────────────────────
        "p1_p2_water_consistency": {
            "checked_targets": sum(
                1 for р in розклади for а in р["attributions"]
                if (а["provenance"] or {}).get("p1_p2_water_consistency")),
            "fractions_agree": sum(
                1 for р in розклади for а in р["attributions"]
                if ((а["provenance"] or {}).get("p1_p2_water_consistency")
                    or {}).get("fractions_agree")),
            "method_ids_identical": sum(
                1 for р in розклади for а in р["attributions"]
                if ((а["provenance"] or {}).get("p1_p2_water_consistency")
                    or {}).get("method_ids_identical")),
            "max_absolute_difference": max(
                [(((а["provenance"] or {}).get("p1_p2_water_consistency")
                   or {}).get("absolute_difference") or 0.0)
                 for р in розклади for а in р["attributions"]] or [0.0]),
            "tolerance": ДОПУСК_ЧАСТКИ,
            "checked_by_recomputation_not_by_flag": True,
            "disagreement_blocks_strict_booking": True,
        },
        # ── FIX 5 · дві ролі двох відношень і суперечності між ними ──────
        "critical_phase_versus_season": {
            "detection_scope": "CRITICAL_PHASE",
            "effect_scope": З.ОБЛАСТЬ_ВІДНОШЕННЯ,
            "quantitative_number_is_an_identified_critical_phase_loss": False,
            "phase_detected_but_season_shows_no_loss": sum(
                1 for р in розклади for а in р["attributions"]
                if ((а["provenance"] or {}).get("critical_phase_versus_season")
                    or {}).get("phase_detected_but_season_shows_no_loss")),
            "season_shows_loss_but_phase_not_detected": sum(
                1 for р in розклади for а in р["attributions"]
                if ((а["provenance"] or {}).get("critical_phase_versus_season")
                    or {}).get("season_shows_loss_but_phase_not_detected")),
            "phase_drier_than_the_season": sum(
                1 for р in розклади for а in р["attributions"]
                if ((а["provenance"] or {}).get("critical_phase_versus_season")
                    or {}).get("phase_is_drier_than_the_season")),
        },
        # ── FIX 3 · часова чинність ґрунтового доказу ────────────────────
        "soil_evidence_temporal_classes": _лічба([
            ((р2.get("soil_evidence_temporal") or {}).get(
                "soil_evidence_temporal_class"))
            for р in розклади
            for р2 in ((р.get("cause_knowledge") or {}).get("rows") or ())]),
        # ── §7 · що продукт знає, а не лише що забронював ────────────────
        "knowledge_levels": _лічба([
            р2["knowledge_level"] for р in розклади
            for р2 in ((р.get("cause_knowledge") or {}).get("rows") or ())]),
        "reference_frontier": {
            "comparator_population": "top-3 yield peers that define "
                                     "top3_center",
            "qualifying_pool_median_used": False,
            "targets_with_a_frontier": sum(
                1 for р in розклади
                if (р.get("reference_peer_membership") or {}).get(
                    "reference_frontier_member_count")),
            "targets_with_complete_frontier_water_evidence": sum(
                1 for р in розклади for а in р["attributions"]
                if (а.get("peer_comparator") or {}).get(
                    "reference_frontier_water_evidence_complete")),
            "targets_with_incomplete_frontier_water_evidence": sum(
                1 for р in розклади for а in р["attributions"]
                if (а.get("peer_comparator") or {})
                and not (а.get("peer_comparator") or {}).get(
                    "reference_frontier_water_evidence_complete")),
            "frontier_members_substituted": 0,
        },
        "reference_gate_states": _лічба(
            [("PERMITS_BOOKING" if (р.get("reference_gate") or {}).get(
                "permits_physical_booking") else "DIAGNOSTIC_NO_BOOKING")
             for р in розклади]),
        "booked_on_rows_whose_reference_forbids_booking_t_ha": round(sum(
            р["attributed_total_t_ha"] for р in розклади
            if not (р.get("reference_gate") or {}).get(
                "permits_physical_booking")), ЗНАКІВ),
        # ── інваріанти, які мусять лишатись такими ───────────────────────
        "identity_holds_for_all_targets": all(т["holds"] for т in тожсамість),
        "identity_failures": sum(1 for т in тожсамість if not т["holds"]),
        "max_identity_difference": (max(т["absolute_difference"]
                                        for т in тожсамість)
                                   if тожсамість else 0),
        "attributed_non_negative_everywhere": all(
            т["attributed_non_negative"] for т in тожсамість),
        "unattributed_non_negative_everywhere": all(
            т["unattributed_non_negative"] for т in тожсамість),
        "attributed_within_envelope_everywhere": all(
            т["attributed_within_envelope"] for т in тожсамість),
        "upward_normalisation_applied": False,
        "absolute_water_effect_booked_directly": False,
        "second_peer_cohort_created": False,
        "reference_rebuilt_by_p2": False,
        "money_present": ГРОШІ_В_ЦЬОМУ_КРОЦІ,
        "currency_present": False,
        "unattributed_is_valid_result": True,
    }


def _розподіл(значення):
    якщо = sorted(float(в) for в in значення if в is not None)
    if not якщо:
        return {"n": 0, "state": "NOT_AVAILABLE"}

    def q(частка):
        і = (len(якщо) - 1) * частка
        низ, верх = int(і), min(int(і) + 1, len(якщо) - 1)
        доля = і - низ
        return якщо[низ] * (1 - доля) + якщо[верх] * доля

    return {"n": len(якщо), "min": round(якщо[0], 4),
            "p25": round(q(0.25), 4), "median": round(q(0.50), 4),
            "p75": round(q(0.75), 4), "max": round(якщо[-1], 4),
            "zero_share_rows": sum(1 for в in якщо if в <= 0),
            "full_share_rows": sum(1 for в in якщо if в >= 1.0)}


def специфікація():
    """Машиночитний опис методу P2 — для звіту й для сторожі."""
    return {
        "schema": СХЕМА,
        "attribution_method_version": ВЕРСІЯ,
        "grain": ЗЕРНО,
        "law": "physical_shortfall = sum(attributed_by_cause) + unattributed",
        "tolerance_t_ha": ДОПУСК_Т_ГА,
        "yield_gap_consumed_never_recalculated": True,
        "reference_peer_membership_consumed_not_reselected": True,
        "membership_replay_check": "reproduced empirical centers and peer "
                                  "count must equal the values stored in the "
                                  "merged reference artifact; this is a "
                                  "deterministic replay check, not a proof of "
                                  "identical historical peer identities",
        "absolute_water_effect_booked_directly": False,
        "water_method_id": З.МЕТОД_ВОДИ,
        "et_ratio_scope": З.ОБЛАСТЬ_ВІДНОШЕННЯ,
        "ky_scope": "TOTAL_GROWING_PERIOD",
        "seasonal_ky_applied_to_phase_only_ratio": False,
        "same_water_method_for_target_and_every_peer": True,
        "water_attribution_rule": (
            "per frontier peer j: penalty_j = max(0, f_target - f_j) * "
            "Yobs_j / (1 - f_j), where f is the FAO-33 whole-season loss "
            "fraction; diagnostic effect = median(penalty_1..3); the strict "
            "booking is that value capped downward by the physical gap"),
        "peer_observed_yield_used_as_the_multiplier": False,
        "synthetic_peer_created": False,
        "diagnostic_layer": ШАР_ДІАГНОСТИЧНИЙ,
        "strict_layer": ШАР_СУВОРИЙ,
        "diagnostic_reduces_strict_unattributed": False,
        "reference_not_money_ready_means_no_physical_effect": False,
        "canonical_quality_gate": "target AND all three frontier members "
                                  "FIELD_SPECIFIC_STRONG with a directly "
                                  "sourced Ky",
        "top3_tie_tolerance_t_ha": ДОПУСК_НІЧИЄЇ_Т_ГА,
        "ambiguous_top3_tie_books_zero": True,
        "tonnes_per_hectare_summed_across_seasons_is_not_a_physical_total":
            True,
        "peer_comparator_population": "reference frontier contributors "
                                      "(top-3 by observed same-season "
                                      "yield), NOT the whole qualifying pool",
        "qualifying_pool_median_used": False,
        "frontier_member_substitution_allowed": False,
        "required_usable_frontier_members": "3 of 3 for canonical booking",
        "whole_season_precipitation_over_et0_used": False,
        "missing_peer_water_evidence_treated_as_zero": False,
        "minimum_usable_peer_fields_source":
            "app/core/еталон/фронтир.МІНІМУМ_ДЛЯ_ЦЕНТРУ · supplied with the membership, never re-declared here",
        "peer_aggregation": ПРАВИЛО_ФРОНТИРА,
        "causes_with_a_numeric_attribution_path": sorted(З.доступні()),
        "downward_reconciliation_only": True,
        "upward_normalisation_exists": False,
        "duplicate_effect_claim_can_book_twice": False,
        "unresolved_overlap_stays_unattributed": True,
        "zero_envelope_books_nothing": True,
        "diagnostic_reference_books_nothing": True,
        "reference_money_gate_source": "merged Screen 03 artifact: "
                                       "reference_money_eligible AND "
                                       "shortfall_money_ready",
        "outperformance_becomes_negative_loss": False,
        "unattributed_is_valid_result": True,
        "money_present": ГРОШІ_В_ЦЬОМУ_КРОЦІ,
        "currency_present": False,
        "attribution_states": sorted({ЗАБРОНОВАНО, НЕ_ЗАБРОНОВАНО,
                                      ДІАГНОСТИЧНО}),
        "comparator_states": sorted({КОМПАРАТОР_ЯКІСНИЙ,
                                     КОМПАРАТОР_ДІАГНОСТИКА,
                                     КОМПАРАТОР_НЕМАЄ}),
        "exclusion_reason_vocabulary": "app/core/canonical_money_ledger"
                                       ".ExclusionReason plus the P2-specific "
                                       "names declared in this module",
        "p2_specific_reasons": sorted({
            БЕЗ_ЧИСЛА, ПЕРЕКРИТТЯ_ЕТАЛОНА, БЕЗ_НАДЛИШКУ, ПІДТРИМУВАЛЬНИЙ,
            КОМПАРАТОР_ДІАГНОСТИЧНИЙ, ЕТАЛОН_НЕ_ГОТОВИЙ,
            ФРОНТИР_ДОКАЗ_НЕПОВНИЙ, ФРОНТИР_НЕ_ЗБІГСЯ,
            ЯКІСТЬ_НЕ_ПУСКАЄ, НІЧИЯ_НЕ_РОЗВЕДЕНА}),
        "knowledge_levels": sorted({
            ЗНАННЯ_СТАН, ЗНАННЯ_КАНДИДАТ, ЗНАННЯ_ДІАГНОСТИКА, ЗНАННЯ_СУВОРЕ,
            ЗНАННЯ_НЕВІДОМО, ЗНАННЯ_НЕ_ПЕРЕВІРЯЄТЬСЯ, ЗНАННЯ_ПОРУШЕННЯ,
            ЗНАННЯ_СИГНАЛ}),
        "water_quality_states": sorted({
            Ф.ЯКІСТЬ_СИЛЬНА, Ф.ЯКІСТЬ_МЕДІАННИЙ_ҒРУНТ,
            Ф.ЯКІСТЬ_МЕДІАННА_СІВБА, Ф.ЯКІСТЬ_ПІДОЗРІЛЕ_ВІКНО,
            Ф.ЯКІСТЬ_СКОРИГОВАНЕ_ЗБИРАННЯ, Ф.ЯКІСТЬ_БРАК_ПОГОДИ,
            ЯКІСТЬ_KY_АНАЛОГІЯ, ЯКІСТЬ_KY_БЕЗ_ДЖЕРЕЛА}),
        "cause_engine_version_consumed": О.ВЕРСІЯ_МЕТОДУ,
        "critical_phase_seam_consumed": Ф.ВЕРСІЯ,
    }
