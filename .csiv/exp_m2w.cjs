// M2-W 起点实验：Dialog.mask / Dialog.closable 到底缺到哪一步
const fs = require('fs');
const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render, lumen_dispatch, lumen_check, lumen_version, lumen_corpus, lumen_hittest};'
)();

const base = (extra) => [
  'Column { id: "root", spacing: 0 }',
  'Dialog { id: "d", parent_id: "root", title: "确认删除？"' + extra + ' }',
  'Text { id: "body", parent_id: "d", text: "正文" }',
].join('\n');

const run = (doc) => {
  const r = JSON.parse(api.lumen_render(doc));
  return r;
};

console.log('version', api.lumen_version());
console.log('--- 四种写法 ---');
for (const [label, extra] of [
  ['不写', ''],
  ['mask: true', ', mask: true'],
  ['mask: false', ', mask: false'],
  ['closable: true', ', closable: true'],
  ['closable: false', ', closable: false'],
]) {
  const r = run(base(extra));
  const d = r.boxes.find((b) => b.id === 'd') || {};
  console.log(label.padEnd(18), 'rej=' + r.rejected, 'boxes=' + r.boxes.length,
    '| d 的字段键 =', Object.keys(d).length, '| 含 mask/closable?',
    JSON.stringify(d).includes('mask'), JSON.stringify(d).includes('closable'));
  if (r.diags.length) console.log('   diags', r.diags.map((x) => x.code + ' ' + x.msg));
}

// 盒表是否随 mask 变
const A = JSON.stringify(run(base(', mask: true')).boxes);
const B = JSON.stringify(run(base(', mask: false')).boxes);
console.log('--- 决定性判据 ---');
console.log('mask true == mask false 的盒表?', A === B);
const C = JSON.stringify(run(base('')).boxes);
console.log('不写 == mask:false?', C === B);

// 语料 05_dialog 的盒
const corpus = JSON.parse(api.lumen_corpus());
const s5 = corpus.find((s) => (s.name || '') === '05_dialog') || corpus[4];
const r5 = JSON.parse(api.lumen_render(s5.source || s5));
console.log('--- 语料 05_dialog ---');
console.log('屏名', s5.name, 'rej', r5.rejected, 'boxes', r5.boxes.length);
for (const b of r5.boxes) {
  console.log('  ', b.kind.padEnd(10), b.id.padEnd(10), 'x=' + b.x, 'y=' + b.y, 'w=' + b.w, 'h=' + b.h);
}

// 绘制层：canvas 里有没有 mask / closable 相关代码
const canvas = fs.readFileSync('../assets/render/lumen_canvas.js', 'utf8');
console.log('--- 绘制层 ---');
for (const kw of ['mask', 'closable', '×', 'rgba(0', 'fillRect(0']) {
  const n = canvas.split(kw).length - 1;
  console.log('  canvas 含', JSON.stringify(kw), '×', n);
}
