"""Lumen 全套门禁（M2-H 新增，M2-J 加到七道，M2-L 加构建）。

为什么要有这个入口：本段的真事故之一就是「改完实现忘了抬基线」——`moon test` 已经 110，
`tools/check_tests.py` 里还写着 108，单看 `moon test` 全绿就会误判门禁全绿。
分散手跑五道命令，漏掉一道没人会发现；串成一个入口，任一道红就整体红。

八道（顺序即依赖顺序，前面的红了后面照跑，以便一次看全）：
  0. build js            先重建产物（M2-L 补：此前 check_api/build_viewer 读的是上次构建的残留）
  1. moon test          库包 + cmd/api（真用例数）
  2. check_tests.py     用例数基线（防止用例被删/包被漏收集）
  3. check_api.mjs      API 契约 20 段
  4. build_viewer.py    11 屏双后端盒数一致
  5. check_pages.py     页面脚本顺序与自洽
  6. check_ledger.py    台账派生视图不许比真相源少字段
  7. check_paint.py     绘制层两侧同表（像素级：Canvas 与 Pillow 的禁用色必须一致）

退出码：0 = 全绿；3 = 有一道红（不是「跑完了」就算绿）
"""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROBE = ROOT / "probe" / "lumen-moon"


def run(name, args, cwd):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (p.stdout or "") + (p.stderr or "")
    tail = [ln for ln in out.splitlines() if ln.strip()][-1:] or [""]
    ok = p.returncode == 0
    print(f"[{'PASS' if ok else 'FAIL'}] {name}  rc={p.returncode}  {tail[0][:90]}")
    if not ok:
        for ln in [ln for ln in out.splitlines() if ln.strip()][-8:]:
            print("      ", ln[:150])
    return ok, p.returncode


def build_js_artifact():
        """M2-L：把 js 产物重建成 check_api / build_viewer 真正读的那份。

        此前门禁没有任何构建步骤：`check_api` 读 `assets/render/lumen_api.js`，
        `build_viewer` 读 `_build/.../cmd/web/web.js`，两者都是**上一次构建的残留**。
        于是「源码改坏了但没重建」时门禁照样全绿——本轮 M2-L 实测撞到过一次
        （`mark_checked` 被改成恒 false，`check_api` 仍 `RESULT OK`，只有 `moon test` 红）。
        变异检验要求「变异必须穿过构建这道门」，门禁入口自己也得穿过它。
        """
        ok, rc = run("build_js", ["moon", "build", "--target", "js", "--release"], PROBE)
        if not ok:
            return False, rc
        src = PROBE / "_build" / "js" / "release" / "build" / "cmd" / "api" / "api.js"
        dst = ROOT / "assets" / "render" / "lumen_api.js"
        if not src.exists():
            print(f"[FAIL] copy_api  rc=2  缺少产物 {src}")
            return False, 2
        shutil.copy2(src, dst)
        print(f"[PASS] build_js  api.js -> {dst}")
        return True, 0


def main():
    steps = [
        ("moon test", ["moon", "test"], PROBE),
        ("check_tests", [sys.executable, "tools/check_tests.py"], ROOT),
        ("check_api", ["node", "tools/check_api.mjs"], ROOT),
        ("build_viewer", [sys.executable, "tools/build_viewer.py"], ROOT),
        ("check_pages", [sys.executable, "tools/check_pages.py"], ROOT),
        ("check_ledger", [sys.executable, "tools/check_ledger.py"], ROOT),
        ("check_paint", [sys.executable, "tools/check_paint.py"], ROOT),
    ]
    rcs = []
    ok, rc = build_js_artifact()
    rcs.append(("build_js", ok, rc))
    for name, args, cwd in steps:
        ok, rc = run(name, args, cwd)
        rcs.append((name, ok, rc))
    bad = [n for n, ok, _ in rcs if not ok]
    print(f"TOTAL {len(rcs)} 道，红 {len(bad)}" + (f"：{'、'.join(bad)}" if bad else "（全绿）"))
    return 0 if not bad else 3


if __name__ == "__main__":
    sys.exit(main())
