# -*- coding: utf-8 -*-
"""M2-M：schema 给 Checkbox/Switch 补 enabled（fieldsTotal 346 → 348）。

为什么必须补：S27g 的判据是「声明 enabled:false 的开关点了不许翻」，
而现在语法闸门不认识 Checkbox/Switch 上的 enabled，会把它当未知字段丢掉——
实测就丢掉了：`encode_state(init_state(...))` 回 ""，disabled 段立不起来。
不补 schema 只能靠「把 enabled 塞进别的字段」糊，那是伪造。
"""
import io
import json

P = r"D:\forMoonbit365\LumenUI\schema\lumen-schema.json"
doc = json.loads(io.open(P, encoding="utf-8").read())

added = []
for c in doc["components"]:
    if c["name"] in ("Checkbox", "Switch"):
        names = [f["name"] for f in c["fields"]]
        if "enabled" in names:
            print(c["name"], "已有 enabled，跳过")
            continue
        # 插在 on_change 之前：与 Button 一样，enabled 是「能不能按」，挨着控件语义字段
        idx = names.index("on_change") if "on_change" in names else len(c["fields"])
        c["fields"].insert(idx, {"name": "enabled", "kind": "KBool"})
        added.append(c["name"])
        print(c["name"], "→", [f["name"] for f in c["fields"]])

if added:
    io.open(P, "w", encoding="utf-8", newline="\n").write(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    )
    print("写入", P, "改动的组件:", added)
else:
    print("无改动")
