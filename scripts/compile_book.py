#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Assemble content/iliad/02.json from .tmp translation block files."""
import json, sys

ZH_FILES = ['.tmp/iliad02.zh.A.txt', '.tmp/iliad02.zh.B.txt', '.tmp/iliad02.zh.C.txt',
            '.tmp/iliad02.zh.D.txt', '.tmp/iliad02.zh.E.txt']

def load_zh():
    out = []
    for path in ZH_FILES:
        blocks, cur = [], []
        for line in open(path, encoding='utf-8'):
            line = line.rstrip('\n')
            if line.strip() == '===PARA===':
                if cur:
                    blocks.append(cur)
                cur = []
            elif line.strip():
                cur.append(line)
        if cur:
            blocks.append(cur)
        for b in blocks:
            assert len(b) == 1, f'{path}: block has {len(b)} lines'
            assert b[0].startswith('ZH: '), f'{path}: bad prefix {b[0][:20]!r}'
            out.append(b[0][4:].strip())
    return out

def main():
    en = [u['en'] for u in json.load(open('.tmp/iliad02.units.en.json', encoding='utf-8'))]
    zh = load_zh()
    assert len(en) == len(zh), f'EN {len(en)} vs ZH {len(zh)}'
    for i, (e, z) in enumerate(zip(en, zh), 1):
        assert e and z, f'unit {i}: empty text'
    doc = {
        'epic': 'iliad',
        'no': 2,
        'title_zh': '第二卷',
        'status': 'translated',
        'lines': '行 1–877',
        'summary': '',
        'translator_note': '',
        'source': {'year': '1924', 'edition': 'Loeb Classical Library, William Heinemann / G. P. Putnam’s Sons, 1924（1928 重印）'},
        'paragraphs': [{'n': i, 'en': e, 'zh': z} for i, (e, z) in enumerate(zip(en, zh), 1)],
    }
    doc['summary'] = ('宙斯遣凶梦授假兆，令阿伽门农试军。大军闻讯溃散，忒耳西忒斯放诞受笞；'
                      '奥德修斯挽狂澜于既倒，涅斯托尔立誓定军。祭牛誓师后火鼓重燃，联军营于斯卡曼德洛斯河畔，'
                      '缪斯受祈请唱数舰表。伊里斯传召特洛伊，普里阿摩斯宫前大会，盟军舰表为全卷收束。')
    doc['translator_note'] = ('依 A. T. Murray 英译（Loeb, 1924）逐段重译；底本为 archive.org 所藏 1924 年 Loeb 原始扫描。'
                              '舰表人名地名按既有译名表统一。底本若干处因希腊转写页夹入而句读截断，'
                              '已依文理与平行段落推定补全（let[thee go]、bite the[ground]、men of his[own folk]、'
                              'was poured by the son of[Cronos]、battalions of the Athenians[stood]、'
                              'whose birth was beneath[the Gygaean lake]、nurtured[of Zeus]），并经审计复核。')
    json.dump(doc, open('content/iliad/02.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'content/iliad/02.json written: {len(en)} paragraphs')

if __name__ == '__main__':
    main()
