import fs from 'fs';
const code = fs.readFileSync('assets/render/lumen_api.js', 'utf8');
const api = new Function(code + '; return {lumen_render, lumen_dispatch};')();

// 控制变量：除了 checked/on 之外，两行完全一样
const pairs = {
  'Checkbox': (v) => `Checkbox { id: "cb", parent_id: "root", label: "同一句话", checked: ${v} }`,
  'Switch': (v) => `Switch { id: "sw", parent_id: "root", label: "同一句话", on: ${v} }`,
  'Tabs': (v) => `Tabs { id: "tb", parent_id: "root", active: ${v}, count: 3 }`,
};

console.log('=== 控制变量：只有 active/checked/on 不同，其余逐字相同 ===');
for (const [kind, mk] of Object.entries(pairs)) {
  const vals = kind === 'Tabs' ? [0, 2] : [true, false];
  const shots = vals.map((v) => {
    const src = 'Column { id: "root", spacing: 8, padding: 16 }\n' + mk(v);
    const r = JSON.parse(api.lumen_render(src));
    return { v, r, json: JSON.stringify(r.boxes.find((b) => b.id !== 'root')) };
  });
  const same = shots[0].json === shots[1].json;
  console.log(`\n  ${kind}: ${vals[0]} vs ${vals[1]} → 盒完全相同？ ${same}`);
  if (!same) {
    console.log('    差异：', shots[0].json);
    console.log('        vs', shots[1].json);
  }
  console.log('    state:', JSON.stringify(shots[0].r.state), '/', JSON.stringify(shots[1].r.state));
}

console.log('\n=== 绘制层的分支存在吗（看 canvas 源码里的 case） ===');
const js = fs.readFileSync('assets/render/lumen_canvas.js', 'utf8');
for (const k of ['Tabs', 'Checkbox', 'Switch', 'ListTile', 'Card', 'Dialog']) {
  const has = js.includes(`case '${k}'`);
  console.log(`  case '${k}' -> ${has ? '有分支' : '**没有分支**'}`);
}
