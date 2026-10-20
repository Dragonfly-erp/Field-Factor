# Node-перевірки фронтенду

Звичайні `tests/*.js` запускаються локальним Node.js без npm-пакетів:

```bash
node tests/check_screen03_preplanning_guard.js
```

Це source/structure guard для Screen 03; він не замінює browser verification.
Перевірено з Node.js `24.18.0`; runtime має підтримувати `node:assert/strict`
і ES2022 (`Array.at`).

## Браузерні перевірки та їхні межі

Решта сторож ганяє рендери в Node-VM і перевіряє РОЗМІТКУ. Нижче — ті,
що піднімають справжній Chromium, бо колір народжується в рушії стилів,
а переходи — в обробниках подій, і ні того, ні того в рядку HTML немає.

**1 · Картка.** `check_screen03_card_in_a_real_browser.js` малює ОДНУ
картку й питає браузер про обчислені тони знака:

```bash
FF_CARD_PAYLOAD=/шлях/до/поле_api.json FF_SEASON=2025 FF_MASK=58 \
  node tests/check_screen03_card_in_a_real_browser.js
```

**2 · Компонентна проба.** `check_screen03_component_card_probe.js`
монтує справжні помічники розмітки на payload живого API: обидві
складові з власними 2×2, названі клітини, різні тони знака.

```bash
FF_WALK_PAYLOAD=/шлях/до/поле_api.json node \
  tests/check_screen03_component_card_probe.js
```

Вона звалась «активним проходом», і це було завищене твердження:
сторінка створюється через `setContent`, перелік вкладок задає сам тест,
а картка вставляється витягнутими функціями. Переходів користувача в ній
немає.

**3 · Продуктовий прохід зі штучною оболонкою списку полів.**
`check_screen03_product_walk.js` відкриває СПРАВЖНЮ сторінку звіту на
запущеному сервері й клікає те, що клікав би агроном: поле → інше поле
→ сезон/культура → чотири вкладки → норма за DEC-049, а потім звіряє показане з
відповіддю API того самого контексту.

```bash
PORT=8791 python start.py &
FF_WALK_BASE=http://127.0.0.1:8791 FF_WALK_FARM=<ключ> \
  node tests/check_screen03_product_walk.js
```

Він перехоплює РІВНО дві оболонкові дороги — `звіт-дані` і
`звіт-профіль` — бо збірка звіту потребує приватного виходу конвеєра,
якого у хмарі немає. Усе про D1 — справжнє: сервер, сторінка,
обробники, відповідь API; поля в запитах названі МАСКАМИ реєстру.
Приватна збірка звіту перевіряється на Windows.

Прохід перевіряє чотири клітини норми у двох горизонтах, прихований
генотип, відповідність значення/відсутності саме своїй клітині API й
перемикання кожної доступної культури. `FF_WALK_REQUIRE_EIGHT_CROPS=1`
робить відсутність будь-якої з восьми культур помилкою. Якщо в даних є
числові клітини норми, прохід обирає такий приклад. Окремі старі приклади
названої смуги чи М1000 можуть бути відсутні; це явно НЕ перевірено.

Для браузерних перевірок потрібні Playwright та Chromium. Прохід №3
приймає `FF_CHROME` або використовує браузер, установлений Playwright.
Без потрібного оточення необов'язковий запуск повідомляє `NOT RUN`.
Це **не PASS**. Для №3 `FF_BROWSER_REQUIRED=1` перетворює такий пропуск
на ненульовий код завершення.

**4 · Справжній звіт на ізольованій приватній копії.**
`check_screen03_rate_release_browser.js` перевіряє сторінку зі справжнім
виходом конвеєра звіту та API, **без підміни маршрутів**. Потрібні
`FF_RATE_RELEASE_BASE`, `FF_RATE_RELEASE_FARM`, `FF_RATE_RELEASE_CASES`
і `FF_RATE_RELEASE_OUT`;
формат випадків: `field`, `season`, `crop`, `fieldNo`. Запис дозволений
лише на ізольованій копії з `FF_RATE_RELEASE_WRITE_TEST=1`; тестовий носій
і його історію треба зберегти окремо, а попередній носій точно відновити.
Цей прохід охоплює вісім культур, A→B, плюс/мінус/нуль/відсутність,
уточнення → повторне відкриття → скасування, повторні запити та 420 px.

## Обов'язковий браузерний CI

```bash
python -X utf8 tests/run_d1_browser_ci.py
```

Окрема робота `d1_browser` установлює Chromium і запускає №3 на
повністю вигаданих відкритих входах восьми культур. Сервер, producer
і D1 API справжні; підмінено рівно два маршрути оболонки звіту.
Відсутній браузер, культура, `NOT RUN` або провал твердження зупиняє CI.
Набір перевіряє живу навігацію та причини відсутності; він не містить
придатних числових клітин норми й не доводить приватний урожайний результат.
Числа й запис на справжньому звіті перевіряються окремим проходом №4.

## Історичний облік до PR #77 (не поточний статус)

У зрізі після ремонту 15.10.2026 є 27 JS-файлів: 23 звичайні перевірки
та чотири браузерні. Звичайний runner позначає останні `NOT_RUN_WRAPPER`;
окремі фактичні запуски треба приєднати до обліку. Поточний підсумок:
**25 PASS, 2 NOT RUN, 0 FAIL**. Дві непроведені — №1 і №2: компонентні
проби попереднього контракту з окремими payload, а не приймання поточної
живої D1. Їм не приписується PASS. [Докази та повний перелік](../docs/product/implementation/d1-method/rate-review-fix-20261015/ACCEPTANCE_UA.md).
# Поточне локальне приймання після PR #76

`check_screen03_card_in_a_real_browser.js` і
`check_screen03_component_card_probe.js` перевіряють поточний маршрут
норми DEC-049 на переданому payload живого API. Це компонентні проби.
Живий шлях без підміни маршрутів — `check_screen03_rate_release_browser.js`:
вісім культур, відсутня записана A, явна сценарна A, знаки/нуль/межі,
окремі горизонти та запис/відновлення лише в ізольованій копії.

Для приймання встановлюється `FF_BROWSER_REQUIRED=1`; пропуск є помилкою.
`FF_CHROME` може явно вказати Chromium. Без нього перевіряються installed
Playwright Chromium і типові Windows Chrome/Edge та Linux Chromium.
Чужий браузерний профіль не використовується. `NOT RUN` у звичайному
прогоні не додається до успішного приймання.

Для локальних приватних перевірок задається `FF_PRIVATE_ROOT`; перевірка
складу набору даних окремо використовує `FIELDFACTOR_WORK_ROOT` і
`--вимагати-джерело`. Порядок випуску — [setup/RELEASE_LOCAL_UA.md](../setup/RELEASE_LOCAL_UA.md).

## Поточний відтворюваний запуск Python · PR #77

```powershell
.\runtime\python.exe -X utf8 -B setup/run_tests.py
.\runtime\python.exe -X utf8 -B setup/run_tests.py --all --list
.\runtime\python.exe -X utf8 -B setup/run_tests.py --all --json <receipt-поза-випуском>
```

Перший рядок — технічні регресії; --all — усі TestCase-модулі.
Не запускати їх голим `-m unittest` у portable Python без доданого кореня.
Пропуски не є прийманням. Історичні 1 543 тести належали переліку 50
Python-запусків у приватному receipt, а не автоматичному пошуку всіх
модулів. Незалежний рев’юер отримав інший склад — 1 780. Для нового
пакета авторитетні точний список `--list` та новий машинний receipt,
а не ручний підбір під попереднє число. Старі докази не переписуються.


### Recorded practice when yield attribution is absent

`check_screen03_recorded_practice_browser.js` requires explicit `FF_SCREEN03_BASE`, `FF_SCREEN03_FARM`, `FF_SCREEN03_FIELD`, `FF_SCREEN03_EVIDENCE`, installed Playwright and Chrome. Use a private field with recorded norms and an expert reference. It checks actual API-to-table values, zero versus absence, same-event D1/D2, a separate seed-resource amount, model limits, weather and the existing pair/fact forms without saving changes. The CI smoke step verifies refusal without inputs; it is not private browser acceptance.

## Шість полиць · фундамент атомів

`check_screen03_shelves_render.js` рендерить картки шести полиць у Node-VM з
синтетичної проєкції `atoms_projection`: шість карток, статус, окремі
грошові читання без суми, відсутнє число — не нуль, незастосовний слот
названий, назви полів API не протікають у текст, девʼять пелюсток у коді
лишаються. Запуск: `node tests/check_screen03_shelves_render.js`.
