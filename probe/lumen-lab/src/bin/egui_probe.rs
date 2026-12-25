//! V3：egui 无头验证 —— 9 点定位 + Z 序（按 layer_id_at 判定）+ 增量挂载
use egui::{Area, Color32, Context, Id, LayerId, Order, Pos2, RawInput, Rect, Vec2};

fn anchor_pos(container: Rect, size: Vec2, align: &str, margin: f32) -> Pos2 {
    let (ax, ay) = match align {
        "TopLeft" => (0.0, 0.0),
        "TopCenter" => (0.5, 0.0),
        "TopRight" => (1.0, 0.0),
        "CenterLeft" => (0.0, 0.5),
        "Center" => (0.5, 0.5),
        "CenterRight" => (1.0, 0.5),
        "BottomLeft" => (0.0, 1.0),
        "BottomCenter" => (0.5, 1.0),
        "BottomRight" => (1.0, 1.0),
        _ => (0.0, 0.0),
    };
    let usable = Vec2::new(
        container.width() - size.x - 2.0 * margin,
        container.height() - size.y - 2.0 * margin,
    );
    Pos2::new(
        container.min.x + margin + usable.x * ax,
        container.min.y + margin + usable.y * ay,
    )
}

fn place(ctx: &Context, id: &str, pos: Pos2, size: Vec2, order: Order, color: Color32) -> (Rect, LayerId) {
    let r = Area::new(Id::new(id)).fixed_pos(pos).order(order).show(ctx, |ui| {
        let (rect, _) = ui.allocate_exact_size(size, egui::Sense::hover());
        ui.painter().rect_filled(rect, 0.0, color);
    });
    (r.response.rect, r.response.layer_id)
}

fn main() {
    let ctx = Context::default();
    let screen = Rect::from_min_size(Pos2::ZERO, Vec2::new(390.0, 844.0));
    let mut checks: Vec<(String, bool, String)> = Vec::new();
    let mut card_layer: Option<LayerId> = None;
    let mut dlg_layer: Option<LayerId> = None;

    for frame in 0..3 {
        let input = RawInput { screen_rect: Some(screen), ..Default::default() };
        ctx.run_pass(input, |ctx| {
            let (root, _) = place(
                ctx,
                "root",
                screen.min,
                screen.size(),
                Order::Background,
                Color32::from_rgb(18, 18, 22),
            );

            let card_size = Vec2::new(320.0, 200.0);
            let card_pos = anchor_pos(root, card_size, "Center", 24.0);
            let (card, cl) = place(ctx, "card", card_pos, card_size, Order::Middle, Color32::from_rgb(40, 40, 48));
            if frame == 2 {
                card_layer = Some(cl);
                checks.push((
                    "9点定位 Center".into(),
                    (card.min.x - 35.0).abs() < 0.6 && (card.min.y - 322.0).abs() < 0.6,
                    format!("card.min={:?}", card.min),
                ));
            }

            let dlg_size = Vec2::new(280.0, 160.0);
            let dlg_pos = anchor_pos(root, dlg_size, "Center", 24.0);
            let (dlg, dl) = place(
                ctx,
                "dialog",
                dlg_pos,
                dlg_size,
                Order::Foreground,
                Color32::from_rgb(200, 60, 60),
            );
            if frame == 2 {
                dlg_layer = Some(dl);
                checks.push((
                    "浮层与卡片重叠（可判定 Z 序）".into(),
                    dlg.intersects(card),
                    format!("dlg.min={:?} card.min={:?}", dlg.min, card.min),
                ));
            }

            if frame >= 1 {
                let p = anchor_pos(root, Vec2::new(100.0, 24.0), "TopCenter", 8.0);
                let (incr, _) = place(
                    ctx,
                    "incr",
                    p,
                    Vec2::new(100.0, 24.0),
                    Order::Middle,
                    Color32::from_rgb(60, 120, 200),
                );
                if frame == 2 {
                    checks.push((
                        "增量挂载不移动已挂载元素".into(),
                        (card.min.x - 35.0).abs() < 0.6 && incr.min.y < card.min.y,
                        format!("incr.min={:?} card.min.x={}", incr.min, card.min.x),
                    ));
                }
            }

            if frame == 2 {
                let names = [
                    "TopLeft", "TopCenter", "TopRight", "CenterLeft", "Center",
                    "CenterRight", "BottomLeft", "BottomCenter", "BottomRight",
                ];
                let mut ok = true;
                let mut detail = String::from("9/9 在容器内");
                for (i, n) in names.iter().enumerate() {
                    let sz = Vec2::new(40.0, 20.0);
                    let p = anchor_pos(root, sz, n, 10.0);
                    let (r, _) = place(ctx, &format!("p{i}"), p, sz, Order::Middle, Color32::from_rgb(30, 90, 60));
                    let inside = r.min.x >= -0.1
                        && r.min.y >= -0.1
                        && r.max.x <= screen.width() + 0.1
                        && r.max.y <= screen.height() + 0.1;
                    if !inside {
                        ok = false;
                        detail = format!("{n} 越界 {:?}", r);
                    }
                }
                checks.push(("9 点全部在容器内".into(), ok, detail));
            }
        });
    }

    let probe = Pos2::new(195.0, 422.0);
    let top = ctx.layer_id_at(probe);
    let z_ok = match (top, dlg_layer, card_layer) {
        (Some(t), Some(d), Some(c)) => t == d && d != c,
        _ => false,
    };
    checks.push((
        "Z 序：重叠点最上层是浮层".into(),
        z_ok,
        format!("top={top:?} dlg={dlg_layer:?} card={card_layer:?}"),
    ));

    let mut pass = 0;
    for (name, ok, detail) in &checks {
        println!("{} {:<28} {}", if *ok { "PASS" } else { "FAIL" }, name, detail);
        if *ok {
            pass += 1;
        }
    }
    println!("结果 {pass}/{}", checks.len());
    if pass != checks.len() {
        std::process::exit(1);
    }
}
