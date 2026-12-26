const fs = require('fs');
const vm = require('vm');
vm.runInThisContext(fs.readFileSync('../assets/render/lumen_api.js', 'utf8'), { filename: 'api.js' });
const src = 'Column { id: "root", width: 360 }\n' +
  'Card { id: "c", parent_id: "root", title: "卡片"}\n' +
  'Text { id: "t", parent_id: "c", text: "内容" }\n';
const o = JSON.parse(lumen_render(src));
console.log('rejected', o.rejected);
console.log('diags', JSON.stringify(o.diags));
console.log('ids', o.boxes.map((b) => b.id + ':' + b.kind).join(' '));
