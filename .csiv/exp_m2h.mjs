import fs from 'fs';
import vm from 'vm';
const code = fs.readFileSync('assets/render/lumen_api.js', 'utf8');
const ctx = { console, TextEncoder, TextDecoder };
vm.createContext(ctx);
vm.runInContext(code, ctx);
const { lumen_render, lumen_version } = ctx;
console.log('version', lumen_version());
const mk = (v) => 'Column { id: "root" }\nButton { id: "b", parent_id: "root", label: "x"' + (v ? ', variant: ' + v : '') + ' }';
for (const v of ['Primary', 'Secondary', 'Ghost', 'Danger', '', 'GHOST', 'ghost', 'danger', 'Weird']) {
  const g = JSON.parse(lumen_render(mk(v)));
  const b = g.boxes.find(x => x.id === 'b');
  console.log(JSON.stringify(v), '->', b ? JSON.stringify(b.tone) : 'NOSUCH', 'rej=' + g.rejected);
}
const mixed = 'Column { id: "root" }\nText { id: "t", parent_id: "root", text: "hi" }\nDialog { id: "d", parent_id: "root" }';
console.log('nonButton tones', JSON.parse(lumen_render(mixed)).boxes.map(b => b.kind + ':' + JSON.stringify(b.tone)).join(' '));
