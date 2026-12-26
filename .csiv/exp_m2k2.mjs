import fs from 'fs';
const code = fs.readFileSync('assets/render/lumen_api.js', 'utf8');
const api = new Function(code + '; return {lumen_render, lumen_dispatch};')();

const src = [
  'Column { id: "root", spacing: 8, padding: 16 }',
  'Tabs { id: "t", parent_id: "root", active: 1, count: 3 }',
  'Checkbox { id: "c_on", parent_id: "root", label: "勾上", checked: true }',
  'Checkbox { id: "c_off", parent_id: "root", label: "没勾", checked: false }',
  'Switch { id: "s_on", parent_id: "root", label: "开着", on: true }',
  'Switch { id: "s_off", parent_id: "root", label: "关着", on: false }',
].join('\n');

const r = JSON.parse(api.lumen_render(src));
console.log('=== 一、盒表里有没有 active/checked/on 的痕迹 ===');
console.log('盒的全部字段：', Object.keys(r.boxes[0]).join(','));
for (const id of ['t', 'c_on', 'c_off', 's_on', 's_off']) {
  const b = r.boxes.find((x) => x.id === id);
  console.log(`  ${id.padEnd(6)} ->`, JSON.stringify(b));
}

console.log('\n=== 二、checked:true 与 checked:false 的盒是否逐字节相同 ===');
const j1 = JSON.stringify(r.boxes.find((b) => b.id === 'c_on'));
const j2 = JSON.stringify(r.boxes.find((b) => b.id === 'c_off'));
console.log('  Checkbox 相同？', j1 === j2);
const j3 = JSON.stringify(r.boxes.find((b) => b.id === 's_on'));
const j4 = JSON.stringify(r.boxes.find((b) => b.id === 's_off'));
console.log('  Switch   相同？', j3 === j4);

console.log('\n=== 三、点一下会怎样（dispatch） ===');
for (const id of ['c_off', 's_off', 't']) {
  const b = r.boxes.find((x) => x.id === id);
  const d = JSON.parse(api.lumen_dispatch(src, r.state,
    Math.floor(b.x + b.w / 2), Math.floor(b.y + b.h / 2)));
  console.log(`  点 ${id.padEnd(6)} hit=${d.hit} id=${d.id} handler=${JSON.stringify(d.handler)} handled=${d.handled} state=${JSON.stringify(d.state)}`);
}

console.log('\n=== 四、state 里有没有这三个组件的任何位置 ===');
console.log('  state =', JSON.stringify(r.state));
