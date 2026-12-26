///|
/// S10 首屏不再是假输入框：phone/pwd 是 TextField，ListTile 一个都不剩。
/// 这条钉的是 D17——「看着像输入框」的 ListTile 曾经在语料里活了六轮。
test "S10 首屏两个框是 TextField 而不是 ListTile" {
  let mut src : Array[String] = []
  for it in corpus() {
    if it.0 == "01_login" {
      src = it.1
    }
  }
  assert_true(src.length() == 10)
  let nodes = check_file(src).nodes
  assert_eq(node_of(nodes, "phone").kind, "TextField")
  assert_eq(node_of(nodes, "pwd").kind, "TextField")
  // max_chars 按声明进字段（11 / 32），不靠下游猜
  assert_eq(int_field(node_of(nodes, "phone").fields, "max_chars", 0), 11)
  assert_eq(int_field(node_of(nodes, "pwd").fields, "max_chars", 0), 32)
  // 旧的两个 ListTile 必须彻底消失（同 id 换了 kind，不允许并存）
  let mut tiles = 0
  for n in nodes {
    if n.kind == "ListTile" {
      tiles = tiles + 1
    }
  }
  assert_eq(tiles, 0)
}

///|
/// S11 首屏回显：phone 无值时 `text_from` 给空串（不是占位符、也不是声明文本）。
/// 空串而非占位符是关键——占位符只属于输入框本身，回显不该把提示语复制一遍。
test "S11 首屏回显空值：text_from 给空串" {
  let mut src : Array[String] = []
  for it in corpus() {
    if it.0 == "01_login" {
      src = it.1
    }
  }
  let nodes = with_values(check_file(src).nodes, [])
  assert_eq(str_field(node_of(nodes, "echo_phone").fields, "text"), "")
  // 有值就照抄
  let filled = with_values(check_file(src).nodes, [("phone", "13800138000")])
  assert_eq(str_field(node_of(filled, "echo_phone").fields, "text"), "13800138000")
  // 输入框自己的 label 也该跟着变（值优先、占位符兜底）
  let boxes = layout_screen(filled)
  let mut phone_label = ""
  let mut echo_label = ""
  for b in boxes {
    if b.id == "phone" {
      phone_label = b.label
    }
    if b.id == "echo_phone" {
      echo_label = b.label
    }
  }
  assert_eq(phone_label, "13800138000")
  assert_eq(echo_label, "13800138000")
}
