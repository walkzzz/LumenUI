const fs = require('fs');
const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render, lumen_check, lumen_version};'
)();
const doc = [
  'Column { id: "root", spacing: 8, padding: 12 }',
  'Image { id: "im", parent_id: "root", width: Px(200), height: Px(120), src: "placeholder", fit: Contain }',
].join('\n');
console.log('version', api.lumen_version());
console.log('check', api.lumen_check(doc));
const r = JSON.parse(api.lumen_render(doc));
console.log('rejected', r.rejected.length, JSON.stringify(r.rejected));
console.log(JSON.stringify(r.boxes.find(b => b.id === 'im')));
