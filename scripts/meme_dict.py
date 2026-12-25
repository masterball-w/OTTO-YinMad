#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""动物园梗词典查询（电棍 otto / 山泥若 / 炫狗 xeandog）。

数据在 references/meme_dict.json，切片在 assets/meme_clips/。
无第三方依赖；Windows 中文终端会自动切 UTF-8 输出。

用法（从 skill 根目录或任意目录）：
  python scripts/meme_dict.py stats
  python scripts/meme_dict.py search "冷崩" --person otto
  python scripts/meme_dict.py search 永远的神 --safe-only
  python scripts/meme_dict.py get otto-ouxi-gei
  python scripts/meme_dict.py random --person xuandog -n 6
  python scripts/meme_dict.py list --person shanniruo
  python scripts/meme_dict.py clip 含金量
  python scripts/meme_dict.py validate
"""
from __future__ import annotations
import argparse, json, random, sys, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DICT = ROOT / 'references' / 'meme_dict.json'
PERSON_NAMES = {'otto': '电棍 otto', 'shanniruo': '山泥若', 'xuandog': '炫狗/炫神'}


def utf8_stdout():
    for s in ('stdout', 'stderr'):
        try:
            getattr(sys, s).reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass


def load():
    return json.loads(DICT.read_text(encoding='utf8'))


def all_text(e):
    return ' '.join([e.get('term', '')] + e.get('aliases', []) + [e.get('meaning', ''), e.get('origin', ''), e.get('usage', ''), e.get('lyric', ''), e.get('tone', '')])


def is_safe(e):
    return e.get('sensitivity', 'none') in ('none', '', None)


def find_entry(doc, key):
    k = key.strip().lower()
    for e in doc['entries']:
        if e['id'].lower() == k:
            return e
    cands = [e for e in doc['entries'] if e['term'].lower() == k]
    if cands:
        return cands[0]
    cands = [e for e in doc['entries'] if k in [a.lower() for a in e.get('aliases', [])]]
    if cands:
        return cands[0]
    hits = search(doc, key, None, False, limit=1)
    return hits[0] if hits else None


def search(doc, query, person=None, safe_only=False, limit=12):
    toks = [t for t in re.split(r'\s+', query.strip()) if t]
    scored = []
    for e in doc['entries']:
        if person and e['person'] != person:
            continue
        if safe_only and not is_safe(e):
            continue
        hay = all_text(e).lower()
        term = e['term'].lower()
        aliases = [a.lower() for a in e.get('aliases', [])]
        score = 0
        if query.strip().lower() in (term, *aliases):
            score += 200
        for t in toks:
            tl = t.lower()
            if tl == term or tl in aliases:
                score += 80
            elif tl in term or any(tl in a for a in aliases):
                score += 40
            elif tl in hay:
                score += 12
            else:
                # 单字/短词模糊：逐字命中
                hit = sum(1 for ch in tl if ch in hay)
                if hit and hit == len(tl):
                    score += 3 * hit
                elif hit >= 2:
                    score += hit
        if score > 0:
            scored.append((score, e))
    scored.sort(key=lambda x: (-x[0], x[1]['person'], x[1]['id']))
    return [e for _, e in scored[:limit]]


def fmt_entry_line(e):
    sens = e.get('sensitivity', 'none')
    flag = '' if sens in ('none', '', None) else f" [!{sens}]"
    conf = '' if e.get('confidence', 'high') == 'high' else f" ({e['confidence']})"
    clips = len(e.get('clips', []))
    return f"{e['id']:<34} [{PERSON_NAMES.get(e['person'], e['person'])}] {e['term']}{flag}{conf}  Δ{clips}片段  — {e['meaning'][:62]}"


def cmd_search(a, doc):
    hits = search(doc, a.query, a.person, a.safe_only, a.limit)
    if not hits:
        print('没有匹配词条。试试更短的词，或去掉 --person / --safe-only；运行 validate 检查词典。')
        return 1
    for e in hits:
        print(fmt_entry_line(e))
    return 0


def cmd_list(a, doc):
    es = [e for e in doc['entries'] if (not a.person or e['person'] == a.person) and (not a.safe_only or is_safe(e))]
    for e in es:
        print(fmt_entry_line(e))
    print(f'共 {len(es)} 条')


def cmd_get(a, doc):
    e = find_entry(doc, a.key)
    if not e:
        print('未找到:', a.key)
        return 1
    print(f"== {e['term']}  ({e['id']}) ==")
    print(f"归属: {PERSON_NAMES.get(e['person'], e['person'])} | 类型: {e['type']} | 语气: {e['tone']}")
    if e.get('aliases'): print('别名/写法:', ' / '.join(e['aliases']))
    print('含义:', e['meaning'])
    print('出处:', e['origin'])
    print('用法:', e['usage'])
    print('填词提示:', e['lyric'])
    if e.get('related'): print('关联:', ', '.join(e['related']))
    print(f"敏感度: {e.get('sensitivity','none')} | 可信度: {e.get('confidence','high')}")
    if e.get('sources'):
        print('来源:')
        for s in e['sources']:
            print(f"  - {s.get('bv')}{('/'+s['part']) if s.get('part') else ''} {s.get('title','')} | {s.get('author','')}")
    if e.get('clips'):
        print('本地切片:')
        for c in e['clips']:
            print(f"  - {c['name']}  {c.get('start')}–{c.get('end')}s  ({c['dur']}s)")
            print(f"      {ROOT / c['mp4']}")
            print(f"      {ROOT / c['wav']}")
    else:
        print('本地切片: 无（仅词典/来源）')
    return 0


def cmd_random(a, doc):
    es = [e for e in doc['entries'] if (not a.person or e['person'] == a.person) and (not a.safe_only or is_safe(e))]
    if not es:
        print('无可用词条'); return 1
    rng = random.Random(a.seed)
    for e in rng.sample(es, min(a.n, len(es))):
        print(fmt_entry_line(e))
    return 0


def cmd_clip(a, doc):
    e = find_entry(doc, a.key)
    if not e:
        print('未找到:', a.key); return 1
    if not e.get('clips'):
        print(f"{e['term']} 暂无本地切片。来源: " + ', '.join(s.get('bv', '') for s in e.get('sources', [])))
        return 1
    for c in e['clips']:
        print(f"{ROOT / c['mp4']}")
        print(f"{ROOT / c['wav']}")
    return 0


def cmd_stats(a, doc):
    from collections import Counter
    es = doc['entries']
    c = Counter(e['person'] for e in es)
    print('词条总数:', len(es), '| 各归属:', ', '.join(f'{PERSON_NAMES.get(k,k)} {v}' for k, v in c.items()))
    print('有本地切片:', sum(1 for e in es if e.get('clips')), '| 切片条目总数:', sum(len(e.get('clips', [])) for e in es))
    print('敏感词条:', sum(1 for e in es if not is_safe(e)), '| 非 high 置信:', sum(1 for e in es if e.get('confidence') != 'high'))
    for p in c:
        safe = sum(1 for e in es if e['person'] == p and is_safe(e))
        print(f'  - {PERSON_NAMES.get(p,p)}: {c[p]} 条（安全 {safe}）')
    return 0


def cmd_validate(a, doc):
    errs = []; warns = []
    ids = set()
    for e in doc['entries']:
        eid = e.get('id')
        if not eid or eid in ids: errs.append(f'缺少或重复 id: {eid}')
        ids.add(eid)
        if e.get('person') not in PERSON_NAMES: errs.append(f'{eid}: person 非法 {e.get("person")}')
        for k in ('term', 'meaning', 'origin', 'usage', 'lyric', 'type', 'tone'):
            if not e.get(k): errs.append(f'{eid}: 缺少 {k}')
        if not e.get('sources'): warns.append(f'{eid}: 无来源')
        for s in e.get('sources', []):
            if not re.match(r'^BV[0-9A-Za-z]{10}(/p\d+)?$', s.get('bv', '')):
                errs.append(f'{eid}: 非法 bvid {s.get("bv")}')
        for c in e.get('clips', []):
            for suf in ('.mp4', '.wav'):
                p = ROOT / (c['mp4'] if suf == '.mp4' else c['wav'])
                if not p.exists(): errs.append(f'{eid}: 缺切片 {p}')
                elif p.stat().st_size < 1000: errs.append(f'{eid}: 切片过小 {p}')
        for r in e.get('related', []):
            if r not in ids:
                # related may point to an entry defined later; check after loop
                pass
    ids_all = {e.get('id') for e in doc['entries']}
    for e in doc['entries']:
        for r in e.get('related', []):
            if r not in ids_all: warns.append(f'{e["id"]}: related 指向不存在的 {r}')
    for p in ('otto', 'shanniruo', 'xuandog'):
        if p not in doc.get('people', {}): errs.append(f'people 缺少 {p}')
    print(f"validate: {len(doc['entries'])} 条, 错误 {len(errs)}, 提醒 {len(warns)}")
    for x in errs: print('  ERROR', x)
    for x in warns[:30]: print('  WARN ', x)
    if len(warns) > 30: print(f'  ... 另有 {len(warns)-30} 条')
    return 1 if errs else 0


def main():
    utf8_stdout()
    ap = argparse.ArgumentParser(description='动物园梗词典查询（电棍/山泥若/炫狗）')
    sub = ap.add_subparsers(dest='cmd', required=True)
    sp = sub.add_parser('search', help='模糊搜索词条')
    sp.add_argument('query'); sp.add_argument('--person', choices=list(PERSON_NAMES))
    sp.add_argument('--safe-only', action='store_true', help='排除有敏感标记的词条')
    sp.add_argument('--limit', type=int, default=12)
    sp.set_defaults(func=cmd_search)
    sp = sub.add_parser('get', help='查看词条详情与切片路径'); sp.add_argument('key'); sp.set_defaults(func=cmd_get)
    sp = sub.add_parser('random', help='随机抽词条找灵感')
    sp.add_argument('--person', choices=list(PERSON_NAMES)); sp.add_argument('--safe-only', action='store_true')
    sp.add_argument('-n', type=int, default=8); sp.add_argument('--seed', type=int, default=None); sp.set_defaults(func=cmd_random)
    sp = sub.add_parser('list', help='列出词条')
    sp.add_argument('--person', choices=list(PERSON_NAMES)); sp.add_argument('--safe-only', action='store_true'); sp.set_defaults(func=cmd_list)
    sp = sub.add_parser('clip', help='只输出某词条的本地切片路径'); sp.add_argument('key'); sp.set_defaults(func=cmd_clip)
    sp = sub.add_parser('stats', help='统计'); sp.set_defaults(func=cmd_stats)
    sp = sub.add_parser('validate', help='校验词典与切片文件'); sp.set_defaults(func=cmd_validate)
    a = ap.parse_args()
    doc = load()
    sys.exit(a.func(a, doc) or 0)


if __name__ == '__main__':
    main()
