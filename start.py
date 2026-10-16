# -*- coding: utf-8 -*-
"""FieldFactor — точка входу. Запускається з ЗАПУСК.bat."""

import os
import sys

БАЗА = os.path.dirname(os.path.abspath(__file__))
if БАЗА not in sys.path:
    sys.path.insert(0, БАЗА)

if os.path.isfile(os.path.join(БАЗА, '.fieldfactor-update-pending.json')):
    raise SystemExit('Оновлення перерване. Відновіть попередню версію з резерву перед запуском.')

from app.main import запустити  # noqa: E402

if __name__ == "__main__":
    try:
        запустити(БАЗА)
    except (RuntimeError, ValueError, OSError) as error:
        raise SystemExit(str(error)) from None
