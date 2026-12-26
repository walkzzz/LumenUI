# -*- coding: utf-8 -*-
"""M2-X：契约升 1.26.0，dispatchRules 40→41。盒模板 28 字段**不变**（本段不新增盒字段）。"""
import io
import json

P = r'D:\forMoonbit365\LumenUI\schema\api-contract.json'
d = json.load(io.open(P, encoding='utf-8'))
assert d['apiVersion'] == '1.25.0', d['apiVersion']
assert len(d['dispatchRules']) == 40, len(d['dispatchRules'])

d['apiVersion'] = '1.26.0'

d['dispatchRules'].append(
    "命中顺序必须等于绘制顺序（**E94**，1.26.0）。`hit_test` 只许按**盒表顺序取最后一个包含点的盒**"
    "（后铺的像素在上，所以点下去命中的是「他看见的那个像素的主人」）；**不许**再用 `depth` 近似「最内层」——"
    "覆盖层出现时二者必然分裂：`05_dialog` 的 `confirm` 是 `root` 的直接子（depth 1），却盖在 `bg` 的后代 "
    "`row1`/`row2`（depth 2）上面，旧口径把点给了被挡住的行（2px 网格实测 5232 个点错）。"
    "本条与 E93 是姊妹：E93 说「绘制顺序是契约」，E94 说「命中必须读同一份顺序」。"
    "推论：任何合成盒（见第 42 条）都必须排在它所覆盖的盒**之后**。"
)
d['dispatchRules'].append(
    "`Dialog.closable` 的契约（1.26.0）：`closable: true` 时布局核在**子节点全部落完之后**追加一个"
    "**合成盒**——`id` = `<Dialog 的 id>__close`、`kind` = `\"Close\"`、`parent` = 该 Dialog、"
    "矩形 = `(fx + w - padding - 24, fy + (标题带高 - 24) / 2, 24, 24)`（无标题时 y = fy + 2）、"
    "`depth` = Dialog.depth + 1、`label` = `\"×\"`、`size` = 16。"
    "它**不参与流式布局**（不进 `kids_of`/`sizeof`），所以 **Dialog 自身四坐标一个字节不变**（E86 的语义在此成立）；"
    "但盒数会增加（05_dialog 8→9、11 屏 96→97），那是能力增长的必然，不是「补字段动了既有盒」。"
    "`closable: false` 与不写等价（同 `mask`：false 既是缺省也是正确语义，不需要哨兵）。"
    "用户自己已声明 `<id>__close` 时**不合成**（宁可没有叉，也不许出现两个同 id 的盒，否则 `hit_path` 的回溯会打转）。"
    "`Close` 盒的动作**不写在盒里**（不加第 29 字段）：`lumen_dispatch` 命中 `kind == \"Close\"` 时，"
    "沿 `parent` 找到 Dialog 节点取它的 `on_close`，`handler` 报叉自己的 id、`action` 报那条动作串——"
    "用户点的是叉，「对话框因此被关掉」是 action 的效果，两者分开才问得清「叉被点了但没关」与「对话框自己接了点击」。"
    "三条限制：① 遮罩不参与命中（点遮罩空白**什么也不发生**，不是「关闭对话框」）；"
    "② `Close` 不参与 `enabled`（Dialog 没有该字段，叉恒可点）；③ 同屏多个 closable Dialog 各有一个叉，id 由各自 Dialog id 派生。"
)

json.dump(d, io.open(P, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=2)
print('apiVersion', d['apiVersion'], 'rules', len(d['dispatchRules']))
