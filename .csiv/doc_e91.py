# -*- coding: utf-8 -*-
"""追加 E91（判据不许钉全局版本号与全局计数）。"""
import io

P = r"D:\forMoonbit365\LumenUI\docs\准出判据.md"
ADD = r'''

### E91 判据不许钉「全局版本号」与「全局计数」

**是什么**：一条判据可以说「**我引入的东西还在**」与「版本不早于我引入时」，但**不许**说
「全局版本号恰好等于我这个值」或「全局条目总数恰好等于我这个数」。

**为什么**：M2-T 的 28j 原文是

    const vOk = contract.apiVersion === '1.22.0';
    const rOk = contract.dispatchRules.length === 37 && ...

M2-U 把版本升到 1.23.0、规则加到 38 条之后，28j 立刻变红——**而 M2-T 的规则一条都没被删、
盒模板仍含 `fit`/`radius`**，语义完全没退化。两类伤害：

1. **每加一段就必须回来改上一段的断言**。改断言是风险动作，迟早滑成「为了让它绿而改断言」，
   那时这条判据就死了（而它死得还很安静——绿着死的）。
2. **红的原因与它想守的东西无关**。这次红在版本号，不在「规则被删」，
   看日志的人第一反应会是「M2-T 的契约坏了」，被引到完全错的方向。

**判据形态**（本项目的写法）：

    const vOk = ge(contract.apiVersion, '1.22.0');            // 不早于我引入时
    const tOk = /src,fit,radius,size/.test(renderShape.boxes); // 我的字段还在模板里
    const rOk = dispatchRules.length >= 37                     // 不比我引入时少
      && dispatchRules.some(r => r.includes('`fit`') && r.includes('`-1`'));  // 我那条规则还在

**怎么算违反**：判据里出现 `=== '1.x.y'`（全局版本）或 `=== <精确条数>`（全局计数），
除非能说明「这个值**只能**由我这段代码决定」（例如「本段新增规则恰好 1 条」这类局部计数是可以的）。

**反例清单**（本项目已中招，均已改为存在性/`>=`）：`24f`、`25f`、`26f`、`27h`、`28j`。
'''
s = io.open(P, encoding="utf-8").read()
if "### E91" in s:
    print("已存在，跳过")
else:
    out = s.rstrip("\n") + "\n" + ADD
    io.open(P, "w", encoding="utf-8", newline="\n").write(out)
    print("已追加 E91，行数", len(out.splitlines()))
