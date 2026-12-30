///|
/// M2-B 滚动视口与裁剪：滚动是**视图变换**，不是布局输入。
///
/// 布局核（layout.mbt）算出的仍是「内容在自己的坐标系里」的完整盒表；
/// 本文件负责事后做两件事：
///   1. 按每个 ScrollView 容器的偏移，把它的整棵子树整体平移（嵌套容器各自再平移一次）；
///   2. 判每个盒是否还与它的所有滚动祖先视口相交，写进 `vis`，并把最近的滚动祖先写进 `clip`。
///
/// 为什么不把 scroll 塞进 emit 递归：那会让每一层递归多背一个参数，且「内容高」还要回传；
/// 更重要的是布局核一旦知道滚动，几何就不再是纯函数意义上的「一份界面一份几何」。
/// 与 M2-A 的 mark_selected 同一个理由：视图属性不进几何核。

///|
pub fn scroll_is_container(b : Box) -> Bool {
  b.kind == "ScrollView"
}

///|
/// 沿声明的 parent 回溯，判断 anc 是不是 id 的祖先（不含自己）。
fn desc_of(boxes : Array[Box], id : String, anc : String) -> Bool {
  let mut cur = id
  let mut steps = 0
  while steps <= boxes.length() {
    let mut pid = ""
    for b in boxes {
      if b.id == cur {
        pid = b.parent
      }
    }
    if pid == "" {
      return false
    }
    if pid == anc {
      return true
    }
    cur = pid
    steps = steps + 1
  }
  false
}

///|
/// 每个滚动容器允许的最大偏移：内容底 - 视口底，负数取 0（内容比视口短就不能滚）。
/// 分母用**无滚动布局**算，所以要在 apply_scroll 之前调用。
pub fn scroll_max(boxes : Array[Box]) -> Array[(String, Int)] {
  let out : Array[(String, Int)] = []
  for s in boxes {
    if scroll_is_container(s) {
      let mut bottom = s.y + s.h
      for b in boxes {
        if desc_of(boxes, b.id, s.id) {
          let bb = b.y + b.h
          if bb > bottom {
            bottom = bb
          }
        }
      }
      let raw = bottom - (s.y + s.h)
      out.push((s.id, if raw < 0 { 0 } else { raw }))
    }
  }
  out
}

///|
fn max_for(maxs : Array[(String, Int)], id : String) -> Int {
  for e in maxs {
    if e.0 == id {
      return e.1
    }
  }
  -1
}

///|
/// 钳位：0 ≤ 偏移 ≤ scroll_max。不存在的容器 id 直接丢掉（宿主递进来的脏数据不该被当真）；
/// 偏移 0 不写进状态（编码口径：没有的键不写）。
pub fn clamp_scroll(
  boxes : Array[Box],
  scroll : Array[(String, Int)],
) -> Array[(String, Int)] {
  let maxs = scroll_max(boxes)
  let out : Array[(String, Int)] = []
  for e in scroll {
    let m = max_for(maxs, e.0)
    if m >= 0 {
      let y = if e.1 < 0 {
        0
      } else if e.1 > m {
        m
      } else {
        e.1
      }
      if y > 0 {
        out.push((e.0, y))
      }
    }
  }
  out
}

///|
fn offset_for(scroll : Array[(String, Int)], id : String) -> Int {
  for e in scroll {
    if e.0 == id {
      return e.1
    }
  }
  0
}

///|
/// M2-AR：整数 half-up 除法（`a/b` 四舍五入到最近整数，.5 向上）。
///
/// 为什么不用语言自带的 `round`：Python 的 `round` 是**银行家舍入**（`round(0.5)=0`），
/// JS 的 `Math.round` 是 .5 进位——两侧在 .5 处必然分叉（E79 的教训）。
/// 这里两侧都不许算，只许**读**盒上的整数：算法只有这一份。
fn half_up(a : Int, b : Int) -> Int {
  if b <= 0 {
    return 0
  }
  (a + b / 2) / b
}

///|
/// M2-AR：滚动条上界（可读下限）。再短的条既读不出「还剩多少」，2x 下也不到 50 像素高。
const BAR_MIN : Int = 24

///|
/// M2-AR：`barY` / `barH` 的**唯一**算法（规格卡 D4）。
///
/// - `bar == ""` 或 `max <= 0` → 不画（`barH = 0`，`barY = 0`）：没有可滚的东西却画条是谎话；
/// - 否则 `thumbH = clamp(half_up(vh*vh, vh+max), BAR_MIN, vh)`：thumb 长度表达「视口占内容的比例」；
/// - `barY = half_up(off*(vh-thumbH), max)`：thumb 顶按已钳位偏移在「剩余可滑距离」上线性插值。
///
/// `vh` 用**自己的 `h`**（ScrollView 没有 title，`h` 就是视口高）；
/// `max` 必须来自无滚动布局（`scroll_max`），否则分母会被自己的平移污染（B1）。
fn bar_geometry(b : Box, max : Int, off : Int) -> (String, Int, Int) {
  if b.bar == "" || max <= 0 || b.h <= 0 {
    return ("", 0, 0)
  }
  let vh = b.h
  let content = vh + max
  let mut th = half_up(vh * vh, content)
  if th < BAR_MIN {
    th = BAR_MIN
  }
  if th > vh {
    th = vh
  }
  let span = vh - th
  let by = if span <= 0 {
    0
  } else {
    half_up(off * span, max)
  }
  (b.bar, by, th)
}

///|
/// M2-AR：把滚动条三件套写进盒。与 `with_view` 分开，是因为几何与视图是两个来源：
/// 视图（`vis`/`clip`）取决于祖先，条取决于自己。
fn with_bar(b : Box, bar : String, barY : Int, barH : Int) -> Box {
  {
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
    on: b.on,
    prog: b.prog,
    frac: b.frac,
    mask: b.mask,
    elev: b.elev,
    tabs: b.tabs,
    tab: b.tab,
    bar,
    barY,
    barH,
    fo: b.fo,
    hv: b.hv,
   pr: b.pr,
    shape: b.shape,
  }
}

///|
/// 滚动祖先（由内到外）。用于 clip（取最内层）与 vis（每一层视口都要相交）。
fn scroll_ancestors(boxes : Array[Box], id : String) -> Array[String] {
  let out : Array[String] = []
  let mut cur = id
  let mut steps = 0
  while steps <= boxes.length() {
    let mut pid = ""
    for b in boxes {
      if b.id == cur {
        pid = b.parent
      }
    }
    if pid == "" {
      break
    }
    for b in boxes {
      if b.id == pid && scroll_is_container(b) {
        out.push(pid)
      }
    }
    cur = pid
    steps = steps + 1
  }
  out
}

///|
fn copy_box(b : Box, y : Int) -> Box {
  {
    id: b.id,
    kind: b.kind,
    parent: b.parent,
    x: b.x,
    y,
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
  }
}

///|
fn with_view(b : Box, vis : Bool, clip : String) -> Box {
  {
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
    vis,
    clip,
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
  }
}

///|
/// 平移 + 裁剪。输入是按无滚动布局算出的盒表与（已钳位的）偏移表，输出同样长度、同样顺序的盒表：
/// **滚出视口的盒仍然在，只是 `vis=false`**——删掉它，滚回来就恢复不了。
pub fn apply_scroll(boxes : Array[Box], scroll : Array[(String, Int)]) -> Array[Box] {
  // M2-AR：滚动条的分母必须来自**无滚动布局**——`boxes` 正是那一份，
  // 所以在任何平移之前算一次 `maxs`，后面只读不算。
  let maxs = scroll_max(boxes)
  let out : Array[Box] = []
  for b in boxes {
    out.push(b)
  }
  // 父容器先平移，嵌套容器随后在自己已经平移过的坐标系里再平移一次：相加即复合
  for s in boxes {
    if scroll_is_container(s) {
      let off = offset_for(scroll, s.id)
      if off != 0 {
        let mut i = 0
        while i < out.length() {
          let b = out[i]
          if desc_of(boxes, b.id, s.id) {
            out[i] = copy_box(b, b.y - off)
          }
          i = i + 1
        }
      }
    }
  }
  // 可见性：与每一层滚动祖先的视口都要相交（半开区间，与命中口径一致）
  let res : Array[Box] = []
  for b in out {
    let anc = scroll_ancestors(boxes, b.id)
    let clip = if anc.length() > 0 {
      anc[0]
    } else {
      ""
    }
    let mut vis = true
    for a in anc {
      let mut inside = false
      for c in out {
        if c.id == a {
          if b.x < c.x + c.w && b.x + b.w > c.x && b.y < c.y + c.h && b.y + b.h > c.y {
            inside = true
          }
        }
      }
      if !inside {
        vis = false
      }
    }
    res.push(with_view(b, vis, clip))
  }
  // M2-AR：条的几何最后写（只动 ScrollView 自己，不碰内容）。
  // 顺序上放在 vis 之后：`bar` 要不要画与 `vis` 无关（自己的 vis 恒真——不滚自己的自己），
  // 但**被外层滚出视口的 ScrollView 不画条**由绘制层判（`vis === false` 就跳过），
  // 这里不把 `vis` 折进 `barH`——折进去等于让「几何」表达「可见性」，两个量从此无法分别判。
  let fin : Array[Box] = []
  for b in res {
    if scroll_is_container(b) {
      let (bar, by, bh) = bar_geometry(b, max_for(maxs, b.id), offset_for(scroll, b.id))
      fin.push(with_bar(b, bar, by, bh))
    } else {
      fin.push(b)
    }
  }
  fin
}
