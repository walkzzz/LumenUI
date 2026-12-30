#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-BM 变异检验：Avatar.shape 落地（Circle/Rounded/Square → 第 41 盒字段 shape → 两侧绘制）。

四刀（每刀只跑对应那道门）：
  BM-1 shape_of 恒空（shape 不进盒）                    → 预期 FAIL 52b（check_api）
  BM-2 canvas Avatar 忽略 shape，恒画椭圆               → 预期 FAIL [FAIL] M2-BM canvas（check_paint）
  BM-3 Pillow Avatar 忽略 shape，恒画椭圆               → 预期 FAIL [FAIL] M2-BM Pillow（check_paint）
  BM-4 shape_of 把 Rounded 折成 circle                  → 预期 FAIL 52b（check_api）

判红口径（严格，不看 rc 直接算抓）：
  CAUGHT     预期门的输出里出现预期红行；
  GATE-ERR   某道门 rc!=0 但没打到预期红行（打印 rc + 首红/尾部，不算抓）；
  MISSED     所跑门全绿（rc=0），变异逃逸；
  BAD-MUT    先 heal 再数，锚点在干净源里命中 != 1 处（绝不带脏源跑）。
并发保护：.csiv/_mut_bm.lock（msvcrt 文件锁；进程被杀/关窗口时由 OS 自动释放）。
自愈：带 `变异 BM-n` 注释的残留行在开头先还原；.mbt 被还原则重建 js/native + sync_api。
"""
import json
import os
import re
import subprocess
import sys
import time

ROOT = r"D:\forMoonbit365\LumenUI"
LM = os.path.join(ROOT, "probe", "lumen-moon")
LAYOUT = os.path.join(LM, "layout.mbt")
JS = os.path.join(ROOT, "assets", "render", "lumen_canvas.js")
PIL = os.path.join(ROOT, "tools", "paint_layout.py")
LOCK_PATH = os.path.join(ROOT, ".csiv", "_mut_bm.lock")
RESULT_PATH = os.path.join(ROOT, ".csiv", "mut_bm_result.json")

BM1_OLD = "  if node.kind != \"Avatar\" {\n    return \"\"\n  }\n  let raw = str_field(node.fields, \"shape\")"
BM1_BAD = "  if true {   // 变异 BM-1：shape_of 恒空\n    return \"\"\n  }\n  let raw = str_field(node.fields, \"shape\")"

BM2_OLD = "        const avShape = b.shape || 'circle';"
BM2_BAD = "        const avShape = 'circle';   // 变异 BM-2：canvas 忽略 shape"

BM3_OLD = "        av_shape = b.get(\"shape\") or \"circle\""
BM3_BAD = "        av_shape = \"circle\"   # 变异 BM-3：Pillow 忽略 shape"

BM4_OLD = "  } else if raw == \"Rounded\" {\n    \"rounded\"\n  } else if raw == \"Square\" {"
BM4_BAD = "  } else if raw == \"Rounded\" {\n    \"circle\"   // 变异 BM-4：Rounded 折成 circle\n  } else if raw == \"Square\" {"

MUTS = [
    {"id": "BM-1", "name": "BM-1 shape_of 恒空", "path": LAYOUT, "old": BM1_OLD, "new": BM1_BAD,
     "gates": ["check_api"], "expect_gate": "check_api", "expect": "FAIL 52b"},
    {"id": "BM-2", "name": "BM-2 canvas Avatar 恒画椭圆", "path": JS, "old": BM2_OLD, "new": BM2_BAD,
     "gates": ["check_paint"], "expect_gate": "check_paint", "expect": "[FAIL] M2-BM canvas"},
    {"id": "BM-3", "name": "BM-3 Pillow Avatar 恒画椭圆", "path": PIL, "old": BM3_OLD, "new": BM3_BAD,
     "gates": ["check_paint"], "expect_gate": "check_paint", "expect": "[FAIL] M2-BM Pillow"},
    {"id": "BM-4", "name": "BM-4 shape_of 把 Rounded 折成 circle", "path": LAYOUT, "old": BM4_OLD, "new": BM4_BAD,
     "gates": ["check_api"], "expect_gate": "check_api", "expect": "FAIL 52b"},
]

HEALS = [
    (LAYOUT, re.compile(r"[ \t]*if true \{[^\n]*变异 BM-1[^\n]*\n[ \t]*return \"\"\n[ \t]*\}\n[ \t]*let raw = str_field\(node\.fields, \"shape\"\)"), BM1_OLD),
    (JS, re.compile(r"[ \t]*const avShape = 'circle';[^\n]*变异 BM-2[^\n]*"), BM2_OLD),
    (PIL, re.compile(r"[ \t]*av_shape = \"circle\"[^\n]*变异 BM-3[^\n]*"), BM3_OLD),
    (LAYOUT, re.compile(r"[ \t]*\"circle\"[^\n]*变异 BM-4[^\n]*\n[ \t]*\} else if raw == \"Square\" \{"), BM4_OLD),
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
    for path in (LAYOUT, JS, PIL):
        try:
            _, _, src = read_lf(path)
        except OSError:
            continue
        for i, ln in enumerate(src.split("\n"), 1):
            if "变异 BM" in ln:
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
        print("[LOCKED] 另一个 mut_bm 正在运行（%s 被占用）——请只留一个窗口。" % LOCK_PATH, flush=True)
        return 4
    try:
        print("[mut_bm v1] 严格判红（预期红行才算 CAUGHT）+ 单实例锁", flush=True)
        only = set(sys.argv[1:]) if len(sys.argv) > 1 else None
        healed = heal()
        if healed:
            names = "、".join("%s×%d" % (os.path.basename(p), n) for p, n in healed)
            print("healed stale mutation(s) from an interrupted run: " + names, flush=True)
            if any(p == LAYOUT for p, _ in healed):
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
                if path == LAYOUT:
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
                if path == LAYOUT:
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
