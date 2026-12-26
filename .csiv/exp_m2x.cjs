// M2-X 起点审计：Dialog.closable / on_close 在 1.25.0 上的真实状态
const fs = require('fs');
const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render, lumen_dispatch, lumen_check, lumen_version, lumen_corpus, lumen_hittest, lumen_input};'
)();

console.log('API', api.lumen_version());

const src = (dlg) => [
  'Stack { id: "root", width: 360, height: 400 }',
  'Column { id: "bg", parent_id: "root", width: 360, height: 400 }',
  'Text { id: "t", parent_id: "bg", text: "背景" }',
  dlg,
  'Column { id: "body", parent_id: "d", padding: 0 }',
  'Text { id: "msg", parent_id: "body", text: "操作不可撤销" }',
].join('\n');

const cases = {
  '不写 closable': src('Dialog { id: "d", parent_id: "root", title: "确认删除？" }'),
  'closable:true': src('Dialog { id: "d", parent_id: "root", title: "确认删除？", closable: true }'),
  'closable:false': src('Dialog { id: "d", parent_id: "root", title: "确认删除？", closable: false }'),
  'closable:true + on_close': src('Dialog { id: "d", parent_id: "root", title: "确认删除？", closable: true, on_close: "close_confirm" }'),
  'closable:1': src('Dialog { id: "d", parent_id: "root", title: "x", closable: 1 }'),
  'closable 写在 Text 上': src('Dialog { id: "d", parent_id: "root", title: "x" }').replace('text: "背景"', 'text: "背景", closable: true'),
  'on_close 写在 Text 上': src('Dialog { id: "d", parent_id: "root", title: "x" }').replace('text: "背景"', 'text: "背景", on_close: "y"'),
  'on_close 裸词（KBind）': src('Dialog { id: "d", parent_id: "root", title: "x", on_close: close_me }'),
  'on_close 带引号': src('Dialog { id: "d", parent_id: "root", title: "x", on_close: "close_me" }'),
};

for (const [name, s] of Object.entries(cases)) {
  const d = JSON.parse(api.lumen_render(s));
  const dlg = d.boxes.find((b) => b.id === 'd');
  console.log('---', name);
  console.log('   rej=%d boxes=%d keys=%s', d.rejected, d.boxes.length,
    dlg ? Object.keys(dlg).length : '-');
  if (dlg) console.log('   dlg=%s', JSON.stringify(dlg).slice(0, 200));
  if (d.rejected) console.log('   diag=%s', JSON.stringify(d.diags));
}

// 05_dialog 真实语料
const corpus = JSON.parse(api.lumen_corpus());
const s5 = corpus.find((x) => x.name === '05_dialog');
const d5 = JSON.parse(api.lumen_render(s5.source));
console.log('--- 05_dialog 语料');
console.log('   rej=%d boxes=%d ids=%s', d5.rejected, d5.boxes.length,
  d5.boxes.map((b) => b.id).join(','));
const c5 = d5.boxes.find((b) => b.id === 'confirm');
console.log('   confirm keys=%d = %s', Object.keys(c5).length, Object.keys(c5).join(','));
console.log('   confirm on_close 在盒里？', 'on_close' in c5, ' closable 在盒里？', 'closable' in c5);

// 点 Dialog 右上角（× 应该在的位置）
if (c5) {
  const px = c5.x + c5.w - 16;
  const py = c5.y + 20;
  console.log('--- hittest 右上角 (%d,%d)', px, py);
  console.log('   ', api.lumen_hittest(s5.source, px, py));
}

// 源码里有没有画 ×
const canvas = fs.readFileSync('../assets/render/lumen_canvas.js', 'utf8');
console.log('--- canvas 源码');
console.log('   "closable" 出现 %d 次', (canvas.match(/closable/g) || []).length);
console.log('   "close" 出现 %d 次', (canvas.match(/close/gi) || []).length);
console.log('   "×" 出现 %d 次', (canvas.match(/×/g) || []).length);
console.log('   fillText("×") 出现 %d 次', (canvas.match(/fillText\(['"]×/g) || []).length);

const paint = fs.readFileSync('../../tools/paint_layout.py', 'utf8');
console.log('   paint_layout.py "closable" %d 次, "×" %d 次',
  (paint.match(/closable/g) || []).length, (paint.match(/×/g) || []).length);
