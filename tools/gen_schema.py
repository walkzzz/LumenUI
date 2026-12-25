#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""schema/lumen-schema.json → MoonBit 代码 + manifest。

设计约束（来自 docs/规格卡-M0-A-schema生成.md）：
1. 幂等：不写时间戳，同样输入两次运行产物字节相同（准出判据 E4）。
2. 自检：生成前先验 JSON 自身合法（每个组件都有 id、枚举引用存在、容器 ⊆ 组件），
   不合法直接退出 2，不产出半成品。
3. 只生成，不改别的文件：schema.mbt 里手写的类型定义保留，生成物只提供数据。
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "schema" / "lumen-schema.json"
OUT_MBT = ROOT / "probe" / "lumen-moon" / "schema_gen.mbt"
OUT_MANIFEST = ROOT / "schema" / "manifest.json"

VALID_KINDS = {
    "KStr", "KInt", "KFloat", "KBool", "KEnum",
    "KLen", "KColor", "KStyle", "KAnim", "KBind",
}


def die(msg: str) -> None:
    print(json.dumps({"status": "invalid-schema", "detail": msg}, ensure_ascii=False))
    sys.exit(2)


def load() -> dict:
    if not SRC.exists():
        die(f"缺少源文件 {SRC}")
    doc = json.loads(SRC.read_text(encoding="utf-8"))
    for key in ("version", "enums", "anims", "common", "containers", "components"):
        if key not in doc:
            die(f"缺少顶层键 {key}")
    return doc


def validate(doc: dict) -> None:
    enums = doc["enums"]
    names = [c["name"] for c in doc["components"]]
    if len(set(names)) != len(names):
        die("组件名重复")
    for c in doc["components"]:
        field_names = [f["name"] for f in doc["common"] + c["fields"]]
        if len(set(field_names)) != len(field_names):
            die(f"{c['name']} 字段名重复（common 与自有字段冲突）")
        if "id" not in field_names:
            die(f"{c['name']} 缺少 id 字段")
    for group in [doc["common"]] + [c["fields"] for c in doc["components"]]:
        for f in group:
            if f["kind"] not in VALID_KINDS:
                die(f"{f['name']} 的类型 {f['kind']} 不在 {sorted(VALID_KINDS)}")
            if f["kind"] == "KEnum":
                if "enum" not in f:
                    die(f"{f['name']} 是 KEnum 但没写 enum 引用")
                if f["enum"] not in enums:
                    die(f"{f['name']} 引用了不存在的枚举 {f['enum']}")
            if f["kind"] in ("KInt", "KFloat") and ("lo" not in f or "hi" not in f):
                die(f"{f['name']} 是数值类型但缺 lo/hi")
    for c in doc["containers"]:
        if c not in names:
            die(f"容器 {c} 不在组件集合内")
    if not doc["containers"]:
        die("容器集合为空")
    if len(names) < 1:
        die("组件集合为空")


def q(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def arr(items) -> str:
    return "[" + ", ".join(q(i) for i in items) + "]"


def render_field(f: dict, enums: dict) -> str:
    opts = arr(enums[f["enum"]]) if f["kind"] == "KEnum" else "[]"
    lo = f.get("lo", 0)
    hi = f.get("hi", 0)
    return (
        "{ name: %s, k: %s, lo: %d, hi: %d, opts: %s }"
        % (q(f["name"]), f["kind"], lo, hi, opts)
    )


def render(doc: dict) -> str:
    enums = doc["enums"]
    lines = [
        "///|",
        "/// 生成物，请勿手改。",
        "/// 源：schema/lumen-schema.json ｜ 生成器：tools/gen_schema.py",
        "/// 改契约请改 JSON 后重跑生成器（准出判据 E2/E4）。",
        "",
        "///|",
        "pub fn gen_components() -> Array[String] {",
        "  " + arr([c["name"] for c in doc["components"]]),
        "}",
        "",
        "///|",
        "pub fn gen_containers() -> Array[String] {",
        "  " + arr(doc["containers"]),
        "}",
        "",
        "///|",
        "pub fn gen_anims() -> Array[String] {",
        "  " + arr(doc["anims"]),
        "}",
        "",
        "///|",
        "pub fn gen_fields(ty : String) -> Array[FSpec]? {",
        "  let common : Array[FSpec] = [",
    ]
    for f in doc["common"]:
        lines.append("    " + render_field(f, enums) + ",")
    lines.append("  ]")
    lines.append("  match ty {")
    for c in doc["components"]:
        lines.append("    %s => {" % q(c["name"]))
        lines.append("      let out = common.copy()")
        for f in c["fields"]:
            lines.append("      out.push(" + render_field(f, enums) + ")")
        lines.append("      Some(out)")
        lines.append("    }")
    lines.append("    _ => None")
    lines.append("  }")
    lines.append("}")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    doc = load()
    validate(doc)
    text = render(doc)

    # 幂等自检：内容相同则不重写，避免无谓的 mtime 抖动
    old = OUT_MBT.read_text(encoding="utf-8") if OUT_MBT.exists() else None
    changed = old != text
    if changed:
        OUT_MBT.parent.mkdir(parents=True, exist_ok=True)
        OUT_MBT.write_text(text, encoding="utf-8", newline="\n")

    total_fields = sum(len(doc["common"]) + len(c["fields"]) for c in doc["components"])
    manifest = {
        "schemaVersion": doc["version"],
        "components": len(doc["components"]),
        "containers": len(doc["containers"]),
        "fieldsTotal": total_fields,
        "anims": len(doc["anims"]),
        "sourceSha256": hashlib.sha256(SRC.read_bytes()).hexdigest(),
        "generatedSha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "generator": "tools/gen_schema.py",
    }
    OUT_MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps({
        "status": "ok",
        "changed": changed,
        "components": manifest["components"],
        "fieldsTotal": total_fields,
        "out": str(OUT_MBT),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
