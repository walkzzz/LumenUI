// M1-A/B 门禁：验证 `cmd/api` 的 js 导出是真调用面，而不是「跑一遍就完」。
// 必须成立：
//   1. 版本协商：lumen_version() 与 schema/api-contract.json 一致（不一致即拒用）；
//   2. lumen_corpus() 给出 8 屏原文；
//   3. lumen_render(src) 一次拿齐 boxes+diags，且与 lumen_layout/lumen_check 两条老路径等价；
//   4. 8 屏盒表与 native 落盘 layout_*.json 逐字段一致（不是「看着差不多」）；
//   5. 坏源码必须被闸门拒（E1c/E0），逐行口径须等于 P8 的 62/63；\n//   6. 命中测试：最深盒中心必命中同深度、path 一致；点空白必 hit=false；\n//   7. 事件执行：hide 改状态并重排、未知动词不执行、语料里的裸动作名不被瞎解释。
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import vm from 'node:vm';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..');
const apiPath = join(root, 'probe', 'lumen-moon', '_build', 'js', 'release', 'build', 'cmd', 'api', 'api.js');
const renderDir = join(root, 'assets', 'render');
const contract = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8'));

// 产物是 iife（format=iife，导出挂 globalThis），所以在 node 里按普通脚本执行——
// 与浏览器 <script> 的加载方式一致，不额外引入 bundler。
vm.runInThisContext(readFileSync(apiPath, 'utf8'), { filename: apiPath });
const { lumen_corpus, lumen_layout, lumen_check, lumen_render, lumen_version, lumen_hittest, lumen_dispatch } = globalThis;
const need = { lumen_corpus, lumen_layout, lumen_check, lumen_render, lumen_version, lumen_hittest, lumen_dispatch };
const missing = Object.entries(need).filter(([, v]) => typeof v !== 'function').map(([k]) => k);
if (missing.length) {
  console.log(`FAIL 缺导出函数：${missing.join(', ')}（检查 moon.pkg 的 exports 或 format）`);
  process.exit(3);
}

let fail = 0;
const ok = (m) => console.log('PASS ' + m);
const bad = (m) => { fail++; console.log('FAIL ' + m); };

// 1) 版本协商
const v = lumen_version();
if (v !== contract.apiVersion) {
  bad(`版本不一致：产物 ${v} vs 契约 ${contract.apiVersion}（拒绝使用，改写契约或重编产物）`);
} else {
  ok(`版本协商通过（${v}）`);
}

// 2) 语料
const corpus = JSON.parse(lumen_corpus());
corpus.length === 9 ? ok(`corpus 9 屏`) : bad(`corpus 期望 9 屏，实得 ${corpus.length}`);

// 3) 单次调用与两条老路径等价
{
  const src = corpus[0].source;
  const one = JSON.parse(lumen_render(src));
  const boxes = JSON.parse(lumen_layout(src));
  const chk = JSON.parse(lumen_check(src));
  const shapeOk = one.version === v &&
    one.mounted === chk.mounted && one.rejected === chk.rejected && one.deferred === chk.deferred &&
    JSON.stringify(one.boxes) === JSON.stringify(boxes) &&
    JSON.stringify(one.diags) === JSON.stringify(chk.diags);
  shapeOk ? ok(`lumen_render 一次调用 == layout+check（${one.boxes.length} 盒 / ${one.diags.length} 诊断）`)
          : bad(`lumen_render 与分流调用不等价：${JSON.stringify(one).slice(0, 160)}`);
}

// 4) 逐屏与 native 落盘结果对齐（走 lumen_render，不再走旧路径）
const nativeFiles = readdirSync(renderDir).filter((f) => /^layout_\d+_.*\.json$/.test(f)).sort();
let boxesTotal = 0;
for (const f of nativeFiles) {
  const native = JSON.parse(readFileSync(join(renderDir, f), 'utf8'));
  const hit = corpus.find((c) => c.name === native.screen || f.includes(c.name));
  if (!hit) { bad(`${f}: 语料里找不到对应屏`); continue; }
  const got = JSON.parse(lumen_render(hit.source)).boxes;
  boxesTotal += got.length;
  const same = got.length === native.boxes.length && got.every((b, i) => {
    const n = native.boxes[i];
    return b.id === n.id && b.kind === n.kind && b.x === n.x && b.y === n.y &&
           b.w === n.w && b.h === n.h && b.depth === n.depth && b.label === n.label && b.sel === n.sel;
  });
  same ? ok(`${native.screen}: ${got.length} 盒与 native 逐字段一致`)
       : bad(`${native.screen}: js 与 native 不一致（js ${got.length} 盒 / native ${native.boxes.length} 盒）`);
}
console.log(`TOTAL 屏=${nativeFiles.length} 盒=${boxesTotal}`);

// 5) 坏源码必须被拦住
const unknownType = JSON.parse(lumen_render('Frobnicate { id: "x", parent_id: "root" }'));
unknownType.rejected > 0 && unknownType.diags.some((d) => d.code === 'E1c') && unknownType.boxes.length === 0
  ? ok('未知组件被拒（E1c，0 盒）')
  : bad(`未知组件没有被拒：${JSON.stringify(unknownType).slice(0, 160)}`);

const unterminated = JSON.parse(lumen_check('Text { id: "x", parent_id: "root"'));
unterminated.rejected > 0 && unterminated.diags.some((d) => d.code === 'E0')
  ? ok('括号不闭合被拒（E0）')
  : bad(`不闭合源码没有被拒：${JSON.stringify(unterminated)}`);

const good1 = JSON.parse(lumen_check(corpus[0].source));
good1.rejected === 0 ? ok(`好源码零拒绝（mounted=${good1.mounted}）`)
                     : bad(`好源码被误拒（rejected=${good1.rejected}）`);

// 6) 逐行闸门统计必须对上 P8（62/63）
let lines = 0, passed = 0;
for (const c of corpus) {
  for (const line of c.source.split('\n')) {
    if (!line) continue;
    lines++;
    if (JSON.parse(lumen_check(line)).rejected === 0) passed++;
  }
}
(lines === 78 && passed === 77)
  ? ok(`逐行闸门 77/78（行数 ${lines}）与 P8 一致`)
  : bad(`逐行闸门期望 77/78 共 78 行，实得 ${passed}/${lines}`);


// 7) 命中测试：点得动才算真 UI
{
  let bad7 = 0;
  for (const c of corpus) {
    const boxes = JSON.parse(lumen_render(c.source)).boxes;
    if (!boxes.length) continue;
    const maxDepth = Math.max(...boxes.map((b) => b.depth));
    const deepest = boxes.filter((b) => b.depth === maxDepth);
    for (const d of deepest) {
      const cx = Math.floor(d.x + d.w / 2);
      const cy = Math.floor(d.y + d.h / 2);
      const h = JSON.parse(lumen_hittest(c.source, cx, cy));
      const pathOk = Array.isArray(h.path) && h.path.length === h.depth + 1 && h.path[h.path.length - 1] === h.id;
      if (!h.hit || h.depth !== maxDepth || !pathOk) {
        bad7++;
        console.log(`FAIL ${c.name} 最深盒 ${d.id} 中心(${cx},${cy}) 命中 ${JSON.stringify(h)}`);
      }
    }
  }
  bad7 === 0 ? ok('命中测试：每屏最深盒中心均命中同深度且 path 自洽')
             : bad(`命中测试 ${bad7} 处不符`);

  const empty = JSON.parse(lumen_hittest(corpus[0].source, -5, -5));
  const far = JSON.parse(lumen_hittest(corpus[0].source, 9999, 9999));
  (!empty.hit && !far.hit && empty.depth === -1 && empty.path.length === 0)
    ? ok('点空白与屏外均为 hit=false（不返回最近的盒）')
    : bad(`空白点击没有被如实拒绝：${JSON.stringify(empty)} / ${JSON.stringify(far)}`);
}
// 8) 事件执行器：点下去要真改状态、真重排
{
  const dialog = corpus.find((c) => c.name === '05_dialog');
  const before = JSON.parse(lumen_render(dialog.source)).boxes;
  const okBtn = before.find((b) => b.id === 'ok');
  const cx = Math.floor(okBtn.x + okBtn.w / 2);
  const cy = Math.floor(okBtn.y + okBtn.h / 2);
  const d1 = JSON.parse(lumen_dispatch(dialog.source, '', cx, cy));
  const dropped = d1.boxes.every((b) => b.id !== 'confirm' && b.id !== 'ok');
  (d1.hit && d1.handler === 'ok' && d1.handled === true && d1.state === 'hidden=confirm' && dropped)
    ? ok(`dispatch 隐藏对话框：handler=${d1.handler} state=${d1.state}，盒子 ${before.length}→${d1.boxes.length}`)
    : bad(`dispatch 未按预期执行：${JSON.stringify(d1).slice(0, 220)}`);

  // 状态递回：对话框已消失，同一点不应再执行「删除」
  const d2 = JSON.parse(lumen_dispatch(dialog.source, d1.state, cx, cy));
  (d2.handled === false && d2.state === d1.state)
    ? ok('dispatch 状态递回：已隐藏的对话框不会被重复点中')
    : bad(`状态递回后仍能重复执行：${JSON.stringify(d2).slice(0, 200)}`);

  // 语料里的 on_tap 是裸动作名（do_delete / close_confirm），没有 verb:target 语法，
  // 因此必须 handled=false —— 不许瞎猜语义，这是 M1-D 的边界。
  let bare = 0;
  for (const c of corpus) {
    const boxes = JSON.parse(lumen_render(c.source)).boxes;
    if (!boxes.length) continue;
    const maxDepth = Math.max(...boxes.map((b) => b.depth));
    const d = boxes.find((b) => b.depth === maxDepth);
    const r = JSON.parse(lumen_dispatch(c.source, '', Math.floor(d.x + d.w / 2), Math.floor(d.y + d.h / 2)));
    if (r.handled && !/^(hide|show|toggle|select|tselect):/.test(r.action) && r.action !== 'unselect') bare++;
  }
  bare === 0
    ? ok('语料裸动作名不被解释（只有 verb:target 才执行）')
    : bad(`${bare} 处裸动作名被执行了，语义被瞎猜`);

  const miss = JSON.parse(lumen_dispatch(dialog.source, '', 5000, 5000));
  (miss.hit === false && miss.handled === false && miss.state === '')
    ? ok('dispatch 点空白：不改状态')
    : bad(`dispatch 点空白仍改了状态：${JSON.stringify(miss).slice(0, 160)}`);
}
// 9) M2-A 选中态：标签点一下要真的换面板，且盒表的 sel 跟着走
{
  const tabs = corpus.find((c) => c.name === '09_tabs');
  const before = JSON.parse(lumen_render(tabs.source)).boxes;
  const tb = before.find((b) => b.id === 'tab_b');
  const cx = Math.floor(tb.x + tb.w / 2);
  const cy = Math.floor(tb.y + tb.h / 2);
  // 宿主带初始状态进来：a 面板亮着、a 标签选中
  const init = 'hidden=panel_b,panel_c;selected=tab_a';
  const seen = JSON.parse(lumen_render(tabs.source));
  const seeded = JSON.parse(lumen_dispatch(tabs.source, init, -1, -1));
  const seededSel = seeded.boxes.filter((b) => b.sel).map((b) => b.id);
  (seededSel.length === 1 && seededSel[0] === 'tab_a')
    ? ok(`选中态随状态进来：sel=${seededSel.join(',')}`)
    : bad(`初始选中态没标上：${JSON.stringify(seededSel)}`);

  const d = JSON.parse(lumen_dispatch(tabs.source, init, cx, cy));
  const ids = d.boxes.map((b) => b.id);
  const selNow = d.boxes.filter((b) => b.sel).map((b) => b.id);
  const panelSwapped = !ids.includes('panel_a') && ids.includes('panel_b') && !ids.includes('panel_c') && !ids.includes('pa_a');
  (d.handler === 'tab_b' && d.handled === true && d.state.includes('selected=tab_b') && panelSwapped)
    ? ok(`点标签换面板：handler=${d.handler} state=${d.state}，盒 ${before.length}→${d.boxes.length}`)
    : bad(`点标签没换面板：${JSON.stringify(d).slice(0, 240)}`);

  (selNow.length === 1 && selNow[0] === 'tab_b')
    ? ok('选中态互斥：同父兄弟只剩一个亮')
    : bad(`选中态没互斥：${JSON.stringify(selNow)}`);

  // 点回 a 标签：面板必须整体还原（往返可逆，不然用户回不去）
  const ta = seeded.boxes.find((b) => b.id === 'tab_a');
  const back = JSON.parse(lumen_dispatch(tabs.source, d.state, Math.floor(ta.x + ta.w / 2), Math.floor(ta.y + ta.h / 2)));
  const idsBack = back.boxes.map((b) => b.id);
  (idsBack.includes('panel_a') && idsBack.includes('pa_a') && !idsBack.includes('panel_b') && !idsBack.includes('panel_c'))
    ? ok('点回原标签：面板往返可逆')
    : bad(`面板往返不可逆：${JSON.stringify(idsBack)}`);

  // 原子性：一个走不通的动作串，整串都不许执行
  const atomic = 'Column { id: "root" }\nButton { id: "b1", parent_id: "root", label: "甲", on_tap: "select:b1;frobnicate:x" }';
  const at = JSON.parse(lumen_render(atomic)).boxes.find((b) => b.id === 'b1');
  const ar = JSON.parse(lumen_dispatch(atomic, '', Math.floor(at.x + at.w / 2), Math.floor(at.y + at.h / 2)));
  (ar.handled === false && ar.state === '')
    ? ok('多动作串原子执行：一步失败就全不做')
    : bad(`多动作串执行了一半：${JSON.stringify(ar).slice(0, 200)}`);

  // 老状态串（v1，只有 hidden=）必须继续能用，不许因为升版本就废掉宿主
  const legacy = JSON.parse(lumen_dispatch(tabs.source, 'hidden=panel_b,panel_c', cx, cy));
  (legacy.handled === true && legacy.state.includes('selected=tab_b'))
    ? ok('v1 状态串仍可读（hidden= 单独出现也能继续点）')
    : bad(`v1 状态串被破坏：${JSON.stringify(legacy).slice(0, 160)}`);
  if (seen.boxes.every((b) => b.sel === false)) {
    ok('无选中时 sel 全为 false（不默认选一个）');
  } else {
    bad('空状态下出现了 sel=true');
  }
}
console.log(fail === 0 ? 'RESULT OK' : `RESULT FAIL errors=${fail}`);
process.exit(fail === 0 ? 0 : 2);







