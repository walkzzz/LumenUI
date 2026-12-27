# -*- coding: utf-8 -*-
"""M2-AO 变异：判据必须先被判。六例，改的都是**被测物**，不碰判据本体。

为什么要六例而不是一例：A1–A10 各防一种假绿，一例只能证明其中一项会响。
MAO-6 是「合法变化」（放宽 lumen_lookup 的 k 上限）——它必须**全绿**：
如果它红了，说明判据在咬与语义无关的常数（E91 的同一课）。
"""
import io
import json
import os
import re
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
SERVER = os.path.join(ROOT, "agent", "mcp", "server.mjs")
RULES = os.path.join(ROOT, "agent", "rules", "lumen.rules.json")
KB = os.path.join(ROOT, "agent", "kb", "index.jsonl")


def run():
    p = subprocess.run([sys.executable, "-u", os.path.join(ROOT, "tools", "check_agent.py")],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    reds = re.findall(r"^\[FAIL\] ([A-Z0-9]+)", p.stdout, re.M)
    return p.returncode, reds, p.stdout


def rd(p):
    return io.open(p, encoding="utf-8", newline="").read()


def wr(p, t):
    io.open(p, "w", encoding="utf-8", newline="").write(t)


CASES = []


def case(cid, target, old, new, expect, why):
    CASES.append(dict(id=cid, target=target, old=old, new=new, expect=expect, why=why))


# MAO-1：删掉 lumen_compile 的 required → A2（required ⊆ properties 与清单齐整）必须红
case("MAO-1", SERVER,
     """      required: ['source'],""",
     """      required: [],""",
     ["A2"], "工具 schema 少了 required，宿主就不知道必填什么")

# MAO-2：markdown 只回前 15 盒 → A4（22 盒 + 首盒 md_page）必须红
case("MAO-2", SERVER,
     """    run: ({ source }) => ok(JSON.parse(globalThis.lumen_markdown(source))),""",
     """    run: ({ source }) => {
      const j = JSON.parse(globalThis.lumen_markdown(source));
      j.boxes = (j.boxes || []).slice(0, 15);
      return ok(j);
    },""",
     ["A4"], "只回前 15 盒——判据若只看「有盒」就会放过半张纸")

# MAO-3：非法源改成抛协议错 → A7（数据面 ≠ 协议面）必须红
case("MAO-3", SERVER,
     """    run: ({ source }) => ok(JSON.parse(globalThis.lumen_mermaid(source))),""",
     """    run: ({ source }) => {
      const j = JSON.parse(globalThis.lumen_mermaid(source));
      if ((j.diags || []).some((d) => d.code === 'E5')) throw new Error('源文本非法');
      return ok(j);
    },""",
     ["A7"], "把「输入能改」报成「工具挂了」，宿主只会无脑重试")

# MAO-4：rules 少一个字段 → A8（独立比对）必须红
case("MAO-4", RULES, None, None, ["A8"], "rules 是生成物，与契约不同源就是撒谎")
# MAO-5：kb 去掉全部 judge 块 → A9a 必须红
case("MAO-5", KB, None, None, ["A9"], "判据块是「为什么」的那一半，缺了检索只剩作业")
# MAO-6：合法放宽 k 上限到 25 → 必须全绿
case("MAO-6", SERVER,
     """        k: { type: 'integer', description: '返回条数，默认 5，上限 20', minimum: 1, maximum: 20 },""",
     """        k: { type: 'integer', description: '返回条数，默认 5，上限 25', minimum: 1, maximum: 25 },""",
     [], "上限 20→25 与语义无关，判据咬着它就是咬常数")


def mutate_text(c):
    p = c["target"]
    t = rd(p)
    assert c["old"] in t, c["id"] + " 锚点不在"
    wr(p, t.replace(c["old"], c["new"], 1))


def mutate_rules(c):
    d = json.loads(rd(RULES))
    d["boxFields"] = d["boxFields"][:-1]
    wr(RULES, json.dumps(d, ensure_ascii=False, indent=1) + "\n")


def mutate_kb(c):
    keep = [l for l in rd(KB).split("\n") if l.strip() and json.loads(l)["kind"] != "judge"]
    wr(KB, "\n".join(keep) + "\n")


MUT = {"MAO-4": mutate_rules, "MAO-5": mutate_kb}

results = []
for c in CASES:
    backups = {p: rd(p) for p in (SERVER, RULES, KB)}
    try:
        if c["id"] in MUT:
            MUT[c["id"]](c)
        else:
            mutate_text(c)
        code, reds, out = run()
        hit = all(any(r.startswith(e) for r in reds) for e in c["expect"])
        okc = (hit and code != 0) if c["expect"] else (code == 0 and not reds)
        results.append({"id": c["id"], "ok": okc, "code": code, "reds": reds,
                        "expect": c["expect"], "why": c["why"]})
        print("%-7s %s  exit=%d red=%s  ← %s" % (c["id"], "PASS" if okc else "MISS",
                                                 code, ",".join(reds) or "-", c["why"]))
    finally:
        for p, t in backups.items():
            wr(p, t)

green = sum(1 for r in results if r["ok"])
io.open(os.path.join(ROOT, ".csiv", "mut_mao_result.json"), "w", encoding="utf-8").write(
    json.dumps({"total": len(results), "pass": green, "cases": results}, ensure_ascii=False, indent=1))
print("\nRESULT %d/%d" % (green, len(results)))

# 收尾自证：还原后判据必须回到全绿，否则「还原」本身没还原
code, reds, _ = run()
print("restore-check: exit=%d red=%s" % (code, ",".join(reds) or "-"))
sys.exit(0 if green == len(results) and code == 0 else 3)
