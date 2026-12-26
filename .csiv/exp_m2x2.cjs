// M2-X 实验 2：命中顺序 vs 绘制顺序是否同源
// 对 05_dialog 与几屏语料做网格采样，比较 hit_test 的答案与「盒表顺序最后一个包含点的盒」
const fs = require('fs');
const api = new Function(
  fs.readFileSync('../assets/render/lumen_api.js', 'utf8') +
  '; return {lumen_render, lumen_hittest, lumen_corpus, lumen_version};'
)();

const corpus = JSON.parse(api.lumen_corpus());

function lastPainted(boxes, x, y) {
  let win = null;
  for (const b of boxes) {
    if (!b.vis) continue;
    let x0 = b.x, y0 = b.y, x1 = b.x + b.w, y1 = b.y + b.h;
    if (b.clip) {
      const c = boxes.find((a) => a.id === b.clip);
      if (c) {
        x0 = Math.max(x0, c.x); y0 = Math.max(y0, c.y);
        x1 = Math.min(x1, c.x + c.w); y1 = Math.min(y1, c.y + c.h);
      }
    }
    if (x >= x0 && x < x1 && y >= y0 && y < y1) win = b;
  }
  return win;
}

let total = 0, diff = 0;
const samples = [];
for (const s of corpus) {
  const d = JSON.parse(api.lumen_render(s.source));
  const boxes = d.boxes;
  if (!boxes.length) continue;
  const W = Math.max(...boxes.map((b) => b.x + b.w));
  const H = Math.max(...boxes.map((b) => b.y + b.h));
  let sd = 0;
  for (let x = 2; x < W; x += 6) {
    for (let y = 2; y < H; y += 6) {
      const want = lastPainted(boxes, x, y);
      if (!want) continue;
      const got = JSON.parse(api.lumen_hittest(s.source, x, y));
      total++;
      if (got.id !== want.id) {
        diff++;
        sd++;
        if (samples.length < 12) {
          samples.push([s.name, x, y, 'hit=' + got.id, 'painted=' + want.id,
            'depth hit=' + got.depth + ' / paint=' + want.depth]);
        }
      }
    }
  }
  if (sd) console.log('  %s: %d 处分歧', s.name, sd);
  else console.log('  %s: 0 处分歧', s.name);
}
console.log('--- 合计 %d 采样，%d 处分歧（%.2f%%）', total, diff, (100 * diff / total).toFixed(2));
for (const s of samples) console.log('   ', s.join('  '));
