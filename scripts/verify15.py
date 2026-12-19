#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import re, sys, unicodedata
from pathlib import Path

BASE = Path('.tmp')
FILES = [f'iliad15.zh.F{i:02d}.txt' for i in range(1, 12)] + ['iliad15.zh.F12.txt']
EXPECTED = {'F%02d' % i: 5 for i in range(1, 12)}
EXPECTED['F12'] = 2
PUNCT = ('。', '！', '”', '’', '）', '…', '—', '，', '；', '?')
LATIN = re.compile(r'[A-Za-z]')
BAD = re.compile(r'[^\u0000-\u007F\u4e00-\u9fa5\u3000-\u303F\uFF00-\uFFEF\u2018\u2019\u201C\u201D\u2014\u2026\u00A0-\u00FF]')

ok = True
total_blocks = 0
for i in range(1, 13):
    p = BASE / f'iliad15.zh.F{i:02d}.txt'
    txt = p.read_text(encoding='utf-8')
    blocks = [b.strip() for b in txt.split('===PARA===') if b.strip()]
    key = f'F{i:02d}'
    n = 0
    for bi, b in enumerate(blocks, 1):
        total_blocks += 1
        body = b[4:] if b.startswith('ZH: ') else b
        if not b.startswith('ZH: '):
            print(f'{key} B{bi}: missing ZH: prefix'); ok = False
        if '\n' in body:
            print(f'{key} B{bi}: multiline block'); ok = False
        if body.count('?') or '?' in body:
            print(f'{key} B{bi}: ASCII question mark'); ok = False
        if '\ufffd' in body:
            print(f'{key} B{bi}: U+FFFD'); ok = False
        q1, q2 = body.count('“'), body.count('”')
        if q1 != q2:
            print(f'{key} B{bi}: quote imbalance {q1}/{q2}'); ok = False
        lat = [c for c in body if LATIN.match(c)]
        if lat:
            print(f'{key} B{bi}: latin leakage {lat[:5]}'); ok = False
        if not body or body[-1] not in PUNCT and body[-1] not in ('，'):
            print(f'{key} B{bi}: bad tail {body[-1]!r}'); ok = False
        n += 1
    if n != EXPECTED[key]:
        print(f'{key}: expected {EXPECTED[key]} blocks, got {n}'); ok = False

# global balance
all_txt = ''.join((BASE / f'iliad15.zh.F{i:02d}.txt').read_text(encoding='utf-8') for i in range(1, 13))
q1, q2 = all_txt.count('“'), all_txt.count('”')
print(f'total blocks {total_blocks} quotes {q1}/{q2}')
if q1 != q2:
    print('GLOBAL quote imbalance'); ok = False
print('VERIFY15', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
