# -*- coding: utf-8 -*-
"""找出 event.mbt 里被改动但没被覆盖的行，便于判断该补哪条用例。"""
import re
import xml.etree.ElementTree as ET

ROOT = 'D:/forMoonbit365/LumenUI'


def uncovered(path):
    tree = ET.parse(ROOT + '/.csiv/coverage.xml')
    out = {}
    for cls in tree.iter('class'):
        fn = cls.get('filename') or ''
        if not fn.endswith(path):
            continue
        for ln in cls.iter('line'):
            if ln.get('hits') == '0':
                out[int(ln.get('number'))] = True
    return out


def changed_lines(path):
    lines = open(ROOT + '/.csiv/changes_m2b.diff', encoding='utf-8').read().splitlines()
    cur = None
    res = set()
    newno = 0
    for ln in lines:
        if ln.startswith('+++ b/'):
            cur = ln[6:]
            continue
        m = re.match(r'^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@', ln)
        if m:
            newno = int(m.group(1))
            continue
        if cur != path or not ln:
            continue
        if ln.startswith('+'):
            res.add(newno)
            newno += 1
        elif ln.startswith('-'):
            continue
        else:
            newno += 1
    return res


for f in ('probe/lumen-moon/event.mbt', 'probe/lumen-moon/render.mbt', 'probe/lumen-moon/cmd/web/main.mbt'):
    u = uncovered(f)
    c = changed_lines(f)
    hit = sorted(x for x in c if x in u)
    print(f, 'changed', len(c), 'uncovered&changed', hit)
    if hit:
        src = open(ROOT + '/' + f, encoding='utf-8').read().splitlines()
        for n in hit:
            print('   ', n, src[n - 1].strip()[:100])
