import fs from 'node:fs';
const api = new Function(fs.readFileSync('assets/render/lumen_api.js', 'utf8') + '; return { lumen_render, lumen_version };')();
const mk = (v, t) => ['Column { id: "root", spacing: 12, padding: 16 }',
  `ProgressBar { id: "p", parent_id: "root", value: ${v}, total: ${t} }`].join('\n');
const A = JSON.parse(api.lumen_render(mk(180, 100)));
const B = JSON.parse(api.lumen_render(mk(100, 100)));
console.log('value=180 rejected=', A.rejected, 'boxes=', A.boxes.length, 'diags=', JSON.stringify(A.diags).slice(0, 200));
console.log('value=100 rejected=', B.rejected, 'boxes=', B.boxes.length);
const ga = A.boxes.find((b) => b.id === 'p'), gb = B.boxes.find((b) => b.id === 'p');
console.log('180 盒:', JSON.stringify(ga));
console.log('100 盒:', JSON.stringify(gb));
if (ga && gb) {
  const d = Object.keys(ga).filter((k) => JSON.stringify(ga[k]) !== JSON.stringify(gb[k]));
  console.log('差异键:', d.join(',') || '(无)');
}
