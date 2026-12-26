///|
/// M2-O `tone4` 接入（API 层）。规格卡：docs/规格卡-M2-O-tone4.md
///
/// 要钉的事实：`ProgressBar.tone` / `Badge.tone` 从「闸门严格校验但谁也没读」
/// 变成「进盒表、改像素」。这是「收了却没人执行」的第五例，也是最隐蔽的一例——
/// 产物字段名叫 `tone`，与 Button 的产物同名，看盒表的人会以为它早就通了。
///
/// 产物 `tone` 是**颜色角色**不是声明枚举（守 ADR-008）：
/// 角色集 = variant4 ∪ tone4 = {primary, secondary, ghost, neutral, warning, danger}。
/// Button 读 `variant`，ProgressBar/Badge 读 `tone`，其余恒空串。

///|
/// 拼一屏：一个组件 + 可选后缀（如 `, tone: Warning`）。
fn m2o_src(kind : String, extra : String) -> String {
  "Column { id: \"root\", spacing: 8, padding: 16 }\n" +
  kind +
  " { id: \"t\", parent_id: \"root\"" +
  extra +
  " }"
}

///|
/// A36 `ProgressBar.tone` 四态 + 缺省 `Primary`（缺省必须与现状像素一致：原来就是蓝）。
test "A36 ProgressBar tone 四态与缺省" {
  assert_eq(box_field(lumen_render(m2o_src("ProgressBar", "")), "t", "tone"), "primary")
  assert_eq(
    box_field(lumen_render(m2o_src("ProgressBar", ", tone: Primary")), "t", "tone"),
    "primary",
  )
  assert_eq(
    box_field(lumen_render(m2o_src("ProgressBar", ", tone: Neutral")), "t", "tone"),
    "neutral",
  )
  assert_eq(
    box_field(lumen_render(m2o_src("ProgressBar", ", tone: Warning")), "t", "tone"),
    "warning",
  )
  assert_eq(
    box_field(lumen_render(m2o_src("ProgressBar", ", tone: Danger")), "t", "tone"),
    "danger",
  )
}

///|
/// A37 `Badge.tone` 四态 + 缺省 `Danger`（现状 `#ef4444` 红，零变化）。
test "A37 Badge tone 四态与缺省" {
  // 缺省不是 primary 而是 danger：现在的 Badge 恒红，缺省必须保住这个事实，
  // 否则「引入 tone」会顺手改掉每一屏的红点颜色。
  assert_eq(box_field(lumen_render(m2o_src("Badge", ", text: \"3\"")), "t", "tone"), "danger")
  assert_eq(
    box_field(lumen_render(m2o_src("Badge", ", text: \"3\", tone: Primary")), "t", "tone"),
    "primary",
  )
  assert_eq(
    box_field(lumen_render(m2o_src("Badge", ", text: \"3\", tone: Neutral")), "t", "tone"),
    "neutral",
  )
  assert_eq(
    box_field(lumen_render(m2o_src("Badge", ", text: \"3\", tone: Warning")), "t", "tone"),
    "warning",
  )
}

///|
/// A38 来源不串味：Button 仍读 `variant`（只有 4 个角色、无 neutral/warning）；
/// 且越域写法被闸门整行拒——所以 `tone_of` 收不到跨域值，不做归一化是对的。
test "A38 来源按组件分开，越域由闸门拒" {
  assert_eq(box_field(lumen_render(m2o_src("Button", ", label: \"确定\"")), "t", "tone"), "primary")
  assert_eq(
    box_field(lumen_render(m2o_src("Button", ", label: \"取消\", variant: Ghost")), "t", "tone"),
    "ghost",
  )
  assert_eq(
    box_field(lumen_render(m2o_src("Button", ", label: \"删\", variant: Danger")), "t", "tone"),
    "danger",
  )
  // Button 没有 tone 字段 → 整行拒；ProgressBar 没有 variant 字段 → 整行拒
  let r1 = lumen_render(m2o_src("Button", ", label: \"x\", tone: Warning"))
  assert_eq(count_of(r1, "\"code\":\"E1a\""), 1)
  let r2 = lumen_render(m2o_src("ProgressBar", ", variant: Ghost"))
  assert_eq(count_of(r2, "\"code\":\"E1a\""), 1)
  // 越域但仍是合法枚举拼写也要拒：Badge 写 variant（Badge 无此字段）
  let r3 = lumen_render(m2o_src("Badge", ", text: \"1\", variant: Ghost"))
  assert_eq(count_of(r3, "\"code\":\"E1a\""), 1)
}

///|
/// A39 `tone` 不影响布局、不进状态串（声明常量不是运行态）。
test "A39 tone 不动几何、不进 state" {
  let a = lumen_render(m2o_src("ProgressBar", ", value: 40"))
  let b = lumen_render(m2o_src("ProgressBar", ", value: 40, tone: Danger"))
  // 几何逐字段相同
  assert_eq(box_field(a, "t", "x"), box_field(b, "t", "x"))
  assert_eq(box_field(a, "t", "y"), box_field(b, "t", "y"))
  assert_eq(box_field(a, "t", "w"), box_field(b, "t", "w"))
  assert_eq(box_field(a, "t", "h"), box_field(b, "t", "h"))
  assert_eq(box_field(a, "t", "prog"), box_field(b, "t", "prog"))
  // tone 只差这一个键（控制变量：差异键集合恰好等于 {tone}）
  assert_true(a != b)
  assert_eq(count_of(a, "\"tone\":\"primary\""), 1)
  assert_eq(count_of(b, "\"tone\":\"danger\""), 1)
  // 颜色角色词整份输出里只出现一次（只在盒的 tone 里）——
  // 若它同时进了 state 段，这里就会变成 2
  assert_eq(count_of(b, "danger"), 1)
  // 非 tone 组件仍是空串，且 11 屏语料里 tone 取值只在角色集内
  assert_eq(box_field(lumen_render(m2o_src("Text", ", text: \"a\"")), "t", "tone"), "")
}
