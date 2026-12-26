# -*- coding: utf-8 -*-
"""M2-M 实现第四部分：layout.mbt —— enabled_of 扩三组件、mark_enabled、mark_view 四参。"""
import io

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\layout.mbt"
s = io.open(P, encoding="utf-8").read()


def rep(old, new, label):
    global s
    if old not in s:
        print("MISS", label)
        return
    s = s.replace(old, new, 1)
    print("OK  ", label)


# 1) enabled_of：从「只 Button」扩到 Button/Checkbox/Switch
rep(
    "fn enabled_of(node : Node) -> Bool {\n"
    "  if node.kind != \"Button\" {\n"
    "    return true\n"
    "  }\n"
    "  str_field(node.fields, \"enabled\") != \"false\"\n"
    "}",

    "///|\n"
    "/// `enabled` 的声明侧派生。M2-J 只对 `Button` 生效；M2-M 扩到 `Checkbox`/`Switch`——\n"
    "/// 「勾选同意 → 提交可用」需要的正是开关与按钮共用一套可/不可用的表达。\n"
    "/// 口径沿用 M2-J：`enabled` 写 `false` 才是禁用；不写、写 `true` 都可用。\n"
    "///\n"
    "/// **这是初值，不是真相**：出盒表之后 `Box.en` 一律由 `mark_enabled` 按 state 覆盖，\n"
    "/// 与 `on_of`→`mark_checked`、`sel`→`mark_selected` 是同一条纪律。\n"
    "fn enabled_of(node : Node) -> Bool {\n"
    "  if node.kind == \"Button\" || node.kind == \"Checkbox\" || node.kind == \"Switch\" {\n"
    "    return str_field(node.fields, \"enabled\") != \"false\"\n"
    "  }\n"
    "  true\n"
    "}",

    "enabled_of 扩三组件",
)

# 2) mark_view 四参
rep(
    "pub fn mark_view(\n"
    "  boxes : Array[Box],\n"
    "  selected : Array[String],\n"
    "  checked : Array[String],\n"
    ") -> Array[Box] {\n"
    "  mark_checked(mark_selected(boxes, selected), checked)\n"
    "}",

    "pub fn mark_view(\n"
    "  boxes : Array[Box],\n"
    "  selected : Array[String],\n"
    "  checked : Array[String],\n"
    "  disabled : Array[String],\n"
    ") -> Array[Box] {\n"
    "  mark_enabled(mark_checked(mark_selected(boxes, selected), checked), disabled)\n"
    "}",

    "mark_view 四参",
)

# 3) mark_enabled：照 mark_checked 的结构
rep(
    "///|\n"
    "/// `in_list` 的超集：接受 `Array[String]` 与 id 比较。放在 layout.mbt 是为了\n"
    "/// `mark_checked` 不依赖 event.mbt 的私有函数（包内可见也算耦合，方向要单向）。\n"
    "fn in_list_of(xs : Array[String], s : String) -> Bool {",

    "///|\n"
    "/// M2-M：`Box.en` 的**唯一真相**是 state 的 `disabled` 集合，不再直接读声明。\n"
    "///\n"
    "/// 覆盖语义：命中集合 → `en = false`；不在集合 → `en = true`（**不是**「保持声明」）。\n"
    "/// 这一点是必须的：「勾选同意 → 提交可用」要求宿主能把按钮**打开**，\n"
    "/// 若「不在集合」保持声明值（`enabled: false`），宿主就永远解不开——实验实测过。\n"
    "/// 代价：声明 `enabled: false` 的初值必须由 `init_disabled` 折进 state，否则首帧会变可用。\n"
    "///\n"
    "/// 范围：只对 `Button`/`Checkbox`/`Switch` 生效；其余组件恒 `true`\n"
    "/// （集合里出现别的 id 当没看见——集合是宿主的运行态数据，可能脏）。\n"
    "pub fn mark_enabled(boxes : Array[Box], disabled : Array[String]) -> Array[Box] {\n"
    "  let out : Array[Box] = []\n"
    "  for b in boxes {\n"
    "    let mut en = true\n"
    "    if b.kind == \"Button\" || b.kind == \"Checkbox\" || b.kind == \"Switch\" {\n"
    "      en = !in_list_of(disabled, b.id)\n"
    "    }\n"
    "    out.push({\n"
    "      id: b.id,\n"
    "      kind: b.kind,\n"
    "      parent: b.parent,\n"
    "      x: b.x,\n"
    "      y: b.y,\n"
    "      w: b.w,\n"
    "      h: b.h,\n"
    "      depth: b.depth,\n"
    "      label: b.label,\n"
    "      src: b.src,\n"
    "      size: b.size,\n"
    "      sel: b.sel,\n"
    "      vis: b.vis,\n"
    "      clip: b.clip,\n"
    "      ph: b.ph,\n"
    "      sec: b.sec,\n"
    "      tone: b.tone,\n"
    "      en,\n"
    "      on: b.on,\n"
    "    })\n"
    "  }\n"
    "  out\n"
    "}\n"
    "\n"
    "///|\n"
    "/// `in_list` 的超集：接受 `Array[String]` 与 id 比较。放在 layout.mbt 是为了\n"
    "/// `mark_checked` 不依赖 event.mbt 的私有函数（包内可见也算耦合，方向要单向）。\n"
    "fn in_list_of(xs : Array[String], s : String) -> Bool {",

    "mark_enabled",
)

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
