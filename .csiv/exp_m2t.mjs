// M2-T 起点实验：Image.fit / Image.radius 现在有没有进盒、进绘制。
// 判法同 exp_m2s：绘制是盒表的纯函数，盒表逐字节相同 ⇒ 全链没人读。
// 额外一条：几何是否被 fit/radius 动过（w/h）——绘制属性不该改几何。
import fs from 'fs';

const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render, lumen_dispatch, lumen_check, lumen_version, lumen_hittest};'
)();

const decl = (extra) =>
  'Column { id: "root", spacing: 8, padding: 12 }\n' +
  'Image { id: "i", parent_id: "root", src: "a.png", width: Px(200), height: Px(120)' + extra + ' }';

const cases = [
  ['base（无 fit 无 radius）', ''],
  ['fit: Cover', ', fit: Cover'],
  ['fit: Contain', ', fit: Contain'],
  ['fit: Fill', ', fit: Fill'],
  ['radius: 0', ', radius: 0'],
  ['radius: 16', ', radius: 16'],
  ['radius: 64', ', radius: 64'],
  ['fit: Contain, radius: 16', ', fit: Contain, radius: 16'],
];

function render(src) {
  const r = JSON.parse(api.lumen_render(src));
  return { r, doc: JSON.stringify(r.boxes) };
}

const out = [];
for (const [name, extra] of cases) {
  const { r, doc } = render(decl(extra));
  const b = r.boxes.find((x) => x.id === 'i') || {};
  out.push({ name, extra, doc, rejected: r.rejected, deferred: r.deferred, box: b });
  console.log(name.padEnd(30), 'rej=' + r.rejected, 'def=' + r.deferred,
    'w=' + b.w, 'h=' + b.h, 'keys=' + Object.keys(b).length);
}

const base = out[0].doc;
console.log('\n盒表与 base 逐字节相同：');
for (const o of out.slice(1)) console.log('  ' + o.name.padEnd(30) + (o.doc === base));

console.log('\n盒里有没有 fit/radius 字段：', Object.keys(out[0].box).join(','));
console.log('几何是否被动过：', out.every((o) => o.box.w === out[0].box.w && o.box.h === out[0].box.h));

console.log('\nlumen_check 说：');
for (const o of out.slice(1)) {
  const v = JSON.parse(api.lumen_check(decl(o.extra)));
  console.log('  ' + o.name.padEnd(30) + JSON.stringify({ rejected: v.rejected, deferred: v.deferred }));
}

// 绘制侧源码：剥注释后还有没有读 fit / radius
const strip = (s) => s.split('\n').map((l) => l.replace(/\/\/.*$/, '').replace(/#.*$/, '')).join('\n');
const canvas = strip(fs.readFileSync('../assets/render/lumen_canvas.js', 'utf8'));
const py = strip(fs.readFileSync('../tools/paint_layout.py', 'utf8'));
console.log('\n绘制侧读 fit/radius 的踪迹：');
console.log('  canvas  fit:', /\bfit\b/.test(canvas), ' radius:', /b\.radius/.test(canvas));
console.log('  pillow  fit:', /\bfit\b/.test(py), ' radius:', /"radius"|'radius'/.test(py));

fs.writeFileSync('audit_m2t.json', JSON.stringify(
  out.map((o) => ({ name: o.name, extra: o.extra, rejected: o.rejected, deferred: o.deferred, box: o.box })),
  null, 2));
console.log('\n已写 audit_m2t.json（脚本的 cwd 是 .csiv，路径别再带前缀）');
