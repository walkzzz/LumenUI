// M2-W 效果验证：盒里有没有 mask、遮罩有没有落到像素
const fs = require('fs');
const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render, lumen_check, lumen_version, lumen_corpus};'
)();

const src = (extra) => [
  'Column { id: "root", padding: 12 }',
  'Dialog { id: "d", parent_id: "root", title: "确认删除？"' + extra + ' }',
  'Text { id: "body", parent_id: "d", text: "正文" }',
].join('\n');

console.log('version', api.lumen_version());
for (const [l, e] of [['不写', ''], ['mask: true', ', mask: true'], ['mask: false', ', mask: false']]) {
  const r = JSON.parse(api.lumen_render(src(e)));
  const d = r.boxes.find((b) => b.id === 'd');
  console.log(l.padEnd(14), 'rej=' + r.rejected, '| d.mask =', d.mask, '| 键数', Object.keys(d).length,
    '| 几何', d.x, d.y, d.w, d.h);
}

const corpus = JSON.parse(api.lumen_corpus());
const s5 = corpus.find((s) => s.name === '05_dialog');
const r5 = JSON.parse(api.lumen_render(s5.source));
const c = r5.boxes.find((b) => b.id === 'confirm');
console.log('\n05_dialog confirm.mask =', c.mask, '几何', c.x, c.y, c.w, c.h);
console.log('全屏 mask 为真的盒:', r5.boxes.filter((b) => b.mask).map((b) => b.kind + '/' + b.id).join(', '));
