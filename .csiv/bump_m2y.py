# -*- coding: utf-8 -*-
"""M2-Y 契约变更：加第 29 字段 elev、两条规则、1.27.0，并修掉第 42 条里「第 29 字段」的措辞。"""
import io
import json

P = r'D:\forMoonbit365\LumenUI\schema\api-contract.json'
raw = io.open(P, encoding='utf-8').read()
c = json.loads(raw)

assert c['apiVersion'] == '1.26.0'
c['apiVersion'] = '1.27.0'

# 1) 盒模板末尾加 elev
old_tpl = 'array<{id,kind,parent,x,y,w,h,depth,label,sub,tr,src,fit,radius,size,wt,ink,sel,vis,clip,ph,sec,tone,en,on,prog,frac,mask}>'
assert old_tpl in c['renderShape']['boxes']
c['renderShape']['boxes'] = c['renderShape']['boxes'].replace(old_tpl, old_tpl.replace(',mask}', ',mask,elev}'))

# 2) 第 42 条措辞：把「不加第 29 字段」收窄成「不加 act 字段」
r42_i = len(c['dispatchRules']) - 1
r42 = c['dispatchRules'][r42_i]
old_phrase = '`Close` 盒的动作**不写在盒里**（不加第 29 字段）'
assert old_phrase in r42
c['dispatchRules'][r42_i] = r42.replace(
    old_phrase,
    '`Close` 盒的动作**不写在盒里**（不额外加一个 `act` 字段——`on_close` 已在节点上、`dispatch` 手里就有 `nodes`，搬进盒是纯冗余传播；这条拒绝的是**冗余**，不是「第 29 个字段有害」，反例见第 44 条的 `elev`）')

# 3) 两条新规则
c['dispatchRules'].append(
    '跨端机理不同时，准出判据只许判**存在性 / 单调性 / 边界性**，不许判等值（**E95**，1.27.0）。'
    '来历：`Card.elevation` 的两端实现机理不同——canvas 用 `shadowBlur`（真实阴影），Pillow 用高斯模糊贴一张黑图，'
    '两者在边缘的像素分布**必然不同**。若照 M2-J 的「两侧同表」去写「逐像素相同」，这条判据**永远红**，'
    '于是它会被放宽成「看着差不多」——那就等于没有判据。正确做法是把判据的目标从「一致」改成「同向」：'
    '① 存在性（`elev > 0` 时盒下方外侧有比底色暗的像素；`elev == 0` 时一个都没有）；'
    '② 单调性（同一端内 `elev` 越大，外侧暗度积分越大，允许非严格）；'
    '③ 边界性（阴影不许溢进盒内部，盒内像素不随 `elev` 变）。'
    '**禁止**：拿 canvas 与 Pillow 的同一像素做等值断言（那是给「同一算法的两个实现」用的工具）；把某个具体 RGB 写进判据。')
c['dispatchRules'].append(
    '`Card.radius` 与 `Card.elevation` 的契约（1.27.0）：`radius` **复用既有盒字段** `radius`'
    '（与 `Image` 同一个字段、同一套 `-1` = 没写 的哨兵，E89；`0` 是合法的直角），缺省 12；'
    '`elevation` 是**第 29 个盒字段** `elev`（Int，域 `0..24`，**缺省 `-1`**）——'
    '缺省必须是 `-1` 而不是 `0`：`elevation: 0` 是有意义的显式值（「我要它贴平」），'
    '与「没写」必须可区分，所以哨兵落在合法域之外（E89 的正例；对比 `mask` 用 `false` 当缺省是因为它没有第三个语义）。'
    '`elev` 只有 `Card` 有值，其余 kind 恒 `-1`；且**不改几何**（`sizeof` 不读它，四坐标与不写时逐字节相同，E86）。'
    '绘制口径（两端各自翻译「高度」，允许不等值，见第 43 条 E95）：'
    'blur = `elev * 0.9 * S`、offsetY = `elev * 0.35 * S`、alpha = `min(0.30, 0.06 + elev * 0.010)`，'
    'Pillow 侧高斯半径 = `elev * 0.45 * S`。三条限制：① 阴影**不参与命中**（命中矩形仍是盒的四坐标，同 `mask`）；'
    '② 阴影**不参与布局**（不撑大盒、不推开兄弟）；③ **不做**多层阴影 / 内阴影 / 彩色阴影——`elevation` 只是一个高度标量。')

io.open(P, 'w', encoding='utf-8', newline='\n').write(
    json.dumps(c, ensure_ascii=False, indent=2) + '\n')
print('apiVersion', c['apiVersion'], '| rules', len(c['dispatchRules']))
print('tpl tail:', c['renderShape']['boxes'][:150])
