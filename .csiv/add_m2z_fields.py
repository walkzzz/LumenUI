# M2-Z：给 Box 加 tabs/tab（第 30/31 字段）。幂等。
# 注意：本项目 .mbt 用 CRLF；统一归一成 LF 处理，写回时恢复原行尾。
import io

def read(p):
    with io.open(p, encoding='utf-8', newline='') as f:
        raw = f.read()
    crlf = '\r\n' in raw
    return raw.replace('\r\n', '\n'), crlf

def write(p, s, crlf):
    if crlf:
        s = s.replace('\n', '\r\n')
    with io.open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(s)

# ---------- 1. layout.mbt ----------
p = 'layout.mbt'
s, crlf = read(p)
before = s

# 1a. struct：elev : Int 之后加 tabs/tab
if 'tabs : Int' not in s:
    anchor = '  elev : Int\n}\n'
    assert anchor in s, 'struct anchor missing'
    doc = '''  elev : Int
  /// M2-Z：`Tabs.count`（槽位数）。**没写 → `-1`**；只有 `Tabs` 有值，其余 kind 恒 `-1`。
  ///
  /// 为什么哨兵是 `-1`：`count` 的最小合法值是 `1`，而 `tabs == 0` 若被拿来当「没写」，
  /// 就会与「0 个槽位」混淆——虽然 schema 上 `count` 不吃 0，但盒字段是给绘制层看的，
  /// 绘制层判断「有没有槽位」必须只看一个值。哨兵落在合法域之外（**E89**）。
  ///
  /// 不改几何（E86）：`sizeof` 不读它，`count: 6` 与不写的盒是同一个 `336×40`（起点实测 §5）。
  tabs : Int
  /// M2-Z：`Tabs.active`（活动槽位索引）。**只有 `count` 写了才有值**，否则恒 `-1`。
  ///
  /// 缺省在这里就被解析掉（`count` 写了、`active` 没写 → `0`），**绘制层不做兜底**——
  /// 理由同 E87：两侧各写一遍「active 缺省算几」就是给同一个概念两个答案。
  /// `-1` 因此专指「这一条 Tabs 没有槽位概念」，与 `tabs == -1` 恒同时出现。
  tab : Int
}
'''
    s = s.replace(anchor, doc, 1)

# 1b. tabs_of / tab_of：放在 elev_of 之后
if 'fn tabs_of' not in s:
    anchor = '''fn elev_of(node : Node) -> Int {
  if node.kind != "Card" {
    return -1
  }
  int_field(node.fields, "elevation", -1)
}
'''
    assert anchor in s, 'elev_of anchor missing'
    add = '''
///|
/// M2-Z：`Tabs.count`（1..32）。**没写 → `-1`**，只在 `Tabs` 上生效。
/// 其余 kind 恒 `-1`——同 `mask` 只 Dialog 有、`elev` 只 Card 有的口径。
///
/// 为什么不给缺省 `1`：`tabs == 1` 是「只有一格」——一条指示条盖满整条。
/// 那与「没声明槽位」（只有基线）是两张不同的画，缺省必须表达「没说」，不是「说了 1」。
fn tabs_of(node : Node) -> Int {
  if node.kind != "Tabs" {
    return -1
  }
  int_field(node.fields, "count", -1)
}

///|
/// M2-Z：`Tabs.active`。解析后的最终值，绘制层直接当索引用：
/// - 没有 `count` → `-1`（整条 Tabs 只有基线，与 1.27.0 像素一致）；
/// - 有 `count`、没写 `active` → `0`（有槽位就总得有一格亮）；
/// - 都写了 → 声明值。
///
/// `active >= count` 在这里**不再校验**：闸门新增的 `E3` 已经在声明侧拒掉，
/// 这里写一个钳位分支等于留一块永远不被执行的代码（同 `prog_of` 的口径）。
fn tab_of(node : Node) -> Int {
  let n = tabs_of(node)
  if n < 0 {
    return -1
  }
  int_field(node.fields, "active", 0)
}
'''
    s = s.replace(anchor, anchor + add, 1)

# 1c. emit 构造
if 'tabs: tabs_of(node),' not in s:
    s = s.replace('    elev: elev_of(node),\n',
                  '    elev: elev_of(node),\n    tabs: tabs_of(node),\n    tab: tab_of(node),\n', 1)

# 1d. Close 合成盒
s = s.replace('          elev: -1,\n        })',
              '          elev: -1,\n          tabs: -1,\n          tab: -1,\n        })', 1)

# 1e. JSON 序列化
if '\\"tabs\\":' not in s:
    s = s.replace('''      ",\\"elev\\":" +
      b.elev.to_string() +
      "}"''',
'''      ",\\"elev\\":" +
      b.elev.to_string() +
      ",\\"tabs\\":" +
      b.tabs.to_string() +
      ",\\"tab\\":" +
      b.tab.to_string() +
      "}"''', 1)

# 1f. 复制点（3 处）
s = s.replace('      elev: b.elev,\n',
              '      elev: b.elev,\n      tabs: b.tabs,\n      tab: b.tab,\n')

write(p, s, crlf)
print('layout.mbt: changed =', before != s,
      '| tabs:Int', s.count('tabs : Int'),
      '| fn tabs_of', s.count('fn tabs_of'), '| fn tab_of', s.count('fn tab_of'),
      '| emit', s.count('tabs: tabs_of(node),'),
      '| copies(layout)', s.count('tabs: b.tabs,'),
      '| json', s.count('\\"tabs\\":'))

# ---------- 2. scroll.mbt ----------
p2 = 'scroll.mbt'
s2, crlf2 = read(p2)
b2 = s2
s2 = s2.replace('      elev: b.elev,\n',
                '      elev: b.elev,\n      tabs: b.tabs,\n      tab: b.tab,\n')
write(p2, s2, crlf2)
print('scroll.mbt: changed =', b2 != s2, '| copies', s2.count('tabs: b.tabs,'))
