#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generic unit builder: spec-driven merges of OCR paragraphs into translation units.

Usage: python3 scripts/make_units_gen.py iliad 03
Reads .tmp/iliad{NO}.en.txt + .tmp/iliad{NO}.spec.json
Writes .tmp/iliad{NO}.units.en.json
"""
import glob
import json
import re
import sys

EPIC, NO = sys.argv[1], sys.argv[2]
BASE = f'.tmp/{EPIC}{NO}'
SRC = BASE + '.en.txt'
SPEC = BASE + '.spec.json'
OUT = BASE + '.units.en.json'

spec = json.load(open(SPEC, encoding='utf-8'))
REPLACE = [tuple(p) for p in spec.get('replaces', [])]
BRIDGES = spec.get('bridges', {})
UNITS_SPEC = [(u['id'], u.get('segs', []), u.get('complete', ''), u.get('bridge')) for u in spec['units']]


def base_clean(t):
    for a, b in REPLACE:
        t = t.replace(a, b)
    t = re.sub(r'\s+©\s*', ' ', t)
    t = re.sub(r'(^|\s)_+\s*', ' ', t)
    t = re.sub(r'\s+_\s*', ' ', t)
    t = re.sub(r'\s*_\s+', ' ', t)
    t = re.sub(r'(?<=[A-Za-z])_(?=[A-Za-z])', '', t)
    t = re.sub(r'^\s*/\s+', '', t)
    t = t.replace(" / ", " ")
    t = t.replace('"', '”')
    t = re.sub(r'\s+([,;:!?])', r'\1', t)
    t = re.sub(r'\s+\.', '.', t)
    t = re.sub(r'\s{2,}', ' ', t)
    return t.strip()


def load_paras(path):
    d = {}
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.startswith('[['):
            continue
        tag, _, rest = line.partition(']]')
        d[int(tag[2:])] = rest.strip()
    return d


paras = load_paras(SRC)
missing = sorted(set(i for _, segs, _, _ in UNITS_SPEC for i, _, _ in segs) - set(paras))
if missing:
    sys.exit(f'MISSING paragraphs in dump: {missing}')

out = []
for name, segs, comp, bridge in UNITS_SPEC:
    parts = []
    for k, (idx, start, end) in enumerate(segs):
        t = paras[idx]
        if start:
            pos = t.find(start)
            if pos < 0:
                sys.exit(f'{name}: start marker not found in para {idx}: {start!r}')
            t = t[pos:]
        if end:
            pos = t.find(end)
            if pos < 0:
                sys.exit(f'{name}: end marker not found in para {idx}: {end!r}')
            t = t[:pos + len(end)]
        parts.append(t)
        if bridge and k == 0:
            parts.append(BRIDGES[bridge])
    text = base_clean(' '.join(parts)) + comp
    text = base_clean(text)
    out.append({ 'id': name, 'en': text })

json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# artifact scan
BAD = re.compile(r'[©_\\{}]|\[\[|\]\]|  |\s/\s')
bad = [(u['id'], BAD.pattern) for u in out if BAD.search(u['en'])]
print(f'{len(out)} units written -> {OUT}')
for u in out:
    en = u['en']
    print(f"{u['id']} ({len(en.split())}w) … {en[:56]} … {en[-44:]}")
if bad:
    print('ARTIFACTS:', bad)
else:
    print('artifact scan: clean')
