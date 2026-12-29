///|
/// M2-BI 悬停片段（`hover=<id>`，状态串 v8）。
///
/// 口径：
/// 1. **悬停是一段状态**：`hover=<id>` 与 focus 同族（只认精确键名 `hover`；值按逗号列表拆、
///    先到者赢；重复段先到者赢）。**库不归一这一段的写法**——宿主 pointermove 时反复改写/删掉它；
///    状态串里其余内容原样保留（hover 落在 `unknown` 段里，encode 时接在 drag 之后）。
/// 2. **可悬停 == 可聚焦 == 语义 actions 非空**（单一真源 `sem_from_boxes`）：禁用/加载中、
///    没写 on_tap 的 Button、Slider、无 on_close 的 Close、Text/Column 都不标 `hv`；
///    悬停与焦点标示的是同一批控件，两份谓词不会各自漂。
/// 3. **`hv` 是纯视图位**（第 39 盒字段，末尾）：只标 `hover` 恰好落在可悬停盒上的那一个；
///    无效/过期 hover（不存在/被隐藏/不再可悬停）一个都不标，状态串里的段仍保留（宿主的账）。
/// 4. 悬停不改几何（E86）：x/y/w/h 与无悬停时逐值相同；也不改 `fo`（焦点环与悬停环各读各的）。
pub fn parse_hover(state : String) -> String {
  let mut hover = ""
  for seg in state.split(";") {
    let s = seg.to_owned()
    match s.find("=") {
      None => ()
      Some(i) => {
        if s[:i].to_owned() == "hover" && hover == "" {
          for v in split_list(s[i + 1:].to_owned()) {
            if hover == "" {
              hover = v
            }
          }
        }
      }
    }
  }
  hover
}
