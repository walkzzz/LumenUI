import json, io

p = r'D:\forMoonbit365\LumenUI\schema\api-contract.json'
raw = io.open(p, encoding='utf-8').read()
raw = raw.replace('"apiVersion": "1.23.0"', '"apiVersion": "1.24.0"')

rule = ('39. 语义色板是**一份**（`palette()`，12 个名字：primary/on_primary/secondary/surface/'
        'on_surface/surface_variant/on_surface_variant/outline/error/on_error/danger/warning），'
        '**解析与校验读同一份**：`named_ink` 用它出色，`check_file` 的 `Named(...)` 用它判「这个名字收不收」。'
        '因此「能过闸门的名字」恒等于「真能解析的名字」——反过来（闸门松于解析）就是「写了没反馈」，'
        '而那种漂移一定朝「静默等价于没写」的方向走。`Named` 里的名字**不在色板内 → 闸门拒**（E1a，'
        '诊断里既含「色板」也含那个名字），`Named` 无引号 → 拒；函数级 `ink_of_raw` 对未知名字仍回落空串（不猜），'
        '但声明级已不可达。**这条规则是 M2-S 的修复**：1.21.0 为了提覆盖率删掉了 primary/on_surface/'
        'outline/surface 四条映射，导致 `Named("primary")` 静默失效；覆盖率缺口必须用用例补，'
        '只许删「永远执行不到的代码」（E92）。')

c = json.loads(raw)
last = c['dispatchRules'][-1]
anchor = json.dumps(last, ensure_ascii=False)
assert anchor in raw, 'anchor not found'
raw = raw.replace(anchor, anchor + ',\n    ' + json.dumps(rule, ensure_ascii=False), 1)

io.open(p, 'w', encoding='utf-8', newline='\n').write(raw)
c = json.loads(io.open(p, encoding='utf-8').read())
print('apiVersion =', c['apiVersion'])
print('rules =', len(c['dispatchRules']))
print('last starts =', c['dispatchRules'][-1][:30])
print('39 ok =', c['dispatchRules'][-1].startswith('39.'))
