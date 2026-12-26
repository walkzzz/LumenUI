// M2-R 起点实验（第二版）：组件字段「收了没人读」全量审计。
//
// 判法（强判据）：绘制是盒表的纯函数 f(box)（canvas 侧只有 drawKind/drawSel 读盒字段），
// 所以「盒表逐字节相同」⇒ 该字段既不动布局、也不动绘制 ⇒ 声明期收了、全链没人读。
//
// 第一版的两处假阴性（已修，见规格卡 §6.4）：
//   1) 只跟「不写该字段」的 base 比 → 变体值恰好等于缺省值时必然判 BLIND（Button.variant 取
//      Primary、Divider.thickness 取 1、Slider.step 取 1 全中）。现在取**两个都不等于对方**的
//      显式值 V1/V2：先比 V1 vs V2，两者相同再比 V1 vs base。
//   2) base 结构让字段无从显现（Row 两个子一样高 → align 无处生效；Column 子占满宽 → align
//      无处生效；ScrollView 不固定高 → direction 不裁剪）。现在每个容器都用「会因该字段而
//      变形的子结构」。
//
// 五态：BLIND（V1=V2=base）/ VISION（V1≠V2）/ VISION_BASE（V1≠base 但 V1=V2）/
//       REJECT（V1 或 V2 被 schema 拒）/ SKIP（KBind 或登记为交互路字段）
//
// 用法：node .csiv/exp_m2r_audit.mjs [kind...] [-v]
import fs from 'fs';
import path from 'path';

const here = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1'));
const ROOT = path.resolve(here, '..');
const api = new Function(
  fs.readFileSync(path.join(ROOT, 'assets/render/lumen_api.js'), 'utf8') +
    '; return {lumen_render, lumen_dispatch, lumen_version};'
)();

const schema = JSON.parse(fs.readFileSync(path.join(ROOT, 'schema/lumen-schema.json'), 'utf8'));
const ENUMS = schema.enums;

// 只影响交互、不参与渲染的字段（step 只在 drag 反解时读；on_* 是绑定）
const INTERACTION_ONLY = new Set(['Slider.step', 'Tabs.on_change', 'TextField.max_chars']);

const ROOTDECL = 'Column { id: "root", padding: 0 }';
const K = (id, extra = '') => `{ id: "${id}", parent_id: "root"${extra} }`;

// 每个 kind 的最小可放置声明：容器带「会因对齐/方向而变形」的子结构
const BASE = {
  Column: `Column ${K('k', ', spacing: 4')}\nText { id: "c1", parent_id: "k", text: "甲", width: Px(80) }\nText { id: "c2", parent_id: "k", text: "乙", width: Px(320) }`,
  Row: `Row ${K('k', ', spacing: 4')}\nText { id: "c1", parent_id: "k", text: "甲", size: 32 }\nText { id: "c2", parent_id: "k", text: "乙", size: 12 }`,
  Stack: `Stack ${K('k')}\nText { id: "c1", parent_id: "k", text: "甲", width: Px(80) }\nText { id: "c2", parent_id: "k", text: "乙", width: Px(320), height: Px(60) }`,
  ScrollView: `ScrollView ${K('k', ', height: Px(60)')}\nListTile { id: "c1", parent_id: "k", title: "一" }\nListTile { id: "c2", parent_id: "k", title: "二" }\nListTile { id: "c3", parent_id: "k", title: "三" }\nListTile { id: "c4", parent_id: "k", title: "四" }`,
  Card: `Card ${K('k')}\nText { id: "c1", parent_id: "k", text: "甲" }`,
  Dialog: `Dialog ${K('k', ', title: "标题"')}\nText { id: "c1", parent_id: "k", text: "甲" }`,
  Text: `Text ${K('k', ', text: "文本"')}`,
  Button: `Button ${K('k', ', label: "按钮"')}`,
  Image: `Image ${K('k', ', src: "asset://a.png"')}`,
  Divider: `Divider ${K('k')}`,
  ListTile: `ListTile ${K('k', ', title: "标题"')}`,
  Badge: `Badge ${K('k', ', text: "3"')}`,
  Avatar: `Avatar ${K('k', ', src: "asset://u.png"')}`,
  Icon: `Icon ${K('k', ', name: "check"')}`,
  Checkbox: `Checkbox ${K('k', ', label: "同意"')}`,
  Switch: `Switch ${K('k')}`,
  Slider: `Slider ${K('k', ', value: 30')}`,
  // M2-Z：`Tabs` 的最小合法声明必须带 `count`（`active` 单独写会被 `E3` 拒），
  // 且 `count` 要取到上界 32——`twoInts` 给 `active` 的首尾是 3/31，
  // 只有当 `count == 32` 时 31 才满足 `active < count`。用 count: 3 时 31 越界，
  // 这一行会以 REJECT 出现，而那个 REJECT 是**约束生效**，不是字段没接通。
  Tabs: `Tabs ${K('k', ', count: 32')}`,
  ProgressBar: `ProgressBar ${K('k', ', value: 40')}`,
  Toast: `Toast ${K('k', ', text: "已保存"')}`,
  TextField: `TextField ${K('k', ', placeholder: "请输入"')}`,
};

const INT_CANDS = [3, 5, 8, 16, 24, 32, 48, 64, 100, 200, 300, 700, 900];
function twoInts(f) {
  const lo = f.lo ?? -4096;
  const hi = f.hi ?? 4096;
  const ok = INT_CANDS.filter((c) => c >= lo && c <= hi);
  if (ok.length >= 2) return [String(ok[0]), String(ok[ok.length - 1])];
  if (ok.length === 1) return [String(ok[0]), String(lo !== ok[0] ? lo : hi)];
  return [String(lo), String(hi)];
}
function twoValues(f, baseDecl) {
  switch (f.kind) {
    case 'KBool':
      return ['true', 'false'];
    case 'KStr':
      return ['"换一个文本"', '"再换一个"'];
    case 'KEnum': {
      const opts = ENUMS[f.enum] || [];
      const cur = (baseDecl.match(new RegExp(`${f.name}:\\s*(\\w+)`)) || [])[1];
      const pool = opts.filter((o) => o !== cur);
      if (pool.length >= 2) return [pool[0], pool[1]];
      if (pool.length === 1) return [pool[0], cur];
      return null;
    }
    case 'KColor':
      return ['Named("primary")', 'Named("danger")'];
    case 'KLen':
      return ['Px(200)', 'Px(80)'];
    case 'KInt':
      return twoInts(f);
    default:
      return null;
  }
}

function withField(block, name, val) {
  const lines = block.split('\n');
  const i = lines.findIndex((s) => s.includes('id: "k"'));
  let line = lines[i];
  const re = new RegExp(`(${name}:\\s*)("[^"]*"|[A-Za-z_][\\w]*(\\([^)]*\\))?|-?\\d+)`);
  if (re.test(line)) line = line.replace(re, `$1${val}`);
  else line = line.replace(/\s*\}$/, `, ${name}: ${val} }`);
  lines[i] = line;
  return lines.join('\n');
}

function render(src) {
  const r = api.lumen_render(src);
  return typeof r === 'string' ? JSON.parse(r) : r;
}
const good = (o) => (o.rejected || 0) === 0 && (o.deferred || 0) === 0 && (o.boxes || []).length > 0;
const sig = (o) => JSON.stringify(o.boxes || []);
function diffBoxes(a, b) {
  const A = a.boxes || [], B = b.boxes || [];
  const n = Math.max(A.length, B.length);
  for (let i = 0; i < n; i++) {
    const x = A[i], y = B[i];
    if (!x || !y) return { id: (x || y).id, keys: ['*count*'] };
    if (JSON.stringify(x) !== JSON.stringify(y)) {
      const keys = Object.keys({ ...x, ...y }).filter((k) => JSON.stringify(x[k]) !== JSON.stringify(y[k]));
      return { id: x.id, keys };
    }
  }
  return null;
}

const verbose = process.argv.includes('-v');
const only = process.argv.slice(2).filter((s) => !s.startsWith('-'));

const bad = [];
for (const kind of Object.keys(BASE)) {
  const o = render(`${ROOTDECL}\n${BASE[kind]}`);
  if (!good(o) || !(o.boxes || []).some((b) => b.id === 'k')) bad.push([kind, JSON.stringify(o.diags || o).slice(0, 220)]);
  else if (verbose) console.log(`base ${kind}: boxes=${o.boxes.length}`);
}
if (bad.length) {
  console.log('!! base 不合法：');
  for (const [k, m] of bad) console.log(' ', k, m);
}

const rows = [];
for (const comp of schema.components) {
  const kind = comp.name;
  if (!BASE[kind]) { rows.push({ kind, field: '-', status: 'NO_BASE' }); continue; }
  if (only.length && !only.includes(kind)) continue;
  const baseDecl = BASE[kind];
  const baseOut = render(`${ROOTDECL}\n${baseDecl}`);
  if (!good(baseOut)) { rows.push({ kind, field: '-', status: 'BASE_BAD' }); continue; }

  for (const f of comp.fields) {
    const key = `${kind}.${f.name}`;
    if (f.kind === 'KBind' || INTERACTION_ONLY.has(key)) {
      rows.push({ kind, field: f.name, status: 'SKIP', note: f.kind === 'KBind' ? 'bind' : 'interaction' });
      continue;
    }
    const vals = twoValues(f, baseDecl);
    if (!vals) { rows.push({ kind, field: f.name, status: 'SKIP', note: 'no-variant' }); continue; }
    const [v1, v2] = vals;
    const o1 = render(`${ROOTDECL}\n${withField(baseDecl, f.name, v1)}`);
    const o2 = render(`${ROOTDECL}\n${withField(baseDecl, f.name, v2)}`);
    if ((o1.rejected || 0) > 0 || (o2.rejected || 0) > 0) {
      rows.push({ kind, field: f.name, status: 'REJECT', val: `${v1}/${v2}` });
      continue;
    }
    if (sig(o1) !== sig(o2)) {
      const d = diffBoxes(o1, o2);
      rows.push({ kind, field: f.name, status: 'VISION', val: `${v1}/${v2}`, at: d && d.id, keys: d && d.keys });
    } else if (sig(o1) !== sig(baseOut)) {
      const d = diffBoxes(baseOut, o1);
      rows.push({ kind, field: f.name, status: 'VISION_BASE', val: `${v1}/${v2}`, at: d && d.id, keys: d && d.keys });
    } else {
      rows.push({ kind, field: f.name, status: 'BLIND', val: `${v1}/${v2}` });
    }
  }
}

const cnt = {};
for (const r of rows) cnt[r.status] = (cnt[r.status] || 0) + 1;
console.log('\n== 汇总 ==');
for (const [s, n] of Object.entries(cnt).sort()) console.log(`${s}: ${n}`);

console.log('\n== BLIND（两个显式值 + 不写，三者盒表逐字节相同）==');
for (const r of rows.filter((r) => r.status === 'BLIND')) console.log(`${r.kind}.${r.field}  (${r.val})`);

console.log('\n== VISION_BASE（只有跟不写比才不同）==');
for (const r of rows.filter((r) => r.status === 'VISION_BASE'))
  console.log(`${r.kind}.${r.field} → ${r.at} [${r.keys.join(',')}] (${r.val})`);

console.log('\n== VISION（两个值互不相同）==');
for (const r of rows.filter((r) => r.status === 'VISION'))
  console.log(`${r.kind}.${r.field} → ${r.at} [${r.keys.join(',')}]`);

if (cnt.REJECT) {
  console.log('\n== REJECT ==');
  for (const r of rows.filter((r) => r.status === 'REJECT')) console.log(`${r.kind}.${r.field} (${r.val})`);
}

fs.writeFileSync(path.join(here, 'audit_m2z.json'), JSON.stringify({ version: api.lumen_version(), rows }, null, 1));
console.log('\nwrote .csiv/audit_m2z.json');
