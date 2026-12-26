///|
/// M0-B 渲染桥（第一段）：把第 n 屏语料算成布局 JSON 打到 stdout。
/// 绘制层不在 MoonBit 里做——JSON 是桥的契约，Canvas/Pillow 都吃同一份。
pub fn layout_doc(n : Int) -> String {
  let screens = corpus()
  if n < 1 || n > screens.length() {
    return "{\"error\":\"screen out of range\"}"
  }
  let s = screens[n - 1]
  let nodes = mount_nodes(s.1)
  // 无状态落盘：偏移为空，但 vis/clip 仍要算（10_feed 首屏就有第 6 行在视口外）
  // M2-C：无状态也要注入一遍（空值表 = 用声明里的初始 value）
  let boxes = apply_scroll(layout_screen(with_values(nodes, [])), [])
  "{\"screen\":\"\{s.0}\",\"nodes\":\{boxes.length()},\"boxes\":\{layout_json(boxes)}}"
}

///|
/// 命令行薄壳：只负责把 layout_doc 打到 stdout（逻辑留在可测的 layout_doc 里）。
pub fn run_layout(n : Int) -> Unit {
  println(layout_doc(n))
}
