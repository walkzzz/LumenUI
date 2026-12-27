///|
/// 语料：与 Rust 原型 lumen-lab 相同的 8 屏 63 行（编译期内嵌，避免 fs 依赖）
pub fn corpus() -> Array[(String, Array[String])] {
  [
    ("01_login", [
      "Column { id: \"root\", spacing: 16, padding: 24, width: Pct(100) }",
      "Image { id: \"logo\", parent_id: \"root\", src: \"asset://logo.png\", width: Px(64), height: Px(64), alignment: Center }",
      "Text { id: \"title\", parent_id: \"root\", text: \"欢迎回来\", size: 24, weight: 600, alignment: Center }",
      "TextField { id: \"phone\", parent_id: \"root\", placeholder: \"手机号（11 位）\", max_chars: 11 }",
      "TextField { id: \"pwd\", parent_id: \"root\", placeholder: \"密码（至少 8 位）\", max_chars: 32, secure: true }",
      "Row { id: \"row_echo\", parent_id: \"root\", spacing: 6 }",
      "Text { id: \"echo_label\", parent_id: \"row_echo\", text: \"账号：\", size: 12 }",
      "Text { id: \"echo_phone\", parent_id: \"row_echo\", text_from: \"phone\", size: 12 }",
      "Button { id: \"submit\", parent_id: \"root\", label: \"登录\", variant: Primary, on_tap: \"hide:hint\", enter: FadeIn }",
      "Text { id: \"hint\", parent_id: \"root\", text: \"未注册手机号将自动创建账号\", size: 12, color: Named(\"on_surface_variant\"), alignment: Center }",
    ]),
    ("02_product_list", [
      "Column { id: \"root\", ..DEFAULT_COLUMN, spacing: 0 }",
      "Row { id: \"hdr\", parent_id: \"root\", spacing: 8, padding: 16, align: CenterLeft }",
      "Text { id: \"hdr_title\", parent_id: \"hdr\", text: \"为你推荐\", size: 18, weight: 600 }",
      "Button { id: \"hdr_more\", parent_id: \"hdr\", label: \"全部\", variant: Ghost, on_tap: \"open_all\" }",
      "Divider { id: \"d1\", parent_id: \"root\", thickness: 1 }",
      "Image { id: \"hero\", parent_id: \"root\", src: \"https://cdn.example.com/a.jpg\", fit: Cover, radius: 12, height: Px(180) }",
      "ListTile { id: \"p1\", parent_id: \"root\", title: \"手冲咖啡壶\", subtitle: \"¥ 189\", trailing: \"库存 12\", on_tap: \"open_p1\" }",
      "ListTile { id: \"p2\", parent_id: \"root\", title: \"陶瓷滤杯\", subtitle: \"¥ 69\", trailing: \"库存 3\", on_tap: \"open_p2\" }",
      "ListTile { id: \"p3\", parent_id: \"root\", title: \"滤纸 100 张\", subtitle: \"¥ 25\", on_tap: \"open_p3\" }",
    ]),
    ("03_detail", [
      "Column { id: \"root\", spacing: 12, padding: 16 }",
      "Image { id: \"hero\", parent_id: \"root\", src: \"https://cdn.example.com/p1.jpg\", fit: Cover, radius: 16, height: Px(240) }",
      "Row { id: \"title_row\", parent_id: \"root\", spacing: 8, align: CenterLeft }",
      "Text { id: \"name\", parent_id: \"title_row\", text: \"手冲咖啡壶 500ml\", size: 20, weight: 600 }",
      "Button { id: \"fav\", parent_id: \"title_row\", label: \"收藏\", variant: Ghost, on_tap: \"toggle_fav\" }",
      "Text { id: \"desc\", parent_id: \"root\", text: \"硼硅玻璃壶身，耐高温，配木质手柄。\", size: 14, max_lines: 3 }",
      "Divider { id: \"d\", parent_id: \"root\", thickness: 1, inset: 8 }",
      "Row { id: \"buy_row\", parent_id: \"root\", spacing: 12, align: CenterRight }",
      "Text { id: \"price\", parent_id: \"buy_row\", text: \"¥ 189\", size: 22, weight: 700, color: Rgb(214, 48, 49) }",
      "Button { id: \"buy\", parent_id: \"buy_row\", label: \"立即购买\", variant: Primary, on_tap: \"buy_now\" }",
    ]),
    ("04_settings", [
      "ScrollView { id: \"root\", direction: Vertical, scrollbar: Auto, bounce: true }",
      "Column { id: \"body\", parent_id: \"root\", spacing: 0 }",
      "Row { id: \"sec1_row\", parent_id: \"body\", padding: 16 }",
      "Text { id: \"sec1\", parent_id: \"sec1_row\", text: \"账户\", size: 12, color: Named(\"on_surface_variant\") }",
      "ListTile { id: \"it_profile\", parent_id: \"body\", title: \"个人资料\", trailing: \">\", on_tap: \"go_profile\" }",
      "ListTile { id: \"it_security\", parent_id: \"body\", title: \"账号安全\", trailing: \">\", on_tap: \"go_security\" }",
      "Divider { id: \"d1\", parent_id: \"body\" }",
      "ListTile { id: \"it_notify\", parent_id: \"body\", title: \"通知设置\", trailing: \">\", on_tap: \"go_notify\" }",
      "ListTile { id: \"it_about\", parent_id: \"body\", title: \"关于\", trailing: \"v1.6.0\", on_tap: \"go_about\" }",
    ]),
    ("05_dialog", [
      "Stack { id: \"root\", padding: 0 }",
      "Column { id: \"bg\", parent_id: \"root\", spacing: 8, padding: 16 }",
      "ListTile { id: \"row1\", parent_id: \"bg\", title: \"订单 #20261225\" }",
      "ListTile { id: \"row2\", parent_id: \"bg\", title: \"已支付\", trailing: \"¥ 189\" }",
      "Dialog { id: \"confirm\", parent_id: \"root\", title: \"确认删除？\", closable: true, mask: true, on_close: \"hide:confirm\", enter: ZoomIn }",
      "Row { id: \"acts\", parent_id: \"confirm\", spacing: 12, align: CenterRight }",
      "Button { id: \"cancel\", parent_id: \"acts\", label: \"取消\", variant: Secondary, on_tap: \"hide:confirm\" }",
      "Button { id: \"ok\", parent_id: \"acts\", label: \"删除\", variant: Danger, on_tap: \"hide:confirm\" }",
    ]),
    ("06_empty", [
      "Stack { id: \"root\" }",
      "Column { id: \"center\", parent_id: \"root\", spacing: 12, alignment: Center, padding: 24 }",
      "Image { id: \"illus\", parent_id: \"center\", src: \"asset://empty.png\", width: Px(120), height: Px(120), alignment: Center }",
      "Text { id: \"t\", parent_id: \"center\", text: \"还没有收藏\", size: 16, weight: 500, alignment: Center }",
      "Text { id: \"s\", parent_id: \"center\", text: \"看到喜欢的商品点收藏，就会出现在这里\", size: 13, color: Named(\"on_surface_variant\"), alignment: Center }",
      "Button { id: \"go\", parent_id: \"center\", label: \"去逛逛\", variant: Primary, on_tap: \"go_home\" }",
    ]),
    ("07_error", [
      "Column { id: \"root\", spacing: 12, padding: 24, align: Center }",
      "Text { id: \"t\", parent_id: \"root\", text: \"加载失败\", size: 18, weight: 600, alignment: Center }",
      "Text { id: \"s\", parent_id: \"root\", text: \"网络异常，请稍后重试\", size: 13, color: Named(\"error\"), alignment: Center }",
      "Button { id: \"retry\", parent_id: \"root\", label: \"重试\", variant: Primary, on_tap: \"reload\", enter: FadeIn }",
    ]),
    ("08_profile", [
      "Column { id: \"root\", spacing: 16, padding: 24 }",
      "Stack { id: \"avatar_box\", parent_id: \"root\", width: Px(96), height: Px(96), alignment: Center }",
      "Image { id: \"avatar\", parent_id: \"avatar_box\", src: \"https://cdn.example.com/u.jpg\", fit: Cover, radius: 48, width: Px(96), height: Px(96) }",
      "Text { id: \"name\", parent_id: \"root\", text: \"张伟\", size: 20, weight: 600, alignment: Center }",
      "Text { id: \"bio\", parent_id: \"root\", text: \"咖啡爱好者\", size: 13, color: Named(\"on_surface_variant\"), alignment: Center }",
      "Divider { id: \"d\", parent_id: \"root\", thickness: 1 }",
      "Row { id: \"stats\", parent_id: \"root\", spacing: 24, align: Center }",
      "Text { id: \"s1\", parent_id: \"stats\", text: \"关注 12\", size: 14 }",
      "Text { id: \"s2\", parent_id: \"stats\", text: \"粉丝 340\", size: 14 }",
      "Text { id: \"s3\", parent_id: \"stats\", text: \"获赞 1.2k\", size: 14 }",
      "ListTile { id: \"edit\", parent_id: \"root\", title: \"编辑资料\", trailing: \">\", on_tap: \"edit_profile\" }",
    ]),
    // M2-AA：这里原来是 `Row` + 三个 `Ghost Button` **手搭**的标签栏——
    // `Tabs` 组件从 M0 起就没被任何真实界面用过（11 屏 0 个），所以它「有没有段」
    // 一直没人知道。现在段是真子节点：`Tabs` 是容器，三个 `Button` 各占一段。
    // M2-AB：段上的 `select:` 全部删掉——切段是 `Tabs` 的**控件本体育义**（点段即选中），
    // 页面再抄一遍自己的 id 只是多一个抄错的机会（A175/A177）。
    // 段上留下的 `show/hide` 是**面板显隐**：它必须按段不同，而动作串是静态的、
    // 也没有条件语义，所以只能写在段上。这是本段留下的边界（规格卡 §7）。
    ("09_tabs", [
      "Column { id: \"root\", spacing: 0, padding: 12 }",
      "Tabs { id: \"tabs\", parent_id: \"root\", active: 0 }",
      "Button { id: \"tab_a\", parent_id: \"tabs\", label: \"全部\", variant: Ghost, on_tap: \"show:panel_a;hide:panel_b;hide:panel_c\" }",
      "Button { id: \"tab_b\", parent_id: \"tabs\", label: \"已支付\", variant: Ghost, on_tap: \"show:panel_b;hide:panel_a;hide:panel_c\" }",
      "Button { id: \"tab_c\", parent_id: \"tabs\", label: \"已取消\", variant: Ghost, on_tap: \"show:panel_c;hide:panel_a;hide:panel_b\" }",
      "Column { id: \"panel_a\", parent_id: \"root\", spacing: 0 }",
      "Text { id: \"pa_a\", parent_id: \"panel_a\", text: \"全部订单 12 笔\", size: 14 }",
      "ListTile { id: \"a1\", parent_id: \"panel_a\", title: \"订单 #20261225\", subtitle: \"¥ 189\", trailing: \">\" }",
      "ListTile { id: \"a2\", parent_id: \"panel_a\", title: \"订单 #20261224\", subtitle: \"¥ 69\", trailing: \">\" }",
      "Column { id: \"panel_b\", parent_id: \"root\", spacing: 0, visible: false }",
      "Text { id: \"pa_b\", parent_id: \"panel_b\", text: \"已支付 9 笔\", size: 14 }",
      "ListTile { id: \"b1\", parent_id: \"panel_b\", title: \"订单 #20261225\", subtitle: \"¥ 189\", trailing: \">\" }",
      "Column { id: \"panel_c\", parent_id: \"root\", spacing: 0, visible: false }",
      "Text { id: \"pa_c\", parent_id: \"panel_c\", text: \"已取消 3 笔\", size: 14 }",
      "ListTile { id: \"c1\", parent_id: \"panel_c\", title: \"订单 #20261220\", subtitle: \"¥ 69\", trailing: \">\" }",
    ]),
    ("10_feed", [
      "Column { id: \"root\", spacing: 8, padding: 12 }",
      "ScrollView { id: \"feed\", parent_id: \"root\", height: 220, padding: 0, direction: Vertical, scrollbar: Auto }",
      "ListTile { id: \"f1\", parent_id: \"feed\", title: \"条目 1\", trailing: \">\" }",
      "ListTile { id: \"f2\", parent_id: \"feed\", title: \"条目 2\", trailing: \">\" }",
      "ListTile { id: \"f3\", parent_id: \"feed\", title: \"条目 3\", trailing: \">\" }",
      "ListTile { id: \"f4\", parent_id: \"feed\", title: \"条目 4\", trailing: \">\" }",
      "ListTile { id: \"f5\", parent_id: \"feed\", title: \"条目 5\", trailing: \">\" }",
      "ListTile { id: \"f6\", parent_id: \"feed\", title: \"条目 6\", trailing: \">\" }",
      "Button { id: \"more\", parent_id: \"root\", label: \"下一屏\", variant: Ghost, on_tap: \"scrollby:feed=96\" }",
      "Button { id: \"to_top\", parent_id: \"root\", label: \"回顶\", variant: Ghost, on_tap: \"scrollto:feed=0\" }",
    ]),
    ("11_form", [
      "Column { id: \"root\", spacing: 12, padding: 24, width: Pct(100) }",
      "Text { id: \"title\", parent_id: \"root\", text: \"完善资料\", size: 20, weight: 600 }",
      "TextField { id: \"mail\", parent_id: \"root\", value: \"a@lumen.dev\", placeholder: \"邮箱\", max_chars: 32, width: Pct(100) }",
      "Row { id: \"row_echo\", parent_id: \"root\", spacing: 6 }",
      "Text { id: \"echo_label\", parent_id: \"row_echo\", text: \"当前：\", size: 13 }",
      "Text { id: \"echo\", parent_id: \"row_echo\", text_from: \"mail\", size: 13 }",
      "TextField { id: \"bio\", parent_id: \"root\", placeholder: \"一句话简介（最多 10 字）\", max_chars: 10, width: Pct(100) }",
      "Divider { id: \"d1\", parent_id: \"root\", thickness: 1 }",
      "TextField { id: \"phone\", parent_id: \"root\", placeholder: \"手机号\", max_chars: 11, width: Pct(100) }",
      "Text { id: \"hint\", parent_id: \"root\", text: \"手机号仅用于登录，不对外展示\", size: 12, color: Named(\"on_surface_variant\") }",
    ]),
    // M2-AI：`loading: true`。这一屏只做一件事——让「提交中」和「普通按钮」并排出现，
    // 于是「拦住了没有」与「画得对不对」都能在同一张图上读出来（P102–P104、P107）。
    // 屏里刻意**不写** `enabled: false`：check_api 的 18e/21e 是「全 11 屏没有一个 en=false」，
    // 那是真语料的零污染基线；组合优先级（en 压过 ld）改用 P105 的专用三按钮小图钉，
    // 不进语料、不碰任何既有基线。
    ("12_loading", [
      "Column { id: \"root\", spacing: 12, padding: 24, width: Pct(100) }",
      "Text { id: \"title\", parent_id: \"root\", text: \"确认订单\", size: 20, weight: 600 }",
      "Button { id: \"pay\", parent_id: \"root\", label: \"支付 ¥ 189\", loading: true, width: Pct(100), on_tap: \"hide:note\" }",
      "Button { id: \"cancel\", parent_id: \"root\", label: \"取消订单\", variant: Ghost, width: Pct(100), on_tap: \"hide:note\" }",
      "Text { id: \"note\", parent_id: \"root\", text: \"支付中请不要关闭页面\", size: 12 }",
    ]),
  ]
}

///|
pub fn isolation() -> Array[String] {
  [
    "Column { id: \"root\", spacing: 12 }",
    "Text { id: \"t1\", parent_id: \"root\", text: \"第一行\" }",
    "@@@ 这是垃圾行 ###",
    "Text { id: \"t2\", parent_id: \"root\", text: \"第三行\" }",
    "Text { id: \"t3\", parent_id: \"root\", text: \"",
    "Button { id: \"b1\", parent_id: \"root\", label: \"按钮\" }",
    "ListTile { id: \"l1\", parent_id: \"root\", title: \"项目\" }",
    "Divider { id: \"d1\", parent_id: \"nonexistent_parent\" }",
    "Image { id: \"i1\", parent_id: \"root\", src: \"a.png\" }",
    "Text { id: \"t9\", parent_id: \"root\", text: \"坏行之后的合法行\", size: 999 }",
    "Row { id: \"r1\", parent_id: \"root\", spacing: 4 }",
    "Text { id: \"t10\", parent_id: \"r1\", text: \"收尾\" }",
  ]
}




