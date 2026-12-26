const fs = require('fs');
const vm = require('vm');
vm.runInThisContext(fs.readFileSync('probe/lumen-moon/_build/js/release/build/cmd/api/api.js', 'utf8'));
const cases = {
  'Row(on_tap)': ['Column { id: "root" }', 'Row { id: "acts", parent_id: "root", on_tap: "hide:acts" }', 'Button { id: "ok", parent_id: "acts", label: "删除" }'],
  'Row(spacing+on_tap)': ['Column { id: "root" }', 'Row { id: "acts", parent_id: "root", spacing: 12, on_tap: "hide:acts" }', 'Button { id: "ok", parent_id: "acts", label: "删除" }'],
  'Button(on_tap)': ['Column { id: "root" }', 'Button { id: "ok", parent_id: "root", label: "删除", on_tap: "hide:root" }'],
};
for (const [name, lines] of Object.entries(cases)) {
  const src = lines.join('\n');
  console.log(name, 'boxes ->', JSON.parse(globalThis.lumen_layout(src)).map((b) => `${b.id}@${b.x},${b.y} ${b.w}x${b.h}`).join(' | '));
  console.log(name, 'check ->', globalThis.lumen_check(src));
}
