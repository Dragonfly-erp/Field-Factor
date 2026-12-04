// R4.3 A1: existing materialized reports are inputs; never rewrite them.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
const here=fileURLToPath(new URL('.',import.meta.url));
const read=p=>readFileSync(new URL(p,import.meta.url),'utf8');
const blob=s=>createHash('sha1').update(`blob ${Buffer.byteLength(s)}\0`).update(s).digest('hex');
const inputs={partial:['FieldFactor_Report.html','5b7ce4adbf91a638387227c12a5780b6f736c813'],rich:['FieldFactor_Report_rich.html','0203e141efaf3c94f800570bf585c52a8dde8532'],minimal:['FieldFactor_Report_minimal.html','69f5b3de4ca298eceeb9ebe9a8c0f32a9317ca2a']};
// The same pure transform is replayed by the connector before writing all outputs.
export function adapt(base,tokens,css,js){
  let h=base;
  function replace(a,b){if(h.split(a).length!==2)throw Error('Missing/ambiguous anchor '+a.slice(0,120));h=h.replace(a,()=>b);}
  replace('</style></head>',`</style>\n<style id="ff-a0-tokens">${tokens}</style>\n<style id="ff-a0-report-adapter">${css}</style>\n</head>`);
  replace('<script>function unlz4',`<script id="ff-a0-report-adapter-js">${js}</script>\n<script>\nfunction unlz4`);
  replace('})[state.page]();doc.title=', '})[state.page]();win.FFReportA0?.render(doc,state.page);doc.title=');
  replace('$("back").classList.add("open");$("drawer").focus()', '$("back").classList.add("open");win.FFReportA0?.drawer(doc);$("drawer").focus()');
  replace('function close(){$("drawer").classList.remove("open");$("back").classList.remove("open")}', 'function close(){const was=$("drawer").classList.contains("open");$("drawer").classList.remove("open");$("back").classList.remove("open");if(was)win.FFReportA0?.close(doc)}');
  replace('state.page=["#00","#01","#02","#03","#04","#05","#06","#07","#08","#09"].includes(win.location.hash)?win.location.hash.slice(1):"00";render();','state.page=["#00","#01","#02","#03","#04","#05","#06","#07","#08","#09"].includes(win.location.hash)?win.location.hash.slice(1):"01";render();');
  replace('Наступні розділи 03–09 ще не створено.','Розділи 03–09 доступні у базовому R4; їхнє оформлення ще не фіналізовано в A1.');
  return h;
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
 const t=read('../a0/tokens.css'),css=read('../a0/report-adapter.css'),js=read('../a0/report-adapter.js');
 for(const [mode,[name,expected]] of Object.entries(inputs)){
  const source=read('../'+name);if(blob(source)!==expected)throw Error('Baseline changed: '+name);
  const out=adapt(source,t,css,js),fn=here+'FieldFactor_Report_A1'+(mode==='partial'?'':'_'+mode)+'.html';writeFileSync(fn,out);console.log(mode,blob(out));
 }
}
