'use strict';
/* Новий 03: один польовий маршрут. Вхідні дані — наявний екран 04 і
   окремий /api/звіт-профіль; старі екрани не перераховуються. */
window.Фактор03 = (() => {
  const params = new URLSearchParams(location.search);
  const fieldListStorageKey = 'fieldfactor-screen03-fields-collapsed';
  let fieldListInitiallyCollapsed = false;
  try { fieldListInitiallyCollapsed = sessionStorage.getItem(fieldListStorageKey) === '1'; }
  catch (_) { /* Private browsing or disabled storage must not break field navigation. */ }
  const state = {
    // Без параметра URL поле обирається з поточного зрізу в render().
    // Жоден конкретний код поля не має бути зашитий у фронтенд.
    field: params.get('поле') || null, tab: 'nature', factorTab: 'weather', factorSeason: null, factorCrop: null,
    type: 'all', query: '', soil: false, operations: false,
    reading: false, handoff: false, reserveProfileHeight: 0,
    decisionGroup: 'nutrition', decisionChild: null, decisionAction: null, fieldListCollapsed: fieldListInitiallyCollapsed,
    screen03: {fieldId: null, status: 'idle', payload: null, reason: '', requestId: 0}, screen03Season: null, screen03Crop: null,
    eventSelectionMode: params.has('подія') ? 'EXPLICIT_EVENT' : 'AUTO_LATEST_TERMINAL', selectedEventId: params.get('подія'), petalViewMode: 'SEASON',
    seasonAlignment: 'unresolved', fieldRequestProblem: null,
    assessmentRevision: null, assessmentField: null, assessmentHistory: null,
    bound: false,
  };
  let source = null;
  const screen03Cache = new Map();
  const types = {СВ:'Стабільно високі', ВН:'Високі нестабільні', СН:'Стабільно низькі', НН:'Низькі нестабільні'};
  const axisNames = {
    water:'Вода', physics:'Фізика', relief:'Рельєф', acidity:'Кислотність',
    limiting_elements:'Елементи', organic_matter:'Органіка', zone_uniformity:'Однорідність',
    rotation:'Сівозміна', nutrition:'Живлення', protection:'Захист',
    tillage:'Обробіток', sowing:'Сівба',
  };
  // Screen 03 decision map is a catalogue, not an attribution of the field gap.
  // A child may show only a supported conditional response and gross pre-planning value; net economics stays in planning.
  const decisionGroups = [
    {key:'hybrid',label:'Гібрид / сорт і норма висіву',domains:['weather','technology','soil'],axes:['rotation'],children:['Гібрид / сорт','Норма висіву']},
    {key:'sowing',label:'Сівба та строки',domains:['weather','technology'],axes:['sowing'],children:['Строк сівби','Глибина й рівномірність','Погодне вікно сівби']},
    {key:'nutrition',label:'Система живлення',domains:['technology','soil'],axes:['nutrition','limiting_elements'],children:['Азот N','Фосфор P','Калій K','Магній Mg','Сірка S']},
    {key:'rotation',label:'Ротація та вибір культури',domains:['technology','soil'],axes:['rotation'],children:['Черговість культур','Попередник','Вибір культури на поле']},
    {key:'protection',label:'Система захисту',domains:['technology','soil'],axes:['protection'],children:['Антирезистентна стратегія','Гербіцидна програма','Фунгіцидна програма','Інсектицидна програма']},
    {key:'tillage',label:'Обробіток і трафік',domains:['weather','technology','soil'],axes:['tillage','physics'],children:['Система обробітку','Контроль трафіку','Локальне розущільнення']},
    {key:'liming',label:'Вапнування',domains:['technology','soil'],axes:['acidity'],children:['Корекція pH за аналізом']},
    {key:'water',label:'Водний режим',domains:['weather','technology','soil'],axes:['water'],children:['Збереження вологи','Водовідведення','Покривні культури']},
    {key:'precision',label:'Точне управління',domains:['technology','soil'],axes:['zone_uniformity'],children:['Зональний відбір проб','Диференційоване внесення','Моніторинг зон']},
  ];
  // These are existing MODEL PLANES, not a causal allocation to an action.
  // Shared planes may appear at more than one decision node and must never be summed.
  const decisionPlane = {
    hybrid:'культура_сівозміна', rotation:'культура_сівозміна',
    nutrition:'живлення', liming:'ґрунтове_середовище',
    water:'сезонне_вікно', sowing:'сезонне_вікно',
  };
  const esc = v => String(v == null ? '' : v).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const num = (v, digits=0) => Number.isFinite(Number(v)) ? Number(v).toLocaleString('uk-UA', {minimumFractionDigits:digits,maximumFractionDigits:digits}) : '—';
  const fieldWord = n => n%100>=11 && n%100<=14 ? 'полів' : n%10===1 ? 'поле' : n%10>=2 && n%10<=4 ? 'поля' : 'полів';
  const numeric = v => v !== null && v !== undefined && Number.isFinite(Number(v));
  const field = () => (source?.поля || []).find(x => x.id === state.field);
  const profile = () => Ф04.профілі[state.field] || null;
  const typeLabel = k => types[k] || 'Тип ще не визначено';
  const tag = (label, cls='') => `<span class="е03-tag ${cls}">${esc(label)}</span>`;
  const mini = (title, value, foot='', cls='') => `<div class="е03-fact ${cls}"><span>${esc(title)}</span><strong>${esc(value)}</strong><small>${esc(foot)}</small></div>`;
  const coverage = f => f?.доступність_03 || {};
  const allFields = () => source?.поля || [];
  function resolveFieldReference(reference, fields) {
    const exact=fields.find(f=>f.id===reference);
    if(exact)return {state:'RESOLVED',id:exact.id};
    // Display numbers retain leading zeros; duplicate labels need a canonical ID.
    const matches=fields.filter(f=>String(f.н)===reference);
    return matches.length===1 ? {state:'RESOLVED',id:matches[0].id}
      : {state:matches.length?'AMBIGUOUS':'NOT_FOUND',reference};
  }
  function resetFieldContext(id) {
    state.field=id;state.factorSeason=null;state.factorCrop=null;state.screen03Season=null;state.screen03Crop=null;state.seasonAlignment='unresolved';state.decisionChild=null;state.decisionAction=null;state.handoff=false;
    state.eventSelectionMode='AUTO_LATEST_TERMINAL';state.selectedEventId=null;state.petalViewMode='SEASON';
    state.fieldRequestProblem=null;
    state.assessmentRevision=null;state.assessmentField=null;state.assessmentHistory=null;
  }
  // Вхід детального пілота затвердив Owner: історія врожайності,
  // лабораторний ґрунт плюс хоча б один документований операційний запис.
  // Це не «повний журнал».
  function pilotEligible(f) {
    const c=coverage(f);
    return Boolean(c.врожайність_є && c.ґрунт && c.операційна_історія_є);
  }
  function pilotFields() { return (source?.поля || []).filter(pilotEligible); }
  function historyFields() { return allFields().filter(f => coverage(f).врожайність_є); }
  function profileLevel(f) {
    const c=coverage(f);
    if(pilotEligible(f)) return {key:'deep',label:'Поглиблений профіль'};
    if(f.тип) return {key:'history',label:'Історичний профіль'};
    if(c.врожайність_є) return {key:'partial',label:'Часткова історія'};
    return {key:'card',label:'Картка даних'};
  }

  // Номер у базі («поле №67 бази» з документів) — сервер віддає таблицю
  // «код поля → номер»; «67» або «№67» знаходить саме це поле першим.
  // Запит ледачий: лише коли список полів малюється або в пошук щось
  // ввели — завантаження екрана не чекає на нього й не змінює порядку запитів.
  let baseNumbers={},baseNumbersAsked=false;
  function ensureBaseNumbers(){
    if(baseNumbersAsked||typeof fetch!=='function')return;
    baseNumbersAsked=true;
    const г=new URLSearchParams(location.search).get('господарство');
    fetch('/api/номери-полів'+(г?'?господарство='+encodeURIComponent(г):'')).then(r=>r.json()).then(d=>{
      baseNumbers=d?.номери||{};
      if(typeof refreshRows==='function')refreshRows(false);
    }).catch(()=>{});
  }
  function baseQuery(){const m=String(state.query||'').trim().match(/^(?:№|#)?\s*(\d+)$/);return m?Number(m[1]):null;}
  function fieldMatches(f){
    if(!state.query)return true;
    if(baseQuery()!==null&&baseNumbers[f.id]===baseQuery())return true;
    return `${f.н} ${f.масив} ${f.id}`.toLocaleLowerCase('uk').includes(state.query.toLocaleLowerCase('uk'));
  }
  function sortedFields() {
    if(state.query)ensureBaseNumbers();
    const rows=allFields().filter(f => (state.type === 'all' || f.тип === state.type) &&
      fieldMatches(f) &&
      (!(state.soil || state.operations) ||
        (state.soil && coverage(f).ґрунт) ||
        (state.operations && coverage(f).операційні_блоки_всі_сезони)));
    // Порядок визначений зрізом, не вибором. Клік не пересуває рядок.
    // Виняток — точний збіг номера в базі: він стоїть першим.
    const q=baseQuery();
    if(q!==null){const i=rows.findIndex(f=>baseNumbers[f.id]===q);if(i>0)rows.unshift(rows.splice(i,1)[0]);}
    return rows;
  }
  function rowMarkup(f) {
    const pf=Ф04.профілі[f.id];
    const ph=pf?.паспорт?.pH;
    const water=Array.isArray(f.о)?f.о[0]:null;
    const waterStatus=Array.isArray(f.с)?f.с[0]:null;
    const waterRank=farmAxis('water',water);
    const weather=numeric(waterRank.rank)?`<span class="е03-signal"><i class="е03-dot ${waterRank.rank<4?'red':waterRank.rank<6?'amber':'green'}"></i>Вода ${num(waterRank.rank,1)} / 10</span><small>Внутрішній ранг · ${waterRank.count} полів · ${waterStatus==='в'?'вимір':waterStatus==='м'?'модель':'правило'}</small>`
      : `<span class="е03-missing">Не оцінено</span><small>Немає польової осі води</small>`;
    const tech=(f.напрямки || []).filter(x => ['nutrition','rotation','protection','tillage','sowing'].includes(x.ключ) &&
      (x.клас === 'діяти' || x.клас === 'планувати')).sort((a,b)=>(Number(b.довіра?.includes('виміряно'))-Number(a.довіра?.includes('виміряно'))) ||
      (Number(b.доказ||0)-Number(a.доказ||0)))[0];
    const c=coverage(f);
    const soil= numeric(ph) ? `<span class="е03-signal"><i class="е03-dot ${pf?.паспорт?.кисле===true?'red':'green'}"></i>pH H₂O ${num(ph,2)}</span><small>Лабораторний вимір · клас із джерела</small>`
      : c.ґрунт ? `<span class="е03-signal"><i class="е03-dot green"></i>Є аналіз ґрунту</span><small>Відкрити поле для показників</small>`
      : `<span class="е03-missing">Аналізу немає</span><small>Стан не встановлено</small>`;
    const level=profileLevel(f);
    const badges=`<em class="level ${level.key}" title="${esc(level.label)}">${esc(level.label)}</em>${c.ґрунт?'<em title="Є лабораторна проба ґрунту">Ґрунт</em>':''}${c.операційна_історія_є?'<em title="Є щонайменше один документований операційний запис; це не повний журнал">Опер. історія</em>':''}${c.операційні_блоки_всі_сезони?'<em title="Основні блоки практики є в кожному завершеному сезоні; це не доказ повного поопераційного журналу">Блоки щосезону</em>':''}`;
    return `<tr data-f03-row="${esc(f.id)}" ${f.id===state.field?'aria-selected="true"':''}>
      <td><button class="е03-row" data-f03-field="${esc(f.id)}" aria-current="${f.id===state.field?'true':'false'}"><strong>${esc(f.н)} · ${num(f.га,1)} га</strong><small>${baseNumbers[f.id]?`№${esc(baseNumbers[f.id])} у базі · `:''}${esc(typeLabel(f.тип))} · ${esc(f.масив || '')}</small><span class="е03-row-badges">${badges}</span></button></td>
      <td>${weather}</td>
      <td>${tech ? `<span class="е03-signal"><i class="е03-dot amber"></i>${esc(tech.назва)}</span><small>${esc(tech.клас)} · ${esc(tech.довіра || 'сигнал')}</small>` : `<span class="е03-missing">Не встановлено</span><small>Потрібен журнал / перевірка</small>`}</td>
      <td>${soil}</td><td><button class="е03-link" data-f03-field="${esc(f.id)}">${f.id===state.field?'Вибрано ↓':'Профіль →'}</button></td></tr>`;
  }
  function rows() {
    const all=sortedFields();
    const pilot=pilotFields();
    const history=historyFields();
    return `<div class="е03-table-scroll"><table class="е03-matrix"><thead><tr><th>Поле / тип</th><th>Погода</th><th>Технологія</th><th>Ґрунт</th><th>Далі</th></tr></thead>
      <tbody>${all.map(rowMarkup).join('') || '<tr><td colspan="5">Поля за таким відбором немає</td></tr>'}</tbody></table></div>
      <div class="е03-table-foot"><span>Показано ${all.length} із ${allFields().length} полів продукту · ${history.length} з історією · ${pilot.length} поглиблених</span><span>Сигнали ≠ доведені причини. Вибір поля не змінює позицію екрана.</span></div>`;
  }
  // The toggle stays in the field header even when the whole field-list rail is hidden.
  // A button inside the hidden rail alone cannot restore it.
  function fieldListToggleMarkup(placement) {
    const expanded = !state.fieldListCollapsed;
    const label = expanded ? 'Сховати поля' : 'Показати поля';
    const css = placement === 'field' ? 'е03-field-list-toggle' : 'е03-quiet';
    const controls = placement === 'new' ? 'е03-new-field-list' : 'е03-field-list';
    if(placement==='new'&&!expanded)return `<button type="button" class="${css}" data-f03-list-toggle="1" aria-controls="${controls}" aria-expanded="false" aria-label="${label}" title="${label}">☰</button>`;
    return `<button type="button" class="${css}" data-f03-list-toggle="1" aria-controls="${controls}" aria-expanded="${expanded}" title="${label}">${expanded?'◀ ':'☰ '}${label}</button>`;
  }
  function matrix() {
    const fields=allFields();
    const history=historyFields();
    const pilot=pilotFields();
    const gate=source?.вхід_03 || {};
    const soilCount=fields.filter(f=>coverage(f).ґрунт).length;
    const operationCount=fields.filter(f=>coverage(f).операційні_блоки_всі_сезони).length;
    return `<section id="е03-field-list" class="е03-panel е03-matrix-panel ${state.fieldListCollapsed?'is-collapsed':''}"><div class="е03-panel-head"><div><h2>Що може обмежувати поля</h2><p>Тип поля — відправна точка. Сигнал — привід перевірити конкретне обмеження.</p></div><div class="е03-panel-actions">${fieldListToggleMarkup('list')}<button class="е03-quiet" data-f03-reading="1" aria-expanded="${state.reading}">Як читати</button></div></div>
      <div class="е03-list-content"><div class="е03-tools"><div class="е03-filters"><select data-f03-type aria-label="Тип полів"><option value="all">Усі типи полів</option>${Object.entries(types).map(([k,v])=>`<option value="${k}" ${state.type===k?'selected':''}>${esc(v)}</option>`).join('')}</select><input data-f03-query aria-label="Знайти поле" placeholder="Номер, № у базі або масив" value="${esc(state.query)}"></div><span>${fields.length} ${fieldWord(fields.length)} у продукті · ${history.length} з історією · ${pilot.length} поглиблених</span></div>
      <div class="е03-data-filters" role="group" aria-label="Уточнити дані в усіх полях"><span>Уточнити вибір:</span><button data-f03-soil="1" aria-pressed="${state.soil}">Лабораторний ґрунт <b>${soilCount}</b></button><button data-f03-operations="1" aria-pressed="${state.operations}">Основні блоки щосезону <b>${operationCount}</b></button><small>Усі поля лишаються видимими. Поглиблений профіль потребує історії врожайності + ґрунту + часткової операційної історії; увімкнені обидва фільтри працюють як АБО.</small></div>
      <div id="е03-rows">${rows()}</div>
      <div class="е03-legend"><span><i class="е03-dot red"></i>Сильний сигнал</span><span><i class="е03-dot amber"></i>Перевірити практику</span><span><i class="е03-dot grey"></i>Даних бракує</span></div>
      ${state.reading?`<div class="е03-reading"><div><b>Три рівні</b>Усі ${fields.length} ${fieldWord(fields.length)} лишаються в продукті. Історичний профіль потребує достатньої завершеної врожайності; поглиблений — також ґрунту й практики.</div><div><b>Поглиблення</b>${pilot.length} ${fieldWord(pilot.length)} мають лабораторний ґрунт і хоча б один документований операційний запис. Вужчий фільтр вимагає чотири блоки в кожному завершеному сезоні; це все одно не повний журнал.</div><div><b>Доказовість</b>Модель, правило й вимір — різні рівні. Сигнал не дорівнює причині недобору.</div></div>`:''}</div></section>`;
  }

  function farmAxis(key, selected=null) {
    const index=(source?.осі||[]).findIndex(a=>a.ключ===key);
    if(index<0)return {rank:null,count:0};
    const scores=(source?.поля||[]).map(f=>f.о?.[index]).filter(numeric).map(Number).sort((a,b)=>a-b);
    if(!numeric(selected) || !scores.length)return {rank:null,count:scores.length};
    const value=Number(selected),below=scores.filter(x=>x<value).length,equal=scores.filter(x=>x===value).length;
    // Midrank for ties: identical values occupy the same position; all-tied = 5.
    return {rank:10*(below+equal/2)/scores.length,count:scores.length};
  }
  function radar(axes, title) {
    const ranks=axes.map(a=>farmAxis(a.ключ,a.оцінка));
    const valid=ranks.filter(a=>numeric(a.rank));
    if (!valid.length) return `<div class="е03-empty">Профіль не домальовуємо нулями: даних бракує.</div>`;
    const cx=190,cy=156,r=106,n=axes.length;
    const point=(i,radius)=>[cx+Math.sin(i*2*Math.PI/n)*radius,cy-Math.cos(i*2*Math.PI/n)*radius];
    const rings=[2,4,6,8,10].map(v=>`<polygon points="${axes.map((_,i)=>point(i,r*v/10).join(',')).join(' ')}" fill="none" stroke="#dce6d7"/>`).join('');
    const spokes=axes.map((_,i)=>{const q=point(i,r);return `<line x1="${cx}" y1="${cy}" x2="${q[0]}" y2="${q[1]}" stroke="#e2e9dd"/>`}).join('');
    const reference=`<polygon points="${axes.map((_,i)=>point(i,r/2).join(',')).join(' ')}" fill="none" stroke="#b59861" stroke-width="2" stroke-dasharray="5 5"/>`;
    const polygon=ranks.every(a=>numeric(a.rank))?`<polygon points="${ranks.map((a,i)=>point(i,r*a.rank/10).join(',')).join(' ')}" fill="#6c98553d" stroke="#4d7b3b" stroke-width="2.5"/>`:'';
    const dots=axes.map((a,i)=>{if(!numeric(ranks[i].rank))return '';const p=point(i,r*ranks[i].rank/10);return `<circle cx="${p[0]}" cy="${p[1]}" r="4" fill="#4d7b3b"><title>${esc(axisNames[a.ключ]||a.ключ)}: внутрішній ранг ${num(ranks[i].rank,1)} / 10 серед ${ranks[i].count} полів · ${esc(a.стан)}</title></circle>`}).join('');
    const labels=axes.map((a,i)=>{const q=point(i,r+28);return `<text x="${q[0]}" y="${q[1]}" text-anchor="middle">${esc(axisNames[a.ключ]||a.ключ)}</text>`}).join('');
    return `<svg viewBox="0 0 380 320" role="img" aria-label="${esc(title)}: ${valid.length} оцінених осей із ${n}; суцільна лінія — внутрішній ранг поля, пунктир — середина господарства">${rings}${spokes}${reference}${polygon}${dots}${labels}</svg>`;
  }
  function outline(p) {
    const raw=p.контур||[];
    const coords=(Array.isArray(raw[0]?.[0]) ? raw[0] : raw)
      .filter(x=>Array.isArray(x)&&x.length>=2);
    if(coords.length<3)return `<span>Контур не передано</span>`;
    return `<svg viewBox="0 0 100 100" role="img" aria-label="Контур поля"><polygon points="${coords.map(q=>`${num(Number(q[0])*96+2,2).replace(',','.')},${num(Number(q[1])*96+2,2).replace(',','.')}`).join(' ')}" fill="#dbe8d1" stroke="#648448" stroke-width="1.3"/></svg>`;
  }
  function soilFactsMarkup(p) {
    const soil=p?.ґрунт_факти||{};
    const facts=Array.isArray(soil.показники)?soil.показники:[];
    // Виміряний протокол і показаний показник — різні стани. Протокол, з
    // якого цей зріз не прочитав жодного підтриманого показника, НЕ стає
    // «протокол не передано».
    const measured=soil.стан?soil.стан!=='ВИМІР_НЕ_ПЕРЕДАНО':Boolean(soil.є_лабораторні);
    const shown=soil.стан?soil.стан==='ВИМІР_І_ПОКАЗНИКИ':Boolean(facts.length);
    if(!measured) {
      return `<section class="е03-soil-facts empty" data-screen03-soil-facts="missing"><div><h4>Фактичний ґрунтовий зріз</h4><p>Лабораторний протокол не передано</p></div><small>Модельовані або непередані дані не показуємо як вимір.</small></section>`;
    }
    const value=f=>{
      const low=num(f.мін,2), high=num(f.макс,2), unit=f.одиниця?` ${esc(f.одиниця)}`:'';
      return Number(f.мін)===Number(f.макс)?`${low}${unit}`:`${low}–${high}${unit}`;
    };
    const dates=(soil.дати_відбору||[]).join(' · ');
    const textures=(soil.текстури||[]).join(' · ');
    const p_=soil.фосфор;
    const pMethods=Array.isArray(p_?.методи)?p_.методи.filter(Boolean):[];
    const phosphorus=p_
      ? `<p><b>Метод фосфору:</b> ${pMethods.length?esc(pMethods.join(' · ')):'не передано'}${Number(p_.зон_переведено)>0?` · <b>за шкалою Olsen:</b> ${num(p_.зон_переведено)} з ${num(p_.зон_з_вимірами)} зон`:''}</p>${p_.примітка?`<p>${esc(p_.примітка)}</p>`:''}`
      : '<p><b>Метод фосфору:</b> не передано</p>';
    const head=`<div class="е03-soil-facts-head"><div><h4>Фактичний ґрунтовий зріз</h4><p>Лабораторні виміри за зонами: ${num(soil.зон_з_вимірами)} з ${num(soil.зон_усього)} зон</p></div>${tag(shown?'Виміряно':'Показників немає')}</div>`;
    const details=`<details class="е03-soil-facts-details"><summary>Деталі вимірювання</summary>${dates?`<p><b>Дата протоколу:</b> ${esc(dates)}</p>`:'<p><b>Дата протоколу:</b> не передано</p>'}${textures?`<p><b>Текстура:</b> ${esc(textures)}</p>`:'<p><b>Текстура:</b> не передано</p>'}${phosphorus}<p>${esc(soil.обмеження||'')}</p></details>`;
    if(!shown) {
      return `<section class="е03-soil-facts empty" data-screen03-soil-facts="measured-no-indicators">${head}<p>Зональний лабораторний протокол є, але підтримувані показники для цього зрізу не передані / не прочитані.</p>${details}</section>`;
    }
    return `<section class="е03-soil-facts" data-screen03-soil-facts="measured">${head}<div class="е03-soil-fact-grid">${facts.map(f=>`<div><span>${esc(f.назва)}</span><strong>${value(f)}</strong><small>діапазон ${num(f.зон)} зон</small></div>`).join('')}</div>${details}</section>`;
  }
  // Досяжний еталон сезону. МІНІМАЛЬНА нейтральна подача: згорнутий блок у
  // наявній картці «Результат і практика». Композиція вкладки не змінюється —
  // це шов даних, а не нова верстка. Числа беруться ТІЛЬКИ з рушія еталона
  // (`app/core/еталон`); другого розрахунку у фронтенді немає.
  //
  // R1. Слабке число не має права виглядати так само авторитетно, як сильне.
  // Тому стан вжитку стоїть у рядку словом, діагностичні рядки приглушені, а
  // оскаржений спостереженим результатом еталон несе власну позначку.
  const refState = {
    REFERENCE_ESTABLISHED: {слово:'еталон встановлено', клас:'ok'},
    REFERENCE_DIAGNOSTIC_ONLY: {слово:'лише діагностика', клас:'diag'},
    REFERENCE_NOT_ESTABLISHED: {слово:'еталон не встановлено', клас:'none'},
  };
  // R4. Робоча планка — це ПОКАЗАНИЙ верх порівнянних полів того самого
  // сезону, а не рівень розподілу. Під числом стоїть діапазон законних
  // способів узяти той самий верх; недобір, який цього діапазону не
  // витримує, до грошей не йде. `q` живе в доказах, не тут.
  const robustState = {
    ROBUST_SHORTFALL_ESTABLISHED: {слово:'недобір робастний', клас:'ok'},
    SHORTFALL_NOT_ROBUST: {слово:'недобір не робастний', клас:'diag'},
    NO_CENTRAL_SHORTFALL: {слово:'недобору немає', клас:'none'},
    NO_CANONICAL_REFERENCE: {слово:'без канонічного еталона', клас:'none'},
  };
  const basisWord = {
    EMPIRICAL_LOCAL_PEER_FRONTIER: 'показаний верх порівнянних полів',
    Q_CONDITIONAL_FRONTIER_FALLBACK: 'умовний рівень (запасний шлях)',
    NO_REFERENCE_BASIS: 'основи немає',
  };
  // R6. Локальний рівень цього сезону буває двох сил. Слабший не зникає й
  // не підміняється числом з іншого року — він називається вголос.
  const evidenceWord = {
    QUALIFIED_SAME_SEASON_EMPIRICAL:
      {слово:'локальний рівень сезону · доказово кваліфікований', клас:'ok'},
    DIAGNOSTIC_SAME_SEASON_EMPIRICAL:
      {слово:'локальний рівень сезону · діагностичний, слабший доказ',
       клас:'diag'},
  };
  const comparabilityWord = {
    PHYSICALLY_SUPPORTED: {слово:'порівняння фізично підтримане', клас:'ok'},
    BEHAVIOURALLY_SUPPORTED: {слово:'порівняння поведінкове', клас:'diag'},
    WEAK_CONTEXT_ONLY: {слово:'лише слабкий контекст', клас:'none'},
  };
  function referenceMarkup(f) {
    const src=f?.еталон;
    if(!src)return '';
    const rows=Array.isArray(src.seasons)?src.seasons:[];
    if(!rows.length)return '';
    const t=v=>numeric(v)?num(v,2):'—';
    const signed=v=>numeric(v)?`${Number(v)>0?'+':''}${num(v,2)}`:'—';
    const стан=r=>refState[r.reference_status]||{слово:esc(r.reference_status),клас:'none'};
    const гроші=r=>r.shortfall_money_ready?'так':'ні';
    const група=r=>{const g=r.demonstrated_peer_upper_group_t_ha||{};
      return numeric(g.top3_center_t_ha)
        ?`<small>показали ${esc(r.qualifying_peer_fields)} полів · верх ${num(g.top3_center_t_ha,2)} · без найвищого ${numeric(g.leave_max_top3_center_t_ha)?num(g.leave_max_top3_center_t_ha,2):'—'}</small>`
        :`<small>${esc(basisWord[r.reference_basis]||'основа невідома')}</small>`;};
    const оскаржено=r=>r.reference_fit_state==='REFERENCE_CHALLENGED_BY_OBSERVED_RESULT';
    // Діапазон — це НЕ довірчий інтервал. Це розмах еталона по всіх рівнях
    // `q`, які витримали позазгорткову перевірку, і він підписується словами.
    const вилка=(lo,hi)=>numeric(lo)&&numeric(hi)&&Number(hi)-Number(lo)>0.004
      ?`<small>${num(lo,2)}…${num(hi,2)}</small>`:'';
    const робаст=r=>(r.robust_shortfall_state==='ROBUST_SHORTFALL_ESTABLISHED'||r.robust_shortfall_state==='SHORTFALL_NOT_ROBUST')?robustState[r.robust_shortfall_state]:null;
    const причини=r=>Array.isArray(r.money_ineligible_reasons)?r.money_ineligible_reasons.join(' · '):'';
    const body=rows.map(r=>{const с=стан(r);const рб=робаст(r);const кп=comparabilityWord[r.comparability_class]||null;const лк=evidenceWord[r.local_empirical_evidence_state]||null;return `<tr data-season="${esc(r.season)}" data-status="${esc(r.reference_status)}" data-robust="${esc(r.robust_shortfall_state||'')}" class="е03-ref-${с.клас}"><td>${esc(r.season)}</td><td>${esc(r.crop)}</td><td>${t(r.actual_t_ha)}</td><td>${t(r.reference_central_t_ha??r.reference_t_ha)}${вилка(r.empirical_reference_low_t_ha,r.empirical_reference_high_t_ha)}${група(r)}</td><td>${signed(r.signed_deviation_t_ha)}</td><td>${t(r.physical_shortfall_central_t_ha??r.shortfall_t_ha)}${numeric(r.physical_shortfall_central_t_ha)&&Number(r.physical_shortfall_central_t_ha)>0?вилка(r.physical_shortfall_low_t_ha,r.physical_shortfall_high_t_ha):''}</td><td>${t(r.outperformance_t_ha)}</td><td>${esc(с.слово)}${оскаржено(r)?' <em title="фактичний результат вийшов за смугу стійкості еталона">оскаржено</em>':''}${рб?`<small class="е03-ref-${рб.клас}">${esc(рб.слово)}</small>`:''}${кп?`<small class="е03-ref-${кп.клас}">${esc(кп.слово)}</small>`:''}${лк?`<small class="е03-ref-${лк.клас}">${esc(лк.слово)}</small>`:''}</td><td>${esc(r.support_confidence||'—')}</td><td${причини(r)?` title="${esc(причини(r))}"`:''}>${esc(гроші(r))}</td></tr>`;}).join('');
    const ver=rows.find(r=>r.reference_method_version)||{};
    // R2. Рівень верху `q` калібрується на зерні «господарство × культура»,
    // тому він належить рядку профілю, а не глобальній константі.
    const q=rows.find(r=>numeric(r.upper_level_q))?.upper_level_q;
    const multi=src.multi_season||{};
    const канон=rows.filter(r=>r.reference_status==='REFERENCE_ESTABLISHED').length;
    const діагн=rows.filter(r=>r.reference_status==='REFERENCE_DIAGNOSTIC_ONLY').length;
    const готові=rows.filter(r=>r.shortfall_money_ready).length;
    const робастних=rows.filter(r=>r.robust_shortfall_state==='ROBUST_SHORTFALL_ESTABLISHED').length;
    const емпіричних=rows.filter(r=>r.reference_basis==='EMPIRICAL_LOCAL_PEER_FRONTIER').length;
    const запасних=rows.filter(r=>r.reference_basis==='Q_CONDITIONAL_FRONTIER_FALLBACK').length;
    const кваліфікованих=rows.filter(r=>r.local_empirical_evidence_state==='QUALIFIED_SAME_SEASON_EMPIRICAL').length;
    const діагностичнихЛок=rows.filter(r=>r.diagnostic_same_season_empirical).length;
    const перегляд=rows.filter(r=>r.extreme_gap_review_required).length;
    const оскарженоQ=rows.filter(r=>(r.q_challenger||{}).state==='Q_CHALLENGES_EMPIRICAL_FRONTIER').length;
    const безДемонстрації=rows.filter(r=>(r.cross_season_local_demonstration||{}).state==='CROSS_SEASON_LOCAL_DEMONSTRATION_NOT_ESTABLISHED').length;
    return `<details class="е03-source" data-screen03-reference="present"><summary>Досяжний еталон сезону · факт і знакове відхилення</summary>
      <p class="е03-ref-head"><b>${канон}</b> канонічних · <b>${діагн}</b> лише діагностика · <b>${робастних}</b> із робастним недобором · <b>${готові}</b> придатних до грошового шару з ${rows.length} сезонів. Робоча планка взята з показаного верху порівнянних полів у <b>${емпіричних}</b> сезонах${запасних?`, з умовного рівня — у ${запасних}`:''}. Із них доказово кваліфікованих <b>${кваліфікованих}</b>, діагностичних <b>${діагностичнихЛок}</b>.</p>
      <table class="е03-reference"><thead><tr><th>Сезон</th><th>Культура</th><th>Факт т/га</th><th>Робоча планка т/га</th><th>± т/га</th><th>Недобір т/га</th><th>Перевищення т/га</th><th>Стан</th><th>Опора</th><th>До грошей</th></tr></thead><tbody>${body}</tbody></table>
      <p>Робоча планка — це рівень, який порівнянні частини цього самого господарства вже ПОКАЗАЛИ на цій культурі у фактичних умовах саме цього завершеного сезону. Вона береться як медіана трьох найвищих придатних полів, а не як один найкращий результат. Цільове поле повністю виключене з власного порівняння, і в цільовому сезоні жоден урожай не визначає, з ким поле порівнюють. Це не прогноз і не гроші: грошей цей блок не рахує.</p>
      <p><b>Локальний рівень сезону.</b> Коли порівнянних полів із доведеною схожістю менше трьох, система НЕ підміняє цей сезон числом з іншого року. Вона бере те, що ця культура показала в цьому господарстві цього ж сезону, і називає такий рівень <i>діагностичним</i>: число видно, верхню групу видно, недобір видно — але доказу, що ці поля фізично рівні цільовому, немає, тому до грошового шару такий рядок не йде ніколи.</p>
      <p><b>Як читати стан.</b> «Канонічний» — число з доведеною схожістю, сумісне з цільовим сезоном і профілем, що пройшов сезонну перевірку. «Лише діагностика» — число є, але однієї з цих умов немає, і воно не має права ставати втратою. «Оскаржено» — фактичний результат вийшов за верхню межу смуги стійкості, тому модель верху для цього випадку під питанням.</p>
      <p><b>Вилка під числом.</b> Той самий показаний верх можна взяти кількома законними способами: медіана трьох найвищих, медіана пʼяти, те саме без найвищого поля — і в двох побудовах складу порівняння. Менший рядок під планкою й під недобором — розмах цих способів. Це не довірчий інтервал і не ймовірність. «Недобір робастний» означає, що факт лежить нижче за НАЙНИЖЧИЙ із них; тільки такий недобір має право піти в грошовий шар.${перегляд?` <b>Потребує перегляду:</b> ${перегляд} ${перегляд===1?'сезон':'сезонів'} з екстремальним розривом — число не обрізане, автоматична перевірка джерела пройдена, але змістовного перегляду людиною ще не було, і до грошей такий рядок не йде.`:''}${безДемонстрації?` <b>Без локальної демонстрації:</b> ${безДемонстрації} ${безДемонстрації===1?'сезон спирається':'сезонів спираються'} на приведення з інших років, яке стоїть вище за все, що господарство того сезону показало; число видно, грошей із нього немає.`:''}</p>
      <p><b>Багаторічно:</b> ${numeric(multi.shortfall_frequency)?`недобір у ${num(multi.shortfall_frequency*100,0)}% канонічних сезонів`:'описових атрибутів ще немає'}${multi.direction?` · ${esc(multi.direction)}`:''}. Єдиного числа «багаторічний резерв» тут немає навмисно: первинні сезонні записи.</p>
      <details class="е03-ref-evidence"><summary>Докази й челенджери</summary>
      <p><small>Умовний рівень <i>q</i> лишається ЧЕЛЕНДЖЕРОМ: він перевіряє показаний верх, але не замінює його й не усереднюється з ним. Центральний рівень q = ${numeric(q)?num(q,2):'—'} (калібрований на зерні «господарство × культура», не глобальна константа)${оскарженоQ?` · у ${оскарженоQ} ${оскарженоQ===1?'сезоні':'сезонах'} челенджер перевертає грошовий висновок, і до з'ясування причини гроші заблоковані`:' · розбіжностей, що міняли б грошовий висновок, немає'}.</small></p>
      <p><small>Власна траєкторія поля — контекст, а не множник: вона більше не піднімає й не опускає робочу планку.</small></p>
      <p><small>Колонка «Опора» — ОПИС доказу, а не ворота. Придатність до грошового шару вирішують названі умови: показаний верх свого сезону, щонайменше пʼять порівнянних полів, факт нижче нижньої межі, той самий висновок в обох побудовах складу, не слабкий контекст, згода челенджерів і пройдений перегляд екстремального розриву.</small></p>
      <p><small>Профіль ${esc(ver.reference_profile_id||'—')} · версія ${esc(ver.reference_profile_version||'—')} · ${esc(ver.profile_state||'—')} · ${esc(ver.profile_status||'—')} · метод ${esc(ver.reference_method_version||'—')}</small></p></details></details>`;
  }
  function combined(f,p,focus='all') {
    const nature=(p.осі||[]).filter(x=>['water','physics','relief','acidity','limiting_elements','organic_matter'].includes(x.ключ));
    const practice=(p.осі||[]).filter(x=>['rotation','nutrition','protection','tillage','sowing'].includes(x.ключ));
    const passport=p.паспорт||{};
    const hist=(p.сезони||[]).filter(x=>numeric(x.індекс)).sort((a,b)=>Number(a.рік)-Number(b.рік));
    const bars=hist.map(h=>`<div class="е03-history-row"><span>${esc(h.рік)}</span><div class="е03-history-track"><i style="width:${Math.min(100,Math.max(0,Number(h.індекс)/2*100))}%"></i><em></em></div><strong>${num(h.індекс,2)}</strong><small>${esc(h.культура)} · ${num(h.ц_га,1)} ц/га</small></div>`).join('');
    const signals=practice.map(a=>{const ref=farmAxis(a.ключ,a.оцінка);
      const comparison=!numeric(ref.rank)?'Немає зіставного запису':ref.rank>5.5?'Вище середини':ref.rank<4.5?'Нижче середини':'Близько до середини';
      return `<div class="е03-practice-signal"><span>${esc(axisNames[a.ключ]||a.ключ)}</span><strong>${numeric(ref.rank)?`${num(ref.rank,1)} / 10`:'—'}</strong><small>${esc(comparison)} · ${ref.count} полів</small></div>`;}).join('');
    const sources=(p.джерела||[]).filter(x=>x.є).map(x=>x.назва).join(' · ');
    return `<div class="е03-combined-intro"><strong>Це поле проти інших полів господарства</strong><span>Усі наявні завершені сезони історії · суцільна лінія — внутрішній ранг поля, пунктир — середина полів із даними для відповідної осі. Порівнянь зі світовою нормою тут немає.</span></div>
      <div class="е03-combined ${esc(focus)}"><section class="е03-combined-card nature-card"><div class="е03-subhead"><h3>Природа й стан</h3>${tag('Внутрішнє порівняння')}</div><div class="е03-combined-top"><div><h4>Природний профіль</h4><div class="е03-chart">${radar(nature,'Природний профіль')}</div></div><div><h4>Що маємо в натурі</h4><div class="е03-fact-grid compact">
      ${mini('Кислотність · pH H₂O',numeric(passport.pH)?num(passport.pH,2):'—',numeric(passport.pH)?'Лабораторний вимір':'Не виміряно',passport.кисле===true?'alert':'')}
      ${mini('Тип ґрунту',passport.тип_назва||'—',passport.тип_джерело||'Джерело не передано')}
      ${mini('Зональні дані',(p.джерела||[]).find(x=>x.ключ==='зони')?.покриття||'—','Поточний стан')}
      ${mini('Виміряні сигнали',`${num(p.покриття?.виміряно)} / ${num(p.покриття?.з)}`,'решта — модель або немає')}
      </div></div>${soilFactsMarkup(p)}</div><div class="е03-outline">${outline(p)}<div><strong>${num(f.га,1)} га · ${esc(f.масив||'')}</strong><p>Контур поля. Ґрунтовий аналіз описує стан на дату протоколу, не всі минулі сезони. Однорідність зон — окрема нейтральна характеристика, не вісь «краще / гірше».</p></div></div></section>
      <section class="е03-combined-card practice-card"><div class="е03-subhead"><h3>Результат і практика</h3>${tag(`${hist.length} сезонів`)}</div><div class="е03-performance compact">${mini('Індекс урожайності',num(f.індекс,2),'та сама культура × рік')}${mini('Мінливість',`${num(f.стабільність,1)}%`,'історичний ряд')}</div><div class="е03-combined-top"><div><h4>Профіль практики</h4><div class="е03-chart">${radar(practice,'Профіль практики')}</div></div><div><h4>Чим практика різниться</h4><div class="е03-practice-list">${signals}</div></div></div><div class="е03-history-compact"><h4>Усі сезони поля в історії</h4><div class="е03-history">${bars||'<p>Завершених сезонів для порівняння немає.</p>'}</div></div>${referenceMarkup(f)}</section></div>
      <p class="е03-chart-note">Радар показує ранг наявної оцінки серед полів господарства: далі від центру — сприятливіша відносна позиція, не агрономічна норма й не доведений вплив на гроші. Практика оцінена за правилами; окремі причинні гривні тут не показуємо. 2024 залишається в урожаї, але його ненадійні витрати не використовуємо для висновку про окупність.</p>
      <details class="е03-source"><summary>Походження і межі порівняння</summary><p>${esc(sources||'Джерела не передані')}. Ранг кожної осі обчислено лише серед полів цього господарства, де є відповідна оцінка; вибірка залежить від осі. Погода й рельєф можуть бути модельними, ґрунтова проба — виміром, практика — оцінкою за правилом. Жодна з них сама не доводить причину різниці врожаїв.</p></details>`;
  }
  function паспортДоказів(p) {
    const coverage=p?.покриття;
    const signals=Array.isArray(coverage?.сигнали)?coverage.сигнали:[];
    if(!signals.length)return '';
    const groups=[
      {key:'result',label:'Результат',match:s=>/продуктивність|відгук на менеджмент/u.test(s)},
      {key:'weather',label:'Погода',match:s=>/вода/u.test(s)},
      {key:'technology',label:'Технологія',match:s=>/операбельність|сівозміна|хвороби|шкідники|бур[’ʼ']?яни|гербіцид/u.test(s)},
      {key:'soil',label:'Ґрунт',match:()=>true},
    ];
    const stateLabel={виміряно:'виміряно',оцінено:'оцінено / модель',невідомо:'немає даних'};
    const remaining=[...signals];
    const take=match=>{
      const found=[];
      for(let i=remaining.length-1;i>=0;i--)if(match(String(remaining[i].signal||'')))found.unshift(...remaining.splice(i,1));
      return found;
    };
    const groupRows=groups.map(g=>{
      const items=g.key==='soil'?remaining.splice(0):take(g.match);
      const states={виміряно:0,оцінено:0,невідомо:0};
      items.forEach(x=>states[x.state]=(states[x.state]||0)+1);
      return `<section class="е03-evidence-group ${g.key}"><h4>${g.label}</h4><p>${states.виміряно||0} виміряно · ${states.оцінено||0} оцінено · ${states.невідомо||0} немає</p><div>${items.map(x=>`<span class="${esc(x.state||'невідомо')}">${esc(x.signal||'сигнал не названо')}<small>${esc(stateLabel[x.state]||x.state||'стан не передано')}</small></span>`).join('')||'<em>Сигнали не передані</em>'}</div></section>`;
    }).join('');
    return `<details class="е03-evidence-passport"><summary><span>Паспорт доказів поля</span><b>${num(coverage?.виміряно)} виміряно · ${num(coverage?.оцінено)} оцінено · ${num(coverage?.невідомо)} немає</b></summary><p>Кожна вкладка використовує лише відповідні сигнали. Відсутній запис обмежує висновок, але не означає нульову операцію чи поганий стан.</p><div class="е03-evidence-groups">${groupRows}</div></details>`;
  }
  const isWeatherNumber = v => typeof v==='number' && Number.isFinite(v);
  const weatherValue = (v,unit='',digits=1) => isWeatherNumber(v)?`${num(v,digits)}${unit}`:'Немає даних';
  function fieldPhaseWeatherMarkup(season,payload=currentPayload()) {
    // Read the same D1 result as the petal. Never borrow a different crop,
    // season, field or the future-climate scenario to fill a missing row.
    const row=(payload?.seasons||[]).find(s=>String(s.season)===String(season.рік)&&sameCrop(s.crop,season.культура));
    const d1=(row?.directions||[]).find(d=>d.direction_key==='hybrid');
    const weather=d1?.component_assessments?.rate_expert_response?.matrix_context?.phase_weather;
    const phase=weather?.phase;
    if(!phase||!isWeatherNumber(weather.actual_precipitation_mm))
      return `<p class="е03-factor-empty">Опади фазового вікна для цього поля й сезону не визначено. ${esc(weather?.why||'Окремий розрахунок не передано.')}</p>`;
    const date=v=>Array.isArray(v)?`${v[1]}.${v[0]}`:'—';
    return `<div class="е03-season-metrics"><div><span>Опади фазового вікна поля</span><strong>${weatherValue(weather.actual_precipitation_mm,' мм')}</strong></div><div><span>Наближене фазове вікно</span><strong>${esc(date(phase.from))}–${esc(date(phase.to))}</strong></div><div><span>Погодний клас</span><strong>${esc(weather.class||'Не визначено')}</strong></div></div>`
      +`<p class="е03-season-note">Модельований погодний ряд для поля · межі фази наближені; це не вимір дати цвітіння чи мікроклімату.${weather.why?` <details><summary>чому</summary>${esc(weather.why)}</details>`:''}</p>`;
  }
  function факториДетально(f,p) {
    const c=coverage(f);
    const allAxes=p?.осі||[];
    const tabs=[
      {key:'weather',label:'Погода',desc:'сезонний контекст і вода',axes:['water'],has:true,
        limit:'Погодний сигнал пояснює контекст року; сам по собі не доводить причину результату поля.'},
      {key:'technology',label:'Технологія',desc:'практики й операційні записи',axes:['rotation','nutrition','protection','tillage','sowing'],has:c.операційна_історія_є,
        limit:'Відсутній запис не означає, що операції не було; наявний запис не дорівнює повному журналу.'},
      {key:'soil',label:'Ґрунт',desc:'виміри й ґрунтові сигнали',axes:['physics','relief','acidity','limiting_elements','organic_matter','zone_uniformity'],has:c.ґрунт,
        limit:'Висновок про ґрунт робимо лише для виміряного поля та в межах дати й способу відбору проби.'},
    ];
    const active=tabs.find(t=>t.key===state.factorTab)||tabs[0];
    const axes=allAxes.filter(a=>active.axes.includes(a.ключ));
    const source=active.key==='weather'?'модельований сезонний контекст':active.key==='technology'
      ?(c.операційна_історія_є?'часткова операційна історія':'операційного журналу немає')
      :(c.ґрунт?'лабораторний протокол ґрунту':'лабораторного виміру немає');
    const rows=axes.map(a=>{
      const rank=farmAxis(a.ключ,a.оцінка);
      const value=numeric(rank.rank)?`${num(rank.rank,1)} / 10`:'—';
      const note=numeric(rank.rank)?`внутрішній ранг · ${rank.count} полів із даними`:'зіставного виміру немає';
      return `<div class="е03-factor-row"><span>${esc(axisNames[a.ключ]||a.ключ)}</span><strong>${value}</strong><small>${esc(note)}</small></div>`;
    }).join('');
    const availability=active.has?'Дані наявні для цього шару':'Цього шару даних немає';
    const missing=active.has?'Показуємо лише доступні сигнали та їхнє походження.':'Поле лишається в картці; цей висновок просто не будується.';
    const factorScreen=С.дані?.екрани?.['погода-деталі']||{};
    const weatherScreen=factorScreen;
    const historySeasons=(p.сезони||[]).filter(s=>s.культура).slice().sort((a,b)=>Number(b.рік)-Number(a.рік));
    const seasons=analysisSeasons(p);
    const selectedSeason=seasons.find(s=>String(s.рік)===String(state.factorSeason)&&(!state.factorCrop||sameCrop(s.культура,state.factorCrop)))
      ||(state.factorSeason===null?seasons[0]:{рік:state.factorSeason,культура:state.factorCrop})||{};
    const cropName=selectedSeason.культура||'';
    const normal=v=>String(v||'').toLocaleLowerCase('uk').replace(/[^a-zа-яіїєґ0-9]+/gu,' ').trim();
    const crops=weatherScreen.культури||[];
    const crop=crops.find(x=>normal(x.назва)===normal(cropName))||null;
    const risks=(crop?.ризики||[]).slice().sort((a,b)=>Number(a.рік)-Number(b.рік));
    const hasMetrics=r=>r&&['опади_мм','дефіцит_мм','діб_спеки'].some(k=>isWeatherNumber(r[k]));
    const selectedRisk=risks.find(r=>String(r.рік)===String(selectedSeason.рік)&&hasMetrics(r))||null;
    const seasonLabel=selectedSeason.культура?`${selectedSeason.рік} · ${selectedSeason.культура}`:'Сезон поля не обрано';
    const weatherSvg=()=>{
      if(!risks.some(r=>isWeatherNumber(r.опади_мм)||isWeatherNumber(r.дефіцит_мм)))return '<p class="е03-factor-empty">Для культури цього поля немає числового погодного ряду критичних вікон.</p>';
      const maxRain=Math.max(...risks.filter(x=>isWeatherNumber(x.опади_мм)).map(x=>x.опади_мм),1);
      const maxGap=Math.max(...risks.filter(x=>isWeatherNumber(x.дефіцит_мм)).map(x=>Math.abs(x.дефіцит_мм)),1);
      const w=510,h=190,left=28,right=16,top=15,base=154,step=(w-left-right)/Math.max(risks.length,1);
      const xy=n=>n.toFixed(1), xAt=i=>left+step*i+step/2;
      const selected=x=>String(x.рік)===String(selectedSeason.рік)?'selected':'';
      const bars=risks.map((x,i)=>{
        const bh=isWeatherNumber(x.опади_мм)?(base-top)*x.опади_мм/maxRain:null;
        return (bh===null?'':`<rect class="${selected(x)}" x="${xy(left+step*i+step*.22)}" y="${xy(base-bh)}" width="${xy(step*.56)}" height="${xy(bh)}" rx="2"/>`)+`<text x="${xy(xAt(i))}" y="${h-11}" text-anchor="middle">${esc(x.рік)}</text>`;
      }).join('');
      // Missing deficits break the line; they are never plotted at zero.
      const segments=[];let segment=[];const dots=[];
      risks.forEach((x,i)=>{
        if(!isWeatherNumber(x.дефіцит_мм)){if(segment.length)segments.push(segment);segment=[];return;}
        const y=top+(base-top)*(1-Math.abs(x.дефіцит_мм)/maxGap);
        segment.push(`${xy(xAt(i))},${xy(y)}`);
        dots.push(`<circle class="${selected(x)}" cx="${xy(xAt(i))}" cy="${xy(y)}" r="4"/>`);
      });
      if(segment.length)segments.push(segment);
      return `<figure class="е03-weather-figure"><figcaption><span><i class="rain"></i>Опади у критичне вікно, мм</span><span><i class="gap"></i>Водний дисбаланс, мм</span></figcaption><svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Довідковий ряд опадів та водного дисбалансу за роками"><line x1="${left}" y1="${base}" x2="${w-right}" y2="${base}"/><line x1="${left}" y1="${top}" x2="${left}" y2="${base}"/>${bars}${segments.map(s=>`<polyline points="${s.join(' ')}"/>`).join('')}<g class="dots">${dots.join('')}</g></svg><p>Модельний ряд <b>${esc(crop.назва)}</b> для господарства. ${selectedRisk?`Виділено ${esc(String(selectedSeason.рік))} рік.`:`Для ${esc(String(selectedSeason.рік||'обраного'))} року чисел немає; інші роки показано як довідку.`} Пропуски не є нульовими значеннями. Кількість точок — не кількість років цієї культури на полі.</p></figure>`;
    };
    const weatherOverview=active.key==='weather'?`<section class="е03-factor-card е03-weather-card"><div class="е03-factor-card-head"><div><h4>Погодні умови обраного сезону поля</h4><p>${esc(seasonLabel)} · дані вибраного сезону аналізу.</p></div>${tag('модельований контекст','rule')}</div>${fieldPhaseWeatherMarkup(selectedSeason)}<div class="е03-weather-reference"><h4>Довідковий ряд господарства для ${esc(crop?.назва||cropName||'культури')}</h4><p>Це окрема модель господарства зі своїм критичним вікном. Її числа не підміняють фазовий розрахунок поля.</p>${selectedRisk?`<div class="е03-season-metrics"><div><span>Опади у критичне вікно</span><strong>${weatherValue(selectedRisk.опади_мм,' мм')}</strong></div><div><span>Водний дисбаланс</span><strong>${weatherValue(selectedRisk.дефіцит_мм,' мм')}</strong></div><div><span>Діб спеки${isWeatherNumber(selectedRisk.поріг_спеки_C)?` ≥ ${num(selectedRisk.поріг_спеки_C)} °C`:''}</span><strong>${weatherValue(selectedRisk.діб_спеки,'',0)}</strong></div></div>`:`<p class="е03-factor-empty">Для ${esc(seasonLabel)} у довідковому ряді господарства немає числових погодних показників.</p>`}${weatherSvg()}</div></section>`:'';
    const comparisonRows=axes.map(a=>{
      // Той самий ранг, що в рядках ліворуч і в радарі: проти оцінок полів
      // (`оцінка`). До 20.10 тут стояв `бал`, і смужки показували 10/10 там,
      // де ранг поля — 0,8.
      const rank=farmAxis(a.ключ,a.оцінка);
      const value=numeric(rank.rank)?Math.max(0,Math.min(10,rank.rank)):null;
      return `<div class="е03-factor-bar"><span>${esc(axisNames[a.ключ]||a.ключ)}</span><div><i style="width:${value===null?0:value*10}%"></i></div><strong>${value===null?'—':`${num(value,1)} / 10`}</strong></div>`;
    }).join('');
    const comparisonTitle=active.key==='technology'?'Практика у контексті господарства':'Ґрунтові сигнали у контексті господарства';
    const cardBody=active.key==='weather'?weatherOverview:`<section class="е03-factor-card е03-factor-compare"><div class="е03-factor-card-head"><div><h4>${comparisonTitle}</h4><p>${esc(source)}</p></div>${tag(active.has?'є дані':'шар відсутній',active.has?'ok':'rule')}</div>${comparisonRows||`<p class="е03-factor-empty">${esc(missing)}</p>`}<p class="е03-factor-compare-note">Внутрішній ранг серед полів із наявним показником. Це орієнтир для перевірки, не оцінка якості операції.</p></section>`;
    const seasonPicker=active.key==='weather'?`<section class="е03-season-picker" aria-label="Вибір сезону поля"><div><b>Сезони цього поля</b><span>Оберіть сезон, для якого читаємо погодний контекст.</span></div><div>${seasons.map(s=>`<button type="button" data-f03-season="${esc(s.рік)}" data-f03-crop="${esc(s.культура)}" aria-pressed="${String(s.рік)===String(selectedSeason.рік)&&sameCrop(s.культура,selectedSeason.культура)}"><b>${esc(s.рік)}</b><small>${esc(s.культура)}</small></button>`).join('')||'<span class="е03-missing">Історія сезонів не передана</span>'}</div></section>`:'';
    return `<div class="е03-factor-detail"><div class="е03-factor-intro"><div><h3>Фактори в деталях</h3><p>Для поля ${esc(f.н)}: від сигналу — до перевірки та межі висновку.</p></div>${tag(availability,active.has?'ok':'rule')}</div>
      <div class="е03-factor-tabs" role="tablist" aria-label="Деталізація факторів поля">${tabs.map(t=>`<button type="button" role="tab" data-f03-factor-tab="${t.key}" aria-selected="${t.key===active.key}"><b>${esc(t.label)}</b><small>${esc(t.desc)}</small></button>`).join('')}</div>${seasonPicker}
      <div class="е03-factor-grid"><section class="е03-factor-card е03-factor-signals"><div class="е03-factor-card-head"><div><h4>Що видно по полю</h4><p>Ключові сигнали та їхнє походження для цього поля.</p></div></div>${rows||`<p class="е03-factor-empty">${esc(missing)}</p>`}${active.key==='weather'?`<div class="е03-factor-row е03-factor-text"><span>Історія культур саме цього поля</span>${historySeasons.length?`<div class="е03-crop-seq">${historySeasons.map(s=>`<span><b>${esc(s.рік)}</b>${esc(s.культура)}</span>`).join('')}</div>`:'<strong>не вказано</strong>'}<small>${historySeasons.length?`${historySeasons.length} сезонів у завершеному історичному індексі`:'історія поля не завантажена'}</small></div><div class="е03-factor-row е03-factor-text"><span>Обраний сезон поля</span><strong>${esc(seasonLabel)}</strong><small>Лише для нього показано погодний контекст праворуч.</small></div><div class="е03-factor-row е03-factor-text ${crop?'':'gap'}"><span>Довідковий ряд господарства</span><strong>${crop?'є':'немає'}</strong><small>${crop?`модель культури «${esc(crop.назва)}», а не перелік її років на цьому полі`:`для «${esc(cropName||'культури поля')}» ряду поки немає`}</small></div>`:''}</section>${cardBody}</div>
      ${паспортДоказів(p)}<div class="е03-factor-limit"><b>Межа висновку</b><span>${esc(active.limit)}</span></div></div>`;
  }
  function compactProfile(f,p) {
    const c=coverage(f), level=profileLevel(f);
    const seasons=(p?.сезони||[]).filter(x=>numeric(x.індекс)).sort((a,b)=>Number(a.рік)-Number(b.рік));
    const seasonRows=seasons.map(s=>`<div class="е03-compact-season"><b>${esc(s.рік)}</b><span>${esc(s.культура||'Культура не передана')}</span><strong>${numeric(s.ц_га)?`${num(s.ц_га,1)} ц/га`:'Урожай не передано'}</strong></div>`).join('');
    const known=p?.покриття?.виміряно, total=p?.покриття?.з;
    return `<div class="е03-compact-profile"><div class="е03-compact-head"><div><span>Рівень цього поля</span><h3>${esc(level.label)}</h3><p>Показуємо лише дані цього поля. Відсутній шар не замінюємо середнім по господарству й не читаємо як нуль.</p></div>${tag(level.label,level.key)}</div>
      <div class="е03-fact-grid compact">${mini('Історія врожайності',c.врожайність_є?`${num(c.сезонів)} сезонів`:'Немає','Індекс і тип не встановлюємо без достатнього ряду')}${mini('Лабораторний ґрунт',c.ґрунт?'Є':'Немає',c.ґрунт?'Використовується лише у пов’язаних висновках':'Потрібен протокол / відбір')}${mini('Операційна історія',c.операційна_історія_є?'Є':'Немає',c.операційна_історія_є?`${num(c.сезонів_із_операційними_записами)} сезонів із записами`:'Відсутність запису ≠ нуль операцій')}${mini('Виміряні сигнали',numeric(known)&&numeric(total)?`${num(known)} / ${num(total)}`:'—',numeric(known)?'Решта — модель або невідомо':'Профіль сигналів ще не сформовано')}</div>
      <div class="е03-compact-grid"><section><h4>Що можна прочитати зараз</h4><ul><li>${c.врожайність_є?'Наявні сезони та їхній сезонний контекст.':'Реєстр поля, площу й доступні шари даних.'}</li><li>${c.ґрунт?'Лабораторні показники — лише у межах дати й проби.':'Статус «ґрунт не виміряно», а не висновок про ґрунт.'}</li><li>${c.операційна_історія_є?'Документовані практики у наявних сезонах.':'Статус «практика не задокументована», а не оцінка технології.'}</li></ul></section><section><h4>Що поки не можна стверджувати</h4><ul><li>Повний факторний профіль поля.</li><li>Причину різниці врожаю або гривні конкретного рішення.</li><li>Висновок із відсутнього запису як із нульової операції.</li></ul></section></div>
      <section class="е03-compact-history"><h4>Наявні завершені сезони</h4>${seasonRows||'<p>Для історичного порівняння тут недостатньо завершених сезонів. Це не означає, що поле не працювало.</p>'}</section><p class="е03-compact-note">Щоб перейти до поглибленого профілю, треба додати саме відсутній первинний шар: історію врожайності, лабораторний протокол або документовані операції.</p></div>`;
  }
  function fieldStatusStrip(f,p) {
    const c=coverage(f);
    const profileData=p||Ф04.профілі?.[f.id];
    const sources=Array.isArray(profileData?.джерела)?profileData.джерела:[];
    const sourceByKey=key=>sources.find(item=>item?.ключ===key)||null;
    const seasons=Array.isArray(profileData?.сезони)?profileData.сезони:[];
    const years=seasons.map(item=>Number(item?.рік)).filter(Number.isFinite).sort((a,b)=>a-b);
    const completed=seasons.filter(item=>numeric(item?.ц_га));
    const completedYears=completed.map(item=>Number(item?.рік)).filter(Number.isFinite).sort((a,b)=>a-b);
    const range=years.length?`${years[0]}${years.length>1?`–${years.at(-1)}`:''}`:null;
    const completedRange=completedYears.length?`${completedYears[0]}${completedYears.length>1?`–${completedYears.at(-1)}`:''}`:null;
    const soilSource=sourceByKey('проба');
    const weatherSource=sourceByKey('погода');
    const quality=profileData?.якість||{};
    const conflicts=Array.isArray(quality.конфлікти)
      ? quality.конфлікти
      : (Array.isArray(profileData?.конфлікти)?profileData.конфлікти:[]);
    const yieldState=c.врожайність_є?'Є дані':'Немає даних';
    const yieldValue=c.врожайність_є
      ? `${completedRange||range||'Сезони'} · ${completed.length||num(c.сезонів)} завершених`
      : 'Немає історії врожайності';
    const yieldDetail=c.врожайність_є
      ? `${completed.length||num(c.сезонів)} завершених сезонів${range?` у межах ${range}`:''}. Незавершений результат не зараховано до історії.`
      : 'Історію врожайності для цього поля не передано.';
    const soilState=c.ґрунт?'Є дані':'Немає даних';
    const soilValue=c.ґрунт?'Лабораторний аналіз є':'Аналізу немає';
    const soilDetail=c.ґрунт
      ? `Лабораторний вимір${soilSource?.період?` · відбір: ${soilSource.період}`:''}${soilSource?.покриття?` · ${soilSource.покриття}`:''}. Модельований контекст не показано як вимір.`
      : 'Лабораторний вимір для цього поля не передано.';
    const allSeason=Boolean(c.операційні_блоки_всі_сезони);
    const operationState=allSeason?'Є дані':(c.операційна_історія_є?'Частково':'Немає даних');
    const operationValue=allSeason
      ? 'Основні блоки щосезону'
      : (c.операційна_історія_є?'Часткова історія':'Записів немає');
    const operationDetail=allSeason
      ? `Основні блоки документовано в усіх ${num(c.сезонів)} завершених сезонах. Це не повний поопераційний журнал.`
      : (c.операційна_історія_є
        ? `${num(c.сезонів_із_операційними_записами)} із ${num(c.сезонів)} завершених сезонів мають документовані записи. Відсутність запису не означає нуль операцій.`
        : 'Операційну історію для цього поля не передано.');
    const weatherLinked=Boolean(weatherSource?.є && seasons.length);
    const weatherState=!profileData?'Не перевірено':(weatherLinked?'Є дані':'Немає даних');
    const weatherValue=!profileData?'Стан завантажується':(weatherLinked?'Сезонний контекст є':'Немає сезону для зв’язку');
    const weatherDetail=!profileData
      ? 'Завантажуємо перевірку зв’язку з сезонним контекстом.'
      : (weatherLinked
        ? `Контекст господарства${weatherSource.період?` · ${weatherSource.період}`:''}. Це не датчик і не мікроклімат цього поля.`
        : (weatherSource?.є
          ? 'Є погодний ряд господарства, але для цього поля немає завершеного сезону, який можна з ним пов’язати.'
          : 'Сезонний погодний контекст для профілю не передано.'));
    const qualityState=conflicts.length?'Є конфлікт':'Не перевірено';
    const qualityValue=conflicts.length
      ? `${conflicts.length} ${conflicts.length===1?'конфлікт':'конфлікти'}`
      : 'Стан не передано';
    const qualityDetail=conflicts.length
      ? conflicts.map(item=>typeof item==='string'?item:(item?.опис||item?.назва||'Конфлікт даних')).join(' · ')
      : 'Перевірка конфліктів на рівні цього поля ще не передана в екран. Це не означає, що конфліктів немає.';
    const item=(kind,label,state,value,detail)=>`<section class="е03-field-status ${kind}"><span>${esc(label)}</span><strong>${esc(state)}</strong><small>${esc(value)}</small><i>${esc(detail)}</i></section>`;
    const summaryItem=(kind,label,state,value)=>`<span class="е03-field-data-summary ${kind}"><b>${esc(label)}</b><small>${esc(state)}</small><i>${esc(value)}</i></span>`;
    const summary=summaryItem('yield','Врожайність',yieldState,yieldValue)
      +summaryItem('soil','Ґрунт',soilState,soilValue)
      +summaryItem('operations','Операції',operationState,operationValue)
      +summaryItem('weather','Погода',weatherState,weatherValue)
      +summaryItem('quality','Якість',qualityState,qualityValue);
    const detail=item('yield','Врожайність',yieldState,yieldValue,yieldDetail)
      +item('soil','Ґрунт',soilState,soilValue,soilDetail)
      +item('operations','Операції',operationState,operationValue,operationDetail)
      +item('weather','Погода',weatherState,weatherValue,weatherDetail)
      +item('quality','Якість даних',qualityState,qualityValue,qualityDetail);
    return `<details class="е03-field-status-strip" data-field-data-truth="1"><summary aria-label="Дані поля: відкрити деталі"><span class="е03-field-data-heading"><b>Дані поля</b><small>${esc(profileLevel(f).label)}</small></span><span class="е03-field-data-summary-row">${summary}</span><span class="е03-field-data-more">Детальніше</span></summary><div class="е03-field-data-details" aria-label="Деталі даних вибраного поля">${detail}<p>Дані поля показують наявність і межі джерел. Це не оцінка якості поля й не висновок про причину.</p></div></details>`;
  }
  function syncFieldStatusStrip() {
    const host=document.getElementById('екран');
    const dossier=host?.querySelector('.е03-dossier');
    const head=dossier?.querySelector('.е03-field-head');
    const f=field();
    if(!dossier||!head||!f)return;
    let strip=dossier.querySelector('.е03-field-status-strip');
    if(!strip){strip=document.createElement('div');strip.className='е03-field-status-strip';head.insertAdjacentElement('afterend',strip);}
    strip.outerHTML=fieldStatusStrip(f,profile());
  }
  function decisionNeed(group,p) {
    const axes=(p.осі||[]).filter(a=>group.axes.includes(a.ключ));
    const ranks=axes.map(a=>farmAxis(a.ключ,a.оцінка)).filter(a=>numeric(a.rank));
    if(!ranks.length)return null;
    return Math.max(...ranks.map(a=>10-Number(a.rank)));
  }
  function actionAssessment(group,p) {
    const raw=(p?.передпланувальні_напрями||[]).find(x=>x?.ключ===group.key);
    if(!raw)return {state:'identified'};
    const delta=numeric(raw.conditional_delta_y_per_ha) && raw.delta_y_supported===true
      ? Number(raw.conditional_delta_y_per_ha) : null;
    // PREPLANNING_GROSS accepts only the current price of the SAME crop.
    // No crop identity or price provenance means ΔY may remain visible, but
    // gross UAH stays not calculated; there is intentionally no maize fallback.
    const crop=raw.crop || null;
    const price=numeric(raw.price_uah_t) && crop && raw.as_of_date && raw.source
      && raw.VAT_status && raw.price_basis
      ? Number(raw.price_uah_t) : null;
    const horizon=raw.horizon || null;
    const gross=delta!==null && price!==null ? delta*price : null;
    // A boolean alone cannot establish what area may receive a field gross
    // effect. Reuse the authoritative Decision Case soil-support classes;
    // the producer must also bind the declared eligible area to that support.
    const spatialSupport=raw.soil_spatial_support || raw.spatial_support || null;
    const validSpatialSupport=new Set(['FIELD_COMPOSITE','ZONE_SAMPLED','GRID_OR_POINT_SAMPLED']);
    const eligible=numeric(raw.eligible_area) && raw.spatial_support_valid===true
      && validSpatialSupport.has(spatialSupport)
      ? Number(raw.eligible_area) : null;
    const fieldGross=gross!==null && eligible!==null ? gross*eligible : null;
    const threshold=gross!==null && horizon && raw.break_even_other_changes_assumption
      ? gross : null;
    return {state:delta===null?'identified':'response_estimated',raw,crop,delta,price,horizon,gross,eligible,fieldGross,threshold};
  }
  function assessmentStateLabel(a) {
    return a.state==='response_estimated' ? 'Відгук оцінено' : 'Напрям визначено';
  }
  function decisionHalo(group) {
    const colors={weather:'#268bc5',technology:'#dc941c',soil:'#4b963e'};
    const stops=group.domains.map((d,i)=>`${colors[d]} ${i*100/group.domains.length}% ${(i+1)*100/group.domains.length}%`);
    return `background:conic-gradient(${stops.join(',')})`;
  }
  function decisionGraph(f,p,selected) {
    const cx=380,cy=325,r=217,leafX=758;
    const point=(i,rad)=>{const angle=i*2*Math.PI/decisionGroups.length;return [cx+Math.sin(angle)*rad,cy-Math.cos(angle)*rad];};
    const rings=[45,90,135,180].map(rad=>`<circle cx="${cx}" cy="${cy}" r="${rad}" fill="none" stroke="#e3ebe0"/>`).join('');
    const spokes=decisionGroups.map((_,i)=>{const q=point(i,190);return `<line x1="${cx}" y1="${cy}" x2="${q[0]}" y2="${q[1]}" stroke="#cbdcc8" stroke-width="1"/>`;}).join('');
    const marks=decisionGroups.map((g,i)=>{const need=decisionNeed(g,p),q=point(i,need===null?95:45+135*need/10);return need===null?`<circle cx="${q[0]}" cy="${q[1]}" r="6" fill="white" stroke="#aebbaa" stroke-width="2"/>`:`<circle cx="${q[0]}" cy="${q[1]}" r="${need>=6?7:5}" fill="#c84334"><title>${esc(g.label)}: діагностична потреба за внутрішнім рангом; не доведена причина й не грошова втрата</title></circle>`;}).join('');
    const index=decisionGroups.findIndex(g=>g.key===selected.key),parent=point(index,r);
    const leaves=selected.children.map((_,i)=>{const y=185+i*(Math.min(5,selected.children.length)>4?65:80);return y;});
    const lines=`<path d="M ${parent[0]} ${parent[1]} L 680 325" fill="none" stroke="#86aa7b" stroke-width="2"/><line x1="680" y1="${leaves[0]}" x2="680" y2="${leaves.at(-1)}" stroke="#b9d2b3" stroke-width="2"/>`+leaves.map(y=>`<line x1="680" y1="${y}" x2="${leafX-23}" y2="${y}" stroke="#b9d2b3" stroke-width="1.5"/>`).join('');
    const svg=`<svg viewBox="0 0 880 600" role="img" aria-label="Дев’ять груп рішень навколо поля; червоні точки — відносна потреба в перевірці, вибрана група розгорнута на інструменти"><circle cx="${cx}" cy="${cy}" r="192" fill="#f7faf5"/>${rings}${spokes}${marks}${lines}</svg>`;
    const parents=decisionGroups.map((g,i)=>{const q=point(i,r),assessment=actionAssessment(g,p),need=decisionNeed(g,p);return `<button type="button" class="е03-decision-parent" data-f03-group="${g.key}" style="left:${(q[0]/880*100).toFixed(2)}%;top:${(q[1]/600*100).toFixed(2)}%" aria-pressed="${g.key===selected.key}" aria-label="Розгорнути: ${esc(g.label)}. Потреба ${need===null?'не оцінена':num(need,1)+' з 10'}. ${esc(assessmentStateLabel(assessment))}"><i class="е03-decision-halo" style="${decisionHalo(g)}"></i><span>${esc(g.label)}<small>${need===null?'Потреба —':`Потреба ${num(need,1)}/10`}</small><small class="е03-decision-parent-money">${esc(assessmentStateLabel(assessment))}</small></span><em>+${g.children.length}</em></button>`;}).join('');
    const satellites=selected.children.map((child,i)=>`<button type="button" class="е03-decision-leaf" data-f03-child="${esc(child)}" style="left:${(leafX/880*100).toFixed(2)}%;top:${(leaves[i]/600*100).toFixed(2)}%" aria-pressed="${state.decisionChild===child}"><i></i><span>${esc(child)}</span><small>перевірити</small></button>`).join('');
    return `<div class="е03-decision-graph">${svg}<div class="е03-decision-center"><strong>ІНСТРУМЕНТИ<br>ДЛЯ ПОЛЯ</strong><small>9 груп рішень<br>для перевірки</small></div>${parents}${satellites}</div>`;
  }
  const screen03Labels = {
    UNKNOWN:'Не встановлено', FAVORABLE:'Сприятливо', LIMITING:'Обмежує', NEUTRAL:'Діагностично / нейтрально',
    NEUTRAL_OR_NO_MATERIAL_EFFECT_ESTABLISHED:'Діагностично; матеріальний ефект не встановлено',
    REFERENCE_NOT_ESTABLISHED:'Референс не встановлено', REFERENCE_ESTABLISHED:'Референс встановлено', REFERENCE_DIAGNOSTIC_ONLY:'Діагностичний референс',
    VERY_LOW:'дуже низька', LOW:'низька', MEDIUM:'середня', HIGH:'висока',
    FIELD_EVALUATED:'Оцінено на рівні поля', FIELD_CROP_SEASON:'Поле × культура × сезон', EVALUATED:'Оцінено',
    CANDIDATE_ACTION_WITHOUT_QUANTIFIED_RESPONSE:'Напрям дії без підтвердженої числової відповіді', CANDIDATE:'Кандидат для перевірки',
    CORRECT:'Коригувати після перевірки', OBSERVE:'Спостерігати / уточнити', ACTIVE:'Активний у реєстрі', MAINTAIN_CURRENT_PRACTICE:'Підтримати поточну практику',
    FIELD:'Поле', STATE_ABSENT:'Стан не виявлено за застосовним правилом', STATE_PRESENT:'Стан виявлено за застосовним правилом', STATE_UNKNOWN:'Стан не встановлено', STATE_NOT_PRESENT:'Стан не виявлено',
    MEASURED_CURRENT_SOIL_STATE:'Виміряний поточний ґрунтовий стан',
    FIELD_ACROSS_RECORDED_YEARS:'Поле за всіма записаними роками', THIS_FIELD_SEASON:'Це поле × сезон',
    FIELD_NOT_IN_COHORT:'Поле поза поглибленою когортою',
    actual_yield_t_ha:'Фактична врожайність', reference_t_ha:'Досяжний референс', signed_deviation_t_ha:'Відхилення',
    shortfall_t_ha:'Фізичне недоотримання', outperformance_t_ha:'Перевищення референсу',
    raw_modelled_water_pressure_t_ha:'Модельований водний тиск', diagnostic_contribution_to_yield_gap_t_ha:'Діагностичний внесок у розрив',
    strict_booked_t_ha:'Строго заброньована історична атрибуція', booked_physical_loss_t_ha:'Строго заброньована історична атрибуція', strict_attributed_t_ha:'Строго атрибутовано',
    strict_unattributed_t_ha:'Неатрибутований залишок', physical_shortfall_t_ha:'Фізичне недоотримання',
    raw_modelled_water_pressure:'Модельований водний тиск', diagnostic_contribution_to_yield_gap:'Діагностичний внесок у розрив',
    strict_attributed_loss:'Строга історична атрибуція', critical_phase_eta_etc:'Водний баланс критичної фази',
    whole_season_eta_etc:'Водний баланс сезону', critical_phase_days:'Дні критичної фази', irrigation_response_delta_y:'Відгук на зрошення',
    COMPUTED:'Розраховано', COMPUTED_ZERO:'Розраховано: нуль', MODELLED_TRANSFERRED:'Модельований перенесений сценарій',
    LOCAL_ASSOCIATION_EXPLORATORY_SCENARIO:'Пошукова гіпотеза за власними полями',
    DIAGNOSTIC_ONLY:'Лише діагностично', BLOCKED_WITH_REASON:'Не розраховано: є причина', NOT_APPLICABLE:'Не застосовується',
    A_ESTABLISHED_FIELD_FACT:'Виміряно на цьому полі', B_AGRONOMIC_DIAGNOSTIC_OR_SCENARIO:'Агрономічна діагностика / сценарій', C_STRICT_HISTORICAL_ATTRIBUTION:'Строга історична атрибуція',
    VALUED:'Оцінено у грн', PRICE_PROVENANCE_INCOMPLETE:'Ціна є, але походження неповне', NO_PRICE_RECORD_FOR_THIS_CROP:'Немає ціни для цієї культури',
    REFERENCE_IS_A_PROVISIONAL_REPLAY_NOT_THE_ACCEPTED_SNAPSHOT:'Еталон цього прогону відтворено з доступного джерела, і його відпечаток не той, що прийнятий: фізичну оцінку збережено, канонічну гривню — закрито.',
    ACCEPTED_Y4_NOT_VERIFIED:'Прийнятий еталон не звірено для цього прогону: фізичну оцінку збережено, канонічну гривню — закрито.',
    REFERENCE_NOT_MONEY_ELIGIBLE:'Референс не допускає грошову оцінку', NO_ELIGIBLE_PHYSICAL_SHORTFALL:'Немає допустимого фізичного недоотримання', OUTPERFORMANCE_IS_NOT_VALUED_AS_LOSS:'Перевищення не є збитком',
    values:'Показники', indicators:'Показники за елементами', acidity_response:'Відгук кислотності',
    theoretical_requirement_caco3_kg_ha:'Теоретична потреба CaCO₃', requirement_interval_caco3_kg_ha:'Інтервал теоретичної потреби CaCO₃',
    liming_model_status:'Статус моделі вапнування', liming_model_basis:'Підстава моделі вапнування', liming_required:'Вапнування потрібне',
    rate_source:'Джерело норми', rate_authority:'Авторитет розрахунку', rate_is_computed_here:'Норма розрахована тут',
    measured:'Виміряне значення', measured_unit:'Одиниця виміру', critical_level:'Критичний рівень', critical_level_origin:'Походження критичного рівня',
    relative_yield:'Відносна врожайність', loss_fraction:'Частка діагностичної втрати', diagnostic_loss_c_ha:'Модельоване діагностичне недоотримання',
    extraction:'Метод / витяжка', extraction_compatibility:'Сумісність методу', method_compatibility:'Сумісність методу',
    event_classes:'Класи операцій', events_by_class:'Операції за класом', products:'Застосовані продукти', application_events:'Зареєстровані операції захисту',
    spread_by_indicator:'Зональна різниця за показниками', measured_zones:'Виміряні зони', zones:'Зони', spread:'Розмах', median:'Медіана', minimum:'Мінімум', maximum:'Максимум',
    conditional_delta_y:'Умовна ΔY', baseline:'Вихідний стан', alternative:'Задекларована альтернатива', horizon:'Горизонт сценарію',
    method_compatible:'Метод сумісний', applicable:'Застосовний', valuation_eligible:'Допущено до оцінки у грн',
    NEXT_COMPLETED_SEASON_OF_THE_SAME_CROP:'Наступний завершений сезон тієї самої культури',
    'authority critical level':'Критичний рівень за джерелом',
    REGISTER_ONLY:'Лише зареєстровано — не виконується з цього екрана', NOT_DECLARED:'Не задекларовано', MEASURED_ZONAL_SAMPLING:'Виміряний зональний відбір',
    distinct_modes_of_action:'Різні механізми дії', active_ingredient_load_g_ha:'Навантаження діючих речовин', modes_applied_twice_or_more:'Механізми дії з ≥2 застосуваннями',
    per_season_application_limit:'Сезонна межа застосувань', efficacy_percent:'Ефективність захисту', rate_is_a_measured_applied_dose:'Норма внесення є виміряною дозою',
    zone_conflicts:'Конфлікти зон', field_area_ha:'Площа поля', hectares_per_measured_zone:'Гектарів на виміряну зону', indicators_with_material_spread:'Показники з матеріальним розмахом',
    variable_rate_delta_y:'ΔY змінної норми', zonal_correction_scenario_requires:'Що потрібно для зонального сценарію', ph_kcl:'pH KCl', p_bray:'P за Bray', potassium:'Калій', magnesium:'Магній', sulfur:'Сірка', exchangeable_acidity_percent:'Обмінна кислотність',
    EMPIRICAL_LOCAL_PEER_FRONTIER:'Порівняння з подібними полями господарства',
    PROVISIONAL:'Попередня модельована оцінка', NOT_COMPUTED_VALUE_ABSENT:'Не розраховано: бракує даних для обчислення',
    RETROSPECTIVE_HYPOTHESIS_REQUIRES_TEMPORAL_ASSUMPTION:'Для історичного сезону немає виміру, зробленого до сезону',
    AUTHORITY_PROVISIONAL_EFFECT_SIZE_NOT_PERMITTED:'Числову оцінку не підтверджено для цього висновку',
    EXTRACTION_METHOD_COMPATIBILITY_UNKNOWN:'Сумісність лабораторного методу не встановлено',
    COMPUTED_LEGITIMATE_ZERO:'Розраховано: нуль', COMPUTED_NONZERO:'Розраховано',
    // Чотири незалежні умовні читання, а не один порахований історичний
    // ефект. Без цього рядка стан показувався б сирим кодом.
    CONDITIONAL_MODEL_LOW:'Умовна оцінка за моделлю · низька доказовість',
    'Bray-1':'Bray-1 (метод лабораторії)',
  };
  const apiLabel = key => (screen03Labels[key] || String(key || '').replace(/_/g,' '))
    .replaceAll('organic matter','органічна речовина')
    .replaceAll('Organic matter','Органічна речовина')
    .replaceAll('CEC','ЄКО')
    .replaceAll('P Bray','P за Bray');
  const technicalClientValue = text => /^(?:[A-Z][A-Z0-9_]{3,}|(?:app|cause|action|fieldfactor)\.|[A-Za-z]+(?:[-_/][A-Za-z0-9.]+){2,}|[A-Za-z]+\/\d)/.test(text)
    || /(?:^|\s)(?:app\/|C:\\|cause id:|authority:|numeric state:|evidence level:|result status:|is strictly attributed:|is money eligible:|sums to the yield gap:)/i.test(text);
  // Meaningful evidence can arrive in English from the API.  Translate supported
  // agronomic wording; only actual machine identifiers are filtered above.
  const clientTranslations = new Map([
    ['the hybrid or variety actually sown is documented','Фактично висіяний гібрид або сорт задокументований.'],
    ['crop placed on this field-season','Культуру розміщено на цьому полі в цьому сезоні.'],
    ['cold soil at sowing','Під час сівби холодний ґрунт не зафіксовано.'],
    ['dry seedbed at sowing','Під час сівби сухе посівне ложе не зафіксовано.'],
    ['soil nutrient measurements of this field','Є лабораторні вимірювання елементів живлення цього поля.'],
    ['the level was measured and is sufficient: a verified favorable nutrient state','Рівень виміряно; він достатній — це підтверджений сприятливий стан живлення.'],
    ['whether soil nutrition limited or helped THIS season','Перевірка, чи обмежувало або підтримувало живлення саме цей сезон.'],
    ['a named hybrid makes maturity and placement reviewable instead of assumed','Названий гібрид дає змогу перевірити стиглість і відповідність розміщення, а не припускати їх.'],
    ['the rotation rule was checked and holds: a documented compliant rotation is a useful favorable result','Правило сівозміни перевірено й дотримано; підтверджена відповідність є сприятливим результатом.'],
    ['crop sequence of this field','Зафіксована послідовність культур цього поля.'],
    ['unbroken run of the same crop','Перевірено безперервну послідовність однієї й тієї самої культури.'],
    ['distance back to the previous appearance','Перевірено інтервал до попереднього повернення культури.'],
    ['protection applications recorded for this field-season','Для цього поля й сезону зафіксовано внесення засобів захисту.'],
    ['active ingredient load of this field-season','Зафіксовано навантаження діючих речовин у цьому сезоні.'],
    ['resistance verdict of the existing pipeline for this field, by mode of action','Оцінено ризик резистентності за механізмами дії для цього поля.'],
    ['modes of action applied in THIS season','Зафіксовано механізми дії, застосовані в цьому сезоні.'],
    ['field-wide resistance outlook across the recorded years','Оцінено ризик резистентності для поля за всіма зафіксованими роками.'],
    ['a protection programme is documented for this season','Програма захисту для цього сезону задокументована.'],
    ['how much yield the protection programme saved or lost','Наскільки програма захисту зберегла або втратила врожайність.'],
    ['frequent inversion tillage across recorded history','У журналі зафіксовано частий оборотний обробіток ґрунту.'],
    ['tillage operations recorded in this field-season','Для цього поля й сезону зафіксовано операції обробітку ґрунту.'],
    ['soil reaction measurements of this field','Є вимірювання реакції ґрунту цього поля.'],
    ['soil acidity state','Оцінено стан кислотності ґрунту.'],
    ['whether soil reaction limited or helped THIS season','Перевірка, чи обмежувала або підтримувала реакція ґрунту саме цей сезон.'],
    ['critical-phase water exposure of this field-season','Оцінено водний режим критичної фази для цього поля й сезону.'],
    ['excess water penalty over the reference frontier peers','Додатковий негативний вплив водного стресу порівняно з референтними полями-аналогами.'],
    ['spatial support available for this field','Для поля доступні просторові дані.'],
    ['measured spread across soil zones','Виміряно відмінності показників між ґрунтовими зонами.'],
    ['material measured heterogeneity between soil zones','Виявлено суттєву виміряну неоднорідність між ґрунтовими зонами.'],
    ['a frequent practice is a VIOLATION of the tillage rule; it is not a measured compaction and not a quantified loss','Частий обробіток суперечить правилу практики, але це не є виміряним ущільненням і не є кількісно оціненою втратою.'],
    ['the spread is measured on soil, not on yield; the field conclusion is not transferred to every zone','Неоднорідність виміряна за ґрунтом, а не за врожайністю; висновок для поля не переноситься автоматично на кожну зону.'],
    ['differentiating without a measured zonal response may move cost without moving yield','Диференційоване управління без виміряного зонального відгуку може змінити витрати без приросту врожайності.'],
    ['placement can be changed next season; neither the placement nor the hybrid decision is evaluated here, because no cultivar catalogue and no controlled comparison exist','Розміщення можна змінити наступного сезону; придатність розміщення та вибір гібрида тут не оцінено, бо немає каталогу сортів і контрольованого порівняння.'],
    ['a different crop carries its own rotation and market constraints','Інша культура має власні обмеження сівозміни та ринку.'],
    ['sowing date and rate are fully controllable next season; neither their suitability nor the size of any response is established here','Строк і норма висіву керовані наступного сезону, але їх придатність і величину відгуку тут не встановлено.'],
    ['moving a date whose establishment came out clean risks the establishment it secured','Зміна строку, за якого сходи були без зафіксованих ризиків, може погіршити досягнуте формування посіву.'],
    ['a corrective application is possible next season; its response is evaluated separately from the historical gap and is not derived from it','Коригувальне внесення можливе наступного сезону; його відгук оцінюють окремо від історичного розриву, а не виводять із нього.'],
    ['correcting one element while another stays limiting may give no measurable response','Коригування одного елемента, коли інший лишається обмеженням, може не дати вимірюваного відгуку.'],
    ['the sequence is controllable; the size of the biological-pressure effect is not quantified in this product','Послідовність культур керована, але величину впливу біологічного тиску в продукті не кількісно оцінено.'],
    ['lengthening the interval constrains the cropping plan and the market mix','Подовження інтервалу обмежує план культур і ринковий мікс.'],
    ['the programme and the rotation of modes of action are fully controllable next season; the size of any yield response is not established','Програма захисту та чергування механізмів дії керовані наступного сезону, але величину відгуку врожайності не встановлено.'],
    ['narrowing the rotation raises selection pressure; widening it may cost more per hectare','Звуження чергування підвищує селекційний тиск; розширення може збільшити витрати на гектар.'],
    ['the tillage system is controllable; without a measured structural state the benefit of changing it is not quantified','Система обробітку керована, але без виміряного структурного стану ґрунту вигоду від її зміни не кількісно оцінено.'],
    ['reducing tillage changes residue, weed and establishment behaviour and may need other practices to change with it','Зменшення обробітку змінює роботу з рештками, бур’янами й формуванням посіву та може вимагати супутніх змін практик.'],
    ['rainfed: the deficit itself is not controllable; retention and crop choice are','Поле без зрошення: сам дефіцит вологи не керований, але керовані її збереження та вибір культури.'],
    ['residue and reduced tillage change weed and establishment behaviour','Рештки й зменшення обробітку змінюють поведінку бур’янів і формування посіву.'],
    ['the existing liming model applies to this field and returns \'вапнування не потрібне\'','Наявна модель вапнування застосовна до цього поля й показує: вапнування не потрібне.'],
    ['over-liming raises pH beyond the band and can depress micronutrient availability','Надмірне вапнування може підняти pH вище робочого діапазону та зменшити доступність мікроелементів.'],
    ['no measured per-zone yield and no uniform-versus-variable management contrast on this field: the gain from differentiating cannot be estimated, and soil variation alone does not establish it','Немає виміряної врожайності по зонах і контрольованого порівняння суцільного та диференційованого управління: вигоду від диференціації не можна оцінити, а сама неоднорідність ґрунту її не доводить.'],
  ]);
  const clientString = text => {
    const value=String(text||'').trim();
    if(!value || technicalClientValue(value))return '';
    if (clientTranslations.has(value)) return clientTranslations.get(value);
    // Do not silently convert an unrecognised source sentence into “no detail”.
    // Keep it as a clearly marked source statement: it is evidence, not a new
    // client-facing conclusion or a machine-state fallback.
    if (/[A-Za-z]{4,}/.test(value) && !/[А-ЯІЇЄҐа-яіїєґ]/.test(value)) {
      return `Пояснення джерела: ${value}`;
    }
    return value;
  };
  const apiText = value => {
    if (value === null || value === undefined || value === '') return '';
    if (typeof value === 'string') return clientString((screen03Labels[value] || value)
      .replaceAll('organic matter','органічна речовина')
      .replaceAll('Organic matter','Органічна речовина')
      .replaceAll('CEC','ЄКО')
      .replaceAll('P Bray','P за Bray')
      .replaceAll('no critical-phase water deficit detected','Дефіциту води у критичну фазу не виявлено')
      .replaceAll('at least one OTHER field with the same recorded hybrid and one with a different hybrid, same crop, same season','Потрібне щонайменше одне інше поле з таким самим записаним генотипом і одне з іншим; та сама культура й сезон')
      .replaceAll('no modelled pressure for this field-season','Для цього поля й сезону модельований водний тиск не встановлено')
      .replaceAll('this field is rainfed: the deficit itself is not a controllable action, and no sourced response function exists for moisture retention on this soil and climate','Поле без зрошення: дефіцит сам по собі не є керованою дією, а підтвердженої функції відгуку на утримання вологи для цього ґрунту й клімату немає')
      .replaceAll('excess water penalty over the reference frontier peers','Додатковий негативний вплив водного стресу порівняно з референтними полями-аналогами')
      .replaceAll('moa code:','Код механізму дії:')
      .replaceAll('moa group:','Група механізму дії:')
      .replaceAll('years in a row:','Років поспіль:')
      .replaceAll('share of years:','Частка років:')
      .replaceAll('state:','Стан:')
      .replaceAll('a protection programme is documented for this season - the programme is recorded, but with no scouting record and no efficacy function nothing about its effect on THIS season is established','Програму захисту зафіксовано для сезону, але без скаутингу та моделі ефективності її вплив на цей сезон не встановлено')
      .replaceAll('the laboratory did not state the extraction method, so the measured level cannot be matched to the calibration scale of the response curve','Лабораторія не вказала метод витяжки, тому результат не можна зіставити зі шкалою моделі відгуку')
      .replaceAll('the existing liming model applies to this field and returns \'без вапнування\'','Чинна модель вапнування застосовна до поля й повертає стан «без вапнування»')
      .replaceAll('no scouting record of actual pressure and no efficacy function for these products on these crops','Немає скаутингу фактичного тиску й функції ефективності для цих препаратів і культур')
      .replaceAll('no measured per-zone yield and no uniform-versus-variable management contrast on this field: the gain from differentiating cannot be estimated, and soil variation alone does not establish it','Немає виміряної врожайності за зонами та порівняння однакового й диференційованого управління: сама неоднорідність ґрунту не встановлює вигоду від диференціації')
      .replaceAll('a 2026 laboratory value is not treated as a directly measured state of an earlier season','Лабораторний вимір 2026 року описує поточний стан і не доводить стан у давнішому сезоні')
      .replaceAll('a protocol dated before this season','Потрібен протокол, датований до цього сезону')
      .replaceAll('a protocol dated before the season is what would turn these levels into historical evidence','Для історичного висновку потрібен протокол, датований до сезону')
      .replaceAll('a corrective application is a decision for the next season; the curve describes the level, not the product or the rate','Коригування — рішення на наступний сезон; оцінка стосується рівня показника, а не продукту чи норми внесення')
      .replaceAll('a corrective application is a future decision; the historical contribution is not quantified','Коригування стосується майбутнього сезону; історичний внесок не оцінено')
      .replaceAll('a corrective application is possible next season; its response is evaluated separately from the historical gap and is not derived from it','Коригування можливе в наступному сезоні; його умовний відгук оцінюється окремо від історичного недобору')
      .replaceAll('the response authority is PROVISIONAL and transferred','Модель відгуку перенесена й має попередній статус')
      .replaceAll('transferred: the response levels come from trials at other latitudes and on other soils; the file declares this itself','Модель перенесено з інших умов, тому це приблизна оцінка, яку слід перевірити локально')
      .replaceAll('correcting one element while another stays limiting may give no measurable response','Корекція одного елемента може не дати вимірного відгуку, якщо інший чинник лишається обмеженням')
      .replaceAll('the authority publishes one response level per indicator, not a distribution','Джерело подає один орієнтир відгуку для показника, без діапазону невизначеності')
      .replaceAll('assumes the laboratory value is on the same extraction scale the curve was calibrated on; the laboratory did not state the method','Метод витяжки не вказано, тому вимір не можна надійно зіставити зі шкалою моделі')
      .replaceAll('the scenario is a marked hypothesis: its response is not method-compatible, so it is not valued','Сценарій є дослідницькою гіпотезою: метод несумісний, тому оцінку у грн не показано')
      .replaceAll('the compared alternative has a negative signed result; the clipped positive zero is not a monetary assessment of that downside','Порівняна альтернатива має від’ємний результат; обрізаний до нуля можливий приріст не є грошовою оцінкою цього ризику')
      .replaceAll('the model-band sensitivity does not assess the recorded rate or an actionable change, so it has no canonical monetary value','Чутливість смуги моделі не оцінює записану норму чи конкретну дію, тому канонічної гривні тут немає')
      .replaceAll('this scenario is not eligible for canonical monetary valuation','Цей сценарій не допущений до канонічної грошової оцінки')
      .replaceAll('gross value of the physical yield shortfall at the same-crop reference price','Валова вартість фізичного недоотримання за ціною цієї культури'));
    if (typeof value === 'number' || typeof value === 'boolean') return String(value);
    if (Array.isArray(value)) return value.map(apiText).filter(Boolean).join(' · ');
    const preferred=['what','why_it_matters','why','detail','reason','caveat','state','element','indicator','measured','threshold','threshold_authority','applied_this_season_kg_per_ha','outlook','conditions','consequence','what_is_missing','register_only_note','sample_date','protocol_date','soil_evidence_temporal_class','time_scope'];
    const parts=preferred.map(k=>value[k]).filter(v=>v!==null&&v!==undefined&&v!=='').map(apiText).filter(Boolean);
    const ukrainianParts=parts.filter(part=>/[А-ЯІЇЄҐа-яіїєґ]/.test(part));
    if(ukrainianParts.length)return ukrainianParts.join(' · ');
    if(parts.length)return parts.join(' · ');
    return clientString(Object.entries(value).filter(([,v])=>typeof v==='string'||typeof v==='number'||typeof v==='boolean').map(([k,v])=>`${apiLabel(k)}: ${apiText(v)}`).filter(Boolean).join(' · '));
  };
  const ukrainianApiText = value => {
    const text=apiText(value);
    return /[А-ЯІЇЄҐа-яіїєґ]/.test(text)?text:'';
  };
  const clientEvidenceText = value => apiText(value)
    .replaceAll('moa code:','Код механізму дії:')
    .replaceAll('moa group:','Група механізму дії:')
    .replaceAll('years in a row:','Років поспіль:')
    .replaceAll('share of years:','Частка років:')
    .replaceAll('state:','Стан:')
    .replaceAll('a protection programme is documented for this season - the programme is recorded, but with no scouting record and no efficacy function nothing about its effect on THIS season is established','Програму захисту зафіксовано для сезону, але без скаутингу та моделі ефективності її вплив на цей сезон не встановлено')
    .replaceAll('how much yield the protection programme saved or lost · no scouting record and no efficacy model','Наскільки програма захисту зберегла або втратила врожай, не встановлено: немає запису скаутингу й моделі ефективності');
  const isApiNumber = value => value !== null && value !== undefined && Number.isFinite(Number(value));
  const clientUnit = value => String(value||'')
    .replaceAll('t/ha','т/га').replaceAll('c/ha','ц/га').replaceAll('kg/ha','кг/га');
  const apiNumber = (value, digits=2, unit='т/га') => isApiNumber(value) ? `${num(value,digits)} ${unit}` : 'Не встановлено';
  const signedApiNumber = (value, digits=2, unit='т/га') => {
    if(!isApiNumber(value))return 'Не встановлено';
    const n=Number(value), sign=n>0?'+':n<0?'−':'';
    return `${sign}${num(Math.abs(n),digits)} ${unit}`;
  };
  const actionDisplayNames = {
    'action.place_crop':'Розміщення культури в ротації',
    'action.select_hybrid':'Добір гібриду / сорту',
    'action.adjust_seeding_rate':'Коригування норми висіву',
    'action.adjust_sowing_date':'Коригування строку сівби',
    'action.assess_establishment':'Перевірка формування сходів',
    'action.correct_phosphorus':'Корекція фосфорного живлення',
    'action.correct_potassium':'Корекція калійного живлення',
    'action.correct_magnesium':'Корекція магнієвого живлення',
    'action.correct_sulfur':'Корекція сірчаного живлення',
    'action.liming':'Вапнування за підтвердженою потребою',
    'action.soil_sampling':'Уточнювальний відбір ґрунту',
    'action.adjust_rotation':'Коригування сівозміни',
    'action.evaluate_protection_efficacy':'Перевірка ефективності захисту',
    'action.rotate_moa':'Ротація механізмів дії',
    'action.scout_crop':'Скаутинг посіву',
    'action.adjust_tillage_system':'Коригування системи обробітку',
    'action.assess_soil_structure':'Оцінка структури ґрунту',
    'action.manage_field_traffic':'Керування польовим трафіком',
    'action.residue_management':'Управління рослинними рештками',
    'action.calibrate_application_equipment':'Калібрування техніки внесення',
  };
  const actionDisplayName = action => {
    const canonicalId=action?.action_id || action?.action;
    return actionDisplayNames[canonicalId] || apiText(action?.display_name) || apiText(action?.why) || 'Інструмент не названий';
  };
  const currentScreen03 = () => state.screen03.fieldId===state.field ? state.screen03 : {status:'idle'};
  const currentPayload = () => currentScreen03().payload || null;
  const sameCrop = (a,b) => String(a||'').toLocaleLowerCase('uk').replace(/[^\p{L}\p{N}]+/gu,'')===String(b||'').toLocaleLowerCase('uk').replace(/[^\p{L}\p{N}]+/gu,'');
  function analysisSeasons(p=profile(), payload=currentPayload()) {
    const history=(p?.сезони||[]).filter(row=>row.культура);
    const apiRows=payload?.seasons||[];
    // This navigation list never changes the completed-history index. API
    // crop reconciliation is authoritative for years present in the API.
    return [
      ...apiRows.map(row=>({рік:row.season,культура:row.crop})),
      ...history.filter(row=>!apiRows.some(api=>String(api.season)===String(row.рік))),
    ].sort((a,b)=>Number(b.рік)-Number(a.рік)||String(a.культура).localeCompare(String(b.культура),'uk'));
  }
  function synchronizeFromApiSeason(apiSeason) {
    if(!apiSeason)return;
    state.factorSeason=apiSeason.season;state.factorCrop=apiSeason.crop;
    state.screen03Season=apiSeason.season;state.screen03Crop=apiSeason.crop;
    const localRows=profile()?.сезони || [];
    const match=localRows.find(row=>String(row.рік)===String(apiSeason.season)&&sameCrop(row.культура,apiSeason.crop));
    state.seasonAlignment=match?'aligned':'api_only';
  }
  function synchronizeFromFactorSeason(value,crop) {
    const selected=analysisSeasons().find(row=>String(row.рік)===String(value)&&(!crop||sameCrop(row.культура,crop)));
    state.factorSeason=value;state.factorCrop=crop||selected?.культура||null;
    state.screen03Season=value;state.screen03Crop=state.factorCrop;
    const matches=(currentPayload()?.shared_selection?.events||[]).filter(e=>String(e.harvest_season)===String(value)&&sameCrop(e.crop,state.factorCrop));
    state.eventSelectionMode='EXPLICIT_EVENT';state.selectedEventId=matches.length===1?matches[0].production_event_id:null;
    const match=(currentPayload()?.seasons||[]).find(item=>String(item.season)===String(value)&&sameCrop(item.crop,state.factorCrop));
    if(match)synchronizeFromApiSeason(match);
    else state.seasonAlignment='factor_only';
  }
  function selectedApiSeason(payload=currentPayload()) {
    const seasons=payload?.seasons || [];
    if(payload?.shared_selection){
      const binding=selectedEventBinding(payload);
      if(!binding){state.seasonAlignment='factor_only';state.screen03Season='';state.screen03Crop='';state.factorSeason='';state.factorCrop='';return null;}
      state.screen03Season=binding.event.harvest_season;state.screen03Crop=binding.event.crop;
      state.factorSeason=state.screen03Season;state.factorCrop=state.screen03Crop;
      const selected=binding.season_index==null?null:seasons[binding.season_index];
      if(selected)synchronizeFromApiSeason(selected);else state.seasonAlignment='factor_only';
      return selected;
    }
    if(!seasons.length)return null;
    const wanted=seasons.find(item=>String(item.season)===String(state.screen03Season)&&(!state.screen03Crop||sameCrop(item.crop,state.screen03Crop)));
    if(wanted){synchronizeFromApiSeason(wanted);return wanted;}
    if(state.screen03Season!==null){state.seasonAlignment='factor_only';return null;}
    const first=seasons[0];synchronizeFromApiSeason(first);return first;
  }
  function selectedEventBinding(payload=currentPayload()) {
    if(!payload?.shared_selection)return null;
    const id=state.eventSelectionMode==='AUTO_LATEST_TERMINAL'
      ?payload.shared_selection.context?.production_event_id:state.selectedEventId;
    const matches=(payload.event_bindings||[]).filter(b=>b.event?.production_event_id===id);
    const events=(payload.shared_selection.events||[]).filter(e=>e.production_event_id===id);
    if(matches.length!==1||events.length!==1)return null;
    const binding=matches[0],event=binding.event,known=events[0];
    for(const key of ['farm_id','canonical_field_id','crop','harvest_season','input_snapshot_id'])
      if(event[key]!==known[key])return null;
    if(payload.farm!=null&&event.farm_id!==payload.farm)return null;
    if(payload.canonical_field_id!=null&&event.canonical_field_id!==payload.canonical_field_id)return null;
    if(payload.data_snapshot_id!=null&&event.input_snapshot_id!=null&&event.input_snapshot_id!==payload.data_snapshot_id)return null;
    if(binding.season_index!=null){
      if(!Number.isInteger(binding.season_index)||binding.season_index<0)return null;
      const season=payload.seasons?.[binding.season_index];
      if(!season||season.crop!==event.crop||String(season.season)!==String(event.harvest_season))return null;
    }
    return binding;
  }
  function d2MatchesSelectedEvent(projection,event) {
    const context=projection?.context;
    if(!context||context.crop!==event.crop||String(context.harvest_season)!==String(event.harvest_season))return false;
    for(const key of ['farm_id','canonical_field_id'])
      if(event[key]!=null&&context[key]!==event[key])return false;
    if(context.sowing_event_id!=null&&context.sowing_event_id!==event.production_event_id)return false;
    if(context.input_snapshot!=null&&event.input_snapshot_id!=null&&context.input_snapshot!==event.input_snapshot_id)return false;
    return true;
  }
  function selectedD2DirectionProjection(direction) {
    const projection=direction?.component_assessments?.d2_client_projection;
    if(!currentPayload()?.shared_selection)return projection;
    const binding=selectedEventBinding();
    return binding&&d2MatchesSelectedEvent(projection,binding.event)?projection:null;
  }
  function selectedD2(payload=currentPayload()) {
    if(!payload?.shared_selection)return payload?.d2_current;
    const binding=selectedEventBinding(payload);
    if(!binding)return {projection:{context:{canonical_field_id:state.field},J:{class:'UNKNOWN',explanation:'Обрану подію не підтверджено.'},cells:{}},selection_state:'INVALID_SELECTED_EVENT'};
    const season=binding.season_index==null?null:payload.seasons?.[binding.season_index];
    const direction=season?.directions?.find(d=>d.direction_key==='sowing');
    const projection=direction?.component_assessments?.d2_client_projection||binding.d2_projection;
    if(!projection||!d2MatchesSelectedEvent(projection,binding.event))return {selection_state:'UNSUPPORTED_EVENT_VIEW',projection:{context:binding.event,
      J:{class:'UNKNOWN',explanation:'Оцінка для обраної події недоступна.'},cells:{}}};
    return {projection,
      selection_state:'SELECTED',is_current:!state.assessmentRevision&&state.eventSelectionMode==='AUTO_LATEST_TERMINAL'};
  }
  function screen03Reason(raw) {
    return apiText(raw?.reason || raw?.причина || raw?.чому || raw?.error || raw?.помилка || raw?.стан) || 'Поглиблена оцінка для цього поля не доступна.';
  }
  // ── ПЕРЕРАХУНОК З ЕКРАНА (план робочого фактора, B7) ──────────────────
  // Відкриття поля не рахує мовчки: якщо розрахунку в памʼяті немає або
  // дані змінились після нього, тут жовта смуга й одна кнопка.
  let recalcRunning=false;
  function recalcNeeded(payload){
    const rev=payload?.assessment_revision||{};
    const st=payload?.atoms_projection?.recalculation?.state;
    return rev.freshness==='STALE_NOT_RECALCULATED_IN_THIS_SESSION'||st==='STALE_INPUTS_CHANGED';
  }
  function recalcBannerMarkup(payload, never=false){
    if(recalcRunning)return `<div class="е03-recalc-banner running"><b>Перераховую…</b><span>База з історії → еталон → поля → атоми. Це кілька хвилин; екран оновиться сам.</span></div>`;
    if(!never&&!recalcNeeded(payload))return '';
    const changed=(payload?.atoms_projection?.recalculation?.changed_since_last||[]).map(x=>({prices:'ціни',weather_daily:'погода',weather_30_years:'норма погоди',data_revision:'дані господарства',calculation_code:'код розрахунку',code_commit:'версія програми',input_snapshot:'знімок даних'}[x]||x));
    const why=never?'Поле ще не розраховано.':changed.length?`Після розрахунку змінилось: ${changed.join(', ')}. Показано попередній розрахунок.`:'Показано збережений розрахунок — у цьому сеансі перерахунку ще не було.';
    return `<div class="е03-recalc-banner"><b>${esc(why)}</b><button type="button" data-f03-recalc="1">Прийняти й перерахувати</button></div>`;
  }
  async function startRecalc(){
    if(recalcRunning)return;
    recalcRunning=true;refreshProfile();
    const farm=new URLSearchParams(location.search).get('господарство')||undefined;
    try{
      await fetch('/api/перерахувати',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({господарство:farm,підпис:'Прийняти й перерахувати · екран 03',хто:'консультант'})});
      const q=farm?`?господарство=${encodeURIComponent(farm)}`:'';
      for(let i=0;i<400;i++){
        await new Promise(r=>setTimeout(r,3000));
        const st=await fetch(`/api/перерахунок-стан${q}`).then(r=>r.json()).catch(()=>null);
        if(st&&!st.running)break;
      }
    }finally{
      recalcRunning=false;screen03Cache.clear();refreshAssessment();
    }
  }
  function loadScreen03(fieldId) {
    if(!fieldId)return;
    if(state.screen03.fieldId===fieldId && state.screen03.status==='loading')return;
    const revision=state.assessmentRevision;
    const cacheKey=revision?`${fieldId}|${revision}`:fieldId;
    const cached=screen03Cache.get(cacheKey);
    if(cached){
      const changed=state.screen03.fieldId!==fieldId || state.screen03.payload!==cached.payload || state.screen03.status!==cached.status;
      state.screen03={...cached,fieldId,requestId:state.screen03.requestId};
      if(cached.payload)selectedApiSeason(cached.payload);
      if(changed)refreshProfile();
      return;
    }
    const requestId=state.screen03.requestId+1;
    state.screen03={fieldId,status:'loading',payload:null,reason:'',requestId};
    const query=new URLSearchParams({поле:revision?(state.assessmentField||fieldId):fieldId});
    const farm=new URLSearchParams(location.search).get('господарство'); if(farm)query.set('господарство',farm);
    if(revision)query.set('ревізія',revision);
    fetch(`/api/${revision?'екран-03-історія':'екран-03-поле'}?${query.toString()}`,{headers:{Accept:'application/json'}})
      .then(response=>response.ok ? response.json() : Promise.reject(new Error(`HTTP ${response.status}`)))
      .then(raw=>{
        if(state.screen03.requestId!==requestId || state.field!==fieldId)return;
        const payload=raw?.екран_03 || null;
        const next=payload ? {status:'ready',payload,reason:''} : {status:'unavailable',payload:null,reason:screen03Reason(raw)};
        screen03Cache.set(cacheKey,next); state.screen03={...next,fieldId,requestId};
        if(payload)selectedApiSeason(payload); refreshProfile();
      })
      .catch(error=>{
        if(state.screen03.requestId!==requestId || state.field!==fieldId)return;
        state.screen03={fieldId,status:'error',payload:null,reason:`Не вдалося завантажити оцінку: ${error.message}`,requestId}; refreshProfile();
      });
  }
  function refreshAssessment(revision=null) {
    if(!state.field)return;
    state.assessmentField=currentPayload()?.canonical_field_id||state.assessmentField||state.field;
    state.assessmentRevision=revision;
    if(revision)state.tab='money';
    else {screen03Cache.clear();state.assessmentHistory=null;}
    state.screen03={fieldId:null,status:'idle',payload:null,reason:'',requestId:state.screen03.requestId+1};
    loadScreen03(state.field);refreshProfile();
  }
  async function loadAssessmentHistory() {
    const fieldId=currentPayload()?.canonical_field_id||state.field;
    const selectedField=state.field;
    const marker={fieldId,status:'loading',rows:[]};state.assessmentHistory=marker;refreshProfile();
    const query=new URLSearchParams({поле:fieldId});
    const farm=params.get('господарство');if(farm)query.set('господарство',farm);
    try {
      const response=await fetch(`/api/екран-03-історія?${query}`,{headers:{Accept:'application/json'}});
      if(!response.ok)throw new Error('history unavailable');
      const raw=await response.json();
      if(state.field!==selectedField||state.assessmentHistory!==marker)return;
      if(!raw.є)throw new Error('history unavailable');
      state.assessmentHistory={fieldId,status:'ready',rows:raw.revisions||[]};
    } catch (_) {
      if(state.field!==selectedField||state.assessmentHistory!==marker)return;
      state.assessmentHistory={fieldId,status:'error',rows:[]};
    }
    refreshProfile();
  }
  function selectedAssessmentExport() {
    const payload=currentPayload(),binding=selectedEventBinding(payload);
    if(currentScreen03().status!=='ready'||!binding)return null;
    const d2=selectedD2(payload);
    if(d2.selection_state!=='SELECTED')return null;
    const descriptor=payload.assessment_revision||null;
    if(state.assessmentRevision&&descriptor?.revision_id!==state.assessmentRevision)return null;
    const season=binding.season_index==null?null:payload.seasons[binding.season_index];
    // Capture exactly the displayed revision and logical event synchronously.
    // No request or default-to-latest fallback can replace this selection.
    return JSON.parse(JSON.stringify({
      // v2: експорт несе походження САМЕ обраної оцінки — воно лежить
      // у descriptor.provenance і належить прогону, який її порахував,
      // а не застосунку, що її сьогодні вивантажує. Для архівної оцінки
      // це провенанс її ревізії; для записів старої схеми — явна
      // відсутність, не сьогоднішній SHA.
      schema:'fieldfactor.selected-assessment-export/v2',
      exported_at:new Date().toISOString(),
      assessment_mode:state.assessmentRevision?'ARCHIVED':'CURRENT_DISPLAYED',
      assessment_revision:descriptor,source_revision:payload.source_revision||null,
      provenance:descriptor?.provenance||{code_commit:null,method_version:null,
        code_commit_state:'UNKNOWN_NOT_RECORDED_BY_THIS_SCHEMA'},
      provenance_is_of_the_run_that_produced_the_assessment:true,
      input_snapshot_id:payload.data_snapshot_id||binding.event.input_snapshot_id||null,
      selection_mode:state.eventSelectionMode,selected_event:binding.event,
      season_assessment:season,d2_projection:d2.projection,
      notes:{scope:'Оцінка однієї обраної виробничої події у показаній версії даних.',
        money:'Умовний валовий ефект. Чотири читання незалежні й не підсумовуються.',
        missing:'null означає відсутнє значення; числовий нуль збережено як 0.',
        archive:'Час збереження оцінки не є датою внесення польових фактів.'}
    }));
  }
  function downloadSelectedAssessment() {
    const snapshot=selectedAssessmentExport();if(!snapshot)return;
    const blob=new Blob([JSON.stringify(snapshot,null,2)+'\n'],{type:'application/json;charset=utf-8'});
    const url=URL.createObjectURL(blob),link=document.createElement('a');
    link.href=url;link.download='FieldFactor-selected-assessment.json';
    document.body.appendChild(link);link.click();link.remove();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  function assessmentHistoryMarkup() {
    const revision=currentPayload()?.assessment_revision;
    const stamp=revision?.recorded_at;
    const title=state.assessmentRevision?'Архівна оцінка · лише перегляд':'Поточна оцінка';
    const history=state.assessmentHistory;
    return `<section class="е03-api-state" data-assessment-history><b>${title}</b>${stamp?`<p>Оцінку збережено: ${esc(stamp)}. Це час збереження оцінки, а не дата внесення польових фактів.</p>`:''}${revision?.state==='ASSESSMENT_ARCHIVE_WRITE_FAILED'?'<p>Поточну оцінку обчислено, але її архівну копію зберегти не вдалося.</p>':''}${state.assessmentRevision?'<p>Показані значення, метод і ціни збереженої версії.</p>':''}<button data-f03-refresh="1">${state.assessmentRevision?'Повернутися до поточних даних':'Оновити дані'}</button> <button data-f03-history="1">Збережені оцінки</button>${selectedAssessmentExport()?' <button data-f03-export="1">Зберегти оцінку обраної події (JSON)</button>':''}${history?.status==='loading'?'<p>Завантажую перелік…</p>':history?.status==='error'?'<p>Архів оцінок зараз недоступний.</p>':history?.status==='ready'?`<p>Версії оцінок не додаються до кількості виробничих подій.</p>${history.rows.length?history.rows.map(r=>`<button data-f03-revision="${esc(r.revision_id)}">${esc(r.recorded_at)} · відкрити оцінку</button>`).join(' '):'<p>Збережених оцінок ще немає.</p>'}`:''}</section>`;
  }
  let freshnessProbeRunning=false;
  async function checkAssessmentFreshness() {
    if(freshnessProbeRunning||state.assessmentRevision||!state.field||state.screen03.status!=='ready')return;
    if(typeof С!=='undefined'&&С.екран!=='03')return;
    const fieldId=state.field, requestId=state.screen03.requestId;
    const previous=currentPayload()?.source_revision;
    if(!previous)return;
    freshnessProbeRunning=true;
    const query=new URLSearchParams();const farm=params.get('господарство');if(farm)query.set('господарство',farm);
    try {
      const response=await fetch(`/api/екран-03-стан?${query}`,{headers:{Accept:'application/json'}});
      const raw=response.ok?await response.json():null;
      if(state.field===fieldId&&state.screen03.requestId===requestId&&!state.assessmentRevision&&raw?.є&&raw.source_revision!==previous)refreshAssessment();
    } catch (_) { /* A failed probe is not evidence that source facts changed. */ }
    finally {freshnessProbeRunning=false;}
  }
  function screen03StatusMarkup(compact=false) {
    const api=currentScreen03();
    if(api.status==='loading'||api.status==='idle')return `<div class="е03-api-state loading">Завантажую поглиблену оцінку поля…</div>`;
    if(api.status==='unavailable'&&/ще не розраховано/.test(api.reason||''))return recalcBannerMarkup(null,true);
    if(api.status==='unavailable')return `<div class="е03-api-state unavailable"><b>Поглиблена оцінка недоступна</b><p>${esc(api.reason)}</p><small>Базове досьє поля залишається доступним. Значення не підставлені.</small></div>`;
    if(api.status==='error')return `<div class="е03-api-state error"><b>Дані Screen 03 не завантажилися</b><p>${esc(api.reason)}</p><small>Попередні значення не показуються як актуальні.</small></div>`;
    return compact ? '' : `<div class="е03-api-state ready">Поглиблена оцінка поля оновлена.</div>`;
  }
  function seasonPickerMarkup(payload, selected) {
    if(payload?.shared_selection){
      const binding=selectedEventBinding(payload);
      return `<div class="е03-season-picker" role="group" aria-label="Виробнича подія"><span>Спільна подія всіх пелюсток</span><button data-f03-current="true" aria-pressed="${state.eventSelectionMode==='AUTO_LATEST_TERMINAL'}">Актуальна</button>${payload.shared_selection.events.map(e=>`<button data-f03-event="${esc(e.production_event_id)}" aria-pressed="${binding?.event.production_event_id===e.production_event_id}">${esc(e.harvest_season)} · ${esc(e.crop)}</button>`).join('')}</div>`;
    }
    const seasons=payload?.seasons||[];
    if(!seasons.length)return '';
    return `<div class="е03-season-picker" role="group" aria-label="Сезон аналізу"><span>Сезон / культура</span>${seasons.map(item=>`<button data-f03-api-season="${esc(item.season)}" data-f03-api-crop="${esc(item.crop)}" aria-pressed="${item===selected}">${esc(item.season)} · ${esc(item.crop||'культура не вказана')}</button>`).join('')}</div>`;
  }
  function seasonAlignmentMarkup() {
    if(state.seasonAlignment==='aligned'||state.seasonAlignment==='unresolved')return '';
    const apiOnly=state.seasonAlignment==='api_only';
    const text=apiOnly
      ? 'Вибраний сезон доступний для аналізу поля. Історичний індекс залишається у своєму підтвердженому періоді. Погодний контекст показано лише для вибраної культури й року, якщо відповідний рядок є.'
      : 'Для вибраної культури й року поглибленої оцінки немає. Результат іншого сезону не підставляється.';
    return `<div class="е03-scope-notice"><b>${apiOnly?'Окремий сезон аналізу.':'Оцінка сезону недоступна.'}</b> ${text}</div>`;
  }
  function signedYieldMarkup() {
    const payload=currentPayload();
    if(!payload)return screen03StatusMarkup();
    const season=selectedApiSeason(payload); if(!season)return `${seasonPickerMarkup(payload,null)}${seasonAlignmentMarkup()}<div class="е03-api-state unavailable">Для вибраної культури й сезону поглибленої оцінки немає.</div>`;
    const y=season.signed_yield||{};
    const referenceStatus=apiText(y.reference_status||y.reference_class)||'не встановлено';
    const referenceBasis=apiText(y.reference_basis)||(isApiNumber(y.reference_t_ha)?'Основа референсу не передана':'Придатний еталон для поточного знімка даних не встановлено');
    const reconciliation=season.crop_reconciliation;
    const cropNotice=reconciliation?.state==='SOURCE_CONFLICT_RESOLVED'
      ?`<p class="е03-scope-notice">Культуру узгоджено за збереженим рішенням: у початковій історії — ${esc(reconciliation.raw_crop||'не вказана')}, для розрахунку — ${esc(reconciliation.crop||season.crop)}. Початкові записи збережено.${reconciliation.inferred_harvest_date?' Уточнена дата збирання є припущенням, не зафіксованим фактом.':''}</p>`:'';
    const deviation=y.signed_deviation_t_ha;
    const referenceReady=isApiNumber(y.actual_yield_t_ha) && isApiNumber(y.reference_t_ha) && isApiNumber(deviation);
    const deviationClass=!referenceReady?'unknown':Number(deviation)>0?'positive':Number(deviation)<0?'negative':'neutral';
    const deviationTitle=!referenceReady?'Порівняння не встановлено':Number(deviation)>0?'Вище поточного досяжного референсу':Number(deviation)<0?'Нижче поточного досяжного референсу':'На рівні поточного досяжного референсу';
    const history=season.historical_attribution||{};
    const p2ProvisionalNotice=history.state==='P2_SOURCE_PROVISIONAL_NOT_CANONICAL'
      ?'<div class="е03-scope-notice">Джерельний фізичний розклад P2 збережено лише як діагностику. Сувору історичну атрибуцію не підтверджено: Y4, факт урожаю або початковий недобір ще не звірені. Ці тонни не є підтвердженою бронню причин чи грошима.</div>'
      :'';
    const metrics=[
      mini('Фактична врожайність',apiNumber(y.actual_yield_t_ha),'дані сезону'),
      mini('Досяжний референс',apiNumber(y.reference_t_ha),referenceStatus),
      mini('Підписане відхилення',signedApiNumber(deviation),deviationTitle,`е03-yield-${deviationClass}`),
      !referenceReady ? mini('Результат проти референсу','Не встановлено','без референсу немає shortfall чи outperformance')
        : Number(deviation)<0 ? mini('Фізичне недоотримання',apiNumber(y.shortfall_t_ha),'лише для від’ємного відхилення','alert')
        : Number(deviation)>0 ? mini('Перевищення референсу',apiNumber(y.outperformance_t_ha),'це не є «від’ємною втратою»','е03-yield-positive')
        : mini('Результат проти референсу','0,00 т/га','за цим референсом результат без відхилення'),
    ].join('');
    const historical=[
      isApiNumber(history.strict_attributed_t_ha)?`<span>${apiLabel('strict_attributed_t_ha')}: <b>${apiNumber(history.strict_attributed_t_ha)}</b></span>`:'',
      isApiNumber(history.strict_unattributed_t_ha)?`<span>${apiLabel('strict_unattributed_t_ha')}: <b>${apiNumber(history.strict_unattributed_t_ha)}</b></span>`:'',
    ].filter(Boolean).join('');
    return `<section class="е03-result"><div class="е03-result-head"><div><h3>Результат сезону</h3><p>${esc(season.crop||'Культура не вказана')} · ${esc(season.season)} · ${esc(referenceBasis)}</p></div><span class="е03-status ${deviationClass}">${esc(deviationTitle)}</span></div>${seasonPickerMarkup(payload,season)}${seasonAlignmentMarkup()}${cropNotice}<div class="е03-result-grid">${metrics}</div><div class="е03-result-meta"><span>Статус референсу: <b>${esc(referenceStatus)}</b></span><span>Впевненість: <b>${esc(apiText(y.reference_confidence)||'не оцінена')}</b></span></div>${historical?`<div class="е03-physical-ledger"><b>Історична фізична атрибуція</b>${historical}<small>Це фізичний розподіл недоотримання, а не майбутня вигода чи гроші.</small></div>`:''}${p2ProvisionalNotice}${valuationMarkup(season)}${coverageMarkup(payload,season)}</section>`;
  }
  function evidenceMarkup(title, values, tone) {
    if(!Array.isArray(values)||!values.length)return '';
    return `<section class="е03-api-evidence ${tone}"><h4>${esc(title)}</h4><ul>${values.map(item=>`<li>${esc(clientEvidenceText(item)||'Без деталізації')}</li>`).join('')}</ul></section>`;
  }
  const observationLabels = {
    sowing_date:'Дата сівби', sowing_date_source:'Походження дати сівби', sowing_date_is_recorded_fact:'Дата сівби документована', seeding_rate:'Норма висіву', seeding_rate_text:'Норма висіву',
    applied_kg_per_ha:'Внесено за журналом', measured:'Виміряний стан', protocol_date:'Дата протоколу', measured_before_target_season:'Вимір до сезону', soil_evidence_temporal:'Часова межа ґрунтових даних',
    application_events:'Зареєстровані застосування', pesticide_events:'Операції захисту', events_by_class:'Класи препаратів', active_ingredient_rows:'Діючі речовини', rate_is_a_measured_applied_dose:'Норма внесення за журналом', scope:'Охоплення запису захисту', time_scope:'Часовий обсяг',
    operations:'Операції обробітку', seasons_with_a_tillage_record_up_to_this_season:'Сезони з записом обробітку', bulk_density_measured:'Щільність ґрунту виміряна', slope_deg:'Схил', soil_texture:'Текстура ґрунту',
    critical_phase_days:'Дні критичної фази', critical_phase_start:'Початок критичної фази', critical_phase_end:'Кінець критичної фази', critical_phase_eta_etc:'Водний баланс критичної фази', whole_season_eta_etc:'Водний баланс сезону',
    measured_soil_zones:'Виміряні ґрунтові зони', by_indicator:'Розкид за показниками', unique_zone_ids:'Унікальні зони', spatial_support_class:'Просторова опора',
    zones_sampled:'Відібрані зони', ph_water:'pH у воді', ph_kcl:'pH KCl', buffer_ph:'Буферний pH', cec:'ЄКО', ph_method:'Метод pH', ph_depth:'Глибина відбору',
  };
  const observationLabel = key => observationLabels[key] || apiLabel(key);
  function factValue(value) {
    if(value===null||value===undefined||value==='')return '';
    if(typeof value==='boolean')return value?'так':'ні';
    if(typeof value==='number')return num(value,2);
    if(typeof value==='string')return apiText(value);
    if(Array.isArray(value))return value.slice(0,3).map(item=>factValue(item)).filter(Boolean).join(' · ');
    return apiText(value);
  }
  function observationFactsMarkup(direction) {
    const observations=direction?.observations||[];
    if(!observations.length)return '';
    const allowed=new Set(['sowing_date','sowing_date_source','sowing_date_is_recorded_fact','seeding_rate','seeding_rate_text','applied_kg_per_ha','measured','protocol_date','measured_before_target_season','soil_evidence_temporal','application_events','pesticide_events','events_by_class','active_ingredient_rows','rate_is_a_measured_applied_dose','scope','time_scope','operations','seasons_with_a_tillage_record_up_to_this_season','bulk_density_measured','slope_deg','soil_texture','critical_phase_days','critical_phase_start','critical_phase_end','critical_phase_eta_etc','whole_season_eta_etc','measured_soil_zones','by_indicator','unique_zone_ids','spatial_support_class','zones_sampled','ph_water','ph_kcl','buffer_ph','cec','ph_method','ph_depth']);
    const cards=[];
    observations.forEach(observation=>{
      Object.entries(observation||{}).forEach(([key,value])=>{
        if(!allowed.has(key))return;
        const shown=factValue(value); if(!shown)return;
        cards.push(`<div><small>${esc(observationLabel(key))}</small><b>${esc(shown)}</b></div>`);
      });
    });
    const facts=cards.slice(0,10).join('');
    const summaries=observations.map(item=>apiText(item.what)).filter(text=>/[А-ЯІЇЄҐа-яіїєґ]/.test(text));
    const provenance=observations.map(item=>apiText({origin_type:item.origin_type, scope:item.scope, time_scope:item.time_scope})).filter(Boolean).join(' · ');
    return `<section class="е03-field-facts"><h4>Факти поля та виконані операції</h4>${summaries.length?`<p>${esc(summaries.join(' · '))}</p>`:''}${facts?`<div class="е03-fact-list">${facts}</div>`:'<p>У цьому напрямі API не передав окремих фактичних значень.</p>'}<details class="е03-provenance"><summary>Походження та межі факту</summary><p>${esc(provenance||'Походження не деталізовано у клієнтській формі.')}</p></details></section>`;
  }
  function scopeNoticeMarkup(direction) {
    const observations=direction?.observations||[];
    const hasSoilContext=['nutrition','liming','precision'].includes(direction?.direction_key);
    const soil=observations.find(item=>item?.protocol_date || item?.soil_evidence_temporal || item?.field_level_observation_repeated_across_seasons);
    const unknownText=(direction?.unknown_evidence||[]).map(apiText).join(' ').toLocaleLowerCase('uk');
    const historicalNotEstablished=soil && (soil.measured_before_target_season===false || soil.independent_per_season_evidence===false || /this season|не встановлено|not dated/.test(unknownText));
    if(hasSoilContext && soil && historicalNotEstablished)return `<div class="е03-scope-notice"><b>Межа інтерпретації.</b> Стан поля за вимірюванням ${esc(soil.protocol_date||'дата не передана')}. Вплив на вибраний історичний сезон не встановлено.</div>`;
    if(direction?.direction_key==='protection' && observations.length)return `<div class="е03-scope-notice"><b>Межа інтерпретації.</b> Записи застосувань відносяться до сезону; outlook резистентності може бути польовим за кілька років. Ефективність захисту та історичний вплив не виводяться лише з факту внесення.</div>`;
    if(direction?.direction_key==='sowing' && observations.length){const documented=observations.some(item=>item?.sowing_date_is_recorded_fact===true);return `<div class="е03-scope-notice"><b>Дата сівби.</b> ${documented?'Документований факт у журналі.':'Виведена з наявного джерела; не є підтвердженим вердиктом оптимальності.'}</div>`;}
    return '';
  }
  function quantityValue(value) {
    if(value===null||value===undefined)return 'Не розраховано';
    if(typeof value==='boolean')return value?'так':'ні';
    return isApiNumber(value)?num(value,2):apiText(value);
  }
  function quantityMeta(entry) {
    return `${esc(apiText(entry.status)||'стан не передано')} · ${esc(apiText(entry.evidence_level)||'рівень доказу не передано')}`;
  }
  function quantityCard(key, entry) {
    const value=entry?.value;
    return `<article class="е03-quantity ${String(entry?.status||'').toLowerCase()}"><small>${esc(apiLabel(key))}</small><b>${esc(quantityValue(value))}${value!==null&&value!==undefined&&entry?.unit?` ${esc(clientUnit(entry.unit))}`:''}</b><em>${quantityMeta(entry||{})}</em>${entry?.why||entry?.obstruction?`<span>${esc(apiText(entry.why)||apiText(entry.obstruction))}</span>`:''}${entry?.method||entry?.source||entry?.uncertainty?`<details><summary>Метод і межі</summary><p>${esc([apiText(entry.method),apiText(entry.source),apiText(entry.uncertainty)].filter(Boolean).join(' · ')||'Не передано')}</p></details>`:''}</article>`;
  }
  function simpleFactCard(key, value) {
    if(value===null||value===undefined||value==='')return '';
    return `<article class="е03-quantity fact"><small>${esc(apiLabel(key))}</small><b>${esc(quantityValue(value))}</b><em>Факт або контекст поля</em></article>`;
  }
  function indicatorMarkup(indicator, valueRecords={}) {
    const compatibility=indicator?.extraction_compatibility||{};
    const compatible=compatibility.method_compatible;
    const lossRecord=valueRecords[`${indicator?.indicator}_diagnostic_loss`];
    const loss=lossRecord
      ? lossRecord.value===null||lossRecord.value===undefined
        ? `<span>Модельоване діагностичне недоотримання: <b>не розраховано</b> · ${esc(apiText(lossRecord.why)||apiText(lossRecord.obstruction)||'причину не передано')}</span>`
        : `<span>Модельоване діагностичне недоотримання: <b>${esc(quantityValue(lossRecord.value))} ${esc(clientUnit(lossRecord.unit))}</b> · ${quantityMeta(lossRecord)}</span>`
      : isApiNumber(indicator?.diagnostic_loss_c_ha) ? `<span>Модельоване діагностичне недоотримання: <b>${esc(quantityValue(indicator.diagnostic_loss_c_ha))} ц/га</b></span>` : '';
    return `<article class="е03-quantity ${compatible===false?'blocked_with_reason':'indicator'}"><small>${esc(apiText(indicator?.indicator_name)||apiText(indicator?.indicator)||'Показник')}</small><b>${esc(quantityValue(indicator?.measured))}${indicator?.measured!==null&&indicator?.measured!==undefined&&indicator?.measured_unit?` ${esc(indicator.measured_unit)}`:''}</b><em>Факт вимірювання · ${esc(apiText(indicator?.extraction)||'метод не передано')}</em><span>Критичний рівень: ${esc(quantityValue(indicator?.critical_level))}${indicator?.critical_level!==null&&indicator?.critical_level!==undefined&&indicator?.measured_unit?` ${esc(indicator.measured_unit)}`:''}</span><span>Відносна врожайність: ${esc(quantityValue(indicator?.relative_yield))} · перенесена діагностика</span>${loss}${compatible===false?`<span class="е03-quantity-warning">Метод несумісний: це дослідницька гіпотеза, не причина і не готова дія. ${esc(apiText(compatibility.why))}</span>`:''}<details><summary>Метод, джерело і межі</summary><p>${esc([apiText(indicator?.critical_level_origin),apiText(indicator?.curve),apiText(indicator?.authority_status),apiText(indicator?.transferability),...(indicator?.sources||[])].filter(Boolean).join(' · ')||'Не передано')}</p></details></article>`;
  }
  function objectFactsMarkup(title, facts) {
    if(!facts || typeof facts!=='object' || Array.isArray(facts))return '';
    const entries=Object.entries(facts).filter(([,value])=>value!==null&&value!==undefined&&value!=='');
    if(!entries.length)return '';
    return `<div class="е03-quantity-subgroup"><h5>${esc(title)}</h5><div class="е03-quantity-grid">${entries.map(([key,value])=>simpleFactCard(key,value)).join('')}</div></div>`;
  }
  function precisionSpreadMarkup(spread) {
    if(!spread || typeof spread!=='object')return '';
    const rows=Object.entries(spread).filter(([,row])=>row&&typeof row==='object');
    if(!rows.length)return '';
    return `<div class="е03-quantity-subgroup"><h5>Зональна різниця за показниками</h5><div class="е03-spread-list">${rows.map(([indicator,row])=>`<article><b>${esc(apiLabel(indicator))}</b><span>${esc(quantityValue(row.min))}–${esc(quantityValue(row.max))}</span><small>${esc(quantityValue(row.zones))} зон · медіана ${esc(quantityValue(row.median))} · розмах ${esc(quantityValue(row.spread))}</small></article>`).join('')}</div></div>`;
  }
  function quantitiesMarkup(direction) {
    const quantities=direction?.quantities||{};
    const entries=Object.entries(quantities).filter(([,entry])=>entry && typeof entry==='object' && !Array.isArray(entry) && ('value' in entry || 'status' in entry));
    const directFactKeys=new Set(['hybrid_recorded','crop','sowing_date_is_a_recorded_fact','sowing_date_source','rotation_rule_verdict_owner','rate_is_a_measured_applied_dose','this_season_tillage','zonal_correction_scenario_requires']);
    const primitive=Object.entries(quantities).filter(([key,value])=>directFactKeys.has(key)&&value!==null&&value!==undefined&&value!=='');
    const valueRecords=quantities.values||{};
    const valueEntries=Object.entries(valueRecords).filter(([,entry])=>entry&&typeof entry==='object'&&('value' in entry||'status' in entry));
    const indicators=Array.isArray(quantities.indicators)?quantities.indicators:[];
    const direct=[...entries.map(([key,entry])=>quantityCard(key,entry)),...primitive.map(([key,value])=>simpleFactCard(key,value))];
    const blocks=[];
    if(direct.length)blocks.push(`<div class="е03-quantity-grid">${direct.join('')}</div>`);
    const acidityValueKeys=new Set(['theoretical_requirement','measured_exchangeable_acidity','authority_threshold','relative_yield_now','diagnostic_loss']);
    const standaloneValues=valueEntries.filter(([key])=>!indicators.some(indicator=>key.startsWith(`${indicator.indicator}_`))&&!(quantities.acidity_response&&acidityValueKeys.has(key)));
    if(standaloneValues.length)blocks.push(`<div class="е03-quantity-subgroup"><h5>Виміряні та модельовані показники</h5><div class="е03-quantity-grid">${standaloneValues.map(([key,entry])=>quantityCard(key,entry)).join('')}</div></div>`);
    if(indicators.length)blocks.push(`<div class="е03-quantity-subgroup"><h5>Показники живлення: вимірювання, критичний рівень і діагностика</h5><div class="е03-quantity-grid">${indicators.map(indicator=>indicatorMarkup(indicator,valueRecords)).join('')}</div></div>`);
    if(quantities.acidity_response)blocks.push(`<div class="е03-quantity-subgroup"><h5>Кислотність: вимірювання та діагностичний відгук</h5><div class="е03-quantity-grid">${indicatorMarkup(quantities.acidity_response)}</div></div>`);
    if(quantities.theoretical_requirement_caco3_kg_ha!==undefined||quantities.requirement_interval_caco3_kg_ha!==undefined)blocks.push(`<div class="е03-quantity-subgroup"><h5>Теоретична потреба у вапнуванні</h5><div class="е03-quantity-grid">${simpleFactCard('theoretical_requirement_caco3_kg_ha',quantities.theoretical_requirement_caco3_kg_ha)}${simpleFactCard('requirement_interval_caco3_kg_ha',quantities.requirement_interval_caco3_kg_ha)}${simpleFactCard('liming_required',quantities.liming_required)}${simpleFactCard('liming_model_status',quantities.liming_model_status)}${simpleFactCard('liming_model_basis',quantities.liming_model_basis)}${simpleFactCard('rate_source',quantities.rate_source)}${simpleFactCard('rate_authority',quantities.rate_authority)}</div></div>`);
    if(quantities.spread_by_indicator)blocks.push(precisionSpreadMarkup(quantities.spread_by_indicator));
    if(quantities.events_by_class)blocks.push(objectFactsMarkup('Операції захисту за класами',quantities.events_by_class));
    if(quantities.applications_per_mode_of_action_this_season)blocks.push(objectFactsMarkup('Застосування за механізмом дії',quantities.applications_per_mode_of_action_this_season));
    if(!blocks.length)return '';
    return `<section class="е03-quantities"><h4>Фактичні виміри й розраховані індикатори</h4><p class="е03-quantity-legend">A — факт поля; B — перенесена діагностика / сценарій; C — строга історична атрибуція. Нуль показано лише коли він розрахований.</p>${blocks.join('')}</section>`;
  }
  function scenarioMarkup(direction) {
    // Owner v2 diagnoses the recorded rate. The earlier endpoint-to-endpoint
    // sensitivity remains in audit payloads, not as a proposed farm action.
    const ownerV2=direction?.component_assessments?.rate_expert_response?.owner_matrix_version;
    const scenarios=(Array.isArray(direction?.conditional_scenarios)?direction.conditional_scenarios:[])
      .filter(s=>!(ownerV2&&s.component==='SEEDING_DENSITY'&&s.channel==='MODEL_RANGE_SENSITIVITY'));
    if(!scenarios.length)return '';
    return `<section class="е03-scenarios"><h4>Умовні сценарії наступного сезону</h4><p>Сценарії не сумуються й не є історичною втратою, гарантією врожаю чи готовою нормою внесення.</p>${scenarios.map(s=>{const conditionalMoney=s.applicable!==false?s.conditional_money_valuation:null;const gate=s.preplanning_price_gate||{};const signedDownside=s.is_d1_scenario===true&&isApiNumber(s.signed_conditional_delta_y)&&Number(s.signed_conditional_delta_y)<0;const hasMoney=s.applicable!==false&&!signedDownside&&isApiNumber(s.preplanning_gross_uah_per_ha);const сценГроші=s.scenario_money||{};const маєСценГроші=s.applicable!==false&&isApiNumber(сценГроші.gross_uah_ha);const обчисленийСценарій=s.applicable!==false&&s.is_a_labelled_scenario===true&&isApiNumber(s.conditional_delta_y);const hypotheses=!обчисленийСценарій&&[s.method_compatible===false,s.applicable===false,s.valuation_eligible===false].some(Boolean);const baseline=s.baseline||{};const alternative=s.alternative||{};const scenarioState=s.channel==='MODEL_RANGE_SENSITIVITY'&&s.applicable===false?'Модель поза застосовністю поля':hypotheses?'Умовна дослідницька гіпотеза — ще не застосовна':s.exploratory_local_association_not_a_response_model===true?'Пошукове порівняння · не прогноз':'Умовний перенесений сценарій';const applicability=apiText(s.applicable===false?s.client_applicability_uk:s.applicability)||apiText(s.applicability)||'Застосовність потребує локальної перевірки.';const risk=[apiText(s.risk),apiText(s.uncertainty?.why_no_range),apiText(s.hypothesis_assumption)].filter(Boolean).join(' · ')||'Діапазон невизначеності не передано.';const fieldDeltaIsBlocked=s.applicable===false;const blockedReason=s.money_withheld_because?apiText(s.money_withheld_because):signedDownside?apiText('the compared alternative has a negative signed result; the clipped positive zero is not a monetary assessment of that downside'):apiText(gate.why)||apiText(s.why)||apiText(s.blocked_reason)||apiText(s.preplanning_state)||'Не виконано одну з умов для грошової оцінки.';return `<article class="${hypotheses?'hypothesis':''}"><div><b>${esc(actionDisplayName(s))}</b><span>${esc(scenarioState)}</span></div><strong>ΔY ${fieldDeltaIsBlocked?'Не застосовано до цього поля':esc(quantityValue(s.is_d1_scenario===true&&Number(s.signed_conditional_delta_y)<0?s.signed_conditional_delta_y:s.conditional_delta_y))}${fieldDeltaIsBlocked?'':s.unit?` ${esc(clientUnit(s.unit))}`:''}</strong><details class="е03-scenario-more"><summary>Умови, походження й ризик</summary><div class="е03-scenario-context"><span><b>Вихідний стан:</b> ${esc([apiText(baseline.indicator),quantityValue(baseline.measured),clientUnit(baseline.unit),apiText(baseline.baseline_crop),baseline.baseline_season].filter(Boolean).join(' · ')||'не передано')}</span><span><b>Альтернатива:</b> ${esc([apiText(alternative.target),quantityValue(alternative.target_level),clientUnit(alternative.unit)].filter(Boolean).join(' · ')||'не передано')}</span><span><b>Горизонт:</b> ${esc(apiText(s.horizon)||apiText(baseline.horizon)||'не передано')}</span></div><p>${esc(applicability)}</p><small><b>Сумісність методу:</b> ${esc(s.method_compatible===true?'так':s.method_compatible===false?'ні — не встановлює застосовну дію':'не передано')} · <b>Застосовність:</b> ${esc(s.applicable===true?'так':s.applicable===false?'ні':'не передано')} · <b>Оцінка у грн:</b> ${esc(conditionalMoney&&!conditionalMoney.money_withheld_because?'окремий умовний розрахунок':!signedDownside&&s.valuation_eligible===true?'допущено':signedDownside||s.valuation_eligible===false?'не допущено':'не передано')}</small><small><b>Походження оцінки:</b> ${hypotheses?'Дослідницька гіпотеза; без застосовної моделі та грошової оцінки.':s.exploratory_local_association_not_a_response_model===true?'Спостережувана різниця між групами полів; це не модель відгуку й не прогноз.':'Перенесена модель відгуку; це приблизна оцінка, яку слід перевірити локально.'}</small><small><b>Ризик і невизначеність:</b> ${esc(risk)}</small></details>${conditionalMoney?d1SeparateMoneyMarkup(conditionalMoney):hasMoney?`<strong class="е03-money-positive">Валова умовна можливість: ${esc(quantityValue(s.preplanning_gross_uah_per_ha))} грн/га</strong>`:маєСценГроші?`<strong class="е03-money-scenario">${Number(сценГроші.gross_uah_ha)<0?'Умовний СПАД сценарію: ':'Умовна гривня сценарію: '}${esc(quantityValue(сценГроші.gross_uah_ha))} грн/га</strong><small class="е03-money-scenario-note">${s.farm_action_feasible===false?`Сценарій ${esc(apiText(s.client_applicability_uk)||`не застосовний до записаної практики за цим базисом (${apiText(s.scenario_rate_unit)||'базис не передано'})`)}. Діяти за цим числом господарство не може. `:''}Клас ціни: ${esc({HYPOTHETICAL_PRICE_SCENARIO:'умовне котирування (належність господарству не доведена)',MARKET_REFERENCE:'ринкове котирування (не продаж господарства)'}[String(сценГроші.pricing_class||'')]||'клас ціни не передано')} · це НЕ фактична гривня господарства й НЕ канонічний конверт: котирування прочитане, але належність його цьому господарству не доведена, тому канонічна гривня лишається порожньою</small>`:`<small class="е03-money-blocked">Грошовий сценарій не розраховано: ${esc(blockedReason)}</small>`}</article>`;}).join('')}</section>`;
  }
  const d1Reasons={
    ESTIMATED:'Оцінено за підібраним контрастом.',
    NO_MATERIAL_EFFECT_ESTABLISHED:'Матеріального ефекту не встановлено: порівняння не показало різниці.',
    RECORDED_CHOICE_OUTPERFORMED_THE_COMPARED_ALTERNATIVE:'Записаний вибір виявився кращим за порівняну альтернативу. Це результат, а не втрата.',
    NO_Y4_SHORTFALL_TO_EXPLAIN:'Поле досягло або перевищило досяжний рівень: історичного недобору, який треба пояснювати, немає.',
    NOT_ESTIMATED:'Не оцінено.',
    RECORDED_HYBRID_OR_VARIETY_IDENTITY_ABSENT:'У журналі цього поле-сезону немає гібрида або сорту.',
    NAMED_GENOTYPE_HAS_NO_RECORDED_TRAITS_OR_VINTAGE:'Гібрид названий, але ні його ознак, ні року реєстрації не записано: ознаки не вигадуються.',
    SEEDING_RATE_NOT_RECORDED:'Норму висіву не записано.',
    SEEDING_RATE_UNIT_UNQUALIFIED:'Одиницю норми висіву не оголошено: невідомо, що саме рахує це число.',
    SEEDING_RATE_NOT_READABLE:'Запис норми висіву не читається як число.',
    NO_COMPARABLE_LOCAL_CONTRAST_ARMS:'На цьому господарстві немає порівнянних полів того самого сезону, щоб скласти контраст.',
    NO_APPLICABLE_VERIFIED_WORLD_EVIDENCE:'Перевіреного світового дослідження, умови якого підходять цьому полю, немає.',
    ESTABLISHED_PLANT_POPULATION_NOT_RECORDED:'Фактичну густоту стояння не записано; схожість не приймається за повну.',
    NO_VALID_ATTAINABLE_REFERENCE:'Для цього поле-сезону немає чинного досяжного рівня.',
    NO_FARM_CROP_PRICE:'Ціни цієї культури в таблиці господарства немає.',
    NO_PRICE_RECORD_FOR_THIS_CROP:'Ціни цієї культури в таблиці господарства немає.',
    PRICE_PROVENANCE_INCOMPLETE:'Ціна є, але її походження неповне: множити таке число не можна.',
    NO_DIAGNOSTIC_PHYSICAL_ESTIMATE:'Фізичної оцінки немає, тому гривні теж немає.',
    PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED:'Ціна цієї культури лежить у спільній базі й не оголошує, якому господарству належить, тому множити на неї не можна. Виправляється в кабінеті цін.',
    PRICE_VALUE_INVALID:'Запис ціни непридатний: потрібна додатна ціна з датою у звичайному форматі та названим класом.',
    NO_ELIGIBLE_PHYSICAL_SHORTFALL:'Придатного фізичного недобору для оцінювання немає.',
    OUTPERFORMANCE_IS_NOT_VALUED_AS_LOSS:'Поле перевищило досяжний рівень; перевищення не оцінюється як втрата.',
    MISSING_SCENARIO_HORIZON:'Сценарій не називає періоду, а валова вартість без періоду не має змісту.',
    SCENARIO_NOT_VALUATION_ELIGIBLE:'Сценарій позначений як гіпотеза, тому в гривні не оцінюється.',
    NO_CONDITIONAL_DELTA_Y:'Умовного приросту не пораховано, тому й гривні немає.',
    EXTRACTION_METHOD_COMPATIBILITY_UNKNOWN:'Метод лабораторної витяжки не зведений із калібруванням відгуку, тому відгук лишається позначеною гіпотезою.',
    NO_INDEPENDENTLY_JUSTIFIED_YIELD_BASELINE_FOR_THE_SCENARIO:'Немає обґрунтованої базової лінії врожаю, від якої рахувати сценарій; вигаданого врожаю тут не показуємо.',
    RATE_RESPONSE_INSUFFICIENT_MATCHED_PEER_ARMS:'Порівнянних полів тієї самої культури й сезону замало, щоб назвати вплив норми висіву числом.',
    VALUED:'',
    REFERENCE_NOT_MONEY_ELIGIBLE:'Еталон цього сезону не має достатньої доказової опори для історичної гривневої оцінки. Наявність фізичного порівняння показано вище.',
    ACCEPTED_Y4_NOT_VERIFIED:'Прийнятий знімок еталона Y4 для цього сезону не підтверджено; історичну гривню не розраховано. Наявність фізичного порівняння показано вище.',
    Y4_STORED_SHORTFALL_CONFLICT:'Збережений недобір Y4 відрізняється від перевіреного за врожайністю Y0 і референсом. Історичну гривню заблоковано до звірки; тонни залишено.',
  };
  const d1Classes={
    LOCAL_SEASON_CONTROLLED_PAIRED_CONTRAST:'власні поля господарства, той самий сезон',
    LOCAL_OBSERVATIONAL_ASSOCIATION:'спостережувана асоціація на власних полях',
    GLOBAL_MATCHED_TRANSFER:'перевірене світове дослідження з підібраними умовами',
    /* Owner GO 2026-10-11 · експертна крива живе у ЗОВНІШНЬОМУ
       походженні 2×2, тому її клас мусить мати власне імʼя: без нього
       клітина показувала б клас того опублікованого запису, який її не
       заповнив, або нічого. */
    EXPERT_RESPONSE_MODEL:'експертна модель відгуку · не вимір',
  };
  /* СИЛА ДОКАЗУ СЛОВАМИ. `apiText('LOW')` віддавало саме «LOW», тобто
     читач бачив англійський код там, де має стояти пряме попередження,
     що число НЕ доведене. Словник оголошений у
     `app/core/evidence_runtime.py` (`EvidenceStrength`). */
  const d1Strengths={
    HIGH:'сильний доказ',
    MODERATE:'помірний доказ',
    LOW:'слабкий доказ — не доведено',
    UNASSESSED:'силу доказу не оцінено',
  };
  const d1Strength=value=>d1Strengths[String(value||'').trim()]||'';
  const d1Reason=code=>d1Reasons[String(code||'')]||'';
  /* ── ПРИЧИНИ ПОРОЖНІХ КЛІТИН 2×2 · УКРАЇНСЬКОЮ ────────────────────
     Ці рядки приходять із `гібрид_d1.py` як англійські речення або як
     один машинний статус. Статус `NO_EFFECT_DETECTED_WITHIN_SOURCE_
     RESOLUTION` технічний фільтр `apiText` відкидає цілком, і без цього
     словника найважливіша чесна відповідь — «джерело різниці не
     виявило, і це МЕЖА, а не нуль» — доходила б до читача як «причина
     не названа». Ключі тут збігаються з джерелом дослівно: розійдуться —
     сторожа `tests/check_screen03_d1_rate_child.js` це покаже. */
  const d1CellReasons={
    NO_EFFECT_DETECTED_WITHIN_SOURCE_RESOLUTION:'Джерело різниці не виявило. Це МЕЖА ЧУТЛИВОСТІ джерела, а не доведений нуль: ефект, менший за цю межу, лишається невідомим.',
    'the source could not detect a difference, so there is no signed forward reading from this origin':'Джерело різниці не виявило, тому знакової майбутньої відповіді з цього походження немає. Це межа чутливості, не нуль.',
    'no comparable local contrast for this field-season':'На цьому господарстві немає порівнянного контрасту для цього поле-сезону.',
    'no admissible library record for this field-season':'Придатного запису світової бібліотеки для цього поле-сезону немає.',
    'no measured yield for this field-season':'Для цього поле-сезону немає виміряної врожайності, від якої рахувати.',
    'this evidence origin produced no ratio of its own':'Це походження доказу не дало власного відношення.',
    'the seeding-rate component produced no ratio of its own on this field-season':'Складова норми висіву не дала власного відношення на цьому поле-сезоні.',
    'a local observational association is a signed diagnostic number, not a verified action response: no forward UAH is computed from it':'Локальна спостережна асоціація — знакове діагностичне число, а не перевірений відгук дії: майбутню гривню з неї не рахуємо.',
  };
  /* Порядок навмисний: свій словник → словник станів D1 → загальний
     `apiText`. Коли жоден не впорався, а значення Є, воно показується
     як заява джерела, а не підмінюється на «причина не названа». */
  /* Назви складових D1. Без них `apiText` відкидає «GENOTYPE» як
     машинний ідентифікатор, і рядок про чуже число читався «стоїть на
     складовій „невідомо“» — тобто саме те, що він має назвати, лишалось
     безіменним. Ключі беруться з `наука.py`. */
  const d1Components={
    GENOTYPE:'добір гібриду / сорту',
    SEEDING_DENSITY:'норма висіву',
  };
  const d1Component=value=>d1Components[String(value||'').trim()]
    ||apiText(value)||'';
  const d1CellReason=value=>{
    const raw=typeof value==='string'?value.trim():'';
    return d1CellReasons[raw]||d1Reason(raw)||apiText(value)
      ||(raw?`Стан джерела: ${raw}`:'');
  };
  function valuationMarkup(season) {
    const value=season?.historical_valuation||{}; if(!Object.keys(value).length)return '';
    const amount=value.gross_shortfall_value_uah_per_ha;
    const reason=d1Reason(value.state)||apiText(value.why)||apiText(value.price_gate?.why);
    /* ТРЕТІЙ ЕКОНОМІЧНИЙ ПОТІК · показується ПОРУЧ, а не замість.
       Канонічна історична вартість існує лише під прийнятим еталоном і
       суворими воротами. Коли вона закрита, а фізичний недобір є,
       господарство все одно має право бачити ПОРЯДОК ВЕЛИЧИНИ — окремим
       числом, окремою назвою, без жодного складання. */
    const ind=season?.indicative_gap_valuation||{};
    const indAmount=ind.indicative_gap_uah_per_ha;
    const indReason=d1Reason(ind.valuation_state)||apiText(ind.why)||'';
    // An indicative UAH figure without its quote date, provider and VAT
    // status is a misleading price. Show the EXACT price authority that
    // produced the number, not a generic link to the farm price cabinet.
    const p=ind.price_gate||{};
    const priceClass={
      MARKET_REFERENCE:'ринкове котирування (не продаж господарства)',
      FARM_APPROVED_REFERENCE:'затверджений господарством ціновий орієнтир',
      DOCUMENTED_REALISED_SALE:'документована ціна реалізації',
    }[String(p.price_class||'')]||'клас ціни не передано';
    const sourceVat=String(p.source_vat_treatment||'');
    const vatExplanation=sourceVat==='SOURCE_DOES_NOT_STATE_VAT'
      ?'ПДВ у джерелі не зазначено; робоча ціна — як указано, вважається з ПДВ.'
      :sourceVat==='SOURCE_STATES_VAT_INCLUDED'
      ?'Джерело подає ціну з ПДВ; для розрахунку взято цю ціну.'
      :sourceVat==='SOURCE_STATES_VAT_EXCLUDED'
      ?'Джерело прямо подає ціну без ПДВ; для розрахунку додано ПДВ за ставкою культури.'
      :p.ex_vat_assumption
      ?'Для ціни без ПДВ використано припущення; перевірте джерело.'
      :'Джерельне трактування ПДВ не передано.';
    const priceDescription=isApiNumber(indAmount)
      ?[
          'Робоча ціна: '+(isApiNumber(p.price_uah_t)?quantityValue(p.price_uah_t)+' грн/т':'суму за тонну не передано'),
          'Клас: '+priceClass,
          'Джерело: '+(p.source||'не передано'),
          'Дата котирування: '+(p.as_of_date||'не передано'),
          'Базис: '+(p.delivery_basis||'не передано'),
          vatExplanation,
          'Версія ціни: '+(p.snapshot_version||'не передано'),
          'Доказовість фізичного недобору: орієнтовна, низька.',
        ].join(' · ')
      :'';
    const quoteUrl=typeof p.source_url==='string'
      && /^https:\/\/[^\s<>"']+$/i.test(p.source_url.trim())
      ?p.source_url.trim():null;
    const quoteLink=isApiNumber(indAmount)&&quoteUrl
      ?` <a href="${esc(quoteUrl)}" target="_blank" rel="noopener noreferrer">Першоджерело котирування</a>`
      :'';
    const indBlock=Object.keys(ind).length?`<section class="е03-valuation"><h4>Орієнтовна вартість можливого недобору</h4>${isApiNumber(indAmount)?`<strong>${esc(quantityValue(indAmount))} грн/га</strong>`:`<strong>Не розраховано</strong>`}<p>Це орієнтовний масштаб можливого недобору, а не доведена історична втрата, не причина й не майбутній відгук на дію. З канонічною оцінкою не складається.</p><small>${esc([isApiNumber(ind.physical_gap_t_ha)?`Фізичний розрив ${quantityValue(ind.physical_gap_t_ha)} т/га.`:'',indReason].filter(Boolean).join(' '))||'Підстава не передана.'}</small>${priceDescription?`<small class="е03-price-source">${esc(priceDescription)}${quoteLink}</small>`:''}</section>`:'';
    return `<section class="е03-valuation"><h4>Історична валова оцінка</h4>${isApiNumber(amount)?`<strong>${esc(quantityValue(amount))} грн/га</strong>`:`<strong>Не розраховано</strong>`}<p>${esc(apiText(value.what_this_is)||'Вартість фізичного недоотримання оцінюється окремо від майбутньої можливості.')}</p><small>${reason?esc(reason):'Історичний результат не підмінюється майбутнім сценарієм.'}</small></section>${indBlock}`;
  }
  function coverageMarkup(payload,season) {
    const c=season?.quantitative_coverage||payload?.quantitative_coverage; if(!c)return '';
    return `<section class="е03-coverage"><h4>Покриття кількісної оцінки</h4><span>${esc(quantityValue(c.numeric_values_computed))} із ${esc(quantityValue(c.quantities_examined))} розглянутих показників обчислено</span><span>${esc(quantityValue(c.quantities_blocked))} заблоковано з причиною</span>${c.conditional_scenarios!==undefined?`<span>Умовних сценаріїв: ${esc(quantityValue(c.conditional_scenarios))}; у грн: ${esc(quantityValue(c.conditional_scenarios_valued))}</span>`:''}${c.d1_low_past_money!==undefined?`<span>Окремі орієнтовні оцінки впливу D1 на врожай у гривнях (норма висіву): минуле ${esc(c.d1_low_past_money)}, майбутнє ${esc(c.d1_low_future_money)}. Це кількість оцінок, не сума гривень. Оцінки не складаються. Перевитрата насіння показана окремо у «Норма висіву» та до цього лічильника не входить.</span>`:''}${c.d1_genotype_past_money!==undefined?`${season?.directions?.some(d1RateRelease)?'':`<span>Генотип — окрема умовна вартість різниці врожаю: минуле ${esc(c.d1_genotype_past_money)}, майбутнє ${esc(c.d1_genotype_future_money)}.</span>`}<span>Норма за неповних умов — окремі грошові діапазони: минуле ${esc(c.d1_context_past_money)}, майбутнє ${esc(c.d1_context_future_money)}. Це кількість оцінок, не сума гривень.</span>`:''}</section>`;
  }
  function priceCabinetHoldMarkup(payload) {
    const authority=payload?.price_authority;
    if(!authority)return '';
    const farm=new URLSearchParams(location.search).get('господарство')||'';
    const href=`/гроші?господарство=${encodeURIComponent(farm)}`;
    return `<section class="е03-price-hold"><h4>Ціни культур господарства</h4><p>Для господарства визначено ${esc(quantityValue(authority.rows))} записів цін. <a href="${esc(href)}">Відкрити Гроші → Довідники → Ціни продукції</a>: тут редагується єдина таблиця цін цього господарства.</p><small>Ціни іншого господарства не використовуються.</small></section>`;
  }
  /* D1 · ДВА ГОЛОВНІ ЧИСЛА НАПРЯМУ «ГІБРИД / СОРТ І НОРМА ВИСІВУ».
     Червоне — орієнтовний історичний недобір усередині конверта Y4.
     Зелене — умовний валовий потенціал наступного сезону. Вони НЕ
     складаються і показуються окремими картками. Машинні коди до
     читача не виходять: кожен має свій український рядок, а якщо
     рядка немає — показується назване невідоме, а не нуль. */
  function d1Money(value) {
    if(value===null||value===undefined||value==='')return null;
    const число=Number(value);
    if(!isFinite(число))return null;
    return `${число.toLocaleString('uk-UA',{minimumFractionDigits:0,maximumFractionDigits:0})} грн/га`;
  }
  function d1Tonnes(value) {
    if(!isApiNumber(value))return null;
    return `${Number(value).toLocaleString('uk-UA',{minimumFractionDigits:2,maximumFractionDigits:2})} т/га`;
  }
  /* ── ДИТИНА «НОРМА ВИСІВУ» В АКТИВНОМУ ЕКРАНІ ──────────────────────────
     ЩО ЦЕ ВИПРАВЛЯЄ. Активний Screen03 показував ОДИН заголовок напряму:
     `effect.diagnostic_contribution_to_yield_gap_t_ha` під назвою
     «Орієнтовний історичний недобір». Через це двадцять СПРИЯТЛИВИХ
     минулих результатів лишались невидимими — у конверті Y4 вони
     законно дорівнюють нулю, — а генотипове число могло читатись як
     відповідь про НОРМУ. Кнопок дитин у активному шляху не було зовсім:
     вони жили лише в legacy-поданні.
     Тут дитина «Норма висіву» вмикається в активному шляху й показує
     ВЛАСНІ числа норми: два полюси × два походження доказу, кожне зі
     своїм знаком, провенансом і причиною відсутності. Геометрія
     девʼяти пелюсток не змінюється. */
  /* ОДНЕ ДЖЕРЕЛО ПРАВДИ. Дитини рішення оголошені в `decisionGroups`;
     другий список тут розійшовся б із деревом при першій же правці
     назви, і вибір у графі перестав би збігатися з вибором на екрані. */
  const ПІДПИС_ЕКСПЕРТА='Орієнтовна оцінка';
  const d1RateChildren=(decisionGroups.find(g=>g.key==='hybrid')||{}).children||[];
  function d1SignedTonnes(value) {
    if(!isApiNumber(value))return null;
    const n=Number(value);
    const знак=n>0?'+':'';
    return `${знак}${n.toLocaleString('uk-UA',{minimumFractionDigits:2,maximumFractionDigits:2})} т/га`;
  }
  function d1SignedMoney(value, decimals=0) {
    if(value===null||value===undefined||value==='')return null;
    const n=Number(value);
    if(!isFinite(n))return null;
    const знак=n>0?'+':'';
    return `${знак}${n.toLocaleString('uk-UA',{minimumFractionDigits:0,maximumFractionDigits:decimals})} грн/га`;
  }

  function d1ConditionalMoneyMarkup(m) {
    if(!m)return '';
    if(m.money_withheld_because)return `<p class="е03-expert-money-absent">Гривні не визначено: ${esc(m.money_withheld_because)}.</p>`;
    const value=d1SignedMoney(m.signed_uah_per_ha);
    if(value===null)return '';
    const lo=d1SignedMoney(m.signed_low_uah_per_ha),hi=d1SignedMoney(m.signed_high_uah_per_ha);
    const range=lo!==null&&hi!==null?` Діапазон: ${esc(lo)} … ${esc(hi)}.`:'';
    const p=m.price_provenance||{};
    const price=p.price_uah_t!==undefined?` Ціна: ${esc(p.price_uah_t)} грн/т, станом на ${esc(p.as_of_date||'дату з таблиці цін')}; ${esc(/vat.?incl/i.test(p.vat_status||'')?'з ПДВ (робоча ціна)':/ex.?vat/i.test(p.vat_status||'')?'без ПДВ (робоча ціна)':p.vat_status||'базис з таблиці цін')}.`:'';
    const cls=Number(m.signed_uah_per_ha)>0?'positive':Number(m.signed_uah_per_ha)<0?'negative':'neutral';
    return `<p class="е03-expert-money ${cls}"><b>${esc(value)}</b> · умовна валова оцінка LOW.${range}${price} Не доведений збиток і не чистий прибуток; з іншими складовими не додається.${m.modelled_input?' Залежить також від модельної М1000.':''}</p>`;
  }

  function d1SeparateMoneyMarkup(m) {
    if(!m)return '';
    const label=m.label_uk||'Умовна вартість діапазону врожаю';
    if(m.money_withheld_because)return `<p class="е03-conditional-money unknown">${esc(label)}: не розраховано. ${esc(d1CellReason(m.money_withheld_because)||m.money_withheld_because)}</p>`;
    const value=d1SignedMoney(m.signed_uah_per_ha,2);
    const lo=d1SignedMoney(m.signed_low_uah_per_ha,2),hi=d1SignedMoney(m.signed_high_uah_per_ha,2);
    const range=lo!==null&&hi!==null?`${lo} … ${hi}`:null;
    if(value===null&&range===null)return '';
    const p=m.price_provenance||{};
    const price=isApiNumber(p.price_uah_t)?` Ціна господарства: ${quantityValue(p.price_uah_t)} грн/т; ${p.as_of_date||'дата не передана'}; ${/vat.?incl/i.test(p.vat_status||'')?'з ПДВ':/ex.?vat/i.test(p.vat_status||'')?'без ПДВ':p.vat_status||'базис ціни не передано'}.`:'';
    return `<p class="е03-conditional-money"><b>${esc(label)}: ${esc(value??range)}</b> · LOW — низька впевненість.${value!==null&&range!==null?` Діапазон: ${esc(range)}.`:''} ${esc(m.meaning_uk||'Грошовий масштаб умовного діапазону.')} ${esc(price)} Не доведений збиток і не чистий прибуток. Минуле, майбутнє, генотип та норму не додають.</p>`;
  }
  function d1ContextScenariosMarkup(c) {
    if(!c)return '';
    const n=x=>isApiNumber(x)?num(Number(x),3):'—';
    const labels={field_group:'Група поля',sowing_stage:'Строк сівби',genotype_subtype:'Тип насіння',weather_or_emergence_context:'Погодні та стартові умови'};
    const title=c.horizon==='past'?'Як умови змінюють оцінку норми':'Варіанти зміни норми';
    const percent=c.loss_percent_range;
    const tonnes=c.signed_t_ha_range;
    const inputs=Object.entries(c.scenario_domains||{}).map(([k,v])=>`${labels[k]||k}: ${v.join(' / ')}`).join('; ');
    const rows=(c.scenarios||[]).map(x=>{
      const assumptions=Object.entries(x.assumptions||{}).map(([k,v])=>`${labels[k]||k}: ${v}`).join('; ')||'Відомі умови';
      const a=x.assessment||{},p=a.loss_percent;
      const effect=p?`${n(p.min)}…${n(p.max)} %`:x.penalty_not_accrued?'Штраф не нараховано; вплив на врожай окремо не визначено.':'Числовий ефект не встановлено';
      const branchTonnes=x.signed_t_ha_range?`<p>${esc(d1SignedTonnes(x.signed_t_ha_range.min))} … ${esc(d1SignedTonnes(x.signed_t_ha_range.max))}</p>`:'';
      return `<tr><td>${esc(x.scenario_id)}</td><td>${esc(assumptions)}</td><td>${d1OwnerResultMarkup(a,x.why)}${esc(effect)}${branchTonnes}${d1SeparateMoneyMarkup(x.conditional_money_valuation)}${x.tonnes_missing_reason?`<small>${esc(x.tonnes_missing_reason)}</small>`:""}</td></tr>`;
    }).join('');
    const basis=c.yield_basis?`<p>Основа врожаю: ${esc(n(c.yield_basis.yield_t_ha))} т/га — ${c.horizon==='past'?'факт вибраного сезону':'медіана власної історії цієї культури'}.</p>`:'';
    return `<section class="е03-context-scenarios"><h5>${esc(title)} · LOW</h5><p><b>${esc(c.penalty_not_accrued_in_all_variants?'Норма допустима в усіх перевірених варіантах':c.common_verdict||'Оцінка залежить від умов')}</b>. ${esc(c.why||'')}</p>`
      +`<p>Перевірено ${esc(c.evaluated_count)} із ${esc(c.variant_count)} допустимих варіантів. ${esc(inputs)}</p>`
      +(percent?`<p>Повний умовний діапазон відгуку: <b>${esc(n(percent.min))}…${esc(n(percent.max))} %</b>.</p>`:'')
      +(tonnes?`<p>Умовна різниця врожаю: <b>${esc(d1SignedTonnes(tonnes.min))} … ${esc(d1SignedTonnes(tonnes.max))}</b>.</p>${basis}`:c.tonnes_missing_reason?`<p>${esc(c.tonnes_missing_reason)}</p>`:'')
      +d1SeparateMoneyMarkup(c.conditional_money_valuation)
      +`<p>Варіанти не усереднювали; середнього числа та ймовірностей не призначали. Це припущення про невідомі умови, а не виправлення записаних фактів.</p>`
      +(c.clarifications?.length?`<p>Для уточнення: ${esc(c.clarifications.join('; '))}.</p>`:'')
      +`<details><summary>Усі варіанти та причини обмежень</summary><table><thead><tr><th>№</th><th>Припущення</th><th>Результат</th></tr></thead><tbody>${rows}</tbody></table></details></section>`;
  }
  function d1OwnRateFutureMarkup(cell) {
    const b=cell.future_yield_baseline||{},f=cell.future_conditions||{};
    const value=d1SignedTonnes(cell.signed_t_ha);
    const rows=(cell.comparison_records||[]).map(r=>`<tr><td>${esc(r.field)}</td><td>${esc(r.season)}</td><td>${r.arm==='recorded'?'записана група':'альтернативна група'}</td><td>${esc(d1RateNumber(r.rate,r.rate_unit))}</td><td>${esc(isApiNumber(r.yield_c_ha)?num(r.yield_c_ha/10,3):'—')}</td></tr>`).join('');
    return `<div class="е03-rate-cell"><span>Сценарій для цього поля</span>`
      +(value!==null?`<strong>${esc(value)}</strong>`:`<em>Число не встановлено</em><small>${esc(d1CellReason(cell.why_absent)||cell.why_absent||'Немає придатного порівняння.')}</small>`)
      +(isApiNumber(b.yield_t_ha)?`<small>Окрема основа: ${esc(num(b.yield_t_ha,3))} т/га; медіана власних урожаїв культури за сезони ${esc((b.source_seasons||[]).join(', '))}.</small>`:'')
      +`<small>Погода сценарію: ${esc(f.class||'не визначена')}. Плюс — умовний приріст; мінус — ризик зниження. Це не прогноз і не призначення точної норми.</small>`
      +`<details><summary>Власне порівняння й підстава переносу</summary><p>${esc(cell.comparison_context||'Придатного завершеного порівняння не знайдено.')}</p><p>${esc(cell.arithmetic||'')}</p><ul>${(cell.assumptions||[]).map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`
      +`<table><thead><tr><th>Поле</th><th>Сезон</th><th>Група</th><th>Норма</th><th>Урожай, т/га</th></tr></thead><tbody>${rows}</tbody></table></details>`
      +`<small>${esc(cell.money_withheld_because||'Грошової оцінки цього внутрішнього сценарію немає.')}</small></div>`;
  }
  function d1OriginCell(cell,origin) {
    if(cell?.method_id==='OWN_RATE_CONDITIONAL_TRANSFER_V1')return d1OwnRateFutureMarkup(cell);
    const підпис=origin==='INTERNAL_FARM_EVIDENCE'?'Дані господарства':'Світова бібліотека';
    if(cell?.owner_expert_assessment&&cell?.computed_from!=='PUBLISHED_TRANSFERABLE_CONTRAST'){
      const a=cell.owner_expert_assessment;
      const band=isApiNumber(a.reference_low)&&isApiNumber(a.reference_high)
        ? `<small>Орієнтир: ${esc(d1RateNumber(a.reference_low,'SOWN_SEEDS_PER_HA'))} – ${esc(d1RateNumber(a.reference_high,'SOWN_SEEDS_PER_HA'))}</small>`:'';
      const tonnes=isApiNumber(cell.signed_t_ha)
        ? `<small>Умовний перерахунок: ${esc(d1SignedTonnes(cell.signed_t_ha))}; ${cell.pole==='FUTURE_CONDITIONAL'?'не гарантований приріст':'не доведена втрата'}.</small>`:'';
      return `<div class="е03-rate-cell"><span>Орієнтир за зовнішніми даними</span>${cell.context_scenarios?d1ContextScenariosMarkup(cell.context_scenarios):d1OwnerResultMarkup(a,cell.owner_context_missing_reason)}${band}${tonnes}${cell.context_scenarios?'':d1ConditionalMoneyMarkup(cell.owner_money_valuation)}${cell.owner_count_is_modelled?'<small>Кількість насінин залежить від модельної М1000.</small>':''}<small>Діапазон показує межі застосованого агрономічного правила, а не статистичний прогноз.</small></div>`;
    }
    const т=d1SignedTonnes(cell?.signed_t_ha);
    /* ЗАХИСТ У ГЛИБИНУ. Рушій уже ухвалює рішення про гривню один раз
       на клітину, і названа заборона виключає число. Та якби payload
       колись приніс і те, і те, екран друкує ПРИЧИНУ, а не гроші:
       суперечність читачеві не показуємо. */
    const грн=cell?.money_withheld_because?null:d1SignedMoney(cell?.signed_uah_per_ha);
    const знак=isApiNumber(cell?.signed_t_ha)?(Number(cell.signed_t_ha)>0?'positive':(Number(cell.signed_t_ha)<0?'negative':'neutral')):'unknown';
    /* СПАД НІКОЛИ НЕ ПОДАЄТЬСЯ ЗИСКОМ: мінус несе власний клас і
       власний підпис, і валовий плюс для нього не друкується. */
    const спад=isApiNumber(cell?.possible_negative_signed_downside_t_ha)&&Number(cell.possible_negative_signed_downside_t_ha)<0
      ? `<small class="е03-rate-downside">Можливий спад: ${esc(d1SignedTonnes(cell.possible_negative_signed_downside_t_ha))} — це ризик, не зиск.</small>`:'';
    const гроші_нема=cell?.money_withheld_because
      ? `<small>${esc(d1CellReason(cell.money_withheld_because))}</small>`:'';
    /* Клас і сила — РІЗНІ речі, і кожна має власне українське імʼя.
       Через загальний `apiText` клас відкидався технічним фільтром, а
       сила друкувалась як «LOW». */
    const якість=[d1Classes[String(cell?.evidence_class||'').trim()]||apiText(cell?.evidence_class),
                  d1Strength(cell?.evidence_strength)].filter(Boolean).join(' · ');
    /* ЧИМ ПОРАХОВАНА КЛІТИНА · частина самої клітини. Опублікований
       вимір і експертна крива — різні речі, і читач мусить бачити, яка
       з них дала це число, не розгортаючи нічого. */
    const чим={
      PUBLISHED_TRANSFERABLE_CONTRAST:'опублікований контраст',
      OWNER_AUTHORISED_LOW_EXPERT_MODEL:'експертна крива, низька доказовість',
    }[String(cell?.computed_from||'').trim()];
    const чутл=isApiNumber(cell?.signed_low_t_ha)&&isApiNumber(cell?.signed_high_t_ha)
      ? `<small>чутливість ${esc(d1SignedTonnes(cell.signed_low_t_ha))} … ${esc(d1SignedTonnes(cell.signed_high_t_ha))} · експертна, не довірчий інтервал</small>`:'';
    /* ПРИСУД ПРО НОРМУ — ЗМІСТ КЛІТИНИ, А НЕ ПРИКРАСА. Там, де числа
       немає через ПРИДАТНІСТЬ або через плато, клітина мусить казати
       саме це: «не встановлено» без присуду читалось би так, ніби про
       норму нічого не з'ясовано. */
    const присуд=d1RateVerdict(cell?.rate_suitability);
    const довідкаКл=isApiNumber(cell?.condition_reference_low)&&isApiNumber(cell?.condition_reference_high)
      ? `<small>довідка умов ${esc(d1RateNumber(cell.condition_reference_low,cell.condition_reference_unit))} – ${esc(d1RateNumber(cell.condition_reference_high,cell.condition_reference_unit))}</small>`:'';
    const побудова=[
      cell?.no_opposite_endpoint_was_chosen_to_manufacture_a_positive
        ? '<small>знак узято з присуду про записану норму, а не з вибору протилежного краю</small>':'',
      isApiNumber(cell?.sensitivity_signed_t_ha)
        ? `<small>помічена чутливість: ${esc(d1SignedTonnes(cell.sensitivity_signed_t_ha))} · риск-читання, не знахідка</small>`:'',
      cell?.they_must_never_be_summed
        ? '<small>минулий і майбутній полюси — одна величина, прочитана двічі; вони не додаються</small>':'',
    ].join('');
    const межа=isApiNumber(cell?.detection_bound_t_ha)&&cell?.source_reported_only_a_detection_bound
      ? `<small class="е03-rate-bound">Опубліковане джерело дало лише МЕЖУ ${esc(d1SignedTonnes(cell.detection_bound_t_ha))}, не число${cell.expert_estimate_exceeds_the_source_detection_bound?'; експертна оцінка цю межу ПЕРЕВИЩУЄ':''}.</small>`:'';
    const джерело=cell?.source&&cell.source.doi?`<small>DOI ${esc(cell.source.doi)}</small>`:'';
    const конфлікт=cell?.expert_model_state==='SOURCE_DOES_NOT_ESTABLISH_RATE_MISFIT_FOR_THIS_CONTEXT'
      ? '<small>Джерело дає різні напрями ефекту за гібридом та удобренням; пояснення — у присуді про норму вище. Порожнє число не є нулем.</small>':'';
    const тіло=т
      ? `<strong class="${знак}">${esc(т)}</strong>${грн?`<b>${esc(грн)}</b>`:''}${спад}${гроші_нема}`
      : присуд
        ? `<em class="е03-rate-verdict ${присуд.тон}">${esc(присуд.слово)}</em><small>${esc(присуд.пояснення)}</small>`
        : `<em>Не встановлено</em><small>${esc(d1CellReason(cell?.why_absent)||'причина не названа')}</small>`;
    return `<div class="е03-rate-cell ${знак}"><span>${esc(підпис)}</span>${тіло}${конфлікт}${якість?`<small>${esc(якість)}</small>`:''}${чим?`<small>порахована: ${esc(чим)}</small>`:''}${чутл}${довідкаКл}${побудова}${межа}${джерело}</div>`;
  }
  function d1RatePoleMarkup(matrix,pole,key) {
    const cells=matrix?.[key]||{};
    const назва=(matrix?.pole_labels_uk||{})[pole]||key;
    return `<div class="е03-rate-pole"><h5>${esc(назва)}</h5>${d1OriginCell(cells['INTERNAL_FARM_EVIDENCE'],'INTERNAL_FARM_EVIDENCE')}${d1OriginCell(cells['EXTERNAL_LIBRARY_EVIDENCE'],'EXTERNAL_LIBRARY_EVIDENCE')}</div>`;
  }
  /* ── ЕКСПЕРТНИЙ ВІДГУК НОРМИ · ОКРЕМИЙ БЛОК, ОКРЕМИЙ ПІДПИС ──────
     Owner GO 2026-10-11. Це НЕ клітина 2×2 і не вимір: власна роль,
     власний рівень доказовості, власний потік грошей. Підпис «умовна
     експертна оцінка · низька доказовість» стоїть у заголовку, а не
     дрібним шрифтом унизу.

     Два читання показуються ОБА. Перше — рух до оптимуму моделі, і
     поруч із ним прямо сказано, що воно невідʼємне ЗА ПОБУДОВОЮ. Друге
     — рух у протилежний бік, і воно відʼємне. Без другого екран казав
     би «будь-яка зміна норми додає врожай». */
  /* ПРИСУД ПРО ЗАПИСАНУ НОРМУ. Власник питає не «що було б при 65
     тисячах», а «ми посіяли 80 — для цих умов це правильно чи
     неправильно». Тому в дитині норми першим стоїть присуд, а число —
     лише там, де воно захищуване. */
  const d1RateVerdicts={
    RECORDED_RATE_IS_SUITABLE_FOR_THESE_CONDITIONS:{
      слово:'норма підходить цим умовам',тон:'neutral',
      пояснення:'Записана норма лежить у межах довідки для умов цього поле-сезону. Отже норма не була тим, що стримало цей сезон. Захищуваної суми «заробив» тут НЕ називаємо: придатна норма кредиту за цією моделлю не отримує, і це НЕ те саме, що нульовий вплив.'},
    RECORDED_RATE_IS_BELOW_THE_CONDITION_REFERENCE:{
      слово:'норма НИЖЧЕ довідки умов',тон:'negative',
      пояснення:'Записана норма нижча за довідку для цих умов, і модель тримає на цьому боці недосівний дефіцит. Число поруч — це те, чого нормі НЕ ВИСТАЧИЛО проти довідки: гіпотетичне діагностичне читання, а не доведена історична втрата.'},
    RECORDED_RATE_IS_ABOVE_THE_CONDITION_REFERENCE:{
      слово:'норма ВИЩЕ довідки умов',тон:'negative',
      пояснення:'Записана норма вища за довідку для цих умов, і модель тримає на цьому боці пересівний дефіцит. Число поруч — те, чого нормі не вистачило проти довідки, а не доведена втрата.'},
    RECORDED_RATE_IS_ABOVE_THE_REFERENCE_BUT_NO_PENALTY_IS_SUPPORTED:{
      слово:'норма вище довідки · кари джерело не бачило',тон:'unknown',
      пояснення:'Записана норма вища за довідку, але верхній бік кривої тут оголошений ПЛАТО: спаду джерело не спостерігало. Кари, якої ніхто не міряв, ми не нараховуємо — і нуля замість неї не малюємо.'},
    RESPONSE_IS_FLAT_OR_UNDETECTABLE_FOR_THESE_CONDITIONS:{
      слово:'відгук плоский або невиявний',тон:'unknown',
      пояснення:'Для таких умов джерело різниці від норми не виявило. Це МЕЖА ЧУТЛИВОСТІ джерела, а не доведений нуль і не «норма була доброю»: питання ставилось, і відповідь — що видимої різниці тут немає.'},
    SUITABILITY_IS_NOT_ASSESSABLE_FOR_THIS_FIELD_SEASON:{
      слово:'придатність не оцінювана',тон:'unknown',
      пояснення:'Присуду про норму тут винести не з чого, і причина названа окремо. Це не нуль і не «все гаразд».'},
    /* Входження у ВИПРОБУВАНУ смугу не є присудом придатності. Там, де
       джерело рекомендованої смуги для цієї страти не друкує, присуд
       прямо оголошується не винесеним — а не підмінюється словом
       «підходить». */
    SUITABILITY_NOT_ASSESSED_NO_AGRONOMIC_REFERENCE_EXISTS:{
      слово:'придатність НЕ оцінюється · агрономічного орієнтира немає',тон:'unknown',
      пояснення:'Записана норма лежить усередині смуги, яку джерело ВИПРОБУВАЛО, і це дозволяє рахувати контраст проти названої альтернативи. Але рекомендованої смуги для цих умов джерело не друкує, тому придатність самої норми не оцінюється — ні як придатна, ні як непридатна. Можливий недобір від рішення про норму цим НЕ виключений.'},
  };
  /* ── ЧИМ Є СМУГА · РЕКОМЕНДАЦІЄЮ АБО МЕЖАМИ ДОСЛІДУ ──────────────
     Без цього рядка читач бачив смугу «100 000 – 1 600 000» і читав її
     як пораду. Шістнадцятикратний розмах випробуваних доз порадою не
     є, і екран мусить це казати словом. */
  const d1RefKindWords={
    SOURCE_RECOMMENDED_BAND_FOR_THIS_STRATUM:
      'це смуга, яку named джерело САМО рекомендує для оголошених умов',
    TESTED_SUPPORT_EXTREMES_ONLY:
      'це лише нижнє й верхнє плеча, які джерело ВИПРОБУВАЛО — не смуга доброї практики',
  };
  function d1ReferenceKindMarkup(e) {
    const o=e?.agronomic_reference;
    const рід=String(e?.condition_reference_kind||'').trim();
    if(!рід&&!o)return '';
    const слова=d1RefKindWords[рід];
    const опора=e?.numerically_supported_domain||{};
    const межі=(isApiNumber(опора.low)&&isApiNumber(опора.high))
      ? ` Числова опора моделі: <b>${esc(d1RateNumber(опора.low,опора.unit))} – ${esc(d1RateNumber(опора.high,опора.unit))}</b> — усередині неї модель вміє РАХУВАТИ, і це не те саме, що придатність.`:'';
    const чому=(o&&o.exists===false&&o.why_absent)
      ? ` ${esc(apiText(o.why_absent))}`
      : (o&&o.justification?` Підстава смуги: ${esc(apiText(o.justification))}`:'');
    return `<p class="е03-expert-refkind">Чим є ця смуга: ${esc(слова||рід||'рід смуги не оголошено')}.${чому}${межі}</p>`;
  }
  const d1RateVerdict=value=>d1RateVerdicts[String(value||'').trim()]||null;
  /* ПРИДАТНІСТЬ ВХОДІВ. Координатор #6108302230 §2: межу треба
     РОЗКРИТИ, а не вдавати, що вимір «врахований». Тому рівень видно,
     і поруч сказано, яких вимірів смуга чутливості не покриває. */
  const d1RateApplicability={
    MATCHED_ON_EVERY_DIMENSION_THE_STRATUM_USES:'модель використала всі виміри, якими вона керується',
    MATCHED_BUT_READ_DIMENSIONS_STAY_OUTSIDE_THE_MODEL:'частина прочитаних вимірів лежить ПОЗА моделлю',
    MATCHED_WHILE_MOST_READ_DIMENSIONS_ARE_ABSENT_OR_UNUSED:'більшість прочитаних вимірів відсутня або поза моделлю',
  };
  const d1Dimensions={
    growing_season_precipitation_mm:'опади вегетації',
    season_et0_mm:'випаровуваність сезону',
    heat_sum_above_10:'сума тепла понад 10 °C',
    solar_radiation_mj_m2:'сонячна радіація',
    days_tmax_over_30:'днів понад 30 °C',
    cation_exchange_capacity:'ємність катіонного обміну',
    organic_matter_percent:'органічна речовина',
    soil_ph:'pH ґрунту',
    soil_texture_class:'гранулометричний клас',
    row_spacing_cm:'міжряддя',
    recorded_sowing_date:'дата сівби',
    nitrogen_kg_ha:'внесений азот',
    measured_soil_zone_count:'виміряних ґрунтових зон',
  };
  const d1Dimension=v=>d1Dimensions[String(v||'').trim()]||String(v||'');
  const d1ExpertStates={
    RECORDED_RATE_IS_SUITABLE_FOR_THESE_CONDITIONS:'',
    RECORDED_RATE_IS_BELOW_THE_CONDITION_REFERENCE:'',
    RECORDED_RATE_IS_ABOVE_THE_CONDITION_REFERENCE:'',
    RECORDED_RATE_IS_ABOVE_THE_REFERENCE_BUT_NO_PENALTY_IS_SUPPORTED:'',
    NO_EXPERT_MODEL_FOR_THIS_CROP_GROUP:'Для цієї культури експертної моделі відгуку не оголошено.',
    NO_RECORDED_SEEDING_RATE_FOR_THIS_FIELD_SEASON:'Норму висіву на цьому поле-сезоні не записано; історичної норми тут не вигадуємо.',
    NO_MEASURED_YIELD_TO_SCALE_THE_RELATIVE_RESPONSE:'Відносний відгук є, але немає виміряного врожаю, щоб перевести його в тонни.',
    RATE_IS_A_MASS_AND_NO_THOUSAND_SEED_WEIGHT_IS_RECORDED:'Норму записано масою на гектар. Ні маси тисячі насінин, ні схожості в даних немає, тому кількість насінин із маси не виводиться — і не вигадується.',
    RATE_IS_OUTSIDE_THE_MODEL_SUPPORT:'Записана норма лежить поза опорою моделі. За межі дослідженого модель не продовжується.',
    RATE_UNIT_DOES_NOT_MATCH_THE_MODEL_BASIS:'Одиниця записаної норми не та, в якій оголошена модель; перевідного правила між ними немає.',
    NO_STRATUM_CONDITION_MATCHES_THIS_FIELD_SEASON:'Жодна оголошена умова страти не виконується на цьому поле-сезоні, і жодна не застосовується за замовчуванням.',
    THE_STRATUM_ITSELF_REPORTS_NO_DETECTABLE_EFFECT:'Для таких умов джерело не виявило значущого впливу норми. Це МЕЖА ЧУТЛИВОСТІ джерела, а не доведений нуль.',
  };
  const d1RateUnits={
    SOWN_SEEDS_PER_HA:'посіяних насінин/га',
    SOWN_SEEDS_PER_SQ_M:'посіяних насінин/м²',
    ESTABLISHED_PLANTS_PER_HA:'рослин/га',
    ESTABLISHED_PLANTS_PER_SQ_M:'рослин/м²',
    GERMINABLE_SEEDS_PER_SQ_M:'схожих насінин/м²',
    PURE_LIVE_SEEDS_PER_SQ_M:'чистих живих насінин/м²',
    SOWN_KG_PER_HA:'кг/га',
  };
  const d1RateUnit=value=>d1RateUnits[String(value||'').trim()]||'';
  function d1RateNumber(value,unit) {
    if(!isApiNumber(value))return 'не встановлено';
    const n=Number(value);
    const текст=n>=10000
      ? (n/1000).toLocaleString('uk-UA',{maximumFractionDigits:1})+' тис.'
      : n.toLocaleString('uk-UA',{maximumFractionDigits:1});
    return `${текст} ${d1RateUnit(unit)}`.trim();
  }
  const d1RateSeats={
    RECORDED_RATE_IS_BELOW_THE_ADVISORY_BAND:'записане число НИЖЧЕ довідкової смуги',
    RECORDED_RATE_IS_INSIDE_THE_ADVISORY_BAND:'записане число В МЕЖАХ довідкової смуги',
    RECORDED_RATE_IS_ABOVE_THE_ADVISORY_BAND:'записане число ВИЩЕ довідкової смуги',
  };
  /* ПОХІДНА КІЛЬКІСТЬ ІЗ МАСИ · дозвіл Власника §5. Дозвіл не на
     число, а на ОКРЕМУ похідну оцінку з пронесеною невизначеністю,
     тому в інтерфейсі це завжди ІНТЕРВАЛ із оголошеним припущенням. */
  const d1DerivedStates={
    DERIVED_COUNT_INTERVAL_LIES_WHOLLY_INSIDE_THE_SUPPORT:'увесь похідний інтервал лежить у перевіреній опорі',
    DERIVED_COUNT_INTERVAL_LIES_WHOLLY_OUTSIDE_THE_SUPPORT:'увесь похідний інтервал лежить ПОЗА перевіреною опорою',
    DERIVED_COUNT_INTERVAL_STRADDLES_THE_SUPPORT_BOUNDARY:'похідний інтервал ПЕРЕТИНАЄ межу опори',
    NO_DEFENSIBLE_THOUSAND_SEED_WEIGHT_ANCHOR_FOR_THIS_CROP:'захищуваного якоря маси тисячі насінин для цієї культури немає',
    THE_SECOND_CONVERSION_ASSUMPTION_HAS_NO_ANCHOR:'друге припущення перетворення без якоря',
  };
  function d1DerivedMarkup(e) {
    const d=e?.derived_count_from_mass;
    if(!d)return '';
    const стан=d1DerivedStates[String(d.state||'').trim()];
    const інтервал=isApiNumber(d.derived_low)&&isApiNumber(d.derived_high)
      ? `<p class="е03-derived-interval">Похідна кількість із маси: <b>${esc(d1RateNumber(d.derived_low,d.target_basis))} – ${esc(d1RateNumber(d.derived_high,d.target_basis))}</b> за припущеної маси тисячі насінин ${esc(String((d.thousand_seed_weight_assumed_g||[]).join('–')))} г${d.second_assumption_range?` і польової схожості ${esc(String(d.second_assumption_range.map(v=>Math.round(v*100)+' %').join('–')))}`:''}. Перевірена опора моделі: ${esc(d1RateNumber(d.support_low,d.target_basis))} – ${esc(d1RateNumber(d.support_high,d.target_basis))}.</p>`:'';
    return `<div class="е03-derived"><p class="е03-derived-state">${esc(стан||'стан похідного перетворення не названо')}.</p>${інтервал}
      <p class="е03-derived-note">Це ОКРЕМА похідна оцінка низької доказовості, а НЕ виміряна кількість насінин.${d.rests_on_an_assumed_tsw_not_a_measured_one===false
          ? ' Маса тисячі насінин ПАРТІЇ тут виміряна, тому інтервал стискається в точку, а перетворення маси в кількість є перетворенням одиниці, а не підстановкою припущення.'
          : ' Виміру маси тисячі насінин для ЦІЄЇ партії в даних немає, тому її значення припущене; це твердження про цей запис, а не про господарство взагалі.'} Записана норма лишається в кілограмах такою, як її записали. Відповідь тут — весь інтервал, а не його середина.</p>
      <details class="е03-derived-why"><summary>Звідки припущення?</summary>${d.thousand_seed_weight_source?`<p>${esc(d.thousand_seed_weight_source)}</p>`:''}${d.thousand_seed_weight_doi?`<p>DOI ${esc(d.thousand_seed_weight_doi)}</p>`:''}${d.thousand_seed_weight_primary_source_read===false?'<p>Повний текст цього джерела з цього середовища недосяжний: діапазон прочитано з реферату, і це сказано тут, а не замовчано.</p>':''}${d.what_the_tsw_source_does_not_give?`<p><b>Чого джерело НЕ дає:</b> ${esc(d.what_the_tsw_source_does_not_give)}</p>`:''}${d.second_assumption_source?`<p><b>Друге припущення (${esc(d.second_assumption||'')}):</b> ${esc(d.second_assumption_source)}</p>`:''}${d.why?`<p>${esc(d.why)}</p>`:''}${d.why_this_state?`<p>${esc(d.why_this_state)}</p>`:''}</details></div>`;
  }
  /* GO §C: там, де числа бути не може, поле-сезон не лишається в тиші —
     поруч із названою відмовою стоїть агрономічна довідка В ТІЙ САМІЙ
     одиниці. Довідка нічого не рахує: ні тонн, ні гривень, ні оптимуму,
     і відношення до смуги тут — не присуд практиці. */
  /* ── СЦЕНАРІЙ ПРИПУЩЕНОЇ М1000 · ОКРЕМИЙ КАНАЛ, НЕ ФАКТ ──────────
     ЩО БУЛО НЕ ТАК. `modelled_tsw_scenario` рахувався й виходив у
     payload, а екран показував лише ПОХІДНУ КІЛЬКІСТЬ із
     `derived_count_from_mass` — тобто інтервал насінин без жодного
     умовного ефекту. Читач бачив припущення й не бачив, що воно дає.

     Фактичний канал тут не торкається: `D18` лишається, записана маса
     лишається в кілограмах, а припущена М1000 не стає виміряною.
     Відповідь — весь інтервал, а не його середина, і підсмуга М1000,
     яка лишає кількість в опорі, названа прямо. */
  const d1TswStates={
    MODELLED_TSW_SCENARIO_ESTIMATED:'умовний ефект обчислено на припущеній М1000',
    MODELLED_TSW_SCENARIO_PRODUCED_NO_NUMBER:'сценарій числа не дав',
    NO_DERIVED_INTERVAL_SO_NO_SCENARIO:'похідного інтервалу немає, тому сценарій ні на чому будувати',
    DERIVED_INTERVAL_IS_WHOLLY_OUTSIDE_THE_SUPPORT_SO_NO_SCENARIO:
      'весь похідний інтервал поза випробуваною опорою моделі — там рахувати означало б екстраполювати',
  };
  const d1TswEndpoints={
    DERIVED_LOW_COUNT_CLIPPED_TO_SUPPORT:'нижній кінець похідної кількості (у опорі)',
    DERIVED_HIGH_COUNT_CLIPPED_TO_SUPPORT:'верхній кінець похідної кількості (у опорі)',
    INTERIOR_CURVE_ANCHOR:'внутрішня вершина кривої',
    INTERIOR_RESPONSE_KNOT:'внутрішня опорна точка кривої',
  };
  function d1TswScenarioMarkup(e) {
    const с=e?.modelled_tsw_scenario;
    if(!с)return '';
    const стан=d1TswStates[String(с.state||'').trim()];
    const маса=isApiNumber(с.recorded_mass_is_kept_as_recorded)
      ? `<p class="е03-tsw-mass">Записана маса лишається як записано: <b>${esc(d1RateNumber(с.recorded_mass_is_kept_as_recorded,с.recorded_mass_unit))}</b>. Її ніхто не переводив: похідна кількість стоїть в ІНШОМУ базисі й поруч, а не замість неї.</p>`:'';
    const мтн=(с.assumed_tsw_g||[]).length
      ? `<p class="е03-tsw-assumed">Припущена маса тисячі насінин: <b>${esc((с.assumed_tsw_g||[]).join('–'))} г</b>${с.assumed_tsw_role?` <small>(роль: ${esc(String(с.assumed_tsw_role))})</small>`:''}${с.assumed_tsw_source_url?` <small>джерело: ${esc(String(с.assumed_tsw_source_url))}</small>`:''}. Це ПРИПУЩЕННЯ, а не вимір партії; підтверджене значення партії його замінює.</p>`:'';
    const кільк=(с.derived_count_interval||[]).length===2&&isApiNumber(с.derived_count_interval[0])
      ? `<p class="е03-tsw-derived">Похідна кількість: <b>${esc(d1RateNumber(с.derived_count_interval[0],с.derived_count_unit))} – ${esc(d1RateNumber(с.derived_count_interval[1],с.derived_count_unit))}</b>${с.formula?` <small>${esc(String(с.formula))}</small>`:''}.</p>`:'';
    const відсік=с.interval_was_clipped_to_the_support&&(с.clipped_count_interval||[]).length===2
      ? `<p class="е03-tsw-clip">Оцінюється лише та частина інтервалу, яка справді в опорі: <b>${esc(d1RateNumber(с.clipped_count_interval[0],с.derived_count_unit))} – ${esc(d1RateNumber(с.clipped_count_interval[1],с.derived_count_unit))}</b>${(с.tsw_subrange_that_puts_the_count_inside_the_support_g||[]).length===2?`, і дає її підсмуга М1000 <b>${esc((с.tsw_subrange_that_puts_the_count_inside_the_support_g||[]).join('–'))} г</b>`:''}. ${esc(apiText(с.why_clipping_is_not_extrapolation)||'')}</p>`:'';
    const рядки=(с.effects_by_derived_rate||с.effects_by_derived_endpoint||[]).map(к=>{
      const є=isApiNumber(к.signed_delta_y_t_ha);
      const n=є?Number(к.signed_delta_y_t_ha):null;
      const тон=n===null?'neutral':n>0?'positive':n<0?'negative':'neutral';
      const альтНазва=(к.alternative_applicability==='TESTED_SUPPORT_EDGE_NOT_A_RECOMMENDATION')
        ? `${esc(d1TswAltWords[к.alternative]||к.alternative)} <small>(край ЛИШЕ випробуваної смуги, не рекомендація джерела)</small>`
        : esc(d1TswAltWords[к.alternative]||к.alternative);
      return `<li><b>${esc(d1TswEndpoints[к.derived_endpoint]||к.derived_endpoint)}</b> ${esc(d1RateNumber(к.derived_rate,с.derived_count_unit))} проти ${альтНазва} ${esc(d1RateNumber(к.alternative_rate,с.derived_count_unit))}: `
        +(є?`<strong class="${тон}">${esc(d1SignedTonnes(к.signed_delta_y_t_ha))}</strong>`
            :`<em class="е03-expert-absent">числа немає — ${esc(apiText(к.state)||'')}${к.why?` · ${esc(apiText(к.why))}`:''}</em>`)
        +'</li>';}).join('');
    const показСмуги=межі=>{
      if(!Array.isArray(межі)||межі.length!==2||!межі.every(isApiNumber))return 'числа немає';
      return межі.map(n=>`<strong class="${n>0?'positive':n<0?'negative':'neutral'}">${esc(d1SignedTonnes(n))}</strong>`).join(' … ');
    };
    const окремі=(с.effects_by_alternative||[]).map(а=>{
      const назва=esc(d1TswAltWords[а.alternative]||а.alternative);
      const опора=а.alternative_applicability==='TESTED_SUPPORT_EDGE_NOT_A_RECOMMENDATION'
        ? ' · випробуваний край, не рекомендація':'';
      const повний=а.covers_the_whole_supported_interval;
      return `<li class="е03-tsw-alternative"><b>${назва}</b> ${esc(d1RateNumber(а.alternative_rate,с.derived_count_unit))}${опора}.
        <p>Лише припущення М1000, за центральних параметрів кривої: ${показСмуги(а.tsw_only_span_t_ha)}.</p>
        <p class="е03-tsw-span">М1000 та оголошена чутливість відгуку: ${показСмуги(а.conditional_span_t_ha)}.</p>
        ${!повний?'<p>Повний інтервал для цієї альтернативи не оцінено.</p>':''}</li>`;
    }).join('');
    const смуга=окремі
      ? `<ul class="е03-tsw-alternatives">${окремі}</ul><p>Кожна альтернатива порівнюється окремо з похідною нормою A. Ці результати не складаються. Діапазони є умовними сценаріями, а не довірчими інтервалами; середина не є відповіддю.</p>`
      : (с.conditional_span_t_ha||[]).length===2
        ? `<p class="е03-tsw-span">Загальний розкид показаних сценаріїв: ${показСмуги(с.conditional_span_t_ha)}. Він охоплює різні альтернативи та припущення, не є оцінкою однієї дії чи довірчим інтервалом.</p>`:'';
    const немаЧисла=с.why_no_single_number
      ? `<p class="е03-tsw-why">${esc(apiText(с.why_no_single_number))}</p>`:'';
    const чому=с.why?`<p class="е03-tsw-why">${esc(apiText(с.why))}</p>`:'';
    return `<details class="е03-tsw" open><summary>Окремий сценарій на ПРИПУЩЕНІЙ М1000 · умовно, не факт</summary>
      <p class="е03-tsw-state">${esc(стан||apiText(с.state)||'стан сценарію не названо')}.</p>
      ${маса}${мтн}${кільк}${відсік}
      ${рядки?`<ul class="е03-tsw-effects">${рядки}</ul>`:''}${смуга}${немаЧисла}${чому}
      <p class="е03-tsw-note">Фактичний канал лишається НЕВІДОМИМ: рішення D18 говорить про ВИМІР партії, і підстановка припущення його не замінює. Цей сценарій не дає ні канонічної гривні, ні проведення в P2, ні припису сівалці. Підтверджене значення М1000 партії замінює припущення й міняє і число, і походження.</p></details>`;
  }
  const d1TswAltWords={
    THE_LOW_EDGE_OF_THE_CONDITION_REFERENCE:'нижня межа довідки умов',
    THE_HIGH_EDGE_OF_THE_CONDITION_REFERENCE:'верхня межа довідки умов',
  };
  function d1RateReferenceMarkup(e) {
    const д=e?.rate_reference_in_the_recorded_unit;
    if(!д)return '';
    if(!isApiNumber(д.band_low)||!isApiNumber(д.band_high))
      return `<p class="е03-rate-ref-absent">${esc(apiText(д.why)||'Довідки норми в записаній одиниці для цієї культури не оголошено.')}</p>`;
    const місце=d1RateSeats[String(д.where_the_recorded_rate_sits||'')]||'';
    return `<div class="е03-rate-ref"><p class="е03-rate-ref-band">Агрономічна довідка в ЗАПИСАНІЙ одиниці: <b>${esc(d1RateNumber(д.band_low,д.band_unit))} – ${esc(d1RateNumber(д.band_high,д.band_unit))}</b>${місце?` · ${esc(місце)}`:''}.</p>
      <p class="е03-rate-ref-note">Це дорадча довідка, а не дослід: вона не дає ні тонн, ні гривень, не є оптимумом цього господарства й не є приписом сівалці. Стояти поза смугою — не доведена втрата, стояти в ній — не доведений виграш.</p>
      <details class="е03-rate-ref-why"><summary>Звідки довідка?</summary><p>${esc(д.anchored_on||'')}</p>${д.why_the_band_is_this_wide?`<p>${esc(д.why_the_band_is_this_wide)}</p>`:''}${д.establishment_the_recommendation_assumes?`<p>Припущення про польову схожість: ${esc(д.establishment_the_recommendation_assumes)}</p>`:''}${д.sowing_window_the_recommendation_assumes?`<p>Вікно сівби, яке передбачає довідка: ${esc(д.sowing_window_the_recommendation_assumes)}</p>`:''}${(д.source_anchors||[]).length?`<ul>${д.source_anchors.map(я=>`<li>${esc(я.citation||я.url||'')} — доводить: ${esc(я.what_it_establishes||'')} · НЕ доводить: ${esc(я.what_it_does_not_establish||'')}</li>`).join('')}</ul>`:''}${(д.transfer_limits||[]).length?`<p><b>Межі переносу:</b></p><ul>${д.transfer_limits.map(м=>`<li>${esc(м)}</li>`).join('')}</ul>`:''}</details></div>`;
  }
  /* ── АГРОНОМІЧНА ЧИСЛОВА ТАБЛИЦЯ · ТІЛЬКИ В ЧИННІЙ ДИТИНІ НОРМИ ──
     Owner GO 2026-10-11 §5. Жодного редизайну: це компактна таблиця
     ВСЕРЕДИНІ вже наявної дитини «Норма висіву». Чотири таби екрана,
     згортний список полів, вибір поля, синхронізація сезону й грошовий
     UX не торкаються.

     ЧОМУ ОСНОВА ПИШЕТЬСЯ КОДОМ КНИГИ, А НЕ «тис. нас./га». Сторожа
     дитини норми забороняє в ній розмовну одиницю насінин — і не
     випадково: саме такою одиницею екран почав би ПРИЗНАЧАТИ норму.
     §5 водночас вимагає показати чинний інтервал книги «with same
     basis/stage». Обидві вимоги виконуються, якщо число стоїть при
     КАНОНІЧНОМУ базисі книги: `SOWN_PHYSICAL_SEEDS_PER_HA` — це точна
     назва виміряної речі, а не припис сівалці. */
  const d1WbBasisWords={
    SOWN_PHYSICAL_SEEDS_PER_HA:'фізично висіяні, на гектар',
    GERMINABLE_SEEDS_PER_HA:'схожі, на гектар',
    ESTABLISHED_PLANTS_PER_HA_AT_HARVEST:'рослини на збиранні, на гектар'};
  const d1WbRoleWords={
    RANGE:'смуга',
    POINT:'точка — не тверда межа',
    SCENARIO_POINT:'сценарна точка — не тверда межа',
    APPROXIMATE_POINT:'орієнтовна точка — не тверда межа',
    APPROXIMATE_POINT_NOT_A_LIMIT:'орієнтовна точка, яку книга прямо НЕ вважає межею',
    UPPER_LIMIT:'лише верхня межа',
    LOWER_LIMIT:'лише нижня межа'};
  const d1WbStateWords={
    WORKBOOK_VERDICT:'',
    ROW_GIVES_A_POINT_NOT_A_BAND_SO_NO_DEFICIT_IS_ASSERTED:
      'Рядок книги дає точку, а не смугу: напрям названо, недобору не оголошено.',
    APPLICABLE_ROWS_EXIST_BUT_NONE_DECLARES_ITSELF_A_LIMIT:
      'Придатні рядки є, але кожен книга оголошує орієнтовною точкою, що НЕ є межею.',
    APPLICABLE_ROWS_CONFLICT_AND_NO_TIE_BREAKER_IS_JUSTIFIED:
      'Кілька придатних рядків того самого щабля дають різні інтервали. Їх не усереднено: конфлікт джерел показано як конфлікт.',
    NO_ROW_SHARES_THE_RECORDED_BASIS:
      'Жоден рядок книги не оголошений у тій самій одиниці, що записана норма.',
    NO_ROW_CONDITION_MATCHES_THIS_FIELD_SEASON:
      'Рядки в тій самій одиниці є, але жоден не описує умови цього поле-сезону.',
    CROP_IS_NOT_GOVERNED_BY_THIS_MATRIX:
      'Нормою цієї культури книга не керує.',
    NO_RECORDED_RATE:'Записаної норми немає.'};
  const d1WbDirWords={
    RECORDED_RATE_IS_INSIDE_THE_ROW_VALUE:'усередині',
    RECORDED_RATE_IS_ABOVE_THE_ROW_VALUE:'вище',
    RECORDED_RATE_IS_BELOW_THE_ROW_VALUE:'нижче'};
  const d1WbWindowWords={
    RECORDED_DATE_IS_INSIDE_THIS_WINDOW:'у межах',
    RECORDED_DATE_IS_OUTSIDE_THIS_WINDOW:'поза межами',
    WINDOW_HAS_NO_MACHINE_READABLE_DATES:'вікно без дат',
    NO_RECORDED_SOWING_DATE:'дати сівби не записано'};
  const d1WbInt=v=>isApiNumber(v)
    ?Number(v).toLocaleString('uk-UA',{maximumFractionDigits:0}):null;
  function d1WbRow(назва,значення,нота) {
    if(значення===null||значення===undefined||значення==='')
      return `<tr><th>${esc(назва)}</th><td class="е03-wb-absent">не встановлено${нота?` · ${esc(нота)}`:''}</td></tr>`;
    return `<tr><th>${esc(назва)}</th><td>${значення}${нота?` <small>${esc(нота)}</small>`:''}</td></tr>`;
  }
  function d1WbClimateRows(пк) {
    if(!пк)return '';
    if(пк.state!=='PRE_SOWING_WINDOWS_READ')
      return d1WbRow('Передсівний клімат фази',null,
        apiText(пк.why)||String(пк.state||''));
    return (пк.windows||[]).map(в=>{
      const ід=в?.window?.window_id||'';
      if(в.state!=='PRE_SOWING_CLIMATOLOGY_READY')
        return d1WbRow(`Фазове вікно ${ід}`,null,apiText(в.why)||String(в.state||''));
      const п=(в.candidate_working_periods||[]).filter(x=>x.state==='QUANTILES_READY');
      if(!п.length)return d1WbRow(`Фазове вікно ${ід}`,null,'вибірка завузька, щоб називати розподіл');
      const рядки=п.map(x=>`${esc(x.period_id)}: ${esc(String(d1WbInt(x.p10_mm)))} / <b>${esc(String(d1WbInt(x.p50_mm)))}</b> / ${esc(String(d1WbInt(x.p90_mm)))} мм · n=${esc(String(x.n))}${x.w09&&x.w09.profile?` · профіль ${esc(x.w09.profile)}`:''}`).join('<br>');
      const згода=в.periods_agree_on_the_profile===null
        ?'профіль A/B/C для цього вікна не рахувався'
        :(в.periods_agree_on_the_profile?'названі періоди дають той самий профіль'
          :'названі періоди дають РІЗНИЙ профіль — розбіжність показано, не усереднено');
      return d1WbRow(`Фазове вікно ${ід} · p10/p50/p90`,рядки,
        `${згода}; робочий період не обрано (рішення D23)`);
    }).join('');
  }
  function d1WorkbookTableMarkup(direction) {
    if(direction?.component_assessments?.rate_expert_response?.owner_matrix_version)return '';
    const e=direction?.component_assessments?.rate_expert_response;
    if(!e||!e.crop_is_governed_by_the_canonical_workbook)return '';
    const в=e.workbook_rate_verdict||{};
    const пі=в.matrix_selection||{};
    const см=e.workbook_reference_band||{};
    const ба=e.basis_vocabulary_alignment||{};
    const пк=direction?.component_assessments?.pre_sowing_phase_climate;
    const умови=e.conditions_read||{};
    const смугаТекст=(isApiNumber(см.adjusted_from)||isApiNumber(см.adjusted_to))
      ? `<b>${esc(String(d1WbInt(см.adjusted_from)??'—'))} – ${esc(String(d1WbInt(см.adjusted_to))??'—')}</b> <code>${esc(в.row_basis||'')}</code>${(см.adjusted_from!==см.row_from||см.adjusted_to!==см.row_to)?`<br><small>рядок книги до поправок: ${esc(String(d1WbInt(см.row_from)??'—'))} – ${esc(String(d1WbInt(см.row_to))??'—')}</small>`:''}`
      : null;
    const поправки=(см.adjustments_applied||[]).map(п=>esc(п.adjustment_id)).join(', ');
    const станСлова=d1WbStateWords[String(e.workbook_state||'')];
    const вікна=(в.sourced_sowing_windows||[]);
    const придатні=(пі.applicable||[]).map(a=>`${esc(a.rule_id)} (${esc(a.range_role||'')})`).join(', ');
    const конфлікт=(пі.conflicting_rows||[]).map(c=>esc(c.rule_id)).join(', ');
    const відкладені=((пі.conflict_resolution||{}).set_aside||[]).map(c=>esc(c.rule_id)).join(', ');
    const неМежі=(пі.rows_that_decline_to_be_a_limit||[]).map(c=>esc(c.rule_id)).join(', ');
    return `<section class="е03-wb"><h5>Агрономічна довідка книги · ${esc((e.rate_authority||{}).matrix_version||'')}</h5>
      <table class="е03-wb-table"><tbody>
      ${d1WbRow('Записана норма',e.recorded_rate_unit_text?esc(apiText(e.recorded_rate_unit_text)):null,
        ба.product_basis?`оригінальний базис ${ба.product_basis}`:'')}
      ${d1WbRow('Базис у словнику книги',ба.workbook_basis?`<code>${esc(String(ба.workbook_basis))}</code> <small>${esc(d1WbBasisWords[ба.workbook_basis]||'')}</small>`:null,
        ба.is_a_vocabulary_alignment_not_a_unit_conversion?'вирівнювання назв, не перерахунок':'')}
      ${d1WbRow('Правило книги',в.rule_id?`<code>${esc(в.rule_id)}</code>`:null,
        в.rule_status?`статус ${в.rule_status} · доказовість ${в.evidence_strength||'—'}`:'')}
      ${d1WbRow('Чинний інтервал для цих умов',смугаТекст,
        поправки?`поправки застосовано: ${поправки}`:'поправок не застосовано')}
      ${d1WbRow('Роль інтервалу',в.range_role?esc(d1WbRoleWords[в.range_role]||в.range_role):null,
        в.a_point_is_not_a_hard_limit?'точка не стає твердою межею':'')}
      ${d1WbRow('Де стоїть записана норма',e.workbook_direction?esc(d1WbDirWords[e.workbook_direction]||e.workbook_direction):null,
        'напрям, а не недобір')}
      ${d1WbRow('Придатні рядки',придатні||null,
        `розглянуто ${esc(String(пі.rows_considered??'—'))}, у записаній одиниці ${esc(String(пі.rows_sharing_the_recorded_basis??'—'))}`)}
      ${конфлікт?d1WbRow('Конфлікт рядків',конфлікт,'не усереднено: PR02'):''}
      ${відкладені?d1WbRow('Відкладено як неперевірні',відкладені,'клас строку без дат — звірити нічим'):''}
      ${неМежі?d1WbRow('Рядки, які книга не вважає межею',неМежі,'довідкою не стають'):''}
      ${d1WbRow('Джерела рядка',(в.source_ids||[]).map(esc).join(', ')||null)}
      ${d1WbRow('Строк сівби за записом',умови.recorded_sowing_date?esc(String(умови.recorded_sowing_date)):null)}
      ${вікна.length?d1WbRow('Джерельні вікна сівби',вікна.map(w=>`<code>${esc(w.rule_id)}</code> ${esc(String(w.window_text||''))} — ${esc(d1WbWindowWords[w.verdict]||w.verdict||'')}`).join('<br>'),'вікна не зводяться в одне'):''}
      ${d1WbRow('Міжряддя за записом',isApiNumber(умови.row_spacing_cm)?`${esc(String(умови.row_spacing_cm))} см`:null,
        'з переліку техніки НЕ виводиться')}
      ${d1WbRow('ЄКО / органічна речовина',
        (isApiNumber(умови.cation_exchange_capacity)||isApiNumber(умови.organic_matter_percent))
        ?`${esc(String(умови.cation_exchange_capacity??'—'))} / ${esc(String(умови.organic_matter_percent??'—'))} %`:null,
        умови.soil_texture_class?`текстура ${умови.soil_texture_class}`:'')}
      ${d1WbClimateRows(пк)}
      </tbody></table>
      ${станСлова?`<p class="е03-wb-state">${esc(станСлова)}</p>`:''}
      ${в.why_this_verdict?`<p class="е03-wb-why">${esc(apiText(в.why_this_verdict))}</p>`:''}
      <p class="е03-wb-note">Це довідка затвердженої книги, а не припис сівалці й не дослід цього господарства. Вона не дає ні тонн, ні гривень: поправка у відсотках до НАСІННЯ не є відсотком урожаю (рішення D26). Стояти поза інтервалом — не доведена втрата, стояти в ньому — не доведений виграш.</p>
      <p class="е03-wb-note">Передсівний шар каже те, що можна було знати НА ДАТУ РІШЕННЯ. Фактична погода сезону — окремий шар: правило W15 і рішення D24 не дозволяють карати за дощ, якого на дату сівби ніхто не міг знати.</p>
      </section>`;
  }
  function d1OwnerWeatherMarkup(context) {
    const w=context?.phase_weather||{};
    const n=x=>isApiNumber(x)?Number(x).toLocaleString('uk-UA',{maximumFractionDigits:1}):'—';
    if(!['Кукурудза','Соняшник','Соя','Горох','Гречка'].includes(context?.matrix_crop))return '';
    const windowText=p=>p?.from&&p?.to
      ?`${p.from[1]}.${p.from[0]}–${p.to[1]}.${p.to[0]}`:'не визначено';
    const row=(label,x)=>{
      const p=x?.phase;
      const periods=x?.candidate_periods||[];
      const rain=isApiNumber(x?.actual_precipitation_mm)?` Опади: ${n(x.actual_precipitation_mm)} мм.`:'';
      const evidence=periods.map(r=>`${r.first_year}–${r.last_year}: ${r.n} повних років, медіана ${n(r.median_mm)} мм`).join('; ');
      return `<p><b>${esc(label)}:</b> ${esc(x?.class||'клас не встановлено')}. Період ${esc(windowText(p))}.${rain} ${esc(x?.why||'')}</p>`
        +(p?`<p>Межі фази наближені, за наявною моделлю розвитку культури; це не записана дата цвітіння. ${esc(p.source||'')}</p>`:'')
        +(evidence?`<p>Погодна опора: ${esc(evidence)}. Суми опадів обчислено окремо за кожен рік; клас приймається лише за збігу результатів перевірених періодів.</p>`:'');
    };
    return `<details class="е03-rate-ref-why"><summary>Яку погоду використано</summary>`
      +row('Минулий сезон',w)+row('Майбутній умовний сезон',w.future)
      +`<p>Минулі опади пояснюють отриманий результат, а не оцінюють передбачливість агронома. Майбутній сценарій спирається на місцеву медіану; фактичну майбутню погоду не підставлено.</p></details>`;
  }

  function d1OwnerStartMarkup(context) {
    const thermal=context?.thermal_sowing_window||{};
    const start=context?.emergence_weather||{};
    const windows=(thermal.candidate_periods||[]).map(p=>{
      const w=p.window, z=p.sensitivity_window;
      return `${p.from_year}–${p.to_year}: ${w[0][1]}.${w[0][0]}–${w[1][1]}.${w[1][0]}`
        +(z?`; за порога ${p.sensitivity_threshold_c} °C — ${z[0][1]}.${z[0][0]}–${z[1][1]}.${z[1][0]}`:'');
    });
    const one=(label,x)=>!x?'':`<p><b>${esc(label)}:</b> ${x.dry===true?'сухий старт':x.dry===false?'типова весняна волога за припущенням власника':'умови старту не визначено'}. ${esc(x.why||'')}</p>`;
    if(!windows.length&&!start.past&&!start.future)return '';
    return `<details><summary>Строк сівби та умови сходів</summary>`
      +(windows.length?`<p>Місцеві вікна: ${esc(windows.join('; '))}. П’ять діб стійкого прогрівання, потім десять днів оптимального вікна. Температура шару 0–7 см — модельований наближений вхід для посівного шару 0–10 см.</p>`:'')
      +one('Минулий старт',start.past)+one('Майбутній типовий старт',start.future)
      +`<p>Сухий старт — 14 днів без дощу після сівби, день сівби не включено. Типовий весняний запас вологи — погоджене припущення власника, не вимір вологості чи гарантія дружних сходів.</p></details>`;
  }

  function d1OwnerAssessmentReason(a,why) {
    a=a||{};
    const reasons={
      NO_RECORDED_RATE:'Норму висіву не записано.',
      INVALID_RECORDED_RATE:'Запис норми не є додатним скінченним числом.',
      NO_MATRIX:'Для цих умов діапазон не встановлено.',
      NO_MISMATCH_DETECTED:'Записана кількість у погодженому діапазоні. Це не доводить нульових втрат.',
      NEAR_BOUNDARY_NO_NUMERIC:'Відхилення до 2%: числовий штраф не призначається. Межі норми не розширено.',
      OUTSIDE_APPROVED_RESPONSE_DOMAIN:'Відхилення за межами погодженого профілю; продовжувати криву не можна.',
      AMBIGUOUS_MODEL_TSW:'За різної модельної М1000 висновок змінюється. Єдиного відсотка втрат немає.',
      MODEL_TSW_NOT_FULLY_SUPPORTED:'Частина інтервалу М1000 виходить за область числової оцінки.',
      NO_TSW_INPUT:'Немає виміряної чи погодженої модельної М1000 для переведення кг у насінини.',
      NOT_A_PHYSICAL_SEEDING_UNIT:'Одиницю запису не можна ототожнити з фізично висіяними насінинами.'
    };
    return reasons[a.state]||why||'Бракує придатних умов для числової оцінки.';
  }
  function d1OwnerResultMarkup(a,why) {
    a=a||{};
    const n=x=>isApiNumber(x)?Number(x).toLocaleString('uk-UA',{maximumFractionDigits:3}):'не визначено';
    const p=a.loss_percent;
    if(p&&a.response_extension?.rule==='HOLD_LAST_APPROVED_KNOT')return `<p><b>Модельний штраф за відхилення норми: ${n(p.central)}%</b>; діапазон сценаріїв ${n(p.min)}–${n(p.max)}%.</p><p>${a.response_extension.central_is_capped===false?'Частина діапазону М1000 виходить за опору; тільки для неї утримується останній відсоток.':'За межами опорного профілю утримується його останній відсоток.'} Це погоджене експертне припущення з низькою впевненістю, а не виміряна втрата врожаю.</p>`;
    return p?`<p>Умовний недобір: <b>${n(p.min)}–${n(p.max)}%</b>; центральна експертна оцінка <b>${n(p.central)}%</b>.</p>`
      :`<p>${esc(d1OwnerAssessmentReason(a,why))}</p>`;
  }
  function d1FutureAbsenceReason(e) {
    const a=e?.future_assessment||{};
    if(a.state&&a.state!=='OWNER_LOW_RESPONSE_ESTIMATED')
      return d1OwnerAssessmentReason(a,e.matrix_context?.future_missing_reason||a.why);
    if(!isApiNumber(e?.future_yield_baseline?.yield_t_ha))
      return 'Для цієї культури на цьому полі немає придатної окремої основи майбутньої врожайності.';
    return 'Основу врожайності встановлено, але придатний перерахунок у тонни не отримано. Потрібно перевірити зв’язок оцінки з її розрахунком.';
  }
  function d1FutureStatusMarkup(e) {
    if(e.future_conditional_delta_t_ha)
      return '<p>Майбутня оцінка не змінює еталон урожайності й не додається до історичного недобору.</p>';
    const baseline=e.future_yield_baseline;
    return `<p>Майбутні тонни не визначено: ${esc(d1FutureAbsenceReason(e))}</p>`
      +(isApiNumber(baseline?.yield_t_ha)?`<p>Основа майбутньої врожайності вже є: <b>${num(baseline.yield_t_ha,2)} т/га</b>; медіана власної історії цієї культури, сезони ${esc((baseline.source_seasons||[]).join(', '))}. Це умовна основа, не прогноз.</p>`:'')
      +'<p>Відсутня оцінка не означає нуль. Минулі тонни сюди не переносяться.</p>';
  }
  function d1SeedResourceMarkup(r) {
    if(!r)return '';
    const n=x=>x!=null&&Number.isFinite(Number(x))?Number(x).toLocaleString('uk-UA',{maximumFractionDigits:2}):'не визначено';
    const span=x=>!x?'не визначено':Number(x.min)===Number(x.max)?n(x.central):`${n(x.min)}–${n(x.max)}`;
    const p=r.price||{};
    const cost=p.pack_basis==='KG_OF_SEED'?`${n(p.uah_per_kg)} грн/кг`
      :`${n(p.pack_uah)} грн / ${n(p.pack_count)} ${p.pack_basis==='GERMINABLE_SEEDS_PER_PACK'?'схожих':'фізичних'} насінин`;
    const vat={INCLUDED_IN_ALL_SELECTED_QUOTES:'у вибраних котируваннях ПДВ включено',INCL_VAT:'ПДВ включено',EX_VAT:'без ПДВ'}[p.vat]||'статус ПДВ не підтверджений однозначно';
    const cls={VERIFIED_SAME_LOT_INVOICE:'ціна тієї самої партії',FARM_SCOPED_SEED_PRICE:'погоджена ціна господарства',DATED_OWNER_AUTHORIZED_SEED_MARKET_REFERENCE:'погоджений ринковий референс'}[p.price_class]||'джерело ціни не встановлено';
    const shown=r.loss_uah_ha&&!r.why_absent;
    const title=r.state==='NO_EXCESS'?'Перевитрата насіння — 0 грн/га':`Втратили · ${esc(r.label||'Надлишкове використання посівного матеріалу')}`;
    return `<section class="е03-seed-resource ${shown&&r.state!=='NO_EXCESS'?'negative':''}"><h4>${title}</h4>`
      +`<p>Записана норма: <b>${esc(d1RateNumber(r.recorded_rate,r.recorded_basis))}</b>. Верхній погоджений орієнтир: <b>${n(r.upper_bound_seeds_ha)} фізичних насінин/га</b>.</p>`
      +(r.excess_seeds_ha?`<p>Надлишок: <b>${span(r.excess_seeds_ha)} насінин/га</b>${r.excess_kg_ha?` · <b>${span(r.excess_kg_ha)} кг/га</b>`:''}.</p>`:'')
      +(r.price?`<p>Ціна насіння: <b>${cost}</b> · ${cls}; ${vat}. Дата ціни: ${esc(p.as_of||'не визначена')}.</p>`:'')
      +(shown?`<p class="е03-seed-resource-value"><b>${span(r.loss_uah_ha)} грн/га</b>${r.loss_uah_field?` · ${span(r.loss_uah_field)} грн на поле (${n(r.area_ha)} га)`:`. На поле не підсумовано: ${esc(r.area_missing_reason||'площу не підтверджено')}`}.</p>`
        :`<p>Вартість не розраховано: ${esc(r.why_absent||'потрібні сумісні входи')}. Це не нуль.</p>`)
      +(r.count_input?.modelled||r.mass_conversion?.modelled?'<p><b>Модельний вхід:</b> використано погоджену М1000, а не вимір партії. Кількість і гривні залежать від цього припущення.</p>':'')
      +(r.count_input?.tsw_g?`<p>М1000: ${n(r.count_input.tsw_g[0])}${r.count_input.tsw_g[0]!==r.count_input.tsw_g[2]?`–${n(r.count_input.tsw_g[2])}`:''} г.</p>`:'')
      +`<p>Орієнтовна ресурсна оцінка${p.price_class==='DATED_OWNER_AUTHORIZED_SEED_MARKET_REFERENCE'?` у цінах ${esc(p.as_of||'')}; не фактична сума історичної закупівлі`:''}. Вплив норми на врожай оцінюється окремо. Ці гривні не додаються до недобору врожаю, yield gap чи майбутньої вигоди.</p>`
      +`<details><summary>Джерело й межі оцінки</summary><p>Ціна: ${esc(p.source||'не встановлено')}. Версія: ${esc(p.version||r.price_registry_version||'')}. Клітинка: ${esc(r.rule_id||'не визначена')}.</p><p>Різниця з верхнім погодженим орієнтиром, який не є доведеним економічним оптимумом. Історичний контекст пояснює минулий сезон; це не оцінка рішення за погодою, невідомою на дату сівби. Розрахунок не потребує відсотка недобору врожаю.</p></details></section>`;
  }
  function d1ExpertMarkup(direction) {
    const e=direction?.component_assessments?.rate_expert_response;
    if(!e)return '';
    if(e.owner_matrix_version){
      const n=x=>isApiNumber(x)?Number(x).toLocaleString('uk-UA',{maximumFractionDigits:3}):'не визначено';
      const context=e.matrix_context||{};
      const render=(a,title,why)=>{
        a=a||{};
        const band=isApiNumber(a.reference_low)&&isApiNumber(a.reference_high)
          ?`<p>Орієнтир: <b>${n(a.reference_low)}–${n(a.reference_high)} фізично висіяних насінин/га</b>.</p>`:'';
        const result=d1OwnerResultMarkup(a,why);
        const editorial=String(a.matrix_status||'').includes('OWNER_APPROVED')?'':
          (a.rule_id?'<p>Клітинка має окремий експертний статус; вона не позначена як затверджений власником норматив.</p>':'');
        return `<div class="е03-expert-owner-case"><h5>${esc(title)}</h5>${band}${result}${editorial}</div>`;
      };
      const referenceRows=(e.reference_scenarios?.past?.scenarios||[]).map(x=>{
        const a=x.reference||{},conditions=Object.values(x.assumptions||{}).join(' · ')||'За відомими умовами поля';
        return `<li>${esc(conditions)}: <b>${isApiNumber(a.reference_low)&&isApiNumber(a.reference_high)?`${n(a.reference_low)}–${n(a.reference_high)} насінин/га`:'фізичний діапазон для цього варіанта не встановлено'}</b></li>`;
      }).join('');
      const referenceMarkup=referenceRows?`<section class="е03-reference-only"><h5>Довідкові норми за умовами поля</h5><ul>${referenceRows}</ul><small>Це орієнтири моделі, а не записана норма, оцінка виконаної операції чи розрахована прибавка.</small></section>`:'';
      const input=e.count_input||{};
      const span=v=>v?.[0]===v?.[2]?n(v?.[0]):`${n(v?.[0])}–${n(v?.[2])}`;
      const ownerTsw=input.owner_tsw_assumption;
      const model=input.modelled?`<p><b>Модельний вхід — окремо:</b> М1000 ${span(input.tsw_g)} г; похідна кількість ${span(input.values)} насінин/га. Це не вимір партії. ${ownerTsw?`Задано Власником для цієї культури й господарства; використовується як робоче припущення до наступного уточнення. Дата: ${esc(ownerTsw.declared_on||'')}. `:''}${esc(input.mass_purity_assumption||'')}</p>`:'';
      const tonnes=e.hypothetical_past_delta_t_ha;
      const delta=tonnes?`<p>Умовний перерахунок за фактичною врожайністю: <b>${n(tonnes.min)}–${n(tonnes.max)} т/га</b>; центрально ${n(tonnes.central)} т/га. Це припущений недобір, не доведена втрата цього поля${input.modelled?'; розрахунок також залежить від модельної М1000':''}.</p>`:'';
      const group=context.field_grouping||{};
      const modelChem=(group.chemistry||[]).filter(q=>String(q.value_source||'').startsWith('MODELLED')&&isApiNumber(q.value));
      const grouping=(group.group?`<p>Група для матриці: ${esc(group.group)}.</p>`:'')
        +(group.cec_source==='MODELLED_FARM_MEAN'?'<p><b>Модельний вхід:</b> ЄКО взята як середнє господарства.</p>':'')
        +(modelChem.length?`<p><b>Модельні входи:</b> ${esc(modelChem.map(q=>q.element).join(', '))} взяті як середні сумісних аналізів господарства.</p>`:'');
      return `<section class="е03-expert"><h4>Норма висіву · оцінка для умов поля</h4>`
        +`<p>Записана норма: <b>${esc(d1RateNumber(e.recorded_rate,e.recorded_rate_basis))}</b>.</p>${model}${grouping}`
        +referenceMarkup+d1SeedResourceMarkup(e.seed_resource_loss)
        +(e.context_scenarios?.past?d1ContextScenariosMarkup(e.context_scenarios.past):render(e.past_assessment,'Пояснення минулого сезону',context.past_missing_reason)+delta+d1ConditionalMoneyMarkup(e.past_money_valuation))
        +(e.yield_gap_relation?.possible_contribution_t_ha?`<p>Можливий внесок у прийнятий недобір урожаю: ${n(e.yield_gap_relation.possible_contribution_t_ha.min)}–${n(e.yield_gap_relation.possible_contribution_t_ha.max)} т/га; не більший за сам недобір ${n(e.yield_gap_relation.accepted_shortfall_t_ha)} т/га. Це не доведена причинна частка й не додаткова сума втрат.</p>`:'')
        +(e.context_scenarios?.future?d1ContextScenariosMarkup(e.context_scenarios.future):render(e.future_assessment,'Та сама практика за майбутніх умов',context.future_missing_reason))
        +(e.future_conditional_delta_t_ha?`<p>Умовне усунення невідповідності норми: <b>+${n(e.future_conditional_delta_t_ha.min)}…+${n(e.future_conditional_delta_t_ha.max)} т/га</b>; центрально +${n(e.future_conditional_delta_t_ha.central)} т/га. Основа: медіана власних урожаїв цієї культури ${n(e.future_yield_baseline?.yield_t_ha)} т/га, сезони ${esc((e.future_yield_baseline?.source_seasons||[]).join(', '))}. Це умовний сценарій, не гарантований приріст.</p>`:'')
        +(e.future_conditional_delta_t_ha&&e.future_yield_baseline?.observations===1?'<p>В основі майбутнього сценарію лише один завершений урожай. За однакової основи й відсотка величина може збігатися з минулою оцінкою. Це не друге підтвердження ефекту; минулу та майбутню суми не додають.</p>':'')
        +(e.context_scenarios?.future?'':d1ConditionalMoneyMarkup(e.future_money_valuation))
        +d1OwnerWeatherMarkup(context)+d1OwnerStartMarkup(context)
        +`<details><summary>Підстави оцінки</summary><p>Матриця та профілі власника, пакет v2 від 13.10.2026. Клітинка: ${esc(e.past_assessment?.rule_id||'не визначена')}.</p><p>Строк сівби: ${context.sowing_window_source==='LOCAL_MEDIAN_TEMPERATURE'?'вікно за місцевою медіанною температурою':'погоджений регіональний календарний орієнтир, а не розрахована місцева медіана'}.</p><p>Центральний відсоток і діапазон — експертні параметри власника. Дослідницьке джерело саме по собі не доводить ці відсотки на цьому полі.</p></details>`
        +(e.context_scenarios?.future?'':d1FutureStatusMarkup(e))
        +`<p>Відсотки — погоджене експертне припущення, не статистичний довірчий інтервал і не прогноз. Їх не додають до втрат від погоди, живлення чи гібрида.</p></section>`;
    }
    const стан=String(e.state||'');
    const присуд=d1RateVerdict(e.suitability);
    const пояснення=d1ExpertStates[стан];
    const записана=`<p class="е03-expert-recorded">Записана норма: <b>${esc(d1RateNumber(e.recorded_rate,e.recorded_rate_basis))}</b>.</p>`;
    /* Числова крива може бути коректною як математика й НЕПРИДАТНОЮ як
       присуд цьому полю. Коли джерело саме показує різні напрями ефекту
       за гібридом і удобренням, ні смугу, ні тонни не подаємо як
       агрономічно встановлені для записаної практики. */
    if(e?.rate_misfit_applicability_gate?.status==='SOURCE_DIRECTION_CONFLICT')
      return `<section class="е03-expert"><h4>Норма висіву · застосовність джерела</h4>${записана}`
        +`<p class="е03-expert-verdict unknown"><strong>Чи була норма завеликою або замалою — не встановлено.</strong></p>`
        +`<p class="е03-expert-verdict-why">${esc(e.why_this_verdict||e.why||'Напрям впливу джерело для цих умов не визначає.')}</p>`
        +`<p class="е03-expert-absent">Ефект у т/га та гривнях тут не розраховано. Це невідоме, а не нуль і не підтвердження правильної норми.</p>`
        +`</section>`;
    /* ДОВІДКА УМОВ — РЕЗУЛЬТАТ ОЦІНКИ, А НЕ ОБРАНИЙ ВХІД. Тому вона
       стоїть перед будь-яким числом, разом із тим, чому вона тут
       кредитна. */
    const довідка=isApiNumber(e.condition_reference_low)&&isApiNumber(e.condition_reference_high)
      ? `<p class="е03-expert-ref">Довідка для умов цього поле-сезону: <b>${esc(d1RateNumber(e.condition_reference_low,e.condition_reference_unit))} – ${esc(d1RateNumber(e.condition_reference_high,e.condition_reference_unit))}</b>. Це результат агрономічної оцінки за названим джерелом, а не медіана господарства й не число, обране заради порівняння в гривні. Сама смуга не є доведеним оптимумом цього господарства й сама по собі не дає ні тонн, ні гривень.</p>`:'';
    /* ПРИСУД ПЕРШИМ. Він і є відповіддю на питання «правильно чи
       неправильно», навіть коли захищуваного числа немає. */
    const присудРядок=присуд
      ? `<p class="е03-expert-verdict ${присуд.тон}"><strong>${esc(присуд.слово)}</strong></p><p class="е03-expert-verdict-why">${esc(присуд.пояснення)}</p>`:'';
    const рівень=d1RateApplicability[String(e.input_applicability||'').trim()];
    const непокрито=(e.sensitivity_span_does_not_cover||[]).map(d1Dimension).filter(Boolean);
    const придатність=рівень
      ? `<p class="е03-expert-applicability">Придатність входів: ${esc(рівень)}.${непокрито.length?` Смуга чутливості НЕ покриває: ${esc(непокрито.join(', '))} — ці виміри прочитані й названі, але точкову оцінку вони не рухали, і множника розширення для них не вигадано.`:''}</p>`:'';
    /* ── НОРМА ВСЕРЕДИНІ ДОВІДКИ · ПРИСУД ПЛЮС НАЗВАНІ ПАРИ ────────
       Приймання Власника, пункт 3: шар більше не призначає `B := A` і
       не друкує вироджений нуль як ефект. Картка показує ЯКІСНИЙ
       присуд окремо від ЧИСЕЛ конкретних названих пар, і тотожне
       порівняння стоїть видимим, але прямо заперечує, що щось
       доводить. */
    if(Array.isArray(e.numeric_effects_by_named_alternative)){
      const назвиАльт={
        THE_LOW_EDGE_OF_THE_CONDITION_REFERENCE:'нижня межа довідки умов',
        THE_HIGH_EDGE_OF_THE_CONDITION_REFERENCE:'верхня межа довідки умов',
        THE_STRATUM_CURVE_ANCHOR:'якір кривої страти',
        THE_LOW_EDGE_OF_THE_TESTED_SUPPORT:'найнижча ПЕРЕВІРЕНА норма',
        THE_HIGH_EDGE_OF_THE_TESTED_SUPPORT:'найвища ПЕРЕВІРЕНА норма',
      };
      const станиАльт={
        EFFECT_OF_THIS_NAMED_PAIR_ESTIMATED:'ефект цієї пари обчислено',
        IDENTICAL_TO_THE_RECORDED_RATE:'ЗБІГАЄТЬСЯ із записаною нормою · пара вироджена',
        ALTERNATIVE_IS_NOT_DECLARED_BY_THIS_STRATUM:'страта цієї точки не оголошує',
      };
      const рядкиПар=e.numeric_effects_by_named_alternative.map(п=>{
        const є=isApiNumber(п.signed_delta_y_t_ha);
        const n=є?Number(п.signed_delta_y_t_ha):null;
        const тон=n===null?'neutral':n>0?'positive':n<0?'negative':'neutral';
        const число=є
          ? `<strong class="${тон}">${esc(d1SignedTonnes(п.signed_delta_y_t_ha))}</strong>${isApiNumber(п.signed_delta_y_low_t_ha)?` <small>(${esc(d1SignedTonnes(п.signed_delta_y_low_t_ha))} … ${esc(d1SignedTonnes(п.signed_delta_y_high_t_ha))})</small>`:''}`
          : `<em class="е03-expert-absent">числа немає — ${esc(станиАльт[п.state]||apiText(п.state)||'')}</em>`;
        return `<li><b>${esc(назвиАльт[п.alternative]||п.alternative)}</b>`
          +`${isApiNumber(п.alternative_rate)?` — ${esc(d1RateNumber(п.alternative_rate,п.alternative_rate_unit))}`:''}: ${число}`
          +`<small> ${esc(п.why_this_alternative_is_named||'')}</small>`
          +`${п.why?`<small> · ${esc(apiText(п.why))}</small>`:''}</li>`;
      }).join('');
      const т=e.identity_comparison||{};
      return `<section class="е03-expert"><h4>Присуд про норму висіву · ${esc(ПІДПИС_ЕКСПЕРТА)}</h4>${записана}${довідка}${присудРядок}${придатність}
      <p class="е03-expert-main е03-expert-qualitative">${e.suitability_is_not_assessed_here
          ? `<strong class="unknown">Придатність норми НЕ оцінюється.</strong>`
          : `<strong class="neutral">Норма придатна для цих умов.</strong>`} <small>${esc(apiText(e.qualitative_verdict_uk)||'')} Це ЯКІСНИЙ висновок, а не число.</small></p>
      ${e.suitability_is_not_assessed_here?`<p class="е03-expert-noref">${esc(apiText(e.why_suitability_is_not_assessed)||'')} Невідоме тут не є ні нулем, ні підтвердженою придатністю: можливий недобір від рішення про норму не виключений.</p>`:''}
      ${d1ReferenceKindMarkup(e)}
      <p class="е03-expert-zero-why">Єдиного числа тут немає навмисне: ${esc(apiText(e.why_no_single_number)||'')}</p>
      <details class="е03-expert-pairs" open><summary>Ефект кожної НАЗВАНОЇ альтернативи (${e.numeric_effects_by_named_alternative.length})</summary><ul>${рядкиПар}</ul>
      <p>Альтернативи названі ДО будь-якого знака й жодна не відбиралась за знаком. Ефекти незалежні й НЕ складаються.</p>
      ${isApiNumber(т.signed_delta_y_t_ha)?`<p class="е03-expert-identity">Тотожне порівняння (норма проти себе): <strong class="neutral">0,000 т/га</strong>. Показано на вимогу, але воно НЕ доводить відсутності ефекту щодо іншої альтернативи — порівняння норми із собою не є оцінкою норми.</p>`:''}</details>
      ${пояснення?`<p class="е03-expert-note">${esc(пояснення)}</p>`:''}${d1DerivedMarkup(e)}${d1TswScenarioMarkup(e)}${d1RateReferenceMarkup(e)}</section>`;
    }
    if(!isApiNumber(e.signed_delta_y_t_ha))
      return `<section class="е03-expert"><h4>Присуд про норму висіву · ${esc(ПІДПИС_ЕКСПЕРТА)}</h4>${записана}${довідка}${присудРядок}${придатність}${пояснення||присуд?'':`<p class="е03-expert-absent">${esc(apiText(e.why)||apiText(e.why_no_number)||'Присуд не винесено, причина не названа.')}</p>`}${пояснення?`<p class="е03-expert-absent">${esc(пояснення)}</p>`:''}${!присуд&&(e.why||e.why_no_number)?`<p class="е03-expert-absent">${esc(apiText(e.why)||apiText(e.why_no_number))}</p>`:''}${d1ReferenceKindMarkup(e)}${d1DerivedMarkup(e)}${d1TswScenarioMarkup(e)}${d1RateReferenceMarkup(e)}</section>`;
    const грн=e.expert_modelled_conditional_gross_uah_per_ha;
    const гроші=грн
      ? `<b class="е03-expert-money">${esc(d1SignedMoney(грн))}</b> <small>умовна ВАЛОВА величина недобору за моделлю · не доведені гроші, не проведення й не чистий результат</small>`
      : `<small>${esc(ukrainianApiText(e.money_withheld_because)||d1CellReason(e.money_withheld_because)||'умовної гривні немає')}</small>`;
    const майбутнє=isApiNumber(e.forward_opportunity_signed_delta_y_t_ha)
      ? `<p class="е03-expert-forward">Умовний майбутній відгук: <strong class="positive">${esc(d1SignedTonnes(e.forward_opportunity_signed_delta_y_t_ha))}</strong>. Він має власну підставу й не додається до історичного читання.</p>`
      : e.forward_numeric_state==='FUTURE_NUMERIC_UNKNOWN'
        ? `<p class="е03-expert-forward">Майбутній відгук не розраховано: ${esc(apiText(e.why_future_is_not_independently_validated)||'минулі умови не визначають наступний сезон')}. Історична кара не є прогнозом.</p>`:'';
    const поверхня=(e.forward_response_surface||[]).filter(т=>isApiNumber(т.signed_delta_y_t_ha));
    const назвиТочок={
      THE_RECORDED_RATE:'записана норма',
      THE_LOW_EDGE_OF_THE_CONDITION_REFERENCE:'нижня межа довідки',
      THE_HIGH_EDGE_OF_THE_CONDITION_REFERENCE:'верхня межа довідки',
      THE_LOW_EDGE_OF_THE_TESTED_SUPPORT:'найнижча ПЕРЕВІРЕНА норма',
      THE_HIGH_EDGE_OF_THE_TESTED_SUPPORT:'найвища ПЕРЕВІРЕНА норма',
    };
    const база=e.forward_baseline||{};
    const поверхняРядок=поверхня.length
      ? `<details class="е03-expert-surface"><summary>Чутливість моделі за минулих умов (${поверхня.length} названих точок)</summary><ul>${поверхня.map(т=>`<li>${esc(назвиТочок[т.point]||т.point)} — <b>${esc(d1RateNumber(т.rate,т.rate_basis))}</b>: <strong class="${Number(т.signed_delta_y_t_ha)>0?'positive':Number(т.signed_delta_y_t_ha)<0?'negative':'neutral'}">${esc(d1SignedTonnes(т.signed_delta_y_t_ha))}</strong>${isApiNumber(т.signed_delta_y_low_t_ha)?` <small>(${esc(d1SignedTonnes(т.signed_delta_y_low_t_ha))} … ${esc(d1SignedTonnes(т.signed_delta_y_high_t_ha))})</small>`:''} <small>${esc(т.why_this_point_is_named||'')}</small></li>`).join('')}</ul><p>Точки тут НАЗВАНІ, а не згенеровані сіткою. Краї перевіреної опори — крайня чутливість, а не варіанти для сівби.</p>${isApiNumber(база.value_t_ha)?`<p><b>База:</b> ${esc(d1SignedTonnes(база.value_t_ha).replace(/^\+/,''))} — це ВИМІРЯНИЙ урожай сезону, що вже стався, тобто історична ПРОКСІ для масштабу, а НЕ очікуваний урожай наступного року. ${esc(база.its_uncertainty||'')}</p>`:''}</details>`:'';
    const чутл=isApiNumber(e.sensitivity_signed_delta_y_t_ha)
      ? `<p class="е03-expert-sensitivity">Помічена чутливість (рух до дальшої межі довідки): <strong class="negative">${esc(d1SignedTonnes(e.sensitivity_signed_delta_y_t_ha))}</strong>. Це риск-читання, а не доказ, що записане рішення щось заробило.</p>`:'';
    return `<section class="е03-expert"><h4>Присуд про норму висіву · ${esc(ПІДПИС_ЕКСПЕРТА)}</h4>${записана}${довідка}${присудРядок}${придатність}
      <p class="е03-expert-main">Чого нормі не вистачило проти довідки: <strong class="negative">${esc(d1SignedTonnes(e.signed_delta_y_t_ha))}</strong> <small>(чутливість ${esc(d1SignedTonnes(e.signed_delta_y_low_t_ha))} … ${esc(d1SignedTonnes(e.signed_delta_y_high_t_ha))})</small> ${гроші}</p>${майбутнє}${поверхняРядок}${чутл}
      ${пояснення?`<p class="е03-expert-note">${esc(пояснення)}</p>`:''}
      <details class="е03-expert-why"><summary>Чому?</summary><p>Діапазон — ЕКСПЕРТНА чутливість, а не довірчий інтервал. Жоден із якорів цієї бібліотеки точки розвороту кривої НЕ локалізував, тому найвища перевірена норма не є оптимумом цього поля.</p>${e.why_no_turning_point_was_located?`<p>${esc(e.why_no_turning_point_was_located)}</p>`:''}${e.why_this_comparator_is_credible_here?`<p><b>Чому цей компаратор кредитний саме тут:</b> ${esc(e.why_this_comparator_is_credible_here)}</p>`:''}${(e.dimensions_read_but_outside_the_model||[]).length?`<p><b>Прочитано, але поза моделлю:</b></p><ul>${e.dimensions_read_but_outside_the_model.map(п=>`<li><b>${esc(d1Dimension(п.dimension))}</b>${п.is_present?'':' (на цьому поле-сезоні відсутній)'} — ${esc(п.why_the_model_cannot_use_it||'')}</li>`).join('')}</ul>`:''}${(e.expert_parameters||[]).length?`<ul>${e.expert_parameters.map(п=>`<li><b>${esc(п.parameter)}</b>: ${esc(String(п.value))} — ${esc(п.anchored_on||'')}</li>`).join('')}</ul>`:''}${(e.transfer_limits||[]).length?`<p><b>Межі переносу:</b></p><ul>${e.transfer_limits.map(м=>`<li>${esc(м)}</li>`).join('')}</ul>`:''}${(e.source_anchors||[]).length?`<p><b>Якорі джерел:</b></p><ul>${e.source_anchors.map(я=>`<li>${esc(я.citation||я.doi||я.url||'')} — доводить: ${esc(я.what_it_establishes||'')} · НЕ доводить: ${esc(я.what_it_does_not_establish||'')}</li>`).join('')}</ul>`:''}</details>${d1ReferenceKindMarkup(e)}${d1DerivedMarkup(e)}${d1TswScenarioMarkup(e)}${d1RateReferenceMarkup(e)}</section>`;
  }

  /* ── ВЗАЄМОДІЯ ГЕНОТИПУ Й ГУСТОТИ · ПЕРЕНЕСЕНА, НЕ ВИДАЛЕНА ────────
     Пункт «Взаємодія генотипу й густоти» був ТРЕТЬОЮ дитиною рішення.
     Власник уточнив: дитин ДВІ, а зміст взаємодії переноситься
     ВСЕРЕДИНУ їхніх деталей — із повним змістом, не викинутий.

     Перетин зберігається й НЕ стає сумою: без належно порівнюваних
     чотирьох виходів `interaction` не вигадується нулем, а окремі
     вигоди гібрида й норми не складаються. */
  function d1InteractionMarkup(direction) {
    const j=direction?.component_assessments?.genotype_density_interaction;
    const ідент='<p>Якщо колись будуть чотири належно порівнювані виходи '
      +'<code>Y00</code>, <code>Y10</code>, <code>Y01</code>, <code>Y11</code>, '
      +'діагностична тотожність тієї самої моделі така: '
      +'<code>joint = Y11−Y00</code>, '
      +'<code>interaction = Y11−Y10−Y01+Y00</code>. Це не нова атрибуція '
      +'P2 і не друга гривня.</p>';
    const нема='<p>Спільної (joint) опори для генотипу × густоти немає: '
      +'жодне придатне джерело не дало чотирьох порівнюваних виходів для '
      +'цього поле-сезону. Тому взаємодія НЕ оголошується нульовою, а '
      +'окремі вигоди гібрида й норми НЕ складаються: показано перетин, '
      +'а не сума.</p>';
    const зміст=j&&isApiNumber(j.joint_t_ha)
      ? `<p>Спільний ефект: <strong>${esc(d1SignedTonnes(j.joint_t_ha))}</strong>`
        +(isApiNumber(j.interaction_t_ha)?` · взаємодія <strong>${esc(d1SignedTonnes(j.interaction_t_ha))}</strong>`:'')
        +'</p>'
      : нема;
    return `<details class="е03-interaction"><summary>Взаємодія генотипу й густоти</summary>${зміст}${ідент}<p class="е03-rate-note">Генетика × густота — ВНУТРІШНЯ взаємодія, а не третя незалежна вигода. Саме тому вона стоїть тут, у деталях дитини, а не окремим вузлом рішення.</p></details>`;
  }

  function d1DeclaredTraitsMarkup(p) {
    const t=p?.declared_traits;
    if(!p?.primary_source_read||p?.provenance?.aliases_for_genotype_kind_only||!t?.values?.length)return '';
    const link=/^https?:\/\//i.test(t.source_url||'')?'<a href="'+esc(t.source_url)+'" target="_blank" rel="noopener noreferrer">Джерело властивостей</a>':'';
    return '<section class="е03-declared-traits"><h5>Властивості за паспортом виробника</h5>'
      +'<p>Це опис генотипу, а не спостереження посіву на цьому полі. Для показу паспорта історичний скаутинг не потрібний.</p>'
      +'<table class="е03-wb-table"><tbody>'+t.values.map(v=>'<tr><th>'+esc(v.label)+'</th><td>'+esc(v.value)+'</td></tr>').join('')+'</tbody></table>'
      +'<p>Роль у чинному розрахунку: контекст для перевірки переносу. Ці властивості ще не змінюють числовий відгук; бали паспорта не переведено в тонни.</p>'
      +'<details><summary>Походження властивостей</summary><p>'+link+'. Перевірено: '+esc(t.read_on)+'. '+esc(t.source_locator)+'.</p><p>'+esc(t.retrieval_note||'')+'</p>'
      +(t.source_snapshot_sha256?'<p style="overflow-wrap:anywhere">Відбиток збереженої відповіді вебсторінки: '+esc(t.source_snapshot_sha256)+'.</p>':'<p>Окремий знімок вебсторінки не збережений; відбиток запису не замінює відбитка джерела.</p>')
      +'<p style="overflow-wrap:anywhere">Відбиток запису властивостей: '+esc(t.record_sha256||'—')+'.</p><p>Властивості прочитані зараз. Наявність цього опису на дату історичної сівби тут не підтверджена.</p></details></section>';
  }

  function d1PassportEvidenceMarkup(p, showTraits=true) {
    if(!p?.provenance)return '';
    const q=p.provenance;
    const link=/^https?:\/\//i.test(p.source_url||'')?'<a href="'+esc(p.source_url)+'" target="_blank" rel="noopener noreferrer">Відкрити джерело</a>':'';
    return '<div class="е03-source-provenance"><p><b>'+esc(p.display_name||q.record_id||'Паспорт')+'</b> · '+(p.primary_source_read?'первинне джерело прочитане':'первинне джерело не підтверджене')+'. Дата перевірки: '+esc(p.source_read_on||'не зазначена')+'. '+link+'</p>'
      +'<p>'+esc(p.what_was_actually_read||'Місце прочитаного фрагмента не зазначене')+'</p>'+(showTraits?d1DeclaredTraitsMarkup(p):'')
      +'<details><summary>Версія збереженого доказу</summary><p>Бібліотека: '+esc(q.library_version||'—')+'. Запис: '+esc(q.record_id||'—')+'.</p><p style="overflow-wrap:anywhere">Контрольний відбиток запису: '+esc(q.record_sha256||'—')+'.</p><p>Відбиток стосується збереженого запису бібліотеки; оригінальну вебсторінку він не засвідчує.</p></details></div>';
  }

  function d1TypeEvidenceMarkup(e) {
    if(!e?.origin)return '<p>Докладне походження типу не передане в цій версії результату.</p>';
    const recorded='<p>Вихідний запис: '+esc(e.recorded_text||'не передано')+'.</p>';
    if(e.origin==='RECORDED_TYPE_WORDING')return recorded+'<p>Тип прямо зазначений у записі операції. Це не підтвердження названого генотипу паспортом.</p>';
    const mixture=e.origin==='ALL_RECORDED_NAMES_SHARE_PRIMARY_TYPE'?'<p>Кожна з названих складових має підтверджений спільний тип. Запис із кількома назвами не стає одним генотипом.</p>':'';
    return recorded+mixture+(e.passports||[]).map(p=>d1PassportEvidenceMarkup(p)).join('');
  }

  function d1ConditionalGenotypeMarkup(c, horizon) {
    if(!c)return '';
    const p=c[horizon]||{},number=v=>isApiNumber(v)?`${v>0?'+':''}${num(v,6)} т/га`:'не визначено';
    if(c.state==='CONDITIONAL_SCENARIO_BLOCKED')return `<section><h5>Умовний перенос R1.3 · недоступний</h5><p>${esc(c.why)}</p><p>Відмова не означає нульового ефекту.</p></section>`;
    const rows=p.scenarios||[],all=c.scenarios||[],base=rows[0]||{},f=c.future_yield_baseline||{};
    const source=/^https?:\/\//i.test(c.source_url||'')?`<a href="${esc(c.source_url)}" target="_blank" rel="noopener noreferrer">Roques &amp; Berry · таблиця 4</a>`:'';
    const table=`<table><thead><tr><th>Дослідний сценарій</th><th>m(A), т/га</th><th>m(B), т/га</th><th>R = m(B)/m(A)</th><th>Умовний ΔY</th></tr></thead><tbody>${rows.map(r=>{
      const s=all.find(x=>x.scenario_id===r.scenario_id)||{};
      return `<tr><td>${esc(s.source_genotype||'')} · ${esc(s.context_id||'')}</td><td>${esc(isApiNumber(s.A?.yield_t_ha)?num(s.A.yield_t_ha,6):'—')}</td><td>${esc(isApiNumber(s.B?.yield_t_ha)?num(s.B.yield_t_ha,6):'—')}</td><td>${esc(isApiNumber(s.ratio_B_over_A)?num(s.ratio_B_over_A,9):'—')}</td><td>${esc(number(r.signed_t_ha))}</td></tr>`;
    }).join('')}</tbody></table>`;
    return `<section class="е03-conditional-genotype"><h5>R1.3 · окремий умовний LOW-сценарій</h5><p>Лише погоджене поле з Архітектом за 2022 рік. <b>${esc(num(c.comparison?.A_seeds_m2,1))} → ${esc(num(c.comparison?.B_seeds_m2,1))} фізичних насінин/м².</b> ${esc(c.comparison?.comparator_rationale||'')}</p><p>Масштаб: ${esc(isApiNumber(base.yield_scale_t_ha)?num(base.yield_scale_t_ha,3)+' т/га':'відсутній')}. ${horizon==='past'?'Фактичний урожай цього поля-сезону використано як масштаб умовного контрфактичного розрахунку.':'Окрема погоджена медіана історії цієї культури за '+esc((f.source_seasons||[]).join(', '))+'; записів: '+esc(f.observations??'—')+'. Це не вимір урожаю саме за A і не прогноз.'}</p>${p.range_t_ha?`<p>Розмах усіх десяти сценаріїв: <b>${esc(number(p.range_t_ha.min))} … ${esc(number(p.range_t_ha.max))}</b>. Це не довірчий інтервал і не гарантовані межі реакції поля.</p>`:'<p>ΔY не розраховано: немає придатної окремої бази врожаю цього горизонту. Відсутність не підмінена нулем.</p>'}${p.signs_disagree?'<p><b>Знаки розходяться; є і додатні, і від’ємні результати. Середнього й вибору найвигіднішого року немає.</b></p>':''}${table}<p><b>Припущення, а не факти поля:</b></p><ul>${(c.assumptions||[]).map(a=>`<li>${esc(a)}</li>`).join('')}</ul><p>Числа не включені в доведені історичні втрати, підсумкові тонни поля, P2 чи гривні. Заміна Архітекта іншим генотипом тут не оцінюється.</p><details><summary>Інтерполяція та походження кожного результату</summary><p>Спочатку інтерпольовано m(A) і m(B) між сусідніми вузлами того самого генотипу й контексту; потім R та ΔY = база × (R − 1). Інтерпольовані врожаї — LOW-модельні, не виміряні. Екстраполяції немає.</p>${all.map(s=>`<p><b>${esc(s.source_genotype)} · ${esc(s.context_id)}</b> ${['A','B'].map(k=>`${k}: ${esc((s[k]?.source_nodes||[]).map(n=>num(n.density,1)+' → '+num(n.yield_t_ha,3)).join('; '))}; вага верхнього вузла ${esc(s[k]?.upper_node_weight===null?'точний вузол':num(s[k]?.upper_node_weight,4))}`).join(' · ')}. Відбиток кривої: ${esc(s.A?.series_sha256||'—')}.</p>`).join('')}<p>${source} · ${esc(c.source_locator||'')}. Відбиток джерельного CSV: ${esc(c.source_csv_sha256||'—')}; набору кривих: ${esc(c.source_bundle_sha256||'—')}.</p><p>Погодження: ${esc(c.approval)} · ${esc(c.permission_provenance?.approved_on||'')}. Відбиток приватного дозволу: ${esc(c.permission_provenance?.permission_sha256||'—')}. Майбутня база: ${esc(f.approval||'не встановлена')}.</p></details></section>`;
  }

  function d1FieldGenotypeMarkup(direction) {
    const g=direction?.component_assessments?.genotype_field_application;
    if(!g)return '';
    return `<section class="е03-genotype-field"><h4>Застосування зовнішніх властивостей до цього поля</h4>${['past','future'].map(h=>{
      const r=g[h]||{},t=r.type_rule_trace;
      const link=(r.source_urls||[]).filter(u=>/^https?:\/\//i.test(u)).map(u=>`<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">Первинне джерело</a>`).join(' · ');
      return `<h5>${h==='past'?'Минуле':'Майбутній умовний сценарій'}</h5><p>${esc(r.why||'')}</p>${r.external_transfer_contract&&!g.approved_conditional_scenario?'<p>Формулу зовнішнього порівняння та обмежену інтерполяцію погоджено. Область застосування цієї моделі до поля ще потребує окремого погодження.</p>':''}${t?`<p>Тип насіння: <b>${esc(t.confirmed_value||'не встановлений')}</b>. Без цієї властивості: ${esc(String(t.before_variant_count))} допустимих варіантів; після її врахування: <b>${esc(t.after_rule_id||t.after_missing_reason||'правило не визначене')}</b>.</p><details><summary>Що саме змінило висновок</summary><p>До — діагностичне читання без відомого типу насіння, зі збереженням решти умов; це не інший фактичний сезон.</p><p>Можливі правила до: ${esc((t.before_rule_ids||[]).map(x=>x||'непідтриманий варіант').join(', '))}.</p><p>Після: ${esc(t.after_rule_id||t.after_missing_reason||'—')}. Висновок про норму: ${esc(d1PairState(t.after_assessment?.state))}. Числа норми наведено у відповідній дитині; окрема генотипна прибавка не обчислюється.</p>${link}${d1TypeEvidenceMarkup(t.evidence)}</details>`:''}${d1ConditionalGenotypeMarkup(g.approved_conditional_scenario,h)}${r.model_gap?'<p>Урожайний перенос генотипу на поле ще не завершений: бракує погодженої моделі або бази для тонн, а не лише факту з журналу.</p>':''}`;
    }).join('')}<p>Зв’язок типу насіння з вибором правила норми виконуваний. Спільна числова модель «генотип × густота» ще відсутня.</p></section>`;
  }

  function d1PairState(value) {
    return ({OWNER_LOW_RESPONSE_ESTIMATED:'числовий LOW-відгук',NO_MISMATCH_DETECTED:'у погодженій смузі, числового штрафу немає',NEAR_BOUNDARY_NO_NUMERIC:'у 2% допуску, числового штрафу немає',OUTSIDE_APPROVED_RESPONSE_DOMAIN:'поза погодженою опорою',NO_MATRIX:'правило для умов не визначене',NO_RESPONSE_PROFILE:'немає профілю відгуку',NO_RECORDED_RATE:'норма не записана',MATRIX_CONTEXT_UNRESOLVED:'умови не визначають одного правила'})[value]||'числова оцінка не визначена';
  }

  function d1PairResultMarkup(r) {
    if(!r?.past&&!r?.future)return `<p>${esc(r?.why||'Результату немає')}</p>`;
    const number=v=>isApiNumber(v)?`${Number(v)>0?'+':''}${num(v,6)} т/га`:'не визначено';
    const profiles=p=>`<table><thead><tr><th>Цілий профіль</th><th>p(A), %</th><th>p(B), %</th><th>Умовний ΔY</th></tr></thead><tbody>${(p.profiles||[]).map(x=>`<tr><td>${esc(({min:'Низький',central:'Центральний',max:'Високий'})[x.profile])}</td><td>${esc(num(x.p_A,6))}</td><td>${esc(num(x.p_B,6))}</td><td>${esc(number(x.delta_y_t_ha))}</td></tr>`).join('')}</tbody></table>`;
    return `<div class="е03-pair-result"><p><b>A → B: ${esc(num(r.comparison.rate_a))} → ${esc(num(r.comparison.rate_b))} фізичних насінин/га.</b> ${esc(r.comparison.comparator_rationale)}</p>${['past','future'].map(h=>{
      const p=r[h];if(!p)return '';
      const roleNames={field_group:'Група поля',sowing_stage:'Строк сівби',weather_or_emergence_context:'Погодні умови',genotype_subtype:'Тип насіння'};
      const roleWords={SELECTS_PROFILE:'вибирає профіль відгуку',REQUIRED_INPUT_UNRESOLVED:'потрібний вхід не встановлений',NOT_A_SELECTION_AXIS:'ця матриця не використовує фактор для вибору профілю',DESCRIPTIVE_CROP_TYPE_NOT_GENOTYPE_RESPONSE:'лише опис культури; генотипний відгук не моделюється'};
      const roles=`<details><summary>Що впливає на вибір правила</summary><ul>${Object.entries(p.factor_roles||{}).map(([k,v])=>`<li>${esc(roleNames[k]||k)}: ${esc(roleWords[v]||v)}</li>`).join('')}</ul><p>Водний баланс і спільний урожайний відгук генотипу та густоти цим маршрутом не оцінюються.</p></details>`;
      return `<section><h5>${h==='past'?'Минуле · умовний контрфактичний відгук':'Майбутнє · окремий умовний сценарій'}</h5>${roles}<p>${esc(p.why)}</p><p>Погодний клас: ${esc(p.axes?.weather_or_emergence_context||'не потрібен або не встановлений')}; група поля: ${esc(p.axes?.field_group||'не встановлена')}; правило: ${esc(p.rule_id||'не визначене')}.</p><p>Масштаб: ${esc(isApiNumber(p.yield_scale_t_ha)?num(p.yield_scale_t_ha,3)+' т/га':'відсутній')} — ${h==='past'?'фактичний урожай як масштаб умовного розрахунку; за сценарної A це не вимір урожаю саме за A':'медіана власної історії культури за '+esc((r.future_yield_baseline?.source_seasons||[]).join(', '))+'. Це не вимір за нормою A і не прогноз'}.</p>${isApiNumber(p.delta_y_t_ha)?`<p>Центральний профіль: <strong>${esc(number(p.delta_y_t_ha))}</strong>. Межі цілих профілів: ${esc(number(p.range_t_ha.min))} … ${esc(number(p.range_t_ha.max))}.</p>${profiles(p)}${p.signs_disagree?'<p><b>Знаки профілів розходяться; усереднений висновок не створено.</b></p>':''}${p.has_zero_scenario?'<p>Нуль у модельному сценарії збережено. Він не доводить нульового ефекту на полі.</p>':''}`:`<p>ΔY не визначено. A: ${esc(d1PairState(p.A?.state))}; B: ${esc(d1PairState(p.B?.state))}.</p>`}${(p.weather_scenarios||[]).length?`<details open><summary>Як погода змінює цю саму пару A → B</summary><p>Умовні класи чинної матриці, зі збереженням решти умов і бази. Це не виміряна зміна погоди.</p>${p.weather_scenarios.map(s=>`<div><p><b>${esc(s.axes.weather_or_emergence_context)}</b> · ${esc(s.rule_id||s.context_missing_reason||'правило не визначене')}: ${esc(number(s.delta_y_t_ha))}. ${esc(s.why)}</p><p>Зміна центрального контрасту: ${esc(number(s.sensitivity?.rows?.find(x=>x.profile==='central')?.D_k))}; медіана |D| цілих профілів: ${esc(number(s.sensitivity?.median_abs_D_k))}.</p>${isApiNumber(s.delta_y_t_ha)?profiles(s):''}</div>`).join('')}<p>Ці зміни не є частками Yield Gap. Важливість інших механізмів не ранжована без спільної опори.</p></details>`:''}</section>`;
    }).join('')}<p>Умовний LOW-відгук. Не доведений збиток, не P2, не чистий прибуток і не призначення оптимальної норми. Числа не додаються до інших потоків D1. Грошова оцінка цього порівняння не виконувалась.</p></div>`;
  }

  function d1RatePairMarkup(direction) {
    if(state.assessmentRevision)return '';
    const p=direction?.component_assessments?.rate_comparison;
    if(!p)return '';
    return `<section class="е03-rate-pair"><h4>Порівняти явно задані норми A → B</h4><p>Одиниця — фізичних насінин/га. Компаратор і підставу задайте до розрахунку. Система не обирає найвигіднішу норму.</p>${p.rate_a_is_modelled_count?'<p>Записана норма переведена в насіння за модельною М1000; це умовна кількість.</p>':''}<form data-d1-pair-form><label>Основа A <select name="baseline_kind"><option value="RECORDED"${isApiNumber(p.recorded_rate_a)?'':' disabled'}>Записана практика</option><option value="EXPLICIT_SCENARIO"${isApiNumber(p.recorded_rate_a)?'':' selected'}>Явна базова сценарна норма</option></select></label> <label>Сценарна A <input name="rate_a" type="number" min="0.000001" step="any" value="${esc(p.recorded_rate_a??'')}" aria-label="Сценарна норма A"></label> <label>Компаратор B <input name="rate_b" type="number" min="0.000001" step="any" required aria-label="Норма B"></label><label>Підстава компаратора <textarea name="comparator_rationale" required maxlength="2000" aria-label="Підстава компаратора B"></textarea></label><button type="submit">Розрахувати A → B</button><p>У режимі «Записана практика» A береться з журналу; поле сценарної A застосовується лише в сценарному режимі. Запит не змінює факти поля; після переходу на інше поле результат потрібно розрахувати знову.</p><div data-d1-pair-output role="status" aria-live="polite"></div></form></section>`;
  }

  async function submitD1RatePair(event) {
    const form=event.target.closest('[data-d1-pair-form]');if(!form)return;
    event.preventDefault();
    if(state.assessmentRevision)return;
    const season=selectedApiSeason(),fieldId=state.field;
    const output=form.querySelector('[data-d1-pair-output]'),button=form.querySelector('button[type="submit"]');
    if(button.disabled)return;
    if(!season)return;
    const values=new FormData(form);
    const request={господарство:new URLSearchParams(location.search).get('господарство'),поле:fieldId,сезон:Number(season.season),культура:season.crop,знімок:state.screen03.payload?.data_snapshot_id,
      rate_revision:season.directions?.find(d=>d.direction_key==='hybrid')?.component_assessments?.rate_clarification?.revision??null,
      comparison:{baseline_kind:values.get('baseline_kind'),rate_a:values.get('rate_a')===''?null:Number(values.get('rate_a')),rate_b:Number(values.get('rate_b')),comparator_rationale:values.get('comparator_rationale')}};
    button.disabled=true;output.textContent='Розрахунок тієї самої пари за умовами поля…';
    try {
      const response=await fetch('/api/d1-порівняння-норми',{method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json'},body:JSON.stringify(request)});
      if(!response.ok)throw Error(`HTTP ${response.status}`);
      const result=await response.json();
      if(!form.isConnected||state.field!==fieldId)return;
      output.innerHTML=result.є?d1PairResultMarkup(result.comparison):`<p>${esc(result.чому||'Порівняння не виконане')}</p>`;
    }catch(error){if(form.isConnected)output.textContent='Порівняння не виконане: '+error.message;}
    finally{button.disabled=false;}
  }

  const d1GenotypeStateWords={
    SOURCED_CHARACTERISTICS_AVAILABLE:'джерельна характеристика прочитана',
    CHARACTERISTIC_EXISTS_BUT_ITS_SOURCE_WAS_NOT_READ:'характеристика відома лише з переказу — первинне джерело не прочитане',
    NO_SOURCED_CHARACTERISTICS_FOR_THIS_NAME:'джерельної характеристики для цієї назви не знайдено',
    AMBIGUOUS_RECORD_SO_COMPATIBILITY_IS_NOT_ESTABLISHED:'запис називає кілька генотипів — сумісність не встановлена',
    NO_GENOTYPE_RECORDED:'генотип у журналі не записаний',
    CROP_IS_NOT_GOVERNED_BY_THE_WORKBOOK:'нормою цієї культури книга не керує',
  };
  const d1IdentityWords={
    ONE_GENOTYPE_IDENTIFIED:'розпізнано один генотип',
    AMBIGUOUS_MULTIPLE_GENOTYPES_IN_ONE_RECORD:'у записі кілька генотипів',
    RECORD_TEXT_YIELDS_NO_GENOTYPE_NAME:'з тексту запису назви не вийняти',
    NO_GENOTYPE_RECORDED:'назви в журналі немає',
  };

  /* ── ДИТИНА «ГІБРИД / СОРТ» · ВЛАСНИЙ РОЗРАХУНОК, НЕ ЗАГОЛОВОК ────
     Вона показує рівно генетику: що розпізнано з рядка накладної, що з
     того джерельно підтверджене, і які рядки книги ця ідентичність
     відчиняє або закриває. Присуду про НОРМУ тут немає — він у своїй
     дитині, і двох довідок на одне число не виникає. */
  function d1GenotypeChildMarkup(direction) {
    const п=direction?.components?.genotype_passport
      ||direction?.component_assessments?.genotype_passport;
    if(!п)return '<p class="е03-rate-hint">Паспорт генотипу на цьому поле-сезоні не побудований.</p>';
    const і=п.identity||{};
    const х=п.characteristics||{};
    const назва=(і.names||[]).join(' / ')||'не розпізнано';
    const сирий=п.recorded_text;
    const фао=isApiNumber(х.fao)
      ? `${Number(х.fao).toLocaleString('uk-UA')}${х.fao_is_usable_as_a_gate?'':' <em>(не є воротами: джерело не прочитане)</em>'}`
      : 'не встановлено';
    const відчинені=(п.rows_opened||[]).map(r=>r.rule_id);
    const закриті=(п.rows_closed_by_identity||[]).map(r=>r.rule_id);
    const неперевірені=(п.rows_whose_identity_is_unverified||[]);
    const рядки=[
      ['Записано в журналі',сирий?esc(сирий):'—'],
      ['Розпізнана назва',esc(назва)],
      ['Стан ідентичності',esc(d1IdentityWords[і.state]||і.state||'—')],
      ['ФАО / стиглість',фао],
      ['Група стиглості',х.maturity_group?esc(х.maturity_group):'не встановлено'],
      ['Тип генотипу',esc(({HYBRID:'гібрид',F1:'гібрид F1',OPEN_POLLINATED:'сорт / популяційний'})[х.genotype_kind]||'не встановлено')],
      ['Клас джерела',х.source_class?esc(({MANUFACTURER_PASSPORT:'паспорт виробника',SEARCH_INDEX_SUMMARY_NOT_PRIMARY_READ:'переказ у пошуковому індексі; первинне джерело не прочитане'})[х.source_class]||х.source_class):'—'],
      ...(direction?.crop==='Кукурудза на зерно'||х.ear_type?[[
        'Тип качана',х.ear_type?esc(х.ear_type):'не задокументований']]:[]),
      ['Стан паспорта',esc(d1GenotypeStateWords[п.state]||п.state||'—')],
    ].map(([k,v])=>`<tr><th>${k}</th><td>${v}</td></tr>`).join('');
    const ворота=п.workbook_crop_applicable===false?'':`<p class="е03-rate-note">Рядки книги, обмежені НАЗВАНИМ генотипом: `
      +`відчинено цією ідентичністю — ${відчинені.length?`<b>${esc(відчинені.join(', '))}</b>`:'жодного'}; `
      +`закрито як «не цей генотип» — ${закриті.length?`<b>${закриті.length}</b>`:'жодного'}; `
      +`ідентичність не підтверджена — ${неперевірені.length?`<b>${неперевірені.length}</b>`:'жодного'}.</p>`;
    const межі='<p class="е03-rate-note">Збіг — лише точна рівність назв: ні транслітерації, ні відстаней, ні префіксів. '
      +'Стиглість не вгадується з назви, а тип качана не виводиться з ФАО. '
      +'Відсутній паспорт НЕ робить гібрид помилковим.</p>';
    const умовні=неперевірені.length
      ? `<details class="е03-expert-why"><summary>Чому ідентичність не підтверджена для ${неперевірені.length} рядків</summary><ul>${неперевірені.map(r=>`<li><b>${esc(r.rule_id)}</b> — для ${esc((r.row_names||[]).join(' / '))}: ${esc(r.why||'ідентичність запису не встановлена')}${(r.one_of_the_recorded_names_does_match||[]).length?` <em>(одна із записаних назв збігається: ${esc(r.one_of_the_recorded_names_does_match.join(', '))})</em>`:''}</li>`).join('')}</ul></details>`
      : '';
    return `<section class="е03-wb"><h4>Гібрид / сорт · що записано й що джерельно підтверджено</h4>`
      +`<table class="е03-wb-table"><tbody>${рядки}</tbody></table>${d1DeclaredTraitsMarkup(х)}${/^https?:\/\//.test(х.source_url||'')?`<p><a href="${esc(х.source_url)}" target="_blank" rel="noopener noreferrer">Джерело паспорта</a></p>`:''}${ворота}${межі}${умовні}${х.provenance?`<details><summary>Походження збереженого паспорта</summary>${d1PassportEvidenceMarkup(х, false)}</details>`:''}`
      +`<p class="е03-rate-note">Ця деталь НЕ виносить присуду про норму висіву: норму цих культур судить канонічна книга у своїй дитині рішення.</p></section>`;
  }

  /* ── 2×2 СКЛАДОВОЇ ГЕНОТИПУ · ЧОТИРИ НЕЗАЛЕЖНІ ЧИТАННЯ ───────────
     ЩО БУЛО НЕ ТАК. `genotype_bipolar_2x2` рахувався в ядрі, виходив у
     payload — і НІДЕ не читався екраном. Деталь «Гібрид / сорт»
     показувала паспорт і ні слова про те, що питання про ефект
     генотипу взагалі ставилось. Результат, якого читач не бачить, не є
     доведеним до продукту.

     Клітина показує або число з походженням, або НАЗВАНУ причину
     відсутності. Поруч із числом — час, пара A/B, базис, контекст,
     метод і надійність: читач мусить бачити, ЧОГО саме це число
     стосується, а не лише його знак. Клітини не складаються, і
     модельоване тут виміряним не стає. */
  const d1GenoCellStates={
    INTERNAL_FUTURE_CONDITIONAL_SCENARIO_ESTIMATED:'умовний майбутній ефект за власним досвідом',
    INTERNAL_FUTURE_NO_COMPARISON:'бракує власного порівняння генотипів',
    INTERNAL_FUTURE_EVIDENCE_INVALID:'потрібна перевірка вихідних записів порівняння',
    INTERNAL_FUTURE_BASELINE_UNAVAILABLE:'бракує окремої бази майбутнього врожаю',
    INTERNAL_FUTURE_CONTEXT_UNAVAILABLE:'не визначено майбутні погодні умови',
    INTERNAL_OBSERVED_CONTRAST_ESTIMATED:
      'власний парний контраст господарства обчислено',
    NOT_RUN_FOR_THIS_HORIZON:'для цього горизонту не рахується',
    NOT_ESTIMATED:'порівнянних плечей на цьому поле-сезоні не вийшло',
    NO_NUMBER_IN_THIS_CELL:'числа в цій клітині немає',
    EXTERNAL_PAIRED_SUBSTITUTION_MEASURED_BY_THE_SOURCE:
      'вимір заміни названих генотипів у досліді джерела',
    EXTERNAL_ERA_TREND_CONDITIONAL_FOR_A_FUTURE_COHORT:
      'умовний схил приросту за роком першого випробування кохорти',
    NO_PAIRED_SUBSTITUTION_READING_FOR_THIS_CROP_GROUP:
      'читання осі заміни названих генотипів для цієї групи культур немає',
    NO_FORWARD_GENOTYPE_READING_FOR_THIS_CROP_GROUP:
      'читання з власною майбутньою підставою для цієї групи культур немає',
    GENOTYPE_PAIR_DOMAIN_EXCLUDES_THIS_FIELD:
      'поле поза заявленою областю парної моделі',
    GENOTYPE_ERA_SLOPE_DOMAIN_EXCLUDES_THIS_FIELD:
      'поле поза заявленою областю епохальної моделі',
    GENOTYPE_IS_NOT_IN_THE_DECLARED_PAIR_SET:
      'цього генотипу джерело не випробувало',
    CONTEXT_IS_NOT_DECLARED_BY_THE_SOURCE:
      'такого контексту джерело не оголошує',
    PAIR_IS_NOT_AT_MATCHED_CONDITIONS:
      'плеча порівнюються лише при однаковій густоті',
    THE_SOURCE_HAS_NO_ARM_FOR_THIS_GENOTYPE_HERE:
      'у цьому контексті джерело не дає плеча для одного з генотипів',
    GENOTYPE_ERA_YEAR_IS_OUTSIDE_THE_MODEL_SUPPORT:
      'рік першого випробування поза опорою моделі',
    GENOTYPE_ERA_NEEDS_TWO_COHORT_YEARS:'схил потребує ДВОХ років кохорт',
    GENOTYPE_ERA_NEEDS_A_NAMED_STRESS_ENVIRONMENT:
      'без названого середовища стресу схил не вибирається',
  };
  const d1GenoBases={
    OWN_CONDITIONAL_CROP_HISTORY_MEDIAN:'умовна база з власної історії цієї культури на полі',
    MEASURED_YIELD_C_HA_OF_PEER_FIELDS:'виміряний урожай ровесників, ц/га',
    KG_PER_HA_PER_YEAR_OF_FIRST_TESTING:'кг/га на рік випробування',
    THOUSAND_SEEDS_PER_HA:'тис. насінин/га',
    SOWN_SEEDS_PER_HA:'посіяних насінин/га',
    GERMINABLE_SEEDS_PER_SQ_M:'схожих насінин/м²',
  };
  const d1GenoOriginWords={
    INTERNAL_FARM_EVIDENCE:'Власні записи господарства',
    EXTERNAL_LIBRARY_EVIDENCE:'Зовнішня бібліотека доказів',
  };
  function d1MaizeMaturityMarkup(m) {
    if(!m)return '';
    const reasons={
      MATURITY_GROUP_NOT_QUALIFIED:'Для записаного гібрида ще немає погодженого віднесення до групи стиглості. Штраф не призначено.',
      GENOTYPE_IDENTITY_UNKNOWN_OR_MIXED:'Один конкретний гібрид не визначений у записі. Штраф не призначено.',
      SPECIFIC_GENOTYPE_ASSIGNMENT_NOT_APPROVED:'Віднесення цього гібрида до групи ще не погоджене.',
      FIELD_WEATHER_POINT_UNMAPPED:'Поле не прив’язане до погодної точки.',
      WEATHER_ARRAYS_ABSENT_OR_UNALIGNED:'Немає повних узгоджених добових температур.',
      WEATHER_DATES_DUPLICATE_UNSORTED_OR_GAPPED:'У датах погодного ряду є пропуски, повторення або порушення порядку.',
      WEATHER_TMAX_BELOW_TMIN:'У погодному ряді максимальна температура нижча за мінімальну.',
      REQUIRED_CLIMATE_SCENARIOS_INCOMPLETE:'Не всі необхідні кліматичні сценарії мають повні дані.',
      LOCAL_OPTIMAL_WINDOW_UNQUALIFIED_AT_CUTOFF:'Місцеве оптимальне вікно сівби не підтверджене на дату оцінки.',
      GROUP_ASSIGNMENT_AMBIGUOUS:'Джерельна потреба допускає кілька груп; обґрунтований вибір не зафіксований.',
      OUTSIDE_GROUP_LIBRARY:'Потреба гібрида не вкладається в погоджену групу.',
      PASSPORT_CLOCK_OR_STAGE_INCOMPATIBLE:'Паспорт використовує інший спосіб підрахунку тепла або іншу фазу стиглості.',
      PASSPORT_THERMAL_INTERVAL_UNKNOWN:'Теплову потребу з паспорта не встановлено.',
      NON_FAO_ASSIGNMENT_EVIDENCE_INCOMPLETE:'Бракує джерельного обґрунтування групи; одного ФАО недостатньо.',
      PHENOLOGY_OR_EXPERT_RATIONALE_INCOMPLETE:'Не завершене фенологічне або експертне обґрунтування групи.',
      ASSIGNMENT_NOT_AVAILABLE_AT_ASSESSMENT_DATE:'Погодження групи або його джерело не були доступні на дату оцінки.',
      ELIGIBLE_INTERNAL_COMPARISON_EXISTS:'Є придатне власне порівняння: додатковий зовнішній відсоток не призначається.'
    };
    const labels={FIT:'Відповідає в межах LOW-методу',MISMATCH_LOW:'Невідповідність підтверджена в межах LOW-методу',BORDERLINE:'Прикордонно',INSUFFICIENT:'Недостатньо відомостей'};
    const p=m.loss_percent,has=p&&isApiNumber(p.min)&&isApiNumber(p.max);
    const reason=reasons[m.percent_withheld_reason]||reasons[m.reason_code];
    const c=m.climate||{},rows=m.scenarios?.length?m.scenarios:(c.scenarios||[]);
    const n=(v,d=1)=>isApiNumber(v)?esc(Number(v).toFixed(d)):'—';
    const evidence=m.qualification?.assignment?.assignment_evidence||{};
    const table=rows.length?`<table><thead><tr><th>Період</th><th>Сівба</th><th>Осіння межа</th><th>Повних років</th><th>Медіана тепла, °C·д</th><th>P10–P90, °C·д</th><th>До нижньої / верхньої потреби</th></tr></thead><tbody>${rows.map(s=>`<tr><td>${esc(s.from_year)}–${esc(s.to_year)}</td><td>${esc(s.sowing_md)}</td><td>${n(s.frost_threshold_c)} °C</td><td>${esc(s.n)} / ${esc(s.n_expected)}</td><td>${n(s.median)}</td><td>${n(s.quantiles?.['0.1'])}–${n(s.quantiles?.['0.9'])}</td><td>${isApiNumber(s.f_L)?n(s.f_L*100,0)+'%':'—'} / ${isApiNumber(s.f_U)?n(s.f_U*100,0)+'%':'—'}</td></tr>`).join('')}</tbody></table>`:'';
    return `<section class="е03-maize-maturity"><h5>Стиглість кукурудзи · експертна LOW-оцінка</h5><p>${esc(labels[m.state]||'Недостатньо відомостей')}</p>`
      +(has?`<p><b>Умовна оцінка втрат: ${n(p.min,0)}–${n(p.max,0)}%</b>. Центральне значення не визначене; це не вимір втрати на полі.</p>`:`<p>${esc(reason||'Відсоткова оцінка не призначена. Це не означає нульових втрат.')}</p>`)
      +(has?'':`<small>Відсутність штрафу не доводить нульового впливу.</small>`)
      +`<p>Погода до ${esc(m.weather_knowledge_cutoff||'невідомої дати')}; ${m.historical_interpretation==='CURRENT_CLIMATE_CONDITIONAL_FUTURE_NOT_FORECAST'?'типовий майбутній кліматичний сценарій, не прогноз погоди':'ретроспективна оцінка сучасною методикою лише за попередніми сезонами'}. Погода — модельований сітковий ряд.</p>`
      +(c.reason_code?`<p>Погодні дані: ${esc(reasons[c.reason_code]||'потрібні сценарії не підтверджені')}.</p>`:'')
      +`<details><summary>Підстави оцінки та кліматичні сценарії (${rows.length})</summary>`
      +`<p>Група: ${esc(m.group_id||'не погоджена')}. Теплова потреба: ${m.requirement_C_day?m.requirement_C_day.map(v=>n(v,0)).join('–')+' °C·д':'не встановлена'}.</p>`
      +`<p>Фізіологічна стиглість R6; вологість зерна, сушіння й дата збирання не є підставою цього штрафу. Сівба: ${c.window_source==='DOCUMENTED_LOCAL_OPTIMUM'?'документоване місцеве оптимальне вікно':'кліматичний наближений орієнтир'}.</p>`
      +`<p>Метод тепла: ${esc(c.formula||'—')}; ${esc(c.clock_id||'—')}. Медіани рахуються з річних сум. Частоти описують минулі роки, а не ймовірність наступного врожаю.</p>`
      +`<p>Обґрунтування групи: ${esc(evidence.non_fao_basis||'відсутнє')}. Джерело: ${esc(evidence.source||'не задане')}. Перенесення: ${esc(evidence.transfer_assumption||'не задане')}.</p>`
      +table+`</details><small>Тонни й гривні цим методом не визначені. Оцінка не додається до втрат від норми висіву.</small></section>`;
  }
  function d1GenotypeFutureMarkup(cell) {
    const f=cell.future_conditions||{},b=cell.future_yield_baseline||{},climate=f.climate||{};
    const n=v=>isApiNumber(v)?num(Number(v),3):'—';
    const base=isApiNumber(b.yield_t_ha)
      ? `<small>Умовна база за збереження записаного генотипу: <b>${esc(n(b.yield_t_ha))} т/га</b>. Власна історія культури: ${esc((b.source_seasons||[]).join(', ')||'роки не встановлені')}.</small>`:'';
    const alternative=isApiNumber(cell.alternative_scenario_yield_t_ha)
      ? `<small>Урожай за умовної заміни: <b>${esc(n(cell.alternative_scenario_yield_t_ha))} т/га</b>. Це сценарій, не обіцянка врожаю.</small>`:'';
    const one=b.observations===1?'<small>У базі лише один завершений урожай; це слабка опора, а не друге підтвердження ефекту.</small>':'';
    const assumptions=(cell.assumptions||[]).map(t=>`<li>${esc(t)}</li>`).join('');
    const conditions=`<p>Погода сценарію: ${esc(climate.class||'не визначена')}; погодна точка: ${esc(String(f.weather_point_id||'').replace(/^ПЗ_0*(\d+)$/,'Погодна зона $1')||'не визначена')}. Записана дата сівби: ${esc(f.recorded_sowing_date||'немає')}.</p>`;
    const periods=(climate.candidate_periods||[]).map(p=>`${p.first_year}–${p.last_year}: ${n(p.median_mm)} мм`).join('; ');
    const rows=(cell.comparison_records||[]).map(r=>`<tr><td>${esc(r.field)}</td><td>${esc(r.season)}</td><td>${esc(r.genotype)}</td><td>${r.arm==='recorded'?'записаний':'альтернатива'}</td><td>${esc(n(isApiNumber(r.yield_c_ha)?r.yield_c_ha/10:null))}</td></tr>`).join('');
    const table=rows?`<div class="е03-geno-evidence-table"><table><thead><tr><th>Поле</th><th>Сезон</th><th>Генотип</th><th>Група</th><th>Урожай, т/га</th></tr></thead><tbody>${rows}</tbody></table></div>`:'<p>Придатних вихідних записів порівняння немає.</p>';
    const ratio=isApiNumber(cell.ratio_alternative_over_recorded)?`<p>Власне порівняння за сезон ${esc(cell.source_season??'не встановлено')}. Співвідношення альтернативи до записаного генотипу: ${esc(n(cell.ratio_alternative_over_recorded))}. Порівняння охоплює ${esc(cell.recorded_arm_fields??'—')} та ${esc(cell.alternative_arm_fields??'—')} інших полів. Усі альтернативні генотипи об’єднані; найврожайніший окремо не обирався.</p>`:'';
    const selection=cell.source_selection_rule==='LATEST_AVAILABLE_COMPLETED_COHORT_NOT_MAXIMUM_GAIN'
      ? (isApiNumber(cell.source_season)&&isApiNumber(cell.ratio_alternative_over_recorded)
        ? '<p>Використано найновіший завершений сезон із придатним порівнянням. Попередні сезони не обиралися за найбільшим виграшем; цільове поле виключене з обох груп у всіх роках.</p>'
        : '<p>Перевірено доступні завершені сезони, починаючи з найновішого. Придатного власного порівняння не знайдено; цільове поле виключене з обох груп у всіх роках.</p>'):'';
    const control=cell.comparison_controls||{};
    const status=v=>v===true?'збігається':v===false?'не підтверджено збіг':'невідомо';
    const controls=`<p>Перевірка груп порівняння: текстура ґрунту — ${status(control.soil_texture_comparable)}; погодна точка — ${status(control.weather_point_comparable)}; записана кількість азоту — ${status(control.declared_total_n_rate_comparable)}. Ці перевірки не усувають усіх відмінностей між полями.</p>`;
    return `<small><b>Умовний сценарій · LOW — низька впевненість.</b></small>`
      +`<small>${esc(cell.sign_meaning||'')}</small>${base}${alternative}${one}`
      +`<details class="е03-geno-future-details"><summary>Власні дані, умови та припущення</summary>`
      +`<ul>${assumptions}</ul>${conditions}${periods?`<p>Медіани опадів у фазовому вікні: ${esc(periods)}. Фазове вікно модельоване.</p>`:''}${ratio}${selection}${controls}${table}`
      +`<p>${esc(cell.method||'')}${cell.arithmetic?' '+esc(cell.arithmetic):''}</p></details>`
      +(cell.conditional_money_valuation?d1SeparateMoneyMarkup(cell.conditional_money_valuation):`<small>${esc(cell.money_withheld_because||'Грошова оцінка для цього сценарію не визначена.')}</small>`);
  }
  function d1GenoCell(cell,origin) {
    const підпис=d1GenoOriginWords[origin]||origin;
    if(!cell)
      return `<div class="е03-geno-cell unknown"><span>${esc(підпис)}</span><em>Клітини немає</em><small>матриця цього походження не побудована</small></div>`;
    const є=isApiNumber(cell.signed_t_ha);
    const n=є?Number(cell.signed_t_ha):null;
    const знак=n===null?'unknown':n>0?'positive':n<0?'negative':'neutral';
    const стан=d1GenoCellStates[String(cell.state||'').trim()];
    const maturity=d1MaizeMaturityMarkup(cell.maturity_assessment);
    const тіло=maturity+(є
      ? `<strong class="${знак}">${esc(d1SignedTonnes(cell.signed_t_ha))}</strong><small>${esc(стан||apiText(cell.state)||'')}</small>`
      : `<em>Окремого джерельного числа немає</em><small>${esc(стан||apiText(cell.state)||'причина не названа')}</small>`);
    const чому=!є&&cell.why_absent
      ? `<small>${esc(ukrainianApiText(cell.why_absent)||d1CellReason(cell.why_absent)||'')}</small>`:'';
    if(cell.is_conditional_scenario){
      const pair=cell.comparison_a&&cell.comparison_b?`<small>Записаний генотип: ${esc(cell.comparison_a)}. Група альтернатив для порівняння: ${esc(cell.comparison_b)}.</small>`:'';
      const needed=!є&&cell.what_would_be_needed?`<small>Що потрібно: ${esc(cell.what_would_be_needed)}</small>`:'';
      return `<div class="е03-geno-cell ${знак}"><span>${esc(підпис)}</span>${тіло}${чому}`
        +`<small>${esc(cell.time_meaning||'')}</small>${pair}${d1GenotypeFutureMarkup(cell)}${needed}</div>`;
    }
    /* ЧАС, ПАРА, БАЗИС, КОНТЕКСТ І МЕТОД · САМЕ ВОНИ РОБЛЯТЬ ЧИСЛО
       ПЕРЕВІРЮВАНИМ. Без них читач бачив би знак без того, чого він
       стосується, і два полюси здавались би одним числом двічі. */
    const час=cell.time_meaning?`<small>час: ${esc(apiText(cell.time_meaning))}</small>`:'';
    const пара=(cell.comparison_a!==null&&cell.comparison_a!==undefined
                &&cell.comparison_b!==null&&cell.comparison_b!==undefined)
      ? `<small>порівняння: ${esc(String(cell.comparison_a))} → ${esc(String(cell.comparison_b))}</small>`:'';
    const базис=cell.comparison_basis
      ? `<small>базис: ${esc(d1GenoBases[cell.comparison_basis]||cell.comparison_basis)}</small>`:'';
    const ктx=cell.comparison_context
      ? `<small>контекст: ${esc(String(cell.comparison_context))}</small>`:'';
    const метод=cell.method?`<small>метод: ${esc(apiText(cell.method))}</small>`:'';
    const відн=isApiNumber(cell.ratio_alternative_over_recorded)
      ? `<small>відношення плечей: <b>${esc(Number(cell.ratio_alternative_over_recorded).toFixed(5))}</b> (альтернатива / записаний) · плеча ${esc(String(cell.recorded_arm_fields??'—'))} проти ${esc(String(cell.alternative_arm_fields??'—'))} полів</small>`:'';
    const confidenceWords={LOW:'LOW — низька',MODERATE:'MODERATE — помірна',HIGH:'HIGH — висока',UNASSESSED:'не оцінено'};
    const evidenceWords={LOCAL_OBSERVATIONAL_ASSOCIATION:'власні спостереження господарства',LOCAL_SEASON_CONTROLLED_PAIRED_CONTRAST:'власне порівняння груп полів зі звіреними умовами'};
    const сила=cell.evidence_strength
      ? `<small>надійність: ${esc(confidenceWords[cell.evidence_strength]||String(cell.evidence_strength))}${evidenceWords[cell.evidence_class]?` · ${esc(evidenceWords[cell.evidence_class])}`:''}</small>`:'';
    const спостережно=cell.is_observational_not_causal
      ? '<small>спостережна асоціація, не причинний доказ: рандомізації не було</small>':'';
    const демо=cell.is_a_demonstration_not_this_farms_history
      ? '<small>ДЕМОНСТРАЦІЯ чужого досліду — не історія цього господарства</small>':'';
    const непрогноз=cell.observational_contrast_was_not_turned_into_a_forecast
      ? '<small>спостереження минулого сезону прогнозом тут не стає</small>':'';
    const грошіНема=cell.conditional_money_valuation?d1SeparateMoneyMarkup(cell.conditional_money_valuation):cell.money_withheld_because
      ? `<small>гривні немає: ${esc(ukrainianApiText(cell.money_withheld_because)||d1CellReason(cell.money_withheld_because)||'')}</small>`:'';
    const потрібно=cell.what_would_be_needed
      ? `<small>що відчинило б: ${esc(apiText(cell.what_would_be_needed))}</small>`:'';
    const арифм=cell.arithmetic?`<small>${esc(String(cell.arithmetic))}</small>`:'';
    return `<div class="е03-geno-cell ${знак}"><span>${esc(підпис)}</span>${тіло}${чому}${час}${пара}${базис}${ктx}${метод}${відн}${арифм}${сила}${спостережно}${демо}${непрогноз}${грошіНема}${потрібно}</div>`;
  }
  function d1GenotypeMatrixMarkup(direction) {
    const m=direction?.component_assessments?.genotype_bipolar_2x2;
    if(!m)return '<p class="е03-geno-absent">Розрідженої 2×2 складової генотипу на цьому поле-сезоні не побудовано.</p>';
    const мех=m.component_mechanism||{};
    const полюс=(pole,key)=>`<div class="е03-geno-pole"><h5>${esc((m.pole_labels_uk||{})[pole]||key)}</h5>`
      +`${d1GenoCell((m[key]||{})['INTERNAL_FARM_EVIDENCE'],'INTERNAL_FARM_EVIDENCE')}`
      +`${d1GenoCell((m[key]||{})['EXTERNAL_LIBRARY_EVIDENCE'],'EXTERNAL_LIBRARY_EVIDENCE')}</div>`;
    /* ЗАПОВНЕНІСТЬ КАРТКИ Й ГОТОВНІСТЬ МЕХАНІЗМУ — РІЗНІ РЕЧІ, І ЕКРАН
       КАЖЕ ЦЕ ПРЯМО. Інакше чотири законні порожнечі читались би як
       «нічого не зроблено», а одне демонстраційне число — як
       «складову завершено». */
    const стан=`<p class="е03-geno-note">Клітин із числом: <b>${esc(String(m.filled_cell_count??0))}</b> із чотирьох. `
      +`${мех.internal_future_conditional_reading_is_implemented?'Власний умовний сценарій на майбутнє реалізований; його число залежить від придатності порівняння, бази й умов. ':''}`
      +`Дослідний маршрут заміни названих генотипів ${мех.paired_substitution_reading_is_implemented?'реалізований лише в умовах джерела':'для цієї групи культур не оголошений'}; `
      +`дослідне читання кохорт року випробування ${мех.forward_era_reading_is_implemented?'реалізоване лише в умовах джерела':'для цієї групи культур не оголошене'}. Виробниче застосування до цього поля описане окремо вище. `
      +`Заповненість картки НЕ є завершеністю складової: порожня клітина може бути правильним результатом справного механізму.</p>`;
    return `<section class="е03-geno-2x2"><h4>Гібрид / сорт · минуле та майбутнє, за походженням доказу</h4>`
      +`<div class="е03-geno-grid">${полюс('PAST_HISTORICAL','past')}${полюс('FUTURE_CONDITIONAL','future')}</div>${стан}`
      +`<p class="е03-geno-note">Чотири клітини не складаються і не переносяться одна в одну: кожна стоїть на власному читанні з власним часом, парою, базисом, контекстом і методом. ${esc(apiText(m.why_not_summable)||'')}</p>`
      +`<p class="е03-geno-note">Числа звідси не додаються до чисел норми висіву: це дві різні складові одного рішення, і жодна не постачає іншій ні тонн, ні гривень.</p></section>`;
  }
  function d1RateRelease(direction) {
    return direction?.direction_key==='hybrid'
      &&direction.component_assessments?.product_scope?.version==='D1_RATE_RELEASE_DEC_049';
  }
  function d1DirectionLabel(group,direction) {
    return d1RateRelease(direction)?'Норма висіву':group.label;
  }
  function d1RateClarificationMarkup(direction) {
    if(state.assessmentRevision)return '';
    if(!d1RateRelease(direction))return '';
    const c=direction.component_assessments?.rate_clarification;
    if(!c)return '';
    const record=c.record||{},active=c.state==='DOCUMENTED_RATE_CLARIFICATION';
    const notice={SOURCE_CHANGED_RECHECK_REQUIRED:'Первинний запис змінився після уточнення. Використовується новий первинний запис; уточнення потрібно перевірити.',INVALID_CLARIFICATION:'Уточнення не пройшло перевірку. Використовується первинний запис.',ORIGINAL_RESTORED:'Уточнення скасовано. Використовується первинний запис.'}[c.state]||'';
    return `<details class="е03-rate-clarification"><summary>Уточнити записану норму та зберегти джерело</summary>
      <p>Первинний запис: <b>${esc(c.original_value??'не записано')} ${esc(c.original_unit||'')}</b>. ${active?`Діє уточнення: <b>${esc(record.value)} ${esc(record.unit)}</b>.`:''}</p>
      ${record.revision?`<p>Остання дія: ${record.action==='restore'?'повернення до первинного запису':'уточнення'}. Джерело: ${esc(record.source_locator)}; автор: ${esc(record.author)}; ${esc(record.recorded_at)}.</p>`:''}
      ${notice?`<p role="status">${esc(notice)}</p>`:''}
      <p>Укажіть фактичну норму з журналу або підтвердженого документа. Для пробного розрахунку використовуйте порівняння A → B нижче. Мішки спочатку переведіть у фізичну одиницю за документованим фасуванням і площею; підставу переводу внесіть у джерело.</p>
      <form data-d1-rate-fact data-revision="${esc(c.revision||'')}" data-source-hash="${esc(c.source_operation_sha256)}">
        <label>Дія <select name="action"><option value="save">Зберегти уточнення</option>${c.revision?'<option value="restore">Повернути первинний запис</option>':''}</select></label>
        <label>Фактична норма <input name="value" type="number" min="0.000001" step="any" aria-label="Уточнена норма висіву"></label>
        <label>Одиниця <select name="unit">${(c.allowed_units||[]).map(unit=>`<option>${esc(unit)}</option>`).join('')}</select></label>
        <label>Джерело і підстава уточнення <textarea name="source_locator" required maxlength="2000" placeholder="Документ, дата, аркуш або рядок; підстава переводу одиниць"></textarea></label>
        <label>Хто підтвердив <input name="author" required maxlength="2000"></label>
        <button type="submit">Зберегти й перерахувати</button><p data-d1-rate-fact-status role="status" aria-live="polite"></p>
      </form><p>Первинний журнал та історія уточнень зберігаються. Зміна стосується лише цього поля, культури й сезону; після нового імпорту уточнення перевіряється повторно. Дати й аналізи уточнюйте у первинних джерелах із повторним імпортом. Відсутні історичні спостереження не вигадуються.</p></details>`;
  }
  async function submitD1RateFact(event) {
    const form=event.target.closest('[data-d1-rate-fact]');if(!form)return;
    event.preventDefault();
    if(state.assessmentRevision)return;
    const season=selectedApiSeason(),fieldId=state.field;if(!season)return;
    const values=new FormData(form),output=form.querySelector('[data-d1-rate-fact-status]'),button=form.querySelector('button[type="submit"]');
    if(button.disabled)return;
    const request={господарство:new URLSearchParams(location.search).get('господарство'),поле:fieldId,сезон:Number(season.season),культура:season.crop,
      clarification:{action:values.get('action'),value:values.get('value')===''?null:Number(values.get('value')),unit:values.get('unit'),source_locator:values.get('source_locator'),author:values.get('author'),expected_revision:form.dataset.revision||null,source_operation_sha256:form.dataset.sourceHash}};
    button.disabled=true;output.textContent='Зберігаю джерело й уточнення…';
    try {
      const response=await fetch('/api/d1-уточнення-норми',{method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json'},body:JSON.stringify(request)});
      if(!response.ok)throw Error(`HTTP ${response.status}`);
      const result=await response.json();
      if(!result.гаразд)throw Error(result.чому||'Уточнення не записано');
      // Peer contrasts also depend on this record: invalidate this page's farm cache.
      screen03Cache.clear();
      if(state.field===fieldId&&form.isConnected){state.screen03={...state.screen03,status:'idle'};loadScreen03(fieldId);refreshProfile();}
    }catch(error){if(form.isConnected)output.textContent='Не збережено: '+error.message;}
    finally{button.disabled=false;}
  }
  function d1RateDecisionSummary(direction) {
    const e=direction?.component_assessments?.rate_expert_response||{};
    const r=e.seed_resource_loss||{};
    const number=value=>Number(value).toLocaleString('uk-UA',{maximumFractionDigits:2});
    const band=value=>{
      if(!value)return null;
      const low=isApiNumber(value.min)?Number(value.min):isApiNumber(value.central)?Number(value.central):null;
      const high=isApiNumber(value.max)?Number(value.max):low;
      if(low===null)return null;
      return low===high?number(low):`${number(low)}–${number(high)}`;
    };
    const recorded=d1RateNumber(e.recorded_rate,e.recorded_rate_basis);
    const resource=band(r.loss_uah_ha);
    const fieldResource=band(r.loss_uah_field);
    const future=e.future_conditional_delta_t_ha;
    const futureRange=future?band(future):null;
    const resourceText=resource!==null&&!r.why_absent
      ? `<strong>${esc(resource)} грн/га</strong>${fieldResource?`<small>${esc(fieldResource)} грн на поле</small>`:''}`
      : `<strong>Не розраховано</strong><small>${esc(r.why_absent||'Немає підтвердженої перевитрати або придатної ціни.')}</small>`;
    const yieldText=futureRange!==null
      ? `<strong>+${esc(futureRange)} т/га</strong><small>Орієнтовний сценарій, не гарантований приріст</small>`
      : `<strong>Не встановлено</strong><small>${esc(d1FutureAbsenceReason(e))}</small>`;
    return `<section class="е03-rate-decision-summary"><h4>Норма висіву: висновок для поля</h4><div class="е03-effect-grid"><span><small>Записана практика</small><b>${esc(recorded)}</b></span><span><small>Можлива перевитрата насіння</small>${resourceText}</span><span><small>Вплив зміни норми на врожай</small>${yieldText}</span></div><p>${resource!==null&&!r.why_absent?'Є підстава перевірити норму та джерело її запису перед наступним рішенням.':'Підтвердженої грошової втрати від норми немає; причина наведена поруч.'}</p></section>`;
  }
  function d1RateChildMarkup(direction) {
    if(direction?.direction_key!=='hybrid')return '';
    const rateRelease=d1RateRelease(direction);
    const chosen=rateRelease?'Норма висіву':d1RateChildren.includes(state.decisionChild)?state.decisionChild:null;
    const chips=rateRelease?'<p class="е03-rate-hint">Норма висіву аналізується окремо від гібриду: практика на полі, можливий вплив на врожай і гроші. Генотип і каталоги в цій версії відкладено.</p>':`<div class="е03-rate-children">${d1RateChildren.map(child=>`<button type="button" data-f03-child="${esc(child)}" aria-pressed="${chosen===child}">${esc(child)}</button>`).join('')}</div>`;
    if(chosen==='Гібрид / сорт')
      return `${chips}${d1GenotypeChildMarkup(direction)}${d1FieldGenotypeMarkup(direction)}${d1GenotypeMatrixMarkup(direction)}${d1InteractionMarkup(direction)}`;
    if(chosen!=='Норма висіву')return `${chips}${chosen?`<p class="е03-rate-hint">Для «${esc(chosen)}» окремий розрахунок ще не відкритий: показано загальну оцінку напряму.</p>`:''}`;
    const matrix=direction?.component_assessments?.rate_bipolar_2x2;
    if(!matrix)return `${chips}<p class="е03-rate-hint">Опублікованого контрасту норми на цьому поле-сезоні немає.</p>${d1PeerPatternMarkup(direction)}${d1WorkbookTableMarkup(direction)}${d1ExpertMarkup(direction)}`;
    const свій=matrix.signed_practice_contrast_of_the_rate||{};
    const напряму=matrix.direction_level_practice_contrast||{};
    const ownerV2=direction?.component_assessments?.rate_expert_response?.owner_matrix_version;
    const практика=isApiNumber(свій.signed_t_ha)
      ? `<p class="е03-rate-practice">Внесок записаної норми проти названої альтернативи: <strong>${esc(d1SignedTonnes(свій.signed_t_ha))}</strong>${свій.signed_uah_per_ha?` · <b>${esc(d1SignedMoney(свій.signed_uah_per_ha))}</b>`:''}. Плюс означає, що записана норма виявилась КРАЩОЮ за альтернативу.</p>`
      : ownerV2
        ? '<p class="е03-rate-practice">Окремого числового порівняння записаної норми з іншою нормою за даними господарства або опублікованого досліду немає. Попередню експертну оцінку для умов поля показано окремо вище.</p>'
        : `<p class="е03-rate-practice">Внесок записаної норми не встановлено: ${esc(d1CellReason(свій.why_absent)||'причина не названа')}.</p>`;
    /* ЧУЖЕ ЧИСЛО НЕ ПОКАЗУЄТЬСЯ ЗОВСІМ — НАВІТЬ ПІДПИСАНИМ ЧУЖИМ.
       Раніше тут стояв сам контраст напряму з числом і підписом «це не
       норма». Підпис не рятує: у вужчому поданні власника читач однаково
       бачить ЧИСЛО поруч із заголовком «Норма висіву» й забирає його з
       собою. Тому тут лишаються лише СЛОВА: де це число живе. */
    const чуже=!rateRelease&&isApiNumber(напряму.signed_t_ha)
      ? `<p class="е03-rate-foreign">Складова «${esc(d1Component(напряму.rests_on_component)||'інша')}» оцінюється у своїй дитині рішення. Її число тут не наводиться: воно не є результатом норми висіву.</p>`:'';
    /* КОНТЕКСТ ЗАПИСАНОЇ НОРМИ ПОВЕРТАЄТЬСЯ В ЦЮ ДИТИНУ. Він жив лише
       в `d1Markup`, а той під цією дитиною пригнічений — тобто агроном
       бачив чотири чесні відсутності й ВТРАЧАВ записану норму, її
       одиницю та кількість порівнянних полів. Функція читається без
       змін: вона нічого не призначає. */
    const контекст=d1RateClarificationMarkup(direction)+d1PeerPatternMarkup(direction)+d1WorkbookTableMarkup(direction)
      +d1ExpertMarkup(direction)+d1RatePairMarkup(direction);
    return `${chips}${d1RateDecisionSummary(direction)}<details class="е03-provenance е03-rate-method"><summary>Методика, порівняння та всі вихідні дані</summary><section class="е03-rate-2x2"><h4>Повний розбір норми висіву</h4>${контекст}${практика}<div class="е03-rate-grid">${d1RatePoleMarkup(matrix,'PAST_HISTORICAL','past')}${d1RatePoleMarkup(matrix,'FUTURE_CONDITIONAL','future')}</div>${rateRelease?'':d1InteractionMarkup(direction)}<p class="е03-rate-note">Оцінки минулого й наступного сезону мають різні підстави та не підсумовуються. ${matrix.origins_disagree?'<b>Джерела не згодні між собою, тому обидва результати показано окремо, без усереднення.</b>':''}</p></section>${чуже}</details>`;
  }
  /* ── ДИТИНА НОРМИ БАЧИТЬ ЛИШЕ ЧИСЛА НОРМИ ─────────────────────────
     Пригнічення одного `d1Markup` НЕ прибирало суперечливий вторинний
     зміст. `effectMarkup`, `scenarioMarkup` і `quantitiesMarkup`
     малювались на ВСЬОМУ напрямі, а на справжніх даних числа напряму
     належать ГЕНОТИПУ: у вибраній деталі НОРМИ генотипове число
     читалось як нормове — поза захищеною решіткою 2×2. До того ж
     `scenarioMarkup` читає обрізаний `conditional_delta_y` і показав би
     0,00 там, де насправді стоїть відʼємний сценарій, тобто ризик
     виглядав би як «нічого не станеться».

     Тут напрям звужується ДО ВЛАСНИКА складової. Канонічні рядки Y4/P2
     лишаються під своїми власними підписами; інші вісім пелюсток і
     семантика цих функцій не зачіпаються. Нічого не зникає молча: що
     поїхало до своєї дитини, те названо окремим рядком. */
  const D1_НОРМА='SEEDING_DENSITY';
  /* `d1_gene_ratio` — завжди генотипове. Два числа рівня напряму
     належать тому, хто виграв відбір, тому їх долю вирішує
     `d1_selected_component`. */
  const d1GenotypeQuantities=['d1_gene_ratio'];
  const d1DirectionLevelQuantities=['d1_historical_diagnostic_t_ha',
                                    'd1_future_opportunity_t_ha'];
  const d1IsD1Effect=e=>String(e?.effect_claim_id||'').startsWith('effect.d1.');
  function d1GenotypeScopedDirection(direction) {
    // The 2x2 is authoritative in this child. Old direction-wide scenarios
    // must not re-introduce mirrored future tonnes beneath that matrix.
    const q=Object.assign({},direction?.quantities||{});
    for(const key of ['d1_rate_ratio','d1_recorded_seeding_rate',
        'd1_established_plant_population','d1_local_practice_rank',
        ...d1DirectionLevelQuantities])delete q[key];
    return Object.assign({},direction,{quantities:q,effect_estimates:[],
      conditional_scenarios:[],response_applicability:null,production_risk:null,
      conditional_response:'Окремі результати гібрида наведено в чотирьох клітинах вище. Історичне порівняння не є прогнозом наступного сезону.'});
  }
  function d1RateScopedDirection(direction) {
    const чуже=new Set();
    const назва=v=>d1Component(v)||'інша складова D1';
    const effects=(direction?.effect_estimates||[]).filter(e=>{
      if(!d1IsD1Effect(e))return true;
      if(String(e?.component||'')===D1_НОРМА)return true;
      чуже.add(назва(e?.component));
      return false;});
    const scenarios=(direction?.conditional_scenarios||[]).filter(s=>{
      /* Сценарний шар підписує свої рядки СКЛАДОВОЮ. Без цієї умови
         відмова генотипу протікала б у дитину норми — рівно той
         семантичний протік, який уже закривали. Наявні рядки
         `component` не несуть, тому ця умова торкається лише
         сценарного шару. */
      const скл=String(s?.component||'');
      if(скл&&скл!==D1_НОРМА){чуже.add(назва(скл));return false;}
      if(!s?.is_d1_scenario)return true;
      if(String(s?.d1_component||'')===D1_НОРМА)return true;
      чуже.add(назва(s?.d1_component));
      return false;});
    const q=Object.assign({},direction?.quantities||{});
    for(const key of d1GenotypeQuantities)
      if(key in q){delete q[key];чуже.add(назва('GENOTYPE'));}
    const обрана=String((q.d1_selected_component||{}).value||'');
    if(обрана&&обрана!==D1_НОРМА)
      for(const key of d1DirectionLevelQuantities)
        if(key in q){delete q[key];чуже.add(назва(обрана));}
    /* Тексти РІВНЯ НАПРЯМУ теж належать переможцю відбору. Коли це не
       норма, «відгук підтримано», застосовність і виробничий ризик
       напряму не є відповіддю про норму, тому тут вони замінюються на
       прямий вказівник, а не лишаються читатись як нормові. */
    const звужено=чуже.size>0;
    return Object.assign({},direction,{
      effect_estimates:effects,
      conditional_scenarios:scenarios,
      quantities:q,
      conditional_response:звужено
        ? 'Майбутнє норми висіву стоїть у решітці 2×2 вище. Загальна умовна відповідь напряму належить іншій складовій і в цій деталі не наводиться.'
        : direction?.conditional_response,
      response_applicability:звужено?null:direction?.response_applicability,
      production_risk:звужено?null:direction?.production_risk,
      d1_components_moved_to_their_own_child:[...чуже]});
  }
  /* ── СВІДЧЕННЯ БЕЗ ДОВЕДЕНОГО ВЛАСНИКА НЕ Є СВІДЧЕННЯМ НОРМИ ──────
     Загальні секції свідчень малюються на ВСЬОМУ напрямі. Запис, який
     прямо оголошує свою складову, можна віддати її дитині; запис без
     оголошеного власника віддавати НЕ можна — він може належати
     генотипу, і тоді в поданні норми читався б як нормовий присуд.
     Правило — заборона за замовчуванням, як і в інших воротах. */
  function d1RateOwnedEvidence(values) {
    const список=Array.isArray(values)?values:[];
    const свої=[],чужі=[],безвласні=[];
    for(const item of список) {
      const власник=String(item?.component||'').trim();
      if(item?.is_shared_context===true||власник===D1_НОРМА)свої.push(item);
      else if(власник)чужі.push(item);
      else безвласні.push(item);
    }
    return {свої,чужі,безвласні};
  }
  function d1RateEvidenceNote(direction) {
    let чужих=0,безвласних=0;
    for(const ключ of ['positive_evidence','negative_evidence',
                       'neutral_evidence','unknown_evidence']) {
      const {чужі,безвласні}=d1RateOwnedEvidence(direction?.[ключ]);
      чужих+=чужі.length;безвласних+=безвласні.length;
    }
    if(!чужих&&!безвласних)return '';
    const частини=[];
    if(чужих)частини.push(`${чужих} — інших складових`);
    if(безвласних)частини.push(`${безвласних} — рівня напряму, без оголошеного власника`);
    return `<p class="е03-rate-scope е03-rate-evidence-scope">Свідчень, які тут не показані: ${esc(частини.join('; '))}. Вони читаються у своїй дитині рішення або в поданні напряму: приписати їх нормі висіву немає підстав.</p>`;
  }
  function d1MovedOutNote(view) {
    const чуже=view?.d1_components_moved_to_their_own_child||[];
    if(!чуже.length)return '';
    return `<p class="е03-rate-scope">У цій деталі стоять лише числа норми висіву. Числа складових ${чуже.map(n=>`«${esc(n)}»`).join(', ')} показані у своїй дитині рішення, а не тут: вони не є результатом норми.</p>`;
  }
  function d1PeerPatternMarkup(direction) {
    const p=direction?.component_assessments?.rate?.peer_yield_comparison;
    if(!p)return '';
    const fmtRate=(v)=>{
      if(!isApiNumber(v))return 'не встановлено';
      const n=Number(v);
      if(p.recorded_rate_unit==='SOWN_SEEDS_PER_HA')
        return (n/1000).toLocaleString('uk-UA',{maximumFractionDigits:2})+' тис. насінин/га';
      if(p.recorded_rate_unit==='SOWN_KG_PER_HA')
        return n.toLocaleString('uk-UA',{maximumFractionDigits:2})+' кг/га';
      return n.toLocaleString('uk-UA',{maximumFractionDigits:2})+' (одиниця невідома)';
    };
    const own=d1Tonnes(p.target_actual_yield_t_ha);
    const sameRateCount=Number(p.same_recorded_rate_peer_count||0);
    const usingExactRate=sameRateCount>0&&isApiNumber(p.same_recorded_rate_peer_median_yield_t_ha);
    const peer=d1Tonnes(usingExactRate?p.same_recorded_rate_peer_median_yield_t_ha:p.peer_group_median_yield_t_ha);
    const compared=usingExactRate?Number(p.same_recorded_rate_peer_median_yield_t_ha):Number(p.peer_group_median_yield_t_ha);
    const deviated=own&&peer?Number(p.target_actual_yield_t_ha)-compared:null;
    const deviation=d1Tonnes(deviated);
    const positive=deviated!==null&&deviated>0?'+':'';
    const n=usingExactRate?sameRateCount:Number(p.peer_group_used_count||0);
    const kind=usingExactRate?'за такої самої норми':'за порівнюваних записів культури й сезону';
    const comparison=own&&peer
      ? 'Врожайність цього поля '+own+', на інших полях '+kind+' '+peer+', різниця '+positive+deviation+' (полів у порівнянні: '+n+').'
      : own?'Урожайність цього поля '+own+'. Порівнюваний урожай інших полів не встановлено.'
      :'Фактичної завершеної врожайності для порівняння немає.';
    const messages={
      INVESTIGATE_INCREASE:'Потрібно перевірити можливість збільшення норми.',
      INVESTIGATE_DECREASE:'Потрібно перевірити можливість зменшення норми.',
      BOTH_RATE_SIDES_OUTPERFORM_FIELD_NO_SINGLE_DIRECTION:'За вищої й нижчої норми трапляються кращі результати. Однозначного напряму немає.',
      NO_HIGHER_YIELD_OBSERVED_IN_ALTERNATIVE_RATE_COHORTS:'Кращого результату в іншій групі норм не виявлено; це не доказ оптимальності.',
      NO_RATE_DIRECTION_ESTABLISHED:'Напрям корекції норми не встановлено.',
    };
    const signal=messages[p.observed_rate_direction_to_investigate]||'Напрям корекції норми не встановлено.';
    const observed=isApiNumber(p.observed_better_rate_cohort_median)
      ?' Орієнтир фактично спостереженої норми на інших полях: '+fmtRate(p.observed_better_rate_cohort_median)+'. Це не готове призначення.':'';
    const groupBasis=Number(p.same_rate_unit_peer_count||0)>0
      ?'та сама культура і сезон, порівнювана одиниця висіву'
      :'та сама культура і сезон; підтвердженого порівняння норм немає';
    return '<section class="е03-rate-pattern"><h4>Норма висіву · порівняння з полями</h4><p>'+
      esc('Записана норма: '+fmtRate(p.recorded_rate_normalized)+'. '+comparison)+'</p><small>'+
      esc(groupBasis+'. '+signal+observed+' Різниця між полями — діагностичне спостереження, не доведена втрата урожаю та не додаткова гривня.')+
      '</small></section>';
  }
  function d1Markup(direction) {
    if(direction?.direction_key!=='hybrid')return '';
    const effect=(direction.effect_estimates||[]).find(item=>String(item?.effect_claim_id||'')==='effect.d1.hybrid_and_seeding_rate');
    const scenario=(direction.conditional_scenarios||[]).find(item=>item&&item.is_d1_scenario===true);
    if(!effect&&!scenario)return '';
    const histMoney=d1Money(effect?.orientative_diagnostic_uah_per_ha);
    const histTonnes=d1Tonnes(effect?.diagnostic_contribution_to_yield_gap_t_ha);
    const histReason=d1Reason(effect?.why_not)||d1Reason(effect?.valuation_state)||d1Reason(effect?.status)||'';
    /* ЧАСТКА НЕДОБОРУ — НЕ ДОВЕДЕНА ЧАСТКА ВТРАТИ.
       Чисельник цього відсотка — пошуковий відсезонний контраст між
       полями, обмежений недобором Y4. Він показує, яку ЧАСТИНУ показаного
       недобору становить ця різниця, а не яку частину втрати СПРИЧИНИВ
       сорт чи норма. Старе «Це NN% недобору цього сезону» читалось саме
       як виявлена причинна частка, тому формулювання змінено, а число й
       позначка LOW лишились. */
    const share=isApiNumber(effect?.percent_of_the_y4_shortfall_explained)
      ? `Орієнтовна різниця становить ${Math.round(Number(effect.percent_of_the_y4_shortfall_explained)*100)}% від показаного недобору. Це не доведена частка втрати від сорту чи норми висіву.`:'';
    const signedRisk=isApiNumber(scenario?.signed_conditional_delta_y)
      && Number(scenario.signed_conditional_delta_y)<0;
    const gainMoney=signedRisk?null:d1Money(scenario?.preplanning_gross_uah_per_ha);
    const gainTonnes=signedRisk
      ?d1SignedTonnes(scenario.signed_conditional_delta_y)
      :d1Tonnes(scenario?.conditional_delta_y);
    const gainReason=d1Reason(scenario?.preplanning_state)||d1Reason(scenario?.blocked_reason)||'';
    /* LOW LOCAL ASSOCIATION IS NOT AN ESTIMATED ACTION RESPONSE.
       A signed observational contrast can remain visible as a diagnostic
       number, but must not be given the prominent "gross potential" name
       reserved for a response-model-qualified prospective scenario. */
    const exploratory=(scenario?.status==='LOCAL_ASSOCIATION_EXPLORATORY_SCENARIO'
      || scenario?.exploratory_local_association_not_a_response_model===true);
    const gainLabel=signedRisk?'Ризик зниження за порівняною альтернативою · не прогноз'
      :exploratory?'Пошуковий орієнтир · не прогноз':'Умовний валовий потенціал';
    const gainDisclaimer=signedRisk
      ?'Порівняна альтернатива дала нижчий результат. Це спостережуваний контраст, а не доведений спад на цьому полі в наступному сезоні.'
      :exploratory
      ?'Це спостережувана різниця між групами полів, а не доведений приріст від заміни сорту чи норми. Без перевіреної моделі відгуку майбутню гривню не рахуємо.'
      :'Це можливий валовий приріст наступного сезону, не повернення історичного недобору і не чистий прибуток. Витрати на насіння тут не відняті.';
    const basis=d1Classes[String((effect&&effect.evidence_class)||(scenario&&scenario.evidence&&scenario.evidence.evidence_class)||'')]||'';
    /* ГРИВНІ НЕМА, А ФІЗИЧНЕ ЧИСЛО Є · причина мусить бути НАЗВАНА.
       На реальному господарстві ціна лежить у спільній базі без
       оголошеної належності, тому ворота ціни відмовляють — і раніше
       клієнт про це МОВЧАВ, показуючи лише т/га. Контракт цього не
       дозволяє: `null` показується з названою причиною. */
    const histMoneyNote=!histMoney&&histTonnes?'Гривня недоступна, фізичну оцінку збережено.':'';
    const gainMoneyNote=!signedRisk&&!gainMoney&&gainTonnes?'Гривня недоступна, фізичну оцінку збережено.':'';
    const histNoMoneyWhy=!histMoney&&histTonnes?(d1Reason(effect?.valuation_state)||d1Reason((effect?.price_gate||{}).state)||'Причину відсутньої гривні не названо у відповіді.'):'';
    const gainNoMoneyWhy=!signedRisk&&!gainMoney&&gainTonnes?(d1Reason(scenario?.preplanning_state)||'Причину відсутньої гривні не названо у відповіді.'):'';
    /* ОДНА ПРИЧИНА — ОДНЕ РЕЧЕННЯ. Якщо те саме пояснення стосується і
       червоного, і зеленого числа, читач отримує його РАЗ, спільною
       нотою під блоком. Жодна причина при цьому не зникає: з карток
       прибираються лише дослівні повтори спільної ноти. */
    const histParts=[histTonnes&&histMoney?histTonnes:'',share,histMoneyNote,histNoMoneyWhy,histReason];
    const gainParts=[gainTonnes&&gainMoney?gainTonnes:'',gainMoneyNote,gainNoMoneyWhy,gainReason,basis?`Підстава: ${basis}.`:''];
    const спільні=new Set(histParts.filter(Boolean).filter(x=>gainParts.includes(x)&&String(x).length>24));
    const sharedNoMoneyWhy=[...спільні].join(' ');
    const once=parts=>[...new Set(parts.filter(Boolean).filter(x=>!спільні.has(x)))].join(' ');
    return `<div class="е03-decision-money"><div class="loss"><span>Орієнтовний історичний недобір</span><strong>${esc(histMoney||histTonnes||'Не встановлено')}</strong><small>${esc(once([...histParts,'Це орієнтовне пояснення частини недобору сезону, а не суворо атрибутована втрата і не бюджет.']))}</small></div><div class="${signedRisk?'risk':'gain'}"><span>${esc(gainLabel)}</span><strong>${esc(gainMoney||gainTonnes||'Не встановлено')}</strong><small>${esc(once([...gainParts,gainDisclaimer]))}</small></div></div><p class="е03-decision-note">${sharedNoMoneyWhy?esc(sharedNoMoneyWhy)+' ':''}Два числа не складаються: перше про те, що вже сталося, друге про те, що може дати інший вибір. Конкретної норми висіву й конкретного гібрида цей екран не призначає.</p>${d1PeerPatternMarkup(direction)}`;
  }
  function effectMarkup(direction) {
    const effects=direction?.effect_estimates||[];
    const strict=direction?.strict_historical_attributions||[];
    if(!effects.length&&!strict.length){
      const ownerV2=direction?.component_assessments?.rate_expert_response?.owner_matrix_version;
      return `<section class="е03-effect none"><h4>Що було кількісно оцінено</h4><p>${ownerV2?'Окремої історичної атрибуції втрат немає. Експертний діапазон LOW і причини відсутності числа наведено в оцінці норми вище.':'Підтриманого числового ефекту для цього напряму немає.'}</p></section>`;
    }
    const numericKeys=['raw_modelled_water_pressure_t_ha','diagnostic_contribution_to_yield_gap_t_ha','strict_booked_t_ha','booked_physical_loss_t_ha','physical_shortfall_t_ha'];
    const rows=[];
    effects.forEach(effect=>numericKeys.forEach(key=>{if(isApiNumber(effect?.[key]))rows.push(`<span><small>${esc(apiLabel(key))}</small><b>${apiNumber(effect[key])}</b></span>`);}));
    strict.forEach(effect=>numericKeys.forEach(key=>{if(isApiNumber(effect?.[key]))rows.push(`<span><small>${esc(apiLabel(key))}</small><b>${apiNumber(effect[key])}</b></span>`);}));
    const reason=apiText(effects[0]?.why)||apiText(effects[0]?.obstruction)||apiText(strict[0]?.why)||apiText(strict[0]?.obstruction);
    return `<section class="е03-effect"><h4>Що було кількісно оцінено</h4>${rows.length?`<div class="е03-effect-grid">${rows.join('')}</div>`:`<p>${esc(reason||'Є запис оцінки, але числовий ефект не встановлено.')}</p>`}<small>Діагностичний внесок і строга історична атрибуція не змішуються.</small></section>`;
  }
  function actionMarkup(direction) {
    const actions=direction?.possible_actions||[];
    if(!actions.length)return '';
    const selected=actions.find(item=>String(item.action_id)===String(state.decisionAction));
    const actionDetail=selected?`<div class="е03-action-detail"><b>${esc(actionDisplayName(selected))}</b><p>${esc(apiText(selected.why)||'Пояснення не надано.')}</p><p>${esc(apiText(selected.conditions)||'Умови застосовності не вказані.')}</p><small>${esc(apiText(selected.lifecycle_state)||'Стан не вказаний')}${selected.register_only_note?` · ${esc(apiText(selected.register_only_note))}`:''}</small>${selected.is_a_confirmed_recommendation?'<em>Підтверджена рекомендація все одно потребує окремої перевірки застосовності.</em>':'<em>Це кандидат для перевірки, а не підтверджена рекомендація чи доказ прибутковості для цього поля.</em>'}${selected.is_an_executable_recommendation?'<em>Виконання не запускається з Screen 03.</em>':'<em>Не є виконуваною рекомендацією з цього екрана.</em>'}</div>`:'';
    return `<section class="е03-actions"><h4>Що можна зробити</h4><div>${actions.map(action=>`<button data-f03-action="${esc(action.action_id)}" aria-pressed="${String(action.action_id)===String(state.decisionAction)}"><b>${esc(actionDisplayName(action))}</b><small>${esc(apiText(action.lifecycle_state)||'невідомий стан')}${action.is_runtime_connected?' · підключено':' · не підключено'}${action.is_a_confirmed_recommendation?' · підтверджено':' · кандидат'}</small></button>`).join('')}</div>${actionDetail}</section>`;
  }
  const hasMoneyValue=value=>value!==null&&value!==undefined&&value!==''&&isApiNumber(value);
  function moneyConfidenceLabel(value) {
    return {HIGH:'висока',MEDIUM:'середня',LOW:'низька'}[String(value||'').toUpperCase()]||'не встановлена';
  }
  function moneyToneClass(value,confidence,low=null,high=null,conflict=null) {
    if(!hasMoneyValue(value))return 'money-absent';
    if(conflict==='SIGN_UNCERTAIN'||hasMoneyValue(low)&&hasMoneyValue(high)&&Number(low)<0&&Number(high)>0)return 'money-mixed';
    const sign=Number(value)<0?'loss':Number(value)>0?'gain':'zero';
    const strength=['HIGH','MEDIUM','LOW'].includes(String(confidence||'').toUpperCase())?String(confidence).toLowerCase():'unrated';
    return `money-${sign} money-${strength}`;
  }
  const d2CellNames={
    S_local:'Минулий сезон · порівняння полів',
    S_external:'Минулий сезон · експертна модель',
    F_local:'Наступний сезон · досвід господарства',
    F_external:'Наступний сезон · експертна модель',
  };
  const d2ReasonNames={
    PROFILE_PATHWAY_NOT_APPROVED:'числовий профіль культури ще не погоджено',
    PROFILE_IS_REVIEW_ONLY:'профіль доступний лише для огляду',
    WORKING_HORIZON_IS_NOT_CHOSEN:'робочий горизонт ще не обрано',
    NO_FACTUAL_SOWING_DATE:'немає придатної записаної дати сівби',
    NO_SECOND_ARM_IN_THE_SAME_SEASON:'немає другого плеча в тому самому сезоні',
    POOL_IS_ONE_SIDED:'порівняння має лише одне плече',
    NO_CANDIDATES:'немає придатних кандидатів для порівняння',
    PRICE_GATE_IS_CLOSED:'немає придатної ціни для цієї оцінки',
    FUTURE_BASE_IS_NOT_DECLARED:'не оголошено базу майбутнього врожаю',
  };
  const d2Reason = value => d2ReasonNames[String(value||'')] || apiText(value) || 'підстава не названа';
  function d2ProjectionMarkup(direction) {
    const projection=direction?.component_assessments?.d2_client_projection;
    if(!projection)return '';
    const privacy=direction.component_assessments?.d2_projection_privacy;
    const date=projection.sowing_date||{};
    const interval=date.factual_interval||{};
    const eventDate=date.factual_single_day || (interval.from&&interval.to?`${interval.from} — ${interval.to}`:'не встановлено');
    const verdict=projection.J||{};
    const readiness=projection.readiness||{};
    const cells=projection.cells||{};
    const cell=(key)=>{
      const item=cells[key]||{};
      const money=d2Money(item.value_uah_per_ha);
      const physical=d2Physical(item.value_t_ha);
      const hasValue=money!==null||physical!==null;
      const value=hasValue?[money,physical].filter(Boolean).join(' · '):'Оцінки немає';
      const fallback=[...(item.blockers||[]),item.reason,item.state].filter(Boolean).map(d2Reason)[0];
      const note=apiText(item.reason_text)||apiText(item.baseline_in_words)||fallback||'Підстава не встановлена';
      return `<div class="е03-d2-cell ${hasValue?'has-value':'is-blocked'} ${moneyToneClass(item.value_uah_per_ha,item.evidence_strength,item.low,item.high,item.conflict_state)}"><span>${esc(d2CellNames[key])}</span><strong>${esc(value)}</strong><small>${esc(note)}</small></div>`;
    };
    const blockers=[...(readiness.named_blockers||[]),...(verdict.blockers||[]),...(verdict.why_not_established||[])].filter(Boolean);
    const missingCellReasons=Object.values(cells)
      .filter(item=>!isApiNumber(item?.value_t_ha)&&!isApiNumber(item?.value_uah_per_ha))
      .map(item=>apiText(item?.reason_text)||[...(item?.blockers||[]),item?.reason,item?.state].filter(Boolean).map(d2Reason)[0])
      .filter(Boolean);
    const missingReasons=[...new Set([...missingCellReasons,...blockers.map(d2Reason)])].slice(0,3);
    const chain=projection.chain||{};
    const chainNames={actual_event:'Подія',verified_facts:'Факти',weather_context:'Погода',analog_candidates:'Порівняння',j_and_four_cells:'Оцінка'};
    const chainItems=['actual_event','verified_facts','weather_context','analog_candidates','j_and_four_cells'].map(key=>`<span class="${/READY|AVAILABLE|VERIFIED|PROJECTED|BUILT|OPEN/.test(String(chain[key]||''))?'ready':'hold'}"><i></i>${chainNames[key]}</span>`).join('');
    return `<section class="е03-d2-projection" data-d2-projection="1"><div class="е03-d2-lead"><div><small>Фактична подія</small><strong>${esc(eventDate)}</strong><span>урожай ${esc(projection.context?.harvest_season||'—')} · ${esc(projection.context?.crop||direction.crop||'')}</span></div><div><small>Результат для строку сівби</small><strong>${esc(verdict.explanation||'Своєчасність не встановлено')}</strong><span>${privacy?.passed===true?'Розрахунок узгоджено з даними цієї події':'Потрібно перевірити вихідні дані події'}</span></div></div><div class="е03-d2-chain">${chainItems}</div><div class="е03-d2-cells">${['S_local','S_external','F_local','F_external'].map(cell).join('')}</div><div class="е03-d2-next"><b>${missingReasons.length?'Чому частина оцінок недоступна':'Підстава для оцінок'}</b><p>${esc(missingReasons.length?missingReasons.join(' · '):'Усі необхідні ворота відкриті; підставу кожного значення наведено у відповідній клітині.')}</p><small>Кожна оцінка має власну базу порівняння; їх не підсумовують.</small></div></section>`;
  }
  // Компактний контекст D2 свідомо огрублює до десятки: вигаданої
  // точності тут не місце. Але та сама клітина показана поруч точно
  // (+118,61 грн/га), і без знака наближення «+120 грн/га» нижче
  // читалось як ДРУГА оцінка, а не як те саме число. Тому огрублене
  // значення прямо позначається знаком ≈. Саме число не змінюється:
  // округлення лишається тим самим, що було.
  function d2Money(value) {
    if(!(typeof value==='number'||typeof value==='string'&&value.trim()!=='')||!isApiNumber(value))return null;
    const n=Number(value),sign=n<0?'−':n>0?'+':'';
    if(n!==0&&Math.abs(n)<10)return `${sign}<10 грн/га`;
    const огрублене=Math.round(Math.abs(n)/10)*10;
    return `${огрублене!==Math.abs(n)?'≈':''}${sign}${num(огрублене,0)} грн/га`;
  }
  function d2CellMoney(cell) {
    const central=d2Money(cell?.value_uah_per_ha);
    if(central!==null)return central;
    return cell?.units==='UAH_PER_HA'&&cell.low!=null&&cell.high!=null
      ?`${d2Money(cell.low)} … ${d2Money(cell.high)}`:null;
  }
  function d2Physical(value) {
    if(!isApiNumber(value))return null;
    const n=Number(value);
    return `${n!==0&&Math.abs(n)<.01?(n<0?'−<0,01':'+<0,01'):num(n,2)} т/га`;
  }
  function d2SowingMarkup(current) {
    if(!current?.projection)return '<div class="е03-api-state">Для обраної події оцінка строків сівби недоступна.</div>';
    const p=current.projection,c=p.context||{},d=p.sowing_date||{},j=p.J||{};
    const labels={CORE:'У ядрі',ACCEPTABLE:'У допустимій зоні',OUTSIDE:'Поза допустимою зоною',UNKNOWN:'Не встановлено'};
    const fact=d.factual_single_day?esc(d.factual_single_day):d.factual_interval?`${esc(d.factual_interval.from)} — ${esc(d.factual_interval.to)} · інтервал`:'Дату не встановлено';
    const readings=Object.entries(d2CellNames);
    const cards=readings.map(([key,title])=>{
      const cell=p.cells?.[key]||{},money=d2CellMoney(cell);
      const physical=cell.value_t_ha!=null?d2Physical(cell.value_t_ha):cell.physical_low_t_ha!=null&&cell.physical_high_t_ha!=null?`${d2Physical(cell.physical_low_t_ha)} … ${d2Physical(cell.physical_high_t_ha)}`:null;
      const range=cell.low!=null&&cell.high!=null?(cell.units==='UAH_PER_HA'?`${d2Money(cell.low)} … ${d2Money(cell.high)}`:`${d2Physical(cell.low)} … ${d2Physical(cell.high)}`):null;
      return `<article class="е03-d2-cell ${moneyToneClass(cell.value_uah_per_ha,cell.evidence_strength,cell.low,cell.high,cell.conflict_state)}" data-d2-cell="${key}"><h4>${title}</h4><strong>${esc(money||physical||'Не оцінено')}</strong>${money&&physical?`<span>${esc(physical)}</span>`:''}${range?`<p>Діапазон сценаріїв: ${esc(range)}</p>`:''}${cell.evidence_strength?`<small>Впевненість: ${esc(moneyConfidenceLabel(cell.evidence_strength))}</small>`:''}${cell.conflict_state==='SIGN_UNCERTAIN'?'<p>Знак переваги не встановлений.</p>':''}${cell.value_uah_for_event!=null?`<p>На підтверджену площу посіву: ${esc(num(Math.round(cell.value_uah_for_event/100)*100,0))} грн</p>`:money?'<small>Сума на посів відсутня: його площу не підтверджено.</small>':''}<p>${esc(cell.baseline_in_words||'Базу порівняння не встановлено.')}</p>${cell.reason_text?`<p>${esc(cell.reason_text)}</p>`:!money&&!physical?'<p>Для цієї події немає придатної числової оцінки.</p>':''}${cell.is_forecast===false?'<small>Сценарій на історичній погоді; не прогноз урожаю.</small>':''}</article>`;
    }).join('');
    return `<section class="е03-direction-detail е03-d2" aria-label="Строки сівби"><div class="е03-d2-heading"><h3>Строки сівби</h3><span>${current.is_current?'Актуальна завершена подія':'Обрана виробнича подія'}</span></div><p class="е03-d2-context">${esc(c.crop||'Культура не встановлена')} · урожай ${esc(c.harvest_season||'не встановлено')} · рік сівби ${esc(c.sowing_year||'не встановлено')}</p><div class="е03-d2-fact"><small>Фактична практика</small><strong>${fact}</strong></div><section class="е03-d2-judgment"><h4>Своєчасність · ${esc(labels[j.class]||labels.UNKNOWN)}</h4><p>${esc(j.explanation||'Для висновку бракує підтверджених умов.')}</p></section><div class="е03-d2-grid">${cards}</div><p class="е03-d2-footnote">Відсутня оцінка не означає нуль. Чотири читання не додаються. Грошова оцінка — умовна валова різниця за ціною тієї самої культури; це не чистий прибуток.</p></section>`;
  }
  function d2PetalMoneyMarkup(direction) {
    if(direction?.direction_key!=='sowing')return '';
    const cells=selectedD2DirectionProjection(direction)?.cells||{};
    const labels={S_local:'Історія поля',S_external:'Порівняння полів',F_local:'Сценарій поля',F_external:'Погодні сценарії'};
    const valued=['S_local','S_external','F_local','F_external'].map(key=>[key,d2CellMoney(cells[key])]).filter(([,value])=>value!==null);
    const values=valued.length
      ? valued.map(([key,value])=>`<small class="е03-petal-money">${labels[key]}: <b>${esc(value)}</b></small>`).join('')
      : '<small class="е03-petal-money unknown">Грошову оцінку не розраховано</small>';
    return `<span class="е03-petal-money-overview"><small>Строк сівби</small>${values}<small>Докладний розбір — праворуч</small></span>`;
  }
  function petalViewPicker() {
    return `<div class="е03-season-picker" role="group" aria-label="Режим пелюстки"><button data-f03-view="SEASON" aria-pressed="${state.petalViewMode==='SEASON'}">Обрана подія</button><button data-f03-view="HISTORICAL_PORTRAIT" aria-pressed="${state.petalViewMode==='HISTORICAL_PORTRAIT'}">Історичний портрет</button></div>`;
  }
  function sowingReviewHistoryMarkup(history) {
    if(!history)return '<p>Історія переглядів у цій версії оцінки не збережена.</p>';
    if(history.state==='NO_EVIDENCE')return '<p>У цьому знімку немає оформлених пропозицій перегляду посівного вікна для цього поля.</p>';
    const labels={OBSERVED_CANDIDATE:'Спостереження для розгляду',FACTS_QA:'Перевірка фактів',COMPARABLE_CONTEXT:'Перевірка зіставності',CONTRAST_AND_RISK:'Розгляд контрасту й ризиків',MINIMUM_REVIEW_TRIGGER:'Попередній розгляд',CLIMATE_HOLDOUT:'Незалежна погодна перевірка',METHOD_OWNER_DECISION:'Запис рішення власника методики',VERSION_ACTIVATION:'Запис переходу версії',FEEDBACK_MONITOR:'Подальші спостереження'};
    return `<details data-sowing-review-history><summary>Історія пропозицій перегляду</summary><p>Наведено етапи, записані в джерелі. Наявність запису не підтверджує причинний ефект і не змінює чинний профіль чи минулі оцінки.</p>${(history.records||[]).map(r=>`<section><b>${esc(labels[r.recorded_stage]||'Етап не встановлено')}</b><p>Джерел: ${num(r.source_count)}. Підтверджувальні події:</p>${(r.supporting_events||[]).map(e=>`<button data-f03-event="${esc(e.production_event_id)}">${esc(e.harvest_season)} · ${esc(e.crop)} · відкрити оцінку</button>`).join('')}<p>Ідентифікатор запису: ${esc(r.review_reference)}.</p></section>`).join('')}${history.unresolved_record_count?'<p>Частину записів не вдалося однозначно зв’язати з подіями та джерелами. Їхні висновки не показано.</p>':''}${['REVIEW_HISTORY_INVALID','REVIEW_HISTORY_UNREADABLE'].includes(history.state)?'<p>Файл історії перегляду недоступний або має неправильний формат. Чинні оцінки залишаються незалежними від нього.</p>':''}</details>`;
  }
  function historicalPortraitMarkup(payload) {
    const p=payload?.historical_portrait;
    if(!p)return '<p>Історичний портрет недоступний для цього знімка.</p>';
    const sowing=state.decisionGroup==='sowing';
    const groups=(p.groups||[]).map(g=>{
      const facts=sowing?`<p>Фактична дата відома для ${g.date_known} із ${g.terminal_events} подій. Підтверджених інтервалів: ${g.factual_intervals}.</p><p>Записані строки (місяць–день): ${esc(Object.entries(g.factual_sowing_month_days||{}).map(([d,n])=>`${d}: ${n}`).join('; ')||'немає придатних записів')}</p><p>${[['CORE','У ядрі'],['ACCEPTABLE','Допустимо'],['OUTSIDE','Поза вікном']].map(([k,l])=>{const r=g.j_recurrence?.[k]||{};return `${l}: ${r.count??0} із ${r.assessed_events??0} оцінених`}).join(' · ')}</p>`:`<p>${(g.rates||[]).map(r=>`Норма (${esc(r.unit)}): ${r.n} ${r.one_observation?'спостереження':'спостережень'}, медіана ${num(r.median,2)}, від ${num(r.min,2)} до ${num(r.max,2)}.`).join(' ')||'Придатної записаної норми з одиницею немає.'}</p><p>Генотипи: ${esc(Object.entries(g.genotypes||{}).map(([name,n])=>`${name} — ${n}`).join('; ')||'не встановлено')}</p>`;
      return `<section class="е03-d2-cell"><h4>${esc(g.crop)}</h4><p>Завершених подій: ${g.terminal_events}.</p>${facts}${!sowing?`<p>Оцінка норми наявна для ${g.d1_rate_assessed_events??0} із ${g.terminal_events} подій. Стани: ${esc(Object.entries(g.d1_rate_states||{}).map(([k,n])=>`${ukrainianApiText(k)}: ${n}`).join('; '))}.</p>`:''}<p>Прогалини: ${esc(Object.entries(g.gaps||{}).map(([k,n])=>`${({NO_RECORDED_RATE_WITH_UNIT:'немає норми з одиницею',NO_RECORDED_GENOTYPE:'немає генотипу'})[k]||ukrainianApiText(k)}: ${n}`).join('; ')||'немає')}</p><details><summary>Підтверджувальні події та їхні оцінки</summary>${(p.events||[]).filter(r=>r.event.crop===g.crop).map(r=>`<button data-f03-event="${esc(r.event.production_event_id)}">${esc(r.event.harvest_season)} · ${esc(r.event.crop)} · відкрити оцінки</button>`).join('')}</details></section>`;
    }).join('');
    return `<section class="е03-direction-detail"><h3>Історичний портрет · ${sowing?'строки сівби':'генотип і норма'}</h3><p>Усі доступні завершені події цього поля у поточному знімку: ${p.terminal_event_count}. Оцінено строки для ${p.assessed_event_count}, не оцінено — ${p.unknown_event_count}. Представлені сезони: ${esc((p.harvest_seasons_present||[]).join(', ')||'не встановлено')}. Роки без кінцевих записів у цьому періоді: ${esc((p.harvest_seasons_without_terminal_records||[]).join(', ')||'немає')}.</p>${groups}${sowing?sowingReviewHistoryMarkup(p.review_history):''}<p>Опис практики та оцінених випадків. Сезонні гроші відкриваються у відповідній події; їх не додають у загальні втрати поля. Вибір старої події не обрізає цей портрет.</p></section>`;
  }
  function apiDirectionDetail(direction) {
    if(state.petalViewMode==='HISTORICAL_PORTRAIT'&&['hybrid','sowing'].includes(direction?.direction_key))return historicalPortraitMarkup(currentPayload());
    if(direction?.direction_key==='sowing')return d2SowingMarkup(selectedD2());
    if(!direction)return `<div class="е03-api-state unavailable">Оцінка напряму для вибраного сезону відсутня.</div>`;
    /* Звуження до власника складової рахується ПЕРШИМ: усе, що нижче
       читає напрям, мусить читати вже звужений вид, інакше секція
       «Майбутнє поліпшення й економіка» посилалась би на сценарії, яких
       у цій деталі не показано. */
    const rateChild=d1RateRelease(direction)||state.decisionChild==='Норма висіву'&&direction.direction_key==='hybrid';
    const genotypeChild=!d1RateRelease(direction)&&state.decisionChild==='Гібрид / сорт'&&direction.direction_key==='hybrid';
    if(direction.direction_key==='hybrid'&&!rateChild&&!genotypeChild
        &&direction.component_assessments?.rate_expert_response?.owner_matrix_version){
      // The component readings are authoritative. A legacy combined effect
      // cannot summarize either the owner rate matrix or the maturity method.
      return `<div class="е03-direction-detail"><h3>Гібрид / сорт і норма висіву</h3><p>Дві складові оцінюються окремо. Оберіть одну, щоб побачити записану практику, результат і підстави.</p>${d1RateChildMarkup(direction)}<p><b>Норма висіву:</b> погоджена матриця умов, власні порівняння та експертний діапазон LOW.</p><p><b>Гібрид / сорт:</b> ідентичність, джерельні характеристики й власні порівняння${direction.component_assessments.maize_maturity?'; для кукурудзи також погоджена LOW-перевірка стиглості':''}.</p><p>У кожної складової — окремі минула й майбутня оцінки, власні та зовнішні докази. Їх не додають в одну втрату. Відсутня оцінка не означає нульових втрат.</p></div>`;
    }
    const вид=rateChild?d1RateScopedDirection(direction):genotypeChild?d1GenotypeScopedDirection(direction):direction;
    const response=вид.conditional_response;
    const blocked=[...(direction.missing_model_reasons||[]),...(direction.missing_inputs||[])];
    const ownerRate=rateChild&&direction?.component_assessments?.rate_expert_response?.owner_matrix_version;
    const hasScenarios=(вид.conditional_scenarios||[]).some(s=>!(ownerRate&&s.component==='SEEDING_DENSITY'&&s.channel==='MODEL_RANGE_SENSITIVITY'));
    const opportunityNote=ownerRate
      ? (direction.component_assessments.rate_expert_response.future_conditional_delta_t_ha
          ? (direction.component_assessments.rate_expert_response.future_money_valuation?.signed_uah_per_ha!=null
              ? 'Орієнтовний вплив зміни норми та його грошову оцінку наведено вище. Це не гарантований приріст і не додаток до історичних втрат.'
              : 'Орієнтовний вплив на майбутній урожай наведено вище; гривні не встановлені без придатної ціни. Це не гарантований приріст і не додаток до історичних втрат.')
          : `Майбутні тонни не визначено: ${d1FutureAbsenceReason(direction.component_assessments.rate_expert_response)} Причину та наявну основу оцінки наведено вище. Відсутній результат не є нулем.`)
      : hasScenarios?'Див. умовні сценарії вище: вони відокремлені від історичної атрибуції та не сумуються.':apiText(response)||'Не розраховано — відсутня підтримана модель відгуку дії, ціна або застосовність.';
    const clientApplicability=ukrainianApiText(вид.response_applicability);
    const clientRisk=ukrainianApiText(вид.production_risk);
    const missing=blocked.map(item=>apiText(item)).filter(Boolean);
    const provenance=[apiText(direction.evidence_strength),apiText(direction.transferability),apiText(direction.temporal_validity)].filter(Boolean).join(' · ');
    /* ПРИСУД РІВНЯ НАПРЯМУ — НЕ ПРИСУД НОРМИ. `assessment_direction`,
       `assessment_scope` і `evaluation_state` рахуються по всьому
       напрямі, тобто на справжніх даних їх веде генотип. У дитині норми
       вони замінюються областю видимості, а не підставляються. */
    const голова=genotypeChild
      ? `<div><h3>Гібрид / сорт</h3><p>Паспорт і оцінки цієї складової. Висновок про норму висіву показано окремо.</p></div>`
      : rateChild
      ? `<div><h3>${d1RateRelease(direction)?'Норма висіву':esc(direction.direction_label||apiLabel(direction.direction_key))+' · норма висіву'}</h3><p>Показано записану норму, умови та підстави окремих оцінок.</p></div><span class="е03-status unknown">Орієнтовна оцінка</span>`
      : `<div><h3>${esc(direction.direction_label||apiLabel(direction.direction_key))}</h3><p>Оцінка: <b>${esc(apiText(direction.assessment_direction)||'не встановлено')}</b> · ${esc(apiText(direction.assessment_scope)||'обсяг оцінки не вказано')}</p></div><span class="е03-status ${String(direction.assessment_direction||'').toLowerCase()}">${esc(apiText(direction.evaluation_state)||'стан не вказано')}</span>`;
    const свідч=(назва,ключ,тон)=>evidenceMarkup(назва,
      rateChild?d1RateOwnedEvidence(direction[ключ]).свої:genotypeChild?(direction[ключ]||[]).filter(e=>e.component==='GENOTYPE'||e.is_shared_context===true):direction[ключ],тон);
    if((rateChild||genotypeChild)&&direction.component_assessments?.rate_expert_response?.owner_matrix_version){
      // The component cards already contain their facts, four readings and
      // provenance. Legacy direction-wide facts/actions can contradict them.
      const next=rateChild?opportunityNote:'Історичне порівняння не є прогнозом. Майбутню оцінку та її підстави наведено в окремій клітині цієї складової. Норма й генотип не складаються в одну втрату.';
      return `<div class="е03-direction-detail"><div class="е03-detail-head">${голова}</div>${d1RateChildMarkup(direction)}${rateChild?'':`<section class="е03-opportunity"><h4>Майбутнє поліпшення й економіка</h4><p>${esc(next)}</p></section>`}</div>`;
    }
    return `<div class="е03-direction-detail"><div class="е03-detail-head">${голова}</div>${d2ProjectionMarkup(direction)}${d1RateChildMarkup(direction)}${d1MovedOutNote(вид)}${rateChild||genotypeChild?'':d1Markup(direction)}${observationFactsMarkup(direction)}${quantitiesMarkup(вид)}${scopeNoticeMarkup(direction)}${свідч('Сприятливі свідчення','positive_evidence','positive')}${свідч('Обмежувальні свідчення','negative_evidence','negative')}${свідч('Нейтральні / діагностичні свідчення','neutral_evidence','neutral')}${свідч('Що не встановлено','unknown_evidence','unknown')}${rateChild?d1RateEvidenceNote(direction):''}${genotypeChild?'':effectMarkup(вид)+scenarioMarkup(вид)}${actionMarkup(direction)}<section class="е03-opportunity"><h4>Майбутнє поліпшення й економіка</h4><p>${esc(opportunityNote)}</p>${clientApplicability||clientRisk?`<small>${esc([clientApplicability,clientRisk].filter(Boolean).join(' '))}</small>`:''}</section>${missing.length?`<details class="е03-missing"><summary>Чому частина оцінки не встановлена</summary><ul>${missing.map(item=>`<li>${esc(item)}</li>`).join('')}</ul></details>`:''}<details class="е03-provenance"><summary>Джерело та часові межі</summary><p>${esc(provenance||'Джерело й часові межі не деталізовано у клієнтській формі.')}</p></details></div>`;
  }
  function decisionDisplayAssessment(direction) {
    if(direction?.direction_key==='sowing'){const j=selectedD2DirectionProjection(direction)?.J?.class;return {state:j==='OUTSIDE'?'LIMITING':['CORE','ACCEPTABLE'].includes(j)?'NEUTRAL':'UNKNOWN',label:{CORE:'Строк у ядрі вікна',ACCEPTABLE:'Строк допустимий',OUTSIDE:'Строк поза вікном'}[j]||'Своєчасність не встановлено'};}
    if(d1RateRelease(direction))return {state:'UNKNOWN',label:hasMoneyValue(direction.component_assessments?.rate_expert_response?.recorded_rate)?'Норму записано':'Норму не записано'};
    if(direction?.direction_key==='hybrid'&&direction.component_assessments?.rate_expert_response?.owner_matrix_version)
      return {state:'UNKNOWN',label:'Оберіть складову'};
    const assessment=direction?.assessment_direction||'UNKNOWN';
    const labels={LIMITING:'Стримує результат',FAVORABLE:'Підтримує результат',NEUTRAL:'Без явного впливу',UNKNOWN:'Потрібно уточнити',DIAGNOSTIC_MATERIAL_EFFECT_NOT_ESTABLISHED:'Потрібно підтвердити вплив'};
    return {state:assessment,label:labels[assessment]||apiText(assessment)};
  }
  const moneyQuadKeys=[
    ['past','INTERNAL_FARM_EVIDENCE',d2CellNames.S_local],
    ['past','EXTERNAL_LIBRARY_EVIDENCE',d2CellNames.S_external],
    ['future','INTERNAL_FARM_EVIDENCE',d2CellNames.F_local],
    ['future','EXTERNAL_LIBRARY_EVIDENCE',d2CellNames.F_external],
  ];
  function moneyQuadReadings(direction) {
    if(direction?.direction_key==='hybrid'&&d1RateRelease(direction)) {
      const matrix=direction.component_assessments?.rate_bipolar_2x2||{};
      return moneyQuadKeys.map(([pole,origin,label])=>{
        const cell=matrix[pole]?.[origin]||{};
        const expert=direction.component_assessments?.rate_expert_response;
        const scenario=cell.owner_money_valuation;
        // Display the explicitly labelled modelled-input scenario; never write
        // it into the observed-input cell or the local-evidence reading.
        const useScenario=origin==='EXTERNAL_LIBRARY_EVIDENCE'&&cell.owner_count_is_modelled===true
          &&scenario?.modelled_input===true&&scenario?.money_is_modelled_not_proven===true
          &&scenario?.money_stream==='EXPERT_MODELLED_CONDITIONAL_GROSS'
          &&scenario?.evidence_strength==='LOW'&&!hasMoneyValue(cell.signed_uah_per_ha);
        const context=origin==='EXTERNAL_LIBRARY_EVIDENCE'
          ?cell.context_scenarios||expert?.context_scenarios?.[pole]:null;
        const rangeValuation=context?.conditional_money_valuation;
        // DEC-041: a complete supported range is an estimate, not an absent
        // central number. Never average scenarios or discard unsupported ones.
        const useRange=!hasMoneyValue(cell.signed_uah_per_ha)
          &&!hasMoneyValue(useScenario?scenario.signed_uah_per_ha:null)
          &&context?.state==='CONTEXT_COMMON_RANGE'
          &&context.all_admissible_variants_evaluated===true
          &&context.all_variants_numerically_supported===true
          &&context.evidence_strength==='LOW'
          &&rangeValuation?.money_stream==='D1_CONTEXT_RANGE_CONDITIONAL_GROSS'
          &&rangeValuation.money_is_modelled_not_proven===true
          &&rangeValuation.evidence_strength==='LOW'
          &&!rangeValuation.money_withheld_because
          &&hasMoneyValue(rangeValuation.signed_low_uah_per_ha)
          &&hasMoneyValue(rangeValuation.signed_high_uah_per_ha)
          &&Number(rangeValuation.signed_low_uah_per_ha)<=Number(rangeValuation.signed_high_uah_per_ha);
        const valuation=useRange?rangeValuation:useScenario?scenario:cell;
        const value=valuation.money_withheld_because?null:valuation.signed_uah_per_ha;
        const mass=expert?.count_input?.tsw_g;
        const modelledBasis=(useScenario||(useRange&&cell.owner_count_is_modelled===true))?`М1000 — припущення${mass?.length?' '+[...new Set(mass)].map(v=>num(v,1)).join('–')+' г':''}.`:null;
        const futureBasis=pole==='future'&&origin==='EXTERNAL_LIBRARY_EVIDENCE'
          ?cell.future_yield_baseline||expert?.future_yield_baseline:null;
        const assessment=cell.owner_expert_assessment||direction.component_assessments?.rate_expert_response?.[pole+'_assessment'];
        // Owner-approved presentation only: do not turn the absence of a
        // yield contrast into p=0 or a zero yield-effect estimate (DEC-043).
        const noPenalty=origin==='EXTERNAL_LIBRARY_EVIDENCE'
          &&!hasMoneyValue(value)&&!useRange&&!!assessment?.rule_id
          &&['NO_MISMATCH_DETECTED','NEAR_BOUNDARY_NO_NUMERIC'].includes(assessment?.state)
          &&hasMoneyValue(expert?.recorded_rate)&&Number(expert.recorded_rate)>0;
        const contextNoPenalty=origin==='EXTERNAL_LIBRARY_EVIDENCE'&&!hasMoneyValue(value)&&!useRange
          &&context?.all_admissible_variants_evaluated===true&&context?.penalty_not_accrued_in_all_variants===true;
        const practiceStatus=(noPenalty||contextNoPenalty)?'Норма висіву в допустимих межах':null;
        const scenarioStatus=context?.state==='CONTEXT_SCENARIOS_DISAGREE'?'Залежить від умов':null;
        const extension=origin==='EXTERNAL_LIBRARY_EVIDENCE'?assessment?.response_extension:null;
        const penalty=extension?.rule==='HOLD_LAST_APPROVED_KNOT'
          ?pole==='past'?'Модельний штраф за відхилення норми':'Можливе зменшення модельного штрафу':null;
        const penaltyNote=penalty&&extension.central_is_capped===false?'Діапазон М1000 частково виходить за опору. Для цієї частини діє обмежений модельний штраф.':penalty?`Останній опорний штраф${hasMoneyValue(assessment?.loss_percent?.central)?': '+num(assessment.loss_percent.central,2)+'%':''}. Експертне припущення; не виміряна втрата.`:null;
        // Клас причини приходить із бекенда (app/core/напрями/причини.py),
        // щоб порожня клітина сказала, ЩО саме сталося, а не мовчала.
        return {label,value,kind:cell.kind,headline:cell.headline,whatToDo:cell.what_to_do,noPenalty:noPenalty||contextNoPenalty,practiceStatus,scenarioStatus,rangeOnly:useRange,rangeNote:useRange?'Повний умовний діапазон за допустимих умов. Середнє не обчислюємо.':null,penalty,penaltyNote,modelledBasis,physical:cell.signed_t_ha,confidence:(useScenario||useRange||noPenalty)?'LOW':cell.evidence_strength||cell.owner_money_valuation?.evidence_strength,
          // ОПОРА МАЙБУТНЬОЇ ОЦІНКИ СТОЇТЬ БІЛЯ САМОЇ ОЦІНКИ.
          //
          // «Медіана власної історії культури» звучить як узагальнення,
          // але на цьому полі вона може спиратися на ОДИН завершений
          // сезон — і тоді дорівнює врожаю того самого року, який
          // оцінюють. Основа формально окрема, опора насправді тонка.
          // `observations` уже є в payload; показуємо його там, де
          // читач бачить число, а не лише в розборі нижче.
          опора:futureBasis?.observations===1
            ?'Основа — один завершений сезон; це слабка опора, не друге підтвердження ефекту.'
            :null,
          basis:origin==='INTERNAL_FARM_EVIDENCE'
            ?'Зіставлення записів господарства для цієї культури'
            :pole==='past'?'Записана норма проти експертного орієнтира':'Умовна зміна норми за експертною моделлю',
          reason:scenarioStatus?context.why:origin==='EXTERNAL_LIBRARY_EVIDENCE'&&!hasMoneyValue(cell.signed_t_ha)&&direction.component_assessments?.rate_expert_response?.state==='OUTSIDE_APPROVED_RESPONSE_DOMAIN'
            ?'Для такого відхилення норми модель не визначає вплив на врожай. Витрати насіння — окрема оцінка.'
            :d1CellReason(hasMoneyValue(cell.signed_t_ha)
            ?cell.money_withheld_because||cell.owner_money_valuation?.money_withheld_because||cell.why_absent
            :cell.why_absent||cell.money_withheld_because||cell.owner_money_valuation?.money_withheld_because)||'Оцінку впливу норми на врожай не встановлено.',
          low:valuation.signed_low_uah_per_ha,high:valuation.signed_high_uah_per_ha};
      });
    }
    if(direction?.direction_key==='sowing') {
      const projection=selectedD2DirectionProjection(direction)||{},cells=projection.cells||{};
      return [['S_local',d2CellNames.S_local],['S_external',d2CellNames.S_external],['F_local',d2CellNames.F_local],['F_external',d2CellNames.F_external]].map(([key,label])=>{
        const cell=cells[key]||{};
        const noPenalty=key==='S_external'&&!hasMoneyValue(cell.value_uah_per_ha)
          &&cell.approval_state==='OWNER_APPROVED_EXPERT_LOW'
          &&cell.reason==='NO_CONTRAST_NO_PENALTY'
          &&(cell.blockers||[]).every(b=>b==='NO_CONTRAST_NO_PENALTY')
          &&['CORE','ACCEPTABLE'].includes(projection.J?.class)&&projection.J?.penalty_flag==='NO'
          &&!(projection.J?.blockers||[]).length;
        const rangeOnly=!hasMoneyValue(cell.value_uah_per_ha)
          &&cell.state==='COMPUTED_INTERVAL_RANGE'&&cell.reason==='INTERVAL_RANGE_ONLY'
          &&cell.units==='UAH_PER_HA'&&cell.range_complete===true
          &&hasMoneyValue(cell.low)&&hasMoneyValue(cell.high)&&Number(cell.low)<=Number(cell.high);
        const boundaryPenalty=cell.response_extension_rule==='D2_LOW_BOUNDARY_PENALTY_V1';
        return {label,value:cell.value_uah_per_ha,kind:cell.kind,headline:cell.headline,whatToDo:cell.what_to_do,noPenalty,rangeOnly,
          penalty:boundaryPenalty?(key==='S_external'?'Модельний штраф за строк сівби':'Можлива зміна модельного штрафу'):null,
          penaltyNote:boundaryPenalty?'Понад 21 день штраф обмежено. Експертне припущення; не виміряна втрата.':null,
          rangeNote:rangeOnly?'Діапазон для записаного інтервалу сівби. Центральну дату не припускаємо.':null,
          practiceStatus:noPenalty?'Строк сівби в допустимих межах':null,
          physical:cell.value_t_ha,confidence:noPenalty?'LOW':cell.evidence_strength,
          basis:apiText(cell.baseline_in_words),
          reason:apiText(cell.reason_text)||d2Reason(cell.reason)||'Оцінку не встановлено.',
          low:cell.low,high:cell.high,conflict:cell.conflict_state};
      });
    }
    return [];
  }
  function moneyQuadMarkup(direction,compact=false) {
    const readings=moneyQuadReadings(direction);
    if(!readings.length)return '';
    return `<span class="е03-money-quad ${compact?'is-compact':''}" aria-label="Чотири окремі грошові оцінки">${readings.map(r=>{
      const value=r.noPenalty?'0 грн/га':r.rangeOnly?`${d1SignedMoney(r.low,2).replace(/ грн\/га$/,'')} … ${d1SignedMoney(r.high,2)}`:hasMoneyValue(r.value)?d1SignedMoney(r.value,2):null;
      const range=hasMoneyValue(r.low)&&hasMoneyValue(r.high)&&Number(r.low)!==Number(r.high)
        ?`${d1SignedMoney(r.low,2)} … ${d1SignedMoney(r.high,2)}`:null;
      const physical=hasMoneyValue(r.physical)?d1SignedTonnes(r.physical):null;
      const quality=value?moneyConfidenceLabel(r.confidence):physical?'гривні не оцінено':'оцінки немає';
      const note=[r.noPenalty?r.practiceStatus+'. Штраф не нараховано; вплив на врожай окремо не визначено.':value?(r.rangeOnly?r.rangeNote+' ':range?`Діапазон: ${range}. `:'')+`Впевненість: ${quality}.`:r.reason,(value||physical)?r.опора:null,value?r.modelledBasis:null,(value||physical)?null:r.whatToDo].filter(Boolean).join(' ');
      // БУЛО: усі порожні клітини писали однакове «Не оцінено», і
      // «посіяно вчасно, втрат немає» виглядало як «не змогли».
      const shown=value?value.replace(/ грн\/га$/,''):physical?physical.replace(/ т\/га$/,''):(r.headline||'Не оцінено');
      const unit=value?'грн/га':physical?'т/га':'';
      return `<span class="е03-money-quad-cell ${r.kind?'kind-'+String(r.kind).toLowerCase().replace(/_/g,'-'):''} ${moneyToneClass(r.noPenalty?0:r.rangeOnly?(Number(r.low)||Number(r.high)):value!==null?r.value:r.physical,r.confidence,r.low,r.high,r.conflict)}" title="${esc(note)}"><span>${esc(r.label)}</span><strong>${esc(shown)}${unit?`<i>${unit}</i>`:''}</strong>${compact&&value&&!r.noPenalty?'' : `<small>${esc(r.noPenalty?r.practiceStatus:value?`${quality}${range?` · ${range}`:''}`:physical?`${quality}. ${r.reason}`:r.reason)}</small>`}${value&&r.modelledBasis?`<small>${esc(r.modelledBasis)}</small>`:''}${r.опора&&(value||physical)?`<small class="е03-money-quad-basis">${esc(r.опора)}</small>`:''}</span>`;
    }).join('')}</span>`;
  }
  function supportedMoneyMarkup(direction) {
    const labels=['Результат сезону · порівняння полів','Результат сезону · експертна модель','Можлива зміна · досвід господарства','Можлива зміна · експертний сценарій'];
    const rows=moneyQuadReadings(direction).map((r,i)=>({...r,label:labels[i]}));
    return `<div class="е03-supported-money">${rows.map(r=>{
      const interval=r.rangeOnly&&hasMoneyValue(r.low)&&hasMoneyValue(r.high);
      const money=hasMoneyValue(r.value)||interval||r.noPenalty,physical=hasMoneyValue(r.physical);
      const value=r.noPenalty?'0 грн/га':interval?`${d1SignedMoney(r.low,2).replace(/ грн\/га$/,'')} … ${d1SignedMoney(r.high,2)}`:money?d1SignedMoney(r.value,2):physical?d1SignedTonnes(r.physical):r.scenarioStatus||r.headline||'Не оцінено';
      const unit=money?'грн/га':physical?'т/га':'';
      const amount=unit?value.slice(0,-unit.length).trim():value;
      const note=r.noPenalty?r.practiceStatus:money?r.rangeNote||r.penaltyNote||r.basis||'Підстава наведена в деталях':physical?r.penaltyNote||'Є оцінка урожаю; гривню не встановлено':[r.reason,r.whatToDo].filter(Boolean).join(' ');
      const range=money&&!interval&&hasMoneyValue(r.low)&&hasMoneyValue(r.high)&&Number(r.low)!==Number(r.high)?`<small>Діапазон: ${esc(d1SignedMoney(r.low,2))} … ${esc(d1SignedMoney(r.high,2))}</small>`:'';
      const basis=(money||physical)&&r.опора?`<small>${esc(r.опора)}</small>`:'';
      // Клас причини (app/core/напрями/причини.py) робить видимою різницю
      // між «втрат немає», «бракує даних», «поза моделлю» і «нема з чим
      // порівняти». Доти всі чотири випадки виглядали однаково сірими.
      return `<section class="е03-money-quad-cell ${r.kind?'kind-'+String(r.kind).toLowerCase().replace(/_/g,'-'):''} ${moneyToneClass(r.noPenalty?0:interval?(Number(r.low)||Number(r.high)):money?r.value:physical?r.physical:null,r.confidence,r.low,r.high,r.conflict)} ${money||physical?'':'is-missing'}"><span>${esc(r.label)}</span>${money||physical?`<small class="е03-money-confidence">Впевненість: ${esc(moneyConfidenceLabel(r.confidence))}</small>`:''}<strong>${esc(amount)}${unit?` <span class="е03-money-unit">${esc(unit)}</span>`:''}</strong>${(money||physical)&&r.penalty?`<b class="е03-penalty-label">${esc(r.penalty)}</b>`:''}<small>${esc(note)}</small>${money&&r.modelledBasis?`<small>${esc(r.modelledBasis)}</small>`:''}${r.noPenalty?`<small>За цією оцінкою штраф не нараховано; вплив на врожай окремо не визначено.</small>`:''}${range}${basis}</section>`;
    }).join('')}</div><small class="е03-reading-note">Оцінки мають різні підстави і не додаються. Можливість зміни не є гарантованим доходом.</small>`;
  }
  function observationPlot(points,xLabel,yLabel) {
    const valid=points.filter(p=>Number.isFinite(p.x)&&Number.isFinite(p.y));
    if(!valid.length)return '<p class="е03-chart-empty">Для графіка немає повних пар значень. Відсутні записи не замінено нулями.</p>';
    const xs=valid.map(p=>p.x),ys=valid.map(p=>p.y),minX=Math.min(...xs),maxX=Math.max(...xs),minY=Math.min(0,...ys),maxY=Math.max(1,...ys);
    const x=v=>60+(v-minX)/(maxX-minX||1)*460,y=v=>190-(v-minY)/(maxY-minY||1)*145;
    return `<svg class="е03-observation-plot" viewBox="0 0 580 260" role="img" aria-label="${esc(xLabel+'; '+yLabel)}"><path d="M60 30 V190 H535" fill="none" stroke="#b9cbbc"/>${[0,.5,1].map(t=>{const v=minY+(maxY-minY)*t;return `<path d="M60 ${y(v)} H535" stroke="#e5ede4"/><text x="52" y="${y(v)+4}" text-anchor="end">${num(v,1)}</text>`;}).join('')}${valid.map(p=>`<circle cx="${x(p.x)}" cy="${y(p.y)}" r="${p.selected?7:4.5}" fill="${p.selected?'#195f42':'#9bb5a2'}" stroke="#fff" stroke-width="1.5"><title>${esc(p.label)}</title></circle>`).join('')}<text x="60" y="211">${esc(valid.find(p=>p.x===minX)?.xText??num(minX,0))}</text><text x="520" y="211" text-anchor="end">${esc(valid.find(p=>p.x===maxX)?.xText??num(maxX,0))}</text><text x="60" y="20">${esc(yLabel)}</text><text x="290" y="245" text-anchor="middle">${esc(xLabel)}</text></svg><p class="е03-chart-caption">${valid.length} записів · темна точка — обрана подія. Наведіть на точку для значень.</p>`;
  }
  function eventHistoryYield(payload,record) {
    const seasons=(payload?.seasons||[]).filter(s=>s.crop===record.event.crop&&String(s.season)===String(record.event.harvest_season));
    // One season result cannot be assigned to several production events.
    return seasons.length===1?seasons[0].signed_yield?.actual_yield_t_ha:null;
  }
  function rateHistoryPlot(records,payload,unit) {
    const rows=records.map(r=>({year:r.event.harvest_season,rate:r.recorded_rate,yield:eventHistoryYield(payload,r),
      selected:r.event.production_event_id===selectedEventBinding(payload)?.event?.production_event_id}));
    const complete=rows.filter(r=>hasMoneyValue(r.rate)&&hasMoneyValue(r.yield));
    if(!complete.length)return '<p class="е03-chart-empty">Немає завершеної події з одночасно записаною нормою та врожайністю. Пропуски не перетворено на нулі.</p>';
    const maxRate=Math.max(...complete.map(r=>Number(r.rate)),1),maxYield=Math.max(...complete.map(r=>Number(r.yield)),1);
    const x=i=>70+i*440/Math.max(complete.length,1)+220/Math.max(complete.length,1);
    const top=25,bottom=185;
    const dots=complete.map((r,i)=>[x(i),bottom-Number(r.yield)/maxYield*(bottom-top)]);
    const bars=complete.map((r,i)=>`<rect x="${x(i)-Math.min(23,180/complete.length)}" y="${bottom-Number(r.rate)/maxRate*(bottom-top)}" width="${Math.min(46,360/complete.length)}" height="${Number(r.rate)/maxRate*(bottom-top)}" rx="3" fill="${r.selected?'#286b4a':'#9ac3a5'}"><title>${esc(r.year)}: ${num(r.rate,2)} ${esc(unit)}; ${num(r.yield,2)} т/га</title></rect><circle cx="${dots[i][0]}" cy="${dots[i][1]}" r="5" fill="#c67637"><title>${num(r.yield,2)} т/га</title></circle><text x="${x(i)}" y="205" text-anchor="middle">${esc(r.year)}</text>`).join('');
    const line=complete.length>1?`<path d="${dots.map((d,i)=>`${i?'L':'M'}${d[0]} ${d[1]}`).join(' ')}" fill="none" stroke="#c67637" stroke-width="2"/>`:'';
    return `<div class="е03-chart-legend"><span><i class="rate"></i>Норма, ${esc(unit)}</span><span><i class="yield"></i>Урожайність, т/га</span></div><svg class="е03-rate-history-plot" viewBox="0 0 580 230" role="img" aria-label="Записана норма і фактична урожайність за завершеними подіями"><path d="M50 25 V185 H535 M535 25 V185" fill="none" stroke="#b9cbbc"/>${[0,.5,1].map(t=>`<text x="45" y="${bottom-t*(bottom-top)+4}" text-anchor="end">${num(maxRate*t,1)}</text><text x="540" y="${bottom-t*(bottom-top)+4}">${num(maxYield*t,1)}</text>`).join('')}${line}${bars}</svg><p class="е03-chart-caption">Стовпчики — записана норма; помаранчева лінія — урожайність сезону. ${complete.length} повних пар із ${records.length} подій. Збіг не доводить вплив норми.</p>`;
  }
  // КАТЕГОРІЯ СТРОКУ ПОКАЗУЄТЬСЯ ОДНОЗНАЧНО — І РІВНО ТА, ЯКУ ДАЄ API.
  //
  // Раніше тут стояли чотири рівні кольорові зони «Рання · Допустима ·
  // Ядро · Пізня», а позначка ставилась лише для CORE і ACCEPTABLE. Для
  // класу OUTSIDE не підсвічувалось нічого: читач бачив чотири смужки й
  // не міг сказати, куди віднесено його подію. Гірше — «Рання» і
  // «Пізня» натякали на сторону відхилення, якої перевірений API не
  // дає: він повертає загальний `OUTSIDE` без ранньої чи пізньої
  // позиції, а його пояснення свідомо не несе ні цифри, ні назви місяця
  // (`composed_text_carries_no_digit_and_no_month_name`).
  //
  // Тому показуємо саме ті категорії, які API вміє назвати, активну
  // позначаємо прямо, а рівних відрізків «як календарних періодів»
  // більше немає: ширина нічого не означає, і сторона не домальовується.
  function assessedSowingWindow(projection) {
    const j=projection?.J||{},keys=['assessed_acceptable_from','assessed_core_from','assessed_core_to','assessed_acceptable_to'];
    const dates=keys.map(k=>j[k]),actual=projection?.sowing_date?.factual_single_day;
    if(!['PRIOR_WEATHER_SELECTED_HORIZON','PRIOR_WEATHER_AND_SOY_CALENDAR_CEILING'].includes(j.assessed_window_basis)||!actual
      ||dates.some(d=>typeof d!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(d)||d.slice(0,4)!==actual.slice(0,4))
      ||dates.some((d,i)=>i&&d<dates[i-1]))return null;
    if(j.assessed_window_basis==='PRIOR_WEATHER_AND_SOY_CALENDAR_CEILING'
      &&(projection?.context?.crop!=='Соя'||j.calendar_ceiling_rule!=='D2_SOY_CALENDAR_CEILING_V1'||dates[3].slice(5)!=='05-10'))return null;
    return {dates,actual,basis:j.assessed_window_basis};
  }
  function sowingCalendarBrief(projection) {
    const w=assessedSowingWindow(projection);
    if(!w)return projection?.context?.crop==='Соя'&&projection?.J?.calendar_ceiling_rule==='D2_SOY_CALENDAR_CEILING_V1'
      ?'<p class="е03-calendar-reference">Після 10.05 строк сої пізній незалежно від погоди. Повного погодного вікна до цієї межі для обраної події не встановлено.</p>':'';
    const fmt=d=>d.slice(8,10)+'.'+d.slice(5,7);
    const ceiling=w.basis==='PRIOR_WEATHER_AND_SOY_CALENDAR_CEILING'?'<br><small>Для сої допустимий діапазон обмежено 10.05 незалежно від погоди.</small>':'';
    return `<p class="е03-calendar-reference"><b>Ядро вікна: ${fmt(w.dates[1])}–${fmt(w.dates[2])}</b><br>Допустимий діапазон: ${fmt(w.dates[0])}–${fmt(w.dates[3])}${ceiling}<br><small>Орієнтир для сівби ${w.actual.slice(0,4)} року · LOW</small></p>`;
  }
  function sowingWindowMarkup(row,projection) {
    const actual=row?.factual_date||null,J=projection?.J||{},kind=J.class||'UNKNOWN';
    const label={CORE:'У ядрі вікна',ACCEPTABLE:'У допустимій зоні',OUTSIDE:'Поза допустимою зоною'}[kind]||'Не оцінено';
    const w=assessedSowingWindow(projection);
    if(!w)return `<section class="е03-analysis-card е03-sowing-window"><h4>Строк фактичної сівби</h4><strong>${esc(label)}</strong><p>Записана дата: ${esc(actual||'однозначної дати немає')}</p>${sowingCalendarBrief(projection)}<small>Повного погодного вікна для цієї події не встановлено, тому відхилення в днях не показуємо.</small></section>`;
    const day=d=>Date.parse(d+'T00:00:00Z')/86400000;
    const ds=w.dates.map(day),a=day(w.actual),min=Math.min(a,ds[0])-4,max=Math.max(a,ds[3])+4;
    const x=v=>45+(v-min)/(max-min)*510,fmt=d=>d.slice(8,10)+'.'+d.slice(5,7);
    const delta=a<ds[0]?ds[0]-a:a>ds[3]?a-ds[3]:0;
    const position=delta?`${delta} дн. ${a<ds[0]?'раніше початку':'після завершення'} допустимого діапазону`:'Фактична дата в допустимому діапазоні';
    return `<section class="е03-analysis-card е03-sowing-window"><div class="е03-section-title"><h4>Дата сівби та календарний орієнтир</h4><strong>${esc(label)}</strong></div>${sowingCalendarBrief(projection)}<svg viewBox="0 0 600 150" role="img" aria-label="Фактична сівба ${esc(w.actual)}, ядро ${esc(w.dates[1])} — ${esc(w.dates[2])}, допустимо ${esc(w.dates[0])} — ${esc(w.dates[3])}"><path d="M45 70 H555" stroke="#e0e7dc" stroke-width="16"/><path d="M${x(ds[0])} 70 H${x(ds[3])}" stroke="#bad8ab" stroke-width="20"/><path d="M${x(ds[1])} 70 H${x(ds[2])}" stroke="#43875c" stroke-width="20"/><circle cx="${x(a)}" cy="70" r="7" fill="#b16d27" stroke="white" stroke-width="2"/><text x="${Math.max(85,Math.min(510,x(a)))}" y="35" text-anchor="middle">${fmt(w.actual)} · фактична сівба</text>${w.dates.map((d,i)=>`<text x="${x(ds[i])}" y="${i===0||i===3?102:127}" text-anchor="middle">${fmt(d)}</text>`).join('')}</svg><p>${esc(position)}</p><small>Світла смуга — допустимий діапазон; темна — ядро. Межі з моделі для обраної події за попередніми погодними роками. Це ретроспективний орієнтир, а не рекомендація для майбутнього сезону.</small></section>`;
  }

  function ratePositionMarkup(direction) {
    const r=direction.component_assessments?.rate_expert_response||{}, input=r.count_input||{};
    const values=(input.values||[]).filter(hasMoneyValue).map(Number);
    const lo=r.condition_reference_low, hi=r.condition_reference_high;
    if(!hasMoneyValue(lo)||!hasMoneyValue(hi)||!values.length)return `<section class="е03-analysis-card"><h4>Записана норма та підстава порівняння</h4><p>${esc(rateReferenceBrief(r))}</p><small>Для числової шкали потрібні норма в насінинах і визначений експертний орієнтир. Запис у журналі та історія поля залишаються доступними.</small></section>`;
    const actualLow=Math.min(...values),actualHigh=Math.max(...values),max=Math.max(hi,actualHigh)*1.12;
    const x=v=>65+Number(v)/max*480, fmt=v=>num(Number(v)/1000000,3);
    const modelled=input.modelled===true;
    return `<section class="е03-analysis-card е03-rate-position"><h4>Де записана норма відносно експертного орієнтира</h4><svg viewBox="0 0 600 155" role="img" aria-label="Записана норма ${esc(fmt(actualLow))}–${esc(fmt(actualHigh))} млн насінин на гектар; експертний орієнтир ${esc(fmt(lo))}–${esc(fmt(hi))}"><path d="M65 93 H545" stroke="#dce7d9" stroke-width="16" stroke-linecap="round"/><path d="M${x(lo)} 93 H${x(hi)}" stroke="#9dca9e" stroke-width="18"/><path d="M${x(actualLow)} 93 H${x(actualHigh)}" stroke="#b57c28" stroke-width="6"/><circle cx="${x(actualLow)}" cy="93" r="7" fill="#a86c21"/><text x="${x(lo)}" y="126" text-anchor="middle">${fmt(lo)}</text><text x="${x(hi)}" y="126" text-anchor="middle">${fmt(hi)}</text><text x="65" y="27">Млн фізично висіяних насінин/га</text><text x="${Math.min(480,Math.max(125,x(actualLow)))}" y="60" text-anchor="middle">${actualLow===actualHigh?fmt(actualLow):fmt(actualLow)+'–'+fmt(actualHigh)} · ${modelled?'перерахунок':'запис'}</text></svg><p>${esc(rateReferenceBrief(r))}</p><small>${modelled?`Перерахунок із ${esc(d1RateNumber(r.recorded_rate,r.recorded_rate_basis))} за припущенням М1000: ${esc((input.tsw_g||[]).filter((v,i,a)=>a.indexOf(v)===i).join('–'))} г. Це не вимір кількості насіння.`:'Кількість насіння взята з записаної практики.'} Зелена смуга — експертний орієнтир, не призначення норми.</small>${r.state==='OUTSIDE_APPROVED_RESPONSE_DOMAIN'?'<p class="е03-evidence-note">Вплив на врожай за такого відхилення модель не визначає. Графік показує норму, а не прогноз втрати.</p>':''}</section>`;
  }
  function practiceHistoryMarkup(history,event) {
    const rows=history?.rows||[];
    if(!rows.length)return '<p>Для цієї культури історію операцій не знайдено.</p>';
    const val=(v,u='')=>hasMoneyValue(v)?num(v,1)+u:'—';
    return `<p>Та сама культура на цьому полі. Живлення та обробіток допомагають побачити, що ще відрізнялося між сезонами.</p><div class="е03-table-scroll"><table class="е03-observation-table е03-practice-table"><thead><tr><th>Урожай</th><th>Сівба</th><th>Норма</th><th>Урожайність</th><th>N / P₂O₅ / K₂O, кг/га</th><th>S, кг/га</th><th>Обробіток</th></tr></thead><tbody>${rows.map(r=>`<tr ${r.event_id===event?'class="is-selected"':''}><td><b>${esc(r.harvest_season)}</b></td><td>${esc(r.date||'—')}</td><td>${esc(val(r.rate)+(r.rate_unit?' '+r.rate_unit:''))}</td><td>${esc(val(r.yield_t_ha,' т/га'))}</td><td>${[r.nitrogen_kg_ha,r.phosphorus_kg_ha,r.potassium_kg_ha].map(v=>esc(val(v))).join(' / ')}</td><td>${esc(val(r.sulfur_kg_ha))}</td><td>${esc((r.tillage||[]).join(' → ')||'—')}</td></tr>`).join('')}</tbody></table></div><small>«—» означає відсутній або неоднозначний запис. Різниця врожайності між роками не приписується лише нормі чи строку сівби.</small>`;
  }
  function comparisonBasisMarkup(direction) {
    const sowing=direction.direction_key==='sowing', rows=moneyQuadReadings(direction);
    const projection=sowing?selectedD2DirectionProjection(direction):null;
    const local=projection?.cells?.S_local;
    const count=hasMoneyValue(local?.candidate_events)?`${local.candidate_events} подій · ${local.independent_fields} полів у початковому відборі`:'За записами господарства';
    return `<section class="е03-analysis-card е03-comparison-basis"><h4>На чому ґрунтується оцінка впливу</h4><div class="е03-analysis-grid"><div><b>${esc(count)}</b><p>${esc((hasMoneyValue(rows[0]?.value)||hasMoneyValue(rows[0]?.physical))?rows[0].basis:rows[0]?.reason||'Результат локального порівняння наведено праворуч.')}</p><small>Точки на графіку нижче — огляд записів. До розрахунку впливу допускаються лише ті порівняння, які відповідають вимогам методу.</small></div><div><b>${sowing?'Оцінка строку за моделлю':'Оцінка норми за моделлю'}</b><p>${esc(sowing?projection?.J?.explanation:rateReferenceBrief(direction.component_assessments?.rate_expert_response))}</p><small>${esc((hasMoneyValue(rows[1]?.value)||hasMoneyValue(rows[1]?.physical))?'Числову оцінку та її впевненість наведено праворуч.':rows[1]?.reason||'Числову оцінку та її впевненість наведено праворуч.')}</small></div></div></section>`;
  }

  // ── ІСТОРИЧНА ДОВІДКА ПО НАПРЯМУ ──────────────────────────────────────
  //
  // Сітка 2×2 каже, скільки коштувало. Вона не каже, ЧОМУ саме стільки і
  // що з цим робити. Нижня половина екрана відповідає на це шістьма
  // блоками з одним хребтом для кожної пелюстки:
  //
  //   1 · що зробили насправді      4 · як це йшло роками на цьому полі
  //   2 · проти чого це міряють     5 · як це роблять інші поля
  //   3 · що визначає орієнтир      6 · що ще змінювалось / погода
  //
  // ЖОДНЕ ЧИСЛО ТУТ НЕ РАХУЄТЬСЯ НАНОВО. Усе вже лежить у відповіді
  // сервера: записана практика, погоджена смуга матриці з її джерелом,
  // межі вікна сівби, урожайність сезонів і припущення, на яких
  // тримається перерахунок. Де числа немає — стоїть прочерк і сказано,
  // чого бракує.
  function млнНасінин(v) { return num(Number(v)/1e6,2); }
  function датаUA(v) {
    if(!v)return null;
    const m=String(v).match(/^(\d{4})-(\d{2})-(\d{2})/);
    if(!m)return String(v);
    const міс=['січ','лют','бер','кві','тра','чер','лип','сер','вер','жов','лис','гру'];
    return `${Number(m[3])} ${міс[Number(m[2])-1]}`;
  }
  function деньРоку(v) {
    const d=new Date(String(v));
    return isNaN(d)?null:Math.round(d.getTime()/86400000);
  }
  function фактабо(v,немає) { return v===null||v===undefined||v===''?(немає||'—'):v; }

  // ── D1 · 1 · що насправді посіяно ────────────────────────────────────
  // Кілограми стають насінинами через масу 1000. Якщо її не виміряно,
  // умовною стає вся кількість — і мовчати про це не можна, бо саме тут
  // число може поїхати в півтора раза.
  function d1SeedChainMarkup(direction) {
    const c=direction.component_assessments?.rate_expert_response?.count_input;
    if(!c)return '<section class="е03-analysis-card"><h4>Що насправді посіяно</h4><p class="е03-factor-empty">Норму висіву для цієї події не записано — перерахунок у насінини неможливий.</p></section>';
    const tsw=[...new Set((c.tsw_g||[]).filter(v=>Number.isFinite(Number(v))).map(Number))];
    const seeds=(c.values||[]).filter(v=>Number.isFinite(Number(v))).map(Number);
    const mid=seeds.length?seeds[Math.floor(seeds.length/2)]:null;
    const кроки=[
      {s:'Записано в журналі',v:hasMoneyValue(c.recorded_value)?`${num(c.recorded_value,1)}${c.recorded_unit_class==='KG_PER_HA'?' кг/га':''}`:'—',k:'факт'},
      {s:'Маса 1000 насінин',v:tsw.length?`${tsw.map(v=>num(v,1)).join('–')} г`:'—',k:c.modelled?'припущення':'факт'},
      {s:'Насінин на гектар',v:Number.isFinite(mid)?`${млнНасінин(mid)} млн`:'—',k:c.modelled?'похідне від припущення':'похідне'}
    ];
    return `<section class="е03-analysis-card е03-chain-card"><h4>Що насправді посіяно</h4><div class="е03-chain">${кроки.map(к=>`<div><span>${esc(к.s)}</span><strong>${esc(к.v)}</strong><small class="${к.k==='факт'?'ok':'assumed'}">${esc(к.k)}</small></div>`).join('<i class="arrow">→</i>')}</div><small>${c.modelled?'Масу 1000 насінин на цьому полі не виміряно — вона взята з припущення, і разом із нею умовною стає вся кількість насінин.':'Кількість насінин похідна від записаних величин.'}${c.mass_purity_assumption?' '+esc(c.mass_purity_assumption)+'.':''}${c.germination_is_not_used?' Схожість у перерахунок не входить.':''}</small>${c.tsw_source?`<small class="е03-band-src">${esc(c.tsw_source)}</small>`:''}</section>`;
  }

  // ── D1 · 2 · факт проти орієнтиру ────────────────────────────────────
  // Смуг може бути кілька: коли ознака поля не встановлена, матриця дає
  // свій діапазон на кожну допустиму умову. Вони стоять поруч і НЕ
  // усереднюються — середнє між двома різними агрономічними станами не
  // означає нічого.
  function d1BandMarkup(direction) {
    const e=direction.component_assessments?.rate_expert_response;
    if(!e)return '';
    const seeds=(e.count_input?.values||[]).filter(v=>Number.isFinite(Number(v))).map(Number);
    const actual=seeds.length?seeds[Math.floor(seeds.length/2)]:null;
    const variants=[];
    for(const horizon of ['past','future']){
      const список=(e.context_scenarios&&e.context_scenarios[horizon]&&e.context_scenarios[horizon].scenarios)||[];
      for(const sc of список){
        const a=sc.assessment||{};
        if(!Number.isFinite(Number(a.reference_low))||!Number.isFinite(Number(a.reference_high)))continue;
        if(variants.some(v=>v.rule===a.rule_id))continue;
        variants.push({rule:a.rule_id,low:Number(a.reference_low),high:Number(a.reference_high),
          side:a.side,deviation:a.deviation_fraction,note:Object.values(sc.assumptions||{}).join(', '),
          url:a.reference_url,limits:a.reference_limitations});
      }
    }
    if(!variants.length&&Number.isFinite(Number(e.condition_reference_low))&&Number.isFinite(Number(e.condition_reference_high)))
      variants.push({rule:e.matrix_context&&e.matrix_context.past_rule_id,low:Number(e.condition_reference_low),high:Number(e.condition_reference_high),note:''});
    if(!variants.length||!Number.isFinite(actual))
      return '<section class="е03-analysis-card"><h4>Факт проти орієнтиру</h4><p class="е03-factor-empty">Погодженої смуги для записаних умов цього поля немає — порівнювати нема з чим. Число не вигадуємо.</p></section>';
    const lo=Math.min(actual,...variants.map(v=>v.low))*0.92;
    const hi=Math.max(actual,...variants.map(v=>v.high))*1.08;
    const x=v=>((v-lo)/(hi-lo))*100;
    const rows=variants.map(v=>{
      const над=Number.isFinite(Number(v.deviation))&&v.side
        ?`<b class="${v.side==='HIGH'?'over':'under'}">${v.side==='HIGH'?'вище на':'нижче на'} ${num(Number(v.deviation)*100,1)} %</b>`
        :'<b class="inside">у смузі</b>';
      return `<div class="е03-band-row"><span>${esc(v.note||v.rule||'орієнтир')}</span><div class="е03-band-track"><i class="band" style="left:${x(v.low)}%;width:${Math.max(x(v.high)-x(v.low),1)}%"></i><i class="mark" style="left:${x(actual)}%"></i></div><small>${млнНасінин(v.low)} – ${млнНасінин(v.high)} млн</small>${над}</div>`;
    }).join('');
    const src=variants.find(v=>v.url)||{};
    return `<section class="е03-analysis-card е03-band-card"><h4>Факт проти орієнтиру</h4><p class="е03-band-lead">Посіяно <b>${esc(d1RateNumber(e.recorded_rate,e.recorded_rate_basis))}</b> — це <b>${млнНасінин(actual)} млн насінин/га</b>. Риска на шкалі — ваше поле.</p>${rows}<small class="е03-band-note">${variants.length>1?'Ознаку поля не встановлено, тому смугу показано для кожної допустимої умови окремо. Їх не усереднюють.':'Погоджена смуга для записаних умов цього поля.'}${src.limits?' '+esc(src.limits):''}</small>${src.url?`<small class="е03-band-src">Джерело: ${esc(src.url)}</small>`:''}</section>`;
  }

  // ── D1 · 3 · що визначає цю смугу ────────────────────────────────────
  // Норма не береться з повітря: матриця обирає колонку за строком
  // сівби, групою поля, типом насіння, міжряддям, водним режимом і
  // стартовими умовами. Тут видно, що з цього відомо, а що ні — і через
  // що саме смуга роздвоюється.
  function d1AxesMarkup(direction) {
    const e=direction.component_assessments?.rate_expert_response;
    const mc=e&&e.matrix_context;
    if(!mc)return '';
    const past=(e.context_scenarios&&e.context_scenarios.past)||{};
    const axes=((past.scenarios||[])[0]||{}).axes||{};
    const domains=past.scenario_domains||{};
    const підписи={field_group:'Група поля',sowing_stage:'Строк сівби',genotype_subtype:'Тип насіння',
      row_spacing_cm:'Міжряддя, см',rainfed:'Богарний режим',weather_or_emergence_context:'Стартові умови'};
    const показ=(k,v)=>{
      if(domains[k])return {v:(domains[k]||[]).join(' або '),k:'не встановлено'};
      if(v===null||v===undefined)return {v:'—',k:'не встановлено'};
      if(typeof v==='boolean')return {v:v?'так':'ні',k:'відомо'};
      return {v:String(v),k:'відомо'};
    };
    const рядки=Object.keys(підписи).map(k=>{
      const r=показ(k,axes[k]);
      return `<div class="е03-axis ${r.k==='відомо'?'ok':'gap'}"><span>${esc(підписи[k])}</span><strong>${esc(r.v)}</strong><small>${esc(r.k)}</small></div>`;
    }).join('');
    const g=mc.field_grouping||{};
    const хімія=(g.chemistry||[]).filter(x=>x&&x.element).map(x=>`${esc(x.element)} ${hasMoneyValue(x.value)?num(x.value,1):'—'}${hasMoneyValue(x.threshold)?` при порозі ${num(x.threshold,1)}`:''} → ${hasMoneyValue(x.points)?(Number(x.points)>0?'+':'')+num(x.points,0):'0'} бал.`).join(' · ');
    const чому=g.group?`Група поля визначена: <b>${esc(g.group)}</b>.`
      :(g.possible_groups||[]).length?`Групу поля однозначно не визначено: допустимі <b>${esc((g.possible_groups||[]).join(' і '))}</b>.`:'';
    const основа=[g.base_group?`базова група за ємністю обміну — ${esc(g.base_group)}`:null,
      hasMoneyValue(g.cec)?`ЄКО ${num(g.cec,1)}${g.cec_source==='FIELD_LAB'?' (лабораторія поля)':' (модель)'}`:null].filter(Boolean).join(', ');
    return `<section class="е03-analysis-card е03-axes-card"><h4>Що визначає цю смугу</h4><p>Матриця обирає колонку за цими ознаками. Кожна невстановлена ознака роздвоює відповідь.</p><div class="е03-axes">${рядки}</div>${чому?`<small class="е03-axes-why">${чому}${основа?` Підстава: ${esc(основа)}.`:''}${хімія?` Поправки: ${хімія}`:''}${g.why?` ${esc(g.why)}.`:''}</small>`:''}</section>`;
  }

  // ── D2 · 1 · коли посіяли ────────────────────────────────────────────
  function d2FactMarkup(direction,projection) {
    const sd=(projection&&projection.sowing_date)||{};
    const j=(projection&&projection.J)||{};
    const дата=sd.factual_single_day||(sd.factual_interval?`${sd.factual_interval.from} — ${sd.factual_interval.to}`:null);
    const клас={CORE:'ядро вікна',ACCEPTABLE:'допустимо',OUTSIDE:'поза вікном'}[j.class]||'не оцінено';
    const джерело={RECORDED_IN_SOURCE_TABLE:'запис у таблиці господарства'}[sd.date_provenance_class]||sd.date_provenance_class||'джерело не вказано';
    return `<section class="е03-analysis-card е03-chain-card"><h4>Коли посіяли</h4><div class="е03-chain"><div><span>Фактична дата</span><strong>${esc(дата?датаUA(дата)+' '+String(дата).slice(0,4):'—')}</strong><small class="${дата?'ok':'assumed'}">${esc(дата?'факт':'не записано')}</small></div><i class="arrow">→</i><div><span>Куди це потрапило</span><strong>${esc(клас)}</strong><small class="${j.class==='CORE'?'ok':'assumed'}">${esc(j.penalty_flag==='NO'?'штраф не нараховано':'штраф можливий')}</small></div></div><small>${esc(j.explanation||'Своєчасність не встановлено.')} Джерело дати: ${esc(джерело)}.</small></section>`;
  }

  // ── D2 · 2 · факт проти агрономічного вікна ──────────────────────────
  // Чотири межі вікна й фактична дата на одній шкалі. Днів відхилення не
  // показуємо: метод їх не встановлює, і домальовувати їх не можна.
  function d2WindowMarkup(projection,row) {
    const j=(projection&&projection.J)||{};
    const sd=(projection&&projection.sowing_date)||{};
    const точки={a0:деньРоку(j.assessed_acceptable_from),c0:деньРоку(j.assessed_core_from),
      c1:деньРоку(j.assessed_core_to),a1:деньРоку(j.assessed_acceptable_to),
      факт:деньРоку(sd.factual_single_day)};
    if(!Number.isFinite(точки.a0)||!Number.isFinite(точки.a1))
      return `<section class="е03-analysis-card"><h4>Факт проти агрономічного вікна</h4><p class="е03-factor-empty">Межі погодженого вікна для цієї культури й сезону не встановлені. ${esc((j.why_not_established||[]).join(' · ')||'Причину не названо.')}</p></section>`;
    const lo=Math.min(точки.a0,Number.isFinite(точки.факт)?точки.факт:точки.a0)-3;
    const hi=Math.max(точки.a1,Number.isFinite(точки.факт)?точки.факт:точки.a1)+3;
    const x=v=>((v-lo)/(hi-lo))*100;
    const ядро=Number.isFinite(точки.c0)&&Number.isFinite(точки.c1);
    return `<section class="е03-analysis-card е03-band-card"><h4>Факт проти агрономічного вікна</h4><p class="е03-band-lead">Шкала показує, куди ваша дата потрапила всередині погодженого вікна. Точні межі — під шкалою.</p><div class="е03-band-row"><span>вікно сівби</span><div class="е03-band-track"><i class="band soft" style="left:${x(точки.a0)}%;width:${Math.max(x(точки.a1)-x(точки.a0),1)}%"></i>${ядро?`<i class="band" style="left:${x(точки.c0)}%;width:${Math.max(x(точки.c1)-x(точки.c0),1)}%"></i>`:''}${Number.isFinite(точки.факт)?`<i class="mark" style="left:${x(точки.факт)}%"></i>`:''}</div><small>${esc(датаUA(j.assessed_acceptable_from))} – ${esc(датаUA(j.assessed_acceptable_to))}</small><b class="${j.class==='CORE'?'inside':j.class==='ACCEPTABLE'?'under':'over'}">${esc({CORE:'у ядрі',ACCEPTABLE:'допустимо',OUTSIDE:'поза вікном'}[j.class]||'не оцінено')}</b></div><small class="е03-band-note">Темна смуга — ядро, світла — допустимий край, риска — ваша дата. Відхилення в днях не показуємо: метод його не встановлює.</small>${sowingWindowMarkup(row,projection)}</section>`;
  }

  // ── D2 · 3 · що визначає це вікно ────────────────────────────────────
  function d2WindowBasisMarkup(projection) {
    const j=(projection&&projection.J)||{};
    const основи={PRIOR_WEATHER_SELECTED_HORIZON:'попередні роки погоди на обраному горизонті',
      OWNER_APPROVED_COMPOSITION:'погоджена композиція профілю'};
    const стани={CLIMATE_CONDITIONAL:'кліматично умовний',UNSTABLE_LOW:'нестійкий, низька впевненість',
      BOUNDARIES_ESTABLISHED:'межі встановлені'};
    const рядки=[
      {s:'Профіль вікна',v:j.window_profile_id,k:j.window_profile_id?'відомо':'не встановлено'},
      {s:'На чому стоять межі',v:основи[j.assessed_window_basis]||j.assessed_window_basis,k:j.assessed_window_basis?'відомо':'не встановлено'},
      {s:'Років погоди в основі',v:hasMoneyValue(j.admissible_weather_years)?num(j.admissible_weather_years,0):null,k:hasMoneyValue(j.admissible_weather_years)?'відомо':'не встановлено'},
      {s:'Погодний контекст',v:стани[j.weather_context_state]||j.weather_context_state,k:j.weather_context_state?'відомо':'не встановлено'},
      {s:'Робочий горизонт',v:стани[j.working_horizon_state]||j.working_horizon_state,k:j.working_horizon_state?'відомо':'не встановлено'},
      {s:'Стан меж',v:стани[j.boundaries_state]||j.boundaries_state,k:j.boundaries_state?'відомо':'не встановлено'}
    ].map(r=>`<div class="е03-axis ${r.k==='відомо'?'ok':'gap'}"><span>${esc(r.s)}</span><strong>${esc(фактабо(r.v))}</strong><small>${esc(r.k)}</small></div>`).join('');
    const бракує=(j.missing_profile_parameters||[]).length?` Бракує параметрів профілю: ${esc((j.missing_profile_parameters||[]).join(', '))}.`:'';
    return `<section class="е03-analysis-card е03-axes-card"><h4>Що визначає це вікно</h4><p>Вікно не константа календаря: воно зібране з профілю культури й погоди попередніх років.</p><div class="е03-axes">${рядки}</div><small class="е03-axes-why">Нестійкий робочий горизонт означає, що межі можуть зсунутись, коли додасться погода.${бракує}</small></section>`;
  }

  // ── Довідка цілком ───────────────────────────────────────────────────
  function historicalBriefMarkup(direction,payload,season) {
    const sowing=direction.direction_key==='sowing';
    const history=(payload.historical_portrait&&payload.historical_portrait.events)||[];
    const selected=selectedEventBinding(payload)?.event?.production_event_id;
    const row=history.find(r=>r.event&&r.event.production_event_id===selected);
    const unit=row&&row.recorded_rate_unit;
    const records=history.filter(r=>r.event&&r.event.crop===season.crop&&(sowing||r.recorded_rate_unit===unit))
      .sort((a,b)=>Number(a.event.harvest_season)-Number(b.event.harvest_season));
    const projection=sowing?selectedD2DirectionProjection(direction):null;
    const рік=`<section class="е03-analysis-card"><h4>Як це йшло роками на цьому полі</h4><p>${esc(season.crop)} · ${records.length} завершених подій</p>${sowing?`<div class="е03-date-history">${records.map(r=>`<div class="${r.event.production_event_id===selected?'selected':''}"><b>${esc(r.event.harvest_season)}</b><span>${esc(r.factual_date?датаUA(r.factual_date):'Дату не записано')}</span><small>${esc({CORE:'У ядрі',ACCEPTABLE:'Допустимо',OUTSIDE:'Поза вікном'}[r.j_class]||'Не оцінено')} · ${hasMoneyValue(eventHistoryYield(payload,r))?num(eventHistoryYield(payload,r),2)+' т/га':'урожайність не записана'}</small></div>`).join('')||'<p class="е03-factor-empty">Завершених подій цієї культури на полі немає.</p>'}</div>`:rateHistoryPlot(records,payload,unit||'норма')}</section>`;
    const інші=`<section class="е03-analysis-card"><h4>Як це роблять інші поля господарства</h4><div data-event-analysis="${sowing?'date':'rate'}"><p>Завантажуємо порівняння…</p></div></section>`;
    const останній=sowing
      ?`<section class="е03-analysis-card"><h4>Погода навколо сівби</h4><div data-event-analysis="weather"><p>Завантажуємо добовий ряд…</p></div></section>`
      :`<section class="е03-analysis-card"><h4>Що ще змінювалось у ті роки</h4><div data-event-analysis="practice"><p>Завантажуємо історію операцій…</p></div></section>`;
    const блоки=sowing
      ?[d2FactMarkup(direction,projection),d2WindowMarkup(projection,row),d2WindowBasisMarkup(projection),рік,інші,останній]
      :[d1SeedChainMarkup(direction),d1BandMarkup(direction),d1AxesMarkup(direction),рік,інші,останній];
    const поле=(payload.field_identity&&(payload.field_identity.field_number||payload.field_identity.name))||payload.canonical_field_id||'';
    return `<div class="е03-historical-brief"><div class="е03-brief-head"><h3>Історична довідка · ${esc(sowing?'сівба та строки':'норма висіву')}</h3><p>Поле ${esc(поле)} · ${esc(season.crop)}, урожай ${esc(season.season)}. Що зробили, проти чого це міряють, що визначає орієнтир, як це йшло роками, як роблять інші й що ще впливало.</p></div><div class="е03-brief-grid">${блоки.filter(Boolean).join('')}</div></div>`;
  }

  function eventEvidenceMarkupV2(direction,payload,season) {
    const sowing=direction.direction_key==='sowing',history=payload.historical_portrait?.events||[];
    const selected=selectedEventBinding(payload)?.event?.production_event_id;
    const row=history.find(r=>r.event?.production_event_id===selected);
    const unit=row?.recorded_rate_unit;
    const records=history.filter(r=>r.event?.crop===season.crop&&(sowing||r.recorded_rate_unit===unit))
      .sort((a,b)=>Number(a.event.harvest_season)-Number(b.event.harvest_season));
    const yieldValue=season.signed_yield?.actual_yield_t_ha;
    const d2=sowing?selectedD2DirectionProjection(direction):null;
    const factDate=row?.factual_date||(row?.factual_interval?`${row.factual_interval.from} — ${row.factual_interval.to}`:'Дата не визначена');
    const rateValue=direction.component_assessments?.rate_expert_response;
    const facts=`<div class="е03-event-facts"><section><span>Фактична врожайність</span><strong>${hasMoneyValue(yieldValue)?num(yieldValue,2)+' т/га':'Не записана'}</strong><small>${esc(season.crop)} · урожай ${esc(season.season)}</small></section><section><span>${sowing?'Фактична сівба':'Записана норма'}</span><strong>${esc(sowing?factDate:d1RateNumber(rateValue?.recorded_rate,rateValue?.recorded_rate_basis))}</strong><small>${sowing?'Дата з журналу':esc(unit||'Одиницю не підтверджено')}</small></section><section><span>${sowing?'Відповідність строку':'Статус оцінки'}</span><strong>${sowing?esc({CORE:'У ядрі',ACCEPTABLE:'Допустимо',OUTSIDE:'Поза вікном'}[d2?.J?.class]||'Не оцінено'):'Норма → урожай'}</strong><small>Висновок тільки для обраної події</small></section></div>`;
    const historyRows=records.map(r=>`<tr><td>${esc(r.event.harvest_season)}</td><td>${esc(sowing?r.factual_date||'—':hasMoneyValue(r.recorded_rate)?num(r.recorded_rate,2)+' '+(r.recorded_rate_unit||''):'—')}</td>${sowing?`<td>${esc({CORE:'У ядрі',ACCEPTABLE:'Допустимо',OUTSIDE:'Поза вікном'}[r.j_class]||'Не оцінено')}</td>`:''}<td>${hasMoneyValue(eventHistoryYield(payload,r))?num(eventHistoryYield(payload,r),2)+' т/га':'—'}</td></tr>`).join('');
    const table=`<details><summary>Фактичні записи (${records.length})</summary><div class="е03-table-scroll"><table class="е03-observation-table"><thead><tr><th>Сезон</th><th>${sowing?'Дата сівби':'Норма'}</th>${sowing?'<th>Строк</th>':''}<th>Урожайність сезону</th></tr></thead><tbody>${historyRows}</tbody></table></div></details>`;
    // Нижня половина: факти події, історична довідка, підстава методу,
    // висновок. Кожна картка тут одна — повторів немає.
    return `${facts}${historicalBriefMarkup(direction,payload,season)}${table}${comparisonBasisMarkup(direction)}${consultationMarkup(direction,row,season)}${!sowing&&!state.assessmentRevision?'<div class="е03-analysis-actions"><button type="button" data-f03-open-tool="pair">Порівняти дві норми</button><button type="button" data-f03-open-tool="fact">Уточнити записану норму</button></div>':''}`;
  }
  function eventEvidenceMarkup(direction,payload,season) {
    const sowing=direction.direction_key==='sowing',history=payload.historical_portrait?.events||[],selected=selectedEventBinding(payload)?.event?.production_event_id;
    const row=history.find(r=>r.event?.production_event_id===selected),unit=row?.recorded_rate_unit;
    const records=history.filter(r=>r.event?.crop===season.crop&&(sowing||r.recorded_rate_unit===unit));
    const points=records.map(r=>({x:Number(r.event.harvest_season),xText:String(r.event.harvest_season),y:sowing?(r.factual_date?Date.parse('2000-'+r.factual_date.slice(5))/86400000-10957:null):r.recorded_rate,selected:r.event.production_event_id===selected,label:`${r.event.harvest_season}: ${sowing?r.factual_date:r.recorded_rate+' '+unit}`}));
    const yieldValue=season.signed_yield?.actual_yield_t_ha;
    const d2=sowing?selectedD2DirectionProjection(direction):null;
    return `<div class="е03-event-facts"><section><span>Фактична врожайність</span><strong>${hasMoneyValue(yieldValue)?num(yieldValue,2)+' т/га':'Не записана'}</strong><small>${esc(season.crop)} · урожай ${esc(season.season)}</small></section><section><span>${sowing?'Фактична сівба':'Записана норма'}</span><strong>${esc(sowing?(row?.factual_date||(row?.factual_interval?`${row.factual_interval.from} — ${row.factual_interval.to}`:'Дата не визначена')):d1RateNumber(direction.component_assessments?.rate_expert_response?.recorded_rate,direction.component_assessments?.rate_expert_response?.recorded_rate_basis))}</strong><small>${sowing?'Дата, записана в джерелі':esc(unit||'Одиницю потрібно уточнити')}</small></section><section><span>${sowing?'Відповідність строку':'Підстава аналізу'}</span><strong>${sowing?esc({CORE:'У ядрі',ACCEPTABLE:'Допустимий',OUTSIDE:'Поза вікном'}[d2?.J?.class]||'Не встановлено'):'Практика → результат'}</strong><small>${sowing?'Оцінка строку окрема від оцінки грошей':'Зв’язок норми та врожаю перевіряється окремо'}</small></section></div><div class="е03-analysis-grid"><section class="е03-analysis-card"><h4>${sowing?'Строки сівби цього поля':'Як змінювалася норма на полі'}</h4><p>${esc(season.crop)} · ${records.length} завершених подій</p>${sowing?`<div class="е03-date-history">${records.map(r=>`<div class="${r.event.production_event_id===selected?'selected':''}"><b>${esc(r.event.harvest_season)}</b><span>${esc(r.factual_date||'Дату не записано')}</span><small>${esc(r.j_class==='CORE'?'У ядрі':r.j_class==='ACCEPTABLE'?'Допустимий':r.j_class==='OUTSIDE'?'Поза вікном':'Відповідність не оцінено')}</small></div>`).join('')}</div>`:observationPlot(points,'Рік урожаю',unit||'Норма')}<details><summary>Фактичні записи</summary>${records.map(r=>`<p>${esc(r.event.harvest_season)} · ${esc(r.factual_date||'Дату не записано')} · ${esc(r.recorded_rate??'Норму не записано')} ${esc(r.recorded_rate_unit||'')}</p>`).join('')}</details></section><section class="е03-analysis-card"><h4>${sowing?'Погода навколо фактичної сівби':'Норма та результат на інших полях'}</h4><div data-event-analysis="${sowing?'weather':'rate'}"><p>Завантажуємо записи обраної події…</p></div></section></div>${sowing?'<section class="е03-analysis-card"><h4>Дата сівби та врожайність інших полів</h4><div data-event-analysis="date"><p>Завантажуємо порівняння…</p></div></section>':''}${consultationMarkup(direction,row,season)}`;
  }
  const fieldFactorCache=new Map();
  function ensureFieldFactor() {
    const mount=document.querySelector('.е03-фп[data-fp-field]');
    if(!mount||typeof ФП==='undefined'||mount.dataset.fpMounted)return;
    mount.dataset.fpMounted='1';
    const farm=new URLSearchParams(location.search).get('господарство')||'';
    const id=mount.dataset.fpField;
    const ready=fieldFactorCache.get(farm+'|'+id);
    ФП.вбудувати(mount,farm,id,ready).then(()=>{if(!ready&&ФП.стан)fieldFactorCache.set(farm+'|'+id,ФП.стан().дані);});
  }
  const eventAnalyticsCache=new Map();
  function ensureEventAnalytics() {
    if(state.tab!=='money')return;
    const payload=currentPayload(),event=selectedEventBinding(payload)?.event?.production_event_id;
    const mounts=document.querySelectorAll('[data-event-analysis]');
    if(!mounts.length||!payload||!event)return;
    if(state.assessmentRevision){mounts.forEach(m=>m.innerHTML='<p>Переглядається збережена оцінка. Поточні погодні записи до неї не підмішуються.</p>');return;}
    const farm=new URLSearchParams(location.search).get('господарство')||'',fieldId=payload.canonical_field_id,revision=payload.source_revision;
    const key=JSON.stringify([farm,fieldId,event,revision]);
    if(!eventAnalyticsCache.has(key)) {
      const query=new URLSearchParams({господарство:farm,поле:fieldId,подія:event,джерело:revision||''});
      eventAnalyticsCache.set(key,fetch(`/api/екран-03-аналітика-події?${query}`).then(r=>{if(!r.ok)throw Error('HTTP');return r.json();}).catch(()=>({є:false,стан:'REQUEST_FAILED'})));
    }
    eventAnalyticsCache.get(key).then(data=>{
      if(currentPayload()!==payload||selectedEventBinding(payload)?.event?.production_event_id!==event||state.assessmentRevision)return;
      document.querySelectorAll('[data-event-analysis]').forEach(m=>{
        if(data.стан==='NOT_EVALUATED'){m.innerHTML='<p>Записи цієї події зʼявляться після «Прийняти й перерахувати» — показано збережену оцінку.</p>';return;}
        if(!data.є||data.event_id!==event||data.source_revision!==revision){m.innerHTML='<p>Не вдалося звірити записи з обраною оцінкою. Оновіть дані поля.</p>';return;}
        if(m.dataset.eventAnalysis==='practice'){m.innerHTML=practiceHistoryMarkup(data.practice_history,event);return;}
        if(m.dataset.eventAnalysis==='weather'){
          m.innerHTML=weatherObservationsMarkup(data.weather);
          const slider=m.querySelector('[data-weather-day]'),readout=m.querySelector('[data-weather-readout]');
          if(slider&&readout){const show=()=>{const r=data.weather.rows[Number(slider.value)];readout.textContent=`${r.date}${r.is_sowing_date?' · фактична сівба':''} · повітря ${hasMoneyValue(r.air_c)?num(r.air_c,1)+' °C':'даних немає'} · опади ${hasMoneyValue(r.rain_mm)?num(r.rain_mm,1)+' мм':'даних немає'}`;};slider.addEventListener('input',show);slider.addEventListener('keydown',e=>e.stopPropagation());show();}
          return;
        }
        const mode=m.dataset.eventAnalysis,selectedRow=data.peers.rows.find(r=>r.event_id===event),unit=selectedRow?.rate_unit;
        const fieldGroups=new Map((source?.поля||[]).map(f=>[f.id,f.тип]));
        const selectedGroup=fieldGroups.get(fieldId);
        if(!selectedGroup||!types[selectedGroup]){m.innerHTML='<p class="е03-chart-empty">Для цього поля не підтверджено одну з чотирьох груп. Порівняння з іншими полями не показуємо.</p>';return;}
        const rows=data.peers.rows.filter(r=>fieldGroups.get(r.field_id)===selectedGroup&&(mode==='date'||r.rate_unit===unit));
        const points=rows.map(r=>({x:mode==='date'?(r.date?Date.parse(r.date)/86400000:null):r.rate,y:r.yield_t_ha,xText:mode==='date'?r.date:undefined,selected:r.event_id===event,label:`${r.field_id}: ${mode==='date'?r.date:r.rate+' '+unit}; ${r.yield_t_ha} т/га`}));
        const completePeers=points.filter(p=>!p.selected&&Number.isFinite(p.x)&&Number.isFinite(p.y));
        const targetX=points.find(p=>p.selected)?.x;
        const bothSides=Number.isFinite(targetX)&&completePeers.some(p=>p.x<targetX)&&completePeers.some(p=>p.x>targetX);
        const peerNote=completePeers.length===0?'Немає повних записів інших полів для зіставлення.':completePeers.length===1?'Є лише один повний запис іншого поля. Цього недостатньо для висновку про вплив.':!bothSides?'Немає повних порівнянь з обох боків фактичного значення. Місцевий ефект цим графіком не підтверджено.':'';
        const peerRows=rows.filter(r=>r.event_id!==event&&hasMoneyValue(r.yield_t_ha)&&(mode==='date'?/^\d{4}-\d{2}-\d{2}$/.test(r.date||''):hasMoneyValue(r.rate)));
        const peerFields=new Set(peerRows.map(r=>r.field_id)).size;
        const rates=mode==='rate'?peerRows.map(r=>Number(r.rate)).filter(Number.isFinite):[];
        const range=rates.length?`${num(Math.min(...rates),2)}–${num(Math.max(...rates),2)} ${esc(unit||'')}`:'не встановлено';
        const place=rates.length&&Number.isFinite(targetX)?targetX<Math.min(...rates)?'нижче діапазону записів групи':targetX>Math.max(...rates)?'вище діапазону записів групи':'у діапазоні записів групи':'не визначено';
        const micro=mode==='rate'?`<div class="е03-peer-micro"><span>Група: <b>${esc(types[selectedGroup])}</b></span><span>Норми інших полів: <b>${range}</b></span><span>Активне поле: <b>${esc(place)}</b></span></div>`:'';
        m.innerHTML=`<p>${esc(data.crop)} · урожай ${esc(data.harvest_season)} · ${esc(types[selectedGroup])}</p>${observationPlot(points,mode==='date'?'Фактична дата сівби':unit||'Норма','Урожайність, т/га')}${micro}<p class="е03-chart-caption">${esc(peerNote)} Зіставних повних записів: ${peerRows.length}; незалежних полів: ${peerFields}. Ті самі культура, сезон і група; темна точка — обрана подія. Ґрунт, попередник, погода та інші прийоми можуть відрізнятися. Це огляд спостережень, не доведений вплив.</p><details><summary>Записи для порівняння (${rows.length})</summary>${rows.map(r=>`<p>${esc(r.field_id)} · ${esc(mode==='date'?r.date||'Дати немає':(r.rate??'Норми немає')+' '+(r.rate_unit||''))} · ${hasMoneyValue(r.yield_t_ha)?num(r.yield_t_ha,2)+' т/га':'Урожай не записано'}</p>`).join('')}</details>`;
      });
    });
  }
  function weatherObservationsMarkup(weather) {
    if(!weather?.rows?.length||weather.state!=='AVAILABLE')return `<p>${weather?.state==='NO_UNAMBIGUOUS_RECORDED_DATE'?'Для добового графіка потрібна однозначна фактична дата сівби.':'Для обраної дати придатного добового ряду не знайдено.'}</p><small>Погода: ${esc(String(weather?.weather_point||'').replace(/^ПЗ_0*(\d+)$/,'Погодна зона $1')||'не прив’язана')}</small>`;
    const rows=weather.rows;
    const series=(key,label,unit)=>{
      const valid=rows.filter(r=>hasMoneyValue(r[key]));if(!valid.length)return `<p>${label}: даних немає.</p>`;
      const lo=Math.min(0,...valid.map(r=>r[key])),hi=Math.max(1,...valid.map(r=>r[key]));
      const x=i=>45+i*16.5,y=v=>135-(v-lo)/(hi-lo)*105;
      let path='',previous=false;
      const marks=rows.map((r,i)=>{if(!hasMoneyValue(r[key])){previous=false;return '';}
        path+=`${previous?'L':'M'}${x(i)} ${y(r[key])} `;previous=true;
        return key==='rain_mm'?`<rect x="${x(i)-4}" y="${y(r[key])}" width="8" height="${135-y(r[key])}" fill="#7095aa"><title>${r.date}: ${num(r[key],1)} ${unit}</title></rect>`:`<circle cx="${x(i)}" cy="${y(r[key])}" r="${r.is_sowing_date?5:2.5}" fill="#246b49"><title>${r.date}: ${num(r[key],1)} ${unit}</title></circle>`;}).join('');
      return `<svg class="е03-weather-plot" viewBox="0 0 560 165" role="img" aria-label="${esc(label+' · добові значення за вказаним джерелом')}"><text x="45" y="16">${label}, ${unit}</text><text x="5" y="35">${num(hi,1)}</text><text x="5" y="138">${num(lo,1)}</text><path d="M45 30 V135 H520" stroke="#c8d7cb" fill="none"/><path d="M${x(14)} 25 V138" stroke="#8ba391" stroke-dasharray="3 3"/>${key!=='rain_mm'?`<path d="${path}" fill="none" stroke="#57916b" stroke-width="2"/>`:''}${marks}<text x="45" y="157">${rows[0].date.slice(5)}</text><text x="${x(14)}" y="157" text-anchor="middle">${rows[14].date.slice(5)} · сівба</text><text x="520" y="157" text-anchor="end">${rows.at(-1).date.slice(5)}</text></svg>`;
    };
    const after=rows.slice(15),air=after.filter(r=>hasMoneyValue(r.air_c)),rain=after.filter(r=>hasMoneyValue(r.rain_mm));
    const airMean=air.length?num(air.reduce((sum,r)=>sum+Number(r.air_c),0)/air.length,1)+' °C':'немає даних';
    const rainSum=rain.length?num(rain.reduce((sum,r)=>sum+Number(r.rain_mm),0),1)+' мм':'немає даних';
    const observation=`<div class="е03-weather-reading"><b>Перші 14 діб після сівби</b><span>Середня температура повітря: ${airMean} (${air.length}/14 діб)</span><span>Сума опадів: ${rainSum} (${rain.length}/14 діб)</span><small>Сприятливість старту не класифіковано: для цього ряду немає погодженого агрономічного порога. Погода описує контекст, але сама не доводить причину врожаю чи ефект строку.</small></div>`;
    const sourceNature=String(weather.source_nature||'').toUpperCase();
    const sourceLabel=sourceNature.includes('REANALYSIS')?'Метеодані з реаналізу (модельні)'
      :sourceNature.includes('MODEL')?'Модельні добові метеодані'
      :sourceNature.includes('MEASURED')||sourceNature.includes('OBSERVED')?'Виміряні добові метеодані':'Добові метеодані; тип джерела не уточнено';
    return `<p>${esc(String(weather.weather_point||'').replace(/^ПЗ_0*(\d+)$/,'Погодна зона $1'))}${hasMoneyValue(weather.distance_km)?' · '+num(weather.distance_km,1)+' км':''}</p><p class="е03-chart-caption">${sourceLabel}; це не вимір на полі. 14 діб до та після записаної дати; це історія погоди, не рекомендований строк.</p><p class="е03-chart-caption">Покриття: повітря ${rows.filter(r=>hasMoneyValue(r.air_c)).length}/29 діб; опади ${rows.filter(r=>hasMoneyValue(r.rain_mm)).length}/29 діб. ${weather.source_last_date?'Джерело до '+esc(weather.source_last_date)+'. ':''}Дні після сівби показані ретроспективно.</p>${series('air_c','Повітря','°C')}${series('rain_mm','Опади','мм')}${observation}<label class="е03-weather-slider">Перегляд дня<input data-weather-day type="range" min="0" max="28" value="14" step="1" aria-label="День історичної погоди"></label><output data-weather-readout aria-live="polite"></output><details><summary>Добові значення й температура ґрунту</summary><p>Температура ґрунту 0–7 см — модельна, якщо доступна. Пропуск не означає нуль.</p><table class="е03-observation-table"><thead><tr><th>Дата</th><th>Повітря °C</th><th>Опади мм</th><th>Ґрунт °C · модель</th></tr></thead><tbody>${rows.map(r=>`<tr><td>${esc(r.date)}${r.is_sowing_date?' · сівба':''}</td>${['air_c','rain_mm','modelled_soil_c'].map(k=>`<td>${hasMoneyValue(r[k])?num(r[k],1):'—'}</td>`).join('')}</tr>`).join('')}</tbody></table></details>`;
  }

  function newRateResourceMarkup(direction) {
    const resource=direction?.component_assessments?.rate_expert_response?.seed_resource_loss||{};
    if(resource.why_absent||!hasMoneyValue(resource.loss_uah_ha?.central))return '';
    return `<section class="е03-new-resource"><span>Можлива перевитрата насіння</span><strong>${esc(num(resource.loss_uah_ha.central,2))} грн/га</strong><small>${hasMoneyValue(resource.excess_kg_ha?.central)?`${esc(num(resource.excess_kg_ha.central,1))} кг/га понад експертний орієнтир. `:''}Оцінка за довідковою ціною, окремо від впливу на врожай. Впевненість: ${esc(moneyConfidenceLabel(resource.confidence))}. Не додається до грошових оцінок впливу на врожай.</small></section>`;
  }
  // ПІДСУМОК ПО ПОЛЮ · відповідь перед сіткою.
  //
  // Агроном відкриває поле заради чотирьох речей: де втратили, чому,
  // скільки це коштує і що зробити. Усі чотири складаються в ядрі
  // (`app/core/напрями/підсумок_поля.py`), де їх стереже тест; тут
  // лише показ. Гривні за різні сезони НЕ додаються й незалежні
  // читання НЕ зводяться до одного — підсумок приходить уже таким.
  function petalFieldSummaryMarkup(direction) {
    const key=direction?.direction_key;
    const summary=currentPayload()?.petal_field_summary?.[key];
    if(!summary||!summary.seasons_total)return '';
    const rows=summary.seasons.map(s=>{
      const readings=(s.readings_with_a_number||[]).map(r=>{
        const money=d1SignedMoney(r.money_uah_per_ha,2);
        const shown=money||d1SignedTonnes(r.yield_t_ha);
        return shown?`<span class="е03-field-summary-reading"><b>${esc(shown)}</b><small>${esc(r.label)}</small></span>`:'';
      }).filter(Boolean).join('');
      const answer=readings||`<span class="е03-field-summary-reading"><b>${esc(s.state==='NO_LOSS_FOUND'?'Втрат не знайдено':s.missing_input_labels?.length?'Заповнити: '+s.missing_input_labels.join(', '):'Поза межами моделі')}</b></span>`;
      return `<tr class="kind-${esc(String(s.state).toLowerCase().replace(/_/g,'-'))}"><th scope="row">${esc(s.season??'—')}</th><td>${esc(s.crop||'')}</td><td>${answer}</td></tr>`;
    }).join('');
    const work=(summary.what_to_fill||[]).map(w=>`<li><b>${esc(w.label)}</b> — ${esc(w.seasons.join(', '))}</li>`).join('');
    return `<section class="е03-field-summary"><h4>Що це поле вже сказало</h4><p class="е03-field-summary-lead">${esc(summary.sentence)}</p><table class="е03-field-summary-table"><caption>Сезон за сезоном. Кожне число має власну базу порівняння; їх не підсумовують і за роки не складають.</caption><tbody>${rows}</tbody></table>${work?`<div class="е03-field-summary-work"><b>Заповнити, щоб порахувати решту</b><ul>${work}</ul></div>`:''}</section>`;
  }
  function newDirectionContext(direction) {
    if(!direction)return '<div class="е03-api-state unavailable">Для цього сезону контекст пелюстки відсутній.</div>';
    const group=decisionGroups.find(item=>item.key===direction.direction_key);
    const display=decisionDisplayAssessment(direction);
    const isRate=d1RateRelease(direction),isSowing=direction.direction_key==='sowing';
    const rate=direction.component_assessments?.rate_expert_response||{};
    const projection=isSowing?selectedD2DirectionProjection(direction):null;
    const date=projection?.sowing_date||{};
    const factualDate=date.factual_single_day||(date.factual_interval?.from&&date.factual_interval?.to?`${date.factual_interval.from} — ${date.factual_interval.to}`:'не встановлена');
    const event=projection?.context||{};
    const limiting=(direction.negative_evidence||[]),favorable=(direction.positive_evidence||[]),other=(direction.neutral_evidence||[]);
    const signalNames=items=>[...new Set(items.map(item=>item?.element||item?.label).filter(Boolean))].slice(0,4).join(', ');
    const signalNote=[limiting.length?`Обмежувальні сигнали: ${signalNames(limiting)||limiting.length}.`:'',favorable.length?`Сприятливі сигнали: ${signalNames(favorable)||favorable.length}.`:'',other.length?`Інші сигнали: ${signalNames(other)||other.length}.`:''].filter(Boolean).join(' ');
    const actions=(direction.possible_actions||[]).slice(0,2);
    const rateBrief=`<section><h4>Записана практика</h4><strong>${esc(d1RateNumber(rate.recorded_rate,rate.recorded_rate_basis))}</strong><p>${esc(rateReferenceBrief(rate))}</p></section>`;
    const sowingBrief=`<section><h4>Фактична сівба</h4><strong>${esc(factualDate)}</strong><p>Урожай ${esc(event.harvest_season||direction.season||'—')} · ${esc(event.crop||direction.crop||'культура не вказана')}. ${esc(projection?.J?.explanation||'Своєчасність не встановлено.')}</p>${sowingCalendarBrief(projection)}</section>`;
    const ordinaryBrief=`<section><h4>Сигнали цього поля</h4><p>${esc(signalNote||'Польових сигналів для цього напряму не встановлено.')}</p></section><section><h4>Вплив на врожай</h4><p>${esc(apiText(direction.conditional_response)||'Числовий вплив на врожай для цього поля не встановлено.')}</p></section>${actions.length?`<section><h4>Наступна перевірка</h4><p>${esc(actions.map(actionDisplayName).join(' · '))}</p></section>`:''}`;
    const title=isRate?'Норма висіву':direction.direction_label||group?.label||apiLabel(direction.direction_key);
    return `<div class="е03-new-context"><div class="е03-new-context-head"><div><small>Активна пелюстка</small><h3>${esc(title)}</h3></div><span class="е03-status ${String(display.state).toLowerCase()}">${esc(display.label||'не встановлено')}</span></div>${petalFieldSummaryMarkup(direction)}${isRate?rateBrief:isSowing?sowingBrief:ordinaryBrief}${isRate||isSowing?`<section><h4>Вплив на врожай · окремі оцінки</h4>${supportedMoneyMarkup(direction)}</section>`:''}${isRate?newRateResourceMarkup(direction):''}<button type="button" class="е03-new-context-more" data-f03-jump-factors="1">Розбір цієї пелюстки нижче ↓</button></div>`;
  }
  function d1PetalMoneyMarkup(direction, scope='legacy') {
    if(direction?.direction_key!=='hybrid')return '';
    const e=direction.component_assessments?.rate_expert_response;
    if(!e?.owner_matrix_version)return '';
    const resource=e.seed_resource_loss||{};
    const resourceBand=value=>{if(!value)return null;const low=isApiNumber(value.min)?Number(value.min):isApiNumber(value.central)?Number(value.central):null,high=isApiNumber(value.max)?Number(value.max):low;if(low===null)return null;return low===high?num(low,2):`${num(low,2)}–${num(high,2)}`;};
    const resourceValue=!resource.why_absent?resourceBand(resource.loss_uah_ha):null;
    const resourceMarkup=resourceValue!==null?`<small class="е03-petal-money negative">Можлива перевитрата: <b>${esc(resourceValue)} грн/га</b></small>`:'';
    const rows=[['past','Завершені сезони'],['future','Наступний сезон']].map(([pole,label])=>{
      const m=e[`${pole}_money_valuation`]||{};
      const range=e.context_scenarios?.[pole]?.conditional_money_valuation;
      const raw=m.signed_uah_per_ha;
      const numeric=(typeof raw==='number'||typeof raw==='string'&&raw.trim()!=='')&&isApiNumber(raw);
      const rangeValue=range&&!range.money_withheld_because&&d1SignedMoney(range.signed_low_uah_per_ha,2)!==null&&d1SignedMoney(range.signed_high_uah_per_ha,2)!==null
        ?`${d1SignedMoney(range.signed_low_uah_per_ha,2)} … ${d1SignedMoney(range.signed_high_uah_per_ha,2)}`:null;
      const value=rangeValue??(m.money_withheld_because||!numeric?null:d1SignedMoney(raw,2));
      const reason=value!==null?'':(isApiNumber(m.signed_uah_per_ha)
        ? d1CellReason(m.money_withheld_because)
        : d1OwnerAssessmentReason(e[`${pole}_assessment`],e.matrix_context?.[`${pole}_missing_reason`]));
      const tone=value===null?'unknown':Number(m.signed_uah_per_ha)<0?'negative':Number(m.signed_uah_per_ha)>0?'positive':'neutral';
      return {markup:`<small class="е03-petal-money ${tone}" title="${esc(reason||'Орієнтовна валова оцінка; докладний розбір відкривається праворуч.')}">${esc(label)}: <b>${esc(value??'оцінки немає')}</b></small>`,value};
    });
    const values=resourceValue!==null||rows.some(row=>row.value!==null)
      ? resourceMarkup+rows.map(row=>row.markup).join('')
      : '<small class="е03-petal-money unknown">Грошову оцінку не розраховано</small>';
    return `<span id="е03-d1-petal-money-${esc(scope)}" class="е03-petal-money-overview"><small>Норма висіву</small>${values}<small>Докладний розбір — праворуч</small></span>`;
  }
  const factCountLabel = count => `${count} ${count%10===1&&count%100!==11?'факт':count%10>=2&&count%10<=4&&(count%100<10||count%100>=20)?'факти':'фактів'}`;
  function screen03DecisionGraph() {
    const scope=arguments[0]||'legacy';
    const payload=currentPayload(); if(!payload)return screen03StatusMarkup();
    const season=selectedApiSeason(payload); if(!season)return `${screen03StatusMarkup()}${seasonPickerMarkup(payload,null)}${d2SowingMarkup(selectedD2(payload))}`;
    const directions=season.directions||[];
    const byKey=new Map(directions.map(item=>[item.direction_key,item]));
    const selected=byKey.get(state.decisionGroup)||directions[0]; if(selected && selected.direction_key!==state.decisionGroup)state.decisionGroup=selected.direction_key;
    const cx=380,cy=325,r=217,leafX=758,point=(i,rad)=>{const a=i*2*Math.PI/decisionGroups.length;return [cx+Math.sin(a)*rad,cy-Math.cos(a)*rad];};
    const rings=[45,90,135,180].map(rad=>`<circle cx="${cx}" cy="${cy}" r="${rad}" fill="none" stroke="#e3ebe0"/>`).join('');
    const spokes=decisionGroups.map((_,i)=>{const q=point(i,190);return `<line x1="${cx}" y1="${cy}" x2="${q[0]}" y2="${q[1]}" stroke="#cbdcc8" stroke-width="1"/>`;}).join('');
    const markerColor=assessment=>assessment==='LIMITING'?'#c84334':assessment==='FAVORABLE'?'#4d8d43':assessment==='UNKNOWN'?'#aebbaa':'#c79742';
    const marks=decisionGroups.map((group,i)=>{const item=byKey.get(group.key),display=decisionDisplayAssessment(item),assessment=display.state,q=point(i,132);return `<circle cx="${q[0]}" cy="${q[1]}" r="6" fill="${markerColor(assessment)}"><title>${esc(d1DirectionLabel(group,item))}: ${esc(display.label)}</title></circle>`;}).join('');
    // D1 v2 is navigated through its two component cards, not legacy actions.
    const componentNavigation=selected?.direction_key==='hybrid'&&selected.component_assessments?.rate_expert_response?.owner_matrix_version;
    const actions=scope==='new'||componentNavigation?[]:selected?.possible_actions||[];
    const leaves=actions.map((_,i)=>185+i*(actions.length>4?65:80));
    const parent=point(decisionGroups.findIndex(group=>group.key===selected?.direction_key),r);
    const lines=actions.length?`<path d="M ${parent[0]} ${parent[1]} L 680 325" fill="none" stroke="#86aa7b" stroke-width="2"/><line x1="680" y1="${leaves[0]}" x2="680" y2="${leaves.at(-1)}" stroke="#b9d2b3" stroke-width="2"/>${leaves.map(y=>`<line x1="680" y1="${y}" x2="${leafX-23}" y2="${y}" stroke="#b9d2b3" stroke-width="1.5"/>`).join('')}`:'';
    // The new frame crops unused legacy action space; petal coordinates stay unchanged.
    const frameW=scope==='new'?760:880,frameH=scope==='new'?650:600;
    const svg=`<svg viewBox="0 0 ${frameW} ${frameH}" role="img" aria-label="Девʼять напрямів аналізу поля; кільця — структура огляду, колір точки — стан API, праворуч — інструменти вибраного напряму"><circle cx="${cx}" cy="${cy}" r="192" fill="#f7faf5"/>${rings}${spokes}${marks}${lines}</svg>`;
    const shortNames={hybrid:'Норма',sowing:'Сівба',nutrition:'Живлення',rotation:'Ротація',protection:'Захист',tillage:'Обробіток',liming:'Вапнування',water:'Вода',precision:'Точне'};
    const parents=decisionGroups.map((group,i)=>{const item=byKey.get(group.key),q=point(i,r),display=decisionDisplayAssessment(item),assessment=display.state,facts=(item?.positive_evidence||[]).length+(item?.negative_evidence||[]).length+(item?.neutral_evidence||[]).length+(item?.unknown_evidence||[]).length;
      const active=group.key===selected?.direction_key;
      const money=scope==='new'?'':d1PetalMoneyMarkup(item)+d2PetalMoneyMarkup(item);
      return `<button type="button" class="е03-decision-parent ${String(assessment).toLowerCase()}" data-f03-group="${group.key}" data-short="${esc(shortNames[group.key]||group.label)}" style="left:${(q[0]/frameW*100).toFixed(2)}%;top:${(q[1]/frameH*100).toFixed(2)}%" aria-pressed="${active}" aria-label="${esc(d1DirectionLabel(group,item))}: ${esc(display.label)}"${scope==='legacy'&&group.key==='hybrid'?` aria-describedby="е03-d1-petal-money-legacy"`:''}><i class="е03-decision-halo" style="${decisionHalo(group)}"></i><span>${esc(d1DirectionLabel(group,item))}<small>${esc(display.label)}</small>${money}</span>${scope==='legacy'&&facts?`<em>${factCountLabel(facts)}</em>`:''}</button>`;}).join('');
    const satellites=actions.map((action,i)=>`<button type="button" class="е03-decision-leaf" data-f03-action="${esc(action.action_id)}" style="left:${(leafX/880*100).toFixed(2)}%;top:${(leaves[i]/600*100).toFixed(2)}%" aria-pressed="${String(action.action_id)===String(state.decisionAction)}"><i></i><span>${esc(actionDisplayName(action))}</span><small>${esc(apiText(action.lifecycle_state)||'кандидат')}</small></button>`).join('');
    const moneyText=payload.money_present?'Грошовий шар доступний, але кожна оцінка окремо проходить перевірку референсу, ціни та моделі. Історична оцінка не перетворюється на майбутню вигоду.':'Грошовий шар для цього поля недоступний; нулі не підставляються.';
    // ВЕРХ ВКЛАДКИ НЕ ПОВТОРЮЄ ТЕ, ЩО ВЖЕ СКАЗАНО ВИЩЕ.
    //
    // На 1440×1000 діаграма й оцінки починались аж на 572-му пікселі:
    // більшу частину першого екрана займали заголовки, а культуру й
    // сезон урожаю було названо ТРИЧІ — у шапці поля, у чипі події та
    // ще раз тут. Підказку «Оберіть пелюстку…» прибрано як інструкцію,
    // яку сама діаграма й так показує, а назву сезону тут знято: вона
    // лишається в шапці поля разом із роком сівби. Геометрія діаграми
    // не змінюється, доступ до вибору події лишається.
    // Повний екран поля за погодженим контрактом (план 21.10.2026, Е9): шість карток, погода по роках, причини.
    const fullScreen=payload&&payload.canonical_field_id?` <a class="е03-full-screen" href="/фактор-поля?поле=${encodeURIComponent(payload.canonical_field_id)}">Повний екран поля ↗</a>`:'';
    const heading=scope==='new'?'<h3>Інструменти для поля</h3>':`<h3>Гроші й рішення</h3><p>Історичний результат, доказові напрями й майбутня дія показані окремо.${fullScreen}</p>`;
    const directionDetail=scope==='new'?newDirectionContext(selected):`${['hybrid','sowing'].includes(selected?.direction_key)?petalViewPicker():''}${apiDirectionDetail(selected)}`;
    const eventPicker=scope==='new'&&payload.shared_selection?`<details class="е03-new-season-picker"><summary>Виробнича подія: ${esc(season.season)} · ${esc(season.crop||'')} · змінити</summary>${seasonPickerMarkup(payload,season)}</details>`:'';
    return `<section class="е03-money-api" data-graph-scope="${esc(scope)}"><div class="е03-money-heading"><div>${heading}</div>${scope==='new'?'':`<span>Сезон ${esc(season.season)} · ${esc(season.crop||'')}</span>`}</div>${eventPicker}${scope==='legacy'?signedYieldMarkup()+priceCabinetHoldMarkup(payload):''}<div class="е03-decision-layout"><div class="е03-decision-board"><div class="е03-decision-graph">${svg}<div class="е03-decision-center"><strong>ІНСТРУМЕНТИ<br>ДЛЯ ПОЛЯ</strong><small>9 напрямів<br>для перевірки</small></div>${parents}${satellites}</div></div><div class="е03-decision-detail">${directionDetail}</div></div>${scope==='legacy'?`<div class="е03-money-boundary"><b>Грошова межа</b><span>${esc(moneyText)}</span></div>`:''}</section>`;
  }
  function groupedMoney(f,p) {
    const api=currentPayload();
    if(api)return screen03DecisionGraph();
    return `${screen03StatusMarkup()}<div class="е03-money-hold"><b>Гроші й рішення очікують на API Screen 03</b><p>Старі фронтенд-розрахунки не показані, щоб не видати їх за канонічний результат.</p></div>`;
  }
  function legacyGroupedMoney(f,p) {
    const selected=decisionGroups.find(g=>g.key===state.decisionGroup)||decisionGroups[2];
    const chosen=selected.children.includes(state.decisionChild)?state.decisionChild:null;
    const axes=(p.осі||[]).filter(a=>selected.axes.includes(a.ключ));
    const evidence=axes.map(a=>{const rank=farmAxis(a.ключ,a.оцінка);return `<li><span>${esc(axisNames[a.ключ]||a.ключ)}</span><strong>${numeric(rank.rank)?`${num(rank.rank,1)} / 10`:'не оцінено'}</strong><small>${numeric(rank.rank)?`серед ${rank.count} полів із даними`:'немає зіставного виміру'}</small></li>`;}).join('');
    const domainNames={weather:'Погода',technology:'Технологія',soil:'Ґрунт'};
    const domainClass={weather:'weather',technology:'technology',soil:'soil'};
    const domains=selected.domains.map(key=>`<span class="е03-decision-domain ${domainClass[key]}">${domainNames[key]}</span>`).join('');
    const priority=decisionGroups.map(g=>({g,need:decisionNeed(g,p)})).filter(x=>x.need!==null).sort((a,b)=>b.need-a.need).slice(0,3);
    const assessment=actionAssessment(selected,p);
    const detail=assessment.raw||{};
    const response=assessment.delta===null ? 'Не встановлено' : `${num(assessment.delta,2)} т/га`;
    const gross=assessment.gross===null ? 'Не розраховано' : `${num(assessment.gross)} грн/га`;
    const fieldGross=assessment.fieldGross===null ? '' : ` · ${num(assessment.fieldGross)} грн на ${num(assessment.eligible,1)} га`;
    const threshold=assessment.threshold===null ? 'Не встановлено' : `${num(assessment.threshold)} грн/га`;
    const priceNote=assessment.price===null ? 'Потрібні підтриманий ΔY та поточна ціна тієї самої культури з датою, джерелом, ПДВ і базисом.' : `Reference price: ${esc(assessment.crop)} · ${num(assessment.price)} грн/т · ${esc(detail.source)} · ${esc(detail.as_of_date)} · ${esc(detail.VAT_status)} · ${esc(detail.price_basis)}${detail.version_or_snapshot?` · ${esc(detail.version_or_snapshot)}`:''}${fieldGross}`;
    const nextStep=detail.next_step || 'Уточнити відгук: локальне зіставлення, зовнішній доказ або обмежений дослід.';
    const evidenceNote=detail.evidence || 'Оцінка напряму ще не має придатної кількісної моделі відгуку.';
    const conditionNote=detail.conditions || 'Умови застосування потребують окремої перевірки в плануванні.';
    const riskNote=detail.production_risk || 'Виробничий ризик не оцінено: брак даних не означає безпечність.';
    return `<div class="е03-decision-heading"><div><h3>Напрями дій перед плануванням</h3><p>Умовний фізичний відгук і валовий ефект — не бюджет і не чистий прибуток. Кожен напрям перевіряється окремо; альтернативи не додаються.</p></div>${tag('Передпланувальний шар','rule')}</div>
      <div class="е03-decision-layout"><section class="е03-decision-board" aria-label="Групи напрямів дії">${decisionGraph(f,p,selected)}<div class="е03-decision-legend"><span><i class="е03-dot red"></i>Відносна потреба перевірки</span><span><i class="е03-decision-legend-halo"></i>Погода · технологія · ґрунт</span><span>Напрями не складаються автоматично</span><span>Порожнє коло — даних недостатньо</span></div></section>
      <aside class="е03-decision-detail"><div class="е03-decision-detail-head"><h3>${esc(selected.label)}</h3><small>${esc(assessmentStateLabel(assessment))} · ${selected.children.length} можливих інструментів</small></div><div class="е03-decision-chips">${selected.children.map(child=>`<button type="button" data-f03-child="${esc(child)}" aria-pressed="${chosen===child}">${esc(child)}</button>`).join('')}</div><p class="е03-decision-selected">${chosen?`Обраний напрям перевірки: <strong>${esc(chosen)}</strong>`:'Оберіть напрям для перевірки умов і доказу.'}</p><div class="е03-decision-domains">${domains}</div>
      <h4>Чому напрям розглядається</h4><ul class="е03-decision-evidence">${evidence||'<li><span>Польового сигналу немає</span><small>Не прирівнюємо брак даних до низької потреби.</small></li>'}</ul>
      <div class="е03-decision-money"><div class="loss"><span>Історичний / модельний розрив</span><strong>Не встановлено</strong><small>Еталон урожайності валідовується окремо. Це не бюджет дії і не обіцянка повернення.</small></div><div class="gain"><span>Умовний фізичний відгук</span><strong>${esc(response)}</strong><small>${esc(conditionNote)}</small></div></div><div class="е03-decision-money"><div class="gain"><span>Валовий ефект за reference price</span><strong>${esc(gross)}</strong><small>${esc(priceNote)}</small></div><div class="loss"><span>Поріг беззбиткової додаткової вартості</span><strong>${esc(threshold)}</strong><small>${assessment.threshold===null?'Не показано без підтриманого сценарію та припущення про інші економічні зміни.':'Той самий сценарний валовий ефект як межа додаткової вартості: не друга вигода, не фактична вартість, бюджет чи рекомендація витратити суму.'}</small></div></div><p class="е03-decision-note">Чиста економіка, ймовірність прибутковості, продукти, дози, норми, строки, техніка й бюджет тут не формуються. Без авторитетних витрат господарства вони не розраховуються.</p><div class="е03-decision-provenance"><strong>Доказ і наступний крок</strong><div><span>Доказ<small>${esc(evidenceNote)}</small></span><span>Виробничий ризик<small>${esc(riskNote)}</small></span><span>Далі<small>${esc(nextStep)}</small></span></div></div></aside></div>
      <div class="е03-decision-next"><strong>Першими перевірити за наявними сигналами</strong><div>${priority.length?priority.map((x,i)=>`<button type="button" data-f03-group="${x.g.key}"><b>${i+1}</b>${esc(x.g.label)} <span>перевірити дані →</span></button>`).join(''):'Недостатньо зіставних польових сигналів для ранжування.'}</div></div>
      <p class="е03-money-footnote">Червона точка — відносний діагностичний сигнал, не причинна гривня. Кількісний відгук і валовий ефект зʼявляються тільки з авторитетного передпланувального входу.</p>`;
  }
  function workTabs(newWorkspaceTabs=false) {
    return `<div class="е03-tabs ${newWorkspaceTabs?'е03-new-tabs':''}" role="tablist" aria-label="Рівні аналізу поля"><button data-f03-tab="nature" role="tab" aria-selected="${state.tab==='nature'}">♧ &nbsp;Природа й стан</button><button data-f03-tab="practice" role="tab" aria-selected="${state.tab==='practice'}">▤ &nbsp;Результат і практика</button><button data-f03-tab="factors" role="tab" aria-selected="${state.tab==='factors'}">◌ &nbsp;Фактори в деталях</button><button data-f03-tab="money" role="tab" aria-selected="${state.tab==='money'}">◉ &nbsp;Гроші й рішення</button></div>`;
  }
  function newFieldRows() {
    ensureBaseNumbers();
    return sortedFields().map(f=>`<button type="button" data-f03-field="${esc(f.id)}" aria-current="${f.id===state.field}"><span><b>Поле ${esc(f.н)}</b><small>${baseNumbers[f.id]?`№${esc(baseNumbers[f.id])} у базі · `:''}${esc(f.масив||typeLabel(f.тип))}</small></span><em>${num(f.га,1)} га</em></button>`).join('')||'<p>За цим відбором полів немає.</p>';
  }
  function newFieldNavigator() {
    const visible=sortedFields(),fields=allFields();
    const soilCount=fields.filter(f=>coverage(f).ґрунт).length;
    const operationCount=fields.filter(f=>coverage(f).операційні_блоки_всі_сезони).length;
    return `<aside id="е03-new-field-list" class="е03-new-fields ${state.fieldListCollapsed?'is-collapsed':''}" aria-label="Поля господарства"><div class="е03-new-fields-head"><div><small>Господарство</small><h3>Поля</h3></div>${fieldListToggleMarkup('new')}</div>${state.fieldListCollapsed?'':`<label class="е03-new-search"><span>Знайти поле</span><input data-f03-query value="${esc(state.query)}" placeholder="Номер, № у базі або масив"></label><div class="е03-new-field-filters"><select data-f03-type aria-label="Тип полів"><option value="all">Усі типи</option>${Object.entries(types).map(([key,label])=>`<option value="${key}" ${state.type===key?'selected':''}>${esc(label)}</option>`).join('')}</select><div role="group" aria-label="Відбір за наявними даними"><button type="button" data-f03-soil="1" aria-pressed="${state.soil}">Ґрунт ${soilCount}</button><button type="button" data-f03-operations="1" aria-pressed="${state.operations}">Практика ${operationCount}</button></div></div><div class="е03-new-field-scroll">${newFieldRows()}</div><div class="е03-new-fields-foot"><b>${visible.length}</b> із ${fields.length} полів</div>`}</aside>`;
  }
  function newFieldDashboard(f,p,payload) {
    const history=(p?.сезони||[]).filter(row=>numeric(row.індекс)).sort((a,b)=>Number(a.рік)-Number(b.рік));
    const historyBars=history.map(row=>`<div class="е03-new-history-row"><span>${esc(row.рік)}<small>${esc(row.культура||'')}</small></span><i><b style="width:${Math.min(100,Math.max(0,Number(row.індекс)/2*100))}%"></b></i><strong>${num(row.індекс,2)}</strong></div>`).join('');
    const chosen=selectedApiSeason(payload);
    const sameCropRows=(payload?.seasons||[]).filter(row=>chosen&&sameCrop(row.crop,chosen.crop)&&hasMoneyValue(row.signed_yield?.actual_yield_t_ha)&&hasMoneyValue(row.signed_yield?.reference_t_ha)).sort((a,b)=>Number(a.season)-Number(b.season));
    const maxYield=Math.max(1,...sameCropRows.flatMap(row=>[Number(row.signed_yield.actual_yield_t_ha),Number(row.signed_yield.reference_t_ha)]));
    const comparison=sameCropRows.map(row=>{const actual=Number(row.signed_yield.actual_yield_t_ha),ref=Number(row.signed_yield.reference_t_ha);return `<div class="е03-new-peer-row"><b>${esc(row.season)}</b><div><span style="width:${Math.max(2,actual/maxYield*100)}%"></span><em style="width:${Math.max(2,ref/maxYield*100)}%"></em></div><strong>${num(actual,2)} / ${num(ref,2)}</strong></div>`;}).join('');
    return `<div class="е03-new-dashboard" aria-label="Результат поля за роками"><section><h4>Поле по роках</h4><p>Індекс урожайності · завершена історія</p>${historyBars||'<p>Зіставної історії немає.</p>'}<small>Шкала стовпчика: 0–2. Точне значення — праворуч.</small></section><section><h4>Факт проти рівня порівняння</h4><p>${esc(chosen?.crop||'Обрана культура')} · т/га · та сама культура</p>${comparison||'<p>Сезонного зіставлення немає.</p>'}<small>Темне — факт; світле — рівень порівняння. Числа не є втратами від окремої дії.</small></section><section class="е03-new-stability"><h4>Стійкість результату</h4><strong>${numeric(f?.стабільність)?`${num(f.стабільність,1)}%`:'—'}</strong><p>${numeric(f?.стабільність)?'Мінливість за завершеною історією':'Для оцінки мінливості бракує історії'}</p><div><span>${history.length} сезонів в індексі</span><span>${numeric(f?.індекс)?`Індекс ${num(f.індекс,2)}`:'Індекс не встановлено'}</span></div><small>${esc(typeLabel(f?.тип))}</small></section></div>`;
  }
  function newPetalEventTimeline(payload) {
    const key=state.decisionGroup;
    if(!payload?.event_bindings||!['hybrid','sowing'].includes(key))return '';
    const current=selectedEventBinding(payload)?.event?.production_event_id;
    const dateText=value=>/^\d{4}-\d{2}-\d{2}$/.test(String(value||''))
      ?`${value.slice(8,10)}.${value.slice(5,7)}.${value.slice(0,4)}`:value||'дату не записано';
    const available=[];
    const cards=payload.event_bindings.filter(b=>Number.isInteger(b.season_index)&&b.event?.production_event_id)
      .sort((a,b)=>Number(b.event.harvest_season)-Number(a.event.harvest_season))
      .map(binding=>{
        const season=payload.seasons?.[binding.season_index];
        const direction=season?.directions?.find(d=>d.direction_key===key);
        if(!direction)return '';
        const rate=direction.component_assessments?.rate_expert_response||{};
        const projection=direction.component_assessments?.d2_client_projection||{};
        const m=direction.component_assessments?.rate_bipolar_2x2||{};
        const cells=key==='hybrid'
          ?[m.past?.INTERNAL_FARM_EVIDENCE,m.past?.EXTERNAL_LIBRARY_EVIDENCE,m.future?.INTERNAL_FARM_EVIDENCE,m.future?.EXTERNAL_LIBRARY_EVIDENCE]
          :['S_local','S_external','F_local','F_external'].map(k=>projection.cells?.[k]);
        const money=moneyQuadReadings(direction).filter(r=>hasMoneyValue(r.value)||r.rangeOnly).length;
        const physical=cells.filter(c=>c&&hasMoneyValue(key==='hybrid'?c.signed_t_ha:c.value_t_ha)).length;
        if(money)available.push({id:binding.event.production_event_id,season:season.season,count:money});
        const date=projection.sowing_date||{};
        const practice=key==='hybrid'
          ?`Норма: ${d1RateNumber(rate.recorded_rate,rate.recorded_rate_basis)}`
          :`Сівба: ${dateText(date.factual_single_day||date.factual_interval?.from)}`;
        const count=`${money} із 4 грошових оцінок${!money&&physical?` · ${physical} фізичних`:''}`;
        return `<button type="button" data-f03-event="${esc(binding.event.production_event_id)}" aria-current="${binding.event.production_event_id===current}" aria-label="Урожай ${esc(season.season)}, ${esc(season.crop)}. ${esc(practice)}. ${esc(count)}"><b>${esc(season.season)} · ${esc(season.crop)}</b><span>${esc(practice)}</span><em>${binding.event.production_event_id===current?'Обрана подія':'Переглянути сезон'}</em></button>`;
      }).filter(Boolean).join('');
    const nearest=available.some(item=>item.id===current)?null:available.find(item=>item.id!==current);
    const jump='';
    return cards?`<section class="е03-event-timeline" aria-label="Події цього поля для вибраної пелюстки"><div class="е03-event-timeline-head"><div><h4>Події поля</h4><p>Одна подія для всіх напрямів аналізу.</p></div>${jump}</div><div class="е03-event-timeline-scroll">${cards}</div></section>`:'';
  }
  function newMoneyAnalysisBody() {
    const f=field(),p=profile(),payload=currentPayload();
    if(!f)return '<div class="е03-empty">Виберіть поле.</div>';
    const season=selectedApiSeason(payload);
    const direction=(season?.directions||[]).find(item=>item.direction_key===state.decisionGroup)||season?.directions?.[0];
    const title=d1RateRelease(direction)?'Норма висіву':direction?.direction_label||'Виберіть пелюстку';
    const mode=['hybrid','sowing'].includes(direction?.direction_key)?petalViewPicker():'';
    const specialized=['hybrid','sowing'].includes(direction?.direction_key);
    const full=!direction?screen03StatusMarkup(true):state.petalViewMode==='HISTORICAL_PORTRAIT'?historicalPortraitMarkup(payload):specialized?`${eventEvidenceMarkupV2(direction,payload,season)}<details class="е03-new-support"><summary>Методика, джерела та уточнення даних</summary>${apiDirectionDetail(direction)}</details>`:`<section class="е03-analysis-card">${effectMarkup(direction)}${scenarioMarkup(direction)}</section><details class="е03-new-support"><summary>Факти, операції, методика та доступні дії</summary>${apiDirectionDetail(direction)}</details>`;
    return `${newPetalEventTimeline(payload)}<section class="е03-new-detail" id="е03-new-detail" aria-label="Докладний розбір активної пелюстки"><div class="е03-new-detail-head"><div><small>Деталі активної пелюстки</small><h3>${esc(title)}</h3><p>${esc(season?.season||'—')} · ${esc(season?.crop||'Культуру не визначено')}</p></div>${mode}</div>${full}</section><details class="е03-new-support"><summary>Загальний результат поля, історичний індекс і ціни</summary>${newFieldDashboard(f,p,payload)}${signedYieldMarkup()}${payload?priceCabinetHoldMarkup(payload):''}</details>`;
  }

  function eventSummaryMarkup() {
    const payload=currentPayload(),event=selectedEventBinding(payload)?.event,latest=payload?.shared_selection?.context;
    const years=(profile()?.сезони||[]).filter(r=>numeric(r.індекс)).map(r=>Number(r.рік)).filter(Number.isFinite);
    if(!payload)return '<p class="е03-selected-event-summary">Завантажуємо події поля…</p>';
    if(!event)return '<p class="е03-selected-event-summary">Обрану подію не підтверджено. Потрібно вибрати подію цього поля.</p>';
    return `<div class="е03-selected-event-summary"><span><b>${esc(event.crop)} · урожай ${esc(event.harvest_season)}</b> · сівба ${esc(event.sowing_year??'рік не визначено')}</span><span>${state.eventSelectionMode==='EXPLICIT_EVENT'?'Подію обрано вручну':'Остання завершена подія'}</span>${latest?.production_event_id&&latest.production_event_id!==event.production_event_id?`<button data-f03-event="${esc(latest.production_event_id)}">Остання завершена: ${esc(latest.harvest_season)} · ${esc(latest.crop)} →</button>`:''}${years.length?`<span class="е03-index-scope">Історичний індекс: ${Math.min(...years)}–${Math.max(...years)}</span>`:''}</div>`;
  }
  function rateReferenceBrief(rate) {
    const a=rate?.past_assessment;
    if(a?.response_extension?.central_is_capped===false)return 'Діапазон М1000 частково виходить за опору. Для цієї частини модельний штраф утримується на останній точці; всередині опори розрахунок незмінний.';
    if(a?.response_extension?.rule==='HOLD_LAST_APPROVED_KNOT')return `Відхилення норми — ${num(Math.abs(a.deviation_fraction)*100,1)}%. Модельний штраф ${num(a.loss_percent.central,2)}% утримується на останній опорній точці. Експертне припущення з низькою впевненістю.`;
    if(hasMoneyValue(a?.deviation_fraction)&&['HIGH','LOW'].includes(a.side))return `Записана норма на ${num(Math.abs(a.deviation_fraction)*100,1)}% ${a.side==='HIGH'?'вище':'нижче'} межі експертного орієнтира. Це орієнтир моделі, не рекомендована норма.`;
    if(rate?.state==='OUTSIDE_APPROVED_RESPONSE_DOMAIN')return 'Норма виходить за межі застосування моделі врожаю. Порівняння норм і оцінка витрат на насіння доступні нижче.';
    return 'Записана норма зіставляється з умовами поля; історія практики й витрати на насіння доступні окремо.';
  }
  function consultationMarkup(direction,row,season) {
    const sowing=direction.direction_key==='sowing',readings=moneyQuadReadings(direction),available=readings.filter(r=>hasMoneyValue(r.value)||r.rangeOnly||hasMoneyValue(r.physical));
    const date=row?.factual_date||(row?.factual_interval?`${row.factual_interval.from} — ${row.factual_interval.to}`:'дату не визначено');
    const rate=direction.component_assessments?.rate_expert_response;
    const practice=sowing?`Сівба ${date}. Урожай ${season.season}, ${season.crop}.`:`${d1RateNumber(rate?.recorded_rate,rate?.recorded_rate_basis)}. ${season.crop}, урожай ${season.season}.`;
    const why=sowing?(selectedD2DirectionProjection(direction)?.J?.explanation||'Відповідність строку не встановлено.'):rateReferenceBrief(rate);
    const meaning=available.length?'Підтримані оцінки наведено праворуч разом із джерелом та впевненістю. Кожна стосується окремого порівняння або сценарію.':'Числового впливу на врожай для цієї події не встановлено. Це не нульова втрата.';
    const limit=!hasMoneyValue(readings[0]?.value)&&!hasMoneyValue(readings[0]?.physical)?readings[0]?.reason:'Порівняння та модель мають власні умови застосовності. Майбутній сценарій не є підтвердженим доходом.';
    const check=sowing?'Звірити дату в джерелі та погодну прив’язку; перед висновком про строк — попередник, ґрунт і решту технології порівнюваних полів.':'Звірити одиницю норми, посівні якості насіння, строк і міжряддя. Уточнення запису та порівняння двох норм доступні в деталях нижче.';
    return `<section class="е03-analysis-card е03-consultation"><h4>Висновок для обраної події</h4><dl>${[['Що було',practice],['Чому це важливо',why],['Що показує оцінка',meaning],['Межа висновку',limit],['Що перевірити',check]].map(([k,v])=>`<div><dt>${esc(k)}</dt><dd>${esc(v||'Підстав недостатньо.')}</dd></div>`).join('')}</dl></section>`;
  }

  // ── ШІСТЬ ПОЛИЦЬ · проєкція бекенду (atoms_projection), тут нічого не рахується ──
  //
  // Рішення Власника 20.10.2026: шість повних карток замість розсипу дев'яти
  // пелюсток. Девʼять машинних ключів лишаються — картка групує їх і веде
  // до того самого розбору напряму. Жодної суми між картками: кожне грошове
  // читання стоїть окремо зі своїм сенсом і базою порівняння.
  const SHELF_STATUS_LABEL={support:'є підтверджені читання',partial:'частково встановлено',unknown:'не встановлено'};
  const SHELF_RECALC_LABEL={FRESH:'входи не змінювались',STALE_INPUTS_CHANGED:'входи змінились — потрібен перерахунок',NEVER_RECALCULATED_BY_THE_JOURNAL:'журналу перерахунку ще немає'};
  // Візуальний стандарт §2.3: службові коди (F_external, DEC-033, D2-R2-…,
  // CORE_…) не потрапляють на екран. Текст виробника лишається, коди — ні.
  function shelfPlain(text){
    return String(text??'')
      .replace(/\s*\((?:[^()]*\b(?:DEC|D\d)-[^()]*)\)/g,'')
      .replace(/\b(?:DEC|K)-?\d{2,3}\b/g,'')
      .replace(/\b[A-Z][A-Z0-9]*(?:[_-][A-Za-z0-9]+)+\b|\b[A-Za-z]+_[A-Za-z0-9_]+\b/g,'')
      .replace(/\s+([,.;:)])/g,'$1').replace(/\(\s*\)/g,'').replace(/\s{2,}/g,' ').trim();
  }
  // Короткий підпис типу грошей: перше слово з мітки бекенду («історія ·
  // діагностика» → «Історія»). Повна мітка — у підказці.
  function shelfKind(label){
    const first=String(label||'читання').split('·')[0].trim();
    return first.charAt(0).toUpperCase()+first.slice(1);
  }
  function shelfSeasonCards(payload,season){
    const pr=payload?.atoms_projection;
    if(!pr||pr.state!=='PROJECTED'||!season)return null;
    return pr.shelves_by_season?.[`${season.season}|${season.crop}`]||null;
  }
  function shelfSigned(value,unit,sign){
    // Знак бере тлумачення, не число: діагностична втрата приходить
    // величиною, а її сенс («−») — окремим полем. Нуль лишається нулем.
    if(value===null||value===undefined||!Number.isFinite(Number(value)))return null;
    const v=Number(value);
    const text=unit==='грн/га'?num(Math.abs(v),Math.abs(v)<100?2:0):num(Math.abs(v),2);
    const symbol=v===0?'':sign==='NEGATIVE'?'−':sign==='POSITIVE'?'+':v<0?'−':v>0?'+':'';
    return `${symbol}${text} ${unit}`;
  }
  function shelfTone(r){
    return r.state==='ABSENT_WITH_REASON'?'absent':r.state==='LEGITIMATE_ZERO'?'zero':r.sign==='NEGATIVE'?'minus':r.sign==='POSITIVE'?'plus':'flat';
  }
  function shelfHasNumber(r){
    return r.state!=='NOT_A_MONEY_OWNER'&&r.state!=='ABSENT_WITH_REASON'&&(shelfSigned(r.uah_per_ha,'грн/га',r.sign)||shelfSigned(r.t_ha,'т/га',r.sign));
  }
  function shelfReadingMarkup(r){
    if(r.state==='NOT_A_MONEY_OWNER')return `<li class="е03-shelf-reading owner-none"><span>${esc(r.direction_key==='water'?'Вода':'Точне управління')}</span><b>—</b><small>${esc(shelfPlain(r.why_no_number))}</small></li>`;
    const money=shelfSigned(r.uah_per_ha,'грн/га',r.sign),tonnes=shelfSigned(r.t_ha,'т/га',r.sign);
    const amount=money||tonnes||'не розраховано';
    const why=r.state==='ABSENT_WITH_REASON'?(r.why_no_number||'причину виробник не назвав'):(r.condition||'');
    return `<li class="е03-shelf-reading ${shelfTone(r)}" title="${esc(r.money_type_label||'')}"><span>${esc(shelfKind(r.money_type_label))}</span><b>${esc(amount)}</b>${money&&tonnes?`<i>${esc(tonnes)}</i>`:''}<small>${esc(shelfPlain(why).slice(0,140))}</small></li>`;
  }
  // Головне число картки: перше читання з числом, історія раніше за
  // можливість. Це вибір того, що показати першим, не сума.
  function shelfHeroReading(readings){
    const numbered=readings.filter(shelfHasNumber);
    return numbered.find(x=>/істор/i.test(x.money_type_label||''))||numbered[0]||null;
  }
  function shelfHero(r){
    if(!r)return `<div class="е03-shelf-hero empty"><b>—</b><span>грошей не розраховано</span></div>`;
    const money=shelfSigned(r.uah_per_ha,'грн/га',r.sign),tonnes=shelfSigned(r.t_ha,'т/га',r.sign);
    return `<div class="е03-shelf-hero ${shelfTone(r)}" title="${esc(r.money_type_label||'')}"><b>${esc(money||tonnes)}</b><span>${esc(shelfKind(r.money_type_label))}${money&&tonnes?` · ${esc(tonnes)}`:''}</span></div>`;
  }
  function shelfSlotMarkup(slot){
    if(!slot.applies)return `<div class="е03-shelf-slot na"><b>${esc(slot.label)}</b><i>не застосовується: ${esc(shelfPlain(slot.why_not))}</i></div>`;
    const lines=slot.lines.map(line=>{
      if(line&&typeof line==='object')return `<li>${esc(line.season)} · ${esc(line.crop||'')}: ${esc(line.assessment)} · доказів ${esc(line.evidence_count)} · читань з числом ${esc(line.money_readings_with_a_number)}${line.is_selected?' · обраний сезон':''}</li>`;
      return `<li>${esc(shelfPlain(line))}</li>`;
    }).join('');
    return `<div class="е03-shelf-slot"><b>${esc(slot.label)}</b><ul>${lines}</ul></div>`;
  }
  function shelfInstrumentMarkup(i){
    const readiness=i.is_register_only?'ще не підключений до виконання':'придатність саме для цього поля ще не перевірена';
    const role=i.role_label||i.shelf_role_label||'';
    return `<li><b>${esc(i.display_name)}</b><span>${esc(role)}${i.decision_owner&&i.shelf_role!=='DECISION'?` · рішення ухвалює полиця «${esc(i.decision_owner)}»`:''}</span><small>${esc(readiness)}${i.why?` · ${esc(shelfPlain(i.why))}`:''}</small></li>`;
  }
  // Свій вид полиці (план §7; C5): D1 — стан 2×2, D2 — дата проти вікна.
  // Лише показ уже порахованого; порожнє названо, а не намальовано.
  function shelfVisualMarkup(v){
    if(!v)return '';
    if(v.kind==='d1_grid'){
      const cell=c=>{
        if(c.state!=='NUMBER')return `<td class="е03-vis-none" title="${esc(shelfPlain(c.why_no_number||'читання немає'))}">—</td>`;
        const money=shelfSigned(c.uah_per_ha,'грн/га',c.sign),t=shelfSigned(c.t_ha,'т/га',c.sign);
        const tone=c.sign==='NEGATIVE'?'minus':c.sign==='POSITIVE'?'plus':'flat';
        return `<td class="е03-vis-${tone}">${esc(money||t)}</td>`;
      };
      return `<table class="е03-vis-grid"><thead><tr><th></th><th>минуле</th><th>майбутнє</th></tr></thead><tbody>${(v.rows||[]).map(r=>`<tr><th>${esc(r.label)}</th>${r.cells.map(cell).join('')}</tr>`).join('')}</tbody></table>`;
    }
    if(v.kind==='d2_window'){
      if(!v.window)return `<div class="е03-vis-window none"><span class="е03-chip grey">вікно сівби не встановлено</span>${v.factual?`<small>посів ${esc(v.factual.slice(8,10)+'.'+v.factual.slice(5,7))}</small>`:''}</div>`;
      const d=x=>Date.parse(x)/864e5, [a,c,ce,b]=v.window.map(d), lo=a-12, hi=b+12, pos=x=>Math.max(0,Math.min(100,(x-lo)/(hi-lo)*100));
      const f=v.factual?d(v.factual):null, fav=v.soy_weather_favourable_from?d(v.soy_weather_favourable_from):null;
      const dm=x=>x.slice(8,10)+'.'+x.slice(5,7);
      return `<div class="е03-vis-window" title="вікно ${esc(dm(v.window[0]))}–${esc(dm(v.window[3]))}, ядро ${esc(dm(v.window[1]))}–${esc(dm(v.window[2]))}">
        <div class="е03-vis-track"><i class="acc" style="left:${pos(a)}%;width:${pos(b)-pos(a)}%"></i><i class="core" style="left:${pos(c)}%;width:${Math.max(1.5,pos(ce)-pos(c))}%"></i>${fav!==null?`<i class="fav" style="left:${pos(fav)}%" title="тепло ґрунту сприятливе з ${esc(dm(v.soy_weather_favourable_from))}"></i>`:''}${f!==null?`<b style="left:${pos(f)}%"></b>`:''}</div>
        <div class="е03-vis-labels"><span>${esc(dm(v.window[0]))}</span>${f!==null?`<strong>посів ${esc(dm(v.factual))}</strong>`:'<em>дати сівби немає</em>'}<span>${esc(dm(v.window[3]))}</span></div>
        ${v.soy_cold_risk?'<span class="е03-chip amber">холодний ризик</span>':''}</div>`;
    }
    // Чотири полиці зі своїм видом (план робочого фактора, F2): лише факти
    // сезону з атомів; невідоме — «—», ніколи нуль; гроші тут не показуються.
    const n=x=>x===null||x===undefined?null:Number(x);
    if(v.kind==='rotation_seq'){
      const seq=(v.predecessors||[]).slice().reverse();
      return `<div class="е03-vis-seq">${seq.map(c=>`<span>${esc(c)}</span><i>→</i>`).join('')}<span class="now">${esc(v.crop||'—')}</span>${n(v.consecutive_years)>0?'<span class="е03-chip amber">повтор культури</span>':''}</div>`;
    }
    if(v.kind==='nutrient_bars'){
      const max=Math.max(1,...(v.applied||[]).map(a=>n(a.kg_ha)||0));
      const bars=(v.applied||[]).map(a=>{const x=n(a.kg_ha);return `<div class="е03-vis-bar"><span>${esc(a.element)}</span><div>${x===null?'':`<i style="width:${(x/max*100).toFixed(1)}%"></i>`}</div><b>${x===null?'—':esc(num(x,0))+' кг/га'}</b></div>`;}).join('');
      const meas=(v.measured||[]).map(m=>`<span class="е03-chip grey">${esc(m.label)} <b>${esc(num(m.value,m.key==='pH_KCl'?1:0))}</b></span>`).join('');
      const zones=(v.zones||[]).map(z=>`<tr><th>${esc(String(z.zone||'').replace(/^.*_?(Z\d+)$/,'$1'))}</th><td>${n(z.ph)===null?'—':esc(num(z.ph,1))}</td><td>${n(z.p)===null?'—':esc(num(z.p,0))+(z.p_method==='Olsen'?' Olsen':'')}${z.p_level?' · '+esc(z.p_level):''}</td><td>${n(z.k)===null?'—':esc(num(z.k,0))}</td></tr>`).join('');
      const zoneDate=(v.zones||[]).map(z=>z.sampled).filter(Boolean)[0];
      return `<div class="е03-vis-nutr"><small>внесено в сезоні</small>${bars}${meas?`<small>ґрунт${v.measured_zones?` · зон ${esc(v.measured_zones)}`:''}</small><div class="е03-vis-chips">${meas}</div>`:''}${zones?`<small>зони · протокол від ${esc(zoneDate||'—')}</small><table class="е03-vis-zones"><thead><tr><th></th><th>pH</th><th>P</th><th>K</th></tr></thead><tbody>${zones}</tbody></table>`:''}</div>`;
    }
    if(v.kind==='protection_events'){
      const classes=Object.entries(v.by_class||{}).map(([k,x])=>`<span class="е03-chip grey">${esc(k)} <b>${esc(x)}</b></span>`).join('');
      const moa=(v.modes_of_action||[]).map(m=>`<span class="е03-vis-moa">${esc(m)}</span>`).join('');
      return `<div class="е03-vis-prot"><div class="е03-vis-big"><b>${esc(v.events)}</b><span>обробок у сезоні</span></div><div class="е03-vis-chips">${classes}</div>${moa?`<div class="е03-vis-chips">${moa}</div>`:''}</div>`;
    }
    if(v.kind==='tillage_ops'){
      return `<div class="е03-vis-chips">${(v.operations||[]).map(o=>`<span class="е03-chip grey">${esc(o)}</span>`).join('')}${n(v.seasons_with_record)?`<small>записи обробітку: ${esc(v.seasons_with_record)} сезонів</small>`:''}</div>`;
    }
    return '';
  }
  function shelfCardMarkup(card,active){
    const readings=(card.money?.readings||[]);
    // Кожне читання показано рівно один раз: головне — великим числом,
    // ще до двох — рядками під ним, решта — у «Детальніше».
    const hero=shelfHeroReading(readings);
    const top=readings.filter(r=>r!==hero&&shelfHasNumber(r)).slice(0,2);
    const rest=readings.filter(r=>r!==hero&&!top.includes(r));
    const quiet=readings.filter(r=>!shelfHasNumber(r));
    const insights=(card.insights||[]).slice(0,3).map(ins=>`<li><p>${esc(shelfPlain(ins.sentence))}</p>${ins.risk?`<small class="risk">Ризик: ${esc(shelfPlain(ins.risk))}</small>`:''}${ins.opportunity?`<small class="chance">Можливість: ${esc(shelfPlain(ins.opportunity))}</small>`:''}</li>`).join('');
    const missing=(card.missing||[]);
    const applies=card.explanation.filter(s=>s.applies).length;
    const petals=(card.sub_petals||[]).map(p=>`<button type="button" class="е03-shelf-petal" data-f03-shelf="${esc(p.direction_key)}" aria-pressed="${p.direction_key===state.decisionGroup}">${esc(p.label)}</button>`).join('');
    return `<article class="е03-shelf-card ${esc(card.status)} ${active?'is-active':''}" data-shelf="${esc(card.shelf_key)}">
      <header><h4>${esc(card.label)}</h4><span class="е03-shelf-status ${esc(card.status)}">${esc(SHELF_STATUS_LABEL[card.status]||card.status)}</span></header>
      <div class="е03-shelf-top">${shelfHero(hero)}<div class="е03-shelf-assess"><b>${esc(card.assessment_label||'не встановлено')}</b><em title="Кількість записів доказу на цій полиці. Це НЕ гривні.">${esc(card.evidence_count)} доказів</em></div></div>
      ${shelfVisualMarkup(card.visual)}
      ${top.length?`<ul class="е03-shelf-readings">${top.map(shelfReadingMarkup).join('')}</ul>`:''}
      <div class="е03-shelf-chips">${quiet.length?`<span class="е03-chip grey">${esc(quiet.length)} без числа</span>`:''}${missing.length?`<span class="е03-chip amber">бракує ${esc(missing.length)}</span>`:''}${(card.insights||[]).length?`<span class="е03-chip green">інсайтів ${esc(card.insights.length)}</span>`:''}</div>
      <div class="е03-shelf-petals">${petals}</div>
      <details class="е03-shelf-more"><summary>Детальніше</summary>
        <section><h5>Гроші полиці · кожне читання окремо</h5>${rest.length?`<ul class="е03-shelf-readings">${rest.map(shelfReadingMarkup).join('')}</ul>`:readings.length?'<p class="е03-shelf-none">Усі читання показано вище.</p>':'<p class="е03-shelf-none">Грошових читань немає. Це не нуль — читання не розраховано.</p>'}</section>
        <section class="е03-shelf-insights"><h5>Інсайти</h5>${insights?`<ul>${insights}</ul>`:'<p class="е03-shelf-none">Бракує тлумачень із доказом.</p>'}</section>
        <section><h5>Пояснення · ${applies} із ${card.explanation.length} слотів</h5>${card.explanation.map(shelfSlotMarkup).join('')}</section>
        <section><h5>Чого бракує · ${missing.length}</h5>${missing.length?`<ul class="е03-shelf-missing">${missing.slice(0,10).map(m=>`<li><b>${esc(shelfPlain(m.label))}</b>${m.what_to_do?`<small>${esc(shelfPlain(m.what_to_do))}</small>`:''}${m.consequence?`<small>${esc(shelfPlain(m.consequence))}</small>`:''}</li>`).join('')}</ul>`:'<p class="е03-shelf-none">Названих прогалин немає.</p>'}</section>
        <section><h5>Можливі інструменти · ${(card.instruments||[]).length} · не припис</h5><ul class="е03-shelf-instruments">${(card.instruments||[]).map(shelfInstrumentMarkup).join('')}</ul></section>
      </details>
      <button type="button" class="е03-shelf-open" data-f03-shelf="${esc(card.main_direction_key)}">Розбір напряму →</button>
    </article>`;
  }
  function shelfVersionMarkup(payload,p){
    const pr=payload?.atoms_projection||{},rec=pr.recalculation||{},last=rec.last||null;
    const archived=payload?.assessment_revision?.recorded_at||null;
    const when=last?.recalculated_at||archived;
    const label=last?.label||'оцінка збережена автоматично при відкритті когорти';
    const flag=rec.state||'NEVER_RECALCULATED_BY_THE_JOURNAL';
    const changed=(rec.changed_since_last||[]).join(', ');
    const contour=p?outline(p):'';
    const service=`${label} · знімок ${payload?.data_snapshot_id||'—'} · ${pr.atom_count??'—'} атомів · ${pr.interpretation_count??'—'} тлумачень`;
    return `<div class="е03-shelf-version ${esc(String(flag).toLowerCase())}" title="${esc(service)}"><div class="е03-shelf-contour" aria-label="Міні-контур поля">${contour}</div><b>Розраховано станом на ${esc(when?String(when).slice(0,16).replace('T',' '):'— не записано')}</b><em class="е03-shelf-flag">${esc(SHELF_RECALC_LABEL[flag]||flag)}${changed?`: ${esc(changed)}`:''}</em><small>Гроші полиць не додаються ні в рядок, ні в підсумок</small></div>`;
  }
  function shelfCardsMarkup(payload,season,p){
    const cards=shelfSeasonCards(payload,season);
    if(!cards){
      const why=payload?.atoms_projection?.why;
      return `<section class="е03-shelves"><p class="е03-shelves-hold">Шість полиць для цього сезону не спроєктовано${why?`: ${esc(shelfPlain(why))}`:''}. Девʼять напрямів доступні в схемі нижче.</p></section>`;
    }
    return `<section class="е03-shelves" aria-label="Шість полиць поля">${shelfVersionMarkup(payload,p)}<div class="е03-shelf-grid">${cards.map(c=>shelfCardMarkup(c,c.direction_keys.includes(state.decisionGroup))).join('')}</div></section>`;
  }
  function newWorkspace() {
    if(state.tab!=='money')return '';
    const f=field(), visible=sortedFields(), position=visible.findIndex(x=>x.id===state.field);
    const fieldHead=(f?recalcBannerMarkup(currentPayload()):'')+(f?`<div class="е03-new-title"><div><h2>Поле ${esc(f.н)}</h2><p>${num(f.га,1)} га · ${esc(f.масив||'')} · ${esc(typeLabel(f.тип))}</p>${eventSummaryMarkup()}</div><div class="е03-field-nav" aria-label="Швидке порівняння полів"><button data-f03-step="-1" ${position<=0?'disabled':''}>←</button><span>${position<0?'—':`${position+1} / ${visible.length}`}</span><button data-f03-step="1" ${position<0||position===visible.length-1?'disabled':''}>→</button></div></div>`:'');
    const payload=currentPayload();
    // Шість карток — перше, що бачить консультант; схема дев'яти напрямів
    // лишається в DOM (ключі, тести, навігація не змінюються), але згорнута.
    // Звіт складається з «Фактора поля» (DEC-101): та сама картка поля, що й у робочому просторі (вбудовується після
    // малювання — ensureFieldFactor); старі полиці лишаються запасом, якщо картки на сторінці немає.
    const fpField=payload?.canonical_field_id||state.field;
    const shelves=!payload?'':(typeof ФП!=='undefined'&&fpField)?`<section class="е03-фп" data-fp-field="${esc(fpField)}"><p class="е03-shelves-hold">Читаю «Фактор поля»…</p></section>`:shelfCardsMarkup(payload,selectedApiSeason(payload),profile());
    const graph=payload?`<details class="е03-nine-scheme"><summary>Схема девʼяти напрямів і розбір обраного</summary>${screen03DecisionGraph('new')}</details>`:screen03StatusMarkup();
    return `<section class="е03-new-workspace" data-screen03-new="1">${fieldHead}${workTabs(true)}<div class="е03-new-main ${state.fieldListCollapsed?'is-field-list-collapsed':''}">${newFieldNavigator()}<main class="е03-new-focus" data-context="${esc(JSON.stringify([state.field,state.decisionGroup,selectedEventBinding()?.event?.production_event_id,state.petalViewMode]))}">${shelves}${graph}<section class="е03-new-analysis">${newMoneyAnalysisBody()}</section><details class="е03-new-support"><summary>Збережені оцінки, оновлення та експорт</summary>${assessmentHistoryMarkup()}</details></main></div></section>`;
  }
  function revealSelectedTimeline(root) {
    const timeline=root?.querySelector('.е03-event-timeline-scroll');
    const active=timeline?.querySelector('[aria-current="true"]');
    if(!active)return;
    const left=active.offsetLeft;
    if(left<timeline.scrollLeft||left+active.offsetWidth>timeline.scrollLeft+timeline.clientWidth)
      timeline.scrollLeft=Math.max(0,left-12);
  }
  function dossier() {
    const f=field(); if(!f)return `<section id="е03-dossier" class="е03-panel е03-empty"><h2>${state.fieldRequestProblem?.state==='AMBIGUOUS'?'Номер поля неоднозначний':'Поле за посиланням не знайдено'}</h2><p>${state.fieldRequestProblem?`Запитане поле: ${esc(state.fieldRequestProblem.reference)}. `:''}Виберіть потрібне поле зі списку.</p></section>`;
    const visible=sortedFields(), position=visible.findIndex(x=>x.id===f.id);
    const p=profile();
    const deep=pilotEligible(f);
    const evidence=deep && p?.покриття ? `${num(p.покриття.виміряно)} із ${num(p.покриття.з)} сигналів виміряно` : profileLevel(f).label;
    const body=!p?`<div class="е03-empty">${Ф04.збій?.поле===f.id?`Не вдалося завантажити профіль: ${esc(Ф04.збій.чому)}`:'Завантажуємо доступні дані поля…'}</div>`
      : state.tab==='nature'?combined(f,p,'nature')
      : state.tab==='practice'?`${signedYieldMarkup()}${combined(f,p,'practice')}`
      : state.tab==='factors'?`${signedYieldMarkup()}${currentPayload()?apiDirectionDetail((selectedApiSeason()?.directions||[]).find(item=>item.direction_key===state.decisionGroup)||selectedApiSeason()?.directions?.[0]):screen03StatusMarkup(true)}${факториДетально(f,p)}`
      : groupedMoney(f,p);
    const tabs=workTabs();
    const handoff=state.tab==='money'&&state.handoff?`<div class="е03-handoff"><b>Місток до наступного екрана</b><p>Для вибраного поля уточнити конкретний захід, зону його застосування, повні витрати й локальний відгук. Лише тоді порівняти чистий ефект із варіантом адаптації або зменшення інтенсивності. Екран 05 ще не реалізовано.</p></div>`:'';
    const nextLabel=state.tab==='nature'?'До результату й практики →':state.tab==='practice'?'До факторів →':state.tab==='factors'?'До грошей і рішень →':'Що потрібно для 05 →';
    const bottom=`<div class="е03-bottom"><p>Поле → доступні шари → фактори й межі висновку → рішення. Планування та зонування ще не починаємо.</p><button class="е03-primary" data-f03-next="1">${nextLabel}</button></div>`;
    return `<section class="е03-panel е03-dossier" id="е03-dossier" ${state.tab==='nature'&&state.reserveProfileHeight?`style="min-height:${Math.ceil(state.reserveProfileHeight)}px"`:''}><div class="е03-field-head"><div class="е03-field-icon">⌗</div><div><h2>Поле ${esc(f.н)}</h2><div class="е03-field-sub">${num(f.га,1)} га · ${esc(f.масив||'')} ${tag(typeLabel(f.тип),f.тип==='СВ'||f.тип==='ВН'?'high':'')}</div></div>${fieldListToggleMarkup('field')}<div class="е03-field-nav" aria-label="Швидке порівняння полів"><button data-f03-step="-1" ${position<=0?'disabled':''} aria-label="Попереднє поле">←</button><span>${position<0?'—':`${position+1} / ${visible.length}`}</span><button data-f03-step="1" ${position<0||position===visible.length-1?'disabled':''} aria-label="Наступне поле">→</button></div><div class="е03-evidence"><strong>${evidence}</strong><span>${deep?'Модель і правила позначені окремо':'Глибина визначається наявними шарами'}</span></div></div>${tabs}${assessmentHistoryMarkup()}<div class="е03-tab-body" role="tabpanel">${body}${handoff}</div>${bottom}</section>`;
  }
  function passportMarkup(passport) {
    if (!passport || !Array.isArray(passport["\u043e\u0445\u043e\u043f\u043b\u0435\u043d\u043d\u044f"])) return '';
    const asText = value => esc(value == null ? '' : String(value));
    const cleanGrain = value => String(value || '')      .replace('\u043f\u043e\u043b\u0435; \u0433\u043b\u0438\u0431\u0438\u043d\u0430 \u0434\u0430\u043d\u0438\u0445, \u043d\u0435 \u0432\u0438\u0434\u0438\u043c\u0438\u0439 universe', '\u043f\u043e\u043b\u0435; \u0433\u043b\u0438\u0431\u0438\u043d\u0430 \u0434\u0430\u043d\u0438\u0445; \u0432\u0441\u0456 \u043f\u043e\u043b\u044f \u0437\u0430\u043b\u0438\u0448\u0430\u044e\u0442\u044c\u0441\u044f \u0432\u0438\u0434\u0438\u043c\u0438')
      .replace('\u043d\u0435 \u0432\u0438\u0434\u0438\u043c\u0438\u0439 universe', '\u0433\u043b\u0438\u0431\u0438\u043d\u0430 \u0434\u0430\u043d\u0438\u0445; \u0432\u0441\u0456 \u043f\u043e\u043b\u044f \u0437\u0430\u043b\u0438\u0448\u0430\u044e\u0442\u044c\u0441\u044f \u0432\u0438\u0434\u0438\u043c\u0438')
      .replace('all-season subset', '\u043f\u0456\u0434\u043d\u0430\u0431\u0456\u0440 \u043f\u043e\u043b\u0456\u0432 \u0437 \u043f\u043e\u0432\u043d\u0438\u043c\u0438 \u0437\u0430\u043f\u0438\u0441\u0430\u043c\u0438 \u0437\u0430 \u0432\u0441\u0456 \u0437\u0430\u0432\u0435\u0440\u0448\u0435\u043d\u0456 \u0441\u0435\u0437\u043e\u043d\u0438');
    const coverage = passport["\u043e\u0445\u043e\u043f\u043b\u0435\u043d\u043d\u044f"].map(item =>
      `<li><strong>${asText(item["\u043d\u0430\u0437\u0432\u0430"])}</strong><b>${asText(item["\u0437\u043d\u0430\u0447\u0435\u043d\u043d\u044f"])}</b>${item["\u0437\u0435\u0440\u043d\u043e"] ? `<small>${asText(cleanGrain(item["\u0437\u0435\u0440\u043d\u043e"]))}</small>` : ''}</li>`
    ).join('');
    const layers = Array.isArray(passport["\u0448\u0430\u0440\u0438"])
      ? passport["\u0448\u0430\u0440\u0438"].map(asText).join(' \u00b7 ') : '';
    const clientCoverage = passport["\u043e\u0445\u043e\u043f\u043b\u0435\u043d\u043d\u044f"].slice(0, 4).map(item =>
      `<span>${asText(item["\u043d\u0430\u0437\u0432\u0430"])} <b>${asText(item["\u0437\u043d\u0430\u0447\u0435\u043d\u043d\u044f"])}</b></span>`
    ).join('<i aria-hidden="true">\u00b7</i>');
    const compactValue = item => String(item?.["\u0437\u043d\u0430\u0447\u0435\u043d\u043d\u044f"] || '').match(/\d[\d\s\u00a0]*\/\s*\d+/)?.[0] || '';
    const compactCoverage = [
      ['\u0456\u0441\u0442\u043e\u0440\u0456\u044f \u0432\u0440\u043e\u0436\u0430\u0439\u043d\u043e\u0441\u0442\u0456', compactValue(passport["\u043e\u0445\u043e\u043f\u043b\u0435\u043d\u043d\u044f"][1])],
      ['\u043f\u043e\u0433\u043b\u0438\u0431\u043b\u0435\u043d\u0456 \u0434\u0430\u043d\u0456', compactValue(passport["\u043e\u0445\u043e\u043f\u043b\u0435\u043d\u043d\u044f"][3])]
    ].filter(([, value]) => value).map(([label, value]) =>
      '<span>' + asText(label) + ' <b>' + asText(value) + '</b></span>'
    ).join('<i aria-hidden="true">\u00b7</i>');
    const expanded = '<div class="ff-screen-data-details"><p>' + layers + '</p><ul>' + coverage + '</ul>' +
      (passport["\u043f\u0435\u0440\u0456\u043e\u0434"] ? '<p><strong>\u041f\u0435\u0440\u0456\u043e\u0434:</strong> ' + asText(passport["\u043f\u0435\u0440\u0456\u043e\u0434"]) + '</p>' : '') +
      (passport["\u043f\u043e\u0445\u043e\u0434\u0436\u0435\u043d\u043d\u044f"] ? '<p><strong>\u041f\u043e\u0445\u043e\u0434\u0436\u0435\u043d\u043d\u044f:</strong> ' + asText(passport["\u043f\u043e\u0445\u043e\u0434\u0436\u0435\u043d\u043d\u044f"]) + '</p>' : '') +
      (passport["\u043c\u0435\u0436\u0430"] ? '<p><strong>\u041c\u0435\u0436\u0430:</strong> ' + asText(passport["\u043c\u0435\u0436\u0430"]) + '</p>' : '') + '</div>';
    return '<section class="ff-screen-data-passport-wrap" data-screen03-passport="1"><details class="\u043503-panel ff-screen-data-passport"><summary class="ff-screen-data-line"><strong>\u0414\u0430\u043d\u0456:</strong><span class="ff-screen-data-coverage">' + compactCoverage + '</span><span class="ff-screen-data-more">\u0414\u0435\u0442\u0430\u043b\u044c\u043d\u0456\u0448\u0435</span></summary>' + expanded + '</details></section>';
  }
  function render(d) {
    source=d;
    const fieldInUrl=new URLSearchParams(location.search).get('поле');
    if(fieldInUrl) {
      const resolved=resolveFieldReference(fieldInUrl,allFields());
      if(resolved.state!=='RESOLVED') {
        resetFieldContext(null);state.fieldRequestProblem=resolved;state.fieldListCollapsed=false;
      } else {
        if(resolved.id!==state.field) {
          const requestedEvent=new URLSearchParams(location.search).get('подія');
          resetFieldContext(resolved.id);state.tab='nature';
          if(requestedEvent!==null){state.eventSelectionMode='EXPLICIT_EVENT';state.selectedEventId=requestedEvent;}
          if(!sortedFields().some(f=>f.id===state.field)) {
            state.type='all';state.query='';state.soil=false;state.operations=false;
          }
        }
        if(fieldInUrl!==resolved.id)remember();
      }
    } else if(!allFields().some(x=>x.id===state.field)) {
      resetFieldContext((pilotFields().slice().sort((a,b)=>(b.з_оцінкою||0)-(a.з_оцінкою||0))[0]||allFields()[0])?.id||null);
    }
    const eventInUrl=new URLSearchParams(location.search);
    if(eventInUrl.has('подія')){state.eventSelectionMode='EXPLICIT_EVENT';state.selectedEventId=eventInUrl.get('подія');}
    const gate=d.вхід_03 || {};
    const productCount=Number(gate.поля_продукту ?? allFields().length);
    const yieldHistoryCount=Number(gate.поля_з_історією_врожайності ?? historyFields().length);
    const historyCount=Number(gate.ядро_індексу_й_типу ?? (d.лічба||{}).когорта ?? 0);
    const pilotCount=Number(gate.поглиблений_профіль ?? pilotFields().length);
    const strictCount=Number(gate.основні_блоки_всі_сезони ?? 0);
    const screen = {питання:'',назва:'Фактор поля',підказка:'Що обмежує поле, що можна змінити і як оцінити рішення.',
      праворуч:`<span class="е03-heading-meta">${esc(С.дані?.господарство?.назва||'Господарство')}<br><small>Усі завершені сезони історії</small></span>`,
      паспорт_даних:{назва:'Дані екрана',шари:['реєстр усіх полів', 'історія врожайності', 'лабораторний протокол ґрунту', 'часткова операційна історія', 'погода як сезонний контекст', 'похідні осі поля зі статусами'],охоплення:[{назва:'усі поля продукту',значення:`${productCount} ${fieldWord(productCount)}`,зерно:'поле; знаменник — реєстр продукту'},{назва:'є історія врожайності',значення:`${yieldHistoryCount} / ${productCount} ${fieldWord(productCount)}`,зерно:'поле; знаменник — усі поля продукту'},{назва:'ядро індексу й типу',значення:`${historyCount} / ${yieldHistoryCount} ${fieldWord(yieldHistoryCount)}`,зерно:'поле; знаменник — поля з історією врожайності'},{назва:'поглиблений профіль',значення:`${pilotCount} / ${productCount} ${fieldWord(productCount)} · ${num(gate.га_поглибленого_профілю,1)} га`,зерно:'поле; глибина даних, не видимий universe'},{назва:'основні блоки щосезону',значення:`${strictCount} / ${productCount} ${fieldWord(productCount)}`,зерно:'поле; суворий all-season subset'}],період:'усі зібрані сезони кожного поля',походження:'профіль поля з вимірами, записами та похідними осями; кожен сигнал має власний статус',межа:'відсутній шар обмежує лише залежний від нього висновок. Поглиблений профіль потребує історії, лабораторного ґрунту й часткової операційної історії; це не повний журнал',зріз:С.дані?.зріз || null},
      без_охоплення:true,без_містка:true,
      стрічка:`<div class="е03-context"><div class="е03-context-card weather"><i>☁</i><div><b>Погода</b><p>Сезонний контекст. До умов пристосовуємось.</p></div></div><div class="е03-context-card tech"><i>⚙</i><div><b>Технологія</b><p>Сівозміна, живлення, захист, обробіток і сівба.</p></div></div><div class="е03-context-card soil"><i>♧</i><div><b>Ґрунт</b><p>Властивості поля й поточний стан ґрунту перевіряємо окремо.</p></div></div></div>`,
       основне:state.tab==='money'?newWorkspace():`<div class="е03-body ${state.fieldListCollapsed?'is-field-list-collapsed':''}">${matrix()}${dossier()}<div class="е03-footer">03 · Фактор поля · робочі дані господарства<span>Сигнал → перевірка → сценарій, не автоматична причинність</span></div></div>`};
    screen["\u043e\u0441\u043d\u043e\u0432\u043d\u0435"] = passportMarkup(screen["\u043f\u0430\u0441\u043f\u043e\u0440\u0442_\u0434\u0430\u043d\u0438\u0445"]) + screen["\u043e\u0441\u043d\u043e\u0432\u043d\u0435"];
    return screen;
  }
  function repaint() {
    if(С.екран!=='03')return;
    const host=document.getElementById('екран');
    const top=host?.scrollTop||0;
    const listTop=host?.querySelector('.е03-table-scroll')?.scrollTop||0;
    малювати();
    if(host){host.scrollTop=top;const list=host.querySelector('.е03-table-scroll');if(list)list.scrollTop=listTop;}
  }
  function refreshRows(resetList=false) {
    const host=document.getElementById('екран');
    const target=host?.querySelector('#е03-rows');
    if(!host)return;
    const top=host.scrollTop;
    const listTop=resetList?0:target?.querySelector('.е03-table-scroll')?.scrollTop||0;
    if(target)target.innerHTML=rows();
    const list=target?.querySelector('.е03-table-scroll');
    if(list)list.scrollTop=listTop;
    const newList=host.querySelector('.е03-new-field-scroll');
    if(newList)newList.innerHTML=newFieldRows();
    const newFoot=host.querySelector('.е03-new-fields-foot');
    if(newFoot)newFoot.innerHTML=`<b>${sortedFields().length}</b> із ${allFields().length} полів`;
    host.querySelectorAll('[data-f03-type]').forEach(control=>{control.value=state.type;});
    host.querySelectorAll('[data-f03-soil]').forEach(control=>control.setAttribute('aria-pressed',String(state.soil)));
    host.querySelectorAll('[data-f03-operations]').forEach(control=>control.setAttribute('aria-pressed',String(state.operations)));
    const quickNav=host.querySelector('.е03-new-title .е03-field-nav');
    if(quickNav){const visible=sortedFields(),position=visible.findIndex(f=>f.id===state.field);
      quickNav.querySelector('span').textContent=position<0?'—':`${position+1} / ${visible.length}`;
      quickNav.querySelector('[data-f03-step="-1"]').disabled=position<=0;
      quickNav.querySelector('[data-f03-step="1"]').disabled=position<0||position===visible.length-1;}
    host.scrollTop=top;
  }
  function revealSelectedInNavigator() {
    const host=document.getElementById('екран');
    const list=host?.querySelector('.е03-matrix-panel .е03-table-scroll');
    const selected=list?.querySelector('tr[data-f03-row][aria-selected="true"]');
    if(!list||!selected)return;
    const target=selected.offsetTop-(list.clientHeight-selected.offsetHeight)/2;
    list.scrollTop=Math.max(0,target);
  }
  function keepSelectionInFilter() {
    const visible=sortedFields();
    if(visible.length && !visible.some(f=>f.id===state.field))selectField(visible[0].id);
  }
  function refreshProfile() {
    if(С.екран!=='03')return;
    const host=document.getElementById('екран');
    const current=host?.querySelector('#е03-dossier');
    if(!host||(!current&&!host.querySelector('[data-screen03-new]')))return;
    if(state.tab==='nature' && current?.querySelector('.е03-combined'))
      state.reserveProfileHeight=Math.max(state.reserveProfileHeight,current.getBoundingClientRect().height);
    const top=host.scrollTop;
    const workspace=host.querySelector('[data-screen03-new]');
    if(workspace){
      // Keep the 133-field navigator mounted: replacing it on every selection
      // caused the entire left side to blink while the API was loading.
      const template=document.createElement('template');template.innerHTML=newWorkspace();
      const next=template.content.firstElementChild;
      const oldTitle=workspace.querySelector('.е03-new-title'),newTitle=next?.querySelector('.е03-new-title');
      if(oldTitle&&newTitle)oldTitle.replaceWith(newTitle);
      const oldFocus=workspace.querySelector('.е03-new-focus'),newFocus=next?.querySelector('.е03-new-focus');
      if(oldFocus&&newFocus){
        const previousTimeline=oldFocus.querySelector('.е03-event-timeline-scroll')?.scrollLeft||0;
        if(oldFocus.dataset.context===newFocus.dataset.context){
          const disclosureKey=node=>{const parts=[];for(let n=node;n&&n!==oldFocus&&n!==newFocus;n=n.parentElement)if(n.tagName==='DETAILS')parts.unshift(n.querySelector(':scope > summary')?.textContent||'');return parts.join('|');};
          const opened=new Set([...oldFocus.querySelectorAll('details[open]')].map(disclosureKey));
          newFocus.querySelectorAll('details').forEach(node=>{node.open=opened.has(disclosureKey(node));});
        }
        oldFocus.replaceWith(newFocus);
        const timeline=newFocus.querySelector('.е03-event-timeline-scroll');
        if(timeline){timeline.scrollLeft=previousTimeline;revealSelectedTimeline(newFocus);}
      }
      workspace.querySelectorAll('.е03-new-field-scroll [data-f03-field]').forEach(row=>
        row.setAttribute('aria-current',String(row.dataset.f03Field===state.field)));
    }
    if(current)current.outerHTML=dossier();
    ensureEventAnalytics();
    ensureFieldFactor();
    syncFieldStatusStrip();
    host.scrollTop=top;
    if(state.field && !profile() && Ф04.вантажиться!==state.field && Ф04.збій?.поле!==state.field)
      підтягнути_профіль(state.field);
  }
  function selectField(id) {
    if(state.field===id)return;
    resetFieldContext(id);
    remember();
    const host=document.getElementById('екран');
    host?.querySelectorAll('[data-f03-row]').forEach(row=>{
      const selected=row.dataset.f03Row===id;
      if(selected)row.setAttribute('aria-selected','true');else row.removeAttribute('aria-selected');
      row.querySelector('.е03-row')?.setAttribute('aria-current',String(selected));
      const link=row.querySelector('.е03-link');if(link)link.textContent=selected?'Вибрано':'Профіль →';
    });
    refreshProfile();
    loadScreen03(id);
  }
  function stepField(delta) {
    const visible=sortedFields(),index=visible.findIndex(f=>f.id===state.field);
    const next=visible[index+delta];
    if(next)selectField(next.id);
  }
  function remember() {const p=new URLSearchParams(location.search);p.set('екран','03');if(state.field)p.set('поле',state.field);if(state.eventSelectionMode==='EXPLICIT_EVENT')p.set('подія',state.selectedEventId||'');else p.delete('подія');history.replaceState(null,'',`${location.pathname}?${p}`);}
  function afterRender() {
    if(state.field && !profile() && Ф04.вантажиться!==state.field && Ф04.збій?.поле!==state.field) підтягнути_профіль(state.field);
    revealSelectedInNavigator();
    revealSelectedTimeline(document.getElementById('екран'));
    ensureEventAnalytics();
    ensureFieldFactor();
    syncFieldStatusStrip();
    if(state.field)loadScreen03(state.field);
    if(state.bound)return;
    state.bound=true;
    const host=document.getElementById('екран');
    host.addEventListener('submit',e=>{if(С.екран==='03'){submitD1RatePair(e);submitD1RateFact(e);}});
    host.addEventListener('click',e=>{
      if(С.екран!=='03')return;
      const b=e.target.closest('[data-f03-recalc],[data-f03-open-tool],[data-f03-export],[data-f03-refresh],[data-f03-history],[data-f03-revision],[data-f03-current],[data-f03-event],[data-f03-view],[data-f03-field],[data-f03-step],[data-f03-tab],[data-f03-factor-tab],[data-f03-season],[data-f03-api-season],[data-f03-group],[data-f03-child],[data-f03-action],[data-f03-soil],[data-f03-operations],[data-f03-reading],[data-f03-next],[data-f03-list-toggle],[data-f03-jump-factors]');
      if(!b)return;
      if(b.dataset.f03OpenTool){
        const detail=host.querySelector('#е03-new-detail');
        const target=detail?.querySelector(b.dataset.f03OpenTool==='pair'?'[data-d1-pair-form]':'[data-d1-rate-fact]');
        if(target){for(let n=target.parentElement;n&&n!==detail;n=n.parentElement)if(n.tagName==='DETAILS')n.open=true;target.scrollIntoView({behavior:'smooth',block:'center'});}
      }
      else if(b.dataset.f03Export){downloadSelectedAssessment();}
      else if(b.dataset.f03Recalc){startRecalc();}
      else if(b.dataset.f03Refresh){refreshAssessment();}
      else if(b.dataset.f03History){loadAssessmentHistory();}
      else if(b.dataset.f03Revision){refreshAssessment(b.dataset.f03Revision);}
      else if(b.dataset.f03Field){selectField(b.dataset.f03Field);}
      else if(b.dataset.f03Step){stepField(Number(b.dataset.f03Step));}
      else if(b.dataset.f03Tab){if(state.assessmentRevision&&b.dataset.f03Tab!=='money')refreshAssessment();state.tab=b.dataset.f03Tab;state.handoff=false;repaint();}
      else if(b.dataset.f03FactorTab){state.factorTab=b.dataset.f03FactorTab;refreshProfile();}
      else if(b.dataset.f03Season){synchronizeFromFactorSeason(b.dataset.f03Season,b.dataset.f03Crop);state.decisionAction=null;refreshProfile();}
      else if(b.dataset.f03ApiSeason){synchronizeFromFactorSeason(b.dataset.f03ApiSeason,b.dataset.f03ApiCrop);selectedApiSeason();state.decisionAction=null;remember();refreshProfile();}
      else if(b.dataset.f03Current){state.eventSelectionMode='AUTO_LATEST_TERMINAL';state.selectedEventId=null;selectedApiSeason();remember();refreshProfile();}
      else if(b.dataset.f03Event){state.eventSelectionMode='EXPLICIT_EVENT';state.selectedEventId=b.dataset.f03Event;state.petalViewMode='SEASON';selectedApiSeason();state.decisionAction=null;remember();refreshProfile();}
      else if(b.dataset.f03View){state.petalViewMode=b.dataset.f03View;refreshProfile();}
      else if(b.dataset.f03Shelf){
        // Картка полиці веде до того самого розбору напряму, що й пелюстка.
        state.decisionGroup=b.dataset.f03Shelf;state.decisionChild=null;state.decisionAction=null;refreshProfile();
        setTimeout(()=>host.querySelector('#е03-new-detail')?.scrollIntoView({behavior:'smooth',block:'start'}),60);
      }
      else if(b.dataset.f03Group){state.decisionGroup=b.dataset.f03Group;state.decisionChild=null;state.decisionAction=null;refreshProfile();}
      else if(b.dataset.f03Child){state.decisionChild=b.dataset.f03Child;refreshProfile();}
      else if(b.dataset.f03Action){state.decisionAction=b.dataset.f03Action;refreshProfile();}
      else if(b.dataset.f03Soil){state.soil=!state.soil;b.setAttribute('aria-pressed',String(state.soil));refreshRows(true);keepSelectionInFilter();refreshProfile();}
      else if(b.dataset.f03Operations){state.operations=!state.operations;b.setAttribute('aria-pressed',String(state.operations));refreshRows(true);keepSelectionInFilter();refreshProfile();}
      else if(b.dataset.f03Reading){state.reading=!state.reading;repaint();}
      else if(b.dataset.f03JumpFactors){host.querySelector('#е03-new-detail')?.scrollIntoView({behavior:'smooth',block:'start'});}
      else if(b.dataset.f03ListToggle){
        state.fieldListCollapsed = !state.fieldListCollapsed;
        try { sessionStorage.setItem(fieldListStorageKey, state.fieldListCollapsed ? '1' : '0'); }
        catch (_) { /* Toggle remains usable when storage is unavailable. */ }
        repaint();
      }
      else if(b.dataset.f03Next){
        if(state.tab==='nature')state.tab='practice';
        else if(state.tab==='practice')state.tab='factors';
        else if(state.tab==='factors')state.tab='money';
        else state.handoff=!state.handoff;
        repaint();
      }
    });
    host.addEventListener('change',e=>{if(С.екран!=='03')return;if(e.target.matches('[data-f03-type]')){state.type=e.target.value;refreshRows(true);keepSelectionInFilter();refreshProfile();}});
    host.addEventListener('input',e=>{if(С.екран!=='03'||!e.target.matches('[data-f03-query]'))return;state.query=e.target.value;refreshRows(true);});
  }
  window.addEventListener('focus',checkAssessmentFreshness);
  if(typeof window.setInterval==='function')window.setInterval(()=>{if(typeof document==='undefined'||!document.hidden)checkAssessmentFreshness();},60000);
  window.addEventListener('storage',event=>{
    if(event.key!=='fieldfactor-price-revision'||!event.newValue)return;
    try {
      const revision=JSON.parse(event.newValue);
      const farm=new URLSearchParams(location.search).get('господарство');
      if(!farm||revision.farm!==farm)return;
      screen03Cache.clear();
      if(state.field&&!state.assessmentRevision)refreshAssessment();
    } catch (_) { /* чужий або пошкоджений browser event не є даними Screen 03 */ }
  });
  return {render,afterRender,refreshProfile};
})();
