# -*- coding: utf-8 -*-
"""M2-AB 变异检验 v2（v1 的三条 SURVIVED 已查清并修正变异集）。

v1 教训：
- 变异体若**编译不过**，`moon test` 不打印任何 FAILED 行，v1 把它记成 SURVIVED。
  v2 先看有没有 `Total tests:` 行，没有就记 BUILD-ERR（不算 caught，必须人看）。
- AB-9（连带）确实 SURVIVED，原因是那条分支**不可达**——实现已改成单趟（E1d 不再迭代），
  这条变异随之作废，换成「E1d 只对 Button 生效」（收窄覆盖面）。
- AB-5（顺序）v1 的改法把 `st_after_toggle` 换成 `st`，在「点段不是 toggle」时两者相等，
  是等价变异（no-op）。v2 改成刻画反序语义：on_change 看到点击前的世界、且结果被本体覆盖。

判定口径：每个变异体必须让**指定的那条用例**失败（`must_red`）。红的条数一并记录——
一条变异只红一两条，说明用例之间没有互相顶替。
"""
import io, json, os, re, subprocess, sys

ROOT = r"D:\forMoonbit365\LumenUI\probe\lumen-moon"
CHECK = os.path.join(ROOT, "check.mbt")
EVENT = os.path.join(ROOT, "event.mbt")

MUTS = [
    ("AB-1", EVENT, 'if pk == "Tabs" {', 'if false && pk == "Tabs" {',
     "A175", "段点击不看父的 kind（=不实现本体育义）"),
    ("AB-2", EVENT, 'apply_step(nodes, "select:" + h.id, st_after_toggle)',
     'apply_step(nodes, "select:" + h.parent, st_after_toggle)',
     "A175", "切段目标写成父 id"),
    ("AB-3", EVENT,
     'let change_id = if toggled {\n        h.id\n      } else if tabbed {\n        tab_owner\n      } else {\n        ""\n      }',
     'let change_id = if toggled {\n        h.id\n      } else if tabbed {\n        h.id\n      } else {\n        ""\n      }',
     "A176", "段也读自己的 on_change（应读父）"),
    ("AB-4", EVENT,
     'let change_id = if toggled {\n        h.id\n      } else if tabbed {\n        tab_owner\n      } else {\n        ""\n      }',
     'let change_id = if toggled {\n        h.parent\n      } else if tabbed {\n        tab_owner\n      } else {\n        ""\n      }',
     "S27", "开关改读父（应读自己）"),
    ("AB-5", EVENT,
     ('apply_action(nodes, ocv, st_after_own)', '            st_after_change = craw'),
     ('apply_action(nodes, ocv, st)', '            st_after_change = st_after_own'),
     "A183", "on_change 看到点击前的世界且结果被本体覆盖（反序语义的等价刻画）"),
    ("AB-6", EVENT,
     '          if cok {\n            st_after_change = craw\n          }',
     '          if cok {\n            st_after_change = craw\n          } else {\n            st_after_change = st\n          }',
     "A178", "on_change 失败就回滚本体"),
    ("AB-7", CHECK,
     'let containers = ["Column", "Row", "Stack", "ScrollView", "Dialog", "Card", "Tabs"]',
     'let containers = ["Column", "Row", "Stack", "ScrollView", "Dialog", "Card"]',
     "A181", "容器白名单漏掉 Tabs"),
    ("AB-8", CHECK,
     'let containers = ["Column", "Row", "Stack", "ScrollView", "Dialog", "Card", "Tabs"]',
     'let containers = ["Column", "Row", "Stack", "ScrollView", "Dialog", "Tabs"]',
     "A181", "容器白名单漏掉 Card"),
    ("AB-9", CHECK, '    if nd.parent != "" {\n      match kind_of(kinds2, nd.parent) {',
     '    if nd.parent != "" && nd.kind == "Button" {\n      match kind_of(kinds2, nd.parent) {',
     "A180", "E1d 只对 Button 生效（收窄覆盖面：Text 挂子漏网）"),
    ("AB-10", CHECK, '        None => ()\n      }\n    }\n    if drop {',
     '        None => {\n          drop = true\n          why = "父不存在"\n        }\n      }\n    }\n    if drop {',
     "A181", "E1d 抢走 E2 的「父不存在」"),
    ("AB-11", CHECK, '      rejected3 = rejected3 + 1',
     '      rejected3 = rejected3 + 0',
     "A180", "E1d 只报诊断不真拒"),
    ("AB-12", CHECK,
     'let containers = ["Column", "Row", "Stack", "ScrollView", "Dialog", "Card", "Tabs"]',
     'let containers = ["Column", "Row", "Stack", "ScrollView", "Dialog", "Card", "Tabs", "Button"]',
     "A180", "把 Button 也算容器（D32 的老口径）"),
    ("AB-13", CHECK, '  let containers = ["Column"', '  let containers : Array[String] = []\n  let _x = ["Column"',
     "A180", "容器集合为空（E1d 变成「谁都挂不了子」）"),
    ("AB-14", CHECK, 'code: "E1d"', 'code: "E1b"',
     "A180", "E1d 的诊断借用 E1b 的码（错误码不许串用）"),
    ("AB-15", EVENT, 'if pk == "Tabs" {', 'if pk == "Tabs" && h.kind == "Button" {',
     "A184", "段只认 Button（把「段是节点」收窄成「段是组件」）"),
]

RE_FAIL = re.compile(r'test (m2[a-z]+_wbtest\.mbt:\d+) \("([^"]+)"\) failed')


def run_tests():
    p = subprocess.run(["moon", "test", "--target", "wasm-gc"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = p.stdout + p.stderr
    red = RE_FAIL.findall(out)
    total = re.search(r"Total tests: (\d+), passed: (\d+), failed: (\d+)", out)
    return red, (total.groups() if total else None), out


def main():
    only = set(sys.argv[1:])
    results = []
    for mid, path, old, new, must, desc in MUTS:
        if only and mid not in only:
            continue
        with io.open(path, "r", encoding="utf-8", newline="") as f:
            orig = f.read()
        t = orig.replace("\r\n", "\n")
        olds = old if isinstance(old, tuple) else (old,)
        news = new if isinstance(new, tuple) else (new,)
        bad = [o for o in olds if t.count(o) != 1]
        if bad:
            print("%s  SKIP 原文不唯一/不存在 %r" % (mid, [t.count(o) for o in olds]))
            results.append({"id": mid, "verdict": "SKIP", "desc": desc})
            continue
        mut = t
        for o, n in zip(olds, news):
            mut = mut.replace(o, n, 1)
        with io.open(path, "w", encoding="utf-8", newline="") as f:
            f.write(mut.replace("\n", "\r\n"))
        try:
            red, tot, out = run_tests()
        finally:
            with io.open(path, "w", encoding="utf-8", newline="") as f:
                f.write(orig)
        names = [n for _, n in red]
        if tot is None:
            verdict = "BUILD-ERR"
            print("%s  BUILD-ERR    %s" % (mid, desc))
            print("    " + "\n    ".join(out.strip().splitlines()[:4]))
        else:
            hit = any(n.startswith(must) for n in names)
            verdict = "CAUGHT" if hit else ("RED-OTHER" if names else "SURVIVED")
            print("%s  %-12s %s  red=%d/%s %s" % (mid, verdict, desc, len(names), tot[0],
                                                  ("[" + ", ".join(x.split(" ")[0] for x in names) + "]") if names else ""))
        results.append({"id": mid, "verdict": verdict, "desc": desc, "mustRed": must,
                        "red": names, "total": tot})
    with io.open(r"D:\forMoonbit365\LumenUI\.csiv\mut_ab_result.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    ok = sum(1 for r in results if r["verdict"] == "CAUGHT")
    print("\n%d/%d CAUGHT" % (ok, len(results)))


main()
