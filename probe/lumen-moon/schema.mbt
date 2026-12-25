///|
/// 契约层：类型定义 + 对外 API。
/// 数据全部来自生成物 `schema_gen.mbt`（源：schema/lumen-schema.json）。
/// 手写字段表已删除 —— 单一事实源在 JSON，改契约请改 JSON 后重跑 tools/gen_schema.py。
#derive(Eq, Debug)
pub enum FK {
  KStr
  KInt
  KFloat
  KBool
  KEnum
  KLen
  KColor
  KStyle
  KAnim
  KBind
}

///|
pub struct FSpec {
  name : String
  k : FK
  lo : Int
  hi : Int
  opts : Array[String]
}

///|
pub fn is_component(ty : String) -> Bool {
  gen_components().contains(ty)
}

///|
pub fn is_container(ty : String) -> Bool {
  gen_containers().contains(ty)
}

///|
/// 组件 → 字段表；未知组件返回 None（由校验层报 E1c）
pub fn fields_of(ty : String) -> Array[FSpec]? {
  gen_fields(ty)
}

///|
pub fn anims() -> Array[String] {
  gen_anims()
}

///|
pub fn find_spec(list : Array[FSpec], name : String) -> FSpec? {
  let mut i = 0
  while i < list.length() {
    if list[i].name == name {
      return Some(list[i])
    }
    i = i + 1
  }
  None
}

