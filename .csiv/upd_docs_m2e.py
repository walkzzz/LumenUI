# -*- coding: utf-8 -*-
"""M2-E 文档同步：准出判据 E38–E40、概要 §7/§8/§9/§13B/§14、README、规格卡 §9。"""
import io
import pathlib

root = pathlib.Path(r"D:\forMoonbit365\LumenUI")


def rw(rel, fn):
    p = root / rel
    s = io.open(p, encoding="utf-8").read()
    s2 = fn(s)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s2)
    print("patched", rel)


# ---------------- 准出判据 ----------------
def patch_criteria(s):
    s = s.rstrip("\n") + """

## 附：M2-E 增量判据（2026-12-26 追加，不改上面任何一条的阈值）

| 编号 | 判据 | 阈值 | 测法（已实测的按实际输出写） |
|---|---|---|---|
| E38 | 密码框显示掩码 | `node tools\\check_api.mjs` 输出 `PASS 密码框掩码：8 码点 → 8 个点，state 仍是明文，几何未变` | `01_login` 的 `pwd` 空值时仍是灰占位符且 `sec=true`；输入 8 位后 `label` 恰为 8 个 `•`、`ph=false`、`state=value=pwd:12345678`（明文如实保留）；7 个盒的 `x/y/w/h` 与输入前逐个相等 |
| E39 | 掩码按码点、先截断后掩码 | `moon test` 的 S13 通过；门禁 13c 输出「9 码点 + max_chars 4 → 4 个点」 | emoji 4 码点 → 4 个点（不是 8 个）；超长注入被 `max_chars` 钳后再掩码；非 `secure` 框一个点都不许有 |
| E40 | `secure` 不改变协议形状以外的任何东西 | 门禁 13a/13c 通过 + `moon test -p cmd/api` 43/43 | `exports` 仍 8 个、`inputShape` 5 字段不变、`renderShape.boxes` 多 `sec`；`apiVersion` 1.7.0 与产物 `lumen_version()` 一致 |

**M2-E 的诚实边界（写进判据，别当已有）**：掩码不提供机密性。`state` 明文、
`play.html?type=pwd:xxx` 会把明文写进 URL 与浏览器历史。真宿主必须自己管传输与存储。
`secure` 只是「别把这段显示文本当真值回填」的信号。
"""
    return s


rw("docs/准出判据.md", patch_criteria)

# ---------------- 设计概要 ----------------
def patch_summary(s):
    # §7 推进表加 M2-E 行（紧跟 M2-D 行）
    m2d_marker = "| **M2-D** | 受控输入只在「为验证而造的屏」里成立"
    i = s.index(m2d_marker)
    j = s.index("\n", i)
    row = (
        "\n| **M2-E** | 首屏能输入了，但密码明文画在屏上——「做出来的是个错误的东西」 | "
        "CR-007 加 `TextField.secure`（KBool，fieldsTotal 324→325）+ `Box.sec`；掩码在库的 `field_text` 里做"
        "（按码点、先截断后掩码、空值走占位符），**绘制层零改动**；API 1.6.0→1.7.0（renderShape 多了 `sec`） | "
        "首屏密码 8 码点→8 个 `••`、`state` 仍明文、7 盒几何不动；`moon test` 100/100、`cmd/api` 43/43；门禁 13 段 | E38–E40 |"
    )
    s = s[:j] + row + s[j:]

    # §8 缺陷账加 D23
    s = s.replace(
        "| D22 |",
        "| D23 | 密码明文显示，而且「明文」还被写进了没人质疑的验收里 | M2-D 的首屏 `pwd` 是真 `TextField` 了，但没有任何字段能表达「这是密码」——`TextField` 只有 value/placeholder/max_chars/on_change | "
        "CR-007 加 `secure`；掩码放库里而不是两个宿主各写一遍（双后端必然漂移）；判据里同时钉「显示了几个点」与「state 仍是明文」两条反向断言 |\n| D22 |",
        1,
    )

    # §9 门禁矩阵数字
    s = s.replace("| `moon test`（96）+ `moon test -p cmd/api`（41） |", "| `moon test`（100）+ `moon test -p cmd/api`（43） |", 1)
    s = s.replace("| `node tools\\check_api.mjs` | 12 段：", "| `node tools\\check_api.mjs` | 13 段：", 1)
    s = s.replace("、**首屏真输入 12a–12c** |", "、首屏真输入 12a–12c、**密码掩码 13a–13c** |", 1)

    # §14 复现命令数字
    s = s.replace("moon test                                        # 96/96", "moon test                                        # 100/100", 1)
    s = s.replace("moon test -p walkzzz/lumen-moon/cmd/api          # 41/41（foreign_library 包必须显式 -p）",
                  "moon test -p walkzzz/lumen-moon/cmd/api          # 43/43（foreign_library 包必须显式 -p）", 1)

    # 13B 小节
    extra = """
---

## 13B. M2-E 已落地：密码掩码（API 1.7.0）

| 项 | 内容 |
| :--- | :--- |
| 契约 delta | `TextField.secure`（KBool）→ `fieldsTotal` 324→325；`renderShape.boxes` 加 `sec`；`apiVersion` 1.6.0→**1.7.0**（形状变了才升版，这是 M1-B 定的口径） |
| 掩码在哪做 | 库的 `field_text` 里。**绘制层零改动**：`label` 出来就已经是 `•••`。理由与 ADR-008 同源——显示文本由库算，真值在状态串；交给两个宿主各写一遍「按码点切」必然漂移 |
| 三条口径 | 按码点（emoji 4 码点 = 4 个点，不是 8）；先截断后掩码（`max_chars` 4 的框注入 9 码点只画 4 个点）；空值不掩码（仍显示灰占位符） |
| 诚实边界 | 掩码**不提供机密性**：`state` 明文、`?type=pwd:xxx` 会把明文写进 URL。`secure` 的含义只是「别把这段显示文本当真值回填」 |
| 门禁 | 第 13 段 13a–13c；`moon test` 100/100、`cmd/api` 43/43、`check_test` 基线 100/43 |

**顺手修掉的一处脆弱**：`A05` 原来硬编码 `"version":"1.6.0"`，升版就得改用例——
现在改成 `count_of(one, "\\"version\\":\\"" + lumen_version() + "\\"")`，判据从产物自证，不再随版本号过期。

**下一处候选**：`Text.text_from` 绑到 secure 框会拿到掩码串（这是有意的安全默认），但没有「点眼睛看明文」；
`show` 类反向动作缺失（`hide:hint` 之后没有任何路径把 hint 显回来）；`02_product_list` 的 5 个条目写死在语料里，没有数据源。
"""
    if "## 13B. M2-E 已落地" not in s:
        s = s.replace("\n## 14. 附录", extra + "\n## 14. 附录", 1)
    return s


rw("设计概要.md", patch_summary)

# ---------------- README ----------------
def patch_readme(s):
    s = s.replace("moon test                                        # 96/96", "moon test                                        # 100/100", 1)
    s = s.replace("moon test -p walkzzz/lumen-moon/cmd/api          # 41/41", "moon test -p walkzzz/lumen-moon/cmd/api          # 43/43", 1)
    s = s.replace("node tools\\check_api.mjs                         # 12 段 · 11 屏 100 盒 · RESULT OK",
                  "node tools\\check_api.mjs                         # 13 段 · 11 屏 100 盒 · RESULT OK", 1)
    s = s.replace("python tools\\check_tests.py                      # 96 / cmd-api 41",
                  "python tools\\check_tests.py                      # 100 / cmd-api 43", 1)
    s = s.rstrip("\n") + """

## M2-E 密码掩码（API 1.7.0）

```powershell
moon test                                        # 100/100
moon test -p walkzzz/lumen-moon/cmd/api          # 43/43
node tools\\check_api.mjs                         # 13 段 · 11 屏 100 盒 · RESULT OK
```

`TextField` 加 `secure: true` 之后，值在**显示层**被掩成 `•`：一个码点一个点，先按 `max_chars` 截断再掩，
空值仍显示灰色占位符（空密码不该是一串点）。

- 掩码在库的 `field_text` 里做，**两个绘制后端一行都不用改**——`label` 出来就已经是点。
- `Box` 新增 `sec`，`apiVersion` 1.6.0 → **1.7.0**：`renderShape` 的字段集变了，宿主必须知道。
- **掩码不是加密**：`state` 里的值仍是明文，`play.html?type=pwd:12345678` 会把明文写进 URL。
  `sec` 的唯一含义是「这段显示文本不能当真值回填」。

```powershell
# 证据：首屏密码框敲 8 位 → 8 个点，账号行不受影响
chrome --headless=new --window-size=760,940 --screenshot=assets\\render\\login_typed.png `
  "file:///D:/forMoonbit365/LumenUI/assets/render/play.html?type=pwd:12345678#01_login"
```

坑：`live.html` 是逐屏渐进绘制的，`--virtual-time-budget` 给 15000 仍可能只截到第一屏（28KB 那张就是），
给 20000–25000 才稳；判据是图里 stats 行写「屏数 11 · 盒合计 100」。
"""
    return s


rw("probe/lumen-moon/README.md", patch_readme)

# ---------------- 规格卡 §9 ----------------
def patch_card(s):
    s = s.replace("""## 9. 实测结果

（实现后填写）""", """## 9. 实测结果

实测时间 2026-12-26，全部真跑。

| 项 | 期望 | 实测 |
|---|---|---|
| `fieldsTotal` | 325 | 325（`gen_schema.py` 输出 `{"status":"ok","changed":true,"components":21,"fieldsTotal":325}`） |
| `apiVersion` | 1.7.0 且与产物一致 | 契约 1.7.0 / `lumen_version()` 1.7.0；先前不一致时门禁真的红过：「FAIL 版本不一致：产物 1.6.0 vs 契约 1.7.0」 |
| `moon test` | 100/100 | **100/100**（新增 S12/S13） |
| `cmd/api` | 43/43 | **43/43**（新增 A11/A12） |
| 首屏掩码 | 8 码点 → 8 个点、state 明文 | `PASS 密码框掩码：8 码点 → 8 个点，state 仍是明文，几何未变` |
| 空值不掩码 | 灰占位符 | `PASS 首屏 pwd 已标记 secure，空值仍显示占位符 "密码（至少 8 位）"` |
| 先截断后掩码 | 9 码点 + `max_chars 4` → 4 个点 | `PASS secure 只作用于声明它的框，且先截断（9 码点 + max_chars 4 → 4 个点）` |
| 几何不变 | 7 盒逐字段相等 | A12 与门禁 13b 双份断言通过 |
| 双后端一致 | 11 屏 native==js | `build_viewer.py` 11 屏全 PASS，`screens.js` 11 屏 |
| 真浏览器 | 密码显示 8 个点 | `play.html?type=pwd:12345678#01_login` 截图：密码框 8 个点、账号行空、API 1.7.0 |

**与计划的偏差（如实记账）**

1. `S13` 首版期望「注入 13 码点到 `max_chars:10` → 10 个点」，实测得 12 个点——**不是实现错，是设计漏了一条**：
   截断只发生在输入侧（`lumen_input`），而 `with_values` 可以注入任意长的值。于是把「显示层也按 `max_chars` 钳一次」
   补进 `field_text`（对合法输入无影响，对宿主注入是防御）。这条正好落在规格卡 §5 第 2 条的字面要求上。
2. `A05` 硬编码 `"version":"1.6.0"`，升版即红。改成用 `lumen_version()` 自证——**判据不许抄版本号**。
3. 闸门 13c 首版写「Column 上写 `secure: true` 应当被忽略」，结果整个 `lumen_input` 返回 rejected（未知字段被 `check` 拒绝）。
   这是 `check` 对，我的用例错：改成「相邻的非 secure 框一个点都没有」。
""")
    return s


rw("docs/规格卡-M2-E-密码掩码.md", patch_card)
print("done")
