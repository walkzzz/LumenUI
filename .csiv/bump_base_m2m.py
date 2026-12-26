# -*- coding: utf-8 -*-
"""M2-M：测试基线 140→148、api 57→61。"""
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_tests.py"
s = io.open(P, encoding="utf-8").read()
s = s.replace('"walkzzz/lumen-moon/cmd/api": 57,', '"walkzzz/lumen-moon/cmd/api": 61,', 1)
s = s.replace("DEFAULT_MIN_TESTS = 140", "DEFAULT_MIN_TESTS = 148", 1)
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
