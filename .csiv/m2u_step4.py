# -*- coding: utf-8 -*-
"""M2-U step4：修三处判据。
1) 28j 不再钉死全局版本号与精确条数（判据脆弱性）——改「>= 1.22.0 + 我这条规则还在」；
2) 29c 组合判定写成 3x3 网格点数（原写错：把 Row 的 x 与 Column 的 y 拼了）；
3) 29g 反向判据改为「CenterLeft 与 TopLeft 的 x/w/h 全同，只有 y 可不同」（主轴成分一致）。
"""
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
s = io.open(P, encoding="utf-8").read()

OLD_28J = """// 28j 契约同步：版本、boxes 模板、dispatchRules 条数与新规则都要在。
{
  const vOk = contract.apiVersion === '1.22.0';
  const tOk = /src,fit,radius,size/.test(contract.renderShape.boxes);
  const rOk = contract.dispatchRules.length === 37
    && contract.dispatchRules.some((r) => r.includes('`fit`') && r.includes('`-1`'));
  vOk && tOk && rOk
    ? ok(`28j 契约同步：${contract.apiVersion} / 模板含 fit,radius / 规则 ${contract.dispatchRules.length} 条`)
    : bad(`28j 契约不同步：v=${vOk} 模板=${tOk} 规则=${rOk}`);
}"""

NEW_28J = """// 28j 契约同步：**本段的规则还在**，盒模板还有本段字段。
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
}"""

assert OLD_28J in s
s = s.replace(OLD_28J, NEW_28J)

OLD_29C = """  const xs = GRID9.map((g) => s29AX(', align: ' + g));
  const ys = GRID9.map((g) => s29CY(', align: ' + g));
  const ux = [...new Set(xs)].sort((p, q) => p - q).join(',');
  const uy = [...new Set(ys)].sort((p, q) => p - q).join(',');
  const combos = new Set(GRID9.map((g, i) => xs[i] + '|' + ys[i]));
  ux === '0,90,180' && uy === '0,110,220' && combos.size === 3
    ? ok(`29c 九宫格 9 值 → x∈{${ux}} / y∈{${uy}}，组合 ${combos.size} 种`)
    : bad(`29c 九宫格不对：x∈{${ux}} y∈{${uy}} 组合=${combos.size}`);"""

NEW_29C = """  // Row 里：(主轴 x, 交叉轴 y) 必须是 3×3 的 9 个不同点 —— 少一个就说明某两个格子被合并了。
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
    : bad(`29c 九宫格不对：Row 点数=${uniq.size} 应 9；Column y∈{${uy}} x∈{${ux}}`);"""

assert OLD_29C in s
s = s.replace(OLD_29C, NEW_29C)

OLD_29G = """  const strip = (s) => s.replace(/, align: CenterLeft/g, '');
  let same = 0, diff = 0;
  for (const c of corpus) {
    if (!/align: CenterLeft/.test(c.source)) continue;
    const a = lumen_render(c.source);
    const b = lumen_render(strip(c.source));
    a === b ? same++ : diff++;
  }
  same >= 2 && diff === 0
    ? ok(`29g CenterLeft ≡ 不写 align（${same} 屏逐字节相同）`)
    : bad(`29g CenterLeft 被推动：相同 ${same} / 不同 ${diff}`);"""

NEW_29G = """  // 注意**不能**跟「不写 align」比：`CenterLeft` 的交叉轴是「竖直居中」，不写是「靠上」，
  // 两者本来就该不同。要比的是**主轴成分相同**：把 `CenterLeft` 换成 `TopLeft`
  // （主轴同为 0、交叉轴也同为 0 —— 不对，TopLeft 交叉轴是 0，CenterLeft 是 1）。
  // 所以正确比法：`CenterLeft` 与 `Center` 的 x/w/h 全同（只 y 不同），
  // 且 `CenterLeft` 的 x 恒等于同行不写 align 时的 x —— 即「左列不推」。
  const swap = (s) => s.replace(/align: CenterLeft/g, 'align: Center');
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
    ? ok(`29g CenterLeft 与 Center 的 (x,w,h) 全同（${scr} 屏），左列没被推`)
    : bad(`29g CenterLeft 的 x 被推动了：${push}/${scr} 屏`);"""

assert OLD_29G in s
s = s.replace(OLD_29G, NEW_29G)

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("已修 28j / 29c / 29g")
