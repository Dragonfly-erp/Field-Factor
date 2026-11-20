"""Шлях до кореня проєкту для скриптів дослідного ядра (кореневу теку знаходить за наявністю runtime/ і робота/)."""
from pathlib import Path

_тека = Path(__file__).resolve().parent
ПРОЄКТ = next(p for p in (_тека, *_тека.parents) if (p / "runtime").is_dir() and (p / "робота").is_dir())
