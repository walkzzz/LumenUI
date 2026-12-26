const fs = require('fs');
const api = new Function(fs.readFileSync('../assets/render/lumen_api.js', 'utf8') + '; return {lumen_render};')();
const cases = [
  'Column { id: "root", padding: 16 }\nListTile { id: "t", parent_id: "root", title: "短", subtitle: "这是一句很长很长的副标题，长到超过容器宽度" }',
  'Column { id: "root", padding: 16 }\nListTile { id: "t", parent_id: "root", title: "短", subtitle: "很长很长很长很长很长很长很长很长很长很长" }',
];
for (const s of cases) {
  const o = JSON.parse(api.lumen_render(s));
  console.log('rejected', o.rejected, 'mounted', o.mounted, 'diags', JSON.stringify(o.diags).slice(0, 300));
  const t = (o.boxes || []).find((b) => b.id === 't');
  console.log('box', t ? `${t.x},${t.y} ${t.w}x${t.h}` : 'MISSING');
}
