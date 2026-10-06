'use strict';
/* Новий 03: один польовий маршрут. Вхідні дані — наявний екран 04 і
   окремий /api/звіт-профіль; старі екрани не перераховуються. */
window.Фактор03 = (() => {
  const params = new URLSearchParams(location.search);
  const state = {
    field: params.get('поле') || 'поле №124 бази', tab: 'profile',
    type: 'all', query: '', soil: true, operations: true,
    reading: false, handoff: false, reserveProfileHeight: 0,
    decisionGroup: 'nutrition', decisionChild: null, fieldListCollapsed: false,
    bound: false,
  };
  let source = null;
  const types = {СВ:'Стабільно високі', ВН:'Високі нестабільні', СН:'Стабільно низькі', НН:'Низькі нестабільні'};
  const axisNames = {
    water:'Вода', physics:'Фізика', relief:'Рельєф', acidity:'Кислотність',
    limiting_elements:'Елементи', organic_matter:'Органіка', zone_uniformity:'Однорідність',
    rotation:'Сівозміна', nutrition:'Живлення', protection:'Захист',
    tillage:'Обробіток', sowing:'Сівба',
  };
  // Screen 03 decision map is a catalogue, not an attribution of the field gap.
  // A child receives money only after a field-specific net-effect calculation.
  const decisionGroups = [
    {key:'hybrid',label:'Культура і гібрид',domains:['weather','technology','soil'],axes:['rotation'],children:['Відповідність культури полю','Підбір гібриду / сорту','Група стиглості']},
    {key:'sowing',label:'Сівба',domains:['weather','technology'],axes:['sowing'],children:['Строк сівби','Норма висіву','Глибина й рівномірність']},
    {key:'nutrition',label:'Система живлення',domains:['technology','soil'],axes:['nutrition','limiting_elements'],children:['Азот N','Фосфор P','Калій K','Магній Mg','Сірка S']},
    {key:'rotation',label:'Ротація',domains:['technology','soil'],axes:['rotation'],children:['Черговість культур','Попередник']},
    {key:'protection',label:'Система захисту',domains:['technology','soil'],axes:['protection'],children:['Антирезистентна стратегія','Гербіцидна програма','Фунгіцидна програма','Інсектицидна програма']},
    {key:'tillage',label:'Обробіток і трафік',domains:['weather','technology','soil'],axes:['tillage','physics'],children:['Система обробітку','Контроль трафіку','Локальне розущільнення']},
    {key:'liming',label:'Вапнування',domains:['technology','soil'],axes:['acidity'],children:['Корекція pH за аналізом']},
    {key:'water',label:'Водний режим',domains:['weather','technology','soil'],axes:['water'],children:['Збереження вологи','Водовідведення','Покривні культури']},
    {key:'precision',label:'Точне управління',domains:['technology','soil'],axes:['zone_uniformity'],children:['Зональний відбір проб','Диференційоване внесення','Моніторинг зон']},
  ];
  const esc = v => String(v == null ? '' : v).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const num = (v, digits=0) => Number.isFinite(Number(v)) ? Number(v).toLocaleString('uk-UA', {minimumFractionDigits:digits,maximumFractionDigits:digits}) : '—';
  const fieldWord = n => n%100>=11 && n%100<=14 ? 'полів' : n%10===1 ? 'поле' : n%10>=2 && n%10<=4 ? 'поля' : 'полів';
  const numeric = v => v !== null && v !== undefined && Number.isFinite(Number(v));
  const field = () => (source?.поля || []).find(x => x.id === state.field);
  const profile = () => Ф04.профілі[state.field] || null;
  const typeLabel = k => types[k] || 'Тип звіряється';
  const tag = (label, cls='') => `<span class="е03-tag ${cls}">${esc(label)}</span>`;
  const mini = (title, value, foot='', cls='') => `<div class="е03-fact ${cls}"><span>${esc(title)}</span><strong>${esc(value)}</strong><small>${esc(foot)}</small></div>`;

  function sortedFields() {
    const rows=(source?.поля || []).filter(f => (state.type === 'all' || f.тип === state.type) &&
      (!state.query || `${f.н} ${f.масив} ${f.id}`.toLocaleLowerCase('uk').includes(state.query.toLocaleLowerCase('uk'))) &&
      (!(state.soil || state.operations) ||
        (state.soil && f.доступність_03?.ґрунт) ||
        (state.operations && f.доступність_03?.операційні_блоки_всі_сезони)));
    // Порядок визначений зрізом, не вибором. Клік не пересуває рядок.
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
    const coverage=f.доступність_03||{};
    const soil= numeric(ph) ? `<span class="е03-signal"><i class="е03-dot ${pf?.паспорт?.кисле===true?'red':'green'}"></i>pH H₂O ${num(ph,2)}</span><small>Лабораторний вимір · клас із джерела</small>`
      : coverage.ґрунт ? `<span class="е03-signal"><i class="е03-dot green"></i>Є аналіз ґрунту</span><small>Відкрити поле для показників</small>`
      : `<span class="е03-missing">Аналізу немає</span><small>Стан не встановлено</small>`;
    const badges=`${coverage.ґрунт?'<em title="Є лабораторна проба ґрунту">Ґрунт</em>':''}${coverage.операційні_блоки_всі_сезони?'<em title="Основні блоки практики є в кожному завершеному сезоні; це не доказ повного поопераційного журналу">Практика</em>':''}`;
    return `<tr data-f03-row="${esc(f.id)}" ${f.id===state.field?'aria-selected="true"':''}>
      <td><button class="е03-row" data-f03-field="${esc(f.id)}" aria-current="${f.id===state.field?'true':'false'}"><strong>${esc(f.н)} · ${num(f.га,1)} га</strong><small>${esc(typeLabel(f.тип))} · ${esc(f.масив || '')}</small><span class="е03-row-badges">${badges}</span></button></td>
      <td>${weather}</td>
      <td>${tech ? `<span class="е03-signal"><i class="е03-dot amber"></i>${esc(tech.назва)}</span><small>${esc(tech.клас)} · ${esc(tech.довіра || 'сигнал')}</small>` : `<span class="е03-missing">Не встановлено</span><small>Потрібен журнал / перевірка</small>`}</td>
      <td>${soil}</td><td><button class="е03-link" data-f03-field="${esc(f.id)}">${f.id===state.field?'Вибрано ↓':'Профіль →'}</button></td></tr>`;
  }
  function rows() {
    const all=sortedFields();
    return `<div class="е03-table-scroll"><table class="е03-matrix"><thead><tr><th>Поле / тип</th><th>Погода</th><th>Технологія</th><th>Ґрунт</th><th>Далі</th></tr></thead>
      <tbody>${all.map(rowMarkup).join('') || '<tr><td colspan="5">Поля за таким відбором немає</td></tr>'}</tbody></table></div>
      <div class="е03-table-foot"><span>Показано ${all.length} із ${(source?.поля||[]).length} полів · сигнали ≠ доведені причини</span><span>Прокручуйте список; вибір поля не змінює позицію екрана.</span></div>`;
  }
  function matrix() {
    const fields=source?.поля||[];
    const soilCount=fields.filter(f=>f.доступність_03?.ґрунт).length;
    const operationCount=fields.filter(f=>f.доступність_03?.операційні_блоки_всі_сезони).length;
    return `<section class="е03-panel е03-matrix-panel ${state.fieldListCollapsed?'is-collapsed':''}"><div class="е03-panel-head"><div><h2>Що може обмежувати поля</h2><p>Тип поля — відправна точка. Сигнал — привід перевірити конкретне обмеження.</p></div><div class="е03-panel-actions"><button class="е03-quiet" data-f03-list-toggle="1" aria-expanded="${!state.fieldListCollapsed}">${state.fieldListCollapsed?'Показати список полів':'Згорнути список полів'}</button><button class="е03-quiet" data-f03-reading="1" aria-expanded="${state.reading}">Як читати</button></div></div>
      <div class="е03-list-content"><div class="е03-tools"><div class="е03-filters"><select data-f03-type aria-label="Тип полів"><option value="all">Усі типи полів</option>${Object.entries(types).map(([k,v])=>`<option value="${k}" ${state.type===k?'selected':''}>${esc(v)}</option>`).join('')}</select><input data-f03-query aria-label="Знайти поле" placeholder="Номер або масив" value="${esc(state.query)}"></div><span>${fields.length} полів у розрахунку</span></div>
      <div class="е03-data-filters" role="group" aria-label="Доступні дані для порівняння"><span>Показати поля з даними:</span><button data-f03-soil="1" aria-pressed="${state.soil}">Аналіз ґрунту <b>${soilCount}</b></button><button data-f03-operations="1" aria-pressed="${state.operations}">Практика за всі сезони <b>${operationCount}</b></button><small>Якщо ввімкнено обидва — поля з одним АБО другим джерелом, без вимоги перетину.</small></div>
      <div id="е03-rows">${rows()}</div>
      <div class="е03-legend"><span><i class="е03-dot red"></i>Сильний сигнал</span><span><i class="е03-dot amber"></i>Перевірити практику</span><span><i class="е03-dot grey"></i>Даних бракує</span></div></div>
      ${state.reading?`<div class="е03-reading"><div><b>Серйозність</b>Вода: шкала 1–10, вище = сприятливіше. Інші сигнали читаємо за класом та джерелом, а не складаємо в один бал.</div><div><b>Покриття</b>Фільтр практики вимагає загальне, живлення, захист і обробіток за кожен завершений сезон поля. Поопераційна повнота з датами й нормами джерелом не підтверджена.</div><div><b>Доказовість</b>Модель, правило й вимір — різні рівні. Сигнал не дорівнює причині недобору.</div></div>`:''}</section>`;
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
  function combined(f,p) {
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
      <div class="е03-combined"><section class="е03-combined-card"><div class="е03-subhead"><h3>Природа й стан</h3>${tag('Внутрішнє порівняння')}</div><div class="е03-combined-top"><div><h4>Природний профіль</h4><div class="е03-chart">${radar(nature,'Природний профіль')}</div></div><div><h4>Що маємо в натурі</h4><div class="е03-fact-grid compact">
      ${mini('Кислотність · pH H₂O',numeric(passport.pH)?num(passport.pH,2):'—',numeric(passport.pH)?'Лабораторний вимір':'Не виміряно',passport.кисле===true?'alert':'')}
      ${mini('Тип ґрунту',passport.тип_назва||'—',passport.тип_джерело||'Джерело не передано')}
      ${mini('Зональні дані',(p.джерела||[]).find(x=>x.ключ==='зони')?.покриття||'—','Поточний стан')}
      ${mini('Виміряні сигнали',`${num(p.покриття?.виміряно)} / ${num(p.покриття?.з)}`,'решта — модель або немає')}
      </div></div></div><div class="е03-outline">${outline(p)}<div><strong>${num(f.га,1)} га · ${esc(f.масив||'')}</strong><p>Контур поля. Ґрунтова проба описує дату відбору, не всі минулі сезони. Однорідність зон — окрема нейтральна характеристика, не вісь «краще / гірше».</p></div></div></section>
      <section class="е03-combined-card"><div class="е03-subhead"><h3>Результат і практика</h3>${tag(`${hist.length} сезонів`)}</div><div class="е03-performance compact">${mini('Індекс урожайності',num(f.індекс,2),'та сама культура × рік')}${mini('Мінливість',`${num(f.стабільність,1)}%`,'історичний ряд')}</div><div class="е03-combined-top"><div><h4>Профіль практики</h4><div class="е03-chart">${radar(practice,'Профіль практики')}</div></div><div><h4>Чим практика різниться</h4><div class="е03-practice-list">${signals}</div></div></div><div class="е03-history-compact"><h4>Усі сезони поля в історії</h4><div class="е03-history">${bars||'<p>Завершених сезонів для порівняння немає.</p>'}</div></div></section></div>
      <p class="е03-chart-note">Радар показує ранг наявної оцінки серед полів господарства: далі від центру — сприятливіша відносна позиція, не агрономічна норма й не доведений вплив на гроші. Практика оцінена за правилами; окремі причинні гривні тут не показуємо. Неповний 2026 не входить у історичний індекс. 2024 залишається в урожаї, але його ненадійні витрати не використовуємо для висновку про окупність.</p>
      <details class="е03-source"><summary>Походження і межі порівняння</summary><p>${esc(sources||'Джерела не передані')}. Ранг кожної осі обчислено лише серед полів цього господарства, де є відповідна оцінка; вибірка залежить від осі. Погода й рельєф можуть бути модельними, ґрунтова проба — виміром, практика — оцінкою за правилом. Жодна з них сама не доводить причину різниці врожаїв.</p></details>`;
  }
  function decisionNeed(group,p) {
    const axes=(p.осі||[]).filter(a=>group.axes.includes(a.ключ));
    const ranks=axes.map(a=>farmAxis(a.ключ,a.оцінка)).filter(a=>numeric(a.rank));
    if(!ranks.length)return null;
    return Math.max(...ranks.map(a=>10-Number(a.rank)));
  }
  function pilotEligible(f) {
    return Boolean(f?.доступність_03?.ґрунт && Number(f.доступність_03.сезонів)>=3);
  }
  // The adapter is intentionally opt-in. Current payloads do not expose this
  // object, so Screen 03 renders an honest direction without synthetic tonnes
  // or money. A later backend seam may provide this exact named object.
  function actionAssessment(group,p) {
    const raw=(p?.передпланувальні_напрями||[]).find(x=>x?.ключ===group.key);
    if(!raw)return {state:'identified'};
    const delta=numeric(raw.conditional_delta_y_per_ha) && raw.delta_y_supported===true
      ? Number(raw.conditional_delta_y_per_ha) : null;
    const price=numeric(raw.reference_price) && raw.reference_price_source && raw.reference_price_date
      ? Number(raw.reference_price) : null;
    const horizon=raw.horizon || null;
    const gross=delta!==null && price!==null ? delta*price : null;
    const eligible=numeric(raw.eligible_area) && raw.spatial_support_valid===true
      ? Number(raw.eligible_area) : null;
    const fieldGross=gross!==null && eligible!==null ? gross*eligible : null;
    const threshold=gross!==null && horizon && raw.break_even_other_changes_assumption
      ? gross : null;
    return {state:delta===null?'identified':'response_estimated',raw,delta,price,horizon,gross,eligible,fieldGross,threshold};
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
  function groupedMoney(f,p) {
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
    const priceNote=assessment.price===null ? 'Потрібні підтриманий ΔY і reference price з джерелом та датою.' : `Reference price: ${num(assessment.price)} грн/т · ${esc(detail.reference_price_source)} · ${esc(detail.reference_price_date)}${fieldGross}`;
    const nextStep=detail.next_step || 'Уточнити відгук: локальне зіставлення, зовнішній доказ або обмежений дослід.';
    const evidenceNote=detail.evidence || 'Оцінка напряму ще не має придатної кількісної моделі відгуку.';
    const conditionNote=detail.conditions || 'Умови застосування потребують окремої перевірки в плануванні.';
    const riskNote=detail.production_risk || 'Виробничий ризик не оцінено: брак даних не означає безпечність.';
    return `<div class="е03-decision-heading"><div><h3>Напрями дій перед плануванням</h3><p>Умовний фізичний відгук і валовий ефект — не бюджет і не чистий прибуток. Кожен напрям перевіряється окремо; альтернативи не додаються.</p></div>${tag('Передпланувальний шар','rule')}</div>
      <div class="е03-decision-layout"><section class="е03-decision-board" aria-label="Групи напрямів дії">${decisionGraph(f,p,selected)}<div class="е03-decision-legend"><span><i class="е03-dot red"></i>Відносна потреба перевірки</span><span><i class="е03-decision-legend-halo"></i>Погода · технологія · ґрунт</span><span>Напрями не складаються автоматично</span><span>Порожнє коло — даних недостатньо</span></div></section>
      <aside class="е03-decision-detail"><div class="е03-decision-detail-head"><h3>${esc(selected.label)}</h3><small>${esc(assessmentStateLabel(assessment))} · ${selected.children.length} можливих інструментів</small></div><div class="е03-decision-chips">${selected.children.map(child=>`<button type="button" data-f03-child="${esc(child)}" aria-pressed="${chosen===child}">${esc(child)}</button>`).join('')}</div><p class="е03-decision-selected">${chosen?`Обраний напрям перевірки: <strong>${esc(chosen)}</strong>`:'Оберіть напрям для перевірки умов і доказу.'}</p><div class="е03-decision-domains">${domains}</div>
      <h4>Чому напрям розглядається</h4><ul class="е03-decision-evidence">${evidence||'<li><span>Польового сигналу немає</span><small>Не прирівнюємо брак даних до низької потреби.</small></li>'}</ul>
      <div class="е03-decision-money"><div class="loss"><span>Історичний / модельний розрив</span><strong>Не встановлено</strong><small>Еталон урожайності валідовується окремо. Це не бюджет дії і не обіцянка повернення.</small></div><div class="gain"><span>Умовний фізичний відгук</span><strong>${esc(response)}</strong><small>${esc(conditionNote)}</small></div></div><div class="е03-decision-money"><div class="gain"><span>Валовий ефект за reference price</span><strong>${esc(gross)}</strong><small>${esc(priceNote)}</small></div><div class="loss"><span>Поріг беззбиткової додаткової вартості</span><strong>${esc(threshold)}</strong><small>${assessment.threshold===null?'Не показано без підтриманого сценарію та припущення про інші економічні зміни.':'Поріг, а не фактична вартість виконання, бюджет чи рекомендація витратити суму.'}</small></div></div><p class="е03-decision-note">Чиста економіка, ймовірність прибутковості, продукти, дози, норми, строки, техніка й бюджет тут не формуються. Без авторитетних витрат господарства вони не розраховуються.</p><div class="е03-decision-provenance"><strong>Доказ і наступний крок</strong><div><span>Доказ<small>${esc(evidenceNote)}</small></span><span>Виробничий ризик<small>${esc(riskNote)}</small></span><span>Далі<small>${esc(nextStep)}</small></span></div></div></aside></div>
      <div class="е03-decision-next"><strong>Першими перевірити за наявними сигналами</strong><div>${priority.length?priority.map((x,i)=>`<button type="button" data-f03-group="${x.g.key}"><b>${i+1}</b>${esc(x.g.label)} <span>перевірити дані →</span></button>`).join(''):'Недостатньо зіставних польових сигналів для ранжування.'}</div></div>
      <p class="е03-money-footnote">Червона точка — відносний діагностичний сигнал, не причинна гривня. Кількісний відгук і валовий ефект зʼявляються тільки з авторитетного передпланувального входу.</p>`;
  }
  function dossier() {
    const f=field(); if(!f)return `<section class="е03-panel е03-empty">Поле не знайдено в поточній базі.</section>`;
    const visible=sortedFields(), position=visible.findIndex(x=>x.id===f.id);
    const p=profile();
    const evidence=p?.покриття ? `${num(p.покриття.виміряно)} із ${num(p.покриття.з)} сигналів виміряно` : 'Профіль завантажується';
    const body=!p?`<div class="е03-empty">${Ф04.збій?.поле===f.id?`Не вдалося завантажити профіль: ${esc(Ф04.збій.чому)}`:'Завантажуємо виміри, історію та польову оцінку…'}</div>`
      : state.tab==='profile'?combined(f,p):groupedMoney(f,p);
    return `<section class="е03-panel е03-dossier" id="е03-dossier" ${state.tab==='profile'&&state.reserveProfileHeight?`style="min-height:${Math.ceil(state.reserveProfileHeight)}px"`:''}><div class="е03-field-head"><div class="е03-field-icon">⌗</div><div><h2>Поле ${esc(f.н)}</h2><div class="е03-field-sub">${num(f.га,1)} га · ${esc(f.масив||'')} ${tag(typeLabel(f.тип),f.тип==='СВ'||f.тип==='ВН'?'high':'')}</div></div><div class="е03-field-nav" aria-label="Швидке порівняння полів"><button data-f03-step="-1" ${position<=0?'disabled':''} aria-label="Попереднє поле">←</button><span>${position<0?'—':`${position+1} / ${visible.length}`}</span><button data-f03-step="1" ${position<0||position===visible.length-1?'disabled':''} aria-label="Наступне поле">→</button></div><div class="е03-evidence"><strong>${evidence}</strong><span>Модель і правила позначені окремо</span></div></div>
      <div class="е03-tabs" role="tablist" aria-label="Два профілі поля"><button data-f03-tab="profile" role="tab" aria-selected="${state.tab==='profile'}">♧ &nbsp;Природа, стан, результат і практика</button><button data-f03-tab="money" role="tab" aria-selected="${state.tab==='money'}">◉ &nbsp;Гроші й рішення</button></div>
      <div class="е03-tab-body" role="tabpanel">${body}${state.tab==='money'&&state.handoff?`<div class="е03-handoff"><b>Місток до наступного екрана</b><p>Для вибраного поля уточнити конкретний захід, зону його застосування, повні витрати й локальний відгук. Лише тоді порівняти чистий ефект із варіантом адаптації або зменшення інтенсивності. Екран 05 ще не реалізовано.</p></div>`:''}</div><div class="е03-bottom"><p>Таблиця → порівняння поля з господарством → перевірка рішень. Детальні інструменти й зони — наступний крок.</p><button class="е03-primary" data-f03-next="1">${state.tab==='profile'?'До грошей →':'Що потрібно для 05 →'}</button></div></section>`;
  }
  function render(d) {
    source=d;
    const fieldInUrl=new URLSearchParams(location.search).get('поле');
    if(fieldInUrl && fieldInUrl!==state.field && (d.поля||[]).some(x=>x.id===fieldInUrl)) {
      state.field=fieldInUrl; state.tab='profile'; state.handoff=false;
    }
    if(!(d.поля||[]).some(x=>x.id===state.field))state.field=(d.поля||[]).slice().sort((a,b)=>(b.з_оцінкою||0)-(a.з_оцінкою||0))[0]?.id||null;
    const visible=sortedFields();
    if(visible.length && !visible.some(f=>f.id===state.field)){state.field=visible[0].id;remember();}
    return {питання:'',назва:'Фактор поля',підказка:'Що обмежує поле, що можна змінити і як оцінити рішення.',
      праворуч:`<span class="е03-heading-meta">${esc(С.дані?.господарство?.назва||'Господарство')}<br><small>Усі завершені сезони історії</small></span>`,
      без_охоплення:true,без_містка:true,
      стрічка:`<div class="е03-context"><div class="е03-context-card weather"><i>☁</i><div><b>Погода</b><p>Сезонний контекст. До умов пристосовуємось.</p></div></div><div class="е03-context-card tech"><i>⚙</i><div><b>Технологія</b><p>Сівозміна, живлення, захист, обробіток і сівба.</p></div></div><div class="е03-context-card soil"><i>♧</i><div><b>Ґрунт</b><p>Властивості поля й поточний стан ґрунту перевіряємо окремо.</p></div></div></div>`,
      основне:`<div class="е03-body">${matrix()}${dossier()}<div class="е03-footer">03 · Фактор поля · робочі дані господарства<span>Сигнал → перевірка → сценарій, не автоматична причинність</span></div></div>`};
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
    if(!target)return;
    const top=host.scrollTop;
    const listTop=resetList?0:target.querySelector('.е03-table-scroll')?.scrollTop||0;
    target.innerHTML=rows();
    target.querySelector('.е03-table-scroll').scrollTop=listTop;
    host.scrollTop=top;
  }
  function keepSelectionInFilter() {
    const visible=sortedFields();
    if(visible.length && !visible.some(f=>f.id===state.field))selectField(visible[0].id);
  }
  function refreshProfile() {
    if(С.екран!=='03')return;
    const host=document.getElementById('екран');
    const current=host?.querySelector('#е03-dossier');
    if(!current)return;
    if(state.tab==='profile' && current.querySelector('.е03-combined'))
      state.reserveProfileHeight=Math.max(state.reserveProfileHeight,current.getBoundingClientRect().height);
    const top=host.scrollTop;
    current.outerHTML=dossier();
    host.scrollTop=top;
    if(state.field && !profile() && Ф04.вантажиться!==state.field && Ф04.збій?.поле!==state.field)
      підтягнути_профіль(state.field);
  }
  function selectField(id) {
    if(state.field===id)return;
    state.field=id;state.decisionChild=null;state.handoff=false;
    remember();
    const host=document.getElementById('екран');
    host?.querySelectorAll('[data-f03-row]').forEach(row=>{
      const selected=row.dataset.f03Row===id;
      if(selected)row.setAttribute('aria-selected','true');else row.removeAttribute('aria-selected');
      row.querySelector('.е03-row')?.setAttribute('aria-current',String(selected));
      const link=row.querySelector('.е03-link');if(link)link.textContent=selected?'Вибрано':'Профіль →';
    });
    refreshProfile();
  }
  function stepField(delta) {
    const visible=sortedFields(),index=visible.findIndex(f=>f.id===state.field);
    const next=visible[index+delta];
    if(next)selectField(next.id);
  }
  function remember() {const p=new URLSearchParams(location.search);p.set('екран','03');if(state.field)p.set('поле',state.field);history.replaceState(null,'',`${location.pathname}?${p}`);}
  function afterRender() {
    if(state.field && !profile() && Ф04.вантажиться!==state.field && Ф04.збій?.поле!==state.field) підтягнути_профіль(state.field);
    if(state.bound)return;
    state.bound=true;
    const host=document.getElementById('екран');
    host.addEventListener('click',e=>{
      if(С.екран!=='03')return;
      const b=e.target.closest('[data-f03-field],[data-f03-step],[data-f03-tab],[data-f03-group],[data-f03-child],[data-f03-soil],[data-f03-operations],[data-f03-reading],[data-f03-next],[data-f03-list-toggle]');
      if(!b)return;
      if(b.dataset.f03Field){selectField(b.dataset.f03Field);}
      else if(b.dataset.f03Step){stepField(Number(b.dataset.f03Step));}
      else if(b.dataset.f03Tab){state.tab=b.dataset.f03Tab;repaint();}
      else if(b.dataset.f03Group){state.decisionGroup=b.dataset.f03Group;state.decisionChild=null;refreshProfile();}
      else if(b.dataset.f03Child){state.decisionChild=b.dataset.f03Child;refreshProfile();}
      else if(b.dataset.f03Soil){state.soil=!state.soil;b.setAttribute('aria-pressed',String(state.soil));refreshRows(true);keepSelectionInFilter();}
      else if(b.dataset.f03Operations){state.operations=!state.operations;b.setAttribute('aria-pressed',String(state.operations));refreshRows(true);keepSelectionInFilter();}
      else if(b.dataset.f03Reading){state.reading=!state.reading;repaint();}
      else if(b.dataset.f03ListToggle){state.fieldListCollapsed=!state.fieldListCollapsed;repaint();}
      else if(b.dataset.f03Next){if(state.tab==='profile')state.tab='money';else state.handoff=!state.handoff;repaint();}
    });
    host.addEventListener('change',e=>{if(С.екран!=='03')return;if(e.target.matches('[data-f03-type]')){state.type=e.target.value;refreshRows(true);keepSelectionInFilter();}});
    host.addEventListener('input',e=>{if(С.екран!=='03'||!e.target.matches('[data-f03-query]'))return;state.query=e.target.value;refreshRows(true);});
  }
  return {render,afterRender,refreshProfile};
})();
