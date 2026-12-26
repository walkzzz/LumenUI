// M2-F 实验七：每次点击都用「当前 state 渲染出的盒」坐标。
import fs from 'node:fs';
const api = fs.readFileSync('assets/render/lumen_api.js', 'utf8');
const g = new Function('globalThis', 'window', api + '\nreturn globalThis;')({}, {});
const R = g.lumen_render, D = g.lumen_dispatch;

const obj = (x) => (typeof x === 'string' ? JSON.parse(x) : x);
const ids = (x) => obj(x).boxes.map((b) => b.id).join(',');

function boxesOf(src, state) { return obj(D(src, state, -1, -9)).boxes; }
function tapOn(src, state, id) {
  const b = boxesOf(src, state).find((x) => x.id === id);
  if (!b) return { __missing: id, state };
  return obj(D(src, state, Math.floor(b.x + b.w / 2), Math.floor(b.y + b.h / 2)));
}

const src = [
  'Column { id: "root", spacing: 8, width: Pct(100) }',
  'Card { id: "card", parent_id: "root", height: 80 }',
  'Text { id: "title", parent_id: "card", text: "标题" }',
  'Text { id: "body", parent_id: "card", text: "正文" }',
  'Button { id: "hideCard", parent_id: "root", height: 40, label: "藏卡", on_tap: "hide:card" }',
  'Button { id: "showCard", parent_id: "root", height: 40, label: "显卡", on_tap: "show:card" }',
  'Button { id: "showBody", parent_id: "root", height: 40, label: "显正文", on_tap: "show:body" }',
].join('\n');

let s = '';
console.log('0 初始     :', ids(R(src)));
let r = tapOn(src, s, 'hideCard'); s = r.state;
console.log('1 hide:card:', ids(r), '| state:', JSON.stringify(s), '| handled:', r.handled);
r = tapOn(src, s, 'showCard'); s = r.state;
console.log('2 show:card:', ids(r), '| state:', JSON.stringify(s), '| handled:', r.handled);
r = tapOn(src, s, 'hideCard'); s = r.state;
console.log('3 再 hide  :', ids(r), '| state:', JSON.stringify(s));
r = tapOn(src, s, 'showBody');
console.log('4 父藏时 show:body:', ids(r), '| state:', JSON.stringify(r.state), '| handled:', r.handled);
r = tapOn(src, s, 'hideCard');
console.log('5 hide 幂等:', '| state:', JSON.stringify(r.state), '| handled:', r.handled);

const tg = [
  'Column { id: "root", spacing: 8, width: Pct(100) }',
  'Card { id: "card", parent_id: "root", height: 60 }',
  'Text { id: "t", parent_id: "card", text: "x" }',
  'Button { id: "b", parent_id: "root", height: 40, label: "切", on_tap: "toggle:card" }',
].join('\n');
let ts = '';
console.log('6 toggle 初始:', ids(R(tg)));
let tr = tapOn(tg, ts, 'b'); ts = tr.state;
console.log('  第 1 次:', ids(tr), '| state:', JSON.stringify(ts));
tr = tapOn(tg, ts, 'b'); ts = tr.state;
console.log('  第 2 次:', ids(tr), '| state:', JSON.stringify(ts), '（应等于初始）');
