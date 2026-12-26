const fs = require('fs');
const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') + '; return {lumen_render};'
)();
const lines = [
  'Column { id: "root", spacing: 8, padding: 16 }',
  'Text { id: "t", parent_id: "root", text: "文字", size: 16, weight: 700, color: Rgb(214, 48, 49) }',
];
const r = JSON.parse(api.lumen_render(lines.join('\n')));
console.log(JSON.stringify(r.boxes[1]));
