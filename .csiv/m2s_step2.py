# -*- coding: utf-8 -*-
"""M2-S 机械改动（第 2 步）：版本与契约。第 1 步已改完盒字段与盒 JSON。"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PM = os.path.join(ROOT, "probe", "lumen-moon")


def rd(p):
    return io.open(p, encoding="utf-8").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


API = os.path.join(PM, "cmd", "api", "api.mbt")
CTR = os.path.join(ROOT, "schema", "api-contract.json")

s = rd(API)
assert s.count('const API_VERSION : String = "1.20.0"') == 1
wr(API, s.replace('const API_VERSION : String = "1.20.0"', 'const API_VERSION : String = "1.21.0"'))
print("ok api.mbt  API_VERSION 1.21.0")

for f in ("m2k_wbtest.mbt", "m2l_wbtest.mbt"):
    p = os.path.join(PM, "cmd", "api", f)
    s = rd(p)
    n = s.count('"1.20.0"')
    if n:
        wr(p, s.replace('"1.20.0"', '"1.21.0"'))
    print("ok %-22s x%d  版本字面量" % (f, n))

s = rd(CTR)
assert s.count('"apiVersion": "1.20.0"') == 1
s = s.replace('"apiVersion": "1.20.0"', '"apiVersion": "1.21.0"')
assert s.count("size,sel,vis,clip,ph,sec,tone,en,on,prog,frac") == 1
s = s.replace("size,sel,vis,clip,ph,sec,tone,en,on,prog,frac",
              "size,wt,ink,sel,vis,clip,ph,sec,tone,en,on,prog,frac")
wr(CTR, s)
d = json.loads(s)
print("ok api-contract.json  apiVersion=%s  dispatchRules=%d" % (d["apiVersion"], len(d["dispatchRules"])))
