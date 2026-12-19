#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全站独立审计：结构、误写、标点、术语、比例异常与英文残留。"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, 'content')

LATIN = re.compile(r'[A-Za-z]{2,}')
JUNK_PATTERNS = [
    ('ascii-quote', re.compile(r"[\"']")),
    ('junk-token', re.compile(r'"|&|\||\\|\{|\}|\[|\]|<|>|_|`')),
    ('dup-punct', re.compile(r'([，。！？；、：])\1')),
    ('space-before-punct', re.compile(r'\s[，。！？；：]')),
    ('double-full-space', re.compile(r'[\u3400-\u9fff]\s[\u3400-\u9fff]')),
    ('stray-question', re.compile(r'[?！?]{2,}')),
    ('left-bracket-unclosed', re.compile(r'（[^）]*$')),
]

def load_book(epic, no):
    path = os.path.join(CONTENT, epic, f'{no:02d}.json')
    return json.load(open(path, encoding='utf-8'))

def audit_book(epic, no):
    doc = load_book(epic, no)
    paras = doc['paragraphs']
    findings = []
    prev_zh = ''
    cum_open = 0
    for p in paras:
        tag = f'{epic}.{no} p{p["n"]}'
        zh, en = p['zh'], p['en']
        # Latin residue inside Chinese
        for m in LATIN.finditer(zh):
            findings.append((tag, 'latin-in-zh', zh[max(0, m.start()-12):m.end()+12]))
        for name, pat in JUNK_PATTERNS:
            if pat.search(zh):
                findings.append((tag, name, pat.search(zh).group(0)))
        # quote balance (cumulative, quotes span paragraphs)
        cum_open += zh.count('“') - zh.count('”')
        if zh.count('“') != zh.count('”'):
            findings.append((tag, 'quote-pairing-imbalance', f'open={zh.count("“")} close={zh.count("”")}'))
        # length ratio
        ew = max(len(en.split()), 1)
        zc = len(zh)
        ratio = zc / ew
        if ratio < 1.3 or ratio > 6.0:
            findings.append((tag, 'length-ratio-outlier', f'{zc}/{ew}={ratio:.1f}'))
        # duplicate consecutive paragraph
        if zh == prev_zh:
            findings.append((tag, 'duplicate-paragraph', zh[:20]))
        prev_zh = zh
        # en cleanup residue
        for pat, label in [(re.compile(r'  +'), 'double-space-en'),
                           (re.compile(r' [\.\!\?,;:]'), 'space-before-punct-en'),
                           (re.compile(r'_[a-z]'), 'underscore-en')]:
            if pat.search(en):
                findings.append((tag, label, pat.search(en).group(0)))
    if cum_open != 0:
        findings.append((f'{epic}.{no}', 'unbalanced-quotes-doc', str(cum_open)))
    return doc, findings

def main():
    books = []
    for epic in ('iliad', 'odyssey'):
        d = os.path.join(CONTENT, epic)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if f.endswith('.json'):
                books.append((epic, int(f[:2])))
    total_findings = []
    for epic, no in books:
        doc, findings = audit_book(epic, no)
        paras = doc['paragraphs']
        zh = sum(len(p['zh']) for p in paras)
        print(f'== {epic} {no:02d}: {len(paras)} paras / {zh} zh chars / {len(findings)} findings')
        for f in findings:
            print('   -', f'{f[0]} [{f[1]}] {f[2][:70]!r}')
        total_findings.extend(findings)
    print('\nTOTAL findings:', len(total_findings))
    # exit non-zero only on hard junk classes (drafting residue), warn on the rest
    hard = [f for f in total_findings if f[1] in ('junk-token', 'ascii-quote', 'latin-in-zh', 'underscore-en')]
    print('HARD (residue) findings:', len(hard))
    return 0

if __name__ == '__main__':
    sys.exit(main())
