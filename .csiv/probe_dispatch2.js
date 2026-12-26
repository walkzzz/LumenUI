const fs = require('fs');
const vm = require('vm');
vm.runInThisContext(fs.readFileSync('probe/lumen-moon/_build/js/release/build/cmd/api/api.js', 'utf8'));

const bubble = [
  'Column { id: "root" }',
  'Row { id: "acts", parent_id: "root", on_tap: "hide:acts" }',
  'Button { id: "ok", parent_id: "acts", label: "删除" }',
].join('\n');
console.log('A10 layout:', globalThis.lumen_layout(bubble));
console.log('A10 dispatch:', globalThis.lumen_dispatch(bubble, '', 60, 70));

const toggle = [
  'Column { id: "root" }',
  'Button { id: "ok", parent_id: "root", label: "开关", on_tap: "toggle:ok" }',
].join('\n');
console.log('A11 layout:', globalThis.lumen_layout(toggle));
console.log('A11 tap1:', globalThis.lumen_dispatch(toggle, '', 60, 30));
console.log('A11 tap2:', globalThis.lumen_dispatch(toggle, 'hidden=ok', 60, 30));
