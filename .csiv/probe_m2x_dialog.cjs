// M2-X 实验 3：05_dialog 的命中分歧形状
const fs = require('fs');
const api = new Function(fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render, lumen_hittest, lumen_corpus};')();
const c = JSON.parse(api.lumen_corpus()).find((x) => x.name === '05_dialog');
const d = JSON.parse(api.lumen_render(c.source));

function lastPainted(boxes, x, y) {
  let w = null;
  for (const b of boxes) {
    if (!b.vis) continue;
    let x0 = b.x, y0 = b.y, x1 = b.x + b.w, y1 = b.y + b.h;
    if (b.clip) {
      const cc = boxes.find((a) => a.id === b.clip);
      if (cc) {
        x0 = Math.max(x0, cc.x); y0 = Math.max(y0, cc.y);
        x1 = Math.min(x1, cc.x + cc.w); y1 = Math.min(y1, cc.y + cc.h);
      }
    }
    if (x >= x0 && x < x1 && y >= y0 && y < y1) w = b;
  }
  return w;
}

const hist = {};
for (let x = 2; x < 360; x += 2) {
  for (let y = 2; y < 136; y += 2) {
    const want = lastPainted(d.boxes, x, y);
    if (!want) continue;
    const got = JSON.parse(api.lumen_hittest(c.source, x, y));
    if (got.id !== want.id) {
      const k = want.id + ' <- ' + got.id;
      hist[k] = (hist[k] || 0) + 1;
    }
  }
}
console.log('分歧形状：', JSON.stringify(hist, null, 1));

const conf = d.boxes.find((b) => b.id === 'confirm');
console.log('confirm rect', conf.x, conf.y, conf.w, conf.h, 'depth', conf.depth);
console.log('row1 rect', JSON.stringify(d.boxes.find((b) => b.id === 'row1')));
for (const p of [[30, 20], [30, 60], [30, 80], [100, 20], [200, 20], [200, 100]]) {
  const got = JSON.parse(api.lumen_hittest(c.source, p[0], p[1]));
  const inside = p[0] >= conf.x && p[0] < conf.x + conf.w && p[1] >= conf.y && p[1] < conf.y + conf.h;
  console.log(' pt', p.join(','), 'hit', got.id, 'inConfirm', inside);
}
