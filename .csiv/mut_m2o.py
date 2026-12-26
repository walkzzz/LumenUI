# -*- coding: utf-8 -*-
"""M2-O 变异检验。纪律同 M2-N（E69 自愈 / E74 每条前重建 / E70 数红行不看 rc）。

用法：python .csiv/mut_m2o.py [编号...]
"""
import io, subprocess, sys, shutil

ROOT = r"D:\forMoonbit365\LumenUI"
LAYOUT = ROOT + r"\probe\lumen-moon\layout.mbt"
CANVAS = ROOT + r"\assets\render\lumen_canvas.js"
PAINT = ROOT + r"\tools\paint_layout.py"

MUTS = [
    (1, LAYOUT,
     '''  } else if node.kind == "ProgressBar" {
    let raw = str_field(node.fields, "tone")''',
     '''  } else if node.kind == "ProgressBar" {
    let raw = ""''',
     "api", "ProgressBar 不读 tone（恒 primary）"),
    (2, LAYOUT,
     '''      // 空与 Danger 都归红（= 改动前的 #ef4444）
      "danger"''',
     '''      // 空与 Danger 都归红（= 改动前的 #ef4444）
      "primary"''',
     "api", "Badge 缺省漂成 primary（现状红点被悄悄改色）"),
    (3, LAYOUT,
     '''  } else if node.kind == "Badge" {
    let raw = str_field(node.fields, "tone")''',
     '''  } else if node.kind == "Badge" {
    let raw = str_field(node.fields, "variant")''',
     "api", "Badge 读错了字段（登记的是 tone，读成 variant）"),
    (4, LAYOUT,
     '''    if raw == "Neutral" {
      "neutral"
    } else if raw == "Warning" {
      "warning"
    } else if raw == "Danger" {
      "danger"''',
     '''    if raw == "Neutral" {
      "neutral"
    } else if raw == "Warning" {
      "primary"
    } else if raw == "Danger" {
      "danger"''',
     "api", "ProgressBar 漏映射 warning（掉回主色）"),
    (5, CANVAS,
     "TONE = { primary: PRIMARY, neutral: '#6b7280', warning: '#f59e0b', danger: '#ef4444' }",
     "TONE = { primary: PRIMARY, neutral: '#6b7280', warning: '#f59e0b', danger: '#dc2626' }",
     "api", "canvas 侧色表与 Pillow 侧不一致（danger 换了红）"),
    (6, PAINT,
     '''    "warning": (245, 158, 11),''',
     '''    "warning": (0, 0, 0),''',
     "api", "Pillow 侧色表与 canvas 侧不一致（warning 变黑）"),
    (7, PAINT,
     '''        rounded(d, r, 9 * SCALE, fill=TONE.get(b.get("tone") or "", TONE["danger"]))''',
     '''        rounded(d, r, 9 * SCALE, fill=(239, 68, 68))''',
     "paint", "Pillow 侧 Badge 仍写死红（tone: Primary 不变）"),
    (8, PAINT,
     '''            rounded(d, (x, y, x + pw, y + h), h / 2,
                    fill=TONE.get(b.get("tone") or "", TONE["primary"]))''',
     '''            rounded(d, (x, y, x + pw, y + h), h / 2, fill=PRIMARY)''',
     "paint", "Pillow 侧 ProgressBar 填充仍写死主色"),
    (9, PAINT,
     '''        rounded(d, r, h / 2, fill=MUTED)''',
     '''        rounded(d, r, h / 2, fill=TONE.get(b.get("tone") or "", TONE["primary"]))''',
     "paint", "槽也吃 tone（Neutral 时整条同色，进度看不见）"),
    (10, CANVAS,
     "if (pw > 0) rr(ctx, x, y, pw, h, h / 2, TONE[b.tone] || TONE.primary);",
     "if (pw > 0) rr(ctx, x, y, pw, h, h / 2, PRIMARY);",
     "api", "canvas 侧 ProgressBar 填充写死主色（23j 源码审计抓）"),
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
    shutil.copyfile(ROOT + r"\probe\lumen-moon\_build\js\release\build\cmd\api\api.js",
                    ROOT + r"\assets\render\lumen_api.js")
    return True


def run(kind):
    if kind == "api":
        cmd, mark = ["node", "tools/check_api.mjs"], "FAIL "
    else:
        cmd, mark = [sys.executable, "tools/check_paint.py"], "[FAIL]"
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    reds = [l.strip() for l in out.splitlines() if l.strip().startswith(mark)]
    return r.returncode, len(reds), (reds[0] if reds else "")


def selfheal():
    healed = []
    for no, path, old, new, kind, desc in MUTS:
        s = rd(path)
        if new and new in s and old and old not in s:
            wr(path, s.replace(new, old, 1))
            healed.append(f"MUT-{no}")
    if healed:
        print(f"[SELFHEAL] 已恢复：{','.join(healed)}")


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
            missed += 1
            continue
        try:
            # E74：每条变异前重建产物，否则会读到上一条的残留并制造假 CAUGHT
            if not build():
                print(f"[CRASH] MUT-{no} 基线重建失败")
                crash += 1
                continue
            wr(path, s.replace(old, new, 1))
            if path.endswith(".mbt") and not build():
                print(f"[CRASH] MUT-{no} 变异后编译不过（{desc}）—— 不算抓到")
                crash += 1
                continue
            rc, nred, first = run(kind)
            if nred > 0:
                caught += 1
                print(f"[CAUGHT] MUT-{no} {desc}")
                print(f"         {first[:150]}")
            elif rc != 0:
                crash += 1
                print(f"[CRASH] MUT-{no} rc={rc} 但红行 0 —— 检验器崩了（{desc}）")
            else:
                missed += 1
                print(f"[MISS] MUT-{no} {desc}  ← 判据缺口")
        finally:
            wr(path, s)
    ok = build()
    print(f"\nSUMMARY caught={caught} missed={missed} crash={crash} 恢复构建={'ok' if ok else 'FAIL'}")
    return 0 if missed == 0 and crash == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
