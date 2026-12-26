# -*- coding: utf-8 -*-
"""M2-L：给所有 `: UiState = {` 字面量补上 checked / unknown 两个新字段。

原则：只补「缺的」，已经写了 checked 的块跳过；缩进按该块里 `value:` 那一行的缩进对齐。
"""
import io
import os
import re

LM = r"D:\forMoonbit365\LumenUI\probe\lumen-moon"

FILES = []
for root, dirs, files in os.walk(LM):
    if ".mooncakes" in root or "_build" in root:
        continue
    for f in files:
        if f.endswith(".mbt"):
            FILES.append(os.path.join(root, f))

total_blocks = 0
total_fixed = 0

for p in FILES:
    src = io.open(p, encoding="utf-8").read()
    lines = src.split("\n")
    out = []
    i = 0
    fixed_here = 0
    while i < len(lines):
        ln = lines[i]
        out.append(ln)
        m = re.search(r":\s*UiState\s*=\s*\{\s*$", ln)
        if m:
            total_blocks += 1
            # 找到这个块的结束（缩进回落到 `{` 那一行的缩进或更少）
            base_indent = len(ln) - len(ln.lstrip())
            j = i + 1
            value_indent = None
            has_checked = False
            end = None
            while j < len(lines):
                cur = lines[j]
                stripped = cur.strip()
                if stripped.startswith("}"):
                    indent = len(cur) - len(cur.lstrip())
                    if indent <= base_indent:
                        end = j
                        break
                if re.match(r"\s*value\s*:", cur) and value_indent is None:
                    value_indent = len(cur) - len(cur.lstrip())
                if "checked:" in cur:
                    has_checked = True
                j += 1
            if end is not None and not has_checked and value_indent is not None:
                pad = " " * value_indent
                # 把 i..end-1 原样吐出，然后插两行，再继续
                for k in range(i + 1, end):
                    out.append(lines[k])
                out.append(pad + "checked: [],")
                out.append(pad + "unknown: [],")
                out.append(lines[end])
                fixed_here += 1
                total_fixed += 1
                i = end + 1
                continue
        i += 1
    if fixed_here:
        io.open(p, "w", encoding="utf-8", newline="\n").write("\n".join(out))
        print(f"{os.path.relpath(p, LM)}: 补 {fixed_here} 处")

print(f"\n共 {total_blocks} 个 UiState 字面量，补了 {total_fixed} 处")
