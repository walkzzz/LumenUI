///|
/// M2-AL 图表语义编译：`spec 文本` → `盒表`。
///
/// 这个文件是 **flint-chart 思想**在本项目的落点（见 `docs/规格卡-M2-AL-chart-semantics.md`）：
/// 作者只声明「这是什么数据、这些字段是什么意思」，**怎么画由编译器推导**。
/// flint 把编译终点定在「后端语法」（Vega-Lite / ECharts / …），交棒处是「看起来对」；
/// 本项目把终点定在**盒表**，于是每一根柱、每一条刻度都是矩形，都能被像素判据反查。
///
/// 三条「编译器厚」的具体内容（规格卡 §4 R1–R8）：
///   1. **零基线**（R1）：数值域下界恒 0。柱状图的长度编码一旦截轴就开始说谎——
///      `12` 与 `31` 会画成「0 高 vs 满高」，读者看到的是比值，不是差。
///   2. **nice 上界**（R2）：`vmax = min{1,2,5}×10^k ≥ max`，刻度因此天然可读
///      （0/5/10/15/20/25 而不是 0/6.4/12.8/…）；5 等分刻度（R3）在 nice 化后必然整除。
///   3. **标签抽稀**（R6）：`step = ceil(最大标签宽 / 槽宽)`，只画 `i % step == 0` 的类别标签。
///      被跳过的**不进盒表**——不画的东西不该在「要画什么」的真相里。
///
/// 与 DSL 的关系：**没有关系**。`Chart` 不是 `lumen-schema.json` 的 kind，DSL 写不出来
/// （`check_api` 断言这一点）。图表是**数据驱动**的：同一页面不同数据不同柱，
/// 把数据写死进页面文本等于把运行时问题搬到编译期（规格卡 D1）。
///
/// 本段只做 `Bar`（D5）。`Line` 的像素判据是「折线顶点落在 (x_i, y_i)」，与柱高判据不同类。

///|
/// 去首尾空白（同 `parse.mbt` 的 `trim_view`，这里要 `String` 入出）。
fn ch_trim(s : String) -> String {
  let mut a = 0
  let mut b = s.length()
  while a < b && is_space(s[a]) {
    a = a + 1
  }
  while b > a && is_space(s[b - 1]) {
    b = b - 1
  }
  s[a:b].to_owned()
}

///|
/// 去掉成对的双引号（只去一层；不成对就原样返回）。
fn ch_unquote(s : String) -> String {
  let t = ch_trim(s)
  let n = t.length()
  if n >= 2 && t[0] == 34 && t[n - 1] == 34 {
    t[1:n - 1].to_owned()
  } else {
    t
  }
}

///|
/// 按逗号切分并丢掉空项（`"1月,2月,"` 不会产生第三个空标签）。
fn ch_split(s : String) -> Array[String] {
  let out : Array[String] = []
  for p in s.split(",") {
    let t = ch_trim(p.to_owned())
    if t.length() > 0 {
      out.push(t)
    }
  }
  out
}

///|
fn ch_has_char(s : String, c : UInt16) -> Bool {
  let mut i = 0
  while i < s.length() {
    if s[i] == c {
      return true
    }
    i = i + 1
  }
  false
}

///|
/// 多行 spec 折成**一行**，并在每个值后补逗号。
///
/// 为什么必须补逗号：`scan_fields` 判「值到哪结束」只看**顶层逗号或 `}`**。
/// 多行 spec 里 `kind: Bar` 与下一行 `title: "…"` 之间没有逗号，
/// 直接拼起来会让 `kind` 的值吞掉后面整段（实测：`kind == "Bar title: \"…\" x: …"`）。
/// 补逗号是**把行结构显式化**，而不是靠缩进或换行去猜边界。
fn ch_flat(spec : String) -> String {
  let mut out = ""
  for raw in spec.split("\n") {
    let t = ch_trim(raw.to_owned())
    if t.length() == 0 {
      continue
    }
    out = out + t
    let last = out[out.length() - 1]
    if last != 44 && last != 123 && last != 125 {
      out = out + ","
    }
    out = out + " "
  }
  if !ch_has_char(out, 123) {
    out = "chart { " + out + "}"
  }
  out
}

///|
/// 语义值 → 盒字段取串（缺省空串）。
fn ch_str(fs : Array[(String, String)], k : String) -> String {
  let mut out = ""
  let mut i = 0
  while i < fs.length() {
    let (key, v) = fs[i]
    if key == k {
      out = ch_unquote(v)
    }
    i = i + 1
  }
  out
}

///|
/// R2：`min{1,2,5}×10^k ≥ v` 的最小值。
///
/// `v <= 0` 给 10：全零数据也要有一根「可用的轴」，否则 `plotH * y / vmax` 会除零。
/// 这是**语义决定**（0 值图的轴长什么样），不是兜底默认值。
pub fn nice_ceil(v : Int) -> Int {
  if v <= 0 {
    return 10
  }
  let mut p = 1
  while p <= v / 10 {
    p = p * 10
  }
  if p >= v {
    return p
  }
  if 2 * p >= v {
    return 2 * p
  }
  if 5 * p >= v {
    return 5 * p
  }
  10 * p
}

///|
/// 造一个图表盒。34 个字段全给——**非图表语义一律取哨兵/缺省**，
/// 与 `emit` 里的口径逐值相同（`radius` 0、`elev` -1、`tabs`/`tab` -1、`en` true）。
fn ch_box(
  id : String,
  role : String,
  parent : String,
  x : Int,
  y : Int,
  w : Int,
  h : Int,
  depth : Int,
  label : String,
  size : Int,
  wt : Int,
  val : Int,
) -> Box {
  {
    id,
    kind: "Chart",
    parent,
    x,
    y,
    w,
    h,
    depth,
    label,
    sub: "",
    tr: "",
    src: "",
    fit: "",
    radius: 0,
    size,
    wt,
    ink: "",
    sel: false,
    vis: true,
    clip: "",
    ph: false,
    sec: false,
    tone: "",
    en: true,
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
    ld: false,
    role,
    val,
  }
}

///|
/// 主入口：spec → (盒表, 诊断)。诊断非空时盒表**恒空**（整份拒，不画半张图）。
///
/// 为什么整份拒而不是「能画几根画几根」：半张图的柱高比例仍然成立（分母是同一 vmax），
/// 像素判据会全绿——**一张少了两根柱的图，在判据眼里是完美的**。
/// 所以「数据不合法」必须在盒表层面就变成「没有盒」，让宿主看见 `E4`。
pub fn chart_boxes(spec : String) -> (Array[Box], Array[Diag]) {
  let fs = scan_fields(ch_flat(spec))
  let kind = ch_str(fs, "kind")
  let title = ch_str(fs, "title")
  let xs = ch_split(ch_str(fs, "x"))
  let ys_raw = ch_split(ch_str(fs, "y"))
  let h_raw = ch_str(fs, "height")
  let boxes : Array[Box] = []
  let diags : Array[Diag] = []

  let mut bad = ""
  let ys : Array[Int] = []
  for s in ys_raw {
    match to_int(s) {
      Some(v) => ys.push(v)
      None => bad = s
    }
  }

  let mut err = ""
  if kind.length() > 0 && kind != "Bar" {
    err = "kind 只支持 Bar（本段不做 Line，见规格卡 D5）：" + kind
  } else if xs.length() == 0 || ys.length() == 0 {
    err = "x / y 缺失或为空（都是必填）"
  } else if xs.length() != ys.length() {
    err =
      "x 与 y 长度不等：" + xs.length().to_string() + " vs " + ys.length().to_string()
  } else if bad.length() > 0 {
    err = "y 含非整数项：" + bad
  }
  if err.length() > 0 {
    diags.push({ code: "E4", line: 1, msg: err })
    return (boxes, diags)
  }

  // ---- 画布几何（逻辑像素；与 12 屏语料同一个 360 宽坐标系）----
  let n = xs.length()
  let height = match to_int(h_raw) {
    Some(v) => if v >= 120 && v <= 640 { v } else { 220 }
    None => 220
  }
  let pad_t = 26
  let pad_b = 30
  let pad_l = 44
  let pad_r = 12
  let plot_x = pad_l
  let plot_y = pad_t
  let plot_w = 360 - pad_l - pad_r
  let plot_h = height - pad_t - pad_b

  let mut mx = 0
  for v in ys {
    if v > mx {
      mx = v
    }
  }
  let vmax = nice_ceil(mx)

  boxes.push(ch_box("c_plot", "plot", "", plot_x, plot_y, plot_w, plot_h, 0, "", 12, 0, vmax))

  // R3：5 等分刻度。i=0 在底部（= 零基线），i=5 在顶部（= vmax）。
  let mut i = 0
  while i <= 5 {
    let ty = plot_y + plot_h - plot_h * i / 5
    boxes.push(
      ch_box("c_grid_" + i.to_string(), "gridY", "c_plot", plot_x, ty, plot_w, 1, 1, "", 10, 0, 0),
    )
    let txt = (vmax * i / 5).to_string()
    let tw = txt.length() * 10
    boxes.push(
      ch_box(
        "c_ly_" + i.to_string(),
        "labelY",
        "c_plot",
        plot_x - 6 - tw,
        ty - 6,
        tw,
        12,
        1,
        txt,
        10,
        0,
        0,
      ),
    )
    i = i + 1
  }

  // 两条轴：**竖轴在 plot 左边界，横轴在 plot 底边界**（零基线）。
  boxes.push(ch_box("c_axisY", "axisY", "c_plot", plot_x, plot_y, 1, plot_h, 1, "", 10, 0, 0))
  boxes.push(
    ch_box("c_axisX", "axisX", "c_plot", plot_x, plot_y + plot_h, plot_w, 1, 1, "", 10, 0, 0),
  )

  // R4/R5：槽等分 + 柱高 floor + **柱底恒贴 plot 底**。
  // 0 值也产出盒（h = 0）：盒表是「要画什么」的真相，「零值」与「少一根柱」必须可分辨。
  let slot = plot_w / n
  let bw = slot * 6 / 10
  i = 0
  while i < n {
    let bh = plot_h * ys[i] / vmax
    let bx = plot_x + i * slot + (slot - bw) / 2
    let by = plot_y + plot_h - bh
    boxes.push(
      ch_box("c_bar_" + i.to_string(), "bar", "c_plot", bx, by, bw, bh, 1, "", 10, 0, ys[i]),
    )
    i = i + 1
  }

  // R6：抽稀。`step` 保证**相邻绘制标签的中心距 ≥ 最大标签宽**（不是「每个标签比槽窄」——
  // 单标签宽于槽是合法的，只要相邻的不重叠）。
  let mut lw = 0
  i = 0
  while i < n {
    let w = xs[i].length() * 10
    if w > lw {
      lw = w
    }
    i = i + 1
  }
  let step = if slot <= 0 {
   1
  } else if lw <= slot {
    1
  } else {
    (lw + slot - 1) / slot
  }
  i = 0
  while i < n {
    if i % step == 0 {
      let w = xs[i].length() * 10
      let cx = plot_x + i * slot + slot / 2
      boxes.push(
        ch_box(
          "c_lx_" + i.to_string(),
          "labelX",
          "c_plot",
          cx - w / 2,
          plot_y + plot_h + 4,
          w,
          12,
          1,
          xs[i],
          10,
          0,
          0,
        ),
      )
    }
    i = i + 1
  }

  if title.length() > 0 {
    boxes.push(ch_box("c_title", "title", "c_plot", 8, 4, 340, 16, 1, title, 13, 600, 0))
  }

  (boxes, diags)
}
