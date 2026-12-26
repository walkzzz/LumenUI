# -*- coding: utf-8 -*-
"""M2-M 实现第三部分：disable/enable 动词 + 所有 UiState 字面量补 disabled。"""
import io
import re

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\event.mbt"
s = io.open(P, encoding="utf-8").read()


def rep(old, new, label, count=1):
    global s
    if old not in s:
        print("MISS", label)
        return
    s = s.replace(old, new, count)
    print("OK  ", label)


# 1) check 块返回处补 disabled 字段
rep(
    "    // 幂等：值没变也报成功（`check` 一个已经开着的开关不是错误）\n"
    "    return (\n"
    "      true,\n"
    "      {\n"
    "        hidden: st.hidden,\n"
    "        selected: st.selected,\n"
    "        scroll: st.scroll,\n"
    "        value: st.value,\n"
    "        checked: next,\n"
    "        unknown: st.unknown,\n"
    "      },\n"
    "    )\n"
    "  }",

    "    // 幂等：值没变也报成功（`check` 一个已经开着的开关不是错误）\n"
    "    return (\n"
    "      true,\n"
    "      {\n"
    "        hidden: st.hidden,\n"
    "        selected: st.selected,\n"
    "        scroll: st.scroll,\n"
    "        value: st.value,\n"
    "        checked: next,\n"
    "        disabled: st.disabled,\n"
    "        unknown: st.unknown,\n"
    "      },\n"
    "    )\n"
    "  }\n"
    "  // M2-M：`disable` / `enable` 改的是「按不按得动」，不是「开不开」。\n"
    "  // 目标必须是真实存在的 Button/Checkbox/Switch——`Slider`/`Tabs`/`TextField` 没有 enabled 字段，\n"
    "  // 对它们用这两个动词不假装有语义（与 disable 动词对 Text 的纪律一致）。\n"
    "  if verb == \"disable\" || verb == \"enable\" {\n"
    "    let mut is_able = false\n"
    "    let mut exists = false\n"
    "    for n in nodes {\n"
    "      if n.id == target {\n"
    "        exists = true\n"
    "        if n.kind == \"Button\" || n.kind == \"Checkbox\" || n.kind == \"Switch\" {\n"
    "          is_able = true\n"
    "        }\n"
    "      }\n"
    "    }\n"
    "    if !exists || !is_able {\n"
    "      return (false, st)\n"
    "    }\n"
    "    let was_off = in_list(st.disabled, target)\n"
    "    let want_off = if verb == \"disable\" {\n"
    "      true\n"
    "    } else {\n"
    "      false\n"
    "    }\n"
    "    // 幂等：值没变也算成功（disable 一个已经禁用的按钮不是错误）\n"
    "    let _ = was_off\n"
    "    let next : Array[String] = []\n"
    "    for c in st.disabled {\n"
    "      if c != target {\n"
    "        next.push(c)\n"
    "      }\n"
    "    }\n"
    "    if want_off {\n"
    "      next.push(target)\n"
    "    }\n"
    "    return (\n"
    "      true,\n"
    "      {\n"
    "        hidden: st.hidden,\n"
    "        selected: st.selected,\n"
    "        scroll: st.scroll,\n"
    "        value: st.value,\n"
    "        checked: st.checked,\n"
    "        disabled: next,\n"
    "        unknown: st.unknown,\n"
    "      },\n"
    "    )\n"
    "  }",

    "disable/enable 动词",
)

# 2) 其余 UiState 字面量：缺 disabled 的补上
#    形如 `{ hidden: st.hidden, selected: kept, scroll: st.scroll, value: st.value, checked: st.checked, unknown: st.unknown }`
s = re.sub(
    r"checked: st\.checked,\s*\n(\s*)unknown: st\.unknown",
    lambda m: f"checked: st.checked,\n{m.group(1)}disabled: st.disabled,\n{m.group(1)}unknown: st.unknown",
    s,
)
print("checked: st.checked 后的补全：见上（正则可能多补，编译会说话）")

io.open(P, "w", encoding="utf-8", newline="\n").write(s)

# 统计还剩多少字面量缺 disabled
rest = re.findall(r"checked: [^,\n]+,", s)
print("checked: 出现次数", len(rest))
