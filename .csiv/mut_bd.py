#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-BD 变异检验：焦点片段与键盘路由（借 CUI 的无坐标键盘事件）。

五刀各打一条规则：
  BD-1 可聚焦不筛 actions（Tab 顺序混入 Text/无动作控件）
  BD-2 Tab 不环绕（到末尾停住，不回第一个）
  BD-3 parse_focus 不认 focus 段（焦点状态永远丢）
  BD-4 Enter 不跑 Tabs 本体 select（段不会切）
  BD-5 Close 不读父 Dialog 的 on_close（合成叉的无坐标激活失效）
每例：备份 → 改源 → moon build --target js --release + native --release → sync_api --apply
→ 依次跑 check_api / moon test / moon test -p cmd/api；任一红 = CAUGHT。
"""
import json
import os
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
LM = os.path.join(ROOT, "probe", "lumen-moon")
FOCUS = os.path.join(LM, "focus.mbt")

MUTS = [
    ("BD-1 可聚焦不筛 actions", FOCUS,
     "    if n.actions.length() > 0 {\n      out.push(n.id)\n    }",
     "    if true {   // 变异 BD-1：所有语义节点都进 Tab 顺序\n      out.push(n.id)\n    }"),
    ("BD-2 Tab 不环绕", FOCUS,
     "        (idx + 1) % n",
     "        if idx + 1 < n { idx + 1 } else { n - 1 }   // 变异 BD-2：到末尾不回第一个"),
    ("BD-3 parse_focus 不认 focus", FOCUS,
     "        if s[:i].to_owned() == \"focus\" && focus == \"\" {",
     "        if false && s[:i].to_owned() == \"focus\" {   // 变异 BD-3：不认 focus 段"),
    ("BD-4 Enter 不跑 Tabs select", FOCUS,
     "  if node_kind(nodes, parent) == \"Tabs\" {",
     "  if false && node_kind(nodes, parent) == \"Tabs\" {   // 变异 BD-4：不走本体 select"),
    ("BD-5 Close 不读 on_close", FOCUS,
     "  let action = if kind == \"Close\" {\n    node_str(nodes, parent, \"on_close\")\n  } else {",
     "  let action = if kind == \"Close\" {\n    \"\"   // 变异 BD-5：Close 不读父 on_close\n  } else {"),
]

REBUILD = [["moon", "build", "--target", "js", "--release"],
           ["moon", "build", "--target", "native", "--release"]]

GATES = [
    ("check_api", ["node", os.path.join(ROOT, "tools", "check_api.mjs")], ROOT),
    ("moon test", ["moon", "test"], LM),
    ("moon test -p cmd/api", ["moon", "test", "-p", "walkzzz/lumen-moon/cmd/api"], LM),
]


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def rebuild():
    for cmd in REBUILD:
        rc, out = run(cmd, LM)
        if rc != 0:
            return False, out[-300:]
    rc, out = run([sys.executable, os.path.join(ROOT, "tools", "sync_api.py"), "--apply"], ROOT)
    return rc == 0, out[-300:]


def first_red(txt):
    for ln in txt.splitlines():
        if ("FAILED" in ln or ln.strip().startswith("FAIL") or "FAIL " in ln):
            return ln.strip()[:160]
    return "(未找到红行)"


def main():
    only = set(sys.argv[1:]) if len(sys.argv) > 1 else None
    rows = []
    restore_ok = True
    for name, path, old, new in MUTS:
        if only and name.split()[0] not in only:
            continue
        src = open(path, encoding="utf-8", newline="").read()
        if src.count(old) != 1:
            rows.append({"id": name, "verdict": "BAD-MUT", "gate": "", "detail": "锚点命中 %d 处" % src.count(old)})
            print(f"[BAD-MUT] {name}（锚点命中 {src.count(old)} 处）")
            continue
        bak = src
        try:
            open(path, "w", encoding="utf-8", newline="").write(src.replace(old, new, 1))
            okb, blog = rebuild()
            if not okb:
                verdict, gate, detail = "BUILD-ERR", "", blog[:120]
            else:
                verdict, gate, detail = "MISSED", "", "三道门全绿"
                for gname, cmd, cwd in GATES:
                    rc, out = run(cmd, cwd)
                    if rc != 0:
                        verdict, gate, detail = "CAUGHT", gname, first_red(out)
                        break
            rows.append({"id": name, "verdict": verdict, "gate": gate, "detail": detail})
            print(f"[{verdict}] {name}" + (f"  ← {gate}: {detail}" if gate else f"  {detail}"))
        finally:
            open(path, "w", encoding="utf-8", newline="").write(bak)
            okr, rlog = rebuild()
            if not okr:
                restore_ok = False
                print("   !! restore rebuild 失败：", rlog[:200])
    caught = sum(1 for r in rows if r["verdict"] == "CAUGHT")
    with open(os.path.join(ROOT, ".csiv", "mut_bd_result.json"), "w", encoding="utf-8") as f:
        json.dump({"total": len(rows), "caught": caught, "restore_ok": restore_ok, "rows": rows},
                  f, ensure_ascii=False, indent=1)
    print("\nCAUGHT %d/%d%s" % (caught, len(rows), "" if restore_ok else "（restore 失败过）"))
    return 0 if caught == len(rows) and restore_ok else 3


if __name__ == "__main__":
    sys.exit(main())
