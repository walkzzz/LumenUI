# M2-Z：把 `Tabs.active` 的域上界从 32 收到 31。
#
# 为什么：`active` 的合法值必须满足 `active < count`，而 `count <= 32`，
# 所以 `active` 最大只能取到 31。`active: 32` **在任何 count 下都不合法**，
# 却因为「跟 count 的上界对齐」而落在域内——闸门先在 E1b 放它过去，
# 再在 E3 拒它。两个错误码说的是两件不同的事（「值不合法」vs「组合不合法」），
# 一个永远取不到的值不该占着 E1b 的合法域。
import io, json, collections

p = 'schema/lumen-schema.json'
with io.open(p, encoding='utf-8', newline='') as f:
    raw = f.read()
crlf = '\r\n' in raw
doc = json.loads(raw.replace('\r\n', '\n'), object_pairs_hook=collections.OrderedDict)

t = next(c for c in doc['components'] if c['name'] == 'Tabs')
a = next(f for f in t['fields'] if f['name'] == 'active')
assert a['hi'] == 32, a
a['hi'] = 31
# 把理由写进 schema 本身（下一个读这份文件的人不用翻规格卡）
a['note'] = '上界 31 而非 32：合法值须 active < count，而 count <= 32（E3）'

out = json.dumps(doc, ensure_ascii=False, indent=2) + '\n'
if crlf:
    out = out.replace('\n', '\r\n')
with io.open(p, 'w', encoding='utf-8', newline='') as f:
    f.write(out)
print('Tabs.active ->', json.dumps(a, ensure_ascii=False))
