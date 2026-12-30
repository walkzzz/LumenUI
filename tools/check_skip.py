# -*- coding: utf-8 -*-
"""第 9 道门禁：`skip` 协议自检（S1/S1b–S5，M2-AE；S1b 为 M2-BH 增补）。

为什么需要一道独立的门：`skip` 的分支在正常机器上**永远不会走到**。
不写这道门，「不可测」那段代码就是一段没跑过的代码——而它恰好是
唯一能防住「工具坏了却显示全绿」的东西（D89）。

S1  强制不可测（LUMEN_CHROME=none）跑 check_paint：rc=3、skip 73、[SKIP]×73、无 [FAIL]
S1b 强制后端不可测（LUMEN_BROWSER=obscura + LUMEN_OBSCURA=none）跑 check_paint：
    rc=3、skip 73、[SKIP]×73、无 [FAIL]，且原因含 obscura-missing（M2-BH：不回落 Chrome 装绿）
    （26 = M2-AD 的 6 条 P84–P89 + M2-AG 的 8 条 P90–P97 + M2-AH 的 3 条 P98/P99/P101
      + M2-AI 的 1 条 P107（canvas 侧同构；P102–P106 走 Pillow，不吃 chrome）
      + M2-AK 的 2 条 P108/P109
      + M2-AL 的 5 条 P110–P114（图表屏要 chrome 采集，离线无法出像素）
      + M2-AM 的 1 条 P115（第二屏 CHART2 同样吃 chrome）；
      两个不可测源各自独立生效。M2-AG 把基线从 6 抬到 14，M2-AH 抬到 17，M2-AI 抬到 18，M2-AK 抬到 20，
      M2-AL 抬到 25，M2-AM 抬到 26——
      抬基线本身就是「新增判据真的接进了 skip 协议」的证据；
      P100 不吃 chrome（只比 tools/char_adv.json 与 JS 内联表），所以它不在 skip 里）
S2  采集可用：canvas_px.collect() ok=True 且九屏齐（约 2s，不重复跑 check_paint——
    正常环境的 skip=0 由 gate 第 8 道负责：skip>0 会退 3，所以它 PASS 就是证据）
S3  gate 判读：parse_total 正确切出 (n, 红, skip)，status_of 把 skip>0 报「不可测」
S4  mut 判定：skip>0 时 verdict_of 给 UNCLEAR（不是 CAUGHT，也不是 SURVIVED）
S5  向后兼容：老格式尾行（无 skip 字段）解析为 skip=0，不抛错
"""
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_paint(env_extra=None):
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    p = subprocess.run([sys.executable, "tools/check_paint.py"], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=env)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def main():
    checks = []

    # ---- S1 强制不可测 ----
    # M2-BH：显式 LUMEN_BROWSER=chrome 把父环境里的 obscura/podman 隔离掉，
    # 否则用户机设了 LUMEN_BROWSER=podman 时 S1 会真的去跑容器（skip 变 0）。
    rc, out = run_paint({"LUMEN_BROWSER": "chrome", "LUMEN_CHROME": "none"})
    skips = [ln for ln in out.splitlines() if ln.startswith("[SKIP]")]
    fails = [ln for ln in out.splitlines() if ln.startswith("[FAIL]")]
    total = [ln for ln in out.splitlines() if ln.startswith("TOTAL ")]
    m = re.search(r"skip\s+(\d+)", total[0]) if total else None
    # M2-AP：26 → 35（M2-AN 的 P116–P124 九条）→ 38（本段 P125a–c 三条）→ 42（M2-AQ 四条）。
    # 基线每抬一次就是「新增判据真的接进了三态协议」的证据——没接进来的判据在无 chrome 时
    # 会变 [FAIL] 而不是 [SKIP]，那时这里会先红（S1 同时验 rc=3 与 FAIL=0）。
    # P127 也计入：它的**判读**只用 Pillow（不需要 chrome 像素），但盒表是 canvas 采集的副产物，
    # 无 chrome 时拿不到盒表 → 同样只能 skip。所以是 42 而不是 41。
    # M2-AV：53 → 55（外层视口下沿 P136/P137 两条同样依赖 canvas 采集的盒表）。
    # M2-AX：55 → 56（溢出量 overPx 读自 canvas_kind 的 bars，同样依赖 chrome 采集）。
    # M2-AY：56 → 57（浅色第三色 P139 读自 canvas_kind.bars.third，同样依赖 chrome 采集）。
    # M2-AZ：57 → 59（Tabs 后置层像素 P140/P141 读自 canvas_px.overlay，同样依赖 chrome 采集）。
    # M2-BA：59 → 63（遮罩下的后置层 P142–P145 读自 canvas_kind 的 MASKOV 样本，同样依赖 chrome）。
    # M2-BE：63 → 65（焦点环 P146/P147 读自 canvas_kind 的 FOCUS 样本，同样依赖 chrome）。
    # M2-BI：65 → 67（悬停环 P148/P149 读自 canvas_kind 的 HOVER 样本，同样依赖 chrome）。
    # M2-BJ：67 → 69（按下环 P150/P151 读自 canvas_kind 的 PRESS 样本，同样依赖 chrome）。
    # M2-BL：69 → 71（图形件颜色 P152/P153 读自 canvas_kind 的 DIVICON 样本，同样依赖 chrome）。
    # M2-BM：71 → 73（Avatar.shape P154/P155 读自 canvas_kind 的 AVSHAPE 样本，同样依赖 chrome）。
    SKIP_BASE = 73
    s1 = (rc == 3 and len(skips) == SKIP_BASE and not fails
          and bool(m) and int(m.group(1)) == SKIP_BASE)
    checks.append((f"S1 强制不可测：rc={rc}、[SKIP]={len(skips)}、[FAIL]={len(fails)}、"
                   f"skip={m.group(1) if m else '缺'}", s1))

    # ---- S1b 强制 Obscura / Podman 后端但不可用（M2-BH）----
    # 显式选 obscura 或 podman 而可执行文件不在：必须与 S1 同形，原因里带对应 missing；
    # 若实现悄悄退回 Chrome，这里会变成 rc=0 / skip=0（装绿）。
    s1b_parts = []
    s1b_ok = True
    for label, extra_env, miss in [
        ("obscura", {"LUMEN_BROWSER": "obscura", "LUMEN_OBSCURA": "none"}, "obscura-missing"),
        ("podman", {"LUMEN_BROWSER": "podman", "LUMEN_PODMAN": "none"}, "podman-missing"),
    ]:
        rc2, out2 = run_paint(extra_env)
        skips2 = [ln for ln in out2.splitlines() if ln.startswith("[SKIP]")]
        fails2 = [ln for ln in out2.splitlines() if ln.startswith("[FAIL]")]
        total2 = [ln for ln in out2.splitlines() if ln.startswith("TOTAL ")]
        m2 = re.search(r"skip\s+(\d+)", total2[0]) if total2 else None
        ok2 = (rc2 == 3 and len(skips2) == SKIP_BASE and not fails2
               and bool(m2) and int(m2.group(1)) == SKIP_BASE
               and any(miss in ln for ln in skips2))
        s1b_ok = s1b_ok and ok2
        s1b_parts.append(f"{label}:rc={rc2},SKIP={len(skips2)},FAIL={len(fails2)},skip={m2.group(1) if m2 else '缺'}")
    checks.append(("S1b 强制后端不可测（LUMEN_BROWSER=obscura/podman）：" + "；".join(s1b_parts), s1b_ok))

    # ---- S2 采集可用 ----
    try:
        cp = load(ROOT / "tools" / "canvas_px.py", "_cpx_probe")
        res = cp.collect()
        got = sorted((res.get("screens") or {}).keys())
        want = sorted([t for t, _, _ in cp.CASES] + ["t09", "t09b"])
        s2 = bool(res.get("ok")) and got == want
        detail = f"S2 采集可用：ok={res.get('ok')}、屏 {len(got)}/{len(want)}" + \
                 ("" if s2 else f"、why={str(res.get('why'))[:60]}")
    except Exception as e:
        s2 = False
        detail = "S2 采集可用：抛错 " + repr(e)[:80]
    checks.append((detail, s2))

    # ---- S3 / S5 gate 判读 ----
    cases = [
        ("TOTAL 107 项，红 0，skip 18；dan_off 底色=(1, 2, 3) pri_off 底色=(1, 2, 3)", (107, 0, 18)),
        ("TOTAL 107 项，红 3，skip 0；dan_off 底色=(1, 2, 3) pri_off 底色=(1, 2, 3)", (107, 3, 0)),
        ("TOTAL 107 项，红 0；dan_off 底色=(1, 2, 3) pri_off 底色=(1, 2, 3)", (107, 0, 0)),
    ]
    try:
        gate = load(ROOT / "tools" / "gate.py", "_gate_probe")
        got = [gate.parse_total(c[0]) for c in cases]
        st = (gate.status_of(3, cases[0][0]), gate.status_of(3, cases[1][0]),
              gate.status_of(0, cases[2][0]))
        s3 = got[0] == cases[0][1] and got[1] == cases[1][1] and st == ("skip", "fail", "ok")
        d3 = f"S3 gate 判读：{got}、状态 {'/'.join(st)}"
        s5 = got[2] == (107, 0, 0)
        d5 = f"S5 向后兼容：老格式尾行 → {got[2]}（skip 应 0）"
    except Exception as e:
        s3 = s5 = False
        d3 = d5 = "缺 parse_total / status_of：" + repr(e)[:70]
    checks.append((d3, s3))
    checks.append((d5, s5))

    # ---- S4 mut 判定 ----
    try:
        mut = load(ROOT / ".csiv" / "mut_mad.py", "_mut_probe")
        v_skip, _ = mut.verdict_of(3, cases[0][0], [])
        v_caught, _ = mut.verdict_of(3, cases[1][0], ["[FAIL] x"])
        v_surv, _ = mut.verdict_of(0, cases[2][0], [])
        v_err, _ = mut.verdict_of(0, "", [])
        s4 = (v_skip, v_caught, v_surv, v_err) == ("UNCLEAR", "CAUGHT", "SURVIVED", "BUILD-ERR")
        detail = f"S4 mut 判定：{v_skip}/{v_caught}/{v_surv}/{v_err}"
    except Exception as e:
        s4 = False
        detail = "S4 mut 判定：抛错 " + repr(e)[:80]
    checks.append((detail, s4))

    bad = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {n}")
    print(f"TOTAL {len(checks)} 项，红 {len(bad)}，skip 0")
    return 0 if not bad else 3


if __name__ == "__main__":
    sys.exit(main())
