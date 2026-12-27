# Lumen MCP 面（宿主接入）

`server.mjs` 是 Lumen 对 agent 的唯一接线口：stdio 上的 JSON-RPC 2.0，**零依赖**（只用 node 内置模块），
不含任何解析逻辑——四个编译器全在 MoonBit 里（`rich.mbt` / `chart.mbt` / 布局与命中的 `layout.mbt`）。

## 接进来

在宿主的 MCP 配置里加一条（路径换成本机的绝对路径）：

```json
{
  "mcpServers": {
    "lumen": {
      "command": "node",
      "args": ["D:/forMoonbit365/LumenUI/agent/mcp/server.mjs"]
    }
  }
}
```

不需要环境变量、不需要装包。启动时它自己按相对位置找这三件东西：

| 依赖 | 路径 | 缺了会怎样 |
| :--- | :--- | :--- |
| 编译产物 | `probe/lumen-moon/_build/js/release/build/cmd/api/api.js` | `isError` + 「编译产物缺失」（先 `moon build --target js --release`，再 `python tools/sync_api.py --apply`） |
| 契约 | `schema/api-contract.json` | `isError` + 「契约读不到」 |
| 知识库索引 | `agent/kb/index.jsonl` | 只有 `lumen_lookup` 报 `isError`（先 `python tools/gen_agent.py --rebuild`） |

**版本是硬门**：启动/每次调用前比 `lumen_version()` 与 `contract.apiVersion`，不等就拒绝服务。
不许「降级兼容」——两面同一份是这个项目最基本的纪律，兼容层会让判据失去意义。

## 五个工具

| 工具 | 入参 | 返回 | 拒绝时 |
| :--- | :--- | :--- | :--- |
| `lumen_compile` | `source`（页面 DSL） | `{apiVersion, boxes, diags}` | 语法错 → `diags` 里 `E0/E1a..E1d/E2/E3` |
| `lumen_compile_markdown` | `source`（Markdown 方言） | 同上，`kind` 全 `Rich` | 整份拒 → `boxes` 空 + `E5` |
| `lumen_compile_mermaid` | `source`（只 `graph TD`） | 同上，`kind` 全 `Rich` | 整份拒 → `boxes` 空 + `E5` |
| `lumen_compile_chart` | `spec`（`chart { ... }` 块文本，或同形对象） | 同上，`kind` 为 `Chart` | 整份拒 → `boxes` 空 + `E4` |
| `lumen_lookup` | `query`，`k`（1–20，默认 5） | `{hits:[{id,title,path,kind,score,text}]}` | 索引缺失 → `isError` |

图表 spec 是**块文本**不是 JSON，例：

```
chart {
  kind: Bar,
  title: "月活",
  x: "1月,2月,3月",
  y: "12,31,28",
}
```

## 两条口径（宿主侧最重要）

1. **数据面失败 ≠ 协议面失败**。源文本非法时，工具**正常返回**（`diags` 里有码、`boxes` 为空），
   **不设** `isError`；只有「产物缺失 / 版本不符 / 索引缺失」才 `isError`。
   宿主对 `isError` 的标准反应是「工具挂了，重试或换路」，而「mermaid 首行不是 `graph TD`」是可以改的输入——
   把它报成工具故障，agent 会一遍遍重试同一份错输入。
2. **盒表是唯一真相**。判「画得对不对」看 `boxes` 的读数（数量、`role`、`x/y/w/h`、`size/wt`），
   不要凭描述猜像素。`lumen_lookup` 能查回每条规则的依据（`agent/rules/lumen.rules.json` 每条都带 `source`）。

## 自检

```bash
python tools/check_agent.py     # A1–A10，真起子进程走 stdio
python tools/gen_agent.py --check   # rules / kb 是否与源同源
```

`check_agent.py` 是门禁第 11 道（`tools/gate.py`），变异脚本 `.csiv/mut_mao.py` 六例证明它会红。
其中一例是**合法变化**（放宽 `k` 上限 20→25 必须全绿）：判据不咬与语义无关的常数。
