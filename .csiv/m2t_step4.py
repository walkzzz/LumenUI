# -*- coding: utf-8 -*-
"""A93 删掉：`ListTile` 上写 `fit`/`radius` 会让 `check_file` 抛错（解析层就不过），
造不出声明 → 这条事实改到 `check_api` 第 28 段用真实语料断言（非 Image 盒 fit 恒空）。
教训同 M2-S A81：**声明级非法**要用函数级/段级断言，不要硬造非法声明。"""
import io

p = "probe/lumen-moon/m2t_wbtest.mbt"
s = io.open(p, encoding="utf-8").read()
start = s.find("///|\n/// A93 ")
end = s.find("///|\n/// A94 ")
assert start > 0 and end > start, "定位失败"
io.open(p, "w", encoding="utf-8", newline="\n").write(s[:start] + s[end:])
print("已删除 A93")
