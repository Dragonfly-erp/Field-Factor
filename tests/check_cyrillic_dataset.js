'use strict';
// Кириличні data-атрибути з дефісом (`data-нове-поле`) браузер НЕ перетворює
// на camelCase: у dataset вони лежать як `нове-поле`, а `dataset.новеПоле`
// завжди undefined. Через це сім кнопок і перемикачів мовчки нічого не
// робили (20.10.2026). Сторожа забороняє таке звертання: лише
// getAttribute('data-…') або dataset['…-…'].
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const тека = 'app/web';
const зламані = [];
const шаблон = /dataset(?:\[['"]([^'"]+)['"]\]|\.([\p{L}_][\p{L}\p{N}_]*))/gu;
for (const ім of fs.readdirSync(тека)) {
  if (!/\.(js|html)$/.test(ім)) continue;
  const рядки = fs.readFileSync(path.join(тека, ім), 'utf8').split('\n');
  рядки.forEach((рядок, і) => {
    for (const м of рядок.matchAll(шаблон)) {
      const ключ = м[1] || м[2];
      if (/[а-яіїєґ][А-ЯІЇЄҐ]/u.test(ключ)) зламані.push(`${ім}:${і + 1} ${ключ}`);
    }
  });
}
assert.deepEqual(зламані, [], 'Cyrillic camelCase dataset keys are always undefined:\n' + зламані.join('\n'));
console.log('check_cyrillic_dataset: OK');
