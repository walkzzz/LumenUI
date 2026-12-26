// M2-W 补实验：mask 的边界（谁能写、写非 bool 怎样、序列化位置）
const fs = require('fs');
const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render, lumen_check, lumen_version, lumen_corpus};'
)();

const probe = (label, doc) => {
  const r = JSON.parse(api.lumen_render(doc));
  console.log(label.padEnd(30), 'rej=' + r.rejected, 'boxes=' + r.boxes.length,
    r.diags.length ? '| ' + r.diags.map((d) => d.code + ':' + d.msg).join(' ; ') : '');
  return r;
};

probe('Text 写 mask', ['Column { id: "root" }', 'Text { id: "t", parent_id: "root", text: "x", mask: true }'].join('\n'));
probe('Button 写 mask', ['Column { id: "root" }', 'Button { id: "b", parent_id: "root", label: "x", mask: true }'].join('\n'));
probe('Card 写 mask', ['Column { id: "root" }', 'Card { id: "c", parent_id: "root", mask: true }'].join('\n'));
probe('Dialog mask: 1', ['Column { id: "root" }', 'Dialog { id: "d", parent_id: "root", mask: 1 }'].join('\n'));
probe('Dialog mask: yes', ['Column { id: "root" }', 'Dialog { id: "d", parent_id: "root", mask: yes }'].join('\n'));

// 序列化：Dialog 盒的 JSON 键序（mask 要插在哪，决定 layout_*.json 的逐字节 diff 形态）
const r = JSON.parse(api.lumen_render(['Column { id: "root" }', 'Dialog { id: "d", parent_id: "root", title: "T" }'].join('\n')));
console.log('\nDialog 盒 JSON:', JSON.stringify(r.boxes.find((b) => b.id === 'd')));
