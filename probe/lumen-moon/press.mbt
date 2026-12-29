///|
/// M2-BJ 按下片段（`press=<id>`，状态串 v9）。
///
/// 口径：
/// 1. **按下是一段状态**：`press=<id>` 与 focus/hover 同族（只认精确键名 `press`；值按逗号列表拆、
///    先到者赢；重复段先到者赢）。**库不归一这一段的写法**——宿主 pointerdown 写、pointerup/cancel 删；
///    状态串里其余内容原样保留（press 落在 `unknown` 段里，encode 时接在 drag 之后）。
/// 2. **可按下 == 可悬停 == 可聚焦 == 语义 actions 非空**（单一真源 `sem_from_boxes`）：禁用/加载中、
///    没写 on_tap 的 Button、Slider、无 on_close 的 Close、Text/Column 都不标 `pr`；
///    按下与悬停/焦点标示的是同一批控件，三份谓词不会各自漂。
/// 3. **`pr` 是纯视图位**（第 40 盒字段，末尾）：只标 `press` 恰好落在可按下盒上的那一个；
///    无效/过期 press（不存在/被隐藏/不再可按下）一个都不标，状态串里的段仍保留（宿主的账）。
/// 4. 按下不改几何（E86）：x/y/w/h 与无按下时逐值相同；也不改 `fo`/`hv`（三条环各读各的）。
pub fn parse_press(state : String) -> String {
  let mut press = ""
  for seg in state.split(";") {
    let s = seg.to_owned()
    match s.find("=") {
      None => ()
      Some(i) => {
        if s[:i].to_owned() == "press" && press == "" {
          for v in split_list(s[i + 1:].to_owned()) {
            if press == "" {
              press = v
            }
          }
        }
      }
    }
  }
  press
}
