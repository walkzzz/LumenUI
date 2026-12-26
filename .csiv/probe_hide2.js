const fs = require('fs');
const vm = require('vm');
vm.runInThisContext(fs.readFileSync('probe/lumen-moon/_build/js/release/build/cmd/api/api.js', 'utf8'));
const src = [
  'Stack { id: "root" }',
  'Column { id: "bg", parent_id: "root" }',
  'Button { id: "btn", parent_id: "root", label: "藏卡片", on_tap: "hide:bg" }',
  'Text { id: "deep", parent_id: "bg", text: "卡片里的字" }',
].join('\n');
for (const [x, y] of [[60, 20], [60, 30], [200, 30], [10, 5]]) {
  console.log(x, y, '->', globalThis.lumen_dispatch(src, '', x, y).slice(0, 150));
}
