///|
/// M2-AN 富文本与关系图编译：`markdown 源` / `mermaid 源` → `盒表`。
///
/// 与本项目其它编译器的关系（E111 / ADR-008）：
///   Lumen DSL   `页面文本 → 组件树 → 盒表`
///   图表        `spec 文本 → 盒表`          （M2-AL，`chart.mbt`）
///   本文件      `markdown / mermaid 文本 → 盒表`
/// 三者的**终点相同**：产物是与 `lumen_render` 逐字段相同的 34 字段盒表（`kind` 恒 `"Rich"`）。
/// 于是 markdown 的「标题该多大」、mermaid 的「箭头指向谁」都能被像素判据反查，
/// 而不需要为两种源语言各造一套观测器。
///
/// 两条纪律（规格卡 §2 / §4 / §5）：
///   1. **不猜意图**：未闭合的 `**`、`graph LR`、引用里的嵌套列表——原样保留或整份拒，
///      不「尽量理解」。markdown 的解析歧义一旦被容忍，判据就再也说不清该判什么。
///   2. **盒是轴对齐矩形**：所以 mermaid 的边只能是正交折线（竖—横—竖），斜线在盒表里
///      **没有表示**（D5）。硬画斜线就得在绘制端反推几何，等于把唯一真相撕成两半。
///
/// 本段只做：markdown 的块级 6 类 + 行内 3 种；mermaid 的 flowchart TD（4 种节点 / 3 种边）。

///|
/// 行内片段：一段同一样式的文字。
///
/// 为什么要有它：盒表一个盒只有一个 `label` + 一个 `wt` + 一个 `size`，
/// 所以「一行里前三个字粗、后两个字常规」**必须拆成两个盒**。
/// 这不是妥协，是盒表的形状决定的——一个盒只承载一种墨。
priv struct RtRun {
  text : String
  role : String
  size : Int
  wt : Int
}

///|
/// 去首尾空白（同 `ch_trim` 的口径；这里要 `String` 入出）。
fn rt_trim(s : String) -> String {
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
/// 逐**字节**前缀判断。标记字符（`#` `-` `>` `` ` `` `*` `[` `|`）都是 ASCII，
/// UTF-8 多字节序列的首字节恒 ≥ 0xC0，所以字节比较不会把 CJK 误判成标记。
fn rt_starts(s : String, p : String) -> Bool {
  let n = p.length()
  if s.length() < n {
    return false
  }
  let mut i = 0
  while i < n {
    if s[i] != p[i] {
      return false
    }
    i = i + 1
  }
  true
}

///|
/// 去掉前 `n` 个字节（只对 ASCII 标记用；`n` 必须落在字符边界上）。
fn rt_drop(s : String, n : Int) -> String {
  if n >= s.length() {
    ""
  } else {
    s[n:].to_owned()
  }
}

///|
/// 字节级查找：返回 `p` 在 `s` 里的起始**字节**位置，找不到 -1。
///
/// 为什么不用 `String::find`：那个返回的是字符索引还是字节索引在 MoonBit 里随版本变，
/// 而本文件所有切片都用字节位置。口径必须统一，否则 CJK 段落会被切坏。
fn rt_find(s : String, p : String) -> Int {
  let n = s.length()
  let m = p.length()
  if m == 0 || n < m {
    return -1
  }
  let mut i = 0
  while i + m <= n {
    let mut j = 0
    let mut ok = true
    while j < m {
      if s[i + j] != p[j] {
        ok = false
        break
      }
      j = j + 1
    }
    if ok {
      return i
    }
    i = i + 1
  }
  -1
}

///|
/// 字符数（= 「字数 × 字号」里的字数，E107 的声明上界口径）。
fn rt_count(s : String) -> Int {
  let mut n = 0
  for _c in s {
    n = n + 1
  }
  n
}

///|
fn rt_chars(s : String) -> Array[Char] {
  let out : Array[Char] = []
  for c in s {
    out.push(c)
  }
  out
}

///|
fn rt_join(a : Array[Char]) -> String {
  let mut t = ""
  for c in a {
    t = t + c.to_string()
  }
  t
}

///|
/// 造一个富文本盒：`kind` 恒 `"Rich"`，其余 32 个字段取哨兵/缺省（与 `ch_box` 逐值相同）。
fn rt_box(
  id : String,
  role : String,
  parent : String,
  x : Int,
  y : Int,
  w : Int,
  h : Int,
  label : String,
  size : Int,
  wt : Int,
) -> Box {
  {
    id,
    kind: "Rich",
    parent,
    x,
    y,
    w,
    h,
    depth: 1,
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
    val: 0,
  }
}

///|
/// 把缓冲里的字按当前样式落成一个 run。缓冲由调用方清空（MoonBit 没有引用参数）。
fn rt_flush(
  out : Array[RtRun],
  buf : Array[Char],
  strong : Bool,
  code : Bool,
  base : Int,
) -> Unit {
  if buf.length() == 0 {
    return
  }
  let t = rt_join(buf)
  if code {
    out.push({ text: t, role: "md_code", size: 12, wt: 0 })
  } else if strong {
    out.push({ text: t, role: "md_strong", size: base, wt: 600 })
  } else {
    out.push({ text: t, role: "md_p", size: base, wt: 0 })
  }
}

///|
/// 行内解析（D3 的三种标记）：`**粗**` / `` `码` `` / `[文字](链接)`。
///
/// 未闭合的标记**原样保留**：`**abc` 就是五个字面字符，不是「一个开始粗体的指令」。
/// 这是唯一不做「猜意图」的地方——容忍歧义会让判据说不清该判什么。
fn rt_inline(s : String, base : Int) -> Array[RtRun] {
  let cs = rt_chars(s)
  let out : Array[RtRun] = []
  let mut buf : Array[Char] = []
  let mut strong = false
  let mut code = false
  let n = cs.length()
  let mut i = 0
  while i < n {
    let ch = cs[i].to_int()
    if ch == 42 && i + 1 < n && cs[i + 1].to_int() == 42 {
      // 规则：**已开**时遇到 `**` 就是闭合（闭不需要向后看）；
      // 未开时遇到 `**` 要先确认后面还有一对，否则原样保留两个星号。
      // 不做「未开时的向前看」，`**abc` 会变成「一个开始粗体的指令 + abc」——
      // 那是在猜意图，猜错的代价是整段样式反了（规格卡 D3 的「未闭合原样保留」）。
      if strong {
        rt_flush(out, buf, strong, code, base)
        buf = []
        strong = !strong
        i = i + 2
      } else {
        let mut has = false
        let mut k2 = i + 2
        while k2 + 1 < n {
          if cs[k2].to_int() == 42 && cs[k2 + 1].to_int() == 42 {
            has = true
            break
          }
          k2 = k2 + 1
        }
        if has {
          rt_flush(out, buf, strong, code, base)
          buf = []
          strong = !strong
        } else {
          buf.push(cs[i])
          buf.push(cs[i + 1])
        }
        i = i + 2
      }
    } else if ch == 96 {
      if code {
        rt_flush(out, buf, strong, code, base)
        buf = []
        code = !code
        i = i + 1
      } else {
        let mut has = false
        let mut k3 = i + 1
        while k3 < n {
          if cs[k3].to_int() == 96 {
            has = true
            break
          }
          k3 = k3 + 1
        }
        if has {
          rt_flush(out, buf, strong, code, base)
          buf = []
          code = !code
        } else {
          buf.push(cs[i])
        }
        i = i + 1
      }
    } else if ch == 91 {
      // `[` → 找 `](` → 找 `)`
      let mut j = i + 1
      let mut found = -1
      while j + 1 < n {
        if cs[j].to_int() == 93 && cs[j + 1].to_int() == 40 {
          found = j
          break
        }
        j = j + 1
      }
      let mut end = -1
      if found >= 0 {
        let mut k = found + 2
        while k < n {
          if cs[k].to_int() == 41 {
            end = k
            break
          }
          k = k + 1
        }
      }
      if found < 0 || end < 0 {
        buf.push(cs[i])
        i = i + 1
      } else {
        rt_flush(out, buf, strong, code, base)
        buf = []
        let mut t = ""
        let mut m = i + 1
        while m < found {
          t = t + cs[m].to_string()
          m = m + 1
        }
        if t.length() > 0 {
          out.push({ text: t, role: "md_link", size: base, wt: 0 })
        }
        i = end + 1
      }
    } else {
      buf.push(cs[i])
      i = i + 1
    }
  }
  rt_flush(out, buf, strong, code, base)
  out
}

///|
/// 只取纯文本（标题用：标题不做行内样式，但标记必须去掉）。
fn rt_plain(s : String) -> String {
  let mut t = ""
  for r in rt_inline(s, 14) {
    t = t + r.text
  }
  t
}

///|
fn rt_line_text(line : Array[RtRun]) -> String {
  let mut t = ""
  for r in line {
    t = t + r.text
  }
  t
}

///|
/// 往当前行尾追加一个字符（同样式就并入上一个 run）。
fn rt_append(cur : Array[RtRun], c : Char, r : RtRun) -> Unit {
  let k = cur.length()
  if k > 0 {
    let last = cur[k - 1]
    if last.role == r.role && last.size == r.size && last.wt == r.wt {
      cur[k - 1] = {
        text: last.text + c.to_string(),
        role: last.role,
        size: last.size,
        wt: last.wt,
      }
      return
    }
  }
  cur.push({ text: c.to_string(), role: r.role, size: r.size, wt: r.wt })
}

///|
/// 折行：逐**字符**累加 `size`，超过 `avail` 换行（E107 的声明上界口径）。
///
/// 为什么按字符而不是按词：中文没有词边界，而英文按词换行会让「每行宽度」变成不可预测的量，
/// 判据就没法说「这一行装得下」。按字符换行会让英文在词中间断开——**宁可难看得可判，
/// 不要好看得不可判**（这也是 E107 选保守上界的同一个取舍）。
fn rt_wrap(runs : Array[RtRun], avail : Int) -> Array[Array[RtRun]] {
  let lines : Array[Array[RtRun]] = []
  let mut cur : Array[RtRun] = []
  let mut w = 0
  for r in runs {
    for c in r.text {
      let cw = r.size
      if w + cw > avail && cur.length() > 0 {
        lines.push(cur)
        cur = []
        w = 0
      }
      rt_append(cur, c, r)
      w = w + cw
    }
  }
  if cur.length() > 0 {
    lines.push(cur)
  }
  if lines.length() == 0 {
    lines.push([])
  }
  lines
}

///|
/// 标题字号表（`#` 到 `######`）。
fn rt_hsize(lv : Int) -> Int {
  if lv <= 1 {
    24
  } else if lv == 2 {
    20
  } else if lv == 3 {
    17
  } else if lv == 4 {
    15
  } else if lv == 5 {
    13
  } else {
    12
  }
}

///|
/// 块分类：0 段落 / 1 标题 / 2 无序列表 / 3 有序列表 / 4 引用 / 5 代码块 / 6 分隔线。
fn rt_kind(s : String) -> Int {
  if rt_starts(s, "```") {
    return 5
  }
  if rt_starts(s, "#") {
    let mut lv = 0
    while lv < s.length() && s[lv] == 35 {
      lv = lv + 1
    }
    if lv <= 6 && lv < s.length() && is_space(s[lv]) {
      return 1
    }
    return 0
  }
  if rt_starts(s, "- ") || rt_starts(s, "* ") {
    return 2
  }
  if rt_starts(s, ">") {
    return 4
  }
  if rt_starts(s, "---") || rt_starts(s, "***") || rt_starts(s, "___") {
    // 至少三个同字符才算分隔线（`--` 是文本）
    return 6
  }
  let mut i = 0
  while i < s.length() && s[i] >= 48 && s[i] <= 57 {
    i = i + 1
  }
  if i > 0 && i + 1 < s.length() && s[i] == 46 && is_space(s[i + 1]) {
    return 3
  }
  0
}

///|
/// Markdown 主入口：源文本 → (盒表, 诊断)。诊断非空时盒表**恒空**（整份拒，D6）。
///
/// 为什么整份拒而不是「能画几块画几块」：半份 markdown 的标题字号比例、列表缩进、
/// 引用竖条位置**全都仍然成立**，像素判据会全绿——少了两段的文档，在判据眼里是完美的。
pub fn md_boxes(src : String) -> (Array[Box], Array[Diag]) {
  let boxes : Array[Box] = []
  let diags : Array[Diag] = []
  let lines : Array[String] = []
  for raw in src.split("\n") {
    let t = rt_trim(raw.to_owned())
    if t.length() > 0 {
      lines.push(t)
    }
  }
  if lines.length() == 0 {
    diags.push({ code: "E5", line: 1, msg: "markdown 源为空：没有任何块" })
    return (boxes, diags)
  }

  let pad = 16
  let avail = 328
  let lh = 22
  let mut y = 16
  let mut blk = 0
  let mut i = 0
  while i < lines.length() {
    let ln = lines[i]
    let k = rt_kind(ln)
    let tag = blk.to_string()
    if k == 5 {
      // 代码块：吃到下一个 ``` 为止（未闭合时吃到结尾——这是唯一一处「容忍」，
      // 因为 ``` 未闭合在多行代码里极常见，而它不会改变任何一块的几何语义）
      let code : Array[String] = []
      let mut j = i + 1
      while j < lines.length() && !rt_starts(lines[j], "```") {
        code.push(lines[j])
        j = j + 1
      }
      let bh = code.length() * 18 + 16
      boxes.push(rt_box("md_bk" + tag, "md_code_block", "", pad, y, avail, bh, "", 12, 0))
      let mut m = 0
      while m < code.length() {
        boxes.push(
          rt_box(
            "md_cl" + tag + "_" + m.to_string(),
            "md_code_line",
            "",
            pad + 8,
            y + 8 + m * 18,
            avail - 16,
            16,
            code[m],
            12,
            0,
          ),
        )
        m = m + 1
      }
      y = y + bh + 8
      blk = blk + 1
      i = j + 1
    } else if k == 1 {
      let mut lv = 0
      while lv < ln.length() && ln[lv] == 35 {
        lv = lv + 1
      }
      let size = rt_hsize(lv)
      let txt = rt_plain(rt_trim(rt_drop(ln, lv)))
      boxes.push(rt_box("md_hd" + tag, "md_h", "", pad, y + 10, avail, size + 10, txt, size, 600))
      y = y + 10 + size + 10 + 6
      blk = blk + 1
      i = i + 1
    } else if k == 6 {
      boxes.push(rt_box("md_hr" + tag, "md_hr", "", pad, y + 6, avail, 1, "", 12, 0))
      y = y + 1 + 12
      blk = blk + 1
      i = i + 1
    } else if k == 2 {
      let body = rt_trim(rt_drop(ln, 2))
      let ls = rt_wrap(rt_inline(body, 14), 314)
      let hh = ls.length() * lh
      boxes.push(rt_box("md_bl" + tag, "md_bullet", "", pad, y + (lh - 8) / 2, 8, 8, "", 14, 0))
      let mut m = 0
      while m < ls.length() {
        let mut x = pad + 14
        let mut ri = 0
        for r in ls[m] {
          let w = rt_count(r.text) * r.size
          boxes.push(
            rt_box("md_li" + tag + "_" + m.to_string() + "_" + ri.to_string(), r.role, "",
              x, y + m * lh, w, lh, r.text, r.size, r.wt),
          )
          x = x + w
          ri = ri + 1
        }
        m = m + 1
      }
      y = y + hh + 6
      blk = blk + 1
      i = i + 1
    } else if k == 3 {
      let mut d = 0
      while d < ln.length() && ln[d] >= 48 && ln[d] <= 57 {
        d = d + 1
      }
      let num = rt_drop(ln, 0)[0:d].to_owned()
      let body = rt_trim(rt_drop(ln, d + 2))
      let ls = rt_wrap(rt_inline(body, 14), 314)
      let hh = ls.length() * lh
      boxes.push(rt_box("md_on" + tag, "md_ord", "", pad, y, 12, lh, num, 14, 0))
      let mut m = 0
      while m < ls.length() {
        let mut x = pad + 14
        let mut ri = 0
        for r in ls[m] {
          let w = rt_count(r.text) * r.size
          boxes.push(
            rt_box("md_oi" + tag + "_" + m.to_string() + "_" + ri.to_string(), r.role, "",
              x, y + m * lh, w, lh, r.text, r.size, r.wt),
          )
          x = x + w
          ri = ri + 1
        }
        m = m + 1
      }
      y = y + hh + 6
      blk = blk + 1
      i = i + 1
    } else if k == 4 {
      let body = rt_trim(rt_drop(ln, 1))
      let ls = rt_wrap(rt_inline(body, 14), 317)
      let hh = ls.length() * lh
      boxes.push(rt_box("md_qb" + tag, "md_quote_bar", "", pad, y, 3, hh, "", 14, 0))
      let mut m = 0
      while m < ls.length() {
        let t = rt_line_text(ls[m])
        let w = rt_count(t) * 14
        boxes.push(
          rt_box("md_qt" + tag + "_" + m.to_string(), "md_p", "", pad + 11, y + m * lh, w, lh, t, 14, 0),
        )
        m = m + 1
      }
      y = y + hh + 6
      blk = blk + 1
      i = i + 1
    } else {
      let ls = rt_wrap(rt_inline(ln, 14), avail)
      let mut m = 0
      while m < ls.length() {
        let mut x = pad
        let mut ri = 0
        for r in ls[m] {
          let w = rt_count(r.text) * r.size
          boxes.push(
            rt_box("md_pp" + tag + "_" + m.to_string() + "_" + ri.to_string(), r.role, "",
              x, y + m * lh, w, lh, r.text, r.size, r.wt),
          )
          x = x + w
          ri = ri + 1
        }
        m = m + 1
      }
      y = y + ls.length() * lh + 6
      blk = blk + 1
      i = i + 1
    }
  }

  // 画布盒必须**第一个**落：盒表的顺序就是绘制顺序，而它是铺满整页的白底——
  // 排在最后就会把前面画好的字全盖掉（第一版实测就是这样：MD 屏读数恒 avg=255 / vspan=0，
  // 屏是「干净的」，只是干净的什么都没有）。
  let hh = if y + 16 > 120 { y + 16 } else { 120 }
  let out : Array[Box] = [rt_box("md_pg", "md_page", "", 0, 0, 360, hh, "", 12, 0)]
  for b in boxes {
    out.push(b)
  }
  (out, diags)
}

///|
/// 找节点下标（id 表里线性查；节点数 < 32，不值得哈希）。
fn rt_find_id(ids : Array[String], id : String) -> Int {
  let mut i = 0
  while i < ids.length() {
    if ids[i] == id {
      return i
    }
    i = i + 1
  }
  -1
}

///|
/// 解析一个节点声明 `A[文本]` / `B(文本)` / `C{文本}` / `D((文本))` / `E`。
/// 返回 (id, 文本, 形状)。形状：rect / round / diamond / circle。
fn rt_node(s : String) -> (String, String, String) {
  let t = rt_trim(s)
  let i4 = rt_find(t, "((")
  if i4 >= 0 {
    let e4 = rt_find(rt_drop(t, i4 + 2), "))")
    if e4 >= 0 {
      return (rt_trim(t[0:i4].to_owned()), rt_trim(t[i4 + 2:i4 + 2 + e4].to_owned()), "circle")
    }
  }
  let i1 = rt_find(t, "[")
  if i1 >= 0 {
    let e1 = rt_find(rt_drop(t, i1 + 1), "]")
    if e1 >= 0 {
      return (rt_trim(t[0:i1].to_owned()), rt_trim(t[i1 + 1:i1 + 1 + e1].to_owned()), "rect")
    }
  }
  let i3 = rt_find(t, "{")
  if i3 >= 0 {
    let e3 = rt_find(rt_drop(t, i3 + 1), "}")
    if e3 >= 0 {
      return (rt_trim(t[0:i3].to_owned()), rt_trim(t[i3 + 1:i3 + 1 + e3].to_owned()), "diamond")
    }
  }
  let i2 = rt_find(t, "(")
  if i2 >= 0 {
    let e2 = rt_find(rt_drop(t, i2 + 1), ")")
    if e2 >= 0 {
      return (rt_trim(t[0:i2].to_owned()), rt_trim(t[i2 + 1:i2 + 1 + e2].to_owned()), "round")
    }
  }
  (t, t, "rect")
}

///|
/// 剥掉行首的 `|标签|`，返回 (标签, 余下)。
fn rt_edge_label(s : String) -> (String, String) {
  let t = rt_trim(s)
  if t.length() > 1 && t[0] == 124 {
    let k = rt_find(rt_drop(t, 1), "|")
    if k >= 0 {
      return (rt_trim(t[1:1 + k].to_owned()), rt_trim(t[2 + k:].to_owned()))
    }
  }
  ("", t)
}

///|
/// Mermaid 主入口：flowchart TD 源 → (盒表, 诊断)。诊断非空时盒表**恒空**（D6）。
///
/// 只做 TD（`graph TD` / `graph TB`）。`graph LR` 整份拒（`E5`）——见规格卡 §6.1：
/// 转置坐标会把文字盒也转成「窄高」，字被裁；不加一套独立的横向布局就不假装支持。
pub fn mm_boxes(src : String) -> (Array[Box], Array[Diag]) {
  let boxes : Array[Box] = []
  let diags : Array[Diag] = []
  let lines : Array[String] = []
  for raw in src.split("\n") {
    let t = rt_trim(raw.to_owned())
    if t.length() > 0 {
      lines.push(t)
    }
  }
  if lines.length() == 0 {
    diags.push({ code: "E5", line: 1, msg: "mermaid 源为空" })
    return (boxes, diags)
  }
  let head = lines[0]
  if !rt_starts(head, "graph") {
    diags.push({ code: "E5", line: 1, msg: "首行必须是 graph TD（本段只做 flowchart）" })
    return (boxes, diags)
  }
  let dir = rt_trim(rt_drop(head, 5))
  if dir != "TD" && dir != "TB" {
    diags.push({
      code: "E5",
      line: 1,
      msg: "只支持 graph TD / graph TB（横向 LR 需要另一套布局，见规格卡 §6.1）：" + dir,
    })
    return (boxes, diags)
  }

  // ---- R1/R2：节点表 + 边表 ----
  let ids : Array[String] = []
  let texts : Array[String] = []
  let shapes : Array[String] = []
  let ef : Array[String] = []
  let et : Array[String] = []
  let ea : Array[Bool] = []
  let ed : Array[Bool] = []
  let el : Array[String] = []
  let mut bad = ""
  let mut i = 1
  while i < lines.length() {
    let ln = lines[i]
    let mut sep = ""
    let mut sp = -1
    let p1 = rt_find(ln, "-.->")
    if p1 >= 0 {
      sep = "-.->"
      sp = p1
    } else {
      let p2 = rt_find(ln, "-->")
      if p2 >= 0 {
        sep = "-->"
        sp = p2
      } else {
        let p3 = rt_find(ln, "---")
        if p3 >= 0 {
          sep = "---"
          sp = p3
        }
      }
    }
    if sp < 0 {
      // 孤立节点声明
      let (nid, ntx, nsh) = rt_node(ln)
      if nid.length() == 0 || ntx.length() == 0 {
        bad = "节点声明为空：" + ln
      } else if rt_find_id(ids, nid) < 0 {
        ids.push(nid)
        texts.push(ntx)
        shapes.push(nsh)
      }
    } else {
      let (lab, right) = rt_edge_label(rt_drop(ln, sp + sep.length()))
      let (fid, _ftx, _fsh) = rt_node(ln[0:sp].to_owned())
      let (tid, ttx, tsh) = rt_node(right)
      if fid.length() == 0 || tid.length() == 0 {
        bad = "边的端点为空：" + ln
      } else if ttx.length() == 0 {
        bad = "边的目标节点没有文本：" + ln
      } else {
        if rt_find_id(ids, fid) < 0 {
          ids.push(fid)
          texts.push(fid)
          shapes.push("rect")
        }
        if rt_find_id(ids, tid) < 0 {
          ids.push(tid)
          texts.push(ttx)
          shapes.push(tsh)
        }
        ef.push(fid)
        et.push(tid)
        ea.push(sep != "---")
        ed.push(sep == "-.->")
        el.push(lab)
      }
    }
    if bad.length() > 0 {
      break
    }
    i = i + 1
  }
  if bad.length() > 0 {
    diags.push({ code: "E5", line: i + 1, msg: bad })
    return (boxes, diags)
  }
  if ids.length() == 0 {
    diags.push({ code: "E5", line: 1, msg: "没有任何节点（graph 下至少一个节点声明）" })
    return (boxes, diags)
  }

  // ---- R3：分层（最长路径松弛 n 轮，环也收敛）----
  let n = ids.length()
  let layer : Array[Int] = []
  let mut z = 0
  while z < n {
    layer.push(0)
    z = z + 1
  }
  let mut it = 0
  while it < n {
    let mut e = 0
    while e < ef.length() {
      let a = rt_find_id(ids, ef[e])
      let b = rt_find_id(ids, et[e])
      if a >= 0 && b >= 0 && a != b {
        if layer[b] < layer[a] + 1 {
          layer[b] = layer[a] + 1
        }
      }
      e = e + 1
    }
    it = it + 1
  }
  let mut maxL = 0
  z = 0
  while z < n {
    if layer[z] > maxL {
      maxL = layer[z]
    }
    z = z + 1
  }

  // ---- R4：位置（TD）----
  let nh = 34
  let gap = 36
  let dist = 24
  let ly : Array[Int] = []
  let mut yy = 16
  let mut lay = 0
  while lay <= maxL {
    ly.push(yy)
    yy = yy + nh + gap
    lay = lay + 1
  }
  let nx : Array[Int] = []
  let nw : Array[Int] = []
  z = 0
  while z < n {
    nx.push(0)
    let tw = rt_count(texts[z]) * 14
    nw.push(if tw + dist > 64 { tw + dist } else { 64 })
    z = z + 1
  }
  // 每层等分
  lay = 0
  while lay <= maxL {
    let mem : Array[Int] = []
    z = 0
    while z < n {
      if layer[z] == lay {
        mem.push(z)
      }
      z = z + 1
    }
    if mem.length() > 0 {
      let slot = 328 / mem.length()
      let mut k = 0
      while k < mem.length() {
        let idx = mem[k]
        let mut w = nw[idx]
        if w > slot - 8 {
          w = slot - 8
        }
        if w < 40 {
          w = 40
        }
        nx[idx] = 16 + k * slot + (slot - w) / 2
        nw[idx] = w
        k = k + 1
      }
    }
    lay = lay + 1
  }
  // 层间距审计（P124 的盒层对应）：y 差恒等于 nh + gap
  let ny : Array[Int] = []
  z = 0
  while z < n {
    ny.push(ly[layer[z]])
    z = z + 1
  }

  // ---- 落盒：画布 ----
  let hh = yy + 8
  boxes.push(rt_box("mm_pg", "mm_page", "", 0, 0, 360, hh, "", 12, 0))

  // 节点 + 文本
  z = 0
  while z < n {
    boxes.push(
      rt_box("mm_n" + z.to_string(), "mm_node_" + shapes[z], "", nx[z], ny[z], nw[z], nh, "", 12, 0),
    )
    let tw = rt_count(texts[z]) * 14
    boxes.push(
      rt_box("mm_t" + z.to_string(), "mm_node_label", "", nx[z] + (nw[z] - tw) / 2,
        ny[z] + (nh - 14) / 2, tw, 14, texts[z], 14, 0),
    )
    z = z + 1
  }

  // 边（竖—横—竖）
  let mut ei = 0
  while ei < ef.length() {
    let a = rt_find_id(ids, ef[ei])
    let b = rt_find_id(ids, et[ei])
    if a >= 0 && b >= 0 {
      let sx = nx[a] + nw[a] / 2
      let sy = ny[a] + nh
      let tx = nx[b] + nw[b] / 2
      let ty = ny[b]
      // 有无箭头决定竖段停在哪：有箭头停在「目标顶 − 8」（把 8px 让给三角），
      // 无箭头（`---`）一直画到目标顶。这一条同时让 P122 能判「端点贴合」的两档。
      let stop = if ea[ei] { ty - 8 } else { ty }
      let mid = (sy + stop) / 2
      if tx - sx > 1 || sx - tx > 1 {
        let dx = if tx > sx { tx - sx } else { sx - tx }
        let lx = if tx > sx { sx } else { tx }
        boxes.push(rt_box("mm_e" + ei.to_string() + "a", "mm_edge_v", "", sx, sy, 1,
          mid - sy, "", 12, 0))
        boxes.push(rt_box("mm_e" + ei.to_string() + "b", "mm_edge_h", "", lx, mid, dx, 1,
          "", 12, 0))
        boxes.push(rt_box("mm_e" + ei.to_string() + "c", "mm_edge_v", "", tx, mid, 1,
          stop - mid, "", 12, 0))
      } else {
        boxes.push(rt_box("mm_e" + ei.to_string() + "a", "mm_edge_v", "", sx, sy, 1,
          stop - sy, "", 12, 0))
      }
      if ea[ei] {
        boxes.push(rt_box("mm_e" + ei.to_string() + "r", "mm_arrow", "", tx - 4, ty - 8, 8, 8,
          "", 12, 0))
      }
      if el[ei].length() > 0 {
        let lw = rt_count(el[ei]) * 12 + 8
        let cx = if tx - sx > 1 || sx - tx > 1 { (sx + tx) / 2 } else { sx }
        boxes.push(
          rt_box("mm_e" + ei.to_string() + "l", "mm_edge_label", "",
            cx - lw / 2, mid - 16, lw, 14, el[ei], 12, 0),
        )
      }
    }
    ei = ei + 1
  }

  (boxes, diags)
}
