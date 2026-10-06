# -*- coding: utf-8 -*-
"""Regression guard for Screen 03 population denominators.

The values stay runtime-derived.  This only protects the public passport from
falling back to unlabeled counts that could conflate product populations.
"""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "app" / "web" / "звіт-03.js").read_text(encoding="utf-8")


def require(fragment: str) -> None:
    if fragment not in SOURCE:
        raise AssertionError(f"Screen 03 passport regression: missing {fragment!r}")


def main() -> None:
    require("${yieldHistoryCount} / ${productCount}")
    require("${historyCount} / ${yieldHistoryCount}")
    require("${pilotCount} / ${productCount}")
    require("${strictCount} / ${productCount}")
    require("знаменник — усі поля продукту")
    require("знаменник — поля з історією врожайності")
    require("глибина даних, не видимий universe")
    require("суворий all-season subset")
    print("PASS: Screen 03 passport keeps explicit population denominators")


if __name__ == "__main__":
    main()
