Problems
--------
`tools/check_api.mjs` 的 28f 原文：

```js
if (b.kind !== 'Image' && (b.fit !== '' || b.radius !== -1)) bads.push(...)
```

判的是「非 Image 盒不许带 fit/radius」。M2-Y 让 `Card` 合法带 `radius` 之后，
这条会立刻红——而代码是对的。这是 E91 家族的又一处反例：
**判据把「当前实现的白名单」写成了「语义上的白名单」**。

同族既有反例（M2-X 记过）：8 处钉死「96 盒」。

Impact
------
- 若不改：Card 带 radius 的屏一进语料/自建屏，28f 就报「有非 Image 盒带 fit/radius」，
  而真实原因是「radius 现在有两个主人」。
- 若只删这条：`Close`/`Button`/`Text` 带 radius 就没人抓了（M2-X 的 MUT-6 靠它抓到过）。

Fix
---
写成三张白名单，语义与实现解耦：

```js
const fitBad  = b.fit !== '' && b.kind !== 'Image';
const radBad  = b.radius !== -1 && !['Image', 'Card'].includes(b.kind);
const elevBad = b.elev !== -1 && b.kind !== 'Card';
```

关闭条件：28f 全绿且 MUT-1（radius_of 不认 Card）能被 33d 抓到。
