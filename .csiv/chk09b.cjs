const fs = require('fs');
const path = require('path');
const api = new Function(
  fs.readFileSync(path.join(__dirname, '..', 'assets', 'render', 'lumen_api.js'), 'utf8') +
  '; return { lumen_render, lumen_dispatch, lumen_corpus };')();
const text = JSON.parse(api.lumen_corpus()).find((p) => p.name === '09_tabs').source;
const o = JSON.parse(api.lumen_render(text));
const b = o.boxes.find((x) => x.id === 'tab_b');
const after = JSON.parse(api.lumen_dispatch(text, '{}', b.x + 4, b.y + 4));
console.log('hit', after.hit, 'id', after.id, 'action', after.action);
console.log('state', after.state);
const seg = (bs) => bs.filter((x) => ['tab_a','tab_b','tab_c'].includes(x.id)).map((x) => x.id + '=' + (x.sel ? 1 : 0)).join(' ');
const pan = (bs) => bs.filter((x) => x.parent === 'root' && x.id !== 'tabs').map((x) => x.id + '=' + (x.vis ? 1 : 0)).join(' ');
console.log('点前 段:', seg(o.boxes), '| 面板:', pan(o.boxes));
console.log('点后 段:', seg(after.boxes), '| 面板:', pan(after.boxes));