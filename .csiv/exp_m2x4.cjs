// M2-X 实验 4：A132/A134 两条红追因
const fs = require('fs');
const api = new Function(fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render, lumen_dispatch, lumen_check, lumen_version};')();

console.log('API', api.lumen_version());

const src = (cl) => 'Column { id: "root", width: 360, height: 400 }\n'
  + 'Dialog { id: "d", parent_id: "root", title: "删？", closable: true' + cl + ' }\n';

// 1. A132：点叉后回包长什么样
const lay = JSON.parse(api.lumen_render(src(', on_close: "hide:d"')));
const cl = lay.boxes.find((b) => b.id === 'd__close');
console.log('close rect', cl.x, cl.y, cl.w, cl.h);
const out = JSON.parse(api.lumen_dispatch(src(', on_close: "hide:d"'), '', cl.x + 12, cl.y + 12));
console.log('dispatch:', JSON.stringify({ id: out.id, kind: out.kind, handler: out.handler, action: out.action, handled: out.handled, state: out.state }));
console.log('boxes ids:', out.boxes.map((b) => b.id).join(','));

// 2. A134：裸词能不能带冒号
for (const w of ['on_close: hide:d', 'on_close: "hide:d"', 'on_close: close_me', 'on_close: "close_me"']) {
  const d = JSON.parse(api.lumen_render(src(', ' + w)));
  const b = d.boxes.find((x) => x.id === 'd__close');
  const o = b ? JSON.parse(api.lumen_dispatch(src(', ' + w), '', b.x + 12, b.y + 12)) : null;
  console.log('  %-26s rej=%d close=%s action=%j', w, d.rejected, b ? 'yes' : 'no', o ? o.action : '-');
  if (d.rejected) console.log('     diag=%j', d.diags);
}
