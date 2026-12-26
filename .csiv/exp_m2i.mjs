// M2-I 实验 v2：上一版漏了 on_tap，点击不会执行任何动作（假阴性），这里补上
import fs from 'fs';
import vm from 'vm';

const code = fs.readFileSync('assets/render/lumen_api.js', 'utf8');
const ctx = { console, TextEncoder, TextDecoder };
vm.createContext(ctx);
vm.runInContext(code, ctx);
const { lumen_render, lumen_dispatch, lumen_check } = ctx;

const src = [
  'Column { id: "root", spacing: 0 }',
  'Row { id: "tabs", parent_id: "root" }',
  'Button { id: "a", parent_id: "tabs", label: "A", selected: true, on_tap: "select:a" }',
  'Button { id: "b", parent_id: "tabs", label: "B", selected: true, on_tap: "select:b" }',
].join('\n');

const g0 = JSON.parse(lumen_render(src));
console.log('声明两个同父 selected:true →');
console.log('  state =', JSON.stringify(g0.state), '| sel =', g0.boxes.filter((b) => b.sel).map((b) => b.id).join(','));
console.log('  rejected =', g0.rejected, '| diags =', JSON.stringify(g0.diags), '\n');

function clickBox(state, id) {
  const g = JSON.parse(lumen_dispatch(src, state, 0, 0)); // 只为拿当前态的几何
  const b = g.boxes.find((x) => x.id === id);
  return JSON.parse(lumen_dispatch(src, state, Math.floor(b.x + b.w / 2), Math.floor(b.y + b.h / 2)));
}

for (const [from, target] of [
  [g0.state, 'b'],
  ['selected=a,b', 'a'],
]) {
  const o = clickBox(from, target);
  console.log(`从 state=${JSON.stringify(from)} 点 ${target}:`);
  console.log('  handled =', o.handled, '| state =', JSON.stringify(o.state),
    '| sel =', o.boxes.filter((b) => b.sel).map((b) => b.id).join(',') || '(none)');
}

// 不同父：两个都亮应当合法，点其中一个不许动另一个
const cross = [
  'Column { id: "root", spacing: 0 }',
  'Row { id: "r1", parent_id: "root" }',
  'Row { id: "r2", parent_id: "root" }',
  'Button { id: "a", parent_id: "r1", label: "A", selected: true, on_tap: "select:a" }',
  'Button { id: "b", parent_id: "r2", label: "B", selected: true, on_tap: "select:b" }',
].join('\n');
const cg = JSON.parse(lumen_render(cross));
console.log('\n不同父各一个：state =', JSON.stringify(cg.state));
const cb = cg.boxes.find((x) => x.id === 'b');
const co = JSON.parse(lumen_dispatch(cross, cg.state, Math.floor(cb.x + cb.w / 2), Math.floor(cb.y + cb.h / 2)));
console.log('  点 b 后 state =', JSON.stringify(co.state), '| sel =', co.boxes.filter((b) => b.sel).map((b) => b.id).join(','));
