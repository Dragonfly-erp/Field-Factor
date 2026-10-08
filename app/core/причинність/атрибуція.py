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

ВЕРСІЯ = "cause-attribution/p2/1.0.0"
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
    """Водна частка FAO-33 одного поле-року. Або причина, чому її немає."""

    __slots__ = ("field", "crop", "season", "fraction", "ratio", "reason",
                 "phase_evidence", "ky")

    def __init__(self, field, crop, season, fraction=None, ratio=None,
                 reason=None, phase_evidence=None, ky=None):
        self.field = field
        self.crop = crop
        self.season = season
        self.fraction = fraction
        self.ratio = ratio
        self.reason = reason
        self.phase_evidence = phase_evidence
        self.ky = ky

    @property
    def є(self):
        return self.fraction is not None

    def як_словник(self, маска=None):
        return {"masked_field": маска, "crop": self.crop,
                "season": self.season,
                "critical_phase_eta_etc": self.ratio,
                "water_effect_fraction": self.fraction,
                "phase_evidence": self.phase_evidence,
                "unusable_reason": self.reason,
                "ky_provenance_class": (self.ky or {}).get("provenance_class")}


def вода_поля(контекст, згорток, field, crop, season):
    """Водна частка критичної фази цього поле-року — тим самим шляхом, що P1.

    Нуль тут СПРАВЖНІЙ: поле, у якого ETa/ETc критичної фази дорівнює
    одиниці, стояло без водного дефіциту, і це вимір, а не брак доказу.
    Брак доказу називається окремо й у медіану компаратора не входить.
    """
    погода = (контекст.погода or {}).get((field, crop, season))
    if not погода:
        return ВодаПоля(field, crop, season,
                        reason="SEASON_WEATHER_ROW_MISSING")
    ознаки = (контекст.ознаки_полів or {}).get(field) or {}
    вікно = Ф.вікно(crop, погода, згорток.ряд(погода.get("метеоточка_id")),
                    {к: ознаки.get(к) for к in
                     ("пісок", "глина", "орг_речовина")},
                    згорток.параметри, згорток.медіана_ґрунту)
    if not вікно.є:
        return ВодаПоля(field, crop, season, reason=вікно.стан,
                        phase_evidence=вікно.стан)
    відношення = вікно.відношення
    ky = З.ky_культури(crop, згорток.параметри)
    if ky["provenance_class"] == З.KY_НЕМАЄ:
        return ВодаПоля(field, crop, season, ratio=відношення,
                        reason=З.ВІДМОВА_KY_БЕЗ_ДЖЕРЕЛА,
                        phase_evidence=вікно.стан, ky=ky)
    if відношення is None:
        return ВодаПоля(field, crop, season, reason=З.ВІДМОВА_НЕМА_ВІДНОШЕННЯ,
                        phase_evidence=вікно.стан, ky=ky)
    стеля = float(згорток.параметри["пороги_розробника"][
        "максимум_втрати_від_води"])
    частка = ВБ.втрата_фао33(ky["ky"], float(відношення), стеля)
    return ВодаПоля(field, crop, season, fraction=float(частка),
                    ratio=float(відношення), phase_evidence=вікно.стан, ky=ky)


# ── PEER-КОМПАРАТОР · ТОЙ САМИЙ СКЛАД, ЯКИЙ ПОБУДУВАВ ЕТАЛОН ──────────────

ПРАВИЛО_ФРОНТИРА = ("median water-effect fraction of the exact top-3 yield "
                   "peers that define top3_center")


class PeerКомпаратор:
    """Водний рівень ТИХ САМИХ трьох полів, що визначають канонічний еталон.

    Не всього придатного пулу. `top3_center` — медіана трьох найврожайніших
    придатних peer-полів, і недобір прив'язаний саме до них. Медіана по
    всьому пулу описувала б інше населення.
    """

    __slots__ = ("state", "fraction", "frontier", "usable", "unusable",
                 "rule", "identity", "reason", "minimum", "pool_count",
                 "center_replay")

    def __init__(self, state, fraction=None, frontier=(), usable=(),
                 unusable=(), rule=None, identity=None, reason=None,
                 minimum=None, pool_count=0, center_replay=None):
        self.state = state
        self.fraction = fraction
        # `frontier` — упорядковані пари (поле, урожай) трьох членів фронтира.
        self.frontier = tuple(frontier)
        self.usable = tuple(usable)
        self.unusable = tuple(unusable)
        self.rule = rule
        self.identity = identity or {}
        self.reason = reason
        self.minimum = minimum
        self.pool_count = pool_count
        self.center_replay = center_replay or {}

    @property
    def пускає_до_бронювання(self):
        return self.state == КОМПАРАТОР_ЯКІСНИЙ and self.fraction is not None

    def як_словник(self, маски=None):
        маски = маски or {}
        return {
            "comparator_state": self.state,
            "peer_water_fraction": self.fraction,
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
            "reference_frontier_water_evidence_complete": (
                len(self.frontier) > 0
                and len(self.usable) == len(self.frontier)),
            "frontier_member_substituted_by_a_lower_yield_peer": False,
            "missing_peer_water_evidence_treated_as_zero": False,
            "required_usable_frontier_members": self.minimum,
            "top3_center_replay": self.center_replay,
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


def peer_компаратор(контекст, згорток, склад, ціль, збережене=None):
    """Водна частка ТРЬОХ полів, що визначають канонічний еталон цієї цілі.

    Агрегація — МЕДІАНА їхніх часток, тією самою формою, якою сам еталон
    бере медіану їхніх урожаїв. Поля поза трійкою на це число не впливають:
    вони еталона не визначають.

    Відсутній доказ одного з трьох НЕ заміняється четвертим полем. Інше поле
    означає іншу фізичну сукупність, і тоді диференціал міряв би ціль проти
    населення, якого в еталоні немає.
    """
    склад = склад if isinstance(склад, Склад) else Склад(склад)
    пул = len(склад.поля)
    if not склад.поля:
        return PeerКомпаратор(КОМПАРАТОР_НЕМАЄ,
                              identity=склад.тожсамість, pool_count=пул,
                              minimum=склад.мінімум,
                              reason="NO_SAME_SEASON_REFERENCE_PEER_SET")
    фронтир = склад.фронтир()
    реплей = _реплей_центру(фронтир, збережене)
    спільне = dict(frontier=фронтир, identity=склад.тожсамість,
                   minimum=склад.мінімум, pool_count=пул,
                   center_replay=реплей, rule=ПРАВИЛО_ФРОНТИРА)
    if len(фронтир) < склад.мінімум:
        return PeerКомпаратор(
            КОМПАРАТОР_НЕМАЄ, reason="FEWER_THAN_%d_QUALIFYING_PEER_FIELDS"
                                     % склад.мінімум, **спільне)
    if not реплей["replays"]:
        # Трійка не відтворює збереженого центру — отже це не та сукупність,
        # на якій стоїть еталон, і порівнювати з нею не можна.
        return PeerКомпаратор(КОМПАРАТОР_НЕМАЄ, reason=ФРОНТИР_НЕ_ЗБІГСЯ,
                              **спільне)
    придатні, непридатні = [], []
    for поле, _урожай in фронтир:
        в = вода_поля(контекст, згорток, поле, ціль["crop"], ціль["season"])
        (придатні if в.є else непридатні).append(в)
    спільне.update(usable=придатні, unusable=непридатні)
    if not придатні:
        return PeerКомпаратор(
            КОМПАРАТОР_НЕМАЄ,
            reason="NO_FRONTIER_MEMBER_HAS_USABLE_CRITICAL_PHASE_WATER"
                   "_EVIDENCE", **спільне)
    частка = st.median([в.fraction for в in придатні])
    # ТРИ З ТРЬОХ. Менше — диференціал видно, бронь нульова.
    повний = len(придатні) == len(фронтир)
    стан = КОМПАРАТОР_ЯКІСНИЙ if повний else КОМПАРАТОР_ДІАГНОСТИКА
    return PeerКомпаратор(
        стан, fraction=float(частка),
        reason=None if повний else ФРОНТИР_ДОКАЗ_НЕПОВНИЙ, **спільне)


# ── ОДНА ПРЕТЕНЗІЯ НА ЧАСТИНУ КОНВЕРТА ────────────────────────────────────

class Претензія:
    """Одна причина, що претендує на частину фізичного недобору."""

    __slots__ = ("cause_id", "effect_claim_id", "legacy_code", "raw_absolute",
                 "peer_effect", "differential", "raw_attribution", "booked",
                 "effect_state", "evidence_strength", "transferability",
                 "overlap_state", "state", "reason", "cap_factor",
                 "capped", "provenance", "комп")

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
    претензія.state = НЕ_ЗАБРОНОВАНО
    претензія.reason = причина
    претензія.raw_attribution = 0.0
    претензія.booked = 0.0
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
    """Один A–H прохід над однією оцінкою P1. Повертає `Претензія`."""
    п = _претензія_з_оцінки(о)
    м = _механізм(о["legacy_code"], о["cause_id"])

    # A · чи це справжня канонічна ПРИЧИНА
    if о["mechanism_role"] != М.РОЛЬ_ПРИЧИНА:
        return _відсіяти(п, НЕ_ПРИЧИНА)

    # B · чи придатна її claim ефекту
    if not о["attribution_eligible"]:
        причина = о["not_eligible_reason"] or ДОКАЗ_НЕ_ПУСКАЄ
        if причина == "SUPPORTING_ROW_EFFECT_BELONGS_TO_PRIMARY":
            причина = ПІДТРИМУВАЛЬНИЙ
        return _відсіяти(п, причина)
    if о["transferability_state"] and not E.transferability_permits_money(
            о["transferability_state"]):
        return _відсіяти(п, ПЕРЕНОСНІСТЬ_НЕ_ПУСКАЄ)

    # C · чи є числова сира оцінка ефекту
    if о["effect_estimate"] is None:
        return _відсіяти(п, БЕЗ_ЧИСЛА)
    п.raw_absolute = float(о["effect_estimate"])

    # D · чи сходиться родовід claim
    if not (о["effect_claim_id"] or "").strip():
        return _відсіяти(п, РОДОВІД_НЕ_СХОДИТЬСЯ)
    if not (о["exposure_claim_id"] or "").strip():
        return _відсіяти(п, РОДОВІД_НЕ_СХОДИТЬСЯ)

    # E · чи те саме зерно
    if not _зерно_збігається(о):
        return _відсіяти(п, НЕ_ТЕ_ЗЕРНО)

    # F · чи сумісна область ефекту
    if м is None:
        return _відсіяти(п, РОДОВІД_НЕ_СХОДИТЬСЯ)
    if not м.первинний:
        return _відсіяти(п, ПІДТРИМУВАЛЬНИЙ)

    # G · перетин / каскад — вирішується на рівні цілі, не тут
    # H · перекриття з ПОБУДОВОЮ самого еталона
    if м.canonical_id == "cause.water_stress":
        return _водний_диференціал(п, о, профіль_конверт, контекст, згорток,
                                   склад, ціль, ворота)

    # Інша числова причина колись зайде сюди ж. Доки її перетин з
    # побудовою еталона не оцінений, спірна частина лишається неприписаною:
    # «не оцінено» не означає «не перетинається».
    return _відсіяти(п, ПЕРЕТИН_НЕ_РОЗВЕДЕНИЙ,
                     ЛЕД.OverlapState.UNRESOLVED)


def _водний_диференціал(п, о, конверт, контекст, згорток, склад, ціль,
                        ворота=None):
    """§4–5 · надлишок водного штрафу цілі над її ж peer-полями еталона."""
    пров = (о["provenance"] or {}).get("external_effect") or {}
    цільова_частка = пров.get("numeric_effect")
    # Конверт приходить блоком `physical_shortfall` виходу P1, де канонічний
    # еталон зветься `reference_t_ha`. Друге ім'я того самого числа
    # (`reference_central_t_ha`) живе в артефакті екрана 03; обидва
    # приймаються, бо P2 читає і те, і те, а помилитись іменем тут означало
    # б тихо втратити множник диференціала.
    еталон = конверт.get("reference_t_ha")
    if еталон is None:
        еталон = конверт.get("reference_central_t_ha")
    основа = конверт.get("reference_basis")
    п.provenance = dict(п.provenance,
                        target_water_fraction=цільова_частка,
                        reference_basis=основа,
                        reference_central_t_ha=еталон,
                        differential_rule=(
                            "max(0, target_water_fraction - "
                            "peer_water_fraction) x canonical same-season "
                            "reference_t_ha"))
    if цільова_частка is None or еталон is None:
        return _відсіяти(п, БЕЗ_ЧИСЛА)
    # Диференціал має сенс ЛИШЕ проти same-season емпіричного складу. Коли
    # еталон прийшов іншим маршрутом, peer-полів того сезону за ним немає.
    if основа != "EMPIRICAL_LOCAL_PEER_FRONTIER":
        return _відсіяти(п, ПЕРЕКРИТТЯ_ЕТАЛОНА,
                         ЛЕД.OverlapState.OVERLAP_PRESENT)

    комп = peer_компаратор(контекст, згорток, склад, ціль,
                           склад.тожсамість.get("stored_centers_t_ha"))
    п.комп = комп
    if комп.state == КОМПАРАТОР_НЕМАЄ:
        return _відсіяти(п, ПЕРЕКРИТТЯ_ЕТАЛОНА,
                         ЛЕД.OverlapState.OVERLAP_PRESENT)
    if not комп.identity.get("centers_match"):
        # Склад не доведено тим самим — приписувати по ньому не можна.
        return _відсіяти(п, ПЕРЕКРИТТЯ_ЕТАЛОНА,
                         ЛЕД.OverlapState.UNRESOLVED)

    п.peer_effect = комп.fraction * float(еталон)
    різниця = max(0.0, float(цільова_частка) - float(комп.fraction))
    п.differential = різниця * float(еталон)
    п.raw_attribution = п.differential
    п.overlap_state = ЛЕД.OverlapState.RESOLVED_NON_OVERLAPPING
    п.provenance = dict(
        п.provenance,
        peer_water_fraction=комп.fraction,
        differential_water_fraction=round(різниця, ЗНАКІВ),
        peer_comparator_state=комп.state,
        peer_aggregation_rule=комп.rule,
        qualifying_peer_pool_count=комп.pool_count,
        reference_frontier_member_count=len(комп.frontier),
        reference_frontier_water_evidence_usable=len(комп.usable),
        top3_center_replay=комп.center_replay)

    if комп.state != КОМПАРАТОР_ЯКІСНИЙ:
        # ПЕРЕД висновком про надлишок. З двома членами трійки з трьох не
        # можна твердити ні «надлишок є», ні «надлишку немає»: друге ще й
        # позначалось би як РОЗВЕДЕНИЙ перетин, чим воно не є.
        п.state = ДІАГНОСТИЧНО
        # Неповний доказ фронтира має власне ім'я: читач мусить бачити, що
        # бракує саме водного доказу одного з трьох полів еталона, а не що
        # компаратор «загалом слабкий».
        п.reason = комп.reason or КОМПАРАТОР_ДІАГНОСТИЧНИЙ
        п.overlap_state = ЛЕД.OverlapState.OVERLAP_PRESENT
        п.booked = 0.0
        return п
    if різниця <= 0:
        return _відсіяти(п, БЕЗ_НАДЛИШКУ,
                         ЛЕД.OverlapState.RESOLVED_NON_OVERLAPPING)
    # ВОРОТА ЕТАЛОНА · остання перевірка, і вона не про причину, а про
    # конверт. Диференціал уже порахований і лишається видимим — але проти
    # діагностичного еталона фізична втрата не бронюється.
    ворота = ворота if ворота is not None else ВоротаЕталона()
    п.provenance = dict(п.provenance, reference_gate=ворота.як_словник())
    if not ворота.пускає_до_бронювання:
        п.state = ДІАГНОСТИЧНО
        п.reason = ЕТАЛОН_НЕ_ГОТОВИЙ
        п.booked = 0.0
        return п
    п.state = ЗАБРОНОВАНО
    п.reason = None
    return п


# ── КОНВЕРТ ОДНІЄЇ ЦІЛІ ───────────────────────────────────────────────────

def атрибуція_цілі(запис, контекст, згорток, склад, ціль, ворота=None,
                   маски=None):
    """Повний розклад одного `ПОЛЕ × КУЛЬТУРА × СЕЗОН`."""
    конверт = запис["physical_shortfall"]
    недобір = конверт.get("central_t_ha")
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
            if п.state in (ЗАБРОНОВАНО, ДІАГНОСТИЧНО):
                _відсіяти(п, ПОРОЖНІЙ_КОНВЕРТ)
            п.booked = 0.0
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
        "envelope_state": ("ZERO_ENVELOPE" if недобір <= ДОПУСК_Т_ГА
                           else "ENVELOPE_PRESENT"),
        "attributions": [п.як_словник(маски) for п in претензії],
        "attributed_total_t_ha": приписане,
        "unattributed_t_ha": неприписане,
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


# ── §12 · ПРОДУКТОВЕ ЗВЕДЕННЯ ПО ПОЛЮ ─────────────────────────────────────

def зведення_полів(розклади, маски=None):
    """Поле, а не 120 окремих поле-сезонів. Але тонни років НЕ складаються як сезон.

    Власник думає полем. Тому поруч із сезонними числами стоїть історичне
    зведення поля — і там, де сума тонн на гектар за роки могла б
    прикинутись одним сезоном, вона підписана саме як сума поле-років, а
    поруч стоять середнє й медіана, якими поле й порівнюють.
    """
    маски = маски or {}
    за_полем = {}
    for р in розклади:
        д = за_полем.setdefault(р["canonical_field_id"], {
            "masked_field": маски.get(р["canonical_field_id"]),
            "seasons_evaluated": 0,
            "seasons_with_physical_shortfall": 0,
            "seasons_with_attributed_cause": 0,
            "crops": set(),
            "_недобори": [],
            "_приписане": [],
            "by_season": {},
            "cause_frequency": {},
            "attributed_by_cause_t_ha": {},
            "evidence_quality": {},
            "peer_comparator_states": {},
        })
        д["seasons_evaluated"] += 1
        д["crops"].add(р["crop"])
        недобір = р["physical_shortfall_t_ha"]
        приписане = р["attributed_total_t_ha"]
        if недобір > ДОПУСК_Т_ГА:
            д["seasons_with_physical_shortfall"] += 1
            д["_недобори"].append(недобір)
            д["_приписане"].append(приписане)
        забронь = [а for а in р["attributions"]
                   if а["attribution_state"] == ЗАБРОНОВАНО]
        if забронь:
            д["seasons_with_attributed_cause"] += 1
        д["by_season"][str(р["season"])] = {
            "crop": р["crop"],
            "physical_shortfall_t_ha": недобір,
            "attributed_total_t_ha": приписане,
            "unattributed_t_ha": р["unattributed_t_ha"],
            "attributed_share": (round(приписане / недобір, 4)
                                 if недобір > ДОПУСК_Т_ГА else None),
            "causes": sorted(а["cause_id"] for а in забронь),
        }
        for а in р["attributions"]:
            if а["attribution_state"] == ЗАБРОНОВАНО:
                к = а["cause_id"]
                д["cause_frequency"][к] = д["cause_frequency"].get(к, 0) + 1
                д["attributed_by_cause_t_ha"][к] = round(
                    д["attributed_by_cause_t_ha"].get(к, 0.0)
                    + а["booked_physical_loss_t_ha"], ЗНАКІВ)
                д["evidence_quality"][а["effect_state"]] = (
                    д["evidence_quality"].get(а["effect_state"], 0) + 1)
            комп = а.get("peer_comparator")
            if комп:
                с = комп["comparator_state"]
                д["peer_comparator_states"][с] = (
                    д["peer_comparator_states"].get(с, 0) + 1)

    вихід = {}
    for ключ, д in за_полем.items():
        недобори = д.pop("_недобори")
        приписане = д.pop("_приписане")
        д["crops"] = sorted(д["crops"])
        д["physical_shortfall_history"] = _історія(недобори)
        д["attributed_history"] = _історія(приписане)
        сума_н = sum(недобори)
        сума_п = sum(приписане)
        д["attributed_share_of_shortfall"] = (
            round(сума_п / сума_н, 4) if сума_н > 0 else None)
        д["unattributed_share_of_shortfall"] = (
            round((сума_н - сума_п) / сума_н, 4) if сума_н > 0 else None)
        д["tonnes_per_hectare_are_not_summed_across_seasons_as_one_season"] = True
        д["how_to_read_the_sum"] = (
            "sum over FIELD-SEASONS, not a single-season quantity; compare "
            "fields by the mean or the median, not by the sum")
        д["cause_frequency"] = dict(sorted(д["cause_frequency"].items()))
        вихід[д["masked_field"] or ключ] = д
    return dict(sorted(вихід.items()))


def _історія(значення):
    якщо = [float(в) for в in значення if в is not None]
    if not якщо:
        return {"n": 0, "state": "NO_SEASON_WITH_SHORTFALL"}
    return {"n": len(якщо),
            "sum_over_field_seasons_t_ha": round(sum(якщо), ЗНАКІВ),
            "mean_t_ha": round(st.mean(якщо), ЗНАКІВ),
            "median_t_ha": round(st.median(якщо), ЗНАКІВ),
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
        "total_physical_shortfall_t_ha": round(
            sum(р["physical_shortfall_t_ha"] for р in розклади), ЗНАКІВ),
        "total_attributed_t_ha": round(
            sum(р["attributed_total_t_ha"] for р in розклади), ЗНАКІВ),
        "total_unattributed_t_ha": round(
            sum(р["unattributed_t_ha"] for р in розклади), ЗНАКІВ),
        "attributed_share_distribution": _розподіл(частки),
        "bookings": len(забронь),
        "attribution_states": _лічба([а["attribution_state"] for а in усі]),
        "attribution_reasons": _лічба([а["attribution_reason"] for а in усі]),
        "overlap_states": _лічба([а["overlap_state"] for а in усі]),
        "peer_comparator_states": _лічба(компаратори),
        "by_cause": dict(sorted(за_причиною.items())),
        "rows_capped_by_envelope": sum(1 for р in розклади
                                       if р["capped_by_envelope"]),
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
        "water_attribution_rule": (
            "differential: max(0, target critical-phase FAO-33 fraction - "
            "median FAO-33 fraction of the EXACT top-3 yield peers that "
            "define top3_center) x canonical reference_t_ha"),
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
            ФРОНТИР_ДОКАЗ_НЕПОВНИЙ, ФРОНТИР_НЕ_ЗБІГСЯ}),
        "cause_engine_version_consumed": О.ВЕРСІЯ_МЕТОДУ,
        "critical_phase_seam_consumed": Ф.ВЕРСІЯ,
    }
