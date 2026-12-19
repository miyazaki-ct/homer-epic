#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch one Iliad book from the Perseus TEI edition of Murray's Loeb translation.

Why: the DLI scan (.tmp/dli55762.txt) loses word-heads and whole sentences at page
seams. Perseus hosts the same Murray text as structured TEI, so it can serve as the
collation copy. We still keep sources/<epic>/<NN>.json (OCR witness) so build.py can
run its coverage comparison.

Usage: python3 scripts/fetch_perseus_book.py <book_no> [out_json]

Writes sources/iliad/<NN>.json (same shape as extract.py: paragraphs / headers /
header_gaps / blocks) so downstream make_units/compile pipelines accept it unchanged.
Paragraphs here are Perseus "cards" (300-580 words), NOT authorial paragraphs; split
them further into ~200-word translation units.
"""
import html
import json
import os
import re
import subprocess
import sys
import urllib.request

CACHE = os.path.join('.tmp', 'perseus_iliad.xml')
URL = ('https://raw.githubusercontent.com/PerseusDL/canonical-greekLit/master/'
       'data/tlg0012/tlg001/tlg0012.tlg001.perseus-eng3.xml')


def load_xml():
    if os.path.isfile(CACHE) and os.path.getsize(CACHE) > 500000:
        return open(CACHE, encoding='utf-8', errors='replace').read()
    os.makedirs('.tmp', exist_ok=True)
    try:
        raw = urllib.request.urlopen(URL, timeout=60).read().decode('utf-8', errors='replace')
    except Exception:
        subprocess.run(['curl', '-sSL', '-o', CACHE, URL], check=True)
        raw = open(CACHE, encoding='utf-8', errors='replace').read()
    open(CACHE, 'w', encoding='utf-8').write(raw)
    return raw


def main():
    no = int(sys.argv[1])
    out = sys.argv[2] if len(sys.argv) > 2 else f'sources/iliad/{no:02d}.json'
    x = load_xml()
    starts = [m.start() for m in re.finditer(r'<div type="textpart" subtype="book" n="(\d+)"', x)]
    if no < 1 or no > len(starts):
        sys.exit(f'book {no} not found (have {len(starts)})')
    beg = starts[no - 1]
    end = starts[no] if no < len(starts) else len(x)
    bk = x[beg:end]
    bk = re.sub(r'<note[^>]*>.*?</note>', ' ', bk, flags=re.S)

    paras, markers = [], []
    for m in re.finditer(r'<p[^>]*>(.*?)</p>', bk, re.S):
        body = m.group(1)
        lines = [int(n) for n in re.findall(r'<milestone n="(\d+)" unit="line"/>', body)]
        body = re.sub(r'<milestone[^>]*/>', ' ', body)
        body = re.sub(r'<[^>]+>', '', body)
        t = html.unescape(body)
        t = re.sub(r'\s+', ' ', t).strip()
        if t:
            paras.append(t)
            markers.append((lines[0], lines[-1]) if lines else None)

    lines_all = [n for pr in markers if pr for n in range(pr[0], pr[1] + 1)]
    maxline = max(lines_all) if lines_all else 0
    headers = [list(pr) for pr in markers if pr]
    union = set(lines_all)
    gaps = []
    if union:
        miss = [n for n in range(1, maxline + 1) if n not in union]
        if miss:
            s = prev = miss[0]
            for n in miss[1:]:
                if n != prev + 1:
                    gaps.append([s, prev])
                    s = n
                prev = n
            gaps.append([s, prev])

    doc = {
        'epic': 'iliad',
        'book': no,
        'source': {
            'work_roman': None,
            'file': 'perseus-eng3 (TEI)',
            'translator': 'A. T. Murray',
            'edition': 'Loeb Classical Library, Iliad vol. (1919-1924), Perseus Digital Library TEI transcription',
            'note': 'collation copy of the same Murray translation; used where the DLI OCR scan loses words at page seams',
        },
        'headers': headers,
        'header_gaps': gaps,
        'paragraph_count': len(paras),
        'word_count': sum(len(p.split()) for p in paras),
        'first': paras[0][:140] if paras else '',
        'last': paras[-1][:200] if paras else '',
        'suspect_paragraphs': [],
        'blocks': [{'header': None, 'paras': paras}],
        'paragraphs': paras,
    }
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(doc, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{out}: book {no} paragraphs={len(paras)} words={doc["word_count"]} maxline={maxline} gaps={gaps[:4]}')
    print('  first:', doc['first'])
    print('  last :', doc['last'])


if __name__ == '__main__':
    main()
