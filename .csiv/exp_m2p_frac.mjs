// M2-P 实测：Slider 三态盒表 + 缺省 + 退化区间 + 与 prog 的隔离。
import fs from 'fs';

const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
    '; return {lumen_render, lumen_dispatch, lumen_version};'
)();

const ROOT = 'Column { id: "root", spacing: 8, padding: 16 }\n';
const src = (extra) => ROOT + `Slider { id: "s", parent_id: "root"${extra} }`;
const boxOf = (doc, id) => {
  const j = JSON.parse(doc);
  if (!j.boxes) return null;
  return j.boxes.find((b) => b.id === id) || null;
};
const fracOf = (extra) => {
  const b = boxOf(api.lumen_render(src(extra)), 's');
  return b ? b.frac : null;
};

console.log('version =', api.lumen_version());

const cases = [
  ['不写', ''],
  ['value:0', ', value: 0'],
  ['value:50', ', value: 50'],
  ['value:100', ', value: 100'],
  ['min:0 max:1000 value:500', ', min: 0, max: 1000, value: 500'],
  ['min:0 max:1000 value:0', ', min: 0, max: 1000, value: 0'],
  ['min:0 max:1000 value:1000', ', min: 0, max: 1000, value: 1000'],
  ['min:100 max:100 value:50', ', min: 100, max: 100, value: 50'],
  ['min:200 max:50 value:100', ', min: 200, max: 50, value: 100'],
  ['min:20 max:80 value:20', ', min: 20, max: 80, value: 20'],
  ['min:20 max:80 value:80', ', min: 20, max: 80, value: 80'],
  ['min:20 max:80 value:50', ', min: 20, max: 80, value: 50'],
  ['min:0 max:3 value:1', ', min: 0, max: 3, value: 1'],
  ['min:0 max:3 value:2', ', min: 0, max: 3, value: 2'],
  ['min:0 max:7 value:3', ', min: 0, max: 7, value: 3'],
];
for (const [k, s] of cases) console.log(String(fracOf(s)).padStart(5), ' ', k);

// 几何是否被 frac 带动
const g = (extra) => {
  const b = boxOf(api.lumen_render(src(extra)), 's');
  return JSON.stringify([b.x, b.y, b.w, b.h]);
};
console.log('\n几何 value:0   =', g(', value: 0'));
console.log('几何 value:100 =', g(', value: 100'));

// prog 与 frac 隔离：同屏放 ProgressBar 与 Slider
const both =
  ROOT +
  'ProgressBar { id: "p", parent_id: "root", value: 40 }\n' +
  'Slider { id: "s", parent_id: "root", value: 90 }';
const j = JSON.parse(api.lumen_render(both));
const pb = j.boxes.find((b) => b.id === 'p');
const sb = j.boxes.find((b) => b.id === 's');
console.log(`\n同屏隔离：p.prog=${pb.prog} p.frac=${pb.frac} s.prog=${sb.prog} s.frac=${sb.frac}`);

// state 注入能不能推动 frac
const st = api.lumen_dispatch(src(', value: 10'), 'value=s:70', -1, -1);
const stb = JSON.parse(st).boxes.find((b) => b.id === 's');
console.log(`state value=s:70 → frac = ${stb.frac}（声明 value:10 → ${fracOf(', value: 10')}）`);

// 真语料：js_screens.txt 是 `SCREEN|名|盒数|json` 行格式，不是 JSON
const raw = fs.readFileSync('js_screens.txt', 'utf8').split('\n').filter((l) => l.startsWith('SCREEN|'));
let n = 0;
const bads = [];
const kinds = new Set();
for (const line of raw) {
  const doc = JSON.parse(line.split('|')[3]);
  for (const b of doc) {
    n++;
    kinds.add(b.kind);
    if (b.frac !== 0) bads.push(`${b.id}:${b.kind}:${b.frac}`);
  }
}
console.log(`\n真语料 ${raw.length} 屏 ${n} 盒，frac 非 0 的：${bads.length} ${JSON.stringify(bads.slice(0, 5))}`);
console.log(`语料里的 kind：${[...kinds].sort().join(',')}`);
console.log(`盒尾长这样：${JSON.stringify(Object.keys(JSON.parse(raw[0].split('|')[3])[0]).slice(-4))}`);
