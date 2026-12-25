# Lumen UI 开发文档 v1.6（可行性修订版）

> **文档定位**：项目立项评审与开发执行全流程规范
> **修订日期**：2026-12-25
> **修订依据**：《Lumen UI 可行性与必要性评估 v1.0》（同目录）—— 本版所有技术判定的证据均可在该报告 §10 与本文件附录 B 复现
> **修订性质**：**v1.5 是「架构意图书」，v1.6 是可实现规格。**本版删除了 3 条经实测不成立的技术假设，收窄了项目定位，重估了工期，并补齐了可验收判据。
> **核心定位（已修订）**：面向强类型语言的**声明式 Agent UI 协议 + 参考实现 SDK**，以「语言原生字面量子集」为协议载体 —— **不做通用跨端协议标准，专注「Rust / MoonBit 原生应用内嵌 Agent UI」这一垂直缝隙**

------

## 第零章 修订说明（v1.5 → v1.6 的硬修订）

### 0.1 三条被证伪的假设（必须知道，否则会照着写错代码）

| 编号 | v1.5 原文 | 实测结果 | 本版处理 |
| :--- | :--- | :--- | :--- |
| R1 | 4.1「`Component` 约定 ID 与父级 ID **字段**，强制实现」 | `trait HasIdent { id : String }` → `Error [4074]` + `[3002] Parse error, unexpected token ':'`。**MoonBit 与 Rust 的 trait 都不能声明字段** | 改为「schema + 代码生成保证字段，trait 只约束行为」，见第四章 |
| R2 | 8.3/8.4「来一行挂载一行，全程无需等待闭合符号」 | 走编译器时缺一个 `}` 即整文件失败（`Unexpected line break here, missing ',' or '}'`），**前面合法的行一并失效** | 解析改走进程内 parser 库 + 自建校验器，见第八章、第十一章 |
| R3 | 3.2 规则 3「同 ID 重复实例化 = 增量更新，幂等执行」 | 同名 `let c1` 定义两次 → `Error [4051]` | 拆成「结构流 / 更新流 / 数据流」三条通道，见 3.3 |

### 0.2 一条被误述的承诺（跨语言「完全对齐」）

**R4｜v1.5 第二章原则 10「语义完全对齐 MoonBit 与 Rust 范式，两套实现一一对应」** —— 文本形态**不可能一致**，实测差异：

| 差异点 | MoonBit | Rust |
| :--- | :--- | :--- |
| 顶层载体 | `let c1 : Column = …` **合法**（exit 0） | `let` 在文件顶层 **不合法**：`error: expected item, found keyword 'let'` |
| 可用的顶层载体 | `let`（可变/非 const 均可） | `const` / `static` / 函数体 |
| 默认值展开位置 | `Column::{ ..base, id: "x" }` ✔；`{ …, ..base }` ✘（`Parse error, unexpected token ..`） | `Column { id: "x", ..BASE }` ✔；`{ ..BASE, id: "x" }` ✘（`cannot use a comma after the base struct`） |
| 字符串字段类型 | `String` | const 上下文需 `&'static str`（`String` 无法由字面量 const 构造） |

**本版处理**：协议定义**唯一权威形态 = IR**；MoonBit / Rust 各自是同一 IR 的「合法文本投影」，由 codegen 保证互转等价。原则 10 改为「**语义对齐、形态按语言合法语法**」。

### 0.3 一条被松绑的限制（全字段必填）

**R5｜v1.5 隐含「每个实例必须写全所有字段」** —— 实测 `{ id: "c4" }` → `Error [4044]`。这会把每屏 token 推高一个量级，与「降低生成门槛」的核心目标相反。

**本版处理**：因为解析层**不整文件编译**，字段完整性由 **schema 校验层**负责，可以自由省略字段并由 schema 默认值补齐。编译器「字段必填」只在「编译期模式」生效（见 11.1 双模式）。

### 0.4 修订总览

| 章节 | 处理 |
| :--- | :--- |
| 第一章 | 收窄定位、明确非目标、补成功判据 |
| 第二章 | 原则 2/3/10 重写，新增「双模式」「错误隔离」原则 |
| 第三章 | 五实体保留；新增三条流与错误模型 E0–E4 |
| 第四章 | **全文重写**：trait → schema + codegen + 行为 trait |
| 第五章 | 保留 4 容器字段表；新增字段定义规范与 MVP 20 组件字段表提案；42 组件状态清单入附录 A |
| 第六章 | 补 25 项动画的可判定参数（时长/缓动/可打断/降级） |
| 第七章 | 折叠屏/安全区标注「后端能力依赖」，非移动后端记为 N/A |
| 第八章 | **重写**：逐行独立解析、坏行隔离、锚点栈降级为生成侧建议、补可测指标 |
| 第九章 | **重写**：复合组件改为「数据模板」，运行期展开，不参与类型校验 |
| 第十章 | 补 AST 白名单判定表、合法绑定语法、配额与错误码 |
| 第十一章 | **重写**：双模式、IR、校验器分层、后端优先级（Rust 优先） |
| 第十二章 | **重估**：阶段 0 Go/No-Go + 按「后端数 × 模块数」估算 |

------

## 第一章 项目总览

### 1.1 解决的核心问题（已收窄）

**只解决一个问题**：已经在用强类型语言写**原生应用**（Rust：egui / ratatui / Tauri / 嵌入式；MoonBit：MoUI / WASM 宿主）的开发者，想让 Agent 动态生成界面，但：

1. 引入 JSON 协议 + JS 运行时，等于在自己的技术栈里开一个洞
2. 跨进程传 JSON、再反序列化成强类型，多一层转换与一类失败模式
3. 现有前端渲染器方案（A2UI 等）覆盖的是 Web / 移动框架，**不覆盖原生即时模式 GUI 与终端**

**不做的事（非目标，写死避免范围蔓延）**：

- ❌ 不做「通用 Agent UI 协议标准」，不与 A2UI 争夺生态位
- ❌ 不做 Web / Flutter / SwiftUI 渲染后端
- ❌ 不做可视化搭建器、组件市场（远期，不进路线图）
- ❌ 不承诺「LLM 生成准确率优于 JSON」—— 这是**待验证假设**，不是卖点（见 12.1 阶段 0）

### 1.2 载体形态（唯一权威定义）

协议文本 = **受限的结构体字面量表达式子集**，权威形态记为：

```
组件类型 { 字段: 值, 字段: 值, ..默认值 }
```

- `组件类型` 必须是 schema 中注册的类型名（**类型前缀字面量**，MoonBit `Column::{ … }` 与 Rust `Column { … }` 均实测合法）
- 字段值只能是：字符串、数字、布尔、枚举构造、嵌套结构体字面量、其他组件的默认常量引用
- `..默认值` 可省略；省略时由 schema 补默认值

各语言投影（由 codegen 生成，不由人写）：

```moonbit
// MoonBit 投影：顶层 let + 类型注解 + 前置展开
let c_card : Column = Column::{ ..def_column, id: "c_card", spacing: 12 }
```

```rust
// Rust 投影（运行期模式）：表达式，无需 let/const 包装，由 syn 解析
Column { id: "c_card", spacing: 12, ..DEFAULT_COLUMN }
```

> **注意**：上面两行**不是**同一段文本，是同一 IR 的两种合法投影。任何「同一份文本喂给两个编译器都能过」的设计承诺一律不成立（见 R4）。

**形态归一化规则（v1.6.1 增补，阶段 0 实测直接产出，实测见附录 E）**

模型不负责记忆形态差异，**适配层负责消除**：

| 规则 | 规定 | 若不做会怎样（实测） |
| :--- | :--- | :--- |
| N1 裸枚举合法 | 字段值允许写 `Center` / `Primary` / `Vertical`，由 schema 按字段类型**唯一解析**；不要求写 `Alignment::Center` | 63 行样例中 **32 行**因裸枚举被拒 |
| N2 展开位置归一 | `..BASE` 允许出现在行内任意位置，适配层按目标语言归位（Rust 末尾 / MoonBit 开头） | 展开写在中间 → 根组件报错 → 下游 **11 行**「父级不存在」级联 |
| N3 字段表随提示词下发 | 提示词必须携带「组件 → 字段名/类型/默认值」的结构化表，不得只给自然语言描述 | 出现 `Text.padding` 这类真实字段错误（无法靠归一化救） |
| N4 错误不阻断 | E0/E1 丢单行、E2 进延迟队列、E3 截断，任何情况不中断整屏 | 一行坏则整屏空 |
| N5 归一化不进提示词 | 凡能用代码消除的形态差异，都不作为模型的记忆负担 | 把工程问题转嫁成生成质量问题 |

### 1.3 成功判据（可验收，替代 v1.5 的形容词式优势）

| 判据 | 指标 | 验收方式 |
| :--- | :--- | :--- |
| 生成可用性 | 首过通过率 ≥ 85%（MoonBit）或 ≥ 90%（Rust），且输出 token ≤ 等价 A2UI JSON 的 1.3 倍 | 阶段 0 实验 1，50 屏 × 双协议 |
| 流式实时性 | 单行解析+校验 P95 ≤ 16 ms；坏行隔离率 100% | 阶段 1 基准测试 |
| 渲染正确性 | 9 点定位 / Z 序 / 增量挂载三项与规格逐条对齐，零 hack | 阶段 2 验收用例 |
| 安全闭锁 | 白名单外语法 100% 拦截，且不执行任何用户可控代码 | 阶段 2 攻击用例集（≥ 40 条） |
| 工程可用 | 从零到「渲染出第一屏」≤ 30 行示例代码 | 阶段 2 文档验收 |

### 1.4 适用场景

- Rust 原生桌面 / 终端 / 嵌入式应用内嵌 Agent 生成界面
- MoonBit / WASM 宿主内的轻量 UI 渲染
- 流式对话中的增量 UI 输出
- 需要在**无 JS 运行时**环境下渲染 Agent UI 的场合

------

## 第二章 核心设计原则（修订版）

1. **扁平优先**：组件永不嵌套，父子关系仅通过 `parent_id` 关联。（同时使 Rust const 可行——扁平结构不需要 `Vec` 字段）
2. **Schema 即类型**（原「类型即校验」修订）：字段契约由 schema 单一来源生成，不依赖 trait 承载字段（trait 无法承载，见 R1）。校验发生在**语义层**，不假设编译器能校验半截输入。
3. **流式原生**（修订）：以**行**为最小不可分单元；一行内语法不完整则该行整体丢弃并上报，**已挂载内容不受影响**。不承诺「半行可用」。
4. **层叠布局**：所有布局通过三类层叠容器实现，规则确定，无弹性伸缩歧义。
5. **首帧优先**：先占位后内容、先框架后装饰。
6. **安全闭锁**：原子组件在客户端原生实现；Agent 仅可实例化与组合；文本永远不进入「执行」路径，只进入「解析 → 校验 → 渲染」路径。
7. **开箱即用**：主流组件、动画、默认动效内置。
8. **能力可扩展**：通用能力通过行为 trait 叠加，不改核心结构。
9. **Z 序线性**：层叠顺序 = 定义顺序，先定义在下层。
10. **语义对齐、形态各异**（替代原「跨语言完全对齐」）：IR 唯一，文本按各语言合法语法投影；任何形态差异必须由 codegen 消除，不得要求模型记忆两套写法。
11. **双模式可降级**（新增）：运行期解析为主路径，编译期常量校验为可选强化路径；两者不可互相替代（见 11.1）。
12. **错误隔离**（新增）：任何单行错误不得导致整屏失败；错误必须可上报、可自修（见 3.4）。

------

## 第三章 核心语义模型

### 3.1 五大核心实体（保留）

| 实体 | 定义 | 形态 |
| :--- | :--- | :--- |
| **Surface（画布）** | 独立渲染区域，绑定组件目录，生命周期独立 | 顶层结构体实例 |
| **Catalog（目录）** | 安全白名单契约：可用组件、属性、事件范围 | schema 编译产物 |
| **Component（组件）** | UI 最小单元，ID 全局唯一，`parent_id` 关联父子 | 扁平结构体实例 |
| **DataModel（数据模型）** | 独立于 UI 结构的状态，按路径绑定 | 路径 → 值映射 |
| **Action（交互事件）** | 用户交互回传给 Agent 的事件 | 事件结构体实例 |

### 3.2 结构不变式（保留 + 明确）

1. **全扁平邻接**：所有组件为顶层实例，父子仅靠 `parent_id: Option<String>`
2. **ID 唯一**：同一画布内唯一；重复 ID 的语义见 3.3（**不再等同于「重发即更新」**）
3. **作用域隔离**：组件、数据、模板默认归属当前画布
4. **顺序一致**：定义顺序 = 渲染挂载顺序 = Z 序
5. **父先于子**：子组件必须在父组件之后出现；违反则进入「延迟挂载队列」（见 3.4 E2）

### 3.3 三条流（替代「同 ID 重发即更新」）

实测 `let c1` 重复定义直接编译错误（R3），因此**同 ID 重发不能作为更新机制**。协议固定三条独立通道：

| 流 | 作用 | 语法形态 | 幂等性 |
| :--- | :--- | :--- | :--- |
| **结构流 S** | 新增组件、声明画布 | `Column::{ … }` 一条一行，append-only | 同 ID 重复出现 → **视为错误 E1b**，丢弃后到者并上报 |
| **更新流 P** | 修改已有组件的属性 | `Patch::{ target: "c_card", field: "spacing", value: 16 }` | 同 (target, field) 重复 → 覆盖，最后一次生效（天然幂等） |
| **数据流 D** | 更新数据模型，触发绑定组件刷新 | `DataSet::{ path: "$user.name", value: "张伟" }` | 同 path 重复 → 覆盖 |

删除：`Remove::{ target: "c_card" }` —— 播放离场动画后再销毁实例（6.2 规则 3）。

> 三条流的设计收益：结构流永远 append-only，不需要「同 ID 重建」这种语法层无法表达的语义；更新是字段级 patch，代价最小，且天然幂等。

### 3.4 错误模型（v1.5 缺失，本版新增）

**分级与处理动作固定如下，实现不得自行发挥：**

| 码 | 类别 | 触发 | 处理 | 是否回传 Agent |
| :--- | :--- | :--- | :--- | :--- |
| `E0` | 语法 | 单行解析失败（缺 `}`、非法 token） | 丢弃该行，其余行照常 | 是（带原文 + 位置） |
| `E1a` | 语义-类型 | 字段名不存在 / 值类型不符 / 枚举越界 | 丢弃该行 | 是（带字段名与期望类型） |
| `E1b` | 语义-重复 | 结构流中 ID 重复 | 丢弃后到者 | 是 |
| `E1c` | 语义-绑定 | 数据路径语法非法 | 丢弃该字段绑定，组件保留但不刷新 | 是 |
| `E2` | 结构 | `parent_id` 指向不存在的组件 | 进入延迟挂载队列，最多等 2 行；仍无父则挂到画布根并上报 | 是（仅上报，不阻塞） |
| `E3` | 配额 | 组件数 / 层级 / 模板数 / 单行长度超限 | 截断超出部分，画布标记 `truncated` | 是 |
| `E4` | 画布 | 画布不存在 / 已销毁 | 丢弃整条流，画布标记 `failed` | 是 |

**硬规则**：`E0`–`E3` 一律**不得阻断整屏渲染**；一屏内 `E0+E1` 占比超过 30% 时，上报 `degraded` 状态，由 Agent 决定是否整屏重发。

------

## 第四章 契约层（Trait 体系重写）

### 4.1 为什么必须重写

v1.5 把「字段契约」放在 trait 里，但 **MoonBit 与 Rust 的 trait 都只能声明方法**（实测 R1：`Parse error, unexpected token ':'`，期望 `(`）。这不是写法问题，是语言模型问题，无法绕过。

### 4.2 新的三层契约

| 层 | 载体 | 职责 | 谁保证 |
| :--- | :--- | :--- | :--- |
| **字段契约** | `schema/*.lumen` 单一来源（组件名、字段名、类型、默认值、取值范围、适用断点） | 组件的**数据形状** | **codegen**（生成两语言的 struct + 默认常量 + 校验表 + 文档） |
| **行为契约** | trait / trait（Rust/MoonBit） | 组件的**能力**（能否交互、能否滚动、能否绑定数据） | 手写，**只声明方法** |
| **校验契约** | 生成的 `validator` 表 | 字段级合法性判定 | codegen + 手写规则 |

**字段契约与行为契约彻底分离**，是本次修订最关键的结构变化。

### 4.3 行为 trait（只声明方法，语法上确定可实现）

```rust
// Rust 侧
pub trait Component { fn ident(&self) -> &str; fn parent(&self) -> Option<&str>; }
pub trait Interactive { fn on(&self, event: EventKind) -> Option<&'static str>; }
pub trait DataBindable { fn binds(&self) -> Vec<(&'static str, &'static str)>; }
pub trait Stackable { fn anchor(&self) -> Alignment; fn offset(&self) -> (i32, i32); }
pub trait Animatable { fn enter(&self) -> Option<Animation>; fn exit(&self) -> Option<Animation>; }
pub trait Responsive { fn at(&self, bp: Breakpoint) -> Option<&'static str>; }
pub trait Stylable { fn style(&self) -> &CommonStyle; }
pub trait Scrollable { fn axis(&self) -> ScrollDirection; }
```

```moonbit
// MoonBit 侧（结构相同）
pub trait Component {
  ident(Self) -> String
  parent(Self) -> String?
}
```

### 4.4 Schema 形态（新增，示例）

```toml
# schema/components/column.lumen
[component]
name = "Column"
summary = "垂直层叠容器，子组件按定义顺序从上到下"
traits = ["Component", "Stackable", "Animatable", "Responsive", "Stylable", "Scrollable"]
stage = 1

[[field]]
name = "spacing"; type = "Int"; default = 0; range = [0, 512]
[[field]]
name = "align";   type = "Alignment"; default = "TopLeft"
[[field]]
name = "padding"; type = "Int"; default = 0; range = [0, 512]
[[field]]
name = "width";   type = "Length"; default = "Auto"
[[field]]
name = "height";  type = "Length"; default = "Auto"
[[field]]
name = "style";   type = "CommonStyle"; default = "COMMON_STYLE_DEFAULT"
```

codegen 产出（每个组件 5 份产物，全部自动生成，禁止手改）：

1. Rust `struct` + `impl` 各行为 trait + `pub const DEFAULT_<NAME>: Name`
2. MoonBit `pub struct` + `impl` + `let def_<name>: Name`
3. 校验表（字段名 → 类型/范围）
4. Agent 提示词片段（组件名 + 字段 + 示例行，供注入 system prompt）
5. 文档表格（本文件第五章那张表，自动回填，避免文档与代码漂移）

### 4.5 基础枚举与通用类型（补全 v1.5 未定义部分）

| 类型 | 定义 | 约束 |
| :--- | :--- | :--- |
| `Alignment` | `TopLeft \| TopCenter \| TopRight \| CenterLeft \| Center \| CenterRight \| BottomLeft \| BottomCenter \| BottomRight` | 9 值固定 |
| `Length` | `Px(Int) \| Pct(Int) \| Auto \| Vw(Int) \| Vh(Int)` | `Pct` 取值 0–100；`Px` 0–20000 |
| `Color` | `Rgb(Int,Int,Int) \| Rgba(Int,Int,Int,Int) \| Named(String)` | `Named` 限 16 个预置名 |
| `CommonStyle` | `radius:Int, bg:Color?, border:Color?, border_width:Int, opacity:Float, shadow:Shadow?, blur:Float` | `opacity` 0–1；`blur` 0–64 |
| `Animation` | 见 6.1 的 25 项 + `duration_ms:Int, delay_ms:Int, easing:Easing` | `duration_ms` 0–2000 |
| `Breakpoint` | `Sm \| Md \| Lg \| Xl \| Folded \| Unfolded \| Landscape \| Portrait` | 优先级见 7.1 |

> **注意**：`CommonStyle` 只允许**扁平标量字段**，不得引入 `Vec` / 动态集合 —— 否则 Rust 侧无法以 `const` 形态表达（R4）。

------

## 第五章 内置组件库

### 5.1 字段定义规范（新增，作用于全部 42 个组件）

每个组件必须满足：

1. 除 `id` / `parent_id` 外，**所有字段必须有默认值**（否则调用方被迫写全，见 R5）
2. 字段类型只能取自 4.5 的封闭集合，或本组件内联的 `CommonStyle` 子结构
3. 取值范围必须可判定（数值区间 / 枚举集合 / 字符串长度），不得写「合理范围」这类描述
4. 每个组件必须有一个 `DEFAULT_<NAME>` 常量，供 `..默认值` 展开使用
5. 组件之间不得共享可变状态，默认常量必须是 `const` / `let` 不可变

### 5.2 通用属性（所有组件共享，不在各表重复）

| 字段 | 类型 | 默认 | 说明 |
| :--- | :--- | :--- | :--- |
| `id` | `String` | 必填 | 画布内唯一，建议 `[a-z][a-z0-9_]{1,31}` |
| `parent_id` | `String?` | `None` | 父组件 ID；`None` 表示挂在画布根 |
| `alignment` | `Alignment` | `TopLeft` | 在父容器内的 9 点锚定 |
| `offset_x` / `offset_y` | `Int` | `0` | 精细偏移，[-4096, 4096] |
| `width` / `height` | `Length` | `Auto` | 尺寸 |
| `style` | `CommonStyle` | `COMMON_STYLE_DEFAULT` | 通用样式 |
| `enter` / `exit` | `Animation?` | `None` | 入场/离场动画（容器类默认见 6.3） |
| `visible` | `Bool` | `true` | 显隐 |

### 5.3 布局容器类（字段表完整，可用于实现）

**Column（垂直层叠）**：`spacing:Int=0`、`align:Alignment=TopLeft`、`padding:Int=0`
**Row（水平层叠）**：`spacing:Int=0`、`align:Alignment=TopLeft`、`padding:Int=0`
**Stack（Z 轴层叠）**：`padding:Int=0`（子组件靠自身 `alignment` 定位）
**ScrollView（滚动容器）**：`direction:ScrollDirection=Vertical`、`scrollbar:ScrollbarStyle=Auto`、`bounce:Bool=true`、`parallax:Float=0`（0–1）

### 5.4 MVP 20 组件字段表（v1.6 提案，待评审）

> 这是阶段 2 的交付范围。**其余 22 个组件在附录 A 标注为「待 CR」，不得进入开发**。所有字段均按 5.1 规范带默认值。

| 组件 | 阶段 | 专属字段（类型=默认） |
| :--- | :--- | :--- |
| `Text` | 2 | `text:String=""`、`size:Int=14`(8–128)、`weight:Int=400`(100–900)、`color:Color=Named("on_surface")`、`max_lines:Int=0`(0=不限) |
| `Image` | 2 | `src:String=""`、`fit:ImageFit=Cover`、`radius:Int=0`、`placeholder:SkeletonStyle?=None` |
| `Avatar` | 2 | `src:String=""`、`name:String=""`、`size:Int=40`(16–256)、`shape:AvatarShape=Circle` |
| `Divider` | 2 | `thickness:Int=1`、`color:Color=Named("outline")`、`inset:Int=0` |
| `Button` | 2 | `label:String=""`、`variant:ButtonVariant=Primary`、`enabled:Bool=true`、`loading:Bool=false`、`on_tap:String?=None` |
| `Input` | 3 | `value:String=""`、`placeholder:String=""`、`kind:InputKind=Text`、`enabled:Bool=true`、`on_change:String?=None` |
| `Switch` | 3 | `checked:Bool=false`、`enabled:Bool=true`、`on_change:String?=None` |
| `Checkbox` | 3 | `checked:Bool=false`、`label:String=""`、`on_change:String?=None` |
| `Slider` | 3 | `value:Float=0`、`min:Float=0`、`max:Float=1`、`step:Float=0.01`、`on_change:String?=None` |
| `ListTile` | 2 | `title:String=""`、`subtitle:String=""`、`leading:AvatarSpec?=None`、`trailing:String=""`、`on_tap:String?=None` |
| `ProgressBar` | 2 | `value:Float=0`(0–1)、`indeterminate:Bool=false`、`color:Color=Named("primary")` |
| `Tag` | 2 | `label:String=""`、`tone:Tone=Neutral`、`closable:Bool=false` |
| `Badge` | 2 | `count:Int=0`、`dot:Bool=false`、`max:Int=99` |
| `Dialog` | 2 | `title:String=""`、`closable:Bool=true`、`mask:Bool=true`、`on_close:String?=None` |
| `Toast` | 2 | `text:String=""`、`duration_ms:Int=2000`(500–10000)、`tone:Tone=Neutral` |
| `Skeleton` | 2 | `shape:SkeletonStyle=Rect`、`lines:Int=0`、`animated:Bool=true` |
| `Empty` | 2 | `title:String=""`、`description:String=""`、`action_label:String=""`、`on_action:String?=None` |
| `ErrorBlock` | 2 | `title:String=""`、`description:String=""`、`retry_label:String="重试"`、`on_retry:String?=None` |
| `GlassCard` | 3 | `blur:Float=16`(0–64)、`opacity:Float=0.6`(0–1)、`border_glow:Bool=true` |
| `GlowCard` | 3 | `glow:Color=Named("primary")`、`speed:Float=1`(0.1–5)、`border_width:Int=1` |

**阶段 2 交付 = 上表中标「2」的 16 个 + 5.3 的 4 个容器 = 20 个。** 阶段 3 补 5 个交互件 + 2 个特效件。

### 5.5 其余 22 个组件的处理

`Drawer`、`Snackbar`、`Popover`、`Tabs`、`NavigationBar`、`SideBar`、`Breadcrumb`、`TextArea`、`Radio`、`Select`、`DatePicker`、`SearchBar`、`ProgressRing`、`Rating`、`StreamScreen`、`GradientBox`、`NeonBox`、`LoadingIndicator` —— 共 18 个，加 4.5 未覆盖的 4 个样式枚举细分项。

**处理方式**：全部标注「待 CR」，字段表必须在对应阶段开工前补齐并通过评审，**禁止「边写边定」**（这是 v1.5 工期失控的根因之一）。

------

## 第六章 内置动画体系

### 6.1 动画清单（25 项，补可判定参数）

| 类别 | 动画 | 默认时长 | 默认缓动 | 可打断 |
| :--- | :--- | :--- | :--- | :--- |
| 入场 | `FadeIn` / `SlideUp` / `SlideDown` / `SlideLeft` / `SlideRight` / `ZoomIn` / `BounceIn` / `BlurIn` / `FlipX` / `FlipY` / `SlideUpFade`★ | 240 ms | `EaseOutCubic` | 是 |
| 离场 | `FadeOut` / `SlideDown` / `SlideRight` / `ZoomOut` / `BlurOut` | 180 ms | `EaseInCubic` | 是 |
| 循环 | `Shimmer` / `Pulse` / `GlowPulse` / `Jelly` / `Typewriter` / `GradientFlow` / `ParticleFloat` | 1200 ms/周期 | `Linear` | 是（随组件销毁） |
| 滚动 | `ScrollFadeIn` / `ScrollSlideUp`★ / `ScrollZoomIn` | 300 ms | `EaseOutQuad` | 否 |

★ = 推荐默认值。缓动曲线固定 8 种：`Linear` / `EaseInQuad` / `EaseOutQuad` / `EaseInOutQuad` / `EaseInCubic` / `EaseOutCubic` / `EaseInOutCubic` / `Spring`（参数固定，不接受自定义贝塞尔）。

### 6.2 动画规则（可判定化）

1. **级联**：同级子组件按定义顺序自动递增 **50 ms** 延迟；首个延迟为 0。
2. **手动优先**：显式设置 `delay_ms` 时以手动值为准，且**关闭该组件后续兄弟的自动级联**（避免叠加出意外长序列）。
3. **离场先播后销**：`Remove` 触发 → 播离场 → 时长到期后销毁；期间组件不可交互。
4. **默认动效绑定**：`Dialog`（ZoomIn 220ms）、`Drawer`（方向滑入 260ms）、`Toast`（SlideUpFade 200ms）、`Snackbar`（底部滑入 200ms）。
5. **降级**：后端不支持某动画时，必须**立即呈现终态**（不做半程），并记录 `animation_degraded` 事件。
6. **性能**：单帧动画实例数上限 **64**，超出按定义顺序截断并上报 `E3`。

------

## 第七章 响应式与多端适配

### 7.1 断点（保留，补匹配规则）

| 断点 | 范围 | 优先级 |
| :--- | :--- | :--- |
| `Folded` / `Unfolded` | 折叠屏状态 | 1（最高） |
| `Landscape` / `Portrait` | 屏幕方向 | 2 |
| `Sm` | < 640 px | 3 |
| `Md` | 640–1024 px | 4 |
| `Lg` | 1024–1440 px | 5 |
| `Xl` | > 1440 px | 6 |

匹配规则：从优先级 1 开始逐级匹配，**不回溯**；某断点未声明对应属性则用默认值，**不向低优先级继承**（避免歧义）。

### 7.2 断点声明形态（改为合法语法）

v1.5 的 `width_sm` 后缀在字面量里会退化成普通字段名，且每属性 × 8 断点会让字段数爆炸。改为**单一 `bp` 映射字段**：

```rust
Column { id: "c", spacing: 8, bp: BreakpointMap { sm: "Column::{ ..def_column, spacing: 4 }", lg: "…" } }
```

- 实际实现：`bp` 内部为 `Breakpoint → 字段覆盖串`，由校验器解析为 IR 覆盖层
- **限制**：`bp` 内只允许覆盖**同组件的标量字段**，不允许新增子组件（否则流式与增量都会失控）

### 7.3 后端能力依赖（新增，避免写不可验收规格）

| 能力 | 需要后端支持 | 无支持时的处理 |
| :--- | :--- | :--- |
| 折叠屏铰链避让 | 移动端窗口 API | **N/A**，标记 `unsupported`，不实现不测试 |
| 安全区避让 | 移动端 insets API | **N/A**，桌面/终端降级为 0 |
| 横竖屏切换 | 窗口尺寸/方向事件 | 桌面：按窗口宽高比推导 |
| 逻辑像素 | DPI 缩放 | 桌面：读系统缩放；终端：字符格 |

> **规则**：任何规格项若当前后端不支持，必须在验收表里写 `N/A` 而不是「未通过」。这是 v1.5 附录「15 项全 ✅」的教训。

------

## 第八章 流式渲染与首帧性能

### 8.1 解析路径（重写，这是 v1.5 最大的技术错误修复）

| 路径 | 是否可用 | 原因 |
| :--- | :--- | :--- |
| 调 `moonc` / `rustc` 编译半截输入 | ❌ **禁止** | 实测缺 `}` 整文件失败；`moon check` 单次 155–237 ms，逐行不可行 |
| 进程内 parser 库（MoonBit `moonbitlang/parser`、Rust `syn`） | ✅ **唯一路径** | 实测：截断输入仍产出 2 个合法节点 + 1 条报告；乱码行不毁前后行 |
| 自建词法/语法解析器 | ⚠️ 备选 | 仅当 parser 库出现破坏性变更时启用（见 4.2 依赖风险） |

**分层职责（写死）**：

```
文本行 → [语法层] parser 库 → AST（第三方类型）
       → [适配层] AST → 自有 IR（不对外暴露第三方 AST）
       → [语义层] schema 校验（类型/范围/白名单/配额）
       → [结构层] 挂载（parent_id 解析、延迟挂载队列、Z 序）
       → [渲染层] 后端
```

### 8.2 逐行处理与坏行隔离（可测）

1. 输入按 **换行** 切分；一行 = 一个记录（结构 / patch / dataset / remove）
2. 单行独立解析，**不与上一行共享语法上下文**（代价：不支持跨行结构体，这是刻意取舍）
3. 解析失败 → `E0`，丢弃该行，**已挂载组件零影响**
4. 行内字段乱序合法（字面量本就无序）

**可测指标**：

| 指标 | 目标 | 测法 |
| :--- | :--- | :--- |
| 坏行隔离率 | 100%（插入 100 条坏行，已挂载组件状态零变化） | 阶段 1 集成测试 |
| 单行 P95 延迟 | ≤ 16 ms（含语法 + 语义 + 挂载） | 1000 行真实流基准 |
| 首帧可见 | 第 1 条有效行到首像素 ≤ 50 ms | 阶段 2 端到端 |

### 8.3 锚点栈与 `parent_id` 的关系（消除 v1.5 的语义重复）

v1.5 同时要求「AI 显式写 parent_id」和「解析器维护父级栈自动推断」，两者冲突。本版定死：

- **`parent_id` 是唯一事实来源**，解析器**不做**父级推断
- 输出侧（生成提示词）提供一个「当前推荐父级」变量，**只是写作建议**，由 Agent 填进 `parent_id`
- 解析器维护的栈仅用于**延迟挂载队列**（`parent_id` 未出现时暂存），不代表任何语义层级

### 8.4 增量更新粒度（保留，补触发条件）

| 级别 | 触发 | 重排范围 |
| :--- | :--- | :--- |
| 画布级 | 新建/销毁 Surface | 该画布 |
| 组件级 | 结构流新增 / `Remove` | 仅父容器重排 |
| 属性级 | `Patch` 命中布局字段（width/height/spacing/padding/alignment） | 该组件 + 父容器重排 |
| 属性级（轻） | `Patch` 命中非布局字段（color/text/opacity） | 仅该组件重绘 |
| 数据级 | `DataSet` | 仅绑定该路径的组件 |

**禁止**：为任何一次更新重建整棵组件树（这是首帧优化会被抵消的主因）。

------

## 第九章 复合组件（重写为数据模板）

### 9.1 为什么不能是「运行期类型」

v1.5 要求「AI 运行期注册新组件 + 内部走原生类型校验」—— 两者互斥：运行期没有编译器，新结构体定义无法成为类型；若走编译器，就必须整段编译，与流式冲突（R2）。

### 9.2 本版定义：复合组件 = 数据模板

```
Template::{ id: "T_ProductCard", scope: "C_surface",
            params: ["title", "price"],
            body: ["Column::{ ..def_column, id: \"${id}__root\", parent_id: ${parent} }",
                   "Text::{ ..def_text, id: \"${id}__t\", parent_id: \"${id}__root\", text: ${title} }",
                   "Text::{ ..def_text, id: \"${id}__p\", parent_id: \"${id}__root\", text: ${price} }"] }
```

- **本质**：带占位符的**行模板数组**，实例化 = 字符串替换 + 逐行喂回同一条解析管线
- **不走类型校验**（因为展开后是 IR 行，不是类型实例），只走**白名单 + 配额 + 递归校验**
- **递归校验**：模板体内引用的每个组件名必须在 catalog 内；引用其他模板时展开深度 ≤ 3
- **命名空间**：实例化后所有 ID 自动加前缀 `<实例ID>__`，杜绝越权修改
- **配额**：单画布模板数 ≤ 32，单模板行数 ≤ 64，展开后总行数 ≤ 512

### 9.3 插槽

```
Template::{ …, slots: ["header", "footer"],
            body: ["Stack::{ ..def_stack, id: \"${id}__s\", parent_id: ${parent} }",
                   "Slot::{ id: \"${id}__h\", parent_id: \"${id}__s\", name: \"header\" }"] }
```

`Slot` 是**普通原子组件**（在白名单内），由调用方用结构流把子组件挂到该 slot ID 下。这样插槽不需要任何语法扩展。

### 9.4 安全约束（可判定）

1. 模板体内**禁止**出现 `Patch` / `DataSet` / `Remove`（只允许结构行），否则模板变成可执行脚本
2. 模板参数只允许字符串替换，**禁止表达式**；替换后必须重新通过行级语法校验，不通过即整条实例化失败
3. 展开后的 ID 冲突按 `E1b` 处理

------

## 第十章 安全边界与校验

### 10.1 AST 白名单（可判定表）

| AST 节点 | 允许 | 说明 |
| :--- | :--- | :--- |
| 顶层 `let` / `const`（MoonBit/Rust 各自合法形态） | ✅ | 仅允许字面量右值 |
| 结构体实例化 | ✅ | 类型名必须在 catalog |
| 字符串/数字/布尔字面量 | ✅ | — |
| 枚举构造（`Alignment::TopLeft`） | ✅ | 构造器必须在枚举定义内 |
| `Some(x)` / `None` | ✅ | — |
| 结构体展开 `..base` | ✅ | base 必须是本画布内的默认常量或已定义实例 |
| 嵌套结构体字面量 | ✅ | 深度 ≤ 3 |
| 字段访问、方法调用、函数定义、闭包、`if`/`match`/循环、宏、`unsafe`、引用外部模块 | ❌ | 命中即 `E0` 丢弃 |
| 变量引用（除 `..base` 的 base） | ❌ | 杜绝「通过变量间接构造非法值」 |

> **实现要点**：白名单判定在**适配层**（AST → IR）做，白名单外节点直接不产生 IR，不进入语义层。

### 10.2 数据绑定（改为合法语法 + 明确边界）

```
Text::{ ..def_text, id: "t1", parent_id: "root", text: "$user.name" }
```

- 绑定就是**字符串以 `$` 开头**，AST 层面只是字符串常量，**零语法扩展**
- 路径语法：`$` + 段（`[a-zA-Z_][a-zA-Z0-9_]*` 或 `[0-9]+`），`\.` 分隔，最长 128
- **边界声明**：路径拼错**不会**在解析期报错（这是弱类型缝隙），只能靠 `DataSet` 未命中时上报 `E1c`。文档必须写明这一点，不得宣称「数据层类型安全」

### 10.3 配额（默认值，可配置）

| 项 | 默认上限 |
| :--- | :--- |
| 单画布组件数 | 2048 |
| 父子层级深度 | 32 |
| 单行长度 | 4096 字符 |
| 画布数 | 16 |
| 模板数 / 模板行数 / 展开总数 | 32 / 64 / 512 |

超限一律 `E3`，截断并上报，**不得抛异常中断渲染**。

### 10.4 事件安全（保留）

事件回传只有 `Action::{ surface: String, component: String, kind: String, payload: Map[String, Prim] }`；`kind` 必须是目录注册过的字符串；`payload` 仅基础类型；**任何可执行内容一律拒绝**。

------

## 第十一章 解析与渲染架构

### 11.1 双模式（新增，解决「类型安全」与「流式」的张力）

| 模式 | 用途 | 载体 | 类型校验由谁做 | 限制 |
| :--- | :--- | :--- | :--- | :--- |
| **A 运行期（主路径）** | Agent 流式生成 | 行文本 → parser → IR | **schema 校验器**（自建） | 不做编译期类型检查；字段可省略 |
| **B 编译期（可选强化）** | 静态页面 / 单元测试 / 类型回归 | 合法常量（MoonBit `let`、Rust `const`） | 编译器 | 字段必填；Rust 需 `&'static str`；展开位置受限（R4）；不可流式 |

**规则**：A 是产品路径，B 是验证路径。CI 中用 B 校验「codegen 产出的类型 + 示例文本」是否真的能编译，防止 schema 与实现漂移。

### 11.2 IR（唯一权威形态）

```rust
pub enum Node {
    Component { ty: CompType, id: String, parent: Option<String>, props: PropMap },
    Patch { target: String, field: String, value: Value },
    DataSet { path: String, value: Value },
    Remove { target: String },
    Template { id: String, scope: String, params: Vec<String>, slots: Vec<String>, body: Vec<String> },
}
```

- IR 不依赖任何第三方 AST 类型（`syn` / `moonbitlang/parser` 的变更不得穿透到 IR）
- IR 必须可序列化（便于测试快照与跨语言一致性校验）

### 11.3 校验器分层

| 层 | 检查 | 失败码 |
| :--- | :--- | :--- |
| L1 语法 | 行解析成功 | `E0` |
| L2 白名单 | AST 节点合法性（10.1） | `E0` |
| L3 类型 | 组件名/字段名/值类型/枚举范围 | `E1a` |
| L4 结构 | ID 唯一、父存在、顺序 | `E1b` / `E2` |
| L5 配额 | 10.3 | `E3` |

### 11.4 渲染后端优先级（已按本机环境实测调整）

| 优先级 | 后端 | 理由（实测/核查） |
| :--- | :--- | :--- |
| **P0** | **Rust + egui** | 本机 rustc 1.97.1 / cargo 1.97.1 / clippy / rustfmt 齐备；`cargo build` 1.05 s 通过（msvc 链接器可用）；已装 `wasm32-unknown-unknown`；crates 经 rsproxy 镜像可达（syn 3.0.10 解析成功）；egui 生态成熟、即时模式最适合「声明式组件树 → 每帧重建」 |
| **P1** | MoonBit + MoUI | 本机 moon 0.1.20261218；`moonbitlang/parser` 在 native/wasm-gc/js 三目标均编译通过；但 MoUI 为 0.1.5、约 41 stars，**不得作为关键路径依赖** |
| **P2** | Rust + ratatui | 终端场景，组件子集（约 12 个），无动画 |
| **P3** | WASM + Canvas | 仅验证「同 IR 跨端」，不追求组件齐全 |

> 与 v1.5 的差异：v1.5 把 MoUI 放在阶段 1 必达项，等于把项目绑在 0.1.x 依赖上。本版把 Rust 提到 P0，MoonBit 作为「跨语言对齐」的第二实现，用同一套 IR 与同一套验收用例证明原则 10。

### 11.5 跨语言一致性怎么验（新增）

不是靠人工比文本，而是：**同一批 IR 快照**，分别经 Rust / MoonBit 的「IR → 文本」与「文本 → IR」往返，断言往返后 IR 完全相等（快照测试）。这样「语义对齐」变成 CI 可判定项。

------

## 第十二章 开发路线图（重估）

### 12.1 阶段 0：Go/No-Go 验证（1–2 周，**必须通过才继续**）

| 实验 | 做法 | 通过门槛 |
| :--- | :--- | :--- |
| **V1 生成可用性 A/B** | 50 个界面 × 双协议（Lumen 字面量 / A2UI JSON）× 3 个模型；统计首过通过率、修复轮次、token 数 | MoonBit ≥ 85% 或 Rust ≥ 90%，且 token ≤ JSON 1.3× |
| **V2 流式性能** | parser + 校验器，喂 1000 行真实生成流 | 单行 P95 ≤ 16 ms，坏行隔离率 100% |
| **V3 后端起底** | egui 上实现 5 个组件（Column/Row/Text/Button/Stack）+ 9 点定位 + 增量挂载 | 不需 hack 后端内部状态即可实现 Z 序与锚定 |
| **V4 依赖锁定** | 固定 `moonbitlang/parser`、`syn`、egui 版本；跑通三目标编译 | 无破坏性变更阻塞 |

**V1 不达标 → 项目定位必须改**（例如退化为「MoonBit 生态演示项目」，不再承诺协议价值）。

**阶段 0 执行状态（2026-12-25 已跑，详见《Lumen UI 阶段 0 实验报告与决断》）**

| 实验 | 状态 | 实测结果 |
| :--- | :--- | :--- |
| V1 首过可用率（单模型 8 屏 / 63 行） | ✅ 通过（样本待扩） | 归一化前 19/63 = 30.2%；归一化后 **62/63 = 98.4%** |
| V2 流式性能 | ✅ 通过 | 单行 P95 = **0.017 ms**（预算 16 ms）；坏行隔离 4 坏行 → 0 级联 |
| V3 egui 后端起底 | ✅ 通过 | 9 点定位 9/9、Z 序按 `layer_id_at` 成立、增量不位移，**5/5** |
| V4 依赖锁定 | ✅ 通过（含漂移） | syn 3.0.10 / egui 0.38.1 / parser 0.4.11 三目标；期间实测到 egui API 改名与弃用 |
| 校验器强度 | ✅ | 变异检出 165/166 = 99.4%（1 例为等价变异） |
| 输出体积 | ✅ | Lumen 为 JSON 的 **0.82×** |
| **多模型 A/B（50 屏）** | ⬜ **未做** | 本轮为单一模型自测，存在同源偏差，必须补 |
| **42 组件全量** | ⬜ 未做 | 仅测 10 组件 |
| **真实 SSE 分块（切在行中间）** | ⬜ 未做 | 需验证「半行到达先缓存」 |

### 12.2 阶段 1：协议与骨架（3–4 人月）

- schema 格式 + codegen（Rust / MoonBit 双产物 + 校验表 + 提示词片段 + 文档表格）
- IR 定义 + 适配层 + L1–L5 校验器
- 三条流（结构 / 更新 / 数据）+ 错误模型 E0–E4
- 单元测试：每组件 ≥ 6 条校验用例；每错误码 ≥ 3 条用例
- **产出口径**：`cargo test` 与 `moon test` 全绿 + 覆盖率报告

### 12.3 阶段 2：单后端可用（2–3 人月）

- egui 后端 20 组件（5.4）+ 8 个入场动画 + 默认动效绑定
- 首帧优化（占位优先、装饰后置）+ 跳动抑制
- 示例库：≥ 10 个可运行示例（表单、列表、详情、设置、弹窗、空态、错误态）
- **验收**：30 行以内渲染出第一屏；坏行隔离率 100%

### 12.4 阶段 3：交互与适配（2–3 人月）

- 阶段 3 组件（Input/Switch/Checkbox/Slider/Select/DatePicker/SearchBar 等）
- 断点体系（7.2 的 `bp` 形态）+ 窗口尺寸响应
- 复合组件数据模板（第九章）+ 插槽
- **验收**：横竖屏切换无跳动；模板展开后 ID 无冲突

### 12.5 阶段 4：稳定化与第二实现（2–3 人月）

- MoonBit + MoUI 后端（P1），跑同一批 IR 快照与验收用例（11.5）
- 错误容错与降级、性能基准、提示词模板定稿
- A2UI ↔ Lumen IR 转换（**只做 IR 层，不做渲染层**，用于「兼容而非对抗」）

### 12.6 工作量口径（必须按这个算，不得再用线性周数）

```
总工作量 ≈ 协议与工具链(3–4) + Σ后端[基础渲染(1.5–2) + 动画(0.5–1) + 特效(0.5–1) + 适配(0.5–1)]
```

| 范围 | 人月 |
| :--- | :--- |
| 单后端 MVP（阶段 0–2） | 6–9 |
| 单后端完整（阶段 0–4） | 10–14 |
| 三后端 | 18–24 |

> v1.5 的「6–9 周（1 人）」在这个口径下低估 **7–10 倍**。工期必须以人月计，且按后端起算乘法项。

### 12.7 远期（不进当前路线图）

A2UI 全量双向转换、组件市场、可视化调试器、多渲染后端扩展。

------

## 附录 A 组件规格状态清单（42 项）

| 状态 | 数量 | 组件 |
| :--- | :--- | :--- |
| ✅ 字段表完整（可直接实现） | 4 | Column、Row、Stack、ScrollView |
| 🟡 字段表已提案（待评审） | 20 | Text、Image、Avatar、Divider、Button、Input、Switch、Checkbox、Slider、ListTile、ProgressBar、Tag、Badge、Dialog、Toast、Skeleton、Empty、ErrorBlock、GlassCard、GlowCard |
| ⬜ 待 CR（禁止开工） | 18 | Drawer、Snackbar、Popover、Tabs、NavigationBar、SideBar、Breadcrumb、TextArea、Radio、Select、DatePicker、SearchBar、ProgressRing、Rating、StreamScreen、GradientBox、NeonBox、LoadingIndicator |

**规则**：任何组件进入开发前，字段表必须处于 ✅ 或 🟡 已评审状态；⬜ 不得写实现代码。

------

## 附录 B 本机实测环境与证据

### B.1 环境

| 项 | 版本 / 状态 |
| :--- | :--- |
| OS | Windows（本地） |
| MoonBit | `moon 0.1.20261218 (6ec65ea 2026-12-18)`，`moonc` 同版本 |
| Rust | `rustc 1.97.1 (8bab26f4f 2026-07-14)` / `cargo 1.97.1` / clippy / rustfmt 齐备 |
| Rust target | `x86_64-pc-windows-msvc`（默认）、`wasm32-unknown-unknown` |
| Rust toolchain | stable-msvc（active）、stable-gnu、nightly-gnu |
| crates 源 | rsproxy 稀疏索引可达（`syn 3.0.10` / `quote 1.0.47` / `proc-macro2 1.0.107`） |
| 构建 | `cargo build` 1.05 s 通过（msvc 链接器可用） |

### B.2 关键实验（全部可复现）

| 实验 | 输入 | 结果 |
| :--- | :--- | :--- |
| trait 字段（MoonBit） | `trait HasIdent { id : String }` | `Error [4074]` + `[3002] Parse error, unexpected token ':'` |
| 顶层字面量（MoonBit） | `let c1 : Column = { … }` / `Column::{ … }` | 均 exit 0 |
| 展开位置（MoonBit） | `{ ..c1, id: "x" }` / `{ …, ..c1 }` | 前者 exit 0；后者 `Parse error, unexpected token ..` |
| 省略字段（MoonBit） | `{ id: "c4" }` | `Error [4044]` |
| 重复定义（MoonBit） | 同名 `let c1` 两次 | `Error [4051]` |
| 半截输入（编译器） | 缺 `}` | `Unexpected line break here, missing ',' or '}'`，整文件失败 |
| 编译器延迟（MoonBit） | `moon check` × 5 | 237 / 159 / 167 / 174 / 155 ms |
| parser 跨目标 | `moonbitlang/parser@0.4.11` + `parse_string` | native / wasm-gc / js 均 exit 0 |
| parser 错误恢复 | 完整 / 截断 / 乱码行 | `impls=2,reports=0` / `impls=2,reports=1` / `impls=2,reports=6` |
| 顶层 let（Rust） | `let c1 : Column = …;` | `error: expected item, found keyword 'let'` |
| 顶层 const（Rust） | `pub const C1: Column = Column { id: "c1", spacing: 8 };` | exit 0 |
| 展开位置（Rust） | `{ ..BASE, id }` / `{ id, ..BASE }` | 前者 `cannot use a comma after the base struct`；后者 exit 0（const 亦可） |
| syn 运行期解析 | `parse_str::<ExprStruct>` | 正常：`path=Column fields=2`；截断：`cannot parse string into token stream` |

**未完成的验证（须在阶段 0 补）**：egui 仅确认 crates 索引可达，**未做实际构建**；`moonbitlang/parser` 的 AST 稳定性未做跨版本对比。

------

## 附录 C 修订对照表

| v1.5 章节 | v1.5 表述 | v1.6 处理 | 依据 |
| :--- | :--- | :--- | :--- |
| 1.3 优势表 | 「解析即类型校验，零额外转换」 | 改为「语法层零自研，语义层自建校验」 | R2、H4 |
| 2.2 原则 2 | 「类型即校验」 | 改为「Schema 即类型」 | R1 |
| 2.2 原则 10 | 「跨语言完全对齐」 | 改为「语义对齐、形态各异」 | R4 |
| 3.2 规则 3 | 「同 ID 重复=更新」 | 改为三条流 S/P/D | R3 |
| 4.1 | trait 约定字段 | 重写为 schema + 行为 trait | R1 |
| 5.1 | 4 个容器字段表 | 保留 + 补 20 组件提案表 | 规格缺口 |
| 6.1 | 25 动画仅列名 | 补时长/缓动/可打断/降级 | 可判定性 |
| 7.2 | `width_sm` 后缀 | 改为 `bp` 映射字段 | 字段爆炸 |
| 7.3/7.4 | 折叠屏/安全区为通用能力 | 标注后端能力依赖，N/A 处理 | 不可验收项 |
| 8.3 | 锚点栈自动推断父级 | 降级为生成侧建议 | 语义重复 |
| 8.4 | 「无需等待闭合符号」 | 改为「坏行隔离，已挂载不变」 | R2 |
| 9.1 | 运行期注册类型 | 改为数据模板 | 与类型校验互斥 |
| 10.1 | 「属性绑定标记」 | 改为 `$path` 字符串 | 语法不合法 |
| 11.1 | 「零自定义解析器」 | 改为「零自研词法/语法，保留语义校验器」 | H4 |
| 12 | 6–9 周 | 6–9 / 10–14 / 18–24 人月 | 重估 |
| 附录 | 15 项全 ✅ | 改为「章节覆盖 / 规格完备 / 已实测」三列 | 过度自评 |

------

## 附录 D 术语

| 术语 | 含义 |
| :--- | :--- |
| **IR** | 中间表示，协议的唯一权威形态，与语言 AST 解耦 |
| **投影** | IR 在具体语言中的合法文本形态（MoonBit / Rust 各一份） |
| **结构流 / 更新流 / 数据流** | 三条独立通道：新增组件 / 改字段 / 改数据 |
| **数据模板** | 带占位符的行模板数组，运行期展开，不参与类型校验 |
| **编译期模式** | 把协议文本当作语言常量交给编译器校验的可选路径 |
| **N/A** | 当前后端不支持、不可验收的规格项，与「未通过」严格区分 |

---

## 附录 E 阶段 0 实测数据（v1.6.1 回灌）

完整报告见《Lumen UI 阶段 0 实验报告与决断》，原型代码见 `probe/lumen-lab`。核心数字：

| 项 | 数值 | 说明 |
| :--- | :--- | :--- |
| 首过失败（原始） | 44 / 63 行（69.8%） | 32 行裸枚举 + 1 行展开位置 + 11 行级联 + 1 行字段错 |
| 首过失败（N1+N2 归一化后） | 4 / 63（6.3%） | 3 行为原型自身漏写 Anim 分支 |
| 首过失败（补齐后） | **1 / 63（1.6%）** | 唯一残余：`Text` 上写 `padding`（真实语义错误） |
| 单行延迟（release，n=10000） | P50 9.6 µs / P95 17.0 µs / P99 23.5 µs | 对比 `moon check` 155–237 ms，差 4 个数量级 |
| 坏行隔离 | 12 行中 4 坏 → 10 挂载、4 诊断、0 级联 | 坏行后的合法行照常挂载 |
| 变异检出 | 165 / 166（99.4%） | 唯一漏检为等价变异（合法的 Rust 形态） |
| 体积比 | Lumen 5497 字符 vs JSON 6676 | 0.82×，**仅省 18%，不构成独立卖点** |
| egui 承载 | 5 / 5 | 9 点定位 9/9、Z 序 `layer_id_at`、增量不位移 |
| 依赖漂移 | egui `Context::run` → `run_pass`，`Id::new` 弃用 | 印证 IR 必须与第三方 API 解耦 |

**由此修订的定位**：载体优势只有 18% 的体积节省，不足以支撑「替代 JSON」；立项理由必须落在「无 JS 运行时 + 编译期类型对齐」这条结构性缝隙上。

---

**文档版本**：v1.6.1（阶段 0 实测回灌，2026-12-25）
**状态**：阶段 0 四条主实验已通过，可进入阶段 1；三项补测（多模型 A/B、42 组件全量、SSE 半行分块）必须在阶段 1 验收前完成。
**仍未决**：多模型首过率、20 组件 schema 细节评审、其余 18 个组件字段表（附录 A 已挂钩，不允许绕过）。
