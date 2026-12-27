同一份 MoonBit 源码在本仓有两个 JS 面，而「把产物拷成副本」这一步散在三处各写一遍，
没有任何判据证明两面是同一份：

  A 面  probe/lumen-moon/_build/js/release/build/cmd/api/api.js    <- moon build 产物，check_api.mjs 读它
  B 面  assets/render/lumen_api.js                                 <- A 的副本（gitignore）
          check_paint.py（8 处 readFileSync）/ canvas_kind.py / canvas_px.py / assets/render/*.html 读它

拷贝实现的三处：tools/gate.py 的 build_js_artifact()、.csiv/mut_mai.py 的 rebuild()、
设计概要 §14.2 的人工 Copy-Item。

M2-AJ 起点实测（2026-12-27，本机）：
1) 两面当前一致：python tools/sync_api.py --check ->
   RESULT OK fresh 561110cb305aa022 10082732B（构建前后各一次，读数相同）
2) 注入坏状态：向 assets/render/lumen_api.js 追加 18 字节后
   - python tools/check_paint.py -> TOTAL 107 项，红 0，skip 0，rc=0
   - node tools/check_api.mjs   -> RESULT OK，rc=0
   即两条主力判据链对着两份不同代码同时判绿，输出上没有任何异常。
3) 唯一看得见的是新写的 sync_api：RESULT FAIL stale
   src=561110cb305aa022 10082732B / dst=7869d52520f5022b 10082750B，rc=3

危害：这是唯一一条能让其他判据结论整体作废的缺陷——副本旧了，check_paint 的 107 项
全部在对着旧代码判绿。其余 open 都是「某条判据不够强」，只有它能让判据本身失效。

修复（M2-AJ）：
- tools/sync_api.py 成为唯一拷贝入口与唯一比对实现（fresh 0 / stale 3 / no-build 4）
- check_paint 前置 P0（stale 时 107 项不再跑）、check_api 第 38 段 38a
- gate.build_js_artifact() 与 mut_mai.rebuild() 的 shutil.copy2 改为调 sync_api --apply
- .csiv/mut_maj.py：注入 6 种坏/良状态 6/6 OK，另登记 2 条可信基局限（LIM-1/LIM-2）
