// A38 红因诊断：闸门对「组件没有的字段」是拒还是静默忽略？
import fs from 'node:fs';
const api = new Function(
  fs.readFileSync('assets/render/lumen_api.js', 'utf8') +
  '; return { lumen_render, lumen_check };'
)();

const mk = (kind, extra) => [
  'Column { id: "root", spacing: 8, padding: 16 }',
  `${kind} { id: "t", parent_id: "root"${extra} }`,
].join('\n');

const cases = [
  ['Button', ', label: "x", tone: Warning', 'Button 没有 tone 字段'],
  ['ProgressBar', ', variant: Ghost', 'ProgressBar 没有 variant 字段'],
  ['Badge', ', text: "1", variant: Ghost', 'Badge 没有 variant 字段'],
  ['Text', ', text: "a", colour: Primary', 'Text 没有 colour（拼错 color）'],
  ['Button', ', label: "x", bogus: 1', '完全不存在的字段'],
];
for (const [kind, extra, why] of cases) {
  const r = JSON.parse(api.lumen_render(mk(kind, extra)));
  const d = (r.diags || []).map((x) => x.code + ':' + x.msg).slice(0, 2);
  console.log(`${why.padEnd(28)} rejected=${r.rejected} boxes=${(r.boxes || []).length} diags=${JSON.stringify(d)}`);
}

// lumen_check 是否有更早的字段白名单
try {
  const c = api.lumen_check(mk('Button', ', label: "x", tone: Warning'));
  console.log('\nlumen_check:', String(c).slice(0, 300));
} catch (e) {
  console.log('\nlumen_check throw:', e.message);
}
