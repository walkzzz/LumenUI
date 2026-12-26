# canvas 的 Close 分支「画了没人验」

## 现场
mut_m2x.py 首轮 10 条里 9 CAUGHT / 1 MISS。MISS 的是 MUT-8：把 canvas 里
`text(ctx, label || "×", ...)` 那一行删掉（叉彻底不画），10 道判据一条都没红。

## 为什么全绿
- check_api 32b 只审源码里有没有 `case 'Close':` 与 `MUTED_INK`——删的是调用行，两者都还在
- check_paint 只画 Pillow 侧（Pillow 自己没被改）
- 用例只测盒字段（盒表里 kind=Close 仍在）

## 性质
这是「画了没人验」在门禁层的镜像：本段要消灭的正是「闸门认、链路不认」，
结果门禁自己对 canvas 的绘制也只做了「语法在不在」这种弱审计。

## 修法
补 32m：把 drawBox 拎出来喂一个记账用假 ctx，断言 fillText("×") 被调用、fillStyle=MUTED_INK、
font 含 32px；补 32n：vis=false 的 Close 不许产生任何 ctx 调用。修后 MUT-8 转 CAUGHT。