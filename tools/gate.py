"""Lumen 全套门禁（M2-H 新增，M2-J 加到七道，M2-L 加构建，M2-AE 加 skip 三态，
M2-AF 加到十道，M2-AO 加到十一道，M2-BH 加到十二道，M2-BK 加到十三道）。

为什么要有这个入口：本段的真事故之一就是「改完实现忘了抬基线」——`moon test` 已经 110，
`tools/check_tests.py` 里还写着 108，单看 `moon test` 全绿就会误判门禁全绿。
分散手跑五道命令，漏掉一道没人会发现；串成一个入口，任一道红就整体红。

十三道（顺序即依赖顺序，前面的红了后面照跑，以便一次看全）：
  0. build js            先重建产物（M2-L 补：此前 check_api/build_viewer 读的是上次构建的残留）
  1. moon test          库包 + cmd/api（真用例数）
  2. check_tests.py     用例数基线（防止用例被删/包被漏收集）
  3. check_api.mjs      API 契约 20 段
  4. build_viewer.py    11 屏双后端盒数一致
  5. check_pages.py     页面脚本顺序与自洽
  6. check_ledger.py    台账派生视图不许比真相源少字段
  7. check_paint.py     绘制层两侧同表（像素级：Canvas 与 Pillow 的禁用色必须一致）
  8. check_skip.py      skip 协议自检（M2-AE：不可测与失败必须分得开）
  9. check_phase.py     发现阶段自检（M2-AF：`e` 的全部输入是一个字符串字段，它得有人看着）
 10. check_agent.py     agent 交付面（M2-AO：真起 MCP 子进程走 stdio，A1–A10）
 11. check_obscura.py   无头渲染后端适配自检（M2-BH：默认 Chrome 不变、原生 Obscura + Podman 容器注入/参数/解析/缺口不假绿，O1–O12）
12. check_mtest.py     mtest 测试框架接入自检（M2-BK：cmd/mtest 薄壳 + mtest_suite 34 用例 + fixtures/markers/JUnit/过滤，M1–M7）

三态（M2-AE）：`ok` / `fail` / `skip`。`skip` 表示「这一次没能观测」——
它既不算绿也不算红。存在 `skip` 时整体仍退 3（不能因为看不见就当没事），
但报成 `[SKIP]` 而不是 `[FAIL]`，好让人一眼看出是「工具没跑起来」还是「东西真坏了」。

退出码：0 = 全绿；3 = 有一道红或有一道不可测（不是「跑完了」就算绿）
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROBE = ROOT / "probe" / "lumen-moon"


def parse_total(line):
    """切 `TOTAL <n> 项，红 <k>[，skip <s>]；…` → (n, k, s)。

    M2-AE 的向后兼容点：`skip` 段是后加的，老格式（M2-AD 及以前）没有它，
    此时必须当 0 而不是抛错——门禁自己不能因为格式升级而崩在旧日志上。
    """
    n = re.search(r"TOTAL\s+(-?\d+)\s*项", line or "")
    red = re.search(r"红\s+(\d+)", line or "")
    skip = re.search(r"skip\s+(\d+)", line or "")
    return (int(n.group(1)) if n else -1,
            int(red.group(1)) if red else 0,
            int(skip.group(1)) if skip else 0)


def status_of(rc, out):
    """把 (rc, 输出) 判成 `ok` / `fail` / `skip`。

    只认 rc 是不够的：`check_paint` 在「观测不到」和「观测到错」时都退 3。
    判据全在 `[SKIP]` 行里——有 skip 就报 skip，哪怕红也是 0。
    """
    if rc == 0:
        return "ok"
    total = [ln for ln in (out or "").splitlines() if ln.startswith("TOTAL ")]
    if total and parse_total(total[-1])[2] > 0:
        return "skip"
    return "fail"


def run(name, args, cwd):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (p.stdout or "") + (p.stderr or "")
    tail = [ln for ln in out.splitlines() if ln.strip()][-1:] or [""]
    st = status_of(p.returncode, out)
    tag = {"ok": "PASS", "fail": "FAIL", "skip": "SKIP"}[st]
    print(f"[{tag}] {name}  rc={p.returncode}  {tail[0][:90]}")
    if st != "ok":
        for ln in [ln for ln in out.splitlines() if ln.strip()][-8:]:
            print("      ", ln[:150])
    return st


def build_js_artifact():
        """M2-L：把 js 产物重建成 check_api / build_viewer 真正读的那份。

        此前门禁没有任何构建步骤：`check_api` 读 `assets/render/lumen_api.js`，
        `build_viewer` 读 `_build/.../cmd/web/web.js`，两者都是**上一次构建的残留**。
        于是「源码改坏了但没重建」时门禁照样全绿——本轮 M2-L 实测撞到过一次
        （`mark_checked` 被改成恒 false，`check_api` 仍 `RESULT OK`，只有 `moon test` 红）。
        变异检验要求「变异必须穿过构建这道门」，门禁入口自己也得穿过它。
        """
        st, rc = run("build_js", ["moon", "build", "--target", "js", "--release"], PROBE)
        if st != "ok":
            return st, rc
        # 拷贝实现只在 tools/sync_api.py 一处（规则 13①）：这里调它，不再自己 shutil.copy2。
        # 它同时是「两面是否同一份」的判据主人：check_paint 的 P0 与 check_api 的 38a
        # 都消费同一份结论，所以「拷了但拷错源」「没拷」两种病只有一处判法。
        st2, rc2 = run("build_js", [sys.executable, "tools/sync_api.py", "--apply"], ROOT)
        if st2 != "ok":
            return st2, rc2
        return "ok", 0


def main():
    steps = [
        ("moon test", ["moon", "test"], PROBE),
        ("check_tests", [sys.executable, "tools/check_tests.py"], ROOT),
        ("check_api", ["node", "tools/check_api.mjs"], ROOT),
        ("build_viewer", [sys.executable, "tools/build_viewer.py"], ROOT),
        ("check_pages", [sys.executable, "tools/check_pages.py"], ROOT),
        ("check_ledger", [sys.executable, "tools/check_ledger.py"], ROOT),
        ("check_paint", [sys.executable, "tools/check_paint.py"], ROOT),
        ("check_skip", [sys.executable, "tools/check_skip.py"], ROOT),
        ("check_phase", [sys.executable, "tools/check_phase.py"], ROOT),
        # M2-AO 第 11 道：agent 交付面。为什么不并进 check_api——MCP 要真起一个
        # stdio 子进程走 JSON-RPC，与 check_api 的「一次 vm 加载」不是同一种形态；
        # 并进去会让 check_api 从「纯函数判据」变成「会 spawn 进程的判据」。
        ("check_agent", [sys.executable, "tools/check_agent.py"], ROOT),
        # M2-BH 第 12 道：无头渲染后端适配（纯函数 + 假进程，不要求本机真装 Obscura）。
        ("check_obscura", [sys.executable, "tools/check_obscura.py"], ROOT),
        # M2-BK 第 13 道：mtest 测试框架接入（native 薄壳 + mtest_suite 黑盒套件；需依赖 walkzzz/mtest）。
        ("check_mtest", [sys.executable, "tools/check_mtest.py"], ROOT),
    ]
    sts = []
    st, rc = build_js_artifact()
    sts.append(("build_js", st))
    for name, args, cwd in steps:
        sts.append((name, run(name, args, cwd)))
    bad = [n for n, s in sts if s == "fail"]
    skip = [n for n, s in sts if s == "skip"]
    print(f"TOTAL {len(sts)} 道，红 {len(bad)}，skip {len(skip)}"
          + ("（全绿）" if not bad and not skip else f"：{'、'.join(bad + skip)}"))
    return 0 if (not bad and not skip) else 3


if __name__ == "__main__":
    sys.exit(main())
