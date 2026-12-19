#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract English body text of one Odyssey book from the archive.org Murray Loeb djvu.txt.

The Odyssey scan is a facing-page edition: each leaf has English on one side and
Greek on the other, so plain line classification (as in extract.py, written for the
Iliad scan) lets Greek OCR debris through. This extractor is stricter:

  * drop any line containing Greek script;
  * drop lines whose ASCII-letter density is too low (OCR noise, running heads,
    page numbers, marginalia);
  * drop lines that fail a weak English test (needs at least one stopword hit);
  * split paragraphs on the blank-line gaps that the OCR preserved.

Usage: extract_odyssey.py <volume_file> <BOOK_ROMAN> <out_json>
Produces sources/odyssey/<NN>.json in the same shape as extract.py so build.py
can use it as the OCR witness.
"""
import json
import os
import re
import sys

RAW = sys.argv[1]
ROMAN = sys.argv[2]
OUT = sys.argv[3]

NUM = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7, 'VIII': 8,
       'IX': 9, 'X': 10, 'XI': 11, 'XII': 12, 'XIII': 13, 'XIV': 14, 'XV': 15,
       'XVI': 16, 'XVII': 17, 'XVIII': 18, 'XIX': 19, 'XX': 20, 'XXI': 21,
       'XXII': 22, 'XXIII': 23, 'XXIV': 24}
book_no = NUM[ROMAN]

GREEK = re.compile(r'[\u0370-\u03FF\u1F00-\u1FFF]')
DICT = set()
for _p in ('/usr/share/dict/american-english', '/usr/share/dict/words'):
    try:
        with open(_p, encoding='utf-8', errors='replace') as _f:
            DICT.update(w.strip().lower() for w in _f)
        break
    except OSError:
        continue
FOOTNOTE_CUE = re.compile(
    r'\bcf\.|\bSee\b.*\b(note|on)\b|\bschol\.|Eustathius|Aristarchus|'
    r'\betymology\b|\bprobably\b.*\bfrom\b|\bCf\.|\bmarginalia\b|'
    r'\bcommentators?\b|\bthe word\b.*\bmeans\b', re.I)
STOP = set('the and of to in he his that with for was is it as on at by from not be had '
           'have we you all she her they are but so then into over upon him them this which '
           'what when there their thou thee thy my me'.split())


def infer_numeral(raw):
    """Map OCR-mangled Roman numerals onto the nearest sensible book number."""
    t = raw.upper().replace('1', 'I').replace('L', 'I').replace('C', 'I')
    if t in NUM:
        return NUM[t]
    cleaned = ''.join(ch for ch in t if ch in 'IVX')
    if cleaned in NUM:
        return NUM[cleaned]
    counts = {'I': 0, 'V': 0, 'X': 0}
    for ch in cleaned:
        counts[ch] += 1
    if counts['X']:
        return min(24, 10 * counts['X'] + counts['I'] + 5 * counts['V'])
    if counts['V'] and counts['I']:
        return min(24, 5 + counts['I'])
    if counts['I']:
        return min(24, counts['I'])
    return None


def ascii_density(s):
    letters = sum(1 for ch in s if ch.isascii() and (ch.isalpha() or ch in ' ,.;:!?\'"-'))
    return letters / max(1, len(s))


def is_english_line(s):
    t = s.strip()
    if not t:
        return False
    if GREEK.search(t):
        return False
    if ascii_density(t) < 0.90:
        return False
    toks = re.findall(r"[A-Za-z']+", t.lower())
    if len(toks) < 3:
        return False
    hits = sum(1 for w in toks if w in STOP)
    if hits < 1:
        return False
    if DICT:
        # Transliterated Greek survives the ASCII test; it fails the dictionary test.
        known = sum(1 for w in toks if w in DICT or w.replace("'", '') in DICT)
        if known / len(toks) < 0.60:
            return False
    return True


def main():
    lines = open(RAW, encoding='utf-8', errors='replace').read().split('\n')
    # Headings are numbered by document order: the OCR wrecks some numerals
    # ("BOOK IiIl" for BOOK III), so trusting the letters is less reliable than position.
    cand = []
    for i, l in enumerate(lines):
        t = l.strip()
        if not re.match(r'^BOOK\s+[IVXLCiIl1]+\s*$', t):
            continue
        cand.append(i)
    bounds = [(ln, k + 1) for k, ln in enumerate(cand)]
    bounds.append((len(lines), None))
    seg = None
    for j in range(len(bounds) - 1):
        if bounds[j][1] == book_no:
            seg = (bounds[j][0], bounds[j + 1][0])
            break
    if seg is None:
        sys.exit(f'book {ROMAN} not found (headings={len(cand)})')

    kept = []
    for i in range(seg[0] + 1, seg[1]):
        t = lines[i].rstrip()
        s = t.strip()
        if not s:
            kept.append(None)          # paragraph gap marker
            continue
        if re.fullmatch(r'\d{1,3}', s):     # page number
            continue
        if s.upper() in ('HOMER', 'THE ODYSSEY', 'ODYSSEY'):
            continue
        if re.match(r'^(THE\s+)?ODYSSEY\s+[IVX]+', s, re.I):
            continue
        if not is_english_line(s):
            continue
        kept.append(s)

    paras, buf = [], []
    for item in kept:
        if item is None:
            if buf:
                paras.append(join(buf))
                buf = []
        else:
            buf.append(item)
    if buf:
        paras.append(join(buf))

    paras = [p for p in paras if len(p.split()) >= 6]
    # Footnote paragraphs: the Loeb apparatus begins every note with a superscript
    # number flattened by OCR into a leading digit ("1 Or, possibly, ..."). Drop them.
    FN_START = re.compile(r'^\s*\d{1,2}\s*[A-Z\[“"(]')
    paras = [p for p in paras if not FN_START.match(p)]
    # Trailing commentary: a last paragraph with no sentence-final punctuation and
    # fewer than 40 words is a footnote tail, not narrative.
    while paras and len(paras[-1].split()) < 40 and not re.search(r'[.!?”"]\s*$', paras[-1]):
        paras.pop()
    # Back-matter: the Loeb volume ends with a publisher's catalogue. Once a paragraph
    # starts shouting in capitals (book lists) or names another Loeb author, stop.
    BACK_MATTER = re.compile(
        r'^[A-Z][A-Z\s.:,\'’-]{18,}$|\bTHE LOEB CLASSICAL LIBRARY\b|'
        r'\bST\. AUGUSTINE\b|\bCICERO\b|\bPLINY\b', re.M)
    cut = len(paras)
    for i, p in enumerate(paras):
        if BACK_MATTER.search(p) and len(p.split()) < 60:
            cut = i
            break
    paras = paras[:cut]
    # Publisher's catalogue lines are short ALL-CAPS labels; drop any such tail.
    while paras and (len(paras[-1].split()) < 20 or re.match(r'^[A-Z][A-Z .,:’\'-]{15,}$', paras[-1])):
        paras.pop()
    doc = {
        'epic': 'odyssey',
        'book': book_no,
        'source': {
            'work_roman': ROMAN,
            'file': os.path.basename(RAW),
            'translator': 'A. T. Murray',
            'edition': 'Loeb Classical Library, Odyssey vol. (1919), archive.org scan',
            'note': ('OCR witness; facing Greek pages filtered out by script and '
                     'ASCII-density tests. OCR errors repaired during authored transcription.'),
        },
        'headers': [],
        'header_gaps': [],
        'paragraph_count': len(paras),
        'word_count': sum(len(p.split()) for p in paras),
        'first': paras[0][:140] if paras else '',
        'last': paras[-1][:200] if paras else '',
        'suspect_paragraphs': [],
        'blocks': [{'header': None, 'paras': paras}],
        'paragraphs': paras,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(doc, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{OUT}: book {ROMAN} paragraphs={len(paras)} words={doc["word_count"]}')
    print('  first:', doc['first'])
    print('  last :', doc['last'])


def join(ls):
    out = ''
    for t in ls:
        if out:
            if out.endswith('-') and t[:1].islower():
                out = out[:-1] + t
                continue
            out += ' ' + t
        else:
            out = t
    return re.sub(r'\s+', ' ', out).strip()


if __name__ == '__main__':
    main()
