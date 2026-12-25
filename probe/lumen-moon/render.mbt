///|
/// M0-B 渲染桥（第一段）：把第 n 屏语料算成布局 JSON 打到 stdout。
/// 绘制层不在 MoonBit 里做——JSON 是桥的契约，Canvas/Pillow 都吃同一份。
pub fn run_layout(n : Int) -> Unit {
  let screens = corpus()
  if n < 1 || n > screens.length() {
    println("{\"error\":\"screen out of range\"}")
    return
  }
  let s = screens[n - 1]
  let nodes = mount_nodes(s.1)
  let boxes = layout_screen(nodes)
  println("{\"screen\":\"\{s.0}\",\"nodes\":\{boxes.length()},\"boxes\":\{layout_json(boxes)}}")
}
