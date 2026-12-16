# -*- coding: utf-8 -*-
"""C1 + Хвиля 3А (§4.1): Єдиний виконуваний Контракт v5 (`контракт_розвязувача/5`) розв'язувачів мозку,
зворотно сумісний із `контракт_розвязувача/4`.

Пайплайн усіх розв'язувачів:
  контекст (із читанням стиків `ПланКонтекстПоля`) -> потреба -> ворота -> оцінка на осях і варіанти ->
  допуск і кошик -> публікація стиків, подвійних радарів (Радар 1 ↓, Радар 2 ↑) та `СигналПерегляду`.

Також містить чесний адаптер `НеРеалізованийАдаптерЕтапу` для етапів Хвилі 3Б (`обробіток`, `збирання`, `бюджет`),
який повертає `stage_status = "not_implemented"` («не реалізовано») та `None` на всіх осях радарів (ніколи не `0.0`).
"""
from __future__ import annotations

import hashlib
import json
from abc import ABC, abstractmethod
from typing import Any

from app.core import контракт_розвязувача as КР
from app.core.мозок import контекст_плану as КП
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import радари_етапів as РЕ


def відбиток_даних(payload: Any) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


class БазовийРозвязувач(ABC):
    """Абстрактний виконуваний інтерфейс розв'язувача Контракту v5 (сумісний із v4)."""

    назва_профілю: str = ""
    етап_ід: КП.StageId = "ротація"
    версія_правил: str = ""
    читаю_з: tuple[str, ...] = ()
    публікую_в_контекст: tuple[str, ...] = ()

    @abstractmethod
    def побудувати_контекст(
        self,
        memory: ПМ.FieldMemoryView,
        *,
        cross_ctx: КП.ПланКонтекстПоля | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Крок 0: збирає контекст із пам'яті поля, параметрів господарства та стиків `cross_ctx`."""

    @abstractmethod
    def визначити_потреби(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        """Крок 1: формує перелік потреб (`КР.потреба`)."""

    @abstractmethod
    def перевірити_ворота(self, ctx: dict[str, Any], потреби: list[dict[str, Any]]) -> dict[str, Any]:
        """Крок 2: перевіряє жорсткі ворота допуску (`КР.ворота`)."""

    @abstractmethod
    def оцінити_осі_та_варіанти(
        self,
        ctx: dict[str, Any],
        потреби: list[dict[str, Any]],
        ворота: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Кроки 3–4: оцінює варіанти на 5 осях контракту + подвійних радарах етапу."""

    def сформувати_допуск_і_кошик(
        self,
        ctx: dict[str, Any],
        варіанти: list[dict[str, Any]],
        ворота: dict[str, Any],
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """Кроки 5–6: визначає допуск найкращого варіанта та дії для кошика."""
        обраний = варіанти[0] if варіанти else None
        бракує = КР.бракує_запису(обраний) if isinstance(обраний, dict) and "гроші" in обраний else []
        допуск = {
            "стан": ворота.get("стан", КР.ДОПУСТИМО),
            "допустимо": ворота.get("стан") != КР.НЕПРИДАТНО and not бракує,
            "бракує_полів_контракту": бракує,
            "обраний_ід": (обраний or {}).get("ід"),
        }
        кошик = list((обраний or {}).get("дії") or [])
        return допуск, кошик

    def побудувати_вихід_v5(
        self,
        ctx: dict[str, Any],
        варіанти: list[dict[str, Any]],
        ворота: dict[str, Any],
        допуск: dict[str, Any],
    ) -> dict[str, Any]:
        """Крок 7 (Контракт v5): формує подвійні радари, сигнали перегляду, обмеження для наступних і публікує стики."""
        обраний = варіанти[0] if варіанти else {}
        r1 = обраний.get("радар_ризиків") or РЕ.побудувати_радар_ризиків(self.етап_ід, {})
        r2 = обраний.get("радар_цінності") or РЕ.побудувати_радар_цінності(self.етап_ід, {})
        stage_status: КП.StageStatus = (
            "blocked"
            if ворота.get("стан") == КР.НЕПРИДАТНО
            else ("ok" if допуск.get("допустимо") and варіанти else "partial")
        )
        raw_st_time = обраний.get("стан_у_часі")
        st_time_out = list(raw_st_time) if isinstance(raw_st_time, list) else dict(raw_st_time or {})
        return {
            "stage_status": stage_status,
            "обмеження_для_наступних": dict(обраний.get("обмеження_для_наступних") or {}),
            "ризики": list(обраний.get("ризики") or []),
            "вигоди": list(обраний.get("вигоди") or []),
            "сигнали_перегляду": list(обраний.get("сигнали_перегляду") or []),
            "радар_ризиків": r1,
            "радар_цінності": r2,
            "що_зібрати": list(обраний.get("що_зібрати") or []),
            "стан_у_часі": st_time_out,
        }

    def записати_в_крос_контекст(
        self,
        cross_ctx: КП.ПланКонтекстПоля,
        ctx: dict[str, Any],
        результат: dict[str, Any],
    ) -> None:
        """Публікує статус, версію, рішення та сигнали етапу у спільний `ПланКонтекстПоля`."""
        cross_ctx.stage_versions[self.етап_ід] = self.версія_правил
        cross_ctx.stage_statuses[self.етап_ід] = результат["stage_status"]
        обраний = результат["варіанти"][0] if результат.get("варіанти") else None
        cross_ctx.stage_decisions[self.етап_ід] = {
            "обраний_ід": (обраний or {}).get("ід"),
            "назва": (обраний or {}).get("назва"),
            "рішення": (обраний or {}).get("рішення_етапу") or (обраний or {}).get("дії"),
        }
        cross_ctx.stage_outputs[self.етап_ід] = результат

    def запропонувати_альтернативи_за_сигналом(
        self,
        memory: ПМ.FieldMemoryView,
        cross_ctx: КП.ПланКонтекстПоля,
        signal: КП.СигналПерегляду,
    ) -> list[dict[str, Any]]:
        """Повертає 2–3 узгоджені альтернативи власника рішення з урахуванням `signal.constraint_patch`."""
        return []

    def виконати(
        self,
        memory: ПМ.FieldMemoryView,
        *,
        cross_ctx: КП.ПланКонтекстПоля | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Виконує повний пайплайн Контракту v5 (із повною зворотною сумісністю з v4)."""
        ctx = self.побудувати_контекст(memory, cross_ctx=cross_ctx, **kwargs)
        потреби = self.визначити_потреби(ctx)
        ворота = self.перевірити_ворота(ctx, потреби)
        варіанти = self.оцінити_осі_та_варіанти(ctx, потреби, ворота)
        допуск, кошик = self.сформувати_допуск_і_кошик(ctx, варіанти, ворота)
        v5_extra = self.побудувати_вихід_v5(ctx, варіанти, ворота, допуск)

        fingerprint_payload = {
            "field_id": memory.field_id,
            "season": memory.season,
            "stage": self.етап_ід,
            "kwargs": {k: v for k, v in kwargs.items() if k != "cross_ctx"},
            "cross_state": cross_ctx.відбиток_стану_sha256() if cross_ctx is not None else None,
        }
        результат = {
            "profile": self.назва_профілю,
            "етап_ід": self.етап_ід,
            "версія_правил": self.версія_правил,
            "контракт": КП.ВЕРСІЯ_КОНТРАКТУ_V5,
            "сумісний_контракт": "контракт_розвязувача/4",
            "читаю_з": list(self.читаю_з),
            "публікую_в_контекст": list(self.публікую_в_контекст),
            "відбиток": відбиток_даних(fingerprint_payload),
            "потреби": потреби,
            "ворота": ворота,
            "варіанти": варіанти,
            "допуск": допуск,
            "кошик": кошик,
            "осі": [o[0] for o in КР.ОСІ],
            **v5_extra,
        }
        if cross_ctx is not None:
            self.записати_в_крос_контекст(cross_ctx, ctx, результат)
        return результат


class НеРеалізованийАдаптерЕтапу(БазовийРозвязувач):
    """Чесний порожній адаптер Контракту v5 для етапів Хвилі 3Б (`обробіток`, `збирання`, `бюджет`).

    Суворо дотримується умови §1.1 та §4.1: повертає статус `"не реалізовано"` (`stage_status = "not_implemented"`),
    порожні списки без жодних фіктивних чисел чи нулів, і осі обох радарів зі статусом `"not_implemented"` (`значення = None`).
    """

    def __init__(
        self,
        етап_ід: КП.StageId,
        *,
        читаю_з: tuple[str, ...] = (),
        публікую_в_контекст: tuple[str, ...] = (),
    ) -> None:
        self.етап_ід = етап_ід
        self.назва_профілю = f"{етап_ід}_адаптер_3б"
        self.версія_правил = f"{етап_ід}_адаптер/3Б-не-реалізовано"
        self.читаю_з = читаю_з
        self.публікую_в_контекст = публікую_в_контекст

    def побудувати_контекст(
        self,
        memory: ПМ.FieldMemoryView,
        *,
        cross_ctx: КП.ПланКонтекстПоля | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        return {"memory": memory, "cross_ctx": cross_ctx}

    def визначити_потреби(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        return []

    def перевірити_ворота(self, ctx: dict[str, Any], потреби: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "стан": "не реалізовано",
            "підстава": f"Етап «{self.етап_ід}» заплановано на Хвилю 3Б — зареєстровано чесний адаптер Контракту v5 без підставних чисел.",
            "джерело": self.версія_правил,
        }

    def оцінити_осі_та_варіанти(
        self,
        ctx: dict[str, Any],
        потреби: list[dict[str, Any]],
        ворота: dict[str, Any],
    ) -> list[dict[str, Any]]:
        return []

    def сформувати_допуск_і_кошик(
        self,
        ctx: dict[str, Any],
        варіанти: list[dict[str, Any]],
        ворота: dict[str, Any],
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        return (
            {
                "стан": "не реалізовано",
                "допустимо": None,
                "бракує_полів_контракту": [],
                "обраний_ід": None,
            },
            [],
        )

    def побудувати_вихід_v5(
        self,
        ctx: dict[str, Any],
        варіанти: list[dict[str, Any]],
        ворота: dict[str, Any],
        допуск: dict[str, Any],
    ) -> dict[str, Any]:
        r1, r2 = РЕ.порожні_радари_не_реалізовано(self.етап_ід)
        return {
            "статус_етапу_людині": "не реалізовано",
            "stage_status": "not_implemented",
            "обмеження_для_наступних": {},
            "ризики": [],
            "вигоди": [],
            "сигнали_перегляду": [],
            "радар_ризиків": r1,
            "радар_цінності": r2,
            "що_зібрати": [],
            "стан_у_часі": {},
        }

    def записати_в_крос_контекст(
        self,
        cross_ctx: КП.ПланКонтекстПоля,
        ctx: dict[str, Any],
        результат: dict[str, Any],
    ) -> None:
        super().записати_в_крос_контекст(cross_ctx, ctx, результат)
        for ck in self.публікую_в_контекст:
            cur = cross_ctx.couplings.get(ck)
            # Не перезаписуємо стик, якщо живий попередній етап S1..S4 вже поклав туди часткові дані!
            if cur is None or cur.status == "not_implemented":
                cross_ctx.опублікувати_стик(
                    ck,
                    None,
                    status="not_implemented",
                    owner_stage=self.етап_ід,
                    version=self.версія_правил,
                    provenance=(self.версія_правил,),
                )
