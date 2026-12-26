# -*- coding: utf-8 -*-
"""M2-P 第 5 步：21f 去硬写版本 + 24j 剥注释再判。"""
import io

p = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
s = io.open(p, encoding="utf-8").read()

OLD = """  // 21f 版本一致：render 回包的 version 必须等于契约 apiVersion（1.17.0），"""
NEW = """  // 21f 版本一致：render 回包的 version 必须等于契约 apiVersion。
  //     这里**读契约比**、不硬写版本号——硬写的守卫在 24f（最新一段，
  //     写死了 1.18.0 并同时比对契约）。老段落跟着契约走，免得每段 bump 都要改 N 处。"""
assert OLD in s
s = s.replace(OLD, NEW, 1)

OLD2 = """  (vR.version === '1.17.0' && vR.state === 'checked=cb;disabled=b' && vOrder)"""
NEW2 = """  (vR.version === JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8')).apiVersion &&
    vR.state === 'checked=cb;disabled=b' && vOrder)"""
assert OLD2 in s
s = s.replace(OLD2, NEW2, 1)

# 24j：先剥掉 `//` 注释再判，否则「原来这里把拇指写死在 x + w / 2」这句注释会骗到判据自己
OLD3 = """  const body = i < 0 ? '' : js.slice(i, js.indexOf('return;', i));
  const readOk = /b\\.frac/.test(body);"""
NEW3 = """  // 先剥注释：本段的注释里就写着「原来把拇指写死在 `x + w / 2`」，
  // 不剥的话判据会被自己的注释骗到（已实测：24j 首次跑 FAIL，原因就是注释）。
  const body = (i < 0 ? '' : js.slice(i, js.indexOf('return;', i))).replace(/\\/\\/[^\\n]*/g, '');
  const readOk = /b\\.frac/.test(body);"""
assert OLD3 in s, "24j 锚点未命中"
s = s.replace(OLD3, NEW3, 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("21f 去硬写；24j 剥注释")
