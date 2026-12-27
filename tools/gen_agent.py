# -*- coding: utf-8 -*-
"""M2-AO：把项目资产生成成 agent 能用的两件东西——`agent/rules/lumen.rules.json` 与 `agent/kb/index.jsonl`。

两条口径（都写进规格卡 §2/§4）：

1. **rules 是生成物**。每条必须带 `source`，三种形态：
   `contract:<键>`（契约里真实存在的键）/ `E<n>`（准出判据里真实存在的编号）/ `code:<错误码>`（契约里出现过的错误码）。
   无 source 的条目不许存在——它不是规则，是意见。手写的只有「不变量」这几条，且同样要带 source。
2. **kb 是派生 + 策展两层**。派生层按标题切（规格卡切 `## §`、判据切 `### E`），策展层按 `## ` 切。
   块 id 稳定（`spec:<文件名>#<序号>` / `judge:E<n>` / `essential:<文件名>#<序号>`），
   重建不许改 id——检索命中要能顺着 id 回原文核对。

用法：
  python tools/gen_agent.py --rebuild      # 重写 rules.json 与 index.jsonl
  python tools/gen_agent.py --check        # 只校验：现有生成物与源是否同源（不写盘）
"""
import argparse
import glob
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTRACT = os.path.join(ROOT, "schema", "api-contract.json")
JUDGE = os.path.join(ROOT, "docs", "准出判据.md")
RULES = os.path.join(ROOT, "agent", "rules", "lumen.rules.json")
KB = os.path.join(ROOT, "agent", "kb", "index.jsonl")
TERMS = os.path.join(ROOT, "agent", "kb", "terms.json")
CURATED = ["essentials.md", "authoring.md", "verification.md"]

# 手写不变量：只写「哪条是硬约束」，不抄契约原文（抄了就会分叉）。
# level 只有两档：must（违反即拒）/ should（违反不禁，但判据会红）。
INVARIANTS = [
    ("R-001", "must", "盒表每一项必须恰好 34 字段，键顺序与契约一致；加字段只改契约，判据自动跟随", "contract:renderShape"),
    ("R-002", "must", "apiVersion 必须与契约一致；不一致就拒绝服务，不许「降级兼容」", "contract:apiVersion"),
    ("R-003", "must", "源文本非法必须整份拒：boxes 为空 + 一条诊断，不许出「部分盒 + 警告」", "E113"),
    ("R-004", "must", "Rich 只由 lumen_markdown / lumen_mermaid 产生，不许写进页面 DSL（被 E1c 拒）", "code:E1c"),
    ("R-005", "must", "Mermaid 只接受 `graph TD`；`graph LR` 整份拒（转置会让窄高文字盒裁字）", "E113"),
    ("R-006", "must", "图表规格非法整份拒（E4），不许画半张图", "code:E4"),
    ("R-007", "must", "一次点击最多一个动作；动作来源只有两处：控件本体 + 页面 on_tap，顺序固定", "E100"),
    ("R-008", "must", "lumen_render 必须与 lumen_layout + lumen_check 等价（一次拿齐 boxes+diags）", "contract:exports"),
    ("R-009", "should", "像素层判据只判「盒内实测」，不判「和上次一样」；容差来自实测，不许拍", "E106"),
    ("R-010", "should", "字宽是**声明上界**，不是各端字体度量；两侧必须同源同一张表", "E107"),
    ("R-011", "should", "可见降级必须二值、由内容装不装得下驱动，不许截断/缩放/省略号三选一", "E102"),
    ("R-012", "should", "命中顺序必须等于绘制顺序（后画的先命中）", "E94"),
    ("R-013", "should", "新增字段先回答「谁读它」；声明了没人读的字段等于契约在说谎", "E108"),
    ("R-014", "should", "会改变元素数量的规则，必须在数量之外再被验一次", "E112"),
    ("R-015", "should", "源语言接入的最低门槛：整份编译或整份拒、拒绝可枚举、每门语言要有只有它能坏的观测", "E113"),
]


def read(p):
    return io.open(p, encoding="utf-8", newline="").read().replace("\r\n", "\n")


def contract_view():
    """从契约里取三个可判结构。**独立解析**，不引用生成时算过的结论（判据侧会再解一遍）。"""
    c = json.loads(read(CONTRACT))
    m = re.search(r"array<\{([^}]*)\}>", c["renderShape"]["boxes"])
    fields = [s.strip() for s in m.group(1).split(",")] if m else []
    # 契约里同时出现两类 E 串：**错误码**（E0/E1a/E1b/E1c/E1d/E2..E5/E-SELGROUP，宿主真会看到）
    # 与**判据编号引用**（E72/E86/E96…，是「这条规则的理由见 E<n>」）。
    # 不分开的话 `code:E72` 会被当成合法错误码——那不是错误码，是文档编号。
    raw = set(re.findall(r"E-?[A-Za-z0-9]+", json.dumps(c, ensure_ascii=False)))
    # 错误码的形态是「E + 单数字(+单小写)」或「E-大写串」：E0 / E1a / E5 / E-SELGROUP。
    # 两位数以上的 E 串（E72 / E113）一定是判据编号引用，不是宿主能看到的码——
    # 用 fullmatch 卡形态，比维护一张黑名单可靠。
    codes = sorted(x for x in raw if re.fullmatch(r"E(?:\d[a-z]?|-[A-Z]+)", x))
    return c, fields, codes


def judge_ids():
    t = read(JUDGE)
    return re.findall(r"^### (E[0-9]+[a-z]?)", t, re.M)


def check_source(src, c, codes, eids):
    if src.startswith("contract:"):
        k = src.split(":", 1)[1]
        return k in c, "契约无此键"
    if src.startswith("code:"):
        k = src.split(":", 1)[1]
        return k in codes, "契约里没出现过这个错误码"
    m = re.fullmatch(r"E[0-9]+[a-z]?", src)
    if m:
        return src in eids, "准出判据里没这条编号"
    return False, "source 形态非法（只认 contract: / code: / E<n>）"


def build_rules():
    c, fields, codes = contract_view()
    eids = judge_ids()
    rules, bad = [], []
    for rid, lv, st, src in INVARIANTS:
        good, why = check_source(src, c, codes, eids)
        if not good:
            bad.append(f"{rid}: {src} —— {why}")
        rules.append({"id": rid, "level": lv, "statement": st, "source": src})
    if bad:
        raise SystemExit("规则的 source 校验失败（先修源，不要改判据）：\n  " + "\n  ".join(bad))
    return {
        "version": "1",
        "apiVersion": c["apiVersion"],
        "boxFields": fields,
        "exports": c["exports"],
        "errorCodes": codes,
        "rules": rules,
    }


def cut(path, kind, pid, pattern, limit=1800, id_from_title=None):
    """按标题切块。`pattern` 是标题正则，块正文到下一个同级标题为止。"""
    t = read(path)
    lines = t.split("\n")
    hits = [(i, ln) for i, ln in enumerate(lines) if re.match(pattern, ln)]
    out = []
    for n, (i, ln) in enumerate(hits):
        end = hits[n + 1][0] if n + 1 < len(hits) else len(lines)
        title = re.sub(r"^#+\s*", "", ln).strip()
        text = "\n".join(lines[i:end]).strip()
        if len(text) > limit:
            text = text[:limit] + " …（截断，全文见 " + os.path.relpath(path, ROOT).replace("\\", "/") + "）"
        bid = "%s#%d" % (pid, n)
        if id_from_title:
            m = re.search(id_from_title, title)
            if m:
                bid = pid + ":" + m.group(1)
        out.append({"id": bid, "title": title, "path": os.path.relpath(path, ROOT).replace("\\", "/"),
                    "kind": kind, "text": text})
    return out


def build_terms(blocks):
    """术语块：`term:<slug>`。文本里同时写**术语 / 别名 / 定义 / 相关块 id**——
    别名进文本，检索就能把「换个说法」接住；相关块 id 进文本，命中后可直接回原文。"""
    if not os.path.exists(TERMS):
        return []
    src = json.loads(read(TERMS))
    known = {b["id"] for b in blocks}
    out, bad = [], []
    for t in src["terms"]:
        miss = [r for r in t["refs"] if r not in known]
        if miss:
            bad.append("%s → %s" % (t["slug"], ",".join(miss)))
            continue
        text = "\n".join([
            "术语：" + t["term"],
            "别名：" + " / ".join(t["aliases"]),
            "定义：" + t["def"],
            "相关块：" + " / ".join(t["refs"]),
        ])
        out.append({"id": "term:" + t["slug"], "title": t["term"] + "（术语表）",
                    "path": "agent/kb/terms.json", "kind": "term", "text": text,
                    "refs": t["refs"]})
    if bad:
        raise SystemExit("术语表的 refs 指向不存在的块（先修源，不要删校验）：\n  " + "\n  ".join(bad))
    return out


def build_kb():
    blocks = []
    specs = sorted(glob.glob(os.path.join(ROOT, "docs", "规格卡-*.md")))
    for p in specs:
        stem = os.path.splitext(os.path.basename(p))[0].replace("规格卡-", "")
        blocks += cut(p, "spec", "spec:" + stem, r"^##\s")
    # 判据：整篇的大标题也切一块（否则 E 编号之外的「三态口径」等前言不可检索）
    tp = read(JUDGE).split("\n")
    hits = [(i, ln) for i, ln in enumerate(tp) if re.match(r"^#\s", ln)]
    if hits:
        i = hits[0][0]
        blocks.append({"id": "judge:intro", "title": re.sub(r"^#+\s*", "", tp[i]).strip(),
                       "path": "docs/准出判据.md", "kind": "judge", "text": "\n".join(tp[i:i + 24])})
    blocks += cut(JUDGE, "judge", "judge", r"^###\sE[0-9]", id_from_title=r"^(E[0-9]+[a-z]?)")
    for f in CURATED:
        p = os.path.join(ROOT, "agent", "kb", f)
        if os.path.exists(p):
            blocks += cut(p, "essential", "essential:" + f[:-3], r"^##\s")
    # 术语块最后加：它的 refs 要校验「前面的块都在」，顺序反了就会假绿。
    blocks += build_terms(blocks)
    return blocks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if not (a.rebuild or a.check):
        ap.error("要么 --rebuild 要么 --check")

    rules = build_rules()
    blocks = build_kb()
    if a.rebuild:
        os.makedirs(os.path.dirname(RULES), exist_ok=True)
        os.makedirs(os.path.dirname(KB), exist_ok=True)
        io.open(RULES, "w", encoding="utf-8", newline="\n").write(
            json.dumps(rules, ensure_ascii=False, indent=1) + "\n")
        io.open(KB, "w", encoding="utf-8", newline="\n").write(
            "\n".join(json.dumps(b, ensure_ascii=False) for b in blocks) + "\n")
        print("rebuild: rules %d 条 / kb %d 块" % (len(rules["rules"]), len(blocks)))
        print("  must=%d should=%d 字段=%d 导出=%d 错误码=%d"
              % (sum(1 for r in rules["rules"] if r["level"] == "must"),
                 sum(1 for r in rules["rules"] if r["level"] == "should"),
                 len(rules["boxFields"]), len(rules["exports"]), len(rules["errorCodes"])))
    else:
        old = json.loads(read(RULES)) if os.path.exists(RULES) else None
        oldkb = [json.loads(l) for l in read(KB).split("\n") if l.strip()] if os.path.exists(KB) else []
        ok = old == rules and [b["id"] for b in oldkb] == [b["id"] for b in blocks]
        print(("RESULT OK 生成物与源同源（rules %d / kb %d）" % (len(rules["rules"]), len(blocks)))
              if ok else "RESULT STALE 生成物与源不同源，跑 --rebuild")
        sys.exit(0 if ok else 3)


main()
