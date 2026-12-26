# -*- coding: utf-8 -*-
import io
s = io.open("probe/lumen-moon/m2s_wbtest.mbt", encoding="utf-8").read()
i = s.find('test "A79')
print(s[max(0, i - 300):] if i > 0 else s[-1800:])
