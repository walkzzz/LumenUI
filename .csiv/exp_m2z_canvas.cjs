// M2-Z：canvas 侧实测——用假 ctx 记录 fillRect，验证等分与指示条。
// 跑法：cd .csiv && node exp_m2z_canvas.cjs
const fs = require('fs');
const path = require('path');
const api = new Function(
  fs.readFileSync(path.join(__dirname, '..', 'assets', 'render', 'lumen_api.js'), 'utf8') +
  '; return { lumen_render };')();

const S = 2;

const STYLE_KEYS = ['fillStyle', 'strokeStyle', 'lineWidth', 'globalAlpha', 'font',
  'textAlign', 'textBaseline', 'shadowColor', 'shadowBlur', 'shadowOffsetY',
  'lineCap', 'lineJoin', 'miterLimit', 'globalCompositeOperation'];

function fakeCtx() {
  const got = [];
  const style = {};
  for (const k of STYLE_KEYS) style[k] = '';
  const noop = () => {};
  const base = {
    fillRect: (x, y, w, h) => got.push({ fill: style.fillStyle, x, y, w, h }),
    fillText: (t, x, y) => got.push({ text: String(t), fill: style.fillStyle, x, y }),
    measureText: () => ({ width: 40 }),
    createLinearGradient: () => ({ addColorStop: noop }),
  };
  const ctx = new Proxy(base, {
    get(t, k) {
      if (k in t) return t[k];
      if (k in style) return style[k];
      return noop;
    },
    set(t, k, v) {
      if (k in style) style[k] = v;
      else t[k] = v;
      return true;
    },
  });
  return { ctx, got };
}

const L = (() => {
  const src = fs.readFileSync(path.join(__dirname, '..', 'assets', 'render', 'lumen_canvas.js'), 'utf8');
  const win = {};
  new Function('window', src)(win);
  if (!win.LumenCanvas) throw new Error('LumenCanvas 未导出');
  return win.LumenCanvas;
})();

const PRIMARY = '#2563eb';
const MUTED = '#e5e7eb';

function tabsBox(extra, width = 360) {
  const src = 'Column { id: "root", width: ' + width + ', padding: 0, spacing: 0 }\n' +
    'Tabs { id: "bar", parent_id: "root"' + extra + ' }\n';
  const o = JSON.parse(api.lumen_render(src));
  return o.boxes.find((x) => x.kind === 'Tabs');
}

function rects(b) {
  const { ctx, got } = fakeCtx();
  L.drawBox(ctx, b);
  return got;
}

function clustersOf(xs) {
  let n = 0, prev = -9;
  for (const x of [...xs].sort((a, b) => a - b)) { if (x - prev > 1) n++; prev = x; }
  return n;
}

function show(name, extra, width = 360) {
  const b = tabsBox(extra, width);
  const rs = rects(b);
  const prim = rs.filter((r) => r.fill === PRIMARY && r.w !== undefined);
  const muted = rs.filter((r) => r.fill === MUTED && r.w !== undefined);
  const vert = muted.filter((r) => r.w <= S && r.h < b.h * S);
  const base = muted.find((r) => r.w === b.w * S);
  const p0 = prim[0];
  console.log(
    `  ${name.padEnd(20)} tabs=${String(b.tabs).padStart(2)} tab=${String(b.tab).padStart(2)}` +
    ` | rect=${String(rs.length).padStart(2)} | 竖线=${clustersOf(vert.map((r) => r.x))}` +
    ` | 基线=${base ? 'y' : 'n'}` +
    (p0 ? ` | 指示条 x=${p0.x} w=${p0.w} y=${p0.y} h=${p0.h}` : ' | 指示条 无')
  );
  return { b, prim, vert };
}

console.log('=== A. 六种形态（盒宽 360 → 像素 720）===');
show('不写', '');
show('count:4 active:0', ', count: 4, active: 0');
show('count:4 active:3', ', count: 4, active: 3');
show('count:1', ', count: 1');
show('count:4 不写 active', ', count: 4');
show('count:2 active:1', ', count: 2, active: 1');

console.log('\n=== B. 最后一格右边界必须 == (x+w)*S（E97）===');
let bad = 0;
for (const n of [2, 3, 4, 6, 7, 12, 16, 32]) {
  const { b, prim } = show(`count:${n} active:${n - 1}`, `, count: ${n}, active: ${n - 1}`);
  const p = prim[0];
  const right = p ? p.x + p.w : -1;
  const want = (b.x + b.w) * S;
  if (right !== want) bad++;
  console.log(`      → 右边界 ${right} vs ${want}  ${right === want ? 'OK' : 'MISMATCH'}`);
}
console.log('  累计不符：' + bad);

console.log('\n=== C. 抽稀（宽 96 → 像素 192，阈值 4*S=8px）===');
for (const n of [8, 16, 32]) {
  const { b, vert } = show(`w=96 count:${n}`, `, count: ${n}`, 96);
  console.log(`      → 格宽 ${(b.w * S) / n}px，竖线 ${clustersOf(vert.map((r) => r.x))} 条`);
}

console.log('\n=== D. 越界直喂（绕过闸门，只判不崩）===');
{
  const b = Object.assign({}, tabsBox('', 360), { tabs: 4, tab: 99 });
  try {
    const rs = rects(b);
    console.log('  tab=99 tabs=4 → 不崩，rect=' + rs.length + '（闸门 E3 不许这行存在）');
  } catch (e) {
    console.log('  崩了：' + e.message);
  }
}
