"""Карта плану (ВЛ-17): одна сторінка з план.json — стан по блоках, що в роботі, черга, що чекає Власника.

Читає лише план.json (без даних господарств). gen.py кличе render() після кожного перегенерування, тому карта
завжди відповідає джерелу плану. Окремий запуск: `python карта.py [--фрагмент шлях]` — фрагмент без <!doctype>
для публікації телефонної копії.
"""
import html, json, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.dirname(HERE)

STATES = [('в роботі', 'роб'), ('чекає Власника', 'влс'), ('не почато', 'нп'), ('відкладено', 'від'),
          ('зроблено', 'зр')]
BAR_ORDER = ['зроблено', 'в роботі', 'чекає Власника', 'не почато', 'відкладено']
CLS = dict(STATES)


def skey(s):
    return 'відкладено' if s.startswith('відкладено') else s


def e(s):
    return html.escape(str(s), quote=True)


def date_ua(iso):
    y, m, d = iso.split('-')
    return '%s.%s.%s' % (d, m, y)


def chip(st):
    k = skey(st)
    return '<span class="chip c-%s">%s</span>' % (CLS[k], e(k))


def bar(counts, total, big=False):
    segs = []
    for k in BAR_ORDER:
        n = counts.get(k, 0)
        if n:
            segs.append('<span class="seg c-%s" style="flex-grow:%d" title="%s: %d"></span>' % (CLS[k], n, e(k), n))
    return '<div class="bar%s" role="img" aria-label="%s">%s</div>' % (
        ' big' if big else '', e(', '.join('%s %d' % (k, counts.get(k, 0)) for k in BAR_ORDER)), ''.join(segs))


def task_html(t, tmap, why=None, num=None):
    deps = []
    for d in t['залежить']:
        dt = tmap[d]
        done = dt['стан'] == 'зроблено'
        deps.append('<span class="dep%s">%s%s</span>' % ('' if done else ' open', e(d), ' ✓' if done else ''))
    blocked = any(tmap[d]['стан'] != 'зроблено' for d in t['залежить'])
    flags = []
    if t['макет']:
        flags.append('потрібен погоджений макет')
    if t['числа']:
        flags.append('змінює показані числа — спершу «було → стало»')
    k = skey(t['стан'])
    meta = '%s · %s %s' % (e(t['хто']), t['сесій'], 'сесія' if t['сесій'] == 1 else 'сесії')
    body = ['<dl>']
    if why:
        body.append('<dt>Чому зараз</dt><dd>%s</dd>' % e(why))
    body.append('<dt>Готово, коли</dt><dd>%s</dd>' % e(t['готово_коли']))
    if k == 'відкладено':
        body.append('<dt>Стан</dt><dd>%s</dd>' % e(t['стан']))
    if deps:
        body.append('<dt>Залежить від</dt><dd>%s</dd>' % ' '.join(deps))
    if flags:
        body.append('<dt>Умови</dt><dd>%s</dd>' % e('; '.join(flags)))
    body.append('<dt>Звідки</dt><dd class="src">%s</dd>' % e(t['джерело']))
    body.append('</dl>')
    search = ' '.join([t['ід'], t['назва'], t['готово_коли'], t['хто']]).lower()
    return ('<details class="task t-%s%s" data-s="%s"><summary>%s<span class="tid">%s</span>'
            '<span class="tname">%s</span><span class="tmeta">%s%s%s</span></summary>%s</details>') % (
        CLS[k], ' done' if k == 'зроблено' else '', e(search),
        '<span class="qn">%d</span>' % num if num else '', e(t['ід']), e(t['назва']), chip(t['стан']),
        ' <span class="blk">чекає на інше завдання</span>' if blocked and k != 'зроблено' else '',
        ' <span class="who">%s</span>' % meta, ''.join(body))


CSS = r"""
/* Шар: одна колонка для телефона; на широкому екрані блоки — двома колонками. Палітра — продукт (звіт.css). */
:root{
  --bg:#F6F3EA; --surface:#FFFDFC; --sage:#EDF2E7; --text:#17231A; --muted:#617064; --border:#D8DDCE;
  --forest:#355A31; --bronze:#9C7628; --amber:#C08A22; --idle:#C9CFBF; --defer:#E4E1D6; --blue:#4E82AE;
  --font:"Segoe UI",system-ui,-apple-system,"Roboto",sans-serif;
  --mono:"Cascadia Mono",Consolas,"SF Mono",ui-monospace,monospace;
  --r:8px;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --bg:#121813; --surface:#1A221B; --sage:#202B21; --text:#E5E9DE; --muted:#9BA89C; --border:#323F33;
  --forest:#86B874; --bronze:#D2A85C; --amber:#E2B65A; --idle:#465146; --defer:#2C342C; --blue:#86AED3;
  color-scheme:dark}}
:root[data-theme="dark"]{
  --bg:#121813; --surface:#1A221B; --sage:#202B21; --text:#E5E9DE; --muted:#9BA89C; --border:#323F33;
  --forest:#86B874; --bronze:#D2A85C; --amber:#E2B65A; --idle:#465146; --defer:#2C342C; --blue:#86AED3;
  color-scheme:dark}
*{box-sizing:border-box}
body{background:var(--bg);color:var(--text);font:15px/1.45 var(--font);margin:0}
.wrap{max-width:1040px;margin:0 auto;padding-block:20px 48px;
  padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));
  display:flex;flex-direction:column;gap:28px}
h1,h2,h3{text-wrap:balance;margin:0;line-height:1.2}
h1{font-size:1.55rem;font-weight:650;letter-spacing:-.01em}
h2{font-size:1.1rem;font-weight:650;display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
h2 .n{font:500 .85rem var(--mono);color:var(--muted)}
.eyebrow{font-size:.72rem;text-transform:uppercase;letter-spacing:.09em;color:var(--muted);font-weight:600}
.sub{color:var(--muted);font-size:.9rem;margin:4px 0 0}
section{display:flex;flex-direction:column;gap:12px}
.num{font-family:var(--mono);font-variant-numeric:tabular-nums}
/* підсумок */
.summary{background:var(--surface);border:1px solid var(--border);border-radius:var(--r);padding:16px;display:flex;
  flex-direction:column;gap:14px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:12px}
.kpi{display:flex;flex-direction:column;gap:2px}
.kpi b{font:600 1.5rem/1.1 var(--mono);font-variant-numeric:tabular-nums}
.kpi span{font-size:.82rem;color:var(--muted)}
.bar{display:flex;height:10px;border-radius:5px;overflow:hidden;background:var(--idle);gap:2px}
.bar.big{height:16px;border-radius:6px}
.seg{display:block;min-width:3px}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:.84rem;color:var(--muted);margin:0;padding:0;list-style:none}
.legend li{display:flex;align-items:center;gap:6px}
.legend i{width:10px;height:10px;border-radius:3px;display:inline-block}
.c-зр{background:var(--forest)} .c-роб{background:var(--bronze)} .c-влс{background:var(--amber)}
.c-нп{background:var(--idle)}
.c-від{background:repeating-linear-gradient(135deg,var(--defer) 0 3px,var(--idle) 3px 5px)}
/* стан словом: кольорова крапка + слово, колір значення сам не несе */
.chip{display:inline-flex;align-items:center;gap:5px;font-size:.76rem;font-weight:600;white-space:nowrap;
  background:none!important;color:var(--text);padding:0}
.chip::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--idle)}
.chip.c-зр::before{background:var(--forest)} .chip.c-роб::before{background:var(--bronze)}
.chip.c-влс::before{background:var(--amber)}
.chip.c-від::before{background:repeating-linear-gradient(135deg,var(--defer) 0 2px,var(--muted) 2px 3px)}
/* завдання */
.list{display:flex;flex-direction:column;background:var(--surface);border:1px solid var(--border);
  border-radius:var(--r);overflow:hidden}
.task{border-top:1px solid var(--border)}
.task:first-child{border-top:0}
.task summary{list-style:none;cursor:pointer;display:grid;grid-template-columns:auto auto 1fr;gap:4px 10px;
  padding:10px 14px;align-items:baseline}
.task summary::-webkit-details-marker{display:none}
.task summary:hover{background:var(--sage)}
.task summary:focus-visible{outline:2px solid var(--bronze);outline-offset:-2px}
.qn{font:600 .8rem var(--mono);color:var(--muted);min-width:1.4em;text-align:right}
.task summary:not(:has(.qn)){grid-template-columns:auto 1fr}
.tid{font:600 .82rem var(--mono);color:var(--muted);white-space:nowrap}
.tname{min-width:0}
.tmeta{grid-column:-2/-1;display:flex;flex-wrap:wrap;gap:4px 12px;align-items:center;font-size:.8rem;color:var(--muted)}
.blk{color:var(--amber);font-weight:600}
.done .tname{color:var(--muted);text-decoration:line-through;text-decoration-color:var(--border)}
.task dl{margin:0;padding:2px 14px 14px;display:grid;grid-template-columns:minmax(90px,max-content) 1fr;
  gap:6px 14px;font-size:.88rem}
.task dt{color:var(--muted)}
.task dd{margin:0;min-width:0;overflow-wrap:anywhere}
.task dd.src{color:var(--muted);font-size:.82rem}
.dep{font:600 .8rem var(--mono);padding:1px 6px;border-radius:4px;border:1px solid var(--border);margin-right:4px;
  white-space:nowrap}
.dep.open{border-color:var(--amber)}
/* блоки */
.blocks{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,460px),1fr));gap:12px;align-items:start}
.block{background:var(--surface);border:1px solid var(--border);border-radius:var(--r)}
.block>summary{list-style:none;cursor:pointer;padding:14px;display:flex;flex-direction:column;gap:8px}
.block>summary::-webkit-details-marker{display:none}
.block>summary:focus-visible{outline:2px solid var(--bronze);outline-offset:-2px;border-radius:var(--r)}
.bh{display:flex;justify-content:space-between;gap:10px;align-items:baseline}
.bh h3{font-size:1rem;font-weight:650}
.bh h3 .bi{font:500 .85rem var(--mono);color:var(--muted);margin-right:6px}
.role{font-size:.7rem;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);white-space:nowrap}
.role.main{color:var(--forest);font-weight:700}
.bc{display:flex;flex-wrap:wrap;gap:2px 12px;font-size:.8rem;color:var(--muted)}
.bc b{color:var(--text);font-family:var(--mono);font-weight:600}
.bstate{font-size:.88rem;margin:0}
.more{font-size:.8rem;color:var(--bronze);font-weight:600}
.block[open] .more{display:none}
.block .list{border:0;border-top:1px solid var(--border);border-radius:0 0 var(--r) var(--r)}
.grp{padding:8px 14px 4px;font-size:.72rem;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);
  font-weight:600;background:var(--sage);border-top:1px solid var(--border)}
.grp:first-child{border-top:0}
/* рішення Власника */
.dec{padding:12px 14px;border-top:1px solid var(--border);display:flex;flex-direction:column;gap:4px}
.dec:first-child{border-top:0}
.dec q{quotes:none;font-weight:600}
.dec .rec{font-size:.86rem}
.dec .rec b{color:var(--forest)}
.dec .opt{font-size:.8rem;color:var(--muted)}
.decs>summary{cursor:pointer;color:var(--bronze);font-weight:600;font-size:.9rem;padding:4px 0}
.decs>summary:focus-visible{outline:2px solid var(--bronze);outline-offset:2px}
.decs[open]>summary{margin-bottom:10px}
.dgrp{display:flex;flex-direction:column;gap:6px;margin-bottom:14px}
/* пошук */
.find{display:flex;gap:8px;align-items:center}
.find input{flex:1;min-width:0;font:inherit;padding:9px 12px;border-radius:var(--r);border:1px solid var(--border);
  background:var(--surface);color:var(--text)}
.find input:focus-visible{outline:2px solid var(--bronze);outline-offset:1px}
#found:empty{display:none}
.note{font-size:.84rem;color:var(--muted);margin:0}
footer{font-size:.8rem;color:var(--muted)}
@media (max-width:520px){h1{font-size:1.3rem}.task summary{padding:10px 12px}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

JS = r"""
(function(){
  var inp=document.getElementById('q'), out=document.getElementById('found'), note=document.getElementById('fnote');
  var all=[].slice.call(document.querySelectorAll('.blocks .task'));
  function run(){
    var q=inp.value.trim().toLowerCase(); out.innerHTML='';
    if(q.length<2){note.textContent='';return}
    var hits=all.filter(function(t){return t.getAttribute('data-s').indexOf(q)>=0});
    note.textContent=hits.length?('Знайдено: '+hits.length+(hits.length>40?' (показано перші 40)':'')):'Нічого не знайдено.';
    hits.slice(0,40).forEach(function(t){var c=t.cloneNode(true);c.open=false;out.appendChild(c)});
  }
  inp.addEventListener('input',run);
})();
"""


def render(plan, fragment=False):
    tasks = plan['завдання']
    tmap = {t['ід']: t for t in tasks}
    blocks = plan['блоки']
    total = len(tasks)
    cnt = defaultdict(int)
    for t in tasks:
        cnt[skey(t['стан'])] += 1
    ses_total = sum(t['сесій'] for t in tasks)
    ses_done = sum(t['сесій'] for t in tasks if t['стан'] == 'зроблено')
    open_dec = [d for d in plan['рішення_власника'] if d['стан'] == 'відкрите']
    bname = {b['ід']: b['назва'] for b in blocks}

    H = []
    A = H.append
    if not fragment:
        A('<!doctype html><html lang="uk"><head><meta charset="utf-8">'
          '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">')
    A('<title>Карта плану FieldFactor</title>')
    A('<meta name="claude:viewport-fit-sides" content="cover">')
    A('<style>%s</style>' % CSS)
    if not fragment:
        A('</head><body>')
    A('<main class="wrap">')

    # шапка
    A('<header><div class="eyebrow">FieldFactor · план робіт за модулями</div>'
      '<h1>Карта плану</h1><p class="sub">%s · стан на %s</p></header>' % (
          e(plan['редакція_підпис'].split(' · ')[0]), date_ua(plan['оновлено'])))

    # підсумок
    A('<section class="summary" aria-label="Загалом">')
    A('<div class="kpis">'
      '<div class="kpi"><b>%d<small style="font-size:.9rem;color:var(--muted)"> / %d</small></b><span>завдань зроблено</span></div>'
      '<div class="kpi"><b>%d</b><span>у роботі зараз</span></div>'
      '<div class="kpi"><b>%d</b><span>питань чекають вашого слова</span></div>'
      '<div class="kpi"><b>%d<small style="font-size:.9rem;color:var(--muted)"> / %d</small></b><span>сесій пройдено</span></div>'
      '</div>' % (cnt['зроблено'], total, cnt['в роботі'], len(open_dec), ses_done, ses_total))
    A(bar(cnt, total, big=True))
    A('<ul class="legend">%s</ul>' % ''.join(
        '<li><i class="c-%s"></i>%s <span class="num">%d</span></li>' % (CLS[k], e(k), cnt[k]) for k in BAR_ORDER))
    A('</section>')

    # у роботі
    working = [t for t in tasks if t['стан'] == 'в роботі']
    A('<section><h2>Зараз у роботі <span class="n">%d</span></h2>' % len(working))
    A('<div class="list">%s</div></section>' % ''.join(task_html(t, tmap) for t in working))

    # черга
    queue = plan['черга']
    nxt = next((q for q in queue if tmap[q]['стан'] != 'зроблено'), None)
    qdone = sum(1 for q in queue if tmap[q]['стан'] == 'зроблено')
    A('<section><h2>Черга <span class="n">%d з %d зроблено</span></h2>' % (qdone, len(queue)))
    if nxt:
        A('<p class="note">Наступне: <b>%s</b> · %s</p>' % (e(nxt), e(tmap[nxt]['назва'])))
    A('<div class="list">%s</div></section>' % ''.join(
        task_html(tmap[q], tmap, why=plan['черга_причини'].get(q), num=i) for i, q in enumerate(queue, 1)))

    # чекає Власника
    owner_tasks = [t for t in tasks if t['стан'] == 'чекає Власника']
    A('<section><h2>Чекає вашого слова <span class="n">%d питань · %d завдань</span></h2>' % (
        len(open_dec), len(owner_tasks)))
    A('<p class="note">Питання йдуть порціями на тижневих сесіях; кожне можна відповісти з телефона одним словом. '
      'Рекомендація — першою.</p>')
    A('<details class="decs"><summary>Показати всі питання по блоках</summary>')
    for b in blocks:
        ds = [d for d in open_dec if d['блок'] == b['ід']]
        if not ds:
            continue
        A('<div class="dgrp"><div class="eyebrow">%s · %s</div><div class="list">' % (e(b['ід']), e(b['назва'])))
        for d in ds:
            A('<div class="dec"><q>%s</q><span class="rec">Рекомендація: <b>%s</b></span>'
              '<span class="opt">Варіанти: %s%s</span></div>' % (
                  e(d['питання']), e(d['рекомендація']), e(' · '.join(d['варіанти'])),
                  (' · відкриває %s' % e(d['задача'])) if d['задача'] else ''))
        A('</div></div>')
    A('</details></section>')

    # блоки
    A('<section><h2>Блоки програми <span class="n">%d · у порядку меню</span></h2>' % len(blocks))
    A('<div class="find"><input id="q" type="search" placeholder="Пошук завдання: номер або слово" '
      'aria-label="Пошук завдання" autocomplete="off"></div><p class="note" id="fnote"></p>'
      '<div class="list" id="found"></div>')
    A('<div class="blocks">')
    for b in blocks:
        bt = [t for t in tasks if t['блок'] == b['ід']]
        bc = defaultdict(int)
        for t in bt:
            bc[skey(t['стан'])] += 1
        A('<details class="block"><summary>')
        A('<div class="bh"><h3><span class="bi">%s</span>%s</h3><span class="role%s">%s</span></div>' % (
            e(b['ід']), e(b['назва']), ' main' if b['головний'] else '', 'головний' if b['головний'] else 'допоміжний'))
        A(bar(bc, len(bt)))
        A('<div class="bc">%s</div>' % ' '.join(
            '<span><b>%d</b> %s</span>' % (bc[k], e(k)) for k in BAR_ORDER if bc[k]))
        A('<p class="bstate">%s</p><span class="more">Завдань: %d · розгорнути</span>' % (e(b['стан']), len(bt)))
        A('</summary><div class="list">')
        for k, _ in STATES:
            g = [t for t in bt if skey(t['стан']) == k]
            if g:
                A('<div class="grp">%s · %d</div>' % (e(k), len(g)))
                A(''.join(task_html(t, tmap) for t in g))
        A('</div></details>')
    A('</div></section>')

    A('<footer>Карту зібрано з плану за модулями (%s). Вона оновлюється разом із планом після кожного кроку; '
      'даних господарств тут немає.</footer>' % e(plan['редакція_підпис']))
    A('</main><script>%s</script>' % JS)
    if not fragment:
        A('</body></html>')
    return '\n'.join(H) + '\n'


def write(plan, path, fragment=False):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(render(plan, fragment))


if __name__ == '__main__':
    with open(os.path.join(OUT_DIR, 'план.json'), encoding='utf-8') as f:
        plan = json.load(f)
    if len(sys.argv) == 3 and sys.argv[1] == '--фрагмент':
        write(plan, sys.argv[2], fragment=True)
    else:
        write(plan, os.path.join(OUT_DIR, 'карта.html'))
