// R4 shared build; R3 remains immutable. Source-only DEMO; no app/SkyCore changes.
import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {fileURLToPath} from "node:url";
function materialize(source,mode,hashes){
  if(!["partial","rich","minimal"].includes(mode))throw Error("Unknown mode");
  const x=n=>{if(!source[n])throw Error("Missing "+n);return source[n]};
  const cat=x("catalog.json"),a=x(mode+"-fields.json"),s=x(mode+"-spatial.json"),r=x(mode+"-results.json"),cb=x("casebook.json").entries[mode],h1=x(mode+"-history-2021-2023.json"),h2=x(mode+"-history-2024-2026.json");
  for(const f of [a,s,r,h1,h2])if(f.view!==mode||f.status!=="DEMO_ONLY")throw Error("Wrong source view");
  const alpha="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
  const weather=Object.fromEntries(["W1","W2","W3"].map(z=>[z,Object.fromEntries(Object.entries(x("weather-"+z+".json").daily).map(([y,ds])=>[y,ds.flat().map(v=>{const n=Math.round(v*10)+500;if(n<0||n>4095)throw Error("weather encoding range");return alpha[n>>6]+alpha[n&63]}).join("")]))]));
  return {name:cat.name,crop:Object.fromEntries(Object.entries(cat.crop).map(([k,v])=>[k,{name:v.name,winter:v.winter}])),products:Object.fromEntries(Object.entries(cat.prod).map(([k,v])=>[k,v.name])),productCatalog:cat.prod,machines:cat.machines,prices:a.prices,fields:a.fields,soil:a.soil,history:[...h1.records,...h2.records],relative:r.relative,crops:r.crops,profiles:r.profiles,typing:r.typing,comparisons:r.comparisons,findings:r.findings,actions:r.actions,questions:r.questions,maps:s.maps,satellite:s.satellite,casebook:{...cb,source_view:mode},weather,hashes,ledger:r.ledger,scenarios:r.scenarios,money_2026:r.money_2026,source_commit:"efbc5a9622a760dad7d2232587b4687331ad7c04"};
}

function utf8(s){const a=[];for(const ch of s){let c=ch.codePointAt(0);if(c<128)a.push(c);else if(c<2048)a.push(192|(c>>6),128|(c&63));else if(c<65536)a.push(224|(c>>12),128|((c>>6)&63),128|(c&63));else a.push(240|(c>>18),128|((c>>12)&63),128|((c>>6)&63),128|(c&63))}return Uint8Array.from(a)}

function lz4(b){
 const o=[],last=new Int32Array(65536).fill(-1),n=b.length;let i=0,a=0;
 const ext=v=>{while(v>=255){o.push(255);v-=255}o.push(v)};
 const seq=j=>(b[j]|b[j+1]<<8|b[j+2]<<16|b[j+3]<<24);
 while(i+12<n){const key=(Math.imul(seq(i),2654435761)>>>16),p=last[key];last[key]=i;
   if(p<0||i-p>65535||seq(p)!==seq(i)){i++;continue}
   let m=4;while(i+m<n-5&&b[p+m]===b[i+m])m++;
   let lit=i-a,ml=m-4;o.push((Math.min(lit,15)<<4)|Math.min(ml,15));if(lit>=15)ext(lit-15);for(let j=a;j<i;j++)o.push(b[j]);let off=i-p;o.push(off&255,off>>8);if(ml>=15)ext(ml-15);i+=m;a=i;
 }
 let lit=n-a;o.push(Math.min(lit,15)<<4);if(lit>=15)ext(lit-15);for(let j=a;j<n;j++)o.push(b[j]);return Uint8Array.from(o);
}

function b64(b){const a="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";let s="";for(let i=0;i<b.length;i+=3){const x=b[i],y=b[i+1]??0,z=b[i+2]??0;s+=a[x>>2]+a[((x&3)<<4)|(y>>4)]+(i+1<b.length?a[((y&15)<<2)|(z>>6)]:"=")+(i+2<b.length?a[z&63]:"=")}return s}

function patchHtml(base,mode){
 let h=base;
 const rep=(a,b)=>{if(!h.includes(a))throw Error("Missing R3 anchor "+a.slice(0,110));h=h.replace(a,()=>b)};
 const all=(a,b)=>{if(!h.includes(a))throw Error("Missing R3 anchor "+a.slice(0,110));h=h.split(a).join(b)};
 rep('function windowFor(h,k){','function windowFor(h,k){if(!h||!h.crop)return null;');
 rep('s.map(dm).join("–")+(C[c].winter?', '(s?.map(dm).join("–")??"—")+(C[c].winter?');
 rep('k.map(dm).join("–"),freq(b,','(k?.map(dm).join("–")??"—"),freq(b,');
 rep('windowFor(b[0],"critical").map(dm).join("–")','windowFor(b[0],"critical")?.map(dm).join("–")??"—"');
 rep('group(rs,h=>h.crop+"|"+F.get(h.field_id).zone).map(([k,b])=>{let h=b[0],zz=F.get(h.field_id).zone,w=windowFor(h,"critical")','group(rs.filter(h=>windowFor(h,"critical")),h=>h.crop+"|"+F.get(h.field_id).zone).map(([k,b])=>{let h=b[0],zz=F.get(h.field_id).zone,w=windowFor(h,"critical")');
 all('C[h.crop].winter','C[h.crop]?.winter');
 rep('cols[codes.indexOf(h.crop)%6]}55','(cols[codes.indexOf(h.crop)%6]??"#a8b0a6")}55');
 rep('E(a.condition+" · "+a.status)','E((a.condition??"Умови не надано")+" · "+(a.status??"Статус не визначено"))');
 rep('E(x.condition+" · "+x.mode)','E((x.condition??"Умови не надано")+" · "+(x.mode??"Режим не визначено"))');
 rep('is=h.id===zonal.season_id','is=h.id===zonal?.season_id');
 rep('function zonalBlock(h){','function zonalBlock(h){\nif(!zonal)return panel("Порівняння рівномірної та зональної практики","Для цього режиму",empty("Кейс B/U/Z не надано. Потрібні придатні карти, обґрунтування відгуку й витрати; це не нульова вигода."));');
 rep('note("Зональність не 44 914 грн, а додаткові 15 742 грн щодо поліпшеного рівномірного варіанта. Це не чистий прибуток і не сума з 05/09.")','note("Зональність — додатковий контраст Z−U: "+money(Z.net_change_uah-U.net_change_uah)+", не Z−B: "+money(Z.net_change_uah-B.net_change_uah)+". Це не чистий прибуток і не сума з 05/09.")');
 rep('selected(rs,"D024")','selected(rs,D.casebook?.examples?.multilayer_field?.season_id?.split("-")[0])');
 rep('note("B/U/Z — окремий кейс D036, не включено до пакетів. "+jump("D036","07",2026,"Відкрити B/U/Z"))','(D.casebook?.zonal?note("B/U/Z — окремий кейс, не включено до пакетів. "+jump(D.casebook.zonal.field_id,"07",2026,"Відкрити B/U/Z")):note("B/U/Z для цього набору не надано."))');
 rep('DEMO_ONLY · partial · 040a3d4f9c4cdc47f810724c51a4c88ac84da1b8','DEMO_ONLY · '+mode+' · efbc5a9622a760dad7d2232587b4687331ad7c04');
 all('DEMO_ONLY / partial','DEMO_ONLY / '+mode);
 all('Дані R2-v1 / partial','Дані R2-v1 / '+mode);
 all('DEMO ONLY · PARTIAL','DEMO ONLY · '+mode.toUpperCase());
 all('partial-spatial.json',mode+'-spatial.json');
 all('partial-results.json',mode+'-results.json');
 all('Пороги з partial-results','Пороги з '+mode+'-results');
 all('всього partial (','всього '+mode+' (');
 rep('Еталонний макет · R3 / 00–09','Еталонний звіт · R4 / 00–09');
 rep('РОЗДІЛИ · R3','РОЗДІЛИ · R4');
 rep('R3 · на погодження','R4 · перевірка');
 rep('R3 · 01–04, 06–09 погоджені · 05 підготовлено · 00 на погодження','R4 · 05/00 і фінальне приймання відкриті');
 rep('FieldFactor · R3 · ДЕМО Агропростір','FieldFactor · R4 · ДЕМО Агропростір');
 // The explicit UNKNOWN crop filter keeps the registry available without assigning a crop.
 rep('...codes.map(c=>[c,cname(c)])],state.crop))+filter("Поле"','...codes.map(c=>[c,cname(c)]),...(D.history.some(h=>!h.crop)?[["unknown","Культура невідома"]]:[])],state.crop))+filter("Поле"');
 all('(state.crop==="all"||h.crop===state.crop)','(state.crop==="all"||h.crop===state.crop||(state.crop==="unknown"&&!h.crop))');
 rep('function page(p){state.page=p;win.history?.replaceState(null,"","#"+p);render();win.scrollTo?.(0,0)}','function page(p){if(!nav[p])return;state.page=p;if(win.location.hash!=="#"+p)win.history?.pushState(null,"","#"+p);render();win.scrollTo?.(0,0)}\nwin.addEventListener?.("popstate",()=>{let p=win.location.hash.slice(1)||"00";if(nav[p]&&p!==state.page){state.page=p;close();render()}});\nwin.addEventListener?.("hashchange",()=>{let p=win.location.hash.slice(1)||"00";if(nav[p]&&p!==state.page){state.page=p;close();render()}});');
 // A missing crop cannot be used for the calendar or causal comparisons.
 rep('let g=group(rs,h=>h.crop);for(let i=0;i<g.length;i++)','let g=group(rs.filter(h=>h.crop),h=>h.crop);for(let i=0;i<g.length;i++)');
 return h;
}

function compile(base,D,mode){
 let h=patchHtml(base,mode),raw=utf8(JSON.stringify(D)),encoded=b64(lz4(raw));
 h=h.replace(/(<script id="payload"[^>]*>)[\s\S]*?(<\/script>)/,(_,a,b)=>a+encoded+b);
 if(!h.includes("unlz4(bytes,2701517)"))throw Error("Decode anchor absent");
 return h.replace("unlz4(bytes,2701517)","unlz4(bytes,"+raw.length+")");
}

export {materialize,utf8,lz4,b64,patchHtml,compile};

const BASE="efbc5a9622a760dad7d2232587b4687331ad7c04";
const sha=b=>createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");
const here=n=>fileURLToPath(new URL(n,import.meta.url));
function build(){
 const base=readFileSync(here("../pages/00.html"));
 if(sha(base)!=="435c46eb748e75935cc837b9b2852582be4fd7ed")throw Error("Unexpected R3 base");
 const manifest={status:"DEMO_ONLY",base_commit:BASE,base_html:sha(base),modes:{}};
 for(const mode of ["partial","rich","minimal"]){
   const names=["catalog.json","weather-W1.json","weather-W2.json","weather-W3.json","casebook.json",...["fields","history-2021-2023","history-2024-2026","spatial","results"].map(f=>mode+"-"+f+".json")];
   const src={},hashes={};for(const n of names){let b=readFileSync(here("../demo/"+n));src[n]=JSON.parse(b.toString("utf8"));hashes[n]=sha(b)}
   const D=materialize(src,mode,hashes);
   if(D.fields.length!==100||D.history.length!==600)throw Error("Unexpected bank");
   const html=compile(base.toString("utf8"),D,mode),name=mode==="partial"?"FieldFactor_Report.html":"FieldFactor_Report_"+mode+".html";
   writeFileSync(here(name),html);manifest.modes[mode]={sources:hashes,html:name,html_blob:sha(Buffer.from(html)),payload_bytes:utf8(JSON.stringify(D)).length};
 }
 writeFileSync(here("SOURCE_MANIFEST.json"),JSON.stringify(manifest,null,2)+"\n");
}
if(process.argv[1]===here("build-report.mjs"))build();
