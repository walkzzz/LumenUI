const fs = require('fs');
const api = new Function(fs.readFileSync('../assets/render/lumen_api.js', 'utf8') + '; return {lumen_check};')();
const cases = [
  'ListTile { id: "t", parent_id: "root", title: "短", subtitle: "这是一句很长很长的副标题，长到超过容器宽度" }',
  'ListTile { id: "t", parent_id: "root", title: "短", subtitle: "很长很长很长很长很长很长很长很长很长很长" }',
  'ListTile { id: "t", parent_id: "root", title: "短", subtitle: "副标题" }',
];
for (const body of cases) {
  const src = 'Column { id: "root", padding: 16 }\n' + body;
  const r = api.lumen_check(src);
  console.log(body.length, JSON.stringify(r).slice(0, 500));
}
