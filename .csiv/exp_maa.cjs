// M2-AA 起点实验：`Tabs` 想承载「段」这件事，今天的链路允许到什么程度。
// 跑法：cd .csiv && node exp_maa.cjs
const fs = require('fs');
const path = require('path');
const api = new Function(
  fs.readFileSync(path.join(__dirname, '..', 'assets', 'render', 'lumen_api.js'), 'utf8') +
  '; return { lumen_render, lumen_check, lumen_dispatch, lumen_corpus, lumen_version };')();

const R = (src) => JSON.parse(api.lumen_render(src));
const C = (src) => JSON.parse(api.lumen_check(src));
const D = (src, state, id, x, y) => JSON.parse(api.lumen_dispatch(src, state, id, x, y));
const boxOf = (o, id) => o.boxes.find((b) => b.id === id);
const boxList = (o) => o.boxes.map((b) => b.kind + ':' + b.id + '@' + b.x + ',' + b.y + ' ' + b.w + 'x' + b.h);

console.log('=== API', api.lumen_version(), '===');

// --- 1. Tabs 挂子：静默丢弃，还是被拒？ ---
console.log('\n--- 1. Tabs 挂子（段实体的第一道门）---');
const withKids =
  'Column { id: "root", padding: 12, spacing: 8, width: 360 }\n' +
  'Tabs { id: "bar", parent_id: "root", count: 3 }\n' +
  'Button { id: "t1", parent_id: "bar", label: "全部", variant: Ghost }\n' +
  'Button { id: "t2", parent_id: "bar", label: "已支付", variant: Ghost }\n';
{
  const d = C(withKids);
  console.log('  check  ：rej=' + d.rejected + ' diags=' + JSON.stringify(d.diags.map((x) => x.code + ': ' + x.msg)));
  const o = R(withKids);
  console.log('  render ：rej=' + o.rejected + ' 盒数=' + o.boxes.length + ' 盒=' + JSON.stringify(boxList(o)));
  console.log('  t1/t2 在盒表里吗：' + (boxOf(o, 't1') ? '在' : '不在') + ' / ' + (boxOf(o, 't2') ? '在' : '不在'));
}
// 对照：同样两个按钮挂在 Row 下
{
  const rowKids =
    'Column { id: "root", padding: 12, spacing: 8, width: 360 }\n' +
    'Row { id: "bar", parent_id: "root", spacing: 0 }\n' +
    'Button { id: "t1", parent_id: "bar", label: "全部", variant: Ghost }\n' +
    'Button { id: "t2", parent_id: "bar", label: "已支付", variant: Ghost }\n';
  const o = R(rowKids);
  console.log('  对照 Row：rej=' + o.rejected + ' 盒=' + JSON.stringify(boxList(o)));
}

// --- 2. Tabs 单盒的几何：段在哪里？ ---
console.log('\n--- 2. Tabs 单盒（今天的全部能力）---');
for (const extra of ['', ', count: 3', ', count: 3, active: 1']) {
  const o = R('Column { id: "root", padding: 12, width: 360 }\nTabs { id: "bar", parent_id: "root"' + extra + ' }\n');
  const b = boxOf(o, 'bar');
  console.log('  ' + (extra || '不写').padEnd(22) + 'box=' + JSON.stringify([b.x, b.y, b.w, b.h]) +
    ' tabs=' + b.tabs + ' tab=' + b.tab + ' 盒数=' + o.boxes.length);
}

// --- 3. 点一段：今天命中回什么？ ---
console.log('\n--- 3. 点 Tabs 的右三分之一（x=280）---');
{
  const src = 'Column { id: "root", padding: 12, width: 360 }\nTabs { id: "bar", parent_id: "root", count: 3, active: 0 }\n';
  const r = D(src, '', 'bar', 280, 30);
  console.log('  dispatch(bar@280,30) = ' + JSON.stringify(r));
}
{
  const src = 'Column { id: "root", padding: 12, width: 360 }\nRow { id: "bar", parent_id: "root", spacing: 0 }\n' +
    'Button { id: "t1", parent_id: "bar", label: "全部", variant: Ghost, on_tap: "select:t1" }\n' +
    'Button { id: "t2", parent_id: "bar", label: "已支付", variant: Ghost, on_tap: "select:t2" }\n';
  const r = D(src, '', 't2', 280, 30);
  console.log('  对照 Row+Button(280,30) = ' + JSON.stringify(r).slice(0, 160));
}

// --- 4. on_change 挂在 Tabs 上：会不会被执行 ---
console.log('\n--- 4. on_change on Tabs ---');
{
  const src = 'Column { id: "root", padding: 12, width: 360 }\n' +
    'Tabs { id: "bar", parent_id: "root", count: 2, active: 0, on_change: "show:x" }\n' +
    'Text { id: "x", parent_id: "root", text: "面板", visible: false }\n';
  const d = C(src);
  console.log('  check：rej=' + d.rejected + '（KBind 收下 on_change 吗）');
  const r = D(src, '', 'bar', 40, 30);
  console.log('  dispatch：' + JSON.stringify(r).slice(0, 200));
}

// --- 5. 语料覆盖 ---
console.log('\n--- 5. 语料 ---');
const corpus = JSON.parse(api.lumen_corpus());
let tabs = 0, total = 0;
for (const s of corpus) {
  const o = R(s.source);
  total += o.boxes.length;
  tabs += o.boxes.filter((b) => b.kind === 'Tabs').length;
}
const st = corpus.find((s) => s.name === '09_tabs');
console.log('  11 屏 ' + total + ' 盒，kind=Tabs 的 ' + tabs + ' 个');
console.log('  09_tabs 源码里 Tabs 出现次数：' + (st.source.match(/\bTabs\b/g) || []).length);
const kinds = {};
for (const b of R(st.source).boxes) kinds[b.kind] = (kinds[b.kind] || 0) + 1;
console.log('  09_tabs 盒构成：' + JSON.stringify(kinds));

// --- 6. Tabs 在 ScrollView 里的裁剪 ---
console.log('\n--- 6. Tabs 在 ScrollView 里 ---');
{
  const src = 'Column { id: "root", padding: 12, width: 360 }\n' +
    'ScrollView { id: "sv", parent_id: "root", height: 60, padding: 0, direction: Vertical, scrollbar: Auto }\n' +
    'Tabs { id: "bar", parent_id: "sv", count: 3 }\n' +
    'ListTile { id: "l1", parent_id: "sv", title: "行 1" }\n' +
    'ListTile { id: "l2", parent_id: "sv", title: "行 2" }\n';
  const o = R(src);
  const b = boxOf(o, 'bar');
  console.log('  bar=' + JSON.stringify(b && [b.x, b.y, b.w, b.h]) + ' vis=' + (b && b.vis) + ' clip=' + JSON.stringify(b && b.clip));
  const r = D(src, 'scroll=sv:40', 'bar', 40, 20);
  console.log('  滚 40 后点 bar：' + JSON.stringify(r).slice(0, 140));
}

// --- 7. 两侧绘制：Tabs 分支现在画什么 ---
console.log('\n--- 7. 绘制侧 ---');
for (const [name, f] of [
  ['canvas', path.join(__dirname, '..', 'assets', 'render', 'lumen_canvas.js')],
  ['pillow', path.join(__dirname, '..', 'tools', 'paint_layout.py')],
]) {
  const src = fs.readFileSync(f, 'utf8');
  const n = (w) => (src.match(new RegExp(w, 'g')) || []).length;
  console.log('  ' + name.padEnd(8) + " case'Tabs'=" + n("'Tabs'") + ' b.tabs=' + n('b\\.tabs') +
    ' b.tab=' + n('b\\.tab') + ' 分隔条=' + n('divider|div') + ' label=' + n('b\\.label'));
}
