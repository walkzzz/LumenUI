// M2-G 验收实验：初态（visible/selected）与首帧、同源
import fs from 'node:fs';
const api = fs.readFileSync('assets/render/lumen_api.js', 'utf8');
const g = new Function('globalThis', 'window', api + '\nreturn globalThis;')({}, {});
const R = g.lumen_render, D = g.lumen_dispatch, H = g.lumen_hittest;
const J = (x) => (typeof x === 'string' ? JSON.parse(x) : x);

const src = [
  'Column { id: "root", spacing: 0 }',
  'Row { id: "tabs", parent_id: "root", spacing: 0 }',
  'Button { id: "ta", parent_id: "tabs", label: "甲", selected: true, on_tap: "select:ta;show:pa;hide:pb" }',
  'Button { id: "tb", parent_id: "tabs", label: "乙", on_tap: "select:tb;show:pb;hide:pa" }',
  'Column { id: "pa", parent_id: "root" }',
  'Text { id: "xa", parent_id: "pa", text: "甲内容" }',
  'Column { id: "pb", parent_id: "root", visible: false }',
  'Text { id: "xb", parent_id: "pb", text: "乙内容" }',
].join('\n');

const r = J(R(src));
console.log('1 首帧 state     :', JSON.stringify(r.state));
console.log('  盒            :', r.boxes.map((b) => b.id).join(','));
console.log('  亮着的         :', r.boxes.filter((b) => b.sel).map((b) => b.id).join(',') || '(无)');

// 2 同源：把 render 的 state 递回 dispatch（点屏外只取几何），盒表必须一致
const back = J(D(src, r.state, -9, -9));
console.log('2 递回后盒数一致 :', back.boxes.length === r.boxes.length, `(${back.boxes.length} vs ${r.boxes.length})`);

// 3 隐藏节点不许被点到：pb 的位置在屏幕内，但盒表里没有它 → 命中不可能落在 xb
const txt = H(src, 20, 200);
console.log('3 命中 (20,200)  :', J(txt).id || '(空了)');

// 4 危险面：两个同父兄弟都写 selected:true —— 会不会两个都亮？（诚实边界）
const dup = 'Column { id: "root" }\nButton { id: "a", parent_id: "root", label: "甲", selected: true }\nButton { id: "b", parent_id: "root", label: "乙", selected: true }';
const dd = J(R(dup));
console.log('4 双声明亮几个   :', dd.boxes.filter((b) => b.sel).map((b) => b.id).join(',') || '(无)', '| state:', JSON.stringify(dd.state));

// 5 点「乙」之后：面板换、选中换、初态不复活
const tb = r.boxes.find((b) => b.id === 'tb');
const tap = J(D(src, r.state, Math.floor(tb.x + tb.w / 2), Math.floor(tb.y + tb.h / 2)));
console.log('5 点乙 state     :', JSON.stringify(tap.state));
console.log('  盒            :', tap.boxes.map((b) => b.id).join(','));
console.log('  亮着的         :', tap.boxes.filter((b) => b.sel).map((b) => b.id).join(','));
