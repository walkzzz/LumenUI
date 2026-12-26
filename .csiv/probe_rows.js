const fs = require('fs');
const vm = require('vm');
vm.runInThisContext(fs.readFileSync('probe/lumen-moon/_build/js/release/build/cmd/api/api.js', 'utf8'));
const cases = {
  'Column>Row>Button': ['Column { id: "root" }', 'Row { id: "acts", parent_id: "root", spacing: 12 }', 'Button { id: "ok", parent_id: "acts", label: "删除" }'],
  'Column>Row(no spacing)>Button': ['Column { id: "root" }', 'Row { id: "acts", parent_id: "root" }', 'Button { id: "ok", parent_id: "acts", label: "删除" }'],
  'Stack>Row>Button': ['Stack { id: "root" }', 'Row { id: "acts", parent_id: "root", spacing: 12 }', 'Button { id: "ok", parent_id: "acts", label: "删除" }'],
  'Column>Button': ['Column { id: "root" }', 'Button { id: "ok", parent_id: "root", label: "删除" }'],
};
for (const [name, lines] of Object.entries(cases)) {
  const boxes = JSON.parse(globalThis.lumen_layout(lines.join('\n')));
  console.log(name, '->', boxes.map((b) => `${b.id}@${b.x},${b.y} ${b.w}x${b.h}`).join(' | '));
}
