// Synthetic R2 casebook. Run node make-casebook.mjs
import {generate} from './generate.mjs';
import {writeFileSync} from 'node:fs';
function buildCasebook(files){
 const round=(x,p=2)=>Math.round(x*10**p)/10**p,sum=a=>a.reduce((s,x)=>s+x,0),avg=a=>sum(a)/a.length;
 const entries={};
 for(let mode of ["rich","partial","minimal"]){
   const fields=files[mode+"-fields.json"],h=[...files[mode+"-history-2021-2023.json"].records,...files[mode+"-history-2024-2026.json"].records],sp=files[mode+"-spatial.json"],result=files[mode+"-results.json"];
   const cur=h.filter(x=>x.harvest_year===2026),by=Object.fromEntries(h.map(x=>[x.id,x])),mapsBy={};for(let m of sp.maps)(mapsBy[m.season_id]??=[]).push(m);
   const sample=(arr,p)=>arr.find(p)?.id??null;
   const layerCase=h.filter(x=>x.harvest&&mapsBy[x.id]?.some(m=>m.kind==="yield_observed")&&mapsBy[x.id]?.some(m=>m.kind==="sowing_actual")).sort((a,b)=>b.harvest_year-a.harvest_year||(fields.soil.some(s=>s.field_id===b.field_id&&s.zone_id)?1:0)-(fields.soil.some(s=>s.field_id===a.field_id&&s.zone_id)?1:0))[0];
   const examples={positive_finding:sample(result.findings,x=>x.kind==="positive_history"),attributed_finding:sample(result.findings,x=>x.economics.included_in_demo_total),hypothesis:sample(result.findings,x=>x.kind==="hypothesis_or_observed_state"),liming_action:sample(result.actions,x=>x.financial_status==="DEMO_cost_only_no_payback"),unknown_type:result.profiles.find(x=>x.type==="unclassified")?.field_id??null,known_absence_tillage:sample(cur,x=>x.tillage.status==="confirmed_not_performed"),unknown_tillage:sample(cur,x=>x.tillage.status==="unknown"),partial_fertilization:sample(cur,x=>x.fertilization.status==="partial"),unknown_composition:sample(cur,x=>x.fertilization.operations.some(o=>o.materials.some(m=>m.product==="UNK"))),approximate_sowing_date:sample(cur,x=>x.sowing&&x.sowing.date.precision!=="day"),modeled_yield_only:sample(cur,x=>!x.harvest&&mapsBy[x.id]?.some(m=>m.kind==="yield_model")),no_yield_source:sample(cur,x=>!x.harvest&&!mapsBy[x.id]?.some(m=>m.kind==="yield_model")),multiple_care_materials:sample(cur,x=>x.care.operations.some(o=>o.materials?.length>1)),multilayer_field:layerCase?{season_id:layerCase.id,map_ids:mapsBy[layerCase.id].map(m=>m.id),soil_ids:fields.soil.filter(s=>s.field_id===layerCase.field_id).map(s=>s.id)}:null};
   let zonal=null;
   const field=by["D036-2026"],ms=mapsBy["D036-2026"]??[],ym=ms.find(m=>m.kind==="yield_model"),as=ms.find(m=>m.kind==="sowing_actual"),pr=fields.prices.find(p=>p.year===2026);
   if(field?.harvest&&field.sowing&&ym&&as&&pr){
     const index=[[0,1,4,5],[2,3,6,7],[8,9,12,13],[10,11,14,15]],zoneNames=["Q1 SW","Q2 SE","Q3 NW","Q4 NE"],areas=field.area_ha/4,rate=field.sowing.seeds_ha;
     const zones=index.map((cells,i)=>({zone_id:zoneNames[i],cells,area_ha:areas,model_yield_t_ha:round(avg(cells.map(k=>ym.values[k])),4),actual_seed_map_mean_seeds_ha:round(avg(cells.map(k=>as.values[k])),2),soil_sample_ids:fields.soil.filter(s=>s.field_id===field.field_id&&s.zone_id===field.field_id+"-Q"+(i+1)).map(s=>s.id)}));
     const rank=[...zones].sort((a,b)=>a.model_yield_t_ha-b.model_yield_t_ha),rankBy=Object.fromEntries(rank.map((z,i)=>[z.zone_id,i]));
     const specs=[{id:"B",name:"Умовна рівномірна база",change:z=>0,dy:z=>0,extra:0},{id:"U",name:"Покращений рівномірний варіант (ДЕМО)",change:z=>-3000,dy:z=>[.12,.08,-.05,-.03][rankBy[z.zone_id]],extra:0},{id:"Z",name:"Диференційований варіант (ДЕМО)",change:z=>rankBy[z.zone_id]<2?-6000:0,dy:z=>[.17,.12,0,0][rankBy[z.zone_id]],extra:100}];
     const variants=specs.map(x=>{let z=zones.map(z=>({zone_id:z.zone_id,area_ha:z.area_ha,rate_seeds_ha:rate+x.change(z),assumed_delta_yield_t_ha:x.dy(z),seed_saving_uah:round(-x.change(z)*z.area_ha*pr.seed_uah_1000.MZE/1000),assumed_delta_revenue_uah:round(x.dy(z)*z.area_ha*pr.crop_uah_t.MZE)}));let saved=round(sum(z.map(x=>x.seed_saving_uah))),gain=round(sum(z.map(x=>x.assumed_delta_revenue_uah))),extra=x.extra*field.area_ha;return {id:x.id,name:x.name,zones:z,seed_total:sum(z.map(a=>a.rate_seeds_ha*a.area_ha)),seed_saving_uah:saved,assumed_delta_yield_t:round(sum(z.map(a=>a.assumed_delta_yield_t_ha*a.area_ha)),3),assumed_delta_revenue_uah:gain,extra_cost_uah:extra,net_change_uah:round(saved+gain-extra)};});
     const c=[variants[1].seed_total===variants[2].seed_total,variants.every(v=>Math.abs(v.net_change_uah-v.seed_saving_uah-v.assumed_delta_revenue_uah+v.extra_cost_uah)<.011),sum(zones.map(z=>z.area_ha))===field.area_ha];
     if(c.some(x=>!x))throw Error("zonal comparison mismatch");
     zonal={status:"DEMO_ONLY_not_agronomic_recommendation",season_id:field.id,field_id:field.field_id,area_ha:field.area_ha,recorded_yield_t_ha:field.harvest.yield_t_ha,recorded_average_seeds_ha:rate,source_map_ids:[ym.id,as.id],reference:"2027 same-crop assumption for demonstration only; baseline = uniform mathematical reference at 2026 recorded mean, not claim historical map was uniform; 2026 synthetic prices held constant",mechanism:"Only trial hypothesis. No proven response or commercial prescription; zones ranked by synthetic modeled yield, not causal classification.",zones,variants,additional_zonal_vs_uniform_uah:round(variants[2].net_change_uah-variants[1].net_change_uah),checks:c};
   }
   entries[mode]={examples,zonal,source_view:mode};
 }
 return {status:"DEMO_ONLY",purpose:"Representative linked cases for R3; IDs resolve only in the same view. Missing = null; no filling from richer view.",entries};
}
writeFileSync(new URL('casebook.json',import.meta.url),JSON.stringify(buildCasebook(generate().files))+'\n');
