# -*- coding: utf-8 -*-
"""M2-S 机械改动：盒字段 wt/ink 落到 5 处盒字面量复制 + layout_json + 版本 + 契约。

每条替换都断言「恰好 N 处命中」，防止静默漏改（漏一处会让某个组件悄悄丢字重/颜色）。
"""
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PM = os.path.join(ROOT, "probe", "lumen-moon")


def rd(p):
    return io.open(p, encoding="utf-8").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


def sub(path, old, new, expect):
    s = rd(path)
    n = s.count(old)
    assert n == expect, "%s: 命中 %d 次（期望 %d）：%r" % (path, n, expect, old[:40])
    wr(path, s.replace(old, new))
    print("ok %-22s x%d  %s" % (os.path.basename(path), expect, old.strip().splitlines()[0][:60]))


LAYOUT = os.path.join(PM, "layout.mbt")
SCROLL = os.path.join(PM, "scroll.mbt")
API = os.path.join(PM, "cmd", "api", "api.mbt")
CTR = os.path.join(ROOT, "schema", "api-contract.json")

# 1) 盒字面量复制：layout.mbt 3 处（4/6 空格缩进各半），scroll.mbt 2 处（4 空格）
sub(LAYOUT, "      size: b.size,\n", "      size: b.size,\n      wt: b.wt,\n      ink: b.ink,\n", 3)
sub(SCROLL, "    size: b.size,\n", "    size: b.size,\n    wt: b.wt,\n    ink: b.ink,\n", 2)

# 2) 盒 JSON：size 之后补 wt / ink（键序 size → wt → ink → sel）
sub(
    LAYOUT,
    '      "\\",\\"size\\":" +\n      b.size.to_string() +\n',
    '      "\\",\\"size\\":" +\n      b.size.to_string() +\n'
    '      ",\\"wt\\":" +\n      b.wt.to_string() +\n'
    '      ",\\"ink\\":\\"" +\n      esc(b.ink) +\n',
    1,
)

# 3) 版本
sub(API, 'let API_VERSION : String = "1.20.0"', 'let API_VERSION : String = "1.21.0"', 1)

# 4) 历史用例里硬写的版本号（口径：最新段负责硬写，老段落跟契约走；
#    但这两个 m2k/m2l 用例里硬写的是「宿主要知道版本变了」，bump 时必须跟着改）
for f in ("m2k_wbtest.mbt", "m2l_wbtest.mbt"):
    p = os.path.join(PM, "cmd", "api", f)
    s = rd(p)
    n = s.count('"1.20.0"')
    if n:
        wr(p, s.replace('"1.20.0"', '"1.21.0"'))
    print("ok %-22s x%d  版本字面量" % (f, n))

# 5) 契约：apiVersion + boxes 模板 + dispatchRules 追加一条
s = rd(CTR)
assert s.count('"apiVersion": "1.20.0"') == 1
s = s.replace('"apiVersion": "1.20.0"', '"apiVersion": "1.21.0"')
assert s.count("size,sel,vis,clip,ph,sec,tone,en,on,prog,frac") == 1
s = s.replace("size,sel,vis,clip,ph,sec,tone,en,on,prog,frac",
              "size,wt,ink,sel,vis,clip,ph,sec,tone,en,on,prog,frac")
wr(CTR, s)
print("ok api-contract.json      apiVersion 1.21.0 + boxes 模板加 wt,ink")
