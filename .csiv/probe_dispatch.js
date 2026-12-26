const fs = require('fs');
const vm = require('vm');
vm.runInThisContext(fs.readFileSync('probe/lumen-moon/_build/js/release/build/cmd/api/api.js', 'utf8'));
const src = [
  'Stack { id: "root" }',
  'Column { id: "bg", parent_id: "root" }',
  'Dialog { id: "confirm", parent_id: "root", title: "确认删除？" }',
  'Row { id: "acts", parent_id: "confirm" }',
  'Button { id: "ok", parent_id: "acts", label: "删除", on_tap: "hide:confirm" }',
].join('\n');
const r = JSON.parse(globalThis.lumen_dispatch(src, '', 60, 70));
console.log('version', globalThis.lumen_version());
console.log('hit', r.hit, 'id', r.id, 'handler', r.handler, 'action', r.action, 'handled', r.handled, 'state', JSON.stringify(r.state));
console.log('boxes after:', r.boxes.map((b) => b.id).join(','));
console.log('miss:', globalThis.lumen_dispatch(src, '', 5000, 5000).slice(0, 120));
console.log('unknown verb:', globalThis.lumen_dispatch('Column { id: "root" }\nButton { id: "ok", parent_id: "root", label: "x", on_tap: "frobnicate:root" }', '', 20, 20).slice(0, 160));
