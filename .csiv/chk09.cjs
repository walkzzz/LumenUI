const fs = require('fs');
const path = require('path');
const api = new Function(
  fs.readFileSync(path.join(__dirname, '..', 'assets', 'render', 'lumen_api.js'), 'utf8') +
  '; return { lumen_check, lumen_render, lumen_version, lumen_corpus, lumen_dispatch };')();
console.log('API', api.lumen_version());
const all = JSON.parse(api.lumen_corpus());
const pair = all.find((p) => p.name === '09_tabs');
const text = pair.source;
const c = JSON.parse(api.lumen_check(text));
console.log('check: mounted', c.mounted, 'rejected', c.rejected, 'deferred', c.deferred, 'diags', c.diags.length);
for (const d of c.diags) console.log('  ', d.code, 'L' + d.line, d.msg);
const o = JSON.parse(api.lumen_render(text));
console.log('boxes', o.boxes.length);
for (const b of o.boxes) {
  console.log('  ' + b.kind.padEnd(8) + b.id.padEnd(10) + ('@' + b.x + ',' + b.y).padEnd(13) + (b.w + 'x' + b.h).padEnd(10) +
    'sel=' + (b.sel ? 1 : 0) + ' tabs=' + b.tabs + ' tab=' + b.tab + (b.label ? ' label=' + b.label : ''));
}
const boxB = o.boxes.find((b) => b.id === 'tab_b');
const after = JSON.parse(api.lumen_dispatch(text, '{}', 'tab_b', boxB.x + 4, boxB.y + 4));
console.log('点 tab_b 后 state', after.state);
const o2 = JSON.parse(after.render);
console.log('  段 sel:', o2.boxes.filter((b) => ['tab_a','tab_b','tab_c'].includes(b.id)).map((b) => b.id + '=' + (b.sel?1:0)).join(' '));
console.log('  面板 vis:', o2.boxes.filter((b) => ['panel_a','panel_b','panel_c'].includes(b.id)).map((b) => b.id + '=' + (b.vis?1:0)).join(' '));