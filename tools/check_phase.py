# -*- coding: utf-8 -*-
"""第 10 道门禁：发现阶段（`found_phase`）与逃逸率口径自检（T1–T5，M2-AF）。

为什么需要它：`e` 占 H 权重的 0.2778，而它的全部输入是一个字符串字段。
D76 就是这么来的——一条记录被标成 `post-release`，`H` 被压低 0.013，而没有任何门禁看过这个字段。

T1  无发布记录时 `post-release` 条数必须为 0（本项目从未发布；一旦 >0 会点名每一条）
T2  `found_phase` 取值只能是 `pre-release` / `post-release` / 空（别名混入即红）
T3  台账复算的 `e` 必须与 `metrics.json` 末条一致（复算 = 观测，不是两套口径）
T4  可判覆盖率 ≥ 80%；且 < 80% 时 `metrics.json` 的 `e` 必须为 null（不拿抽样噪声驱动 H）
T5  缺口不再扩大：未标条目必须全部早于本段起点、条数等于登记值，且起点之后一条都不许缺
"""
import io
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# 可测性注入：变异检验需要在不碰真台账的前提下喂坏样本。
JSONL = Path(os.environ.get("LUMEN_ISSUES") or (ROOT / ".csiv" / "issues.jsonl"))
METRICS = Path(os.environ.get("LUMEN_METRICS") or (ROOT / ".csiv" / "metrics.json"))

# T5 的两个常量：缺口规模 + 不允许再漏的时间起点。
# 前者有可测的删除条件（这 19 条一旦补上，改成实际条数）；后者只增不减。
UNPHASED_QUOTA = 19
PHASE_REQUIRED_SINCE = "2026-12-27T03:00:00Z"

LEGAL = {"pre-release", "post-release"}


def rows():
    out = []
    for line in io.open(JSONL, encoding="utf-8"):
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def phase_counts(rs):
    pre = post = 0
    unphased = []
    illegal = []
    for i, r in enumerate(rs):
        ph = str(r.get("found_phase") or "").strip()
        if not ph:
            unphased.append((i, r))
            continue
        if ph not in LEGAL:
            illegal.append((i, ph, r))
            continue
        if ph == "pre-release":
            pre += 1
        else:
            post += 1
    return pre, post, unphased, illegal


def last_metrics():
    doc = json.loads(io.open(METRICS, encoding="utf-8").read())
    hist = doc.get("history") or []
    return hist[-1] if hist else {}


def m_e(entry):
    v = (entry.get("values") or {})
    if "e" in v:
        return v.get("e")
    return entry.get("e")


def main():
    rs = rows()
    pre, post, unphased, illegal = phase_counts(rs)
    tagged = pre + post
    cov = tagged / len(rs) if rs else 0.0
    e_calc = round(post / tagged, 4) if tagged else None
    entry = last_metrics()
    e_obs = m_e(entry)

    checks = []

    # T1 无上线即无 post
    posts = [(i, r) for i, r in enumerate(rs) if str(r.get("found_phase") or "").strip() == "post-release"]
    t1 = not posts
    detail1 = "无" if t1 else "、".join(
        "#%d(%s, stage=%s, %s)" % (i, str(r.get("severity")), r.get("stage"),
                                   str(r.get("summary"))[:34]) for i, r in posts[:3])
    checks.append((f"T1 未上线则 post-release=0（实 {post} 条：{detail1}）", t1))

    # T2 取值域
    t2 = not illegal
    checks.append((f"T2 found_phase 取值只有 pre/post-release（非法 {len(illegal)} 条"
                   + ("" if t2 else "：" + "、".join("#%d=%s" % (i, p) for i, p, _ in illegal[:3])) + "）", t2))

    # T3 复算 = 观测
    t3 = e_obs is not None and e_calc is not None and abs(float(e_obs) - float(e_calc)) < 1e-4
    checks.append((f"T3 台账复算 e={e_calc} 与 metrics 末条 e={e_obs} 一致（±1e-4）", t3))

    # T4 覆盖率与 null 联动
    t4_ok = cov >= 0.80
    t4 = (t4_ok and e_obs is not None) or ((not t4_ok) and e_obs is None)
    checks.append((f"T4 可判覆盖 {tagged}/{len(rs)}={cov:.4f}（≥0.80 则 e 必须有值，<0.80 则必须为 null）", t4))

    # T5 缺口不再扩大
    old = [i for i, r in unphased if str(r.get("at") or "") < PHASE_REQUIRED_SINCE]
    new = [i for i, r in unphased if str(r.get("at") or "") >= PHASE_REQUIRED_SINCE]
    t5 = (len(unphased) == UNPHASED_QUOTA) and (not new) and (len(old) == len(unphased))
    checks.append((f"T5 未标 {len(unphased)} 条 = 登记 {UNPHASED_QUOTA}、"
                   f"起点后新增缺字段 {len(new)} 条（应 0）", t5))

    bad = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {n}")
    print(f"TOTAL {len(checks)} 项，红 {len(bad)}，skip 0；"
          f"pre={pre} post={post} unphased={len(unphased)}")
    return 0 if not bad else 3


if __name__ == "__main__":
    sys.exit(main())
