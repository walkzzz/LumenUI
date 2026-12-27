# -*- coding: utf-8 -*-
"""M2-AO 门禁（第 11 道）：agent 交付面的 10 项判据。

为什么单独一道：这十项里有四项要**真起进程、真走 stdio 往返**（MCP），两项要读生成物并与源独立比对，
一项要判检索质量。它们与 check_api 的「一次 vm 加载、纯函数各样」不是同一种判据形态；
混进去会让 check_api 变慢、且失败时定位不到是「库坏了」还是「交付面坏了」。

口径（与项目其它判据一致）：
- 三态：`[PASS]` / `[FAIL]` / `[SKIP]`（不可测），任一 FAIL 退 3，有 SKIP 也退 3；
- 判据不复用生成器的结论：这里**独立**从契约与准出判据解析，再与生成物比对（A8）；
- 检索质量（A9）用**固定 query + 语义期望集**，不用「跑一遍看结果再定期望」。
"""
import glob
import io
import json
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = "node"
SERVER = os.path.join(ROOT, "agent", "mcp", "server.mjs")
ORACLE = os.path.join(ROOT, "tools", "agent_oracle.mjs")
CONTRACT = os.path.join(ROOT, "schema", "api-contract.json")
RULES = os.path.join(ROOT, "agent", "rules", "lumen.rules.json")
KB = os.path.join(ROOT, "agent", "kb", "index.jsonl")
SKILL = os.path.join(ROOT, "agent", "skills", "lumen-authoring", "SKILL.md")
JUDGE = os.path.join(ROOT, "docs", "准出判据.md")
sys.path.insert(0, os.path.join(ROOT, "tools"))

checks = []      # [(ok|None, 名字, 备注)]
def ok(name, note=""):
    checks.append((True, name, note))
def bad(name, note=""):
    checks.append((False, name, note))
def skip(name, why):
    checks.append((None, name, why))


def read(p):
    return io.open(p, encoding="utf-8", newline="").read().replace("\r\n", "\n")


def contract_view():
    """独立解析契约（**不 import gen_agent**）：字段序列 / 导出 / 错误码形态。"""
    c = json.loads(read(CONTRACT))
    m = re.search(r"array<\{([^}]*)\}>", c["renderShape"]["boxes"])
    fields = [s.strip() for s in m.group(1).split(",")] if m else []
    raw = set(re.findall(r"E-?[A-Za-z0-9]+", json.dumps(c, ensure_ascii=False)))
    codes = sorted(x for x in raw if re.fullmatch(r"E(?:\d[a-z]?|-[A-Z]+)", x))
    return c, fields, codes


# ---------- MCP 客户端（stdio JSON-RPC，行分隔） ----------
class Mcp:
    def __init__(self):
        self.p = subprocess.Popen([NODE, SERVER], cwd=ROOT, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  text=True, encoding="utf-8", errors="replace", bufsize=1)
        self.q = queue.Queue()
        self.n = 0
        threading.Thread(target=self._reader, daemon=True).start()

    def _reader(self):
        for line in self.p.stdout:
            self.q.put(line)

    def call(self, method, params=None):
        self.n += 1
        msg = {"jsonrpc": "2.0", "id": self.n, "method": method}
        if params is not None:
            msg["params"] = params
        self.p.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
        self.p.stdin.flush()
        while True:
            line = self.q.get(timeout=20)
            try:
                r = json.loads(line)
            except Exception:
                continue
            if r.get("id") == self.n:
                return r

    def notify(self, method):
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": method}) + "\n")
        self.p.stdin.flush()

    def close(self):
        try:
            self.p.stdin.close()
            self.p.terminate()
        except Exception:
            pass


def oracle(args):
    p = subprocess.run([NODE, ORACLE] + args, cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or p.stdout.strip())
    return json.loads(p.stdout)


def tool_json(resp):
    """取 tools/call 的 content[0].text 并解析；协议错误返回 None。"""
    if "error" in resp:
        raise RuntimeError("协议错误：" + str(resp["error"]))
    r = resp.get("result") or {}
    txt = (r.get("content") or [{}])[0].get("text")
    return (json.loads(txt) if txt else None), bool(r.get("isError"))


def main():
    c, fields, codes = contract_view()

    # 样本（与 canvas_kind 的缺省样本同一份，避免「判据用自己的样本」）
    try:
        import canvas_kind as ck
        md_src, mm_src = ck.MD_SAMPLE, ck.MM_SAMPLE
    except Exception as e:
        md_src = mm_src = None
        skip("A4", "取不到 canvas_kind.MD_SAMPLE（%s）" % e)

    # 图表 spec 是 `chart { ... }` 块文本（`scan_fields` 抽 kind/x/y/title/height），
    # 不是 JSON；`vmax` 不是输入，实现里 `nice_ceil(max)` 自动算。
    CHART = "\n".join([
        "chart {",
        "  kind: Bar,",
        '  title: "月活",',
        '  x: "一,二,三,四,五,六,七,八",',
        '  y: "12,48,30,72,55,90,33,60",',
        "}",
    ])

    m = None
    try:
        m = Mcp()
    except Exception as e:
        for k in ("A1", "A2", "A3", "A4", "A5", "A6", "A7"):
            bad(k, "起不了 MCP server：%s" % e)

    if m:
        # A1 握手
        try:
            r = m.call("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                      "clientInfo": {"name": "check_agent", "version": "1"}})["result"]
            m.notify("notifications/initialized")
            good = (r.get("protocolVersion") == "2025-06-18"
                    and r.get("serverInfo", {}).get("version") == c["apiVersion"]
                    and isinstance(r.get("capabilities", {}).get("tools"), dict))
            ok("A1 握手：protocolVersion + serverInfo.version == 契约 %s + capabilities.tools" % c["apiVersion"],
               "" if good else json.dumps(r, ensure_ascii=False)[:200]) if good else \
                bad("A1 握手信息不全", json.dumps(r, ensure_ascii=False)[:200])
        except Exception as e:
            bad("A1 握手失败", str(e)[:200])

        # A2 工具清单
        try:
            tl = m.call("tools/list")["result"]["tools"]
            names = [t["name"] for t in tl]
            want = ["lumen_compile", "lumen_compile_markdown", "lumen_compile_mermaid",
                    "lumen_compile_chart", "lumen_lookup"]
            probs = []
            if names != want:
                probs.append("清单 %s != %s" % (names, want))
            for t in tl:
                sch = t.get("inputSchema") or {}
                if not t.get("description"):
                    probs.append(t["name"] + " 无 description")
                if sch.get("type") != "object":
                    probs.append(t["name"] + " schema.type != object")
                req = sch.get("required")
                # 入参名是接口契约的一部分：宿主靠 `required` 决定必填什么。
                # 只判 `required ⊆ properties` 太松——`required: []` 也满足它，宿主
                # 得先发一次缺参调用才知道必填（变异 MAO-1 正是从这里漏过去的）。
                need = {"lumen_compile": ["source"], "lumen_compile_markdown": ["source"],
                        "lumen_compile_mermaid": ["source"], "lumen_compile_chart": ["spec"],
                        "lumen_lookup": ["query"]}.get(t["name"])
                if not isinstance(req, list):
                    probs.append(t["name"] + " 无 required 数组")
                elif need and sorted(req) != sorted(need):
                    probs.append("%s required=%s ≠ %s" % (t["name"], req, need))
                else:
                    props = (sch.get("properties") or {})
                    miss = [r for r in req if r not in props]
                    if miss:
                        probs.append("%s required 里有未声明参数 %s" % (t["name"], miss))
            (ok("A2 工具清单：5 个，required 恰好等于各工具入参（source×3 / spec / query）")
             if not probs else bad("A2 工具清单不合规", "；".join(probs)[:300]))
        except Exception as e:
            bad("A2 tools/list 失败", str(e)[:200])

        # A3 页面面：MCP vs 直调（逐盒 id 序列）
        try:
            o = oracle(["layout", "0"])
            src = oracle(["src", "0"])["source"]
            payload, _ = tool_json(m.call("tools/call", {"name": "lumen_compile", "arguments": {"source": src}}))
            ids = [b["id"] for b in payload["boxes"]]
            (ok("A3 lumen_compile 与直调一致：%d 盒、id 序列逐项相同（%s）" % (len(ids), o["name"]))
             if ids == o["ids"] else
             bad("A3 MCP 盒表与直调不一致", "MCP %d 盒 vs 直调 %d 盒；首个不同位置 %s"
                 % (len(ids), len(o["ids"]),
                    next((i for i, (a, b) in enumerate(zip(ids, o["ids"])) if a != b), "尾部"))))
        except Exception as e:
            bad("A3 页面面比对失败", str(e)[:240])

        # A4 / A5 / A6 三个源语言工具
        def src_tool(name, src, tag, want_n, probe, arg="source"):
            """`want_n` 为 None 表示**不判总盒数**（图表的总盒数随 grid 数变化，
            钉死它等于钉死一个与语义无关的常数——E91 的同一课）。"""
            try:
                payload, iserr = tool_json(m.call("tools/call", {"name": name, "arguments": {arg: src}}))
                if iserr:
                    bad("%s 把「数据」报成了「环境」" % tag, json.dumps(payload, ensure_ascii=False)[:160])
                    return
                n = len(payload.get("boxes") or [])
                good, why = probe(payload)
                if not good:
                    bad("%s 读数不符" % tag, why)
                elif want_n is not None and n != want_n:
                    bad("%s 盒数不符" % tag, "期望 %d 盒，实得 %d 盒" % (want_n, n))
                else:
                    ok("%s %s（%d 盒）" % (tag, why, n))
            except Exception as e:
                bad("%s 调用失败" % tag, str(e)[:200])

        if md_src:
            src_tool("lumen_compile_markdown", md_src, "A4 Markdown",
                     22, lambda p: (p["boxes"][0].get("role") == "md_page"
                                    and all(b["kind"] == "Rich" for b in p["boxes"]),
                                    "首盒 role=md_page、kind 全 Rich"))
            src_tool("lumen_compile_mermaid", mm_src, "A5 Mermaid",
                     33, lambda p: (sum(1 for b in p["boxes"] if b.get("role") == "mm_node_rect") == 3,
                                    "mm_node_rect 3 个"))
        src_tool("lumen_compile_chart", CHART, "A6 图表", None,
                 lambda p: (sum(1 for b in p["boxes"] if b.get("role") == "bar") == 8
                            and sum(1 for b in p["boxes"] if b.get("role") == "labelX") == 8,
                            "bar 8 + labelX 8"),
                 arg="spec")

        # A7 数据面失败 ≠ 环境失败
        try:
            payload, iserr = tool_json(m.call("tools/call",
                                              {"name": "lumen_compile_mermaid",
                                               "arguments": {"source": "flowchart TD\nA --> B"}}))
            codes_in = [d.get("code") for d in (payload.get("diags") or [])]
            good = (payload.get("boxes") == [] and "E5" in codes_in and not iserr)
            # 图表是同一条口径的另一条入口：非法 spec 走 E4，也必须是数据面失败。
            p2, e2 = tool_json(m.call("tools/call", {"name": "lumen_compile_chart", "arguments": {
                "spec": "chart {\n  kind: Bar,\n  x: \"a,b\",\n  y: \"1\",\n}"}}))
            c2 = [d.get("code") for d in (p2.get("diags") or [])]
            good2 = (p2.get("boxes") == [] and "E4" in c2 and not e2)
            (ok("A7 非法源：boxes 空 + E5/E4，且**未**设 isError（数据面 ≠ 协议面，两条入口都验）")
             if good and good2
             else bad("A7 非法源的失败形态不对", "mermaid: boxes=%d diags=%s isError=%s / chart: boxes=%d diags=%s isError=%s"
                      % (len(payload.get("boxes") or []), codes_in, iserr,
                         len(p2.get("boxes") or []), c2, e2)))
        except Exception as e:
            bad("A7 非法源调用失败", str(e)[:200])

        m.close()

    # A8 rules 与契约同源
    try:
        r = json.loads(read(RULES))
        probs = []
        if r.get("boxFields") != fields:
            probs.append("boxFields %d 项 != 契约 %d 项" % (len(r.get("boxFields") or []), len(fields)))
        if r.get("exports") != c["exports"]:
            probs.append("exports 不一致")
        if not r.get("errorCodes"):
            probs.append("errorCodes 为空")
        if r.get("apiVersion") != c["apiVersion"]:
            probs.append("apiVersion 不一致")
        eids = set(re.findall(r"^### (E[0-9]+[a-z]?)", read(JUDGE), re.M))
        for rule in r.get("rules") or []:
            s = rule.get("source", "")
            if s.startswith("contract:"):
                if s.split(":", 1)[1] not in c:
                    probs.append("%s 的 source 键不存在：%s" % (rule["id"], s))
            elif s.startswith("code:"):
                if s.split(":", 1)[1] not in r["errorCodes"]:
                    probs.append("%s 的 source 码不在错误码集：%s" % (rule["id"], s))
            elif re.fullmatch(r"E[0-9]+[a-z]?", s):
                if s not in eids:
                    probs.append("%s 的 source 判据不存在：%s" % (rule["id"], s))
            else:
                probs.append("%s 的 source 形态非法：%r" % (rule["id"], s))
        must = sum(1 for x in r.get("rules") or [] if x.get("level") == "must")
        if must < 6:
            probs.append("must 只有 %d 条（应 ≥ 6）" % must)
        (ok("A8 rules 同源：字段 %d / 导出 %d / 错误码 %d / 规则 %d（must %d），每条 source 可解析"
            % (len(fields), len(c["exports"]), len(r["errorCodes"]), len(r["rules"]), must))
         if not probs else bad("A8 rules 与源不同源", "；".join(probs)[:320]))
    except Exception as e:
        bad("A8 读 rules 失败", str(e)[:200])

    # A9 KB 覆盖 + 检索质量
    try:
        blocks = [json.loads(l) for l in read(KB).split("\n") if l.strip()]
        specs = sorted(glob.glob(os.path.join(ROOT, "docs", "规格卡-*.md")))
        eids = re.findall(r"^### (E[0-9]+[a-z]?)", read(JUDGE), re.M)
        by_id = {b["id"]: b for b in blocks}
        spec_ids = {b["path"] for b in blocks if b["kind"] == "spec"}
        miss_spec = [os.path.basename(p) for p in specs
                     if os.path.relpath(p, ROOT).replace("\\", "/") not in spec_ids]
        have_e = {b["id"].replace("judge:", "") for b in blocks if b["kind"] == "judge"}
        miss_e = [e for e in eids if e not in have_e]
        ess = [b for b in blocks if b["kind"] == "essential"]
        base = []
        if miss_spec:
            base.append("规格卡缺块 %d 份（如 %s）" % (len(miss_spec), miss_spec[0]))
        if miss_e:
            base.append("判据缺块 %d 条（如 %s）" % (len(miss_e), miss_e[0]))
        if len(ess) < 6:
            base.append("策展块只有 %d 块" % len(ess))
        (ok("A9a KB 覆盖：规格卡 %d 份 / 判据 %d 条 / 策展 %d 块，全部有块（共 %d 块）"
            % (len(specs), len(eids), len(ess), len(blocks))) if not base
         else bad("A9a KB 覆盖不全", "；".join(base)[:300]))

        # 检索质量：10 个固定 query。判两件：首位 ∈ 期望块，**且** top3 里有一个
        # 非 term 的期望块（防「术语表独吞」——把答案抄进词表就能全绿，那判的是抄写）。
        QUERIES = [
            ("graph LR 为什么不支持", {"term:mermaid", "essential:authoring#3",
                                   "spec:M2-AN-markdown-mermaid#6", "judge:E113"}),
            ("盒表 34 个字段 怎么读", {"term:field12", "essential:essentials#2"}),
            ("画布盒必须第一个 push", {"term:canvas-first", "spec:M2-AN-markdown-mermaid#6",
                                   "essential:verification#3"}),
            ("字宽 声明上界 advance", {"term:advance", "judge:E107", "spec:M2-AH-char-adv#3"}),
            ("抽稀 step 标签 对齐", {"term:thin", "judge:E112", "spec:M2-AM-chart-multiscreen#1",
                                   "spec:M2-AM-chart-multiscreen#4"}),
            ("可见降级 二值", {"term:degrade", "judge:E102", "spec:M2-AC-tabs-narrow#1"}),
            ("错误码 E1d 非容器挂子", {"term:e1d", "essential:authoring#0", "essential:authoring#4"}),
            ("不可测 skip 三态协议", {"term:skip", "judge:E104", "spec:M2-AE-skip-protocol#3"}),
            ("MCP 工具 交付面", {"term:mcp", "spec:M2-AO-agent-delivery#2", "essential:essentials#1"}),
            ("命中顺序 等于 绘制顺序", {"term:hit-order", "judge:E94"}),
        ]
        m2 = Mcp()
        try:
            m2.call("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}})
            got, badq = 0, []
            for q, want in QUERIES:
                payload, _ = tool_json(m2.call("tools/call",
                                               {"name": "lumen_lookup", "arguments": {"query": q, "k": 3}}))
                hits = payload.get("hits") or []
                first = hits[0]["id"] if hits else None
                # 防「术语表独吞」：首位必须是期望块之一，且 top3 里还要有一个**非 term**
                # 的期望块。只判首位 ∈ 期望的话，把答案抄进术语表就能全绿——
                # 那判的不是检索，是抄写。
                bridged = [h["id"] for h in hits
                           if h["id"] in want and not h["id"].startswith("term:")]
                if first in want and bridged:
                    got += 1
                elif first in want:
                    badq.append("%s → 首位 %s 对，但 top3 没有真块（术语表独吞）" % (q, first))
                else:
                    badq.append("%s → %s" % (q, first))
            (ok("A9b 检索：%d/%d（首位命中且 top3 有真块，k=3）" % (got, len(QUERIES)))
             if got >= 8 else bad("A9b 检索质量不足", "%d/%d；%s" % (got, len(QUERIES), "；".join(badq)[:260])))
        finally:
            m2.close()
    except Exception as e:
        bad("A9 KB 检查失败", str(e)[:220])

    # A10 Skill 引用可达
    try:
        t = read(SKILL)
        paths = re.findall(r"`([A-Za-z0-9_./\\-]+\.(?:md|mjs|py|json|js|mbt))`", t)
        thumb = [p for p in paths if not p.startswith(("http", "E"))]
        miss = []
        for p in set(thumb):
            cand = p if os.path.isabs(p) else os.path.join(ROOT, p.replace("\\", "/"))
            if not os.path.exists(cand) and not glob.glob(os.path.join(ROOT, "**", os.path.basename(p)), recursive=True):
                miss.append(p)
        tools_named = set(re.findall(r"`(lumen_[a-z_]+)`", t))
        eids = set(re.findall(r"^### (E[0-9]+[a-z]?)", read(JUDGE), re.M))
        # Skill 里同时会出现**判据编号**（E113）与**错误码**（E5/E1c）——两者都是合法引用。
        e_ok = eids | set(codes)
        # 「E1–E113」这种**区间**在描述编号范围，两端不保证各自是独立判据，
        # 先把区间整段剔掉再扫单点引用，否则范围写法会被误判成断链。
        t_scan = re.sub(r"E\d{1,3}\s*[–\-~—]\s*E\d{1,3}", " ", t)
        e_used = set(re.findall(r"\bE([0-9]{1,3}[a-z]?)\b", t_scan))
        e_miss = ["E" + e for e in e_used if ("E" + e) not in e_ok]
        probs = []
        if miss:
            probs.append("路径不存在：%s" % ", ".join(miss[:4]))
        if e_miss:
            probs.append("判据不存在：%s" % ", ".join(e_miss[:4]))
        (ok("A10 Skill 引用可达：%d 个路径 / %d 个工具名 / %d 个判据编号，全部存在"
            % (len(set(thumb)), len(tools_named), len(e_used)))
         if not probs else bad("A10 Skill 引用有断链", "；".join(probs)[:300]))
    except Exception as e:
        bad("A10 读 Skill 失败", str(e)[:200])

    # ---- 输出 ----
    red = [c1 for c1 in checks if c1[0] is False]
    sk = [c1 for c1 in checks if c1[0] is None]
    for st, name, note in checks:
        tag = "[PASS]" if st else ("[SKIP]" if st is None else "[FAIL]")
        print("%s %s%s" % (tag, name, ("；" + note) if note else ""))
    print("TOTAL %d 项，红 %d，skip %d" % (len(checks), len(red), len(sk)))
    sys.exit(0 if (not red and not sk) else 3)


main()
