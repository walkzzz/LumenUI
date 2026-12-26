// M2-U 起点实验：Row/Column 的 align 到底生效在哪一轴？
// 在 API 1.22.0 上跑（未改）。
import fs from 'fs';

const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render, lumen_check, lumen_version};'
)();

const mk = (align) => [
  'Column { id: "root", padding: 0 }',
  'Row { id: "r", parent_id: "root", width: Px(300), height: Px(120), spacing: 0' +
    (align === null ? '' : ', align: ' + align) + ' }',
  'Image { id: "a", parent_id: "r", width: Px(60), height: Px(40), src: "p" }',
  'Image { id: "b", parent_id: "r", width: Px(60), height: Px(40), src: "p" }',
].join('\n');

const mkc = (align) => [
  'Column { id: "root", width: Px(300), height: Px(300), padding: 0' +
    (align === null ? '' : ', align: ' + align) + ' }',
  'Image { id: "a", parent_id: "root", width: Px(60), height: Px(40), src: "p" }',
  'Image { id: "b", parent_id: "root", width: Px(60), height: Px(40), src: "p" }',
].join('\n');

const pick = (r, ids) => {
  const o = {};
  for (const id of ids) {
    const b = r.boxes.find((x) => x.id === id);
    o[id] = b ? [b.x, b.y, b.w, b.h] : null;
  }
  return o;
};

console.log('version', api.lumen_version());
console.log('');

const rows = [
  ['Row 不写 align', mk(null)],
  ['Row align: CenterLeft', mk('CenterLeft')],
  ['Row align: Center', mk('Center')],
  ['Row align: CenterRight', mk('CenterRight')],
  ['Row align: Top', mk('Top')],
  ['Row align: Bottom', mk('Bottom')],
  ['Row align: CenterTop', mk('CenterTop')],
];
for (const [name, src] of rows) {
  const chk = JSON.parse(api.lumen_check(src));
  const r = JSON.parse(api.lumen_render(src));
  console.log(name.padEnd(24), 'rejected=' + chk.rejected, JSON.stringify(pick(r, ['r', 'a', 'b'])));
}

console.log('');
const cols = [
  ['Column 不写 align', mkc(null)],
  ['Column align: Center', mkc('Center')],
  ['Column align: Bottom', mkc('Bottom')],
  ['Column align: CenterRight', mkc('CenterRight')],
];
for (const [name, src] of cols) {
  const chk = JSON.parse(api.lumen_check(src));
  const r = JSON.parse(api.lumen_render(src));
  console.log(name.padEnd(24), 'rejected=' + chk.rejected, JSON.stringify(pick(r, ['a', 'b'])));
}
