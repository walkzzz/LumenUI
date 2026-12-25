///|
/// 驱动层：check / iso / bench
fn sort_doubles(a : Array[Double]) -> Array[Double] {
  let out = a.copy()
  let n = out.length()
  let mut i = 1
  while i < n {
    let key = out[i]
    let mut j = i - 1
    while j >= 0 && out[j] > key {
      out[j + 1] = out[j]
      j = j - 1
    }
    out[j + 1] = key
    i = i + 1
  }
  out
}

///|
fn pct(sorted : Array[Double], p : Double) -> Double {
  let n = sorted.length()
  if n == 0 {
    return 0.0
  }
  let mut idx = ((n.to_double() - 1.0) * p).to_int()
  if idx < 0 {
    idx = 0
  }
  if idx >= n {
    idx = n - 1
  }
  sorted[idx]
}

///|
pub fn run_check() -> Unit {
  let files = corpus()
  let mut total = 0
  let mut failed = 0
  let codes : Array[(String, Int)] = []
  for item in files {
    let name = item.0
    let lines = item.1
    let res = check_file(lines)
    total = total + lines.length()
    let mut line_fail = 0
    for d in res.diags {
      if d.code == "E0" || d.code == "E1a" || d.code == "E1b" || d.code == "E1c" {
        line_fail = line_fail + 1
        failed = failed + 1
        println("  [\{d.code}] \{name}:\{d.line}  \{d.msg}")
      }
      let mut found = false
      let mut k = 0
      while k < codes.length() {
        if codes[k].0 == d.code {
          codes[k] = (d.code, codes[k].1 + 1)
          found = true
        }
        k = k + 1
      }
      if !found {
        codes.push((d.code, 1))
      }
    }
    println(
      "\{name}: lines=\{lines.length()} mounted=\{res.mounted} rejected=\{res.rejected} deferred=\{res.deferred} fail_lines=\{line_fail}",
    )
  }
  println("")
  println("== TOTAL lines=\{total} fail_lines=\{failed} pass=\{total - failed} ==")
  for c in codes {
    println("   \{c.0} x \{c.1}")
  }
}

///|
pub fn run_iso() -> Unit {
  let lines = isolation()
  let res = check_file(lines)
  println(
    "isolation: lines=\{lines.length()} mounted=\{res.mounted} rejected=\{res.rejected} deferred=\{res.deferred} diags=\{res.diags.length()}",
  )
  for d in res.diags {
    println("  [\{d.code}] line \{d.line}  \{d.msg}")
  }
}

///|
/// 单行 parse+check 延迟：n 次采样，输出 p50/p95/p99/max（纳秒）
pub fn run_bench(n : Int) -> Unit {
  let files = corpus()
  let lines : Array[String] = []
  for item in files {
    for l in item.1 {
      lines.push(l)
    }
  }
  let k = lines.length()
  // 预热
  let mut w = 0
  while w < 500 {
    let _ = check_line(lines[w % k], 1, [], [])
    w = w + 1
  }
  let samples : Array[Double] = []
  let mut i = 0
  let ids : Array[String] = []
  let kinds : Array[(String, String)] = []
  while i < n {
    let line = lines[i % k]
    let t0 = @bench.monotonic_clock_start()
    let _ = check_line(line, 1, ids, kinds)
    let dt = @bench.monotonic_clock_end(t0)
    samples.push(dt)
    i = i + 1
  }
  let s = sort_doubles(samples)
  let mut sum = 0.0
  for v in s {
    sum = sum + v
  }
  println("n=\{n} lines=\{k}")
  println("p50=\{pct(s, 0.50)} p95=\{pct(s, 0.95)} p99=\{pct(s, 0.99)} max=\{s[s.length() - 1]} mean=\{sum / n.to_double()}")
}
