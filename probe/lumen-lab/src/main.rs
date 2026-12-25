//! Lumen 协议原型探针：解析 / 校验 / 变异检测 / 延迟基准

mod parse;
mod schema;
mod validate;

use parse::parse_line;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::Instant;
use validate::Validator;

fn lumen_files(dir: &Path) -> Vec<PathBuf> {
    let mut v: Vec<PathBuf> = fs::read_dir(dir)
        .expect("dir")
        .filter_map(|e| e.ok())
        .map(|e| e.path())
        .filter(|p| p.extension().map(|x| x == "lumen").unwrap_or(false))
        .collect();
    v.sort();
    v
}

fn lines_of(p: &Path) -> Vec<String> {
    fs::read_to_string(p)
        .unwrap_or_default()
        .lines()
        .map(|s| s.to_string())
        .filter(|s| !s.trim().is_empty() && !s.trim().starts_with('#'))
        .collect()
}

fn cmd_check(dir: &Path) {
    let mut total_lines = 0;
    let mut total_bad = 0;
    let mut by_code: std::collections::BTreeMap<&str, usize> = Default::default();
    let mut examples: Vec<String> = Vec::new();

    for f in lumen_files(dir) {
        let mut v = Validator::new();
        let lines = lines_of(&f);
        let n = lines.len();
        total_lines += n;
        for (i, l) in lines.iter().enumerate() {
            match parse_line(l) {
                Ok(rec) => v.feed(i + 1, rec),
                Err(("SKIP", _)) => {}
                Err((code, msg)) => v.diags.push(parse::Diag { line: i + 1, code, msg }),
            }
        }
        let bad_lines: std::collections::BTreeSet<usize> = v.diags.iter().map(|d| d.line).collect();
        total_bad += bad_lines.len();
        for d in &v.diags {
            *by_code.entry(d.code).or_default() += 1;
            if examples.len() < 40 {
                examples.push(format!(
                    "{}:{} [{}] {}",
                    f.file_name().unwrap().to_string_lossy(),
                    d.line,
                    d.code,
                    d.msg
                ));
            }
        }
        println!(
            "{:<28} lines={:<3} bad_lines={:<3} diags={} mounted={}",
            f.file_name().unwrap().to_string_lossy(),
            n,
            bad_lines.len(),
            v.diags.len(),
            v.ids.len()
        );
    }
    println!("---");
    println!("总行数={total_lines} 首过失败行={total_bad}");
    for (k, c) in &by_code {
        println!("  {k} × {c}");
    }
    println!("--- 诊断样例 ---");
    for e in &examples {
        println!("{e}");
    }
}

fn cmd_bench(dir: &Path, target: usize) {
    let mut pool: Vec<String> = Vec::new();
    for f in lumen_files(dir) {
        pool.extend(lines_of(&f));
    }
    assert!(!pool.is_empty());
    let mut samples = Vec::with_capacity(target);
    let mut v = Validator::new();
    let mut i = 0;
    let mut n = 0;
    while n < target {
        let l = &pool[i % pool.len()];
        let t = Instant::now();
        if let Ok(rec) = parse_line(l) {
            v.feed(n, rec);
        }
        samples.push(t.elapsed().as_nanos() as f64 / 1000.0);
        if v.comps > 1800 {
            v = Validator::new();
        }
        i += 1;
        n += 1;
    }
    samples.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let pick = |q: f64| samples[((samples.len() as f64 - 1.0) * q) as usize];
    println!(
        "n={} p50={:.1}µs p95={:.1}µs p99={:.1}µs max={:.1}µs mean={:.1}µs",
        samples.len(),
        pick(0.50),
        pick(0.95),
        pick(0.99),
        samples[samples.len() - 1],
        samples.iter().sum::<f64>() / samples.len() as f64
    );
}

/// 变异检测：对每种错误类型做 N 次注入，统计是否被判出
fn cmd_mutate(dir: &Path) {
    let mut kinds: std::collections::BTreeMap<&str, (usize, usize)> = Default::default();
    let mut miss: Vec<String> = Vec::new();

    for f in lumen_files(dir) {
        for line in lines_of(&f) {
            let mut trials: Vec<(&'static str, String)> = Vec::new();

            if line.contains("spacing: ") {
                trials.push(("字段名拼错", line.replace("spacing: ", "spacingg: ")));
                trials.push(("数值越界", {
                    let mut s = line.clone();
                    if let Some(pos) = s.find("spacing: ") {
                        let rest = &s[pos + 9..];
                        let end = rest.find(',').unwrap_or(rest.len());
                        s.replace_range(pos + 9..pos + 9 + end, "9999");
                    }
                    s
                }));
                trials.push(("类型错（数字→字符串）", line.replace("spacing: ", "spacing: \"")));
            }
            if line.contains("..DEFAULT_") {
                // 展开基准位置互换：把 ..BASE 挪到末尾
                let mut s = line.clone();
                if let Some(start) = s.find("..DEFAULT_") {
                    let rest = &s[start..];
                    let end = rest.find(',').map(|e| e + 1).unwrap_or(rest.len());
                    let base = rest[..end].trim_end_matches(',').trim().to_string();
                    s.replace_range(start..start + end, "");
                    let close = s.rfind('}').unwrap_or(s.len());
                    s.insert_str(close, &format!(", {base} "));
                    trials.push(("展开基准位置互换", s));
                }
            }
            if line.contains("TopLeft") {
                trials.push(("枚举值拼错", line.replace("TopLeft", "Topleftt")));
            }
            if line.contains("id: ") {
                trials.push(("缺 id 字段", {
                    let mut s = String::new();
                    let mut rest = line.as_str();
                    let mut skipped = false;
                    while let Some(p) = rest.find("id: \"") {
                        if skipped || p > 0 {
                            s.push_str(&rest[..p]);
                        }
                        if let Some(e) = rest[p..].find("\",") {
                            rest = &rest[p + e + 2..];
                            skipped = true;
                            break;
                        } else {
                            break;
                        }
                    }
                    s.push_str(rest);
                    s
                }));
                trials.push(("括号不闭合", line.trim_end_matches('}').to_string()));
            }

            for (kind, mutated) in trials {
                if mutated.trim() == line.trim() {
                    continue;
                }
                let mut v = Validator::new();
                let detected = match parse_line(&mutated) {
                    Ok(rec) => {
                        v.feed(1, rec);
                        !v.diags.is_empty()
                    }
                    Err(("SKIP", _)) => false,
                    Err(_) => true,
                };
                let e = kinds.entry(kind).or_default();
                e.1 += 1;
                if detected {
                    e.0 += 1;
                } else if miss.len() < 12 {
                    miss.push(format!("[{kind}] 未检出：{mutated}"));
                }
            }
        }
    }

    println!("变异检测（每类注入次数 / 检出次数）：");
    let (mut hit, mut all) = (0, 0);
    for (k, (d, t)) in &kinds {
        hit += d;
        all += t;
        println!("  {:<22} {}/{}", k, d, t);
    }
    println!("合计 {}/{} = {:.1}%", hit, all, 100.0 * hit as f64 / all as f64);
    if !miss.is_empty() {
        println!("--- 漏检样例 ---");
        for m in miss {
            println!("{m}");
        }
    }
}

/// 结构体写法 vs JSON 写法的字符量对比（逐屏）
fn cmd_stats(lumen: &Path, json_dir: &Path) {
    println!("{:<24} {:>8} {:>8} {:>7}", "screen", "lumen_ch", "json_ch", "ratio");
    let mut tl = 0usize;
    let mut tj = 0usize;
    for f in lumen_files(lumen) {
        let stem = f.file_stem().unwrap().to_string_lossy().to_string();
        let lch = fs::read_to_string(&f).map(|s| s.chars().count()).unwrap_or(0);
        let jp = json_dir.join(format!("{stem}.json"));
        let jch = fs::read_to_string(&jp).map(|s| s.chars().count()).unwrap_or(0);
        if jch > 0 {
            tl += lch;
            tj += jch;
        }
        println!("{:<24} {:>8} {:>8} {:>7.2}", stem, lch, jch, lch as f64 / jch.max(1) as f64);
    }
    println!("{:<24} {:>8} {:>8} {:>7.2}", "TOTAL", tl, tj, tl as f64 / tj.max(1) as f64);
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let cmd = args.get(1).map(|s| s.as_str()).unwrap_or("check");
    match cmd {
        "check" => cmd_check(Path::new(args.get(2).map(|s| s.as_str()).unwrap_or("assets/screens_lumen"))),
        "bench" => cmd_bench(
            Path::new(args.get(2).map(|s| s.as_str()).unwrap_or("assets/screens_lumen")),
            args.get(3).and_then(|s| s.parse().ok()).unwrap_or(1000),
        ),
        "mutate" => cmd_mutate(Path::new(args.get(2).map(|s| s.as_str()).unwrap_or("assets/screens_lumen"))),
        "stats" => cmd_stats(
            Path::new(args.get(2).map(|s| s.as_str()).unwrap_or("assets/screens_lumen")),
            Path::new(args.get(3).map(|s| s.as_str()).unwrap_or("assets/screens_json")),
        ),
        other => println!("unknown cmd {other}"),
    }
}

