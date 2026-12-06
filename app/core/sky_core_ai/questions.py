"""Pilot execution registry for the 15 sowing questions in the 06.12 addendum.

These IDs identify pilot coverage only. They are not agronomic canon IDs or
fieldfactor.finding/v1 identities. A missing answer must remain visible.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    id: str
    title: str
    level: str


SOWING_QUESTIONS = (
    Question("sow.01", "Культури, попередники, фактичні дати та результати", "факти"),
    Question("sow.02", "Точність дат і відсутні спостереження", "факти"),
    Question("sow.03", "Відхилення від придатного місцевого вікна", "стан"),
    Question("sow.04", "Погода перед сівбою, при сходах і в критичних фазах", "стан"),
    Question("sow.05", "Сходи, густота й фенологія: вимір чи модель", "стан"),
    Question("sow.06", "Результат проти власної історії та порівнюваних полів", "порівняння"),
    Question("sow.07", "Локальний контраст дат за культури й інших умов", "порівняння"),
    Question("sow.08", "Можливий зсув критичних фаз", "механізм"),
    Question("sow.09", "Альтернативні пояснення результату", "альтернативи"),
    Question("sow.10", "Посилення та компенсація спільних механізмів", "взаємодія"),
    Question("sow.11", "Допустима величина історичного впливу", "кількісна оцінка"),
    Question("sow.12", "Повторюваність закономірності або один сезон", "пам'ять"),
    Question("sow.13", "Гнучкість поля до строку", "знання для планування"),
    Question("sow.14", "Релевантність для напрямів наступного сезону", "релевантність"),
    Question("sow.15", "Які нові факти можуть змінити висновок", "відкриті питання"),
)

QUESTION_IDS = frozenset(q.id for q in SOWING_QUESTIONS)
QUESTION_STATUS = frozenset(("ANSWERED", "OPEN_MISSING", "OPEN_NOT_IMPLEMENTED", "NOT_APPLICABLE"))


def validate_coverage(rows: list[dict], valid_refs: set[str]) -> None:
    """Reject silent omissions, duplicated questions and invented source refs."""
    if not isinstance(rows, list) or len(rows) != len(SOWING_QUESTIONS):
        raise ValueError("all 15 pilot questions must have explicit status")
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"id", "status", "answer", "evidence_refs", "unknowns"}:
            raise ValueError("invalid pilot question shape")
        qid, status = row["id"], row["status"]
        if qid not in QUESTION_IDS or qid in seen or status not in QUESTION_STATUS:
            raise ValueError("unknown/duplicated question or status")
        seen.add(qid)
        if not isinstance(row["answer"], str) or not isinstance(row["unknowns"], list):
            raise ValueError("invalid answer or unknowns")
        if not all(isinstance(x, str) for x in row["unknowns"]):
            raise ValueError("invalid unknown item")
        refs = row["evidence_refs"]
        if not isinstance(refs, list) or not all(isinstance(x, str) and x in valid_refs for x in refs):
            raise ValueError("unverified tool evidence reference")
        if status == "ANSWERED" and not refs:
            raise ValueError("answered question needs observed evidence")
        if status.startswith("OPEN_") and not row["unknowns"]:
            raise ValueError("open question needs an explicit reason")
