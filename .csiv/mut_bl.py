#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-BL 变异检验：图形件颜色落地（Divider.color / Icon.color → Box.ink → 两侧绘制）。

四刀（每刀只跑 check_paint）：
  BL-1 canvas Divider 忽略 ink（回退 LINE）           → 预期 FAIL [FAIL] M2-BL canvas
  BL-2 canvas Icon 忽略 ink（回退 MUTED）             → 预期 FAIL [FAIL] M2-BL canvas
  BL-3 Pillow Divider 忽略 ink（回退 BORDER）         → 预期 FAIL [FAIL] M2-BL Pillow
  BL-4 Pillow Icon 忽略 ink（回退 MUTED）             → 预期 FAIL [FAIL] M2-BL Pillow

判红口径（严格，不看 rc 直接算抓）：
  CAUGHT     预期门的输出里出现预期红行；
  GATE-ERR   某道门 rc!=0 但没打到预期红行（打印 rc + 首红/尾部，不算抓）；
  MISSED     所跑门全绿（rc=0），变异逃逸；
  BAD-MUT    先 heal 再数，锚点在干净源里命中 != 1 处（绝不带脏源跑）。
并发保护：.csiv/_mut_bl.lock（msvcrt 文件锁；进程被杀/关窗口时由 OS 自动释放）。
自愈：带 `变异 BL-n` 注释的残留行在开头先还原。
"""
import json
import os
import re
import subprocess
import sys
import time

ROOT = r"D:\forMoonbit365\LumenUI"
JS = os.path.join(ROOT, "assets", "render", "lumen_canvas.js")
PIL = os.path.join(ROOT, "tools", "paint_layout.py")
LOCK_PATH = os.path.join(ROOT, ".csiv", "_mut_bl.lock")
RESULT_PATH = os.path.join(ROOT, ".csiv", "mut_bl_result.json")

BL1_OLD = "        ctx.fillStyle = b.ink || LINE; ctx.fillRect(x, y, w, Math.max(1, h)); return;"
BL1_BAD = "        ctx.fillStyle = LINE; ctx.fillRect(x, y, w, Math.max(1, h)); return;   // 变异 BL-1：Divider 忽略 ink"

BL2_OLD = "        rr(ctx, x, y, w, h, 6 * S, b.ink || MUTED); return;"
BL2_BAD = "        rr(ctx, x, y, w, h, 6 * S, MUTED); return;   // 变异 BL-2：Icon 忽略 ink"

BL3_OLD = "        d.rectangle(r, fill=rgb_of(b.get(\"ink\"), BORDER))"
BL3_BAD = "        d.rectangle(r, fill=BORDER)   # 变异 BL-3：Divider 忽略 ink"

BL4_OLD = "        rounded(d, r, 6 * SCALE, fill=rgb_of(b.get(\"ink\"), MUTED))"
BL4_BAD = "        rounded(d, r, 6 * SCALE, fill=MUTED)   # 变异 BL-4：Icon 忽略 ink"

MUTS = [
    {"id": "BL-1", "name": "BL-1 canvas Divider 忽略 ink", "path": JS, "old": BL1_OLD, "new": BL1_BAD,
     "gates": ["check_paint"], "expect_gate": "check_paint", "expect": "[FAIL] M2-BL canvas"},
    {"id": "BL-2", "name": "BL-2 canvas Icon 忽略 ink", "path": JS, "old": BL2_OLD, "new": BL2_BAD,
     "gates": ["check_paint"], "expect_gate": "check_paint", "expect": "[FAIL] M2-BL canvas"},
    {"id": "BL-3", "name": "BL-3 Pillow Divider 忽略 ink", "path": PIL, "old": BL3_OLD, "new": BL3_BAD,
     "gates": ["check_paint"], "expect_gate": "check_paint", "expect": "[FAIL] M2-BL Pillow"},
    {"id": "BL-4", "name": "BL-4 Pillow Icon 忽略 ink", "path": PIL, "old": BL4_OLD, "new": BL4_BAD,
     "gates": ["check_paint"], "expect_gate": "check_paint", "expect": "[FAIL] M2-BL Pillow"},
]

HEALS = [
    (JS, re.compile(r"[ \t]*ctx\.fillStyle = LINE; ctx\.fillRect\(x, y, w, Math\.max\(1, h\)\); return;[^\n]*变异 BL-1[^\n]*"), BL1_OLD),
    (JS, re.compile(r"[ \t]*rr\(ctx, x, y, w, h, 6 \* S, MUTED\); return;[^\n]*变异 BL-2[^\n]*"), BL2_OLD),
    (PIL, re.compile(r"[ \t]*d\.rectangle\(r, fill=BORDER\)[^\n]*变异 BL-3[^\n]*"), BL3_OLD),
    (PIL, re.compile(r"[ \t]*rounded\(d, r, 6 \* SCALE, fill=MUTED\)[^\n]*变异 BL-4[^\n]*"), BL4_OLD),
]

GATE_CMDS = {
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
    for path in (JS, PIL):
        try:
            _, _, src = read_lf(path)
        except OSError:
            continue
        for i, ln in enumerate(src.split("\n"), 1):
            if "变异 BL" in ln:
                hits.append("%s:%d %s" % (os.path.basename(path), i, ln.strip()[:90]))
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
        print("[LOCKED] 另一个 mut_bl 正在运行（%s 被占用）——请只留一个窗口。" % LOCK_PATH, flush=True)
        return 4
    try:
        print("[mut_bl v1] 严格判红（预期红行才算 CAUGHT）+ 单实例锁", flush=True)
        only = set(sys.argv[1:]) if len(sys.argv) > 1 else None
        healed = heal()
        if healed:
            names = "、".join("%s×%d" % (os.path.basename(p), n) for p, n in healed)
            print("healed stale mutation(s) from an interrupted run: " + names, flush=True)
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
                    print("   !! restore 内容核对失败（%s）" % os.path.basename(path), flush=True)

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
