# -*- coding: utf-8 -*-
"""M2-L：把用例里的单引号字符串改成 MoonBit 的双引号字符串（内部双引号转义）。"""
import io
import re

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\m2l_wbtest.mbt"
src = io.open(P, encoding="utf-8").read()


def conv(m):
    inner = m.group(1)
    inner = inner.replace('\\', '\\\\') if False else inner  # 不动已有转义
    inner = inner.replace('"', '\\"')
    return '"' + inner + '"'


# 只处理单引号串（不含换行）；语料里的 \" 已由上面的双引号写法表达
out = re.sub(r"'([^'\n]*)'", conv, src)
io.open(P, "w", encoding="utf-8", newline="\n").write(out)
print("单引号串转换完成：", src.count("'"), "->", out.count("'"))
