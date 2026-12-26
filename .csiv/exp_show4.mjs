import fs from 'node:fs';
const api = fs.readFileSync('assets/render/lumen_api.js', 'utf8');
const g = new Function('globalThis', 'window', api + '\nreturn globalThis;')({}, {});
const R = g.lumen_render, D = g.lumen_dispatch;
const J = (r) => JSON.parse(r);

const src = [
  'Column { id: "root", spacing: 8, width: Pct(100) }',
  'Card { id: "card", height: 80 }',
  'Text { id: "title", parent_id: "card", text: "标题" }',
  'Button { id: "hideCard", parent_id: "root", height: 40, label: "藏卡", on_tap: "hide:card" }',
].join('\n');

const base = J(R(src));
console.log('mounted', base.mounted, 'rejected', base.rejected, 'diags', JSON.stringify(base.diags).slice(0, 300));
for (const b of base.boxes) console.log(' ', b.id, b.kind, `x=${b.x} y=${b.y} w=${b.w} h=${b.h}`);
const hb = base.boxes.find((b) => b.id === 'hideCard');
const r = J(D(src, '', Math.floor(hb.x + hb.w / 2), Math.floor(hb.y + hb.h / 2)));
console.log('tap →', { hit: r.id, handler: r.handler, action: r.action, handled: r.handled, state: r.state });
