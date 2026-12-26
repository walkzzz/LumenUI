import fs from 'fs';
const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') + '; return {lumen_render};'
)();
const tries = [
  'Column { id: "root", width: 41 }',
  'Column { id: "root", width: 41, padding: 0 }',
  'Column { id: "root", width: 73 }',
  'Row { id: "root", width: 41 }',
];
for (const head of tries) {
  const src = head + '\nProgressBar { id: "p", parent_id: "root", value: 50, total: 100 }';
  const r = JSON.parse(api.lumen_render(src));
  const p = r.boxes.find((b) => b.id === 'p');
  console.log(head.padEnd(38), 'rej=' + r.rejected,
    p ? `w=${p.w} x=${p.x} h=${p.h}` : 'no p',
    r.diags && r.diags.length ? JSON.stringify(r.diags.slice(0, 1)) : '');
}
