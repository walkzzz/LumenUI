/// M1-A/M1-B 调用面：把布局核包成可被 JavaScript 直接调用的函数。
/// M0-D 的 `console.log` 通道是临时办法；有导出符号才算库。
///
/// 导出契约（构建会生成 `api.d.ts`；版本号与 `schema/api-contract.json` 对齐）：
///   lumen_version()      -> "1.3.0"
///   lumen_render(source) -> {version, mounted, rejected, deferred, boxes:[...], diags:[...]}
///   lumen_layout(source) -> 盒表 JSON 数组（保留给只需要几何的宿主）
///   lumen_check(source)  -> {mounted, rejected, deferred, diags:[...]}
///   lumen_corpus()       -> [{"name":"01_login","source":"...\n..."}]
///   lumen_hittest(source, x, y) -> {hit, id, kind, depth, path:[...]}  （M1-C）
///   lumen_dispatch(source, state, x, y) -> {hit,id,kind,handler,action,handled,blocked,state,boxes:[...]}（M1-D；M2-J 加 blocked）
///   lumen_input(source, state, target, text) -> {handled,target,text,state,boxes:[...]}（M2-C）
///   lumen_semantics(source, state) -> {version, nodes:[{id,role,parent,label,value,x,y,w,h,disabled,checked,selected,busy,focused,actions}]}（M2-BC/M2-BD）
///   lumen_key(source, state, key) -> {handled,key,focus,state,boxes:[...]}（M2-BD）

/// 调用面版本：宿主用它判断产物新旧；改动导出签名或 JSON 形状必须提升。
/// 1.28.0（M2-Z）：`boxes` 的第 30/31 字段 `tabs` / `tab`（`Tabs.count` / `Tabs.active`），
/// 且诊断集新增 **`E3`**（跨字段约束，本段只在 `Tabs` 上生效）。
/// 加错误码比加字段更容易被旧宿主忽略——旧宿主见到不认识的 `code: "E3"` 若只当普通诊断
/// 打印、却仍把该行挂上去，就会画出一条「active 越界」的 Tabs。所以这条提升不只是例行。
///
/// 1.29.0（M2-AA）：`Tabs` 由叶子变**容器**——段是真子节点（子盒自带 `label` 与 `sel`）。
/// **一个盒字段都没加**（E86）。但这条对宿主不是纯加法，所以必须升版：
///   1. 同样是 `Tabs`，以前子节点被**静默丢弃**，现在会挂上去并占据等分段位
///      ——旧宿主若假设「Tabs 下面不会有盒」，它的盒序/点击树会变；
///   2. `Tabs.count` 语义收窄：有子时写了必须等于子数，否则 `E3`（以前任意值都收）；
///   3. `Tabs.active` 收窄为**初值**：现在它会被布局核派生成第 active 段的 `sel`，
///      而 `state.selected` 仍可覆盖（同父被 state 触碰后完全听 state）。
/// 1.32.0（M2-AI）：`Button.loading` 由「闸门认、没人搬」（缺陷 D95）变**真参与**。
/// 三件事，宿主要听清的只有第三件：
///   1. 盒表第 32 个字段 `ld`（Bool，接在 `tab` 之后；非 `Button` 恒 false）。纯加法——
///      多一个键，旧宿主按名取字段，不会因为末尾多一个键而错位；
///   2. `ld == true` 与 `en == false` **同一出口**：命中链上第一个不能点的盒就吞掉点击，
///      `blocked=true / handled=false / handler="" / action="" / state` 逐字节不变
///      ——**`Dispatch` 没有新增字段**，宿主已有的 `blocked` 分支不用改一行；
///   3. 视觉：`ld && en` 的按钮不再画 label，改画一条 3/4 弧（白、线宽 2、12 点起顺时针 270°、
///      缺口在左上）；`en == false` **优先**于 `ld`（两者同时为真画禁用外观）。
///      **几何不变**：`sizeof` 不读 `loading`，`w/h/x/y` 与不写时逐字节相同（E86）。
/// 为什么 `ld` 不随 state 变：`loading` 是**页面数据**，不是交互结果——`UiState` 里没有对应段，
/// 也没有 `setloading:` 动作（要关掉得新增动词 + 一轮契约，本版不做）。这与 `en` 是**关键差别**：
/// `en` 会被 `disabled` 段覆盖，`ld` 没有。
/// 1.33.0（M2-AL）：**图表**以独立入口进来，不以 DSL 组件进来。
/// 新导出 `lumen_chart(spec) -> {version, boxes, diags}`，产物是与 `lumen_render` **逐字段相同**的
/// 34 字段盒表（`kind` 恒 `"Chart"`，第 33/34 字段 `role`/`val`）。三件事：
///   1. 盒字段 32 → 34（纯加法：`role` 在 12 屏真语料上恒空串、`val` 恒 0，旧宿主不会错位）；
///   2. `Chart` **不是** DSL kind——`schema/lumen-schema.json` 的 `components` 里没有它，
///      页面写 `Chart { … }` 仍被拒；`check_api` 断言这件事，否则「图表」会悄悄长成第二个组件体系；
///   3. 新错误码 `E4`（8 → 9）：spec 不合法就**整份拒**（`boxes: []`），不画半张图——
///      半张图的柱高比例仍然成立，像素判据会全绿（规格卡 §D3 的反面）。
/// `dispatchRules` 仍 49：图表的盒不进 dispatch 链（没有 handler、没有 `on_tap`）。
/// 1.36.0（M2-BB）：**字数单位从「码点」升级为「扩展字素簇的常用子集」**（借 CUI 的文本硬化）。
/// `max_chars` 与 `secure` 掩码都按簇计数：ZWJ 家庭 emoji / 肤色修饰 / 国旗对 / 组合音标 / CRLF 各算
/// 1 个字，不再被拆成多个字/多个点；单码点簇逐字节不变，导出/盒字段/规则/错误码/12 屏语料全部不变
/// （只改 input 的计数口径，所以升 minor 1.35.0 → 1.36.0）。
/// 1.37.0（M2-BC）：**语义树投影**——新导出 `lumen_semantics(source, state)`（借 CUI 的 `SemanticsNode`）。
/// 它是盒表的**有损投影**（不是第二套几何/状态/动作表）：只输出 vis=true 且 role 非空的盒，
/// 子节点的 parent 折到最近入树祖先；role/label/value/bounds/disabled/checked/selected/busy/actions
/// 全部从同一 state 下与 `lumen_dispatch` 同一趟流水线的盒表派生。**盒字段仍 37、`dispatchRules` 仍 49、
/// 错误码仍 10、12 屏语料不变**；导出 11 → **12**（只加这一个）。为什么必须升 minor：新导出是新调用面，
/// 旧宿主虽不受影响，但「契约说了哪些导出」变了。
/// 1.38.0（M2-BD）：**焦点片段与键盘路由**（借 CUI 的焦点片段/无坐标键盘事件）——新导出
/// `lumen_key(source, state, key)`（13 导出）：状态串新增 `focus=<id>` 段（v7，排在 drag 之后；
/// 旧串不含 focus 时逐字节不变）；Tab/Shift+Tab 在「可聚焦 == 语义 actions 非空」的盒表顺序里
/// 环绕移焦，Enter/Space 按 id 激活（与 dispatch 同一套本体 toggle/select → on_change → on_tap，
/// Close 读父 on_close，但不走坐标）；`lumen_semantics` 的节点加第 15 字段 `focused`（仅可聚焦节点
/// 可为真）。**盒仍 37 字段 / `dispatchRules` 仍 49 / 错误码仍 10 / 12 屏语料不变**（焦点不改几何、
/// 不改像素）；`renderShape.state` 文案升到 v7；新增 `keyShape` + `keyRules`。
/// 1.39.0（M2-BE）：**焦点环落地**——第 38 个盒字段 `fo`（Bool，末尾；仅焦点恰好落在可聚焦盒上
/// 为 true，与语义树 `focused` 同口径；焦点不改几何）；`render`/`dispatch`/`input`/`key` 的盒表都标；
/// 两个绘制后端画 2 逻辑像素 INK 内描边焦点环（盒/选中环之后、后置层之前，受同一 clip 链约束）。
/// 导出仍 13、盒 37→**38** 字段、`dispatchRules` 49、错误码 10、12 屏语料不变。
/// 1.40.0（M2-BF）：**模态焦点圈 + Escape**（借 CUI 的 Overlay 焦点作用域）——只改 `lumen_key`
/// 的可观察行为（盒仍 38 字段 / 语义仍 15 字段 / 导出仍 13 / `dispatchRules` 仍 49 / 错误码 10 /
/// 12 屏语料不变）：(1) 当前屏存在可见且 `mask=true` 的 Dialog 时取盒表最后一个为作用域，
/// Tab/Shift+Tab 只在其祖先链子树里环绕（作用域内无可聚焦 → handled=false、focus 清空；
/// 焦点在作用域外按无效清掉）；(2) `Escape`：该模态 Dialog 的 `on_close` 非空 → 与 Close 盒同一个
/// `apply_action`（多步原子），成功 handled=true 且焦点清空；无模态 / `on_close` 空 / 动作走不通 →
/// handled=false、不改焦点；(3) 无模态的屏与 1.39.0 逐字节相同。`keyRules` 8 → **9**（新增 Escape 条）。
/// 1.41.0（M2-BG）：**方向键焦点导航**（`lumen_key` 认 `ArrowUp`/`ArrowDown`/`ArrowLeft`/`ArrowRight`）——
/// 从当前焦点盒按方向在作用域内做空间选焦：候选 = 作用域内可聚焦节点（不含自身），方向用盒中心
/// 严格越界过滤，打分 `主轴距离 + 2×垂直偏差` 取最小（并列取垂直偏差小者，再并列取盒表顺序靠前者）；
/// 无当前焦点或无合格候选 → handled=false、不改焦点（无环绕）。盒仍 38 字段 / 语义 15 字段 / 导出 13 /
/// `dispatchRules` 49 / 错误码 10 / 12 屏不变；零像素变化。`keyRules` 9 → **10**（新增方向键条）。
/// 1.42.0（M2-BI）：**悬停态（hover）**——状态串新增 `hover=<id>` 段（v8，单 id；与 focus 同族：
/// 只认精确键名、逗号列表拆、先到者赢；库不归一该段、原样保留在 unknown 里）。盒表末尾追加第 39
/// 字段 `hv`（Bool，仅 hover id 恰好落在**可悬停**盒上为 true；可悬停 == 可聚焦 == 语义 actions 非空，
/// 单一真源 `sem_from_boxes`；无效/禁用/加载中/不可交互的 hover 不虚报）；`render`/`dispatch`/`input`/`key`
/// 的盒表都标；悬停不改几何（E86）。两个绘制后端画 1 逻辑像素 `#94a3b8` 内描边悬停环
/// （盒/选中环之后、焦点环之前，受同一 clip 链约束）。导出仍 13、盒 38 → **39** 字段、语义仍 15 字段、
/// `dispatchRules` 49 → **51**（新增 hover 两条）、错误码 10、12 屏语料不变；`keyRules` 仍 10。
/// 1.43.0（M2-BJ）：**按下态（press）**——状态串新增 `press=<id>` 段（v9，单 id；与 focus/hover 同族：
/// 只认精确键名、逗号列表拆、先到者赢；库不归一该段、原样保留在 unknown 里）。盒表末尾追加第 40
/// 字段 `pr`（Bool，仅 press id 恰好落在**可按下**盒上为 true；可按下 == 可悬停 == 可聚焦 == 语义 actions 非空，
/// 单一真源 `sem_from_boxes`；无效/禁用/加载中/不可交互的 press 不虚报）；`render`/`dispatch`/`input`/`key`
/// 的盒表都标；按下不改几何（E86）也不改 `fo`/`hv`。两个绘制后端画 2 逻辑像素 `#475569` 内描边按下环
/// （悬停环之后、焦点环之前，受同一 clip 链约束）。导出仍 13、盒 39 → **40** 字段、语义仍 15 字段、
/// `dispatchRules` 51 → **53**（新增 press 两条）、错误码 10、12 屏语料不变；`keyRules` 仍 10。
/// 1.44.0（M2-BL）：**图形件颜色落地**——`Divider.color` / `Icon.color` 由 `Box.ink` 投影到两侧绘制：
/// 显式 `color`（`Named`/`Rgb`/`#rrggbb`）经既有唯一色表折成 `#rrggbb` 后，canvas 与 Pillow 都按它画
/// （Divider 线 / Icon 占位底色）；没写 `color` 时保持既有回退色（JS LINE / Pillow BORDER / MUTED）。
/// 几何/状态/语义/命中/键盘不变；盒仍 40 字段、`dispatchRules` 仍 53、`keyRules` 10、导出 13、语义 15、错误码 10、12 屏不变。
/// 1.45.0（M2-BM）：**Avatar.shape 落地**——第 41 个盒字段 `shape`（String，末尾追加在 `pr` 之后）：
/// `Avatar.shape`（Circle/Rounded/Square）由库侧折成小写 `circle|rounded|square`，**空串 = 没写**（缺省=既有椭圆，E89）；
/// 只有 Avatar 有值，其余 kind 恒空串。两侧绘制读 `shape` 画三态：Circle/不写=椭圆、Rounded=8 逻辑像素圆角矩形
/// （钳到 min(w,h)/2）、Square=直角矩形（均填 MUTED）。**只加纯绘制盒字段**：盒 40 → 41 字段、`dispatchRules` 仍 53
/// （第 37 条补 Avatar.shape 说明）、`keyRules` 10、导出 13、语义 15、错误码 10、12 屏不变；几何/状态/命中/焦点/键盘零改动。
const API_VERSION : String = "1.45.0"

fn split_lines(src : String) -> Array[String] {
  let out : Array[String] = []
  for part in src.split("\n") {
    if part.length() > 0 {
      out.push(part.to_owned())
    }
  }
  out
}

fn jesc(s : String) -> String {
  let mut out = ""
  for c in s {
    let n = c.to_int()
    if n == 34 {
      out = out + "\\\""
    } else if n == 92 {
      out = out + "\\\\"
    } else if n == 10 {
      out = out + "\\n"
    } else if n == 13 {
      out = out + "\\r"
    } else if n == 9 {
      out = out + "\\t"
    } else {
      out = out + c.to_string()
    }
  }
  out
}

/// 诊断数组的 JSON 片段（空数组给 `[]`，不省略字段）
fn diags_json(diags : Array[@lib.Diag]) -> String {
  let mut out = ""
  let mut first = true
  for d in diags {
    if !first {
      out = out + ","
    }
    first = false
    out = out +
      "{\"code\":\"" + jesc(d.code) + "\",\"line\":" + d.line.to_string() +
      ",\"msg\":\"" + jesc(d.msg) + "\"}"
  }
  "[" + out + "]"
}

/// 版本号：宿主先问一次，比对 `schema/api-contract.json` 再决定是否使用。
#export_name("lumen_version")
pub fn lumen_version() -> String {
  API_VERSION
}

/// 主调用：一次拿齐「几何 + 诊断 + 版本」，省掉宿主两次跨界。
/// M1-C：只解析一趟——`check_file` 的结论里就带着挂上来的节点，
/// 几何与诊断因此必然同源，不会再出现「诊断说 A、几何按 B 画」。
#export_name("lumen_render")
pub fn lumen_render(source : String) -> String {
  let r = @lib.check_file(split_lines(source))
  // M2-B：无状态调用也要过一遍 apply_scroll(=无偏移)，否则 vis/clip 不会算。
  // 视口外仍然 `vis=false`（10_feed 未滚动时第 6 行就在视口外），这是「看得见」的口径，不是错误。
  // M2-C：无状态调用也要注入一遍（空值表 = 用声明里的初始 value，text_from 显示空）
  // M2-G：`visible:false` 折成初态 hidden，**并把该初态作为 `state` 一起回给宿主**——
  // 宿主若不把它递回 dispatch，第一次点击就会把「初始不可见」全放出来（初态与运行态不同源）。
  let st0 = @lib.init_state(r.nodes)
  let boxes = @lib.mark_view(@lib.apply_scroll(@lib.layout_screen(@lib.with_values(@lib.filter_hidden(r.nodes, st0.hidden), [])), []), st0.selected, st0.checked, st0.disabled)
  "{\"version\":\"" + API_VERSION + "\",\"mounted\":" + r.mounted.to_string() +
  ",\"rejected\":" + r.rejected.to_string() + ",\"deferred\":" +
  r.deferred.to_string() + ",\"state\":\"" + jesc(@lib.encode_state(st0)) +
  "\",\"boxes\":" + @lib.layout_json(boxes) +
  ",\"diags\":" + diags_json(r.diags) + "}"
}

/// 传一段 Lumen 源码（多行），返回盒表 JSON（只要几何的宿主用这个）。
#export_name("lumen_layout")
pub fn lumen_layout(source : String) -> String {
  let nodes = @lib.mount_nodes(split_lines(source))
  let st0 = @lib.init_state(nodes)
  let boxes = @lib.mark_view(@lib.apply_scroll(@lib.layout_screen(@lib.with_values(@lib.filter_hidden(nodes, st0.hidden), [])), []), st0.selected, st0.checked, st0.disabled)
  @lib.layout_json(boxes)
}

/// 传一段源码，返回语法闸门的判定（不布局）。
#export_name("lumen_check")
pub fn lumen_check(source : String) -> String {
  let r = @lib.check_file(split_lines(source))
  "{\"mounted\":" + r.mounted.to_string() + ",\"rejected\":" +
  r.rejected.to_string() + ",\"deferred\":" + r.deferred.to_string() +
  ",\"diags\":" + diags_json(r.diags) + "}"
}

/// 命中测试（M1-C）：点在哪、命中最内层哪个盒、冒泡链是什么。
/// 点空白如实回 `hit:false` —— 不返回「最近的盒」。
#export_name("lumen_hittest")
pub fn lumen_hittest(source : String, x : Int, y : Int) -> String {
  let r = @lib.check_file(split_lines(source))
  // 命中必须和渲染看同一份几何：过 apply_scroll，否则半行没有 clip，会压住下面的兄弟盒。
  // M2-G：与 render 同源——`visible:false` 的节点不参与命中（否则「看不见却能点」）。
  let st0 = @lib.init_state(r.nodes)
  let boxes = @lib.mark_view(@lib.apply_scroll(@lib.layout_screen(@lib.with_values(@lib.filter_hidden(r.nodes, st0.hidden), [])), []), st0.selected, st0.checked, st0.disabled)
  match @lib.hit_test(boxes, x, y) {
    None => "{\"hit\":false,\"id\":\"\",\"kind\":\"\",\"depth\":-1,\"path\":[]}"
    Some(h) => {
      let mut path = ""
      let mut first = true
      for id in @lib.hit_path(boxes, x, y) {
        if !first {
          path = path + ","
        }
        first = false
        path = path + "\"" + jesc(id) + "\""
      }
      "{\"hit\":true,\"id\":\"" + jesc(h.id) + "\",\"kind\":\"" + jesc(h.kind) +
      "\",\"depth\":" + h.depth.to_string() + ",\"path\":[" + path + "]}"
    }
  }
}

/// 事件执行器（M1-D）：点一下，回「谁处理了、执行了什么、状态变成什么、新几何是什么」。
/// 宿主把上一条回包的 `state` 原样递回来即可连续点击；语法错误/未知动词一律 handled:false。
#export_name("lumen_dispatch")
pub fn lumen_dispatch(source : String, state : String, x : Int, y : Int) -> String {
  let r = @lib.check_file(split_lines(source))
  let d = @lib.dispatch(r.nodes, state, x, y)
  "{\"hit\":" + (if d.hit { "true" } else { "false" }) +
  ",\"id\":\"" + jesc(d.id) + "\",\"kind\":\"" + jesc(d.kind) +
  "\",\"handler\":\"" + jesc(d.handler) + "\",\"action\":\"" + jesc(d.action) +
  "\",\"handled\":" + (if d.handled { "true" } else { "false" }) +
  ",\"blocked\":" + (if d.blocked { "true" } else { "false" }) +
  ",\"state\":\"" + jesc(d.state) + "\",\"boxes\":" + @lib.layout_json(d.boxes) + "}"
}

/// 输入事件（M2-C）：`text` 是这次输入之后的整串，宿主负责光标与 IME。
/// 目标不是 TextField、或 on_change 失败时 handled=false 且 state 与入参逐字节相同。
#export_name("lumen_input")
pub fn lumen_input(source : String, state : String, target : String, text : String) -> String {
  let r = @lib.check_file(split_lines(source))
  let d = @lib.input(r.nodes, state, target, text)
  "{\"handled\":" + (if d.handled { "true" } else { "false" }) +
  ",\"target\":\"" + jesc(d.target) + "\",\"text\":\"" + jesc(d.text) +
  "\",\"state\":\"" + jesc(d.state) + "\",\"boxes\":" +
  @lib.layout_json(d.boxes) + "}"
}

/// 图表语义编译（M2-AL）：spec 文本 → `{version, boxes, diags}`。
///
/// 与 `lumen_render` 的差别只在**来源**：那个从页面文本推盒，这个从数据 spec 推盒。
/// 产物形状**逐字段相同**（34 字段），所以像素观测器（`tools/canvas_kind.py`）与判据链
/// （`tools/check_paint.py`）不需要为图表再造一套——这是「编译终点定在盒表」的全部收益。
///
/// 诊断非空时 `boxes` 恒 `[]`：不画半张图（理由见 `chart.mbt` 的 `chart_boxes` 注释）。
#export_name("lumen_chart")
pub fn lumen_chart(spec : String) -> String {
  let (boxes, diags) = @lib.chart_boxes(spec)
  "{\"version\":\"" + API_VERSION + "\",\"boxes\":" + @lib.layout_json(boxes) +
  ",\"diags\":" + diags_json(diags) + "}"
}

/// Markdown 语义编译（M2-AN）：markdown 源 → `{version, boxes, diags}`。
///
/// 第三个「源文本 → 盒表」编译器（前两个：`lumen_render` 的页面 DSL、`lumen_chart` 的 spec）。
/// 三者产物逐字段同构，所以 markdown 的标题字号、列表圆点、代码块底色**不需要新的观测器**：
/// 现成的盒表观测器（`tools/canvas_kind.py`）按 `role` 取量即可。
///
/// 诊断非空时 `boxes` 恒 `[]`：不画半份文档（半份文档的几何全都仍然「对」，
/// 判据会全绿——少了几段的文档在判据眼里是完美的）。
#export_name("lumen_markdown")
pub fn lumen_markdown(src : String) -> String {
  let (boxes, diags) = @lib.md_boxes(src)
  "{\"version\":\"" + API_VERSION + "\",\"boxes\":" + @lib.layout_json(boxes) +
  ",\"diags\":" + diags_json(diags) + "}"
}

/// Mermaid 语义编译（M2-AN）：flowchart TD 源 → `{version, boxes, diags}`。
///
/// 只做 TD。`graph LR` 整份拒（`E5`）：横向布局需要另一套「层沿 x、层内沿 y」的几何，
/// 用坐标转置会让文字盒变成窄高的条，字被裁——那会是「看起来支持了」的假绿。
#export_name("lumen_mermaid")
pub fn lumen_mermaid(src : String) -> String {
  let (boxes, diags) = @lib.mm_boxes(src)
  "{\"version\":\"" + API_VERSION + "\",\"boxes\":" + @lib.layout_json(boxes) +
  ",\"diags\":" + diags_json(diags) + "}"
}

/// 语义树投影（M2-BC）：`source` 经同一趟 `check_file` 挂载，`state` 与 `lumen_dispatch`
/// 同一口径（`parse_state`；空串 = 无状态段，要初态请传 `lumen_render` 回的 `state`）。
/// 回 `{version, nodes:[{id,role,parent,label,value,x,y,w,h,disabled,checked,selected,busy,actions}]}`；
/// `nodes` 按盒表顺序，是有损投影（纯结构容器/装饰不进树；vis=false 不进树）。
/// 语法坏行不在这里报诊断——那是 `lumen_check` / `lumen_render` 的职责（单职责，不重复）。
#export_name("lumen_semantics")
pub fn lumen_semantics(source : String, state : String) -> String {
  let r = @lib.check_file(split_lines(source))
  "{\"version\":\"" + API_VERSION + "\",\"nodes\":" +
  @lib.semantics_json(r.nodes, state) + "}"
}

/// 键盘入口（M2-BD）：`key` 认 `Tab` / `Shift+Tab` / `Enter` / `Space`，其余 handled=false。
/// 焦点是状态串的 `focus=<id>` 段；可聚焦 == 语义 actions 非空（禁用/加载中/无动作的不在 Tab 顺序）。
/// 响应 `{handled,key,focus,state,boxes}`；state 每次归一（无效焦点清掉，scroll 钳位），
/// 焦点不改变几何（boxes 与同 state 的 render/dispatch 一致）。
#export_name("lumen_key")
pub fn lumen_key(source : String, state : String, key : String) -> String {
  let r = @lib.check_file(split_lines(source))
  let kr = @lib.key(r.nodes, state, key)
  "{\"handled\":" + (if kr.handled { "true" } else { "false" }) +
  ",\"key\":\"" + jesc(kr.key) + "\",\"focus\":\"" + jesc(kr.focus) +
  "\",\"state\":\"" + jesc(kr.state) + "\",\"boxes\":" + @lib.layout_json(kr.boxes) +
  "}"
}

/// 内置 11 屏语料原文，宿主页面不必重复抄用例。
#export_name("lumen_corpus")
pub fn lumen_corpus() -> String {
  let mut out = "["
  let mut first = true
  for pair in @lib.corpus() {
    if !first {
      out = out + ","
    }
    first = false
    let mut src = ""
    let mut head = true
    for line in pair.1 {
      if !head {
        src = src + "\n"
      }
      head = false
      src = src + line
    }
    out = out + "{\"name\":\"" + jesc(pair.0) + "\",\"source\":\"" + jesc(src) + "\"}"
  }
  out + "]"
}



