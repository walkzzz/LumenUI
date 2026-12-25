# 规格卡 M0-A：schema 单一来源 + 生成器 + 20 组件

> 档位：**M（标准特性，可回滚）**
> 状态：进行中 · 2026-12-25
> 上游：`Lumen-MoonBit 立项书 v1.0` §十（下一步 7 天 第 1–2 项）、`docs/准出判据.md` P1/E1/E2/E4

## 一、Why（为什么现在做）

现在 10 个组件的字段表**手写在 `schema.mbt` 里**，与 Rust 侧的 `schema.rs` 手写重复。两份手写表必然漂移，而「双端一致性」是立项书里的硬门禁。M0 的第一件事不是画界面，而是把字段契约变成**一份机器可读的事实源 + 两个生成物**。

## 二、What（本次变更）

| 项 | 变更前 | 变更后 |
| :--- | :--- | :--- |
| 字段契约 | `schema.mbt` 手写 10 组件 | `schema/lumen-schema.json` 单一来源，**20 组件** |
| 生成 | 无 | `tools/gen_schema.py` → `schema_gen.mbt` + `schema/manifest.json` |
| 运行时 | `is_component` / `fields_of` 手写 match | 委托给生成物 `gen_*` |
| 枚举限定形式 | `Fit::Cover` 被误判 | 剥离 `::` 前缀后按成员判定 |

### 非目标（本次不做）

- ❌ 不写渲染桥、不碰 Canvas（M0-B 单独立项）
- ❌ 不做 42 组件全量（只到 20）
- ❌ 不改协议语义（N1/N2/小写展开基不变）
- ❌ 不做 Rust 侧生成（等双端一致性门禁建立后再接）

## 三、ADR-001：schema 用 JSON 而不是 YAML

- **背景**：立项书写的是 `.lumen.yaml`。但本机 Python 3.13 未验证 PyYAML 可用，引入 PyYAML 会让「生成器能否跑」依赖外部包。
- **决定**：v0.1 用 `schema/lumen-schema.json`（标准库 `json` 零依赖解析）。YAML 只作为**人读视图**后补，不作为事实源。
- **代价**：JSON 不能写注释。用 manifest 里的 `version` 与字段顺序约束替代。
- **复发条件**：若后续确需注释/多行字符串，再评估 YAML，并把 ADR 改判。

## 四、验收判据（从准出判据引用，不另立标准）

| 判据 | 阈值 |
| :--- | :--- |
| P1 首过率 | ≥ 95%（63 行 ≤ 3 失败） |
| P3 延迟 p95 | native ≤ 100 µs |
| P4 坏行隔离 | mounted ≥ 9 / 12，级联 0 |
| E1 单元测试 | `moon test` 全绿，用例 ≥ 20 |
| E2 单一来源 | 运行时组件数 == 20 == manifest |
| E4 幂等 | 连跑两次生成器产物字节相同 |

## 五、Test List（先红后绿，一次只让一个红）

| ID | 断言 | 钉住的判据/错误码 |
| :--- | :--- | :--- |
| T01 | `gen_components().length() == 20` | E2 |
| T02 | 20 个组件每个都含 `id` 且类型为 `KStr` | E2 |
| T03 | 容器集合 ⊆ 组件集合 | E2 |
| T04 | `fields_of("NotAComponent") == None` | E1c |
| T05 | 裸枚举 `fit: Cover` 通过 | N1 |
| T06 | `Text` 上写 `padding` 被拒 | E1a |
| T07 | 展开基大写 `..DEFAULT_X` 被拒 | E0 |
| T08 | `size: 999` 越界被拒 | E1b |
| T09 | 63 行语料失败行 ≤ 3 | P1 |
| T10 | 隔离语料 `mounted ≥ 9` | P4 |
| T11 | 限定枚举 `fit: Fit::Cover` 通过 | N1 归一化 |
| T12 | 20 组件字段总数 ≥ 220 | E2 |

## 六、风险与回滚

- 风险：生成器写错导致 20 组件表整体错误 → 由 T01/T02/T12 与 P1 兜住。
- 回滚：`schema_gen.mbt` 是纯生成物，删掉即回到手写版（git 可回退 `schema.mbt`）。
- 幂等：生成器不写时间戳，`manifest.json` 只含版本、计数与内容 sha256。
