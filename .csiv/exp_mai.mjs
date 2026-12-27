// M2-AI 起点实验：`Button.loading` 现在到底做了什么。
// 只读：跑 api.js 的 layout / hittest / dispatch，把读数写 .csiv/exp_mai.json。
// 判读要点：loading:true 的按钮此刻**照样可点、照样执行**（与 M2-J 规格卡 §106 记的口子一致）。
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import vm from 'node:vm';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..');
const apiPath = join(root, 'probe', 'lumen-moon', '_build', 'js', 'release', 'build', 'cmd', 'api', 'api.js');
vm.runInThisContext(readFileSync(apiPath, 'utf8'), { filename: apiPath });
const { lumen_render, lumen_hittest, lumen_dispatch } = globalThis;

const src = [
  'Column { id: "root", spacing: 8, padding: 12 }',
  'Button { id: "busy", parent_id: "root", label: "提交中", loading: true, on_tap: "hide:tip" }',
  'Button { id: "idle", parent_id: "root", label: "提交", on_tap: "hide:tip" }',
  'Button { id: "off", parent_id: "root", label: "禁用", enabled: false, on_tap: "hide:tip" }',
  'Text { id: "tip", parent_id: "root", text: "点过就藏" }',
].join('\n');

const g = JSON.parse(lumen_render(src));
const boxes = g.boxes;
if (!Array.isArray(boxes) || !boxes.length) {
  console.log('FAIL render', JSON.stringify(g).slice(0, 300));
  process.exit(3);
}
const S0 = g.state;
const byId = Object.fromEntries(boxes.map((b) => [b.id, b]));
const box = (id) => byId[id];

const rows = [];
const probe = (id) => {
  const b = box(id);
  const cx = Math.floor(b.x + b.w / 2);
  const cy = Math.floor(b.y + b.h / 2);
  const hit = JSON.parse(lumen_hittest(src, cx, cy));
  const d = JSON.parse(lumen_dispatch(src, S0, cx, cy));
  rows.push({
    id,
    kind: b.kind,
    en: b.en,
    boxKeys: Object.keys(b),
    hasLoadingKey: Object.keys(b).some((k) => /load|busy|ld/i.test(k)),
    hit: hit.hit,
    hitId: hit.id ?? null,
    blocked: d.blocked,
    handled: d.handled,
    handler: d.handler ?? '',
    stateAfter: d.state ?? '',
    stateChanged: (d.state ?? '') !== '',
  });
};

['busy', 'idle', 'off'].forEach(probe);

// 对照：loading 按钮与普通按钮在盒表上是否**完全一致**（当前应当只差 id/label 等声明）
const keysBusy = Object.keys(box('busy')).join(',');
const keysIdle = Object.keys(box('idle')).join(',');

const out = {
  src,
  rows,
  sameBoxShape: keysBusy === keysIdle,
  boxFieldCount: Object.keys(box('busy')).length,
  note:
    'loading:true 的按钮与普通按钮在盒表上无差别（sameBoxShape），' +
    'dispatch 返回 blocked/handled 与普通按钮一致 → 「提交中」既不拦点击也不可被绘制层看见。',
};
writeFileSync(join(root, '.csiv', 'exp_mai.json'), JSON.stringify(out, null, 1) + '\n');

console.log('盒字段数', out.boxFieldCount, '| 两按钮盒形状相同:', out.sameBoxShape);
console.log(
  ['id', 'kind', 'en', 'hit', 'blocked', 'handled', 'handler', 'stateAfter']
    .map((s) => s.padEnd(10)).join('')
);
for (const r of rows) {
  console.log(
    [r.id, r.kind, String(r.en), String(r.hit), String(r.blocked), String(r.handled),
     r.handler || '-', r.stateAfter || '-'].map((s) => String(s).padEnd(10)).join('')
  );
}
const busy = rows.find((r) => r.id === 'busy');
const off = rows.find((r) => r.id === 'off');
console.log(
  '\n结论：busy. handled=%s blocked=%s（禁用按钮 handled=%s blocked=%s）；盒表里有没有 loading 相关键：%s',
  busy.handled, busy.blocked, off.handled, off.blocked, busy.hasLoadingKey
);

