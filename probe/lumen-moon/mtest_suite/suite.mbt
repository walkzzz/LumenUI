///|
/// M2-BK：Lumen 的 mtest 接入包（native-only）。
///
/// mtest 的发现约定：包导出 `pub fn mtest_register(registry, fixtures)`。
/// 本包只依赖 `walkzzz/lumen-moon` 的公开 API（黑盒）与 `cmd/api` 的 13 个 JSON 导出，
/// 不复制库内实现；用例按 suite/tag 分组，至少一处参数化（12 屏 × 渲染 / 状态回环）
/// 与一处 fixture 值（`lumen_version`）演示 mtest 的夹具与门禁能力。
/// `moon test` 的 393 个既有用例保持原样，本包是并行的 mtest 接入面。

///|
fn check(cond : Bool, msg : String) -> Unit raise {
  if !cond {
    fail("mtest-lumen check failed: " + msg)
  }
}

///|
fn eq_int(actual : Int, expected : Int, label : String) -> Unit raise {
  if actual != expected {
    fail("\{label}: expected \{expected}, got \{actual}")
  }
}

///|
fn eq_str(actual : String, expected : String, label : String) -> Unit raise {
  if actual != expected {
    fail("\{label}: expected '\{expected}', got '\{actual}'")
  }
}

///|
fn count_sub(s : String, sub : String) -> Int {
  if sub.length() == 0 {
    return 0
  }
  let mut n = 0
  let mut i = 0
  while i + sub.length() <= s.length() {
    if s[i:i + sub.length()].to_owned() == sub {
      n = n + 1
      i = i + sub.length()
    } else {
      i = i + 1
    }
  }
  n
}

///|
fn join_lines(lines : Array[String]) -> String {
  let mut s = ""
  let mut first = true
  for l in lines {
    if !first {
      s = s + "\n"
    }
    first = false
    s = s + l
  }
  s
}

///|
fn screen_lines(name : String) -> Array[String] raise {
  for pair in @lib.corpus() {
    if pair.0 == name {
      return pair.1
    }
  }
  fail("missing corpus screen: \{name}")
}

///|
fn demo_lines() -> Array[String] {
  [
    "Column { id: \"root\", spacing: 6, padding: 12 }",
    "Text { id: \"title\", parent_id: \"root\", text: \"表单\" }",
    "Button { id: \"go\", parent_id: \"root\", label: \"去\", variant: Ghost, on_tap: \"hide:hint\" }",
    "Button { id: \"dead\", parent_id: \"root\", label: \"哑\", variant: Ghost }",
    "Button { id: \"off\", parent_id: \"root\", label: \"禁\", variant: Ghost, enabled: false, on_tap: \"hide:hint\" }",
    "Button { id: \"busy\", parent_id: \"root\", label: \"忙\", variant: Ghost, loading: true, on_tap: \"hide:hint\" }",
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"同意\" }",
    "Tabs { id: \"tabs\", parent_id: \"root\" }",
    "Button { id: \"t1\", parent_id: \"tabs\", label: \"甲\" }",
    "TextField { id: \"name\", parent_id: \"root\", placeholder: \"姓名\" }",
    "Text { id: \"hint\", parent_id: \"root\", text: \"提示\" }",
  ]
}

///|
fn demo_nodes() -> Array[@lib.Node] {
  @lib.mount_nodes(demo_lines())
}

///|
fn demo_source() -> String {
  join_lines(demo_lines())
}

///|
fn ids_where(boxes : Array[@lib.Box], pick : (@lib.Box) -> Bool) -> String {
  let ids : Array[String] = []
  for b in boxes {
    if pick(b) {
      ids.push(b.id)
    }
  }
  ids.join(",")
}

///|
fn hv_ids(boxes : Array[@lib.Box]) -> String {
  ids_where(boxes, b => b.hv)
}

///|
fn pr_ids(boxes : Array[@lib.Box]) -> String {
  ids_where(boxes, b => b.pr)
}

///|
fn fo_ids(boxes : Array[@lib.Box]) -> String {
  ids_where(boxes, b => b.fo)
}

///|
fn geom_sig(boxes : Array[@lib.Box]) -> String {
  let sb = StringBuilder()
  for b in boxes {
    sb.write_string("\{b.id}:\{b.x},\{b.y},\{b.w},\{b.h};\{b.sel},\{b.en},\{b.on},\{b.vis};")
  }
  sb.to_string()
}

///|
fn box_by_id(boxes : Array[@lib.Box], id : String) -> @lib.Box? {
  for b in boxes {
    if b.id == id {
      return Some(b)
    }
  }
  None
}

///|
fn check_false_view_bits(boxes : Array[@lib.Box], label : String) -> Unit raise {
  for b in boxes {
    if b.fo || b.hv || b.pr {
      fail("\{label}: box \{b.id} has fo/hv/pr true in initial render")
    }
  }
}

///|
pub fn mtest_register(
  registry : @mtest.TestRegistry,
  fixtures : @mtest.FixtureRegistry,
) -> Unit {
  // ---- fixtures：mtest 夹具面（一个 session 值夹具，供 lazy 参数化用例取值）----
  fixtures.add(
    @mtest.Fixture::new("lumen_version", () => (), () => ())
    .with_scope(@mtest.FixtureScope::Session)
    .with_value(() => @api.lumen_version()),
  )

  // ---- contract：版本 / 语料 / check 与 render 同源 / 语义形状 ----
  registry.add_case(
    @mtest.CaseMeta::new("contract/version")
    .with_suite("lumen.contract")
    .with_tags(["contract"])
    .with_description("cmd/api 的 13 导出与契约版本同源（1.43.0）"),
    () => {
      eq_str(@api.lumen_version(), "1.43.0", "api version")
    },
  )

  registry.add_case(
    @mtest.CaseMeta::new("contract/corpus_12")
    .with_suite("lumen.contract")
    .with_tags(["contract"])
    .with_description("12 屏语料与 lumen_corpus 导出一致"),
    () => {
      let corpus = @lib.corpus()
      eq_int(corpus.length(), 12, "lib corpus screens")
      let api_corpus = @api.lumen_corpus()
      eq_int(count_sub(api_corpus, "\"name\":"), 12, "api corpus names")
      eq_int(count_sub(api_corpus, "01_login"), 1, "01_login present")
      eq_int(count_sub(api_corpus, "12_loading"), 1, "12_loading present")
    },
  )

  registry.add_case(
    @mtest.CaseMeta::new("contract/check_render_agree")
    .with_suite("lumen.contract")
    .with_tags(["contract", "render", "api"])
    .with_description("12 屏 check 与 render 的 mounted/rejected 同源（JSON 导出）"),
    () => {
      for pair in @lib.corpus() {
        let name = pair.0
        let src = join_lines(pair.1)
        let ck = @lib.check_file(pair.1)
        eq_int(ck.rejected, 0, "rejected " + name)
        check(ck.mounted > 0, "mounted>0 " + name)
        let rs = @api.lumen_render(src)
        check(rs.contains("\"mounted\":\{ck.mounted}"), "render mounted " + name)
        check(rs.contains("\"rejected\":0"), "render rejected " + name)
        check(rs.contains("\"pr\":false"), "render pr field " + name)
      }
    },
  )

  registry.add_case(
    @mtest.CaseMeta::new("contract/semantics_shape")
    .with_suite("lumen.contract")
    .with_tags(["contract", "semantics"])
    .with_description("语义树 15 字段、不新增 pressed/hovered，focused 只看 focus 段"),
    () => {
      let nodes = demo_nodes()
      let sem0 = @lib.semantics_of(nodes, "disabled=off;focus=go;hover=cb;press=go")
      let sem1 = @lib.semantics_of(nodes, "disabled=off;hover=cb;press=go")
      eq_int(sem0.length(), sem1.length(), "semantics length")
      let mut focused = 0
      for n in sem0 {
        if n.focused {
          focused = focused + 1
          eq_str(n.id, "go", "focused id")
        }
      }
      eq_int(focused, 1, "focused count")
      let js = @lib.semantics_json(nodes, "disabled=off;focus=go;press=cb")
      eq_int(count_sub(js, "\"focused\":true"), 1, "semantics focused true")
      eq_int(count_sub(js, "\"pressed\""), 0, "semantics no pressed")
      eq_int(count_sub(js, "\"pr\":"), 0, "semantics no pr")
    },
  )

  // lazy fixture 用例：fixture 值 → 参数化用例体（pytest-lazy-fixtures 等价）
  registry.add_parametrized_lazy(
    "contract/version_from_fixture",
    [@mtest.lazy_fixture("lumen_version")],
    value => {
      eq_str(value, "1.43.0", "fixture lumen_version")
    },
  )

  // ---- render：12 屏参数化（一屏一用例；每屏 40 字段尾与无视图位）----
  for pair in @lib.corpus() {
    let screen_name = pair.0
    registry.add_case(
      @mtest.CaseMeta::new("render/" + screen_name)
      .with_suite("lumen.render")
      .with_tags(["contract", "render"])
      .with_description("屏幕 \{screen_name}：首帧无 fo/hv/pr、layout_json 尾字段、check 无拒行"),
      () => {
        let lines = screen_lines(screen_name)
        let src = join_lines(lines)
        let nodes = @lib.mount_nodes(lines)
        let st0 = @lib.encode_state(@lib.init_state(nodes))
        let (_, boxes) = @lib.view_state(nodes, st0)
        check(boxes.length() > 0, screen_name + " boxes not empty")
        check_false_view_bits(boxes, screen_name)
        let js = @lib.layout_json(boxes)
        eq_int(count_sub(js, "\"pr\":false"), boxes.length(), screen_name + " pr false count")
        eq_int(count_sub(js, "\"fo\":true"), 0, screen_name + " fo false")
        eq_int(count_sub(js, "\"hv\":true"), 0, screen_name + " hv false")
        check(js.contains("\"barH\":0,\"fo\":false,\"hv\":false,\"pr\":false"), screen_name + " tail")
        let api_render = @api.lumen_render(src)
        check(api_render.contains("\"version\":\"1.43.0\""), screen_name + " api version")
      },
    )
  }

  // ---- state：参数化 roundtrip（mtest add_parametrized_cases 组合参数化）----
  let states = [
    "disabled=off",
    "selected=a;drag=s:300",
    "hidden=h;disabled=off;hover=cb;press=go",
    "disabled=off;hover=go;press=go;focus=go",
    "checked=a;disabled=b;scroll=feed:68;value=x:1;drag=s:720",
  ]
  registry.add_parametrized_cases(
    "state/parse_roundtrip",
    [("state", states)],
    params => {
      let s = match params.get("state") {
        Some(v) => v
        None => fail("missing state param")
      }
      eq_str(@lib.encode_state(@lib.parse_state(s)), s, "state roundtrip")
    },
  )

  registry.add_case(
    @mtest.CaseMeta::new("state/hover_press_first_wins")
    .with_suite("lumen.state")
    .with_tags(["state", "pointer"])
    .with_description("hover/press 段：精确键名、逗号列表先到者赢、重复段先到者赢、未知段保留"),
    () => {
      eq_str(@lib.parse_hover("hover=go,cb"), "go", "hover list first wins")
      eq_str(@lib.parse_hover("hover=go;hover=cb"), "go", "hover dup first wins")
      eq_str(@lib.parse_hover("press=go;hover=cb"), "cb", "hover exact key")
      eq_str(@lib.parse_press("press=go,cb"), "go", "press list first wins")
      eq_str(@lib.parse_press("press=go;press=cb"), "go", "press dup first wins")
      eq_str(@lib.parse_press("hover=cb;press=go"), "go", "press exact key")
      eq_str(@lib.parse_hover("hover="), "", "hover empty")
      eq_str(@lib.parse_press("press="), "", "press empty")
      let st = @lib.parse_state("selected=a;drag=s:300;hover=go;press=go;focus=cb;zz=1")
      eq_str(
        @lib.encode_state(st),
        "selected=a;drag=s:300;hover=go;press=go;focus=cb;zz=1",
        "unknown segments preserved",
      )
      eq_str(
        @lib.with_focus("selected=a;drag=s:300;hover=go;press=go;focus=cb", "go"),
        "selected=a;drag=s:300;hover=go;press=go;focus=go",
        "with_focus keeps hover/press before focus",
      )
    },
  )

  // ---- pointer：hover / press 投影与并行 ----
  registry.add_case(
    @mtest.CaseMeta::new("pointer/hover_projection")
    .with_suite("lumen.pointer")
    .with_tags(["pointer", "hover"])
    .with_description("hv 只标可悬停（与可聚焦同源），几何不变，段保留"),
    () => {
      let nodes = demo_nodes()
      let none = @lib.dispatch(nodes, "disabled=off", -9, -9)
      eq_str(hv_ids(none.boxes), "", "no hover")
      let g = @lib.dispatch(nodes, "disabled=off;hover=go", -9, -9)
      eq_str(hv_ids(g.boxes), "go", "hover go")
      eq_str(g.state, "disabled=off;hover=go", "hover state preserved")
      eq_str(hv_ids(@lib.dispatch(nodes, "disabled=off;hover=cb", -9, -9).boxes), "cb", "hover cb")
      eq_str(hv_ids(@lib.dispatch(nodes, "disabled=off;hover=t1", -9, -9).boxes), "t1", "hover t1")
      eq_str(hv_ids(@lib.dispatch(nodes, "disabled=off;hover=name", -9, -9).boxes), "name", "hover name")
      for st in [
        "disabled=off;hover=off",
        "disabled=off;hover=busy",
        "disabled=off;hover=dead",
        "disabled=off;hover=title",
        "disabled=off;hover=ghost",
        "disabled=off;hidden=go;hover=go",
      ] {
        eq_str(hv_ids(@lib.dispatch(nodes, st, -9, -9).boxes), "", "hover not actionable " + st)
      }
      let dh = @lib.dispatch(nodes, "disabled=off;hidden=go;hover=go", -9, -9)
      eq_str(dh.state, "hidden=go;disabled=off;hover=go", "hidden preserves hover")
      eq_str(geom_sig(g.boxes), geom_sig(none.boxes), "hover does not change geometry")
    },
  )

  registry.add_case(
    @mtest.CaseMeta::new("pointer/press_projection")
    .with_suite("lumen.pointer")
    .with_tags(["pointer", "press"])
    .with_description("pr 只标可按下（与可悬停同源），几何不变，段保留"),
    () => {
      let nodes = demo_nodes()
      let none = @lib.dispatch(nodes, "disabled=off", -9, -9)
      eq_str(pr_ids(none.boxes), "", "no press")
      let g = @lib.dispatch(nodes, "disabled=off;press=go", -9, -9)
      eq_str(pr_ids(g.boxes), "go", "press go")
      eq_str(g.state, "disabled=off;press=go", "press state preserved")
      eq_str(pr_ids(@lib.dispatch(nodes, "disabled=off;press=cb", -9, -9).boxes), "cb", "press cb")
      eq_str(pr_ids(@lib.dispatch(nodes, "disabled=off;press=t1", -9, -9).boxes), "t1", "press t1")
      eq_str(pr_ids(@lib.dispatch(nodes, "disabled=off;press=name", -9, -9).boxes), "name", "press name")
      for st in [
        "disabled=off;press=off",
        "disabled=off;press=busy",
        "disabled=off;press=dead",
        "disabled=off;press=title",
        "disabled=off;press=ghost",
        "disabled=off;hidden=go;press=go",
      ] {
        eq_str(pr_ids(@lib.dispatch(nodes, st, -9, -9).boxes), "", "press not actionable " + st)
      }
      let dh = @lib.dispatch(nodes, "disabled=off;hidden=go;press=go", -9, -9)
      eq_str(dh.state, "hidden=go;disabled=off;press=go", "hidden preserves press")
      eq_str(geom_sig(g.boxes), geom_sig(none.boxes), "press does not change geometry")
    },
  )

  registry.add_case(
    @mtest.CaseMeta::new("pointer/hover_press_parallel")
    .with_suite("lumen.pointer")
    .with_tags(["pointer", "hover", "press"])
    .with_description("fo/hv/pr 各读各的段：可同盒可分行；input/key 保留 press 段"),
    () => {
      let nodes = demo_nodes()
      let m = @lib.dispatch(nodes, "disabled=off;hover=cb;press=go", -9, -9)
      eq_str(hv_ids(m.boxes), "cb", "mix hv")
      eq_str(pr_ids(m.boxes), "go", "mix pr")
      let same = @lib.dispatch(nodes, "disabled=off;focus=go;hover=go;press=go", -9, -9)
      eq_str(fo_ids(same.boxes), "go", "same fo")
      eq_str(hv_ids(same.boxes), "go", "same hv")
      eq_str(pr_ids(same.boxes), "go", "same pr")
      let diff = @lib.dispatch(nodes, "disabled=off;focus=cb;hover=name;press=go", -9, -9)
      eq_str(fo_ids(diff.boxes), "cb", "diff fo")
      eq_str(hv_ids(diff.boxes), "name", "diff hv")
      eq_str(pr_ids(diff.boxes), "go", "diff pr")
      let inp = @lib.input(nodes, "disabled=off;press=go;focus=name", "name", "Ada")
      eq_str(pr_ids(inp.boxes), "go", "input pr")
      eq_str(fo_ids(inp.boxes), "name", "input fo")
      check(inp.state.contains("press=go"), "input preserves press")
      let k = @lib.key(nodes, "disabled=off;hover=go;press=go", "Tab")
      eq_str(k.focus, "go", "key focus")
      eq_str(hv_ids(k.boxes), "go", "key hv")
      eq_str(pr_ids(k.boxes), "go", "key pr")
      eq_str(k.state, "disabled=off;hover=go;press=go;focus=go", "key canonical order")
    },
  )

  registry.add_case(
    @mtest.CaseMeta::new("pointer/pure_view_bits")
    .with_suite("lumen.pointer")
    .with_tags(["pointer", "hover", "press"])
    .with_description("hv/pr 是纯视图位：不改几何与其它盒字段；布局 JSON 末位 pr"),
    () => {
      let nodes = demo_nodes()
      let (_, b0) = @lib.view_state(nodes, "disabled=off")
      let hb = @lib.dispatch(nodes, "disabled=off;hover=cb", -9, -9).boxes
      let pb = @lib.dispatch(nodes, "disabled=off;press=cb", -9, -9).boxes
      eq_int(hb.length(), b0.length(), "hover box count")
      eq_int(pb.length(), b0.length(), "press box count")
      eq_str(geom_sig(hb), geom_sig(b0), "hover geometry unchanged")
      eq_str(geom_sig(pb), geom_sig(b0), "press geometry unchanged")
      for i in 0..<b0.length() {
        eq_str(hb[i].id, b0[i].id, "hover box id")
        eq_str(pb[i].id, b0[i].id, "press box id")
        if b0[i].id == "cb" {
          check(hb[i].hv, "hover cb true")
          check(pb[i].pr, "press cb true")
        } else {
          check(!hb[i].hv, "hover non-target false")
          check(!pb[i].pr, "press non-target false")
        }
        check(!hb[i].pr, "hover leaves pr false")
        check(!pb[i].hv, "press leaves hv false")
      }
      let js = @lib.layout_json(pb)
      eq_int(count_sub(js, "\"pr\":true"), 1, "json pr true one")
      eq_int(count_sub(js, "\"pr\":false"), pb.length() - 1, "json pr false rest")
      check(js.contains("\"barH\":0,\"fo\":false,\"hv\":false,\"pr\":true"), "json pr tail")
    },
  )

  // ---- interaction：点击 / 键盘 / 输入 / 语义 ----
  registry.add_case(
    @mtest.CaseMeta::new("interaction/dispatch_checkbox_toggle")
    .with_suite("lumen.interaction")
    .with_tags(["interaction", "dispatch"])
    .with_description("命中 Checkbox 中心 → toggles checked 段且几何不变"),
    () => {
      let nodes = demo_nodes()
      let (_, boxes) = @lib.view_state(nodes, "disabled=off")
      let cb = match box_by_id(boxes, "cb") {
        Some(b) => b
        None => fail("missing cb box")
      }
      let cx = cb.x + cb.w / 2
      let cy = cb.y + cb.h / 2
      let d = @lib.dispatch(nodes, "disabled=off", cx, cy)
      check(d.hit, "dispatch hit")
      eq_str(d.id, "cb", "dispatch hit id")
      check(d.handled, "dispatch handled")
      check(d.state.contains("checked=cb"), "dispatch toggled checked")
    },
  )

  registry.add_case(
    @mtest.CaseMeta::new("interaction/key_enter_activate")
    .with_suite("lumen.interaction")
    .with_tags(["interaction", "keyboard"])
    .with_description("Enter 按焦点 id 激活 on_tap（不走坐标）"),
    () => {
      let nodes = demo_nodes()
      let k = @lib.key(nodes, "disabled=off;focus=go", "Enter")
      check(k.handled, "Enter handled")
      check(k.state.contains("hidden=hint"), "Enter executes hide:hint")
      eq_str(k.focus, "go", "focus stays on go")
    },
  )

  registry.add_case(
    @mtest.CaseMeta::new("interaction/input_value")
    .with_suite("lumen.interaction")
    .with_tags(["interaction", "input"])
    .with_description("lumen 输入入口写入 value 段并回显到盒 label"),
    () => {
      let nodes = demo_nodes()
      let r = @lib.input(nodes, "disabled=off", "name", "Ada")
      check(r.handled, "input handled")
      check(r.state.contains("value=name:Ada"), "input state value")
      let box = match box_by_id(r.boxes, "name") {
        Some(b) => b
        None => fail("missing name box")
      }
      eq_str(box.label, "Ada", "input box label")
    },
  )

  registry.add_case(
    @mtest.CaseMeta::new("interaction/semantics_focus_only")
    .with_suite("lumen.interaction")
    .with_tags(["interaction", "semantics"])
    .with_description("语义树 focused 只看 focus 段；hv/pr 不影响语义"),
    () => {
      let nodes = demo_nodes()
      let a = @lib.semantics_of(nodes, "disabled=off;hover=cb;press=go")
      let b = @lib.semantics_of(nodes, "disabled=off;focus=go;hover=cb;press=go")
      eq_int(a.length(), b.length(), "semantics length unchanged")
      let mut af = 0
      for n in a {
        if n.focused {
          af = af + 1
        }
      }
      eq_int(af, 0, "no focus in hover/press semantics")
      let mut bf = ""
      for n in b {
        if n.focused {
          bf = n.id
        }
      }
      eq_str(bf, "go", "focus id in semantics")
    },
  )

  // ---- api：13 导出 JSON 层（cmd/api 黑盒）----
  registry.add_case(
    @mtest.CaseMeta::new("api/json_exports_contract")
    .with_suite("lumen.api")
    .with_tags(["contract", "api"])
    .with_description("cmd/api 导出：version/render/layout/check/hittest/dispatch/input/semantics/key/corpus 形状"),
    () => {
      let src = demo_source()
      eq_str(@api.lumen_version(), "1.43.0", "api version")
      let r = @api.lumen_render(src)
      check(r.contains("\"version\":\"1.43.0\""), "render version")
      check(r.contains("\"mounted\":"), "render mounted")
      check(r.contains("\"boxes\":["), "render boxes")
      check(@api.lumen_layout(src).has_prefix("["), "layout array")
      check(@api.lumen_check(src).contains("\"mounted\":"), "check mounted")
      check(@api.lumen_hittest(src, 0, 0).contains("\"hit\":"), "hittest hit")
      check(@api.lumen_dispatch(src, "disabled=off", -9, -9).contains("\"handled\":"), "dispatch handled")
      check(@api.lumen_input(src, "disabled=off", "name", "Ada").contains("\"handled\":true"), "input handled")
      check(@api.lumen_semantics(src, "disabled=off").contains("\"nodes\":["), "semantics nodes")
      check(@api.lumen_key(src, "disabled=off", "Tab").contains("\"focus\":\"go\""), "key focus")
      check(@api.lumen_corpus().contains("01_login"), "corpus name")
    },
  )

  registry.add_case(
    @mtest.CaseMeta::new("api/key_press_state_order")
    .with_suite("lumen.api")
    .with_tags(["pointer", "press", "api"])
    .with_description("lumen_key 的 JSON 输出：hover → press → focus 规范顺序与 pr 投影"),
    () => {
      let src = demo_source()
      let k = @api.lumen_key(src, "disabled=off;hover=go;press=go", "Tab")
      check(
        k.contains("\"state\":\"disabled=off;hover=go;press=go;focus=go\""),
        "key canonical state",
      )
      eq_int(count_sub(k, "\"pr\":true"), 1, "key pr true")
      eq_int(count_sub(k, "\"hv\":true"), 1, "key hv true")
      eq_int(count_sub(k, "\"fo\":true"), 1, "key fo true")
    },
  )

  registry.add_case(
    @mtest.CaseMeta::new("api/dispatch_press_projection")
    .with_suite("lumen.api")
    .with_tags(["pointer", "press", "api"])
    .with_description("lumen_dispatch 的 JSON 输出：press=cb 唯一 pr 且 state 保留"),
    () => {
      let src = demo_source()
      let d = @api.lumen_dispatch(src, "disabled=off;press=cb", -9, -9)
      eq_int(count_sub(d, "\"pr\":true"), 1, "dispatch pr true")
      eq_int(count_sub(d, "\"hv\":true"), 0, "dispatch hv none")
      check(d.contains("\"state\":\"disabled=off;press=cb\""), "dispatch state preserved")
      check(d.contains("\"id\":\"cb\",\"kind\":\"Checkbox\""), "dispatch cb box")
    },
  )
}
