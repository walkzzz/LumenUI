# 规格卡 · M1-B 单次调用与版本协商

日期：2026-12-25 ｜ 依赖：`docs\规格卡-M1-A-导出函数.md`

## 一、M1-A 留下的两个硬伤

1. **两次跨界**：宿主先用 `lumen_layout` 拿几何、再用 `lumen_check` 拿诊断，两次都重新解析同一段源码。
   更要紧的是**两次结果可能来自不同版本**（热更新、缓存、产物替换），宿主没有任何手段发现。
2. **没有版本号**：`api.d.ts` 有类型但无版本，代码改了、页面拿到旧产物，只会安静地画出错的几何。

M1-B 只做两件事：**合并成一次调用**、**加版本协商**。

## 二、接口

`cmd\api` 新增两个导出（`schema\api-contract.json` 是契约的机器可读副本）：

```
lumen_version()      -> "1.1.0"
lumen_render(source) -> {version, mounted, rejected, deferred, boxes:[...], diags:[...]}
```

`lumen_layout` / `lumen_check` / `lumen_corpus` 保留（老宿主不破），但页面与门禁已全部改走 `lumen_render`。

契约文件 `schema\api-contract.json` 同时登记导出名单与 `renderShape` 字段表，避免「文档说 A、产物给 B」。

## 三、版本协商怎么落地（不是写个常量就算）

| 环节 | 做法 |
|---|---|
| 产物 | `const API_VERSION = "1.1.0"`，`lumen_render` 回包与 `lumen_version()` 同源 |
| 契约 | `schema\api-contract.json` 的 `apiVersion` |
| 门禁 | `tools\check_api.mjs` 先比对两者，不一致直接 `FAIL` 并 `exit 2`，后续断言不再跑 |
| 页面 | 统计行显式打印 `API 1.1.0`，肉眼可核 |

**这不是"文档纪律"，有反向验证**：把契约改成 `9.9.9` 再跑门禁 →

```
FAIL 版本不一致：产物 1.1.0 vs 契约 9.9.9（拒绝使用，改写契约或重编产物）
RESULT FAIL errors=1     rc=2
```

（顺带记住一个 PowerShell 坑：`node ... | Select-Object -First 2` 会提前掐断上游进程，
`$LASTEXITCODE` 读到 0，看起来像"没失败"。要判退出码必须先 `| Out-String` 收完。）

## 四、判据与实测

| 编号 | 判据 | 阈值 | 实测 |
|---|---|---|---|
| B1 | 单次调用与分流调用等价 | `render.boxes == layout`、`render.diags == check`、计数三项全等 | PASS（7 盒 / 0 诊断） |
| B2 | 版本回包一致 | `render.version == lumen_version() == 契约` | PASS（1.1.0） |
| B3 | 版本不一致必须拒用 | 改契约后门禁 `rc=2` | PASS |
| B4 | 与 native 逐字段一致 | 8/8 屏、62 盒 | PASS |
| B5 | 坏源码一次说清 | `Frobnicate` → `boxes=0` 且带 `E1c` | PASS（A05 + 门禁） |
| B6 | 页面真用单次调用 | 统计行含 `API 1.1.0 · 布局来源 MoonBit(lumen_render 一次调用)` | PASS（8 屏 / 62 盒 / 越界 0 / 现算 20.7ms / 拒绝行 1） |

## 五、代价（说实话）

- `lumen_render` 内部仍解析两遍（`check_file` 一遍、`mount_nodes` 一遍），只为省掉**跨界**与**版本不一致窗口**。
  真省 CPU 要把 check 与 mount 合成一趟解析，属 M1-C；现在先保证语义正确，不假装优化。
- 一次调用的耗时可测：页面 8 屏合计 20.7 ms（含 JSON 解析与盒子生成），单屏约 2.6 ms。

## 六、复现

```powershell
cd probe\lumen-moon
moon build --target js --release
Copy-Item "_build\js\release\build\cmd\api\api.js" ..\..\assets\render\lumen_api.js -Force
cd ..\..
node tools\check_api.mjs        # 版本协商 + 单次调用等价 + 8/8 + 62/63 → RESULT OK
python tools\check_tests.py     # 47/47（含 cmd/api 5 个）
python tools\check_pages.py     # errors=0
```
