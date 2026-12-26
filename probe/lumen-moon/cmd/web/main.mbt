///|
/// 浏览器侧入口：不带命令行参数，直接把 11 屏语料算成布局 JSON 打到 stdout。
/// 用途是让「同一份布局核」在 js 后端跑出结果，供 Canvas 页面消费——
/// 页面里画的东西必须来自 MoonBit 的输出，而不是另写一份 JS 布局。
fn main {
  for s in @lib.corpus() {
    let nodes = @lib.mount_nodes(s.1)
    // 无偏移也过 apply_scroll：vis/clip 是几何的一部分（04_settings 的 body 就是滚动容器）
    let boxes = @lib.apply_scroll(@lib.layout_screen(@lib.with_values(nodes, [])), [])
    println("SCREEN|\{s.0}|\{boxes.length()}|\{@lib.layout_json(boxes)}")
  }
}
