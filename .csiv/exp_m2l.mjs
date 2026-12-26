import fs from 'fs';
const code = fs.readFileSync('assets/render/lumen_api.js', 'utf8');
const api = new Function(code + '; return {lumen_render, lumen_dispatch, lumen_version};')();

// 注意：lumen_render(source) 只吃一个参数。带 state 的观察必须走 lumen_dispatch，
// 它回包里有 state 与整份盒表。用 (-1,-1) 打空，保证只有「规范化」这一个效果。
const src = [
  'Column { id: "root", spacing: 10, padding: 16 }',
  'Checkbox { id: "cb", parent_id: "root", label: "记住我" }',
  'Switch { id: "sw", parent_id: "root", label: "推送" }',
].join('\n');

const D = (s) => JSON.parse(api.lumen_dispatch(src, s, -1, -1));
const box = (o, id) => o.boxes.find((b) => b.id === id);

console.log('=== 1. 点一下现在会怎样（坐标取当前盒）===');
const r0 = JSON.parse(api.lumen_render(src));
for (const id of ['cb', 'sw']) {
  const b = box(r0, id);
  const d = JSON.parse(api.lumen_dispatch(src, '', Math.floor(b.x + b.w / 2), Math.floor(b.y + b.h / 2)));
  console.log(
    `  点 ${id}: hit=${d.hit} id=${JSON.stringify(d.id)} kind=${JSON.stringify(d.kind)} ` +
    `handler=${JSON.stringify(d.handler)} action=${JSON.stringify(d.action)} ` +
    `handled=${d.handled} state=${JSON.stringify(d.state)}`
  );
}

console.log('\n=== 2. state 里的未知段会被保留吗（走 dispatch 观察）===');
for (const s of ['checked=cb', 'checked=cb,sw', 'hidden=sw;checked=cb', 'foo=bar']) {
  const d = D(s);
  console.log(
    `  输入 ${JSON.stringify(s).padEnd(22)} → 回包 state=${JSON.stringify(d.state).padEnd(22)} ` +
    `cb.on=${box(d, 'cb')?.on} sw.on=${box(d, 'sw')?.on}`
  );
}

console.log('\n=== 3. 现有四段的规范化顺序 ===');
for (const s of ['value=cb:abc;scroll=sw:8;selected=cb;hidden=sw', 'selected=cb', 'scroll=sw:0']) {
  console.log(`  ${JSON.stringify(s).padEnd(48)} → ${JSON.stringify(D(s).state)}`);
}

console.log('\n=== 4. 声明侧的 checked 与 state 谁说了算（现在）===');
const src2 = [
  'Column { id: "root", spacing: 10, padding: 16 }',
  'Checkbox { id: "cb", parent_id: "root", label: "记住我", checked: true }',
].join('\n');
const d4 = JSON.parse(api.lumen_dispatch(src2, 'checked=', -1, -1));
console.log(`  声明 checked:true + state "checked=" → cb.on=${box(d4, 'cb').on}（现在 state 完全不影响 on）`);

console.log('\n=== 5. 结论用：戳一下看看 state 段会不会自己长出来 ===');
const d5 = JSON.parse(api.lumen_dispatch(src2, '', 40, 40));
console.log(
  `  点声明 checked:true 的 Checkbox → handled=${d5.handled} state=${JSON.stringify(d5.state)} ` +
  `cb.on=${box(d5, 'cb').on}（点完还是声明值，库不知道你点过）`
);
