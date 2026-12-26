const fs = require('fs');
const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') + '; return {lumen_render};'
)();
const src = 'Column { id: "root", padding: 0 }\nButton { id: "k", parent_id: "root", label: "按钮" }';
const o = api.lumen_render(src);
console.log(JSON.stringify(o).slice(0, 1200));
