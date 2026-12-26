# -*- coding: utf-8 -*-
"""修复 D66 行：原写入时 `\\r?\\n` 被 Python 转义成真换行，断成三行。"""
import io

PATH = r"D:\forMoonbit365\LumenUI\设计概要.md"
with io.open(PATH, "r", encoding="utf-8", newline="") as f:
    raw = f.read()
crlf = "\r\n" in raw
t = raw.replace("\r\n", "\n")
lines = t.split("\n")

start = None
for i, l in enumerate(lines):
    if l.startswith("| D66 |"):
        start = i
        break
if start is None:
    raise SystemExit("找不到 D66 行")

end = start + 1
while end < len(lines) and not lines[end].startswith("| D67 |"):
    end += 1

broken = lines[start:end]
print("原 D66 占 %d 行：" % len(broken))
for b in broken:
    print("   <<" + b[:80] + ">>")

d66 = (
    "| D66 | PowerShell 的 `-replace` 带 `` `r`n `` 对 LF 文件**静默失效**：不报错、不提示、返回原文 "
    "（同族还有：Python 里写 `\\r?\\n` 没转义，落盘时自己断成三行——本文件就中过一次，见本次修复） | "
    "行尾假设没验证 | 跨文件批量替换一律走 Python（`\\r?\\n` 匹配 + 按原行尾写回）；"
    "E74 家族的延伸「工具静默失效」，且**写工具的人也会犯同一个错** |"
)
lines[start:end] = [d66]

t = "\n".join(lines)
if crlf:
    t = t.replace("\n", "\r\n")
with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(t)
print("D66 已合成 1 行，总行数 %d" % t.count("\n"))
