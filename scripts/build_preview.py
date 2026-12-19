#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a single-file preview (dist/homer-preview.html) with all data inlined.
Inline keys must match the rel paths app.js requests: 'data/site.json',
'data/books.json', 'data/glossary.json', 'data/books/<epic>-<n>.json'."""
import json, glob, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

inline = {}
for rel in ['data/site.json', 'data/books.json', 'data/glossary.json']:
    inline[rel] = json.load(open(rel, encoding='utf-8'))
for f in sorted(glob.glob('data/books/*.json')):
    inline[f] = json.load(open(f, encoding='utf-8'))

html = open('index.html', encoding='utf-8').read()
css = open('assets/app.css', encoding='utf-8').read()
js = open('assets/app.js', encoding='utf-8').read()

payload = json.dumps(inline, ensure_ascii=False)
html = html.replace('<link rel="stylesheet" href="assets/app.css">',
                    '<style>\n' + css + '\n</style>')
html = html.replace('<script src="assets/app.js"></script>',
                    '<script>window.__HOMER_INLINE__ = ' + payload + ';</script>\n<script>\n' + js + '\n</script>')
os.makedirs('dist', exist_ok=True)
out = 'dist/homer-preview.html'
open(out, 'w', encoding='utf-8').write(html)
print(out, len(html), 'bytes,', len(inline), 'inlined entries')

assert '__HOMER_INLINE__' in html and 'assets/app.js' not in html.split('</head>')[-1], 'inline injection failed'
print('inline injection verified')
