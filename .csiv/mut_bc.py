#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-BC 变异检验：语义树投影（借 CUI 的 SemanticsNode）。

五刀各打一条规则：
  BC-1 Tabs 子 Button 的 role 退回 button（丢 tab）
  BC-2 入树不看 vis（滚出视口的行仍进语义树）
  BC-3 parent 不折到最近入树祖先（直接抄盒表 parent）
  BC-4 动作不看 !en || ld（禁用/加载中的控件仍给动作）
  BC-5 TextField 有值态的 label 不置空（占位/有值两槽错位）
每例：备份 → 改源 → moon build --target js --release → moon build --target native --release
→ sync_api --apply → 依次跑 check_api / moon test / moon test -p cmd/api；任一红 = CAUGHT。
"""
import json
import os
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
LM = os.path.join(ROOT, "probe", "lumen-moon")
SEM = os.path.join(LM, "semantics.mbt")

MUTS = [
    ("BC-1 tab 角色丢失", SEM,
     "  if kind == \"Button\" {\n    if parent_kind == \"Tabs\" {\n      \"tab\"",
     "  if kind == \"Button\" {\n    if parent_kind == \"__none__\" {   // 变异 BC-1：Tabs 子不再算 tab\n      \"tab\""),
    ("BC-2 入树不看 vis", SEM,
     "fn sem_keep(b : Box) -> Bool {\n  b.vis\n}",
     "fn sem_keep(b : Box) -> Bool {\n  true   // 变异 BC-2：滚出视口仍进树\n}"),
    ("BC-3 parent 不折叠", SEM,
     "        parent,\n        label: sem_label(b),",
     "        parent: b.parent,   // 变异 BC-3：直接抄盒表 parent\n        label: sem_label(b),"),
    ("BC-4 动作不看 !en || ld", SEM,
     "  if !b.en || b.ld {\n    return out\n  }",
     "  if false {   // 变异 BC-4：禁用/加载中仍给动作\n    return out\n  }"),
    ("BC-5 TextField 有值态 label 不清空", SEM,
     "  if b.kind == \"TextField\" {\n    if b.ph {\n      b.label\n    } else {\n      \"\"\n    }\n  } else if b.kind == \"Image\"",
     "  if b.kind == \"TextField\" {\n    if b.ph {\n      b.label\n    } else {\n      b.label   // 变异 BC-5：有值态 label 不置空\n    }\n  } else if b.kind == \"Image\""),
]

REBUILD = [["moon", "build", "--target", "js", "--release"],
           ["moon", "build", "--target", "native", "--release"]]

GATES = [
    # 先跑 check_api（读构建产物）：确保 44a–44l 这些门禁自己真的能红，
    # 而不是永远被 moon test 抢先抓（M2-K §8.3 的教训）。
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
    with open(os.path.join(ROOT, ".csiv", "mut_bc_result.json"), "w", encoding="utf-8") as f:
        json.dump({"total": len(rows), "caught": caught, "restore_ok": restore_ok, "rows": rows},
                  f, ensure_ascii=False, indent=1)
    print("\nCAUGHT %d/%d%s" % (caught, len(rows), "" if restore_ok else "（restore 失败过）"))
    return 0 if caught == len(rows) and restore_ok else 3


if __name__ == "__main__":
    sys.exit(main())
