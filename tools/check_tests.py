"""测试收集门禁：防止「测试全绿但其实没跑」。

背景（M1-A 实测）：`moon test` 默认**不收集** `pkgtype(kind: "foreign_library")` 包的测试。
`cmd/api` 的 A01–A04 一直没执行，而默认输出仍是「Total tests: 42, passed: 42」——
一种最难发现的全绿假象。本脚本把「每个包的测试都必须真跑过」变成可判定条件。

规则：
1. 默认包集必须 0 失败，且用例数不少于基线（随用例增加只能变多）；
2. `cmd/api`（foreign_library）必须能被显式 -p 跑起来，且 0 失败；
3. 两段加起来覆盖到所有含 test 的包（新增包若不在检查表里，脚本会提示补登记）。
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROBE = ROOT / "probe" / "lumen-moon"

# 显式需要 -p 的包（默认不收集），以及各自当前用例数基线
FORCED_PACKAGES = {
    "walkzzz/lumen-moon/cmd/api": 72,
}
DEFAULT_MIN_TESTS = 223

TOTAL = re.compile(r"Total tests: (\d+), passed: (\d+), failed: (\d+)")


def run(args):
    p = subprocess.run(args, cwd=PROBE, capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = TOTAL.search(p.stdout or "")
    if not m:
        return None, (p.stdout or "")[-400:] + (p.stderr or "")[-400:]
    return tuple(int(x) for x in m.groups()), ""


def main():
    bad = 0

    total, err = run(["moon", "test"])
    if total is None:
        print("FAIL 默认包集没有产出测试统计\n" + err)
        return 2
    t, okn, f = total
    if f > 0 or okn != t:
        bad += 1
        print(f"FAIL 默认包集 {okn}/{t} 通过")
    elif t < DEFAULT_MIN_TESTS:
        bad += 1
        print(f"FAIL 默认包集只有 {t} 个用例，低于基线 {DEFAULT_MIN_TESTS}（用例被删或包被漏收集）")
    else:
        print(f"PASS 默认包集 {okn}/{t}")

    forced_sum = 0
    for pkg, baseline in FORCED_PACKAGES.items():
        res, err = run(["moon", "test", "-p", pkg])
        if res is None:
            bad += 1
            print(f"FAIL {pkg} 没有产出测试统计（很可能没被 -p 起来）\n" + err)
            continue
        t, okn, f = res
        forced_sum += t
        if f > 0:
            bad += 1
            print(f"FAIL {pkg} {okn}/{t}，有失败")
        elif t < baseline:
            bad += 1
            print(f"FAIL {pkg} 只有 {t} 个用例，低于基线 {baseline}")
        else:
            print(f"PASS {pkg} {okn}/{t}（显式 -p 才收集得到）")

    # 登记完整性：源码树里存在 test 但不在检查表里的包，提示补登记
    # 只看本仓库自己的包：.mooncakes（依赖缓存）与 _build（产物）不属于我们的测试面
    tested = set()
    for pattern in ("*_wbtest.mbt", "*_test.mbt"):
        for f in PROBE.rglob(pattern):
            rel = f.parent.relative_to(PROBE)
            if rel.parts and rel.parts[0] in (".mooncakes", "_build"):
                continue
            tested.add(str(rel).replace("\\", "/") if str(rel) != "." else ".")
    known = {"."} | {p.split("lumen-moon/", 1)[1] for p in FORCED_PACKAGES}
    unknown = {t for t in tested if t not in known}
    if unknown:
        print(f"WARN 这些包有测试但未登记检查：{sorted(unknown)}")
    else:
        print("PASS 所有含测试的包都已登记")

    # 默认包集若已包含 foreign_library 包，不重复计数（moon 版本行为不一致，按实测判断）
    included = total[0] >= DEFAULT_MIN_TESTS
    executed = total[0]
    print(f"TOTAL 实际执行 {executed} 个用例"
          + ("（foreign_library 包已被默认收集，故不另加）" if included else f"（+ 显式 {forced_sum}）"))
    return 0 if bad == 0 else 2


if __name__ == "__main__":
    sys.exit(main())







