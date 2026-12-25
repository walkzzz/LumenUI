//! 语法层：syn 解析单行 → 自有 IR（不暴露 syn 类型）

use syn::{Expr, ExprStruct, Lit};

pub type Props = Vec<(String, Value)>;

#[derive(Clone, Debug, PartialEq)]
pub enum Value {
    Str(String),
    Int(i64),
    Float(f64),
    Bool(bool),
    Enum(String),
    /// 裸标识符（如 `Center`、`Primary`）：由 schema 按字段类型解析为枚举值
    Bare(String),
    Variant(String, Vec<Value>),
    Nested(Props),
    None_,
}

#[derive(Clone, Debug)]
pub struct Component {
    pub ty: String,
    pub props: Props,
    pub base: Option<String>,
}

#[derive(Clone, Debug)]
pub enum Record {
    Comp(Component),
    Patch { target: String, field: String, value: Value },
    DataSet { path: String, value: Value },
    Remove { target: String },
    Template { id: String, lines: usize },
}

pub struct Diag {
    pub line: usize,
    pub code: &'static str,
    pub msg: String,
}

fn lit_of(e: &Expr) -> Option<Value> {
    if let Expr::Lit(el) = e {
        match &el.lit {
            Lit::Str(s) => return Some(Value::Str(s.value())),
            Lit::Int(i) => return i.base10_parse::<i64>().ok().map(Value::Int),
            Lit::Float(f) => return f.base10_parse::<f64>().ok().map(Value::Float),
            Lit::Bool(b) => return Some(Value::Bool(b.value)),
            _ => return None,
        }
    }
    None
}

fn path_parts(p: &syn::Path) -> Vec<String> {
    p.segments.iter().map(|s| s.ident.to_string()).collect()
}

const LEN_CTORS: &[&str] = &["Px", "Pct", "Vw", "Vh"];
const COLOR_CTORS: &[&str] = &["Rgb", "Rgba", "Named"];

pub fn expr_to_value(e: &Expr) -> Result<Value, String> {
    if let Some(v) = lit_of(e) {
        return Ok(v);
    }
    match e {
        Expr::Path(p) => {
            let parts = path_parts(&p.path);
            match parts.len() {
                1 if parts[0] == "None" => Ok(Value::None_),
                1 => Ok(Value::Bare(parts[0].clone())),
                _ => Ok(Value::Enum(parts.last().unwrap().clone())),
            }
        }
        Expr::Struct(s) => Ok(Value::Nested(parse_props(&s.fields)?)),
        Expr::Call(c) => {
            if let Expr::Path(p) = &*c.func {
                let name = path_parts(&p.path).last().cloned().unwrap_or_default();
                let allowed = LEN_CTORS.contains(&name.as_str())
                    || COLOR_CTORS.contains(&name.as_str())
                    || name == "Some";
                if !allowed {
                    return Err(format!("E0 构造/调用 `{}` 不在白名单", name));
                }
                let mut args = Vec::new();
                for a in &c.args {
                    args.push(expr_to_value(a)?);
                }
                return Ok(Value::Variant(name, args));
            }
            Err("E0 非白名单调用表达式".into())
        }
        Expr::Macro(_) => Err("E0 宏调用被拒绝".into()),
        Expr::MethodCall(_) => Err("E0 方法调用被拒绝".into()),
        Expr::Binary(_) | Expr::Unary(_) => Err("E0 表达式运算被拒绝".into()),
        Expr::If(_) | Expr::Match(_) | Expr::Closure(_) | Expr::Block(_) => {
            Err("E0 控制流/闭包被拒绝".into())
        }
        Expr::Reference(_) | Expr::Array(_) | Expr::Tuple(_) => Err("E0 复合表达式被拒绝".into()),
        other => Err(format!("E0 非白名单语法节点：{}", node_name(other))),
    }
}

fn node_name(e: &Expr) -> &'static str {
    match e {
        Expr::Assign(_) => "Assign",
        Expr::Async(_) => "Async",
        Expr::Await(_) => "Await",
        Expr::Break(_) => "Break",
        Expr::Cast(_) => "Cast",
        Expr::Const(_) => "Const",
        Expr::Continue(_) => "Continue",
        Expr::Field(_) => "Field",
        Expr::ForLoop(_) => "ForLoop",
        Expr::Group(_) => "Group",
        Expr::Index(_) => "Index",
        Expr::Infer(_) => "Infer",
        Expr::Let(_) => "Let",
        Expr::Loop(_) => "Loop",
        Expr::Paren(_) => "Paren",
        Expr::Range(_) => "Range",
        Expr::RawAddr(_) => "RawAddr",
        Expr::Repeat(_) => "Repeat",
        Expr::Return(_) => "Return",
        Expr::Try(_) => "Try",
        Expr::TryBlock(_) => "TryBlock",
        Expr::Unsafe(_) => "Unsafe",
        Expr::Verbatim(_) => "Verbatim",
        Expr::While(_) => "While",
        Expr::Yield(_) => "Yield",
        _ => "Other",
    }
}

fn parse_props(fields: &syn::punctuated::Punctuated<syn::FieldValue, syn::Token![,]>) -> Result<Props, String> {
    let mut out = Props::new();
    for f in fields {
        let name = match &f.member {
            syn::Member::Named(i) => i.to_string(),
            syn::Member::Unnamed(_) => return Err("E0 不允许元组字段".into()),
        };
        out.push((name, expr_to_value(&f.expr)?));
    }
    Ok(out)
}

/// 协议归一化：把 `..BASE` 移到字段列表末尾（Rust 语法要求），
/// 使 MoonBit 形态（base 在前）与 Rust 形态（base 在后）收敛为一种可解析形态。
fn normalize_spread(s: &str) -> String {
    let bytes = s.as_bytes();
    let mut base_start = None;
    let mut i = 0;
    while i + 1 < bytes.len() {
        if bytes[i] == b'.' && bytes[i + 1] == b'.' {
            base_start = Some(i);
            break;
        }
        i += 1;
    }
    let Some(start) = base_start else { return s.to_string() };
    let rest = &s[start..];
    let end = match rest.find(|c| c == ',' || c == '}') {
        Some(e) => start + e,
        None => return s.to_string(),
    };
    let base = rest[..end - start].trim().to_string();
    let mut out = String::with_capacity(s.len());
    out.push_str(&s[..start]);
    out.push_str(s[start + (end - start)..].trim_start_matches(',').trim_start());
    if let Some(close) = out.rfind('}') {
        let mut head = out[..close].trim_end().trim_end_matches(',').to_string();
        head.push_str(&format!(", {base} "));
        out = format!("{head}}}");
    }
    out
}

/// 单行 → Record。行内语法错误返回 (code, msg)。
pub fn parse_line(line: &str) -> Result<Record, (&'static str, String)> {
    let trimmed = line.trim();
    if trimmed.is_empty() || trimmed.starts_with('#') {
        return Err(("SKIP", String::new()));
    }
    let normalized = normalize_spread(trimmed);
    let es: ExprStruct =
        syn::parse_str(&normalized).map_err(|e| ("E0", format!("行内语法不完整：{e}")))?;
    let ty = path_parts(&es.path).last().cloned().unwrap_or_default();
    let props = parse_props(&es.fields).map_err(|m| ("E0", m))?;
    let base = match &es.rest {
        Some(e) => match &**e {
            Expr::Path(p) => {
                let n = path_parts(&p.path).last().cloned().unwrap_or_default();
                if !n.starts_with("DEFAULT_") && !n.starts_with("def_") {
                    return Err(("E0", format!("展开基准 `{n}` 必须是 DEFAULT_*/def_* 常量")));
                }
                Some(n)
            }
            _ => return Err(("E0", "展开基准必须是常量路径".into())),
        },
        None => None,
    };
    let get = |k: &str| props.iter().find(|(n, _)| n == k).map(|(_, v)| v.clone());

    match ty.as_str() {
        "Patch" => {
            let target = match get("target") { Some(Value::Str(s)) => s, _ => return Err(("E1a", "Patch.target 必须是字符串".into())) };
            let field = match get("field") { Some(Value::Str(s)) => s, _ => return Err(("E1a", "Patch.field 必须是字符串".into())) };
            let value = get("value").ok_or(("E1a", "Patch.value 缺失".to_string()))?;
            Ok(Record::Patch { target, field, value })
        }
        "DataSet" => {
            let path = match get("path") { Some(Value::Str(s)) => s, _ => return Err(("E1a", "DataSet.path 必须是字符串".into())) };
            let value = get("value").ok_or(("E1a", "DataSet.value 缺失".to_string()))?;
            Ok(Record::DataSet { path, value })
        }
        "Remove" => {
            let target = match get("target") { Some(Value::Str(s)) => s, _ => return Err(("E1a", "Remove.target 必须是字符串".into())) };
            Ok(Record::Remove { target })
        }
        "Template" => {
            let id = match get("id") { Some(Value::Str(s)) => s, _ => return Err(("E1a", "Template.id 必须是字符串".into())) };
            Ok(Record::Template { id, lines: 0 })
        }
        _ => Ok(Record::Comp(Component { ty, props, base })),
    }
}
