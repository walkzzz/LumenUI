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
import { execFileSync } from 'node:child_process';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..');
const apiPath = join(root, 'probe', 'lumen-moon', '_build', 'js', 'release', 'build', 'cmd', 'api', 'api.js');
const renderDir = join(root, 'assets', 'render');
const contract = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8'));

// M2-W：盒字段表只有**一个**可写来源——契约里的 `array<{...}>`。
// 此前 22f/24f/29i/30h 各自硬写「27 字段」「`frac` 收尾」，于是每加一个字段就要改四处，
// 漏改的代价是「门禁红但代码对」（E91 录入的反例又多一条）。这里统一成：
// 「每个盒的键序列 == 契约列出的名字序列」——加字段只改契约，判据自动跟随。
const ctrFields = (() => {
  const m = contract.renderShape.boxes.match(/array<\{([^}]*)\}>/);
  return m ? m[1].split(',').map((s) => s.trim()) : [];
})();
// 盒形状（键集合 + 顺序）是否与契约逐项相同；空盒表判 false（别让「零盒」蒙过去）
// 收文本也收已解析的对象（回包本来就常被先 JSON.parse 过一次）
const shapeOk = (x) => {
  let boxes;
  try { boxes = typeof x === 'string' ? JSON.parse(x).boxes : x.boxes; } catch { return false; }
  if (!Array.isArray(boxes) || !boxes.length || !ctrFields.length) return false;
  return boxes.every((b) => {
    const k = Object.keys(b);
    return k.length === ctrFields.length && k.every((e, i) => e === ctrFields[i]);
  });
};
// E86 的**账本**：盒字段数只在这里写一次。加一个字段 = 改这一个数 + 改契约，
// 不再散落到 33a/35i/39j/40d 四处（漏一处就是「门禁红但代码对」，E91 录入的那类反例）。
// 34 → 37（M2-AR：`bar` / `barY` / `barH`，滚动条）→ 38（M2-BE：`fo`，焦点位）。
const BOX_FIELD_COUNT = 41;
// 字段相对顺序（只问「A 在 B 前面」，不问具体下标）
const fieldBefore = (a, b) => ctrFields.indexOf(a) >= 0 && ctrFields.indexOf(a) < ctrFields.indexOf(b);
const lastField = () => ctrFields[ctrFields.length - 1];

// 产物是 iife（format=iife，导出挂 globalThis），所以在 node 里按普通脚本执行——
// 与浏览器 <script> 的加载方式一致，不额外引入 bundler。
vm.runInThisContext(readFileSync(apiPath, 'utf8'), { filename: apiPath });
const { lumen_corpus, lumen_layout, lumen_check, lumen_render, lumen_version, lumen_hittest, lumen_dispatch, lumen_input, lumen_chart, lumen_markdown, lumen_mermaid, lumen_semantics, lumen_key } = globalThis;
const need = { lumen_corpus, lumen_layout, lumen_check, lumen_render, lumen_version, lumen_hittest, lumen_dispatch, lumen_input, lumen_chart, lumen_semantics, lumen_key };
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
corpus.length === 12 ? ok(`corpus 12 屏`) : bad(`corpus 期望 12 屏，实得 ${corpus.length}`);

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
let nativeBoxes = 0;  // M2-X：来自 layout_*.json 的独立总数，给下面各段当基准
for (const f of nativeFiles) {
  const native = JSON.parse(readFileSync(join(renderDir, f), 'utf8'));
  const hit = corpus.find((c) => c.name === native.screen || f.includes(c.name));
  if (!hit) { bad(`${f}: 语料里找不到对应屏`); continue; }
  const got = JSON.parse(lumen_render(hit.source)).boxes;
  boxesTotal += got.length;
  nativeBoxes += native.boxes.length;
  const same = got.length === native.boxes.length && got.every((b, i) => {
    const n = native.boxes[i];
    return b.id === n.id && b.kind === n.kind && b.x === n.x && b.y === n.y &&
           b.w === n.w && b.h === n.h && b.depth === n.depth && b.label === n.label && b.sel === n.sel &&
           b.vis === n.vis && b.clip === n.clip && b.ph === n.ph;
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
//    M2-J 修 04_settings 之前这里是 100/101——那个「1 拒」不是设计，是 04_settings 的
//    `Text{... padding: 16}` 每天被 E1a 掉一行，被当成了「预期内的 1 条拒绝」写进基线（D33）。
//    修完语料后必须 107/107：任何一行被拒都要让本段红（M2-AI 新增 12_loading 的 5 行）。
let lines = 0, passed = 0;
for (const c of corpus) {
  for (const line of c.source.split('\n')) {
    if (!line) continue;
    lines++;
    if (JSON.parse(lumen_check(line)).rejected === 0) passed++;
  }
}
(lines === 107 && passed === 107)
  ? ok(`逐行闸门 ${passed}/${lines}（全过，与 P8 一致）`)
  : bad(`逐行闸门期望 107/107，实得 ${passed}/${lines}（有行被拒→去看 diags）`);


// 7) 命中测试：点得动才算真 UI
{
  let bad7 = 0;
  for (const c of corpus) {
    const boxes = JSON.parse(lumen_render(c.source)).boxes.filter((b) => b.vis !== false);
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
    const boxes = JSON.parse(lumen_render(c.source)).boxes.filter((b) => b.vis !== false);
    if (!boxes.length) continue;
    const maxDepth = Math.max(...boxes.map((b) => b.depth));
    const d = boxes.find((b) => b.depth === maxDepth);
    const r = JSON.parse(lumen_dispatch(c.source, '', Math.floor(d.x + d.w / 2), Math.floor(d.y + d.h / 2)));
    if (r.handled && !/^(hide|show|toggle|select|tselect|scrollto|scrollby):/.test(r.action) && r.action !== 'unselect') bare++;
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
  // M2-G 起，这个语料自己声明了初态（visible:false / selected:true），render 就带回来了；
  // 这里仍用显式 init 走一遍，验证「宿主自己带状态」这条路没坏。
  const init = 'hidden=panel_b,panel_c;selected=tab_a';
  const seen = JSON.parse(lumen_render(tabs.source));
  const seenSel = seen.boxes.filter((b) => b.sel).map((b) => b.id);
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
  // M2-G：库自己带初态——render 就该点亮声明了 selected:true 的那个；
  // 但「没声明就不许默认选一个」这条仍必须成立（反向断言，防止全亮）。
  const plain = 'Column { id: "root" }\nButton { id: "x", parent_id: "root", label: "甲" }\nButton { id: "y", parent_id: "root", label: "乙" }';
  const plainSel = JSON.parse(lumen_render(plain)).boxes.filter((b) => b.sel).map((b) => b.id);
  (seenSel.length === 1 && seenSel[0] === 'tab_a' && plainSel.length === 0)
    ? ok(`初态选中只来自声明：09_tabs sel=${seenSel.join(',')}，无声明时 sel 为空`)
    : bad(`初态选中不对：${JSON.stringify([seenSel, plainSel])}`);
}
// 10) M2-B 滚动：钳位 / 裁剪 / 命中 / 往返，全部走真导出函数
{
  const feed = corpus.find((c) => c.name === '10_feed');
  const base = JSON.parse(lumen_render(feed.source)).boxes;
  const by = (id) => base.find((b) => b.id === id);

  // 10a 首屏就有盒在视口外：f6 在盒表里、但 vis=false，且 clip 指向 feed
  const f6 = by('f6');
  (f6 && f6.vis === false && f6.clip === 'feed' && by('f1').vis === true && by('f1').clip === 'feed')
    ? ok(`裁剪口径：f6 在盒表里但 vis=false（clip=feed），f1 可见`)
    : bad(`视口外盒被误判：${JSON.stringify(f6)}`);

  // 10b 越界钳位：递 9999 出去，回包必须是 68（内容底 300 − 视口底 232）
  const clamped = JSON.parse(lumen_dispatch(feed.source, 'scroll=feed:9999', -1, -1));
  (clamped.state === 'scroll=feed:68')
    ? ok(`越界钳位：9999 → ${clamped.state}`)
    : bad(`越界没钳住：${JSON.stringify(clamped.state)}`);

  // 10c 滚到底后 f1 被推出上方，f6 进来；点 f6 的新位置必须命中 f6
  const bottom = JSON.parse(lumen_dispatch(feed.source, 'scroll=feed:68', -1, -1)).boxes;
  const f1b = bottom.find((b) => b.id === 'f1');
  const f6b = bottom.find((b) => b.id === 'f6');
  (f1b.vis === false && f6b.vis === true && f1b.y === -56 && f6b.y === 184)
    ? ok(`平移口径：滚到底后 f1.y=${f1b.y}（不可见）、f6.y=${f6b.y}（可见）`)
    : bad(`平移不对：f1 ${JSON.stringify(f1b)} f6 ${JSON.stringify(f6b)}`);

  // 10d 命中跟着平移走：原点 (24,185) 在滚动前是 f4，滚动后是 f6
  const h0 = JSON.parse(lumen_hittest(feed.source, 24, 185));
  const hx = JSON.parse(lumen_dispatch(feed.source, 'scroll=feed:68', 24, 185));
  (h0.id === 'f4' && hx.id === 'f6' && hx.handled === false)
    ? ok(`命随滚动变：同一点未滚=${h0.id}，滚到底=${hx.id}`)
    : bad(`滚动没影响命中：${JSON.stringify(h0.id)} / ${JSON.stringify(hx.id)}`);

  // 10e 屏外行不参与命中：滚到底后 f1 已 vis=false，它原本所在的坐标不该再回到 f1
  const ghost = JSON.parse(lumen_dispatch(feed.source, 'scroll=feed:68', 24, 20));
  const ghost2 = JSON.parse(lumen_hittest(feed.source, 24, 20));
  (ghost.hit === true && ghost.id !== 'f1' && ghost2.id === 'f1')
    ? ok(`裁掉的行走人不参与命中：同一点未滚=${ghost2.id}，滚到底=${ghost.id}（不是 f1）`)
    : bad(`滚走的行还能点中：${JSON.stringify(ghost).slice(0, 160)} / ${JSON.stringify(ghost2.id)}`);

  // 10f 往返可逆：滚到底后点「回顶」按钮，盒表必须逐字段回到初始
  const topBtn = bottom.find((b) => b.id === 'to_top');
  const back = JSON.parse(lumen_dispatch(feed.source, clamped.state, Math.floor(topBtn.x + topBtn.w / 2), Math.floor(topBtn.y + topBtn.h / 2)));
  const backSame = JSON.stringify(back.boxes) === JSON.stringify(base);
  (back.boxes.find((b) => b.id === 'to_top') && back.action === 'scrollto:feed=0' && back.handled === true && back.state === '' && backSame)
    ? ok(`往返可逆：点「回顶」→ state 空串，${back.boxes.length} 盒与初始逐字段一致`)
    : bad(`往返不可逆：state=${JSON.stringify(back.state)} boxes=${JSON.stringify(back.boxes.map((b) => [b.id, b.y, b.vis])).slice(0, 200)}`);

  // 10g 目标必须是 ScrollView：scrollto 指到按钮上，整步失败、状态原样
  const badTarget = 'Column { id: "root" }\nScrollView { id: "sv", parent_id: "root", height: 100 }\nButton { id: "b1", parent_id: "root", label: "甲", on_tap: "scrollto:b1=10" }';
  const bt = JSON.parse(lumen_render(badTarget)).boxes.find((b) => b.id === 'b1');
  const btr = JSON.parse(lumen_dispatch(badTarget, '', Math.floor(bt.x + bt.w / 2), Math.floor(bt.y + bt.h / 2)));
  (btr.hit === true && btr.handled === false && btr.state === '')
    ? ok('目标不是 ScrollView：scrollto 不执行（handled=false，状态原样）')
    : bad(`非法目标被执行了：${JSON.stringify(btr).slice(0, 200)}`);

  // 10h 半行不许压住兄弟：滚动容器内容高于视口时，超出视口的那一截不能参与命中
  const overlap = 'Column { id: "root" }\nScrollView { id: "feed", parent_id: "root", height: 100 }\nListTile { id: "a", parent_id: "feed", title: "甲" }\nListTile { id: "b", parent_id: "feed", title: "乙" }\nListTile { id: "c", parent_id: "feed", title: "丙" }\nListTile { id: "d", parent_id: "feed", title: "丁" }\nListTile { id: "e", parent_id: "feed", title: "戊" }\nButton { id: "go", parent_id: "root", label: "下", on_tap: "scrollby:feed=10" }';
  const ovBoxes = JSON.parse(lumen_render(overlap)).boxes;
  const goB = ovBoxes.find((b) => b.id === 'go');
  const px = Math.floor(goB.x + goB.w / 2);
  const py = Math.floor(goB.y + goB.h / 2);
  const noScrollHit = JSON.parse(lumen_hittest(overlap, px, py));
  const acc = JSON.parse(lumen_dispatch(overlap, 'scroll=feed:20', px, py));
  (noScrollHit.id === 'go' && acc.id === 'go' && acc.handled === true && acc.state === 'scroll=feed:30')
    ? ok(`半行不压兄弟：容器外的 (${px},${py}) 两次都命中 go，scrollby 累加 20→30`)
    : bad(`半行压住了兄弟盒：${JSON.stringify(noScrollHit.id)} / ${JSON.stringify(acc).slice(0, 180)}`);
}
// 11) M2-C 受控输入：值进状态 / 不回显不重排 / 回显才重排 / 码点截断 / 失败面
{
  const form = corpus.find((c) => c.name === '11_form');
  const base = JSON.parse(lumen_render(form.source)).boxes;
  const by = (id) => base.find((b) => b.id === id);

  // 11a 声明里的初始 value 直接参与渲染；没有值的显示占位符并标 ph
  (by('mail').label === 'a@lumen.dev' && by('mail').ph === false &&
   by('bio').label === '一句话简介（最多 10 字）' && by('bio').ph === true)
    ? ok(`初始值与占位符：mail="${by('mail').label}"（ph=false）、bio 显示占位符（ph=true）`)
    : bad(`初始值/占位符不对：${JSON.stringify([by('mail'), by('bio')]).slice(0, 240)}`);

  // 11b 输入生效：值进 state、进 label，几何一格不动
  const typed = JSON.parse(lumen_input(form.source, '', 'bio', '写代码的人'));
  const bioAfter = typed.boxes.find((b) => b.id === 'bio');
  const geomSame = ['root', 'mail', 'bio', 'phone'].every((id) => {
    const a = by(id), b = typed.boxes.find((x) => x.id === id);
    return a.x === b.x && a.y === b.y && a.w === b.w && a.h === b.h;
  });
  (typed.handled === true && typed.state === 'value=bio:写代码的人' &&
   bioAfter.label === '写代码的人' && bioAfter.ph === false && geomSame)
    ? ok(`输入生效：state=${typed.state}，label 换成值，几何未变`)
    : bad(`输入没按预期生效：${JSON.stringify(typed).slice(0, 240)}`);

  // 11c 回显：echo 绑的是 mail，改 mail 只有 echo 变宽（Row 里的 Text 才按字数收窄）
  const echoBefore = by('echo');
  const echoed = JSON.parse(lumen_input(form.source, '', 'mail', 'someone@example.com'));
  const echoAfter = echoed.boxes.find((b) => b.id === 'echo');
  const othersSame = echoed.boxes
    .filter((b) => b.id !== 'echo' && b.id !== 'row_echo')
    .every((b) => {
      const a = by(b.id);
      return a.x === b.x && a.y === b.y && a.w === b.w && a.h === b.h;
    });
  (echoAfter.label === 'someone@example.com' && echoAfter.w > echoBefore.w &&
   echoAfter.h === echoBefore.h && othersSame)
    ? ok(`回显重排：echo ${echoBefore.w}→${echoAfter.w}px（高不变 ${echoAfter.h}），其余盒不动`)
    : bad(`回显没重排或重排过头：${JSON.stringify([echoBefore, echoAfter]).slice(0, 240)}`);

  // 11d 上限按码点：12 个 emoji（24 码元）截到 10 个
  const many = '👍'.repeat(12);
  const cut = JSON.parse(lumen_input(form.source, '', 'bio', many));
  const wantTen = '👍'.repeat(10);
  (cut.handled === true && cut.state === 'value=bio:' + wantTen && [...wantTen].length === 10)
    ? ok(`上限按码点：12 个 emoji → 10 个（码元 ${wantTen.length * 2}，不是截到 5 个）`)
    : bad(`emoji 截断按码元做了：state=${JSON.stringify(cut.state)}`);

  // 11h 扩展字素簇（M2-BB）：11 个家庭 emoji（每簇 7 码点）截到 10 个簇；
  //     11 个 e+U+0301（每簇 2 码点）截到 10 个簇——按码点会切成半簇。
  const fam = '\u{1F468}\u200D\u{1F469}\u200D\u{1F467}\u200D\u{1F466}';
  const combChar = 'e\u0301';
  const famCut = JSON.parse(lumen_input(form.source, '', 'bio', fam.repeat(11)));
  const combCut = JSON.parse(lumen_input(form.source, '', 'bio', combChar.repeat(11)));
  (famCut.handled === true && famCut.state === 'value=bio:' + fam.repeat(10) &&
   combCut.handled === true && combCut.state === 'value=bio:' + combChar.repeat(10))
    ? ok('上限按扩展字素簇：11 个家庭 emoji → 10 个（每簇 7 码点）；11 个 e+◌́ → 10 个')
    : bad(`字素簇截断不对：fam=${JSON.stringify(famCut.state).slice(0, 120)} comb=${JSON.stringify(combCut.state).slice(0, 120)}`);

  // 11e 失败面：目标不是 TextField / 不存在 → handled=false 且 state 逐字节不变
  const seeded = 'value=bio:已有值';
  const notField = JSON.parse(lumen_input(form.source, seeded, 'root', 'zzz'));
  const missing = JSON.parse(lumen_input(form.source, seeded, 'nope', 'zzz'));
  (notField.handled === false && notField.state === seeded &&
   missing.handled === false && missing.state === seeded)
    ? ok('失败面：非 TextField 与不存在的 id 都不动状态（state 逐字节相同）')
    : bad(`失败面被破坏：${JSON.stringify([notField.state, missing.state])}`);

  // 11f on_change 失败 → 整次输入回滚（字不能进去）
  const hook = 'Column { id: "root" }\nTextField { id: "code", parent_id: "root", placeholder: "验证码", on_change: "scrollto:root=1" }';
  const hr = JSON.parse(lumen_input(hook, '', 'code', '1234'));
  (hr.handled === false && hr.state === '')
    ? ok('on_change 失败：整次输入回滚（handled=false、state 空串）')
    : bad(`钩子失败后值仍写进去了：${JSON.stringify(hr).slice(0, 200)}`);

  // 11g 转义穿状态：值里带分隔符与中文，往返后一字不差
  // 长度上限 10：故意取「刚好 10 个字」的值，五个分隔符全带上（先截断再转义，见契约 inputRules）
  const tricky = 'a~;b,c:d=e';
  const tr = JSON.parse(lumen_input(form.source, '', 'bio', tricky));
  const reparse = JSON.parse(lumen_dispatch(form.source, tr.state, -1, -1));
  const backLabel = reparse.boxes.find((b) => b.id === 'bio').label;
  (tr.state.includes('~1') && tr.state.includes('~2') && tr.state.includes('~3') &&
   tr.state.includes('~4') && tr.state.includes('~0') && backLabel === tricky)
    ? ok(`值内转义：state=${tr.state}，回读 label 一字不差`)
    : bad(`转义穿不过状态串：${JSON.stringify(tr.state)} / ${JSON.stringify(backLabel)}`);

  // 11h 值随 dispatch 保留：点一下别处，已输入的值不许丢
  const noteBtn = 'Column { id: "root" }\nTextField { id: "t", parent_id: "root", placeholder: "甲" }\nButton { id: "go", parent_id: "root", label: "走" }';
  const t0 = JSON.parse(lumen_input(noteBtn, '', 't', '留着'));
  const gb = t0.boxes.find((b) => b.id === 'go');
  const after = JSON.parse(lumen_dispatch(noteBtn, t0.state, Math.floor(gb.x + gb.w / 2), Math.floor(gb.y + gb.h / 2)));
  (t0.state === 'value=t:留着' && after.state === 'value=t:留着' &&
   after.boxes.find((b) => b.id === 't').label === '留着')
    ? ok('值随状态保留：点按钮后 state 与 label 都还在')
    : bad(`值在 dispatch 里丢了：${JSON.stringify([t0.state, after.state])}`);
}

// 12) M2-D 首屏真输入：01_login 的两个框必须是 TextField，且输入在首屏就看得见
{
  const login = corpus.find((c) => c.name === '01_login');
  const base = JSON.parse(lumen_render(login.source)).boxes;
  const by = (id) => base.find((b) => b.id === id);

  // 12a 首屏不再假装：两个框 kind 是 TextField、初始显示占位符、回显是空串
  (by('phone').kind === 'TextField' && by('pwd').kind === 'TextField' &&
   by('phone').ph === true && by('pwd').ph === true &&
   by('echo_phone').label === '')
    ? ok(`首屏真输入框：phone/pwd 是 TextField（占位符 ${JSON.stringify(by('phone').label)}），回显为空`)
    : bad(`首屏仍是假输入框：${JSON.stringify([by('phone'), by('pwd'), by('echo_phone')]).slice(0, 260)}`);

  // 12b 输入在首屏可见：值进 state、进框、进回显，其余盒几何一格不动
  const typed = JSON.parse(lumen_input(login.source, '', 'phone', '13800138000'));
  const geomSame = ['root', 'logo', 'title', 'phone', 'pwd', 'submit', 'hint'].every((id) => {
    const a = by(id), b = typed.boxes.find((x) => x.id === id);
    return a.x === b.x && a.y === b.y && a.w === b.w && a.h === b.h;
  });
  const echoAfter = typed.boxes.find((b) => b.id === 'echo_phone');
  (typed.state === 'value=phone:13800138000' &&
   typed.boxes.find((b) => b.id === 'phone').label === '13800138000' &&
   echoAfter.label === '13800138000' && echoAfter.w > by('echo_phone').w && geomSame)
    ? ok(`首屏输入可见：回显 ${by('echo_phone').w}→${echoAfter.w}px，其余 7 盒几何未变`)
    : bad(`首屏输入没生效或震动了布局：${JSON.stringify([typed.state, echoAfter]).slice(0, 260)}`);

  // 12c 首屏按钮可执行：点「登录」→ hidden=hint、10 盒变 9 盒、再点一次仍是 9
  const sb = by('submit');
  const r1 = JSON.parse(lumen_dispatch(login.source, '', Math.floor(sb.x + sb.w / 2), Math.floor(sb.y + sb.h / 2)));
  const r2 = JSON.parse(lumen_dispatch(login.source, 'hidden=hint', Math.floor(sb.x + sb.w / 2), Math.floor(sb.y + sb.h / 2)));
  (r1.handled === true && r1.state === 'hidden=hint' && r1.boxes.length === 9 &&
   r2.state === 'hidden=hint' && r2.boxes.length === 9)
    ? ok('首屏登录按钮：handled=true、10→9 盒、重复点仍是 9（幂等）')
    : bad(`首屏按钮不对劲：${JSON.stringify([r1.handled, r1.state, r1.boxes.length, r2.boxes.length])}`);
}

// 13) M2-E 密码掩码：secure 只改显示文本（按码点掩成 •），不改状态、不改几何
{
  const login = corpus.find((c) => c.name === '01_login');
  const base = JSON.parse(lumen_render(login.source)).boxes;
  const by = (arr, id) => arr.find((b) => b.id === id);

  // 13a 首屏 pwd 是 secure 且空值仍是占位符（空密码不该显示成一串点）
  const pb = by(base, 'pwd');
  (pb.sec === true && pb.ph === true && pb.label === '密码（至少 8 位）' &&
   by(base, 'phone').sec === false)
    ? ok(`首屏 pwd 已标记 secure，空值仍显示占位符 ${JSON.stringify(pb.label)}`)
    : bad(`首屏 pwd 的 secure/占位符不对：${JSON.stringify([pb.sec, pb.ph, pb.label])}`);

  // 13b 输入 8 位 → label 8 个点、state 明文、ph=false；几何一格不动
  const t = JSON.parse(lumen_input(login.source, '', 'pwd', '12345678'));
  const tp = by(t.boxes, 'pwd');
  const geomSame = ['root', 'logo', 'title', 'phone', 'pwd', 'submit', 'hint'].every((id) => {
    const a = by(base, id), b = by(t.boxes, id);
    return a.x === b.x && a.y === b.y && a.w === b.w && a.h === b.h;
  });
  (tp.label === '••••••••' && tp.sec === true && tp.ph === false &&
   t.state === 'value=pwd:12345678' && geomSame)
    ? ok('密码框掩码：8 码点 → 8 个点，state 仍是明文，几何未变')
    : bad(`掩码不对：${JSON.stringify([tp.label, tp.sec, tp.ph, t.state]).slice(0, 200)}`);

  // 13c secure 只对声明了它的框生效，且「先截断后掩码」：
  //     max_chars 4 的 secure 框注入 9 码点 → 4 个点；旁边的非 secure 框一个点都不许有
  const odd = 'Column { id: "root" }\nTextField { id: "a", parent_id: "root", secure: true, max_chars: 4 }\nTextField { id: "b", parent_id: "root", max_chars: 4 }';
  const o = JSON.parse(lumen_input(odd, '', 'a', 'abcdefghi'));
  const oa = o.boxes.find((b) => b.id === 'a');
  const ob = o.boxes.find((b) => b.id === 'b');
  (oa && ob && oa.label === '••••' && oa.sec === true &&
   ob.sec === false && o.state === 'value=a:abcd')
    ? ok('secure 只作用于声明它的框，且先截断（9 码点 + max_chars 4 → 4 个点）')
    : bad(`secure 作用域或截断顺序错：${JSON.stringify([oa && oa.label, oa && oa.sec, ob && ob.sec, o.state])}`);

  // 13d 掩码按扩展字素簇（M2-BB）：家庭 emoji ×3（21 码点）→ 3 个点；e+U+0301 ×3 → 3 个点。
  //      按码点会得 21 / 6 个点。
  const secSrc = 'Column { id: "root" }\nTextField { id: "a", parent_id: "root", secure: true, max_chars: 10 }';
  const famM = '\u{1F468}\u200D\u{1F469}\u200D\u{1F467}\u200D\u{1F466}';
  const combM = 'e\u0301';
  const fm = JSON.parse(lumen_input(secSrc, '', 'a', famM.repeat(3)));
  const cm = JSON.parse(lumen_input(secSrc, '', 'a', combM.repeat(3)));
  const fmb = fm.boxes.find((b) => b.id === 'a');
  const cmb = cm.boxes.find((b) => b.id === 'a');
  (fmb && fmb.label === '•••' && cmb && cmb.label === '•••' &&
   fm.state === 'value=a:' + famM.repeat(3) && cm.handled === true)
    ? ok('密码掩码按扩展字素簇：3 个家庭 emoji → 3 个点、3 个 e+◌́ → 3 个点（按码点会是 21 / 6 个点）')
    : bad(`掩码按簇不对：${JSON.stringify([fmb && fmb.label, cmb && cmb.label, fm.state]).slice(0, 200)}`);
}
// 14) M2-F 显隐语义：show 不许「静默成功」——目标不存在要 false，被祖先挡住要连带显示
{
  // 语料纪律（M2-F 用三次假缺陷换来的）：子节点必须写 parent_id，否则成顶层兄弟全叠 y=0；
  // 子不许挂在叶子下（check 会拒整行）；点击坐标必须按**当前 state** 的几何取。
  const src = [
    'Column { id: "root", spacing: 8, width: Pct(100) }',
    'Card { id: "card", parent_id: "root", height: 80 }',
    'Text { id: "title", parent_id: "card", text: "标题" }',
    'Text { id: "body", parent_id: "card", text: "正文" }',
    'Text { id: "other", parent_id: "root", text: "别的" }',
    'Button { id: "hideCard", parent_id: "root", height: 40, label: "藏卡", on_tap: "hide:card" }',
    'Button { id: "showBody", parent_id: "root", height: 40, label: "显正文", on_tap: "show:body" }',
    'Button { id: "showNowhere", parent_id: "root", height: 40, label: "显幽灵", on_tap: "show:nowhere" }',
  ].join('\n');
  const boxIn = (state, id) => JSON.parse(lumen_dispatch(src, state, -1, -9)).boxes.find((b) => b.id === id);
  const click = (state, id) => {
    const b = boxIn(state, id);
    return JSON.parse(lumen_dispatch(src, state, Math.floor(b.x + b.w / 2), Math.floor(b.y + b.h / 2)));
  };

  // 14a 目标不存在：handled=false、状态原样（M1-D 的原子性纪律，show 不许装成功）
  const ghost = click('hidden=card', 'showNowhere');
  (ghost.handled === false && ghost.state === 'hidden=card' && !ghost.boxes.some((b) => b.id === 'title'))
    ? ok('show 不存在的目标：handled=false，状态原样')
    : bad(`show 对不存在的目标装成功：${JSON.stringify([ghost.handled, ghost.state]).slice(0, 200)}`);

  // 14b 被祖先挡住：连带清挡路的祖先，整棵子树真的回来（这是 M2-F 的动机用例）
  const unblock = click('hidden=card', 'showBody');
  (unblock.handled === true && unblock.state === '' &&
   ['card', 'title', 'body'].every((id) => unblock.boxes.some((b) => b.id === id)))
    ? ok('show 被祖先挡住：连带显示祖先，card/title/body 全回来、state 清空')
    : bad(`show 仍是静默成功：${JSON.stringify([unblock.handled, unblock.state, unblock.boxes.map((b) => b.id)]).slice(0, 260)}`);

  // 14c 不越界：只清挡路的那一个，别的 hidden 条目仍藏（否则就是「清空 hidden」冒充「显示它」）
  const s2 = 'hidden=card,other';
  const b2 = boxIn(s2, 'showBody');
  const partial = JSON.parse(lumen_dispatch(src, s2, Math.floor(b2.x + b2.w / 2), Math.floor(b2.y + b2.h / 2)));
  const otherStillHidden = !partial.boxes.some((b) => b.id === 'other') &&
    partial.boxes.some((b) => b.id === 'body');
  (partial.state === 'hidden=other' && otherStillHidden)
    ? ok(`show 不越界：other 仍藏、body 可见，state=${JSON.stringify(partial.state)}`)
    : bad(`show 连坐或漏显：${JSON.stringify([partial.state, partial.boxes.map((b) => b.id)]).slice(0, 260)}`);

  // 14d 版本自证：语义变了必须升版，宿主能读到（M2-H 起断言改为读契约，不再手写版本号，
  // 于是「改语义忘了升版」会被这条抓住，而不是被一条永远绿的手写常量抓住）
  (lumen_version() === contract.apiVersion)
    ? ok(`API ${lumen_version()}（与契约一致：show 语义 + 初始可见性 + tone）`)
    : bad(`版本没跟上语义变更：产物 ${lumen_version()} vs 契约 ${contract.apiVersion}`);
}

// 15) M2-G 初始可见性：`visible:false` 从「语法闸门放行的空话」变成「初态不可见」
{
  const src = [
    'Column { id: "root", spacing: 0 }',
    'Row { id: "tabs", parent_id: "root", spacing: 0 }',
    'Button { id: "tab_a", parent_id: "tabs", label: "全部", on_tap: "select:tab_a;show:panel_a;hide:panel_b;hide:panel_c" }',
    'Button { id: "tab_b", parent_id: "tabs", label: "已支付", on_tap: "select:tab_b;show:panel_b;hide:panel_a;hide:panel_c" }',
    'Column { id: "panel_a", parent_id: "root" }',
    'Text { id: "pa", parent_id: "panel_a", text: "全部 12 笔" }',
    'Column { id: "panel_b", parent_id: "root", visible: false }',
    'Text { id: "pb", parent_id: "panel_b", text: "已支付 9 笔" }',
    'Column { id: "panel_c", parent_id: "root", visible: false }',
    'Text { id: "pc", parent_id: "panel_c", text: "已取消 3 笔" }',
  ].join('\n');

  // 15a 首帧就对：render 只画 panel_a，另两块连子树都不在，且 state 把初态带回来
  const g = JSON.parse(lumen_render(src));
  const ids0 = g.boxes.map((b) => b.id);
  (g.state === 'hidden=panel_b,panel_c' && ids0.includes('panel_a') &&
   !ids0.includes('panel_b') && !ids0.includes('pb') && !ids0.includes('panel_c') && !ids0.includes('pc'))
    ? ok(`visible:false 首帧生效：state=${JSON.stringify(g.state)}，盒=${ids0.length}`)
    : bad(`首帧仍全显或初态没回传：${JSON.stringify([g.state, ids0]).slice(0, 240)}`);

  // 15b 只留最上层：后代自己也写 visible:false 不重复入列；visible:true 无副作用
  const nested = 'Column { id: "root" }\nColumn { id: "a", parent_id: "root", visible: false }\nColumn { id: "b", parent_id: "a", visible: false }\nText { id: "c", parent_id: "b", text: "x" }\nText { id: "d", parent_id: "root", text: "y", visible: true }';
  const n = JSON.parse(lumen_render(nested));
  (n.state === 'hidden=a' && !n.boxes.some((b) => b.id === 'a' || b.id === 'c') &&
   n.boxes.some((b) => b.id === 'd'))
    ? ok(`初态只留最上层：state=${JSON.stringify(n.state)}`)
    : bad(`最上层去重失败：${JSON.stringify([n.state, n.boxes.map((b) => b.id)])}`);

  // 15c 同源：把 render 回的 state 递给 dispatch 点「已支付」，面板真的换过来
  const tb = g.boxes.find((b) => b.id === 'tab_b');
  const out = JSON.parse(lumen_dispatch(src, g.state, Math.floor(tb.x + tb.w / 2), Math.floor(tb.y + tb.h / 2)));
  const ids1 = out.boxes.map((b) => b.id);
  (out.handled === true && out.state.includes('selected=tab_b') &&
   ids1.includes('panel_b') && !ids1.includes('panel_a') && !ids1.includes('panel_c'))
    ? ok('render 的 state 递回 dispatch：面板换到 panel_b，且没有「全显」中间态')
    : bad(`初态与运行态不同源：${JSON.stringify([out.state, ids1]).slice(0, 240)}`);

  // 15d 真语料的 09_tabs 首帧：只有一块面板、且 `active: 0` 那段已点亮（这条盯的是 D24）
  // M2-AA：语料里的 `selected: true` 删了——段的选中改由 `Tabs.active` 派生（E99 单一真源，
  // 同一件事不再有两处声明）。所以 state 里**没有** `selected=`，但盒表里 tab_a 仍是 sel。
  const tabs = corpus.find((c) => c.name === '09_tabs');
  const t = JSON.parse(lumen_render(tabs.source));
  const tids = t.boxes.map((b) => b.id);
  (t.state === 'hidden=panel_b,panel_c' && tids.includes('panel_a') &&
   !tids.includes('panel_b') && !tids.includes('panel_c') && t.boxes.length === 9 &&
   t.boxes.filter((b) => b.sel).map((b) => b.id).join(',') === 'tab_a')
    ? ok(`09_tabs 首帧只有一块面板、active 段已亮且不靠 state：9 盒、state=${JSON.stringify(t.state)}`)
    : bad(`09_tabs 首帧不对：${JSON.stringify([t.state, t.boxes.length, tids]).slice(0, 260)}`);
}
// 16) M2-H tone：`variant` 从「有 11 处人在写、没有一行搬到绘制层」变成可绘制属性（修 D26）
{
  const mk = (v) =>
    'Column { id: "root" }\nButton { id: "b", parent_id: "root", label: "x"' +
    (v ? `, variant: ${v}` : '') + ' }';

  // 16a 四值齐：声明侧四个 variant 各翻成一个绘制语汇，一个都不许落到默认色
  const four = { Primary: 'primary', Secondary: 'secondary', Ghost: 'ghost', Danger: 'danger' };
  const got = {};
  for (const [k, want] of Object.entries(four)) {
    const g = JSON.parse(lumen_render(mk(k)));
    const b = g.boxes.find((x) => x.id === 'b');
    got[k] = b ? b.tone : '<missing>';
  }
  const fourOk = Object.entries(four).every(([k, want]) => got[k] === want);
  fourOk
    ? ok(`variant 四值各翻成 tone：${JSON.stringify(got)}`)
    : bad(`有 variant 落到默认色：${JSON.stringify(got)}`);

  // 16b 缺省 primary；非 Button 一律空串（不假装有语义）
  const dflt = JSON.parse(lumen_render(mk(''))).boxes.find((x) => x.id === 'b');
  const mix = JSON.parse(lumen_render(
    'Column { id: "root" }\nText { id: "t", parent_id: "root", text: "hi" }\nDialog { id: "d", parent_id: "root" }',
  ));
  const nonBtn = mix.boxes.filter((b) => b.kind !== 'Button').every((b) => b.tone === '');
  (dflt && dflt.tone === 'primary' && nonBtn)
    ? ok('没写 variant → primary；非 Button 的 tone 一律空串')
    : bad(`缺省或非 Button 语义不对：${JSON.stringify([dflt && dflt.tone, mix.boxes.map((b) => b.kind + ':' + b.tone)])}`);

  // 16c tone 是纯绘制属性：只换 variant，几何必须逐项相同（S19/A18 的宿主侧复核）
  const geo = (v) => JSON.parse(lumen_render(mk(v))).boxes.find((b) => b.id === 'b');
  const a = geo('Ghost'), z = geo('Danger');
  (a && z && a.x === z.x && a.y === z.y && a.w === z.w && a.h === z.h && a.tone !== z.tone)
    ? ok(`换 tone 不动几何：Ghost 与 Danger 同为 ${a.x},${a.y} ${a.w}x${a.h}`)
    : bad(`tone 影响了几何：${JSON.stringify([a, z]).slice(0, 240)}`);

  // 16d 大小写严格（D27）：variant 是声明侧枚举，非法拼写整行被拒而不是静默回落主色。
  //     这条判据的来历：规格卡一度写「大小写不敏感」，实测 GHOST → rejected=1，归一化是空话。
  const lc = JSON.parse(lumen_render(mk('GHOST')));
  (!lc.boxes.some((b) => b.id === 'b') && lc.rejected === 1)
    ? ok('variant 精确拼写：GHOST 被闸门整行拒绝（不静默回落 primary）')
    : bad(`非法 variant 被放行或静默降级：${JSON.stringify([lc.rejected, lc.boxes.map((b) => b.id)])}`);

  // 16e 真语料：D26 的两个现场——对话框里「删除」必须与「取消」不同色，三个标签必须同为 ghost
  const dlg = JSON.parse(lumen_render(corpus.find((c) => c.name === '05_dialog').source));
  const toneOf = (g, id) => (g.boxes.find((b) => b.id === id) || {}).tone;
  const tb = JSON.parse(lumen_render(corpus.find((c) => c.name === '09_tabs').source));
  const tabsTone = ['tab_a', 'tab_b', 'tab_c'].map((id) => toneOf(tb, id));
  (toneOf(dlg, 'cancel') === 'secondary' && toneOf(dlg, 'ok') === 'danger' &&
   tabsTone.every((t) => t === 'ghost'))
    ? ok(`真语料配色到位：删除=danger/取消=secondary，三个标签同为 ghost`)
    : bad(`D26 现场未修：${JSON.stringify([toneOf(dlg, 'cancel'), toneOf(dlg, 'ok'), tabsTone])}`);

  // 16f 复制处不能漏（Box 按值复制在 scroll.mbt 有两处：copy_box 平移、with_view 落 vis/clip）。
  //     这里必须用**构造语料**：真语料的 10_feed 两个按钮挂在 root 下，`copy_box` 那条路径上根本没按钮
  //     —— 变异检验 MUT-3 据此揭出「用 10_feed 断言滚动复制」是空判据（改坏了照样绿）。
  //     构造一段「滚动容器内含按钮」，点一下让它真滚，再看按钮的 tone 是否还在。
  const scSrc = [
    'Column { id: "root", spacing: 8, padding: 12 }',
    'ScrollView { id: "feed", parent_id: "root", height: 220, padding: 0, direction: Vertical, scrollbar: Auto }',
    'ListTile { id: "g1", parent_id: "feed", title: "条目 1" }',
    'ListTile { id: "g2", parent_id: "feed", title: "条目 2" }',
    'ListTile { id: "g3", parent_id: "feed", title: "条目 3" }',
    'ListTile { id: "g4", parent_id: "feed", title: "条目 4" }',
    'ListTile { id: "g5", parent_id: "feed", title: "条目 5" }',
    'Button { id: "inner_ghost", parent_id: "feed", label: "容器内的幽灵", variant: Ghost }',
    'Button { id: "inner_danger", parent_id: "feed", label: "容器内的危险", variant: Danger }',
    'Button { id: "pull", parent_id: "root", label: "滚一下", on_tap: "scrollby:feed=96" }',
  ].join('\n');
  const s0 = JSON.parse(lumen_render(scSrc));
  const pull = s0.boxes.find((b) => b.id === 'pull');
  const s1 = JSON.parse(
    lumen_dispatch(scSrc, s0.state, Math.floor(pull.x + pull.w / 2), Math.floor(pull.y + pull.h / 2)),
  );
  const g1 = s1.boxes.find((b) => b.id === 'inner_ghost');
  const g2 = s1.boxes.find((b) => b.id === 'inner_danger');
  const moved = g1 && s0.boxes.find((b) => b.id === 'inner_ghost').y !== g1.y;
  (s1.handled === true && s1.state.includes('scroll=feed:') && moved &&
   g1.tone === 'ghost' && g2.tone === 'danger')
    ? ok(`滚动复制处保住 tone：滚后 inner_ghost=ghost / inner_danger=danger，y 已平移`)
    : bad(`滚动复制丢了 tone：${JSON.stringify([s1.state, g1 && g1.tone, g2 && g2.tone]).slice(0, 240)}`);

  // 第 17 段 M2-I：`selected` 的两个入口必须给同一个答案（声明侧对齐动作侧的同父互斥）
  //     这条判据的来历：实验 `.csiv/exp_m2i.mjs` 证明「同父两个 selected:true」首帧两个都亮、
  //     点一下才收敛——所有交互用例都会绿，坏的只有首帧（与 D24 同型）。

  // 17a 同父撞车：后出现的整行被拒（先写先赢）+ 一条 E-SELGROUP，且 diag 说得出「谁先占了组」
  //     注意两条判据陷阱：① 判「state 里有没有某 id」必须按分隔符边界匹配（`"selected"` 含 c）；
  //     ② 判「msg 有没有点到某个 id」必须用完整 token——`"tabs"` 本身就含字母 a，
  //     用单字母 id 做 includes 恒真，MUT-3 曾因此存活。
  const hasId = (st, id) => new RegExp('(^|[,=;])' + id + '(,|;|$)').test(st);
  const crash = JSON.parse(lumen_render([
    'Column { id: "root", spacing: 0 }',
    'Row { id: "tabs", parent_id: "root" }',
    'Button { id: "tab_first", parent_id: "tabs", label: "A", selected: true }',
    'Button { id: "tab_second", parent_id: "tabs", label: "B", selected: true }',
  ].join('\n')));
  const dg = crash.diags.find((d) => d.code === 'E-SELGROUP');
  const first = hasId(crash.state, 'tab_first') && !hasId(crash.state, 'tab_second');
  (crash.rejected === 1 && crash.boxes.some((b) => b.id === 'tab_first') &&
   !crash.boxes.some((b) => b.id === 'tab_second') && dg && dg.line === 4 &&
   dg.msg.includes('tabs') && dg.msg.includes('tab_first') && !dg.msg.includes('tab_second') && first)
    ? ok(`同父撞车被拒：tab_second 掉行、tab_first 保留、diag E-SELGROUP@L4 指向 tabs/tab_first`)
    : bad(`同父撞车未收口：${JSON.stringify([crash.rejected, crash.state, crash.boxes.map((b) => b.id), dg]).slice(0, 300)}`);

  // 17b 不同父不冲突 + `selected: false` 不占组（挡「为了收口收过头」）
  const cross = JSON.parse(lumen_render([
    'Column { id: "root", spacing: 0 }',
    'Row { id: "r1", parent_id: "root" }',
    'Row { id: "r2", parent_id: "root" }',
    'Button { id: "a", parent_id: "r1", label: "A", selected: true }',
    'Button { id: "b", parent_id: "r2", label: "B", selected: true }',
    'Button { id: "c", parent_id: "r1", label: "C", selected: false }',
  ].join('\n')));
  (cross.rejected === 0 && cross.diags.length === 0 &&
   hasId(cross.state, 'a') && hasId(cross.state, 'b') && !hasId(cross.state, 'c'))
    ? ok(`跨组独立：r1/a 与 r2/b 同时选中，selected:false 的 c 不占组`)
    : bad(`跨组被误判：${JSON.stringify([cross.rejected, cross.state, cross.diags]).slice(0, 240)}`);

  // 17c 真语料不许被新规则误伤：09_tabs 只有一个 selected，17 段上线后必须仍 0 拒绝、仍 9 盒
  const tabsNow = JSON.parse(lumen_render(corpus.find((c) => c.name === '09_tabs').source));
  (tabsNow.rejected === 0 && !tabsNow.diags.some((d) => d.code === 'E-SELGROUP') && tabsNow.boxes.length === 9)
    ? ok(`真语料无副作用：09_tabs 仍 9 盒、0 拒绝、无 E-SELGROUP`)
    : bad(`新规则误伤真语料：${JSON.stringify([tabsNow.rejected, tabsNow.boxes.length, tabsNow.diags]).slice(0, 240)}`);

  // 第 18 段 M2-J：`Button.enabled` 必须真的挡得住（声明一个没人执行的字段等于没声明）
  //     来历：`.csiv/exp_m2j.mjs` 实测——禁用按钮照样 handled=true、盒表零痕迹、
  //     且 handler 冒泡到父容器把父动作执行了（误触即删）。
  //     这一段只碰 JSON 字段，不做字符串匹配，故不受 E55 影响。

  // 18a 禁用按钮不执行自己的动作
  const dis1 = JSON.parse(lumen_render([
    'Column { id: "root", spacing: 0 }',
    'Button { id: "sub", parent_id: "root", label: "提交", enabled: false, on_tap: "hide:tip" }',
    'Text { id: "tip", parent_id: "root", text: "结果" }',
  ].join('\n')));
  const subB = dis1.boxes.find((b) => b.id === 'sub');
  let dis1r = null;
  // 门禁自守：目标盒不存在（典型原因：`enabled` 字段被 schema 撤掉，整行被 E1a 拒）
  // 必须报 FAIL 行，不许解引用 undefined 崩掉——崩溃有红行数 0 的假绿风险（MUT-7 实测）。
  if (!subB) {
    bad(`18a 目标盒 sub 根本不存在：声明被整行拒（rejected=${dis1.rejected}），本段判据失效`);
  } else {
    dis1r = JSON.parse(lumen_dispatch(
      ['Column { id: "root", spacing: 0 }',
       'Button { id: "sub", parent_id: "root", label: "提交", enabled: false, on_tap: "hide:tip" }',
       'Text { id: "tip", parent_id: "root", text: "结果" }'].join('\n'),
      dis1.state, Math.floor(subB.x + subB.w / 2), Math.floor(subB.y + subB.h / 2)));
    (dis1r.hit === true && dis1r.id === 'sub' && dis1r.handled === false &&
     dis1r.blocked === true && dis1r.handler === '' && dis1r.state === dis1.state &&
     dis1r.state.indexOf('hidden=') === -1 && subB.en === false)
      ? ok(`18a 禁用不执行：点 sub → hit=true blocked=true handled=false，state 原样未变`)
      : bad(`18a 禁用没挡住：${JSON.stringify([dis1r.hit, dis1r.id, dis1r.handled, dis1r.blocked, dis1r.handler, dis1r.state, subB.en]).slice(0, 300)}`);
  }

  // 18b 挡「收过头」：不写 enabled 与 enabled:true 必须等价可用
  const eqSrc = (en) => [
    'Column { id: "root", spacing: 0 }',
    `Button { id: "go", parent_id: "root", label: "去",${en} on_tap: "hide:tip" }`,
    'Text { id: "tip", parent_id: "root", text: "结果" }',
  ].join('\n');
  const runEq = (en) => {
    const src = eqSrc(en);
    const st0 = JSON.parse(lumen_render(src));
    const go = st0.boxes.find((b) => b.id === 'go');
    const r = JSON.parse(lumen_dispatch(src, st0.state,
      Math.floor(go.x + go.w / 2), Math.floor(go.y + go.h / 2)));
    return { r, en: go.en };
  };
  const noField = runEq(''), withTrue = runEq(' enabled: true,');
  (noField.r.handled === true && noField.r.blocked === false && noField.r.handler === 'go' &&
   noField.r.state === 'hidden=tip' && noField.en === true &&
   withTrue.r.handled === true && withTrue.r.blocked === false && withTrue.r.state === 'hidden=tip' &&
   withTrue.en === true)
    ? ok(`18b 不写 ≡ true：两者都 handled=true/blocked=false/state=hidden=tip，盒 en 都 true`)
    : bad(`18b 误伤可用按钮：${JSON.stringify([noField, withTrue]).slice(0, 320)}`);

  // 18c 不冒泡（对应变异 MUT-2「跳过禁用节点继续往上找」——那是本段最危险的一种）
  const bubSrc = [
    'Column { id: "root", spacing: 0 }',
    'Card { id: "card", parent_id: "root", on_tap: "hide:cardtip" }',
    'Button { id: "del", parent_id: "card", label: "删除", enabled: false, variant: Danger }',
    'Text { id: "cardtip", parent_id: "card", text: "卡片" }',
  ].join('\n');
  const bub0 = JSON.parse(lumen_render(bubSrc));
  const delB = bub0.boxes.find((b) => b.id === 'del');
  const bub1 = JSON.parse(lumen_dispatch(bubSrc, bub0.state,
    Math.floor(delB.x + delB.w / 2), Math.floor(delB.y + delB.h / 2)));
  (bub1.id === 'del' && bub1.blocked === true && bub1.handled === false &&
   bub1.handler === '' && bub1.state === bub0.state && bub1.state.indexOf('hidden=') === -1)
    ? ok(`18c 不冒泡：点禁用 del（父 card 有 on_tap）→ blocked@del，父 card 动作未执行`)
    : bad(`18c 禁用元素把事件漏给了父容器：${JSON.stringify([bub1.id, bub1.blocked, bub1.handled, bub1.handler, bub1.state]).slice(0, 300)}`);

  // 18d `en` 只对 Button 有意义：非 Button 恒 true，且 dispatch 回包与 render 同口径
  (dis1.boxes.find((b) => b.id === 'root').en === true &&
   dis1.boxes.find((b) => b.id === 'tip').en === true &&
   dis1r !== null && dis1r.boxes.every((b) => b.en === true || b.id === 'sub') &&
   (dis1r.boxes.find((b) => b.id === 'sub') || { en: null }).en === false)
    ? ok(`18d en 口径：Column/Text 恒 true，Button 才读 enabled，回包 boxes 同步带 en`)
    : bad(`18d en 口径不一致：${JSON.stringify(dis1r ? dis1r.boxes.map((b) => [b.id, b.en]) : 'dis1r=null').slice(0, 300)}`);

  // 18e 真语料无副作用：11 屏 0 拒绝、盒数与 native 一致、全部 en=true（语料内 0 处 enabled）
  let cBad = 0, cBoxes = 0, cDis = [];
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    cBoxes += r.boxes.length;
    if (r.rejected !== 0) cBad += 1;
    for (const b of r.boxes) if (b.en !== true) cDis.push(`${c.name}:${b.id}`);
  }
  (cBad === 0 && cBoxes === nativeBoxes && cDis.length === 0)
    ? ok(`18e 真语料无副作用：11 屏 0 拒绝、合计 ${cBoxes} 盒、无一个 en=false`)
    : bad(`18e 误伤真语料：rejectedScreens=${cBad} boxes=${cBoxes} 禁用=${JSON.stringify(cDis).slice(0, 200)}`);

  // 第 19 段 M2-K：`Checkbox.checked` / `Switch.on` 的首帧开关态
  //     来历：`.csiv/exp_m2k3.mjs` 控制变量实测——同一 label 下 checked:true 与 false 的盒
  //     **逐字节相同**，且绘制层把 Switch 永远画成「开着」。错误看不出来，因为看不出区别。
  //     这一段只碰 JSON 字段与盒子自身，不做字符串计数（E55）。

  // 19a 控制变量：只改 checked，两盒差异必须**只在** on
  const m2kBoxes = (v) => JSON.parse(lumen_render([
    'Column { id: "root", spacing: 8, padding: 12 }',
    `Checkbox { id: "cb", parent_id: "root", label: "同一句话", checked: ${v} }`,
  ].join('\n'))).boxes.find((b) => b.id === 'cb');
  const cbOn = m2kBoxes('true'), cbOff = m2kBoxes('false');
  const diffKeys = Object.keys(cbOn).filter((k) => JSON.stringify(cbOn[k]) !== JSON.stringify(cbOff[k]));
  (cbOn.on === true && cbOff.on === false && diffKeys.length === 1 && diffKeys[0] === 'on')
    ? ok(`19a 控制变量：勾上/没勾的两个盒只有 on 不同（差异键=${diffKeys.join(',')}）`)
    : bad(`19a 差异不止 on 或 on 没生效：${JSON.stringify([cbOn.on, cbOff.on, diffKeys]).slice(0, 260)}`);

  // 19b Switch 的开关必须可辨，且不写时是「关」（默认开是最危险的默认）
  const swBoxes = (v) => JSON.parse(lumen_render([
    'Column { id: "root", spacing: 8, padding: 12 }',
    `Switch { id: "sw", parent_id: "root", label: "同一句话"${v} }`,
  ].join('\n'))).boxes.find((b) => b.id === 'sw');
  const swOn = swBoxes(', on: true'), swOff = swBoxes(', on: false'), swNone = swBoxes('');
  (swOn.on === true && swOff.on === false && swNone.on === false)
    ? ok(`19b Switch 三态：on:true → true、on:false → false、不写 → false（默认关）`)
    : bad(`19b Switch 开关态有误：${JSON.stringify([swOn.on, swOff.on, swNone.on])}`);

  // 19c 非 Checkbox/Switch 恒 false（方向与 en 相反：en 恒 true 是「不拦」，on 恒 false 是「没开」）
  const plainSrc = [
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Text { id: "t", parent_id: "root", text: "文字" }',
    'Button { id: "b", parent_id: "root", label: "按钮", enabled: true }',
    'ListTile { id: "l", parent_id: "root", title: "行" }',
  ].join('\n');
  const plainBoxes = JSON.parse(lumen_render(plainSrc)).boxes;
  const badOn = plainBoxes.filter((b) => b.kind !== 'Checkbox' && b.kind !== 'Switch' && b.on !== false);
  (badOn.length === 0 && plainBoxes.length === 4)
    ? ok(`19c on 口径：非 Checkbox/Switch 恒 false（${plainBoxes.length} 盒都 false）`)
    : bad(`19c on 对非开关组件不是 false：${JSON.stringify(badOn.map((b) => [b.id, b.on])).slice(0, 200)}`);

  // 19d 两个 checked 同时成立合法（开关可以全开，不许被 selected 的同父互斥误伤）
  const bothSrc = [
    'Column { id: "root", spacing: 8 }',
    'Checkbox { id: "a", parent_id: "root", label: "A", checked: true }',
    'Checkbox { id: "b", parent_id: "root", label: "B", checked: true }',
  ].join('\n');
  const both = JSON.parse(lumen_render(bothSrc));
  (both.rejected === 0 && both.boxes.filter((b) => b.id === 'a' || b.id === 'b').every((b) => b.on === true))
    ? ok(`19d 两个 checked 同时成立：rejected=0，a/b 都 on=true（不被 selected 分组误伤）`)
    : bad(`19d checked 被误伤：${JSON.stringify([both.rejected, both.diags, both.boxes.map((b) => [b.id, b.on])]).slice(0, 240)}`);

  // 19e 真语料零副作用：11 屏仍 0 拒绝、盒数与 native 一致、全部 on=false（语料零 checked/on）
  let kBad = 0, kBoxes = 0, kOn = [];
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    kBoxes += r.boxes.length;
    if (r.rejected !== 0) kBad += 1;
    for (const b of r.boxes) if (b.on !== false) kOn.push(`${c.name}:${b.id}`);
  }
  (kBad === 0 && kBoxes === nativeBoxes && kOn.length === 0)
    ? ok(`19e 真语料无副作用：11 屏 0 拒绝、合计 ${kBoxes} 盒、无一个 on=true`)
    : bad(`19e 误伤真语料：rejectedScreens=${kBad} boxes=${kBoxes} on=${JSON.stringify(kOn).slice(0, 160)}`);

  // 19f 版本必须对得上契约（防止「改了形状没升版本」）
  const contract = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8'));
  const verNow = JSON.parse(lumen_render('Column { id: "r" }')).version;
  (verNow === contract.apiVersion)
    ? ok(`19f 版本一致：render 回包 ${verNow} == 契约 ${contract.apiVersion}`)
    : bad(`19f 版本不一致：render=${verNow} 契约=${contract.apiVersion}`);
}

  // 第 20 段 M2-L：`checked` 段、三个开关动词、点击自动翻转、未知段保留
  //     来历：`.csiv/exp_m2l.mjs` 实测——点 Checkbox `handled=false`；`checked=cb` 被吞；
  //     `foo=bar` 静默丢弃且 rejected=0 无诊断；声明 `checked:true` 直接进盒表、state 完全不影响 on。
  //     这一段全部走 dispatch 真链路（render 回的 state 必须递回），不碰字符串计数（E55）。

  // 20a 控制变量（state 侧）：同一份声明，只改 state 里有没有 checked 段，
  //     两盒差异必须**恰好只在 on**——M2-K 的 19a 钉的是声明侧，这里钉运行侧。
  const stBoxes = (state) => JSON.parse(lumen_dispatch([
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Checkbox { id: "cb", parent_id: "root", label: "同一句话" }',
  ].join('\n'), state, -1, -1)).boxes.find((b) => b.id === 'cb');
  const sOn = stBoxes('checked=cb'), sOff = stBoxes('hidden=nope');
  const sDiff = Object.keys(sOn).filter((k) => JSON.stringify(sOn[k]) !== JSON.stringify(sOff[k]));
  (sDiff.length === 1 && sDiff[0] === 'on' && sOn.on === true && sOff.on === false)
    ? ok(`20a state 侧控制变量：差异键恰好 ["on"]（${sOn.on}/${sOff.on}）`)
    : bad(`20a 差异键不是 ["on"]：${JSON.stringify(sDiff)} on=${sOn.on}/${sOff.on}`);

  // 20b state 是唯一真相：声明 checked:true，但 state 里没有 checked 段 → 全部关
  const declSrc = [
    'Column { id: "root", spacing: 8 }',
    'Checkbox { id: "cb", parent_id: "root", label: "记住我", checked: true }',
    'Switch { id: "sw", parent_id: "root", label: "推送", on: true }',
  ].join('\n');
  const declR = JSON.parse(lumen_render(declSrc));
  // render 的首帧 state 必须折进声明，两个都开
  const firstOn = declR.boxes.filter((b) => b.id === 'cb' || b.id === 'sw').map((b) => b.on);
  // 把这份 state 递回去，仍然两个都开
  const keepOn = JSON.parse(lumen_dispatch(declSrc, declR.state, -1, -1)).boxes
    .filter((b) => b.id === 'cb' || b.id === 'sw').map((b) => b.on);
  // 换成一份不含 checked 的 state：声明失效，两个都关
  const killOn = JSON.parse(lumen_dispatch(declSrc, 'hidden=nope', -1, -1)).boxes
    .filter((b) => b.id === 'cb' || b.id === 'sw').map((b) => b.on);
  (declR.state.includes('checked=cb') && declR.state.includes('sw')
    && JSON.stringify(firstOn) === '[true,true]'
    && JSON.stringify(keepOn) === '[true,true]'
    && JSON.stringify(killOn) === '[false,false]')
    ? ok(`20b state 覆盖声明：首帧 state="${declR.state}" 折进声明；递回仍开；不含 checked 则全关`)
    : bad(`20b state 未接管 on：state="${declR.state}" first=${JSON.stringify(firstOn)} keep=${JSON.stringify(keepOn)} kill=${JSON.stringify(killOn)}`);

  // 20c 点击自动翻转（两跳，真链路）：不需要 on_tap；第一跳开、第二跳关
  const tapSrc = [
    'Column { id: "root", spacing: 8, padding: 16 }',
    'Checkbox { id: "cb", parent_id: "root", label: "记住我" }',
  ].join('\n');
  const t0 = JSON.parse(lumen_render(tapSrc));
  const tcb = t0.boxes.find((b) => b.id === 'cb');
  const t1 = JSON.parse(lumen_dispatch(tapSrc, t0.state, tcb.x + 8, tcb.y + 16));
  const t1cb = t1.boxes.find((b) => b.id === 'cb');
  const t2 = JSON.parse(lumen_dispatch(tapSrc, t1.state, t1cb.x + 8, t1cb.y + 16));
  const t2cb = t2.boxes.find((b) => b.id === 'cb');
  (t1.hit === true && t1.kind === 'Checkbox' && t1.handler === '' && t1.handled === true
    && t1.state === 'checked=cb' && t1cb.on === true
    && t2.handled === true && t2.state === '' && t2cb.on === false)
    ? ok(`20c 点击自动翻转两跳："" -> "checked=cb" -> ""（handler 空也算 handled）`)
    : bad(`20c 自动翻转不对：t1=${JSON.stringify([t1.kind, t1.handler, t1.handled, t1.state, t1cb.on])} t2=${JSON.stringify([t2.handled, t2.state, t2cb.on])}`);

  // 20d 只有 Checkbox / Switch 会自动翻转：点 Switch 生效、点 Button/Text 不塞 checked 段，
  //     且两个开关互不影响（checked 是集合，不是 selected 那种同父互斥）。
  //     注：三个动词（check/uncheck/togglecheck）在跨边界上不可直接传（dispatch 只吃坐标），
  //     它们的幂等与翻转由 moon test 的 S26c 独占覆盖——两层门禁分工，不互相冒充。
  const ndSrc = [
    'Column { id: "root", spacing: 8, padding: 16 }',
    'Checkbox { id: "cb", parent_id: "root", label: "勾" }',
    'Switch { id: "sw", parent_id: "root", label: "开" }',
    'Button { id: "b", parent_id: "root", label: "普通按钮" }',
    'Text { id: "t", parent_id: "root", text: "一句话" }',
  ].join('\n');
  const nd0 = JSON.parse(lumen_render(ndSrc));
  const nb = (id) => nd0.boxes.find((x) => x.id === id);
  const hitAt = (b) => [b.x + b.w / 2, b.y + b.h / 2];
  const [swX, swY] = hitAt(nb('sw'));
  const nd1 = JSON.parse(lumen_dispatch(ndSrc, nd0.state, swX, swY));
  const nd1cb = nd1.boxes.find((x) => x.id === 'cb');
  const nd1sw = nd1.boxes.find((x) => x.id === 'sw');
  const [bX, bY] = hitAt(nb('b'));
  const nd2 = JSON.parse(lumen_dispatch(ndSrc, nd1.state, bX, bY));
  const [tX, tY] = hitAt(nb('t'));
  const nd3 = JSON.parse(lumen_dispatch(ndSrc, nd1.state, tX, tY));
  (nd1.kind === 'Switch' && nd1.handled === true && nd1.state === 'checked=sw'
    && nd1sw.on === true && nd1cb.on === false
    && nd2.handled === false && nd2.state === nd1.state
    && nd3.handled === false && nd3.state === nd1.state
    && nd2.state.includes('checked=sw') && nd3.state.includes('checked=sw'))
    ? ok(`20d 只开关翻转：点 Switch -> "${nd1.state}"，cb 不受影响；点 Button/Text 原地不动`)
    : bad(`20d 翻转口径不对：nd1=${JSON.stringify([nd1.kind, nd1.handled, nd1.state, nd1sw.on, nd1cb.on])} nd2=${JSON.stringify([nd2.handled, nd2.state])} nd3=${JSON.stringify([nd3.handled, nd3.state])}`);

  // 20e 未知段保留：库不替宿主删段（dispatch 回包没有 rejected 字段，只看 state 与盒数）
  const uSrc = 'Column { id: "root", spacing: 8 }\nText { id: "t", parent_id: "root", text: "一句话" }';
  const u1 = JSON.parse(lumen_dispatch(uSrc, 'foo=bar', -1, -1));
  const u2 = JSON.parse(lumen_dispatch(uSrc, 'weird=1;hidden=nope', -1, -1));
  (u1.state === 'foo=bar' && u1.boxes.length === 2
    && u2.state.includes('hidden=nope') && u2.state.includes('weird=1')
    && u2.boxes.length === 2)
    ? ok(`20e 未知段原样保留："foo=bar" 回包不变；与已知段混排都在（${u2.state}）`)
    : bad(`20e 未知段被吞：${JSON.stringify([u1.state, u1.boxes.length, u2.state, u2.boxes.length])}`);

  // 20f 脏 state 往返归一：encode(parse(x)) 必须幂等，且真语料 on 仍全 false
  const dirty = 'value=a:1;weird=2;checked=cb,cb;hidden=h1;selected=s1;scroll=g:9';
  const once = JSON.parse(lumen_dispatch(uSrc, dirty, -1, -1)).state;
  const twice = JSON.parse(lumen_dispatch(uSrc, once, -1, -1)).state;
  let fBad = 0, fBoxes = 0, fOn = [];
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    fBoxes += r.boxes.length;
    if (r.rejected !== 0) fBad += 1;
    for (const b of r.boxes) if (b.on !== false) fOn.push(`${c.name}:${b.id}`);
  }
  (once === twice && once.includes('checked=cb,sw') === false && once.split('checked=cb').length === 2
    && once.indexOf('hidden=h1') < once.indexOf('selected=s1')
    && once.indexOf('selected=s1') < once.indexOf('checked=cb')
    && fBad === 0 && fBoxes === nativeBoxes && fOn.length === 0)
    ? ok(`20f 脏 state 归一幂等 + 真语料 11 屏 0 拒绝 ${fBoxes} 盒 on 全 false（归一="${once}"）`)
    : bad(`20f 归一不稳或误伤真语料：once="${once}" twice="${twice}" rejectedScreens=${fBad} boxes=${fBoxes} on=${JSON.stringify(fOn).slice(0, 160)}`);

  // ===== 第 21 段：M2-M `on_change` 执行 + `enabled` 变成状态 =====
  // 这一段钉的是「一个控件改另一个控件」——M0 起所有段都没有的能力。
  // 判据纪律（E55/E59）：判差异用**控制变量**并断言差异键集合恰好等于目标字段；
  // 判 state 用带段名的完整 token，不数裸出现次数；全部走 dispatch 真链路。

  // 21a 控制变量（state 侧）：同一份声明，只改 state 里有没有 disabled 段，
  //     两盒差异必须**恰好只在 en**——19a 钉的是声明侧，这里钉运行侧。
  const disBoxes = (state) => JSON.parse(lumen_dispatch([
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Button { id: "b", parent_id: "root", label: "同一句话" }',
  ].join('\n'), state, -1, -1));
  const dOn = disBoxes('').boxes.find((b) => b.id === 'b');
  const dOff = disBoxes('disabled=b').boxes.find((b) => b.id === 'b');
  const dKeys = Object.keys(dOn).filter((k) => JSON.stringify(dOn[k]) !== JSON.stringify(dOff[k]));
  (dOn.en === true && dOff.en === false && dKeys.length === 1 && dKeys[0] === 'en')
    ? ok(`21a 控制变量：只改 disabled 段，两盒只有 en 不同（差异键=${dKeys.join(',')}）`)
    : bad(`21a 差异不止 en 或 disabled 段无效：${JSON.stringify([dOn.en, dOff.en, dKeys]).slice(0, 260)}`);

  // 21b on_change 真执行：勾一下同意，提交按钮从禁用变可用。
  //     这是本段唯一的「业务价值」判据——没有它，整个 on_change 可以写成空函数。
  const ocSrc = [
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Checkbox { id: "agree", parent_id: "root", label: "我同意", on_change: "enable:submit" }',
    'Button { id: "submit", parent_id: "root", label: "提交", enabled: false }',
  ].join('\n');
  const ocR = JSON.parse(lumen_render(ocSrc));
  const ocB = JSON.parse(lumen_dispatch(ocSrc, ocR.state, 12 + 8, 12 + 16));
  const ocSubmit = ocB.boxes.find((b) => b.id === 'submit');
  (!ocSubmit
    ? bad(`21b 目标盒 submit 根本不存在：rejected=${ocR.rejected}`)
    : ocR.state === 'disabled=submit' && ocB.state === 'checked=agree'
    && ocSubmit.en === true && ocB.handled === true)
    ? ok(`21b on_change 真执行：勾一下 submit.en=true（首帧="${ocR.state}" 回包="${ocB.state}"）`)
    : bad(`21b on_change 没生效：${JSON.stringify([ocR.state, ocB.state, ocSubmit && ocSubmit.en, ocB.handled])}`);

  // 21c 顺序：blocker 在 toggle 与 on_change 之前——禁用的开关点了，副作用不许跑。
  const blkSrc = [
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Checkbox { id: "agree", parent_id: "root", label: "我同意", enabled: false, on_change: "enable:submit" }',
    'Button { id: "submit", parent_id: "root", label: "提交", enabled: false }',
  ].join('\n');
  const blkR = JSON.parse(lumen_render(blkSrc));
  const blkB = JSON.parse(lumen_dispatch(blkSrc, blkR.state, 12 + 8, 12 + 16));
  (blkR.state === 'disabled=submit,agree' || blkR.state === 'disabled=agree,submit')
    && blkB.blocked === true && blkB.handled === false
    && blkB.state === blkR.state
    && (blkB.boxes.find((b) => b.id === 'submit') || { en: null }).en === false
    ? ok(`21c 禁用优先：blocked=true 且 on_change 没跑（state 原样="${blkB.state}"）`)
    : bad(`21c 禁用开关的副作用漏跑了：${JSON.stringify([blkR.state, blkB.blocked, blkB.handled, blkB.state])}`);

  // 21d on_change 幂等：连点两次，state 与 en 必须稳定（不抖）。
  //     口径说明（E68）：schema 里 on_change 只有**一条**动作串，无法「勾上 disable / 取消 enable」，
  //     所以这里钉的是「重复点击不许产生漂移」——能抓住「每次点击随机翻转」这类错。
  const oc2Src = [
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Checkbox { id: "agree", parent_id: "root", label: "我同意", on_change: "disable:submit" }',
    'Button { id: "submit", parent_id: "root", label: "提交" }',
  ].join('\n');
  const oc2a = JSON.parse(lumen_dispatch(oc2Src, '', 12 + 8, 12 + 16));
  const oc2b = JSON.parse(lumen_dispatch(oc2Src, oc2a.state, 12 + 8, 12 + 16));
  const oc2en = (oc2b.boxes.find((b) => b.id === 'submit') || { en: null }).en;
  (oc2a.state === 'checked=agree;disabled=submit' && oc2b.state === 'disabled=submit' && oc2en === false)
    ? ok(`21d on_change 幂等：第一次 "${oc2a.state}"，取消勾选后副作用仍在（"${oc2b.state}"，en 仍 false）`)
    : bad(`21d 连点两次漂移：${JSON.stringify([oc2a.state, oc2b.state, oc2en])}`);

  // 21e 真语料零副作用：11 屏 0 拒绝、盒数与 native 一致、无一个 en=false（语料零 enabled:false），
  //     且 state 里没有 disabled 段——本段不许在真语料上凭空造出禁用。
  let eBad = 0, eBoxes = 0, eOff = [], eDis = [];
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    eBoxes += r.boxes.length;
    if (r.rejected !== 0) eBad += 1;
    if (r.state.includes('disabled=')) eDis.push(c.name);
    for (const b of r.boxes) if (b.en === false) eOff.push(`${c.name}:${b.id}`);
  }
  (eBad === 0 && eBoxes === nativeBoxes && eOff.length === 0 && eDis.length === 0)
    ? ok(`21e 真语料零副作用：11 屏 0 拒绝 ${eBoxes} 盒 0 个 en=false、0 个 disabled 段`)
    : bad(`21e 真语料被本段污染：${JSON.stringify([eBad, eBoxes, eOff.slice(0, 6), eDis.slice(0, 6)])}`);

  // 21f 版本一致：render 回包的 version 必须等于契约 apiVersion。
  //     这里**读契约比**、不硬写版本号。M2-Q 顺手把 22f/24f 的硬写也清了——
  //     硬写守卫每 bump 一次要改 N 处，漏改的代价是「门禁红但代码对」。
  //     且 state 段的顺序是 hidden→selected→checked→disabled→scroll→value→drag。
  const vR = JSON.parse(lumen_render([
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Checkbox { id: "cb", parent_id: "root", label: "甲", checked: true }',
    'Button { id: "b", parent_id: "root", label: "乙", enabled: false }',
  ].join('\n')));
  const vKeys = ['hidden=', 'selected=', 'checked=', 'disabled='];
  let vPos = -1, vOrder = true;
  for (const k of vKeys) {
    const p = vR.state.indexOf(k);
    if (p >= 0) {
      if (p < vPos) vOrder = false;
      vPos = p;
    }
  }
  (vR.version === JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8')).apiVersion &&
    vR.state === 'checked=cb;disabled=b' && vOrder)
    ? ok(`21f 版本与段序：version=${vR.version} state="${vR.state}"（段序合规）`)
    : bad(`21f 版本或段序不对：${JSON.stringify([vR.version, vR.state, vOrder])}`);


// ── 第 22 段：M2-N `ProgressBar.prog`（盒表里的进度千分比）──────────────
// 这一族要防的具体事故：`prog` 存在、但绘制层自己再算一次比例；
// 或者 `total` 缺省时按 0 处理（最直觉的写法被画成空槽）。
// 每一条都必须在「对象真的存在」的前提下断言（E70：取不到对象要自己报红，
// 不许在这里解引用 undefined 崩掉——崩了红行数是 0，等于变异没被抓到）。

function progOf(json, id) {
  const r = JSON.parse(json);
  const b = r.boxes.find((x) => x.id === id);
  return b ? b.prog : null;
}
function boxOf(json, id) {
  const r = JSON.parse(json);
  return r.boxes.find((x) => x.id === id) || null;
}
const pSrc = (v, t) =>
  [
    'Column { id: "root", spacing: 8, padding: 12 }',
    `ProgressBar { id: "p", parent_id: "root", value: ${v}${t === null ? '' : `, total: ${t}`} }`,
  ].join('\n');

// 22a 控制变量：只改 value，差异键集合恰好 ["prog"]——钉「prog 只影响自己，不动布局」。
{
  const a = boxOf(lumen_render(pSrc(20, 100)), 'p');
  const b = boxOf(lumen_render(pSrc(80, 100)), 'p');
  if (!a || !b) {
    bad('22a 目标盒 p 不存在：本段判据失效');
  } else {
    const diff = Object.keys(a).filter((k) => JSON.stringify(a[k]) !== JSON.stringify(b[k]));
    diff.length === 1 && diff[0] === 'prog' && a.prog === 200 && b.prog === 800
      ? ok(`22a 控制变量：只改 value，差异键恰好 ["prog"]（${a.prog} vs ${b.prog}）`)
      : bad(`22a 差异键或值不对：${JSON.stringify([diff, a.prog, b.prog])}`);
  }
}

// 22b `total` 三态：不写按 100、写 0 给 0、value>total 钳 1000。
{
  const noTotal = progOf(lumen_render(pSrc(60, null)), 'p');
  const zeroTotal = progOf(lumen_render(pSrc(60, 0)), 'p');
  const over = progOf(lumen_render(pSrc(100, 40)), 'p');
  noTotal === 600 && zeroTotal === 0 && over === 1000
    ? ok(`22b total 三态：缺省=600、total:0=0、越界=1000`)
    : bad(`22b total 三态不对：${JSON.stringify([noTotal, zeroTotal, over])}`);
}

// 22c 非 ProgressBar 恒 0（含 Slider：它可交互，值归 state 不归声明）。
{
  const doc = lumen_render(
    [
      'Column { id: "root", spacing: 8, padding: 12 }',
      'Button { id: "b", parent_id: "root", label: "确定" }',
      'Text { id: "t", parent_id: "root", text: "说明" }',
      'Slider { id: "s", parent_id: "root", min: 0, max: 100, value: 50 }',
    ].join('\n'),
  );
  const got = ['root', 'b', 't', 's'].map((id) => progOf(doc, id));
  got.every((v) => v === 0)
    ? ok(`22c 非 ProgressBar 恒 0：${JSON.stringify(got)}（含 Slider）`)
    : bad(`22c 有非 ProgressBar 拿到了非 0：${JSON.stringify(got)}`);
}

// 22d 真语料零污染：11 屏全部盒 prog 都是 0（语料零 ProgressBar）。
{
  let bads = [], total = 0;
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    for (const b of r.boxes) {
      total += 1;
      if (b.prog !== 0) bads.push(`${c.name}:${b.id}=${b.prog}`);
    }
  }
  bads.length === 0 && total === nativeBoxes
    ? ok(`22d 真语料零污染：11 屏 ${total} 盒 prog 全 0`)
    : bad(`22d 真语料被污染：${JSON.stringify([total, bads.slice(0, 6)])}`);
}

// 22e `prog` 不参与布局：三态下 box 的几何逐字节相同。
{
  const g = (v) => {
    const b = boxOf(lumen_render(pSrc(v, 100)), 'p');
    return b ? [b.x, b.y, b.w, b.h] : null;
  };
  const a = g(0), b = g(50), c = g(100);
  a && b && c && JSON.stringify(a) === JSON.stringify(b) && JSON.stringify(b) === JSON.stringify(c)
    ? ok(`22e 布局不受 prog 影响：几何 ${JSON.stringify(a)} 三态相同`)
    : bad(`22e prog 动了布局：${JSON.stringify([a, b, c])}`);
}

// 22f 字段序：`prog` 在 `on` 之后、`frac` 在 `prog` 之后（顺序读契约，不硬写下标），
//     且整条盒形状必须与契约逐字段一致；版本与契约一致。
{
  const doc = lumen_render(pSrc(50, 100));
  const shape = shapeOk(doc);
  const orderOk = fieldBefore('on', 'prog') && fieldBefore('prog', 'frac');
  // M2-Q：**不再硬写版本号**。硬写的守卫每 bump 一次就要改一处，
  // 漏改的代价是「门禁红但代码对」——比不写守卫更坏。版本一致性由「runtime == 契约」表达。
  const vCtr = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8')).apiVersion;
  const vOk = JSON.parse(doc).version === vCtr;
  shape && orderOk && vOk
    ? ok(`22f 字段序与版本：on→prog→frac（按契约序）；盒 ${ctrFields.length} 字段全等；version=${vCtr} == 契约`)
    : bad(`22f 字段序或版本不对：${JSON.stringify([shape, orderOk, vOk])}`);
}

// 22g canvas 侧必须引用盒里的 `prog`。
//     为什么需要这条：`check_paint` 只验 Pillow 侧像素，canvas 侧（真渲染）若把比例写死，
//     live.html 上肉眼看仍然「对」——但 `value` 又变成没人读。这条是**源码审计**，
//     比像素判据弱（改个变量名就骗过去），但它是目前唯一能区分「读 prog」与「写死」的判据，
//     缺了它 MUT-7 就是 MISS（已实测：单独跑 canvas 写死 0.4，全部门禁绿）。
{
  const js = readFileSync(join(root, 'assets/render/lumen_canvas.js'), 'utf8');
  const i = js.indexOf("case 'ProgressBar'");
  let okv = false, body = '(未找到 ProgressBar 分支)';
  if (i >= 0) {
    const j = js.indexOf('return', i);
    body = js.slice(i, j < 0 ? i + 400 : j);
    okv = body.includes('b.prog');
  }
  okv
    ? ok('22g canvas 侧进度比例读 b.prog（源码审计）')
    : bad(`22g canvas 侧把进度比例写死了：${body.replace(/\s+/g, ' ').slice(0, 140)}`);
}


// ---------------- 23 M2-O：tone4 接入（ProgressBar / Badge） ----------------
// tone 是「颜色角色」不是声明枚举。这一段的判据要同时钉住四件事：
// ① 盒表真随声明变；② 缺省与 schema default 一致；③ 两侧色表逐值相同；④ 绘制层不认声明枚举。
const tSrc = (kind, extra) => [
  'Column { id: "root", spacing: 8, padding: 16 }',
  `${kind} { id: "t", parent_id: "root"${extra} }`,
].join('\n');
const toneOf = (doc) => {
  const b = boxOf(doc, 't');
  return b ? b.tone : '(no box)';
};
const ROLE = ['primary', 'secondary', 'ghost', 'neutral', 'warning', 'danger'];

// 23a 控制变量：只改 tone，差异键集合恰好 ["tone"]——钉「tone 只影响自己，不动布局」。
{
  const a = boxOf(lumen_render(tSrc('ProgressBar', ', value: 40')), 't');
  const b = boxOf(lumen_render(tSrc('ProgressBar', ', value: 40, tone: Danger')), 't');
  if (!a || !b) {
    bad('23a 目标盒 t 不存在：本段判据失效');
  } else {
    const diff = Object.keys(a).filter((k) => JSON.stringify(a[k]) !== JSON.stringify(b[k]));
    diff.length === 1 && diff[0] === 'tone' && a.tone === 'primary' && b.tone === 'danger'
      ? ok(`23a 控制变量：只改 tone，差异键恰好 ["tone"]（${a.tone} vs ${b.tone}）`)
      : bad(`23a 差异键或值不对：${JSON.stringify([diff, a.tone, b.tone])}`);
  }
}

// 23b ProgressBar 四态 + 缺省 primary（原来填充恒蓝，缺省必须还是蓝）。
{
  const got = [
    toneOf(lumen_render(tSrc('ProgressBar', ''))),
    toneOf(lumen_render(tSrc('ProgressBar', ', tone: Primary'))),
    toneOf(lumen_render(tSrc('ProgressBar', ', tone: Neutral'))),
    toneOf(lumen_render(tSrc('ProgressBar', ', tone: Warning'))),
    toneOf(lumen_render(tSrc('ProgressBar', ', tone: Danger'))),
  ];
  JSON.stringify(got) === JSON.stringify(['primary', 'primary', 'neutral', 'warning', 'danger'])
    ? ok(`23b ProgressBar tone 四态与缺省：${JSON.stringify(got)}`)
    : bad(`23b ProgressBar tone 不对：${JSON.stringify(got)}`);
}

// 23c Badge 四态 + 缺省 danger（原来底色恒 #ef4444，缺省必须还是那个红）。
{
  const got = [
    toneOf(lumen_render(tSrc('Badge', ', text: "3"'))),
    toneOf(lumen_render(tSrc('Badge', ', text: "3", tone: Primary'))),
    toneOf(lumen_render(tSrc('Badge', ', text: "3", tone: Neutral'))),
    toneOf(lumen_render(tSrc('Badge', ', text: "3", tone: Warning'))),
  ];
  JSON.stringify(got) === JSON.stringify(['danger', 'primary', 'neutral', 'warning'])
    ? ok(`23c Badge tone 四态与缺省：${JSON.stringify(got)}`)
    : bad(`23c Badge tone 不对：${JSON.stringify(got)}`);
}

// 23d 非 tone 组件恒空串；越域写法由闸门整行拒（E1a），所以绘制侧不做越域校验。
{
  const empties = ['Text|, text: "a"', 'Card|, title: "c"', 'Checkbox|, label: "k"'].map((x) => {
    const [k, e] = x.split('|');
    return toneOf(lumen_render(tSrc(k, e)));
  });
  const rej = [
    lumen_render(tSrc('Button', ', label: "x", tone: Warning')),
    lumen_render(tSrc('ProgressBar', ', variant: Ghost')),
    lumen_render(tSrc('Badge', ', text: "1", variant: Ghost')),
  ].map((d) => (JSON.parse(d).diags || []).filter((g) => g.code === 'E1a').length);
  const emptyOk = empties.every((t) => t === '');
  const rejOk = JSON.stringify(rej) === JSON.stringify([1, 1, 1]);
  emptyOk && rejOk
    ? ok(`23d 非 tone 组件恒空串、越域被 E1a 整行拒：${JSON.stringify([empties, rej])}`)
    : bad(`23d 空串或越域拒绝不对：${JSON.stringify([empties, rej])}`);
}

// 23e 缺省必须等于 schema 的 default（E75）。
// 少了这一条，schema 的 default 就只是文档——两边各改各的没人管。
{
  const schema = JSON.parse(readFileSync(join(root, 'schema', 'lumen-schema.json'), 'utf8'));
  const want = {};
  for (const c of schema.components) {
    for (const f of c.fields) {
      if (f.name === 'tone' && f.default) want[c.name] = String(f.default).toLowerCase();
    }
  }
  const got = {};
  for (const kind of ['ProgressBar', 'Badge']) {
    got[kind] = toneOf(lumen_render(tSrc(kind, kind === 'Badge' ? ', text: "1"' : '')));
  }
  const same = Object.keys(want).length === 2 && Object.keys(want).every((k) => want[k] === got[k]);
  same
    ? ok(`23e 缺省 == schema default：${JSON.stringify(want)}`)
    : bad(`23e 缺省与 schema default 不一致：schema=${JSON.stringify(want)} 盒表=${JSON.stringify(got)}`);
}

// 23f 两侧色表逐值相同：canvas 的 TONE 与 Pillow 的 TONE 必须同一组颜色。
// 两侧各写一张表是必须的（一个跑在浏览器、一个跑在 Pillow），但值必须相等，否则
// 「同一份声明在两端长得一样」就成了各自的巧合。
{
  const js = readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8');
  const py = readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8');
  const jsPrimary = (js.match(/PRIMARY\s*=\s*'(#[0-9a-fA-F]{6})'/) || [])[1];
  const pyPrimary = (py.match(/^PRIMARY = \((\d+), (\d+), (\d+)\)/m) || []).slice(1).map(Number);
  const hex2rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const jsTone = {};
  const jsBlk = ((js.match(/TONE = \{([^}]*)\}/) || [])[1] || '').replace(/'/g, '');
  for (const m of jsBlk.matchAll(/(\w+):\s*(#[0-9a-fA-F]{6}|PRIMARY)/g)) {
    jsTone[m[1]] = m[2] === 'PRIMARY' ? hex2rgb(jsPrimary) : hex2rgb(m[2]);
  }
  const pyTone = {};
  const pyBlk = (py.match(/TONE = \{([\s\S]*?)\n\}/) || [])[1] || '';
  for (const m of pyBlk.matchAll(/"(\w+)":\s*(?:PRIMARY|\((\d+), (\d+), (\d+)\))/g)) {
    pyTone[m[1]] = m[2] ? [Number(m[2]), Number(m[3]), Number(m[4])] : pyPrimary;
  }
  const keys = Object.keys(jsTone).sort();
  const same =
    keys.length === 4 &&
    JSON.stringify(keys) === JSON.stringify(Object.keys(pyTone).sort()) &&
    keys.every((k) => JSON.stringify(jsTone[k]) === JSON.stringify(pyTone[k]));
  same
    ? ok(`23f 两侧色表逐值相同：${keys.map((k) => `${k}=rgb(${jsTone[k]})`).join(' ')}`)
    : bad(`23f 两侧色表不一致：canvas=${JSON.stringify(jsTone)} pillow=${JSON.stringify(pyTone)}`);
}

// 23g 真语料零污染：11 屏所有盒的 tone 必须在角色集内；Badge/ProgressBar 之外必须空串。
{
  let bads = [], total = 0, colored = 0;
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    for (const b of r.boxes) {
      total += 1;
      const okRole = b.tone === '' || ROLE.includes(b.tone);
      const okKind = b.kind === 'Button' || b.kind === 'ProgressBar' || b.kind === 'Badge'
        ? true
        : b.tone === '';
      if (!okRole || !okKind) bads.push(`${c.name}:${b.kind}#${b.id}=${JSON.stringify(b.tone)}`);
      if (b.tone !== '') colored += 1;
    }
  }
  bads.length === 0 && total === nativeBoxes
    ? ok(`23g 真语料零污染：11 屏 ${total} 盒 tone 全在角色集内（有值的 ${colored} 个全在 Button/ProgressBar/Badge 上）`)
    : bad(`23g 真语料被污染：${JSON.stringify([total, bads.slice(0, 6)])}`);
}

// 23h 源码审计（E76）：组件声明枚举的大写拼写不得出现在两侧绘制里。
// 绘制层只许认颜色角色（小写 primary/secondary/…）；一旦出现 `case 'Warning'` 这种，
// 就是把声明枚举漏进了绘制层——ADR-008 那层隔离就破了。弱判据，但能挡住最常见的退化。
{
  const js = readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8');
  const py = readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8');
  // 只看绘制分支内部（不审 schema/闸门那边的合理出现）
  const decl = ['Secondary', 'Ghost', 'Neutral', 'Warning'];
  const hitJs = decl.filter((w) => new RegExp(`['"]${w}['"]`).test(js));
  const hitPy = decl.filter((w) => new RegExp(`['"]${w}['"]`).test(py));
  hitJs.length === 0 && hitPy.length === 0
    ? ok(`23h 绘制层不含声明枚举（E76 弱判据）`)
    : bad(`23h 绘制层出现声明枚举：canvas=${JSON.stringify(hitJs)} pillow=${JSON.stringify(hitPy)}`);
}


// 23i / 23j canvas 侧必须真读盒里的 `tone`（源码审计）。
// 这一条是**弱判据**：改个变量名就能骗过去。但它目前是唯一能区分
// 「canvas 读了 tone」与「canvas 写死颜色」的东西——像素级的 canvas 断言还没有，
// 那件事要等「两侧渲染一致性」一起做（headless Chrome 里读 canvas 像素回传）。
// 没有它的话，canvas 写死颜色时 8 道门禁全绿（M2-N 的 MUT-7 就是这么漏的）。
{
  const js = readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8');
  const badgeBody = (js.match(/case 'Badge':([\s\S]*?);\s*return;/) || [])[1] || '';
  const progIdx = js.indexOf("case 'ProgressBar'");
  const progBody = progIdx < 0 ? '' : js.slice(progIdx, js.indexOf('return;', progIdx));
  const bOk = /b\.tone/.test(badgeBody);
  const pOk = /b\.tone/.test(progBody);
  bOk && pOk
    ? ok('23i/23j canvas 侧 Badge 与 ProgressBar 都读 b.tone（源码审计，弱判据）')
    : bad(`23i/23j canvas 侧没用 b.tone：Badge=${bOk} ProgressBar=${pOk}；` +
        `Badge 体=${badgeBody.replace(/\s+/g, ' ').slice(0, 90)} ` +
        `ProgressBar 体=${progBody.replace(/\s+/g, ' ').slice(0, 110)}`);
}

// ---------------- 24 M2-P：Slider.value 真参与绘制（frac） ----------------
// `frac` 是 Slider 的**位置**千分比，与 ProgressBar 的 `prog`（进度千分比）并列但不同源：
// prog 归 total，frac 归 min/max。这一段的判据要钉住五件事：
// ① 盒表真随 value 变；② min/max 真参与（不是把 value 当千分比用）；③ 退化区间不崩；
// ④ 缺省与 schema `default` 一致（E75 的第二个载体）；⑤ 与 prog 互不污染（E78）。
const sSrc = (extra) => [
  'Column { id: "root", spacing: 8, padding: 16 }',
  `Slider { id: "t", parent_id: "root"${extra} }`,
].join('\n');
const fracOf = (doc) => {
  const b = boxOf(doc, 't');
  return b ? b.frac : null;
};
// 与 MoonBit `frac_of` 同口径的参考实现：两端先钳死，再 half-up 四舍五入。
// 只用来算「按 schema default 应该得到多少」，不作为实现来源（实现必须是 MoonBit 那支）。
const fOf = (v, lo, hi) => (hi <= lo ? 0 : v <= lo ? 0 : v >= hi ? 1000 : Math.round(((v - lo) * 1000) / (hi - lo)));

// 24a 控制变量：只改 value，差异键集合恰好 ["frac"]——钉「frac 只影响自己，不动布局」。
{
  const a = boxOf(lumen_render(sSrc(', value: 0')), 't');
  const b = boxOf(lumen_render(sSrc(', value: 60')), 't');
  if (!a || !b) {
    bad('24a 目标盒 t 不存在：本段判据失效');
  } else {
    const diff = Object.keys(a).filter((k) => JSON.stringify(a[k]) !== JSON.stringify(b[k]));
    diff.length === 1 && diff[0] === 'frac' && a.frac === 0 && b.frac === 600
      ? ok(`24a 控制变量：只改 value，差异键恰好 ["frac"]（${a.frac} vs ${b.frac}）`)
      : bad(`24a 差异键或值不对：${JSON.stringify([diff, a.frac, b.frac])}`);
  }
}

// 24b 三态 + 缺省：不写 == value:0 == min（左端），不是中点。
//     原来拇指写死在 x + w/2，所以「缺省 500」才是改动前的像素——但那是假的：
//     一个没写 value 的滑块没有位置可言，落在左端才是它的语义。语料零 Slider（24g），
//     所以这个选择不动任何已有屏幕的像素。
{
  const got = [
    fracOf(lumen_render(sSrc(''))),
    fracOf(lumen_render(sSrc(', value: 0'))),
    fracOf(lumen_render(sSrc(', value: 50'))),
    fracOf(lumen_render(sSrc(', value: 100'))),
  ];
  JSON.stringify(got) === JSON.stringify([0, 0, 500, 1000])
    ? ok(`24b 三态与缺省：不写=0、0=0、50=500、100=1000`)
    : bad(`24b 三态不对：${JSON.stringify(got)}`);
}

// 24c min/max 真参与：value 是**刻度值**不是千分比。
//     若实现偷懒把 value 当千分比，`min:0 max:1000 value:500` 仍是 500（看不出），
//     但 `min:20 max:80 value:50` 会算成 50 而不是 500——这一条专门区分这两种实现。
{
  const got = [
    fracOf(lumen_render(sSrc(', min: 0, max: 1000, value: 500'))),
    fracOf(lumen_render(sSrc(', min: 20, max: 80, value: 50'))),
    fracOf(lumen_render(sSrc(', min: 20, max: 80, value: 20'))),
    fracOf(lumen_render(sSrc(', min: 20, max: 80, value: 80'))),
  ];
  JSON.stringify(got) === JSON.stringify([500, 500, 0, 1000])
    ? ok(`24c min/max 真参与：0..1000@500=500、20..80@50=500、@20=0（左端是 min 不是 0）、@80=1000`)
    : bad(`24c min/max 没参与或口径不对：${JSON.stringify(got)}`);
}

// 24d 退化区间不许崩、不许当满格：max==min、max<min 都给 0。
{
  const got = [
    fracOf(lumen_render(sSrc(', min: 100, max: 100, value: 50'))),
    fracOf(lumen_render(sSrc(', min: 200, max: 50, value: 100'))),
    fracOf(lumen_render(sSrc(', min: 100, max: 100, value: 100'))),
  ];
  JSON.stringify(got) === JSON.stringify([0, 0, 0])
    ? ok(`24d 退化区间给 0：max==min / max<min 都不崩不当满格`)
    : bad(`24d 退化区间处理不对：${JSON.stringify(got)}`);
}

// 24e 缺省对齐 schema `default`（E75 的第二个载体）。
//     为什么要这条：`min/max/value` 的缺省在 MoonBit 里是**硬编码**（0/100/0），
//     schema 里也写了一份 `default`。两份一旦漂移，「缺省」就有两个真相。
//     M2-O 的 23e 只覆盖了 `tone`；这里把 Slider 的三条 default 也钉上：
//     期望值**从 schema 读出来算**，不是在本文件里重写 100。
{
  const sc = JSON.parse(readFileSync(join(root, 'schema', 'lumen-schema.json'), 'utf8'));
  const sf = (sc.components.find((c) => c.name === 'Slider') || { fields: [] }).fields;
  const dflt = {};
  for (const f of sf) if (f.default !== undefined) dflt[f.name] = f.default;
  const have = ['min', 'max', 'value'].every((k) => typeof dflt[k] === 'number');
  const exp0 = have ? fOf(dflt.value, dflt.min, dflt.max) : -1;
  const exp50 = have ? fOf(50, dflt.min, dflt.max) : -1;
  const got0 = fracOf(lumen_render(sSrc('')));
  const got50 = fracOf(lumen_render(sSrc(', value: 50')));
  have && got0 === exp0 && got50 === exp50
    ? ok(`24e 缺省与 schema default 一致：min=${dflt.min} max=${dflt.max} value=${dflt.value} → ${got0} / 50→${got50}`)
    : bad(`24e 缺省与 schema default 漂移：schema=${JSON.stringify(dflt)} 期望=[${exp0},${exp50}] 实得=[${got0},${got50}]`);
}

// 24f 字段序与版本：`frac` 紧随 `prog`，且 `frac` 之后只剩契约里排在它后面的字段
//     （M2-W 加了 `mask`，所以这里**不许**再假定 `frac` 是收尾）；version 与契约一致。
{
  const doc = lumen_render(sSrc(', value: 50'));
  const shape = shapeOk(doc);
  const orderOk = fieldBefore('prog', 'frac');
  const vDoc = JSON.parse(doc).version;
  const vCtr = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8')).apiVersion;
  shape && orderOk && vDoc === vCtr
    ? ok(`24f 字段序与版本：frac 紧随 prog（收尾字段=${lastField()}）；version=${vDoc} == 契约`)
    : bad(`24f 字段序或版本不对：${JSON.stringify([shape, orderOk, vDoc, vCtr])}`);
}

// 24g 与 `prog` 互不污染（E78）：同屏 ProgressBar(value:40) + Slider(value:90)，
//     各自的千分比只落在自己字段上；真语料盒数与 native 一致、frac 全 0。
{
  const both = [
    'Column { id: "root", spacing: 8, padding: 16 }',
    'ProgressBar { id: "p", parent_id: "root", value: 40 }',
    'Slider { id: "t", parent_id: "root", value: 90 }',
  ].join('\n');
  const r = JSON.parse(lumen_render(both));
  const pb = r.boxes.find((b) => b.id === 'p');
  const sb = r.boxes.find((b) => b.id === 't');
  const pair =
    pb && sb ? [pb.prog, pb.frac, sb.prog, sb.frac] : [];
  let total = 0, dirty = 0;
  for (const c of corpus) {
    for (const b of JSON.parse(lumen_render(c.source)).boxes) {
      total += 1;
      if (b.frac !== 0) dirty += 1;
    }
  }
  JSON.stringify(pair) === JSON.stringify([400, 0, 0, 900]) && total === nativeBoxes && dirty === 0
    ? ok(`24g 与 prog 互不污染：p.prog=400/p.frac=0、s.prog=0/s.frac=900；语料 ${total} 盒 frac 全 0`)
    : bad(`24g 字段串味或语料被污染：${JSON.stringify([pair, total, dirty])}`);
}

// 24h 四舍五入 half-up（E79）：max:16 value:1 → 62.5 → 63。
//     银行家舍入（Python round / 四舍六入五取偶）会给 62——这正是 Pillow 侧
//     不能用 round()、必须用整数算术 (w*f+500)//1000 的原因。这条钉 MoonBit 侧的口径。
{
  const got = [
    fracOf(lumen_render(sSrc(', min: 0, max: 16, value: 1'))),
    fracOf(lumen_render(sSrc(', min: 0, max: 16, value: 15'))),
    fracOf(lumen_render(sSrc(', min: 0, max: 3, value: 1'))),
  ];
  JSON.stringify(got) === JSON.stringify([63, 938, 333])
    ? ok(`24h half-up 舍入：1/16=62.5→63、15/16=937.5→938、1/3=333`)
    : bad(`24h 舍入口径不对（银行家舍入会给 62）：${JSON.stringify(got)}`);
}

// 24i state 的 `value` 段能推动 frac（`with_values` 从 TextField 扩到 Slider）。
//     没有这一支，拖动段落地时要再改一次布局；有了它，拖动只需往 value 段写数。
{
  const st = lumen_dispatch(sSrc(', value: 10'), 'value=t:70', -1, -1);
  const sb = JSON.parse(st).boxes.find((b) => b.id === 't');
  const decl = fracOf(lumen_render(sSrc(', value: 10')));
  sb && sb.frac === 700 && decl === 100
    ? ok(`24i state 推动 frac：声明 10→100、注入 value=t:70→700`)
    : bad(`24i state 没推动 frac：${JSON.stringify([sb && sb.frac, decl])}`);
}

// 24j canvas 侧必须真读盒里的 `frac`（源码审计，弱判据）。
//     与 22g/23i 同型：像素级的 canvas 断言还没有（要等两侧渲染一致性那件事），
//     但少了这条，canvas 把拇指写死中点时门禁仍会全绿。
{
  const js = readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8');
  const i = js.indexOf("case 'Slider'");
  // 先剥注释：本段的注释里就写着「原来把拇指写死在 `x + w / 2`」，
  // 不剥的话判据会被自己的注释骗到（已实测：24j 首次跑 FAIL，原因就是注释）。
  const body = (i < 0 ? '' : js.slice(i, js.indexOf('return;', i))).replace(/\/\/[^\n]*/g, '');
  const readOk = /b\.frac/.test(body);
  const hardOk = !/x\s*\+\s*w\s*\/\s*2/.test(body);
  readOk && hardOk
    ? ok('24j canvas 侧 Slider 读 b.frac，且不再写死 x + w / 2（源码审计）')
    : bad(`24j canvas 侧 Slider 仍写死：read=${readOk} noHardcode=${hardOk}；体=${body.replace(/\s+/g, ' ').slice(0, 140)}`);
}

// ---------------- 25 M2-Q：Slider 拖动（drag 段 → 刻度值反解） ----------------
// `drag` 不是动词，是**状态段**：宿主手里有盒表，把指针位置折成「盒内千分比」写进 state，
// 库再反解成刻度值（min/max 反解 → step 吸附 → 钳位）。边界切在「几何归宿主、语义归库」（E80）。
//
// 这一段要钉七件事：
// ① 只改 `frac`、不动几何（拖动是值的变化，不是布局输入）；
// ② `step` 吸附**可见**——输入比例与最终 `frac` 允许不相等（E81）；
// ③ `min/max` 真参与反解；④ 缺省 `step=1` 与 schema `default` 一致（E75 第三载体）；
// ⑤ `drag` 覆盖 `value`（段序 value→drag）；⑥ 越界钳在解析期；⑦ 非 Slider 无效但段保留。
const dragOf = (src, state) => fracOf(lumen_dispatch(src, state, -1, -1));

// 25a 控制变量：只改 drag 的比例，差异键集合恰好 ["frac"]。
{
  const a = boxOf(lumen_dispatch(sSrc(', value: 50'), 'drag=t:200', -1, -1), 't');
  const b = boxOf(lumen_dispatch(sSrc(', value: 50'), 'drag=t:600', -1, -1), 't');
  if (!a || !b) {
    bad('25a 目标盒 t 不存在：本段判据失效');
  } else {
    const diff = Object.keys(a).filter((k) => JSON.stringify(a[k]) !== JSON.stringify(b[k]));
    diff.length === 1 && diff[0] === 'frac' && a.frac === 200 && b.frac === 600
      ? ok(`25a 控制变量：只改 drag 比例，差异键恰好 ["frac"]（${a.frac} vs ${b.frac}）`)
      : bad(`25a 差异键或值不对：${JSON.stringify([diff, a.frac, b.frac])}`);
  }
}

// 25b 比例直通（step 缺省 1）：缺省单调下比例应原样回来——但那是**算出来的相等**，
//     不是恒等搬运；25c 的吸附会证明这一点。
{
  const got = [0, 250, 500, 1000].map((f) => dragOf(sSrc(', value: 50'), `drag=t:${f}`));
  JSON.stringify(got) === JSON.stringify([0, 250, 500, 1000])
    ? ok(`25b drag 比例直通（step=1）：0/250/500/1000 → ${JSON.stringify(got)}`)
    : bad(`25b 比例直通不对：${JSON.stringify(got)}`);
}

// 25c step 吸附必须可见（E81）：输入 720 得 700、730 得 750、724 得 700（不是 720）。
//     任何「把输入比例原样写进 frac」的实现都会在 720/step5 这一行红。
{
  const src5 = sSrc(', value: 50, step: 5');
  const got = [720, 730, 724, 0, 1000].map((f) => dragOf(src5, `drag=t:${f}`));
  const src10 = sSrc(', value: 50, step: 10');
  const got10 = [720, 780].map((f) => dragOf(src10, `drag=t:${f}`));
  const snapVisible = got[0] !== 720 && got[1] !== 730 && got[2] !== 724;
  JSON.stringify(got) === JSON.stringify([700, 750, 700, 0, 1000]) &&
  JSON.stringify(got10) === JSON.stringify([700, 800]) &&
  snapVisible
    ? ok(`25c step 吸附可见：step5 720→700、730→750、724→700；step10 720→700、780→800`)
    : bad(`25c 吸附不对或不可见：got=${JSON.stringify(got)} got10=${JSON.stringify(got10)} visible=${snapVisible}`);
}

// 25d min/max 真参与反解：[0,200]@685 → 137 → 685；[10,20] step3 @500 → 15 → 吸附 16 → 600。
{
  const got = [
    dragOf(sSrc(', value: 0, min: 0, max: 200'), 'drag=t:685'),
    dragOf(sSrc(', value: 10, min: 10, max: 20, step: 3'), 'drag=t:500'),
  ];
  JSON.stringify(got) === JSON.stringify([685, 600])
    ? ok(`25d min/max 反解：[0,200]@685→685、[10,20]step3@500→600（吸附到 16）`)
    : bad(`25d min/max 没参与：${JSON.stringify(got)}`);
}

// 25e 缺省对齐 schema `default`（E75 的第三个载体）：`step` 不写必须与 `step: 1` 逐字节同盒。
{
  const sc = JSON.parse(readFileSync(join(root, 'schema', 'lumen-schema.json'), 'utf8'));
  const sl = sc.components.find((c) => c.name === 'Slider');
  const dflt = Object.fromEntries(
    sl.fields.filter((f) => f.default !== undefined).map((f) => [f.name, f.default]),
  );
  const a = boxOf(lumen_dispatch(sSrc(', value: 50'), 'drag=t:720', -1, -1), 't');
  const b = boxOf(lumen_dispatch(sSrc(', value: 50, step: 1'), 'drag=t:720', -1, -1), 't');
  const same = a && b && JSON.stringify(a) === JSON.stringify(b);
  dflt.step === 1 && dflt.min === 0 && dflt.max === 100 && same && a.frac === 720
    ? ok(`25e 缺省对齐 schema：step=${dflt.step} min=${dflt.min} max=${dflt.max}，不写 step 与 step:1 逐字节同盒`)
    : bad(`25e 缺省漂移或不同盒：dflt=${JSON.stringify(dflt)} same=${same} frac=${a && a.frac}`);
}

// 25f 段序 + 版本：`drag` 排在 `value` 之后、`unknown` 之前；版本**三个来源**必须一致——
//     runtime `lumen_version()`、契约 `apiVersion`、源码常量 `API_VERSION`。
//     只比前两个是同义反复（runtime 就返回常量），加上源码文本比对才能抓「改了常量忘了改契约」
//     （本次实测就有：契约 bump 到 1.19.0 而 22f/24f 还硬写 1.18.0，门禁先红在别处）。
{
  const st = lumen_dispatch(sSrc(', value: 50'), 'drag=t:720;foo=bar;value=x:1', -1, -1);
  const s = JSON.parse(st).state;
  const orderOk = /value=x:1;drag=t:720;foo=bar$/.test(s);
  const vCtr = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8')).apiVersion;
  const vOk = lumen_version() === vCtr;
  const apiSrc = readFileSync(join(root, 'probe', 'lumen-moon', 'cmd', 'api', 'api.mbt'), 'utf8');
  const mm = apiSrc.match(/const API_VERSION\s*:\s*String\s*=\s*"([^"]+)"/);
  const srcOk = !!mm && mm[1] === vCtr;
  orderOk && vOk && srcOk
    ? ok(`25f 段序与版本：state="${s}"；runtime/契约/源码常量三处一致 = ${vCtr}`)
    : bad(`25f 段序或版本不对：state="${s}" order=${orderOk} runtime=${lumen_version()} 契约=${vCtr} 源码=${mm && mm[1]}`);
}

// 25g drag 覆盖 value（段序 value→drag，两个书写方向都必须 drag 赢）。
{
  const got = [
    dragOf(sSrc(', value: 50'), 'value=t:10;drag=t:720'),
    dragOf(sSrc(', value: 50'), 'drag=t:720;value=t:10'),
  ];
  JSON.stringify(got) === JSON.stringify([720, 720])
    ? ok(`25g drag 覆盖 value：两个书写方向都是 720（不是 100）`)
    : bad(`25g 覆盖方向不对：${JSON.stringify(got)}`);
}

// 25h 越界钳在**解析期**：[0,1000]。断言分两层——
//     frac 落在端点上（端到端行为），且**回包 state 里的数字已被规范化**（`-1` 写回成 `0`）。
//     为什么第二层不可省：只判 frac 的话，「不钳位 + 靠后续钳位兜底」也绿——
//     那等于允许库把宿主的野值原样吐回去，宿主自己看不见输入被纠正（与 scroll 段 `0 不写` 同理）。
{
  const j1 = JSON.parse(lumen_dispatch(sSrc(', value: 50'), 'drag=t:-1', -1, -1));
  const j2 = JSON.parse(lumen_dispatch(sSrc(', value: 50'), 'drag=t:2000', -1, -1));
  const f1 = (j1.boxes.find((b) => b.id === 't') || {}).frac;
  const f2 = (j2.boxes.find((b) => b.id === 't') || {}).frac;
  f1 === 0 && f2 === 1000 && j1.state === 'drag=t:0' && j2.state === 'drag=t:1000'
    ? ok(`25h 越界钳在解析期：-1→frac 0 且 state 规范化成 drag=t:0，2000→1000`)
    : bad(`25h 越界没钳或 state 未规范化：${JSON.stringify([f1, f2, j1.state, j2.state])}`);
}

// 25k 反解必须 half-up，不许截断：`min:0 max:3` + 50% → raw = 1.5 → 2 → frac 667。
//     截断实现（`(frac*span)/1000`，丢掉 +500）会给 1 → 333。这条与 24h 同源（E79 的整数口径），
//     但载体不同：24h 钉的是 `frac_of` 的除法，这条钉 `with_drag` 的反解。
{
  const got = dragOf(sSrc(', value: 0, min: 0, max: 3'), 'drag=t:500');
  got === 667
    ? ok(`25k 反解 half-up：min0 max3 @50% → 1.5 → 2 → frac 667（截断会给 333）`)
    : bad(`25k 反解不是 half-up：frac=${got}（截断会得 333）`);
}

// 25i 非 Slider 无效但段保留：指向 Button / 不存在 id 的 drag 不改任何盒，且回包 state 里还在。
{
  const srcB = [
    'Column { id: "root", spacing: 8, padding: 16 }',
    'Button { id: "b", parent_id: "root", label: "x" }',
    'Slider { id: "t", parent_id: "root", value: 50 }',
  ].join('\n');
  const j1 = JSON.parse(lumen_dispatch(srcB, 'drag=b:200', -1, -1));
  const j2 = JSON.parse(lumen_dispatch(srcB, 'drag=zzz:200', -1, -1));
  const f1 = (j1.boxes.find((b) => b.id === 't') || {}).frac;
  const f2 = (j2.boxes.find((b) => b.id === 't') || {}).frac;
  f1 === 500 && f2 === 500 && j1.state === 'drag=b:200' && j2.state === 'drag=zzz:200'
    ? ok(`25i 非 Slider 无效且段保留：frac 仍 500，state 里 drag 原样在`)
    : bad(`25i 非 Slider 被误改或被删：${JSON.stringify([f1, f2, j1.state, j2.state])}`);
}

// 25j 拖动只改值不改布局：x/y/w/h 逐字段相同（几何不能因为拖一下就变）。
{
  const a = boxOf(lumen_dispatch(sSrc(', value: 50'), 'drag=t:0', -1, -1), 't');
  const b = boxOf(lumen_dispatch(sSrc(', value: 50'), 'drag=t:1000', -1, -1), 't');
  const geo = (o) => JSON.stringify([o.x, o.y, o.w, o.h]);
  a && b && geo(a) === geo(b) && a.frac !== b.frac
    ? ok(`25j 拖动不动几何：两端 ${geo(a)} 相同，frac ${a.frac}≠${b.frac}`)
    : bad(`25j 拖动改了布局：${geo(a)} vs ${geo(b)}`);
}

// ---------------- 26 M2-R：ListTile 两行 + 尾随（sub / tr） ----------------
// 起点是审计（`.csiv/exp_m2r_audit.mjs`）：24 条「声明收了、全链没人读」里包含
// `ListTile.subtitle` / `ListTile.trailing`，语料里 15 处声明全被丢弃（02 屏三个价格、
// 04 屏四个 `>`、05 屏 `¥189`、08 屏 `>`）。本段把「同一行的次级文字」这条链拉通：
// 高度由布局核定（E85）、盒表带 `sub`/`tr`、两侧绘制都必须跟随（E84）。
const lSrc = (extra) => [
  'Column { id: "root", spacing: 8, padding: 16 }',
  `ListTile { id: "t", parent_id: "root"${extra} }`,
];
const lRender = (extra) => lumen_render(lSrc(extra).join('\n'));
const lBox = (extra) => boxOf(lRender(extra), 't');

// 26a 控制变量：只加一行副行，差异键集合恰好 ["h","sub"]（不是「顺带改了宽度/位置」）。
{
  const a = lBox(', title: "主行"');
  const b = lBox(', title: "主行", subtitle: "副行"');
  if (!a || !b) {
    bad('26a 目标盒 t 不存在：本段判据失效');
  } else {
    const diff = Object.keys({ ...a, ...b }).filter(
      (k) => JSON.stringify(a[k]) !== JSON.stringify(b[k]),
    );
    JSON.stringify(diff) === JSON.stringify(['h', 'sub']) && a.h === 48 && b.h === 64
      ? ok(`26a 控制变量：加副行的差异键恰好 ["h","sub"]（48→64）`)
      : bad(`26a 差异键不对：${JSON.stringify(diff)}（h ${a.h}/${b.h}）`);
  }
}

// 26b 两个字段原样进盒：不截断、不改写、空格保留。
{
  const b = lBox(', title: "主行", subtitle: "¥ 189 元", trailing: "库存 12"');
  b && b.sub === '¥ 189 元' && b.tr === '库存 12'
    ? ok(`26b sub/tr 原样进盒："${b.sub}" / "${b.tr}"`)
    : bad(`26b 进盒内容被改写：${JSON.stringify(b && [b.sub, b.tr])}`);
}

// 26c 高度只由「有没有副行」决定：64 / 48；空串等于没有（不写 ≡ 写空串）。
{
  const rows = [
    lBox(', title: "主行", subtitle: "副行"').h,
    lBox(', title: "主行"').h,
    lBox(', title: "主行", subtitle: ""').h,
  ];
  JSON.stringify(rows) === JSON.stringify([64, 48, 48])
    ? ok(`26c 高度 64/48/48（有副行 / 没写 / 空串）`)
    : bad(`26c 高度不对：${JSON.stringify(rows)}`);
}

// 26d 不写 ≡ 写空串：逐字节同盒（盒表是绘制的唯一输入，逐字节同就等于像素同）。
{
  const a = lBox(', title: "主行"');
  const b = lBox(', title: "主行", subtitle: "", trailing: ""');
  a && b && JSON.stringify(a) === JSON.stringify(b)
    ? ok('26d 不写 ≡ 写空串：逐字节同盒')
    : bad(`26d 空串与不写不同盒：${JSON.stringify([a, b])}`);
}

// 26e 盒 JSON 键序 label → sub → tr → src（三者相邻：都是「这个盒要显示的字」）。
{
  const js = lRender(', title: "主", subtitle: "副", trailing: "尾"');
  const want = '"label":"主","sub":"副","tr":"尾","src":';
  js.includes(want)
    ? ok('26e 盒 JSON 键序 label→sub→tr→src')
    : bad(`26e 键序不对：${js.slice(js.indexOf('"label"'), js.indexOf('"label"') + 90)}`);
}

// 26f 契约与实现同步：契约 boxes 模板里必须出现 sub/tr，且 apiVersion 与 runtime 一致。
//     只查 runtime 是同义反复；查模板文本才能抓「加了字段忘了写契约」。
{
  const tmpl = contract.renderShape.boxes;
  const hasFields = /\{id,kind,parent,x,y,w,h,depth,label,sub,tr,src/.test(tmpl);
  const vOk = contract.apiVersion === lumen_version();
  const ruleOk = contract.dispatchRules.some((r) => r.includes('`sub`') || r.includes('`ListTile`'));
  hasFields && vOk && ruleOk
    ? ok(`26f 契约同步：boxes 模板含 sub/tr、apiVersion=${contract.apiVersion} 与 runtime 一致、有对应规则`)
    : bad(`26f 契约不同步：fields=${hasFields} ver=${contract.apiVersion}/${lumen_version()} rule=${ruleOk}`);
}

// 26g 非 ListTile 恒空串：Button 即使写了 subtitle 也拿不到内容（不假装有副行）。
{
  const b = boxOf(
    lumen_render(
      [
        'Column { id: "root", spacing: 8, padding: 16 }',
        'Button { id: "b", parent_id: "root", label: "x" }',
      ].join('\n'),
    ),
    'b',
  );
  b && b.sub === '' && b.tr === ''
    ? ok('26g 非 ListTile 恒空串')
    : bad(`26g 非 ListTile 带出了内容：${JSON.stringify(b && [b.sub, b.tr])}`);
}

// 26h 尾随不改几何：加不加 trailing，x/y/w/h 全同（尾随只影响绘制）。
{
  const a = lBox(', title: "主行", trailing: "¥ 189"');
  const b = lBox(', title: "主行"');
  const geo = (o) => JSON.stringify([o.x, o.y, o.w, o.h]);
  a && b && geo(a) === geo(b) && a.tr !== b.tr
    ? ok(`26h 尾随不改几何：${geo(a)} 相同，tr 不同`)
    : bad(`26h 尾随改了布局：${geo(a)} vs ${geo(b)}`);
}

// 26i canvas 侧必须真读盒里的 `sub`/`tr`（E84 的第三处：源码审计，弱判据）。
//     两侧各画一遍，少一侧就会「Pillow 有、浏览器没有」，而两边各自的用例都绿。
//     先剥注释：本段的注释里就写着 `b.sub`/`b.tr`，不剥会被自己的注释骗到（24j 同型教训）。
{
  const js = readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8');
  const i = js.indexOf("case 'ListTile'");
  const raw = i < 0 ? '' : js.slice(i, js.indexOf('return;', i));
  const body = raw.replace(/\/\/[^\n]*/g, '');
  const subOk = /b\.sub/.test(body);
  const trOk = /b\.tr/.test(body);
  const py = readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8');
  const pyOk = /b\.get\("sub"\)/.test(py) && /b\.get\("tr"\)/.test(py);
  subOk && trOk && pyOk
    ? ok('26i 两侧绘制都读 sub/tr（canvas 源码 + Pillow 源码）')
    : bad(`26i 有一侧没读：canvas.sub=${subOk} canvas.tr=${trOk} pillow=${pyOk}`);
}

// 26j 命中测试用新高度（E85）：同一个点 (20, y+64-6)，有副行时命中该 tile，没副行时落到祖先。
//     只断言 `h == 64` 的话，绘制层自己加压也能过——必须用命中证明「布局核真的改了占位」。
{
  const h1 = JSON.parse(lumen_hittest(lSrc(', title: "主行", subtitle: "副行"').join('\n'), 20, 74));
  const h2 = JSON.parse(lumen_hittest(lSrc(', title: "主行"').join('\n'), 20, 74));
  h1 && h2 && h1.id === 't' && h2.id !== 't'
    ? ok(`26j 命中用新高度：y=74 有副行命中 ${h1.id}、无副行命中 ${h2.id}`)
    : bad(`26j 命中没用新高度：${h1 && h1.id} vs ${h2 && h2.id}`);
}

// ===== 第 27 段：M2-S `Text.weight` / `Text.color`（API 1.21.0）=====
// 这一族的老病是「闸门认、链路不认」：`weight`/`color` 从 M0 起就在 schema 里、
// `lumen_check` 一律放行，但盒表与两侧绘制都当它们不存在。下面十条把
// 「盒里有 → 值对 → 只有 Text 吃 → 两侧都画 → 契约同步」这条链一节节钉住。

const s27Src = (extra) => [
  'Column { id: "root", spacing: 8, padding: 16 }',
  'Text { id: "t", parent_id: "root", text: "文字", size: 16' + extra + ' }',
];
const s27Obj = (extra) => {
  const d = JSON.parse(lumen_render(s27Src(extra).join('\n')));
  return d.boxes.find((b) => b.id === 't');
};
// 两个声明的盒之间「哪些键的值不同」——控制变量法：差异键集合必须**恰好**等于目标字段。
const s27Diff = (a, b) => {
  const A = s27Obj(a), B = s27Obj(b);
  return Object.keys(A).filter((k) => JSON.stringify(A[k]) !== JSON.stringify(B[k])).sort();
};

// 27a 控制变量：加 weight + color，差异键恰好 [ink, wt]，其余一概不动。
//     多出一个键就说明「补字段」顺手改了别的东西（M2-R 的 26a 同一条纪律）。
{
  const d = s27Diff('', ', weight: 700, color: Rgb(214, 48, 49)');
  d.join(',') === 'ink,wt'
    ? ok(`27a 差异键恰好 [${d.join(',')}]`)
    : bad(`27a 差异键不对：[${d.join(',')}]`);
}

// 27b 值原样进盒：wt 是 700，ink 是 #d63031（不是声明原文，也不是空串）。
{
  const b = s27Obj(', weight: 700, color: Rgb(214, 48, 49)');
  b && b.wt === 700 && b.ink === '#d63031'
    ? ok(`27b 原样进盒：wt=${b.wt} ink=${b.ink}`)
    : bad(`27b 进盒内容不对：${JSON.stringify(b && [b.wt, b.ink])}`);
}

// 27c named 在库侧解析（E87）：盒里只出现 #rrggbb，声明名一个都不许留。
{
  const a = s27Obj(', color: Named("error")');
  const b = s27Obj(', color: Named("on_surface_variant")');
  const okAll = a.ink === '#dc2626' && b.ink === '#6b7280';
  const clean = !JSON.stringify(a).includes('error') && !JSON.stringify(b).includes('Named');
  okAll && clean
    ? ok(`27c named 解析：error→${a.ink} on_surface_variant→${b.ink}，盒里无声明名`)
    : bad(`27c named 解析不对：${a.ink}/${b.ink} clean=${clean}`);
}

// 27d 解不出来就空串（不猜）：**合法的写法但解不出具体色**才走这条。
//     这条防的是「实现里给个兜底颜色」——那会让「写了但写错」看起来像是生效了。
//     M2-V 改了口径：`Named("nope")` 从「回落空串」升级为「闸门拒」（见 30d 与 A73），
//     所以这里只留仍属「合法写法、只是解不出」的那类——带引号但非 #rrggbb 的值（如 "red"）。
//     不是判据放松：那个名字的「静默」被更严的规则接管了，比回落空串强。
{
  const a = s27Obj(', color: "red"');
  const b = s27Obj(', color: "#12345"');
  a.ink === '' && b.ink === ''
    ? ok('27d 合法但解不出的色值回落空串（"red" / "#12345"）')
    : bad(`27d 未知色没回落：${JSON.stringify([a.ink, b.ink])}`);
}

// 27e Rgb/Rgba 通道：顺序 r,g,b；单通道要补前导零（48 → "30"）；Rgba 取前三通道。
{
  const a = s27Obj(', color: Rgb(214, 48, 49)');
  const b = s27Obj(', color: Rgba(214, 48, 49, 0.5)');
  const c = s27Obj(', color: Rgb(255, 255, 255)');
  a.ink === '#d63031' && b.ink === '#d63031' && c.ink === '#ffffff'
    ? ok('27e Rgb/Rgba 通道与补零')
    : bad(`27e 通道不对：${JSON.stringify([a.ink, b.ink, c.ink])}`);
}

// 27f 哨兵（E86）：没写就是 0 / 空串，**不是** 400 / 缺省色。
//     若缺省填 400，全部既有盒都会多一个 wt:400，「补字段」就动了 96 盒。
{
  const b = s27Obj('');
  b.wt === 0 && b.ink === ''
    ? ok('27f 没写就是哨兵 wt=0 ink=""')
    : bad(`27f 哨兵不对：${JSON.stringify([b.wt, b.ink])}`);
}

// 27g 盒 JSON 键序：size → wt → ink（三者都是「这行字长什么样」，相邻）。
{
  const js = lumen_render(s27Src(', weight: 700, color: Rgb(214, 48, 49)').join('\n'));
  js.includes('"size":16,"wt":700,"ink":"#d63031","sel":')
    ? ok('27g 盒 JSON 键序 size→wt→ink')
    : bad(`27g 键序不对：${js.slice(js.indexOf('"size"'), js.indexOf('"size"') + 80)}`);
}

// 27h 契约同步：模板含 wt/ink、版本与 runtime 一致、有对应规则。
//     只查 runtime 是同义反复（它返回的就是那个常量），必须三来源。
{
  const tmpl = contract.renderShape.boxes;
  const hasFields = /size,wt,ink,sel/.test(tmpl);
  const vOk = contract.apiVersion === lumen_version();
  const ruleOk = contract.dispatchRules.some((r) => r.includes('`wt`'));
  hasFields && vOk && ruleOk
    ? ok(`27h 契约同步：模板含 size,wt,ink、apiVersion=${contract.apiVersion}、规则 ${contract.dispatchRules.length} 条`)
    : bad(`27h 契约不同步：fields=${hasFields} ver=${contract.apiVersion}/${lumen_version()} rule=${ruleOk}`);
}

// 27i 两侧绘制都读 wt/ink（E84 第三处），且两侧都不许出现声明名（E87）。
//     先剥注释：本段注释里就写着 `b.wt`/`b.ink`，不剥会被自己的注释骗到（24j 同型）。
//     第三项 `wtPass` 是 MUT-7 逼出来的：只断言「源码里出现过 b.wt」不够——
//     把 `b.wt * 0` 传进去、「读了但不用」照样过；而 canvas 侧**没有像素判据**（老欠账），
//     所以这一层必须由「wt 原样作为 text() 的末参」来守。E83：判据要能区分目标与兜底。
{
  const strip = (s) => s.replace(/\/\/[^\n]*/g, '').replace(/#[^\n]*/g, '');
  const jsAll = readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8');
  const js = strip(jsAll);
  const py = strip(readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8'));
  const jsOk = /b\.wt/.test(js) && /b\.ink/.test(js);
  const pyOk = /b\.get\("wt"\)/.test(py) && /b\.get\("ink"\)/.test(py);
  const namedFree = !/'on_surface_variant'/.test(js) && !/'on_surface_variant'/.test(py)
    && !/"on_surface_variant"/.test(js) && !/"on_surface_variant"/.test(py);
  const ti = js.indexOf("case 'Text'");
  const tbody = ti < 0 ? '' : js.slice(ti, js.indexOf('return;', ti));
  const wtPass = /,\s*b\.wt\)/.test(tbody);
  jsOk && pyOk && namedFree && wtPass
    ? ok('27i 两侧都读 wt/ink（canvas 的 wt 原样传给 text()），且都不持有 named 名（E87）')
    : bad(`27i 不齐：canvas=${jsOk} pillow=${pyOk} namedFree=${namedFree} wtPass=${wtPass}`);
}

// 27j 颜色与字重都不改几何：只影响绘制（同 26h 的口径）。
{
  const a = s27Obj(', weight: 700, color: Rgb(1, 2, 3)');
  const b = s27Obj('');
  const geo = (o) => JSON.stringify([o.x, o.y, o.w, o.h]);
  geo(a) === geo(b) && (a.wt !== b.wt || a.ink !== b.ink)
    ? ok(`27j 色/重不改几何：${geo(a)} 相同`)
    : bad(`27j 改了布局：${geo(a)} vs ${geo(b)}`);
}


// ===== 第 28 段：M2-T `Image.fit` / `Image.radius`（API 1.22.0）=====
// 同一条老病（第七例）：两个字段从 M0 起就在 schema 里、`lumen_check` 一律放行，
// 但盒表与两侧绘制都当它们不存在。下面十条把「盒里有 → 值对 → 哨兵对 → 只有 Image 吃 →
// 两侧都画 → 不改几何 → 契约同步」一节节钉住。
// `radius` 的哨兵是本段唯一的新判据（E89）：`0` 是合法的「直角」，所以哨兵只能用 `-1`。

const s28Src = (extra) => [
  'Column { id: "root", spacing: 8, padding: 12 }',
  'Image { id: "i", parent_id: "root", src: "a.png", width: Px(200), height: Px(120)' + extra + ' }',
];
const s28Obj = (extra) => {
  const d = JSON.parse(lumen_render(s28Src(extra).join('\n')));
  return d.boxes.find((b) => b.id === 'i');
};
const s28Diff = (a, b) => {
  const A = s28Obj(a), B = s28Obj(b);
  return Object.keys(A).filter((k) => JSON.stringify(A[k]) !== JSON.stringify(B[k])).sort();
};

// 28a 控制变量：加 fit + radius，差异键恰好 [fit,radius]。
{
  const d = s28Diff('', ', fit: Contain, radius: 16');
  d.join(',') === 'fit,radius'
    ? ok(`28a 差异键恰好 [${d.join(',')}]`)
    : bad(`28a 差异键不对：[${d.join(',')}]`);
}

// 28b 声明枚举在库侧规范化：Cover/Contain/Fill → 小写；盒里不许出现声明名。
{
  const a = s28Obj(', fit: Cover').fit;
  const b = s28Obj(', fit: Contain').fit;
  const c = s28Obj(', fit: Fill').fit;
  const js = lumen_render(s28Src(', fit: Contain').join('\n'));
  a === 'cover' && b === 'contain' && c === 'fill' && !/Contain|Cover|Fill/.test(js)
    ? ok(`28b 规范化：${a}/${b}/${c}，盒里无声明名`)
    : bad(`28b 规范化不对：${JSON.stringify([a, b, c])}`);
}

// 28c radius 原样进盒（0..128 都保留；钳位是绘制层的事）。
{
  const z = s28Obj(', radius: 0').radius;
  const m = s28Obj(', radius: 16').radius;
  const h = s28Obj(', radius: 128').radius;
  z === 0 && m === 16 && h === 128
    ? ok('28c radius 原样：0/16/128')
    : bad(`28c radius 不对：${JSON.stringify([z, m, h])}`);
}

// 28d 哨兵（E89）：没写 → fit="" / radius=-1；写 0 → 0。三者必须互不相同。
{
  const none = s28Obj('');
  const zero = s28Obj(', radius: 0');
  const cont = s28Obj(', fit: Contain');
  none.fit === '' && none.radius === -1 && zero.radius === 0 && cont.fit === 'contain'
    ? ok(`28d 哨兵：没写=${JSON.stringify([none.fit, none.radius])} 写0=${zero.radius}`)
    : bad(`28d 哨兵不对：${JSON.stringify([none.fit, none.radius, zero.radius])}`);
}

// 28e 「没写」与「写 cover」盒里可区分（缺省表现虽同为铺满，声明事实不同）。
{
  const none = s28Obj('');
  const cover = s28Obj(', fit: Cover');
  none.fit === '' && cover.fit === 'cover'
    ? ok('28e 没写 ≠ 写 cover（都铺满，但盒里可辨）')
    : bad(`28e 不可辨：${JSON.stringify([none.fit, cover.fit])}`);
}

// 28f 非「外观字段拥有者」恒哨兵：11 屏语料里
//     `fit` 只在 Image 上有值（其余恒 ""）、`radius` 只在 Image 与 Card 上有值（其余恒 -1）、
//     `elev` 只在 Card 上有值（其余恒 -1）。
//     这条替代了 wbtest 里的 A93——`ListTile` 上写 fit 在**解析层**就被拒，造不出那种声明；
//     拿真实语料断言反而更宽（每个组件都覆盖到）。
//     M2-Y 把语义从「非 Image」收窄成三张白名单：直接写成 `kind !== 'Image'` 会让
//     「Card 合法带 radius」在解析层通过、在这里红——门禁红而代码对，是把判据写错了。
const RADIUS_KINDS = ['Image', 'Card'];
{
  const bads = [];
  let seen = 0;
  for (const c of corpus) {
    for (const b of JSON.parse(lumen_render(c.source)).boxes) {
      seen += 1;
      const fitBad = b.fit !== '' && b.kind !== 'Image';
      const radBad = b.radius !== -1 && !RADIUS_KINDS.includes(b.kind);
      const elevBad = b.elev !== -1 && b.kind !== 'Card';
      // M2-Z：`tabs`/`tab` 只在 Tabs 上有值；且两者必须**同时**为 -1 或同时为有效值
      // （`tabs == -1 && tab != -1` 是库侧的错——那表示「没有槽位却有活动索引」）。
      const tabsBad = (b.tabs !== -1 || b.tab !== -1) && b.kind !== 'Tabs';
      const pairBad = b.kind === 'Tabs' && ((b.tabs === -1) !== (b.tab === -1));
      if (fitBad || radBad || elevBad || tabsBad || pairBad) bads.push(`${c.name}/${b.id}`);
    }
  }
  bads.length === 0
    ? ok(`28f 恒哨兵（${seen} 盒全查：fit⊆Image、radius⊆Image∪Card、elev⊆Card、tabs/tab⊆Tabs 且成对）`)
    : bad(`28f 有盒带了不该有的外观字段：${bads.slice(0, 4).join(',')}`);
}

// 28g 两个字段都不改几何：只影响绘制（同 27j 的口径）。
{
  const geo = (o) => JSON.stringify([o.x, o.y, o.w, o.h]);
  const base = s28Obj('');
  const all = ['', ', fit: Cover', ', fit: Contain', ', fit: Fill', ', radius: 0',
    ', radius: 128', ', fit: Contain, radius: 16'].every((e) => geo(s28Obj(e)) === geo(base));
  all ? ok(`28g fit/radius 不改几何：${geo(base)} 恒定`)
      : bad('28g 改了布局');
}

// 28h 盒 JSON 键序 src→fit→radius→size（同组件字段相邻，契约模板同序）。
{
  const js = lumen_render(s28Src(', fit: Contain, radius: 16').join('\n'));
  js.includes('"src":"a.png","fit":"contain","radius":16,"size":')
    ? ok('28h 键序 src→fit→radius→size')
    : bad('28h 键序不对：' + js.slice(js.indexOf('"src"'), js.indexOf('"src"') + 80));
}

// 28i 两侧都读，且 canvas 的 fit/radius 真的用上了（E88：这道门确实读源码）。
//     `wtPass` 那条教训的复用：只断言「源码出现过 b.fit」不够——`const fit = b.fit && 'cover'`
//     这种「读了不用」照样能过。所以要断**取值那一行的形状**：`b.fit || 'cover'` / `b.get("fit") or "cover"`。
{
  const strip = (s) => s.replace(/\/\/[^\n]*/g, '').replace(/#[^\n]*/g, '');
  const js = strip(readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8'));
  const py = strip(readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8'));
  const ii = js.indexOf("case 'Image'");
  const ibody = ii < 0 ? '' : js.slice(ii, js.indexOf('return;', ii));
  const jsFit = /const\s+fit\s*=\s*b\.fit\s*\|\|\s*'cover'/.test(ibody);
  const jsRad = /typeof\s+b\.radius\s*===\s*'number'/.test(ibody) && /b\.radius\s*>=\s*0/.test(ibody);
  const jsBranch = /if\s*\(\s*fit\s*===\s*'contain'\s*\)/.test(ibody);
  // 圆角的钳位只对 canvas 有判据意义：PIL 的 `rounded_rectangle` 自己会钳，
  // 所以「Pillow 侧不钳」是不可观测的变异（MUT-5 实测 MISS），别在那儿装判据。
  const jsClamp = /Math\.min\(\s*r0\s*\*\s*S\s*,\s*Math\.min\(\s*iw\s*,\s*ih\s*\)\s*\/\s*2\s*\)/.test(ibody);
  const pyFit = /_fit\s*=\s*b\.get\("fit"\)\s*or\s*"cover"/.test(py);
  const pyRad = /_r0\s*=\s*b\.get\("radius",\s*-1\)/.test(py);
  const pyBranch = /if\s+_fit\s*==\s*"contain"/.test(py);
  const namedFree = !/'Cover'/.test(py) && !/"Cover"/.test(py) && !/'Contain'/.test(py) && !/"Contain"/.test(py)
    && !/'Cover'/.test(js) && !/'Contain'/.test(js);
  const jsOk = jsFit && jsRad && jsBranch && jsClamp;
  const pyOk = pyFit && pyRad && pyBranch;
  jsOk && pyOk && namedFree
    ? ok('28i 两侧都读 fit/radius（含取值行形状与 canvas 钳位），且都不持有声明名（E87 同精神）')
    : bad(`28i 不齐：canvas=${jsOk}(${[jsFit, jsRad, jsBranch, jsClamp]}) pillow=${pyOk}(${[pyFit, pyRad, pyBranch]}) namedFree=${namedFree}`);
}

// 28j 契约同步：**本段的规则还在**，盒模板还有本段字段。
//     **不钉全局版本号，不钉精确条数**：这是判据脆弱性——写死 `=== '1.22.0'` 会让
//     每加一段就必须回来改上一段的断言，改着改着就变成「为了让它绿而改断言」。
//     钉应该钉「我这条规则没被人删掉」：版本 >= 1.22.0、模板含我两个字段、规则里有我这一条。
{
  const ver = (x) => x.split('.').map(Number);
  const ge = (a, b) => {
    const A = ver(a), B = ver(b);
    for (let i = 0; i < 3; i++) { if (A[i] !== B[i]) return A[i] > B[i]; }
    return true;
  };
  globalThis.__ge = ge;
  const vOk = ge(contract.apiVersion, '1.22.0');
  const tOk = /src,fit,radius,size/.test(contract.renderShape.boxes);
  const rOk = contract.dispatchRules.length >= 37
    && contract.dispatchRules.some((r) => r.includes('`fit`') && r.includes('`-1`'));
  vOk && tOk && rOk
    ? ok(`28j 契约仍有效：${contract.apiVersion} / 模板含 fit,radius / 规则 ${contract.dispatchRules.length} 条`)
    : bad(`28j 契约失效：v=${vOk} 模板=${tOk} 规则=${rOk}`);
}

// ===== 第 29 段：M2-U `Row`/`Column` 的 `align` 两轴都生效（API 1.23.0）=====
// `align` 是九宫格，九宫格天生两轴。M2-U 之前只落地了**交叉轴**（每个子各自靠哪），
// **主轴**（整排一起靠哪）一律等于「靠前」——`CenterLeft`/`Center`/`CenterRight` 在 Row 上
// 给出**完全相同的盒表**，这比「不生效」更难发现（画面确实变了，只是变错了一半）。
// 下面十条钉：主轴落点 → 与交叉轴正交 → 九宫格 9 值 → 左列不动 → 溢出不为负 →
// 真实语料对 → CenterLeft 回归 → 绘制层不掺和 → 契约 → 缺省不回归。

const s29Row = (align) => [
  'Column { id: "root", padding: 0 }',
  'Row { id: "r", parent_id: "root", width: Px(300), height: Px(120), spacing: 0' + align + ' }',
  'Image { id: "a", parent_id: "r", width: Px(60), height: Px(40), src: "p" }',
  'Image { id: "b", parent_id: "r", width: Px(60), height: Px(40), src: "p" }',
].join('\n');
const s29Col = (align) => [
  'Column { id: "root", width: Px(300), height: Px(300), padding: 0' + align + ' }',
  'Image { id: "a", parent_id: "root", width: Px(60), height: Px(40), src: "p" }',
  'Image { id: "b", parent_id: "root", width: Px(60), height: Px(40), src: "p" }',
].join('\n');
const s29Box = (doc, id) => JSON.parse(lumen_render(doc)).boxes.find((b) => b.id === id) || {};
const s29AX = (align) => s29Box(s29Row(align), 'a').x;
const s29AY = (align) => s29Box(s29Row(align), 'a').y;
const s29CY = (align) => s29Box(s29Col(align), 'a').y;
const s29CX = (align) => s29Box(s29Col(align), 'a').x;
const GRID9 = ['TopLeft', 'TopCenter', 'TopRight', 'CenterLeft', 'Center',
  'CenterRight', 'BottomLeft', 'BottomCenter', 'BottomRight'];

// 29a Row 主轴三档：0 / 90 / 180，且交叉轴 y 三档相同（差异只来自主轴）。
{
  const l = s29AX(', align: CenterLeft'), c = s29AX(', align: Center'), r = s29AX(', align: CenterRight');
  const ys = [s29AY(', align: CenterLeft'), s29AY(', align: Center'), s29AY(', align: CenterRight')];
  l === 0 && c === 90 && r === 180 && ys[0] === ys[1] && ys[1] === ys[2]
    ? ok(`29a Row 主轴三档 x=${l}/${c}/${r}，交叉轴 y 恒 ${ys[0]}`)
    : bad(`29a 主轴不对：x=${[l, c, r]} y=${ys}`);
}

// 29b Column 主轴三档（余 220）：0 / 110 / 220。
{
  const t = s29CY(', align: TopLeft'), m = s29CY(', align: CenterLeft'), b = s29CY(', align: BottomLeft');
  t === 0 && m === 110 && b === 220
    ? ok(`29b Column 主轴三档 y=${t}/${m}/${b}`)
    : bad(`29b Column 主轴不对：y=${[t, m, b]}`);
}

// 29c 九宫格 9 值在 Row 上恰好给出 3 种 x、在 Column 上恰好 3 种 y，且组合成 3×3 无缺无重。
{
  // Row 里：(主轴 x, 交叉轴 y) 必须是 3×3 的 9 个不同点 —— 少一个就说明某两个格子被合并了。
  const pts = GRID9.map((g) => {
    const a = s29Box(s29Row(', align: ' + g), 'a');
    return a.x + '|' + a.y;
  });
  // Column 里：主轴 y 只取 3 档、交叉轴 x 只取 3 档。
  const uy = [...new Set(GRID9.map((g) => s29CY(', align: ' + g)))]
    .sort((p, q) => p - q).join(',');
  const ux = [...new Set(GRID9.map((g) => s29CX(', align: ' + g)))]
    .sort((p, q) => p - q).join(',');
  const uniq = new Set(pts);
  uniq.size === 9 && uy === '0,110,220' && ux === '0,120,240'
    ? ok(`29c 九宫格 9 值 → Row 的 (x,y) 是 9 个不同点；Column 主轴 y∈{${uy}} 交叉轴 x∈{${ux}}`)
    : bad(`29c 九宫格不对：Row 点数=${uniq.size} 应 9；Column y∈{${uy}} x∈{${ux}}`);
}

// 29d 左列（*Left）主轴恒 0：`TopLeft`/`CenterLeft`/`BottomLeft` 都不许被推。
{
  const z = ['TopLeft', 'CenterLeft', 'BottomLeft'].every((g) => s29AX(', align: ' + g) === 0);
  const c0 = ['TopLeft', 'CenterLeft', 'BottomLeft'].every((g) => s29CX(', align: ' + g) === 0);
  z && c0 ? ok('29d 左列主轴恒 0（Row 的 x 与 Column 的 x）')
          : bad(`29d 左列被推动了：Row=${z} Column=${c0}`);
}

// 29e 溢出时偏移恒 0（`free` 先夹 0）：子总宽 120 > 容器 100，`CenterRight` 也不许把整排推成负数。
{
  const doc = [
    'Column { id: "root", padding: 0 }',
    'Row { id: "r", parent_id: "root", width: Px(100), height: Px(60), spacing: 0, align: CenterRight }',
    'Image { id: "a", parent_id: "r", width: Px(60), height: Px(40), src: "p" }',
    'Image { id: "b", parent_id: "r", width: Px(60), height: Px(40), src: "p" }',
  ].join('\n');
  const a = s29Box(doc, 'a'), b = s29Box(doc, 'b');
  const okA = a.x === 0 && a.w <= 100;
  okA ? ok(`29e 溢出时偏移 0 且子宽被夹：a=(${a.x},${a.w}) b=(${b.x},${b.w})`)
      : bad(`29e 溢出保护失效：a=(${a.x},${a.w})`);
}

// 29f 真实语料：08_profile 的 stats（align: Center）整排居中；03_detail 的 buy_row（CenterRight）贴右。
{
  const find = (name) => corpus.find((c) => c.name === name) || {};
  const p8 = JSON.parse(lumen_render(find('08_profile').source)).boxes;
  const row8 = p8.find((b) => b.id === 'stats') || { x: 0, w: 0 };
  const kids8 = p8.filter((b) => b.parent === 'stats');
  const leftGap = kids8.length ? Math.min(...kids8.map((b) => b.x)) - row8.x : -1;
  const rightGap = kids8.length ? row8.x + row8.w - Math.max(...kids8.map((b) => b.x + b.w)) : -1;
  const p3 = JSON.parse(lumen_render(find('03_detail').source)).boxes;
  const row3 = p3.find((b) => b.id === 'buy_row') || { x: 0, w: 0 };
  const buy = p3.find((b) => b.id === 'buy') || { x: 0, w: 0 };
  const flushRight = Math.abs(row3.x + row3.w - (buy.x + buy.w)) <= 1;
  const centered = Math.abs(leftGap - rightGap) <= 1 && leftGap > 0;
  centered && flushRight
    ? ok(`29f 语料：08_stats 居中（左${leftGap}/右${rightGap}）、03_buy_row 贴右`)
    : bad(`29f 语料不对：08 左${leftGap}/右${rightGap}，03 右差=${row3.x + row3.w - (buy.x + buy.w)}`);
}

// 29g 反向：CenterLeft 与不写 align 的整屏盒表必须逐字节相同（改对语义不许顺手推左对齐）。
{
  // 正确比法：`CenterLeft` 与 `TopLeft` 的**主轴成分相同**（都是 0），
  // 只是交叉轴不同（1 vs 0）。所以 (x,w,h) 必须全同，只有 y 可以不同。
  const swap = (s) => s.replace(/align: CenterLeft/g, 'align: TopLeft');
  let scr = 0, sdiff = 0, push = 0;
  for (const c of corpus) {
    if (!/align: CenterLeft/.test(c.source)) continue;
    const A = JSON.parse(lumen_render(c.source)).boxes;
    const B = JSON.parse(lumen_render(swap(c.source))).boxes;
    const geo = (bs) => JSON.stringify(bs.map((b) => [b.id, b.x, b.w, b.h]));
    scr += 1;
    if (geo(A) !== geo(B)) push += 1;
  }
  push === 0 && scr >= 2
    ? ok(`29g CenterLeft 与 TopLeft 的 (x,w,h) 全同（${scr} 屏），左列没被推`)
    : bad(`29g CenterLeft 的 x 被推动了：${push}/${scr} 屏`);
}

// 29h 主轴是布局核的事：两侧绘制（canvas / Pillow）都不许掺和 align。
{
  const strip = (s) => s.replace(/\/\/[^\n]*/g, '').replace(/#[^\n]*/g, '');
  const js = strip(readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8'));
  const py = strip(readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8'));
  const clean = !/cross_x|cross_y|['"]align['"]/.test(js) && !/cross_x|cross_y|['"]align['"]/.test(py);
  clean ? ok('29h 两侧绘制不掺和 align（主轴只由布局核决定）')
        : bad('29h 绘制层出现了 align/cross_ 逻辑');
}

// 29i 契约同步：E91——不钉死全局版本号与全局条数（一升级就误红，改着改着就成了
//     「为了让它绿而改断言」）。只断：盒形状（键序列）与契约逐项相同、规则数不缩水、
//     第 38 条还在讲 align 与 free。
{
  const fields = contract.renderShape.boxes.match(/array<\{([^}]*)\}>/);
  const n = fields ? fields[1].split(',').length : -1;
  const r38 = contract.dispatchRules[37] || '';
  const doc = lumen_render([
    'Column { id: "root", spacing: 8 }',
    'Image { id: "a", parent_id: "root", width: Px(60), height: Px(40), src: "p" }',
  ].join('\n'));
  const shape = shapeOk(doc);
  const okAll = n === ctrFields.length && shape && contract.dispatchRules.length >= 38
    && r38.includes('align') && r38.includes('free');
  okAll
    ? ok(`29i 契约同步：${contract.apiVersion} / 盒 ${n} 字段（实测形状全等）/ 规则 ${contract.dispatchRules.length} 条`)
    : bad(`29i 契约不同步：字段=${n} 实测形状=${shape} 规则=${contract.dispatchRules.length} 38条=${r38.includes('align')}`);
}

// 29k 主轴偏移的基准是**内容区**（扣 padding 与 title 高），不是整个盒子。
//     这一条是 MUT-9 的靶子：`free = h - total`（整盒）而不是 `ch - total`（内容区）。
{
  const doc = [
    'Column { id: "root", width: Px(300), height: Px(300), padding: 20, align: Center }',
    'Image { id: "a", parent_id: "root", width: Px(60), height: Px(40), src: "p" }',
    'Image { id: "b", parent_id: "root", width: Px(60), height: Px(40), src: "p" }',
  ].join('\n');
  const a = s29Box(doc, 'a');
  // 内容区 y∈[20,280) 高 260；total=80 → free=180 → off=90 → a.y=20+90=110。
  // 若在整盒里算：free=220 → off=110 → a.y=130。两个值必须是可分辨的。
  a.y === 110
    ? ok(`29k 主轴偏移在内容区内算：a.y=${a.y}`)
    : bad(`29k 基准错：a.y=${a.y}（应 110；按整盒算会得 130）`);
}

// 29j 缺省不回归：不写 align 与写 TopLeft 逐字节相同（主轴 k=0，与 1.22.0 行为一致）。
{
  const a = lumen_render(s29Row(''));
  const b = lumen_render(s29Row(', align: TopLeft'));
  const c = lumen_render(s29Col(''));
  const d = lumen_render(s29Col(', align: TopLeft'));
  a === b && c === d
    ? ok('29j 缺省 ≡ TopLeft（不写 align 的盒与 1.22.0 一致）')
    : bad('29j 缺省回归了');
}


// ===== 第 30 段：M2-V 语义色板与「未知名不再静默」（API 1.24.0）=====
// 这一段的靶子不是「功能没做」，而是**我们自己造的「闸门认、链路不认」第八例**：
// 1.21.0（M2-S）为了把变更覆盖率从 0.806 提到 0.9623，删掉了 `named_ink` 里
// primary/on_surface/outline/surface 四条映射，理由写得很正当——「永不执行的分支就是
// 永远没被检验的代码」。后果：`Named("primary")` 过闸门、进字段、不生效、不报错。
// 所以这一段要两条腿：**能过闸门的名字必须恒等于真能解析的名字**（同源），
// 以及**不在色板里的名字必须被拒**（不再静默）。只有前者会退化成「补了色表但还是静默」，
// 只有后者会退化成「全拒了，连语料一起拒」。

const s30Doc = (extra) => [
  'Column { id: "root", spacing: 8, padding: 12 }',
  'Text { id: "t", parent_id: "root", text: "示例", size: 16' + extra + ' }',
].join('\n');
const s30Render = (extra) => JSON.parse(lumen_render(s30Doc(extra)));
const s30Ink = (extra) => {
  const b = s30Render(extra).boxes.find((x) => x.id === 't');
  return b ? b.ink : null;
};
// 从契约第 39 条里抠出那串名字——**判据读契约，不读我的记忆**。
// 契约里既有「12 个名字：a/b/...」也有诊断里的「可用：a/b/...」，两种写法都认。
const s30Rule = contract.dispatchRules.find((r) => r.startsWith('39.')) || '';
const s30Listed = (() => {
  const m = s30Rule.match(/(?:个名字|可用)：([a-z_\/]+)/);
  return m ? m[1].split('/').map((x) => x.trim()).filter(Boolean) : [];
})();
const s30Names = s30Listed.length ? s30Listed : [];
// E91：版本比较不许用字符串字典序（'1.9.0' >= '1.24.0' 会是 true）
const s30Ge = (a, b) => {
  const A = a.split('.').map(Number), B = b.split('.').map(Number);
  for (let i = 0; i < 3; i++) if (A[i] !== B[i]) return A[i] > B[i];
  return true;
};

// 30a 色板 12 名全部出色、都是 #rrggbb，且不是同一个色（防止「全映射到黑」也算过）。
{
  const inks = s30Names.map((n) => s30Ink(', color: Named("' + n + '")'));
  const good = inks.filter((v) => typeof v === 'string' && /^#[0-9a-f]{6}$/.test(v));
  const uniq = new Set(good);
  good.length === 12 && s30Names.length === 12 && uniq.size >= 6
    ? ok(`30a 色板 12 名全部出色（${uniq.size} 个不同色值）`)
    : bad(`30a 色板不全：名字 ${s30Names.length} 个 / 出色 ${good.length} 个 / 不同色 ${uniq.size} 个 → ${JSON.stringify(inks)}`);
}

// 30b `Named("primary")` 必须出绘制层那个 PRIMARY（#2563eb），且盒里只留具体值、不留声明名。
{
  const r = s30Render(', color: Named("primary")');
  const b = r.boxes.find((x) => x.id === 't');
  const inkOk = b && b.ink === '#2563eb';
  const noName = !JSON.stringify(r.boxes).includes('Named');
  inkOk && noName && r.rejected === 0
    ? ok('30b Named("primary") → #2563eb，盒里不出现 Named（E87）')
    : bad(`30b primary 不对：ink=${b && b.ink} 含Name=${!noName} rejected=${r.rejected}`);
}

// 30c 别名不许「同义不同值」：danger≡error（#dc2626）、on_primary≡surface≡on_error（#ffffff）。
//     别名写歪了不会有人发现——直到某天把 danger 用在按钮上，按钮变绿。
{
  const g = (n) => s30Ink(', color: Named("' + n + '")');
  g('danger') === g('error') && g('on_primary') === g('surface') && g('surface') === g('on_error')
    ? ok(`30c 别名一致：danger=error=${g('danger')} / on_primary=surface=on_error=${g('surface')}`)
    : bad(`30c 别名漂移：danger=${g('danger')} error=${g('error')} on_primary=${g('on_primary')} surface=${g('surface')} on_error=${g('on_error')}`);
}

// 30d **核心**：未知名被闸门拒，诊断里既含「色板」也含那个名字，且**不产生盒**。
//     改前这里是 rej=0 + 盒照出 + ink 空串 —— 静默等价于没写。
{
  const r = s30Render(', color: Named("nope_xyz")');
  const hasBox = r.boxes.some((x) => x.id === 't');
  const d = r.diags.find((x) => x.code === 'E1b' && x.msg.includes('色板') && x.msg.includes('nope_xyz'));
  !hasBox && r.rejected === 1 && d
    ? ok('30d 未知名被拒（E1b，诊断含「色板」与名字，且不出盒）')
    : bad(`30d 未知名仍静默：出盒=${hasBox} rejected=${r.rejected} diags=${JSON.stringify(r.diags)}`);
}

// 30e 坏写法不许崩：`Named` 无引号、`Named()` 空名字 —— 都是被拒，不是异常。
{
  const a = s30Render(', color: Named');
  const b = s30Render(', color: Named()');
  a.rejected === 1 && b.rejected === 1 && a.diags.length > 0 && b.diags.length > 0
    ? ok('30e `Named` 无引号 / `Named()` 空名 → 拒（不崩）')
    : bad(`30e 坏写法处理错：Named→${a.rejected} Named()→${b.rejected}`);
}

// 30f 加严不许误伤既有写法：Rgb / Rgba / 带引号 hex 全绿，且值精确。
{
  const rgb = s30Ink(', color: Rgb(214, 48, 49)');
  const rgba = s30Render(', color: Rgba(1, 2, 3, 0.5)').rejected;
  const hex = s30Ink(', color: "#abcdef"');
  rgb === '#d63031' && rgba === 0 && hex === '#abcdef'
    ? ok(`30f 既有写法不误伤：Rgb=${rgb} Rgba 拒=${rgba} hex=${hex}`)
    : bad(`30f 误伤了：Rgb=${rgb} Rgba 拒=${rgba} hex=${hex}`);
}

// 30g 语料零误伤，且 `Named(` 出现次数不许缩水（防「把语料里的 Named 全删了让它绿」）。
//     起点实测：11 屏、Named 6 处（on_surface_variant ×5 + error ×1）、拒绝 0。
{
  let named = 0, rej = 0, ink = 0;
  for (const s of corpus) {
    const source = s.source || s;
    named += (source.split('Named(').length - 1);
    const r = JSON.parse(lumen_render(source));
    rej += r.rejected;
    ink += r.boxes.filter((b) => b.ink).length;
  }
  named >= 6 && rej === 0 && ink >= 7
    ? ok(`30g 语料零误伤：${corpus.length} 屏 / Named ${named} 处 / 拒绝 ${rej} / 有 ink 盒 ${ink}`)
    : bad(`30g 语料被误伤：Named=${named}（应 ≥6）拒绝=${rej} ink 盒=${ink}（应 ≥7）`);
}

// 30h 契约同步（E91：不钉死版本号与条数）：第 39 条在、讲色板与自由解析、
//     盒形状与契约逐项相同（字段表只有契约这一个可写来源）。
{
  const f = contract.renderShape.boxes.match(/array<\{([^}]*)\}>/);
  const n = f ? f[1].split(',').length : -1;
  const vOk = s30Ge(contract.apiVersion, '1.24.0');
  const rOk = s30Rule.includes('色板') && s30Rule.includes('解析与校验读同一份');
  const shape = shapeOk(s30Render(', color: Named("primary")'));
  vOk && rOk && n === ctrFields.length && shape
    ? ok(`30h 契约同步：${contract.apiVersion} / 第 39 条在 / 盒 ${n} 字段（实测形状全等）`)
    : bad(`30h 契约不同步：v>=1.24.0=${vOk} 第39条=${rOk} 字段=${n} 实测形状=${shape}`);
}

// 30i **同源性**（E92 的机器化）：契约里列的名字 = 真能解析的名字，一个不多一个不少。
//     判据读契约、读实现，不比我的记忆；任意一边单独改都会红。
{
  const good = s30Names.filter((n) => /^#[0-9a-f]{6}$/.test(String(s30Ink(', color: Named("' + n + '")'))));
  // 反向抽样：造 4 个肯定不在色板里的名字，必须全拒
  const fake = ['primari', 'Primary', 'on_surfce', 'err'].filter(
    (n) => s30Render(', color: Named("' + n + '")').rejected === 1);
  good.length === s30Names.length && fake.length === 4
    ? ok(`30i 同源：契约列 ${s30Names.length} 名全部可解析，4 个近似错名全部被拒`)
    : bad(`30i 同源破裂：契约 ${s30Names.length} 名中可解析 ${good.length}，近似错名被拒 ${fake.length}/4`);
}

// ===== 第 31 段：M2-W `Dialog.mask`（整屏级遮罩）=====
// 这一段判的是「闸门已完备的字段有没有真接到盒里」，外加「绘制层的分趟口径」这条
// 源码审计（E93：遮罩不许靠盒序，必须靠 parent 链）。
const s31Render = (doc) => JSON.parse(lumen_render(doc));
const s31Doc = (extra) => [
  'Column { id: "root", padding: 12 }',
  'Dialog { id: "d", parent_id: "root", title: "删？"' + extra + ' }',
  'Text { id: "body", parent_id: "d", text: "正文" }',
].join('\n');
const s31Box = (extra) => s31Render(s31Doc(extra)).boxes.find((b) => b.id === 'd');

// 31a `mask: true` 真的进盒（起点：27 字段里根本没有 mask）
{
  const d = s31Box(', mask: true');
  d && d.mask === true
    ? ok('31a mask:true 进盒：d.mask=true')
    : bad(`31a mask:true 没进盒：d=${JSON.stringify(d)}`);
}

// 31b 「没写」与 `mask:false` 必须等价，且都不遮罩
{
  const a = s31Box(''), b = s31Box(', mask: false');
  a && b && a.mask === false && b.mask === false
    ? ok('31b 缺省与 false 都不遮罩')
    : bad(`31b 遮罩默认值不对：不写=${a && a.mask} false=${b && b.mask}`);
}

// 31c 遮罩**不改几何**（E86）：四坐标与不写时逐项相同
{
  const a = s31Box(''), b = s31Box(', mask: true');
  const same = a && b && a.x === b.x && a.y === b.y && a.w === b.w && a.h === b.h;
  same
    ? ok(`31c mask 不改几何：(${b.x},${b.y},${b.w},${b.h})`)
    : bad(`31c mask 动了几何：不写=(${a && a.x},${a && a.y},${a && a.w},${a && a.h}) mask=(${b && b.x},${b && b.y},${b && b.w},${b && b.h})`);
}

// 31d 非 Dialog 写 `mask` 仍被闸门拒（本段零改动，这条是防「顺手放宽闸门」）
{
  const r = s31Render([
    'Column { id: "root" }',
    'Text { id: "t", parent_id: "root", text: "x", mask: true }',
  ].join('\n'));
  const hit = r.diags.some((d) => d.code === 'E1a' && String(d.msg).includes('mask'));
  hit ? ok('31d 非 Dialog 写 mask 被拒（E1a）') : bad(`31d 闸门漏了：${JSON.stringify(r.diags)}`);
}

// 31e `mask: 1` / `mask: yes` 仍被闸门拒（E1b）
{
  const bads = [', mask: 1', ', mask: yes'].filter((e) => {
    const r = s31Render(s31Doc(e));
    return r.rejected === 1 && r.diags.some((d) => d.code === 'E1b' && String(d.msg).includes('mask'));
  });
  bads.length === 2 ? ok('31e 非 bool 的 mask 被拒（E1b ×2）') : bad(`31e 只拒了 ${bads.length}/2`);
}

// 31f 语料 `05_dialog` 的 confirm 带遮罩，且**全屏只有它一个**
{
  const c = s31Render(JSON.parse(lumen_corpus()).find((s) => s.name === '05_dialog').source);
  const on = c.boxes.filter((b) => b.mask === true).map((b) => b.id);
  on.length === 1 && on[0] === 'confirm'
    ? ok('31f 语料 confirm 带遮罩，且全屏唯一（不叠 alpha）')
    : bad(`31f 语料遮罩不对：${JSON.stringify(on)}`);
}

// 31g E93 源码审计：canvas 侧必须是「parent 链可达性分趟」，不许在 Dialog 分支里就地铺。
//     为什么必须审源码：像素判据只能证明「画了」，证明不了「怎么决定画在哪」——
//     靠盒序的实现同样能画出正确的 05_dialog，只是遇到非末位 Dialog 就漏。
{
  const js = readFileSync(join(root, 'assets/render', 'lumen_canvas.js'), 'utf8');
  const hasSplit = /function maskSplit\s*\(/.test(js);
  const walksParent = /p\s*=\s*a\.parent|b\.parent/.test(js);
  // Dialog 分支里不许出现 fillRect/rgba：那是「就地铺一层」的写法
  const i = js.indexOf("case 'Dialog':");
  const j = i >= 0 ? js.indexOf('case ', i + 6) : -1;
  const branch = i >= 0 ? js.slice(i, j > i ? j : i + 400) : '';
  const inBranch = /fillRect|rgba|MASK_FILL/.test(branch);
  const py = readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8');
  const pySplit = /def mask_split\s*\(/.test(py);
  const pyBlend = /Image\.blend\([\s\S]{0,200}?MASK_ALPHA/.test(py);
  hasSplit && walksParent && !inBranch && pySplit && pyBlend
    ? ok('31g E93 分趟：两侧都按 parent 链分趟，Dialog 分支里没有就地铺遮罩')
    : bad(`31g E93 分趟不合规：js分趟=${hasSplit} 走parent=${walksParent} Dialog分支就地铺=${inBranch} py分趟=${pySplit} py blend=${pyBlend}`);
}

// 31h 两侧遮罩常量必须逐值对齐（E87 的同精神：同一件事只有一处值）。
//     为什么单独一条：像素判据只能证明「有东西变暗了」——两侧各自取不同的 alpha 或颜色，
//     Pillow 侧的判据照样绿（它只看自己那张图），于是「两个后端一致」就变成了巧合。
{
  const js = readFileSync(join(root, 'assets/render', 'lumen_canvas.js'), 'utf8');
  const py = readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8');
  const mj = js.match(/MASK_FILL\s*=\s*'rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)'/);
  const mp = py.match(/MASK_INK\s*=\s*\((\d+),\s*(\d+),\s*(\d+)\)/);
  const ma = py.match(/MASK_ALPHA\s*=\s*([\d.]+)/);
  const okAll = !!mj && !!mp && !!ma
    && mj[1] === mp[1] && mj[2] === mp[2] && mj[3] === mp[3]
    && parseFloat(mj[4]) === parseFloat(ma[1]);
  okAll
    ? ok(`31h 遮罩常量两侧同值：rgb(${mj[1]},${mj[2]},${mj[3]}) alpha=${mj[4]}`)
    : bad(`31h 遮罩常量不一致：js=${JSON.stringify(mj && mj.slice(1))} py_ink=${JSON.stringify(mp && mp.slice(1))} py_alpha=${ma && ma[1]}`);
}

// 31i **行为判据**（不是源码审计）：把 canvas 的 `maskSplit` 直接加载进 node，
//     喂一组刻意构造的盒表，断言分组。这是全段唯一能区分「分趟实现对了」与
//     「分趟写成了只看一层 / 只看自己」的判据——源码审计（31g）只能看到语法还在。
//     盒表刻意含：遮罩 Dialog、它的直接子、它的 depth=2 后代、一个**不相关的兄弟**
//     （兄弟必须留在遮罩下那一组里，否则遮罩就没盖到它）。
{
  const fakeWin = {};
  new Function('window', readFileSync(join(root, 'assets/render', 'lumen_canvas.js'), 'utf8'))(fakeWin);
  const ms = fakeWin.LumenCanvas && fakeWin.LumenCanvas.maskSplit;
  let res = 'LumenCanvas.maskSplit 没导出';
  let good = false;
  if (typeof ms === 'function') {
    const boxes = [
      { id: 'root', kind: 'Column', parent: '', x: 0, y: 0, w: 360, h: 300, mask: false, vis: true },
      { id: 'bg', kind: 'Text', parent: 'root', x: 8, y: 8, w: 100, h: 20, mask: false, vis: true },
      { id: 'dlg', kind: 'Dialog', parent: 'root', x: 40, y: 60, w: 240, h: 160, mask: true, vis: true },
      { id: 'sub', kind: 'Column', parent: 'dlg', x: 56, y: 96, w: 200, h: 100, mask: false, vis: true },
      { id: 'deep', kind: 'Text', parent: 'sub', x: 60, y: 110, w: 120, h: 20, mask: false, vis: true },
      { id: 'sib', kind: 'Text', parent: 'root', x: 8, y: 260, w: 100, h: 20, mask: false, vis: true },
    ];
    const r = ms(boxes);
    const outerIds = r ? r.outer.map((b) => b.id) : [];
    const innerIds = r ? r.inner.map((b) => b.id) : [];
    good = !!r
      && outerIds.join(',') === 'root,bg,sib'
      && innerIds.join(',') === 'dlg,sub,deep';
    res = `outer=[${outerIds}] inner=[${innerIds}]`;
  }
  good
    ? ok(`31i 分趟行为：${res}（兄弟留在遮罩下、depth=2 后代浮在遮罩上）`)
    : bad(`31i 分趟行为不对：${res}`);
}

// 31j 没有遮罩时 `maskSplit` 必须返回 null（否则单趟路径被绕过，既有像素会变）。
{
  const fakeWin = {};
  new Function('window', readFileSync(join(root, 'assets/render', 'lumen_canvas.js'), 'utf8'))(fakeWin);
  const ms = fakeWin.LumenCanvas.maskSplit;
  const none = ms([{ id: 'a', kind: 'Text', parent: '', x: 0, y: 0, w: 10, h: 10, mask: false, vis: true }]);
  none === null ? ok('31j 无遮罩时返回 null（单趟路径不变）') : bad(`31j 无遮罩仍分趟：${JSON.stringify(none)}`);
}

// ===== 第 32 段：M2-X `Dialog.closable` 的合成叉 + E94（命中顺序 = 绘制顺序）=====
// 这一段有两个议题，而且它们是一条因果链：叉落在标题行右端，那个位置正压在
// 05_dialog 的 row1 上方——**不先修命中顺序，叉会被 row1 抢走**，新能力当场退化成
// 「画了个点不动的叉」。所以 32f/32k 判的其实是「叉能不能被自己接住」的前提。

// 32a `closable: true` 的 Dialog 多出且只多出一个 `Close` 盒，字段值域正确
{
  const r = s31Render([
    'Column { id: "root", padding: 12 }',
    'Dialog { id: "d", parent_id: "root", title: "删？", closable: true, on_close: "hide:d" }',
  ].join('\n'));
  const cs = r.boxes.filter((b) => b.kind === 'Close');
  const c = cs[0] || {};
  const good = cs.length === 1 && c.id === 'd__close' && c.parent === 'd' && c.label === '×'
    && c.w === 24 && c.h === 24;
  good ? ok(`32a 合成叉：${c.id} parent=${c.parent} ${c.w}×${c.h} label=${c.label}`)
       : bad(`32a 合成叉不对：${JSON.stringify(cs).slice(0, 240)}`);
}

// 32b 两侧绘制层各有一个 `Close` 分支（少一边就是「一个后端看不见的叉」）
{
  const js = readFileSync(join(root, 'assets/render', 'lumen_canvas.js'), 'utf8');
  const py = readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8');
  const jsOk = /case 'Close':/.test(js) && js.includes('MUTED_INK');
  const pyOk = /if k == "Close":/.test(py) && py.includes('MUTED_INK');
  jsOk && pyOk ? ok('32b 两侧都有 Close 分支且都用 MUTED_INK')
               : bad(`32b Close 分支缺一侧：js=${jsOk} py=${pyOk}`);
}

// 32c 契约里必须有 E94 与三条限制（契约是宿主唯一能读到的地方）
{
  const rules = JSON.parse(readFileSync(join(root, 'schema/api-contract.json'), 'utf8')).dispatchRules;
  const joined = rules.join('\n');
  const e94 = joined.includes('E94') && joined.includes('命中顺序必须等于绘制顺序');
  const lim = joined.includes('遮罩不参与命中') && joined.includes('`Close` 不参与 `enabled`');
  e94 && lim ? ok(`32c 契约含 E94 与限制（规则 ${rules.length} 条）`)
             : bad(`32c 契约缺内容：E94=${e94} 限制=${lim}`);
}

// 32d 05_dialog：9 盒、恰 1 个叉、Dialog 自身几何与「不写 closable」时逐项相同
{
  const src = JSON.parse(lumen_corpus()).find((s) => s.name === '05_dialog').source;
  const r = s31Render(src);
  const off = s31Render(src.replace('closable: true, ', ''));
  const a = r.boxes.find((b) => b.id === 'confirm');
  const b = off.boxes.find((x) => x.id === 'confirm');
  const n = r.boxes.filter((x) => x.kind === 'Close').length;
  const geo = a && b && a.x === b.x && a.y === b.y && a.w === b.w && a.h === b.h;
  n === 1 && geo ? ok(`32d 05_dialog ${r.boxes.length} 盒、叉 ${n} 个、confirm 几何 (${a.x},${a.y},${a.w},${a.h}) 不变`)
                 : bad(`32d 05_dialog 不合规：盒=${r.boxes.length} 叉=${n} 几何同=${geo}`);
}

// 32e 端到端：点叉 → state.hidden 含 d 且盒表里不再有 d
{
  const src = [
    'Column { id: "root", width: 360, height: 400 }',
    'Dialog { id: "d", parent_id: "root", title: "删？", closable: true, on_close: "hide:d" }',
  ].join('\n');
  const lay = s31Render(src);
  const cl = lay.boxes.find((b) => b.id === 'd__close');
  const dis = JSON.parse(lumen_dispatch(src, '', cl.x + 12, cl.y + 12));
  const good = dis.id === 'd__close' && dis.handler === 'd__close' && dis.action === 'hide:d'
    && dis.handled === true && String(dis.state).includes('hidden=d')
    && !dis.boxes.some((b) => b.id === 'd');
  good ? ok(`32e 点叉关掉对话框：handler=${dis.handler} action=${dis.action} state="${dis.state}"`)
       : bad(`32e 点叉没关掉：${JSON.stringify({ id: dis.id, handled: dis.handled, state: dis.state, ids: dis.boxes.map((b) => b.id) })}`);
}

// 32f **E94 的采样判据**：每屏网格采样，`lumen_hittest` 的答案必须等于
//     「盒表顺序最后一个包含点（且未被 clip 裁掉）的盒」。
//     为什么这条不能只在 05_dialog 上做：判据要能区分「顺序法」与「depth 法」，
//     而两者只在有覆盖层的屏上分叉——所以 05_dialog 走 4px 细网格，其余 10 屏走疏网格
//     （疏网格那条守的是另一件事：改判据不许动无覆盖层屏的行为）。
{
  const orderHit = (boxes, x, y) => {
    let win = null;
    for (const b of boxes) {
      if (b.vis === false) continue;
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
  };
  let points = 0, diff = 0, first = '';
  for (const c of corpus) {
    const d = s31Render(c.source);
    const W = Math.max(...d.boxes.map((b) => b.x + b.w), 1);
    const H = Math.max(...d.boxes.map((b) => b.y + b.h), 1);
    const step = c.name === '05_dialog' ? 6 : 40;
    for (let x = 2; x < W; x += step) {
      for (let y = 2; y < H; y += step) {
        const want = orderHit(d.boxes, x, y);
        if (!want) continue;
        const got = JSON.parse(lumen_hittest(c.source, x, y));
        points += 1;
        if (got.id !== want.id) {
          diff += 1;
          if (!first) first = `${c.name}(${x},${y}) 实际=${got.id} 顺序=${want.id}`;
        }
      }
    }
  }
  diff === 0 ? ok(`32f E94 采样：${points} 个点，命中 == 绘制顺序，分歧 0`)
             : bad(`32f E94 有分歧 ${diff}/${points}：首个 ${first}`);
}

// 32g 只有 `closable: true` 的 Dialog 才有叉：11 屏里恰好 05_dialog 那一屏有 1 个
{
  let screens = [];
  for (const c of corpus) {
    const r = s31Render(c.source);
    if (r.boxes.some((b) => b.kind === 'Close')) screens.push(c.name);
  }
  screens.join(',') === '05_dialog'
    ? ok('32g 叉只出现在 05_dialog（语料唯一写 closable 的 Dialog）')
    : bad(`32g 叉出现得不合规：${JSON.stringify(screens)}`);
}

// 32h E94 的推论：叉必须排在它父 Dialog **全部后代**之后（否则它会被后代盖住却又接住点击）
{
  const r = s31Render(JSON.parse(lumen_corpus()).find((s) => s.name === '05_dialog').source);
  const ci = r.boxes.findIndex((b) => b.id === 'confirm__close');
  const di = r.boxes.findIndex((b) => b.id === 'confirm');
  // 末子要排掉叉自己：叉的 parent 也是 Dialog（它是「挂在 Dialog 上的合成盒」，
  // 不是「Dialog 的子内容」），不排掉就变成「叉比叉大」的空断言。
  const lastChild = Math.max(...r.boxes.map((b, i) => (b.parent === 'confirm' && b.kind !== 'Close' ? i : -1)));
  ci > di && ci > lastChild
    ? ok(`32h 叉排最后：index ${ci} > 父 ${di} > 末子 ${lastChild}`)
    : bad(`32h 叉的位置不对：叉=${ci} 父=${di} 末子=${lastChild}`);
}

// 32i 遮罩不参与命中：点遮罩空白什么也不发生（不是「关闭对话框」）
{
  const src = JSON.parse(lumen_corpus()).find((s) => s.name === '05_dialog').source;
  const dis = JSON.parse(lumen_dispatch(src, '', 2, 2));
  const good = dis.handled === false && dis.blocked === false && !String(dis.state).includes('hidden=');
  good ? ok('32i 点遮罩空白不关对话框（hit=' + dis.hit + ' handled=false）')
       : bad(`32i 遮罩参与命中了：${JSON.stringify({ hit: dis.hit, id: dis.id, handled: dis.handled, state: dis.state })}`);
}

// 32j 用户已声明 `<id>__close` 时不合成（宁可没叉，不许两个同 id 的盒）
{
  const r = s31Render([
    'Column { id: "root", width: 360 }',
    'Text { id: "d__close", parent_id: "root", text: "我自己叫这个名" }',
    'Dialog { id: "d", parent_id: "root", title: "删？", closable: true }',
  ].join('\n'));
  const same = r.boxes.filter((b) => b.id === 'd__close');
  same.length === 1 && same[0].kind === 'Text'
    ? ok('32j id 冲突时不合成（只剩用户自己那个）')
    : bad(`32j 合成没让开：${JSON.stringify(same.map((b) => b.kind))}`);
}

// 32k **源码审计**：`hit_test` 里不许再出现 depth 比较（E94 的另一半）。
//     为什么源码审计还要有一条：32f 只证明「现在这 11 屏对了」，
//     它证明不了「明天有人把 depth 比较加回来」——那时 05_dialog 会重新变红，
//     但其他屏永远不会，于是「只有一屏红」很容易被当成噪声。
{
  const mb = readFileSync(join(root, 'probe/lumen-moon/layout.mbt'), 'utf8');
  const i = mb.indexOf('pub fn hit_test(');
  const j = mb.indexOf('pub fn hit_path(', i);
  const body = i >= 0 ? mb.slice(i, j > i ? j : i + 1200) : '';
  const dirty = /\.depth\s*>=|\.depth\s*>/.test(body);
  i >= 0 && !dirty
    ? ok('32k hit_test 源码里没有 depth 比较（E94）')
    : bad(`32k hit_test 仍在比 depth：找到函数=${i >= 0} 有比较=${dirty}`);
}

// 32l 叉的语义域：`radius` 必须是 -1、`fit`/`tone`/`ink` 必须空串。
//     来历：本段第一次跑 check_api 时 28f 抓到的正是「合成盒给了 radius:0」——
//     28f 的语义是「非 Image 盒不许带 radius」，而合成盒把一个本该「没写」的值
//     写成了「要直角」。这类错误只会在**跨字段语义**上露头，单看 Close 自己是合法的。
{
  const r = s31Render(JSON.parse(lumen_corpus()).find((s) => s.name === '05_dialog').source);
  const c = r.boxes.find((b) => b.kind === 'Close') || {};
  const good = c.radius === -1 && c.fit === '' && c.tone === '' && c.ink === ''
    && c.mask === false && c.en === true;
  good ? ok('32l 叉的语义域正确（radius=-1、fit/tone/ink 空、mask=false、en=true）')
       : bad(`32l 叉的语义域不对：${JSON.stringify({ radius: c.radius, fit: c.fit, tone: c.tone, ink: c.ink, mask: c.mask, en: c.en })}`);
}

// 32m **行为判据**（不是源码审计，也不是像素）：把 canvas 的 `drawBox` 拎出来，
//     喂一个只有 `Close` 盒的盒表和一个「记账用的假 ctx」，断言它真的调了
//     `fillText('×', …)` 且当时的 `fillStyle` 是 `MUTED_INK`。
//     为什么必须有这一条：变异 MUT-8（把 text(...) 那行删掉）实测**一条门禁都不红**——
//     32b 只审「分支与常量在不在」，check_paint 只画 Pillow 侧。也就是说 canvas 的叉
//     当时处于「画了没人验」的状态，而这正是本段要消灭的形态在门禁层的镜像。
{
  const fakeWin = {};
  new Function('window', readFileSync(join(root, 'assets/render', 'lumen_canvas.js'), 'utf8'))(fakeWin);
  const calls = [];
  const ctx = new Proxy({ canvas: { width: 720, height: 640 } }, {
    get(t, k) {
      if (k in t) return t[k];
      return (...a) => { calls.push([String(k), ...a]); };
    },
    set(t, k, v) { t[k] = v; calls.push(['set:' + String(k), v]); return true; },
  });
  const closeBox = {
    id: 'd__close', kind: 'Close', parent: 'd', x: 284, y: 45, w: 24, h: 24, depth: 2,
    label: '×', sub: '', tr: '', src: '', fit: '', radius: -1, size: 16, wt: 0, ink: '',
    sel: false, vis: true, clip: '', ph: false, sec: false, tone: '', en: true, on: false,
    prog: 0, frac: 0, mask: false,
  };
  fakeWin.LumenCanvas.drawBox(ctx, closeBox);
  const ft = calls.findIndex((c) => c[0] === 'fillText' && c[1] === '×');
  const styleIdx = calls.reduce((acc, c, i) => (c[0] === 'set:fillStyle' ? i : acc), -1);
  const fontIdx = calls.reduce((acc, c, i) => (c[0] === 'set:font' ? i : acc), -1);
  // 字号断言看 `ctx.font` 而不是 fillText 的坐标：fillText 只收 (str, x, y)，
  // 而「16px × 2 倍缩放」这个事实只存在于 font 串里（`32px`）。
  const good = ft >= 0 && styleIdx >= 0 && styleIdx < ft && fontIdx >= 0 && fontIdx < ft
    && calls[styleIdx][1] === '#6b7280' && String(calls[fontIdx][1]).includes('32px');
  good ? ok(`32m canvas 真画了叉：fillText("×") font=${calls[fontIdx][1]} 色=${calls[styleIdx][1]}`)
       : bad(`32m canvas 没画出叉：calls=${JSON.stringify(calls.filter((c) => c[0] === 'fillText' || c[0] === 'set:fillStyle' || c[0] === 'set:font')).slice(0, 300)}`);
}

// 32n 叉也必须认 `vis`：滚出视口的 Close 不许画（否则它会浮在裁剪区外）
{
  const fakeWin = {};
  new Function('window', readFileSync(join(root, 'assets/render', 'lumen_canvas.js'), 'utf8'))(fakeWin);
  const calls = [];
  const ctx = new Proxy({ canvas: { width: 720, height: 640 } }, {
    get(t, k) { return (k in t) ? t[k] : (...a) => { calls.push([String(k), ...a]); }; },
    set(t, k, v) { t[k] = v; calls.push(['set:' + String(k), v]); return true; },
  });
  fakeWin.LumenCanvas.drawBox(ctx, {
    id: 'd__close', kind: 'Close', parent: 'd', x: 0, y: 0, w: 24, h: 24, depth: 2,
    label: '×', size: 16, vis: false, clip: '', sel: false, mask: false,
  });
  calls.length === 0 ? ok('32n vis=false 的叉不画（0 次 ctx 调用）')
                     : bad(`32n 隐藏的叉仍被画：${JSON.stringify(calls).slice(0, 200)}`);
}

// 33) M2-Y：`Card.radius`（复用盒字段）+ `Card.elevation`（第 29 字段 `elev`）
//     判据口径见契约第 43/44 条与 E95：两端机理不同，这里只判「有没有 / 往哪边走 / 边界在哪」。
//     像素侧的存在性/单调性不在这里（这里是 API 与盒表），而在 check_paint 的 P56–P60。
const yScreen = (extra) => 'Column { id: "root", width: 360 }\n' +
  'Card { id: "c", parent_id: "root", title: "卡片"' + extra + '}\n' +
  'Text { id: "t", parent_id: "c", text: "内容" }\n';
const yBox = (extra, id = 'c') => {
  const out = JSON.parse(lumen_render(yScreen(extra))).boxes;
  return out.find((b) => b.id === id);
};
const yRej = (src) => JSON.parse(lumen_check(src)).diags;

// 33a 契约里 `elev` 是第 29 个、且 `mask` 在它前面（顺序不是审美：`shapeOk` 按序列判等）
//     M2-Z 起 `tabs`/`tab` 接在 `elev` 之后成为第 30/31，这条判据伸到链尾（不钉「最后一个是 elev」，
//     否则每加一个字段都得改一次——那正是 E91「判据不许钉全局计数」的同类问题）。
//     M2-AL：链尾再伸两格（`role`/`val`，第 33/34）。仍然只钉**相对顺序**与**当前末尾**，
//     不钉「一共多少个」以外的绝对值——`ctrFields.length` 与契约同源，不是硬写的数。
fieldBefore('mask', 'elev') && fieldBefore('elev', 'tabs') && fieldBefore('tabs', 'tab') &&
  fieldBefore('tab', 'ld') && fieldBefore('ld', 'role') && fieldBefore('role', 'val') &&
  fieldBefore('mask', 'tabs') && lastField() === 'shape' &&
  // M2-BE：第 38 字段 `fo` 接在 barH 之后；M2-BI：第 39 字段 `hv` 接在 fo 之后；M2-BJ：第 40 字段 `pr` 接在 hv 之后；
  // M2-BM：第 41 字段 `shape` 接在 pr 之后（纯追加）。
  fieldBefore('barH', 'fo') && fieldBefore('fo', 'hv') && fieldBefore('hv', 'pr') && fieldBefore('pr', 'shape') &&
  // M2-AR：链尾再伸三格（`bar`/`barY`/`barH`，第 35/36/37）。仍只钉**相对顺序**与**当前末尾**，
  // 数量取自账本常量（与契约同源），不在这里另写一个数。
  fieldBefore('val', 'bar') && fieldBefore('bar', 'barY') && fieldBefore('barY', 'barH') &&
  ctrFields.length === BOX_FIELD_COUNT
  ? ok(`33a elev/tabs/tab/ld/role/val/bar/barY/barH 顺序正确（共 ${ctrFields.length} 字段，末尾五格 barH/fo/hv/pr/shape 为滚动条尾字段、视图位与 Avatar 形状）`)
  : bad(`33a 字段位置不对：last=${lastField()} n=${ctrFields.length}`);

// 33b `elev` 三态可分：`-1` = 没写、`0` = 显式贴平、`12` = 浮起
{
  const a = yBox('').elev, b = yBox(', elevation: 0').elev, c = yBox(', elevation: 12').elev;
  a === -1 && b === 0 && c === 12
    ? ok(`33b elev 三态可分（${a}/${b}/${c}）`)
    : bad(`33b elev 三态不可分：${a}/${b}/${c}`);
}

// 33c `elev` 不改几何，也不改盒数（E86）：四坐标与不写时逐项相同、盒数不变
{
  const p = (e) => JSON.parse(lumen_render(yScreen(e)));
  const a = p(''), b = p(', elevation: 12');
  const geo = (o) => JSON.stringify(o.boxes.map((x) => [x.id, x.x, x.y, x.w, x.h, x.depth]));
  geo(a) === geo(b) && a.boxes.length === b.boxes.length
    ? ok(`33c elevation 不改几何（${a.boxes.length} 盒四坐标逐项相同）`)
    : bad(`33c elevation 动了几何或盒数：${a.boxes.length} vs ${b.boxes.length}`);
}

// 33d `Card.radius` 复用 `radius`，`0` 是合法直角、不写是 -1
{
  const a = yBox('').radius, b = yBox(', radius: 0').radius, c = yBox(', radius: 24').radius;
  a === -1 && b === 0 && c === 24
    ? ok(`33d Card.radius 复用字段（${a}/${b}/${c}）`)
    : bad(`33d Card.radius 不对：${a}/${b}/${c}`);
}

// 33e 闸门完备：非 Card 写 `elevation` 必须 `E1a`（本段不动闸门，这条防「顺手放宽」）
{
  const d = yRej('Column { id: "root" }\nText { id: "t", parent_id: "root", text: "x", elevation: 4 }\n');
  const hit = d.some((x) => x.code === 'E1a' && String(x.msg).includes('elevation'));
  hit ? ok('33e 非 Card 写 elevation 被拒（E1a）')
      : bad(`33e 闸门放过了非 Card 的 elevation：${JSON.stringify(d).slice(0, 200)}`);
}

// 33f 边界：`elevation` 越界（-1 / 25）必须拒，且错误码是 E1b+E2（先实跑再钉码）
{
  const cases = [', elevation: -1', ', elevation: 25'];
  const got = cases.map((c) => yRej(yScreen(c)).map((x) => x.code).sort().join('+'));
  got.every((s) => s.includes('E1b') && s.includes('E2'))
    ? ok(`33f elevation 越界被拒（${got.join(' / ')}）`)
    : bad(`33f elevation 越界没被拒：${got.join(' / ')}`);
}

// 33g canvas 侧：`elev > 0` 必须真的设三个 shadow 属性，且用完 restore
//     为什么是行为判据：32b 那种「分支与常量在不在」的源码审计看不见「设了又立刻清掉」
//     （MUT-8 就是这么漏的，见 M2-X 复盘）。
{
  // 成对两个 elev 值：只测一个值的话，「blur 写成常数」也能过——那正是 MUT-5 的形态。
  // 判的是 canvas 侧的**自身口径**（blur = elev*0.9*S，两端同意的唯一桥），不是跨端像素。
  const pullShadow = (e) => {
    const calls = [];
    const fakeWin = {};
    new Function('window', readFileSync(join(root, 'assets/render', 'lumen_canvas.js'), 'utf8'))(fakeWin);
    const ctx = new Proxy({ canvas: { width: 720, height: 640 } }, {
      get(t, k) { return (k in t) ? t[k] : (...a) => { calls.push([String(k), ...a]); }; },
      set(t, k, v) { t[k] = v; calls.push(['set:' + String(k), v]); return true; },
    });
    fakeWin.LumenCanvas.drawBox(ctx, {
      id: 'c', kind: 'Card', parent: 'root', x: 20, y: 20, w: 200, h: 100, depth: 1,
      vis: true, clip: '', sel: false, radius: -1, elev: e,
    });
    const names = calls.map((c) => c[0]);
    const blur = calls.find((c) => c[0] === 'set:shadowBlur');
    return { names, blur: blur ? blur[1] : null };
  };
  const s12 = pullShadow(12), s4 = pullShadow(4);
  const okAll = s12.names.includes('set:shadowColor') && s12.names.includes('set:shadowOffsetY') &&
    s12.blur !== null && Math.abs(s12.blur - 12 * 0.9 * 2) < 1e-6 &&
    s4.blur !== null && Math.abs(s4.blur - 4 * 0.9 * 2) < 1e-6 &&
    s12.names.includes('save') && s12.names.includes('restore');
  okAll ? ok(`33g elev=12/4 设 shadow（blur=${s12.blur}/${s4.blur}）+ save/restore`)
        : bad(`33g shadow 没按 elev 走：${s12.blur}/${s4.blur}`);
}

// 33h canvas 侧负例（成对控制变量）：`elev` 没写 / `0` 时**一次** shadow 属性都不许设
//     没有这条，33g 会被「无条件设 shadow」蒙过去——那时所有 Card 都有阴影，
//     而「elevation: 0 = 贴平」这个语义就没了。
{
  const bad4 = [];
  for (const e of [-1, 0]) {
    const calls = [];
    const fakeWin = {};
    new Function('window', readFileSync(join(root, 'assets/render', 'lumen_canvas.js'), 'utf8'))(fakeWin);
    const ctx = new Proxy({ canvas: { width: 720, height: 640 } }, {
      get(t, k) { return (k in t) ? t[k] : (...a) => { calls.push([String(k), ...a]); }; },
      set(t, k, v) { t[k] = v; calls.push(['set:' + String(k), v]); return true; },
    });
    fakeWin.LumenCanvas.drawBox(ctx, {
      id: 'c', kind: 'Card', parent: 'root', x: 20, y: 20, w: 200, h: 100, depth: 1,
      vis: true, clip: '', sel: false, radius: -1, elev: e,
    });
    if (calls.some((c) => c[0].startsWith('set:shadow'))) bad4.push(e);
  }
  bad4.length === 0 ? ok('33h elev≤0 不设任何 shadow')
                    : bad(`33h elev=${bad4.join(',')} 仍设了 shadow`);
}

// 33i canvas 侧：`radius` 真的进了绘制——`24` 时 `arcTo` 半径 48、不写时 24（12*S）
//     只判「弧度半径」不判像素：这是几何、两端同值，可以判等（E95 只约束机理不同的那部分）。
{
  const pull = (r) => {
    const calls = [];
    const fakeWin = {};
    new Function('window', readFileSync(join(root, 'assets/render', 'lumen_canvas.js'), 'utf8'))(fakeWin);
    const ctx = new Proxy({ canvas: { width: 720, height: 640 } }, {
      get(t, k) { return (k in t) ? t[k] : (...a) => { calls.push([String(k), ...a]); }; },
      set(t, k, v) { t[k] = v; return true; },
    });
    fakeWin.LumenCanvas.drawBox(ctx, {
      id: 'c', kind: 'Card', parent: 'root', x: 0, y: 0, w: 200, h: 100, depth: 1,
      vis: true, clip: '', sel: false, radius: r, elev: -1,
    });
    const arc = calls.filter((c) => c[0] === 'arcTo');
    return arc.length ? arc[0][arc[0].length - 1] : null;
  };
  const r24 = pull(24), rDef = pull(-1);
  r24 === 48 && rDef === 24
    ? ok(`33i Card.radius 进绘制（24→${r24}、没写→${rDef}）`)
    : bad(`33i Card.radius 没进绘制：24→${r24}、没写→${rDef}`);
}

// 33j 变异的对偶：盒里 `elev` 是却在 0..24 之外的越界值到不了绘制层（闸门挡），
//     但布局核**直喂 Node** 时也不许崩（kind 守卫独立成立，同 A123 的口径）。
{
  const lay = JSON.parse(lumen_render(yScreen(', elevation: 24'))).boxes.find((b) => b.id === 'c');
  let threw = false;
  try {
    const fakeWin = {};
    new Function('window', readFileSync(join(root, 'assets/render', 'lumen_canvas.js'), 'utf8'))(fakeWin);
    const ctx = new Proxy({ canvas: { width: 720, height: 640 } }, {
      get(t, k) { return (k in t) ? t[k] : () => {}; }, set() { return true; },
    });
    const wild = Object.assign({}, lay, { elev: 999 });
    fakeWin.LumenCanvas.drawBox(ctx, wild);
    fakeWin.LumenCanvas.drawBox(ctx, Object.assign({}, lay, { elev: -7, radius: -3 }));
  } catch (e) { threw = true; }
  threw ? bad('33j 越界 elev 让绘制层抛异常')
        : ok('33j 越界 elev 不进绘制层崩塌（999/-7 都画得出）');
}

// ======================= 第 34 段：M2-Z · Tabs.active / Tabs.count =======================
// 规格卡 docs/规格卡-M2-Z-tabs.md §4.6；判据 E96（跨字段属闸门职责）、E97（等分用边界式）。
const zScreen = (extra, width = 360) => 'Column { id: "root", width: ' + width + ', padding: 0, spacing: 0 }\n' +
  'Tabs { id: "bar", parent_id: "root"' + extra + ' }\n';
const zTabs = (extra, width = 360) => {
  const out = JSON.parse(lumen_render(zScreen(extra, width))).boxes;
  return out.find((b) => b.kind === 'Tabs');
};
const zDiag = (extra) => JSON.parse(lumen_check(zScreen(extra))).diags.map((d) => d.code);

// 一个假 ctx：`fillRect` 记账，其余当空操作（同 33g/33h 的范式）
const zCtx = () => {
  const got = [];
  const style = {};
  const noop = () => {};
  const base = { fillRect: (x, y, w, h) => got.push({ fill: style.fillStyle, x, y, w, h }),
                 measureText: () => ({ width: 40 }) };
  const ctx = new Proxy(base, {
    get(t, k) { return (k in t) ? t[k] : (k in style ? style[k] : noop); },
    set(t, k, v) { style[k] = v; return true; },
  });
  return { ctx, got };
};
// M2-AA：Tabs 的竖线与指示条挪到了 `overlayTabs`（必须在全部盒之后画），
// 所以「画一个 Tabs」变成两步：`drawBox` 画底色/基线，`overlayTabs` 压竖线/指示条。
// 判据本身一条没改——改的是取证方式（不然门禁看不见那几笔，就会误判成「没画」）。
const zDraw = (b, boxes) => {
  const fakeWin = {};
  new Function('window', readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8'))(fakeWin);
  const { ctx, got } = zCtx();
  fakeWin.LumenCanvas.drawBox(ctx, b);
  fakeWin.LumenCanvas.overlayTabs(ctx, boxes || [b]);
  return got;
};
const zClusters = (xs) => {
  let n = 0, prev = -9;
  for (const x of [...xs].sort((a, b) => a - b)) { if (x - prev > 1) n += 1; prev = x; }
  return n;
};
const Z_PRIMARY = '#2563eb', Z_MUTED = '#e5e7eb';

// 34a 不写 `count`：`tabs`/`tab` 都是 -1，绘制只有「白底 + 基线」两个矩形，没有主色
{
  const b = zTabs('');
  const rs = zDraw(b);
  const prim = rs.filter((r) => r.fill === Z_PRIMARY);
  b.tabs === -1 && b.tab === -1 && rs.length === 2 && prim.length === 0
    ? ok('34a 不写 count：tabs/tab=-1，绘制 2 个矩形、无主色（与 1.27.0 零回归）')
    : bad(`34a 不写 count 的形态不对：tabs=${b.tabs} tab=${b.tab} rect=${rs.length} prim=${prim.length}`);
}

// 34b `count: 4`：3 条竖向分隔（MUTED、宽 ≤ S、高 < 盒高），不画满格宽
{
  const b = zTabs(', count: 4');
  const rs = zDraw(b);
  const vert = rs.filter((r) => r.fill === Z_MUTED && r.w <= 2 && r.h < b.h * 2);
  zClusters(vert.map((r) => r.x)) === 3
    ? ok(`34b count:4 → 3 条分隔（x=${vert.slice(0, 3).map((r) => r.x).join('/')}）`)
    : bad(`34b 分隔线数不对：${zClusters(vert.map((r) => r.x))} 条`);
}

// 34c 指示条跟着 `active` 走（成对判，不判单个位置）：active 0 → 第 1 格、3 → 第 4 格
{
  const p0 = zDraw(zTabs(', count: 4, active: 0')).filter((r) => r.fill === Z_PRIMARY)[0];
  const p3 = zDraw(zTabs(', count: 4, active: 3')).filter((r) => r.fill === Z_PRIMARY)[0];
  p0 && p3 && p0.x === 0 && p3.x === 540 && p0.w === 180 && p3.w === 180
    ? ok(`34c 指示条随 active 移动（0→x=${p0.x}、3→x=${p3.x}，各宽 ${p0.w}）`)
    : bad(`34c 指示条没随 active 走：${JSON.stringify([p0, p3])}`);
}

// 34d 指示条尺寸 == 基线尺寸（高 2*S），宽度 == 格宽（±1）
//     注意单位：`drawKind` 收到的 `w` 已是**像素**（= 盒宽 × S），期望值也必须乘 S——
//     第一版漏了这一步，把 90 与 180 比，判据自己错。
{
  const b = zTabs(', count: 4, active: 2');
  const rs = zDraw(b);
  const p = rs.filter((r) => r.fill === Z_PRIMARY)[0];
  const wantH = 2 * 2;
  const wantW = Math.trunc((b.w * 2 * 3) / 4) - Math.trunc((b.w * 2 * 2) / 4);
  p && p.h === wantH && Math.abs(p.w - wantW) <= 1
    ? ok(`34d 指示条 ${p.w}×${p.h}（格宽 ${wantW}、高 2*S）`)
    : bad(`34d 指示条尺寸不对：${JSON.stringify(p)} 期望宽 ${wantW} 高 ${wantH}`);
}

// 34e E97：最后格的右边界精确等于盒右边界——8 个 count 全查
{
  const bads = [];
  for (const n of [2, 3, 4, 6, 7, 12, 16, 32]) {
    const b = zTabs(`, count: ${n}, active: ${n - 1}`);
    const p = zDraw(b).filter((r) => r.fill === Z_PRIMARY)[0];
    if (!p || p.x + p.w !== (b.x + b.w) * 2) bads.push(`${n}:${p && (p.x + p.w)}≠${(b.x + b.w) * 2}`);
  }
  bads.length === 0
    ? ok('34e 最后格右边界 == 盒右边界（8 个 count 全对，边界式 E97 成立）')
    : bad(`34e 边界式失效：${bads.slice(0, 3).join(',')}`);
}

// 34f `active` 缺省在库侧解析成 0（绘制层不兜底）：与显式 `active: 0` 的盒逐字节相同
{
  const a = JSON.stringify(zTabs(', count: 4'));
  const b = JSON.stringify(zTabs(', count: 4, active: 0'));
  a === b ? ok('34f active 缺省 == 显式 0（库侧解析，绘制层不判）')
          : bad('34f 缺省 active 与显式 0 的盒不同');
}

// 34g E96 闸门：跨字段约束真的拒了。
//
// M2-AA 改了两条（缺陷 D77 + 结构层合并）：
//   1. 「有 active 无 count」不再拒——那是拿**跨行**事实做**单行**判定，真实语料
//      `Tabs { active: 0 }`（段由子给出、不写 count）会被误伤，违反 P8；
//   2. 「count ≠ 子数」与「active ≥ 子数」是新规则，在**结构层**判（单行判不出来），
//      所以剃刀点的取证也换了：拿整屏喂 `lumen_check`，不是单行。
{
  const a = zDiag(', count: 2, active: 5');           // 单行可判：2 槽第 5 个
  const b = zDiag(', active: 2');                     // 单行不可判：不拒（D77）
  const c = zDiag(', count: 2, active: 1');           // 合法
  const kids3 = 'Column { id: "root" }\nTabs { id: "bar", parent_id: "root", active: 0 }\n' +
    'Button { id: "s1", parent_id: "bar", label: "A" }\nButton { id: "s2", parent_id: "bar", label: "B" }\n' +
    'Button { id: "s3", parent_id: "bar", label: "C" }';
  const dCount = JSON.parse(lumen_check(kids3.replace('active: 0 }', 'count: 2, active: 0 }'))).diags.map((x) => x.code);
  const dAct = JSON.parse(lumen_check(kids3.replace('active: 0 }', 'active: 3 }'))).diags.map((x) => x.code);
  const dOk = JSON.parse(lumen_check(kids3)).diags.map((x) => x.code);
  a.includes('E3') && !b.includes('E3') && !c.includes('E3') &&
    dCount.includes('E3') && dAct.includes('E3') && !dOk.includes('E3')
    ? ok('34g E3 五态（单行越界拒 / 单行无 count 不拒- D77 / 单行合法 / count≠子数拒 / active≥子数拒）')
    : bad(`34g E3 判定不对：越界=${JSON.stringify(a)} 无count=${JSON.stringify(b)} 合法=${JSON.stringify(c)} ` +
          `count≠子数=${JSON.stringify(dCount)} active≥子数=${JSON.stringify(dAct)} 有子合法=${JSON.stringify(dOk)}`);
}

// 34h 抽稀：窄屏 count:32（格宽 6px < 4*S）一条分隔都不画；count:16（12px）画 15 条
{
  const v32 = zDraw(zTabs(', count: 32', 96)).filter((r) => r.fill === Z_MUTED && r.w <= 2 && r.h < 40 * 2);
  const v16 = zDraw(zTabs(', count: 16', 96)).filter((r) => r.fill === Z_MUTED && r.w <= 2 && r.h < 40 * 2);
  zClusters(v32.map((r) => r.x)) === 0 && zClusters(v16.map((r) => r.x)) === 15
    ? ok('34h 抽稀（96 宽下 32 格 0 条、16 格 15 条）')
    : bad(`34h 抽稀不对：32格=${zClusters(v32.map((r) => r.x))} 16格=${zClusters(v16.map((r) => r.x))}`);
}

// 34i 越界直喂（绕过闸门）不崩——闸门保证到不了，这里只判「没有把绘制层拖崩」
{
  const b = Object.assign({}, zTabs(''), { tabs: 4, tab: 99 });
  let threw = false;
  try { zDraw(b); } catch (e) { threw = true; }
  threw ? bad('34i 越界 tab 让绘制层抛异常')
        : ok('34i 越界 tab 不进绘制层崩塌（只判不崩，合法性由 E3 负责）');
}

// 34j 这两个字段不改几何（E86）：count/active 全部取值下盒 (x,y,w,h) 逐项相同
{
  const geo = (o) => JSON.stringify([o.x, o.y, o.w, o.h]);
  const base = geo(zTabs(''));
  const same = ['', ', count: 1', ', count: 4', ', count: 32', ', count: 4, active: 3',
    ', count: 32, active: 31'].every((e) => geo(zTabs(e)) === base);
  same ? ok(`34j tabs/tab 不改几何（${base}）`)
       : bad('34j count/active 动了盒几何');
}

// 34k 分隔线的**位置**必须等于边界式 `x + trunc(w*i/n)`（E97 的另一半）。
// 为什么单开一条：34b 只数「3 条」，而累加式在 w 能被 n 整除时条数与位置都对，
// 在 d 不能被整除时条数对、位置逐格右偏——「数数量」的判据抓不到「位置错」。
// 实测：MUT-4 只改分隔线时 34b/34e 全绿，就是这条缺口。
{
  const bads = [];
  for (const n of [3, 6, 7, 12]) {
    const b = zTabs(`, count: ${n}`);
    const rs = zDraw(b);
    const vert = rs.filter((r) => r.fill === Z_MUTED && r.w <= 2 && r.h < b.h * 2)
      .map((r) => r.x).sort((a, b2) => a - b2);
    // 去掉同一簇的重复列：只留每条线的最左列
    const uniq = [];
    for (const x of vert) if (!uniq.length || x - uniq[uniq.length - 1] > 1) uniq.push(x);
    if (uniq.length !== n - 1) { bads.push(`${n}:条数${uniq.length}`); continue; }
    for (let i = 1; i < n; i++) {
      const want = Math.trunc((b.w * 2 * i) / n);
      if (uniq[i - 1] !== want) { bads.push(`${n}#${i}:${uniq[i - 1]}≠${want}`); break; }
    }
  }
  bads.length === 0
    ? ok('34k 分隔线位置 == x+trunc(w*i/n)（3/6/7/12 逐条对准，累加式会逐格右偏）')
    : bad(`34k 分隔线位置偏移：${bads.slice(0, 4).join(',')}`);
}

// ===== 35) M2-AA：`Tabs` 段 = 真子节点（API 1.29.0）=====
//
// 34 段判的是「无子 Tabs」的槽位绘制（`count` 等分出来的空槽），1.29.0 原样保留。
// 这一段判**有子** Tabs：段是真盒、`active` 是初值、`count` 与子数必须一致。
// 两条路径同时存在，所以两组判据并存、互不替代。
//
// 判据一律走**公开调用面**（render/check/dispatch）：这一段的改动全在布局核与闸门，
// 用源码审计只能看到「有没有写」，看不到「写出来的盒对不对」。
{
  // 段带 `on_tap: select:`（真语料 09_tabs 就是这么写的）：不带动作的盒不可点，
  // `dispatch` 不会改 state，35e 就会「点了一个不可点的段」而误判成规则失效。
  const seg = (n, extra) => {
    let s = 'Column { id: "root", padding: 12, width: 360 }\nTabs { id: "bar", parent_id: "root"' + (extra || '') + ' }\n';
    for (let i = 0; i < n; i++) s += `Button { id: "s${i}", parent_id: "bar", label: "T${i}", on_tap: "select:s${i}" }\n`;
    return s;
  };
  const R = (s) => JSON.parse(lumen_render(s));
  const kBoxes = (o) => o.boxes.filter((b) => b.parent === 'bar');

  // 35a 起点缺陷的正面：1.28.0 时这 2 个子盒**根本不存在**（check 收、盒表不收）。
  const o3 = R(seg(3, ', active: 0'));
  const k3 = kBoxes(o3);
  (o3.rejected === 0 && k3.length === 3 && k3.map((b) => b.id).join(',') === 's0,s1,s2')
    ? ok(`35a Tabs 挂 3 子：盒表有 3 段（1.28.0 是 0 段）——${k3.map((b) => b.id)}`)
    : bad(`35a 段没进盒表：rej=${o3.rejected} 段=${JSON.stringify(k3.map((b) => b.id))}`);

  // 35b 等分是**边界式**，且除不尽时余数落在最后一格（336/5 → 67,67,67,67,68）
  const k5 = kBoxes(R(seg(5)));
  const w5 = k5.map((b) => b.w).join(',');
  const x5 = k5.map((b) => b.x).join(',');
  (w5 === '67,67,67,67,68' && x5 === '12,79,146,213,280')
    ? ok(`35b 336/5 边界式等分（宽 ${w5}；x ${x5}）`)
    : bad(`35b 等分不对：宽 ${w5} x ${x5}（累加式会停在 347）`);

  // 35c 段高 = 父高 - 4，父高恒 40（容器化不等于「高度交给子」）
  const bar3 = o3.boxes.find((b) => b.id === 'bar');
  (bar3.h === 40 && k3.every((b) => b.h === 36 && b.y === bar3.y))
    ? ok('35c 父高恒 40、段高 36（底部 4px 让给基线+指示条）')
    : bad(`35c 高度不对：父 ${bar3.h} 段 ${k3.map((b) => b.h)}`);

  // 35d `active` 是**初值**：不写 `selected` 也有 sel，且只亮一个
  const selOf = (o) => kBoxes(o).filter((b) => b.sel).map((b) => b.id).join(',');
  (selOf(o3) === 's0' && selOf(R(seg(3, ', active: 2'))) === 's2' && selOf(R(seg(3))) === 's0')
    ? ok('35d active 派生 sel（0→s0、2→s2、缺省→s0），语料不写 selected')
    : bad(`35d active 没派生成 sel：${selOf(o3)} / ${selOf(R(seg(3, ', active: 2')))} / ${selOf(R(seg(3)))}`);

  // 35e 同父被 state 触碰后**完全听 state**（touched 规则）；
  //     别的组被触碰不影响这一组（否则「点了别处的按钮，标签自己跳了」）
  const o3b = o3.boxes.find((b) => b.id === 's1');
  const d1 = JSON.parse(lumen_dispatch(seg(3, ', active: 0'), '{}', o3b.x + 4, o3b.y + 4));
  const d2 = JSON.parse(lumen_dispatch(seg(3, ', active: 0') + 'Button { id: "ext", parent_id: "root", label: "X" }\n',
    '{}', 20, 200));
  const selD1 = d1.boxes.filter((b) => b.parent === 'bar' && b.sel).map((b) => b.id).join(',');
  const selD2 = d2.boxes.filter((b) => b.parent === 'bar' && b.sel).map((b) => b.id).join(',');
  (selD1 === 's1' && selD2 === 's0')
    ? ok(`35e 点到本组 → 听 state（${selD1}）；点到别处 → 保留初值（${selD2}）`)
    : bad(`35e touched 规则不对：本组=${selD1} 别处=${selD2}`);

  // 35f `count` 与子数的一致性：写了不等 → E3；相等 → 过；不写 → 过
  const dg = (s) => JSON.parse(lumen_check(s)).diags.map((d) => d.code);
  const cBad = dg(seg(3, ', count: 5'));
  const cEq = dg(seg(3, ', count: 3'));
  const cNone = dg(seg(3));
  (cBad.includes('E3') && !cEq.includes('E3') && !cNone.includes('E3'))
    ? ok('35f count≠子数 → E3；相等/不写 → 过（有子时 count 可选）')
    : bad(`35f count 一致性不对：5=${JSON.stringify(cBad)} 3=${JSON.stringify(cEq)} none=${JSON.stringify(cNone)}`);

  // 35g `active` ≥ 子数 → E3（有子时的上界由子数给，不是 count）
  const aBad = dg(seg(3, ', active: 3'));
  const aOk = dg(seg(3, ', active: 2'));
  (aBad.includes('E3') && !aOk.includes('E3'))
    ? ok('35g active ≥ 子数 → E3（上界由子数给）')
    : bad(`35g active 上界不对：3=${JSON.stringify(aBad)} 2=${JSON.stringify(aOk)}`);

  // 35h 无子 Tabs 仍是 1.28.0 语义（`count` 画空槽）——零回归的那一半
  const oNone = R('Column { id: "root", padding: 12, width: 360 }\nTabs { id: "bar", parent_id: "root", count: 4, active: 1 }\n');
  const nb = oNone.boxes.find((b) => b.id === 'bar');
  (oNone.boxes.length === 2 && nb.tabs === 4 && nb.tab === 1 && kBoxes(oNone).length === 0)
    ? ok('35h 无子 Tabs 保留旧语义（tabs=4/tab=1、无段盒）')
    : bad(`35h 无子语义变了：盒=${oNone.boxes.length} tabs=${nb.tabs} tab=${nb.tab}`);

  // 35i `Box` 字段数：E86 的硬账——段是节点，节点自有 `label`/`sel`，
  //     所以「让 Tabs 有段」这条需求**没有**换来一个新字段。
  //     M2-AI 的 `ld` 是另一件事（`Button.loading` 确实需要一个盒字段），字段数 31 → 32；
  //     M2-AL 的 `role`/`val` 是第三件（图表元素要能被采集侧按 role 分桶、被判据按 val 反算），
  //     字段数 32 → 34。**每一次加字段都要在这里显式承认一次**——这是 E86 的账本，
  //     不是随口报数：字段数悄悄变了而这条没红，E86 就退化成一句口号。
  const keys = Object.keys(bar3);
  // M2-AR：34 → 37（bar/barY/barH）；M2-BE：→ 38（fo）；M2-BI：→ 39（hv）；M2-BJ：→ 40（pr）；M2-BM：→ 41（末位 shape）。数取自账本常量。
  (keys.length === BOX_FIELD_COUNT && keys[keys.length - 5] === 'barH' && keys[keys.length - 4] === 'fo' && keys[keys.length - 3] === 'hv' && keys[keys.length - 2] === 'pr' && keys[keys.length - 1] === 'shape')
    ? ok(`35i Box ${keys.length} 字段（末五位 barH/fo/hv/pr/shape：M2-AR 滚动条 + M2-BE 焦点位 + M2-BI 悬停位 + M2-BJ 按下位 + M2-BM Avatar 形状，E86 账本）`)
    : bad(`35i 字段数变了：${keys.length} → ${keys.join(',')}`);

  // 35j 段的位置只认子盒：`Box.tabs` 是段数（子数优先），`Box.tab` 是 active 解析值
  (bar3.tabs === 3 && bar3.tab === 0)
    ? ok('35j tabs=子数、tab=active（子数优先，无子回落 count）')
    : bad(`35j tabs/tab 不对：${bar3.tabs}/${bar3.tab}`);

  // 35k/35l：**canvas 侧**的后置层（`overlayTabs`）也要判。
  //
  // 为什么补这两条：变异检验里 MUT-10（指示条永远画第一段）与 MUT-11（指示条铺满父盒）
  // 都 MISS 了——因为 `check_paint.py` 只跑 Pillow，canvas 侧一条像素判据都没有。
  // 真去截浏览器再数像素太重；这里用同一个假 ctx（34b 的范式）直接记账**有子**路径的
  // 那几笔，成本是零，且抓的正是「结论错误」而不是「写法不同」。
  {
    const mkBox = (id, parent, x, w, sel, kind) => ({
      id, parent, kind: kind || 'Button', x, y: 12, w, h: 36, depth: 2,
      vis: true, clip: '', sel: !!sel, tabs: -1, tab: -1, label: id, radius: -1,
      size: 16, wt: 0, ink: '', tone: 'ghost', ph: false, mask: false, elev: -1,
    });
    const bar = Object.assign(mkBox('bar', 'root', 12, 336, false, 'Tabs'), { h: 40, tabs: 3, tab: 1 });
    const kids = [mkBox('k0', 'bar', 12, 112, false), mkBox('k1', 'bar', 124, 112, true), mkBox('k2', 'bar', 236, 112, false)];
    const rs = zDraw(bar, [bar].concat(kids));
    const prim = rs.filter((r) => r.fill === Z_PRIMARY);
    // 指示条：只一笔（35k），且落在 sel 那一段上（x=124*2、宽 112*2）
    const kOk = prim.length === 1 && prim[0].x === 248 && prim[0].w === 224 && prim[0].y === (12 + 40 - 2) * 2;
    kOk
      ? ok(`35k canvas 指示条压在 sel 段上（x=${prim[0].x} w=${prim[0].w}，只一笔）`)
      : bad(`35k canvas 指示条不对：${JSON.stringify(prim.slice(0, 2))}`);

    const vert = rs.filter((r) => r.fill === Z_MUTED && r.w <= 2 && r.h < 40 * 2).map((r) => r.x).sort((a, b2) => a - b2);
    const uniq = [];
    for (const x of vert) if (!uniq.length || x - uniq[uniq.length - 1] > 1) uniq.push(x);
    (uniq.length === 2 && uniq[0] === 248 && uniq[1] === 472)
      ? ok(`35l canvas 分隔线贴段边界（${uniq}）`)
      : bad(`35l canvas 分隔线不对：${JSON.stringify(uniq)}（应为 [248,472]）`);

    // 35m 有子路径的**抽稀**：段宽 < 4*S 时不画竖线。
    // 这条单开，因为「段宽」是子盒给的、和无子路径的「count 等分宽」是两个来源：
    // 只判一条，另一条的阈值被删掉了也没人知道（MUT-12 同型）。
    const narrow = (n, w) => {
      const bar2 = Object.assign(mkBox('bar', 'root', 12, w, false, 'Tabs'), { h: 40, tabs: n, tab: 0 });
      const ks = [];
      for (let i = 0; i < n; i++) ks.push(mkBox('n' + i, 'bar', 12 + Math.trunc((w * i) / n), Math.trunc((w * (i + 1)) / n) - Math.trunc((w * i) / n), i === 0));
      const rs2 = zDraw(bar2, [bar2].concat(ks));
      const v2 = rs2.filter((r) => r.fill === Z_MUTED && r.w <= 2 && r.h < 40 * 2).map((r) => r.x).sort((a, b3) => a - b3);
      const u2 = [];
      for (const x of v2) if (!u2.length || x - u2[u2.length - 1] > 1) u2.push(x);
      return u2.length;
    };
    const n8 = narrow(8, 96);    // 每段 12px → 7 条
    const n32 = narrow(32, 96);  // 每段 3px  → 0 条
    (n8 === 7 && n32 === 0)
      ? ok(`35m canvas 段宽抽稀（96 宽：8 段 ${n8} 条、32 段 ${n32} 条）`)
      : bad(`35m canvas 段宽抽稀不对：8 段=${n8}、32 段=${n32}`);
  }
}

// ===== 36) M2-AB：`Tabs` 的段点得动 + `E1d` 非容器不许挂子（API 1.30.0）=====
//
// 第 35 段判的是「段是不是真盒」（几何）；这一段判**行为**：点下去发生什么、不合法结构会不会被拒。
// 两组判据互不替代——盒对齐了但点不动，正是 1.29.0 的真相（起点实测 handled=false）。
//
// 36a–36f 一律走 `lumen_dispatch`（公开调用面），不读源码：
// 这一段的改动全在事件链上，「写了 if」和「真的生效」差着一整套 state 编码。
{
  // 段上**不写** on_tap：1.30.0 之前这是哑块，现在由父的 kind 决定
  const seg2 = (n, tabsExtra) => {
    let s = 'Column { id: "root", padding: 12, width: 360 }\nTabs { id: "bar", parent_id: "root"' + (tabsExtra || '') + ' }\n';
    for (let i = 0; i < n; i++) s += `Button { id: "s${i}", parent_id: "bar", label: "T${i}", variant: Ghost }\n`;
    return s;
  };
  const R2 = (s) => JSON.parse(lumen_render(s));
  const D2 = (s, st, x, y) => JSON.parse(lumen_dispatch(s, st, x, y));
  const kidOf = (o, id) => o.boxes.find((b) => b.id === id);
  const segSels = (o) => o.boxes.filter((b) => b.parent === 'bar' && b.sel).map((b) => b.id).join(',');

  const s3 = seg2(3);
  const k1 = kidOf(R2(s3), 's1');

  // 36a 点段 = 选中它（本体育义）：`handled` 为真、state 里带上选中、盒上只亮一个
  const d1 = D2(s3, '{}', k1.x + 4, k1.y + 4);
  (d1.handled === true && d1.id === 's1' && d1.state.includes('selected=s1') && segSels(d1) === 's1')
    ? ok(`36a 点段自动选中（handled=true、state=${d1.state}、只亮 ${segSels(d1)}）`)
    : bad(`36a 点段没反应：handled=${d1.handled} state=${d1.state} sel=${segSels(d1)}`);

  // 36b 段上写 `on_tap: select:<自己>` 的旧写法**照旧能用**（向后兼容，不是必须）
  const s3old = s3.replace('variant: Ghost', 'variant: Ghost, on_tap: "select:s1"', 1).replace('id: "s1"', 'id: "s1"');
  const s3old2 = 'Column { id: "root", padding: 12, width: 360 }\nTabs { id: "bar", parent_id: "root" }\n' +
    ['s0', 's1', 's2'].map((id) => `Button { id: "${id}", parent_id: "bar", label: "T", variant: Ghost, on_tap: "select:${id}" }\n`).join('');
  const dOld = D2(s3old2, '{}', kidOf(R2(s3old2), 's1').x + 4, kidOf(R2(s3old2), 's1').y + 4);
  (dOld.handled === true && segSels(dOld) === 's1')
    ? ok('36b 段上的旧写法（on_tap: select:自己）照旧生效——兼容而不是替换')
    : bad(`36b 旧写法失效：${dOld.state} / ${segSels(dOld)}`);

  // 36c `Tabs.on_change` 接线：切段之后执行（hide 掉一段 → 盒表少一盒）
  const sChange = seg2(3, ', on_change: "hide:s2"');
  const dCh = D2(sChange, '{}', kidOf(R2(sChange), 's1').x + 4, kidOf(R2(sChange), 's1').y + 4);
  (dCh.handled === true && dCh.state.includes('hidden=s2') && dCh.state.includes('selected=s1') &&
   dCh.boxes.filter((b) => b.parent === 'bar').length === 2)
    ? ok(`36c Tabs.on_change 在切段后执行（${dCh.state}，段盒 3→2）`)
    : bad(`36c on_change 没执行：${dCh.state} 段盒=${dCh.boxes.filter((b) => b.parent === 'bar').length}`);

  // 36d 顺序：on_change 看到的是**切段之后**的世界（它改选中会赢过本体）
  const sOrder = seg2(3, ', on_change: "select:s2"');
  const dOrd = D2(sOrder, '{}', kidOf(R2(sOrder), 's1').x + 4, kidOf(R2(sOrder), 's1').y + 4);
  (segSels(dOrd) === 's2')
    ? ok('36d on_change 看到切段后的世界（select:s2 覆盖本体的 s1）')
    : bad(`36d 顺序反了：终态亮 ${segSels(dOrd)}（应 s2）`);

  // 36e on_change 失败不回滚本体（宿主写错 id 不该让用户点了没反应）
  const sFail = seg2(3, ', on_change: "show:nope"');
  const dFail = D2(sFail, '{}', kidOf(R2(sFail), 's1').x + 4, kidOf(R2(sFail), 's1').y + 4);
  (dFail.handled === true && dFail.state === 'selected=s1')
    ? ok(`36e on_change 失败不回滚切段（state=${dFail.state}）`)
    : bad(`36e 失败路径不对：${dFail.state}`);

  // 36f 禁用的段点不动（blocker 优先于本体）
  const dDis = D2(s3, 'disabled=s1', k1.x + 4, k1.y + 4);
  (dDis.blocked === true && dDis.handled === false && dDis.state === 'disabled=s1' && segSels(dDis) === 's0')
    ? ok('36f disabled 的段点不动（blocked=true、state 不动、亮着的仍是 s0）')
    : bad(`36f 禁用段还能切：blocked=${dDis.blocked} state=${dDis.state} sel=${segSels(dDis)}`);
}

// 36g–36j：`E1d`（非容器不许挂子）——闸门的判据，走 `lumen_check`。
{
  const C2 = (lines) => JSON.parse(lumen_check(lines.join('\n')));
  const codes = (o) => o.diags.map((d) => d.code);

  // 36g 起点缺陷（D32/D78 的整族）：`Button` 挂 `Text` 必须**被拒**，不是静默丢弃
  const g = C2([
    'Column { id: "root", width: 360 }',
    'Button { id: "b", parent_id: "root", label: "B" }',
    'Text { id: "x", parent_id: "b", text: "子" }',
  ]);
  // 注意：`lumen_check` 的 JSON 只有 mounted/rejected/deferred/diags，**没有 nodes**——
  // 「拒完之后树里还剩几个」这一面只有 MoonBit 侧的 A180/A182 看得到（`check_file` 的返回值）。
  // 调用面用 `mounted` 判同一件事：被拒的行不许再算进 mounted（D78 的老毛病正是「拒了照算」）。
  (g.rejected === 1 && codes(g)[0] === 'E1d' && g.diags[0].line === 3 && g.mounted === 2)
    ? ok(`36g Button 挂 Text → E1d（line 3、mounted 2，被拒的行不算挂上）`)
    : bad(`36g 没拒：rej=${g.rejected} codes=${JSON.stringify(codes(g))} mounted=${g.mounted}`);

  // 36h 7 个容器各挂一子全绿 + 父不存在仍走 E2 软失败（E1d 不许抢 E2 的活）
  const hOk = C2([
    'Column { id: "c", width: 360 }',
    'Row { id: "r", parent_id: "c" }',
    'Text { id: "t1", parent_id: "r", text: "甲" }',
    'Stack { id: "s", parent_id: "c" }',
    'Text { id: "t2", parent_id: "s", text: "乙" }',
    'ScrollView { id: "sc", parent_id: "c" }',
    'Column { id: "c2", parent_id: "sc" }',
    'Dialog { id: "d", parent_id: "s" }',
    'Text { id: "t3", parent_id: "d", text: "丙" }',
    'Card { id: "cd", parent_id: "c" }',
    'Text { id: "t4", parent_id: "cd", text: "丁" }',
    'Tabs { id: "tb", parent_id: "c" }',
    'Button { id: "tb0", parent_id: "tb", label: "段" }',
  ]);
  const hMiss = C2(['Column { id: "root", width: 360 }', 'Text { id: "x", parent_id: "nope", text: "子" }']);
  (hOk.rejected === 0 && hOk.diags.length === 0 && hMiss.rejected === 0 && hMiss.deferred === 1 && codes(hMiss)[0] === 'E2')
    ? ok('36h 7 容器挂子全过；父不存在仍是 E2 软失败（E2 软、E1d 硬）')
    : bad(`36h 覆盖面/分工不对：ok=${JSON.stringify(codes(hOk))} miss=${JSON.stringify(codes(hMiss))} rej=${hMiss.rejected} def=${hMiss.deferred}`);

  // 36i 连带：`Button→Text→Text` 三节点里后两个都拒（只拒父会让子成孤儿）
  const i3 = C2([
    'Column { id: "root", width: 360 }',
    'Button { id: "b", parent_id: "root", label: "B" }',
    'Text { id: "x", parent_id: "b", text: "子" }',
    'Text { id: "y", parent_id: "x", text: "孙" }',
  ]);
  (i3.rejected === 2 && i3.mounted === 2 && codes(i3).join(',') === 'E1d,E1d')
    ? ok('36i E1d 连带（Button→Text→Text 拒 2 个，mounted 仍 2）')
    : bad(`36i 连带不对：rej=${i3.rejected} mounted=${i3.mounted} codes=${JSON.stringify(codes(i3))}`);
}

// 36j 真实语料 09_tabs：点第 2 段 → 段选中 + 面板换页（本体育义与页面 on_tap 并存）
//     这条是全段唯一的「真语料」判据：单元用例都是三行小屏，语料才是「11 屏里那一个」。
{
  const tabsSrc = corpus.find((c) => c.name === '09_tabs').source;
  const r0 = JSON.parse(lumen_render(tabsSrc));
  const tb = r0.boxes.find((b) => b.id === 'tab_b');
  const d = JSON.parse(lumen_dispatch(tabsSrc, '{}', tb.x + 4, tb.y + 6));
  const ids = d.boxes.map((b) => b.id);
  (d.handled === true && d.state.includes('selected=tab_b') && ids.includes('pa_b') && !ids.includes('pa_a') && !ids.includes('pa_c'))
    ? ok(`36j 09_tabs 点第 2 段 → ${d.state}，面板 a→b`)
    : bad(`36j 语料点段不对：handled=${d.handled} state=${d.state} 面板=${ids.filter((x) => x.startsWith('pa_'))}`);
}

// ===== 37) M2-AI：`Button.loading` 真参与（第 32 字段 `ld` + 拦截）=====
// 起点（`.csiv/exp_mai.mjs`，**先取 lumene_render 的初态再递回**的 S0 口径）：
//   busy(`loading:true`) → handled=true、state 真的变了；盒表 31 字段里没有任何 loading 痕迹。
//   也就是「写与不写逐字段相同」（D95）。
// 本段钉协议面：字段在不在、派生对不对、拦没拦住、同屏普通按钮有没有被一起改掉。
// 像素面（字没了 / 环上有一圈且缺左上 / 几何不变 / canvas 同构）在 check_paint 的 P102–P107。
{
  const m37 = (src) => JSON.parse(lumen_render(src));
  const mk37 = (extra) => 'Column { id: "root", spacing: 8, padding: 12 }\n' +
    'Button { id: "busy", parent_id: "root", label: "支付", on_tap: "hide:tip"' + extra + ' }\n' +
    'Text { id: "tip", parent_id: "root", text: "点过就藏" }\n';

  // 37a 每屏每盒都带 `ld` 且是 bool；真语料里**恰好一个** true（12_loading/pay）。
  //     「恰好一个」是硬账：多一个说明派生把别人的字段认成了 loading。
  const allBool = corpus.every((c) => m37(c.source).boxes.every((b) => typeof b.ld === 'boolean'));
  const trues37 = [];
  for (const c of corpus) {
    for (const b of m37(c.source).boxes) if (b.ld === true) trues37.push(`${c.name}/${b.id}`);
  }
  (allBool && trues37.length === 1 && trues37[0] === '12_loading/pay')
    ? ok(`37a 全 ${corpus.length} 屏每盒带 ld(bool)，真语料恰一个 true：${trues37.join(',')}`)
    : bad(`37a ld 不合规：allBool=${allBool} trues=${JSON.stringify(trues37).slice(0, 140)}`);

  // 37b 派生三态（true / false / 不写）+ 非 Button 写 `loading` 被闸门拒（E1a）。
  const ldOf = (extra) => m37(mk37(extra)).boxes.find((b) => b.id === 'busy').ld;
  const bT = ldOf(', loading: true');
  const bF = ldOf(', loading: false');
  const bN = ldOf('');
  const tRej37 = yRej('Column { id: "root" }\nText { id: "t", parent_id: "root", text: "x", loading: true }\n');
  (bT === true && bF === false && bN === false && tRej37.length === 1 && tRej37[0].code === 'E1a')
    ? ok(`37b ld 三态可分（${bT}/${bF}/${bN}）+ 非 Button 写 loading 被拒（${tRej37[0].code}）`)
    : bad(`37b 派生不对：${bT}/${bF}/${bN} diags=${JSON.stringify(tRej37).slice(0, 120)}`);

  // 37c 拦截四件套（× busy）：不执行、不冒泡、状态一个字不动。
  //     必须用初态 S0 递回——传空串会绕过 enabled:false 的 disabled 段（起点第一版实验的假数）。
  const src37 = mk37(', loading: true');
  const g37 = m37(src37);
  const busy37 = g37.boxes.find((b) => b.id === 'busy');
  const d37 = JSON.parse(lumen_dispatch(src37, g37.state,
    Math.floor(busy37.x + busy37.w / 2), Math.floor(busy37.y + busy37.h / 2)));
  (d37.hit === true && d37.id === 'busy' && d37.blocked === true && d37.handled === false &&
    d37.handler === '' && d37.action === '' && d37.state === g37.state)
    ? ok(`37c loading 吞掉点击（blocked=${d37.blocked} handled=${d37.handled} state 未变）`)
    : bad(`37c 没拦住：hit=${d37.hit} id=${d37.id} blocked=${d37.blocked} handled=${d37.handled} handler=${d37.handler} state=${d37.state}`);

  // 37d 反向（× 同屏不写 loading 的按钮）：照旧执行。
  //     没有这条，「把所有点击都拦掉」也能让 37c 绿。
  const src37d = mk37('');
  const g37d = m37(src37d);
  const busy37d = g37d.boxes.find((b) => b.id === 'busy');
  const d37d = JSON.parse(lumen_dispatch(src37d, g37d.state,
    Math.floor(busy37d.x + busy37d.w / 2), Math.floor(busy37d.y + busy37d.h / 2)));
  (d37d.blocked === false && d37d.handled === true && d37d.handler === 'busy' &&
    d37d.state === 'hidden=tip')
    ? ok(`37d 反向：不写 loading 照旧执行（handled=${d37d.handled} state=${d37d.state}）`)
    : bad(`37d 反向不成立：blocked=${d37d.blocked} handled=${d37d.handled} handler=${d37d.handler} state=${d37d.state}`);
}

// 37e–37f 真语料 `12_loading`：同一屏上「loading 拦住了」与「普通按钮没被误拦」并排可读。
//     这两条是全段唯一的真语料判据——单元用例都是三行小屏，语料才是「12 屏里那一屏」。
{
  const ldSrc = corpus.find((c) => c.name === '12_loading').source;
  const g = JSON.parse(lumen_render(ldSrc));
  const pay = g.boxes.find((b) => b.id === 'pay');
  const can = g.boxes.find((b) => b.id === 'cancel');
  const dPay = JSON.parse(lumen_dispatch(ldSrc, g.state,
    Math.floor(pay.x + pay.w / 2), Math.floor(pay.y + pay.h / 2)));
  const idsPay = dPay.boxes.map((b) => b.id);
  // 37e 点 loading 按钮：被拦，`note` 仍可见（hide:note 没执行）
  (dPay.blocked === true && dPay.handled === false && idsPay.includes('note') && dPay.state === g.state)
    ? ok('37e 12_loading/pay 被拦（blocked=true，note 仍在、state 未变）')
    : bad(`37e 语料 loading 没拦住：blocked=${dPay.blocked} handled=${dPay.handled} note=${idsPay.includes('note')} state=${dPay.state}`);

  // 37f 同屏 cancel：照旧执行，`note` 被藏掉（这是 37e 的正面证据：这一屏的动作是真的能跑的）
  const dCan = JSON.parse(lumen_dispatch(ldSrc, g.state,
    Math.floor(can.x + can.w / 2), Math.floor(can.y + can.h / 2)));
  const idsCan = dCan.boxes.map((b) => b.id);
  (dCan.blocked === false && dCan.handled === true && !idsCan.includes('note'))
    ? ok(`37f 12_loading/cancel 照旧执行（note 已藏，state=${dCan.state}）`)
    : bad(`37f 语料普通按钮被误拦：blocked=${dCan.blocked} handled=${dCan.handled} note=${idsCan.includes('note')}`);
}

// ===== 38) M2-AJ：我读的这一份 == check_paint 读的那一份（D96）=====
// `check_api` 读 `_build` 产物，`check_paint` / `canvas_kind.py` / `assets/render/*.html` 读
// `assets/render/lumen_api.js` 副本。两面是不是同一份代码，此前没有任何判据问过：
// M2-AJ 起点实测——把副本追加 18 字节后，`check_paint` 仍 `TOTAL 107 项，红 0`、
// 本脚本仍 `RESULT OK`，两张脸对着两份代码都绿。
// 判据实现在 `tools/sync_api.py`（唯一拷贝入口），这里只消费它的结论（规则 13①：一个主人）。
{
  let r38 = null;
  try {
    const out = execFileSync(process.env.PYTHON || 'python', ['tools/sync_api.py', '--check', '--json'],
      { cwd: root, encoding: 'utf8' });
    r38 = JSON.parse(out.trim().split('\n').pop());
  } catch (e) {
    // stale(3) / no-build(4) 也会抛异常，但 stdout 里那行 JSON 仍是有效结论
    const s = ((e && e.stdout) || '').toString().trim().split('\n').pop();
    try { r38 = JSON.parse(s); } catch { r38 = null; }
  }
  const d38 = (r38 && r38.detail) || {};
  const sig38 = (x) => (x ? `${x.sha256.slice(0, 16)} ${x.bytes}B` : '不存在');
  const st38 = r38 && r38.status;
  st38 === 'fresh'
    ? ok(`38a 两面同一份代码（assets 副本 == _build 产物：${sig38(d38.src)}）`)
    : bad(`38a 两面不同源：status=${st38} src=${sig38(d38.src)} dst=${sig38(d38.dst)}`
        + `（修法：python tools/sync_api.py --apply）`);
}

// ===== 39) M2-AL：`lumen_chart` 语义编译（图表进盒表）=====
//
// flint-chart 的思想落到这里：作者只声明「哪个字段是类别、哪个是数量」，
// 零基线 / nice 上界 / 5 等分刻度 / 柱宽 / 标签抽稀全部由编译器推（规格卡 §4 R1–R8）。
//
// 本段与 `check_paint` 的 P110–P114 是**两层**，缺一层就有一种假绿：
//   本段在**盒层**判算术（`h = floor(plotH·val/vmax)`、vmax 是 nice 值、网格等距、抽稀步长）；
//   P110–P114 在**像素层**判同源（画出来的 == 盒里写的）。
// 只判盒层：「编译器对、绘制端错」全绿；只判像素层：「编译器算错、绘制端照着错」全绿。
{
  const CH = (s) => JSON.parse(lumen_chart(s));
  const SPEC = [
    'chart {',
    '  kind: Bar,',
    '  title: "月活",',
    '  x: "1月,2月,3月,4月,5月,6月,7月,8月",',
    '  y: "12,31,28,45,52,38,0,20",',
    '}',
  ].join('\n');
  const o = CH(SPEC);
  const ctr = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8'));

  // 39a 版本与契约同源（这条是「改了形状没升版本」的通用护栏，每个新导出都要有）
  (typeof lumen_chart === 'function' && o.version === ctr.apiVersion)
    ? ok(`39a lumen_chart 在且版本一致：${o.version} == 契约 ${ctr.apiVersion}`)
    : bad(`39a lumen_chart 版本不对：${o && o.version} vs ${ctr.apiVersion}`);

  const plot = o.boxes.find((b) => b.role === 'plot');
  const bars = o.boxes.filter((b) => b.role === 'bar');
  const grids = o.boxes.filter((b) => b.role === 'gridY');
  const lx = o.boxes.filter((b) => b.role === 'labelX');
  const ly = o.boxes.filter((b) => b.role === 'labelY');
  const axX = o.boxes.filter((b) => b.role === 'axisX');
  const axY = o.boxes.filter((b) => b.role === 'axisY');

  // 39b 盒数与 kind：8 柱 → 1 plot + 6 gridY + 6 labelY + 1 axisY + 1 axisX + 8 bar + 8 labelX + 1 title = 32
  const allChart = o.boxes.every((b) => b.kind === 'Chart');
  (o.diags.length === 0 && o.boxes.length === 32 && allChart
   && bars.length === 8 && grids.length === 6 && lx.length === 8 && ly.length === 6
   && axX.length === 1 && axY.length === 1)
    ? ok('39b 8 柱 → 32 盒（plot 1 / gridY 6 / labelY 6 / axis 2 / bar 8 / labelX 8 / title 1）')
    : bad(`39b 盒结构不对：n=${o.boxes.length} diags=${JSON.stringify(o.diags)}`
        + ` bars=${bars.length} grids=${grids.length} lx=${lx.length} ly=${ly.length}`);

  // 39c R2：`vmax = min{1,2,5}×10^k ≥ max(y)`（max=52 → 100）
  (plot && plot.val === 100)
    ? ok('39c nice 上界：max(y)=52 → vmax=100（plot.val）')
    : bad(`39c vmax 不对：${plot && plot.val}（期望 100）`);

  // 39d R5：柱高 = floor(plotH·val/vmax) 且柱底恒 = plot 底（零基线）
  const base = plot ? plot.y + plot.h : -1;
  const hBad = bars.filter((b) => b.h !== Math.floor(plot.h * b.val / plot.val)
                                  || b.y + b.h !== base);
  const hDetail = bars.map((b) => `${b.val}:${b.h}`).join(' ');
  (hBad.length === 0 && bars.some((b) => b.val === 0 && b.h === 0))
    ? ok(`39d 柱高服从数据且柱底贴轴（${hDetail}；0 值仍产盒）`)
    : bad(`39d 柱高/柱底不对：${hBad.map((b) => b.id + ':' + b.h + '@' + (b.y + b.h)).join(',')}`
        + ` 期望底=${base}`);

  // 39e R3：6 条网格等距（逐点 floor 的量化误差 ±1），首末对齐 plot 底/顶
  const gys = grids.map((b) => b.y).sort((a, b) => a - b);
  const gw = plot ? Math.floor(plot.h / 5) : 0;
  const gGaps = gys.slice(1).map((y, i) => y - gys[i]);
  // 注意方向：`gys` 是升序（y 越小越靠上），所以首项是 plot 顶、末项是 plot 底。
  const gOk = gGaps.every((d) => Math.abs(d - gw) <= 1)
    && gys[0] === plot.y && gys[gys.length - 1] === base;
  (grids.length === 6 && gOk)
    ? ok(`39e 6 条网格等距 ±1（间距 ${gGaps.join('/')} vs plotH/5=${gw}，首末贴底/顶）`)
    : bad(`39e 网格不对：n=${grids.length} gaps=${gGaps.join('/')} want=${gw}`);

  // 39f R6：抽稀步长一致、盒数 = ceil(n/step)、首索引 0，且 槽宽×步长 ≥ 最大标签宽
  const idx = lx.map((b) => parseInt(b.id.split('_').pop(), 10)).sort((a, b) => a - b);
  const step = idx.length > 1 ? idx[1] - idx[0] : 1;
  const even = idx.every((v, i) => i === 0 || v - idx[i - 1] === step);
  const slot = plot ? Math.floor(plot.w / bars.length) : 0;
  const lwMax = Math.max(...lx.map((b) => b.w), 0);
  (idx[0] === 0 && even && lx.length === Math.ceil(8 / step) && slot * step >= lwMax)
    ? ok(`39f 抽稀步长 ${step}：盒数 ${lx.length} = ceil(8/${step})，槽宽×步长 ${slot * step} ≥ 标签宽 ${lwMax}`)
    : bad(`39f 抽稀不对：idx=${idx.join(',')} step=${step} n=${lx.length}`);

  // 39g R6 的不重叠：labelX 的 x 区间两两不相交（盒层证据；像素层由 P113 复核）
  const srt = [...lx].sort((a, b) => a.x - b.x);
  const ov = srt.slice(1).filter((b, i) => srt[i].x + srt[i].w > b.x);
  (ov.length === 0 && lx.length > 0)
    ? ok(`39g ${lx.length} 个标签两两不相交（最大宽 ${lwMax}）`)
    : bad(`39g 标签重叠 ${ov.length} 对：${ov.map((b) => b.id).join(',')}`);

  // 39h E4：五种非法 spec 整份拒（boxes 为空、code == E4）——**不画半张图**
  const badSpecs = {
    '缺 y': 'chart { x: "a,b", }',
    '长度不等': 'chart { x: "a,b,c", y: "1,2", }',
    '非整数': 'chart { x: "a,b", y: "1,x", }',
    'kind 非 Bar': 'chart { kind: Line, x: "a,b", y: "1,2", }',
    '空数据': 'chart { x: "", y: "", }',
  };
  const e4miss = Object.entries(badSpecs).filter(([, s]) => {
    const r = CH(s);
    return !(r.boxes.length === 0 && r.diags.length === 1 && r.diags[0].code === 'E4');
  }).map(([k]) => k);
  (e4miss.length === 0)
    ? ok('39h 五种非法 spec 全部整份拒（boxes=[] + E4）：不画半张图')
    : bad(`39h 这些非法 spec 没被整份拒：${e4miss.join('、')}`);

  // 39i `Chart` 不是 DSL kind：页面里写不出来（E1c），否则图表会悄悄长成第二个组件体系
  const dr = JSON.parse(lumen_render('Column { id: "root" }\nChart { id: "c", parent_id: "root" }'));
  (dr.mounted === 1 && dr.rejected === 1 && dr.diags.some((d) => d.code === 'E1c'))
    ? ok('39i Chart 仍不在 DSL：页面写 Chart 被 E1c 拒（图表不是第二个组件体系）')
    : bad(`39i Chart 进了 DSL？mounted=${dr.mounted} rejected=${dr.rejected}`
        + ` diags=${JSON.stringify(dr.diags)}`);

  // 39j 盒字段 34 个，末两位 role/val（E86 的账本，与 35i 同一个口径）
  const ck = Object.keys(o.boxes[0]);
  (ck.length === BOX_FIELD_COUNT && ck[ck.length - 5] === 'barH' && ck[ck.length - 4] === 'fo' && ck[ck.length - 3] === 'hv' && ck[ck.length - 2] === 'pr' && ck[ck.length - 1] === 'shape')
    ? ok(`39j 图表盒仍有 ${ck.length} 字段（末五位 barH/fo/hv/pr/shape）`)
    : bad(`39j 字段数变了：${ck.length} → ${ck.join(',')}`);

  // 39k 纯加法：12 屏真语料的 role 全空、val 全 0（否则旧宿主的盒表被污染）
  let dirty = [];
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    for (const b of r.boxes) {
      if (b.role !== '' || b.val !== 0) dirty.push(`${c.name}:${b.id}`);
    }
  }
  (dirty.length === 0)
    ? ok('39k 纯加法：12 屏语料 role 全空、val 全 0（旧宿主盒表逐字节不变）')
    : bad(`39k 语料被污染：${dirty.slice(0, 5).join(',')}`);

  // 39l 图表不受 state 影响：`lumen_chart` 没有 state 入参、盒表里也没有 handler 字段
  //     （dispatch 链看不到它——图表不可点这条在契约里是 `dispatchRules` 仍 49）
  const noHandler = o.boxes.every((b) => !Object.prototype.hasOwnProperty.call(b, 'handler'));
  (noHandler && ctr.dispatchRules.length === 53)
    ? ok(`39l 图表不可点：盒里无 handler、dispatchRules 仍 ${ctr.dispatchRules.length} 条`)
    : bad(`39l 图表进了交互链：handler=${!noHandler} rules=${ctr.dispatchRules.length}`);
}


// ===== §40 M2-AN：Markdown 与 Mermaid 两个源文本编译器 =====
//
// 与 P116–P124 的关系和 §39 ↔ P110–P114 完全同型：
//   本段在**盒层**判算术（块结构、折行宽度、层级等分、边的三段算式、E5 整份拒）；
//   P116–P124 在**像素层**判同源（字号真的画大了、圆点真的是圆的、箭头真的朝上）。
// 只判盒层：「编译器对、绘制端错」全绿。只判像素层：「两边一起错」全绿。
//
// 这里的样本是**本段自建**的，不复用 `tools/canvas_kind.py` 的 MD_SAMPLE：
// 两份样本若能漂，那「像素层绿」就只说明它和自己那份样本处得好。
// 两边用不同的源文本，反而多验了一次「同一组规则对另一份输入也成立」。
{
  const RICH_MD = [
    '# 甲',
    '## 乙',
    '正文一段',
    '一'.repeat(30),
    '- 项',
    '1. 项',
    '> 引',
    '```',
    'code',
    '```',
    '---',
  ].join('\n');
  const RICH_MM = [
    'graph TD',
    'A[一] --> B(二)',
    'B --> C{三}',
    'C --> D((四))',
    'C -.-> E[五]',
    'B --> F[六]',
    'F --- D',
  ].join('\n');
  const md = JSON.parse(lumen_markdown(RICH_MD));
  const mm = JSON.parse(lumen_mermaid(RICH_MM));
  const ctr = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8'));

  // 40a 版本与契约同源（每个新导出都必须有这一条：改了形状不升版本，宿主无从知道）
  (typeof lumen_markdown === 'function' && typeof lumen_mermaid === 'function'
    && md.version === ctr.apiVersion && mm.version === ctr.apiVersion
    && ctr.apiVersion === '1.45.0')
    ? ok(`40a 两个新导出在且版本一致：${md.version}（契约 ${ctr.apiVersion}）`)
    : bad(`40a 版本不对：md=${md.version} mm=${mm.version} 契约=${ctr.apiVersion}`);

  // 40b 契约 13 导出，且每个名字在实现上真的是函数（契约说了、实现没有 = 假文档）
  const wantEx = ['lumen_version', 'lumen_render', 'lumen_layout', 'lumen_check', 'lumen_corpus',
    'lumen_hittest', 'lumen_dispatch', 'lumen_input', 'lumen_chart', 'lumen_markdown', 'lumen_mermaid',
    'lumen_semantics', 'lumen_key'];
  (ctr.exports.length === 13 && wantEx.every((n) => ctr.exports.includes(n) && typeof globalThis[n] === 'function'))
    ? ok('40b 契约 13 导出且全部在实现上可调（含 lumen_markdown / lumen_mermaid / lumen_semantics / lumen_key）')
    : bad(`40b 导出表不一致：${ctr.exports.join(',')}`);

  // 40c `Rich` 不是 DSL kind：页面里写不出来（E1c）。
  // 理由与 39i 相同：一旦它能被写进页面，富文本就会长成第二个组件体系，
  // 而它的盒是「按 role 分派」的——DSL 的 fields_of 校验对 role 一无所知。
  const dr = JSON.parse(lumen_render('Column { id: "root" }\nRich { id: "r", parent_id: "root" }'));
  (dr.mounted === 1 && dr.rejected === 1 && dr.diags.some((d) => d.code === 'E1c'))
    ? ok('40c Rich 仍不在 DSL：页面写 Rich 被 E1c 拒')
    : bad(`40c Rich 进了 DSL？mounted=${dr.mounted} rejected=${dr.rejected} diags=${JSON.stringify(dr.diags)}`);

  // 40d 盒仍是 34 字段、末两位 role/val（这是「纯加法」的账本：M2-AN 一个字段都没加）
  const ck = Object.keys(md.boxes[0]);
  (ck.length === BOX_FIELD_COUNT && ck[ck.length - 5] === 'barH' && ck[ck.length - 4] === 'fo' && ck[ck.length - 3] === 'hv' && ck[ck.length - 2] === 'pr' && ck[ck.length - 1] === 'shape'
    && md.boxes.every((b) => b.val === 0 && b.bar === '' && b.barH === 0 && b.fo === false && b.hv === false && b.pr === false && b.shape === ''))
    ? ok(`40d 富文本盒 ${ck.length} 字段（末五位 barH/fo/hv/pr/shape；滚动条在 Rich 上恒空、fo/hv/pr 恒 false、shape 恒空，val 恒 0）`)
    : bad(`40d 字段数变了：${ck.length} → ${ck.join(',')}`);

  // 40e 块结构：11 行源 → 15 盒，role 计数逐项相等。
  // 这一条钉的是「块级 6 类 + 画布」的**完整清单**：少了 md_ord 或多了 md_p 都会红。
  const cnt = {};
  md.boxes.forEach((b) => { cnt[b.role] = (cnt[b.role] || 0) + 1; });
  const want = { md_page: 1, md_h: 2, md_p: 6, md_bullet: 1, md_ord: 1, md_quote_bar: 1,
    md_code_block: 1, md_code_line: 1, md_hr: 1 };
  const cntOk = md.boxes.length === 15 && Object.keys(want).every((k) => cnt[k] === want[k]);
  cntOk
    ? ok(`40e markdown 块结构：15 盒，role 计数 ${JSON.stringify(cnt)}`)
    : bad(`40e 块结构不对：n=${md.boxes.length} cnt=${JSON.stringify(cnt)}`);

  // 40f 折行：声明宽 = 字数×字号，装不下就换行（30 字长段 → 23 字 + 7 字两行）。
  // 这条判的是 R3 的算术，不是「看着像两行」：首行 23 字（322 ≤ 328）、次行 7 字（98）、行距 22。
  const long1 = md.boxes.find((b) => b.role === 'md_p' && b.label.length === 23);
  const long2 = md.boxes.find((b) => b.role === 'md_p' && b.label.length === 7);
  const wAcc = md.boxes.filter((b) => ['md_p', 'md_strong', 'md_code', 'md_link'].indexOf(b.role) >= 0)
    .every((b) => b.w === b.label.length * b.size && b.w <= 328);
  (long1 && long2 && long1.w === 322 && long2.w === 98 && long2.y === long1.y + 22 && wAcc)
    ? ok(`40f 折行：30 字 → ${long1.label.length} 字(${long1.w}) + ${long2.label.length} 字(${long2.w})，行距 ${long2.y - long1.y}`)
    : bad(`40f 折行不对：long1=${long1 && long1.w}@${long1 && long1.y} long2=${long2 && long2.w}@${long2 && long2.y} wAcc=${wAcc}`);

  // 40g 标题：六级字号表 + 盒高 = size+10 + 字重 600 + 内容宽 328。
  // 为什么盒高必须绑 size：所有盒都写死 34 也能「看起来是标题」，但那是把字号信息丢在盒外。
  const hs = md.boxes.filter((b) => b.role === 'md_h');
  (hs.length === 2 && hs[0].size === 24 && hs[1].size === 20
    && hs.every((b) => b.h === b.size + 10 && b.wt === 600 && b.x === 16 && b.w === 328))
    ? ok(`40g 标题：${hs.map((b) => b.size + '/' + b.h).join(',')}（盒高 = 字号+10，wt 600）`)
    : bad(`40g 标题不对：${hs.map((b) => b.size + '/' + b.h + '/w' + b.wt).join(',')}`);

  // 40h 层次：4 层、层距恒 70（节点高 34 + 层间隙 36）、同层两个节点等分内容宽（164 = 328/2）。
  // 「同层两个」是必须的：一层一个节点时「等分」永远不可达（M2-AM 的教训）。
  const nodes = mm.boxes.filter((b) => (b.role || '').indexOf('mm_node_') === 0 && b.role !== 'mm_node_label');
  const ySet = Array.from(new Set(nodes.map((b) => b.y))).sort((a, b) => a - b);
  const l2 = nodes.filter((b) => b.y === ySet[2]).map((b) => b.x).sort((a, b) => a - b);
  const layerOk = ySet.length === 4 && ySet.every((y, i) => i === 0 || y - ySet[i - 1] === 70)
    && nodes.every((b) => b.h === 34)
    && l2.length === 2 && l2[1] - l2[0] === 164;
  layerOk
    ? ok(`40h 层次：4 层 y ${ySet.join('/')}、层距 70、同层两节点相差 ${l2[1] - l2[0]}（= 328/2）`)
    : bad(`40h 层次不对：ys=${ySet.join(',')} l2=${l2.join(',')} h=${nodes.map((b) => b.h).join(',')}`);

  // 40i 边：三段结构与端点算式。每条箭头 = (源底 → 横段) + (横段 → 箭头顶) + (箭头底 = 目标顶)。
  // 这一条是**盒层的算式**（P122 判的是像素上的端点贴合，两层缺一不可）：
  // 算式对而画错 → P122 红；算式错而照着画 → 这条红。
  const vs = mm.boxes.filter((b) => b.role === 'mm_edge_v');
  const ars = mm.boxes.filter((b) => b.role === 'mm_arrow');
  const badA = ars.filter((a) => {
    const ty = a.y + a.h;
    return !nodes.some((n) => n.y === ty) || !vs.some((v) => v.y + v.h === a.y);
  });
  const noArrow = vs.filter((v) => nodes.some((n) => n.y === v.y + v.h));
  (ars.length === 5 && badA.length === 0 && noArrow.length === 1)
    ? ok(`40i 边三段：箭头 ${ars.length} 条全部「竖段底=箭头顶、箭头底=目标顶」；无箭头边 ${noArrow.length} 条画到顶`)
    : bad(`40i 边不对：箭头 ${ars.length} 坏 ${badA.length} 无箭头边 ${noArrow.length}`);

  // 40j E5 六种非法整份拒（boxes=[] + 一条 E5）。
  // 「整份拒」而不是「能画几块画几块」：半份文档的标题比例、缩进、竖条位置全都仍然成立，
  // 判据会全绿——少了几段的文档在判据眼里是完美的（与 E4 同一个理由）。
  const e5 = [
    ['md 空源', () => lumen_markdown('')],
    ['mm 空源', () => lumen_mermaid('')],
    ['mm 首行非 graph', () => lumen_mermaid('flowchart TD\nA --> B')],
    ['mm graph LR', () => lumen_mermaid('graph LR\nA --> B')],
    ['mm 端点空', () => lumen_mermaid('graph TD\nA[一] -->')],
    ['mm 零节点', () => lumen_mermaid('graph TD')],
  ];
  const e5miss = [];
  for (const [name, f] of e5) {
    const r = JSON.parse(f());
    if (!(r.boxes.length === 0 && r.diags.some((d) => d.code === 'E5'))) e5miss.push(name);
  }
  (e5miss.length === 0)
    ? ok('40j 六种非法源全部整份拒（boxes=[] + E5）：不画半份文档')
    : bad(`40j 这些非法源没被整份拒：${e5miss.join('、')}`);

  // 40k 两族 role 前缀与 kind 一致：md 屏全 `md_*`、mm 屏全 `mm_*`、kind 全 `Rich`。
  // 这一条钉「一个 kind 两个前缀」这个契约形状——若哪天有人给 markdown 分了 `MD` kind，
  // `canvas_kind.py` 的 KINDS 就会多一项而采集脚本不会报错（它会安静地少采一屏）。
  const preOk = md.boxes.every((b) => b.kind === 'Rich' && b.role.indexOf('md_') === 0)
    && mm.boxes.every((b) => b.kind === 'Rich' && b.role.indexOf('mm_') === 0);
  preOk
    ? ok('40k role 两族互斥（md_* / mm_*）、kind 全 Rich')
    : bad(`40k role 前缀或 kind 不对：md=${md.boxes.map((b) => b.kind + ':' + b.role).slice(0, 3).join(',')}`);
}

// ===== §41 M2-AP：滚动偏移（关台账 #9）=====
//
// #9 的原判是「需要盒表带 scroll 字段」。实测不需要：`apply_scroll` 已把偏移写进
// `y`（子盒位移）、`vis`（滚出即 false）、`clip`（指向滚动祖先）三个**既有**字段。
// 本段把「注入状态 → 盒表」这条链在调用面上钉住；像素层同源由 P125a–c 承担。
// 两层缺一不可：只判盒层 → 「偏移算对了、画的时候没用」全绿；
// 只判像素 → 「偏移算错、画的时候正好补上」全绿。
//
// 入口用的是 `lumen_dispatch(x=y=-9)`：-9 落在任何盒之外，动作不触发（handled=false），
// 只走「状态 → clamp → apply_scroll」。这条路径不需要新导出（D1）。
{
  const FEED = JSON.parse(lumen_corpus()).find((s) => s.name === '10_feed');
  const kidsOf = (r) => r.boxes.filter((b) => b.parent === 'feed');
  const at = (r, id) => r.boxes.find((b) => b.id === id);
  let d41 = null;
  try { d41 = { FEED }; } catch (e) { d41 = null; }
  const miss41 = [];
  if (!FEED) {
    bad('41 语料里找不到 10_feed（滚动判据的唯一真样本）');
  } else {
    const src = FEED.source;
    const D = (st) => JSON.parse(lumen_dispatch(src, st, -9, -9));
    const off = D('');
    const on = D('scroll=feed:68');
    const clamp = D('scroll=feed:999');
    const zero = D('scroll=feed:0');

    // 41a 位移：Δ 精确 68（f1 12→-56、f3 108→40），容器自己不动
    (at(off, 'f1').y === 12 && at(on, 'f1').y === -56
      && at(off, 'f3').y === 108 && at(on, 'f3').y === 40
      && at(off, 'feed').y === 12 && at(on, 'feed').y === 12)
      ? ok(`41a 偏移落到子盒：f1 12→${at(on, 'f1').y}、f3 108→${at(on, 'f3').y}（Δ=68）；容器 y 不动`)
      : bad(`41a 位移不对：f1 ${at(off, 'f1').y}→${at(on, 'f1').y} f3 ${at(off, 'f3').y}→${at(on, 'f3').y} 容器 ${at(on, 'feed').y}`);

    // 41b 钳位上界：999 → state 回显 68，且盒表与 68 逐盒相同
    // （内容 6×48=288 − 视口 220 = 68；只判 68 的话钳位分支永远不可达）
    const sameClamp = JSON.stringify(clamp.boxes) === JSON.stringify(on.boxes);
    (clamp.state === 'scroll=feed:68' && sameClamp)
      ? ok('41b 钳位上界 68：scroll=feed:999 回显 68 且盒表逐盒相同（288 − 220 = 68）')
      : bad(`41b 钳位不对：state=${JSON.stringify(clamp.state)} boxesSame=${sameClamp}`);

    // 41c 可见性按「与视口有正面积交集」翻转
    (at(off, 'f1').vis === true && at(on, 'f1').vis === false
      && at(off, 'f6').vis === false && at(on, 'f6').vis === true)
      ? ok('41c 可见性翻转：f1 true→false、f6 false→true（f6 落到 184..232，与视口相交 48）')
      : bad(`41c 可见性不对：f1 ${at(off, 'f1').vis}→${at(on, 'f1').vis} f6 ${at(off, 'f6').vis}→${at(on, 'f6').vis}`);

    // 41d clip 指最内层滚动祖先（含偏移 0）
    const allClip = kidsOf(on).every((b) => b.clip === 'feed')
      && kidsOf(off).every((b) => b.clip === 'feed')
      && at(on, 'feed').clip === '';
    allClip
      ? ok('41d 6 个子盒 clip 全为 feed（偏移 0 时同样成立）；容器自身 clip 为空')
      : bad(`41d clip 不对：${kidsOf(on).map((b) => b.id + '=' + JSON.stringify(b.clip)).join(',')}`);

    // 41e 回顶（offset 0）与空偏移逐盒相同
    (JSON.stringify(zero.boxes) === JSON.stringify(off.boxes))
      ? ok('41e 回顶（scroll=feed:0）与空状态逐盒相同：0 不是隐式偏移')
      : bad('41e scroll=feed:0 与空状态不等价');

    if (miss41.length) bad(`41 补判失败：${miss41.join('、')}`);
  }
}

// ===== §42 M2-AQ：嵌套滚动的多层裁剪（关 E115 LIM-1）=====
//
// 起点：§41 判的是「一层滚动，偏移能不能被观测到」。嵌套之后盒层（本段）与绘制层
// （P126/P127）会**分别错**：盒表逐层求交、clip 只记最内层，而绘制后端若只裁最近一层，
// 画面就会溢出到外层视口之上（实测 band(0..12)=0.0175）。
// 所以 §41 的五条在这里**不够**——它们对 nested 样本全绿，画面仍然错。
// 本段把「逐层」这件事在调用面上钉死；像素面由 P126a–c（canvas）与 P127（Pillow）各判一次。
//
// 样本内联（不进语料）：第 13 屏会让 284 项 api 与 131 项 paint 基线全漂。
// 屏形：outer h=220（内容 = inner 80 + o1..o6 6×48 = 368，max 148），inner h=80（3×48=144，max 64）。
{
  const NEST = [
    'Column { id: "root", spacing: 0, padding: 12 }',
    'ScrollView { id: "outer", parent_id: "root", height: 220, padding: 0, direction: Vertical, scrollbar: Auto }',
    'ScrollView { id: "inner", parent_id: "outer", height: 80, padding: 0, direction: Vertical, scrollbar: Auto }',
    'ListTile { id: "t1", parent_id: "inner", title: "内层 1", trailing: ">" }',
    'ListTile { id: "t2", parent_id: "inner", title: "内层 2", trailing: ">" }',
    'ListTile { id: "t3", parent_id: "inner", title: "内层 3", trailing: ">" }',
    'ListTile { id: "o1", parent_id: "outer", title: "外层 1", trailing: ">" }',
    'ListTile { id: "o2", parent_id: "outer", title: "外层 2", trailing: ">" }',
    'ListTile { id: "o3", parent_id: "outer", title: "外层 3", trailing: ">" }',
    'ListTile { id: "o4", parent_id: "outer", title: "外层 4", trailing: ">" }',
    'ListTile { id: "o5", parent_id: "outer", title: "外层 5", trailing: ">" }',
    'ListTile { id: "o6", parent_id: "outer", title: "外层 6", trailing: ">" }',
  ].join('\n');
  const src = NEST;
  const D = (st) => JSON.parse(lumen_dispatch(src, st, -9, -9));
  const at = (r, id) => r.boxes.find((b) => b.id === id);
  const off = D('');
  const outerOnly = D('scroll=outer:60');
  const innerOnly = D('scroll=inner:48');
  const both = D('scroll=outer:60,inner:48');
  const zero = D('scroll=outer:0,inner:0');
  const cOuter = D('scroll=outer:999');
  const cInner = D('scroll=inner:999');
  const cBoth = D('scroll=outer:999,inner:999');

  // 42a 复合偏移相加：内层盒吃所有滚动祖先偏移之和，容器自己不动
  (at(off, 't3').y === 108 && at(outerOnly, 't3').y === 48
    && at(innerOnly, 't3').y === 60 && at(both, 't3').y === 0
    && at(both, 'outer').y === 12 && at(both, 'inner').y === -48
    && at(off, 'inner').y === 12 && at(both, 'o1').y === 32)
    ? ok(`42a 复合偏移相加：t3 108 → outer48 / inner60 / both${at(both, 't3').y}（−108 精确相加）；容器 outer 恒 12、inner 只被外层带`)
    : bad(`42a 复合偏移不对：t3 ${at(off, 't3').y}/${at(outerOnly, 't3').y}/${at(innerOnly, 't3').y}/${at(both, 't3').y} outer ${at(both, 'outer').y} inner ${at(both, 'inner').y} o1 ${at(both, 'o1').y}`);

  // 42b 钳位各算各的：每层 max 只看本层（999 分别钳到 148 / 64），两层同时超限各钳各的
  const stOk = cOuter.state === 'scroll=outer:148' && cInner.state === 'scroll=inner:64';
  const bothClamp = cBoth.state.indexOf('148') >= 0 && cBoth.state.indexOf('64') >= 0
    && at(cBoth, 't1').y === -200;
  (stOk && bothClamp)
    ? ok(`42b 钳位独立：outer:999 → ${cOuter.state}、inner:999 → ${cInner.state}；两层同超限 → ${cBoth.state}（t1 = 12−148−64 = ${at(cBoth, 't1').y}）`)
    : bad(`42b 钳位不对：${cOuter.state} / ${cInner.state} / ${cBoth.state} t1=${at(cBoth, 't1').y}`);

  // 42c 逐层 vis：外层视口与内层视口**都是**条件（合取）
  (at(both, 't1').vis === false && at(both, 't2').vis === false && at(both, 't3').vis === true
    && at(both, 'o1').vis === true && at(off, 't1').vis === true && at(off, 't3').vis === false
    && at(outerOnly, 't1').vis === false && at(outerOnly, 't2').vis === true)
    ? ok('42c 逐层 vis：both 时 t2（−48..0）在内层视口内但整体落在外层视口之上 → false；t3 true、o1 true；off 时 t3 false')
    : bad(`42c vis 不对：both t1=${at(both, 't1').vis} t2=${at(both, 't2').vis} t3=${at(both, 't3').vis} off t1=${at(off, 't1').vis} t3=${at(off, 't3').vis} outerOnly t1=${at(outerOnly, 't1').vis} t2=${at(outerOnly, 't2').vis}`);

  // 42d clip 仍记最近滚动祖先（单值），外层靠 parent 链推
  (['t1', 't2', 't3'].every((id) => at(both, id).clip === 'inner')
    && ['o1', 'o2', 'o3', 'o4', 'o5', 'o6'].every((id) => at(both, id).clip === 'outer')
    && at(both, 'inner').clip === 'outer' && at(both, 'outer').clip === '')
    ? ok('42d clip 仍为单值最内层：inner 的子盒→inner、outer 的子盒→outer、inner 自身→outer、outer→空（外层由 parent 链推，不加第二字段）')
    : bad(`42d clip 不对：t3=${JSON.stringify(at(both, 't3').clip)} o1=${JSON.stringify(at(both, 'o1').clip)} inner=${JSON.stringify(at(both, 'inner').clip)} outer=${JSON.stringify(at(both, 'outer').clip)}`);

  // 42e 回顶等价（两层都给 0）与空状态逐盒相同
  (JSON.stringify(zero.boxes) === JSON.stringify(off.boxes) && zero.state === '')
    ? ok('42e 回顶（scroll=outer:0,inner:0）与空状态逐盒相同，state 回显空')
    : bad(`42e 双层 0 与空状态不等价：state=${JSON.stringify(zero.state)} same=${JSON.stringify(zero.boxes) === JSON.stringify(off.boxes)}`);
}

// 第 43 段 M2-AR：`ScrollView.scrollbar` 的落地（盒字段 34 → 37：`bar` / `barY` / `barH`）。
//
// 起点实测（`.csiv/_probe_bar.mjs`，规格卡 §1 实测二）：`Auto`/`Hidden`/`Thin`/`Rounded`/不写
// 五种声明在 1.34.0 里的盒表**逐字节相同**——`scrollbar:` 是一条从来没人搬的死声明
// （闸门 `KEnum scrollbar4` 一直放行，schema 有它，渲染链一环没读）。
// 本段把「样式由布局核定、几何由 apply_scroll 定」钉在调用面上；
// 像素面由 P128a–c（canvas）与 P129（Pillow）各判一次（E116）。
//
// 公式的唯一真源是 `scroll.mbt` 的 `bar_geometry`：
//   barH = clamp(half_up(h*h, h+max), 24, h)    barY = half_up(off*(h-barH), max)
// 判据**自己算一遍**再比——不算就只能抄实现，抄实现等于没判（E55）。
{
  const BAR = [
    'Column { id: "root", spacing: 0, padding: 12 }',
    'ScrollView { id: "bar", parent_id: "root", height: 120, padding: 0, direction: Vertical, scrollbar: Auto }',
  ].concat(Array.from({ length: 12 }, (_, i) =>
    `Text { id: "b${i + 1}", parent_id: "bar", text: "行 ${i + 1}", size: 14 }`)).join('\n');
  // 不超的对照：只有 1 行（行高 19 → 内容 19 < 视口 120）
  const SHORT = [
    'Column { id: "root", spacing: 0, padding: 12 }',
    'ScrollView { id: "bar", parent_id: "root", height: 120, padding: 0, direction: Vertical, scrollbar: Auto }',
    'Text { id: "s1", parent_id: "bar", text: "一行", size: 14 }',
  ].join('\n');
  const HID = BAR.replace('scrollbar: Auto', 'scrollbar: Hidden');
  const THIN = BAR.replace('scrollbar: Auto', 'scrollbar: Thin');
  const RND = BAR.replace('scrollbar: Auto', 'scrollbar: Rounded');
  const NOSB = BAR.replace(', scrollbar: Auto', '');
  // state 缺省给空串：`lumen_dispatch` 的 parse_state 不认 `undefined`（会崩在 split 上）
  const D = (src, st) => JSON.parse(lumen_dispatch(src, st || '', -9, -9));
  const at = (r, id) => r.boxes.find((b) => b.id === id);
  // 判据侧的 half-up：§ 全部用整数算术，不用 Math.round（E79：它在 .5 处与 Python 的银行家舍入分叉）
  const halfUp = (a, b) => (b <= 0 ? 0 : Math.floor((a + Math.floor(b / 2)) / b));
  const expect = (vh, max, off) => {
    const content = vh + max;
    let th = halfUp(vh * vh, content);
    if (th < 24) th = 24;
    if (th > vh) th = vh;
    const span = vh - th;
    return { barH: th, barY: span <= 0 ? 0 : halfUp(off * span, max) };
  };

  // 真语料 10_feed：视口 h=220、内容 6×48=288、max=68 → barH=168、off=0 → barY=0、off=68 → 52
  const feedSrc = JSON.parse(lumen_corpus()).find((s) => s.name === '10_feed').source;
  const f0 = at(D(feedSrc), 'feed');
  const f68 = at(D(feedSrc, 'scroll=feed:68'), 'feed');
  const f999 = at(D(feedSrc, 'scroll=feed:999'), 'feed');
  const expFeed0 = expect(220, 68, 0);
  const expFeed68 = expect(220, 68, 68);

  // 43a 缺省 = Auto（浏览器语义）；内容超出 → 有样式、barY=0、barH 按比例
  (f0.bar === 'auto' && f0.barY === expFeed0.barY && f0.barH === expFeed0.barH && f0.barH === 168)
    ? ok(`43a 缺省即 auto：10_feed 的 feed bar="${f0.bar}" barY=${f0.barY} barH=${f0.barH}（h 220 / max 68 → 168）`)
    : bad(`43a 缺省不对：bar="${f0.bar}" barY=${f0.barY}/${expFeed0.barY} barH=${f0.barH}/${expFeed0.barH}`);

  // 43b 偏移把条推下去：68 → barY = 68*(220−168)/68 = 52；barH 不变
  (f68.barY === expFeed68.barY && f68.barY === 52 && f68.barH === f0.barH)
    ? ok(`43b 偏移推条：scroll=feed:68 → barY=${f68.barY}（68×(220−168)/68）、barH 恒 ${f68.barH}`)
    : bad(`43b 偏移不对：barY=${f68.barY}/${expFeed68.barY} barH=${f68.barH}/${f0.barH}`);

  // 43c 钳位对条同样生效：999 → 与 68 逐值相同（不只管盒子）
  (f999.barY === f68.barY && f999.barH === f68.barH && D(feedSrc, 'scroll=feed:999').state === 'scroll=feed:68')
    ? ok(`43c 钳位对条生效：999 → ${D(feedSrc, 'scroll=feed:999').state}，barY/barH 与 68 逐值相同`)
    : bad(`43c 钳位不对：999 barY=${f999.barY} vs 68 ${f68.barY}`);

  // 43d 内容不超 → 不画（三个字段同时归零）；这是「没有可滚的东西却画条」的反例
  const sh = at(D(SHORT), 'bar');
  (sh.bar === '' && sh.barY === 0 && sh.barH === 0)
    ? ok(`43d 内容不超即不画：1 行 Text（视口 120）→ bar="" barY=0 barH=0`)
    : bad(`43d 不超仍画：bar="${sh.bar}" barY=${sh.barY} barH=${sh.barH}`);

  // 43e Hidden 只是「不画」：样式归零，几何同归零（不是「画了但透明」）
  const hd = at(D(HID), 'bar');
  (hd.bar === '' && hd.barY === 0 && hd.barH === 0)
    ? ok('43e Hidden 即不画：内容超出（12 行）但 bar="" barY=0 barH=0')
    : bad(`43e Hidden 未生效：bar="${hd.bar}" barY=${hd.barY} barH=${hd.barH}`);

  // 43f 三态样式：Thin/Rounded 只换样式、几何与 Auto 逐值相同；不写 = Auto
  const th = at(D(THIN), 'bar'), rd = at(D(RND), 'bar'), ns = at(D(NOSB), 'bar');
  const base = at(D(BAR), 'bar');
  (th.bar === 'thin' && rd.bar === 'rounded' && ns.bar === 'auto'
    && th.barY === base.barY && th.barH === base.barH
    && rd.barY === base.barY && rd.barH === base.barH)
    ? ok(`43f 样式三态只换样式：thin/rounded/auto 的 barY/barH 逐值相同（${base.barY}/${base.barH}）；不写 = auto`)
    : bad(`43f 样式不对：thin=${th.bar}/${th.barH} rounded=${rd.bar}/${rd.barH} unset=${ns.bar}`);

  // 43g 单调 + 落在区间内：三档偏移的 barY 非降、且 ∈ [0, h−barH]
  const offs = [0, 27, 54, 999];
  const ys = offs.map((o) => at(D(BAR, `scroll=bar:${o}`), 'bar'));
  const mono = ys.every((b, i) => i === 0 || b.barY >= ys[i - 1].barY);
  const inbox = ys.every((b) => b.barY >= 0 && b.barY + b.barH <= 120);
  const exact = ys.every((b, i) => b.barY === expect(120, 108, Math.min(offs[i], 108)).barY);
  (mono && inbox && exact)
    ? ok(`43g 单调且落在视口内：off ${offs.join('/')} → barY ${ys.map((b) => b.barY).join('/')}（公式逐值相符、barY+barH ≤ 120）`)
    : bad(`43g 单调/区间不对：${ys.map((b) => b.barY).join('/')} mono=${mono} inbox=${inbox} exact=${exact}`);

  // 43h 非 ScrollView 恒默认（纯加法：34 → 37 不改任何旧盒）
  const badBoxes = D(feedSrc).boxes.filter((b) => b.kind !== 'ScrollView'
    && (b.bar !== '' || b.barY !== 0 || b.barH !== 0));
  badBoxes.length === 0
    ? ok('43h 非 ScrollView 恒默认：10_feed 其余 9 盒的 bar="" barY=0 barH=0')
    : bad(`43h 有 ${badBoxes.length} 个非 ScrollView 盒带了滚动条：${JSON.stringify(badBoxes.slice(0, 2))}`);
}

// ===== 44) M2-BC：lumen_semantics 语义树投影（借 CUI 的 SemanticsNode）=====
//
// 语义树是盒表的有损投影，不是第二套几何/状态/动作表。本段钉四类：
//   a. 新导出/形状与契约同源（12 导出，14 字段，8 条 semanticsRules）；
//   b–d. 有损投影（结构容器/Divider 缺席）、parent 折到最近入树祖先、role/label/value 口径；
//   e. secure 明文不进语义树（state 里是明文、语义树只有掩码点）；
//   f. actions 与状态位同 dispatch 的 !en || ld 门控；g. 几何/状态位逐值等于同一 state 的 dispatch 盒；
//   h–j. vis/隐藏过滤与 12 屏语料全覆盖（反向：每个 vis 且有固有 role 的盒不许漏）；
//   k–l. 坏源/空源不崩、不新增盒字段/规则/错误码。
{
  const S = (src, st) => JSON.parse(lumen_semantics(src, st || ''));
  const ctr = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8'));
  const SEM_KEYS = ['id', 'role', 'parent', 'label', 'value', 'x', 'y', 'w', 'h',
    'disabled', 'checked', 'selected', 'busy', 'focused', 'actions'];
  const ROLE_KINDS = new Set(['Text', 'Button', 'Close', 'Checkbox', 'Switch', 'Slider', 'TextField',
    'Tabs', 'ListTile', 'Dialog', 'Card', 'Image', 'Avatar', 'Icon', 'Badge', 'ProgressBar', 'Toast']);
  const SEM_SRC = [
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Text { id: "title", parent_id: "root", text: "设置", size: 18, weight: 600 }',
    'Tabs { id: "tabs", parent_id: "root" }',
    'Button { id: "tab_a", parent_id: "tabs", label: "全部", variant: Ghost }',
    'Button { id: "tab_b", parent_id: "tabs", label: "已付", variant: Ghost, on_tap: "hide:title" }',
    'Card { id: "card", parent_id: "root", title: "账户", padding: 8 }',
    'Checkbox { id: "cb", parent_id: "card", label: "同意", checked: true }',
    'Switch { id: "sw", parent_id: "card", label: "通知", on: true }',
    'Slider { id: "sl", parent_id: "card", min: 0, max: 100, value: 30 }',
    'ProgressBar { id: "pb", parent_id: "card", value: 1, total: 3 }',
    'TextField { id: "tf", parent_id: "card", placeholder: "邮箱", max_chars: 32 }',
    'TextField { id: "pw", parent_id: "card", value: "hunter2", placeholder: "密码", secure: true, max_chars: 16 }',
    'ListTile { id: "li", parent_id: "card", title: "个人资料", subtitle: "已登录", trailing: ">", on_tap: "hide:title" }',
    'Image { id: "img", parent_id: "root", src: "asset://a.png", width: Px(40), height: Px(40) }',
    'Icon { id: "ic", parent_id: "root", name: "star" }',
    'Badge { id: "bd", parent_id: "root", text: "新" }',
    'Divider { id: "dv", parent_id: "root" }',
    'Button { id: "off", parent_id: "root", label: "禁用", enabled: false, on_tap: "hide:title" }',
    'Button { id: "busy", parent_id: "root", label: "提交", loading: true, on_tap: "hide:title" }',
    'Dialog { id: "dlg", parent_id: "root", title: "确认？", closable: true, on_close: "hide:dlg" }',
    'Dialog { id: "dlg2", parent_id: "root", title: "只读", closable: true }',
  ].join('\n');
  const r0 = JSON.parse(lumen_render(SEM_SRC));
  const s0 = S(SEM_SRC, r0.state);
  const byId = (sem, id) => sem.nodes.find((n) => n.id === id);
  const has = (sem, id) => sem.nodes.some((n) => n.id === id);

  // 44a 版本/形状：14 字段键序固定、12 导出、8 条 semanticsRules
  const keyOk = s0.nodes.length > 0 && s0.nodes.every((n) => {
    const k = Object.keys(n);
    return k.length === SEM_KEYS.length && k.every((e, i) => e === SEM_KEYS[i]);
  });
  (typeof lumen_semantics === 'function' && s0.version === ctr.apiVersion && ctr.apiVersion === '1.45.0'
   && ctr.exports.length === 13 && ctr.semanticsShape && (ctr.semanticsRules || []).length === 8 && keyOk)
    ? ok(`44a lumen_semantics 版本/形状：${s0.version}，${SEM_KEYS.length} 字段键序固定，13 导出，8 条 semanticsRules`)
    : bad(`44a 语义树形状不对：version=${s0.version} keys=${keyOk} exports=${ctr.exports.length} rules=${(ctr.semanticsRules || []).length}`);

  // 44b 有损投影 + role 表：结构容器与 Divider 缺席；tab/card/checkbox 等逐项
  const wantRoles = { title: 'text', img: 'img', ic: 'img', bd: 'status', card: 'group',
    cb: 'checkbox', sw: 'switch', sl: 'slider', pb: 'progressbar', tabs: 'tablist',
    tab_a: 'tab', tab_b: 'tab', tf: 'textbox', pw: 'textbox', li: 'listitem',
    dlg: 'dialog', dlg2: 'dialog', off: 'button', busy: 'button' };
  const wrongRole = Object.entries(wantRoles).filter(([id, r]) => (byId(s0, id) || {}).role !== r);
  const omittedOk = !has(s0, 'root') && !has(s0, 'dv');
  (omittedOk && wrongRole.length === 0 && s0.nodes.length === Object.keys(wantRoles).length + 2
   && has(s0, 'dlg__close') && has(s0, 'dlg2__close'))
    ? ok(`44b 有损投影与 role 表：${s0.nodes.length} 节点（root/Divider 缺席，19 role + 2 合成叉）`)
    : bad(`44b role/投影不对：n=${s0.nodes.length} wrong=${wrongRole.map((x) => x[0]).join(',')} omittedOk=${omittedOk}`);

  // 44c parent 折到最近入树祖先：不指向被省略的中间容器，也不许悬空
  const pWant = [['tab_a', 'tabs'], ['tab_b', 'tabs'], ['title', ''], ['cb', 'card'],
    ['pw', 'card'], ['li', 'card'], ['dlg__close', 'dlg'], ['dlg2__close', 'dlg2'], ['img', '']];
  const pWrong = pWant.filter(([id, p]) => (byId(s0, id) || {}).parent !== p);
  const semIds0 = new Set(s0.nodes.map((n) => n.id));
  const dangling = s0.nodes.filter((n) => n.parent !== '' && !semIds0.has(n.parent));
  (pWrong.length === 0 && dangling.length === 0)
    ? ok('44c parent 折到最近入树祖先：tab_a→tabs、cb→card、dlg__close→dlg，无悬空 parent')
    : bad(`44c parent 不对：wrong=${pWrong.map((x) => x[0]).join(',')} dangling=${dangling.map((n) => n.id).join(',')}`);

  // 44d label/value 口径（含 secure 已在盒侧掩码、千分比原样、副标题/src）
  const vWant = { title: ['设置', ''], tf: ['邮箱', ''], pw: ['', '•••••••'], pb: ['', '333'],
    sl: ['', '300'], li: ['个人资料', '已登录'], img: ['', 'asset://a.png'], ic: ['star', ''] };
  const vWrong = Object.entries(vWant).filter(([id, [l, v]]) => {
    const n = byId(s0, id) || {};
    return n.label !== l || n.value !== v;
  });
  (vWrong.length === 0)
    ? ok('44d label/value：TextField 两槽、secure 掩码、pb=333/sl=300、li 副标题、img=src、icon=name')
    : bad(`44d label/value 不对：${vWrong.map((x) => x[0]).join(',')}`);

  // 44e secure 明文不进语义树（state 驱动：明文在 state 里，语义树只有掩码点）
  const SEC = [
    'Column { id: "root", padding: 12 }',
    'TextField { id: "pw", parent_id: "root", placeholder: "密码", secure: true, max_chars: 32 }',
  ].join('\n');
  const rSec0 = JSON.parse(lumen_render(SEC));
  const inSec = JSON.parse(lumen_input(SEC, rSec0.state, 'pw', 'topsecret9'));
  const semSec = JSON.parse(lumen_semantics(SEC, inSec.state));
  const pwNode = semSec.nodes.find((n) => n.id === 'pw');
  (JSON.stringify(semSec).indexOf('topsecret9') < 0 && inSec.state.indexOf('topsecret9') >= 0
   && pwNode && pwNode.value === '••••••••••' && pwNode.label === '')
    ? ok('44e secure：state 明文 topsecret9 → 语义树 value=••••••••••（10 点），整串不含明文')
    : bad(`44e secure 泄露或值不对：${JSON.stringify(pwNode)}`);

  // 44f actions 与状态位：顺序固定、只列真能执行的（!en || ld 门控）
  const acts = (id) => ((byId(s0, id) || {}).actions || null);
  const aWant = [['tab_a', 'select'], ['tab_b', 'select,tap'], ['cb', 'toggle'], ['sw', 'toggle'],
    ['li', 'tap'], ['tf', 'input'], ['pw', 'input'], ['sl', ''], ['off', ''], ['busy', ''], ['dlg', ''],
    ['dlg__close', 'tap'], ['dlg2__close', ''], ['title', ''], ['card', '']];
  const aWrong = aWant.filter(([id, w]) => (acts(id) || []).join(',') !== w);
  const offN = byId(s0, 'off'), busyN = byId(s0, 'busy');
  const cbN = byId(s0, 'cb'), swN = byId(s0, 'sw'), tabAN = byId(s0, 'tab_a');
  const flagOk = offN && offN.disabled === true && offN.busy === false
    && busyN && busyN.busy === true && busyN.disabled === false
    && cbN && cbN.checked === true && swN && swN.checked === true
    && tabAN && tabAN.selected === true;
  (aWrong.length === 0 && flagOk)
    ? ok('44f actions/状态位：tab_a=select、tab_b=select+tap、cb=toggle、tf=input、off/busy 空；disabled/busy/checked/selected 同步')
    : bad(`44f actions 不对：wrong=${aWrong.map((x) => x[0]).join(',')} flagOk=${flagOk}`);

  // 44g 几何/状态位逐值等于同一 state 下 dispatch 的盒（没有第二套几何）；反向不漏 vis 盒
  const states = [r0.state, 'disabled=off;checked=cb;value=pw:abc', 'hidden=card;selected=tab_b', 'scroll=#'];
  let mism = [];
  let totalNodes = 0;
  for (const st of states) {
    const d = JSON.parse(lumen_dispatch(SEM_SRC, st, -9, -9));
    const sem = S(SEM_SRC, st);
    totalNodes += sem.nodes.length;
    const bmap = new Map(d.boxes.map((b) => [b.id, b]));
    const semIds = new Set(sem.nodes.map((n) => n.id));
    for (const n of sem.nodes) {
      const b = bmap.get(n.id);
      if (!b) { mism.push(`${st}:${n.id}:无盒`); continue; }
      if (!b.vis) mism.push(`${st}:${n.id}:不可见`);
      if (n.x !== b.x || n.y !== b.y || n.w !== b.w || n.h !== b.h
          || n.disabled !== !b.en || n.checked !== b.on || n.selected !== b.sel || n.busy !== b.ld) {
        mism.push(`${st}:${n.id}:字段`);
      }
    }
    for (const b of d.boxes) {
      if (b.vis && ROLE_KINDS.has(b.kind) && !semIds.has(b.id)) mism.push(`${st}:漏:${b.id}`);
    }
  }
  (mism.length === 0 && totalNodes > 0)
    ? ok(`44g 几何/状态同源：4 个 state × 语义树全部节点与 lumen_dispatch 盒逐值相同（共 ${totalNodes} 节点·次）`)
    : bad(`44g 同源失败：${mism.slice(0, 4).join(' / ')}`);

  // 44h vis 过滤：滚出视口的行不进树，滚动后换一批；结构容器自身缺席
  const feedSrc = corpus.find((c) => c.name === '10_feed').source;
  const fr0 = JSON.parse(lumen_render(feedSrc));
  const fsem0 = S(feedSrc, fr0.state);
  const fsem1 = S(feedSrc, 'scroll=feed:68');
  const visBad = fr0.boxes.filter((b) => !b.vis && has(fsem0, b.id));
  (has(fsem0, 'f1') && !has(fsem0, 'f6') && !has(fsem1, 'f1') && has(fsem1, 'f6')
   && visBad.length === 0 && !has(fsem0, 'feed'))
    ? ok('44h vis 过滤：10_feed 初态 f1 在/f6 不在；scroll=feed:68 反转；feed 结构容器缺席')
    : bad(`44h vis 过滤不对：f1=${has(fsem0, 'f1')} f6=${has(fsem0, 'f6')} 滚动后 f1=${has(fsem1, 'f1')} f6=${has(fsem1, 'f6')} visBad=${visBad.length}`);

  // 44i hidden 面板过滤：09_tabs 初态隐藏 panel_b/c；去掉 hidden 段后回来
  const tabsSrc = corpus.find((c) => c.name === '09_tabs').source;
  const tr0 = JSON.parse(lumen_render(tabsSrc));
  const tsem0 = S(tabsSrc, tr0.state);
  const tsem1 = S(tabsSrc, 'hidden=');
  (!has(tsem0, 'pa_b') && !has(tsem0, 'b1') && has(tsem0, 'pa_a')
   && has(tsem1, 'pa_b') && has(tsem1, 'b1') && (byId(tsem0, 'tab_a') || {}).parent === 'tabs')
    ? ok('44i hidden 过滤：09_tabs 初态 pa_b/b1 缺席、pa_a 在；hidden= 空时回来；tab_a→tabs')
    : bad(`44i hidden 过滤不对：pa_b0=${has(tsem0, 'pa_b')} pa_b1=${has(tsem1, 'pa_b')} pa_a0=${has(tsem0, 'pa_a')}`);

  // 44j 12 屏语料全覆盖：无悬空 parent、无不可见盒入树、无漏（vis 且有固有 role 的盒）、确定
  let corpusProbs = [];
  let corpusNodes = 0;
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    const js1 = lumen_semantics(c.source, r.state);
    const js2 = lumen_semantics(c.source, r.state);
    if (js1 !== js2) corpusProbs.push(`${c.name}:不确定`);
    const sem = JSON.parse(js1);
    corpusNodes += sem.nodes.length;
    const bmap = new Map(r.boxes.map((b) => [b.id, b]));
    const ids = new Set(sem.nodes.map((n) => n.id));
    for (const n of sem.nodes) {
      const b = bmap.get(n.id);
      if (!b) { corpusProbs.push(`${c.name}:${n.id}无盒`); continue; }
      if (!b.vis) corpusProbs.push(`${c.name}:${n.id}不可见`);
      if (n.x !== b.x || n.y !== b.y || n.w !== b.w || n.h !== b.h) corpusProbs.push(`${c.name}:${n.id}几何`);
      if (n.focused !== false) corpusProbs.push(`${c.name}:${n.id}focused`);
      if (n.parent !== '' && !ids.has(n.parent)) corpusProbs.push(`${c.name}:${n.id}悬空`);
    }
    for (const b of r.boxes) {
      if (b.vis && ROLE_KINDS.has(b.kind) && !ids.has(b.id)) corpusProbs.push(`${c.name}:漏${b.id}`);
    }
  }
  (corpusProbs.length === 0 && corpusNodes > 0)
    ? ok(`44j 12 屏语料全覆盖：${corpusNodes} 语义节点，无悬空 parent / 无不可见 / 无漏 / 两次逐字节相同`)
    : bad(`44j 语料语义树问题：${corpusProbs.slice(0, 5).join(' / ')}`);

  // 44k 空洞输入：空源/坏源 nodes=[]、只有 version/nodes（不重复报诊断）
  const se = S('', '');
  const sb = S('Frobnicate { id: "x" }', '');
  const sm = S('Column { id: "root" }\nFrobnicate { id: "x", parent_id: "root" }', '');
  (se.version === ctr.apiVersion && se.nodes.length === 0 && sb.nodes.length === 0
   && sm.nodes.length === 0 && sm.version === ctr.apiVersion
   && Object.keys(sb).sort().join(',') === 'nodes,version')
    ? ok('44k 空源/坏源：nodes=[]、响应只有 version/nodes（诊断归 lumen_check/render）')
    : bad(`44k 坏源不对：se=${se.nodes.length} sb=${sb.nodes.length} sm=${sm.nodes.length} keys=${Object.keys(sb).join(',')}`);

  // 44l 语义树不借机改盒/规则/错误码：盒 37 字段、dispatchRules 49、导出 12、无 handler/diags 键
  const semBoxKeys = Object.keys(r0.boxes[0]);
  const noLeak = s0.nodes.every((n) => !('handler' in n) && !('kind' in n) && !('diags' in n));
  (semBoxKeys.length === BOX_FIELD_COUNT && ctr.dispatchRules.length === 53
   && ctr.exports.length === 13 && noLeak)
    ? ok(`44l 纯加法：盒仍 ${semBoxKeys.length} 字段、dispatchRules 53、导出 13，语义节点不带 handler/kind/diags`)
    : bad(`44l 夹带改动：fields=${semBoxKeys.length} rules=${ctr.dispatchRules.length} exports=${ctr.exports.length} noLeak=${noLeak}`);
}

// ===== 45) M2-BD：焦点片段与键盘路由（借 CUI 的无坐标键盘事件）=====
//
// 口径：focus 是状态串的新段（v7）；可聚焦 == 语义 actions 非空；Tab 顺序 = 盒表顺序且两端环绕；
// Enter/Space 按 id 激活（与 dispatch 同一套本体/声明动作，但不走坐标）；焦点不改几何；
// 语义树第 15 字段 focused 只对可聚焦且等于焦点 id 的节点为真。
{
  const K = (src, st, k) => JSON.parse(lumen_key(src, st || '', k));
  const ctr = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8'));
  const SRC = [
    'Column { id: "root", spacing: 6, padding: 12 }',
    'Text { id: "title", parent_id: "root", text: "表单" }',
    'Button { id: "go", parent_id: "root", label: "去", on_tap: "hide:hint" }',
    'Button { id: "dead", parent_id: "root", label: "哑" }',
    'Button { id: "off", parent_id: "root", label: "禁", enabled: false, on_tap: "hide:hint" }',
    'Checkbox { id: "cb", parent_id: "root", label: "同意" }',
    'Tabs { id: "tabs", parent_id: "root" }',
    'Button { id: "t1", parent_id: "tabs", label: "甲" }',
    'Button { id: "t2", parent_id: "tabs", label: "乙" }',
    'TextField { id: "name", parent_id: "root", placeholder: "姓名" }',
    'Text { id: "hint", parent_id: "root", text: "提示" }',
  ].join('\n');
  const r0 = JSON.parse(lumen_render(SRC));
  const st0 = r0.state;
  const noFo = (bs) => JSON.stringify(bs.map(({ fo, ...rest }) => rest));
  const ORDER = ['go', 'cb', 't1', 't2', 'name'];
  const k0 = K(SRC, st0, 'Tab');
  const respKeys = Object.keys(k0);

  // 45a 契约同源：版本/13 导出/10 条 keyRules/响应 5 字段键序
  (ctr.apiVersion === '1.45.0' && ctr.exports.length === 13 && ctr.exports.includes('lumen_key')
   && Array.isArray(ctr.keyRules) && ctr.keyRules.length === 10 && ctr.keyShape
   && respKeys.join(',') === 'handled,key,focus,state,boxes'
   && typeof globalThis.lumen_key === 'function')
    ? ok('45a lumen_key 契约同源：1.45.0 / 13 导出 / 10 条 keyRules / 响应 5 字段键序固定')
    : bad(`45a 契约/响应形状不对：ver=${ctr.apiVersion} ex=${ctr.exports.length} keys=${respKeys.join(',')} rules=${(ctr.keyRules || []).length}`);

  // 45b Tab 顺序 = 盒表顺序、环绕、Shift+Tab 反向；焦点不改几何
  let cur = st0;
  const seq = [];
  let geomOk = true;
  for (let i = 0; i < ORDER.length; i++) {
    const k = K(SRC, cur, 'Tab');
    if (!k.handled) geomOk = false;
    seq.push(k.focus);
    cur = k.state;
    if (noFo(k.boxes) !== noFo(r0.boxes)) geomOk = false;
    const foIds = k.boxes.filter((b) => b.fo).map((b) => b.id).join(',');
    if (foIds !== k.focus) geomOk = false;
  }
  const wrap = K(SRC, cur, 'Tab');
  const back = K(SRC, st0, 'Shift+Tab');
  const backFromGo = K(SRC, 'disabled=off;focus=go', 'Shift+Tab');
  (seq.join(',') === ORDER.join(',') && geomOk && wrap.focus === ORDER[0]
   && back.focus === ORDER[ORDER.length - 1] && backFromGo.focus === ORDER[ORDER.length - 1])
    ? ok(`45b Tab 顺序 [${seq.join('→')}]、环绕与 Shift+Tab 反向；每步盒表与 render 逐字节相同（焦点不改几何）`)
    : bad(`45b Tab 顺序不对：seq=${seq.join(',')} wrap=${wrap.focus} back=${back.focus}/${backFromGo.focus} geomOk=${geomOk}`);

  // 45c 语义树 focused 第 15 字段：只对可聚焦且等于焦点 id 的节点为真
  const semF = JSON.parse(lumen_semantics(SRC, 'disabled=off;focus=cb'));
  const fTrue = semF.nodes.filter((n) => n.focused).map((n) => n.id);
  const semOff = JSON.parse(lumen_semantics(SRC, 'disabled=off;focus=off'));
  (fTrue.join(',') === 'cb' && semF.nodes.every((n) => Object.keys(n).length === 15)
   && semOff.nodes.every((n) => !n.focused))
    ? ok('45c 语义树 focused：focus=cb 仅 cb 为真；focus=off（禁用）无人为真')
    : bad(`45c focused 不对：true=${fTrue.join(',')} off=${semOff.nodes.filter((n) => n.focused).length}`);

  // 45d Enter on Button == 点盒中心（同一套动作语义，handled/state/boxes 逐项相同）
  const sGo = 'disabled=off;focus=go';
  const gb = K(SRC, sGo, 'Enter');
  const goBox = r0.boxes.find((b) => b.id === 'go');
  const dGo = JSON.parse(lumen_dispatch(SRC, sGo, goBox.x + Math.floor(goBox.w / 2), goBox.y + Math.floor(goBox.h / 2)));
  (gb.handled === true && gb.handled === dGo.handled && gb.state === dGo.state
   && JSON.stringify(gb.boxes) === JSON.stringify(dGo.boxes)
   && gb.focus === 'go' && gb.state.indexOf('hidden=hint') === 0 && gb.state.indexOf('focus=go') > 0)
    ? ok(`45d Enter on Button == dispatch 点盒中心：state=${gb.state}，handled/boxes 逐项相同`)
    : bad(`45d Enter 与 dispatch 不同源：key=${gb.state}/${gb.handled} disp=${dGo.state}/${dGo.handled} focus=${gb.focus}`);

  // 45e 本体激活：Checkbox toggle / Tabs select / Space≡Enter
  const cbE = K(SRC, 'disabled=off;focus=cb', 'Enter');
  const t2E = K(SRC, 'disabled=off;focus=t2', 'Enter');
  const spE = K(SRC, sGo, 'Space');
  (cbE.handled && cbE.focus === 'cb' && cbE.state.includes('checked=cb')
   && t2E.handled && t2E.focus === 't2' && t2E.state.includes('selected=t2')
   && spE.handled && spE.state === gb.state)
    ? ok('45e Enter 本体：Checkbox checked=cb、Tabs selected=t2、Space≡Enter')
    : bad(`45e 本体激活不对：cb=${cbE.state} t2=${t2E.state} space=${spE.state}`);

  // 45f TextField 不激活 / 未知键不改焦点 / 无效焦点清除 / 无可聚焦
  const nameE = K(SRC, 'disabled=off;focus=name', 'Enter');
  const esc = K(SRC, 'disabled=off;focus=cb', 'Escape');
  const invTab = K(SRC, 'disabled=off;focus=off', 'Tab');
  const invEnt = K(SRC, 'disabled=off;focus=off', 'Enter');
  const NONE = 'Column { id: "root" }\nText { id: "t", parent_id: "root", text: "只有字" }';
  const nTab = K(NONE, '', 'Tab');
  (!nameE.handled && nameE.focus === 'name' && nameE.state === 'disabled=off;focus=name'
   && !esc.handled && esc.focus === 'cb' && esc.state === 'disabled=off;focus=cb'
   && invTab.handled && invTab.focus === 'go'
   && !invEnt.handled && invEnt.focus === '' && invEnt.state === 'disabled=off'
   && !nTab.handled && nTab.focus === '' && nTab.boxes.length === 2)
    ? ok('45f TextField/未知键/无效焦点/无焦点：Enter 不激活 TextField；Escape 不改焦点；无效焦点清空')
    : bad(`45f 边界不对：name=${nameE.handled}/${nameE.focus} esc=${esc.focus} inv=${invEnt.state} nTab=${nTab.handled}`);

  // 45g Dialog 合成 Close：Enter 读父 on_close，关闭后焦点清空
  const DLG = ['Stack { id: "root" }',
    'Dialog { id: "confirm", parent_id: "root", title: "确认", closable: true, on_close: "hide:confirm" }'].join('\n');
  const dr = JSON.parse(lumen_render(DLG));
  const dTab = K(DLG, dr.state, 'Tab');
  const dEnt = K(DLG, dTab.state, 'Enter');
  (dTab.focus === 'confirm__close' && dEnt.handled === true && dEnt.focus === ''
   && dEnt.state.includes('hidden=confirm') && !dEnt.state.includes('focus='))
    ? ok(`45g Dialog Close：Tab→confirm__close，Enter→${dEnt.state}（焦点清空、不再可聚焦）`)
    : bad(`45g Close 激活不对：tab=${dTab.focus} ent=${dEnt.handled}/${dEnt.focus}/${dEnt.state}`);

  // 45h dispatch/input 原样保留 focus 段
  const dKeep = JSON.parse(lumen_dispatch(SRC, 'disabled=off;focus=cb', -9, -9));
  const iKeep = JSON.parse(lumen_input(SRC, 'disabled=off;focus=name', 'name', 'Ada'));
  (dKeep.state === 'disabled=off;focus=cb' && iKeep.state.includes('focus=name')
   && iKeep.state.includes('value=name:Ada') && iKeep.handled === true)
    ? ok('45h dispatch/input 保留 focus 段：点空白后 focus=cb 仍在；输入后 focus=name 与 value 同在')
    : bad(`45h focus 丢了：disp=${dKeep.state} input=${iKeep.state}`);

  // 45i 12 屏语料：无 focused；Tab 顺序 == 语义 actions 非空；Tab 一圈回到起点且每步几何 == render
  const corpusBt = [];
  let first = null;
  let steps = 0;
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    const sem = JSON.parse(lumen_semantics(c.source, r.state));
    if (sem.nodes.some((n) => n.focused)) corpusBt.push(`${c.name}:focused`);
    const ord = sem.nodes.filter((n) => n.actions.length > 0).map((n) => n.id);
    if (!ord.length) continue;
    steps += 1;
    let stc = r.state;
    for (let i = 0; i < ord.length; i++) {
      const kk = K(c.source, stc, 'Tab');
      if (!kk.handled || kk.focus !== ord[i]) corpusBt.push(`${c.name}:${i}:${kk.focus}!=${ord[i]}`);
      if (noFo(kk.boxes) !== noFo(r.boxes)) corpusBt.push(`${c.name}:${i}:geom`);
      const foIds = kk.boxes.filter((b) => b.fo).map((b) => b.id).join(',');
      if (foIds !== kk.focus) corpusBt.push(`${c.name}:${i}:fo=${foIds}`);
      stc = kk.state;
    }
    const kBack = K(c.source, stc, 'Tab');
    if (kBack.focus !== ord[0]) corpusBt.push(`${c.name}:不环绕`);
    if (first === null) first = `${c.name}:${ord.join('/')}`;
  }
  (corpusBt.length === 0 && steps >= 8)
    ? ok(`45i 12 屏：${steps} 屏有可聚焦节点，Tab 顺序 == 语义 actions 非空且一圈回到起点，焦点不改几何（首个 ${first}）`)
    : bad(`45i 语料焦点问题：${corpusBt.slice(0, 4).join(' / ')}`);

  // 45j 纯加法：盒仍 37 字段 / dispatchRules 49 / 响应无 diags/version / 空源坏源不崩
  const boxK = Object.keys(r0.boxes[0]);
  const eSrc = K('', '', 'Tab');
  const badSrc = K('Frobnicate { id: "x" }', '', 'Enter');
  (boxK.length === BOX_FIELD_COUNT && ctr.dispatchRules.length === 53
   && !('version' in k0) && !('diags' in k0)
   && eSrc.handled === false && eSrc.boxes.length === 0
   && badSrc.handled === false && badSrc.boxes.length === 0)
    ? ok(`45j 纯加法：盒仍 ${boxK.length} 字段、dispatchRules 53；key 响应无 version/diags；空坏源不崩`)
    : bad(`45j 夹带改动：fields=${boxK.length} rules=${ctr.dispatchRules.length} keys=${Object.keys(k0).join(',')}`);
}

// ===== 46) M2-BE：焦点环落地（第 38 盒字段 fo + 两侧 2px INK 内描边）=====
//
// 口径：fo 只标「可聚焦且等于 focus id」的盒（与语义 focused 同口径，无效焦点不虚报）；
// 焦点不改几何/其他字段；两绘制后端同画 2px INK 内描边，序在盒/选中环之后、后置层之前。
{
  const K = (src, st, k) => JSON.parse(lumen_key(src, st || '', k));
  const D = (src, st) => JSON.parse(lumen_dispatch(src, st || '', -9, -9));
  const ctr = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8'));
  const SRC = [
    'Column { id: "root", spacing: 6, padding: 12 }',
    'Text { id: "title", parent_id: "root", text: "表单" }',
    'Button { id: "go", parent_id: "root", label: "去", variant: Ghost, on_tap: "hide:hint" }',
    'Button { id: "dead", parent_id: "root", label: "哑", variant: Ghost }',
    'Checkbox { id: "cb", parent_id: "root", label: "同意" }',
    'Tabs { id: "tabs", parent_id: "root" }',
    'Button { id: "t1", parent_id: "tabs", label: "甲" }',
    'Button { id: "t2", parent_id: "tabs", label: "乙" }',
    'TextField { id: "name", parent_id: "root", placeholder: "姓名" }',
    'Text { id: "hint", parent_id: "root", text: "提示" }',
  ].join('\n');
  const r0 = JSON.parse(lumen_render(SRC));
  const st0 = r0.state;
  const foIds = (bs) => bs.filter((b) => b.fo === true).map((b) => b.id).join(',');
  const boxKeys = Object.keys(r0.boxes[0]);

  // 46a 契约/字段：1.45.0、41 字段末位 shape（pr 后）、模板含 pr,shape、13 导出 / 53 规则
  (ctr.apiVersion === '1.45.0' && ctr.apiVersion === v && boxKeys.length === 41
   && boxKeys[boxKeys.length - 5] === 'barH' && boxKeys[boxKeys.length - 4] === 'fo' && boxKeys[boxKeys.length - 3] === 'hv' && boxKeys[boxKeys.length - 2] === 'pr' && boxKeys[boxKeys.length - 1] === 'shape'
   && ctr.renderShape.boxes.includes('bar,barY,barH,fo,hv,pr,shape}')
   && ctr.exports.length === 13 && ctr.dispatchRules.length === 53)
    ? ok('46a 契约 1.45.0：盒 41 字段末位 shape（pr 后）、模板含 fo/hv/pr/shape、13 导出 / 53 规则')
    : bad(`46a 契约/字段不对：ver=${ctr.apiVersion}/${v} keys=${boxKeys.length}:${boxKeys.slice(-4)} ex=${ctr.exports.length}`);

  // 46b render 全 false / dispatch / key 焦点 fo 唯一；无效焦点（dead）不虚报
  const dGo = D(SRC, 'focus=go');
  const dBad = D(SRC, 'focus=dead');
  const k1 = K(SRC, st0, 'Tab');
  const k2 = K(SRC, 'focus=go', 'Tab');
  const k3 = K(SRC, 'focus=dead', 'Enter');
  const k4 = K(SRC, 'focus=cb', 'Enter');
  (r0.boxes.every((b) => b.fo === false) && foIds(dGo.boxes) === 'go'
   && foIds(dBad.boxes) === '' && k1.focus === 'go' && foIds(k1.boxes) === 'go'
   && k2.focus === 'cb' && foIds(k2.boxes) === 'cb'
   && k3.focus === '' && foIds(k3.boxes) === ''
   && k4.focus === 'cb' && foIds(k4.boxes) === 'cb' && k4.state.includes('checked=cb'))
    ? ok('46b fo 同源：render 全 false；dispatch/key 的 fo 恰好一个且 == focus；无效焦点（dead）不虚报')
    : bad(`46b fo 不对：r0=${foIds(r0.boxes)} go=${foIds(dGo.boxes)} dead=${foIds(dBad.boxes)} k1=${k1.focus}/${foIds(k1.boxes)} k2=${k2.focus}/${foIds(k2.boxes)} k3=${k3.focus}/${foIds(k3.boxes)}`);

  // 46c fo == 语义 focused（7 个 state 逐节点）
  const states = [st0, 'focus=go', 'focus=cb', 'focus=t1', 'focus=name', 'focus=dead', 'focus=ghost'];
  const mism = [];
  for (const st of states) {
    const sem = JSON.parse(lumen_semantics(SRC, st));
    const d = D(SRC, st);
    const bmap = new Map(d.boxes.map((b) => [b.id, b]));
    for (const n of sem.nodes) {
      const b = bmap.get(n.id);
      if (!b || n.focused !== (b.fo === true)) mism.push(`${st}:${n.id}`);
    }
    if (sem.nodes.filter((n) => n.focused).length !== d.boxes.filter((b) => b.fo === true).length) mism.push(`${st}:count`);
  }
  (mism.length === 0)
    ? ok('46c 盒 fo 与语义 focused 同口径：7 个 state × 全部节点逐项相同')
    : bad(`46c fo/focused 不一致：${mism.slice(0, 4).join(' / ')}`);

  // 46d 焦点只改 fo 不改其他字段
  const strip = (bs) => JSON.stringify(bs.map(({ fo, ...rest }) => rest));
  const noFoc = D(SRC, st0).boxes;
  const withFoc = D(SRC, 'focus=cb').boxes;
  (strip(noFoc) === strip(withFoc) && noFoc.length === withFoc.length)
    ? ok('46d 焦点不改几何/其他字段：同 state 有无焦点剥掉 fo 后盒表逐字节相同')
    : bad('46d 焦点改了别的字段');

  // 46e 两绘制后端源码同源：drawFocus/paint_focus + INK + 2px + 序在 overlay/后置层之前
  const cvs = readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8');
  const pl = readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8');
  const cOk = cvs.includes('function drawFocus') && cvs.includes('if (b.fo !== true || b.vis === false) return;')
    && cvs.includes('const x = b.x * S, y = b.y * S, w = b.w * S, h = b.h * S, t = 2 * S;')
    && cvs.includes('ctx.fillStyle = INK;')
    && /boxes\.forEach\(b => drawFocus\(ctx, b\)\);\s*overlayTabs/.test(cvs);
  const pOk = pl.includes('FOCUS_W = 2') && pl.includes('def paint_focus')
    && pl.includes('b.get("fo") is not True') && pl.includes('draw_focus(layer, b)')
    && /paint_focus\(img, boxes, b, W, H\)[\s\S]{0,400}# M2-BA/.test(pl);
  (cOk && pOk)
    ? ok('46e 两侧绘制同源：canvas drawFocus / Pillow paint_focus，2px INK 内描边，序在 Tabs/滚动条后置层之前')
    : bad(`46e 绘制同源不对：canvas=${cOk} pillow=${pOk}`);

  // 46f 12 屏：render 102 盒全 fo=false；Tab 每步唯一 fo==focus
  const badF = [];
  let nfCount = 0;
  let nb = 0;
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    for (const b of r.boxes) {
      nb += 1;
      if (b.fo !== false) badF.push(`${c.name}:${b.id}:render`);
      if (!Object.prototype.hasOwnProperty.call(b, 'fo')) badF.push(`${c.name}:${b.id}:无fo`);
    }
    const sem = JSON.parse(lumen_semantics(c.source, r.state));
    const ord = sem.nodes.filter((n) => n.actions.length > 0).map((n) => n.id);
    if (!ord.length) continue;
    const kk = K(c.source, r.state, 'Tab');
    if (kk.focus !== ord[0] || kk.boxes.filter((b) => b.fo === true).map((b) => b.id).join(',') !== kk.focus) {
      badF.push(`${c.name}:tab`);
    }
    nfCount += 1;
  }
  (badF.length === 0 && nb === 102 && nfCount >= 8)
    ? ok(`46f 12 屏纯加法：${nb} 盒 render 全 fo=false；${nfCount} 屏 Tab 后恰好 1 个 fo 且 == focus`)
    : bad(`46f 语料 fo 问题：${badF.slice(0, 4).join(' / ')}`);
}

// ===== 47) M2-BF：模态焦点圈 + Escape（借 CUI 的 Overlay 焦点作用域）=====
//
// 口径：可见且 mask=true 的 Dialog 中取盒表最后一个为作用域，Tab/Shift+Tab 只在其祖先链子树环绕；
// Escape 走该 Dialog 的 on_close（与 Close 盒同一个 apply_action），成功则焦点清空；
// 无模态 / 非 mask Dialog 的屏与 1.39.0 逐字节相同。
{
  const K = (src, st, k) => JSON.parse(lumen_key(src, st || '', k));
  const ctr = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8'));
  const SRC = [
    'Stack { id: "root", padding: 0 }',
    'Column { id: "bg", parent_id: "root", spacing: 8, padding: 16 }',
    'Button { id: "bg1", parent_id: "bg", label: "背景一", on_tap: "hide:hint" }',
    'Button { id: "bg2", parent_id: "bg", label: "背景二", on_tap: "hide:hint" }',
    'Text { id: "hint", parent_id: "bg", text: "提示" }',
    'Dialog { id: "dlg", parent_id: "root", title: "确认删除？", closable: true, mask: true, on_close: "hide:dlg" }',
    'Row { id: "acts", parent_id: "dlg", spacing: 12, align: CenterRight }',
    'Button { id: "cancel", parent_id: "acts", label: "取消", on_tap: "hide:dlg" }',
    'Button { id: "ok", parent_id: "acts", label: "删除", variant: Danger, on_tap: "hide:dlg" }',
  ].join('\n');
  const r0 = JSON.parse(lumen_render(SRC));
  const st0 = r0.state;
  const foIds = (bs) => bs.filter((b) => b.fo === true).map((b) => b.id).join(',');
  const strip = (bs) => JSON.stringify(bs.map(({ fo, ...rest }) => rest));
  const SCOPE_ORDER = ['cancel', 'ok', 'dlg__close'];

  // 47a 契约 1.45.0：keyRules 10 条（含模态作用域、Escape 与方向键）、13 导出、53 dispatchRules、41 盒字段
  const k0 = K(SRC, st0, 'Tab');
  const boxKeys = Object.keys(k0.boxes[0]);
  (ctr.apiVersion === '1.45.0' && v === '1.45.0' && ctr.exports.length === 13
   && ctr.dispatchRules.length === 53 && Array.isArray(ctr.keyRules) && ctr.keyRules.length === 10
   && ctr.keyRules.some((r) => r.includes('Escape')) && ctr.keyRules.some((r) => r.includes('mask=true'))
   && ctr.keyRules.some((r) => r.includes('Arrow'))
   && boxKeys.length === 41)
    ? ok('47a 契约 1.45.0：keyRules 10 条（含模态作用域、Escape 与方向键）、13 导出 / 53 规则 / 41 盒字段不变')
    : bad(`47a 契约不对：ver=${ctr.apiVersion}/${v} ex=${ctr.exports.length} rules=${(ctr.keyRules || []).length} fields=${boxKeys.length}`);

  // 47b 模态作用域：Tab 只在 dlg 子树（cancel→ok→dlg__close）环绕，背景按钮全程不可达
  let cur = st0;
  const seq = [];
  let bOk = true;
  for (let i = 0; i < SCOPE_ORDER.length; i++) {
    const k = K(SRC, cur, 'Tab');
    if (!k.handled) bOk = false;
    seq.push(k.focus);
    cur = k.state;
    if (strip(k.boxes) !== strip(r0.boxes)) bOk = false;
    if (foIds(k.boxes) !== k.focus) bOk = false;
  }
  const wrap = K(SRC, cur, 'Tab');
  const back0 = K(SRC, st0, 'Shift+Tab');
  const back1 = K(SRC, 'focus=cancel', 'Shift+Tab');
  (seq.join(',') === SCOPE_ORDER.join(',') && wrap.focus === SCOPE_ORDER[0]
   && back0.focus === SCOPE_ORDER[SCOPE_ORDER.length - 1] && back1.focus === SCOPE_ORDER[SCOPE_ORDER.length - 1] && bOk)
    ? ok(`47b 模态焦点圈：Tab 序 [${seq.join('→')}] 在 dlg 子树环绕，背景 bg1/bg2 不可达，几何不改`)
    : bad(`47b 作用域不对：seq=${seq.join(',')} wrap=${wrap.focus} back=${back0.focus}/${back1.focus} ok=${bOk}`);

  // 47c 焦点归一 + 作用域内无可聚焦：focus=bg1（作用域外）清掉；空作用域 Tab handled=false
  const kOut = K(SRC, 'focus=bg1', 'Tab');
  const kOutE = K(SRC, 'focus=bg1', 'Enter');
  const EMPTY = [
    'Stack { id: "root" }',
    'Button { id: "bg", parent_id: "root", label: "背景", on_tap: "hide:hint" }',
    'Dialog { id: "dlg", parent_id: "root", title: "空", mask: true }',
    'Text { id: "note", parent_id: "dlg", text: "只有字" }',
  ].join('\n');
  const kEmpty = K(EMPTY, '', 'Tab');
  (kOut.focus === 'cancel' && kOut.state === 'focus=cancel'
   && !kOutE.handled && kOutE.focus === '' && kOutE.state === st0
   && !kEmpty.handled && kEmpty.focus === '' && foIds(kEmpty.boxes) === '')
    ? ok('47c 焦点归一：作用域外 focus=bg1 按无效清掉（Tab 落 cancel）；作用域内无可聚焦 → handled=false、focus 空')
    : bad(`47c 归一不对：out=${kOut.focus}/${kOut.state} outE=${kOutE.handled}/${kOutE.focus}/${kOutE.state} empty=${kEmpty.handled}/${kEmpty.focus}`);

  // 47d Escape：读 on_close 关 dlg；焦点清空、state=hidden=dlg、dlg 子树与 Close 不在盒表、fo 全 false
  const esc = K(SRC, 'focus=ok', 'Escape');
  const esc2 = K(SRC, esc.state, 'Escape');
  const noDlg = !esc.boxes.some((b) => b.id === 'dlg' || b.id === 'cancel' || b.id === 'ok' || b.id === 'dlg__close');
  (esc.handled === true && esc.focus === '' && esc.state === 'hidden=dlg'
   && foIds(esc.boxes) === '' && noDlg && esc.boxes.some((b) => b.id === 'bg1')
   && !esc2.handled && esc2.focus === '' && esc2.state === 'hidden=dlg')
    ? ok(`47d Escape 关模态：focus=ok → state=${esc.state}，焦点清空、dlg 子树消失、fo 全 false；再按 Escape handled=false`)
    : bad(`47d Escape 不对：handled=${esc.handled} focus=${esc.focus} state=${esc.state} noDlg=${noDlg} fo=${foIds(esc.boxes)} esc2=${esc2.handled}/${esc2.state}`);

  // 47e Escape 边界：on_close 空 / 动作走不通 → handled=false 不改焦点；非 mask Dialog 不圈
  const NOCLOSE = [
    'Stack { id: "root" }',
    'Button { id: "bg", parent_id: "root", label: "背景", on_tap: "hide:hint" }',
    'Dialog { id: "dlg", parent_id: "root", title: "只读", mask: true }',
    'Button { id: "inside", parent_id: "dlg", label: "里面", on_tap: "hide:hint" }',
  ].join('\n');
  const BADCLOSE = [
    'Stack { id: "root" }',
    'Button { id: "bg", parent_id: "root", label: "背景", on_tap: "hide:hint" }',
    'Dialog { id: "dlg", parent_id: "root", title: "坏关闭", mask: true, on_close: "show:ghost" }',
    'Button { id: "inside", parent_id: "dlg", label: "里面", on_tap: "hide:hint" }',
  ].join('\n');
  const ncTab = K(NOCLOSE, '', 'Tab');
  const ncEsc = K(NOCLOSE, 'focus=inside', 'Escape');
  const bcEsc = K(BADCLOSE, 'focus=inside', 'Escape');
  const PLAIN = [
    'Stack { id: "root" }',
    'Button { id: "bg1", parent_id: "root", label: "背景", on_tap: "hide:hint" }',
    'Dialog { id: "dlg", parent_id: "root", title: "普通", closable: true, on_close: "hide:dlg" }',
    'Button { id: "inside", parent_id: "dlg", label: "里面", on_tap: "hide:hint" }',
  ].join('\n');
  const pTab = K(PLAIN, '', 'Tab');
  const pEsc = K(PLAIN, 'focus=bg1', 'Escape');
  (ncTab.focus === 'inside' && !ncEsc.handled && ncEsc.focus === 'inside' && ncEsc.state === 'focus=inside'
   && !bcEsc.handled && bcEsc.focus === 'inside' && bcEsc.state === 'focus=inside'
   && pTab.focus === 'bg1' && !pEsc.handled && pEsc.focus === 'bg1' && pEsc.state === 'focus=bg1')
    ? ok('47e Escape 边界：on_close 空 / 动作走不通 → handled=false 不改焦点；非 mask Dialog 不圈（Tab 全表、Escape 仍是未知键）')
    : bad(`47e 边界不对：nc=${ncTab.focus}/${ncEsc.handled}/${ncEsc.focus}/${ncEsc.state} bc=${bcEsc.handled}/${bcEsc.focus}/${bcEsc.state} plain=${pTab.focus}/${pEsc.handled}/${pEsc.focus}`);

  // 47f 12 屏语料：只有 05_dialog 有可见 mask Dialog；其 Tab 序 cancel→ok→confirm__close；其余屏 Escape 仍是未知键
  const modalNames = [];
  const badM = [];
  let escNoop = 0;
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    const hasModal = r.boxes.some((b) => b.kind === 'Dialog' && b.mask === true && b.vis !== false);
    if (hasModal) modalNames.push(c.name);
    const es = K(c.source, r.state, 'Escape');
    if (!hasModal) {
      if (es.handled) badM.push(`${c.name}:escape`);
      else escNoop += 1;
    }
  }
  const c5 = corpus.find((c) => c.name === '05_dialog');
  const d1 = K(c5.source, '', 'Tab');
  const d2 = K(c5.source, d1.state, 'Tab');
  const d3 = K(c5.source, d2.state, 'Tab');
  const d4 = K(c5.source, d3.state, 'Tab');
  const d5 = K(c5.source, d2.state, 'Escape');
  (modalNames.join(',') === '05_dialog' && badM.length === 0
   && d1.focus === 'cancel' && d2.focus === 'ok' && d3.focus === 'confirm__close' && d4.focus === 'cancel'
   && d5.handled && d5.focus === '' && d5.state.includes('hidden=confirm'))
    ? ok(`47f 12 屏语料：仅 05_dialog 有可见 mask Dialog，Tab 序 cancel→ok→confirm__close→cancel；其余 ${escNoop} 屏 Escape 仍是未知键（handled=false）`)
    : bad(`47f 语料问题：modal=${modalNames.join(',')} bad=${badM.slice(0, 4).join('/')} seq=${d1.focus},${d2.focus},${d3.focus},${d4.focus} esc5=${d5.handled}/${d5.state}`);
}

// ===== 48) M2-BG：方向键焦点导航（空间选焦）=====
//
// 口径：ArrowUp/Down/Left/Right 从当前焦点盒按方向选作用域内最近的可聚焦候选（盒中心严格越界过滤，
// score = 主轴 + 2×垂直偏差，并列取垂直偏差小者再取盒表顺序）；无焦点/无候选 → handled=false 不改焦点。
{
  const K = (src, st, k) => JSON.parse(lumen_key(src, st || '', k));
  const ctr = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8'));
  const SRC = [
    'Column { id: "root", spacing: 8, padding: 16 }',
    'Row { id: "r1", parent_id: "root", spacing: 12 }',
    'Button { id: "a1", parent_id: "r1", label: "1", width: Px(80), height: Px(40), on_tap: "hide:hint" }',
    'Button { id: "a2", parent_id: "r1", label: "2", width: Px(80), height: Px(40), on_tap: "hide:hint" }',
    'Button { id: "a3", parent_id: "r1", label: "3", width: Px(80), height: Px(40), on_tap: "hide:hint" }',
    'Row { id: "r2", parent_id: "root", spacing: 12 }',
    'Button { id: "b1", parent_id: "r2", label: "4", width: Px(80), height: Px(40), on_tap: "hide:hint" }',
    'Button { id: "b2", parent_id: "r2", label: "5", width: Px(80), height: Px(40), on_tap: "hide:hint" }',
    'Button { id: "b3", parent_id: "r2", label: "6", width: Px(80), height: Px(40), on_tap: "hide:hint" }',
    'Text { id: "hint", parent_id: "root", text: "提示" }',
  ].join('\n');
  const r0 = JSON.parse(lumen_render(SRC));
  const foIds = (bs) => bs.filter((b) => b.fo === true).map((b) => b.id).join(',');
  const strip = (bs) => JSON.stringify(bs.map(({ fo, ...rest }) => rest));

  // 48a 契约 1.45.0：keyRules 10 条（含方向键条，含 ArrowUp/ArrowRight），13 导出 / 53 规则 / 41 盒字段
  const k0 = K(SRC, r0.state, 'Tab');
  const boxKeys = Object.keys(k0.boxes[0]);
  (ctr.apiVersion === '1.45.0' && v === '1.45.0' && ctr.exports.length === 13
   && ctr.dispatchRules.length === 53 && Array.isArray(ctr.keyRules) && ctr.keyRules.length === 10
   && ctr.keyRules.some((r) => r.includes('ArrowUp') && r.includes('ArrowRight'))
   && ctr.keyShape && String(ctr.keyShape.handled).includes('方向键')
   && boxKeys.length === 41)
    ? ok('48a 契约 1.45.0：keyRules 10 条（新增方向键条）、13 导出 / 53 规则 / 41 盒字段不变')
    : bad(`48a 契约不对：ver=${ctr.apiVersion}/${v} ex=${ctr.exports.length} rules=${(ctr.keyRules || []).length} fields=${boxKeys.length}`);

  // 48b 网格四向 + 边界：8 步方向移动全对且几何不改/fo==focus；四边边界 handled=false 不改焦点
  const steps = [
    ['focus=a1', 'ArrowRight', 'a2'], ['focus=a2', 'ArrowRight', 'a3'],
    ['focus=a1', 'ArrowDown', 'b1'], ['focus=a2', 'ArrowDown', 'b2'],
    ['focus=b2', 'ArrowUp', 'a2'], ['focus=b3', 'ArrowUp', 'a3'],
    ['focus=a3', 'ArrowLeft', 'a2'], ['focus=b3', 'ArrowLeft', 'b2'],
  ];
  const badB = [];
  for (const [st, key, want] of steps) {
    const k = K(SRC, st, key);
    if (!k.handled || k.focus !== want || k.state !== `focus=${want}`) badB.push(`${st}/${key}:${k.focus}`);
    if (strip(k.boxes) !== strip(r0.boxes)) badB.push(`${st}/${key}:geom`);
    if (foIds(k.boxes) !== want) badB.push(`${st}/${key}:fo`);
  }
  const edgeR = K(SRC, 'focus=a3', 'ArrowRight');
  const edgeU = K(SRC, 'focus=a1', 'ArrowUp');
  const edgeD = K(SRC, 'focus=b1', 'ArrowDown');
  const edgeL = K(SRC, 'focus=b1', 'ArrowLeft');
  (badB.length === 0 && !edgeR.handled && edgeR.focus === 'a3' && edgeR.state === 'focus=a3'
   && !edgeU.handled && edgeU.focus === 'a1'
   && !edgeD.handled && edgeD.focus === 'b1'
   && !edgeL.handled && edgeL.focus === 'b1')
    ? ok('48b 方向键网格四向：8 步全对且几何不改/fo==focus；四边边界 handled=false 不改焦点')
    : bad(`48b 网格不对：${badB.slice(0, 4).join(' / ')} edges=${edgeR.handled}/${edgeU.handled}/${edgeD.handled}/${edgeL.handled}`);

  // 48c 垂直偏差罚分：s 右移选正对的 f（92+0）而不是斜着更近的 d（40+2×48=136）
  const DIAG = [
    'Column { id: "root", spacing: 8, padding: 16 }',
    'Row { id: "r1", parent_id: "root", spacing: 12 }',
    'Button { id: "s", parent_id: "r1", label: "S", width: Px(80), height: Px(40), on_tap: "hide:hint" }',
    'Button { id: "f", parent_id: "r1", label: "F", width: Px(80), height: Px(40), on_tap: "hide:hint" }',
    'Row { id: "r2", parent_id: "root", spacing: 12 }',
    'Text { id: "pad", parent_id: "r2", text: "-", width: Px(28), height: Px(40) }',
    'Button { id: "d", parent_id: "r2", label: "D", width: Px(80), height: Px(40), on_tap: "hide:hint" }',
    'Text { id: "hint", parent_id: "root", text: "提示" }',
  ].join('\n');
  const dR = K(DIAG, 'focus=s', 'ArrowRight');
  const dL = K(DIAG, 'focus=d', 'ArrowLeft');
  const dU = K(DIAG, 'focus=d', 'ArrowUp');
  const dD = K(DIAG, 'focus=s', 'ArrowDown');
  (dR.handled && dR.focus === 'f' && dL.handled && dL.focus === 's'
   && dU.handled && dU.focus === 's' && dD.handled && dD.focus === 'd')
    ? ok('48c 垂直偏差罚分：s→Right=f（正对 92）而非斜着更近的 d（40+2×48=136）；d→Left/Up=s；s→Down=d')
    : bad(`48c 罚分不对：R=${dR.focus} L=${dL.focus} U=${dU.focus} D=${dD.focus}`);

  // 48d 无焦点 / 无效焦点 / 不可聚焦焦点：方向键不接管、focus 空、state 归一
  const nf = K(SRC, '', 'ArrowDown');
  const inv = K(SRC, 'focus=ghost', 'ArrowRight');
  const inv2 = K(SRC, 'focus=hint', 'ArrowLeft');
  (!nf.handled && nf.focus === '' && nf.state === r0.state
   && !inv.handled && inv.focus === '' && inv.state === r0.state
   && !inv2.handled && inv2.focus === '' && inv2.state === r0.state)
    ? ok('48d 无焦点/无效焦点/不可聚焦焦点：方向键 handled=false、focus 空、state 归一')
    : bad(`48d 边界不对：nf=${nf.handled}/${nf.focus}/${nf.state} inv=${inv.handled}/${inv.focus} inv2=${inv2.handled}/${inv2.focus}`);

  // 48e 模态作用域内方向键不越界：cancel 右移→ok；cancel 左移 handled=false（背景 bg1/bg2 不可达）；Tab/Escape 回归
  const MODAL = [
    'Stack { id: "root", padding: 0 }',
    'Column { id: "bg", parent_id: "root", spacing: 8, padding: 16 }',
    'Button { id: "bg1", parent_id: "bg", label: "背景一", on_tap: "hide:hint" }',
    'Button { id: "bg2", parent_id: "bg", label: "背景二", on_tap: "hide:hint" }',
    'Text { id: "hint", parent_id: "bg", text: "提示" }',
    'Dialog { id: "dlg", parent_id: "root", title: "确认", closable: true, mask: true, on_close: "hide:dlg" }',
    'Row { id: "acts", parent_id: "dlg", spacing: 12 }',
    'Button { id: "cancel", parent_id: "acts", label: "取消", on_tap: "hide:dlg" }',
    'Button { id: "ok", parent_id: "acts", label: "删除", on_tap: "hide:dlg" }',
  ].join('\n');
  const mR = K(MODAL, 'focus=cancel', 'ArrowRight');
  const mL = K(MODAL, 'focus=cancel', 'ArrowLeft');
  const mN = K(MODAL, '', 'ArrowDown');
  const mT = K(MODAL, '', 'Tab');
  const mE = K(MODAL, 'focus=ok', 'Escape');
  (mR.handled && mR.focus === 'ok' && !mL.handled && mL.focus === 'cancel'
   && !mN.handled && mN.focus === ''
   && mT.focus === 'cancel' && mE.handled && mE.state === 'hidden=dlg' && mE.focus === '')
    ? ok('48e 模态作用域：cancel→Right=ok；cancel→Left handled=false（背景不可达）；Tab/Escape 回归不变')
    : bad(`48e 作用域不对：R=${mR.handled}/${mR.focus} L=${mL.handled}/${mL.focus} N=${mN.handled}/${mN.focus} T=${mT.focus} E=${mE.handled}`);

  // 48f 12 屏语料：方向键焦点不越出可聚焦集合且几何不改；05_dialog 的 cancel 右移必须到 ok
  const badF = [];
  let nfArrow = 0;
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    const sem = JSON.parse(lumen_semantics(c.source, r.state));
    const ord = sem.nodes.filter((n) => n.actions.length > 0).map((n) => n.id);
    if (!ord.length) continue;
    const t = K(c.source, r.state, 'Tab');
    for (const key of ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight']) {
      const k = K(c.source, t.state, key);
      if (k.handled && !ord.includes(k.focus)) badF.push(`${c.name}:${key}:${k.focus}`);
      if (!k.handled && k.focus !== t.focus) badF.push(`${c.name}:${key}:unchanged`);
      if (strip(k.boxes) !== strip(r.boxes)) badF.push(`${c.name}:${key}:geom`);
      if (k.handled) nfArrow += 1;
    }
  }
  const c5 = corpus.find((c) => c.name === '05_dialog');
  const c5r = K(c5.source, 'focus=cancel', 'ArrowRight');
  (badF.length === 0 && c5r.handled && c5r.focus === 'ok')
    ? ok(`48f 12 屏语料：方向键焦点不越出可聚焦集合且几何不改（${nfArrow} 次真移动）；05_dialog cancel→Right=ok`)
    : bad(`48f 语料问题：${badF.slice(0, 4).join(' / ')} c5=${c5r.handled}/${c5r.focus}`);
}

// ===== 49) M2-BI：悬停态（hover 段 v8 + 第 39 盒字段 hv + 两侧 1px #94a3b8 悬停环）=====
//
// 口径：hover 是一段状态（与 focus 同族，库不归一、原样保留）；可悬停 == 可聚焦 == 语义 actions 非空
// （单一真源）；hv 是纯视图位（不改几何/不改 fo）；两侧后端固件同源（常量/顺序）。
{
  const D = (src, st) => JSON.parse(lumen_dispatch(src, st, -9, -9));
  const I = (src, st, t, txt) => JSON.parse(lumen_input(src, st, t, txt));
  const K = (src, st, k) => JSON.parse(lumen_key(src, st, k));
  const ctr = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8'));
  const v = lumen_version();
  const SRC = [
    'Column { id: "root", spacing: 6, padding: 12 }',
    'Text { id: "title", parent_id: "root", text: "表单" }',
    'Button { id: "go", parent_id: "root", label: "去", variant: Ghost, on_tap: "hide:hint" }',
    'Button { id: "dead", parent_id: "root", label: "哑", variant: Ghost }',
    'Button { id: "off", parent_id: "root", label: "禁", variant: Ghost, enabled: false, on_tap: "hide:hint" }',
    'Button { id: "busy", parent_id: "root", label: "忙", variant: Ghost, loading: true, on_tap: "hide:hint" }',
    'Checkbox { id: "cb", parent_id: "root", label: "同意" }',
    'Tabs { id: "tabs", parent_id: "root" }',
    'Button { id: "t1", parent_id: "tabs", label: "甲" }',
    'TextField { id: "name", parent_id: "root", placeholder: "姓名" }',
    'Text { id: "hint", parent_id: "root", text: "提示" }',
  ].join('\n');
  const r0 = JSON.parse(lumen_render(SRC));
  const st0 = r0.state;
  const hvIds = (bs) => bs.filter((b) => b.hv === true).map((b) => b.id).join(',');
  const foIds = (bs) => bs.filter((b) => b.fo === true).map((b) => b.id).join(',');
  const stripFH = (bs) => JSON.stringify(bs.map(({ fo, hv, ...rest }) => rest));

  // 49a 契约 1.45.0：41 字段末位 shape（pr 后）、模板含 pr,shape、dispatchRules 53（含 hover 两条）、keyRules 10、13 导出
  const k0 = K(SRC, st0, 'Tab');
  const boxKeys = Object.keys(r0.boxes[0]);
  const hasHoverRules = ctr.dispatchRules.filter((r) => r.includes('hover') && r.includes('hv')).length >= 1;
  (ctr.apiVersion === '1.45.0' && ctr.apiVersion === v && ctr.exports.length === 13
   && boxKeys.length === 41 && boxKeys[boxKeys.length - 5] === 'barH'
   && boxKeys[boxKeys.length - 4] === 'fo' && boxKeys[boxKeys.length - 3] === 'hv' && boxKeys[boxKeys.length - 2] === 'pr' && boxKeys[boxKeys.length - 1] === 'shape'
   && ctr.renderShape.boxes.includes('bar,barY,barH,fo,hv,pr,shape}')
   && ctr.dispatchRules.length === 53 && hasHoverRules && (ctr.keyRules || []).length === 10)
    ? ok('49a 契约 1.45.0：盒 41 字段末位 shape（pr 后）、模板含 pr/shape、dispatchRules 53（含 hover 两条）、keyRules 10 / 13 导出')
    : bad(`49a 契约不对：ver=${ctr.apiVersion}/${v} keys=${boxKeys.length}:${boxKeys.slice(-5)} rules=${ctr.dispatchRules.length} kr=${(ctr.keyRules || []).length}`);

  // 49b 投影：render 全 false；dispatch hover=<id> 唯一 hv 且 == id；禁用/加载/无动作/Text/不存在/被隐藏 一个都不标
  const hGo = D(SRC, 'disabled=off;hover=go');
  const bad49b = [];
  if (!r0.boxes.every((b) => b.hv === false)) bad49b.push('render');
  if (hvIds(hGo.boxes) !== 'go') bad49b.push(`go:${hvIds(hGo.boxes)}`);
  for (const [st, want] of [
    ['disabled=off;hover=cb', 'cb'], ['disabled=off;hover=t1', 't1'], ['disabled=off;hover=name', 'name'],
    ['disabled=off;hover=off', ''], ['disabled=off;hover=busy', ''], ['disabled=off;hover=dead', ''],
    ['disabled=off;hover=title', ''], ['disabled=off;hover=ghost', ''],
    ['disabled=off;hidden=go;hover=go', ''],
  ]) {
    const got = hvIds(D(SRC, st).boxes);
    if (got !== want) bad49b.push(`${st}:${got}`);
  }
  (bad49b.length === 0)
    ? ok('49b hv 投影：render 全 false；可悬停（go/cb/t1/name）唯一 hv；禁用/加载/无动作/Text/不存在/被隐藏的 hover 一个都不标')
    : bad(`49b hv 投影不对：${bad49b.slice(0, 5).join(' / ')}`);

  // 49c 保留与并行：dispatch/input/key 都保留 hover 段；key 归一后 hover 在 focus 前；fo 与 hv 可同盒也可分行
  const hIn = I(SRC, 'disabled=off;hover=go;focus=name', 'name', 'Ada');
  const hK = K(SRC, 'disabled=off;hover=go', 'Tab');
  const hK2 = K(SRC, 'disabled=off;hover=go;focus=cb', 'Tab');
  const hSame = D(SRC, 'disabled=off;focus=go;hover=go');
  const hDiff = D(SRC, 'disabled=off;focus=cb;hover=go');
  (hGo.state === 'disabled=off;hover=go'
   && hvIds(hIn.boxes) === 'go' && foIds(hIn.boxes) === 'name' && hIn.state.includes('hover=go')
   && hK.state === 'disabled=off;hover=go;focus=go' && hvIds(hK.boxes) === 'go' && hK.focus === 'go'
   && hK2.state === 'disabled=off;hover=go;focus=t1' && hvIds(hK2.boxes) === 'go'
   && hvIds(hSame.boxes) === 'go' && foIds(hSame.boxes) === 'go'
   && hvIds(hDiff.boxes) === 'go' && foIds(hDiff.boxes) === 'cb')
    ? ok('49c 保留与并行：dispatch/input/key 都保留 hover 段；key 归一后 hover 在 focus 前（hover=go;focus=go）；fo/hv 同盒与分行均可')
    : bad(`49c 保留不对：d=${hGo.state} in=${hIn.state} k=${hK.state} k2=${hK2.state} same=${foIds(hSame.boxes)}/${hvIds(hSame.boxes)} diff=${foIds(hDiff.boxes)}/${hvIds(hDiff.boxes)}`);

  // 49d 纯视图位：剥掉 fo/hv 后与 render 逐字节相同（不改几何/其他字段）；语义 focused 不因 hover 变化、节点无 hv 键
  const hCb = D(SRC, 'disabled=off;hover=cb');
  const sem = JSON.parse(lumen_semantics(SRC, 'disabled=off;hover=cb'));
  const semNoHv = sem.nodes.every((n) => !('hv' in n) && !('hovered' in n));
  (stripFH(hCb.boxes) === stripFH(r0.boxes) && stripFH(hGo.boxes) === stripFH(r0.boxes)
   && semNoHv && sem.nodes.every((n) => n.focused === false))
    ? ok('49d hv 纯视图位：剥掉 fo/hv 后与 render 逐字节相同；语义节点无 hv/hovered 键、focused 不因 hover 变化')
    : bad(`49d 不纯：cb=${stripFH(hCb.boxes) === stripFH(r0.boxes)} go=${stripFH(hGo.boxes) === stripFH(r0.boxes)} semNoHv=${semNoHv}`);

  // 49e 两侧绘制同源：JS/PIL 的 HOVER_RING 同 RGB、HOVER_W 同 1、drawHover/paint_hover 存在，且悬停环画在焦点环之前
  const cvs = readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8');
  const pl = readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8');
  const jm = cvs.match(/HOVER_RING = '#([0-9a-f]{6})', HOVER_W = (\d+)/);
  const pm = pl.match(/HOVER_RING = \((\d+), (\d+), (\d+)\)\r?\nHOVER_W = (\d+)/);
  const jrgb = jm ? [0, 2, 4].map((i) => parseInt(jm[1].slice(i, i + 2), 16)) : [];
  const prgb = pm ? [Number(pm[1]), Number(pm[2]), Number(pm[3])] : [];
  const cOk = !!jm && jm[2] === '1' && cvs.includes('function drawHover(ctx, b)') && cvs.includes('if (b.hv !== true || b.vis === false) return;')
    && /boxes\.forEach\(b => drawHover\(ctx, b\)\);[\s\S]{0,200}boxes\.forEach\(b => drawFocus\(ctx, b\)\);\s*overlayTabs/.test(cvs);
  const pOk = !!pm && pm[4] === '1' && pl.includes('def paint_hover') && pl.includes('b.get("hv") is not True')
    && /paint_hover\(img, boxes, b, W, H\)[\s\S]{0,600}paint_focus\(img, boxes, b, W, H\)[\s\S]{0,400}# M2-BA/.test(pl);
  const sameRgb = jrgb.length === 3 && prgb.length === 3 && jrgb.every((x, i) => x === prgb[i]);
  (cOk && pOk && sameRgb)
    ? ok(`49e 两侧绘制同源：HOVER_RING=${jrgb.join(',')} 同 RGB、HOVER_W=1；drawHover/paint_hover 存在且序在焦点环之前`)
    : bad(`49e 绘制同源不对：canvas=${cOk} pillow=${pOk} jrgb=${jrgb.join(',')} prgb=${prgb.join(',')}`);

  // 49f 12 屏语料：render 全 hv=false；每屏首个可聚焦 id 作 hover → 恰好一个 hv==它；几何剥 fo/hv 不变
  const bad49f = [];
  let nHvScreen = 0;
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    if (!r.boxes.every((b) => b.hv === false)) bad49f.push(`${c.name}:render`);
    const semC = JSON.parse(lumen_semantics(c.source, r.state));
    const ord = semC.nodes.filter((n) => n.actions.length > 0).map((n) => n.id);
    if (!ord.length) continue;
    const stH = r.state ? `${r.state};hover=${ord[0]}` : `hover=${ord[0]}`;
    const d = D(c.source, stH);
    if (hvIds(d.boxes) !== ord[0]) bad49f.push(`${c.name}:hv=${hvIds(d.boxes)}`);
    if (stripFH(d.boxes) !== stripFH(r.boxes)) bad49f.push(`${c.name}:geom`);
    nHvScreen += 1;
  }
  (bad49f.length === 0 && nHvScreen >= 8)
    ? ok(`49f 12 屏语料：render 全 hv=false；${nHvScreen} 屏 hover=首个可聚焦 id 恰好唯一 hv 且几何剥 fo/hv 不变`)
    : bad(`49f 语料问题：${bad49f.slice(0, 4).join(' / ')}`);
}

// ===== 50) M2-BJ：按下态（press 段 v9 + 第 40 盒字段 pr + 两侧 2px #475569 按下环）=====
//
// 口径：press 是一段状态（与 focus/hover 同族，库不归一、原样保留）；可按下 == 可悬停 == 可聚焦 == 语义 actions 非空
// （单一真源）；pr 是纯视图位（不改几何/不改 fo/hv）；两侧后端固件同源（常量/顺序：悬停 → 按下 → 焦点）。
{
  const D = (src, st) => JSON.parse(lumen_dispatch(src, st, -9, -9));
  const I = (src, st, t, txt) => JSON.parse(lumen_input(src, st, t, txt));
  const K = (src, st, k) => JSON.parse(lumen_key(src, st, k));
  const ctr = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8'));
  const v = lumen_version();
  const SRC = [
    'Column { id: "root", spacing: 6, padding: 12 }',
    'Text { id: "title", parent_id: "root", text: "表单" }',
    'Button { id: "go", parent_id: "root", label: "去", variant: Ghost, on_tap: "hide:hint" }',
    'Button { id: "dead", parent_id: "root", label: "哑", variant: Ghost }',
    'Button { id: "off", parent_id: "root", label: "禁", variant: Ghost, enabled: false, on_tap: "hide:hint" }',
    'Button { id: "busy", parent_id: "root", label: "忙", variant: Ghost, loading: true, on_tap: "hide:hint" }',
    'Checkbox { id: "cb", parent_id: "root", label: "同意" }',
    'Tabs { id: "tabs", parent_id: "root" }',
    'Button { id: "t1", parent_id: "tabs", label: "甲" }',
    'TextField { id: "name", parent_id: "root", placeholder: "姓名" }',
    'Text { id: "hint", parent_id: "root", text: "提示" }',
  ].join('\n');
  const r0 = JSON.parse(lumen_render(SRC));
  const st0 = r0.state;
  const hvIds = (bs) => bs.filter((b) => b.hv === true).map((b) => b.id).join(',');
  const prIds = (bs) => bs.filter((b) => b.pr === true).map((b) => b.id).join(',');
  const foIds = (bs) => bs.filter((b) => b.fo === true).map((b) => b.id).join(',');
  const stripFHP = (bs) => JSON.stringify(bs.map(({ fo, hv, pr, ...rest }) => rest));

  // 50a 契约 1.45.0：41 字段末位 shape（pr 后）、模板含 pr,shape、dispatchRules 53（press 两条）、keyRules 10、13 导出
  const k0 = K(SRC, st0, 'Tab');
  const boxKeys = Object.keys(r0.boxes[0]);
  const hasPressRules = ctr.dispatchRules.filter((r) => r.includes('press') && r.includes('pr')).length >= 1;
  (ctr.apiVersion === '1.45.0' && ctr.apiVersion === v && ctr.exports.length === 13
   && boxKeys.length === 41 && boxKeys[boxKeys.length - 5] === 'barH'
   && boxKeys[boxKeys.length - 4] === 'fo' && boxKeys[boxKeys.length - 3] === 'hv' && boxKeys[boxKeys.length - 2] === 'pr' && boxKeys[boxKeys.length - 1] === 'shape'
   && ctr.renderShape.boxes.includes('bar,barY,barH,fo,hv,pr,shape}')
   && ctr.dispatchRules.length === 53 && hasPressRules && (ctr.keyRules || []).length === 10)
    ? ok('50a 契约 1.45.0：盒 41 字段末位 shape（pr 后）、模板含 pr/shape、dispatchRules 53（含 press 两条）、keyRules 10 / 13 导出')
    : bad(`50a 契约不对：ver=${ctr.apiVersion}/${v} keys=${boxKeys.length}:${boxKeys.slice(-5)} rules=${ctr.dispatchRules.length} kr=${(ctr.keyRules || []).length}`);

  // 50b 投影：render 全 false；dispatch press=<id> 唯一 pr 且 == id；禁用/加载/无动作/Text/不存在/被隐藏 一个都不标；hover 与 press 并行
  const pGo = D(SRC, 'disabled=off;press=go');
  const bad50b = [];
  if (!r0.boxes.every((b) => b.pr === false)) bad50b.push('render');
  if (prIds(pGo.boxes) !== 'go') bad50b.push(`go:${prIds(pGo.boxes)}`);
  for (const [st, want] of [
    ['disabled=off;press=cb', 'cb'], ['disabled=off;press=t1', 't1'], ['disabled=off;press=name', 'name'],
    ['disabled=off;press=off', ''], ['disabled=off;press=busy', ''], ['disabled=off;press=dead', ''],
    ['disabled=off;press=title', ''], ['disabled=off;press=ghost', ''],
    ['disabled=off;hidden=go;press=go', ''],
  ]) {
    const got = prIds(D(SRC, st).boxes);
    if (got !== want) bad50b.push(`${st}:${got}`);
  }
  const pMix = D(SRC, 'disabled=off;hover=cb;press=go');
  if (hvIds(pMix.boxes) !== 'cb' || prIds(pMix.boxes) !== 'go') bad50b.push(`mix:${hvIds(pMix.boxes)}/${prIds(pMix.boxes)}`);
  const pBoth = D(SRC, 'disabled=off;hover=go;press=go');
  if (hvIds(pBoth.boxes) !== 'go' || prIds(pBoth.boxes) !== 'go') bad50b.push(`both:${hvIds(pBoth.boxes)}/${prIds(pBoth.boxes)}`);
  (bad50b.length === 0)
    ? ok('50b pr 投影：render 全 false；可按下（go/cb/t1/name）唯一 pr；禁用/加载/无动作/Text/不存在/被隐藏的 press 一个都不标；hover/press 可同盒或分行')
    : bad(`50b pr 投影不对：${bad50b.slice(0, 5).join(' / ')}`);

  // 50c 保留与并行：dispatch/input/key 都保留 press 段；key 归一后 hover → press → focus；fo/hv/pr 可同盒也可分行
  const pIn = I(SRC, 'disabled=off;press=go;focus=name', 'name', 'Ada');
  const pK = K(SRC, 'disabled=off;hover=go;press=go', 'Tab');
  const pK2 = K(SRC, 'disabled=off;hover=go;press=go;focus=cb', 'Tab');
  const pSame = D(SRC, 'disabled=off;focus=go;hover=go;press=go');
  const pDiff = D(SRC, 'disabled=off;focus=cb;hover=name;press=go');
  (pGo.state === 'disabled=off;press=go'
   && prIds(pIn.boxes) === 'go' && foIds(pIn.boxes) === 'name' && pIn.state.includes('press=go')
   && pK.state === 'disabled=off;hover=go;press=go;focus=go' && prIds(pK.boxes) === 'go' && hvIds(pK.boxes) === 'go' && pK.focus === 'go'
   && pK2.state === 'disabled=off;hover=go;press=go;focus=t1' && prIds(pK2.boxes) === 'go'
   && foIds(pSame.boxes) === 'go' && hvIds(pSame.boxes) === 'go' && prIds(pSame.boxes) === 'go'
   && foIds(pDiff.boxes) === 'cb' && hvIds(pDiff.boxes) === 'name' && prIds(pDiff.boxes) === 'go')
    ? ok('50c 保留与并行：dispatch/input/key 都保留 press 段；key 归一后 hover=go;press=go;focus=go；fo/hv/pr 同盒与分行均可')
    : bad(`50c 保留不对：d=${pGo.state} in=${pIn.state} k=${pK.state} k2=${pK2.state} same=${foIds(pSame.boxes)}/${hvIds(pSame.boxes)}/${prIds(pSame.boxes)} diff=${foIds(pDiff.boxes)}/${hvIds(pDiff.boxes)}/${prIds(pDiff.boxes)}`);

  // 50d 纯视图位：剥掉 fo/hv/pr 后与 render 逐字节相同（不改几何/其他字段）；语义 focused 不因 press 变化、节点无 pr/pressed 键
  const pCb = D(SRC, 'disabled=off;press=cb');
  const sem = JSON.parse(lumen_semantics(SRC, 'disabled=off;press=cb'));
  const semNoPr = sem.nodes.every((n) => !('pr' in n) && !('pressed' in n));
  (stripFHP(pCb.boxes) === stripFHP(r0.boxes) && stripFHP(pGo.boxes) === stripFHP(r0.boxes)
   && semNoPr && sem.nodes.every((n) => n.focused === false))
    ? ok('50d pr 纯视图位：剥掉 fo/hv/pr 后与 render 逐字节相同；语义节点无 pr/pressed 键、focused 不因 press 变化')
    : bad(`50d 不纯：cb=${stripFHP(pCb.boxes) === stripFHP(r0.boxes)} go=${stripFHP(pGo.boxes) === stripFHP(r0.boxes)} semNoPr=${semNoPr}`);

  // 50e 两侧绘制同源：JS/PIL 的 PRESS_RING 同 RGB、PRESS_W 同 2、drawPress/paint_press 存在，且序在悬停环之后、焦点环之前
  const cvs = readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8');
  const pl = readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8');
  const jm = cvs.match(/PRESS_RING = '#([0-9a-f]{6})', PRESS_W = (\d+)/);
  const pm = pl.match(/PRESS_RING = \((\d+), (\d+), (\d+)\)\r?\nPRESS_W = (\d+)/);
  const jrgb = jm ? [0, 2, 4].map((i) => parseInt(jm[1].slice(i, i + 2), 16)) : [];
  const prgb = pm ? [Number(pm[1]), Number(pm[2]), Number(pm[3])] : [];
  const cOk = !!jm && jm[2] === '2' && cvs.includes('function drawPress(ctx, b)') && cvs.includes('if (b.pr !== true || b.vis === false) return;')
    && /boxes\.forEach\(b => drawHover\(ctx, b\)\);\s*boxes\.forEach\(b => drawPress\(ctx, b\)\);\s*boxes\.forEach\(b => drawFocus\(ctx, b\)\);\s*overlayTabs/.test(cvs);
  const pOk = !!pm && pm[4] === '2' && pl.includes('def paint_press') && pl.includes('b.get("pr") is not True')
    && /paint_hover\(img, boxes, b, W, H\)[\s\S]{0,300}paint_press\(img, boxes, b, W, H\)[\s\S]{0,300}paint_focus\(img, boxes, b, W, H\)[\s\S]{0,400}# M2-BA/.test(pl);
  const sameRgb = jrgb.length === 3 && prgb.length === 3 && jrgb.every((x, i) => x === prgb[i]);
  (cOk && pOk && sameRgb)
    ? ok(`50e 两侧绘制同源：PRESS_RING=${jrgb.join(',')} 同 RGB、PRESS_W=2；drawPress/paint_press 存在且序在悬停环之后、焦点环之前`)
    : bad(`50e 绘制同源不对：canvas=${cOk} pillow=${pOk} jrgb=${jrgb.join(',')} prgb=${prgb.join(',')}`);

  // 50f 12 屏语料：render 全 pr=false；每屏首个可聚焦 id 作 press → 恰好一个 pr==它；几何剥 fo/hv/pr 不变
  const bad50f = [];
  let nPrScreen = 0;
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    if (!r.boxes.every((b) => b.pr === false)) bad50f.push(`${c.name}:render`);
    const semC = JSON.parse(lumen_semantics(c.source, r.state));
    const ord = semC.nodes.filter((n) => n.actions.length > 0).map((n) => n.id);
    if (!ord.length) continue;
    const stP = r.state ? `${r.state};press=${ord[0]}` : `press=${ord[0]}`;
    const d = D(c.source, stP);
    if (prIds(d.boxes) !== ord[0]) bad50f.push(`${c.name}:pr=${prIds(d.boxes)}`);
    if (stripFHP(d.boxes) !== stripFHP(r.boxes)) bad50f.push(`${c.name}:geom`);
    nPrScreen += 1;
  }
  (bad50f.length === 0 && nPrScreen >= 8)
    ? ok(`50f 12 屏语料：render 全 pr=false；${nPrScreen} 屏 press=首个可聚焦 id 恰好唯一 pr 且几何剥 fo/hv/pr 不变`)
    : bad(`50f 语料问题：${bad50f.slice(0, 4).join(' / ')}`);
}

// ===== 51) M2-BL：图形件颜色落地（Divider.color / Icon.color → Box.ink → 两侧绘制）=====
//
// 口径：schema 里早已声明的 color 字段（KColor）由 layout 的 ink_of 折成 #rrggbb 放进第 17 字段 ink；
// 本段只把 Divider/Icon 两个绘制消费者接上（显式 color → ink；没写空串 → 旧回退色），不改几何/状态/语义。
{
  const D = (src, st) => JSON.parse(lumen_dispatch(src, st, -9, -9));
  const ctr = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8'));
  const v = lumen_version();
  const SRC = [
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Divider { id: "div", parent_id: "root", thickness: 2, width: Px(120), color: Named("error") }',
    'Icon { id: "ic", parent_id: "root", size: 24, color: Rgb(37, 99, 235) }',
    'Divider { id: "hex", parent_id: "root", thickness: 2, width: Px(120), color: "#123456" }',
    'Divider { id: "plain", parent_id: "root", thickness: 2, width: Px(120) }',
    'Icon { id: "ic_plain", parent_id: "root", size: 24 }',
    'Text { id: "t", parent_id: "root", text: "x", color: Named("primary") }',
  ].join('\n');
  const PLAIN = [
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Divider { id: "div", parent_id: "root", thickness: 2, width: Px(120) }',
    'Icon { id: "ic", parent_id: "root", size: 24 }',
    'Divider { id: "hex", parent_id: "root", thickness: 2, width: Px(120) }',
    'Divider { id: "plain", parent_id: "root", thickness: 2, width: Px(120) }',
    'Icon { id: "ic_plain", parent_id: "root", size: 24 }',
    'Text { id: "t", parent_id: "root", text: "x" }',
  ].join('\n');
  const r0 = JSON.parse(lumen_render(SRC));
  const rp = JSON.parse(lumen_render(PLAIN));
  const inkOf = (r, id) => (r.boxes.find((b) => b.id === id) || {}).ink;
  const stripInk = (bs) => JSON.stringify(bs.map(({ ink, ...rest }) => rest));

  // 51a 契约 1.45.0：41 字段尾 barH/fo/hv/pr/shape、模板含 pr,shape、53 规则（Item 37 扩 Divider/Icon ink）、keyRules 10、13 导出
  const boxKeys = Object.keys(r0.boxes[0]);
  const hasInkRule = ctr.dispatchRules.some((r) => r.includes('Divider') && r.includes('Icon') && r.includes('ink'));
  (ctr.apiVersion === '1.45.0' && ctr.apiVersion === v && ctr.exports.length === 13
   && boxKeys.length === 41 && boxKeys[boxKeys.length - 5] === 'barH'
   && boxKeys[boxKeys.length - 4] === 'fo' && boxKeys[boxKeys.length - 3] === 'hv' && boxKeys[boxKeys.length - 2] === 'pr' && boxKeys[boxKeys.length - 1] === 'shape'
   && ctr.renderShape.boxes.includes('bar,barY,barH,fo,hv,pr,shape}')
   && ctr.dispatchRules.length === 53 && hasInkRule && (ctr.keyRules || []).length === 10)
    ? ok('51a 契约 1.45.0：盒 41 字段末位 shape（pr 后）、模板含 pr/shape、dispatchRules 53（第 37 条扩 Divider/Icon ink）、keyRules 10 / 13 导出')
    : bad(`51a 契约不对：ver=${ctr.apiVersion}/${v} keys=${boxKeys.length}:${boxKeys.slice(-5)} rules=${ctr.dispatchRules.length} inkRule=${hasInkRule} kr=${(ctr.keyRules || []).length}`);

  // 51b ink 投影：Divider/Icon 的 Named/Rgb/#hex color 精确折 #rrggbb；无 color 为空；Text ink 不受影响
  const inkOk = inkOf(r0, 'div') === '#dc2626' && inkOf(r0, 'ic') === '#2563eb'
    && inkOf(r0, 'hex') === '#123456' && inkOf(r0, 'plain') === '' && inkOf(r0, 'ic_plain') === ''
    && inkOf(r0, 't') === '#2563eb' && String(r0.version) === '1.45.0';
  inkOk
    ? ok('51b ink 投影：Divider Named(error)=#dc2626 / Icon Rgb(37,99,235)=#2563eb / #123456 / 无 color 空串；Text primary 仍是 #2563eb')
    : bad(`51b ink 投影不对：div=${inkOf(r0,'div')} ic=${inkOf(r0,'ic')} hex=${inkOf(r0,'hex')} plain=${inkOf(r0,'plain')} icp=${inkOf(r0,'ic_plain')} t=${inkOf(r0,'t')} ver=${r0.version}`);

  // 51c 两侧绘制同源：JS Divider/Icon 分支读 b.ink（回退 LINE/MUTED）；Pillow 读 rgb_of(b.get("ink"), BORDER/MUTED)
  const cvs = readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8');
  const pl = readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8');
  const cOk = cvs.includes('ctx.fillStyle = b.ink || LINE;')
    && cvs.includes('rr(ctx, x, y, w, h, 6 * S, b.ink || MUTED);');
  const pOk = pl.includes('d.rectangle(r, fill=rgb_of(b.get("ink"), BORDER))')
    && pl.includes('rounded(d, r, 6 * SCALE, fill=rgb_of(b.get("ink"), MUTED))');
  (cOk && pOk)
    ? ok('51c 两侧绘制同源：JS Divider/Icon 读 b.ink（回退 LINE/MUTED）；Pillow 读 rgb_of(b.get("ink"), BORDER/MUTED)')
    : bad(`51c 绘制同源不对：canvas=${cOk} pillow=${pOk}`);

  // 51d 纯绘制位：有/无 color 盒表剥 ink 后逐字节相同；语义树不受颜色影响；12 屏 Divider ink 空 / 无 Icon
  const semA = lumen_semantics(SRC, r0.state);
  const semB = lumen_semantics(PLAIN, rp.state);
  const bad51d = [];
  if (stripInk(r0.boxes) !== stripInk(rp.boxes)) bad51d.push('geom');
  if (semA !== semB) bad51d.push('semantics');
  let nDiv = 0;
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    if (r.boxes.some((b) => b.kind === 'Icon')) bad51d.push(`${c.name}:icon`);
    for (const b of r.boxes) {
      if (b.kind === 'Divider') {
        nDiv += 1;
        if (b.ink !== '') bad51d.push(`${c.name}:${b.id}:${b.ink}`);
      }
    }
  }
  (bad51d.length === 0 && nDiv >= 5)
    ? ok(`51d 纯绘制位：有/无 color 剥 ink 后盒表逐字节相同；语义树一致；12 屏 ${nDiv} 个 Divider ink 全空、无 Icon`)
    : bad(`51d 不纯：${bad51d.slice(0, 4).join(' / ')} nDiv=${nDiv}`);
}

// ============================================================================
// 52) M2-BM：`Avatar.shape` 落地（Circle/Rounded/Square → 第 41 盒字段 shape → 两侧绘制）
//
// 口径：schema 里早已声明的 `Avatar.shape`（shape3）由 layout 的 shape_of 折成小写
// circle|rounded|square 放进第 41 字段 shape（空串=没写=既有椭圆，E89）；两侧绘制读它画三态；
// 不改几何/状态/语义/命中/焦点/键盘，不改 12 屏语料。
// ============================================================================
{
  const D = (src, st) => JSON.parse(lumen_dispatch(src, st, -9, -9));
  const ctr = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8'));
  const v = lumen_version();
  const SRC = [
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Avatar { id: "av_none", parent_id: "root", src: "a.png", size: 64 }',
    'Avatar { id: "av_circle", parent_id: "root", src: "b.png", size: 64, shape: Circle }',
    'Avatar { id: "av_round", parent_id: "root", src: "c.png", size: 64, shape: Rounded }',
    'Avatar { id: "av_square", parent_id: "root", src: "d.png", size: 64, shape: Square }',
    'Image { id: "im", parent_id: "root", src: "e.png", width: Px(32), height: Px(32) }',
  ].join('\n');
  const NONE = [
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Avatar { id: "av_none", parent_id: "root", src: "a.png", size: 64 }',
    'Avatar { id: "av_circle", parent_id: "root", src: "b.png", size: 64 }',
    'Avatar { id: "av_round", parent_id: "root", src: "c.png", size: 64 }',
    'Avatar { id: "av_square", parent_id: "root", src: "d.png", size: 64 }',
    'Image { id: "im", parent_id: "root", src: "e.png", width: Px(32), height: Px(32) }',
  ].join('\n');
  const r0 = JSON.parse(lumen_render(SRC));
  const rn = JSON.parse(lumen_render(NONE));
  const shOf = (r, id) => (r.boxes.find((b) => b.id === id) || {}).shape;

  // 52a 契约 1.45.0：41 字段尾 barH/fo/hv/pr/shape、模板含 pr,shape、53 规则（含 Avatar.shape 说明）、keyRules 10、13 导出
  const boxKeys = Object.keys(r0.boxes[0]);
  const hasShapeRule = ctr.dispatchRules.some((r) => r.includes('Avatar.shape') && r.includes('shape'));
  (ctr.apiVersion === '1.45.0' && ctr.apiVersion === v && ctr.exports.length === 13
   && boxKeys.length === 41 && boxKeys[boxKeys.length - 5] === 'barH'
   && boxKeys[boxKeys.length - 4] === 'fo' && boxKeys[boxKeys.length - 3] === 'hv'
   && boxKeys[boxKeys.length - 2] === 'pr' && boxKeys[boxKeys.length - 1] === 'shape'
   && ctr.renderShape.boxes.includes('bar,barY,barH,fo,hv,pr,shape}')
   && ctr.renderShape.boxes.includes('第 41 个字段 `shape`')
   && ctr.dispatchRules.length === 53 && hasShapeRule && (ctr.keyRules || []).length === 10)
    ? ok('52a 契约 1.45.0：盒 41 字段末位 shape（pr 后）、模板含 pr,shape、dispatchRules 53（含 Avatar.shape 说明）、keyRules 10 / 13 导出')
    : bad(`52a 契约不对：ver=${ctr.apiVersion}/${v} keys=${boxKeys.length}:${boxKeys.slice(-5)} rules=${ctr.dispatchRules.length} shapeRule=${hasShapeRule} kr=${(ctr.keyRules || []).length}`);

  // 52b shape 投影：四态精确；非 Avatar 空；小写/越域 E1b 拒；Image 写 shape E1a 拒
  const badShape = JSON.parse(lumen_check('Avatar { id: "a", shape: Circle2 }'));
  const badLower = JSON.parse(lumen_check('Avatar { id: "a", shape: circle }'));
  const badKind = JSON.parse(lumen_check('Image { id: "i", shape: Square }'));
  const gateOk = badShape.rejected === 1 && badShape.diags.some((d) => d.code === 'E1b')
    && badLower.rejected === 1 && badLower.diags.some((d) => d.code === 'E1b')
    && badKind.rejected === 1 && badKind.diags.some((d) => d.code === 'E1a');
  const shOk = shOf(r0, 'av_none') === '' && shOf(r0, 'av_circle') === 'circle'
    && shOf(r0, 'av_round') === 'rounded' && shOf(r0, 'av_square') === 'square'
    && shOf(r0, 'im') === '' && shOf(r0, 'root') === ''
    && String(r0.version) === '1.45.0';
  (shOk && gateOk)
    ? ok('52b Avatar.shape 四态投影：不写空串 / Circle=circle / Rounded=rounded / Square=square；非 Avatar 恒空；非法写法 E1b、Image 写 shape E1a')
    : bad(`52b shape 投影不对：none=${shOf(r0,'av_none')} circle=${shOf(r0,'av_circle')} round=${shOf(r0,'av_round')} square=${shOf(r0,'av_square')} im=${shOf(r0,'im')} gate=${JSON.stringify([badShape.rejected, badLower.rejected, badKind.rejected])} ver=${r0.version}`);

  // 52c 两侧绘制同源：JS/Pillow 的 Avatar 分支都读 shape，8*S / 8*SCALE、MUTED、三态都在，且无声明大写枚举
  const cvs = readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8');
  const pl = readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8');
  const jsStart = cvs.indexOf("case 'Avatar'");
  const jsEnd = cvs.indexOf("case 'Icon'", jsStart);
  const jsAv = jsStart >= 0 && jsEnd > jsStart ? cvs.slice(jsStart, jsEnd) : '';
  const pyStart = pl.indexOf('if k == "Avatar":');
  const pyEnd = pl.indexOf('if k == "Icon":', pyStart);
  const pyAv = pyStart >= 0 && pyEnd > pyStart ? pl.slice(pyStart, pyEnd) : '';
  const cOk = jsAv.includes("const avShape = b.shape || 'circle';")
    && jsAv.includes("if (avShape === 'square')")
    && jsAv.includes('ctx.fillStyle = MUTED; ctx.fillRect(x, y, w, h); return;')
    && jsAv.includes("if (avShape === 'rounded')")
    && jsAv.includes('rr(ctx, x, y, w, h, Math.min(8 * S, Math.min(w, h) / 2), MUTED); return;')
    && jsAv.includes('ellipsePath(ctx, x + w / 2, y + h / 2, w / 2, h / 2);')
    && !/Circle|Rounded|Square/.test(jsAv);
  const pOk = pyAv.includes('av_shape = b.get("shape") or "circle"')
    && pyAv.includes('if av_shape == "square":')
    && pyAv.includes('d.rectangle(r, fill=MUTED)')
    && pyAv.includes('elif av_shape == "rounded":')
    && pyAv.includes('rounded(d, r, min(8 * SCALE, min(w, h) // 2), fill=MUTED)')
    && pyAv.includes('d.ellipse(r, fill=MUTED)')
    && !/Circle|Rounded|Square/.test(pyAv);
  (cOk && pOk)
    ? ok('52c 两侧绘制同源：JS/Pillow Avatar 分支都读 shape（8*S / 8*SCALE、MUTED、circle/rounded/square 三态；无声明大写枚举）')
    : bad(`52c 绘制同源不对：canvas=${cOk} pillow=${pOk} jsBlock=${jsAv.length} pyBlock=${pyAv.length}`);

  // 52d 纯绘制位：四态剥 shape 后盒表逐字节相同；语义树一致且无 shape；dispatch 保留 shape；12 屏无 Avatar / shape 全空
  const stripShape = (bs) => JSON.stringify(bs.map(({ shape, ...rest }) => rest));
  const semA = lumen_semantics(SRC, r0.state);
  const semB = lumen_semantics(NONE, rn.state);
  const d0 = D(SRC, r0.state);
  const bad52d = [];
  if (stripShape(r0.boxes) !== stripShape(rn.boxes)) bad52d.push('geom');
  if (semA !== semB) bad52d.push('semantics');
  if (semA.includes('"shape"')) bad52d.push('sem-field');
  if (shOf(d0, 'av_round') !== 'rounded' || shOf(d0, 'av_square') !== 'square') bad52d.push('dispatch');
  let nBox = 0;
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    if (r.boxes.some((b) => b.kind === 'Avatar')) bad52d.push(`${c.name}:avatar`);
    for (const b of r.boxes) {
      nBox += 1;
      if (b.shape !== '') bad52d.push(`${c.name}:${b.id}:${b.shape}`);
    }
  }
  (bad52d.length === 0)
    ? ok(`52d 纯绘制位：四态剥 shape 后盒表逐字节相同；语义树一致且无 shape；dispatch 保留 shape；12 屏 ${nBox} 盒无 Avatar 且 shape 全空`)
    : bad(`52d 不纯：${bad52d.slice(0, 4).join(' / ')}`);
}

console.log(fail === 0 ? 'RESULT OK' : `RESULT FAIL errors=${fail}`);
process.exit(fail === 0 ? 0 : 2);






