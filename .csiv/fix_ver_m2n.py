# -*- coding: utf-8 -*-
import io

pairs = [
    (r"D:\forMoonbit365\LumenUI\probe\lumen-moon\cmd\api\m2k_wbtest.mbt",
     'assert_true(lumen_version() == "1.15.0")', 'assert_true(lumen_version() == "1.16.0")'),
    (r"D:\forMoonbit365\LumenUI\probe\lumen-moon\cmd\api\m2l_wbtest.mbt",
     'assert_true(lumen_version() == "1.15.0")', 'assert_true(lumen_version() == "1.16.0")'),
    (r"D:\forMoonbit365\LumenUI\tools\check_api.mjs",
     "// 21f 版本一致：render 回包的 version 必须等于契约 apiVersion（1.15.0），",
     "// 21f 版本一致：render 回包的 version 必须等于契约 apiVersion（1.16.0），"),
    (r"D:\forMoonbit365\LumenUI\tools\check_api.mjs",
     "(vR.version === '1.15.0' && vR.state === 'checked=cb;disabled=b' && vOrder)",
     "(vR.version === '1.16.0' && vR.state === 'checked=cb;disabled=b' && vOrder)"),
]
for path, a, b in pairs:
    s = io.open(path, encoding="utf-8").read()
    assert a in s, (path, a[:40])
    io.open(path, "w", encoding="utf-8", newline="\n").write(s.replace(a, b, 1))
    print("ok:", path.split("\\")[-1])

# check_tests 基线
T = r"D:\forMoonbit365\LumenUI\tools\check_tests.py"
s = io.open(T, encoding="utf-8").read()
s = s.replace("DEFAULT_MIN_TESTS = 152", "DEFAULT_MIN_TESTS = 161")
s = s.replace('"walkzzz/lumen-moon/cmd/api": 61', '"walkzzz/lumen-moon/cmd/api": 64')
io.open(T, "w", encoding="utf-8", newline="\n").write(s)
print("check_tests 基线 161 / 64")
