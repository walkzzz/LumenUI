# Lumen 阶段 0 实验原型

复现（Windows / PowerShell）：

```powershell
cargo build --release
.\target\release\lumen-probe.exe check  assets/screens_lumen
.\target\release\lumen-probe.exe mutate assets/screens_lumen
.\target\release\lumen-probe.exe bench  assets/screens_lumen 10000
.\target\release\lumen-probe.exe stats  assets/screens_lumen assets/screens_json
cargo run --release --bin egui_probe
```

结构：
- `src/schema.rs` — 组件字段契约（10 个组件）
- `src/parse.rs` — syn 解析 → 自有 IR、AST 白名单、展开位置归一化
- `src/validate.rs` — L1–L5 校验（语法/白名单/类型/结构/配额）
- `src/main.rs` — check / mutate / bench / stats 四个测量入口
- `src/bin/egui_probe.rs` — egui 无头验证：9 点定位、Z 序、增量挂载

结论与数据见 `../Lumen UI 阶段 0 实验报告与决断.md`。
