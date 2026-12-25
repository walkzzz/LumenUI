///|
/// 语法层：Lumen 单行 → ParsedLine。
/// 路线：官方 @parser.parse_string 当语法闸门，字段值用轻量扫描器切出原始文本。
pub struct Diag {
  code : String
  line : Int
  msg : String
}

///|
pub struct ParsedLine {
  kind : String
  fields : Array[(String, String)]
}

///|
/// 注意：MoonBit 的 `String[i]` 是 UInt16 代码单元，不是 Char，因此按码点比较。
fn is_space(c : UInt16) -> Bool {
  c == 32 || c == 9 || c == 13 || c == 10
}

///|
fn is_word(c : UInt16) -> Bool {
  (c >= 97 && c <= 122) ||
  (c >= 65 && c <= 90) ||
  (c >= 48 && c <= 57) ||
  c == 95
}

///|
fn trim_view(v : StringView) -> StringView {
  let mut a = 0
  let mut b = v.length()
  while a < b && is_space(v[a]) {
    a = a + 1
  }
  while b > a && is_space(v[b - 1]) {
    b = b - 1
  }
  v[a:b]
}

///|
/// 协议归一化 N1：`Type {` → `Type::{`（MoonBit 要求类型前缀带双冒号）
fn normalize_prefix(v : StringView) -> String {
  match v.find(" {") {
    Some(i) => v[0:i].to_owned() + "::" + v[i:].to_owned()
    None => v.to_owned()
  }
}

///|
/// 在 `{ ... }` 内切出 (key, raw_value)；`..BASE` 记为 key = ".."
fn scan_fields(v : StringView) -> Array[(String, String)] {
  let out : Array[(String, String)] = []
  let n = v.length()
  let mut i = match v.find("{") {
    Some(k) => k.to_int() + 1
    None => return out
  }
  while i < n {
    while i < n && (is_space(v[i]) || v[i] == 44) {
      i = i + 1
    }
    if i >= n || v[i] == 125 {
      break
    }
    // 展开：..IDENT
    if v[i] == 46 && i + 1 < n && v[i + 1] == 46 {
      i = i + 2
      let s = i
      while i < n && is_word(v[i]) {
        i = i + 1
      }
      out.push(("..", v[s:i].to_owned()))
      continue
    }
    // key
    let ks = i
    while i < n && is_word(v[i]) {
      i = i + 1
    }
    let key = v[ks:i].to_owned()
    while i < n && is_space(v[i]) {
      i = i + 1
    }
    if i < n && v[i] == 58 {
      i = i + 1
    }
    while i < n && is_space(v[i]) {
      i = i + 1
    }
    // value：到顶层 , 或 } 为止
    let vs = i
    let mut depth = 0
    let mut in_str = false
    while i < n {
      let c = v[i]
      if in_str {
        if c == 34 {
          in_str = false
        }
      } else if c == 34 {
        in_str = true
      } else if c == 40 || c == 91 || c == 123 {
        depth = depth + 1
      } else if c == 41 || c == 93 {
        depth = depth - 1
      } else if c == 125 {
        if depth == 0 {
          break
        }
        depth = depth - 1
      } else if c == 44 && depth == 0 {
        break
      }
      i = i + 1
    }
    out.push((key, trim_view(v[vs:i]).to_owned()))
    if i < n && v[i] == 44 {
      i = i + 1
    }
  }
  out
}

///|
/// 单行 → ParsedLine。返回 (None, [Diag]) 表示该行被拒。
pub fn parse_line(raw : String, ln : Int) -> (ParsedLine?, Array[Diag]) {
  let v : StringView = raw
  let t = trim_view(v)
  if t.length() == 0 || t[0] == 35 {
    return (None, [])
  }
  // 闸门 1：官方 parser
  let src = "let __lumen = " + normalize_prefix(t)
  let (impls, reports) = @parser.parse_string(src, name="lumen")
  if reports.length() > 0 {
    return (None, [{ code: "E0", line: ln, msg: reports[0].msg }])
  }
  let arr = impls.to_array()
  if arr.length() != 1 {
    return (None, [{ code: "E0", line: ln, msg: "无法稳定识别为单一组件行" }])
  }
  // 闸门 2：必须是顶层 let = 记录字面量
  let kind = match arr[0] {
    TopLetDef(expr=Record(type_name=Some(tn), ..), ..) =>
      match tn.name {
        Ident(name=nm) => Some(nm)
        _ => None
      }
    _ => None
  }
  match kind {
    None => (None, [{ code: "E0", line: ln, msg: "行内不是「组件类型 + 记录字面量」" }])
    Some(k) => {
      let fields = scan_fields(t)
      // 协议约束：MoonBit 记录展开只接受小写基（..base），大写常量基会被 parser 直接拒
      let diags : Array[Diag] = []
      for pair in fields {
        if pair.0 == ".." {
          let base = pair.1
          if base.length() > 0 {
            let c0 = base[0]
            if c0 >= 65 && c0 <= 90 {
              diags.push({
                code: "E0",
                line: ln,
                msg: "展开基准 `\{base}` 首字母大写，MoonBit 语法只接受小写基",
              })
            }
          }
        }
      }
      if diags.length() > 0 {
        (None, diags)
      } else {
        (Some({ kind: k, fields }), [])
      }
    }
  }
}
