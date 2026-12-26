// M2-V 终态实验：色板 12 名 × 解析 / 校验 / 绘制常量对齐
const fs = require('fs');
const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render, lumen_dispatch, lumen_check, lumen_version, lumen_corpus, lumen_hittest};'
)();

const src = (extra) => [
  'Column { id: "root", spacing: 8, padding: 12 }',
  'Text { id: "t", parent_id: "root", text: "示例", size: 16' + extra + ' }',
].join('\n');

const ink = (extra) => {
  const r = JSON.parse(api.lumen_render(src(extra)));
  const b = r.boxes.find((x) => x.id === 't');
  return { ink: b ? b.ink : '(无盒)', rej: r.rejected, diags: r.diags.map((d) => d.code + ' ' + d.msg) };
};

const NAMES = ['primary', 'on_primary', 'secondary', 'surface', 'on_surface', 'surface_variant',
  'on_surface_variant', 'outline', 'error', 'on_error', 'danger', 'warning'];

const table = {};
let okCount = 0;
for (const n of NAMES) {
  const r = ink(', color: Named("' + n + '")');
  table[n] = r.ink;
  if (/^#[0-9a-f]{6}$/.test(r.ink)) okCount++;
}
console.log('version', api.lumen_version(), '| 可解析', okCount, '/ 12');

const corpus = JSON.parse(api.lumen_corpus());
let named = 0, rej = 0, inkBoxes = 0;
const inkSet = new Set();
for (const s of corpus) {
  const source = s.source || s;
  const r = JSON.parse(api.lumen_render(source));
  rej += r.rejected;
  named += (source.split('Named(').length - 1);
  for (const b of r.boxes) if (b.ink) { inkBoxes++; inkSet.add(b.ink); }
}
console.log('语料屏数', corpus.length, '| Named 出现', named, '| 拒绝合计', rej, '| 有 ink 的盒', inkBoxes);
console.log('语料实际用到的色', [...inkSet].sort().join(' '));

const canvas = fs.readFileSync('../assets/render/lumen_canvas.js', 'utf8');
const pillow = fs.readFileSync('../tools/paint_layout.py', 'utf8');
for (const n of NAMES) {
  const v = table[n];
  const rgb = [0, 2, 4].map((i) => parseInt(v.slice(1 + i, 3 + i), 16));
  console.log(
    ('  ' + n).padEnd(24), v,
    '| canvas', canvas.toUpperCase().includes(v.toUpperCase()) ? 'Y' : '-',
    '| pillow', (pillow.includes('(' + rgb.join(', ') + ')') || pillow.includes('(' + rgb.join(',') + ')')) ? 'Y' : '-'
  );
}
