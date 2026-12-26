// M2-Q 实测：drag 段端到端（走真产物 lumen_api.js）。
import fs from 'fs';

const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
    '; return {lumen_render, lumen_dispatch, lumen_check, lumen_version};'
)();

const ROOT = 'Column { id: "root", spacing: 8, padding: 16 }\n';
const src = (extra) => ROOT + `Slider { id: "s", parent_id: "root"${extra} }`;

const frac = (doc) => {
  const j = JSON.parse(doc);
  const b = (j.boxes || []).find((x) => x.id === 's');
  return b ? b.frac : 'NOBOX';
};
const stateOf = (doc) => JSON.parse(doc).state;

console.log('version =', api.lumen_version());

const rows = [];
const rec = (label, val) => {
  rows.push([label, val]);
  console.log(label.padEnd(52), '= ' + val);
};

// 1 比例直通（step=1 缺省）
const n1 = src(', value: 50');
for (const f of [0, 100, 250, 500, 720, 1000]) {
  rec(`drag=s:${f}  step缺省`, frac(api.lumen_dispatch(n1, `drag=s:${f}`, 180, 32)));
}

// 2 step 吸附
const n5 = src(', value: 50, step: 5');
for (const f of [720, 730, 725, 724, 0, 1000]) {
  rec(`drag=s:${f}  step=5`, frac(api.lumen_dispatch(n5, `drag=s:${f}`, 180, 32)));
}

// 3 min/max
const n2 = src(', value: 0, min: 0, max: 200');
rec('drag=s:685  [0,200]', frac(api.lumen_dispatch(n2, 'drag=s:685', 180, 32)));
const n3 = src(', value: 10, min: 10, max: 20, step: 3');
rec('drag=s:500  [10,20] step=3', frac(api.lumen_dispatch(n3, 'drag=s:500', 180, 32)));

// 4 覆盖 value
rec('value=s:10;drag=s:720', frac(api.lumen_dispatch(n1, 'value=s:10;drag=s:720', 180, 32)));
rec('drag=s:720;value=s:10', frac(api.lumen_dispatch(n1, 'drag=s:720;value=s:10', 180, 32)));

// 5 越界
rec('drag=s:-1（解析期钳 0）', frac(api.lumen_dispatch(n1, 'drag=s:-1', 180, 32)));
rec('drag=s:2000（解析期钳 1000）', frac(api.lumen_dispatch(n1, 'drag=s:2000', 180, 32)));

// 6 回包 state 与段序
rec('回包 state（drag 保留）', stateOf(api.lumen_dispatch(n1, 'drag=s:720', 180, 32)));
rec(
  '回包 state（多段重排）',
  stateOf(api.lumen_dispatch(n1, 'drag=s:720;hidden=zzz;value=s:10', 180, 32))
);

// 7 非 Slider
const nb = ROOT + 'Button { id: "b", parent_id: "root", label: "x" }\nSlider { id: "s", parent_id: "root", value: 50 }';
const jb = JSON.parse(api.lumen_dispatch(nb, 'drag=b:200', 20, 20));
rec('drag=b:200（Button）→ s.frac', (jb.boxes.find((x) => x.id === 's') || {}).frac);
rec('drag=b:200 → 回包 state', jb.state);

// 8 幂等：同一状态重复递回
const once = api.lumen_dispatch(n1, 'drag=s:720', 180, 32);
const twice = api.lumen_dispatch(n1, stateOf(once), 180, 32);
rec('drag=s:720 递回一次 → frac', frac(once));
rec('把回包 state 再递回 → frac', frac(twice));

// 9 拖动结束后（删段）回落声明值
rec('删掉 drag 段 → 回落声明 value:50', frac(api.lumen_render(n1)));

// 10 求和：全部行
const unexpected = rows.filter(([k, v]) => typeof v === 'number' && isNaN(v));
console.log('\nrows =', rows.length, 'NaN =', unexpected.length);
