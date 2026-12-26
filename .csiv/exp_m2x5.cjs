// M2-X 实验 5：A132 的 count 到底数到了什么
const fs = require('fs');
const api = new Function(fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render, lumen_dispatch};')();

const src = 'Column { id: "root", width: 360, height: 400 }\n'
  + 'Dialog { id: "d", parent_id: "root", title: "删？", closable: true, on_close: "hide:d" }\n';
const lay = JSON.parse(api.lumen_render(src));
const cl = lay.boxes.find((b) => b.id === 'd__close');
const raw = api.lumen_dispatch(src, '', cl.x + 12, cl.y + 12);
console.log('RAW:', raw.slice(0, 400));
const needle = '"id":"d","kind"';
let n = 0, i = 0;
while ((i = raw.indexOf(needle, i)) >= 0) { n++; console.log('  hit at', i, '→', raw.slice(i - 20, i + 40)); i++; }
console.log('count =', n);
