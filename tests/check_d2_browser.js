/* Real Windows application acceptance. GET requests only; no mocked responses. */
'use strict';
const assert=require('assert'),fs=require('fs'),path=require('path');
const base=process.env.FF_D2_BASE,farm=process.env.FF_D2_FARM,out=process.env.FF_D2_OUT,input=process.env.FF_D2_CASES;
if(!base||!farm||!out||!input){console.error('NOT RUN: isolated live app and private case list required');process.exit(2);}
const pw=require('playwright'),cases=JSON.parse(fs.readFileSync(input,'utf8'));
const receipt={browser:'Windows Chromium, fresh isolated profile',mocked_responses:0,write_requests:0,cases:[],page_errors:[]};
let browser,page;
const bad=/recommended_date|exact_comparator_dates|candidate_windows|candidate_date|action\.adjust_sowing_date|policy_parameters|machine_signals|optimal_sowing_date|shift_days|planning_private|solver_payload/i;
async function checkExport(expected,event,mode){
 const pending=page.waitForEvent('download');
 await page.locator('[data-f03-export="1"]').click();
 const download=await pending;
 assert.equal(download.suggestedFilename(),'FieldFactor-selected-assessment.json');
 const exported=JSON.parse(fs.readFileSync(await download.path(),'utf8'));
 assert.equal(exported.selected_event.production_event_id,event.production_event_id);
 assert.equal(exported.selected_event.canonical_field_id,expected.canonical_field_id);
 assert.equal(exported.assessment_mode,mode);
 assert.equal(exported.assessment_revision.revision_id,expected.assessment_revision.revision_id);
 const binding=expected.event_bindings.find(b=>b.event.production_event_id===event.production_event_id);
 const season=binding.season_index==null?null:expected.seasons[binding.season_index];
 const projection=season?.directions.find(d=>d.direction_key==='sowing')?.component_assessments?.d2_client_projection||binding.d2_projection;
 assert.deepEqual(exported.season_assessment,season);
 assert.deepEqual(exported.d2_projection,projection);
 assert(!bad.test(JSON.stringify(exported)),'Planning data in exported assessment');
 assert(!('seasons' in exported),'Export must not include other selected-event assessments');
 await download.delete();
}
(async()=>{
 browser=await pw.chromium.launch({executablePath:require('./browser_runtime').chromiumPath(pw),headless:true});
 page=await browser.newPage({viewport:{width:1440,height:1000}});page.setDefaultTimeout(30000);
 page.on('pageerror',e=>receipt.page_errors.push(e.message));
 page.on('request',r=>{if(!['GET','HEAD','OPTIONS'].includes(r.method()))receipt.write_requests++;});
 await page.goto(base+'/web/'+encodeURIComponent('звіт.html')+'?'+new URLSearchParams({господарство:farm})+'#03',{waitUntil:'domcontentloaded'});
 await page.locator('[data-f03-field]').first().waitFor({timeout:180000});
 for(const c of cases){
  const field=page.locator(`[data-f03-field="${c.field}"]`).first();
  if(!await field.isVisible())await page.locator('[data-f03-list-toggle]').first().click();
  await field.click();await page.locator('[data-f03-tab="money"]').click();
  await page.locator('[data-f03-group="sowing"]').waitFor({timeout:240000});
  await page.locator('[data-f03-group="sowing"]').click();
  const card=page.locator('.е03-d2');await card.waitFor();
  await page.waitForFunction(({crop,season})=>{const x=document.querySelector('.е03-d2-context');return x&&x.textContent.includes(crop)&&x.textContent.includes(String(season));},{crop:c.crop,season:c.season});
  const response=await page.request.get(base+'/api/'+encodeURIComponent('екран-03-поле')+'?'+new URLSearchParams({господарство:farm,поле:c.field}));
  assert(response.ok());const body=await response.json(),payload=body.екран_03,p=payload.d2_current.projection;
  assert.equal(p.context.harvest_season,c.season);assert.equal(p.context.crop,c.crop);
  if(c.unfinished_2026_present){assert.equal(c.season,2025);assert.equal(p.context.harvest_season,2025,'Unfinished 2026 displaced completed 2025');}
  assert.equal(p.sowing_date.factual_single_day||null,c.date);
  assert.equal(p.context.sowing_year||null,c.sowing_year);
  const matching=payload.seasons.find(s=>s.season===c.season&&s.crop===c.crop);
  const d1=matching?.directions.find(d=>d.direction_key==='hybrid');
  const ownYears=d1?.component_assessments?.rate_expert_response?.future_yield_baseline?.source_seasons;
  const climateYears=p.J.admissible_weather_years;
  if(ownYears?.length&&climateYears>0&&ownYears.length!==climateYears){
    assert(d1.method_version&&p.context.method_version);
    assert.notEqual(d1.method_version,p.context.method_version);
    receipt.independent_evidence_windows_verified=true;
  }
  assert.equal(await page.locator('[data-f03-group]').count(),9);assert.equal(await page.locator('[data-f03-tab]').count(),4);
  assert.equal(await card.locator('[data-d2-cell]').count(),4);
  for(const [key,cell] of Object.entries(p.cells)){
    if(cell.value_t_ha!=null){assert(Number.isFinite(cell.value_t_ha));assert.equal(cell.evidence_strength,'LOW');}
    else if(cell.low==null)assert(cell.blockers.length,'Missing cell requires a named reason: '+key);
    if(cell.value_uah_per_ha!=null){assert(Number.isFinite(cell.value_uah_per_ha));assert.equal(cell.units,'UAH_PER_HA');assert((await card.locator(`[data-d2-cell="${key}"]`).innerText()).includes('грн/га'));}
  }
  assert(['CORE','ACCEPTABLE','OUTSIDE','UNKNOWN'].includes(p.J.class));assert(payload.d2_current.privacy.passed);
  assert(!bad.test(JSON.stringify(payload)),'Planning data in full actual payload');
  assert(!bad.test(await page.content()),'Planning data in DOM');
  assert.equal(await page.locator('[data-f03-action]').count(),0);
  for(const [key,cell] of Object.entries(p.cells))if(cell.value_t_ha==null&&cell.low==null)
    assert(!/\b0[,.]0*\s*(т\/га|грн\/га)/.test(await card.locator(`[data-d2-cell="${key}"]`).innerText()),'Missing result was rendered as zero');
  if(c.date)assert((await card.innerText()).includes(c.date));else assert((await card.innerText()).includes('Дату не встановлено'));
  await card.scrollIntoViewIfNeeded();await page.screenshot({path:path.join(out,c.case+'-private.png'),fullPage:false});
  assert.equal(payload.assessment_revision?.state,'SAVED','Actual assessment must have a durable archive copy');
  await checkExport(payload,payload.shared_selection.context,'CURRENT_DISPLAYED');
  await page.locator('[data-f03-history="1"]').click();
  await page.locator('[data-f03-revision]').first().waitFor();
  await page.locator('[data-f03-revision]').first().click();
  await card.waitFor();
  assert((await page.locator('[data-assessment-history]').innerText()).includes('Архівна оцінка'));
  assert((await card.innerText()).includes(String(c.season)));
  const archivedResponse=await page.request.get(base+'/api/'+encodeURIComponent('екран-03-історія')+'?'+new URLSearchParams({господарство:farm,поле:payload.canonical_field_id,ревізія:payload.assessment_revision.revision_id}));
  const archivedBody=await archivedResponse.json();
  assert.equal(archivedBody.is_current_evaluation,false);
  assert.deepEqual(archivedBody.екран_03.d2_current.projection.cells,p.cells,'Saved D2 numbers must be byte-equivalent values');
  await checkExport(archivedBody.екран_03,archivedBody.екран_03.shared_selection.context,'ARCHIVED');
  await page.locator('[data-f03-refresh="1"]').click();await card.waitFor();
  assert((await page.locator('[data-assessment-history]').innerText()).includes('Поточна оцінка'));
  receipt.actual_assessment_archive_verified=true;
  const older=(payload.event_bindings||[]).find(b=>b.season_index!=null&&b.event.harvest_season<c.season);
  if(older){
    await page.locator(`[data-f03-event="${older.event.production_event_id}"]`).first().click();
    await page.locator('[data-f03-group="sowing"]').click();
    assert((await card.innerText()).includes(String(older.event.harvest_season)),'D2 must follow the shared explicit event');
    assert((await page.locator('.е03-money-heading').innerText()).includes(String(older.event.harvest_season)),'Header and D2 differ');
    await page.locator('[data-f03-view="HISTORICAL_PORTRAIT"]').click();
    assert((await page.locator('.е03-decision-detail').innerText()).includes('Історичний портрет'));
    await page.locator('[data-f03-view="SEASON"]').click();
    assert((await card.innerText()).includes(String(older.event.harvest_season)),'Portrait reset selected event');
    await checkExport(payload,older.event,'CURRENT_DISPLAYED');
    await page.locator('[data-f03-current]').first().click();
    assert((await card.innerText()).includes(String(c.season)));
  }
  for(const tab of ['practice','factors','money']){await page.locator(`[data-f03-tab="${tab}"]`).click();}
  await page.locator('[data-f03-group="hybrid"]').click();assert.equal(await page.locator('.е03-d2').count(),0);
  await page.locator('[data-f03-group="sowing"]').click();
  receipt.cases.push({case:c.case,field_mask:c.label,harvest_season:c.season,crop:c.crop,sowing_year:c.sowing_year,recorded_day_visible:!!c.date,unfinished_2026_kept_out:!!c.unfinished_2026_present,full_payload_checked:true,dom_checked:true,nine_petals:true,four_tabs:true,shared_old_event_verified:!!older,numeric_cells:Object.values(p.cells).filter(v=>v.value_t_ha!=null).length});
  console.log('PASS '+c.case+' '+c.label);
 }
 await page.setViewportSize({width:600,height:900});await page.locator('.е03-d2').scrollIntoViewIfNeeded();
 assert(await page.locator('.е03-d2').evaluate(e=>e.scrollWidth<=e.clientWidth+1),'D2 overflows at narrow width');
 await page.screenshot({path:path.join(out,'narrow-private.png'),fullPage:false});receipt.narrow_layout=true;
 await page.goto(base+'/web/'+encodeURIComponent('звіт.html')+'?'+new URLSearchParams({господарство:farm,поле:cases[0].field,подія:'ABSENT-SYNTHETIC-EVENT'})+'#03',{waitUntil:'domcontentloaded'});
 await page.locator('[data-f03-tab="money"]').waitFor();await page.locator('[data-f03-tab="money"]').click();
 await page.locator('.е03-d2').waitFor({timeout:240000});
 assert((await page.locator('.е03-d2').innerText()).includes('Обрану подію не підтверджено'));
 assert.equal(await page.locator('.е03-petal-money').count(),0,'Invalid URL retained monetary chips from another event');
 assert.equal(await page.locator('[data-f03-export]').count(),0,'Invalid selection cannot export latest');
 receipt.actual_selected_event_export_verified=true;
 receipt.invalid_event_url_has_no_fallback=true;
 assert.deepEqual(receipt.page_errors,[]);assert.equal(receipt.write_requests,0);receipt.passed=true;
 assert(receipt.independent_evidence_windows_verified,'At least one real same-event D1/D2 pair must retain different evidence depths');
})().catch(e=>{receipt.passed=false;receipt.error=e.stack;console.error(e.stack);process.exitCode=1;}).finally(async()=>{
 if(page&&!receipt.passed){await page.screenshot({path:path.join(out,'failure-private.png'),fullPage:false}).catch(()=>{});fs.writeFileSync(path.join(out,'failure-private.txt'),await page.locator('body').innerText().catch(()=>''));}
 fs.writeFileSync(path.join(out,'browser-receipt.json'),JSON.stringify(receipt,null,2));if(browser)await browser.close();
});
