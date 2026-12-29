#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 13 道门禁：mtest 测试框架接入自检（M2-BK，M1–M8）。

验证的是「Lumen 真的接进了 mtest」而不是「mtest 自己好用」：
  M1 编译与薄壳：moon check --target native 零警告；cmd/mtest --version == mtest 0.1.90
  M2 发现与清单：mtest list 正好 34 条，render 12 条，关键用例/夹具参数化条目都在
  M3 全量运行：mtest -q --junit-xml=… → rc=0，34 run, 0 failed，gate: ALLOW，无 warning/scope/plugin-error
  M4 JUnit XML：tests=34 failures=0 errors=0 skipped=0；7 个 suite 与关键 testcase 都在
  M5 夹具报告：fixtures: 1 defined, 1 used, 0 unused；unused: none（lumen_version 值夹具被 lazy 用例消费）
  M6 标记报告：12 个声明标签的计数逐项相等（strict_markers 生效下 markers 子命令只读不执行）
  M7 过滤与标签选择：list -k pointer = 4 条；-q -m press = 5 run, 0 failed, gate: ALLOW
  M8 配置严格加载：list --trace-config config_keys=11，strict_config/strict_markers/markers/policy 逐项在
"""
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROBE = ROOT / "probe" / "lumen-moon"
JUNIT = ROOT / ".csiv" / "_mtest_junit.xml"

BASE_ENV = dict(os.environ)
BASE_ENV["PYTHONIOENCODING"] = "utf-8"
BASE_ENV["PYTHONDONTWRITEBYTECODE"] = "1"
BASE_ENV["PYTHONUNBUFFERED"] = "1"


def run_cmd(args, cwd=PROBE, timeout=240):
    p = subprocess.run(args, cwd=str(cwd), env=BASE_ENV, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    out = (p.stdout or "") + (p.stderr or "")
    return p.returncode, out, (p.stdout or ""), (p.stderr or "")


def mtest(args, timeout=240):
    return run_cmd(["moon", "run", "cmd/mtest", "--target", "native", "--"] + args, timeout=timeout)


def nonblank(text):
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def main():
    checks = []
    notes = []

    # M1 编译与薄壳
    rc_c, out_c, _, _ = run_cmd(["moon", "check", "--target", "native"])
    rc_v, out_v, _, _ = mtest(["--version"], timeout=120)
    m1 = (rc_c == 0 and "Warning" not in out_c and rc_v == 0
          and "mtest 0.1.90" in out_v and "Warning" not in out_v)
    checks.append(("M1 原生编译零警告 + cmd/mtest --version == mtest 0.1.90", m1))
    if not m1:
        notes.append("M1 rc_check=%s rc_ver=%s warn=%s ver_tail=%s"
                     % (rc_c, rc_v, ("Warning" in out_c) or ("Warning" in out_v),
                        out_v.strip()[-120:]))

    # M2 发现与清单
    rc_l, out_l, stdout_l, _ = mtest(["list"], timeout=240)
    names_l = nonblank(stdout_l)
    n_render = sum(1 for n in names_l if n.startswith("render/"))
    want_names = {
        "contract/version", "contract/corpus_12", "contract/check_render_agree",
        "contract/semantics_shape", "contract/version_from_fixture[lumen_version]",
        "render/01_login", "render/12_loading",
        "state/parse_roundtrip[state=disabled=off]", "state/hover_press_first_wins",
        "pointer/hover_projection", "pointer/press_projection",
        "pointer/hover_press_parallel", "pointer/pure_view_bits",
        "interaction/dispatch_checkbox_toggle", "interaction/key_enter_activate",
        "interaction/input_value", "interaction/semantics_focus_only",
        "api/json_exports_contract", "api/key_press_state_order", "api/dispatch_press_projection",
    }
    missing = sorted(want_names - set(names_l))
    m2 = (rc_l == 0 and len(names_l) == 34 and n_render == 12 and not missing
          and "Warning" not in out_l)
    checks.append(("M2 发现与清单：list 34 条（render 12 条、关键用例/夹具参数化条目齐）", m2))
    if not m2:
        notes.append("M2 rc=%s n=%d render=%d missing=%s" % (rc_l, len(names_l), n_render, missing[:5]))

    # M3 全量运行（+ JUnit XML）
    if JUNIT.exists():
        JUNIT.unlink()
    rc_r, out_r, stdout_r, _ = mtest(["-q", "--junit-xml=" + str(JUNIT).replace("\\", "/")], timeout=300)
    run_ok = (rc_r == 0 and "34 run, 0 failed" in out_r and "gate: ALLOW" in out_r)
    no_noise = all(x not in out_r for x in ("[warning]", "scope-error", "plugin-error", "Warning"))
    m3 = run_ok and no_noise
    checks.append(("M3 全量运行：-q → rc=0、34 run, 0 failed、gate: ALLOW、无 warning/scope/plugin 噪声", m3))
    if not m3:
        notes.append("M3 rc=%s tail=%s noise=%s" % (rc_r, out_r.strip()[-160:], not no_noise))

    # M4 JUnit XML 结构
    m4 = False
    xml_note = "missing"
    if JUNIT.exists():
        try:
            root = ET.parse(str(JUNIT)).getroot()
            tests = int(root.attrib.get("tests", "-1"))
            failures = int(root.attrib.get("failures", "-1"))
            errors = int(root.attrib.get("errors", "-1"))
            skipped = int(root.attrib.get("skipped", "-1"))
            cases = root.findall(".//testcase")
            suites = {s.attrib.get("name", "") for s in root.findall("testsuite")}
            case_names = {c.attrib.get("name", "") for c in cases}
            need_suites = {"lumen.contract", "lumen.render", "lumen.state", "lumen.pointer", "lumen.interaction", "lumen.api", "default"}
            need_cases = {"render/01_login", "render/12_loading", "contract/version_from_fixture[lumen_version]",
                          "pointer/press_projection", "api/key_press_state_order"}
            m4 = (tests == 34 and failures == 0 and errors == 0 and skipped == 0
                  and len(cases) == 34 and need_suites <= suites and need_cases <= case_names)
            xml_note = "tests=%d failures=%d errors=%d skipped=%d cases=%d suites=%d" % (
                tests, failures, errors, skipped, len(cases), len(suites))
        except Exception as e:
            xml_note = "parse error: %r" % (e,)
        finally:
            try:
                JUNIT.unlink()
            except OSError:
                pass
    checks.append(("M4 JUnit XML：tests=34 failures=0 errors=0 skipped=0；7 个 suite 与关键 testcase 齐", m4))
    if not m4:
        notes.append("M4 " + xml_note)

    # M5 夹具报告
    rc_f, out_f, _, _ = mtest(["fixtures"], timeout=180)
    m5 = (rc_f == 0 and "fixtures: 1 defined, 1 used, 0 unused" in out_f
          and "unused: none" in out_f)
    checks.append(("M5 夹具报告：fixtures: 1 defined, 1 used, 0 unused；unused: none（lumen_version 被 lazy 用例消费）", m5))
    if not m5:
        notes.append("M5 rc=%s tail=%s" % (rc_f, out_f.strip()[-160:]))

    # M6 标记报告（strict_markers=true 下声明的 12 个标签逐项计数）
    rc_m, out_m, _, _ = mtest(["markers"], timeout=180)
    want_markers = {
        "api": 4, "contract": 17, "dispatch": 1, "hover": 3, "input": 1, "interaction": 4,
        "keyboard": 1, "pointer": 7, "press": 5, "render": 13, "semantics": 2, "state": 1,
    }
    got_markers = {}
    for m in re.finditer(r"^([a-z_]+):\s+(\d+)\s+case\(s\)$", out_m, re.M):
        got_markers[m.group(1)] = int(m.group(2))
    m6 = (rc_m == 0 and got_markers == want_markers)
    checks.append(("M6 标记报告：12 个声明标签的计数逐项相等（strict_markers 生效）", m6))
    if not m6:
        notes.append("M6 rc=%s got=%s" % (rc_m, sorted(got_markers.items())))

    # M7 过滤与标签选择
    rc_k, out_k, stdout_k, _ = mtest(["list", "-k", "pointer"], timeout=180)
    names_k = nonblank(stdout_k)
    want_k = {"pointer/hover_projection", "pointer/press_projection",
              "pointer/hover_press_parallel", "pointer/pure_view_bits"}
    rc_t, out_t, _, _ = mtest(["-q", "-m", "press"], timeout=300)
    m7 = (rc_k == 0 and len(names_k) == 4 and set(names_k) == want_k
          and rc_t == 0 and "5 run, 0 failed" in out_t and "gate: ALLOW" in out_t)
    checks.append(("M7 过滤与标签选择：list -k pointer = 4 条；-q -m press → 5 run, 0 failed, gate: ALLOW", m7))
    if not m7:
        notes.append("M7 list_rc=%s k=%s run_rc=%s tail=%s"
                     % (rc_k, names_k, rc_t, out_t.strip()[-120:]))

    # M8 配置严格加载（mtest.toml 的行式 TOML 子集：markers 必须单行；config_keys=11）
    rc_cfg, out_cfg, _, _ = mtest(["list", "--trace-config"], timeout=180)
    need_cfg = [
        "config_keys=11",
        "run.strict_config=true",
        "run.strict_markers=true",
        "run.markers=contract,render,api,semantics,state,pointer,hover,press,interaction,dispatch,keyboard,input",
        "policy.stage=block",
        "policy.min_pass_rate=1.0",
        "policy.max_failures=0",
        "policy.max_flaky=0",
    ]
    missing_cfg = [x for x in need_cfg if x not in out_cfg]
    m8 = (rc_cfg == 0 and not missing_cfg)
    checks.append(("M8 配置严格加载：trace-config config_keys=11；strict_config/strict_markers/markers/policy 逐项在", m8))
    if not m8:
        notes.append("M8 rc=%s missing=%s head=%s" % (rc_cfg, missing_cfg[:4], out_cfg.strip()[:160]))

    bad = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print("[%s] %s" % ("PASS" if ok else "FAIL", name))
    for n in notes:
        print("      " + n)
    print("TOTAL %d 项，红 %d，skip 0" % (len(checks), len(bad)))
    return 0 if not bad else 3


if __name__ == "__main__":
    sys.exit(main())
