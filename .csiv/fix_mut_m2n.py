# -*- coding: utf-8 -*-
"""M2-N 事故修复：
① 补门禁 22g —— canvas 侧进度比例必须读 b.prog（源码审计，弱判据但必要）；
② 修变异脚本 —— 每条变异前后都重建产物，否则跨变异会读到上一轮的变异产物，
   制造「假 CAUGHT」（MUT-7 批量跑 CAUGHT、单独跑 MISS，就是这么来的）。"""
import io

C = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
s = io.open(C, encoding="utf-8").read()
ANCHOR = "console.log(fail === 0 ? 'RESULT OK' : `RESULT FAIL errors=${fail}`);"
assert ANCHOR in s

BLOCK = r"""// 22g canvas 侧必须引用盒里的 `prog`。
//     为什么需要这条：`check_paint` 只验 Pillow 侧像素，canvas 侧（真渲染）若把比例写死，
//     live.html 上肉眼看仍然「对」——但 `value` 又变成没人读。这条是**源码审计**，
//     比像素判据弱（改个变量名就骗过去），但它是目前唯一能区分「读 prog」与「写死」的判据，
//     缺了它 MUT-7 就是 MISS（已实测：单独跑 canvas 写死 0.4，全部门禁绿）。
{
  const js = readFileSync(join(ROOT, 'assets/render/lumen_canvas.js'), 'utf8');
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

"""
s = s.replace(ANCHOR, BLOCK + ANCHOR, 1)
io.open(C, "w", encoding="utf-8", newline="\n").write(s)
print("22g 已插入")

# ---- 修变异脚本：变异前也 build ----
M = r"D:\forMoonbit365\LumenUI\.csiv\mut_m2n.py"
m = io.open(M, encoding="utf-8").read()
OLD = """        try:
            wr(path, mutated)"""
NEW = """        try:
            # 每条变异前重建一次：产物必须与当前源码一致，否则会读到上一条变异的残留，
            # 把「别人的红」记成「这条被抓到」（M2-N 实测过：MUT-7 批量 CAUGHT、单独 MISS）。
            if not build():
                print(f"[CRASH] MUT-{no} 基线重建失败")
                crash += 1
                continue
            wr(path, mutated)"""
assert OLD in m
m = m.replace(OLD, NEW, 1)
io.open(M, "w", encoding="utf-8", newline="\n").write(m)
print("mut_m2n.py 已加「变异前重建」")
