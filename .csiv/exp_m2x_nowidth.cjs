const fs = require('fs');
const api = new Function(fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render};')();
for (const wpx of [40, 60, 80, 120, 200]) {
  const src = [
    'Column { id: "root", width: Px(360), height: Px(400) }',
    `Dialog { id: "d", parent_id: "root", closable: true, width: Px(${wpx}) }`,
  ].join('\n');
  const r = JSON.parse(api.lumen_render(src));
  const d = r.boxes.find((b) => b.id === 'd');
  const c = r.boxes.find((b) => b.id === 'd__close');
  console.log(`want=${wpx} dlg=(${d && d.x},${d && d.w}) close=(${c && c.x},${c && c.w})`);
}
