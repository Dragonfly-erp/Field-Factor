import {readFileSync,writeFileSync} from 'node:fs';
const r=n=>readFileSync(new URL(n,import.meta.url),'utf8');
let h=r('index.template.html').replace('/* TOKENS */',()=>r('tokens.css')).replace('/* COMPONENTS */',()=>r('components.css')).replace('/* SNAPSHOT */',()=>r('snapshot.json').replace(/</g,'\\u003c')).replace('/* SCRIPT */',()=>r('components.js'));
writeFileSync(new URL('FieldFactor_A0.html',import.meta.url),h);
