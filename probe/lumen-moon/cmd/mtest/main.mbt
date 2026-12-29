///|
/// M2-BK：Lumen 模块的 mtest 薄壳 CLI（依赖包的可执行包不能 `moon run`，
/// 所以在 Lumen 模块内放一个只转调 `walkzzz/mtest/cmd/cli` 的 native 可执行包：
/// `moon run cmd/mtest --target native -- <args>`）。
async fn main {
  @cli.run_cli(@env.args()[1:])
}
