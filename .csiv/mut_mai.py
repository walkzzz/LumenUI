# -*- coding: utf-8 -*-
"""M2-AI 变异检验：`Button.loading` 三条链的定向破坏（6 条）。

打的是「声明→盒→拦截→像素」这四段里每一段唯一的关节：

  MAI-1  `loading_of` 恒 false（派生删掉）      -> 期望 P102/P105、37a/37c 红
  MAI-2  `loading_of` 恒 true（谁都是提交中）   -> 期望 P104、37a 红
  MAI-3  event 拦截退回 `!b.en`（ld 不进出口）  -> 期望 P105/P106、37c/37e 红
  MAI-4  Pillow 弧画成整圈（end 180→270）      -> 期望 P104 红（缺口必须留着）
  MAI-5  Pillow 不画弧、照旧画 label（Retro）   -> 期望 P102 红（「字没了」这条的唯一证据）
  MAI-6  canvas 不画弧                         -> 期望 P107 红（跨端同构）

判读口径与 mut_mag/mut_mah 一致：跑同一条命令、只看 [FAIL]/FAIL 行与 rc。
新增一条自制力：「只红该红的面」——MAI-4/5/6 只动绘制，**协议面 37 段必须仍绿**；
若 37 也红了，说明判据互相串了（一个面坏了另一个面跟着红 = 判据没分离）。
"""
import io
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
MB = os.path.join("probe", "lumen-moon")
LAYOUT = os.path.join("probe", "lumen-moon", "layout.mbt")
EVENT = os.path.join("probe", "lumen-moon", "event.mbt")
PAINT = os.path.join("tools", "paint_layout.py")
JS = os.path.join("assets", "render", "lumen_canvas.js")
RES = os.path.join(".csiv", "mut_mai_result.json")


def read(p):
    return io.open(p, encoding="utf-8", newline="").read()


def write(p, s):
    io.open(p, "w", encoding="utf-8", newline="").write(s)


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", **kw)


def run_paint():
    p = run([sys.executable, "tools/check_paint.py"])
    lines = (p.stdout or "").splitlines()
    fails = [l for l in lines if l.startswith("[FAIL]")]
    total = [l for l in lines if l.startswith("TOTAL")]
    return p.returncode, fails, (total[0] if total else "")


def run_api():
    p = run(["node", "tools/check_api.mjs"])
    lines = (p.stdout or "").splitlines()
    fails = [l for l in lines if l.startswith("FAIL")]
    return p.returncode, fails


def rebuild():
    """改 .mbt 后的必要动作：两个 target 都编、重落 native 布局、重落 screens.js、重拷 api.js。

    最后一件事是本段新发现的坑（D96）：`assets/render/lumen_api.js` 是 `cmd/api/api.js` 的拷贝，
    但**从来没有脚本负责这一步**——一直是手工拷。变异实验因此读到了旧逻辑，
    MAI-1 第一轮判成 UNCLEAR（判据没红，因为缺陷根本没进被测的那份代码）。
    """
    for t in ("js", "native"):
        r = run(["moon", "build", "--target", t, "--release"], cwd=MB)
        if r.returncode != 0:
            return False
    r = run(["pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-File", os.path.join("tools", "regen_layouts.ps1")])
    if r.returncode != 0:
        return False
    api = os.path.join(MB, "_build", "js", "release", "build", "cmd", "api", "api.js")
    if not os.path.exists(api):
        return False
    r = run([sys.executable, "tools/sync_api.py", "--apply"])
    if r.returncode != 0:
        return False
    web = os.path.join(MB, "_build", "js", "release", "build", "cmd", "web", "web.js")
    txt = run(["node", web]).stdout or ""
    write(os.path.join(".csiv", "js_screens.txt"), txt)
    r = run([sys.executable, "tools/build_viewer.py"])
    return r.returncode == 0


# ---------- 变异体 ----------

def mai1():
    s = read(LAYOUT)
    old = '    return str_field(node.fields, "loading") == "true"'
    assert s.count(old) == 1, "MAI-1 anchor"
    write(LAYOUT, s.replace(old, '    return false  // MAI-1'))


def mai2():
    s = read(LAYOUT)
    old = '    return str_field(node.fields, "loading") == "true"'
    assert s.count(old) == 1, "MAI-2 anchor"
    write(LAYOUT, s.replace(old, '    return true  // MAI-2'))


def mai3():
    s = read(EVENT)
    old = "if b.id == pid && (!b.en || b.ld) {"
    assert s.count(old) == 1, "MAI-3 anchor"
    write(EVENT, s.replace(old, "if b.id == pid && !b.en {")) 


def mai4():
    s = read(PAINT)
    old = "start=-90, end=180, fill=_arc, width=2 * SCALE)"
    assert s.count(old) == 1, "MAI-4 anchor"
    write(PAINT, s.replace(old, "start=-90, end=270, fill=_arc, width=2 * SCALE)")) 


def mai5():
    s = read(PAINT)
    old = 'if b.get("ld"):'
    assert s.count(old) == 1, "MAI-5 anchor"
    write(PAINT, s.replace(old, 'if False and b.get("ld"):  # MAI-5'))


def mai6():
    s = read(JS)
    old = "ctx.arc(x + w / 2, y + h / 2, rr2, -Math.PI / 2, Math.PI, false);"
    assert s.count(old) == 1, "MAI-6 anchor"
    write(JS, s.replace(old, "ctx.arc(x + w / 2, y + h / 2, 0.01, -Math.PI / 2, Math.PI, false);"))


MUTS = [
    ("MAI-1", "loading_of 恒 false（派生删掉）", mai1, [LAYOUT], True, True),
    ("MAI-2", "loading_of 恒 true（谁都是提交中）", mai2, [LAYOUT], True, True),
    ("MAI-3", "event 拦截退回 !b.en（ld 不进出口）", mai3, [EVENT], True, True),
    ("MAI-4", "Pillow 弧画成整圈（end 180→270）", mai4, [PAINT], False, False),
    ("MAI-5", "Pillow 不画弧、照旧画 label", mai5, [PAINT], False, False),
    ("MAI-6", "canvas 不画弧（跨端同构破）", mai6, [JS], False, False),
]


def main():
    only = None
    if len(sys.argv) > 1:
        only = {x.strip() for x in sys.argv[1].split(",")}
    out = []
    for mid, what, fn, targets, need_build, api_matters in MUTS:
        if only and mid not in only:
            continue
        baks = {p: read(p) for p in targets}
        prev = []
        if os.path.exists(RES):
            prev = json.loads(read(RES)) or []
        prev = [o for o in prev if o.get("id") != mid]
        try:
            rc0, f0, t0 = run_paint()
            if f0 or rc0 != 0:
                out.append({"id": mid, "what": what, "verdict": "BASELINE-RED",
                            "fails": f0[:3], "total": t0})
                continue
            fn()
            if need_build and not rebuild():
                out.append({"id": mid, "what": what, "verdict": "BUILD-ERR",
                            "fails": [], "total": ""})
                print("%-6s %-34s BUILD-ERR" % (mid, what))
                continue
            rc, fails, total = run_paint()
            rc_a, fails_a = (run_api() if api_matters else (None, []))
            # 判读：两个面各管一件事。绘制面坏了必须 paint 红；协议面坏了必须 api 红。
            # （MAI-3 第一轮判成 UNCLEAR 就是这个错：拦截是协议面的事，paint 看不见它——
            #  要求「paint 必须红」等于承认协议面没有判据。）
            if (rc != 0 and fails) or (api_matters and fails_a):
                verdict = "CAUGHT"
            elif rc != 0 or (rc_a is not None and rc_a != 0):
                verdict = "UNCLEAR"
            else:
                verdict = "SURVIVED"
            rec = {"id": mid, "what": what, "verdict": verdict, "rc": rc,
                   "fails": (fails + fails_a)[:5], "total": total}
            out.append(rec)
            print("%-6s %-34s %-9s %s" % (mid, what, verdict,
                                          ((fails or fails_a or [total])[0])[:140]))
            if fails_a and verdict == "CAUGHT":
                print("        + api 面：%s" % fails_a[0][:120])
        finally:
            for p, s in baks.items():
                write(p, s)
            if need_build:
                rebuild()
        rc2, f2, t2 = run_paint()
        assert rc2 == 0 and not f2, (mid, "还原后仍红", f2[:3])
        rc2a, f2a = run_api()
        assert rc2a == 0 and not f2a, (mid, "还原后 api 仍红", f2a[:3])
        print("        还原复跑 paint rc=0 %s | api rc=0" % t2[:34])
        merged = {}
        for o in prev + out:
            merged[o.get("id")] = o
        json.dump([merged[k] for k in sorted(merged)],
                  io.open(RES, "w", encoding="utf-8", newline="\n"),
                  ensure_ascii=False, indent=1)

    got = sum(1 for o in out if o["verdict"] == "CAUGHT")
    print("\n%d/%d CAUGHT -> %s" % (got, len(out), RES))


if __name__ == "__main__":
    main()
