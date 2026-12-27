# -*- coding: utf-8 -*-
"""M2-AJ 变异检验：对「两面是否同一份」这条判据链注入 6 种坏/良状态，加 2 条可信基局限。

## 为什么这里注入状态，而不是改生产代码

M2-AG..AI 的变异打的是「声明的字段没人读」这类**生产代码**缺陷：改一处 `.mbt`，判据该红。
本段的被测对象是**判据链自己**（`tools/sync_api.py` + 两个消费方）。对它做「改判据」的变异
会得到一个假的高分：判据被改坏后当然不红，而那说明的不是「判据盯住了缺陷」，只是
「仪器坏了」。所以这里改成**给系统注入坏状态**，要求判据各自给出正确结论：

  DAJ-1  副本内容不同、长度相同（改中间 1 字节）   -> P0=FAIL、38a=FAIL
  DAJ-2  副本不存在                                  -> P0=FAIL
  DAJ-3  副本尾部多 18 字节（M2-AJ 起点实测的原形）-> P0=FAIL
  DAJ-4  构建产物不存在（不可测）                    -> P0=SKIP，且 107 项照跑
  DAJ-5  内容相同、mtime 不同（拷后 touch）          -> P0=PASS（反向：不许因时间戳误红）
  DAJ-6  内容不同、mtime 相同                        -> P0=FAIL（比内容，不比时间戳）

## 两条可信基局限（LIM，不计入得分，必须写在交付里）

  LIM-1  把 probe 的 sha 比较短路成 True -> DAJ-1 场景下 P0 变 PASS（判据漏抓）
  LIM-2  把 no-build 判成 fresh           -> DAJ-4 场景下 P0 变 PASS（不可测当通过）

它们不是「修不掉」，而是**判据的仪器就是 sync_api 本身**：仪器坏了，任何消费方都读不出真相。
这属于规则 12⑤ 的可信基——结论依赖「sync_api 的 sha256 比较是对的」，失效时先坏的是
P0 与 38a 两条。防它的办法不是再加一份判据（那会造出第二份实现，规则 13①），
而是让仪器小到可逐行复核（74 行、只用 hashlib）。
"""
import io
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

SYNC = os.path.join("tools", "sync_api.py")
DST = os.path.join("assets", "render", "lumen_api.js")
SRC = os.path.join("probe", "lumen-moon", "_build", "js", "release", "build", "cmd", "api", "api.js")
RES = os.path.join(".csiv", "mut_maj_result.json")


def read(p):
    return io.open(p, "r", encoding="utf-8", newline="").read()


def write(p, s):
    io.open(p, "w", encoding="utf-8", newline="").write(s)


def readb(p):
    return io.open(p, "rb").read()


def writeb(p, b):
    io.open(p, "wb").write(b)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def paint():
    """返回 (rc, p0状态, TOTAL 行)。p0状态 ∈ PASS/FAIL/SKIP/—"""
    p = run([sys.executable, "tools/check_paint.py"])
    lines = (p.stdout or "").splitlines()
    p0 = "—"
    for l in lines:
        if l.startswith("[PASS] P0"):
            p0 = "PASS"
        elif l.startswith("[FAIL] P0"):
            p0 = "FAIL"
        elif l.startswith("[SKIP] P0"):
            p0 = "SKIP"
    total = [l for l in lines if l.startswith("TOTAL")]
    return p.returncode, p0, (total[0] if total else "")


def api():
    p = run(["node", "tools/check_api.mjs"])
    lines = (p.stdout or "").splitlines()
    a = "—"
    for l in lines:
        if l.startswith("PASS 38a"):
            a = "PASS"
        elif l.startswith("FAIL 38a"):
            a = "FAIL"
    return p.returncode, a


# ---------------- 注入场景（每个都返回还原函数） ----------------
def inj_same_len_diff():
    bak = readb(DST)
    mid = len(bak) // 2
    mutated = bak[:mid] + (b"X" if bak[mid:mid + 1] != b"X" else b"Y") + bak[mid + 1:]
    writeb(DST, mutated)
    return lambda: writeb(DST, bak)


def inj_missing():
    bak = readb(DST)
    os.remove(DST)
    return lambda: writeb(DST, bak)


def inj_tail18():
    bak = readb(DST)
    writeb(DST, bak + b"\n// stale-by-MAJ\n")
    return lambda: writeb(DST, bak)


def inj_no_build():
    bak = SRC + ".majbak"
    os.replace(SRC, bak)
    return lambda: os.replace(bak, SRC)


def inj_mtime_only():
    """内容相同、mtime 不同：拷过去再 touch 成旧时间。判据必须仍 PASS。"""
    bak = readb(DST)
    shutil.copy2(SRC, DST)
    old = os.stat(SRC).st_mtime - 3600
    os.utime(DST, (old, old))
    return lambda: writeb(DST, bak)


def inj_same_mtime_diff_content():
    """内容不同、mtime 与源相同：判据必须仍 FAIL。"""
    bak = readb(DST)
    mt = os.stat(SRC).st_mtime
    writeb(DST, bak + b"\n// same-mtime-diff-content\n")
    os.utime(DST, (mt, mt))
    return lambda: writeb(DST, bak)


CASES = [
    dict(id="DAJ-1", label="副本改 1 字节（同长度）", scen=inj_same_len_diff,
         want_p0="FAIL", want_rc_nonzero=True, want_38a="FAIL"),
    dict(id="DAJ-2", label="副本不存在", scen=inj_missing,
         want_p0="FAIL", want_rc_nonzero=True),
    dict(id="DAJ-3", label="副本尾部多 18 字节", scen=inj_tail18,
         want_p0="FAIL", want_rc_nonzero=True),
    dict(id="DAJ-4", label="构建产物不存在（不可测）", scen=inj_no_build,
         want_p0="SKIP", want_rc_nonzero=False, want_total_prefix="TOTAL 107 项"),
    dict(id="DAJ-5", label="内容同、mtime 不同（反向）", scen=inj_mtime_only,
         want_p0="PASS", want_rc_nonzero=False),
    dict(id="DAJ-6", label="内容不同、mtime 相同", scen=inj_same_mtime_diff_content,
         want_p0="FAIL", want_rc_nonzero=True),
]

LIMITS = [
    dict(id="LIM-1", label="probe 的 sha 比较短路成 True", file=SYNC,
         old='    if src["sha256"] == dst["sha256"]:',
         new="    if True:",
         scen=inj_same_len_diff, want_p0_when_broken="PASS"),
    dict(id="LIM-2", label="no-build 判成 fresh", file=SYNC,
         old='        return NO_BUILD, {"src": None, "dst": dst}',
         new='        return FRESH, {"src": None, "dst": dst}',
         scen=inj_no_build, want_p0_when_broken="PASS"),
]


def main() -> int:
    out = []
    for c in CASES:
        restore = c["scen"]()
        try:
            rc, p0, total = paint()
            a_rc, a38 = (api() if c.get("want_38a") else (None, "—"))
        finally:
            restore()

        okk = (p0 == c["want_p0"]
               and (rc != 0) == bool(c["want_rc_nonzero"])
               and (c.get("want_38a") is None or a38 == c["want_38a"])
               and (c.get("want_total_prefix") is None or total.startswith(c["want_total_prefix"])))
        rec = dict(id=c["id"], label=c["label"], verdict="OK" if okk else "MISMATCH",
                   observed=dict(paint_rc=rc, p0=p0, total=total[:110], api_38a=a38),
                   want=dict(p0=c["want_p0"], rc_nonzero=bool(c["want_rc_nonzero"]),
                             api_38a=c.get("want_38a")))
        out.append(rec)
        print("[%s] %-6s %-28s p0=%-4s rc=%s%s"
              % (rec["verdict"], c["id"], c["label"], p0, rc,
                 (" 38a=" + a38) if c.get("want_38a") else ""))

    lim = []
    for c in LIMITS:
        f = c["file"]
        bak = read(f)
        restore = c["scen"]()
        try:
            write(f, bak.replace(c["old"], c["new"]))
            rc, p0, total = paint()
        finally:
            write(f, bak)
            restore()
        lim.append(dict(id=c["id"], label=c["label"], observed_p0=p0, expect_broken=p0 == c["want_p0_when_broken"],
                        note="仪器坏了 → 判据读不出真相；可信基的三行里点名这一条"))
        print("[LIMIT] %-6s %-28s p0=%s（判据漏抓，属可信基）" % (c["id"], c["label"], p0))

    rc_final, p0_final, total_final = paint()
    head = dict(cases=len(out),
                ok=sum(1 for r in out if r["verdict"] == "OK"),
                mismatch=sum(1 for r in out if r["verdict"] == "MISMATCH"),
                limits=len(lim),
                limits_as_expected=sum(1 for r in lim if r["expect_broken"]),
                restored_p0=p0_final, restored_rc=rc_final,
                restored_total=total_final[:110])
    print("SUMMARY " + json.dumps(head, ensure_ascii=False))
    write(RES, json.dumps(dict(head, cases=out, limits=lim), ensure_ascii=False, indent=1))
    print("写出 " + RES)
    return 0 if head["ok"] == head["cases"] and p0_final == "PASS" else 3


if __name__ == "__main__":
    sys.exit(main())
