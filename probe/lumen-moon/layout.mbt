///|
/// M0-B 布局核：把校验通过的组件表按盒模型算成绝对矩形。
/// 规则与判据见 docs/规格卡-M0-B-布局核.md；本文件是唯一实现，纯函数、不碰 IO。
/// 坐标系：屏幕左上为原点，单位 px，整数；父矩形恒包含子矩形（除显式 offset 外）。

///|
pub struct Box {
  id : String
  kind : String
  /// 声明的父 id（根为空串）。命中链必须走这里，不能靠矩形包含猜祖先——
  /// 05_dialog 的 row2 与按钮区重叠，靠包含关系会把兄弟错认成祖先（实测踩过）。
  parent : String
  x : Int
  y : Int
  w : Int
  h : Int
  depth : Int
  label : String
  /// M2-R：`ListTile` 的副行与尾随槽（其它组件恒空串）。
  /// 两者都是「这个盒要显示的字」，所以紧挨 `label` 放；`tr` 只影响绘制，不改几何。
  /// 副行**非空**时该盒高度从 48 变 64——高度由布局核决定（E85），绘制层只许跟随。
  sub : String
  tr : String
  src : String
  /// M2-T：`Image.fit` 的规范化值——`"cover"` / `"contain"` / `"fill"`；**空串 = 没写**。
  /// 空串不在枚举域内，所以能当哨兵（E89）；缺省表现是铺满（= cover），与现状像素一致。
  /// 声明侧是 `Cover` 这类大写枚举，规范化发生在库侧——绘制层只吃小写值（同 E87 的精神）。
  /// **不改几何**：布局核不读它，`w`/`h` 仍只由 `width`/`height` 决定。
  fit : String
  /// M2-T：`Image.radius`（0..128，像素）。**`-1` 表示「没写」**——`0` 是合法值（直角），
  /// 拿 0 当哨兵会让「没写」与「要直角」不可区分，所以哨兵必须落在合法域之外（**E89**）。
  /// 盒里保留声明值；圆角钳到 `min(w,h)/2` 是**绘制层**的边界纠正（同 drag 的两段式）。
  radius : Int
  size : Int
  /// M2-S：字重（100..900）。**`0` 表示「没写」**，不是「字重 0」——绘制层按
  /// `wt == 0 ? 400 : wt` 取值（E86）。为什么不直接缺省 400：那会给全部既有盒多插一个
  /// `wt:400`，「补一个字段」就动了 96 盒的逐字节形态，像素回归断言全部失效。
  /// 渲染只有两档（`>= 600` 算粗），因为两侧都没有真正的可变字重字体——写「支持 9 档」
  /// 是做不到的承诺（同 D27）。
  wt : Int
  /// M2-S：颜色（`Text` 文字；M2-BL 起 `Divider` 线 / `Icon` 占位底色也走同一条链），规范化成 `#rrggbb`；
  /// 空串 = 没写（绘制层回落各自缺省色：Text 墨色 / Divider LINE·BORDER / Icon MUTED）。
  /// **存的是具体值，不是声明原文**（E87）：`Named("error")` → `#dc2626` 这一步发生在库侧，
  /// 绘制层不许持有「声明枚举 → 颜色」的映射，否则每个宿主一份色表、两份必然漂移。
  /// 显式 `ink` 覆盖 `tone`（角色由绘制层定，用户指定的色由用户定）。
  ink : String
  /// M2-A 选中态：几何与布局无关，所以不在 emit 里判，由 mark_selected 事后标。
  sel : Bool
  /// M2-B 可见性：完全滚出滚动视口时为 false，但盒仍在表里（滚回来要能恢复）。
  vis : Bool
  /// M2-B 最近的滚动容器 id（空串 = 不裁）。绘制层按它裁，布局核不做像素级裁剪。
  clip : String
  /// M2-C：label 显示的是占位符而不是值（绘制层据此画灰字），只对 TextField 有意义。
  ph : Bool
  /// M2-E：这是个密码框——label 已被掩成 `••••`，宿主不得把它当真值回填。
  /// 掩码只作用于显示，状态串里的值仍是明文（见规格卡 §2/§8）。
  sec : Bool
  /// M2-H/M2-O：绘制语汇（颜色角色）。角色集 primary/secondary/ghost/neutral/warning/danger；
  /// 只有 Button（读 variant）、ProgressBar / Badge（读 tone）有值，其余为空串。
  /// 声明侧是 `variant: Primary` 这类枚举，绘制层不该理解组件的声明枚举，所以中间过一层朴素值
  /// （与 ADR-008 同一条思路：声明归声明、绘制归绘制）。`tone` 不参与布局。
  tone : String
  /// M2-J：能不能点。只有 Button 读 `enabled`，其它组件恒 `true`。
  /// 语义（不只是视觉）：`en == false` 的盒会**吞掉**点击、且不冒泡给祖先——
  /// 否则「卡片可点 + 卡片里一个禁用的删除按钮」就是误触即删。
  en : Bool
  /// M2-K：这个组件自己的开关是不是开着。`Checkbox` 读 `checked`、`Switch` 读 `on`，
  /// **其余组件恒 `false`**。
  /// 注意方向与 `en` 相反：`en` 恒 `true` 表示「不拦」，`on` 恒 `false` 表示「没开」——
  /// 默认值不对称是语义决定的，谁把这里写成恒 `true` 等于把所有开关默认打开。
  /// 与 `sel` 也不同：`sel` 是「同父互斥地选一项」，`on` 可以全开。
  on : Bool
  /// M2-N：进度条的千分比（`0..1000`），**只对 `ProgressBar` 非零，其余恒 `0`**。
  ///
  /// 为什么千分而不是百分：`value:1, total:3` 要能表达成 `333`。若只给百分（`33`），
  /// 绘制层还得再乘再除一次，两侧各自舍入就必然对不齐——「盒表与像素同源」会变成巧合。
  /// 所以契约是：**这个整数就是真相**，绘制层只许 `w * prog / 1000`，不许自己再算比例。
  ///
  /// 为什么 `0` 是安全的默认（与 `on` 恒 `false` 同理）：`0` = 「没有进度」，
  /// 写成别的默认值等于替页面编造进度。
  prog : Int
  /// M2-P：`Slider` 的**位置**千分比（0..1000），接在 `prog` 之后。
  /// 与 `prog` 是两个字段：归约规则不同（`min/max` vs `total`），注入面也不同
  /// （Slider 吃 state 的 `value` 段、ProgressBar 不吃）。合并会让「谁决定这个数」变模糊，
  /// 而 E72 立的正是「`prog` 只来自声明」。非 `Slider` 恒 0（E78：两者互不污染）。
  frac : Int
  /// M2-W：这个 `Dialog` 要不要盖一层遮罩（**只有 Dialog，其余恒 `false`**）。
  ///
  /// 不同于 `radius`/`wt`：`false` **既是「没写」也是正确语义**，所以不需要哨兵（E89）——
  /// 缺省就带遮罩是反直觉的，页面不该为了拿到「没有遮罩」而显式写 `mask: false`。
  ///
  /// 不改几何（E86）：布局核只把声明搬进盒，四个坐标一个都不碰。
  /// 绘制层拿它做**整屏级**的事（先铺遮罩再画自己）——见 E93：
  /// 铺哪里由 parent 链可达性决定，不许依赖盒表先序。
  mask : Bool
  /// M2-Y：`Card` 的浮起高度（0..24），**只有 Card 有值，其余 kind 恒 `-1`**。
  ///
  /// 为什么缺省是 `-1` 而不是 `0`：`elevation: 0` 是**有意义的显式值**（「我要它贴平」），
  /// 与「没写」必须可区分，所以哨兵必须落在合法域之外（**E89** 的正例；
  /// 对比 `mask` 用 `false` 当缺省——它没有第三个语义，所以不需要哨兵）。
  ///
  /// 为什么这个字段必须进盒（而 M2-X 的 `Close` 动作**不**进盒）：`elevation` 是绘制层
  /// 要读的东西，而 `nodes` 在绘制层不可见；`on_close` 是 `dispatch` 要读的东西，而
  /// `dispatch` 手里本来就有 `nodes`。E86 的反面是「补字段必须先证明不补就做不到」——
  /// 这里不补就做不到，那里补了只是冗余传播。
  ///
  /// 不改几何（E86）：`sizeof` 不读它，阴影画在盒外、不撑大盒也不推开兄弟。
  /// 绘制层把它翻译成软阴影；两端机理不同，所以判据只判存在/单调/边界（**E95**）。
  elev : Int
  /// M2-Z：`Tabs.count`（槽位数）。**没写 → `-1`**；只有 `Tabs` 有值，其余 kind 恒 `-1`。
  ///
  /// 为什么哨兵是 `-1`：`count` 的最小合法值是 `1`，而 `tabs == 0` 若被拿来当「没写」，
  /// 就会与「0 个槽位」混淆——虽然 schema 上 `count` 不吃 0，但盒字段是给绘制层看的，
  /// 绘制层判断「有没有槽位」必须只看一个值。哨兵落在合法域之外（**E89**）。
  ///
  /// 不改几何（E86）：`sizeof` 不读它，`count: 6` 与不写的盒是同一个 `336×40`（起点实测 §5）。
  tabs : Int
  /// M2-Z：`Tabs.active`（活动槽位索引）。**只有 `count` 写了才有值**，否则恒 `-1`。
  ///
  /// 缺省在这里就被解析掉（`count` 写了、`active` 没写 → `0`），**绘制层不做兜底**——
  /// 理由同 E87：两侧各写一遍「active 缺省算几」就是给同一个概念两个答案。
  /// `-1` 因此专指「这一条 Tabs 没有槽位概念」，与 `tabs == -1` 恒同时出现。
  tab : Int
  /// M2-AI：`Button.loading`（提交中）。**只有 `Button` 可能为真，其余 kind 恒 `false`**。
  ///
  /// 为什么必须进盒：绘制层要画「提交中」，而 `nodes` 在绘制层不可见。
  /// 不进盒，就还是 D95 的老样子——声明了，没人搬，`loading: true` 与不写逐字节相同。
  ///
  /// 为什么追加在末尾而不是紧跟 `en`：字段顺序是契约的一部分（`check_api` 逐字段位置断言、
  /// `layouts/*.json` 是逐字节快照）。夹在中间会改写全部 11 屏的盒表，收益是零。
  ///
  /// **不随 state 变**（与 `en` 不同）：见 `loading_of` 的注释与规格卡 §2 决断 3。
  ld : Bool
  /// M2-AL：图表元素角色（`plot|axisY|axisX|gridY|bar|labelX|labelY|title`）。
  /// **非 `Chart` 恒空串**——空串不在域内，所以能当哨兵（E89）。
  ///
  /// 为什么用「一个 kind + 一个 role」而不是八个新 kind：`Chart` 的八类元素共享同一趟采集、
  /// 同一套 `cov`/`rectOf`，判据只按 role 分桶；八个 kind 会让 `KINDS`、schema 枚举、
  /// `dispatch` 的 kind 判断各多八条，而它们的行为差异只有「怎么落笔」。
  ///
  /// **只由 `lumen_chart` 产生**：DSL 侧没有 `Chart` 这个 kind（`check_api` 断言它仍不在
  /// `schema/lumen-schema.json` 的 `components` 里），所以这一列在 12 屏真语料上恒为空串。
  role : String
  /// M2-AL：图表元素的**语义值**（整数，单位由 spec 的 `title` 交代）。
  /// **按 role 定值**，不是「一个字段一个含义」：
  ///   - `bar` → 这根柱代表的数（判据用它反算「柱高该是多少」）；
  ///   - `plot` → 数值轴的上界 `vmax`（判据用它做分母；`plot` 没有别的语义值）；
  ///   - 其余 role → `0`（轴上没有「值」这个东西，填 0 而不是猜）。
  ///
  /// 为什么不是千分比（像 `prog`）：`prog` 是**比例**，它的分母在绘制层不知道；
  /// 这里反过来——**原始值**必须留在盒上，否则「柱高是否服从数据」就只能靠绘制层自己
  /// 再算一遍比例，而两侧各算一次就必然漂（E72 的教训）。
  /// 非 `Chart` 恒 `0`（与 `role` 空串同时出现）。
  val : Int
  /// M2-AR：`ScrollView.scrollbar` 的**样式**，规范化小写 `auto` / `thin` / `rounded`；
  /// **空串 = 不画**（E89：空串不在域内，可当哨兵）。非 `ScrollView` 恒空串。
  ///
  /// 为什么样式与几何要分开两个字段：`scrollbar: Thin` 只改「画多宽」，不改「条在哪、多长」。
  /// 合并成一个串（`"thin:0,63"`）就要在每个读它的地方解析一次，而解析器两侧各写一份必然漂。
  ///
  /// 为什么 `Hidden` 折成空串、`Auto`/`Thin`/`Rounded` 都还要再过一遍「内容是否超出」：
  /// 没有可滚的东西却画条是谎话。`Always` 这个值 schema 里没有，本段不做未声明的承诺。
  bar : String
  /// M2-AR：thumb 顶，**相对视口顶**（`0..h-barH`）的像素。非 `ScrollView` 恒 `0`。
  /// 为什么不写绝对坐标：视口自己也会被外层滚动平移（M2-AQ 的复合偏移），
  /// 绝对坐标会让同一个偏移在两个坐标系里给出两个答案，而「条贴着视口走」才是唯一事实。
  barY : Int
  /// M2-AR：thumb 高，像素。**`0` = 不画**（与 `bar` 空串同时出现）。
  /// 语义：视口高占内容高的比例（`h²/content`），钳到 `[24, h]`——`24` 是可读下限，
  /// 不是审美：再短的条既读不出「还剩多少」，也在 2x 下不到 50 像素高。
  barH : Int
  /// M2-BE：这个盒是不是当前焦点（第 38 字段）。只有焦点 id 恰好落在**可聚焦**盒上时为 true
  /// （可聚焦 == 语义 actions 非空，与 `lumen_semantics` 的 `focused` 同口径；无效焦点不虚报）。
  /// 焦点不改几何（E86）：x/y/w/h 与无焦点时逐值相同；绘制层只读它画 2px 内描边焦点环。
  fo : Bool
  /// M2-BI：这个盒是不是当前悬停（第 39 字段 `hv`，末尾）。只有 `hover` 段的 id 恰好落在
  /// **可悬停**盒上时为 true（可悬停 == 可聚焦 == 语义 actions 非空，同一份 `sem_from_boxes` 真源；
  /// 无效/禁用/加载中/不可交互的 hover 不虚报）。悬停不改几何（E86）：x/y/w/h 与无悬停时逐值相同；
  /// 绘制层只读它画 1px `#94a3b8` 内描边悬停环（焦点环之前）。
  hv : Bool
  /// M2-BJ：这个盒是不是当前被按下（第 40 字段 `pr`，末尾）。只有 `press` 段的 id 恰好落在
  /// **可按下**盒上时为 true（可按下 == 可悬停 == 可聚焦 == 语义 actions 非空，同一份 `sem_from_boxes` 真源；
  /// 无效/禁用/加载中/不可交互的 press 不虚报）。按下不改几何（E86）：x/y/w/h 与无按下时逐值相同；
  /// 绘制层只读它画 2px `#475569` 内描边按下环（悬停环之后、焦点环之前）。
  pr : Bool
  /// M2-BM：`Avatar.shape` 的规范化小写值——`"circle"` / `"rounded"` / `"square"`；**空串 = 没写**
  /// （空串不在枚举域内，可当哨兵，E89；缺省表现 = 既有椭圆）。只有 `Avatar` 有值，其余 kind 恒空串。
  /// 声明侧是 `Circle`/`Rounded`/`Square` 大写枚举，归一化在库侧（E87），绘制层只吃小写值。
  /// **不改几何**（E86）：`sizeof` 不读它，`w`/`h` 仍只由 `size` 决定；纯绘制位，不进状态/语义。
  shape : String
}

///|
/// M2-H：`variant` → `tone`。
/// 口径：
/// 1. 只有 Button 有 tone（非 Button 一律空串，不假装有语义）；
/// 2. 缺省 `primary`（Button 的默认外观不变）；
/// 3. **精确拼写**：`variant` 是声明侧枚举，`check` 只放行
///    `Primary|Secondary|Ghost|Danger`，其它写法（含 `GHOST`/`ghost`）整行被拒、
///    节点根本不进盒表 —— 所以这里收不到大小写变体，**不做大小写归一化**。
///    （M2-H 一开始照规格卡写了 `to_lower()`，实测 `variant: GHOST` → rejected=1，
///    说明那层归一化是永不执行的空话；已删除并把规格卡改成实情，见规格卡 §8、D27。）
///|
/// M2-J：`enabled` → `en`。只有 Button 有这个字段（它不在 `common` 里，写在 `Text` 上会被 E1a 拒，
/// 实测 `E1a:Text 无字段 enabled`），所以非 Button 一律 `true`——**「没有这个字段」与
/// 「这个字段为真」在这里被压成同一个值**，绘制层不许因为 `en == true` 就以为「这个组件支持禁用」，
/// 那要先看 `kind`。
///
/// 闸门（KBool）保证 raw 只可能是 `"true"` / `"false"` / 空（写 `"no"` → E1b 整行拒），
/// 这里只做翻译，不做校验。
///|
/// `enabled` 的声明侧派生。M2-J 只对 `Button` 生效；M2-M 扩到 `Checkbox`/`Switch`——
/// 「勾选同意 → 提交可用」需要的正是开关与按钮共用一套可/不可用的表达。
/// 口径沿用 M2-J：`enabled` 写 `false` 才是禁用；不写、写 `true` 都可用。
///
/// **这是初值，不是真相**：出盒表之后 `Box.en` 一律由 `mark_enabled` 按 state 覆盖，
/// 与 `on_of`→`mark_checked`、`sel`→`mark_selected` 是同一条纪律。
fn enabled_of(node : Node) -> Bool {
  if node.kind == "Button" || node.kind == "Checkbox" || node.kind == "Switch" {
    return str_field(node.fields, "enabled") != "false"
  }
  true
}

///|
/// M2-AI：`loading` → `ld`。只有 `Button` 有这个字段。
///
/// 与 `en` 的三个差别，每一个都影响读者：
/// 1. **不是初值**：`en` 出盒表后会被 `mark_enabled` 按 state 的 `disabled` 段覆盖，
///    `ld` 不会——`UiState` 里没有对应段，`loading` 是**页面数据**（请求发出去了），
///    不是用户交互的产物。要让状态机把它关掉，得新增一个动作动词 + 一轮契约（规格卡 §2 决断 3）。
/// 2. **只是为了被看见**：`en` 同时参与拦截与绘制，`ld` 也参与两者，但方向不同——
///    `en == false` 是「一直不许点、灰色」，`ld` 是「现在别点、画一条弧」。
/// 3. **`en` 优先**：两个都为真时绘制侧走禁用外观（一个从没发起过提交的按钮，
///    显示「正在提交」是谎话）。这条优先级写在两处绘制代码里，由 P105 钉住。
fn loading_of(node : Node) -> Bool {
  if node.kind == "Button" {
    return str_field(node.fields, "loading") == "true"
  }
  false
}

///|
/// M2-AR：`ScrollView.scrollbar` → `bar`（样式）。只有 `ScrollView` 有这个字段。
///
/// 口径（起点实测：`Auto`/`Hidden`/`Thin`/`Rounded`/不写 五种声明**盒表逐字节相同**，
/// 见规格卡 §1 实测二——它是 D95 那类「闸门放行、链路不搬」的又一例）：
/// 1. `Hidden` → 空串（不画）；不写 → `auto`（浏览器语义：要滚就画）；
/// 2. `Thin`/`Rounded` **只表达样式**，可见性仍由「内容是否超出」决定——见 `apply_scroll`；
/// 3. 非 `ScrollView` 恒空串：其余组件没有滚动这回事，假装有会让「谁在滚」不可判。
///
/// 闸门（KEnum `scrollbar4`）保证 raw 只可能是这四个值或空，所以这里不做校验、不做大小写归一
/// （同 `tone_of` 的理由：`ScrollBar: AUTO` 那种写法在闸门就被拒了，写归一化只是永不执行的空话）。
fn bar_of(node : Node) -> String {
  if node.kind != "ScrollView" {
    return ""
  }
  let raw = str_field(node.fields, "scrollbar")
  if raw == "Hidden" {
    ""
  } else if raw == "Thin" {
    "thin"
  } else if raw == "Rounded" {
    "rounded"
  } else {
    "auto"
  }
}

///|
/// M2-K：`on`（组件自己的开关态）的派生。
/// 口径：
/// 1. `Checkbox` 读 `checked`、`Switch` 读 `on`；**其余组件恒 `false`**；
/// 2. 空串（没写）→ `false`：默认是「没开」。「已同意隐私协议」这种默认勾上的东西
///    不该由库里替人决定，要勾就写 `checked: true`；
/// 3. 只有 `"true"` 才算开：闸门（KBool）保证 raw 只可能是 `"true"`/`"false"`/空，
///    所以这里不做校验，只做翻译。
/// 为什么方向与 `enabled_of` 相反：`en` 是「限制」（默认不限制 → true），
/// `on` 是「状态」（默认没开 → false）。两者语义不同，默认值不同是对的。
fn on_of(node : Node) -> Bool {
  if node.kind == "Checkbox" {
    return str_field(node.fields, "checked") == "true"
  }
  if node.kind == "Switch" {
    return str_field(node.fields, "on") == "true"
  }
  false
}

///|
/// M2-W：`Dialog.mask`。只有 `Dialog` 有值，其余恒 `false`。
///
/// 用 `bool_field` 而不是 `str_field(...) == "true"`：闸门已保证这里只会是
/// `true`/`false`（`mask: 1` 在 `check_file` 就被 `E1b` 拒了），但布局核不该依赖
/// 「上游已经严过了」——`bool_field` 把非法值折回缺省，比字符串比较多一层兜底，
/// 而兜底方向是「不遮罩」（安全的一侧：宁可少画一层，不可把整屏压黑）。
fn mask_of(node : Node) -> Bool {
  if node.kind != "Dialog" {
    return false
  }
  bool_field(node.fields, "mask", false)
}

///|
/// M2-N：进度条的千分比。
///
/// 口径（三条都会被门禁钉住）：
/// 1. `total` **不写** 按 `100`——「只写 value: 60」应当就是 60%，否则最直觉的写法反而画空槽。
/// 2. `total <= 0` 给 `0`——`total: 0` 表达「没有内容」，这里是除零保护而不是特例。
/// 3. 结果钳在 `[0, 1000]`——`value > total` 是合法声明（闸门只保证各自在 [0,100]），
///    但它只能表达「满了」，不许溢出成 `2500` 让绘制层画出槽外。
///
/// 非 `ProgressBar` 一律 `0`。**`Slider` 也是 0**：它可交互，值归 state 不归声明，
/// 现在给它一个 prog 等于说「滑块的声明 value 就是真相」，那是另一段（拖动）才敢说的话。
fn prog_of(node : Node) -> Int {
  if node.kind != "ProgressBar" {
    return 0
  }
  let v = int_field(node.fields, "value", 0)
  let t = int_field(node.fields, "total", 100)
  if t <= 0 {
    return 0
  }
  let raw = (v * 1000 + t / 2) / t
  // 只有上界要钳：`value < 0` 到不了这里——`value`/`total` 都是 `[0,100]` 的整数，
  // 由语法闸门 E1b 保证（`value: -1` 整行拒）。写一个永不执行的分支，
  // 等于留一块永远没被检验过的代码（覆盖率会永久缺一块，也不会有任何用例能证明它对）。
  if raw > 1000 {
    1000
  } else {
    raw
  }
}

///|
/// M2-O：`tone` 产物是**颜色角色**，不是声明枚举（守 ADR-008）。
/// 角色集 = variant4 ∪ tone4 = {primary, secondary, ghost, neutral, warning, danger}。
///
/// 两个来源按组件分开，绝不混用：
/// - `Button` 读 `variant`（variant4：Primary/Secondary/Ghost/Danger）；
/// - `ProgressBar` / `Badge` 读 `tone`（tone4：Primary/Neutral/Warning/Danger）；
/// - 其余组件空串（不假装有语义）。
///
/// 「越域」由闸门挡（`Button { tone: … }` → `E1a: Button 无字段 tone`），
/// 所以这里收不到跨域值，**不做越域校验**——与 M2-H「不做大小写归一化」同一条理由：
/// 语法闸门已经拒掉的写法，在绘制侧再写一遍归一化就是永不执行的空话。
///
/// 缺省必须与改动前的像素一致（否则「引入 tone」会偷偷改掉每一屏的颜色）：
/// `ProgressBar` 缺省 `primary`（原来填充恒 PRIMARY 蓝），
/// `Badge` 缺省 `danger`（原来底色恒 #ef4444 红）。
/// 这两个缺省同时写进 schema 的 `default`，并由门禁断言两边一致（E75）。
///|
/// M2-P：`Slider` 的位置千分比。口径：
/// 1. 非 Slider 恒 0（含 ProgressBar——它的位置另有 `prog`，E78 钉两者不串味）；
/// 2. 读的是**注入后的** `value` 字段：首帧是声明值，`dispatch` 路径上是 state `value` 段的值
///    （`with_values` 在布局前注入，与 M2-C 给 TextField 做的是同一件事，本段只把注入面
///    从 TextField 扩到 Slider）；
/// 3. `max <= min` 给 0（除零保护，且不许把退化区间当满格）；
/// 4. 两端先钳死，剩下的除法只处理正数——避免负数除法的取整方向问题，
///    也让「钳过之后一定在 (0,1000) 内」成为可读的不变量（不再多一层钳位，不留死代码）。
fn frac_of(node : Node) -> Int {
  if node.kind != "Slider" {
    return 0
  }
  let v = int_field(node.fields, "value", 0)
  let lo = int_field(node.fields, "min", 0)
  let hi = int_field(node.fields, "max", 100)
  if hi <= lo {
    return 0
  }
  if v <= lo {
    return 0
  }
  if v >= hi {
    return 1000
  }
  ((v - lo) * 1000 + (hi - lo) / 2) / (hi - lo)
}

///|
fn tone_of(node : Node) -> String {
  if node.kind == "Button" {
    let raw = str_field(node.fields, "variant")
    if raw == "Secondary" {
      "secondary"
    } else if raw == "Ghost" {
      "ghost"
    } else if raw == "Danger" {
      "danger"
    } else {
      // 空（没写 variant）与 Primary 都归主色；非法拼写到不了这里，闸门先拒。
      "primary"
    }
  } else if node.kind == "ProgressBar" {
    let raw = str_field(node.fields, "tone")
    if raw == "Neutral" {
      "neutral"
    } else if raw == "Warning" {
      "warning"
    } else if raw == "Danger" {
      "danger"
    } else {
      // 空与 Primary 都归主色（= 改动前的蓝）
      "primary"
    }
  } else if node.kind == "Badge" {
    let raw = str_field(node.fields, "tone")
    if raw == "Primary" {
      "primary"
    } else if raw == "Neutral" {
      "neutral"
    } else if raw == "Warning" {
      "warning"
    } else {
      // 空与 Danger 都归红（= 改动前的 #ef4444）
      "danger"
    }
  } else {
    ""
  }
}

///|
fn field_raw(fields : Array[(String, String)], key : String) -> String? {
  for p in fields {
    if p.0 == key {
      return Some(p.1)
    }
  }
  None
}

///|
fn paren_int(raw : String) -> Int? {
  match raw.find("(") {
    None => None
    Some(i) => {
      match raw.find(")") {
        None => None
        Some(j) => {
          if j > i + 1 {
            to_int(raw[i + 1:j].to_owned())
          } else {
            None
          }
        }
      }
    }
  }
}

///|
/// 取长度值：裸整数按 px；Px(n) 按 px；Pct(n) 按可用宽的百分比。
fn dim(fields : Array[(String, String)], key : String, avail : Int) -> Int? {
  match field_raw(fields, key) {
    None => None
    Some(raw) => {
      let v = unquote(raw)
      match to_int(v) {
        Some(n) =>
          if n < 0 {
            Some(0)
          } else {
            Some(n)
          }
        None =>
          match call_name(v) {
            None => None
            Some(name) =>
              if name == "Px" {
                paren_int(v)
              } else if name == "Pct" {
                match paren_int(v) {
                  None => None
                  Some(p) => Some(avail * p / 100)
                }
              } else {
                None
              }
          }
      }
    }
  }
}

///|
/// 布尔字段：`visible: true/false`。默认值由调用方给（`visible` 默认 true）。
fn bool_field(fields : Array[(String, String)], key : String, dflt : Bool) -> Bool {
  match field_raw(fields, key) {
    None => dflt
    Some(raw) => {
      let v = unquote(raw)
      if v == "false" {
        false
      } else if v == "true" {
        true
      } else {
        dflt
      }
    }
  }
}

///|
fn int_field(fields : Array[(String, String)], key : String, dflt : Int) -> Int {
  match field_raw(fields, key) {
    None => dflt
    Some(raw) =>
      match to_int(unquote(raw)) {
        None => dflt
        Some(n) => n
      }
  }
}

///|
fn str_field(fields : Array[(String, String)], key : String) -> String {
  match field_raw(fields, key) {
    None => ""
    Some(raw) => unquote(raw)
  }
}

///|
/// M2-S：字重。`0` = 没写（见 `Box.wt` 的注释）。
fn wt_of(fields : Array[(String, String)]) -> Int {
  int_field(fields, "weight", 0)
}

///|
/// M2-T：`Image.fit` 的声明枚举 → 小写值。**没写 → 空串**（哨兵，E89）：
/// 空串不在 `cover|contain|fill` 域内，所以能区分「没写」与「显式写 cover」。
/// 规范化在这一层做（绘制层只吃小写值，不许持有 `Cover`/`Contain` 这类声明名）。
/// 非法拼写到不了这里（闸门先拒）；落到 else 一律当没写。
fn fit_of(node : Node) -> String {
  if node.kind != "Image" {
    return ""
  }
  let raw = str_field(node.fields, "fit")
  if raw == "Cover" {
    "cover"
  } else if raw == "Contain" {
    "contain"
  } else if raw == "Fill" {
    "fill"
  } else {
    ""
  }
}

///|
/// M2-BM：`Avatar.shape` 的声明枚举 → 小写值。**没写 → 空串**（哨兵，E89）：
/// 空串不在 `circle|rounded|square` 域内，所以能区分「没写」与「显式 Circle」（两者都画椭圆，但盒里可区分）。
/// 只有 Avatar 读它；非法拼写到不了这里（闸门先拒），落到 else 一律当没写。
fn shape_of(node : Node) -> String {
  if node.kind != "Avatar" {
    return ""
  }
  let raw = str_field(node.fields, "shape")
  if raw == "Circle" {
    "circle"
  } else if raw == "Rounded" {
    "rounded"
  } else if raw == "Square" {
    "square"
  } else {
    ""
  }
}

///|
/// M2-T：`Image.radius`（0..128）。**没写 → `-1`**：`0` 是合法值（直角），
/// 拿 0 当哨兵会让「没写」与「要直角」不可区分（E89）。
///
/// M2-Y：`Card.radius` **复用同一个盒字段**。这不是「偷懒合并」——
/// 圆角本来就是一个纯绘制属性、语义完全一致（半径多少），而用户侧拼写都是 `radius`。
/// 合成两个字段只会让 `radius == -1` 要问「是哪个组件的 -1」。
fn radius_of(node : Node) -> Int {
  if node.kind != "Image" && node.kind != "Card" {
    return -1
  }
  int_field(node.fields, "radius", -1)
}

///|
/// M2-Y：`Card.elevation`（0..24）。**没写 → `-1`**（E89：`0` 是合法值「贴平」）。
/// 只在 `Card` 上生效，其余 kind 恒 `-1`——同 `mask` 只 Dialog 有的口径。
fn elev_of(node : Node) -> Int {
  if node.kind != "Card" {
    return -1
  }
  int_field(node.fields, "elevation", -1)
}

///|
/// M2-AA：`Tabs` 变成容器后，**段数 = 真实子节点数**；没有子时才回落到声明值。
///
/// 这条替代了 M2-Z 的「`tabs` 只来自 `count`」。为什么顺序必须是「子数优先」：
/// 有子实体的那天起，「段」是结构，不是数字——`count: 5` 配 3 个子时，
/// 要么相信数字画出 5 格、要么相信结构画出 3 格，两个答案不能同时存在。
/// 闸门用 `E3` 把这种自相矛盾在声明侧拒掉，所以合法的输入里两者必然相等；
/// 这里的「子数优先」只负责一件事：**不写 `count` 也能有段数**。
///
/// 无子时保留 M2-Z 的全部语义（`count` 画 N 个空槽），1.28.0 的像素零回归。
fn tabs_of(nodes : Array[Node], node : Node) -> Int {
  if node.kind != "Tabs" {
    return -1
  }
  let n = kids_of(nodes, node.id).length()
  if n > 0 {
    return n
  }
  int_field(node.fields, "count", -1)
}

///|
/// M2-AA：`Tabs.active`。解析后的最终值：
/// - 没有段（无子且无 `count`）→ `-1`（整条只有基线，与 1.27.0 像素一致）；
/// - 有段、没写 `active` → `0`（有段就总得有一段亮）；
/// - 都写了 → 声明值。
///
/// `active >= 段数` 在这里**不再校验**：闸门 `E3` 已经在声明侧拒掉，
/// 这里写一个钳位分支等于留一块永远不被执行的代码（同 `prog_of` 的口径）。
fn tab_of(nodes : Array[Node], node : Node) -> Int {
  let n = tabs_of(nodes, node)
  if n < 0 {
    return -1
  }
  int_field(node.fields, "active", 0)
}

///|
/// M2-AA：这个节点是不是「某条 `Tabs` 的第 `tab` 段」。
///
/// 段的选中**初值**必须由布局核给（E99）：`mark_selected` 只处理「state 里说了什么」，
/// 而首帧 state 是空的——初值缺了，第一屏就是「一格都不亮」，且要等到点一下才自愈
/// （与 D24「09_tabs 首帧三面板同时出现」同型：错的只有首帧，所有交互用例都绿）。
///
/// 判据口径：只有父是 `Tabs`、父有段、且我的索引 == 父的 `tab` 时才为真。
/// 其余一切情况（顶层、非 Tabs 父、父无段、找不到父）恒 `false`。
fn tab_sel_of(nodes : Array[Node], node : Node) -> Bool {
  let mut pkind = ""
  let mut ptab = -1
  let mut idx = -1
  for n in nodes {
    if n.id == node.parent && node.parent.length() > 0 {
      pkind = n.kind
      ptab = tab_of(nodes, n)
      let mut j = 0
      for c in kids_of(nodes, n.id) {
        if c.id == node.id {
          idx = j
        }
        j = j + 1
      }
    }
  }
  pkind == "Tabs" && ptab >= 0 && idx == ptab
}

///|
/// M2-S：`color` 的原始文本 → `#rrggbb`。解不出来一律空串（回落缺省墨色），
/// 不猜、不编一个颜色出来。
fn ink_of(fields : Array[(String, String)]) -> String {
  match field_raw(fields, "color") {
    None => ""
    Some(raw) => ink_of_raw(raw)
  }
}

///|
fn ink_of_raw(raw : String) -> String {
  let t = raw.trim().to_owned()
  if t.length() == 0 {
    return ""
  }
  if str_starts(t, "Named") {
    match first_quoted(t) {
      Some(name) => named_ink(name)
      None => ""
    }
  } else if str_starts(t, "Rgb(") || str_starts(t, "Rgba(") {
    rgb_ink(t)
  } else if is_quoted(t) {
    let v = unquote(t)
    if v.length() == 7 && str_starts(v, "#") {
      v
    } else {
      ""
    }
  } else {
    ""
  }
}

///|
/// 色表**只有这一份**（E87）。加一个 named 只改这里，两侧绘制都自动跟随。
/// 值对齐绘制层既有常量：`on_surface_variant` = `MUTED_INK`、`error` = `DANGER`。
///
/// 色表**只有这一份**（E87），而且**解析与校验都读它**（M2-V 加严）：
/// `named_ink` 用它出色、`check_file` 用它判「这个名字收不收」。
/// 校验与解析共用一份，才不会出现「闸门更松」的漂移——那种漂移一定朝「写了没反馈」的方向走。
///
/// **M2-S 的教训写在下面，别重犯**：上一版只收语料里出现的两个名字，
/// 理由是「永不执行的分支就是永远没被检验的代码」，于是删掉了 primary 等四条映射。
/// 结果 `Named("primary")` 变得**静默等价于没写**——那是本项目最贵的一类缺陷，
/// 而且是我们自己造的。**覆盖率缺口要用用例补，不许用删功能补**（E92）。
pub fn palette() -> Array[(String, String)] {
  [
    ("primary", "#2563eb"),
    ("on_primary", "#ffffff"),
    ("secondary", "#4f46e5"),
    ("surface", "#ffffff"),
    ("on_surface", "#111827"),
    ("surface_variant", "#eef2ff"),
    ("on_surface_variant", "#6b7280"),
    ("outline", "#cbd5e1"),
    ("error", "#dc2626"),
    ("on_error", "#ffffff"),
    ("danger", "#dc2626"),
    ("warning", "#f59e0b"),
  ]
}

///|
fn named_ink(name : String) -> String {
  for pair in palette() {
    if pair.0 == name {
      return pair.1
    }
  }
  ""
}

///|
/// 这个名字收不收（`check_file` 用）。与 `named_ink` 读同一份 `palette()`。
pub fn is_named_color(name : String) -> Bool {
  for pair in palette() {
    if pair.0 == name {
      return true
    }
  }
  false
}

///|
fn hex2(n : Int) -> String {
  let dg : Array[String] = [
    "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "a", "b", "c", "d", "e", "f",
  ]
  let i = if n < 0 {
    0
  } else if n > 255 {
    255
  } else {
    n
  }
  dg[i / 16] + dg[i % 16]
}

///|
fn str_starts(s : String, p : String) -> Bool {
  s.has_prefix(p)
}

///|
/// 取第一对双引号之间的内容（`Named("error")` → `error`）。
fn first_quoted(s : String) -> String? {
  let mut out = ""
  let mut opened = false
  for c in s {
    if c == '"' {
      if opened {
        return Some(out)
      }
      opened = true
    } else if opened {
      out = out + c.to_string()
    }
  }
  None
}

///|
/// `Rgb(214, 48, 49)` / `Rgba(214, 48, 49, 0.5)` → `#d63031`（取前三通道）。
fn rgb_ink(s : String) -> String {
  let mut inner = ""
  let mut opened = false
  for c in s {
    if c == '(' {
      opened = true
    } else if c == ')' {
      break
    } else if opened {
      inner = inner + c.to_string()
    }
  }
  let parts : Array[String] = inner.split(",").map(fn(p) { p.to_owned().trim().to_owned() }).collect()
  if parts.length() < 3 {
    return ""
  }
  match (to_int(parts[0]), to_int(parts[1]), to_int(parts[2])) {
    (Some(r), Some(g), Some(b)) => "#" + hex2(r) + hex2(g) + hex2(b)
    _ => ""
  }
}

///|
/// 内边距缺省值：Card 16、Dialog 24，其余 0（与 L07 对齐）
fn pad_default(kind : String) -> Int {
  if kind == "Card" {
    16
  } else if kind == "Dialog" {
    24
  } else {
    0
  }
}

///|
fn pad_of(kind : String, fields : Array[(String, String)]) -> Int {
  int_field(fields, "padding", pad_default(kind))
}

///|
/// Dialog 有标题时，标题要占一条高度，子内容从标题下方开始（否则按钮会压住标题）
fn title_h_of(kind : String, fields : Array[(String, String)]) -> Int {
  if kind == "Dialog" && str_field(fields, "title").length() > 0 {
    30
  } else {
    0
  }
}

///|
fn spacing_of(fields : Array[(String, String)]) -> Int {
  int_field(fields, "spacing", 0)
}

///|
fn label_of(fields : Array[(String, String)]) -> String {
  let keys = ["text", "label", "title", "name"]
  for k in keys {
    let v = str_field(fields, k)
    if v.length() > 0 {
      return v
    }
  }
  ""
}

///|
/// TextField 的显示文本：有值显示值，无值显示占位符（此时盒 ph=true，绘制层画灰）。
/// 单独一支而不并进 label_of：`value` 在 Slider/ProgressBar 上是数字，混进去会把滑块的 label 改坏。
/// M2-E：声明了 `secure: true` 的值要在**这里**就掩掉——交给宿主各写一遍必然双后端漂移（见规格卡 §3）。
/// 顺序是「先按码点截断（field_text 的上游已截）、再掩码」；空值走占位符分支，不画点。
fn field_text(fields : Array[(String, String)]) -> (String, Bool) {
  let v = str_field(fields, "value")
  if v != "" {
    // 显示层也要按 max_chars 钳一次：宿主可能直接 with_values 注入超长值（规格卡 §5 第 2 条）。
    // 输入侧（lumen_input）已经截过，这里再截一次不改变任何合法输入的显示。
    let clipped = trunc_chars(v, int_field(fields, "max_chars", 0))
    if str_field(fields, "secure") == "true" {
      (mask_cps(clipped), false)
    } else {
      (clipped, false)
    }
  } else {
    (str_field(fields, "placeholder"), true)
  }
}

///|
/// M2-E/M2-BB 掩码：一个**扩展字素簇**一个 `•`（U+2022）。
/// 按码点会把 `e + U+0301`、国旗、肤色修饰、ZWJ 家庭 emoji 画成多个点（与 max_chars 的簇口径必须一致）。
fn mask_cps(s : String) -> String {
  let mut out = ""
  for _c in grapheme_clusters(s) {
    out = out + "\u{2022}"
  }
  out
}

///|
/// 叶子默认宽度（无 width 字段时）
fn leaf_w(kind : String, fields : Array[(String, String)], avail : Int) -> Int {
  if kind == "Button" {
    120
  } else if kind == "Image" {
    96
  } else if kind == "Badge" {
    24
  } else if kind == "Avatar" {
    int_field(fields, "size", 40)
  } else if kind == "Icon" {
    int_field(fields, "size", 24)
  } else if kind == "Checkbox" || kind == "Switch" {
    140
  } else if kind == "Toast" {
    160
  } else if kind == "TextField" {
    avail
  } else {
    avail
  }
}

///|
/// 叶子默认高度（无 height 字段时）
fn leaf_h(kind : String, fields : Array[(String, String)], avail : Int) -> Int {
  if kind == "Text" {
    let size = int_field(fields, "size", 16)
    let lines = int_field(fields, "max_lines", 1)
    let n = if lines < 1 {
      1
    } else {
      lines
    }
    size * 14 / 10 * n
  } else if kind == "Button" {
    44
  } else if kind == "Image" {
    96
  } else if kind == "Divider" {
    int_field(fields, "thickness", 1)
  } else if kind == "ListTile" {
    // M2-R：有副行才两行高；空串等于没有副行（不写 ≡ 写空串）
    if str_field(fields, "subtitle").length() > 0 {
      64
    } else {
      48
    }
  } else if kind == "Badge" {
    18
  } else if kind == "Avatar" {
    int_field(fields, "size", 40)
  } else if kind == "Icon" {
    int_field(fields, "size", 24)
  } else if kind == "Checkbox" || kind == "Switch" {
    32
  } else if kind == "Slider" || kind == "ProgressBar" {
    32
  } else if kind == "Tabs" {
    40
  } else if kind == "Toast" {
    40
  } else if kind == "TextField" {
    44
  } else {
    avail
  }
}

///|
/// Text 的内在宽度：按字数 × 字号估算（CJK 按 1 em 取上界，宁宽不窄），夹在 [20, 可用宽]。
/// 只在 Row 里生效——纵向容器里 Text 是块级，占满内容区宽。
fn intrinsic_text_w(fields : Array[(String, String)], avail : Int) -> Int {
  let n = label_of(fields).length()
  let size = int_field(fields, "size", 16)
  let w = n * size
  if w < 20 {
    20
  } else if w > avail {
    avail
  } else {
    w
  }
}

///|
fn row_child_size(
  nodes : Array[Node],
  c : Node,
  avail_w : Int,
  avail_h : Int,
) -> (Int, Int) {
  let (w, h) = sizeof(nodes, c, avail_w, avail_h)
  if c.kind == "Text" {
    (intrinsic_text_w(c.fields, avail_w), h)
  } else {
    (w, h)
  }
}

///|
fn kids_of(nodes : Array[Node], pid : String) -> Array[Node] {
  let out : Array[Node] = []
  for n in nodes {
    if n.parent == pid {
      out.push(n)
    }
  }
  out
}

///|
/// 量尺寸：显式 width/height 优先，否则按容器/叶子规则推断（容器递归 sizeof）
fn sizeof(
  nodes : Array[Node],
  node : Node,
  avail_w : Int,
  avail_h : Int,
) -> (Int, Int) {
  let pad = pad_of(node.kind, node.fields)
  let inner_avail_w = if avail_w - 2 * pad > 0 {
    avail_w - 2 * pad
  } else {
    0
  }
  let w = match dim(node.fields, "width", avail_w) {
    Some(v) => v
    None =>
      if node.kind == "Dialog" {
        // B13 Dialog 是覆盖层：宽度受 max_width（缺省 320）约束，不撑满父级
        let cap = int_field(node.fields, "max_width", 320)
        if avail_w < cap { avail_w } else { cap }
      } else if is_container(node.kind) {
        avail_w
      } else {
        leaf_w(node.kind, node.fields, inner_avail_w)
      }
  }
  let h = match dim(node.fields, "height", avail_h) {
    Some(v) => v
    None =>
      // M2-AA：`Tabs` 现在是容器，但它的高度**仍由自己定**（40）。
      // 若走下面的容器分支，高度会变成「子高 + 2*pad」，而子高又是从 40 推出来的
      // ——循环依赖。所以这里必须先截住：容器化不等于「高度交给子」。
      if node.kind == "Tabs" {
        40
      } else if !is_container(node.kind) {
        leaf_h(node.kind, node.fields, avail_h)
      } else {
        let cs = kids_of(nodes, node.id)
        let inner_w = if w - 2 * pad > 0 {
          w - 2 * pad
        } else {
          0
        }
        let sp = spacing_of(node.fields)
        if node.kind == "Row" {
          let mut acc = 0
          for c in cs {
            let (cw, _) = row_child_size(nodes, c, inner_w, avail_h)
            acc = acc + cw
          }
          if cs.length() > 1 {
            acc = acc + sp * (cs.length() - 1)
          }
          // Row 的自动高度取最高子节点，不是宽度累加（曾把宽度加进高度，03 屏被撑到 968）
          let mut mh = 0
          for c in cs {
            let (_, ch) = sizeof(nodes, c, inner_w, avail_h)
            if ch > mh {
              mh = ch
            }
          }
          mh + 2 * pad + title_h_of(node.kind, node.fields)
        } else if node.kind == "Stack" {
          let mut m = 0
          for c in cs {
            let (_, ch) = sizeof(nodes, c, inner_w, avail_h)
            if ch > m {
              m = ch
            }
          }
          m + 2 * pad + title_h_of(node.kind, node.fields)
        } else {
          let mut acc = 0
          for c in cs {
            let (_, ch) = sizeof(nodes, c, inner_w, avail_h)
            acc = acc + ch
          }
          if cs.length() > 1 {
            acc = acc + sp * (cs.length() - 1)
          }
          acc + 2 * pad + title_h_of(node.kind, node.fields)
        }
      }
  }
  (w, h)
}

///|
/// 交叉轴判定：0=靠前(Start/Left/Top) 1=居中 2=靠后(End/Right/Bottom)
fn cross_x(a : String) -> Int {
  if a.contains("Right") || a.contains("End") {
    2
  } else if a.contains("Left") {
    0
  } else if a.contains("Center") {
    1
  } else {
    0
  }
}

///|
fn cross_y(a : String) -> Int {
  if a.contains("Bottom") {
    2
  } else if a.contains("Top") {
    0
  } else if a.contains("Center") {
    1
  } else {
    0
  }
}

///|
/// 入表：给定已定尺寸 (w,h)，把节点与子孙放进绘制序列。
/// 单独拆出来是因为 Row 的子节点尺寸要按内在宽度定，不能再用 sizeof 覆写。
fn emit(
  nodes : Array[Node],
  node : Node,
  x : Int,
  y : Int,
  w : Int,
  h : Int,
  depth : Int,
  out : Array[Box],
) -> Int {
  let ox = int_field(node.fields, "offset_x", 0)
  let oy = int_field(node.fields, "offset_y", 0)
  let fx = x + ox
  let fy = y + oy
  out.push({
    id: node.id,
    kind: node.kind,
    parent: node.parent,
    x: fx,
    y: fy,
    w,
    h,
    depth,
    label: if node.kind == "TextField" {
      let (t, _) = field_text(node.fields)
      t
    } else {
      label_of(node.fields)
    },
    sub: str_field(node.fields, "subtitle"),
    tr: str_field(node.fields, "trailing"),
    ph: node.kind == "TextField" && field_text(node.fields).1,
    sec: node.kind == "TextField" && str_field(node.fields, "secure") == "true",
    tone: tone_of(node),
    en: enabled_of(node),
    ld: loading_of(node),
    role: "",
    val: 0,
    // M2-AR：样式在布局核定（读声明），几何（`barY`/`barH`）留给 `apply_scroll`——
    // 因为它们依赖「内容高」与「偏移」，而这两件事在布局核里都不存在（滚动是视图变换）。
    bar: bar_of(node),
    barY: 0,
    barH: 0,
    fo: false,
    hv: false,
    pr: false,
    shape: shape_of(node),
    on: on_of(node),
    prog: prog_of(node),
    frac: frac_of(node),
    mask: mask_of(node),
    elev: elev_of(node),
    tabs: tabs_of(nodes, node),
    tab: tab_of(nodes, node),
    src: str_field(node.fields, "src"),
    fit: fit_of(node),
    radius: radius_of(node),
    size: int_field(node.fields, "size", 16),
    wt: wt_of(node.fields),
    ink: ink_of(node.fields),
    // M2-AA：段的选中**初值**由布局核给（E99）。其余组件恒 `false`。
    // `mark_selected` 之后按 state 覆盖：state 里点到这一组就完全听 state，没点到就保留初值。
    sel: tab_sel_of(nodes, node),
    vis: true,
    clip: "",
  })
  if is_container(node.kind) {
    let pad = pad_of(node.kind, node.fields)
    let cw = if w - 2 * pad > 0 {
      w - 2 * pad
    } else {
      0
    }
    let th = title_h_of(node.kind, node.fields)
    let ch = if h - 2 * pad - th > 0 {
      h - 2 * pad - th
    } else {
      0
    }
    let cx = fx + pad
    let cy = fy + pad + th
    let cs = kids_of(nodes, node.id)
    let sp = spacing_of(node.fields)
    let al = str_field(node.fields, "align")
    if node.kind == "Tabs" {
      // M2-AA：段 = 真子节点，水平**边界式**等分（E97）。
      // `L(i) = cx + (cw*i)/n` 是整数整除；累加式 `L(i+1) = R(i)` 只在 `cw % n ≠ 0` 时
      // 少 1 像素（A173 钉的就是这个：inner=336、n=5 → 67,67,67,67,68，累加式停在 347）。
      //
      // 子高 = `ch - 4`：底部 4px 留给父盒的基线（2px）与指示条（2px）。
      // 不留这 4px，指示条（最后画）就会被子的底色盖掉——绘制顺序的最后一步等于白做。
      let n = cs.length()
      if n > 0 {
        let th = if ch - 4 > 0 { ch - 4 } else { 0 }
        let mut i = 0
        for c in cs {
          let lx = cx + (cw * i) / n
          let rx = cx + (cw * (i + 1)) / n
          emit(nodes, c, lx, cy, rx - lx, th, depth + 1, out) |> ignore
          i = i + 1
        }
      }
    } else if node.kind == "Row" {
      // M2-U 主轴（水平）：整排按 align 的**水平**成分落位。
      // `cross_x` 就是「取水平成分」（Left→0 / Center→1 / Right→2），主轴只是换个轴问同一个函数。
      // 偏移基准是**内容区**（cx..cx+cw），不是整个盒子。
      // `free` 先夹 0：溢出时 off 恒 0（贴左），绝不产生负偏移把整排推到画布外。
      let mut raw = 0
      let mut cnt = 0
      for c in cs {
        let (cwd0, _chd0) = row_child_size(nodes, c, cw, ch)
        raw = raw + cwd0
        cnt = cnt + 1
      }
      let raw_total = if cnt > 1 {
        raw + sp * (cnt - 1)
      } else {
        raw
      }
      let free = if cw - raw_total > 0 {
        cw - raw_total
      } else {
        0
      }
      let off = free * cross_x(al) / 2
      let mut cursor = cx + off
      for c in cs {
        let (cwd, chd) = row_child_size(nodes, c, cw, ch)
        // 主轴溢出保护（B10）：子宽夹到剩余宽度，宁可被裁也不许把画布撑出去
        let remain = cw - (cursor - cx)
        let cwd_eff = if cwd > remain {
          if remain > 0 {
            remain
          } else {
            0
          }
        } else {
          cwd
        }
        let own_y = str_field(c.fields, "alignment")
        let eff_y = if own_y.length() > 0 {
          own_y
        } else {
          al
        }
        let cyy = if cross_y(eff_y) == 1 {
          cy + (ch - chd) / 2
        } else if cross_y(eff_y) == 2 {
          cy + ch - chd
        } else {
          cy
        }
        emit(nodes, c, cursor, cyy, cwd_eff, chd, depth + 1, out) |> ignore
        cursor = cursor + cwd_eff + sp
      }
    } else if node.kind == "Stack" {
      for c in cs {
        if c.kind == "Dialog" {
          // B13 覆盖层居中：水平与竖直都在父内容区居中，而不是贴左上角
          let (dwd, dhd) = sizeof(nodes, c, cw, ch)
          let dx = cx + (cw - dwd) / 2
          let dy0 = cy + (ch - dhd) / 2
          let dy = if dy0 < cy { cy } else { dy0 }
          emit(nodes, c, dx, dy, dwd, dhd, depth + 1, out) |> ignore
        } else {
          place(nodes, c, cx, cy, cw, ch, depth + 1, out) |> ignore
        }
      }
    } else {
      // M2-U 主轴（竖直）：整列按 align 的**竖直**成分落位（`cross_y` 就是取竖直成分）。
      // 基准同样是内容区（cy..cy+ch，已扣掉 padding 与 title 高）。
      let mut raw = 0
      let mut cnt = 0
      for c in cs {
        let (_cwd0, chd0) = sizeof(nodes, c, cw, ch)
        raw = raw + chd0
        cnt = cnt + 1
      }
      let raw_total = if cnt > 1 {
        raw + sp * (cnt - 1)
      } else {
        raw
      }
      let free = if ch - raw_total > 0 {
        ch - raw_total
      } else {
        0
      }
      let off = free * cross_y(al) / 2
      let mut cursor = cy + off
      for c in cs {
        let (cwd, chd) = sizeof(nodes, c, cw, ch)
        // 子节点自己的 alignment 优先于容器 align（协议 N3：就近原则）
        let own = str_field(c.fields, "alignment")
        let eff = if own.length() > 0 {
          own
        } else {
          al
        }
        let cxx = if cross_x(eff) == 1 {
          cx + (cw - cwd) / 2
        } else if cross_x(eff) == 2 {
          cx + cw - cwd
        } else {
          cx
        }
        emit(nodes, c, cxx, cursor, cwd, chd, depth + 1, out) |> ignore
        cursor = cursor + chd + sp
      }
    }
    // M2-X：`closable` 的 Dialog 在**子节点全部落完之后**追加一个合成盒。
    //
    // 为什么是合成盒而不是「绘制层顺手画个叉」：叉要能被点到，而命中/冒泡/状态覆盖
    // （`mark_view`/`apply_scroll`）全都只认盒。画一个位置对、点不到的叉，
    // 正是本段要消灭的形态（「闸门认、链路不认」的第十例）。
    //
    // 为什么在这里追加、而不是在 `sizeof`/`kids_of` 里当子节点：子节点会参与流式布局，
    // 把 Dialog 的自动高度从 122 撑到 150——那是「副作用式改几何」。合成盒是绝对定位的，
    // Dialog 自身四坐标一个字节都不动（E86 的语义在此成立）。
    //
    // 为什么排在最后：盒表顺序 = 绘制顺序（E94）。排最后才盖得住 Dialog 的后代
    // （05_dialog 的 acts/ok 也压在标题行右端）。
    if node.kind == "Dialog" && str_field(node.fields, "closable") == "true" {
      let cid = node.id + "__close"
      // 用户已经声明了同名 id 就不合成：宁可没有叉，也不许出现两个同 id 的盒
      // （`hit_path` 靠 id 回溯 parent，同 id 两盒会让它走进死循环）。
      let mut taken = false
      for n in nodes {
        if n.id == cid {
          taken = true
        }
      }
      if !taken {
        let cs = 24
        let mut cxp = fx + w - pad - cs
        if cxp < fx + 4 {
          cxp = fx + 4
        }
        let cyp = if th >= cs {
          fy + (th - cs) / 2
        } else {
          fy + 2
        }
        out.push({
          id: cid,
          kind: "Close",
          parent: node.id,
          x: cxp,
          y: cyp,
          w: cs,
          h: cs,
          depth: depth + 1,
          label: "×",
          sub: "",
          tr: "",
          src: "",
          fit: "",
          radius: -1,
          size: 16,
          wt: 0,
          ink: "",
          sel: false,
          vis: true,
          clip: "",
          ph: false,
          sec: false,
          tone: "",
          en: true,
          ld: false,
          role: "",
          val: 0,
          on: false,
          prog: 0,
          frac: 0,
          mask: false,
          elev: -1,
          tabs: -1,
          tab: -1,
          bar: "",
          barY: 0,
          barH: 0,
          fo: false,
          hv: false,
          pr: false,
          shape: "",
        })
      }
    }
  }
  h
}

///|
/// 摆放：先量尺寸，再入表
fn place(
  nodes : Array[Node],
  node : Node,
  x : Int,
  y : Int,
  avail_w : Int,
  avail_h : Int,
  depth : Int,
  out : Array[Box],
) -> Int {
  let (w, h) = sizeof(nodes, node, avail_w, avail_h)
  emit(nodes, node, x, y, w, h, depth, out)
}

///|
/// 入口：把组件表算成绘制序列（父先于子，按 depth 递增）
pub fn layout_screen(nodes : Array[Node]) -> Array[Box] {
  let out : Array[Box] = []
  // 根只有一个来源：显式无父。父级不存在的节点属 E2 延迟挂载，等父到达再上屏，
  // 不能在这种状态下当成根画出来（否则坏输入会画出一堆散块）。
  let roots : Array[Node] = []
  for n in nodes {
    if n.parent == "" {
      roots.push(n)
    }
  }
  for r in roots {
    place(nodes, r, 0, 0, 360, 640, 0, out) |> ignore
  }
  out
}

///|
fn esc(s : String) -> String {
  let mut out = ""
  // M2-BB：按**码点**遍历而不是按 UTF-16 码元切片——`s[i:i+1]` 会把非 BMP 字符
  // （emoji 等代理对）切成两半，盒表 JSON 里那个字就没了（本段新测试暴露）。
  for c in s.iter() {
    let n = c.to_int()
    if n == 34 {
      out = out + "\\\""
    } else if n == 92 {
      out = out + "\\\\"
    } else if n == 10 || n == 13 {
      out = out + " "
    } else {
      out = out + c.to_string()
    }
  }
  out
}

///|
/// 序列化为绘制用 JSON：字段顺序固定，整数不带小数点
pub fn layout_json(boxes : Array[Box]) -> String {
  let mut s = "["
  let mut first = true
  for b in boxes {
    if !first {
      s = s + ","
    }
    first = false
    s = s +
      "{\"id\":\"" +
      esc(b.id) +
      "\",\"kind\":\"" +
      esc(b.kind) +
      "\",\"parent\":\"" +
      esc(b.parent) +
      "\",\"x\":" +
      b.x.to_string() +
      ",\"y\":" +
      b.y.to_string() +
      ",\"w\":" +
      b.w.to_string() +
      ",\"h\":" +
      b.h.to_string() +
      ",\"depth\":" +
      b.depth.to_string() +
      ",\"label\":\"" +
      esc(b.label) +
      "\",\"sub\":\"" +
      esc(b.sub) +
      "\",\"tr\":\"" +
      esc(b.tr) +
      "\",\"src\":\"" +
      esc(b.src) +
      "\",\"fit\":\"" +
      esc(b.fit) +
      "\",\"radius\":" +
      b.radius.to_string() +
      ",\"size\":" +
      b.size.to_string() +
      ",\"wt\":" +
      b.wt.to_string() +
      ",\"ink\":\"" +
      esc(b.ink) +
      "\",\"sel\":" +
      (if b.sel { "true" } else { "false" }) +
      ",\"vis\":" +
      (if b.vis { "true" } else { "false" }) +
      ",\"clip\":\"" +
      esc(b.clip) +
      "\",\"ph\":" +
      (if b.ph { "true" } else { "false" }) +
      ",\"sec\":" +
      (if b.sec { "true" } else { "false" }) +
      ",\"tone\":\"" + esc(b.tone) + "\"" +
      ",\"en\":" +
      (if b.en { "true" } else { "false" }) +
      ",\"on\":" +
      (if b.on { "true" } else { "false" }) +
      ",\"prog\":" +
      b.prog.to_string() +
      ",\"frac\":" +
      b.frac.to_string() +
      ",\"mask\":" +
      (if b.mask { "true" } else { "false" }) +
      ",\"elev\":" +
      b.elev.to_string() +
      ",\"tabs\":" +
      b.tabs.to_string() +
      ",\"tab\":" +
      b.tab.to_string() +
      ",\"ld\":" +
      (if b.ld { "true" } else { "false" }) +
      // M2-AL：第 33/34 字段。`role` 空串 = 不是图表元素（12 屏真语料上恒空）；
      // `val` 按 role 定值（见 struct 上的注释），非图表恒 0。
      // 插在 `ld` 之后而不是更靠前：字段顺序是契约（快照逐字节），改中间等于改写全部盒表。
      ",\"role\":\"" +
      esc(b.role) +
      "\",\"val\":" +
      b.val.to_string() +
      // M2-AR：第 35/36/37 字段（`bar` / `barY` / `barH`）。同样追加在末尾：
      // 字段顺序是契约（`check_api` 逐字段位置断言、`layouts/*.json` 逐字节快照），
      // 插在中间等于改写 12 屏全部盒表，而收益是零。
      ",\"bar\":\"" +
      esc(b.bar) +
      "\",\"barY\":" +
      b.barY.to_string() +
      ",\"barH\":" +
      b.barH.to_string() +
     ",\"fo\":" +
     (if b.fo { "true" } else { "false" }) +
     // M2-BI：第 39 字段 `hv` 接在 fo 之后（纯追加，字段顺序是契约）。
     ",\"hv\":" +
     (if b.hv { "true" } else { "false" }) +
     // M2-BJ：第 40 字段 `pr` 接在 hv 之后（纯追加，字段顺序是契约）。
     ",\"pr\":" +
     (if b.pr { "true" } else { "false" }) +
     // M2-BM：第 41 字段 `shape` 接在 pr 之后（纯追加，字段顺序是契约）。
     ",\"shape\":\"" +
     esc(b.shape) +
     "\"" +
      "}"
  }
  s + "]"
}

///|
/// 从协议文本挂出组件表（坏行整行丢弃，与 check_file 的 fatal 口径一致）。
/// M1-C：不再自己扫一遍文本——直接取 `check_file` 那一趟挂上来的节点。
/// 两份重复的 fatal 判定曾经各自维护，改一处漏一处的风险太高。
pub fn mount_nodes(lines : Array[String]) -> Array[Node] {
  check_file(lines).nodes
}

///|
/// 命中测试（M1-C）：返回点 (x, y) 命中的最内层盒；都没命中给 None。
/// 口径：矩形含左/上边、不含右/下边（半开区间），与 Canvas 铺贴一致。
/// 不返回「最近的盒」——点空就是空。
///
/// M2-X（**E94**）：取舍从「`depth` 更大者赢」改为「**盒表顺序最后一个赢**」。
/// 为什么：两侧绘制层都是按盒表顺序依次铺，后铺的像素盖掉先铺的。用户点下去要命中的是
/// 「他看见的那个像素的主人」，所以命中顺序必须**等于**绘制顺序。
/// `depth` 只描述声明树层级，覆盖层出现时它和「谁盖住谁」必然分裂：05_dialog 的
/// `confirm` 是 `root` 的直接子（depth 1），却盖在 `bg` 的后代 `row1`/`row2`（depth 2）上面。
/// 旧口径把点给了被挡住的行——实测 2px 网格下 5232 个点错，占该屏采样点的相当一部分，
/// 也就是「对话框明明是块不透明的东西，点上去却触发了它后面的卡片」。
pub fn hit_test(boxes : Array[Box], x : Int, y : Int) -> Box? {
  let mut best : Box? = None
  for b in boxes {
    // M2-B：看不见的盒点不到。滚出视口的行几何上还压在屏外那块坐标上，
    // 不跳过它，滚到顶时点屏幕上方的空白会命中一个早已滚走的列表项。
    if b.vis {
      // 半行压在视口边上的，只算视口里那一截：
      // 不按 clip 裁命中矩形，滚出来的半行会「压住」下面的兄弟盒（B07 就是这么抓到的）。
      let mut x0 = b.x
      let mut y0 = b.y
      let mut x1 = b.x + b.w
      let mut y1 = b.y + b.h
      if b.clip != "" {
        for a in boxes {
          if a.id == b.clip {
            if a.x > x0 {
              x0 = a.x
            }
            if a.y > y0 {
              y0 = a.y
            }
            if a.x + a.w < x1 {
              x1 = a.x + a.w
            }
            if a.y + a.h < y1 {
              y1 = a.y + a.h
            }
          }
        }
      }
      let inside = x >= x0 && x < x1 && y >= y0 && y < y1
      // M2-X：只要命中就覆盖——盒表顺序就是绘制顺序，最后铺的赢（E94）。
      if inside {
        best = Some(b)
      }
    }
  }
  best
}

///|
/// 命中链：从根到命中的盒，按**声明的 parent** 回溯，供页面做事件冒泡。
/// 不能用「矩形包含」推祖先：兄弟盒重叠时会把并列的兄弟错认成祖先
/// （05_dialog 的 row2 y=72..120 与按钮 y=61..105 重叠，实测按包含推出
/// `root/bg/confirm/row2/acts/ok` 这条假链，被 check_api 抓红）。
pub fn hit_path(boxes : Array[Box], x : Int, y : Int) -> Array[String] {
  let out : Array[String] = []
  match hit_test(boxes, x, y) {
    None => ()
    Some(h) => {
      let chain : Array[String] = []
      let mut cur_id = h.id
      let mut alive = true
      while alive && chain.length() <= h.depth {
        chain.push(cur_id)
        let mut pid = ""
        let mut found = false
        for b in boxes {
          if b.id == cur_id {
            pid = b.parent
            found = true
          }
        }
        if found && pid != "" {
          cur_id = pid
        } else {
          alive = false
        }
      }
      // 上面得到「命中 → 根」，翻过来才是冒泡顺序
      let mut i = chain.length() - 1
      while i >= 0 {
        out.push(chain[i])
        i = i - 1
      }
    }
  }
  out
}






///|
/// M2-A：把选中态标到盒上。布局是纯几何，选中是视图属性，
/// 混进 emit 会让每一层递归都多背一个参数；事后一遍过更简单，也不会算出不同几何。
///|
/// M2-L：视图属性的**唯一收口**。`sel` 与 `on` 都是「几何之外、由 state 决定」的视图位，
/// 分散到七处调用点去各套一次，早晚会漏掉一处（`mark_selected` 当年就是这么漏过 `on` 的）。
/// 所以收成一个函数，所有出盒表的地方只许调它。
pub fn mark_view(
  boxes : Array[Box],
  selected : Array[String],
  checked : Array[String],
  disabled : Array[String],
) -> Array[Box] {
  mark_enabled(mark_checked(mark_selected(boxes, selected), checked), disabled)
}

///|
/// M2-L：`Box.on` 的唯一真相是 state 的 `checked` 集合，**不再直接读声明**。
///
/// M2-K 把 `on` 写成 `on_of(node)`（直接读 `checked: true` / `on: true`），那让首帧对了，
/// 但让「点一下」在结构上无处落脚：state 里没有任何东西能表达「我把它关了」，
/// 于是 `Box.on` 永远是声明值。这和 M2-G 之前的 `selected` 是同一个病，
/// 当时（M2-I）的结论是「声明折进 state，state 成为唯一真相」，`mark_selected` 就是覆盖语义。
/// 这里照同一条路走：`on_of` 从此只服务 `init_checked`，盒表由本函数覆盖。
///
/// 非 `Checkbox`/`Switch` 恒 false：它们在 `checked` 集合里出现也当没看见
/// （集合是宿主的运行态数据，可能脏，库不替它猜语义）。
pub fn mark_checked(boxes : Array[Box], checked : Array[String]) -> Array[Box] {
  let out : Array[Box] = []
  for b in boxes {
    let mut on = false
    if b.kind == "Checkbox" || b.kind == "Switch" {
      on = in_list_of(checked, b.id)
    }
    out.push({
      id: b.id,
      kind: b.kind,
      parent: b.parent,
      x: b.x,
      y: b.y,
      w: b.w,
      h: b.h,
      depth: b.depth,
      label: b.label,
      sub: b.sub,
      tr: b.tr,
      src: b.src,
      fit: b.fit,
      radius: b.radius,
      size: b.size,
      wt: b.wt,
      ink: b.ink,
      sel: b.sel,
      vis: b.vis,
      clip: b.clip,
      ph: b.ph,
      sec: b.sec,
      tone: b.tone,
      en: b.en,
      ld: b.ld,
      role: b.role,
      val: b.val,
      on,
      prog: b.prog,
      frac: b.frac,
      mask: b.mask,
      elev: b.elev,
      tabs: b.tabs,
      tab: b.tab,
      bar: b.bar,
      barY: b.barY,
      barH: b.barH,
      fo: b.fo,
      hv: b.hv,
      pr: b.pr,
      shape: b.shape,
    })
  }
  out
}

///|
/// M2-M：`Box.en` 的**唯一真相**是 state 的 `disabled` 集合，不再直接读声明。
///
/// 覆盖语义：命中集合 → `en = false`；不在集合 → `en = true`（**不是**「保持声明」）。
/// 这一点是必须的：「勾选同意 → 提交可用」要求宿主能把按钮**打开**，
/// 若「不在集合」保持声明值（`enabled: false`），宿主就永远解不开——实验实测过。
/// 代价：声明 `enabled: false` 的初值必须由 `init_disabled` 折进 state，否则首帧会变可用。
///
/// 范围：只对 `Button`/`Checkbox`/`Switch` 生效；其余组件恒 `true`
/// （集合里出现别的 id 当没看见——集合是宿主的运行态数据，可能脏）。
pub fn mark_enabled(boxes : Array[Box], disabled : Array[String]) -> Array[Box] {
  let out : Array[Box] = []
  for b in boxes {
    let mut en = true
    if b.kind == "Button" || b.kind == "Checkbox" || b.kind == "Switch" {
      en = !in_list_of(disabled, b.id)
    }
    out.push({
      id: b.id,
      kind: b.kind,
      parent: b.parent,
      x: b.x,
      y: b.y,
      w: b.w,
      h: b.h,
      depth: b.depth,
      label: b.label,
      sub: b.sub,
      tr: b.tr,
      src: b.src,
      fit: b.fit,
      radius: b.radius,
      size: b.size,
      wt: b.wt,
      ink: b.ink,
      sel: b.sel,
      vis: b.vis,
      clip: b.clip,
      ph: b.ph,
      sec: b.sec,
      tone: b.tone,
      en,
      ld: b.ld,
      role: b.role,
      val: b.val,
      on: b.on,
      prog: b.prog,
      frac: b.frac,
      mask: b.mask,
      elev: b.elev,
      tabs: b.tabs,
      tab: b.tab,
      bar: b.bar,
      barY: b.barY,
      barH: b.barH,
      fo: b.fo,
      hv: b.hv,
      pr: b.pr,
      shape: b.shape,
    })
  }
  out
}

///|
/// `in_list` 的超集：接受 `Array[String]` 与 id 比较。放在 layout.mbt 是为了
/// `mark_checked` 不依赖 event.mbt 的私有函数（包内可见也算耦合，方向要单向）。
fn in_list_of(xs : Array[String], s : String) -> Bool {
  for x in xs {
    if x == s {
      return true
    }
  }
  false
}

///|
pub fn mark_selected(boxes : Array[Box], selected : Array[String]) -> Array[Box] {
  let out : Array[Box] = []
  for b in boxes {
    let mut hit = false
    for s in selected {
      if s == b.id {
        hit = true
      }
    }
    // M2-AA：`sel` 现在有**初值**了（Tabs 的段），所以「state 里没提到这一组」时不能一律置 false，
    // 否则首帧刚由布局核点亮的段会被这一趟擦掉。规则：
    //   - state 里有**本盒同父**的任一 id → 这一组完全听 state（`hit`）；
    //   - 否则保留初值（非 Tabs 子的初值恒 false，行为与 1.28.0 逐字节相同）。
    // `hit == true` 时 `touched` 必然为 true（自己就在 selected 里），所以这条规则不会漏判。
    let mut touched = false
    if b.parent.length() > 0 && selected.length() > 0 {
      for b2 in boxes {
        if b2.parent == b.parent {
          for s in selected {
            if s == b2.id {
              touched = true
            }
          }
        }
      }
    }
    out.push({
      id: b.id,
      kind: b.kind,
      parent: b.parent,
      x: b.x,
      y: b.y,
      w: b.w,
      h: b.h,
      depth: b.depth,
      label: b.label,
      sub: b.sub,
      tr: b.tr,
      src: b.src,
      fit: b.fit,
      radius: b.radius,
      size: b.size,
      wt: b.wt,
      ink: b.ink,
      // M2-AA：见上方 `touched` 的说明——没点到这一组就保留布局核给的初值。
      sel: if touched { hit } else { b.sel },
      vis: b.vis,
      clip: b.clip,
      ph: b.ph,
      sec: b.sec,
    tone: b.tone,
    en: b.en,
    ld: b.ld,
    role: b.role,
    val: b.val,
    on: b.on,
    prog: b.prog,
    frac: b.frac,
      mask: b.mask,
      elev: b.elev,
      tabs: b.tabs,
      tab: b.tab,
      bar: b.bar,
      barY: b.barY,
      barH: b.barH,
      fo: b.fo,
      hv: b.hv,
      pr: b.pr,
      shape: b.shape,
    })
  }
  out
}

///|
/// M2-BE：把焦点标到盒上（第 38 字段 `fo`）。
/// 口径与语义树 `focused` 完全一致：只有 `focus` 恰好是可聚焦节点（semantics actions 非空）时，
/// 该 id 的盒 fo=true；无效/已不可聚焦的焦点一个都不标。只改 `fo`，不改几何/其他字段。
pub fn mark_focus(nodes : Array[Node], boxes : Array[Box], focus : String) -> Array[Box] {
  let mut ok = false
  if focus != "" {
    for n in sem_from_boxes(nodes, boxes, "") {
      if n.id == focus && n.actions.length() > 0 {
        ok = true
      }
    }
  }
  let out : Array[Box] = []
  for b in boxes {
    out.push({
      id: b.id,
      kind: b.kind,
      parent: b.parent,
      x: b.x,
      y: b.y,
      w: b.w,
      h: b.h,
      depth: b.depth,
      label: b.label,
      sub: b.sub,
      tr: b.tr,
      src: b.src,
      fit: b.fit,
      radius: b.radius,
      size: b.size,
      wt: b.wt,
      ink: b.ink,
      sel: b.sel,
      vis: b.vis,
      clip: b.clip,
      ph: b.ph,
      sec: b.sec,
      tone: b.tone,
      en: b.en,
      on: b.on,
      prog: b.prog,
      frac: b.frac,
      mask: b.mask,
      elev: b.elev,
      tabs: b.tabs,
      tab: b.tab,
      ld: b.ld,
      role: b.role,
      val: b.val,
      bar: b.bar,
      barY: b.barY,
      barH: b.barH,
      fo: ok && b.id == focus,
      hv: b.hv,
      pr: b.pr,
      shape: b.shape,
    })
  }
  out
}

///|
/// M2-BI：把悬停标到盒上（第 39 字段 `hv`）。
/// 口径与 `mark_focus` 完全一致（同一份 `sem_from_boxes` 真源）：只有 `hover` 恰好是可悬停节点
/// （语义 actions 非空）时，该 id 的盒 hv=true；无效/已不可悬停/被隐藏的 hover 一个都不标。
/// 只改 `hv`，不改几何/其他字段。
pub fn mark_hover(nodes : Array[Node], boxes : Array[Box], hover : String) -> Array[Box] {
  let mut ok = false
  if hover != "" {
    for n in sem_from_boxes(nodes, boxes, "") {
      if n.id == hover && n.actions.length() > 0 {
        ok = true
      }
    }
  }
  let out : Array[Box] = []
  for b in boxes {
    out.push({
      id: b.id,
      kind: b.kind,
      parent: b.parent,
      x: b.x,
      y: b.y,
      w: b.w,
      h: b.h,
      depth: b.depth,
      label: b.label,
      sub: b.sub,
      tr: b.tr,
      src: b.src,
      fit: b.fit,
      radius: b.radius,
      size: b.size,
      wt: b.wt,
      ink: b.ink,
      sel: b.sel,
      vis: b.vis,
      clip: b.clip,
      ph: b.ph,
      sec: b.sec,
      tone: b.tone,
      en: b.en,
      on: b.on,
      prog: b.prog,
      frac: b.frac,
      mask: b.mask,
      elev: b.elev,
      tabs: b.tabs,
      tab: b.tab,
      ld: b.ld,
      role: b.role,
      val: b.val,
      bar: b.bar,
      barY: b.barY,
      barH: b.barH,
      fo: b.fo,
      hv: ok && b.id == hover,
      pr: b.pr,
      shape: b.shape,
    })
  }
  out
}


///|
/// M2-BJ：把按下标到盒上（第 40 字段 `pr`）。
/// 口径与 `mark_hover`/`mark_focus` 完全一致（同一份 `sem_from_boxes` 真源）：只有 `press` 恰好是可按下节点
/// （语义 actions 非空）时，该 id 的盒 pr=true；无效/已不可按下/被隐藏的 press 一个都不标。
/// 只改 `pr`，不改几何/其他字段。
pub fn mark_press(nodes : Array[Node], boxes : Array[Box], press : String) -> Array[Box] {
  let mut ok = false
  if press != "" {
    for n in sem_from_boxes(nodes, boxes, "") {
      if n.id == press && n.actions.length() > 0 {
        ok = true
      }
    }
  }
  let out : Array[Box] = []
  for b in boxes {
    out.push({
      id: b.id,
      kind: b.kind,
      parent: b.parent,
      x: b.x,
      y: b.y,
      w: b.w,
      h: b.h,
      depth: b.depth,
      label: b.label,
      sub: b.sub,
      tr: b.tr,
      src: b.src,
      fit: b.fit,
      radius: b.radius,
      size: b.size,
      wt: b.wt,
      ink: b.ink,
      sel: b.sel,
      vis: b.vis,
      clip: b.clip,
      ph: b.ph,
      sec: b.sec,
      tone: b.tone,
      en: b.en,
      on: b.on,
      prog: b.prog,
      frac: b.frac,
      mask: b.mask,
      elev: b.elev,
      tabs: b.tabs,
      tab: b.tab,
      ld: b.ld,
      role: b.role,
      val: b.val,
      bar: b.bar,
      barY: b.barY,
      barH: b.barH,
      fo: b.fo,
      hv: b.hv,
      pr: ok && b.id == press,
      shape: b.shape,
    })
  }
  out
}
