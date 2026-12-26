// M2-N 起点实验：ProgressBar 的 value/total 有没有真被谁读？
// 事实要分开测：① 盒表里有没有任何字段反映比例；② 两个不同 value 的盒表是否逐字节相同。
import fs from 'node:fs';

const api = new Function(
  fs.readFileSync('assets/render/lumen_api.js', 'utf8') +
  '; return { lumen_render, lumen_dispatch, lumen_version };'
)();

const mk = (v) => [
  'Column { id: "root", spacing: 12, padding: 16 }',
  `ProgressBar { id: "p", parent_id: "root", value: ${v}, total: 100 }`,
].join('\n');

const r0 = JSON.parse(api.lumen_render(mk(0)));
const r40 = JSON.parse(api.lumen_render(mk(40)));
const r100 = JSON.parse(api.lumen_render(mk(100)));
const rOver = JSON.parse(api.lumen_render(mk(180)));

const box = (r) => r.boxes.find((b) => b.id === 'p');
const keys = Object.keys(box(r0));
console.log('[A] 盒的字段:', keys.join(','));
console.log('[A] 盒里有没有任何比例字段:', keys.filter((k) => /pct|frac|value|total|prog|rate/.test(k)).join(',') || '(无)');

const pick = (r) => JSON.stringify(box(r));
console.log('[B] value=0   == value=40 ?', pick(r0) === pick(r40));
console.log('[B] value=0   == value=100?', pick(r0) === pick(r100));
console.log('[B] value=180 == value=100?', pick(rOver) === pick(r100), '(越界也没被钳)');
console.log('[B] value=0 盒:', pick(r0));

// ③ 两侧绘制是不是同一个写死的比例
const js = fs.readFileSync('assets/render/lumen_canvas.js', 'utf8');
const py = fs.readFileSync('tools/paint_layout.py', 'utf8');
console.log('[C] canvas 侧 ProgressBar 填充比例:', (js.match(/w \* ([\d.]+), h, h \/ 2, PRIMARY/) || [])[1]);
console.log('[C] paint 侧 ProgressBar 填充比例:', (py.match(/x \+ w \* ([\d.]+), y \+ h/) || [])[1]);
console.log('[C] 两侧都写死同一个数 = 声明里的 value 谁也没读');

console.log('版本 API=' + api.lumen_version());
