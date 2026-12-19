#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Book 13 zh file verifier.
Checks every .tmp/iliad13.zh.F*.txt:
 - exact block counts (F1..F9=5, F10=4)
 - each block starts with 'ZH: ', is single-line, ends with closing punctuation
 - no ASCII '?' , no ASCII letters/digits in body, balanced “ ” quotes, no U+FFFD
 - hanzi coverage sane vs matching en unit word count
"""
import glob
import json
import re
import sys

EXPECTED = {'F1': 5, 'F2': 5, 'F3': 5, 'F4': 5, 'F5': 5,
            'F6': 5, 'F7': 5, 'F8': 5, 'F9': 5, 'FA': 4}
RANGES = {'F1': (0, 5), 'F2': (5, 10), 'F3': (10, 15), 'F4': (15, 20),
          'F5': (20, 25), 'F6': (25, 30), 'F7': (30, 35), 'F8': (35, 40),
          'F9': (40, 45), 'FA': (45, 49)}

units = [x['en'] for x in json.load(open('.tmp/iliad13.units.en.json'))]

ok = True
total_blocks = 0
for p in sorted(glob.glob('.tmp/iliad13.zh.F*.txt')):
    tag = p.split('.')[-2]
    raw = open(p, encoding='utf-8').read()
    chunks = [c.strip() for c in raw.split('===PARA===') if c.strip()]
    bodies = []
    remarks = []
    for c in chunks:
        if not c.startswith('ZH: '):
            remarks.append('missing ZH: prefix')
            continue
        bodies.append(c[4:])
    if len(bodies) != EXPECTED[tag]:
        remarks.append(f'blocks={len(bodies)}/{EXPECTED[tag]}')
    qbal_file = sum(b.count('“') - b.count('”') for b in bodies)
    if qbal_file:
        remarks.append(f'file qbal={qbal_file}')
    for i, b in enumerate(bodies):
        if '\n' in b:
            remarks.append(f'block{i} multiline')
        if b.count('?') or b.count('\ufffd'):
            remarks.append(f'block{i} ascii?/fffd')
        if re.search(r'[A-Za-z0-9]', b):
            remarks.append(f'block{i} latin/digit')
        if not b.endswith(('。', '！', '”', '’', '）')):
            remarks.append(f'block{i} bad-end {b[-6:]!r}')
        pass  # per-block quote balance not enforced (speeches span blocks)
    # hanzi ratio check vs EN words
    lo, hi = RANGES[tag]
    for i, b in enumerate(bodies):
        enw = len(units[lo + i].split())
        hz = sum(1 for ch in b if '\u4e00' <= ch <= '\u9fff')
        ratio = hz / enw if enw else 0
        if not (0.55 <= ratio <= 2.2):
            remarks.append(f'block{i} ratio={ratio:.2f}')
    if remarks:
        ok = False
        print(f'FAIL {p}: {"; ".join(remarks)}')
    else:
        total_blocks += len(bodies)
        print(f'OK   {p}: {len(bodies)} blocks')

missing = [t for t in EXPECTED if not glob.glob(f'.tmp/iliad13.zh.{t}.txt')]
if missing:
    print('NOT-YET:', ','.join(missing))
print(f'--- blocks={total_blocks}/49 {"PASS" if ok and total_blocks == 49 else "FAIL"}')
sys.exit(0 if ok and total_blocks == 49 else 1)
