# -*- coding: utf-8 -*-
"""M2-O 第 1 步：tone_of 支持 tone4（ProgressBar / Badge）。"""
import io

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\layout.mbt"
s = io.open(P, encoding="utf-8").read()

OLD = '''///|
fn tone_of(node : Node) -> String {
  if node.kind != "Button" {
    return ""  }
  let raw = str_field(node.fields, "variant")
  if raw == "Secondary" {
    "secondary"
  } else if raw == "Ghost" {
    "ghost"
  } else if raw == "Danger" {
    "danger"
  } else {
    // 空（没写 variant）与 Primary 都归主色；非法拼写到不了这里，闸门先拒。
    "primary"
  }
}'''

NEW = '''///|
/// M2-O：`tone` 产物是**颜色角色**，不是声明枚举（守 ADR-008）。
/// 角色集 = variant4 ∪ tone4 = {primary, secondary, ghost, neutral, warning, danger}。
///
/// 两个来源按组件分开，绝不混用：
/// - `Button` 读 `variant`（variant4：Primary/Secondary/Ghost/Danger）；
/// - `ProgressBar` / `Badge` 读 `tone`（tone4：Primary/Neutral/Warning/Danger）；
/// - 其余组件空串（不假装有语义）。
///
/// 「越域」由闸门挡（`Button { tone: … }` → `E1a: Button 无字段 tone`），
/// 所以这里收不到跨域值，**不做越域校验**——与 M2-H「不做大小写归一化」同一条理由：
/// 语法闸门已经拒掉的写法，在绘制侧再写一遍归一化就是永不执行的空话。
///
/// 缺省必须与改动前的像素一致（否则「引入 tone」会偷偷改掉每一屏的颜色）：
/// `ProgressBar` 缺省 `primary`（原来填充恒 PRIMARY 蓝），
/// `Badge` 缺省 `danger`（原来底色恒 #ef4444 红）。
/// 这两个缺省同时写进 schema 的 `default`，并由门禁断言两边一致（E75）。
fn tone_of(node : Node) -> String {
  if node.kind == "Button" {
    let raw = str_field(node.fields, "variant")
    if raw == "Secondary" {
      "secondary"
    } else if raw == "Ghost" {
      "ghost"
    } else if raw == "Danger" {
      "danger"
    } else {
      // 空（没写 variant）与 Primary 都归主色；非法拼写到不了这里，闸门先拒。
      "primary"
    }
  } else if node.kind == "ProgressBar" {
    let raw = str_field(node.fields, "tone")
    if raw == "Neutral" {
      "neutral"
    } else if raw == "Warning" {
      "warning"
    } else if raw == "Danger" {
      "danger"
    } else {
      // 空与 Primary 都归主色（= 改动前的蓝）
      "primary"
    }
  } else if node.kind == "Badge" {
    let raw = str_field(node.fields, "tone")
    if raw == "Primary" {
      "primary"
    } else if raw == "Neutral" {
      "neutral"
    } else if raw == "Warning" {
      "warning"
    } else {
      // 空与 Danger 都归红（= 改动前的 #ef4444）
      "danger"
    }
  } else {
    ""
  }
}'''

assert OLD in s, "锚点没匹配"
io.open(P, "w", encoding="utf-8", newline="\n").write(s.replace(OLD, NEW))
print("tone_of 已扩")

# 文件头 Box.tone 注释同步
OLD2 = '''  /// M2-H：绘制语汇（primary/secondary/ghost/danger；非 Button 为空串）。'''
NEW2 = '''  /// M2-H/M2-O：绘制语汇（颜色角色）。角色集 primary/secondary/ghost/neutral/warning/danger；
  /// 只有 Button（读 variant）、ProgressBar / Badge（读 tone）有值，其余为空串。'''
if OLD2 in s:
    t = io.open(P, encoding="utf-8").read()
    io.open(P, "w", encoding="utf-8", newline="\n").write(t.replace(OLD2, NEW2))
    print("Box.tone 注释已同步")
