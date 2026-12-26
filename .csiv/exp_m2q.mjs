// M2-Q 起点实验：Slider 拖动还差什么。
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
    label.padEnd(46),
    'rej=' + j.rejected,
    'state=' + JSON.stringify(j.state),
    s ? `frac=${s.frac} value=${JSON.stringify((j.boxes||[]).find(b=>b.id==='s').label)}` : 'no box',
    j.diags && j.diags.length ? JSON.stringify(j.diags.slice(0, 1)) : ''
  );
};

console.log('version =', api.lumen_version());

// A 点的坐标：Slider 在 root(padding16) 里，x=16, w=328, y=16, h=32
const base = src(', value: 50');
show('A0 render( value:50 )', api.lumen_render(base));

// A1 点滑块正中间 → 会发生什么？
for (const [px, py] of [[180, 32], [20, 32], [340, 32], [16, 32], [343, 32]]) {
  show(`A1 tap(${px},${py})`, api.lumen_dispatch(base, '', px, py));
}

// A2 drag 段现在会怎样（动词未实现）
show('A2 state=drag=s', api.lumen_dispatch(base, 'drag=s', 180, 32));
show('A2b state=drag=s@720', api.lumen_dispatch(base, 'drag=s@720', 180, 32));

// A3 value 段能否被点触发（现在谁写 value 段？）
show('A3 state=value=s:70', api.lumen_dispatch(base, 'value=s:70', 180, 32));

// A4 未知段
show('A4 state=xyz=s', api.lumen_dispatch(base, 'xyz=s', 180, 32));

// A5 step 字段存不存在、闸门认不认
for (const st of [', step: 5', ', step: 0', ', step: 1000', ', step: "a"']) {
  const d = JSON.parse(api.lumen_check(src(st)));
  console.log('A5 check' + st.padEnd(16), 'rejected=' + d.rejected,
    d.diags && d.diags.length ? JSON.stringify(d.diags.slice(0, 1)) : '');
}

// A6 step 对 frac 有没有影响（现在显然没有）
for (const st of [', value: 37', ', value: 37, step: 5', ', value: 37, step: 10']) {
  const s = JSON.parse(api.lumen_render(src(st))).boxes.find((b) => b.id === 's');
  console.log('A6 render' + st.padEnd(24), 'frac=' + s.frac);
}

// A7 min/max 与 step 组合
for (const st of [', min: 0, max: 200, value: 137, step: 25', ', min: 10, max: 20, value: 13, step: 3']) {
  const s = JSON.parse(api.lumen_render(src(st))).boxes.find((b) => b.id === 's');
  console.log('A7 render' + st.padEnd(46), 'frac=' + s.frac);
}
