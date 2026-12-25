/// M1-A 调用面：把布局核包成可被 JavaScript 直接调用的函数。
/// M0-D 的 `console.log` 通道是临时办法；有导出符号才算库。
///
/// 三个导出函数的契约（构建会生成 `api.d.ts`）：
///   lumen_layout(source) -> 盒表 JSON 数组
///   lumen_check(source)  -> {"mounted":n,"rejected":n,"deferred":n,"diags":[...]}
///   lumen_corpus()       -> [{"name":"01_login","source":"...\n..."}]

fn split_lines(src : String) -> Array[String] {
  let out : Array[String] = []
  for part in src.split("\n") {
    if part.length() > 0 {
      out.push(part.to_string())
    }
  }
  out
}

fn jesc(s : String) -> String {
  let mut out = ""
  for c in s {
    let n = c.to_int()
    if n == 34 {
      out = out + "\\\""
    } else if n == 92 {
      out = out + "\\\\"
    } else if n == 10 {
      out = out + "\\n"
    } else if n == 13 {
      out = out + "\\r"
    } else if n == 9 {
      out = out + "\\t"
    } else {
      out = out + c.to_string()
    }
  }
  out
}

/// 传一段 Lumen 源码（多行），返回盒表 JSON。
pub fn lumen_layout(source : String) -> String {
  let nodes = @lib.mount_nodes(split_lines(source))
  let boxes = @lib.layout_screen(nodes)
  @lib.layout_json(boxes)
}

/// 传一段源码，返回语法闸门的判定（不布局）。
pub fn lumen_check(source : String) -> String {
  let r = @lib.check_file(split_lines(source))
  let mut diags = ""
  let mut first = true
  for d in r.diags {
    if !first {
      diags = diags + ","
    }
    first = false
    diags = diags +
      "{\"code\":\"" + jesc(d.code) + "\",\"line\":" + d.line.to_string() +
      ",\"msg\":\"" + jesc(d.msg) + "\"}"
  }
  "{\"mounted\":" + r.mounted.to_string() + ",\"rejected\":" +
  r.rejected.to_string() + ",\"deferred\":" + r.deferred.to_string() +
  ",\"diags\":[" + diags + "]}"
}

/// 内置 8 屏语料原文，宿主页面不必重复抄用例。
pub fn lumen_corpus() -> String {
  let mut out = "["
  let mut first = true
  for pair in @lib.corpus() {
    if !first {
      out = out + ","
    }
    first = false
    let mut src = ""
    let mut head = true
    for line in pair.1 {
      if !head {
        src = src + "\n"
      }
      head = false
      src = src + line
    }
    out = out + "{\"name\":\"" + jesc(pair.0) + "\",\"source\":\"" + jesc(src) + "\"}"
  }
  out + "]"
}

