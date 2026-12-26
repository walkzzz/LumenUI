# -*- coding: utf-8 -*-
"""M2-N 变异检验。纪律（沿用 M2-L/M2-M）：
1. 每条变异带编号，一次只改一处，原文只进内存不落 .bak；
2. finally 必恢复；
3. **启动先自愈**（E69）：上一轮若被外部 kill 停在变异态，先把源码修回来，
   否则「锚点未找到」会被误读成「这处变异跑不了」；
4. 判「抓到」不许只看 rc（E70）：必须数**红行**。rc≠0 但红行 0 = 检验器崩了，
   要报 CRASH，不能记成抓到。

用法：python .csiv/mut_m2n.py [编号...]   （不给编号 = 全跑）
"""
import io, os, subprocess, sys

ROOT = r"D:\forMoonbit365\LumenUI"
LAYOUT = ROOT + r"\probe\lumen-moon\layout.mbt"
CANVAS = ROOT + r"\assets\render\lumen_canvas.js"
PAINT = ROOT + r"\tools\paint_layout.py"

# (编号, 文件, 原文, 变异, 检验器, 说明)
MUTS = [
    (1, LAYOUT,
     "let raw = (v * 1000 + t / 2) / t",
     "let raw = (v * 100 + t / 2) / t",
     "api", "prog_of 用百分而不是千分"),
    (2, LAYOUT,
     'let t = int_field(node.fields, "total", 100)',
     'let t = int_field(node.fields, "total", 0)',
     "api", "total 缺省当成 0（最直觉的写法被画成空槽）"),
    (3, LAYOUT,
     """  let raw = (v * 1000 + t / 2) / t
  if raw > 1000 {
    1000
  } else {
    raw
  }""",
     """  (v * 1000 + t / 2) / t""",
     "api", "去掉 [0,1000] 钳位"),
    (4, LAYOUT,
     """  if node.kind != "ProgressBar" {
    return 0
  }
  let v = int_field(node.fields, "value", 0)""",
     """  if node.kind != "ProgressBar" {
    return int_field(node.fields, "value", 0)
  }
  let v = int_field(node.fields, "value", 0)""",
     "api", "非 ProgressBar 返回自己的 value（Slider 会拿到 50）"),
    (5, LAYOUT,
     '      ",\\"prog\\":" +\n      b.prog.to_string() +\n',
     "",
     "api", "盒 JSON 不输出 prog"),
    (6, LAYOUT,
     "    prog: prog_of(node),",
     "    prog: 0,",
     "api", "构造处恒 0（prog_of 写了但没人用）"),
    (7, CANVAS,
     "        const pw = Math.round(w * (b.prog || 0) / 1000);",
     "        const pw = Math.round(w * 0.4);",
     "api", "canvas 侧仍写死 0.4（22g 源码审计抓）"),
    (8, PAINT,
     '        pw = round(w * int(b.get("prog") or 0) / 1000)',
     "        pw = round(w * 0.4)",
     "paint", "Pillow 侧仍写死 0.4"),
]

def rd(p):
    return io.open(p, encoding="utf-8").read()

def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)

def build():
    r = subprocess.run(["moon", "build", "--target", "js", "--release"],
                       cwd=ROOT + r"\probe\lumen-moon", capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        return False
    import shutil
    shutil.copyfile(ROOT + r"\probe\lumen-moon\_build\js\release\build\cmd\api\api.js",
                    ROOT + r"\assets\render\lumen_api.js")
    return True

def run(kind):
    """返回 (rc, 红行数, 首个红行文本)"""
    if kind == "api":
        cmd, cwd, mark = ["node", "tools/check_api.mjs"], ROOT, "FAIL "
    else:
        cmd, cwd, mark = [sys.executable, "tools/check_paint.py"], ROOT, "[FAIL]"
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    reds = [l.strip() for l in out.splitlines() if l.strip().startswith(mark)]
    return r.returncode, len(reds), (reds[0] if reds else "")

def selfheal():
    """E69：上一轮被 kill 会停在变异态，启动先反着修回来。"""
    healed = []
    for no, path, old, new, kind, desc in MUTS:
        s = rd(path)
        if new and new in s and old and old not in s:
            wr(path, s.replace(new, old, 1))
            healed.append(f"MUT-{no}")
    if healed:
        print(f"[SELFHEAL] 源码停在变异态，已恢复：{','.join(healed)}")
    return healed

def main():
    want = [int(a) for a in sys.argv[1:]] if len(sys.argv) > 1 else [m[0] for m in MUTS]
    selfheal()
    if not build():
        print("[FATAL] 基线构建失败")
        return 2
    caught = missed = crash = 0
    for no, path, old, new, kind, desc in MUTS:
        if no not in want:
            continue
        s = rd(path)
        if old not in s:
            print(f"[SKIP] MUT-{no} 锚点未找到（{desc}）")
            continue
        if new == "":
            mutated = s.replace(old, "", 1)
        else:
            mutated = s.replace(old, new, 1)
        try:
            # 每条变异前重建一次：产物必须与当前源码一致，否则会读到上一条变异的残留，
            # 把「别人的红」记成「这条被抓到」（M2-N 实测过：MUT-7 批量 CAUGHT、单独 MISS）。
            if not build():
                print(f"[CRASH] MUT-{no} 基线重建失败")
                crash += 1
                continue
            wr(path, mutated)
            if path.endswith(".mbt") and not build():
                print(f"[CRASH] MUT-{no} 变异后编译不过（{desc}）——这不是「抓到」")
                crash += 1
                continue
            rc, nred, first = run(kind)
            if nred > 0:
                caught += 1
                print(f"[CAUGHT] MUT-{no} {desc}")
                print(f"         {first[:150]}")
            elif rc != 0:
                crash += 1
                print(f"[CRASH] MUT-{no} rc={rc} 但红行 0 —— 检验器崩了，不算抓到（{desc}）")
            else:
                missed += 1
                print(f"[MISS] MUT-{no} {desc}  ← 判据缺口")
        finally:
            wr(path, s)
    # 收尾：恢复后必须重建，否则产物停在最后一次变异
    ok = build()
    print(f"\nSUMMARY caught={caught} missed={missed} crash={crash} 恢复构建={'ok' if ok else 'FAIL'}")
    return 0 if missed == 0 and crash == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
