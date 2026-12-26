import subprocess

p = '设计概要.md'
old = subprocess.run(['git', 'show', 'HEAD:' + p], capture_output=True).stdout.decode('utf-8')
row = next(l for l in old.split('\n') if l.startswith('| **M2-F**'))
print('row from HEAD:', row[:60])

lines = open(p, encoding='utf-8').read().split('\n')
ig = next(i for i, l in enumerate(lines) if l.startswith('| **M2-G**'))
if any(l.startswith('| **M2-F**') for l in lines):
    print('M2-F already present')
else:
    lines.insert(ig, row)
    open(p, 'w', encoding='utf-8').write('\n'.join(lines))
    print('re-inserted M2-F before M2-G at line', ig + 1)

lines = open(p, encoding='utf-8').read().split('\n')
for i, l in enumerate(lines):
    if l.startswith('| **M2-'):
        print(i + 1, l[:26])
