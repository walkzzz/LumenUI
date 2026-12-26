// M2-O 起点实验：Badge.tone / ProgressBar.tone（tone4）到底有没有被谁读？
// 三件事分开测：① 盒表 tone 字段是否随声明变；② 同一组件不同 tone 盒表是否逐字节相同；
// ③ 两侧绘制是不是写死颜色。另外查语料里这俩组件各出现几次（决定基线会不会动）。
import fs from 'node:fs';

const api = new Function(
  fs.readFileSync('assets/render/lumen_api.js', 'utf8') +
  '; return { lumen_render, lumen_dispatch, lumen_version };'
)();

const mk = (kind, extra) => [
  'Column { id: "root", spacing: 12, padding: 16 }',
  `${kind} { id: "t", parent_id: "root"${extra} }`,
].join('\n');

const boxOf = (src) => {
  const r = JSON.parse(api.lumen_render(src));
  return r.boxes.find((b) => b.id === 't');
};
const pick = (src) => JSON.stringify(boxOf(src));

console.log('=== 版本 ===');
console.log('API=' + api.lumen_version());

for (const kind of ['ProgressBar', 'Badge']) {
  console.log(`\n=== ${kind} ===`);
  const cases = {
    '不写 tone': '',
    'tone: Primary': ', tone: Primary',
    'tone: Neutral': ', tone: Neutral',
    'tone: Warning': ', tone: Warning',
    'tone: Danger': ', tone: Danger',
  };
  const boxes = {};
  for (const [k, v] of Object.entries(cases)) {
    try {
      boxes[k] = pick(mk(kind, v));
    } catch (e) {
      boxes[k] = 'ERR ' + e.message;
    }
  }
  for (const [k, v] of Object.entries(boxes)) {
    const t = v.startsWith('ERR') ? v : (JSON.parse(v).tone === '' ? '(空串)' : JSON.parse(v).tone);
    console.log(`  [${k}] tone 产物=${JSON.stringify(t)}`);
  }
  const same = new Set(Object.values(boxes)).size;
  console.log(`  [B] 五种写法去重后盒表数 = ${same}（1 = 声明完全没进盒表）`);

  // 越界/非法枚举是否被闸门拒
  for (const bad of [', tone: Danger2', ', tone: danger']) {
    try {
      const r = JSON.parse(api.lumen_render(mk(kind, bad)));
      console.log(`  [E1b] "${bad.trim()}" → rejected=${r.rejected} diags=${JSON.stringify((r.diags || []).slice(0, 1))}`);
    } catch (e) {
      console.log(`  [E1b] "${bad.trim()}" → throw ${e.message}`);
    }
  }
}

// ③ 绘制侧写死颜色
const js = fs.readFileSync('assets/render/lumen_canvas.js', 'utf8');
const py = fs.readFileSync('tools/paint_layout.py', 'utf8');
console.log('\n=== 绘制侧 ===');
console.log('[C] canvas Badge   :', (js.match(/case 'Badge':\s*\n\s*rr\([^;]*\)/) || ['(未匹配)'])[0].replace(/\s+/g, ' '));
console.log('[C] canvas Progress:', (js.match(/case 'ProgressBar': \{[\s\S]{0,320}?return;/) || ['(未匹配)'])[0].replace(/\s+/g, ' ').slice(0, 300));
const pyBadge = py.match(/Badge[\s\S]{0,180}/);
console.log('[C] paint  Badge   :', pyBadge ? pyBadge[0].replace(/\s+/g, ' ').slice(0, 170) : '(未匹配)');
const pyProg = py.match(/ProgressBar[\s\S]{0,320}/);
console.log('[C] paint  Progress:', pyProg ? pyProg[0].replace(/\s+/g, ' ').slice(0, 260) : '(未匹配)');

// ④ 语料里的出现次数（决定 11 屏基线动不动）
const screens = JSON.parse(fs.readFileSync('.csiv/en_tones_boxes.json', 'utf8'));
const all = JSON.stringify(screens);
console.log('\n=== 语料 ===');
for (const k of ['Badge', 'ProgressBar']) {
  console.log(`  含 "${k}" 的盒:`, (all.match(new RegExp(`"kind":"${k}"`, 'g')) || []).length);
}
