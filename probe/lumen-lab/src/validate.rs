//! 语义层：schema 校验 + 结构校验 + 配额

use crate::parse::{Component, Diag, Props, Record, Value};
use crate::schema::{fields_of, is_component, FT, COMPONENTS};

pub struct Validator {
    pub ids: Vec<String>,
    pub pending: Vec<(usize, String, String)>, // (line, id, parent)
    pub comps: usize,
    pub quota_comps: usize,
    pub quota_depth: usize,
    pub diags: Vec<Diag>,
}

impl Validator {
    pub fn new() -> Self {
        Self {
            ids: Vec::new(),
            pending: Vec::new(),
            comps: 0,
            quota_comps: 2048,
            quota_depth: 32,
            diags: Vec::new(),
        }
    }

    fn err(&mut self, line: usize, code: &'static str, msg: impl Into<String>) {
        self.diags.push(Diag { line, code, msg: msg.into() });
    }

    pub fn feed(&mut self, line_no: usize, rec: Record) {
        match rec {
            Record::Comp(c) => self.check_component(line_no, c),
            Record::Patch { target, field, value } => {
                if !self.ids.iter().any(|i| *i == target) {
                    self.err(line_no, "E2", format!("Patch 目标 `{target}` 不存在（可接受：延迟挂载）"));
                    return;
                }
                if let Err((code, m)) = check_value(FT::Str(64), &Value::Str(field.clone())) {
                    self.err(line_no, code, m);
                }
                let _ = value;
            }
            Record::DataSet { path, .. } => {
                if !path.starts_with('$') || path.len() < 2 || path.len() > 128 {
                    self.err(line_no, "E1c", format!("数据路径 `{path}` 非法（须 $ 开头，2..128）"));
                }
            }
            Record::Remove { target } => {
                if !self.ids.iter().any(|i| *i == target) {
                    self.err(line_no, "E2", format!("Remove 目标 `{target}` 不存在"));
                } else {
                    self.ids.retain(|i| *i != target);
                }
            }
            Record::Template { .. } => {}
        }
    }

    fn check_component(&mut self, line_no: usize, c: Component) {
        self.comps += 1;
        if self.comps > self.quota_comps {
            self.err(line_no, "E3", format!("组件数超配额 {}", self.quota_comps));
            return;
        }
        if !is_component(&c.ty) {
            self.err(line_no, "E1a", format!("未注册组件 `{}`（catalog 内：{}）", c.ty, COMPONENTS.join("/")));
            return;
        }
        let schema = fields_of(&c.ty).unwrap();

        // id
        let id = match c.props.iter().find(|(n, _)| n == "id") {
            Some((_, Value::Str(s))) if !s.is_empty() && s.len() <= 32 => s.clone(),
            Some(_) => {
                self.err(line_no, "E1a", "id 必须是 1..32 的字符串");
                return;
            }
            None => {
                self.err(line_no, "E1a", format!("{} 缺少必填字段 id", c.ty));
                return;
            }
        };
        if self.ids.iter().any(|i| *i == id) {
            self.err(line_no, "E1b", format!("结构流中 ID `{id}` 重复"));
            return;
        }

        // 字段
        for (name, val) in &c.props {
            match schema.iter().find(|f| f.name == name) {
                None => self.err(line_no, "E1a", format!("{} 无字段 `{}`", c.ty, name)),
                Some(f) => {
                    if let Err((code, m)) = check_value(f.ft, val) {
                        self.err(line_no, code, format!("{}.{} : {}", c.ty, name, m));
                    }
                }
            }
        }

        // 父级
        if let Some((_, pv)) = c.props.iter().find(|(n, _)| n == "parent_id") {
            let parent = match pv {
                Value::Str(s) => Some(s.clone()),
                Value::Variant(n, a) if n == "Some" => match a.first() {
                    Some(Value::Str(s)) => Some(s.clone()),
                    _ => None,
                },
                Value::None_ => None,
                _ => {
                    self.err(line_no, "E1a", "parent_id 必须是字符串 / Some(字符串) / None");
                    None
                }
            };
            if let Some(p) = parent {
                if !self.ids.iter().any(|i| *i == p) {
                    self.pending.push((line_no, id.clone(), p.clone()));
                    self.err(line_no, "E2", format!("父级 `{p}` 尚未出现（进入延迟挂载队列）"));
                }
            }
        }

        self.ids.push(id);
    }
}

fn check_value(ft: FT, v: &Value) -> Result<(), (&'static str, String)> {
    match (ft, v) {
        (FT::Str(n), Value::Str(s)) => {
            if s.chars().count() > n {
                Err(("E1a", format!("字符串超长（{} > {n} 字符）", s.chars().count())))
            } else {
                Ok(())
            }
        }
        (FT::Int(a, b), Value::Int(i)) => {
            if *i < a || *i > b {
                Err(("E1a", format!("整数越界（{i} 不在 [{a},{b}]）")))
            } else {
                Ok(())
            }
        }
        (FT::Float(a, b), Value::Float(f)) => {
            if f.is_nan() || *f < a || *f > b {
                Err(("E1a", format!("浮点越界（{f} 不在 [{a},{b}]）")))
            } else {
                Ok(())
            }
        }
        (FT::Float(a, b), Value::Int(i)) => {
            let f = *i as f64;
            if f < a || f > b {
                Err(("E1a", format!("数值越界（{i} 不在 [{a},{b}]）")))
            } else {
                Ok(())
            }
        }
        (FT::Bool, Value::Bool(_)) => Ok(()),
        (FT::Enum(set), Value::Bare(name)) => {
            if set.contains(&name.as_str()) {
                Ok(())
            } else {
                Err(("E1a", format!("裸值 `{name}` 不是该字段的合法枚举（允许 {set:?}）")))
            }
        }
        (FT::Enum(set), Value::Enum(variant)) => {
            if set.contains(&variant.as_str()) {
                Ok(())
            } else {
                Err(("E1a", format!("枚举值 `{variant}` 不在允许集合 {set:?}")))
            }
        }
        (FT::Len, Value::Bare(e)) if e == "Auto" => Ok(()),
        (FT::Len, Value::Enum(e)) if e == "Auto" => Ok(()),
        (FT::Len, Value::Variant(n, a))
            if matches!(n.as_str(), "Px" | "Pct" | "Vw" | "Vh") && a.len() == 1 =>
        {
            match &a[0] {
                Value::Int(i) if *i >= 0 && *i <= 20000 => Ok(()),
                Value::Int(i) => Err(("E1a", format!("Length 取值越界（{i}）"))),
                _ => Err(("E1a", "Length 构造器需要整型参数".into())),
            }
        }
        (FT::Color, Value::Variant(n, a)) => match (n.as_str(), a.len()) {
            ("Rgb", 3) | ("Rgba", 4) => {
                for x in a {
                    match x {
                        Value::Int(i) if (0..=255).contains(i) => {}
                        _ => return Err(("E1a", "颜色分量须为 0..255 整数".into())),
                    }
                }
                Ok(())
            }
            ("Named", 1) => match &a[0] {
                Value::Str(_) => Ok(()),
                _ => Err(("E1a", "Named 需要字符串".into())),
            },
            _ => Err(("E1a", format!("颜色构造 `{n}` 参数个数不对"))),
        },
        (FT::Style, Value::Nested(props)) => check_style(props),
        (FT::Anim, Value::Bare(e)) => {
            if crate::schema::ANIMS.contains(&e.as_str()) {
                Ok(())
            } else {
                Err(("E1a", format!("动画 `{e}` 未注册")))
            }
        }
        (FT::Anim, Value::Enum(e)) => {
            if crate::schema::ANIMS.contains(&e.as_str()) {
                Ok(())
            } else {
                Err(("E1a", format!("动画 `{e}` 未注册")))
            }
        }
        (FT::Bind, Value::Str(s)) => {
            if s.len() <= 128 {
                Ok(())
            } else {
                Err(("E1c", "绑定/事件串超长".into()))
            }
        }
        (FT::Bind, Value::Variant(n, a)) if n == "Some" && a.len() == 1 => check_value(FT::Bind, &a[0]),
        (FT::Bind, Value::None_) => Ok(()),
        (ft, v) => Err(("E1a", format!("类型不匹配：期望 {:?}，实得 {:?}", ft, v))),
    }
}

fn check_style(props: &Props) -> Result<(), (&'static str, String)> {
    const ALLOWED: &[(&str, FT)] = &[
        ("radius", FT::Int(0, 128)),
        ("border_width", FT::Int(0, 8)),
        ("opacity", FT::Float(0.0, 1.0)),
        ("blur", FT::Float(0.0, 64.0)),
        ("bg", FT::Color),
        ("border", FT::Color),
    ];
    for (n, v) in props {
        match ALLOWED.iter().find(|(a, _)| a == n) {
            None => return Err(("E1a", format!("CommonStyle 无字段 `{n}`"))),
            Some((_, ft)) => check_value(*ft, v)?,
        }
    }
    Ok(())
}
