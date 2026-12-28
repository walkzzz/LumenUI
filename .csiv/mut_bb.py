#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-BB 变异检验：字数按扩展字素簇（借 CUI 的文本硬化）。

四刀各打一条规则：
  BB-1 组合音标不并入前一簇（去掉 U+0300–036F 区间）
  BB-2 不认 ZWJ（U+200D）→ 家庭 emoji 被拆开
  BB-3 不配国旗对（区域指示符两两成对失效）
  BB-4 掩码退回按码点（`mask_cps` 不再按簇）
每例：备份 → 改源 → moon build --target js --release → sync_api --apply
→ 依次跑 moon test（根包） / moon test -p cmd/api / check_api；任一红 = CAUGHT。
"""
import json
import os
import shutil
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
LM = os.path.join(ROOT, "probe", "lumen-moon")
INPUT = os.path.join(LM, "input.mbt")
LAYOUT = os.path.join(LM, "layout.mbt")

MUTS = [
    ("BB-1 组合音标不并入", INPUT,
     "  (cp >= 0x0300 && cp <= 0x036F) ||",
     "  false ||   // 变异 BB-1：去掉组合附加符 U+0300–036F"),
    ("BB-2 不认 ZWJ", INPUT,
     "        } else if cp == 0x200D {",
     "        } else if cp == 0x0000 {   // 变异 BB-2：不认 ZWJ"),
    ("BB-3 不配国旗对", INPUT,
     "        } else if is_regional_indicator(cp) && ri == 1 {",
     "        } else if is_regional_indicator(cp) && ri == 99 {   // 变异 BB-3：不配区域指示符对"),
    ("BB-4 掩码退回按码点", LAYOUT,
     "  for _c in grapheme_clusters(s) {",
     "  for _c in s.iter() {   // 变异 BB-4：掩码退回按码点"),
]

REBUILD = [["moon", "build", "--target", "js", "--release"],
           ["moon", "build", "--target", "native", "--release"]]

GATES = [
    # 先跑 check_api（读构建产物）：确保 11h/13d 这两条门禁自己真的能红，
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
    with open(os.path.join(ROOT, ".csiv", "mut_bb_result.json"), "w", encoding="utf-8") as f:
        json.dump({"total": len(rows), "caught": caught, "restore_ok": restore_ok, "rows": rows},
                  f, ensure_ascii=False, indent=1)
    print("\nCAUGHT %d/%d%s" % (caught, len(rows), "" if restore_ok else "（restore 失败过）"))
    return 0 if caught == len(rows) and restore_ok else 3


if __name__ == "__main__":
    sys.exit(main())
