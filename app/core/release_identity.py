"""Report the installed release, even when preserved Git metadata is older."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

ПАСПОРТ_ЗБІГАЄТЬСЯ = 'PASSPORT_MATCHES_THE_FILES_ON_DISK'
ПАСПОРТА_НЕМАЄ = 'NO_RELEASE_PASSPORT'
ПАСПОРТ_РОЗІЙШОВСЯ = 'PASSPORT_DOES_NOT_DESCRIBE_THE_FILES_ON_DISK'
ПАСПОРТ_НЕЧИТНИЙ = 'RELEASE_PASSPORT_IS_UNREADABLE'


def code_commit(root):
    root = Path(root)
    marker, passport = root / 'RELEASE_COMMIT.txt', root / 'RELEASE_MANIFEST.json'
    if marker.exists() or passport.exists():
        try:
            commit = marker.read_text('utf-8-sig').strip()
            manifest = json.loads(passport.read_text('utf-8-sig'))
        except (OSError, ValueError) as error:
            raise ValueError('Неповний або пошкоджений паспорт випуску.') from error
        if not re.fullmatch(r'[0-9a-f]{40}', commit) or manifest.get('commit') != commit:
            raise ValueError('Неузгоджений паспорт випуску; версію не можна підмінити Git HEAD.')
        return commit
    if not (root / '.git').exists():
        return None
    try:
        return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=root, check=True,
                              capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


# Теки, у яких лежить ВИКОНУВАНИЙ код одного розрахунку. `setup/stamp_release.py`
# не дарма відмовляється пакувати лише `app/**`: екран 03 виконує модулі з
# `перевірки/`, і новий файл там так само міняє результат, як новий файл у `app/`.
ВИКОНУВАНІ_ТЕКИ = ('app', 'перевірки')


def _файли_на_диску(root):
    """Виконувані файли, що фактично лежать у теках коду."""
    знайдені = set()
    for тека in ВИКОНУВАНІ_ТЕКИ:
        корінь = root / тека
        if not корінь.is_dir():
            continue
        for шлях in корінь.rglob('*'):
            if not шлях.is_file() or '__pycache__' in шлях.parts:
                continue
            знайдені.add(шлях.relative_to(root).as_posix())
    return знайдені


def знос_паспорта(root):
    """Чи ще описує паспорт випуску той код, що лежить на диску.

    НАВІЩО. `code_commit` свідомо віддає перевагу паспорту перед Git HEAD:
    версію випуску не можна підмінити поточною гілкою. Але паспорт він
    звіряв ЛИШЕ САМ ІЗ СОБОЮ — маркер проти поля `commit`. Щойно код їде
    далі, а паспорт лишається, кожен payload, кожна збережена оцінка й
    кожен експорт підписуються чужим комітом, і зовні це не видно нічим:
    застарілий паспорт бреше мовчки й нескінченно.

    Тому тут рахується те, чого бракувало, і у ДВІ сторони:

      1. кожен файл із `files_sha256` — проти байтів на диску;
      2. кожен виконуваний файл на диску — проти переліку паспорта.

    Другий бік обовʼязковий. Інакше новий модуль, якого в старому паспорті
    просто немає, міняв би розрахунок і не траплявся б жодній перевірці:
    «усі перелічені файли збіглися» — і тиша.

    Функція нічого не виправляє. Узгодження паспорта з кодом — дія
    встановлення, і вона лишається рішенням Власника.
    """
    root = Path(root)
    marker, passport = root / 'RELEASE_COMMIT.txt', root / 'RELEASE_MANIFEST.json'
    if not marker.exists() and not passport.exists():
        return {'стан': ПАСПОРТА_НЕМАЄ, 'розійшлося': [], 'перевірено': 0,
                'commit': None, 'змінені': [], 'зниклі': [], 'поза_паспортом': [],
                'чому': 'паспорта випуску немає; версію бере Git HEAD'}
    try:
        manifest = json.loads(passport.read_text('utf-8-sig'))
        файли = manifest['files_sha256']
    except (OSError, ValueError, KeyError) as error:
        return {'стан': ПАСПОРТ_НЕЧИТНИЙ, 'розійшлося': [], 'перевірено': 0,
                'commit': None, 'змінені': [], 'зниклі': [], 'поза_паспортом': [],
                'чому': 'паспорт нечитний або без files_sha256: %s' % error}
    змінені, зниклі = [], []
    for шлях, очікуваний in sorted(файли.items()):
        повний = root / шлях
        try:
            фактичний = hashlib.sha256(повний.read_bytes()).hexdigest()
        except OSError:
            зниклі.append(шлях)
            continue
        if фактичний != очікуваний:
            змінені.append(шлях)
    поза = sorted(_файли_на_диску(root) - set(файли))
    розійшлося = sorted(set(змінені) | set(зниклі) | set(поза))
    return {
        'стан': ПАСПОРТ_ЗБІГАЄТЬСЯ if not розійшлося else ПАСПОРТ_РОЗІЙШОВСЯ,
        'commit': manifest.get('commit'),
        'перевірено': len(файли),
        'змінені': змінені,
        'зниклі': зниклі,
        'поза_паспортом': поза,
        'розійшлося': розійшлося,
        'перевірено_в_обидві_сторони': True,
        'ця_функція_нічого_не_виправляє': True,
    }
