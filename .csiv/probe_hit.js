const fs = require('fs');
const vm = require('vm');
vm.runInThisContext(fs.readFileSync('probe/lumen-moon/_build/js/release/build/cmd/api/api.js', 'utf8'));
const src = [
  'Stack { id: "root" }',
  'Column { id: "bg", parent_id: "root" }',
  'ListTile { id: "row1", parent_id: "bg", title: "x" }',
  'Row { id: "acts", parent_id: "bg", spacing: 12 }',
  'Button { id: "ok", parent_id: "acts", label: "删除" }',
].join('\n');
console.log('v', globalThis.lumen_version());
console.log('200,80 ->', globalThis.lumen_hittest(src, 200, 80));
console.log('30,30  ->', globalThis.lumen_hittest(src, 30, 30));
console.log('1000   ->', globalThis.lumen_hittest(src, 1000, 1000));
console.log('boxes  ->', globalThis.lumen_layout(src));
