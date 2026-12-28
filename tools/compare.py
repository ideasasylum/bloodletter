"""Compare two builds of the site byte for byte: compare.py WANT GOT"""
import difflib
import os
import sys


def files(root):
    return {os.path.relpath(os.path.join(d, f), root) for d, _, names in os.walk(root) for f in names}


def read(root, name):
    with open(os.path.join(root, name), 'rb') as f:
        return f.read()


want, got = sys.argv[1:3]
a, b = files(want), files(got)
for name in sorted(a - b):
    print('missing', name)
for name in sorted(b - a):
    print('extra', name)
different = [n for n in sorted(a & b) if read(want, n) != read(got, n)]
for name in different:
    print('differs', name)
    if name.endswith(('.html', '.xml', '.txt')):
        lines = [read(root, name).decode().split('\n') for root in (want, got)]
        for line in list(difflib.unified_diff(*lines, lineterm='', n=1))[2:14]:
            print('   ', line[:200])
print(f'{len(a & b) - len(different)} files match, {len(different)} differ')
sys.exit(a != b or bool(different))
