# M2-H 变异检验：把实现故意改坏三处，逐条确认门禁会红（抓不住就是空判据）。
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"D:\forMoonbit365\LumenUI")
LAYOUT = ROOT / "probe" / "lumen-moon" / "layout.mbt"
SCROLL = ROOT / "probe" / "lumen-moon" / "scroll.mbt"
CHECKS = []


def build():
    r = subprocess.run(
        ["moon", "build", "--target", "js", "--release"],
        cwd=ROOT / "probe" / "lumen-moon",
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if r.returncode != 0:
        print("BUILD FAIL", r.stdout[-2000:], r.stderr[-2000:])
        sys.exit(1)
    src = ROOT / "probe" / "lumen-moon" / "_build" / "js" / "release" / "build" / "cmd" / "api" / "api.js"
    dst = ROOT / "assets" / "render" / "lumen_api.js"
    dst.write_bytes(src.read_bytes())


def gate():
    r = subprocess.run(
        ["node", "tools/check_api.mjs"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    bads = [ln for ln in r.stdout.splitlines() if ln.startswith("FAIL")]
    return r.returncode, bads


def mutate(name, path, old, new, expect_kw):
    txt = path.read_text(encoding="utf-8")
    assert old in txt, f"{name}: 锚点不存在"
    path.write_text(txt.replace(old, new, 1), encoding="utf-8")
    try:
        build()
        rc, bads = gate()
    finally:
        path.write_text(txt, encoding="utf-8")
    hit = [b for b in bads if expect_kw in b]
    status = "CAUGHT" if (rc != 0 and hit) else "MISSED"
    print(f"[{status}] {name}: rc={rc} errors={len(bads)}")
    for b in bads:
        print("   ", b[:160])
    CHECKS.append(status == "CAUGHT")


# MUT-1：Ghost 分支失效 → 回落主色（D26 复发）
mutate(
    "Ghost 不再翻成 ghost",
    LAYOUT,
    '  } else if raw == "Ghost" {\n    "ghost"',
    '  } else if false && raw == "Ghost" {\n    "ghost"',
    "variant",
)

# MUT-2：非 Button 也假装有语义 → 空串口径被破坏
mutate(
    "非 Button 也吐 primary",
    LAYOUT,
    '  if node.kind != "Button" {\n    return ""\n  }',
    '  if node.kind != "Button" {\n    return "primary"\n  }',
    "非 Button",
)

# MUT-3：滚动复制处把 tone 重置成默认色 → 滚动屏按钮变默认色
# 注意：直接删 `tone: b.tone` 在 MoonBit 里编译不过（结构体字面量必须全字段），
# 也就是说「复制处忘搬字段」这类回归已被类型系统挡住；能真正发生的是「搬了个常量」。
mutate(
    "ApplyScroll 把 tone 重置成默认",
    SCROLL,
    "    sec: b.sec,\n    tone: b.tone,",
    '    sec: b.sec,\n    tone: "primary",',
    "滚动复制",
)

build()
print("还原后门禁：", gate()[0] == 0 and "RESULT OK" or "STILL RED")
print("变异检验：", "全部被抓住" if all(CHECKS) else "有变异没抓住")
