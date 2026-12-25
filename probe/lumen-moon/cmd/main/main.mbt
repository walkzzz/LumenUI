///|
fn parse_n(s : String, dflt : Int) -> Int {
  if s.length() == 0 {
    return dflt
  }
  let mut i = 0
  let mut acc = 0
  while i < s.length() {
    let c = s[i]
    if c < 48 || c > 57 {
      return dflt
    }
    acc = acc * 10 + (c.to_int() - 48)
    i = i + 1
  }
  acc
}

///|
fn main {
  let args = @env.args()
  let mode = if args.length() > 1 { args[1] } else { "check" }
  match mode {
    "check" => @lib.run_check()
    "iso" => @lib.run_iso()
    "bench" => {
      let n = if args.length() > 2 { parse_n(args[2], 10000) } else { 10000 }
      @lib.run_bench(n)
    }
    "layout" => {
      // layout <屏号>：把该屏算成布局 JSON 打到 stdout
      let which = if args.length() > 2 { parse_n(args[2], 1) } else { 1 }
      @lib.run_layout(which)
    }
    _ => println("usage: lumen-moon check|iso|bench [n]|layout <screen#>")
  }
}
