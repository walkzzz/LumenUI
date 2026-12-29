#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-BJ 变异检验：按下态（press 段 v9 + 第 40 盒字段 pr + 两侧 2px #475569 按下环）。

四刀（每刀只跑对应那道门）：
  BJ-1 parse_press 恒空（press 段被忽略）              → 预期 FAIL 50b（check_api）
  BJ-2 pr 不管可不可按下都标（绕过 actions 真源）      → 预期 FAIL 50b（check_api）
  BJ-3 canvas drawPress 把按下环画成白色（看不见）     → 预期 FAIL [FAIL] M2-BJ canvas 按下环（check_paint）
  BJ-4 Pillow draw_press 第一段用白色（看不见）        → 预期 FAIL [FAIL] M2-BJ Pillow 后端按下环同判（check_paint）

判红口径（严格，不看 rc 直接算抓）：
  CAUGHT     预期门的输出里出现预期红行；
  GATE-ERR   某道门 rc!=0 但没打到预期红行（打印 rc + 首红/尾部，不算抓）；
  MISSED     所跑门全绿（rc=0），变异逃逸；
  BAD-MUT    先 heal 再数，锚点在干净源里命中 != 1 处（绝不带脏源跑）。
并发保护：.csiv/_mut_bj.lock（msvcrt 文件锁；进程被杀/关窗口时由 OS 自动释放）。
自愈：带 `变异 BJ-n` 注释的残留行在开头先还原；.mbt/.js 被还原则先重建 + sync_api。
"""
import json
import os
import re
import subprocess
import sys
import time

ROOT = r"D:\forMoonbit365\LumenUI"
LM = os.path.join(ROOT, "probe", "lumen-moon")
PRESS = os.path.join(LM, "press.mbt")
LAYOUT = os.path.join(LM, "layout.mbt")
JS = os.path.join(ROOT, "assets", "render", "lumen_canvas.js")
PIL = os.path.join(ROOT, "tools", "paint_layout.py")
LOCK_PATH = os.path.join(ROOT, ".csiv", "_mut_bj.lock")
RESULT_PATH = os.path.join(ROOT, ".csiv", "mut_bj_result.json")

PH_OLD = "        if s[:i].to_owned() == \"press\" && press == \"\" {"
PH_BAD = "        if false && s[:i].to_owned() == \"press\" && press == \"\" {   // 变异 BJ-1：parse_press 恒空"

PR_OLD = "      pr: ok && b.id == press,"
PR_BAD = "      pr: press != \"\" && b.id == press,   // 变异 BJ-2：不管可不可按下都标"

JS_OLD = "      ctx.fillStyle = PRESS_RING;"
JS_BAD = "      ctx.fillStyle = '#ffffff';   // 变异 BJ-3：按下环画成白色（看不见）"

PIL_OLD = "    t = PRESS_W * SCALE\n    d.rectangle([x, y, x + w - 1, y + t - 1], fill=PRESS_RING)"
PIL_BAD = "    t = PRESS_W * SCALE\n    d.rectangle([x, y, x + w - 1, y + t - 1], fill=WHITE)   # 变异 BJ-4：顶段画白（看不见）"

MUTS = [
    {"id": "BJ-1", "name": "BJ-1 parse_press 恒空", "path": PRESS, "old": PH_OLD, "new": PH_BAD,
     "gates": ["check_api"], "expect_gate": "check_api", "expect": "FAIL 50b"},
    {"id": "BJ-2", "name": "BJ-2 pr 不管可不可按下都标", "path": LAYOUT, "old": PR_OLD, "new": PR_BAD,
     "gates": ["check_api"], "expect_gate": "check_api", "expect": "FAIL 50b"},
    {"id": "BJ-3", "name": "BJ-3 canvas 按下环画成白色", "path": JS, "old": JS_OLD, "new": JS_BAD,
     "gates": ["check_paint"], "expect_gate": "check_paint", "expect": "[FAIL] M2-BJ canvas"},
    {"id": "BJ-4", "name": "BJ-4 Pillow 按下环顶段画白", "path": PIL, "old": PIL_OLD, "new": PIL_BAD,
     "gates": ["check_paint"], "expect_gate": "check_paint", "expect": "[FAIL] M2-BJ Pillow"},
]

HEALS = [
    (PRESS, re.compile(r"[ \t]*if false && s\[:i\]\.to_owned\(\) == \"press\"[^\n]*变异 BJ-1[^\n]*"), PH_OLD),
    (LAYOUT, re.compile(r"[ \t]*pr: press != \"\" && b\.id == press,[^\n]*变异 BJ-2[^\n]*"), PR_OLD),
    (JS, re.compile(r"[ \t]*ctx\.fillStyle = '#ffffff';[^\n]*变异 BJ-3[^\n]*"), JS_OLD),
    (PIL, re.compile(r"[ \t]*d\.rectangle\(\[x, y, x \+ w - 1, y \+ t - 1\], fill=WHITE\)[^\n]*变异 BJ-4[^\n]*"), PIL_OLD),
]

REBUILD = [["moon", "build", "--target", "js", "--release"],
           ["moon", "build", "--target", "native", "--release"]]

GATE_CMDS = {
    "check_api": ["node", os.path.join(ROOT, "tools", "check_api.mjs")],
    "check_paint": [sys.executable, os.path.join(ROOT, "tools", "check_paint.py")],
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
    healed = []
    for path, rx, good in HEALS:
        _, crlf, src = read_lf(path)
        n = 0
        while rx.search(src):
            src = rx.sub(lambda _m, g=good: g, src, count=1)
            n += 1
            if n > 8:
                break
        if n:
            write_lf(path, src, crlf)
            healed.append((path, n))
    return healed


def leftover_markers():
    hits = []
    for path in (PRESS, LAYOUT, JS, PIL):
        try:
            _, _, src = read_lf(path)
        except OSError:
            continue
        for i, ln in enumerate(src.split("\n"), 1):
            if "变异 BJ" in ln:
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
        if s.startswith("[FAIL]") or s.startswith("FAIL ") or "FAILED" in ln:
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
        print("[LOCKED] 另一个 mut_bj 正在运行（%s 被占用）——请只留一个窗口。" % LOCK_PATH, flush=True)
        return 4
    try:
        print("[mut_bj v1] 严格判红（预期红行才算 CAUGHT）+ 单实例锁", flush=True)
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
                write_lf(path, src.replace(old, new.replace("\r\n", "\n"), 1), crlf)
                okb, blog, _dtb = rebuild()
                if not okb:
                    rows.append({"id": name, "verdict": "BUILD-ERR", "gate": "",
                                 "detail": blog[:200], "gates": []})
                    print(f"[BUILD-ERR] {name}  {blog[:200]}", flush=True)
                    continue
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
                    print("   !! restore 内容核对失败（%s）" % os.path.basename(path), flush=True)
                if path in (PRESS, LAYOUT):
                    okr, rlog, _dtr = rebuild()
                    if not okr:
                        restore_ok = False
                        print("   !! restore rebuild 失败：", rlog[:200], flush=True)

        caught = sum(1 for r in rows if r["verdict"] == "CAUGHT")
        payload = {"total": len(rows), "caught": caught, "restore_ok": restore_ok, "rows": rows,
                   "elapsed_s": round(time.time() - t_start, 1)}
        with open(RESULT_PATH, "w", encoding="utf-8", newline="\n") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print("\nCAUGHT %d/%d  restore_ok=%s  elapsed=%.1fs  result=%s"
              % (caught, len(rows), restore_ok, payload["elapsed_s"], RESULT_PATH), flush=True)
        return 0 if (caught == len(rows) == 4 and restore_ok) else 1
    finally:
        try:
            lock.close()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
