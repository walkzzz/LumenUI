# -*- coding: utf-8 -*-
"""M2-BH A′ 双轨：Podman/Obscura 轨的 check_paint 判读器。

口径（docs/规格卡-M2-BH-obscura.md）：
  - 默认 Chrome 轨：154/154 全绿（计分轨）；
  - Podman/Obscura 轨：几何判据真跑；文字面 12 条因 Obscura 0.3.0 Canvas2D 缺口逐条 SKIP + 原因；
    期望 TOTAL 154、红 0、skip 12，且每条 [SKIP] 都带 `canvas-text-gap`（不许把其它不可测混进来当绿/当预期）。
退出码：0 = 符合 A′ 预期；3 = 不符合（红、skip 数不对、或 SKIP 原因不是 text-gap）。
落盘：.csiv/_obscura_live_out.txt（完整输出）、.csiv/_obscura_live_result.json（判读结果）。
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPECT_TOTAL = 154
EXPECT_SKIP = 12
LOG_PATH = os.path.join(ROOT, ".csiv", "_obscura_live_out.txt")
RES_PATH = os.path.join(ROOT, ".csiv", "_obscura_live_result.json")


def main():
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    log = open(LOG_PATH, "w", encoding="utf-8", newline="\n")

    def emit(s):
        sys.stdout.write(s)
        sys.stdout.flush()
        log.write(s)
        log.flush()

    p = subprocess.Popen([sys.executable, "tools/check_paint.py"], cwd=ROOT, env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace", bufsize=1)
    lines = []
    for line in p.stdout:
        emit(line)
        lines.append(line.rstrip("\n"))
    rc = p.wait()
    skips = [ln for ln in lines if ln.startswith("[SKIP]")]
    fails = [ln for ln in lines if ln.startswith("[FAIL]")]
    total = [ln for ln in lines if ln.startswith("TOTAL ")]
    m = re.search(r"TOTAL\s+(\d+)\s*项，红\s+(\d+)，skip\s+(\d+)", total[-1] if total else "")
    n, red, skip = (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else (-1, -1, -1)
    gap = [ln for ln in skips if "canvas-text-gap" in ln]
    other_skips = [ln for ln in skips if "canvas-text-gap" not in ln]
    ok = (rc == 3 and n == EXPECT_TOTAL and red == 0 and skip == EXPECT_SKIP
          and len(skips) == EXPECT_SKIP and len(fails) == 0
          and len(gap) == EXPECT_SKIP and not other_skips)
    emit("\n=== A′ Podman/Obscura 轨判读 ===\n")
    emit("check_paint rc=%d  TOTAL=%d 红=%d skip=%d（期望 %d/%d/%d）\n" % (
        rc, n, red, skip, EXPECT_TOTAL, 0, EXPECT_SKIP))
    emit("SKIP 带 canvas-text-gap：%d/%d；非 text-gap SKIP：%d；FAIL 行：%d\n" % (
        len(gap), len(skips), len(other_skips), len(fails)))
    if other_skips:
        emit("非预期 SKIP：\n")
        for ln in other_skips[:8]:
            emit("  " + ln[:200] + "\n")
    if fails:
        emit("FAIL：\n")
        for ln in fails[:20]:
            emit("  " + ln[:240] + "\n")
    verdict = ("A′ 轨：PASS（几何真跑，文字面 12 条 SKIP 带原因；非计分轨，不计入 154 计分）"
               if ok else "A′ 轨：FAIL")
    emit(verdict + "\n")
    payload = {
        "ok": ok, "check_paint_rc": rc, "total": n, "red": red, "skip": skip,
        "expect": {"total": EXPECT_TOTAL, "red": 0, "skip": EXPECT_SKIP},
        "skip_count": len(skips), "text_gap_skips": len(gap),
        "other_skips": other_skips[:20],
        "fail_lines": fails[:20],
        "verdict": verdict,
    }
    try:
        with open(RES_PATH, "w", encoding="utf-8", newline="\n") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1)
    except OSError:
        pass
    log.close()
    return 0 if ok else 3


if __name__ == "__main__":
    sys.exit(main())
