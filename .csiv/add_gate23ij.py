# -*- coding: utf-8 -*-
"""23i / 23j：canvas 侧必须真读 b.tone（弱点审计，同 22g 的做法）。"""
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
s = io.open(P, encoding="utf-8").read()
assert "// 23h" in s and "23i" not in s

ANCHOR = "console.log(fail === 0 ? 'RESULT OK'"
BLOCK = r'''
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

'''
s = s.replace(ANCHOR, BLOCK + ANCHOR)
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("23i/23j 已插入")
