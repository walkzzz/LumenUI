const fs = require('fs');
const vm = require('vm');
vm.runInThisContext(fs.readFileSync('probe/lumen-moon/_build/js/release/build/cmd/api/api.js', 'utf8'));
const src = [
  'Stack { id: "root" }',
  'Column { id: "bg", parent_id: "root" }',
  'Button { id: "btn", parent_id: "root", label: "藏卡片", on_tap: "hide:bg" }',
  'Text { id: "deep", parent_id: "bg", text: "卡片里的字" }',
].join('\n');
console.log('layout:', globalThis.lumen_layout(src));
console.log('check:', globalThis.lumen_check(src));
console.log('dispatch(60,60):', globalThis.lumen_dispatch(src, '', 60, 60).slice(0, 200));
