// M2-S 起点实验：Text.weight / Text.color 现在到底有没有进盒、进绘制。
// 判法（与 exp_m2r_audit.mjs 同一条强判据）：绘制是盒表的纯函数，盒表逐字节相同 ⇒ 全链没人读。
import fs from 'fs';

const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render, lumen_dispatch, lumen_check, lumen_version, lumen_hittest};'
)();

const root = (body, extra) =>
  'Column { id: "root", spacing: 8, padding: 12' + (extra || '') + ' }\n' + body;

const decl = (t) => root('Text { id: "t", parent_id: "root", text: "文字", size: 16' + t + ' }');

const cases = [
  ['base（无 weight 无 color）', ''],
  ['weight:400', ', weight: 400'],
  ['weight:700', ', weight: 700'],
  ['color:Rgb(214,48,49)', ', color: Rgb(214, 48, 49)'],
  ['color:Named("error")', ', color: Named("error")'],
  ['color:Named("on_surface_variant")', ', color: Named("on_surface_variant")'],
];

function render(src) {
  const r = JSON.parse(api.lumen_render(src));
  return { r, doc: JSON.stringify(r.boxes) };
}

const out = {};
for (const [name, extra] of cases) {
  const { r, doc } = render(decl(extra));
  const t = r.boxes.find((b) => b.id === 't') || {};
  out[name] = {
    rejected: r.rejected,
    deferred: r.deferred,
    sameAsBase: null,
    box: t,
    keys: Object.keys(t),
  };
  console.log(name.padEnd(36), 'rej=' + r.rejected, 'def=' + r.deferred,
    'box=' + JSON.stringify({ h: t.h, size: t.size, label: t.label }));
}

const baseDoc = render(decl('')).doc;
for (const [name, extra] of cases.slice(1)) {
  out[name].sameAsBase = render(decl(extra)).doc === baseDoc;
}
console.log('\n盒表与 base 逐字节相同：');
for (const name of Object.keys(out).slice(1)) console.log('  ' + name.padEnd(36) + out[name].sameAsBase);

// 闸门侧：这些写法都被接受吗（rejected / deferred）
console.log('\nlumen_check 说：');
for (const [name, extra] of cases.slice(1)) {
  const v = JSON.parse(api.lumen_check(decl(extra)));
  console.log('  ' + name.padEnd(36) + JSON.stringify({ rejected: v.rejected, deferred: v.deferred }));
}

// 绘制侧：盒里压根没这两个字段的话，源码里还能不能找到读它们的代码
const canvas = fs.readFileSync('../assets/render/lumen_canvas.js', 'utf8')
  .split('\n').map((l) => l.replace(/\/\/.*$/, '')).join('\n');
const pillow = fs.readFileSync('../tools/paint_layout.py', 'utf8')
  .split('\n').map((l) => l.replace(/#.*$/, '')).join('\n');
console.log('\n绘制源码读字段（剥注释后）：');
for (const k of ['weight', 'color', 'wt', 'ink', 'fill']) {
  const c = canvas.includes('b.' + k);
  const p = pillow.includes('b["' + k + '"]') || pillow.includes("b.get('" + k + "'") || pillow.includes('b.get("' + k + '"');
  if (c || p) console.log('  ' + k.padEnd(10) + 'canvas=' + c + ' pillow=' + p);
}
console.log('API ' + api.lumen_version());

fs.writeFileSync('audit_m2s.json', JSON.stringify(out, null, 2));
console.log('\n-> .csiv/audit_m2s.json');
