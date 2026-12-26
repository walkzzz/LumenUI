# -*- coding: utf-8 -*-
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_tests.py"
s = io.open(P, encoding="utf-8").read()
s = s.replace('"walkzzz/lumen-moon/cmd/api": 53,', '"walkzzz/lumen-moon/cmd/api": 57,')
s = s.replace("DEFAULT_MIN_TESTS = 126", "DEFAULT_MIN_TESTS = 140")
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("基线 -> 140 / api 57")
