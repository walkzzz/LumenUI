///|
/// 生成物，请勿手改。
/// 源：schema/lumen-schema.json ｜ 生成器：tools/gen_schema.py
/// 改契约请改 JSON 后重跑生成器（准出判据 E2/E4）。

///|
pub fn gen_components() -> Array[String] {
  ["Column", "Row", "Stack", "ScrollView", "Text", "Button", "Image", "Divider", "ListTile", "Dialog", "Card", "Badge", "Avatar", "Icon", "Checkbox", "Switch", "Slider", "Tabs", "ProgressBar", "Toast", "TextField"]
}

///|
pub fn gen_containers() -> Array[String] {
  ["Column", "Row", "Stack", "ScrollView", "Dialog", "Card", "Tabs"]
}

///|
pub fn gen_anims() -> Array[String] {
  ["FadeIn", "FadeOut", "SlideUp", "SlideDown", "SlideLeft", "SlideRight", "ZoomIn", "ZoomOut", "BounceIn", "BlurIn", "BlurOut", "FlipX", "FlipY", "SlideUpFade", "SlideDownFade", "Shimmer", "Pulse", "GlowPulse", "Jelly", "Typewriter", "GradientFlow", "ParticleFloat", "ScrollFadeIn", "ScrollSlideUp", "ScrollZoomIn"]
}

///|
pub fn gen_fields(ty : String) -> Array[FSpec]? {
  let common : Array[FSpec] = [
    { name: "id", k: KStr, lo: 0, hi: 0, opts: [] },
    { name: "parent_id", k: KBind, lo: 0, hi: 0, opts: [] },
    { name: "alignment", k: KEnum, lo: 0, hi: 0, opts: ["TopLeft", "TopCenter", "TopRight", "CenterLeft", "Center", "CenterRight", "BottomLeft", "BottomCenter", "BottomRight"] },
    { name: "offset_x", k: KInt, lo: -4096, hi: 4096, opts: [] },
    { name: "offset_y", k: KInt, lo: -4096, hi: 4096, opts: [] },
    { name: "width", k: KLen, lo: 0, hi: 0, opts: [] },
    { name: "height", k: KLen, lo: 0, hi: 0, opts: [] },
    { name: "visible", k: KBool, lo: 0, hi: 0, opts: [] },
    { name: "selected", k: KBool, lo: 0, hi: 0, opts: [] },
    { name: "style", k: KStyle, lo: 0, hi: 0, opts: [] },
    { name: "enter", k: KAnim, lo: 0, hi: 0, opts: [] },
    { name: "exit", k: KAnim, lo: 0, hi: 0, opts: [] },
    { name: "on_tap", k: KBind, lo: 0, hi: 0, opts: [] },
  ]
  match ty {
    "Column" => {
      let out = common.copy()
      out.push({ name: "spacing", k: KInt, lo: 0, hi: 512, opts: [] })
      out.push({ name: "align", k: KEnum, lo: 0, hi: 0, opts: ["TopLeft", "TopCenter", "TopRight", "CenterLeft", "Center", "CenterRight", "BottomLeft", "BottomCenter", "BottomRight"] })
      out.push({ name: "padding", k: KInt, lo: 0, hi: 512, opts: [] })
      Some(out)
    }
    "Row" => {
      let out = common.copy()
      out.push({ name: "spacing", k: KInt, lo: 0, hi: 512, opts: [] })
      out.push({ name: "align", k: KEnum, lo: 0, hi: 0, opts: ["TopLeft", "TopCenter", "TopRight", "CenterLeft", "Center", "CenterRight", "BottomLeft", "BottomCenter", "BottomRight"] })
      out.push({ name: "padding", k: KInt, lo: 0, hi: 512, opts: [] })
      Some(out)
    }
    "Stack" => {
      let out = common.copy()
      out.push({ name: "padding", k: KInt, lo: 0, hi: 512, opts: [] })
      Some(out)
    }
    "ScrollView" => {
      let out = common.copy()
      out.push({ name: "padding", k: KInt, lo: 0, hi: 96, opts: [] })
      out.push({ name: "direction", k: KEnum, lo: 0, hi: 0, opts: ["Vertical", "Horizontal"] })
      out.push({ name: "scrollbar", k: KEnum, lo: 0, hi: 0, opts: ["Auto", "Hidden", "Thin", "Rounded"] })
      out.push({ name: "bounce", k: KBool, lo: 0, hi: 0, opts: [] })
      out.push({ name: "parallax", k: KFloat, lo: 0, hi: 1, opts: [] })
      Some(out)
    }
    "Text" => {
      let out = common.copy()
      out.push({ name: "text", k: KStr, lo: 0, hi: 0, opts: [] })
      out.push({ name: "size", k: KInt, lo: 8, hi: 128, opts: [] })
      out.push({ name: "weight", k: KInt, lo: 100, hi: 900, opts: [] })
      out.push({ name: "color", k: KColor, lo: 0, hi: 0, opts: [] })
      out.push({ name: "max_lines", k: KInt, lo: 0, hi: 100, opts: [] })
      out.push({ name: "text_from", k: KBind, lo: 0, hi: 0, opts: [] })
      Some(out)
    }
    "Button" => {
      let out = common.copy()
      out.push({ name: "label", k: KStr, lo: 0, hi: 0, opts: [] })
      out.push({ name: "variant", k: KEnum, lo: 0, hi: 0, opts: ["Primary", "Secondary", "Ghost", "Danger"] })
      out.push({ name: "enabled", k: KBool, lo: 0, hi: 0, opts: [] })
      out.push({ name: "loading", k: KBool, lo: 0, hi: 0, opts: [] })
      Some(out)
    }
    "Image" => {
      let out = common.copy()
      out.push({ name: "src", k: KStr, lo: 0, hi: 0, opts: [] })
      out.push({ name: "fit", k: KEnum, lo: 0, hi: 0, opts: ["Cover", "Contain", "Fill"] })
      out.push({ name: "radius", k: KInt, lo: 0, hi: 128, opts: [] })
      Some(out)
    }
    "Divider" => {
      let out = common.copy()
      out.push({ name: "thickness", k: KInt, lo: 1, hi: 16, opts: [] })
      out.push({ name: "color", k: KColor, lo: 0, hi: 0, opts: [] })
      out.push({ name: "inset", k: KInt, lo: 0, hi: 128, opts: [] })
      Some(out)
    }
    "ListTile" => {
      let out = common.copy()
      out.push({ name: "title", k: KStr, lo: 0, hi: 0, opts: [] })
      out.push({ name: "subtitle", k: KStr, lo: 0, hi: 0, opts: [] })
      out.push({ name: "trailing", k: KStr, lo: 0, hi: 0, opts: [] })
      Some(out)
    }
    "Dialog" => {
      let out = common.copy()
      out.push({ name: "title", k: KStr, lo: 0, hi: 0, opts: [] })
      out.push({ name: "closable", k: KBool, lo: 0, hi: 0, opts: [] })
      out.push({ name: "mask", k: KBool, lo: 0, hi: 0, opts: [] })
      out.push({ name: "on_close", k: KBind, lo: 0, hi: 0, opts: [] })
      Some(out)
    }
    "Card" => {
      let out = common.copy()
      out.push({ name: "title", k: KStr, lo: 0, hi: 0, opts: [] })
      out.push({ name: "padding", k: KInt, lo: 0, hi: 512, opts: [] })
      out.push({ name: "radius", k: KInt, lo: 0, hi: 64, opts: [] })
      out.push({ name: "elevation", k: KInt, lo: 0, hi: 24, opts: [] })
      Some(out)
    }
    "Badge" => {
      let out = common.copy()
      out.push({ name: "text", k: KStr, lo: 0, hi: 0, opts: [] })
      out.push({ name: "tone", k: KEnum, lo: 0, hi: 0, opts: ["Primary", "Neutral", "Warning", "Danger"] })
      out.push({ name: "max", k: KInt, lo: 0, hi: 999, opts: [] })
      Some(out)
    }
    "Avatar" => {
      let out = common.copy()
      out.push({ name: "src", k: KStr, lo: 0, hi: 0, opts: [] })
      out.push({ name: "size", k: KInt, lo: 8, hi: 256, opts: [] })
      out.push({ name: "shape", k: KEnum, lo: 0, hi: 0, opts: ["Circle", "Rounded", "Square"] })
      Some(out)
    }
    "Icon" => {
      let out = common.copy()
      out.push({ name: "name", k: KStr, lo: 0, hi: 0, opts: [] })
      out.push({ name: "size", k: KInt, lo: 8, hi: 128, opts: [] })
      out.push({ name: "color", k: KColor, lo: 0, hi: 0, opts: [] })
      Some(out)
    }
    "Checkbox" => {
      let out = common.copy()
      out.push({ name: "checked", k: KBool, lo: 0, hi: 0, opts: [] })
      out.push({ name: "label", k: KStr, lo: 0, hi: 0, opts: [] })
      out.push({ name: "enabled", k: KBool, lo: 0, hi: 0, opts: [] })
      out.push({ name: "on_change", k: KBind, lo: 0, hi: 0, opts: [] })
      Some(out)
    }
    "Switch" => {
      let out = common.copy()
      out.push({ name: "on", k: KBool, lo: 0, hi: 0, opts: [] })
      out.push({ name: "label", k: KStr, lo: 0, hi: 0, opts: [] })
      out.push({ name: "enabled", k: KBool, lo: 0, hi: 0, opts: [] })
      out.push({ name: "on_change", k: KBind, lo: 0, hi: 0, opts: [] })
      Some(out)
    }
    "Slider" => {
      let out = common.copy()
      out.push({ name: "min", k: KInt, lo: 0, hi: 1000, opts: [] })
      out.push({ name: "max", k: KInt, lo: 0, hi: 1000, opts: [] })
      out.push({ name: "value", k: KInt, lo: 0, hi: 1000, opts: [] })
      out.push({ name: "step", k: KInt, lo: 1, hi: 100, opts: [] })
      out.push({ name: "on_change", k: KBind, lo: 0, hi: 0, opts: [] })
      Some(out)
    }
    "Tabs" => {
      let out = common.copy()
      out.push({ name: "active", k: KInt, lo: 0, hi: 31, opts: [] })
      out.push({ name: "count", k: KInt, lo: 1, hi: 32, opts: [] })
      out.push({ name: "on_change", k: KBind, lo: 0, hi: 0, opts: [] })
      Some(out)
    }
    "ProgressBar" => {
      let out = common.copy()
      out.push({ name: "value", k: KInt, lo: 0, hi: 100, opts: [] })
      out.push({ name: "total", k: KInt, lo: 0, hi: 100, opts: [] })
      out.push({ name: "tone", k: KEnum, lo: 0, hi: 0, opts: ["Primary", "Neutral", "Warning", "Danger"] })
      Some(out)
    }
    "Toast" => {
      let out = common.copy()
      out.push({ name: "text", k: KStr, lo: 0, hi: 0, opts: [] })
      out.push({ name: "duration", k: KInt, lo: 0, hi: 10000, opts: [] })
      out.push({ name: "position", k: KEnum, lo: 0, hi: 0, opts: ["Top", "Center", "Bottom"] })
      Some(out)
    }
    "TextField" => {
      let out = common.copy()
      out.push({ name: "value", k: KStr, lo: 0, hi: 0, opts: [] })
      out.push({ name: "placeholder", k: KStr, lo: 0, hi: 0, opts: [] })
      out.push({ name: "max_chars", k: KInt, lo: 0, hi: 512, opts: [] })
      out.push({ name: "on_change", k: KBind, lo: 0, hi: 0, opts: [] })
      out.push({ name: "secure", k: KBool, lo: 0, hi: 0, opts: [] })
      Some(out)
    }
    _ => None
  }
}
