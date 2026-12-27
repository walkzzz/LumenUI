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
  }
}

///|
/// 平移 + 裁剪。输入是按无滚动布局算出的盒表与（已钳位的）偏移表，输出同样长度、同样顺序的盒表：
/// **滚出视口的盒仍然在，只是 `vis=false`**——删掉它，滚回来就恢复不了。
pub fn apply_scroll(boxes : Array[Box], scroll : Array[(String, Int)]) -> Array[Box] {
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
  res
}
