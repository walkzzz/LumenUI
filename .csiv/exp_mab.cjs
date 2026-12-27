// M2-AB 起点实验：Tabs 的「点一段」离「自动切段 + on_change」还差什么；E1d 的影响面有多大。
// 跑法：cd .csiv && node exp_mab.cjs
//
// ⚠ 口径更正：lumen_dispatch 是 **4 参**（source, state, x, y）。
// exp_maa.cjs 里写成 5 参（多传了一个 id），那一格的 hit=false 不可信——本脚本重测。
const fs = require('fs');
const path = require('path');
const api = new Function(
  fs.readFileSync(path.join(__dirname, '..', 'assets', 'render', 'lumen_api.js'), 'utf8') +
  '; return { lumen_render, lumen_check, lumen_dispatch, lumen_corpus, lumen_version };')();

const R = (src) => JSON.parse(api.lumen_render(src));
const C = (src) => JSON.parse(api.lumen_check(src));
const D = (src, state, x, y) => JSON.parse(api.lumen_dispatch(src, state, x, y));
const boxOf = (o, id) => o.boxes.find((b) => b.id === id);
const brief = (r) => JSON.stringify({
  hit: r.hit, id: r.id, kind: r.kind, handler: r.handler,
  action: r.action, handled: r.handled, blocked: r.blocked, state: r.state,
});

console.log('=== API', api.lumen_version(), '===');

const line = 'Column { id: "root", padding: 12, width: 360 }\n';
const tabs3 = (extraTabs, kidExtra) =>
  line +
  'Tabs { id: "bar", parent_id: "root"' + (extraTabs || ', active: 0') + ' }\n' +
  'Button { id: "t0", parent_id: "bar", label: "全部", variant: Ghost' + (kidExtra || '') + ' }\n' +
  'Button { id: "t1", parent_id: "bar", label: "已支付", variant: Ghost' + (kidExtra || '') + ' }\n' +
  'Button { id: "t2", parent_id: "bar", label: "已取消", variant: Ghost' + (kidExtra || '') + ' }\n';

// --- 1. 重测：点第 2 段（几何 x=124..236, y=12..48）---
console.log('\n--- 1. 点第 2 段（真 Tabs + 3 段，段上无 on_tap）---');
{
  const src = tabs3();
  const o = R(src);
  console.log('  盒=' + JSON.stringify(o.boxes.map((b) => b.id + '@' + b.x + ',' + b.y + ' ' + b.w + 'x' + b.h + ' sel=' + b.sel)));
  for (const [x, y, note] of [[180, 30, '第 2 段中心'], [300, 30, '第 3 段中心'], [180, 46, '第 2 段底部(段高内)'], [180, 50, '父盒底部 4px 区']]) {
    const r = D(src, '', x, y);
    console.log('  (' + x + ',' + y + ') ' + note.padEnd(16) + brief(r));
  }
}

// --- 2. 段上写 on_tap: select 才能切段吗 ---
console.log('\n--- 2. 段上写 on_tap: "select:t1"，点第 2 段 ---');
{
  const src = tabs3(', active: 0', ', on_tap: "select:t1"');
  const r = D(src, '', 180, 30);
  console.log('  ' + brief(r));
  const o = R(src + '');
  console.log('  首帧 sel：' + JSON.stringify(o.boxes.filter((b) => b.sel).map((b) => b.id)));
}

// --- 3. Tabs 上写 on_change，段上不写 on_tap ---
console.log('\n--- 3. Tabs { on_change: "hide:t2" }，段无 on_tap，点第 2 段 ---');
{
  const src = line + 'Tabs { id: "bar", parent_id: "root", active: 0, on_change: "hide:t2" }\n' +
    'Button { id: "t0", parent_id: "bar", label: "全部", variant: Ghost }\n' +
    'Button { id: "t1", parent_id: "bar", label: "已支付", variant: Ghost }\n' +
    'Button { id: "t2", parent_id: "bar", label: "已取消", variant: Ghost }\n';
  const r = D(src, '', 180, 30);
  console.log('  ' + brief(r));
  console.log('  盒数 ' + r.boxes.length + '（on_change 若执行，t2 应消失 → 少一盒）');
}

// --- 4. 点 Tabs 父盒自己的空白（无子覆盖处）---
console.log('\n--- 4. 无子 Tabs（count:3）点 (280,30)：父盒被点，回什么 ---');
{
  const src = line + 'Tabs { id: "bar", parent_id: "root", count: 3, active: 0, on_change: "hide:nothing" }\n';
  const r = D(src, '', 280, 30);
  console.log('  ' + brief(r));
}

// --- 5. E1d 影响面：非容器挂子今天怎么处理 ---
console.log('\n--- 5. 非容器挂子（E1d 的靶）---');
const cases = [
  ['Button 挂 Text', line + 'Button { id: "b", parent_id: "root", label: "扣" }\nText { id: "x", parent_id: "b", text: "子" }\n'],
  ['Text 挂 Text', line + 'Text { id: "p", parent_id: "root", text: "父" }\nText { id: "c", parent_id: "p", text: "子" }\n'],
  ['ListTile 挂 Button', line + 'ListTile { id: "li", parent_id: "root", title: "行" }\nButton { id: "b", parent_id: "li", label: "尾" }\n'],
  ['Slider 挂 Text', line + 'Slider { id: "s", parent_id: "root" }\nText { id: "c", parent_id: "s", text: "子" }\n'],
];
for (const [name, src] of cases) {
  const c = C(src);
  const o = R(src);
  const kidId = name.includes('ListTile') ? 'b' : (name.includes('Slider') ? 'c' : (name.includes('Button') ? 'x' : 'c'));
  console.log('  ' + name.padEnd(18) + 'check rej=' + c.rejected + ' 码=' + JSON.stringify(c.diags.map((d) => d.code)) +
    ' | render rej=' + o.rejected + ' 盒=' + JSON.stringify(o.boxes.map((b) => b.kind + ':' + b.id)) +
    ' | 子在盒表=' + (boxOf(o, kidId) ? '在' : '不在'));
}

// --- 6. 语料里有没有非容器挂子（影响面 = 改 E1d 会不会破现有 11 屏）---
console.log('\n--- 6. 11 屏语料的父子对（按 kind 配对计数）---');
{
  const CONTAINERS = new Set(['Column', 'Row', 'Stack', 'ScrollView', 'Dialog', 'Card', 'Tabs']);
  const corpus = JSON.parse(api.lumen_corpus());
  const pairs = new Map();
  let bad = [];
  for (const s of corpus) {
    const o = R(s.source);
    const kindOf = new Map(o.boxes.map((b) => [b.id, b.kind]));
    for (const b of o.boxes) {
      if (!b.parent) continue;
      const pk = kindOf.get(b.parent) || '?';
      const k = pk + '>' + b.kind;
      pairs.set(k, (pairs.get(k) || 0) + 1);
      if (!CONTAINERS.has(pk)) bad.push(s.name + ':' + b.id + '(' + b.kind + ') under ' + b.parent + '(' + pk + ')');
    }
  }
  console.log('  父子对（前 12）：' + JSON.stringify([...pairs.entries()].slice(0, 12)));
  console.log('  非容器作父：' + (bad.length ? JSON.stringify(bad) : '0 处（E1d 不破现有语料）'));
}

// --- 7. on_change 在 Checkbox 上的既有口径（对照组）---
console.log('\n--- 7. 对照：Checkbox 的 on_change（M2-M 已接）---');
{
  const src = line + 'Checkbox { id: "cb", parent_id: "root", label: "同意", on_change: "disable:go" }\n' +
    'Button { id: "go", parent_id: "root", label: "提交" }\n';
  const o = R(src);
  const cb = boxOf(o, 'cb');
  const r = D(src, '', cb.x + 10, cb.y + 10);
  console.log('  ' + brief(r));
}
