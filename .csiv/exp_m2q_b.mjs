// M2-Q 起点实验 B：段解析现状（非法段、越界、未知 id、重复段）。
import fs from 'fs';

const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
    '; return {lumen_render, lumen_dispatch, lumen_check, lumen_version};'
)();

const ROOT = 'Column { id: "root", spacing: 8, padding: 16 }\n';
const src = (extra) => ROOT + `Slider { id: "s", parent_id: "root"${extra} }`;

const show = (label, doc) => {
  const j = JSON.parse(doc);
  const s = (j.boxes || []).find((b) => b.id === 's');
  console.log(
    label.padEnd(42),
    'state=' + JSON.stringify(j.state).padEnd(28),
    'frac=' + (s ? s.frac : 'no box'),
    'diags=' + JSON.stringify((j.diags || []).slice(0, 2))
  );
};

const base = src(', value: 50');

for (const st of [
  '',
  'drag=s',
  'drag=s@720',
  'drag=s@abc',
  'drag=s@-1',
  'drag=s@2000',
  'drag=zzz@500',
  'drag=s@720;value=s:10',
  'value=s:10;drag=s@720',
  'value=s:10;value=s:90',
  'value=zzz:10',
  'scroll=0',
  'hidden=zzz',
]) {
  show(JSON.stringify(st), api.lumen_dispatch(base, st, 180, 32));
}

console.log('\n--- 多段与顺序 ---');
for (const st of ['value=s:90;hidden=s', 'hidden=s;value=s:90', 'value=s:10;drag=s@720;hidden=zzz']) {
  const j = JSON.parse(api.lumen_dispatch(base, st, 180, 32));
  console.log(JSON.stringify(st).padEnd(44), '→ state=' + JSON.stringify(j.state));
}

console.log('\n--- 非 Slider 上写 drag ---');
const withBtn = ROOT + 'Button { id: "b", parent_id: "root", label: "x" }\n' + 'Slider { id: "s", parent_id: "root", value: 50 }';
for (const st of ['drag=b@500', 'drag=root@500']) {
  const j = JSON.parse(api.lumen_dispatch(withBtn, st, 20, 20));
  console.log(JSON.stringify(st).padEnd(20), '→ state=' + JSON.stringify(j.state) +
    ' frac(s)=' + (j.boxes.find(b=>b.id==='s')||{}).frac);
}
