// M2-Z 起点实验：`Tabs.active` / `Tabs.count` 是不是又一只「闸门认、链路不认」。
// 跑法：cd .csiv && node exp_m2z.cjs
const fs = require('fs');
const path = require('path');
const api = new Function(
  fs.readFileSync(path.join(__dirname, '..', 'assets', 'render', 'lumen_api.js'), 'utf8') +
  '; return { lumen_render, lumen_check, lumen_corpus, lumen_version };')();

const R = (src) => JSON.parse(api.lumen_render(src));
const C = (src) => JSON.parse(api.lumen_check(src));
const sig = (o) => JSON.stringify(o.boxes);
const boxOf = (o, id) => o.boxes.find((b) => b.id === id);

console.log('=== API', api.lumen_version(), '===');

// --- 1. 七种写法与「不写」的盒表对比 ---
const mk = (extra) => 'Column { id: "root", padding: 12, spacing: 8, width: 360 }\n' +
  'Text { id: "t", parent_id: "root", text: "标签栏" }\n' +
  'Tabs { id: "bar", parent_id: "root"' + extra + ' }\n';
const variants = [
  ['不写', ''],
  ['active: 0', ', active: 0'],
  ['active: 2', ', active: 2'],
  ['active: 5', ', active: 5'],
  ['count: 2', ', count: 2'],
  ['count: 4', ', count: 4'],
  ['count: 6', ', count: 6'],
  ['count: 4 + active: 2', ', count: 4, active: 2'],
];
const base = R(mk(''));
console.log('\n--- 1. 盒表逐字节对比（基线 = 不写）---');
for (const [name, extra] of variants) {
  const o = R(mk(extra));
  const same = sig(o) === sig(base);
  const b = boxOf(o, 'bar');
  console.log(
    (same ? 'SAME  ' : 'DIFF  ') + name.padEnd(22) +
    ' rej=' + o.rejected +
    ' bar=' + JSON.stringify([b.x, b.y, b.w, b.h]) +
    ' keys=' + Object.keys(b).length +
    ' 承接字段=' + JSON.stringify({ prog: b.prog, frac: b.frac, tab: b.tab, tabs: b.tabs, ph: b.ph, sec: b.sec, on: b.on, tone: b.tone }));
}

// --- 2. 两侧源码读不读 ---
console.log('\n--- 2. 两侧源码出现次数 ---');
const files = {
  'lumen_canvas.js': path.join(__dirname, '..', 'assets', 'render', 'lumen_canvas.js'),
  'paint_layout.py': path.join(__dirname, '..', 'tools', 'paint_layout.py'),
};
for (const [name, f] of Object.entries(files)) {
  const src = fs.readFileSync(f, 'utf8');
  const n = (w) => (src.match(new RegExp(w, 'g')) || []).length;
  console.log('  ' + name.padEnd(18) +
    ' b.active=' + n('b\\.active') + ' b.count=' + n('b\\.count') +
    ' active=' + n('\\bactive\\b') + ' count=' + n('\\bcount\\b') +
    " caseTabs=" + n("'Tabs'") + ' tab=' + n('\\btab\\b') + ' tabs=' + n('\\btabs\\b'));
}

// --- 3. 闸门边界 ---
console.log('\n--- 3. 闸门边界（先实跑再记码）---');
for (const [name, extra] of [
  ['active: -1', ', active: -1'], ['active: 33', ', active: 33'],
  ['count: 0', ', count: 0'], ['count: 33', ', count: 33'],
  ['active: 1.5', ', active: 1.5'], ['count: heavy', ', count: heavy'],
]) {
  const d = C(mk(extra));
  console.log('  ' + name.padEnd(16) + ' rej=' + d.rejected + ' diags=' +
    JSON.stringify(d.diags.map((x) => x.code)));
}
// 非 Tabs 写这两个字段
{
  const d = C('Column { id: "root" }\nText { id: "t", parent_id: "root", text: "x", active: 2 }\n');
  console.log('  Text{active:2}'.padEnd(18) + ' rej=' + d.rejected + ' diags=' +
    JSON.stringify(d.diags.map((x) => x.code + ':' + x.msg)));
}
// active >= count 的自洽性
{
  const o = R(mk(', count: 2, active: 5'));
  const b = boxOf(o, 'bar');
  console.log('  count:2 + active:5 → rej=' + o.rejected + '（越界的活动槽位有没有被拒？）bar=' +
    JSON.stringify([b.x, b.y, b.w, b.h]));
}

// --- 4. 语料里 Tabs 的覆盖 ---
console.log('\n--- 4. 语料覆盖 ---');
const corpus = JSON.parse(api.lumen_corpus());
let tabsBoxes = 0, total = 0;
for (const s of corpus) {
  const o = R(s.source);
  total += o.boxes.length;
  const ts = o.boxes.filter((b) => b.kind === 'Tabs');
  tabsBoxes += ts.length;
  if (ts.length) console.log('  ' + s.name + ' 有 ' + ts.length + ' 个 Tabs');
}
console.log('  11 屏 ' + total + ' 盒，其中 kind=Tabs 的 ' + tabsBoxes + ' 个');
const st = corpus.find((s) => s.name === '09_tabs');
const kinds = R(st.source).boxes.map((b) => b.kind);
const counts = {};
for (const k of kinds) counts[k] = (counts[k] || 0) + 1;
console.log('  09_tabs 的盒构成：' + JSON.stringify(counts));
console.log('  09_tabs 源码里 Tabs 出现次数：' + (st.source.match(/\bTabs\b/g) || []).length);

// --- 5. Tabs 的盒子是怎么来的（有没有 intrinsic 尺寸）---
console.log('\n--- 5. Tabs 的尺寸 ---');
const t0 = R('Column { id: "root", width: 360 }\nTabs { id: "bar", parent_id: "root" }\n');
const b0 = boxOf(t0, 'bar');
console.log('  不写字段：' + JSON.stringify({ w: b0.w, h: b0.h }));
const t1 = R('Column { id: "root", width: 360 }\nTabs { id: "bar", parent_id: "root", count: 6 }\n');
const b1 = boxOf(t1, 'bar');
console.log('  count:6 ：' + JSON.stringify({ w: b1.w, h: b1.h }) + '（count 改不改几何？）');
