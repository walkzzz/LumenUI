import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const api = await import('file://' + join(root, 'probe', 'lumen-moon', '_build', 'js', 'release', 'build', 'cmd', 'api', 'api.js'));

const cases = {
  '未知组件': 'Frobnicate { id: "x", parent_id: "root" }',
  '未知枚举值': 'Text { id: "x", parent_id: "root", size: 12, color: Nope(1) }',
  '括号不闭合': 'Text { id: "x", parent_id: "root"',
  'Text无padding': 'Text { id: "x" }',
  '未知字段': 'Text { id: "x", parent_id: "root", size: 12, nope: 1 }',
  '根缺失': 'Text { id: "a", parent_id: "root" }',
};
for (const [name, src] of Object.entries(cases)) {
  const r = JSON.parse(api.lumen_check(src));
  const lay = JSON.parse(api.lumen_layout(src));
  console.log(`${name}: mounted=${r.mounted} rejected=${r.rejected} deferred=${r.deferred} diags=${JSON.stringify(r.diags)} boxes=${lay.length}`);
}
