# M2-Z：check.mbt 加 E3 跨字段约束（只对 Tabs）。幂等。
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

p = 'check.mbt'
s, crlf = read(p)
before = s

# 1. 声明两个记录变量
if 'let mut count_v' not in s:
    a = '      let mut id = ""\n      let mut parent = ""\n'
    assert a in s, 'decl anchor'
    s = s.replace(a, a + '''      // M2-Z：E3 跨字段判定要用的两个值。**只有单字段校验通过才记**——
      // 否则 `active: 33` 会同时报 E1b（值域）与 E3（越界），一条坏值两个错。
      let mut count_v : Int? = None
      let mut active_v : Int? = None
''', 1)

# 2. 在 check_value 的 None 分支里记录
if 'count_v = to_int(rawv)' not in s:
    a = '''            match check_value(spec, rawv) {
              Some(m) => diags.push({ code: "E1b", line: ln, msg: m })
              None => ()
            }'''
    assert a in s, 'check_value anchor'
    s = s.replace(a, '''            match check_value(spec, rawv) {
              Some(m) => diags.push({ code: "E1b", line: ln, msg: m })
              None =>
                if p.kind == "Tabs" && k == "count" {
                  count_v = to_int(rawv)
                } else if p.kind == "Tabs" && k == "active" {
                  active_v = to_int(rawv)
                }
            }''', 1)

# 3. E3 规则：插在 id 空判之后
if 'code: "E3"' not in s:
    a = '''      if id == "" {
        diags.push({ code: "E1a", line: ln, msg: "\\{p.kind} 缺少必填字段 `id`" })
      }
'''
    assert a in s, 'id anchor'
    s = s.replace(a, a + '''      // M2-Z：E3 跨字段约束。逐字段域校验（E1b）拦不住「各自合法、合起来无意义」：
      // `count: 2, active: 5` 两个值都在域内（0..32 / 1..32），合起来却说
      // 「2 个槽位里第 5 个是活动的」。这类声明必须在声明侧拒（**E96**）——
      // 一旦放到绘制层，就是让绘制层去钳位一个「本来就不该存在」的索引，
      // 而钳位分支永远得不到合法输入、也就永远不会被用例证明。
      //
      // 两条边界：
      // 1. **只对 Tabs**：其它组件的「跨字段」各有各的语义（Slider 的 min/max 等），
      //    本段不为它们开口子，也不假装已经覆盖；
      // 2. **只在单字段都通过时判**：值域错报 E1b，不叠加 E3。
      if p.kind == "Tabs" {
        match (count_v, active_v) {
          (Some(n), Some(a)) =>
            if a >= n {
              diags.push({
                code: "E3",
                line: ln,
                msg: "Tabs 的 `active: \\{a}` 越界：`count: \\{n}` 只有 \\{n} 个槽位（下标 0..\\{n - 1}）",
              })
            }
          (None, Some(a)) =>
            diags.push({
              code: "E3",
              line: ln,
              msg: "Tabs 写了 `active: \\{a}` 却没有 `count`：活动槽位需要槽位数才成立",
            })
          _ => ()
        }
      }
''', 1)

write(p, s, crlf)
print('check.mbt changed =', before != s,
      '| decl', s.count('let mut count_v'),
      '| record', s.count('count_v = to_int(rawv)'),
      '| E3', s.count('code: "E3"'))
