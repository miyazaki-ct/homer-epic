#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Iliad Book II: merge OCR paragraphs into translation units."""
import json, re, sys

SRC = '.tmp/iliad02.en.txt'
UNITS_SPEC = [
    # (name, [(para_idx, start_marker, end_marker), ...], completion_suffix or "")
    ("U01", [(1, None, None)], ""),
    ("U02", [(2, None, None), (3, None, None), (4, None, None)], " thee go.’"),
    ("U03", [(5, None, None), (6, None, None)], ""),
    ("U04", [(7, None, None)], ""),
    ("U05", [(8, None, None), (9, None, None)], ""),
    ("U06", [(10, None, None)], ""),
    ("U07", [(11, None, None), (12, None, "and of all Argos.")], ""),
    ("U08", [(12, "Thereon he leaned", None), (13, None, None)], ""),
    ("U09", [(14, None, None)], ""),
    ("U10", [(15, None, None), (16, None, None)], " ships.”"),
    ("U11", [(17, None, None)], ""),
    ("U12", [(18, None, None), (19, None, None)], ""),
    ("U13", [(20, None, None)], ""),
    ("U14", [(21, None, None)], ""),
    ("U15", [(22, None, None), (23, None, None)], ""),
    ("U16", [(24, None, None), (25, None, None)], ""),
    ("U17", [(26, None, None), (27, None, None), (28, None, None), (29, None, None)], ""),
    ("U18", [(30, None, None), (31, None, None), (32, None, None), (33, None, None)], ""),
    ("U19", [(34, None, None), (35, None, None), (36, None, None)], ""),
    ("U20", [(37, None, None), (38, None, None), (39, None, None)], ""),
    ("U21", [(40, None, None), (41, None, None)], ""),
    ("U22", [(42, None, "from this side or from that.")], ""),
    ("U23", [(42, "And they arose and hasted", None), (43, None, None)], ""),
    ("U24", [(44, None, None), (45, None, "to battle without ceasing.")], ""),
    ("U25", [(45, "And to them forthwith war became sweeter", None), (46, None, None), (47, None, None)], ""),
    ("U26", [(48, None, None), (49, None, None)], ""),
    ("U27", [(50, None, None)], " company."),
    ("U28", [(51, None, None), (54, None, None)], ""),
    ("U29", [(55, None, None)], " ships."),
    ("U30", [(56, None, None)], ""),
    ("U31", [(57, None, None)], ""),
    ("U32", [(58, None, None)], ""),
    ("U33", [(59, None, None)], ""),
    ("U34", [(60, None, None), (61, None, None), (62, None, None), (63, None, None), (64, None, None)], ""),
    ("U35", [(65, None, None)], " stood."),
    ("U36", [(66, None, None)], ""),
    ("U37", [(67, None, None), (68, None, None)], ""),
    ("U38", [(69, None, None), (70, None, None)], ""),
    ("U39", [(71, None, None)], ""),
    ("U40", [(72, None, None), (73, None, None)], ""),
    ("U41", [(74, None, None)], ""),
    ("U42", [(75, None, None)], ""),
    ("U43", [(76, None, None)], ""),
    ("U44", [(77, None, None)], ""),
    ("U45", [(78, None, None)], ""),
    ("U46", [(79, None, None), (80, None, None)], " Cronos."),
    ("U47", [(81, None, None)], ""),
    ("U48", [(82, None, None)], ""),
    ("U49", [(83, None, None), (84, None, None)], ""),
    ("U50", [(85, None, None)], ""),
    ("U51", [(86, None, None)], ""),
    ("U52", [(87, None, None), (88, None, None)], ""),
    ("U53", [(89, None, None)], ""),
    ("U54", [(90, None, None)], ""),
    ("U55", [(91, None, None), (92, None, "forty black ships.")], ""),
    ("U56", [(92, "And Gouneus led", "dread river of oath.")], ""),
    ("U57", [(92, "And the Magnetes had", "followed forty black ships.")], ""),
    ("U58", [(92, "These were the leaders of the Danaans", "panic of war.")], ""),
    ("U59", [(92, "And of warriors far best was Telamonian Aias", None), (93, None, None)], ""),
    ("U60", [(94, None, None)], ""),
    ("U61", [(95, None, None), (96, None, None), (97, None, None)], " own folk."),
    ("U62", [(98, None, None), (99, None, None), (100, None, None)], ""),
    ("U63", [(101, None, None)], ""),
    ("U64", [(102, None, None), (103, None, None)], ""),
    ("U65", [(104, None, None), (105, None, None)], ""),
    ("U66", [(106, None, None)], ""),
    ("U67", [(107, None, None)], ""),
    ("U68", [(108, None, None)], ""),
    ("U69", [(109, None, None)], ""),
    ("U70", [(110, None, None)], ""),
    ("U71", [(111, None, None)], " of Zeus."),
    ("U72", [(112, None, None)], ""),
    ("U73", [(113, None, None), (114, None, None)], ""),
    ("U74", [(115, None, None)], ""),
    ("U75", [(116, None, None)], ""),
    ("U76", [(117, None, None)], ""),
    ("U77", [(118, None, None)], " the Gygaean lake."),
    ("U78", [(119, None, None)], ""),
    ("U79", [(120, None, None)], ""),
]

REPLACE = [
    ("theeArgives", "the Argives"),
    ("whoma host", "to whom a host"),
    ("may 1 any more", "may I any more"),
    ("if 1 take thee not", "if I take thee not"),
    ("beenseen", "been seen"),
    ("whe :eof", "whereof"),
    ("Prothoénor", "Prothoenor"),
    ("Ejonae", "Eionae"),
    ("Olodsson", "Olosson"),
    ("Ioleus", "Iolcus"),
    ("wellbuilt", "well-built"),
    ("longhaired", "long-haired"),
    ("greatsouled", "great-souled"),
    ("silverstudded", "silver-studded"),
    ("warpen", "warped"),
    ("bandylegged", "bandy-legged"),
    ("Phoreys", "Phorcys"),
    ("gain were led by the glorious son of Lycaon, andarus", "again were led by the glorious son of Lycaon, even Pandarus"),
    ("bite the So spake he", "bite the ground. So spake he"),
    ("And_they that dwelt", "And they that dwelt"),
    ("there - followed", "there followed"),
    ("drink” the dark", "drink the dark"),
    ("through- / out", "throughout"),
    (" Asplédon", " Aspledon"),
    ("host’ gathered", "host gathered"),
    ("For he. that", "For he that"),
    ("get thee home..", "get thee home."),
    ("amongst all ‘those", "amongst all those"),
    (" , And Gouneus", ", And Gouneus"),
    ("chariot®", "chariots"),
    ("he! came", "he came"),
    ("shaggy! heart", "shaggy heart"),
    ("ing with the spear.", "eager to fight with the spear."),
    ("man. | Not alone", "man. Not alone"),
    ("6; with him were", "with him were"),
    ("settle ever onwards,!", "settle ever onwards,"),
    ("lovely Arene ©", "lovely Arene"),
    ("widescattered", "wide-scattered"),
    ("wideflowing", "wide-flowing"),
    ("poured by the son of", "poured by the son of"),
]

def base_clean(t):
    for a, b in REPLACE:
        t = t.replace(a, b)
    t = t.replace("o with our ships", "go with our ships") if t.startswith("o with our ships") else t
    t = re.sub(r'\s+©\s*', ' ', t)
    t = re.sub(r'(^|\s)_+\s*', ' ', t)
    t = re.sub(r'\s+_\s*', ' ', t)
    t = re.sub(r'\s*_\s+', ' ', t)
    t = re.sub(r'(?<=[A-Za-z])_(?=[A-Za-z])', '', t)
    t = re.sub(r'^\s*/\s+', '', t)
    t = t.replace(" / ", " ")
    t = t.replace('"', '”').replace("'", "’")
    t = re.sub(r'\s+([,;:!?])', r'\1', t)
    t = re.sub(r'\s+\.', '.', t)
    t = re.sub(r'\s{2,}', ' ', t)
    return t.strip()

def main():
    d = {}
    for line in open(SRC, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.startswith('[['):
            continue
        tag, _, rest = line.partition(']]')
        n = int(tag[2:])
        d[n] = rest.strip()
    paras = d
    out = []
    for name, segs, comp in UNITS_SPEC:
        parts = []
        for idx, start, end in segs:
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
        text = base_clean(' '.join(parts)) + comp
        text = base_clean(text)
        out.append({"id": name, "en": text})
    json.dump(out, open('.tmp/iliad02.units.en.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(f'{len(out)} units written')
    for u in out:
        en = u['en']
        print(f"{u['id']} ({len(en.split())}w) … {en[:58]} … {en[-48:]}")

if __name__ == '__main__':
    main()
