# -*- coding: utf-8 -*-
"""M2-B：api-contract.json 升 1.5.0，补 vis/clip 与滚动规则。"""
import json

p = 'D:/forMoonbit365/LumenUI/schema/api-contract.json'
d = json.load(open(p, encoding='utf-8'))
d['apiVersion'] = '1.5.0'
d['renderShape']['boxes'] = "array<{id,kind,parent,x,y,w,h,depth,label,src,size,sel,vis,clip}>"
d['dispatchShape']['state'] = "string 紧凑状态串 v3，如 hidden=panel_b;selected=tab_a;scroll=feed:68；无状态为空串"
d['dispatchShape']['boxes'] = "array 执行后的新几何（每个盒带 sel/vis/clip，偏移已钳位、已平移）"

r = [x for x in d['dispatchRules'] if not x.startswith('状态串 v2')]
r.insert(0, "状态串 v3：分号分隔的键值段，键只有 hidden / selected / scroll；值用逗号分隔。scroll 段内是 id:偏移，偏移 0 不写。v1 / v2 串仍可读")
r.insert(1, "视图变换不是布局输入：滚动在布局之后做一遍 O(n) 平移 + 裁剪，布局核不知道 scroll 存在")
r.append("滚动只认 scrollto:target=offset（绝对）与 scrollby:target=delta（相对），target 必须是 ScrollView，否则整步失败")
r.append("偏移钳位到 [0, max(0, 内容底 − 视口底)]，分母用无滚动布局算；越界不报错，回包 state 永远是钳位后的值")
r.append("滚出视口的盒 vis=false：仍在盒表里（滚回来要能恢复），但不参与命中、不绘制")
r.append("裁剪：每个盒带 clip（最近的滚动祖先 id），绘制层按该祖先的视口矩形裁，空串表示不裁")
d['dispatchRules'] = r
d['hitRules'] = d['hitRules'] + ["vis=false 的盒跳过：看不见就点不到（滚走的行不该在空白处被命中）"]

open(p, 'w', encoding='utf-8', newline='\n').write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
print('ok', d['apiVersion'], 'dispatchRules', len(d['dispatchRules']), 'hitRules', len(d['hitRules']))
