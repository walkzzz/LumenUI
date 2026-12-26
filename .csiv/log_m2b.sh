set -u
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
R="/d/forMoonbit365/LumenUI"

python3 "$S/scripts/记录问题.py" "$R" major M2-B \
  "ScrollView 在 schema 里没有 padding 字段，语料写 padding:0 被 E1a 拒导致整屏挂不上" \
  project \
  "现象：10_feed 只挂上 root + 2 个按钮，B01-B06 六条同时红且都长得像「钳位/平移没接上」。取证：python -c 读 schema/lumen-schema.json 得 ScrollView fields=[direction,scrollbar,bounce,parallax]，common 里也没有 padding；moon test 88 行语料里该行被 E1a 拒。修：CR-005 补 padding(KInt 0-96,默认0)，fieldsTotal 306→307，tools/gen_schema.py 重生成。"

python3 "$S/scripts/记录问题.py" "$R" major M2-B \
  "hit_test 没按 clip 求交，滚出视口的半行压住下面的兄弟盒；lumen_hittest 还漏过一次 apply_scroll" \
  project \
  "现象：视口 100 高、内容 240 高、按钮紧贴容器下方时，点按钮中心命中列表行 c。取证：node .csiv/dbg_b07.js 输出 tap 60,122 -> id=c；修后同命令输出 id=go。根因两条：(1) hit_test 只判 vis 与盒矩形；(2) lumen_hittest 走 layout_screen 没过 apply_scroll，clip 根本没算（和 cmd/web 同一类漏入口）。修：命中矩形先与裁剪祖先求交；六个入口统一过 apply_scroll。"
