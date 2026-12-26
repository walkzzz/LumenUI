#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 MoonBit（js 后端）吐出的布局写成页面可直接消费的 screens.js，并做双后端一致性核对。

输入：.csiv/js_screens.txt（cmd/web 在 node 下的输出，每行 SCREEN|名字|盒数|JSON）
核对：与 assets/render/layout_*.json（native 后端产物）逐盒逐字段比，不一致就非零退出。
输出：assets/render/screens.js（window.LUMEN_SCREENS）
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def load_js(path):
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line.startswith("SCREEN|"):
            continue
        _, name, n, payload = line.split("|", 3)
        out.append({"screen": name, "nodes": int(n), "boxes": json.loads(payload)})
    return out


def check(native_dir, js_docs):
    bad = 0
    for doc in js_docs:
        ref_path = native_dir / f"layout_{doc['screen']}.json"
        if not ref_path.exists():
            print(f"[SKIP] {doc['screen']}: 无 native 对照")
            continue
        ref = json.loads(ref_path.read_text(encoding="utf-8"))
        a, b = ref["boxes"], doc["boxes"]
        if len(a) != len(b):
            print(f"[FAIL] {doc['screen']}: 盒数 {len(a)} vs {len(b)}")
            bad += 1
            continue
        diff = [
            f"{x['id']}.{k}" for x, y in zip(a, b) for k in x if x[k] != y[k]
        ]
        if diff:
            print(f"[FAIL] {doc['screen']}: 字段不一致 {diff[:5]}")
            bad += 1
        else:
            print(f"[PASS] {doc['screen']}: {len(b)} 盒 native == js")
    return bad


def main():
    src = ROOT / ".csiv" / "js_screens.txt"
    if not src.exists():
        print(f"缺少 {src}；先在 probe/lumen-moon 下跑 node _build/js/release/build/cmd/web/web.js")
        return 2
    docs = load_js(src)
    if len(docs) != 11:
        print(f"[FAIL] 期望 11 屏，实际 {len(docs)} 屏")
        return 1
    bad = check(ROOT / "assets" / "render", docs)
    out = ROOT / "assets" / "render" / "screens.js"
    out.write_text(
        "// 由 tools/build_viewer.py 生成，来源：MoonBit js 后端（cmd/web）\n"
        "window.LUMEN_SCREENS = "
        + json.dumps(docs, ensure_ascii=False, separators=(",", ":"))
        + ";\n",
        encoding="utf-8",
    )
    print(f"screens.js -> {out}（{len(docs)} 屏）")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

