// M2-F 实验：show 的可逆性与「祖先被藏」时的语义，先拿事实再决断。
import fs from 'node:fs';
const api = fs.readFileSync('assets/render/lumen_api.js', 'utf8');
const sandbox = { globalThis: {}, window: {} };
const fn = new Function('globalThis', 'window', api + '\nreturn globalThis;');
const g = fn(sandbox.globalThis, sandbox.window);
const R = g.lumen_render, D = g.lumen_dispatch;

const src = [
  'Column { id: "root" }',
  'Text { id: "box", parent_id: "root", text: "盒子" }',
  'Text { id: "hint", parent_id: "box", text: "提示" }',
  'Button { id: "hideBox", parent_id: "root", label: "藏盒", on_tap: "hide:box" }',
  'Button { id: "showHint", parent_id: "root", label: "显提示", on_tap: "show:hint" }',
  'Button { id: "showBox", parent_id: "root", label: "显盒", on_tap: "show:box" }',
].join('\n');

const ids = (r) => JSON.parse(r).boxes.map((b) => b.id);
const st = (r) => JSON.parse(r).state;
const center = (r, id) => {
  const b = JSON.parse(r).boxes.find((x) => x.id === id);
  return [Math.floor(b.x + b.w / 2), Math.floor(b.y + b.h / 2)];
};

const base = R(src);
console.log('0 初始 盒:', ids(base), 'state:', JSON.stringify(st(base)));

const [hx, hy] = center(base, 'hideBox');
const r1 = D(src, '', hx, hy);
console.log('1 hide:box → 盒:', ids(r1), 'state:', JSON.stringify(st(r1)), 'handled:', JSON.parse(r1).handled);

const [sx, sy] = center(r1, 'showHint');
const r2 = D(src, st(r1), sx, sy);
console.log('2 父仍藏时 show:hint → 盒:', ids(r2), 'state:', JSON.stringify(st(r2)), 'handled:', JSON.parse(r2).handled);

const [bx, by] = center(r2, 'showBox');
const r3 = D(src, st(r2), bx, by);
console.log('3 再 show:box → 盒:', ids(r3), 'state:', JSON.stringify(st(r3)));

// 幂等：对已显示的再 show、对已隐藏的再 hide
const r4 = D(src, '', bx, by);
console.log('4 show:box（本来就是显示的）→ handled:', JSON.parse(r4).handled, 'state:', JSON.stringify(st(r4)));
const r5 = D(src, 'hidden=hint', sx, sy);
console.log('5 show:hint（已显示）→ handled:', JSON.parse(r5).handled, 'state:', JSON.stringify(st(r5)));
const r6 = D(src, 'hidden=nowhere', sx, sy);
console.log('6 show:nowhere（不存在的 id）→ handled:', JSON.parse(r6).handled, 'state:', JSON.stringify(st(r6)));
