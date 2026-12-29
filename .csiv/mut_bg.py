#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-BG 变异检验：方向键焦点导航（空间选焦）。

四刀（每刀先跑 check_api，再跑 moon test 留档）：
  BG-1 不计垂直偏差（score = primary）→ 预期 FAIL 48c
  BG-2 无候选仍报 handled=true（边界不环绕失效）→ 预期 FAIL 48b
  BG-3 去掉无焦点早退（cur=="" 也去选焦）→ 预期 FAIL 48d
  BG-4 方向键不查模态作用域（用全表 order）→ 预期 FAIL 48e

判红口径（严格，不看 rc 直接算抓）：
  CAUGHT     预期门（check_api）的输出里出现预期红行（`FAIL 48b/48c/48d/48e`）；
  GATE-ERR   某道门 rc!=0 但没打到预期红行（打印 rc + 红行/尾部，不算抓）；
  MISSED     两道门全绿（rc=0），变异逃逸；
  BAD-MUT    先 heal 再数，锚点在干净源里命中 != 1 处（绝不带脏源跑）。
并发保护：.csiv/_mut_bg.lock（msvcrt 文件锁；进程被杀/关窗口时由 OS 自动释放）。
自愈：带 `变异 BG-n` 注释的残留行在开头先还原；.mbt 被还原则先重建。
"""
import json
import os
import re
import subprocess
import sys
import time

ROOT = r"D:\forMoonbit365\LumenUI"
LM = os.path.join(ROOT, "probe", "lumen-moon")
FOCUS = os.path.join(LM, "focus.mbt")
LOCK_PATH = os.path.join(ROOT, ".csiv", "_mut_bg.lock")
RESULT_PATH = os.path.join(ROOT, ".csiv", "mut_bg_result.json")

SCORE_OLD = "      let score = d_primary + 2 * d_perp"
SCORE_BAD = "      let score = d_primary   // 变异 BG-1：不计垂直偏差"

NOCAND_OLD = "    let nf = arrow_target(raw0, order, cur, key)\n    if nf == \"\" {\n      return { handled: false, key, focus: cur, state: normalized, boxes: boxes0 }\n    }"
NOCAND_BAD = "    let nf = arrow_target(raw0, order, cur, key)\n    if nf == \"\" {\n      return { handled: true, key, focus: cur, state: normalized, boxes: boxes0 }   // 变异 BG-2：无候选仍报 handled=true\n    }"

NOFOCUS_OLD = "    // M2-BG：方向键空间选焦。无当前焦点 → 不接管（方向键没有「顺序起点」）；无候选 → 不动。\n    if cur == \"\" {\n      return { handled: false, key, focus: \"\", state: normalized, boxes: boxes0 }\n    }"
NOFOCUS_BAD = "    // M2-BG：方向键空间选焦。无当前焦点 → 不接管（方向键没有「顺序起点」）；无候选 → 不动。\n    // 变异 BG-3：去掉无焦点早退（cur==\"\" 也去选焦）"

SCOPE_OLD = "    let nf = arrow_target(raw0, order, cur, key)"
SCOPE_BAD = "    let nf = arrow_target(raw0, focus_order(nodes, raw0, \"\"), cur, key)   // 变异 BG-4：方向键不查模态作用域"

MUTS = [
    {
        "id": "BG-1",
        "name": "BG-1 不计垂直偏差",
        "path": FOCUS,
        "old": SCORE_OLD,
        "new": SCORE_BAD,
        "expect_gate": "check_api",
        "expect": "FAIL 48c",
    },
    {
        "id": "BG-2",
        "name": "BG-2 无候选仍报 handled=true",
        "path": FOCUS,
        "old": NOCAND_OLD,
        "new": NOCAND_BAD,
        "expect_gate": "check_api",
        "expect": "FAIL 48b",
    },
    {
        "id": "BG-3",
        "name": "BG-3 无焦点也去选焦",
        "path": FOCUS,
        "old": NOFOCUS_OLD,
        "new": NOFOCUS_BAD,
        "expect_gate": "check_api",
        "expect": "FAIL 48d",
    },
    {
        "id": "BG-4",
        "name": "BG-4 方向键不查模态作用域",
        "path": FOCUS,
        "old": SCOPE_OLD,
        "new": SCOPE_BAD,
        "expect_gate": "check_api",
        "expect": "FAIL 48e",
    },
]

# 残留变异标记 → 原行（正则：容忍缩进/尾随空格差异；只认带 `变异 BG-n` 注释的行）
HEALS = [
    (FOCUS, re.compile(r"[ \t]*let score = d_primary[^\n]*变异 BG-1[^\n]*"), SCORE_OLD),
    (FOCUS, re.compile(r"[ \t]*return \{ handled: true, key, focus: cur, state: normalized, boxes: boxes0 \}[^\n]*变异 BG-2[^\n]*"),
     "      return { handled: false, key, focus: cur, state: normalized, boxes: boxes0 }"),
    (FOCUS, re.compile(r"[ \t]*// 变异 BG-3[^\n]*\n"), ""),
    (FOCUS, re.compile(r"[ \t]*let nf = arrow_target\(raw0, focus_order\(nodes, raw0, \"\"\), cur, key\)[^\n]*变异 BG-4[^\n]*"),
     SCOPE_OLD),
]

REBUILD = [["moon", "build", "--target", "js", "--release"],
           ["moon", "build", "--target", "native", "--release"]]

GATES = [
    ("check_api", ["node", os.path.join(ROOT, "tools", "check_api.mjs")], ROOT),
    ("moon test", ["moon", "test"], LM),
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
    """把上次被强杀（关窗口）留下的 `变异 BG-n` 行还原成原行（只动这些行）。"""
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
    _, _, src = read_lf(FOCUS)
    for i, ln in enumerate(src.split("\n"), 1):
        if "变异 BG" in ln:
            hits.append("%s:%d %s" % (os.path.basename(FOCUS), i, ln.strip()[:90]))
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
        print("[LOCKED] 另一个 mut_bg 正在运行（%s 被占用）——请关掉多余的窗口，只留一个。" % LOCK_PATH,
              flush=True)
        return 4
    try:
        print("[mut_bg v2] 严格判红（预期 FAIL 48x 红行才算 CAUGHT）+ 单实例锁", flush=True)
        only = set(sys.argv[1:]) if len(sys.argv) > 1 else None
        healed = heal()
        if healed:
            names = "、".join("%s×%d" % (os.path.basename(p), n) for p, n in healed)
            print("healed stale mutation(s) from an interrupted run: " + names, flush=True)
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
                okb, blog, _dtb = rebuild()
                if not okb:
                    rows.append({"id": name, "verdict": "BUILD-ERR", "gate": "",
                                 "detail": blog[:200], "gates": []})
                    print(f"[BUILD-ERR] {name}  {blog[:200]}", flush=True)
                    continue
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
                write_lf(path, bak, crlf)
                if read_lf(path)[2] != bak:
                    restore_ok = False
                    print("   !! restore 内容核对失败（%s）" % os.path.basename(path), flush=True)
                okr, rlog, _dtr = rebuild()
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
