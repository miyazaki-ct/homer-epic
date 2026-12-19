#!/usr/bin/env python3
"""Extract clean English body text of one book from archive.org Murray Loeb djvu.txt OCR.

Usage: extract.py <volume_file> <EPIC> <BOOK_ROMAN> <out_json>
Produces sources/<epic>/<NN>.json with page blocks, headers and preliminary paragraphs.
Removes: Greek pages, page headers, running heads, page numbers, footnote zones, Greek debris.
Paragraph breaks are PRELIMINARY (OCR loses indentation); the authored content JSON
restates the final segmentation and is diff-checked per paragraph by build.py.
"""
import json
import re
import sys

GREEK = re.compile(r'[\u0370-\u03FF\u1F00-\u1FFF]')
LATIN = re.compile(r'[A-Za-z]')
HEADER_RE = re.compile(
    r'(?:THE\s+)?(?:ILIAD|ODYSSEY)[\s,.\u2018\u2019\'"`]+([IVXLC]+)\s*\.?\s*[.,:\s\u2019\'"`]*(\d{1,4})\s*[-\u2013\u2014~\u2212]\s*(\d{1,4})',
    re.I,
)
BOOK_RE = re.compile(r'^BOOK\s+([IVX]+)\s*$')
# OCR often mangles a book heading, e.g. "BOOK XX]" or "BOOK XXL"; treat as a boundary too.
BOOK_LOOSE_RE = re.compile(r'^BOOK\s+([IVX]+)\s*[\]\)\}.,;:’\']*\s*$')
FOOTNOTE_CUES = re.compile(
    r'\bcf\.|\bMSS\b|\bschol\.|Zenodotus|Aristarchus|Aristophanes|Others connect|\bSchol\.|'
    r'it may mean|Possibly|see xxiii|see vi\.|\barguments?\b,'
)
ROMAN = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7, 'VIII': 8,
         'IX': 9, 'X': 10, 'XI': 11, 'XII': 12, 'XIII': 13, 'XIV': 14, 'XV': 15, 'XVI': 16,
         'XVII': 17, 'XVIII': 18, 'XIX': 19, 'XX': 20, 'XXI': 21, 'XXII': 22, 'XXIII': 23,
         'XXIV': 24}

def g_count(s):
    return len(GREEK.findall(s))

def a_count(s):
    return len(LATIN.findall(s))

def classify(line):
    s = line.strip()
    if not s:
        return 'blank'
    if BOOK_LOOSE_RE.match(s):
        return 'book'
    if re.search(r'(?:THE\s+)?(?:ILIAD|ODYSSEY)[\s,.\u2018\u2019\'"`]+[IVXLC]+', s, re.I) and re.search(r'\d+', s):
        return 'header'
    if re.fullmatch(r'\d{1,3}', s) or s in ('HOMER', 'HOMER ', 'THE ILIAD', 'THE ODYSSEY'):
        return 'running'
    g = g_count(s)
    a = a_count(s)
    if g >= 4 and g > a:
        return 'greek'
    if a >= 8 and g * 4 <= a:
        return 'latin'
    return 'junk'

def join_lines(lines):
    out = ''
    for ln in lines:
        t = ln.strip()
        if not t:
            continue
        if out:
            if out.endswith('-') and t[:1].islower():
                out = out[:-1] + t
                continue
            out += ' ' + t
        else:
            out = t
    out = re.sub(r'\s+', ' ', out).strip()
    return out

STOPWORDS = set('the and of to in he his that with for was is it as on at by from not be had have we you many all she her they are but so then into over upon him them this which what when there their they without an a i thou thee thy my me '.split())

def englishish(p):
    toks = re.findall(r"[A-Za-z']+", p.lower())
    hits = sum(1 for t in toks if t in STOPWORDS)
    return hits >= 2, len(toks)

def debris(p):
    """True if paragraph looks like OCR of a Greek verse page (transliterated) or margin-numbered tail."""
    if re.search(r'\d{1,4}\.?\s*$', p.strip()):
        return True
    ok, ntok = englishish(p)
    translit = sum(p.count(ch) for ch in ('«', '»', '\u00a2', '\u20ac', '\u2014')) + len(re.findall(r'\bp\u00e9v\b|\bKal\b|\bKai\b', p))
    if not ok:
        if translit >= 1 or ntok >= 12:
            return True
    return False

def strip_greek_tokens(s):
    """Remove Greek-script debris tokens; mixed tokens keep their Latin part."""
    out = []
    dirty = False
    for t in s.split(' '):
        if g_count(t) == 0:
            out.append(t)
            continue
        dirty = True
        core = ''.join(ch for ch in t if not ('\u0370' <= ch <= '\u03FF' or '\u1F00' <= ch <= '\u1FFF'))
        if a_count(core) >= 4:
            out.append(core)
    return re.sub(r'\s+', ' ', ' '.join(out)).strip(), dirty

def main():
    src, epic, book_roman, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    book_no = ROMAN[book_roman]
    raw = open(src, 'rb').read().decode('utf-8', errors='replace')
    lines = raw.split('\n')
    kinds = [classify(l) for l in lines]

    starts = [i for i, k in enumerate(kinds) if k == 'book']
    bounds = []
    for i in starts:
        raw = lines[i].strip()
        if BOOK_RE.match(raw):
            n = ROMAN.get(BOOK_RE.match(raw).group(1))
        else:
            # Damaged heading: OCR swallowed the trailing numeral ("BOOK XXI" -> "BOOK XX]").
            # The visible part is therefore one book lower than the real one.
            m = BOOK_LOOSE_RE.match(raw)
            n = ROMAN.get(m.group(1)) + 1 if m and ROMAN.get(m.group(1)) else None
        if n:
            bounds.append((i, n))
    bounds.append((len(lines), None))
    target = None
    for j in range(len(bounds) - 1):
        if bounds[j][1] == book_no:
            target = (bounds[j][0], bounds[j + 1][0])
    if not target:
        sys.exit(f'book {book_roman} not found in {src}')
    lo, hi = target

    # ---- split into page blocks: header lines, running heads and page numbers are delimiters ----
    blocks = []
    cur = None
    for i in range(lo, hi):
        k = kinds[i]
        if k == 'header':
            m = HEADER_RE.search(lines[i].strip())
            hdr = None
            if m:
                a_, b_ = int(m.group(2)), int(m.group(3))
                if 0 < a_ <= b_ <= 1000 and (b_ - a_) >= 3:
                    hdr = (a_, b_)
            if hdr:
                cur = {'header': hdr, 'lines': []}
                blocks.append(cur)
            else:
                cur = None
        elif k in ('running', 'book'):
            cur = None
        else:
            if cur is None:
                cur = {'header': None, 'lines': []}
                blocks.append(cur)
            cur['lines'].append(i)

    out_blocks = []
    flags = []
    all_paras = []
    for b in blocks:
        body = b['lines']
        # footnote seam: earliest blank-run>=2 followed (within 8 non-blank lines) by greek/cue,
        # or first greek line situated in the latter half of the block
        seam = None
        first = next((pos for pos, i in enumerate(body) if kinds[i] != 'blank'), None)
        start = first if first is not None else 0
        for pos in range(start, len(body)):
            i = body[pos]
            if kinds[i] == 'blank':
                run = 0
                j = pos
                while j < len(body) and kinds[body[j]] == 'blank':
                    run += 1
                    j += 1
                if run >= 2:
                    look = [lines[body[x]].strip() for x in range(j, min(j + 8, len(body))) if kinds[body[x]] != 'blank']
                    if any(FOOTNOTE_CUES.search(t) for t in look) or any(g_count(t) >= 4 for t in look):
                        seam = pos
                        break
        if seam is None:
            for pos in range(start, len(body)):
                if kinds[body[pos]] == 'greek' and pos > len(body) // 2:
                    seam = pos
                    break
        kept = body if seam is None else body[:seam]
        paras = []
        buf = []
        for i in kept:
            k = kinds[i]
            if k == 'blank':
                if buf:
                    paras.append(buf)
                    buf = []
            elif k == 'latin':
                buf.append(lines[i])
        if buf:
            paras.append(buf)
        joined = []
        for plines in paras:
            p = join_lines(plines)
            if not p:
                continue
            joined.append(p)
        # drop footnote-ish / debris paragraphs
        cleaned = []
        for p in joined:
            if g_count(p) >= 2 and a_count(p) < 24:
                continue
            if FOOTNOTE_CUES.search(p):
                flags.append(p[:200])
                continue
            p2, dirty = strip_greek_tokens(p)
            if dirty:
                flags.append(p[:200])
            if g_count(p2) > 0:
                flags.append(p[:200])
                continue
            if debris(p2):
                flags.append(p[:200])
                continue
            if a_count(p2) < 10:
                continue
            cleaned.append(p2)
        cleaned = [p for p in cleaned if p]
        out_blocks.append({'header': list(b['header']) if b['header'] else None, 'paras': cleaned})
        for p in cleaned:
            if g_count(p) > 0 or FOOTNOTE_CUES.search(p):
                flags.append(p[:200])
            all_paras.append(p)

    # exact consecutive duplicates (OCR page overlap) — drop
    dedup = []
    for p in all_paras:
        if dedup and p == dedup[-1]:
            continue
        if dedup and p in dedup[-3:] and len(p) < 400:
            continue
        dedup.append(p)

    union = set()
    for b in out_blocks:
        if b['header']:
            union.update(range(b['header'][0], b['header'][1] + 1))
    gaps = []
    maxline = max(union) if union else 0
    if union:
        miss = [n for n in range(1, maxline + 1) if n not in union]
        if miss:
            s = prev = miss[0]
            for n in miss[1:]:
                if n != prev + 1:
                    gaps.append((s, prev))
                    s = n
                prev = n
            gaps.append((s, prev))

    doc = {
        'epic': epic,
        'book': book_no,
        'source': {
            'work_roman': book_roman,
            'file': src.split('/')[-1],
            'translator': 'A. T. Murray',
            'edition': 'Loeb Classical Library (Iliad vol. 1924, repr. 1928; Odyssey 1919), William Heinemann / G. P. Putnam\u2019s Sons',
            'note': 'archive.org scanned OCR; OCR errors repaired during authored transcription; see content JSON',
        },
        'headers': [tuple(b['header']) for b in out_blocks if b['header']],
        'header_gaps': gaps,
        'paragraph_count': len(dedup),
        'word_count': sum(len(p.split()) for p in dedup),
        'first': dedup[0][:140] if dedup else '',
        'last': dedup[-1][:200] if dedup else '',
        'suspect_paragraphs': flags,
        'blocks': [{'header': b['header'], 'paras': b['paras']} for b in out_blocks],
        'paragraphs': dedup,
    }
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(f'{out}: book {book_roman} paragraphs={len(dedup)} words={doc["word_count"]} blocks={len(out_blocks)}')
    print(f'  headers={len(doc["headers"])} maxline={maxline} gaps={gaps[:6]}')
    print(f'  first: {doc["first"]}')
    print(f'  last : {doc["last"]}')
    print(f'  suspects: {len(flags)}')
    for fl in flags[:5]:
        print('   !', fl[:150])

if __name__ == '__main__':
    main()
