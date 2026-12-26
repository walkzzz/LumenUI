// M2-J 实验：`Button.enabled` 到底有没有被任何人执行。
// 要回答四个问题（不猜，全实测）：
//   1. `enabled: false` 的按钮还能不能被点、on_tap 还会不会执行？
//   2. `enabled: true` / 不写，跟 false 有没有任何可观察差异？
//   3. 盒表 JSON 里有没有任何 `enabled` 痕迹（绘制层能不能灰化）？
//   4. `loading: true` 是不是同一个病？
import fs from 'fs';

const api = fs.readFileSync('assets/render/lumen_api.js', 'utf8');
globalThis.window = globalThis;
eval(api);

const mk = (extra) => [
  'Column { id: "root", spacing: 8, padding: 12 }',
  `Button { id: "del", parent_id: "root", label: "删除", variant: Danger, on_tap: "hide:tip"${extra} }`,
  'Text { id: "tip", parent_id: "root", text: "点过就藏起来" }',
].join('\n');

const cases = [
  ['enabled: false', ', enabled: false'],
  ['enabled: true ', ', enabled: true'],
  ['不写           ', ''],
  ['loading: true ', ', loading: true'],
];

console.log('=== 一、点击后的可观察结果 ===');
for (const [name, extra] of cases) {
  const src = mk(extra);
  const g = JSON.parse(lumen_render(src));
  const b = g.boxes.find((x) => x.id === 'del');
  const d = JSON.parse(
    lumen_dispatch(src, g.state, Math.floor(b.x + b.w / 2), Math.floor(b.y + b.h / 2)),
  );
  console.log(
    `${name}  点中=${d.hit} handler=${JSON.stringify(d.handler)} handled=${d.handled}  state=${JSON.stringify(d.state)}`,
  );
}

console.log('\n=== 二、盒表里有 enabled 痕迹吗 ===');
const g = JSON.parse(lumen_render(mk(', enabled: false')));
const keys = new Set();
for (const b of g.boxes) for (const k of Object.keys(b)) keys.add(k);
console.log('盒的全部字段：', [...keys].join(','));
console.log('含 enabled/en 字样的字段：', [...keys].filter((k) => /en/i.test(k)).join(',') || '（无）');
console.log('del 盒原样：', JSON.stringify(g.boxes.find((b) => b.id === 'del')));

console.log('\n=== 三、禁用按钮的视觉是否有别（tone 是唯一区分来源）===');
const ga = JSON.parse(lumen_render(mk(', enabled: false')));
const gb = JSON.parse(lumen_render(mk(', enabled: true')));
const ba = ga.boxes.find((b) => b.id === 'del');
const bb = gb.boxes.find((b) => b.id === 'del');
const same = JSON.stringify(ba) === JSON.stringify(bb);
console.log('enabled:false 与 true 的盒完全一致？', same);

console.log('\n=== 四、父节点有 on_tap 时，点禁用子元素会去哪 ===');
const nested = [
  'Column { id: "root", spacing: 8, padding: 12 }',
  'Card { id: "card", parent_id: "root", on_tap: "hide:tip" }',
  'Button { id: "del", parent_id: "card", label: "删除", enabled: false }',
  'Text { id: "tip", parent_id: "root", text: "父的提示" }',
].join('\n');
const gn = JSON.parse(lumen_render(nested));
const bn = gn.boxes.find((b) => b.id === 'del');
const dn = JSON.parse(
  lumen_dispatch(nested, gn.state, Math.floor(bn.x + bn.w / 2), Math.floor(bn.y + bn.h / 2)),
);
console.log(`点禁用按钮 → 点中=${dn.hit} id=${dn.id} handler=${JSON.stringify(dn.handler)} handled=${dn.handled} state=${JSON.stringify(dn.state)}`);
console.log('（若 handler 冒到 card，说明禁用元素没拦住事件）');
