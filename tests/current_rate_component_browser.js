/* Component-only Chromium checks using an unchanged real API response.
 * This is not report navigation; check_screen03_rate_release_browser.js owns it.
 */
'use strict';
const assert=require('assert'),fs=require('fs');
async function run(mode){
  const payloadPath=process.env[mode==='card'?'FF_CARD_PAYLOAD':'FF_WALK_PAYLOAD'];
  let playwright;try{playwright=require('playwright');}catch(_){}
  const executable=require('./browser_runtime').chromiumPath(playwright);
  if(!payloadPath||!playwright||!executable){
    console.log('NOT RUN: component probe needs real API payload, Playwright and Chromium; not acceptance');
    if(process.env.FF_BROWSER_REQUIRED==='1')throw Error('Required component prerequisites missing');
    return;
  }
  const payload=JSON.parse(fs.readFileSync(payloadPath,'utf8'));
  const seasons=payload.екран_03?.seasons||[];
  const chosen=seasons.find(s=>(!process.env.FF_SEASON||String(s.season)===process.env.FF_SEASON)&&s.directions?.some(d=>d.direction_key==='hybrid'&&d.component_assessments?.rate_expert_response?.owner_matrix_version));
  assert(chosen,'Payload must contain the current owner-v2 rate route');
  const direction=chosen.directions.find(d=>d.direction_key==='hybrid');
  assert.equal(direction.component_assessments.product_scope.version,'D1_RATE_RELEASE_DEC_049');
  if(mode==='component'){
    const matrix=direction.component_assessments.rate_bipolar_2x2;
    assert.deepEqual(matrix.poles,['PAST_HISTORICAL','FUTURE_CONDITIONAL']);
    assert.equal(matrix.origins.length,2);
    for(const pole of ['past','future'])for(const origin of matrix.origins){
      const cell=matrix[pole][origin];assert(cell.state);
      if(cell.signed_t_ha==null)assert(cell.why_absent||cell.state);
    }
  }
  const js=fs.readFileSync('app/web/звіт-03.js','utf8'),css=fs.readFileSync('app/web/звіт-03.css','utf8');
  const start=js.indexOf('  const decisionGroups = ['),end=js.indexOf('\n  ];',start);
  const a=js.indexOf('  const screen03Labels = {'),b=js.indexOf('  function screen03DecisionGraph() {',a);
  assert(start>=0&&end>start&&a>=0&&b>a);
  const render=js.slice(start,end+5)+'\n'+js.slice(a,b);
  const browser=await playwright.chromium.launch({executablePath:executable,headless:true});
  try{
    const page=await browser.newPage({viewport:{width:mode==='card'?420:1180,height:1000}}),errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.setContent('<html lang="uk"><meta charset="utf-8"><style>'+css+'</style><body class="екран-03"><div id="probe"></div></body></html>');
    await page.evaluate(({render,direction,mode})=>{
      const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
      const num=(v,d=0)=>Number.isFinite(Number(v))?Number(v).toLocaleString('uk-UA',{minimumFractionDigits:d,maximumFractionDigits:d}):'—';
      const state={decisionChild:'Норма висіву'};
      const build=new Function('esc','num','state',render+'\nreturn '+(mode==='card'?'d1ExpertMarkup':'d1RateChildMarkup')+';')(esc,num,state);
      document.querySelector('#probe').innerHTML=build(direction);
      document.querySelectorAll('details').forEach(d=>d.open=true);
    },{render,direction,mode});
    const text=await page.locator('#probe').innerText();
    for(const pattern of [/LOW/,/насінин|нас\.\/га|кг\/га/,/минул/i,/майбутн/i,/не прогноз/,/Підстави оцінки/])assert.match(text,pattern);
    assert.doesNotMatch(text,/Не встановлено\s*0[,.]0/);
    assert.equal(await page.locator('.е03-expert').count(),1);
    const tones=await page.locator('.е03-expert').evaluate(host=>{
      const result={};for(const name of ['negative','positive','neutral']){
        const el=document.createElement('strong');el.className=name;host.append(el);result[name]=getComputedStyle(el).color;el.remove();
      }return result;
    });
    assert.notEqual(tones.negative,tones.positive);assert.notEqual(tones.negative,tones.neutral);
    const overflow=await page.locator('#probe').evaluate(el=>el.scrollWidth-el.clientWidth);assert(overflow<=2,'Component overflow: '+overflow);
    assert.deepEqual(errors,[]);
    console.log('PASS component-only '+mode+': current DEC-049 API payload, separate horizons, LOW/units/provenance, computed sign colors and width; no claim of full product navigation');
  }finally{await browser.close();}
}
module.exports={run};
