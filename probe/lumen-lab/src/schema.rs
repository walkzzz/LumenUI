//! Schema：组件字段契约的单一来源（原型版，10 个组件）

#[derive(Clone, Copy, Debug)]
pub enum FT {
    Str(usize),
    Int(i64, i64),
    Float(f64, f64),
    Bool,
    Enum(&'static [&'static str]),
    Len,
    Color,
    Style,
    Anim,
    Bind,
}

#[derive(Clone, Copy, Debug)]
pub struct Field {
    pub name: &'static str,
    pub ft: FT,
    pub required: bool,
}

pub const ALIGN9: &[&str] = &[
    "TopLeft", "TopCenter", "TopRight",
    "CenterLeft", "Center", "CenterRight",
    "BottomLeft", "BottomCenter", "BottomRight",
];
pub const DIR: &[&str] = &["Vertical", "Horizontal"];
pub const SCROLLBAR: &[&str] = &["Auto", "Hidden", "Thin", "Rounded"];
pub const FIT: &[&str] = &["Cover", "Contain", "Fill"];
pub const VARIANT: &[&str] = &["Primary", "Secondary", "Ghost", "Danger"];
pub const ANIMS: &[&str] = &[
    "FadeIn", "FadeOut", "SlideUp", "SlideDown", "SlideLeft", "SlideRight",
    "ZoomIn", "ZoomOut", "BounceIn", "BlurIn", "BlurOut", "FlipX", "FlipY",
    "SlideUpFade", "SlideDownFade", "Shimmer", "Pulse", "GlowPulse", "Jelly",
    "Typewriter", "GradientFlow", "ParticleFloat", "ScrollFadeIn", "ScrollSlideUp",
    "ScrollZoomIn",
];

pub const COMPONENTS: &[&str] = &[
    "Column", "Row", "Stack", "ScrollView", "Text", "Button", "Image", "Divider",
    "ListTile", "Dialog",
];

pub fn is_component(ty: &str) -> bool {
    COMPONENTS.iter().any(|c| *c == ty)
}

fn common() -> Vec<Field> {
    vec![
        Field { name: "id", ft: FT::Str(32), required: true },
        Field { name: "parent_id", ft: FT::Bind, required: false },
        Field { name: "alignment", ft: FT::Enum(ALIGN9), required: false },
        Field { name: "offset_x", ft: FT::Int(-4096, 4096), required: false },
        Field { name: "offset_y", ft: FT::Int(-4096, 4096), required: false },
        Field { name: "width", ft: FT::Len, required: false },
        Field { name: "height", ft: FT::Len, required: false },
        Field { name: "visible", ft: FT::Bool, required: false },
        Field { name: "style", ft: FT::Style, required: false },
        Field { name: "enter", ft: FT::Anim, required: false },
        Field { name: "exit", ft: FT::Anim, required: false },
    ]
}

pub fn fields_of(ty: &str) -> Option<Vec<Field>> {
    let mut v = common();
    let extra: &[(&'static str, FT)] = match ty {
        "Column" | "Row" => &[
            ("spacing", FT::Int(0, 512)),
            ("align", FT::Enum(ALIGN9)),
            ("padding", FT::Int(0, 512)),
        ],
        "Stack" => &[("padding", FT::Int(0, 512))],
        "ScrollView" => &[
            ("direction", FT::Enum(DIR)),
            ("scrollbar", FT::Enum(SCROLLBAR)),
            ("bounce", FT::Bool),
            ("parallax", FT::Float(0.0, 1.0)),
        ],
        "Text" => &[
            ("text", FT::Str(512)),
            ("size", FT::Int(8, 128)),
            ("weight", FT::Int(100, 900)),
            ("color", FT::Color),
            ("max_lines", FT::Int(0, 100)),
        ],
        "Button" => &[
            ("label", FT::Str(128)),
            ("variant", FT::Enum(VARIANT)),
            ("enabled", FT::Bool),
            ("loading", FT::Bool),
            ("on_tap", FT::Bind),
        ],
        "Image" => &[
            ("src", FT::Str(1024)),
            ("fit", FT::Enum(FIT)),
            ("radius", FT::Int(0, 128)),
        ],
        "Divider" => &[
            ("thickness", FT::Int(1, 16)),
            ("color", FT::Color),
            ("inset", FT::Int(0, 128)),
        ],
        "ListTile" => &[
            ("title", FT::Str(128)),
            ("subtitle", FT::Str(256)),
            ("trailing", FT::Str(64)),
            ("on_tap", FT::Bind),
        ],
        "Dialog" => &[
            ("title", FT::Str(128)),
            ("closable", FT::Bool),
            ("mask", FT::Bool),
            ("on_close", FT::Bind),
        ],
        _ => return None,
    };
    for (n, ft) in extra {
        v.push(Field { name: n, ft: *ft, required: false });
    }
    Some(v)
}
