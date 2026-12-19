#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Split one Perseus Odyssey book into ~200-word translation units.

Usage: build_odyssey_units.py <book_no>

Reads  .tmp/odyssey<NN>.perseus.json
Writes .tmp/odyssey<NN>.units.en.json  (list of {id, en})

Rules (same as the Iliad pipeline):
  * aggregate whole sentences until a unit reaches >= 190 words;
  * fold a trailing fragment under 60 words into the previous unit.
"""
import json
import re
import sys

no = int(sys.argv[1])
src = f'.tmp/odyssey{no:02d}.perseus.json'
out = f'.tmp/odyssey{no:02d}.units.en.json'

# OCR repairs seen across the Perseus transcription; harmless when absent.
FIX = [
    ('tbe', 'the'), ('tne', 'the'), ('hinu', 'him'), ('Aehaeans', 'Achaeans'),
    ('Achilleus', 'Achilles'), ('Phaeacians.', 'Phaeacians.'),
    ('Calyps', 'Calypso'), ('Polyphemus', 'Polyphemus'),
]

d = json.load(open(src, encoding='utf-8'))
paras = d['paragraphs']
for a, b in FIX:
    paras = [p.replace(a, b) for p in paras]

SENT = re.compile(r'(?<=[.!?”"])\s+(?=[“"A-Z])')
units = []
for p in paras:
    cur = []
    for s in SENT.split(p):
        cur.append(s)
        if len(' '.join(cur).split()) >= 190:
            units.append(' '.join(cur))
            cur = []
    if cur:
        tail = ' '.join(cur)
        if len(tail.split()) < 60 and units:
            units[-1] += ' ' + tail
        else:
            units.append(tail)

units = [re.sub(r'\s+', ' ', u).strip() for u in units]
res = [{'id': f'U{i:02d}', 'en': u} for i, u in enumerate(units, 1)]
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'{out}: paras={len(paras)} units={len(res)} words={sum(len(u["en"].split()) for u in res)}')
for u in res:
    print(u['id'], len(u['en'].split()), u['en'][:56])
