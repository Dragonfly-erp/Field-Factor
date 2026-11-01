'use strict';
// Real report shell and real APIs. No intercepted requests or invented farm data.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {chromium}=require('playwright');
const base=process.env.FF_SCREEN03_BASE, farm=process.env.FF_SCREEN03_FARM;
const field=process.env.FF_SCREEN03_FIELD,other=process.env.FF_SCREEN03_SECOND_FIELD;
const out=process.env.FF_SCREEN03_EVIDENCE;
assert(base&&farm&&field&&other&&out,'Explicit isolated runtime, farm, fields and evidence directory required');
const {chromiumPath}=require('./browser_runtime');
async function payload(id){const r=await fetch(`${base}/api/${encodeURIComponent('екран-03-поле')}?${new URLSearchParams({господарство:farm,поле:id})}`);assert(r.ok);const d=await r.json();assert(d.є,d.стан);return d.екран_03;}
(async()=>{
 const before=await payload(field), second=await payload(other);
 const binding=before.event_bindings.find(b=>b.season_index!=null&&b.event.harvest_season===2021)||before.event_bindings.find(b=>b.season_index!=null);
 const event=binding.event.production_event_id;
 const url=origin=>`${origin}/звіт?${new URLSearchParams({господарство:farm,екран:'03',поле:field,подія:event})}`;
 fs.mkdirSync(out,{recursive:true});
 const browser=await chromium.launch({executablePath:chromiumPath({chromium}),headless:true});
 const page=await browser.newPage({viewport:{width:1600,height:900}}),errors=[],requests=[];
 await page.context().tracing.start({screenshots:true,snapshots:true,sources:false});
 page.on('request',r=>{if(r.url().includes('/api/'))requests.push(r.url());});
 page.on('pageerror',e=>errors.push(e.message));
 /* Схема дев'яти пелюсток з 20.10.2026 лежить під своїм розкриттям (як у check_d2_browser.js):
  * відкриваємо його так само, як користувач, перед кожним зверненням до пелюстки. */
 const розкрити=async()=>{const s=page.locator('[data-graph-scope="new"]').first();await s.waitFor({state:'attached',timeout:180000});await page.evaluate(()=>{for(const n of document.querySelectorAll('[data-graph-scope="new"], .е03-new-context, #е03-new-detail'))for(let q=n;q;q=q.parentElement)if(q.tagName==='DETAILS'&&!q.open)q.open=true;});};
 const ready=async()=>{await page.locator('[data-f03-tab="money"]').first().waitFor({timeout:180000});};
 const money=async()=>{await page.locator('[data-f03-tab="money"]').first().click();await розкрити();await page.locator('[data-graph-scope="new"] [data-f03-group="hybrid"]').waitFor({timeout:180000});};
 const capture=async name=>{await page.screenshot({path:path.join(out,name+'.png')});};
 if(process.env.FF_SCREEN03_BEFORE_BASE){
   await page.goto(url(process.env.FF_SCREEN03_BEFORE_BASE));await ready();await money();
   await page.locator('[data-graph-scope="new"] [data-f03-group="hybrid"]').click();
   await page.locator('#екран').evaluate(el=>el.scrollTop=0);await capture('before-d1-1600');
 }
 await page.goto(url(base));await ready();
 // The three existing tabs stay in the old dossier, without the new money UI.
 for(const tab of ['nature','practice','factors']){
   await page.locator(`[data-f03-tab="${tab}"]`).click();
   assert.equal(await page.locator('[data-screen03-new]').count(),0);
   assert.equal(await page.locator('#е03-dossier').count(),1);
   assert((await page.locator('.е03-tab-body').innerText()).length>100);
 }
 await money();
 assert.equal(await page.locator('[data-screen03-new]').count(),1);
 assert.equal(await page.locator('#е03-dossier,.е03-old-screen,.е03-old-divider').count(),0);
 assert.equal(await page.locator('[data-f03-group]').count(),9);
 assert.equal(await page.locator('[data-f03-tab]').count(),4);
 const query=page.locator('[data-f03-query]');
 const otherLabel=(await page.locator(`[data-f03-field="${other}"] b`).innerText()).replace(/^Поле\s+/,'');
 const fieldCount=await page.locator('.е03-new-field-scroll [data-f03-field]').count();
 await query.fill(otherLabel);
 assert(await page.locator('.е03-new-field-scroll [data-f03-field]').count()<fieldCount);
 await query.fill('');
 assert.equal(await page.locator('.е03-new-field-scroll [data-f03-field]').count(),fieldCount);
 await розкрити();await page.locator('[data-f03-group="hybrid"]').click();
 await page.locator('[data-event-analysis="rate"] svg').waitFor({timeout:180000});
 assert.equal(await page.locator('.е03-new-context .е03-supported-money .е03-money-quad-cell').count(),4,'All four independent D1 readings stay visible');
 assert.equal(await page.locator('.е03-rate-history-plot').count(),1,'D1 history pairs recorded rate with yield');
 assert((await page.locator('.е03-peer-micro').innerText()).includes((await page.locator('.е03-new-title p').innerText()).split(' · ').at(-1)),'Peers use the selected field group');
 const season=before.seasons[binding.season_index];
 const rate=season.directions.find(d=>d.direction_key==='hybrid').component_assessments.rate_bipolar_2x2;
 const summary=await page.locator('.е03-new-context').innerText();
 for(const horizon of ['past','future'])for(const origin of ['INTERNAL_FARM_EVIDENCE','EXTERNAL_LIBRARY_EVIDENCE']){
   const c=rate?.[horizon]?.[origin];if(c&&!c.money_withheld_because&&typeof c.signed_uah_per_ha==='number'){
     const digits=Math.abs(c.signed_uah_per_ha).toLocaleString('uk-UA',{maximumFractionDigits:2});
     assert(summary.replace(/\s/g,'').includes(digits.replace(/\s/g,'')),'Every eligible monetary value must appear in the summary');
   }
 }
 await page.locator('#екран').evaluate(el=>el.scrollTop=0);await capture('after-d1-1600');
 const focusShot=async name=>{await page.locator('#екран').evaluate(el=>{el.scrollTop+=document.querySelector('.е03-new-focus').getBoundingClientRect().top-el.getBoundingClientRect().top-8;});await capture(name);};
 await focusShot('after-d1-workspace-1600');
 const detailShot=async name=>{await page.locator('#екран').evaluate(el=>{el.scrollTop+=document.querySelector('#е03-new-detail').getBoundingClientRect().top-el.getBoundingClientRect().top-12;});await capture(name);};
 await detailShot('after-d1-analysis-1600');
 const width=await page.locator('.е03-new-focus').evaluate(el=>el.getBoundingClientRect().width);
 await page.locator('[data-f03-list-toggle]').click();
 assert((await page.locator('.е03-new-focus').evaluate(el=>el.getBoundingClientRect().width))>width+100);
 await page.locator('[data-f03-list-toggle]').click();
 // All petals update both the context and detail without replacing the field list.
 const nav=await page.locator('.е03-new-field-scroll').elementHandle();
 for(const key of await page.locator('[data-f03-group]').evaluateAll(xs=>xs.map(x=>x.dataset.f03Group))){
   await розкрити();await page.locator(`[data-f03-group="${key}"]`).click();await розкрити();
   assert.equal(await page.locator(`[data-f03-group="${key}"]`).getAttribute('aria-pressed'),'true');
   assert.equal(await page.locator('.е03-new-context h3').innerText(),await page.locator('.е03-new-detail-head h3').innerText());
   assert(await nav.evaluate(el=>el.isConnected));
 }
 await розкрити();await page.locator('[data-f03-group="sowing"]').click();
 await page.locator('[data-weather-day]').first().waitFor({state:'attached',timeout:180000});await розкрити();
 assert.equal(await page.locator('.е03-new-context .е03-supported-money .е03-money-quad-cell').count(),4,'All four independent D2 readings stay visible');
 assert.equal(await page.locator('.е03-sowing-window').count(),1,'D2 explains the factual date and timing class');
 const windowText=await page.locator('.е03-sowing-window').innerText();
 const chosenSeason=before.seasons[binding.season_index];
 const windowJ=chosenSeason.directions.find(d=>d.direction_key==='sowing')?.component_assessments?.d2_client_projection?.J||{};
 if(windowJ.assessed_core_from){
   const fmt=d=>d.slice(8,10)+'.'+d.slice(5,7);
   assert(windowText.includes(fmt(windowJ.assessed_core_from))&&windowText.includes(fmt(windowJ.assessed_core_to)),'Verified calendar bounds must be visible');
 }else assert(windowText.includes('відхилення в днях не показуємо'),'Absent verified calendar bounds never become invented day offsets');
 assert((await page.locator('.е03-date-history').innerText()).includes('т/га'),'D2 history includes factual seasonal yields');
 assert.equal(await page.locator('.е03-weather-reading').count(),1,'Daily weather has a concise numeric reading');
 const weatherResponse=await fetch(`${base}/api/${encodeURIComponent('екран-03-аналітика-події')}?${new URLSearchParams({господарство:farm,поле:field,подія:event,джерело:before.source_revision})}`).then(r=>r.json());
 assert.equal(weatherResponse.event_id,event);assert.equal(weatherResponse.weather.rows.length,29);
 assert.equal(weatherResponse.weather.is_field_sensor_measurement,false);
 assert(!/recommended_date|candidate_windows|planner|policy_signals/.test(JSON.stringify(weatherResponse)));
 await page.locator('[data-weather-day]').focus();await page.keyboard.press('ArrowRight');
 assert((await page.locator('[data-weather-readout]').innerText()).includes(weatherResponse.weather.rows[15].date));
 assert.equal(new URL(page.url()).searchParams.get('подія'),event,'Weather slider never changes production event');
 await page.locator('[data-f03-jump-factors]').click();
 await page.waitForFunction(()=>document.querySelector('#е03-new-detail').getBoundingClientRect().top<150);
 await detailShot('after-d2-analysis-1600');
 await page.locator('#екран').evaluate(el=>el.scrollTop+=620);await capture('after-d2-evidence-1600');
 await page.locator('[data-f03-view="HISTORICAL_PORTRAIT"]').click();
 assert((await page.locator('#е03-new-detail').innerText()).includes('Історичний портрет'));
 await detailShot('after-d2-portrait-1600');
 await page.locator('[data-f03-view="SEASON"]').click();
 await page.locator('[data-weather-day]').waitFor();
 for(const w of [1366,600]){
   await page.setViewportSize({width:w,height:w===1366?768:1000});
   await page.locator('#екран').evaluate(el=>el.scrollTop=0);await capture('after-d2-'+w);
   const overflow=await page.locator('.е03-new-focus').evaluate(el=>el.scrollWidth-el.clientWidth);
   assert(overflow<=2,`Horizontal overflow at ${w}: ${overflow}`);
   assert.equal(await page.locator('[data-f03-group]').count(),9);
   if(w===600)assert((await page.locator('.е03-new-field-scroll').evaluate(el=>el.clientHeight))>=60,'Mobile navigator has a usable scrolling area');
   const boxes=await page.locator('[data-f03-group]').evaluateAll(nodes=>nodes.map(n=>{const b=n.getBoundingClientRect();return {x:b.x,y:b.y,w:b.width,h:b.height};}));
   for(let a=0;a<boxes.length;a++)for(let b=a+1;b<boxes.length;b++){
     const x=Math.min(boxes[a].x+boxes[a].w,boxes[b].x+boxes[b].w)-Math.max(boxes[a].x,boxes[b].x);
     const y=Math.min(boxes[a].y+boxes[a].h,boxes[b].y+boxes[b].h)-Math.max(boxes[a].y,boxes[b].y);
     assert(!(x>2&&y>2),`Petals ${a}/${b} overlap at ${w}`);
   }
   await focusShot('after-d2-workspace-'+w);
   await detailShot('after-d2-analysis-'+w);
 }
 await page.setViewportSize({width:1600,height:900});
 // Rapid field changes: the last selection owns both the summary and analysis.
 await page.locator(`[data-f03-field="${other}"]`).click();
 await page.locator(`[data-f03-field="${field}"]`).click();
 await розкрити();await page.locator('[data-graph-scope="new"] [data-f03-group="hybrid"]').waitFor({timeout:180000});
 assert.equal(new URL(page.url()).searchParams.get('поле'),field);
 assert((await page.locator('.е03-selected-event-summary').innerText()).includes(String(before.shared_selection.context.harvest_season)),'AUTO uses the latest completed event');
 assert(await nav.evaluate(el=>el.isConnected),'Field navigation stays mounted');
 assert(!await page.locator('.е03-new-focus').isHidden());
 assert.deepEqual(errors,[]);
 const after=await payload(field);
 assert.deepEqual(after.seasons,before.seasons,'All Y4/P2/D1/D2/money results unchanged');
 assert.deepEqual(after.historical_portrait,before.historical_portrait);
 // An explicit foreign event must remain invalid rather than showing another event's money.
 const invalidUrl=new URL(url(base));invalidUrl.searchParams.set('подія','invalid-event-for-browser-check');
 await page.goto(invalidUrl.toString());await ready();await page.locator('[data-f03-tab="money"]').first().click();
 await page.getByText('Обрану подію не підтверджено. Потрібно вибрати подію цього поля.',{exact:true}).waitFor({timeout:180000});
 assert.equal(new URL(page.url()).searchParams.get('подія'),'invalid-event-for-browser-check');
 assert.equal(await page.locator('.е03-new-context .е03-money-quad-cell').count(),0);
 const invalidObservation=await fetch(`${base}/api/${encodeURIComponent('екран-03-аналітика-події')}?${new URLSearchParams({господарство:farm,поле:field,подія:'invalid-event-for-browser-check',джерело:before.source_revision})}`).then(r=>r.json());
 assert.equal(invalidObservation.є,false);
 assert.deepEqual(errors,[]);
 fs.writeFileSync(path.join(out,'browser-results.json'),JSON.stringify({passed:true,viewports:[1600,1366,600],petals:9,firstThreeTabs:true,numbersUnchanged:true,weatherPoint:weatherResponse.weather.weather_point,weatherDays:29,pageErrors:errors,sourceRevision:before.source_revision},null,2));
 fs.writeFileSync(path.join(out,'browser-requests.json'),JSON.stringify(requests,null,2));
 await page.context().tracing.stop({path:path.join(out,'browser-trace.zip')});
 await browser.close();console.log('PASS: real shell, nine petals, D1/D2, same event, weather, portrait, resize, collapse, field race, unchanged numeric contracts');
})().catch(e=>{console.error(e);process.exit(1);});
