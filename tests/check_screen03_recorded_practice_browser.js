/* Real recorded practice must remain useful when a yield effect is absent. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const base=process.env.FF_SCREEN03_BASE,farm=process.env.FF_SCREEN03_FARM;
const field=process.env.FF_SCREEN03_FIELD,out=process.env.FF_SCREEN03_EVIDENCE;
assert(base&&farm&&field&&out,'MISSING_EXPLICIT_PRIVATE_ACCEPTANCE_INPUTS: runtime, farm, field and evidence directory required');
const {chromium}=require('playwright');
const query=values=>new URLSearchParams({господарство:farm,поле:field,...values});
const read=async(route,args={})=>{const r=await fetch(base+'/api/'+encodeURIComponent(route)+'?'+query(args));assert(r.ok);return r.json();};
const compact=s=>s.replace(/\s/g,'');
const formatted=(n,d=2)=>Number(n).toLocaleString('uk-UA',{maximumFractionDigits:d});
(async()=>{
 const data=await read('екран-03-поле'),p=data.екран_03;
 assert(data.є);
 const bindings=p.event_bindings.filter(b=>b.season_index!=null);
 const binding=bindings.sort((a,b)=>b.event.harvest_season-a.event.harvest_season)[0];
 const event=binding.event.production_event_id, season=p.seasons[binding.season_index];
 const analytics=await read('екран-03-аналітика-події',{подія:event,джерело:p.source_revision});
 assert(analytics.є);assert.equal(analytics.event_id,event);
 assert(analytics.practice_history.rows.length>0);
 fs.mkdirSync(out,{recursive:true});
 const browser=await chromium.launch({executablePath:require('./browser_runtime').chromiumPath({chromium}),headless:true});
 const page=await browser.newPage({viewport:{width:1600,height:1000}}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto(base+'/звіт?'+query({екран:'03',подія:event}));
 await page.locator('[data-f03-tab="money"]').click();
 const petal=key=>page.locator('[data-graph-scope="new"] [data-f03-group="'+key+'"]');
 /* Схема пелюсток з 20.10.2026 — під розкриттям (як у check_d2_browser.js): відкриваємо, як користувач. */
 await page.locator('[data-graph-scope="new"]').first().waitFor({state:'attached',timeout:240000});
 await page.locator('[data-graph-scope="new"]').first().evaluate(n=>{for(let q=n.parentElement;q;q=q.parentElement)if(q.tagName==='DETAILS'&&!q.open)q.open=true;});
 await petal('hybrid').waitFor({timeout:240000});await petal('hybrid').click();
 const table=page.locator('[data-event-analysis="practice"] table');
 await table.waitFor({timeout:180000});
 const checkTable=async()=>{
   const rows=table.locator('tbody tr');assert.equal(await rows.count(),analytics.practice_history.rows.length);
   for(let i=0;i<analytics.practice_history.rows.length;i++){
     const expected=analytics.practice_history.rows[i],cells=rows.nth(i).locator('td');
     assert.equal(await cells.nth(0).innerText(),String(expected.harvest_season));
     assert.equal(await cells.nth(1).innerText(),expected.date||'—');
     const nutrients=[expected.nitrogen_kg_ha,expected.phosphorus_kg_ha,expected.potassium_kg_ha];
     assert.deepEqual((await cells.nth(4).innerText()).split('/').map(v=>v.trim()==='—'?null:Number(compact(v).replace(',','.'))),nutrients.map(v=>v==null?null:Number(v.toFixed(1))));
     if(expected.rate!=null)assert(compact(await cells.nth(2).innerText()).includes(compact(formatted(expected.rate,1))));
   }
   assert.equal(await table.locator('tr.is-selected').count(),1);
 };
 await checkTable();
 const d1=season.directions.find(d=>d.direction_key==='hybrid').component_assessments;
 /* З 19.10.2026 (3585b4f) графік норми замінено «Історичною довідкою»: картка «Факт проти орієнтиру» зі смугою. */
 const band=page.locator('.е03-band-card .е03-band-track').first();
 await band.evaluate(n=>{for(let q=n.parentElement;q;q=q.parentElement)if(q.tagName==='DETAILS'&&!q.open)q.open=true;});
 assert(await band.isVisible());
 await page.locator('.е03-new-context').first().evaluate(n=>{for(let q=n;q;q=q.parentElement)if(q.tagName==='DETAILS'&&!q.open)q.open=true;});
 const summary=compact(await page.locator('.е03-new-context').innerText());
 assert(summary.includes(compact(formatted(d1.rate_expert_response.recorded_rate))));
 const resource=d1.rate_expert_response.seed_resource_loss;
 if(resource&&!resource.why_absent&&resource.loss_uah_ha?.central!=null){
   const resourceText=compact(await page.locator('.е03-new-context .е03-new-resource').innerText());
   assert(resourceText.includes(compact(formatted(resource.loss_uah_ha.central))),'Seed cost must stay visible even without yield attribution');
   assert(resourceText.includes('Недодається'),'Seed cost remains separate from yield valuations');
 }
 if(d1.rate_expert_response.state==='OUTSIDE_APPROVED_RESPONSE_DOMAIN'){
   assert(compact(await page.locator('#е03-new-detail').innerText()).includes('модельневизначає'));
   assert(summary.includes('Неоцінено'));
 }
 if(d1.rate_expert_response.past_assessment?.response_extension){
   assert(summary.includes('Модельнийштрафзавідхиленнянорми'));
   assert(summary.includes('Експертнеприпущення'));
   assert.equal(await page.locator('.е03-new-context .е03-supported-money section').count(),4);
   for(const pole of ['past','future']){
     const cell=d1.rate_bipolar_2x2[pole].EXTERNAL_LIBRARY_EVIDENCE;
     const amount=cell.owner_count_is_modelled?cell.owner_money_valuation?.signed_uah_per_ha:cell.signed_uah_per_ha;
     if(amount!=null)assert(summary.includes(compact(formatted(Math.abs(amount)))),'Approved capped amount reaches the right context');
     if(cell.owner_count_is_modelled){const всё=summary+compact(await page.locator('#е03-new-detail').innerText());assert(/М1000/.test(всё)&&/припущ/i.test(всё),'Modelled count must name the assumed M1000');}
   }
 }
 const shot=async(selector,name)=>{
   await page.locator('#екран').evaluate((el,sel)=>{el.scrollTop+=document.querySelector(sel).getBoundingClientRect().top-el.getBoundingClientRect().top-10;},selector);
   await page.screenshot({path:path.join(out,name+'.png')});
 };
 await shot('.е03-new-focus','d1-workspace');
 await shot('#е03-new-detail','d1-analysis');
 await shot('[data-event-analysis="practice"]','d1-practice');
 // These links must open the actual existing forms, including collapsed ancestors.
 await page.locator('[data-f03-open-tool="pair"]').click();
 assert(await page.locator('.е03-new-analysis [data-d1-pair-form]').isVisible());
 await page.locator('[data-f03-open-tool="fact"]').click();
 assert(await page.locator('.е03-new-analysis [data-d1-rate-fact]').isVisible());
 await petal('sowing').click();
 /* З 19.10.2026 (3585b4f) під «Сівбою» замість таблиці операцій — погода навколо сівби; таблицю перевірено під нормою. */
 await page.locator('[data-event-analysis="weather"] svg').first().waitFor({state:'attached'});
 await page.locator('.е03-new-context').first().evaluate(n=>{for(let q=n;q;q=q.parentElement)if(q.tagName==='DETAILS'&&!q.open)q.open=true;});
 const d2=season.directions.find(d=>d.direction_key==='sowing').component_assessments.d2_client_projection;
 const d2Summary=compact(await page.locator('.е03-new-context').innerText());
 for(const cell of Object.values(d2.cells))if(cell.value_uah_per_ha!=null)
   assert(d2Summary.includes(compact(formatted(Math.abs(cell.value_uah_per_ha)))),'Every calculated D2 amount remains visible');
 await shot('.е03-new-focus','d2-workspace');await shot('#е03-new-detail','d2-analysis');
 await shot('[data-event-analysis="weather"]','d2-weather');
 assert.deepEqual(errors,[]);
 fs.writeFileSync(path.join(out,'recorded-practice-results.json'),JSON.stringify({passed:true,event,historyRows:analytics.practice_history.rows.length,d1State:d1.rate_expert_response.state,pageErrors:errors},null,2));
 await browser.close();console.log('PASS: recorded practice, model range, real nutrient values, missing versus zero, same event, accessible pair/fact forms, D2 values and weather');
})().catch(e=>{console.error(e);process.exit(1);});
