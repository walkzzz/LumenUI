# -*- coding: utf-8 -*-
"""M2-Q 变异检验：8 处语义不同的实现，每处必须被唯一一道门看见。

规则（E70/E74）：
- 每条变异前**必须重建产物**（改 .mbt 就要 moon build + copy api.js），否则跑的是旧 js；
- 判据数**红行**，不只看 rc；
- 每条变异必须绑定**唯一能看见它的**那道门（这里全是 check_api 第 25 段的不同条目）。
"""
import io, os, subprocess, sys, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "probe", "lumen-moon")
API_JS = os.path.join(ROOT, "assets", "render", "lumen_api.js")

def rd(p):
    with io.open(p, encoding="utf-8") as f:
        return f.read()

def wr(p, s):
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)

def rebuild():
    r = subprocess.run(["moon", "build", "--target", "js", "--release"], cwd=LIB,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("BUILD FAIL", r.stdout[-500:], r.stderr[-500:])
        sys.exit(2)
    src = os.path.join(LIB, "_build", "js", "release", "build", "cmd", "api", "api.js")
    shutil.copyfile(src, API_JS)

def run_gate():
    r = subprocess.run(["node", os.path.join("tools", "check_api.mjs")], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = (r.stdout + r.stderr).splitlines()
    fails = [l for l in lines if l.startswith("FAIL")]
    return r.returncode, fails

MUTS = [
    ("MUT-1 with_drag 对 Slider 不生效（drag 段形同虚设）",
     os.path.join(LIB, "input.mbt"),
     '    if n.kind == "Slider" {\n      match lookup_drag',
     '    if n.kind == "Nope" {\n      match lookup_drag',
     True, "25b"),

    ("MUT-2 完全不吸附 step（snapped = off）",
     os.path.join(LIB, "input.mbt"),
     "let snapped = if step <= 1 { off } else { ((off + step / 2) / step) * step }",
     "let snapped = off",
     True, "25c"),

    ("MUT-3 吸附方向改成下取整（丢掉 +step/2）",
     os.path.join(LIB, "input.mbt"),
     "let snapped = if step <= 1 { off } else { ((off + step / 2) / step) * step }",
     "let snapped = if step <= 1 { off } else { (off / step) * step }",
     True, "25c"),

    ("MUT-4 反解偷懒：把千分比当刻度值用（raw = frac）",
     os.path.join(LIB, "input.mbt"),
     "let raw = lo + (frac * span + 500) / 1000",
     "let raw = frac",
     True, "25d"),

    ("MUT-5 反解截断而非 half-up（丢掉 +500）",
     os.path.join(LIB, "input.mbt"),
     "let raw = lo + (frac * span + 500) / 1000",
     "let raw = lo + (frac * span) / 1000",
     True, "25k"),

    ("MUT-6 注入顺序反了：先 with_drag 再 with_values（value 段把拖动盖回去）",
     os.path.join(LIB, "event.mbt"),
     "let visible = with_drag(with_values(filter_hidden(nodes, st0.hidden), st0.value), st0.drag)",
     "let visible = with_values(with_drag(filter_hidden(nodes, st0.hidden), st0.drag), st0.value)",
     True, "25g"),

    ("MUT-7 encode 不写 drag 段（库替宿主把拖动丢了）",
     os.path.join(LIB, "event.mbt"),
     '  if ds != "" {\n    if s != "" {\n      s = s + ";"\n    }\n    s = s + "drag=" + ds\n  }',
     '  if ds != "" && false {\n    if s != "" {\n      s = s + ";"\n    }\n    s = s + "drag=" + ds\n  }',
     True, "25f"),

    ("MUT-8 解析期不钳 [0,1000]（野值原样回给宿主）",
     os.path.join(LIB, "event.mbt"),
     "                      let clamped = if n < 0 {\n                        0\n                      } else if n > 1000 {\n                        1000\n                      } else {\n                        n\n                      }",
     "                      let clamped = n",
     True, "25h"),
]

only = set(sys.argv[1:])
caught = 0
missed = []

for name, path, old, new, needs_build, expect in MUTS:
    tag = name.split()[0]
    if only and tag not in only:
        continue
    src = rd(path)
    if src.count(old) != 1:
        print(f"[SKIP] {tag} 原文命中 {src.count(old)} 次（预期 1）")
        missed.append(tag + "(anchor)")
        continue
    wr(path, src.replace(old, new))
    try:
        if needs_build:
            rebuild()
        rc, fails = run_gate()
        hit = [f for f in fails if expect in f]
        if hit:
            caught += 1
            print(f"[CAUGHT] {tag}  {name}")
            print(f"         {hit[0][:150]}")
        else:
            print(f"[MISS]   {tag}  {name}  rc={rc} fails={len(fails)}")
            for f in fails[:3]:
                print("         ", f[:150])
            missed.append(tag)
    finally:
        wr(path, src)
        if needs_build:
            rebuild()

print(f"\n结果：CAUGHT {caught} / MISS {len(missed)}")
if missed:
    print("未捕获：", missed)
    sys.exit(1)
