// M2-P 起点实验：Slider 的 value/min/max 有没有被谁读？
// 与 M2-N 的 ProgressBar 同型，但多一层：「值归 state」这个理由是否成立。
import fs from 'node:fs';

const api = new Function(
  fs.readFileSync('assets/render/lumen_api.js', 'utf8') +
  '; return { lumen_render, lumen_dispatch, lumen_input, lumen_version };'
)();

const mk = (v, extra) => [
  'Column { id: "root", spacing: 10, padding: 16 }',
  `Slider { id: "s", parent_id: "root"${v === null ? '' : ', value: ' + v}${extra || ''} }`,
].join('\n');

const boxOf = (r, id) => JSON.parse(r).boxes.find((b) => b.id === id);
const pick = (r) => JSON.stringify(boxOf(r, 's'));

console.log('=== 版本 ===');
console.log('API=' + api.lumen_version());

console.log('\n=== [A] 盒的字段 ===');
const b0 = boxOf(api.lumen_render(mk(0)), 's');
console.log(Object.keys(b0).join(','));
console.log('有没有位置/比例字段:', Object.keys(b0).filter((k) => /frac|pct|pos|value|min|max|prog/.test(k)).join(',') || '(无)');

console.log('\n=== [B] 不同 value 的盒是否相同 ===');
const r0 = api.lumen_render(mk(0));
const r50 = api.lumen_render(mk(50));
const r100 = api.lumen_render(mk(100));
console.log('value=0  盒:', pick(r0));
console.log('value=0 == value=50  ?', pick(r0) === pick(r50));
console.log('value=0 == value=100 ?', pick(r0) === pick(r100));

console.log('\n=== [C] min/max 有没有影响 ===');
const rMinMax = api.lumen_render(mk(500, ', min: 0, max: 1000'));
console.log('min:0 max:1000 value:500 盒 == value:50 盒 ?', pick(rMinMax) === pick(r50));

console.log('\n=== [D] state 里有什么（首帧） ===');
const doc = JSON.parse(api.lumen_render(mk(80)));
console.log('state =', JSON.stringify(doc.state));
console.log('不含 value 段 ?', !/(^|;)value=/.test(doc.state));

console.log('\n=== [E] 宿主给 state 塞 slider 的值，盒会变吗 ===');
const withVal = JSON.parse(api.lumen_render(mk(20), 'value=s:90'));
console.log('state 回包 =', JSON.stringify(withVal.state));
console.log('盒有没有变 =', pick(api.lumen_render(mk(20), 'value=s:90')) !== pick(api.lumen_render(mk(20))));

console.log('\n=== [F] dispatch 对 Slider 有没有动作 ===');
for (const act of ['tap', 'drag', 'set_value']) {
  try {
    const d = JSON.parse(api.lumen_dispatch(mk(50), 'value=s:50', 100, 100, act));
    console.log(`${act}:`, JSON.stringify(d).slice(0, 140));
  } catch (e) {
    console.log(`${act}: throw ${e.message}`);
  }
}

console.log('\n=== [G] 两侧写死在正中 ===');
const js = fs.readFileSync('assets/render/lumen_canvas.js', 'utf8');
const py = fs.readFileSync('tools/paint_layout.py', 'utf8');
console.log('canvas:', (js.match(/case 'Slider':[\s\S]{0,220}?return;/) || ['(无)'])[0].replace(/\s+/g, ' '));
console.log('paint :', (py.match(/"Slider":[\s\S]{0,260}?return/) || ['(无)'])[0].replace(/\s+/g, ' '));

console.log('\n=== [H] 语料里 Slider 有几个 ===');
const screens = JSON.parse(fs.readFileSync('.csiv/en_tones_boxes.json', 'utf8'));
const all = JSON.stringify(screens);
for (const k of ['Slider', 'TextField']) {
  console.log(`  "${k}" 盒:`, (all.match(new RegExp(`"kind":"${k}"`, 'g')) || []).length);
}
