# -*- coding: utf-8 -*-
"""M2-M：给所有 `: UiState = { ... }` 字面量补 `disabled` 字段。

推导规则（不猜，跟着同一块里的 `hidden:` 走）：
  块里 `hidden: st.hidden`     → `disabled: st.disabled`
  块里 `hidden: next_raw.hidden` → `disabled: next_raw.disabled`
  块里 `hidden: []`            → `disabled: []`
  块里 `hidden,`（简写）        → `disabled: []`
插在 `checked:` 行之后（保持字段顺序与结构体一致）。
"""
import io
import os
import re

LM = r"D:\forMoonbit365\LumenUI\probe\lumen-moon"

files = []
for root, dirs, fs in os.walk(LM):
    if ".mooncakes" in root or "_build" in root:
        continue
    for f in fs:
        if f.endswith(".mbt"):
            files.append(os.path.join(root, f))

total = 0
for p in files:
    lines = io.open(p, encoding="utf-8").read().split("\n")
    out = []
    i = 0
    changed = 0
    while i < len(lines):
        ln = lines[i]
        out.append(ln)
        # 进入一个 UiState 字面量块
        if re.search(r":\s*UiState\s*=\s*\{\s*$", ln) or re.search(r":\s*UiState\s*=\s*\{.+\}\s*$", ln):
            # 单行形式单独处理
            if ln.rstrip().endswith("}") and not ln.rstrip().endswith("{"):
                if "disabled:" not in ln and "checked:" in ln:
                    m = re.search(r"hidden:\s*(\w+)\.hidden", ln)
                    dis = f"{m.group(1)}.disabled" if m else "[]"
                    out[-1] = ln.replace("checked:", f"checked:", 1)
                    out[-1] = re.sub(r"(checked:\s*[^,}]+),", r"\1, disabled: " + dis + ",", out[-1], count=1)
                    changed += 1
                i += 1
                continue
            # 多行块：收集到 `}` 结束
            block = [ln]
            j = i + 1
            depth = ln.count("{") - ln.count("}")
            while j < len(lines) and depth > 0:
                block.append(lines[j])
                depth += lines[j].count("{") - lines[j].count("}")
                j += 1
            text = "\n".join(block)
            if "disabled:" not in text and "checked:" in text:
                m = re.search(r"hidden:\s*(\w+)\.hidden", text)
                if m:
                    dis = f"{m.group(1)}.disabled"
                elif re.search(r"hidden:\s*\[\]", text) or re.search(r"hidden,", text):
                    dis = "[]"
                else:
                    dis = "[]"
                # 在 checked: 行后插入，缩进跟 checked 行一致
                newblock = []
                for bl in block:
                    newblock.append(bl)
                    if re.match(r"\s*checked:", bl):
                        indent = re.match(r"(\s*)", bl).group(1)
                        newblock.append(f"{indent}disabled: {dis},")
                block = newblock
                changed += 1
            out.extend(block[1:])
            i = j
            continue
        i += 1
    if changed:
        io.open(p, "w", encoding="utf-8", newline="\n").write("\n".join(out))
        print(f"{os.path.relpath(p, LM)}: 补 {changed} 处")
        total += changed
print("共补", total, "处")
