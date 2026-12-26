import fs from 'fs';
const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') + '; return {lumen_render};'
)();
const src = [
  'Column { id: "root", w: 41, padding: 0, spacing: 0 }',
  'ProgressBar { id: "p", parent_id: "root", value: 50, total: 100 }',
].join('\n');
const r = JSON.parse(api.lumen_render(src));
const p = r.boxes.find((b) => b.id === 'p');
console.log('rejected =', r.rejected, 'p =', JSON.stringify(p));
if (p) {
  const w = p.w;
  console.log('w =', w, 'w%2 =', w % 2);
  console.log('JS Math.round(w*500/1000) =', Math.round((w * 500) / 1000));
  console.log('整数 half-up (w*500+500)//1000 =', Math.floor((w * 500 + 500) / 1000));
  console.log('Python round(20.5) =', 20.5, '→ 银行家舍入给 20');
}
