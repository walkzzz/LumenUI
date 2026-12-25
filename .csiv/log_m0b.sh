#!/bin/bash
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
P="/d/forMoonbit365/LumenUI"
cd "$SK"
export CSIV_FOUND_AT=pre-release

python3 scripts/记录问题.py "$P" major METRICS "关闭问题.py 关闭时不写 closed_at，MTTR τ 结构性不可测" skill "关闭 4 条问题后 度量.py --derive-tau 仍报缺 closed_at；台账里只有 at"
python3 scripts/记录问题.py "$P" major PROTOCOL "旧口径把 ..DEFAULT_COLUMN 判 E0，导致 02_product_list 整屏无根、画不出" project "8 屏导出时该屏 nodes=0；已按 CR-001/N4 剥除展开，首过 61/63→62/63"
python3 scripts/记录问题.py "$P" minor LAYOUT "Row 内 Text 默认撑满可用宽，08_profile 画布溢出到 1008x1303" project "首次光栅化 03_detail 476 宽、08_profile 1008 宽；已改内在宽度，L13/L15 钉住"
python3 scripts/记录问题.py "$P" minor TOOLING "cobertura 里是 basename，git diff 是仓库相对路径，cΔ 直接算成不可测" project "首次 --derive-c 返回 无可判定变更语句；补齐 probe/lumen-moon/ 前缀后 c=0.7402"
python3 scripts/记录问题.py "$P" minor LANG "MoonBit 没有 Array<T> 写法，必须 Array[T]，否则 [3002]" project "layout.mbt 首版 12 处 Array<...> 全报错；已统一方括号"
python3 scripts/记录问题.py "$P" minor TOOLING "moon test -enable-coverage 被拒，必须双横线 --enable-coverage" project "单横线报 unexpected argument '-e'；覆盖率产物因此第一次没生成"

echo "--- triage ---"
python3 scripts/关闭问题.py "$P" --triage 2>&1 | head -40
