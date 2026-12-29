#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-BH 变异检验：Obscura / Podman 无头渲染适配（5 刀）。

  BH-1 忽略 LUMEN_BROWSER=obscura（退回 Chrome）→ 预期 check_skip S1b FAIL
  BH-2 原生 Obscura DOM 命令退化成 Chrome         → 预期 check_obscura O3 FAIL
  BH-3 #px 不还原 HTML 实体                        → 预期 check_obscura O5 FAIL
  BH-4 collect 忽略探针 ok=false                    → 预期 check_obscura O7 FAIL
  BH-5 Podman 容器去掉 --network=none               → 预期 check_obscura O11 FAIL

判红口径（严格，不看 rc 直接算抓）：
  CAUGHT     预期门输出里出现预期红行（如 `[FAIL] O3` / `[FAIL] S1b`）；
  GATE-ERR   某道门 rc!=0 但没打到预期红行（不算抓）；
  MISSED     所跑门全绿（rc=0），变异逃逸；
  BAD-MUT    先 heal 再数，锚点在干净源里命中 != 1 处（绝不带脏源跑）。
并发保护：.csiv/_mut_bh.lock（msvcrt 文件锁）。
自愈：带 `变异 BH-n` 注释的残留行在开头先还原。
"""
import json
import os
import re
import subprocess
import sys
import time

ROOT = r"D:\forMoonbit365\LumenUI"
CPX = os.path.join(ROOT, "tools", "canvas_px.py")
LOCK_PATH = os.path.join(ROOT, ".csiv", "_mut_bh.lock")
RESULT_PATH = os.path.join(ROOT, ".csiv", "mut_bh_result.json")

BH1_OLD = "    want_obscura = sel == \"obscura\" or (sel == \"\" and bool(obs) and obs.lower() not in _OFF)"
BH1_NEW = "    want_obscura = (sel == \"\" and bool(obs) and obs.lower() not in _OFF)   # 变异 BH-1：忽略 LUMEN_BROWSER=obscura，退回 Chrome"

BH2_OLD = "        argv = [exe, \"fetch\", url, \"--dump\", \"html\", \"--quiet\", \"--timeout\", str(secs)]"
BH2_NEW = "        argv = [exe, \"--headless=new\", \"--dump-dom\", url]   # 变异 BH-2：原生 Obscura DOM 退化成 Chrome"

BH3_OLD = "    body = html_unescape(m.group(1)).strip()"
BH3_NEW = "    body = m.group(1).strip()   # 变异 BH-3：#px 不还原 HTML 实体"

BH4_OLD = ("    if obj.get(\"ok\") is False:\n"
           "        return {\"ok\": False, \"why\": \"探针页报错：\" + str(obj.get(\"why\") or \"未知\"),\n"
           "                \"screens\": obj.get(\"screens\") or {}, \"via\": kind}")
BH4_NEW = ("    if False:   # 变异 BH-4：collect 忽略探针 ok=false\n"
           "        return {\"ok\": False, \"why\": \"探针页报错：\" + str(obj.get(\"why\") or \"未知\"),\n"
           "                \"screens\": obj.get(\"screens\") or {}, \"via\": kind}")

BH5_OLD = ("    argv = [exe, \"run\", \"--network=none\", \"--cap-drop=all\",\n"
           "            \"--security-opt\", \"no-new-privileges\"]")
BH5_NEW = ("    argv = [exe, \"run\", \"--cap-drop=all\",   # 变异 BH-5：Podman 去掉 --network=none\n"
           "            \"--security-opt\", \"no-new-privileges\"]")

MUTS = [
    {"id": "BH-1", "name": "BH-1 忽略 LUMEN_BROWSER=obscura",
     "path": CPX, "old": BH1_OLD, "new": BH1_NEW,
     "gates": ["check_obscura", "check_skip"], "expect_gate": "check_skip", "expect": "[FAIL] S1b"},
    {"id": "BH-2", "name": "BH-2 原生 Obscura DOM 退化成 Chrome",
     "path": CPX, "old": BH2_OLD, "new": BH2_NEW,
     "gates": ["check_obscura"], "expect_gate": "check_obscura", "expect": "[FAIL] O3"},
    {"id": "BH-3", "name": "BH-3 #px 不还原 HTML 实体",
     "path": CPX, "old": BH3_OLD, "new": BH3_NEW,
     "gates": ["check_obscura"], "expect_gate": "check_obscura", "expect": "[FAIL] O5"},
    {"id": "BH-4", "name": "BH-4 collect 忽略探针 ok=false",
     "path": CPX, "old": BH4_OLD, "new": BH4_NEW,
     "gates": ["check_obscura"], "expect_gate": "check_obscura", "expect": "[FAIL] O7"},
    {"id": "BH-5", "name": "BH-5 Podman 去掉 --network=none",
     "path": CPX, "old": BH5_OLD, "new": BH5_NEW,
     "gates": ["check_obscura"], "expect_gate": "check_obscura", "expect": "[FAIL] O11"},
]

HEALS = [
    (re.compile(r"[ \t]*want_obscura = [^\n]*变异 BH-1[^\n]*"), BH1_OLD),
    (re.compile(r"[ \t]*argv = \[exe, \"--headless=new\", \"--dump-dom\", url\][^\n]*变异 BH-2[^\n]*"), BH2_OLD),
    (re.compile(r"[ \t]*body = m\.group\(1\)\.strip\(\)[^\n]*变异 BH-3[^\n]*"), BH3_OLD),
    (re.compile(r"[ \t]*if False:[^\n]*变异 BH-4[^\n]*"), "    if obj.get(\"ok\") is False:"),
    (re.compile(r"[ \t]*argv = \[exe, \"run\", \"--cap-drop=all\",[^\n]*变异 BH-5[^\n]*"),
     "    argv = [exe, \"run\", \"--network=none\", \"--cap-drop=all\","),
]

GATE_CMDS = {
    "check_obscura": [sys.executable, os.path.join(ROOT, "tools", "check_obscura.py")],
    "check_skip": [sys.executable, os.path.join(ROOT, "tools", "check_skip.py")],
}

BASE_ENV = dict(os.environ)
BASE_ENV["PYTHONIOENCODING"] = "utf-8"
BASE_ENV["PYTHONDONTWRITEBYTECODE"] = "1"
BASE_ENV["PYTHONUNBUFFERED"] = "1"


def read_lf(path):
    raw = open(path, encoding="utf-8", newline="").read()
    crlf = "\r\n" in raw
    return raw, crlf, raw.replace("\r\n", "\n")


def write_lf(path, text, crlf):
    out = text.replace("\n", "\r\n") if crlf else text
    open(path, "w", encoding="utf-8", newline="").write(out)


def heal():
    _, crlf, src = read_lf(CPX)
    n = 0
    for rx, good in HEALS:
        k = 0
        while rx.search(src) and k < 8:
            src = rx.sub(lambda _m, g=good: g, src, count=1)
            k += 1
            n += 1
    if n:
        write_lf(CPX, src, crlf)
    return n


def leftover_markers():
    hits = []
    _, _, src = read_lf(CPX)
    for i, ln in enumerate(src.split("\n"), 1):
        if "变异 BH" in ln:
            hits.append("canvas_px.py:%d %s" % (i, ln.strip()[:110]))
    return hits


def run(cmd, cwd):
    t0 = time.time()
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=BASE_ENV)
    out = (p.stdout or "") + (p.stderr or "")
    return p.returncode, out, time.time() - t0


def find_line(txt, needle):
    for ln in txt.splitlines():
        if needle in ln:
            return ln.strip()[:170]
    return None


def first_red(txt):
    for ln in txt.splitlines():
        s = ln.strip()
        if s.startswith("[FAIL]"):
            return s[:170]
    for ln in txt.splitlines():
        s = ln.strip()
        if "FAIL " in s or "Traceback" in s or "Error" in s:
            return s[:170]
    return "(无红行)"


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
    exp_gate, exp = mut["expect_gate"], mut["expect"]
    for gname, rc, out, _dt in gate_outputs:
        if gname == exp_gate:
            hit = find_line(out, exp)
            if hit:
                return "CAUGHT", gname, hit
    for gname, rc, out, _dt in gate_outputs:
        if rc != 0:
            return "GATE-ERR", gname, "rc=%d 但没有预期红行 %r（首红：%s）" % (rc, exp, first_red(out))
    return "MISSED", "", "所跑门全绿（rc=0），变异逃逸"


def main():
    t_start = time.time()
    lock = acquire_lock()
    if lock is None:
        print("[LOCKED] 另一个 mut_bh 正在运行（%s 被占用）——请只留一个窗口。" % LOCK_PATH, flush=True)
        return 4
    try:
        print("[mut_bh v1] 严格判红（预期 [FAIL] O*/S1b 红行才算 CAUGHT）+ 单实例锁", flush=True)
        only = set(sys.argv[1:]) if len(sys.argv) > 1 else None
        nheal = heal()
        if nheal:
            print("healed %d stale mutation marker(s) from an interrupted run" % nheal, flush=True)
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
                write_lf(path, src.replace(old, new.replace("\r\n", "\n"), 1), crlf)
                gate_outputs = []
                for gname in mut["gates"]:
                    rc, out, dt = run(GATE_CMDS[gname], ROOT)
                    gate_outputs.append((gname, rc, out, dt))
                verdict, gate, detail = judge(mut, gate_outputs)
                gates = [{"gate": g, "rc": rc, "sec": round(dt, 1),
                          "expect_hit": (find_line(out, mut["expect"]) if g == mut["expect_gate"] else None),
                          "first_red": first_red(out)} for g, rc, out, dt in gate_outputs]
                rows.append({"id": name, "verdict": verdict, "gate": gate,
                             "detail": detail, "gates": gates})
                print(f"[{verdict}] {name}" + (f"  ← {gate}: {detail}" if gate else f"  {detail}"),
                      flush=True)
            finally:
                write_lf(path, bak, crlf)
                if read_lf(path)[2] != bak:
                    restore_ok = False
                    print("   !! restore 内容核对失败（canvas_px.py）", flush=True)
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
