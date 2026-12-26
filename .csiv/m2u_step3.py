# -*- coding: utf-8 -*-
"""M2-U：给 check_api.mjs 注入第 29 段（29a-29j），插在 RESULT 之前。"""
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
SEG = r'''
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
  const xs = GRID9.map((g) => s29AX(', align: ' + g));
  const ys = GRID9.map((g) => s29CY(', align: ' + g));
  const ux = [...new Set(xs)].sort((p, q) => p - q).join(',');
  const uy = [...new Set(ys)].sort((p, q) => p - q).join(',');
  const combos = new Set(GRID9.map((g, i) => xs[i] + '|' + ys[i]));
  ux === '0,90,180' && uy === '0,110,220' && combos.size === 3
    ? ok(`29c 九宫格 9 值 → x∈{${ux}} / y∈{${uy}}，组合 ${combos.size} 种`)
    : bad(`29c 九宫格不对：x∈{${ux}} y∈{${uy}} 组合=${combos.size}`);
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
  const strip = (s) => s.replace(/, align: CenterLeft/g, '');
  let same = 0, diff = 0;
  for (const c of corpus) {
    if (!/align: CenterLeft/.test(c.source)) continue;
    const a = lumen_render(c.source);
    const b = lumen_render(strip(c.source));
    a === b ? same++ : diff++;
  }
  same >= 2 && diff === 0
    ? ok(`29g CenterLeft ≡ 不写 align（${same} 屏逐字节相同）`)
    : bad(`29g CenterLeft 被推动：相同 ${same} / 不同 ${diff}`);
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

// 29i 契约同步：1.23.0 / 盒仍 27 字段 / 38 条规则 / 第 38 条讲 align 与 free。
{
  const fields = contract.renderShape.boxes.match(/array<\{([^}]*)\}>/);
  const n = fields ? fields[1].split(',').length : -1;
  const r38 = contract.dispatchRules[37] || '';
  const vOk = contract.apiVersion === '1.23.0';
  const okAll = vOk && n === 27 && contract.dispatchRules.length === 38
    && r38.includes('align') && r38.includes('free');
  okAll
    ? ok(`29i 契约同步：${contract.apiVersion} / 盒 ${n} 字段 / 规则 ${contract.dispatchRules.length} 条`)
    : bad(`29i 契约不同步：v=${vOk} 字段=${n} 规则=${contract.dispatchRules.length} 38条=${r38.includes('align')}`);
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

'''
s = io.open(P, encoding="utf-8").read()
if "第 29 段" in s:
    raise SystemExit("已存在，跳过")
anchor = "console.log(fail === 0 ? 'RESULT OK'"
i = s.index(anchor)
s = s[:i] + SEG.lstrip("\n") + "\n" + s[i:]
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("已注入第 29 段，文件行数", len(s.splitlines()))
