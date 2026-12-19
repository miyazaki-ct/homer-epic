import re, sys
EXPECTED = {f"F{i:02d}": 5 for i in range(1, 11)}
RANGES = {f"F{i:02d}": (5*i-4, 5*i) for i in range(1, 11)}
PUNCT = ('。', '！', '”', '’', '）', '…', '—', '，', '；')
bad = 0
for f, exp in EXPECTED.items():
    p = f".tmp/iliad14.zh.{f}.txt"
    try:
        s = open(p, encoding='utf-8').read()
    except FileNotFoundError:
        print(f"{f}: MISSING {p}"); bad += 1; continue
    blocks = [b for b in s.split('===PARA===') if b.strip()]
    issues = []
    if len(blocks) != exp:
        issues.append(f"blocks={len(blocks)}/{exp}")
    for i, b in enumerate(blocks):
        t = b.strip()
        if not t.startswith('ZH: '):
            issues.append(f"B{i+1} no ZH: prefix")
        body = t[4:] if t.startswith('ZH: ') else t
        if '\n' in body:
            issues.append(f"B{i+1} multi-line")
        if '?' in body:
            issues.append(f"B{i+1} ascii-?")
        if re.search(r'[A-Za-z0-9]', body):
            issues.append(f"B{i+1} latin/digit")
        if '\ufffd' in body:
            issues.append(f"B{i+1} u+fffd")
        if body and body[-1] not in PUNCT:
            issues.append(f"B{i+1} punct-tail {body[-1]!r}")
    q = s.count('“') - s.count('”')
    if q != 0:
        issues.append(f"qbal={q}")
    lo, hi = RANGES[f]
    print(f"{f} U{lo:02d}-U{hi:02d} blocks={len(blocks)}/{exp} q={s.count(chr(39))} qbal={q} {'PASS' if not issues else 'FAIL ' + '; '.join(issues)}")
    bad += 1 if issues else 0
sys.exit(1 if bad else 0)
