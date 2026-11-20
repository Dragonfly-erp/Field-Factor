"""Незалежні змістові перевірки Codex. Лише умовні входи, спільний зовнішній виклик."""
from pathlib import Path
from fractions import Fraction as F
import copy
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[3]
KERNEL = ROOT / 'робота' / '_дослідне_ядро'
sys.path.insert(0, str(KERNEL))
from yadro.rushiy import виконати
from yadro.rushiy_model import Запит
from yadro.pakety import пакет_умовний
from yadro.velychyna import ПомилкаВходу
from yadro.rushiy_zapys import перевірити_передачі

ROWS = {'A': ('1', '10'), 'B': ('0', '100'), 'C': ('2', '2')}
CHECKS = []


def check(name, expected, actual):
    CHECKS.append({'name': name, 'expected': expected, 'actual': actual, 'ok': expected == actual})


def hashes():
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((KERNEL / 'yadro').glob('*.py'))}


def value(x, unit='г.о.'):
    return {'знач': str(x), 'од': unit}


def unknown(unit='г.о.'):
    return {'невідоме': {'що': 'умовна клітинка', 'чому': 'Codex: вхід не задано', 'од': unit}}


def packet(pi=('1/2', '1/2')):
    p = пакет_умовний()
    p['ід_поля'] = 'Codex-synthetic-matrix'
    p['дії'].append({'ід': 'C', 'назва': 'Умовна альтернатива C'})
    p['світи'] = [dict({'ід': w, 'заміни': {}}, **({'ймовірність': pi[i]} if pi is not None else {}))
                  for i, w in enumerate(('W1', 'W2'))]
    p['матриця_сценаріїв'] = {'походження': 'Codex 04: явно задані умовні повні результати поля',
                              'клітинки': {k: {w: value(row[i]) for i, w in enumerate(('W1', 'W2'))}
                                           for k, row in ROWS.items()}}
    return p


def run(p, rule='найгірший випадок', floor=None):
    return виконати(Запит('Codex-independent', 'Контроль сценарного вибору',
                         правило_вибору=rule, нижня_межа=floor), copy.deepcopy(p))


def chosen(r):
    return (r.get('вибір') or {}).get('обрано')


def error_case(name, p):
    try:
        run(p)
    except ПомилкаВходу:
        check(name, True, True)
    except Exception as exc:
        check(name, 'ПомилкаВходу', type(exc).__name__)
    else:
        check(name, True, False)


def suite():
    before = hashes()
    p = packet()
    for rule, winner, scores in (
        ('найгірший випадок', 'C', {'A': '1', 'B': '0', 'C': '2'}),
        ('очікуване значення', 'B', {'A': '11/2', 'B': '50', 'C': '2'}),
        ('найбільший жаль', 'B', {'A': '90', 'B': '2', 'C': '98'}),
    ):
        r = run(p, rule)
        check('matrix: winner ' + rule, winner, chosen(r))
        check('matrix: scores ' + rule, scores, r['світи']['основа']['оцінки'])
        t = перевірити_передачі(r['передачі']['5→6'], r['передачі']['6→7'])
        check('records 13/16 ' + rule, (True, True, []),
              (t['13_полів'], t['16_полів'], t['заглушки']))
        serialized = json.loads(json.dumps(r, ensure_ascii=False))
        t2 = перевірити_передачі(serialized['передачі']['5→6'], serialized['передачі']['6→7'])
        check('records references survive JSON ' + rule, t, t2)

    r = run(p, 'очікуване значення', '1/2')
    check('floor: A,C confirmed', ['A', 'C'], r['світи']['основа']['фільтр']['пройшли'])
    check('floor: expectation A', 'A', chosen(r))
    check('floor: B absent from final immediate actions', False, 'B' in r['програма'].get('негайні', []))
    check('floor: maximin C', 'C', chosen(run(p, floor='1/2')))

    no_pi = packet(None)
    check('no pi: maximin still C', 'C', chosen(run(no_pi)))
    check('no pi: regret still B', 'B', chosen(run(no_pi, 'найбільший жаль')))
    r = run(no_pi, 'очікуване значення')
    check('no pi: no invented expected winner', None, chosen(r))
    check('no pi: expectation not distinguished', 'не розрізняю', r['вибір']['статус'])
    for bad in [('2', '-1'), ('1/4', '1/4')]:
        error_case('invalid pi ' + repr(bad), packet(bad))
    for count in (1, 3):
        bad = packet()
        for i, w in enumerate(bad['світи']):
            if i >= count:
                w.pop('ймовірність')
        if count == 3:
            bad['світи'].append({'ід': 'W3', 'ймовірність': '1/2', 'заміни': {}})
        error_case('invalid probability world cardinality ' + str(count), bad)
    bad = packet()
    bad['матриця_сценаріїв']['клітинки']['A'].pop('W2')
    error_case('missing world position is malformed matrix', bad)

    u = packet()
    u['матриця_сценаріїв']['клітинки']['A']['W2'] = unknown()
    r = run(u, floor='1/2')
    check('unknown cell: confirmed alternative C survives', 'C', chosen(r))
    check('unknown cell: A not immediately permitted', False, 'A' in r['програма'].get('негайні', []))
    u = пакет_умовний(False)
    r = run(u, floor='0')
    check('C05: all unknown cells do not prove impossibility', 'не розрізняю', r['вибір']['статус'])
    check('C06: no unconfirmed immediate actions', [], r['програма'].get('негайні', []))
    check('C07: no comparison against unknown threshold', False,
          'відгук 1 т/га не перевищує поріг' in r['текст_для_людини'])
    r = run(пакет_умовний(), floor='1000000')
    check('known violations still prove impossible in declared set', 'неможливо', r['вибір']['статус'])
    check('C06: no rejected immediate actions', [], r['програма'].get('негайні', []))

    for cost, rule, expected in [('1/4', 'очікуване значення', 'diagnostic'),
                                  ('1/4', 'найгірший випадок', 'C'),
                                  ('2', 'очікуване значення', 'B')]:
        d = packet()
        d['діагностики'] = [{'ід': 'D', 'розкриває': 'світ', 'точність': 'досконала',
                             'ціна': value(cost), 'строк_днів': 1, 'вікно_дії_днів': 2}]
        r = run(d, rule)
        winner = chosen(r)
        check('diagnostic choice ' + cost + ' ' + rule,
              expected, ('diagnostic' if winner not in ROWS and winner is not None else winner))
        check('diagnostic: no immediate dependent action ' + cost + ' ' + rule,
              False, bool((r['вибір'].get('умовна_дія') or {}).get('негайний_дозвіл_залежної_дії', False)))

    # Ті самі дані під іншими ідентифікаторами: результат залежить від чисел.
    renamed = packet()
    renamed['задум']['ід_бази'] = 'Hold'
    renamed['дії'][0]['ід'] = 'Boost'
    renamed['дії'][1]['ід'] = 'Steady'
    cells = renamed['матриця_сценаріїв']['клітинки']
    renamed['матриця_сценаріїв']['клітинки'] = {new: cells[old] for old, new in [('A', 'Boost'), ('B', 'Hold'), ('C', 'Steady')]}
    check('renaming ids does not change criterion', 'Steady', chosen(run(renamed)))
    check('source files stable during independent suite', True, before == hashes())
    return before


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    before = suite()
    result = {'kind': 'Independent Codex synthetic suite through common entry',
              'checks': CHECKS, 'source_hashes': before,
              'passed': sum(x['ok'] for x in CHECKS), 'total': len(CHECKS)}
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('latest_matrix_proof.json')
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str) + '\n', encoding='utf-8')
    print(json.dumps({'passed': result['passed'], 'total': result['total'],
                      'failures': [x for x in CHECKS if not x['ok']], 'proof': str(output)}, ensure_ascii=False, default=str))
    sys.exit(0 if result['passed'] == result['total'] else 1)
