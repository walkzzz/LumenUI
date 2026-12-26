# -*- coding: utf-8 -*-
"""M2-P 变异检验：10 处变异，每处都判「判据能不能抓到」。

纪律（E70/E74）：
- 每条变异**前**先重建产物（否则跨变异读到残留产物，制造假 CAUGHT）；
- 判「红行数」而不只看 rc；
- 变异体一律用内存原文回滚（本段改动未提交，不能用 git checkout）。
"""
import io
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"D:\forMoonbit365\LumenUI")
PROBE = ROOT / "probe" / "lumen-moon"
LAYOUT = PROBE / "layout.mbt"
INPUT = PROBE / "input.mbt"
CANVAS = ROOT / "assets" / "render" / "lumen_canvas.js"
PAINT = ROOT / "tools" / "paint_layout.py"


def rd(p):
    return io.open(p, encoding="utf-8").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


def sh(args, cwd=ROOT):
    r = subprocess.run(args, cwd=str(cwd), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def rebuild():
    """重建 js 产物并复制到位——每条变异前/后都做。"""
    rc, out = sh(["moon", "build", "--target", "js", "--release"], cwd=PROBE)
    if rc != 0:
        return False, out[-400:]
    shutil.copyfile(PROBE / "_build/js/release/build/cmd/api/api.js", ROOT / "assets/render/lumen_api.js")
    return True, ""


def moon_test_red():
    rc, out = sh(["moon", "test"], cwd=PROBE)
    red = len(re.findall(r"\[walkzzz/lumen-moon\].*failed:", out))
    m = re.search(r"Total tests: (\d+), passed: (\d+), failed: (\d+)", out)
    if m:
        red = max(red, int(m.group(3)))
    if rc != 0 and red == 0:
        red = 1  # panic / abort 也算红（Total 行可能缺失）
    return red, out


def gate_red(args):
    rc, out = sh(args)
    red = len([l for l in out.splitlines() if l.startswith("FAIL")])
    if rc != 0 and red == 0:
        red = 1
    return red, out


FRAC_EXPR = "((v - lo) * 1000 + (hi - lo) / 2) / (hi - lo)"

MUTS = [
    # 名字, 文件, 原文, 变异文, 判据种类
    ("1 frac 恒 0（收不到就不画位置）", LAYOUT,
     FRAC_EXPR, "0", "moon"),
    ("2 把 value 当千分比用（不看 min/max）", LAYOUT,
     FRAC_EXPR, "v", "moon"),
    ("3 去掉 half-up 的 +半个分母（截断）", LAYOUT,
     FRAC_EXPR, "(v - lo) * 1000 / (hi - lo)", "api"),
    ("4 max 缺省写成 1000（与 schema default 漂移）", LAYOUT,
     'let hi = int_field(node.fields, "max", 100)',
     'let hi = int_field(node.fields, "max", 1000)', "moon"),
    # 变异体必须**真的**变成「不减去 lo」：光改左端判断不改偏移等于没变异（首次跑 MISS，
    # 原因就在这里——v=20 走 (20-20) 仍是 0）。
    ("5 不做 min 偏移（分子用 v 而非 v-lo）", LAYOUT,
     FRAC_EXPR, "(v * 1000 + (hi - lo) / 2) / (hi - lo)", "moon"),
    ("6 退化区间不判（除零）", LAYOUT,
     "  if hi <= lo {\n    return 0\n  }",
     "  if false {\n    return 0\n  }", "moon"),
    ("7 去掉 kind 判断（所有组件都算 frac）", LAYOUT,
     'if node.kind != "Slider" {', "if false {", "api"),
    ("8 Pillow 侧拇指写死中点", PAINT,
     "d.ellipse((x + fw - 8 * SCALE, y + h / 2 - 8 * SCALE, x + fw + 8 * SCALE, y + h / 2 + 8 * SCALE), fill=PRIMARY)",
     "d.ellipse((x + w // 2 - 8 * SCALE, y + h / 2 - 8 * SCALE, x + w // 2 + 8 * SCALE, y + h / 2 + 8 * SCALE), fill=PRIMARY)",
     "paint"),
    ("9 canvas 侧拇指写死中点", CANVAS,
     "ctx.arc(x + fw, y + h / 2, 8 * S, 0, Math.PI * 2);",
     "ctx.arc(x + w / 2, y + h / 2, 8 * S, 0, Math.PI * 2);", "api"),
    ("10 with_values 不扩 Slider（state 推不动 frac）", INPUT,
     'n.kind == "TextField" || n.kind == "Slider"',
     'n.kind == "TextField"', "api"),
    # 跨语言舍入：把 Pillow 侧的整数 half-up 换回 round()（银行家舍入）。
    # 只有「奇数宽度 + prog=500」这种 .5 情形才分叉——所以判据必须专为它造一个 41 宽的盒。
    ("11 Pillow 侧用 round()（银行家舍入，与 JS 分叉）", PAINT,
     'pw = (w * int(b.get("prog") or 0) + 500) // 1000',
     'pw = round(w * int(b.get("prog") or 0) / 1000)', "paint"),
]


def main():
    only = set(sys.argv[1:])
    results = []
    for name, path, old, new, kind in MUTS:
        if only and name.split()[0] not in only:
            continue
        orig = rd(path)
        if old not in orig:
            results.append((name, "ANCHOR-MISS", 0, "原文未命中，变异没落地"))
            continue
        okb, err = rebuild()
        if not okb:
            results.append((name, "BUILD-FAIL", 0, err))
            continue
        try:
            wr(path, orig.replace(old, new, 1))
            if kind == "moon":
                # .mbt 变异要先重建产物再跑测试（E74）
                okb2, err2 = rebuild()
                if not okb2:
                    results.append((name, "CAUGHT", 1, "变异体编不过：" + err2[-160:]))
                    continue
                red, out = moon_test_red()
                tail = " ".join([l.strip() for l in out.splitlines() if "failed:" in l][:2])[:300]
            elif kind == "api":
                # .mbt 变异必须先重建 js 产物，否则 check_api 读的是旧 api.js（E74）
                if path.suffix == ".mbt":
                    okb2, _ = rebuild()
                red, out = gate_red(["node", "tools/check_api.mjs"])
                tail = " ".join([l.strip() for l in out.splitlines() if l.startswith("FAIL")][:2])[:300]
            else:
                red, out = gate_red([sys.executable, "tools/check_paint.py"])
                tail = " ".join([l.strip() for l in out.splitlines() if l.startswith("[FAIL]")][:2])[:300]
            results.append((name, "CAUGHT" if red > 0 else "MISS", red, tail))
        finally:
            wr(path, orig)
            rebuild()

    print("=" * 100)
    caught = 0
    for name, verdict, red, tail in results:
        if verdict == "CAUGHT":
            caught += 1
        print(f"{verdict:12s} red={red:<3d} {name}")
        if verdict != "CAUGHT":
            print(f"             ↳ {tail}")
    print("=" * 100)
    print(f"变异 {len(results)} 条，CAUGHT {caught}，MISS {len(results) - caught}")
    return 0 if caught == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
