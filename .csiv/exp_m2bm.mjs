// M2-BM 起点实验：Avatar.shape（Circle/Rounded/Square）现在有没有进盒、进绘制。
// 判法同 exp_m2t：绘制是盒表的纯函数，盒表逐字节相同 ⇒ 全链没人读。
import fs from 'fs';

const api = new Function(
  fs.readFileSync('assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render, lumen_check, lumen_version};'
)();

const decl = (extra) =>
  'Column { id: "root", spacing: 8, padding: 12 }\n' +
  'Avatar { id: "av", parent_id: "root", src: "a.png", size: 64' + extra + ' }';

const cases = [
  ['base（无 shape）', ''],
  ['shape: Circle', ', shape: Circle'],
  ['shape: Rounded', ', shape: Rounded'],
  ['shape: Square', ', shape: Square'],
];

const out = [];
for (const [name, extra] of cases) {
  const r = JSON.parse(api.lumen_render(decl(extra)));
  const b = r.boxes.find((x) => x.id === 'av') || {};
  out.push({ name, extra, rej: r.rejected, def: r.deferred, w: b.w, h: b.h, keys: Object.keys(b).length, doc: JSON.stringify(r.boxes) });
  console.log(name.padEnd(18), 'rej=' + r.rejected, 'def=' + r.deferred,
    'w=' + b.w, 'h=' + b.h, 'keys=' + Object.keys(b).length);
}

const base = out[0].doc;
console.log('\n盒表与 base 逐字节相同：');
for (const o of out.slice(1)) console.log('  ' + o.name.padEnd(18) + (o.doc === base));
console.log('几何是否被动过：', out.every((o) => o.w === out[0].w && o.h === out[0].h));
console.log('盒键序：', Object.keys(JSON.parse(api.lumen_render(decl(''))).boxes[1]).join(','));

console.log('\n闸门边界：');
for (const [label, src] of [
  ['shape: Circle2', decl(', shape: Circle2')],
  ['shape: circle', decl(', shape: circle')],
  ['Image { shape: Square }', 'Column { id: "root" }\nImage { id: "im", parent_id: "root", src: "x.png", shape: Square }'],
]) {
  const r = JSON.parse(api.lumen_render(src));
  console.log('  ' + label.padEnd(26), 'rej=' + r.rejected, 'def=' + r.deferred,
    r.diags.map((d) => d.code).join(','));
}

// 绘制侧源码：剥注释后还有没有读 shape
const strip = (s) => s.split('\n').map((l) => l.replace(/\/\/.*$/, '').replace(/#.*$/, '')).join('\n');
const canvas = strip(fs.readFileSync('assets/render/lumen_canvas.js', 'utf8'));
const py = strip(fs.readFileSync('tools/paint_layout.py', 'utf8'));
console.log('\n绘制侧读 shape 的踪迹：');
console.log('  canvas  b.shape:', /b\.shape/.test(canvas), '| Avatar case:', /case 'Avatar':/.test(canvas));
console.log('  pillow  "shape":', /["']shape["']/.test(py), '| Avatar branch:', /k == "Avatar"/.test(py));
console.log('API', api.lumen_version());

fs.writeFileSync('.csiv/exp_m2bm.json', JSON.stringify({
  version: api.lumen_version(),
  cases: out.map((o) => ({ name: o.name, extra: o.extra, rej: o.rej, def: o.def, w: o.w, h: o.h, keys: o.keys, same_as_base: o.doc === base })),
  box_keys: Object.keys(JSON.parse(api.lumen_render(decl(''))).boxes[1]),
}, null, 2) + '\n');
console.log('已写 .csiv/exp_m2bm.json');
