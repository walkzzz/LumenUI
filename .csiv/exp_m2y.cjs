// M2-Y 起点实验：Card.radius / Card.elevation 是第几例「闸门认、链路不认」。
// 判法同前：绘制是盒表的纯函数，所以「盒表逐字节相同」⇒ 两字段既不进盒、也不动绘制。
const fs = require('fs');
const api = new Function(fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render, lumen_version};')();

const R = 'Column { id: "root", padding: 0, width: Px(360) }';
const card = (extra) => `${R}\nCard { id: "c", parent_id: "root", title: "卡片"${extra} }\nText { id: "t", parent_id: "c", text: "内容" }`;

const cases = [
  ['不写', ''],
  ['radius: 0', ', radius: 0'],
  ['radius: 24', ', radius: 24'],
  ['radius: 64', ', radius: 64'],
  ['elevation: 0', ', elevation: 0'],
  ['elevation: 12', ', elevation: 12'],
  ['elevation: 24', ', elevation: 24'],
];
const outs = {};
for (const [name, extra] of cases) {
  const r = JSON.parse(api.lumen_render(card(extra)));
  outs[name] = r;
  const c = r.boxes.find((b) => b.id === 'c');
  console.log(`${name.padEnd(14)} rej=${r.rejected} 盒=${r.boxes.length} 键=${c ? Object.keys(c).length : '-'} ` +
    `radius=${c && c.radius} 全部键=${c ? Object.keys(c).join(',') : ''}`);
}
const base = JSON.stringify(outs['不写'].boxes);
for (const [name] of cases.slice(1)) {
  console.log(`${name.padEnd(14)} 与不写逐字节相同 = ${JSON.stringify(outs[name].boxes) === base}`);
}
// 闸门边界
for (const [label, src] of [
  ['radius: -1', card(', radius: -1')],
  ['radius: 65', card(', radius: 65')],
  ['radius: 1.5', card(', radius: 1.5')],
  ['elevation: -1', card(', elevation: -1')],
  ['elevation: 25', card(', elevation: 25')],
  ['elevation: heavy', card(', elevation: heavy')],
  ['Text { radius: 8 }', `${R}\nText { id: "t", parent_id: "root", text: "x", radius: 8 }`],
]) {
  const r = JSON.parse(api.lumen_render(src));
  console.log(`闸门 ${label.padEnd(20)} rej=${r.rejected} ${r.diags.map((d) => d.code).join(',')}`);
}
// 源码审计
const js = fs.readFileSync('../assets/render/lumen_canvas.js', 'utf8');
const py = fs.readFileSync('../tools/paint_layout.py', 'utf8');
console.log('canvas: elevation', (js.match(/elevation/g) || []).length, '| shadow', (js.match(/shadow/g) || []).length);
console.log('pillow: elevation', (py.match(/elevation/g) || []).length, '| shadow', (py.match(/shadow/g) || []).length);
console.log("canvas case 'Card' 存在:", /case 'Card':/.test(js), "| pillow Card 分支:", /k == "Card"/.test(py));
console.log('API', api.lumen_version());
