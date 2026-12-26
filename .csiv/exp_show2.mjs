// M2-F 实验二：用合法容器（Card）验证「藏父 → 显父」后子树是否回来。
import fs from 'node:fs';
const api = fs.readFileSync('assets/render/lumen_api.js', 'utf8');
const g = new Function('globalThis', 'window', api + '\nreturn globalThis;')({}, {});
const R = g.lumen_render, D = g.lumen_dispatch;

const src = [
  'Column { id: "root" }',
  'Card { id: "card" }',
  'Text { id: "title", parent_id: "card", text: "标题" }',
  'Text { id: "body", parent_id: "card", text: "正文" }',
  'Button { id: "hideCard", parent_id: "root", label: "藏卡", on_tap: "hide:card" }',
  'Button { id: "showCard", parent_id: "root", label: "显卡", on_tap: "show:card" }',
  'Button { id: "showBody", parent_id: "root", label: "显正文", on_tap: "show:body" }',
].join('\n');

const J = (r) => JSON.parse(r);
const ids = (r) => J(r).boxes.map((b) => b.id);
const center = (r, id) => { const b = J(r).boxes.find((x) => x.id === id); return [Math.floor(b.x + b.w / 2), Math.floor(b.y + b.h / 2)]; };

const base = R(src);
console.log('0 初始 盒:', ids(base), 'state:', JSON.stringify(J(base).state));

let [x, y] = center(base, 'hideCard');
const r1 = D(src, '', x, y);
console.log('1 hide:card → 盒:', ids(r1), 'state:', JSON.stringify(J(r1).state));

[x, y] = center(r1, 'showCard');
const r2 = D(src, J(r1).state, x, y);
console.log('2 show:card → 盒:', ids(r2), 'state:', JSON.stringify(J(r2).state));

// 祖先被藏时 show 子：状态里不该冒出一个「不在盒表里的显示项」
[x, y] = center(r1, 'showBody');
const r3 = D(src, J(r1).state, x, y);
console.log('3 父藏时 show:body → 盒:', ids(r3), 'state:', JSON.stringify(J(r3).state));

// 幂等：已隐藏的再 hide、已显示的再 show、toggle 往返
[x, y] = center(r1, 'hideCard');
const r4 = D(src, J(r1).state, x, y);
console.log('4 hide:card 再来一次 → state:', JSON.stringify(J(r4).state), 'handled:', J(r4).handled);

// toggle 两次是否回到原样（A11 曾钉过，这里再确认子树）
const tg = 'Column { id: "root" }\nCard { id: "card" }\nText { id: "t", parent_id: "card", text: "x" }\nButton { id: "b", parent_id: "root", label: "切", on_tap: "toggle:card" }';
const t0 = R(tg);
const [tx, ty] = center(t0, 'b');
const t1 = D(tg, '', tx, ty);
const t2 = D(tg, J(t1).state, tx, ty);
console.log('5 toggle 往返 盒1:', ids(t1), 'state1:', JSON.stringify(J(t1).state), '盒2:', ids(t2), 'state2:', JSON.stringify(J(t2).state));
