/* Live product acceptance against an isolated candidate with private data.
 * No mocked routes, generated shell or injected application state. Playwright
 * uses a fresh test profile; it never connects to the user's browser session.
 * FF_RATE_RELEASE_WRITE_TEST=1 explicitly enables a correction/restore cycle
 * on the isolated copy. The harness restores carrier bytes separately afterward.
 */
'use strict';
const assert=require('assert'),fs=require('fs'),path=require('path');
const base=process.env.FF_RATE_RELEASE_BASE,farm=process.env.FF_RATE_RELEASE_FARM;
const out=process.env.FF_RATE_RELEASE_OUT,casesFile=process.env.FF_RATE_RELEASE_CASES;
if(!base||!farm||!out||!casesFile){console.log('NOT RUN: live rate release needs an isolated candidate, private cases and output directory; this is not acceptance');process.exit(process.env.FF_BROWSER_REQUIRED==='1'?1:0);}
const {chromium}=require('playwright');
const cases=JSON.parse(fs.readFileSync(casesFile,'utf8'));
const executable=require('./browser_runtime').chromiumPath(require('playwright'));
assert(executable,'Chromium is required');
const url=route=>base+'/api/'+encodeURIComponent(route);
const read=async route=>{const response=await fetch(route);assert(response.ok);return response.json();};
const apiField=async id=>read(url('екран-03-поле')+'?'+new URLSearchParams({господарство:farm,поле:id}));
const selectorValue=x=>String(x).replace(/\\/g,'\\\\').replace(/"/g,'\\"');
const receipt={browser:'Chromium, fresh isolated headless test profile',mocked_routes:0,crops:[],errors:[],screenshots:[]};
let browser,page,postCount=0;
/* НАВІГАЦІЯ КОРИСТУВАЦЬКИМ ШЛЯХОМ: поле → виробнича подія → пелюстка.
 *
 * ЧОМУ ТЕСТ ЗУПИНЯВСЯ. Він чекав на добір сезону
 * `[data-f03-api-season][data-f03-api-crop]` — елемент СТАРОЇ вкладки,
 * якого погоджений макет у «Грошах і рішеннях» більше не показує.
 *
 * І друга, важливіша причина: одразу після кліку по полю робочий
 * простір ще вантажить події («Завантажуємо події поля…»), і в цю мить
 * на сторінці немає ні діаграми, ні подій — `[data-graph-scope]` і
 * `[data-f03-event]` порожні. Будь-яке очікування, поставлене відразу
 * після кліку, ганяється з цим завантаженням.
 *
 * Тому тут синхронізація йде по ПІДТВЕРДЖЕНОМУ стану, а не по часу:
 * спершу дочікуємось, що події завантажились, тоді клацаємо саме
 * потрібну подію, тоді переконуємось, що активна подія — та сама, і
 * лише потім відкриваємо пелюстку. Довільних пауз немає. */
const eventId=c=>[farm,c.field,c.crop,c.season].join('|');
/* Відкрити розкриття так, як це робить користувач: клік по `summary`.
 * Елемент спершу підводиться у видиму частину — у закритого <details>
 * вміст площі не має, і без прокручування клік нікуди не влучить. */
async function відкрити(details){
  await details.waitFor({state:'attached',timeout:180000});
  await details.evaluate(d=>d.scrollIntoView({block:'center'}));
  if(!await details.evaluate(d=>d.open)){
    await details.locator('summary').first().click({timeout:180000});
    await details.locator('summary').first()
      .evaluate(s=>s.parentElement.open||s.click());
  }
  await details.evaluate(d=>{if(!d.open)throw new Error('details did not open');});
}
async function подіїЗавантажені(){
  await page.locator('[data-graph-scope="new"]').first()
    .waitFor({state:'visible',timeout:180000});
  await page.locator('[data-f03-event]').first()
    .waitFor({state:'attached',timeout:180000});
}
async function select(c){
  const field=page.locator(`[data-f03-field="${selectorValue(c.field)}"]`).first();
  if(!await field.isVisible()){
    const toggle=page.locator('[data-f03-list-toggle]');
    if(await toggle.count())await toggle.click();
  }
  await field.click();
  await page.locator('[data-f03-tab="money"]').first().click();
  await подіїЗавантажені();
  // Подію обирає користувач. Кнопка є у згорнутому доборі «змінити» —
  // розкриваємо його тим самим кліком по `summary`, а не правкою DOM.
  const target=`[data-f03-event="${selectorValue(eventId(c))}"]`;
  if(!await page.locator(target+':visible').count()){
    const picker=page.locator('details.е03-new-season-picker > summary').first();
    if(await picker.count())await picker.click();
  }
  await page.locator(target+':visible').first().click({timeout:180000});
  // Подія ПІДТВЕРДЖЕНА: саме вона позначена активною.
  await page.locator(target+'[aria-pressed="true"]').first()
    .waitFor({state:'attached',timeout:180000});
  await подіїЗавантажені();
  const petal=page.locator('[data-graph-scope="new"] [data-f03-group="hybrid"]').first();
  await petal.click({timeout:180000});
  await page.locator('[data-graph-scope="new"] [data-f03-group="hybrid"][aria-pressed="true"]')
    .first().waitFor({state:'attached',timeout:180000});
  // Розбір норми справді відкрито: форма пари видима, а заголовок
  // звіряємо за textContent — innerText у нього порожній.
  // Форма пари живе ПІД розкриттям «Методика, порівняння та всі вихідні
  // дані» (`details.е03-provenance`). Поки воно згорнуте, форми на
  // екрані немає — і Playwright правильно казав «hidden». Відкриваємо
  // його так само, як це робить користувач: кліком по `summary`.
  // Розбір пелюстки лежить під ДВОМА вкладеними розкриттями:
  // `details.е03-new-support` («докладний розбір») і всередині нього
  // `details.е03-rate-method` («Методика, порівняння та всі вихідні
  // дані»). Поки вони згорнуті, форми пари на екрані немає, і
  // Playwright правильно звітував «hidden»: у закритого <details>
  // вміст не має площі. Відкриваємо обидва так само, як користувач —
  // кліком по `summary`, а не правкою DOM.
  await відкрити(page.locator('.е03-new-analysis details.е03-new-support').first());
  await відкрити(page.locator('.е03-new-analysis details.е03-rate-method').first());
  await page.locator('.е03-new-analysis [data-d1-pair-form]').first()
    .waitFor({state:'visible',timeout:180000});
  await page.waitForFunction(()=>[...document.querySelectorAll('.е03-direction-detail')]
    .some(d=>d.getBoundingClientRect().height>0
      && [...d.querySelectorAll('h3')].some(h=>h.textContent.trim()==='Норма висіву')),
    undefined,{timeout:180000});
}
async function pair(b){
  const form=page.locator('[data-d1-pair-form]');
  await form.locator('[name="rate_b"]').fill(String(b));
  await form.locator('[name="comparator_rationale"]').fill('Заздалегідь визначена контрольна пара для перевірки кандидата, не рекомендація господарству');
  const beforeCount=postCount;
  const pending=page.waitForResponse(r=>decodeURIComponent(r.url()).endsWith('/api/d1-порівняння-норми')&&r.request().method()==='POST'&&r.request().postDataJSON().comparison.rate_b===Number(b));
  await form.locator('button[type="submit"]').click();
  const response=await pending,body=await response.json();assert(body.є,JSON.stringify(body));
  await form.locator('button[type="submit"]').waitFor({state:'visible'});
  await page.waitForFunction(()=>!document.querySelector('[data-d1-pair-form] button[type="submit"]').disabled);
  assert((await form.locator('[data-d1-pair-output]').innerText()).length>40);
  assert.equal(postCount-beforeCount,1,'Each submit must send exactly one request, including after repeated tab/field navigation');
  return body.comparison;
}
(async()=>{
  browser=await chromium.launch({executablePath:executable,headless:true});
  page=await browser.newPage({viewport:{width:1440,height:1000}});
  page.setDefaultTimeout(20000);
  page.on('pageerror',e=>receipt.errors.push(e.message));
  page.on('request',r=>{if(decodeURIComponent(r.url()).endsWith('/api/d1-порівняння-норми')&&r.method()==='POST')postCount++;});
  await page.goto(base+'/web/'+encodeURIComponent('звіт.html')+'?'+new URLSearchParams({господарство:farm})+'#03',{waitUntil:'domcontentloaded'});
  await page.locator('[data-f03-field]').first().waitFor({timeout:120000});
  if(process.env.FF_RATE_RELEASE_INSPECT==='1'){
    fs.writeFileSync(path.join(out,'browser-inspect-private.txt'),await page.locator('body').innerText());
    console.log(JSON.stringify({fields:await page.locator('[data-f03-field]').count(),tabs:await page.locator('[data-f03-tab]').evaluateAll(xs=>xs.map(x=>x.dataset.f03Tab)),buttons:await page.locator('button').evaluateAll(xs=>xs.map(x=>[...x.attributes].filter(a=>a.name.startsWith('data-')).map(a=>a.name)).filter(x=>x.length).slice(0,12))}));
    await page.screenshot({path:path.join(out,'screen-initial-private.png'),fullPage:false});
    return;
  }
  for(const c of cases){
    await select(c);
    const payload=await apiField(c.field);
    const season=payload.екран_03.seasons.find(s=>s.season===c.season&&s.crop===c.crop);
    const d=season.directions.find(d=>d.direction_key==='hybrid').component_assessments;
    assert.equal(d.product_scope.version,'D1_RATE_RELEASE_DEC_049');
    const content=await page.locator('.е03-direction-detail').innerText();
    /* ДВІ ВИМОГИ, А НЕ ДВА РЯДКИ.
     *
     * 1 · Минулий і майбутній горизонти подані ОКРЕМО і не складаються.
     *     Раніше це стерегла фраза «минуле та майбутнє» у підказці;
     *     продуктова мова перенесла той самий зміст у картку чотирьох
     *     читань («різні підстави», «не додаються»). Вимога жива —
     *     стережемо її за змістом, а не за старим формулюванням.
     * 2 · Обсяг за DEC-049 названо прямо: генотип і каталоги відкладено.
     *     Цей напис комміт продуктової мови прибрав зовсім, і жодне інше
     *     місце його не повторювало. Це був дефект продукту; напис
     *     повернено, і перевірка його тримає. */
    assert(/різні підстави/.test(content)&&/не додаються/.test(content),
      'past and future horizons must stay separate and non-additive');
    assert(/відкладен/i.test(content)&&/[Гг]енотип/.test(content),
      'DEC-049 scope must say that genotype and catalogues are deferred');
    assert.equal(await page.locator('[data-f03-child="Гібрид / сорт"]').count(),0);
    assert.equal(await page.locator('[data-f03-group]').count(),9);
    const a=d.rate_comparison.recorded_rate_a;
    const result=await pair(c.fieldNo===61?75000:a||75000);
    const missingA=!(typeof a==='number'&&Number.isFinite(a)&&a>0);
    assert.equal(result.state,missingA?'INVALID_COMPARISON_REQUEST':'PAIR_EVALUATED',c.crop);
    let explicitScenario=null;
    if(missingA){
      assert(result.why,'Missing recorded A must have a named reason');
      assert(!result.past&&!result.future,'Invalid A must not manufacture effects');
      const form=page.locator('[data-d1-pair-form]');
      await form.locator('[name="baseline_kind"]').selectOption('EXPLICIT_SCENARIO');
      await form.locator('[name="rate_a"]').fill('3000000');
      explicitScenario=await pair(3100000);
      assert.equal(explicitScenario.state,'PAIR_EVALUATED');
      assert.equal(explicitScenario.recorded_rate_a,null,'Scenario must not become a recorded fact');
      for(const horizon of ['past','future']){
        assert(['CONDITIONAL_LOW_PAIR_EVALUATED','NO_NUMERIC_PAIR','NO_VALID_YIELD_SCALE'].includes(explicitScenario[horizon].state),explicitScenario[horizon].state);
      }
      await form.locator('[name="baseline_kind"]').selectOption('RECORDED');
    }
    receipt.crops.push({crop:c.crop,season:c.season,field_no:c.fieldNo,scope_visible:true,api_pair_state:result.state,past:result.past,future:result.future,missing_recorded_a_verified:missingA,explicit_scenario:explicitScenario});
    console.log('PASS crop',c.crop,'field',c.fieldNo,'state',result.state,missingA?'and explicit scenario evaluated':'');
  }
  const c=cases.find(c=>c.fieldNo===61)||cases[0];await select(c);
  const boundaries=[];
  for(const b of [75000,77000,80000,68000,71400,100000]){
    const p=await pair(b);boundaries.push({b,future_state:p.future.state,future_delta:p.future.delta_y_t_ha});
  }
  assert(boundaries.find(x=>x.b===77000).future_delta===0);
  assert(boundaries.find(x=>x.b===80000).future_delta<0);
  for(const b of [68000,71400,100000])assert.equal(boundaries.find(x=>x.b===b).future_state,'NO_NUMERIC_PAIR');
  receipt.boundaries=boundaries;
  await pair(75000);
  await page.locator('.е03-rate-pair').scrollIntoViewIfNeeded();
  await page.screenshot({path:path.join(out,'rate-pair-private.png'),fullPage:false});receipt.screenshots.push('rate-pair-private.png');
  if(process.env.FF_RATE_RELEASE_WRITE_TEST==='1'){
    const before=await apiField(c.field);
    const detail=before.екран_03.seasons.find(s=>s.season===c.season&&s.crop===c.crop).directions.find(d=>d.direction_key==='hybrid').component_assessments;
    const revision=detail.rate_clarification.revision;
    assert.equal(revision,null,'Acceptance copy must start without rate corrections');
    const open=async()=>{const summary=page.locator('.е03-rate-clarification summary');if(!await page.locator('[data-d1-rate-fact]').isVisible())await summary.click();};
    const save=async action=>{
      await open();const form=page.locator('[data-d1-rate-fact]');
      await form.locator('[name="action"]').selectOption(action);
      if(action==='save'){await form.locator('[name="value"]').fill('80');await form.locator('[name="unit"]').selectOption('тис. насінин/га');}
      await form.locator('[name="source_locator"]').fill('SYNTHETIC ACCEPTANCE ONLY: isolated copy, explicit 80 thousand seeds/ha; restore original after test');
      await form.locator('[name="author"]').fill('Acceptance test');
      const response=page.waitForResponse(r=>decodeURIComponent(r.url()).endsWith('/api/d1-уточнення-норми')&&r.request().method()==='POST');
      await form.locator('button[type="submit"]').click();const body=await (await response).json();assert(body.гаразд,JSON.stringify(body));
      await page.waitForFunction(rev=>document.querySelector('[data-d1-rate-fact]')?.dataset.revision===rev,body.запис.revision,{timeout:120000});
      return body;
    };
    await save('save');
    const after=await apiField(c.field),a=after.екран_03.seasons.find(s=>s.season===c.season&&s.crop===c.crop).directions.find(d=>d.direction_key==='hybrid').component_assessments;
    assert.equal(a.rate_comparison.recorded_rate_a,80000);
    assert.notDeepEqual(a.rate_expert_response.past_assessment,detail.rate_expert_response.past_assessment);
    await page.reload({waitUntil:'domcontentloaded'});await page.locator('[data-f03-field]').first().waitFor({timeout:120000});await select(c);await open();
    assert((await page.locator('.е03-rate-clarification').innerText()).includes('Acceptance test'));
    await save('restore');
    const restored=await apiField(c.field),r=restored.екран_03.seasons.find(s=>s.season===c.season&&s.crop===c.crop).directions.find(d=>d.direction_key==='hybrid').component_assessments;
    assert.equal(r.rate_comparison.recorded_rate_a,detail.rate_comparison.recorded_rate_a);
    assert.deepEqual(r.rate_expert_response,detail.rate_expert_response);
    receipt.correction={saved:true,persisted_after_reload:true,restored:true,rate_before:detail.rate_comparison.recorded_rate_a,rate_after:80000,original_record_preserved:true};
  }
  await page.setViewportSize({width:420,height:900});await page.locator('.е03-direction-detail').scrollIntoViewIfNeeded();
  const layout=await page.locator('.е03-direction-detail').evaluate(el=>({width:el.getBoundingClientRect().width,scroll:el.scrollWidth,client:el.clientWidth}));
  assert(layout.scroll<=layout.client+2,JSON.stringify(layout));receipt.mobile_layout=layout;
  await page.screenshot({path:path.join(out,'rate-mobile-private.png'),fullPage:false});receipt.screenshots.push('rate-mobile-private.png');
  assert.deepEqual(receipt.errors,[]);
  receipt.status='PASS';fs.writeFileSync(path.join(out,'browser-results-private.json'),JSON.stringify(receipt,null,2));
  console.log('PASS live product: 8 crops, scope, signed/zero/absent pairs, mobile layout; no mocked routes; correction cycle: '+(receipt.correction?'PASS':'NOT RUN (read-only)'));
})().catch(async e=>{
  if(page){await page.screenshot({path:path.join(out,'browser-failure-private.png'),fullPage:false}).catch(()=>{});fs.writeFileSync(path.join(out,'browser-failure-private.txt'),await page.locator('body').innerText().catch(()=>''));}
  console.error(e);process.exitCode=1;
}).finally(async()=>{if(browser)await browser.close();});
