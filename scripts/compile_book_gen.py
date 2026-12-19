#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generic book compiler: assemble content/<epic>/<no>.json from
.tmp/<epic><no>.units.en.json + .tmp/<epic><no>.zh.*.txt blocks + .tmp/<epic><no>.meta.json

Usage: python3 scripts/compile_book_gen.py iliad 03
"""
import glob
import json
import os
import sys

EPIC, NO = sys.argv[1], sys.argv[2]
BASE = f'.tmp/{EPIC}{NO}'
UNITS = BASE + '.units.en.json'
META = BASE + '.meta.json'
OUT = os.path.join('content', EPIC, f'{NO}.json')

units = json.load(open(UNITS, encoding='utf-8'))
meta = json.load(open(META, encoding='utf-8'))


def load_blocks(pattern):
    blocks = []
    for p in sorted(glob.glob(pattern)):
        raw = open(p, encoding='utf-8').read()
        for chunk in raw.split('===PARA==='):
            chunk = chunk.strip()
            if not chunk:
                continue
            if not chunk.startswith('ZH: '):
                sys.exit(f'{p}: block missing ZH: prefix -> {chunk[:40]!r}')
            blocks.append(chunk[4:])
    return blocks


zh = load_blocks(BASE + '.zh.*.txt')

if len(zh) != len(units):
    sys.exit(f'count mismatch: {len(units)} en units vs {len(zh)} zh blocks')
for b in zh:
    bad = [c for c in b if '\u4e00' <= c <= '\u9fff']
    if not bad:
        sys.exit(f'zh block without hanzi: {b[:40]!r}')

paragraphs = [{'n': i + 1, 'en': u['en'], 'zh': z} for i, (u, z) in enumerate(zip(units, zh))]

doc = {
    'epic': EPIC,
    'no': int(NO),
    'title_zh': meta['title_zh'],
    'status': meta.get('status', 'translated'),
    'lines': meta['lines'],
    'summary': meta['summary'],
    'translator_note': meta['translator_note'],
    'source': meta['source'],
    'paragraphs': paragraphs,
}
os.makedirs(os.path.join('content', EPIC), exist_ok=True)
json.dump(doc, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
zc = sum(len(p['zh']) for p in paragraphs)
print(f'{len(paragraphs)} paragraphs -> {OUT}')
print(f'{zc} zh chars, {sum(len(p["en"].split()) for p in paragraphs)} en words')
print('head:', paragraphs[0]['zh'][:40])
print('tail:', paragraphs[-1]['zh'][-40:])
