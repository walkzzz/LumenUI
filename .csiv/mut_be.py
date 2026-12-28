#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-BE 变异检验：焦点环落地（第 38 盒字段 fo + 两侧 2px INK 内描边）。

四刀（每刀先跑 check_paint，再跑 check_api 留档）：
  BE-1 canvas 不画焦点环（drawFocus 直接 return）→ 预期 [FAIL] M2-BE canvas 焦点环
  BE-2 Pillow 不画焦点环（paint_focus 直接 return）→ 预期 [FAIL] M2-BE Pillow 后端焦点环同判
  BE-3 mark_focus 不标 fo（盒源 fo 恒 false）→ 预期 [FAIL] M2-BE ...
  BE-4 canvas 所有盒都画环（去掉 fo 判断）→ 预期 [FAIL] M2-BE canvas 焦点环（other_top 反向守卫）

判红口径（严格，不看 rc 直接算抓）：
  CAUGHT     预期门（check_paint）的输出里出现预期红行 `[FAIL] M2-BE ...`；
  GATE-ERR   某道门 rc!=0 但没打到预期红行（打印 rc + 红行/尾部，不算抓）；
  MISSED     两道门全绿（rc=0），变异逃逸；
  BAD-MUT    先 heal 再数，锚点在干净源里命中 != 1 处（绝不带脏源跑）。
并发保护：.csiv/_mut_be.lock（msvcrt 文件锁；进程被杀/关窗口时由 OS 自动释放）。
自愈：带 `变异 BE-n` 注释的残留行在开头先还原（上次被强杀留下的）；.mbt 被还原则先重建。
"""
import json
import os
import re
import subprocess
import sys
import time

ROOT = r"D:\forMoonbit365\LumenUI"
LM = os.path.join(ROOT, "probe", "lumen-moon")
CANVAS = os.path.join(ROOT, "assets", "render", "lumen_canvas.js")
PAINT = os.path.join(ROOT, "tools", "paint_layout.py")
LAYOUT = os.path.join(LM, "layout.mbt")
LOCK_PATH = os.path.join(ROOT, ".csiv", "_mut_be.lock")
RESULT_PATH = os.path.join(ROOT, ".csiv", "mut_be_result.json")

FOCUS_JS = "    if (b.fo !== true || b.vis === false) return;"
FOCUS_PY = "    if b.get(\"fo\") is not True or b.get(\"vis\") is False:\n        return img"
FOCUS_MBT = "      fo: ok && b.id == focus,"

MUTS = [
    {
        "id": "BE-1",
        "name": "BE-1 canvas 不画焦点环",
        "path": CANVAS,
        "old": "  function drawFocus(ctx, b) {\n" + FOCUS_JS,
        "new": "  function drawFocus(ctx, b) {\n    if (true) return;   // 变异 BE-1：canvas 不画焦点环",
        "expect_gate": "check_paint",
        "expect": "[FAIL] M2-BE canvas 焦点环",
    },
    {
        "id": "BE-2",
        "name": "BE-2 Pillow 不画焦点环",
        "path": PAINT,
        "old": FOCUS_PY,
        "new": "    if True:   # 变异 BE-2：Pillow 不画焦点环\n        return img",
        "expect_gate": "check_paint",
        "expect": "[FAIL] M2-BE Pillow 后端焦点环同判",
    },
    {
        "id": "BE-3",
        "name": "BE-3 mark_focus 不标 fo",
        "path": LAYOUT,
        "old": FOCUS_MBT,
        "new": "      fo: false,   // 变异 BE-3：盒源 fo 恒 false",
        "expect_gate": "check_paint",
        "expect": "[FAIL] M2-BE ",
    },
    {
        "id": "BE-4",
        "name": "BE-4 所有盒都画环",
        "path": CANVAS,
        "old": FOCUS_JS,
        "new": "    if (b.vis === false) return;   // 变异 BE-4：去掉 fo 判断，所有盒都画环",
        "expect_gate": "check_paint",
        "expect": "[FAIL] M2-BE canvas 焦点环",
    },
]

# 残留变异标记 → 原行（正则：容忍缩进/尾随空格差异；只认带 `变异 BE-n` 注释的行）
HEALS = [
    (CANVAS, re.compile(r"[ \t]*if \(true\) return;[^\n]*变异 BE-1[^\n]*"), FOCUS_JS),
    (CANVAS, re.compile(r"[ \t]*if \(b\.vis === false\) return;[^\n]*变异 BE-4[^\n]*"), FOCUS_JS),
    (PAINT, re.compile(r"[ \t]*if True:[^\n]*变异 BE-2[^\n]*\n[ \t]*return img"), FOCUS_PY),
    (LAYOUT, re.compile(r"[ \t]*fo: false,[^\n]*变异 BE-3[^\n]*"), FOCUS_MBT),
]

REBUILD = [["moon", "build", "--target", "js", "--release"],
           ["moon", "build", "--target", "native", "--release"]]

GATES = [
    ("check_paint", [sys.executable, os.path.join(ROOT, "tools", "check_paint.py")], ROOT),
    ("check_api", ["node", os.path.join(ROOT, "tools", "check_api.mjs")], ROOT),
]

BASE_ENV = dict(os.environ)
BASE_ENV["PYTHONIOENCODING"] = "utf-8"
BASE_ENV["PYTHONDONTWRITEBYTECODE"] = "1"
BASE_ENV["PYTHONUNBUFFERED"] = "1"


def read_lf(path):
    """返回 (原文, 是否 CRLF, 统一成 LF 的文本)。"""
    raw = open(path, encoding="utf-8", newline="").read()
    crlf = "\r\n" in raw
    return raw, crlf, raw.replace("\r\n", "\n")


def write_lf(path, text, crlf):
    out = text.replace("\n", "\r\n") if crlf else text
    open(path, "w", encoding="utf-8", newline="").write(out)


def heal():
    """把上次被强杀（关窗口）留下的 `变异 BE-n` 行还原成原行（只动这些行）。"""
    healed = []
    for path, rx, good in HEALS:
        _, crlf, src = read_lf(path)
        n = 0
        while rx.search(src):
            src = rx.sub(good, src, count=1)
            n += 1
            if n > 8:
                break
        if n:
            write_lf(path, src, crlf)
            healed.append((path, n))
    return healed


def leftover_markers():
    hits = []
    for path in (CANVAS, PAINT, LAYOUT):
        _, _, src = read_lf(path)
        for i, ln in enumerate(src.split("\n"), 1):
            if "变异 BE" in ln:
                hits.append("%s:%d %s" % (os.path.basename(path), i, ln.strip()[:90]))
    return hits


def run(cmd, cwd):
    t0 = time.time()
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=BASE_ENV)
    out = (p.stdout or "") + (p.stderr or "")
    return p.returncode, out, time.time() - t0


def rebuild():
    for cmd in REBUILD:
        rc, out, dt = run(cmd, LM)
        if rc != 0:
            return False, out[-300:], dt
    rc, out, dt = run([sys.executable, os.path.join(ROOT, "tools", "sync_api.py"), "--apply"], ROOT)
    return rc == 0, out[-300:], dt


def find_line(txt, needle):
    for ln in txt.splitlines():
        if needle in ln:
            return ln.strip()[:170]
    return None


def first_red(txt):
    for ln in txt.splitlines():
        s = ln.strip()
        if s.startswith("[FAIL]") or "FAILED" in ln or s.startswith("FAIL ") or "FAIL " in ln:
            return s[:170]
    return "(无红行)"


def tail(txt, n=240):
    s = txt.strip()
    return s[-n:]


def count_anchor(src, old):
    n = src.count(old)
    if n == 0 and "\r\n" not in old:
        n = src.count(old.replace("\n", "\r\n"))
    return n


def acquire_lock():
    f = open(LOCK_PATH, "a+", encoding="utf-8")
    try:
        import msvcrt
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        f.close()
        return None
    return f


def judge(mut, gate_outputs):
    exp_gate = mut["expect_gate"]
    exp = mut["expect"]
    for gname, rc, out, _dt in gate_outputs:
        if gname == exp_gate:
            hit = find_line(out, exp)
            if hit:
                return "CAUGHT", gname, hit
    for gname, rc, out, _dt in gate_outputs:
        if rc != 0:
            return ("GATE-ERR", gname,
                    "rc=%d 但没有预期红行 %r（首红：%s；尾部：%s）" % (rc, exp, first_red(out), tail(out)))
    return "MISSED", "", "两道门全绿（rc=0），变异逃逸"


def main():
    t_start = time.time()
    lock = acquire_lock()
    if lock is None:
        print("[LOCKED] 另一个 mut_be 正在运行（%s 被占用）——请关掉多余的窗口，只留一个。" % LOCK_PATH,
              flush=True)
        return 4
    try:
        print("[mut_be v2] 严格判红（预期 [FAIL] M2-BE 红行才算 CAUGHT）+ 单实例锁", flush=True)
        only = set(sys.argv[1:]) if len(sys.argv) > 1 else None
        healed = heal()
        if healed:
            names = "、".join("%s×%d" % (os.path.basename(p), n) for p, n in healed)
            print("healed stale mutation(s) from an interrupted run: " + names, flush=True)
            if any(p.endswith(".mbt") for p, _ in healed):
                print("  (.mbt healed -> rebuild js/native + sync_api)", flush=True)
                okb, blog, _ = rebuild()
                if not okb:
                    print("[BUILD-ERR] heal 后重建失败：" + blog[:200], flush=True)
                    return 2
        left = leftover_markers()
        if left:
            print("[BAD-MUT] heal 后源里仍有变异标记：", flush=True)
            for h in left:
                print("   " + h, flush=True)
            return 5

        rows = []
        restore_ok = True
        for mut in MUTS:
            name, path, old, new = mut["name"], mut["path"], mut["old"], mut["new"]
            if only and mut["id"] not in only:
                continue
            _, crlf, src = read_lf(path)
            hits = count_anchor(src, old)
            if hits != 1:
                rows.append({"id": name, "verdict": "BAD-MUT", "gate": "",
                             "detail": "锚点命中 %d 处" % hits, "gates": []})
                print(f"[BAD-MUT] {name}（锚点命中 {hits} 处）", flush=True)
                continue
            bak = src
            print("  -> %s ..." % name, flush=True)
            try:
                new_lf = new.replace("\r\n", "\n")
                write_lf(path, src.replace(old, new_lf, 1), crlf)
                if path.endswith(".mbt"):
                    okb, blog, dtb = rebuild()
                    if not okb:
                        rows.append({"id": name, "verdict": "BUILD-ERR", "gate": "",
                                     "detail": blog[:200], "gates": []})
                        print(f"[BUILD-ERR] {name}  {blog[:200]}", flush=True)
                        continue
                    print("     (rebuild %.1fs)" % dtb, flush=True)
                gate_outputs = []
                for gname, cmd, cwd in GATES:
                    rc, out, dt = run(cmd, cwd)
                    gate_outputs.append((gname, rc, out, dt))
                verdict, gate, detail = judge(mut, gate_outputs)
                gates = [{"gate": g, "rc": rc, "sec": round(dt, 1),
                          "expect_hit": (find_line(out, mut["expect"]) if g == mut["expect_gate"] else None),
                          "first_red": first_red(out)} for g, rc, out, dt in gate_outputs]
                rows.append({"id": name, "verdict": verdict, "gate": gate,
                             "detail": detail, "gates": gates})
                extra = "；".join("%s rc=%d %s" % (g["gate"], g["rc"], g["first_red"])
                                 for g in gates if g["first_red"] != "(无红行)")
                print(f"[{verdict}] {name}" + (f"  ← {gate}: {detail}" if gate else f"  {detail}"),
                      flush=True)
                if extra and verdict == "CAUGHT":
                    print("     " + extra, flush=True)
            finally:
                # 还原为变异前的原文（逐字节），并核对
                write_lf(path, bak, crlf)
                if read_lf(path)[2] != bak:
                    restore_ok = False
                    print("   !! restore 内容核对失败（%s）" % os.path.basename(path), flush=True)
                if path.endswith(".mbt"):
                    okr, rlog, dtr = rebuild()
                    if not okr:
                        restore_ok = False
                        print("   !! restore rebuild 失败：", rlog[:200], flush=True)

        caught = sum(1 for r in rows if r["verdict"] == "CAUGHT")
        payload = {"total": len(rows), "caught": caught, "restore_ok": restore_ok, "rows": rows,
                   "elapsed_s": round(time.time() - t_start, 1)}
        with open(RESULT_PATH, "w", encoding="utf-8", newline="\n") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1)
        print("\nCAUGHT %d/%d  (%.0fs)%s" % (caught, len(rows), time.time() - t_start,
                                            "" if restore_ok else "（restore 失败过）"), flush=True)
        return 0 if caught == len(rows) and restore_ok else 3
    finally:
        try:
            lock.close()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
