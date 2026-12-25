#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""动物园梗填词工作台：从梗词典取词、按字数/押韵/人物归属给候选，并审计成稿。

不是“自动写诗机”，而是把梗词按人物/字数/押韵/敏感度整理成可执行的填词工作单，
防止把山泥若的梗写给电棍、把粗口与涉赌涉毒黑话无意识写进歌词。

常用：
  # 1) 生成填词工作单（Markdown），贴给作者或 agent 继续写
  python scripts/lyric_fill.py worksheet --brief "东北DJ 串烧 冷崩 废废" \
      --people otto,xuandog --slots "4,8,7,6,6,5,8,7,7" --safe-only --out work_sheet.md

  # 2) 像这样写多段/多押韵槽：section:字数,字数...（可多次 --section；会忽略 --slots）
  python scripts/lyric_fill.py worksheet --brief "夜市 烧烤 老雪" --people otto \
      --section "主歌:7,7,7,7" --section "副歌:4,8,7,6,6,5,8,7,7" --rhyme 中东

  # 3) 审计成稿：每行一句；报字数、命中梗词及归属、敏感词、押韵
  python scripts/lyric_fill.py audit --lyrics draft.txt --slots "4,8,7,6,6,5,8,7,7" \
      --people otto --safe-only --strict

  # 4) 押韵库：按十三辙列可用词尾
  python scripts/lyric_fill.py rhyme --people otto,xuandog --safe-only

依赖：核心只用标准库；押韵标注优先用 pypinyin（mediat 环境 venv_index / GPT-SoVITS runtime 均有），
没有也能跑，只是押韵按末字原字显示。
"""
from __future__ import annotations
import argparse, json, random, re, sys, unicodedata
from collections import defaultdict, OrderedDict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import meme_dict as md  # noqa: E402

ROOT = HERE.parent
PERSON_NAMES = md.PERSON_NAMES
PUNCT = re.compile(r'[\s，。！？、；：,.!?;:\-—…·“”"\'‘’（）()《》【】\[\]{}<>~～|/\\+*#`]+')
CJK = re.compile(r'[\u3400-\u9fff]')

try:
    from pypinyin import lazy_pinyin, Style  # type: ignore
    HAS_PINYIN = True
except Exception:
    HAS_PINYIN = False

# 十三辙简表（把主要韵母归一，方便给建议，不是严格韵书）
def rhyme_group(final: str) -> str:
    f = (final or '').lower()
    f = f.replace('v', 'ü')
    table = [
        ('中东', ['ong', 'iong', 'eng', 'ing']),
        ('江阳', ['ang', 'iang', 'uang']),
        ('言前', ['an', 'ian', 'uan', 'üan']),
        ('人辰', ['en', 'in', 'un', 'ün', 'uen']),
        ('遥条', ['ao', 'iao']),
        ('由求', ['ou', 'iu', 'iou']),
        ('怀来', ['ai', 'uai']),
        ('灰堆', ['ei', 'ui', 'uei']),
        ('一七', ['i', 'ü', 'er', 'ii', 'iii']),
        ('姑苏', ['u']),
        ('乜斜', ['ie', 'üe']),
        ('梭波', ['o', 'e', 'uo']),
        ('发花', ['a', 'ia', 'ua']),
    ]
    for name, fs in table:
        if f in fs:
            return name
    # zhi/chi/shi/ri/zi/ci/si 的舌尖元音 pypinyin 常记为 i
    return '其他(' + (f or '?') + ')'


def final_of_char(ch: str):
    if not HAS_PINYIN or not CJK.match(ch):
        return '', ''
    try:
        fin = lazy_pinyin(ch, style=Style.FINALS)[0]
        # pypinyin 的 FINALS 已含韵头（如 uang/iang/eng），直接作为韵母返回
        return fin, fin
    except Exception:
        return '', ''


def count_syllables(text: str) -> int:
    """汉字=1；连续字母按元音组/单字母名，数字按位数；标点空格不计。"""
    s = PUNCT.sub(' ', text)
    n = 0
    for tok in s.split():
        if CJK.search(tok):
            for part in re.findall(r'[\u3400-\u9fff]|[A-Za-z0-9]+', tok):
                if CJK.match(part):
                    n += 1
                else:
                    n += _latin_syll(part)
        else:
            n += _latin_syll(tok)
    return n


def _latin_syll(tok: str) -> int:
    if not tok:
        return 0
    # 拆分字母与数字
    total = 0
    for part in re.findall(r'[A-Za-z]+|\d+', tok):
        if part.isdigit():
            total += len(part)
            continue
        # 全大写缩写：按字母念（AA=2, S=1）
        if part.isupper() and len(part) <= 4:
            total += len(part)
            continue
        groups = re.findall(r'[aeiouyAEIOUY]+', part)
        total += max(1, len(groups))
    return total


def entry_last_char(e):
    term = PUNCT.sub('', e['term'])
    return term[-1] if term else ''


def entry_rhyme(e):
    ch = entry_last_char(e)
    yun, fin = final_of_char(ch)
    if not yun and not fin:
        return '', ''
    return rhyme_group(fin), yun


def brief_score(e, brief):
    if not brief:
        return 0
    hay = md.all_text(e) + ' ' + ' '.join(e.get('related', []))
    b = re.sub(r'\s+', '', brief)
    score = 0
    # 直接词元
    for tok in re.findall(r'[A-Za-z0-9]+|[\u3400-\u9fff]{2,}', brief):
        if len(tok) >= 2 and tok.lower() in hay.lower():
            score += 6
    # 汉字二元组
    chars = ''.join(CJK.findall(b))
    for i in range(len(chars) - 1):
        bg = chars[i:i+2]
        if bg in hay:
            score += 2
    # 单字弱匹配（只在短 brief 时用）
    if len(chars) <= 10:
        for ch in set(chars):
            if ch in e['term'] or any(ch in a for a in e.get('aliases', [])):
                score += 1
    return score


def select_entries(doc, people, safe_only, brief, seed=None):
    es = []
    for e in doc['entries']:
        if people and e['person'] not in people:
            continue
        if safe_only and not md.is_safe(e):
            continue
        es.append(e)
    rng = random.Random(seed) if seed is not None else None
    def key(e):
        return (-brief_score(e, brief), 0 if e.get('clips') else 1, 0 if e.get('confidence') == 'high' else 1, len(e['term']), rng.random() if rng else 0)
    return sorted(es, key=key)


def parse_slots(slots):
    if not slots:
        return []
    out = []
    for x in slots.replace('，', ',').split(','):
        x = x.strip()
        if x:
            out.append(int(x))
    return out


def parse_items(e):
    return [e['term']] + e.get('aliases', [])


def find_terms_in_line(doc, line):
    """返回行内命中的词条（长词优先、不重叠）。"""
    low = line.lower()
    matches = []
    for e in doc['entries']:
        best = None
        for it in parse_items(e):
            it_l = it.lower()
            if not it_l:
                continue
            if re.search(r'[A-Za-z]', it_l):
                # 英文/混合：去空白后做子串（all in / allin），短词要求词边界或长度>=4
                key = re.sub(r'\s+', '', it_l)
                norm = re.sub(r'\s+', '', low)
                if key in norm and (len(key) >= 4 or re.search(r'(?<![a-z])' + re.escape(it_l) + r'(?![a-z])', low)):
                    best = (len(key), it)
            else:
                if len(it_l) >= 2 and it_l in low:
                    if best is None or len(it_l) > best[0]:
                        best = (len(it_l), it)
        if best:
            matches.append((best[0], best[1], e))
    # 长词优先，移除被更长命中完全覆盖的短命中
    matches.sort(key=lambda x: -x[0])
    chosen = []
    for ln, it, e in matches:
        pos = low.find(it.lower())
        if ln >= 3 and any((it.lower() in c[1].lower() and it.lower() != c[1].lower()) for c in chosen):
            continue
        if any(c[2]['id'] == e['id'] for c in chosen):
            continue
        chosen.append((ln, it, e))
        if len(chosen) >= 6:
            break
    return chosen


def cmd_rhyme(a, doc):
    es = select_entries(doc, a.people if isinstance(a.people, list) else [p.strip() for p in (a.people or '').split(',') if p.strip()], a.safe_only, a.brief)
    groups = defaultdict(list)
    for e in es:
        rg, yun = entry_rhyme(e)
        if not rg:
            continue
        groups[rg].append((entry_last_char(e), e))
    order = sorted(groups.items(), key=lambda kv: -len(kv[1]))
    for rg, items in order:
        if a.group and a.group not in rg:
            continue
        chars = OrderedDict()
        for ch, e in items:
            chars.setdefault(ch, []).append(e['term'])
        ex = '  '.join(f'{ch}:{"/".join(v[:2])}' for ch, v in list(chars.items())[:14])
        print(f'[{rg}] {len(items):2d} 条 | {ex}')
    if not HAS_PINYIN:
        print('（未安装 pypinyin，押韵仅按末字原字列出；建议用 venv_index 运行）')


def cmd_worksheet(a, doc):
    people = a.people if isinstance(a.people, list) else [p.strip() for p in (a.people or '').split(',') if p.strip()]
    bad = [p for p in people if p not in PERSON_NAMES]
    if bad:
        print('未知人物:', bad, '可选:', list(PERSON_NAMES)); return 2
    if a.section:
        sections = []
        for s in a.section:
            if ':' not in s:
                print('--section 格式应为 名称:字数,字数...'); return 2
            nm, sl = s.split(':', 1)
            sections.append((nm.strip(), parse_slots(sl)))
    else:
        sections = [('主歌', parse_slots(a.slots))]
    if not any(sl for _, sl in sections):
        print('至少给 --slots 或 --section，例如 --slots "7,7,8,5,6,6,7,8,4"'); return 2
    es = select_entries(doc, people, a.safe_only, a.brief, a.seed)
    by_len = defaultdict(list)
    for e in es:
        n = count_syllables(e['term'])
        by_len[n].append(e)

    lines = []
    lines.append('# 填词工作单（动物园梗词典）')
    lines.append('')
    lines.append(f"- 题目/关键词：{a.brief or '（未填）'}")
    lines.append(f"- 人物：{', '.join(PERSON_NAMES[p] for p in people) if people else '全部（注意每句归属）'}")
    lines.append(f"- 过滤：{'仅安全词条（已排除敏感标记）' if a.safe_only else '包含敏感词条（用前看敏感标记）'}")
    lines.append('- 规则：每个梗先归属到人；一句尽量只用一个归属；粗口/涉赌/涉毒/真实姓名等 `sensitivity` 词条先确认作品语境；不要拿“尖头电棍”等形象说明当歌词。')
    lines.append('')
    if a.brief:
        rel = [e for e in es if brief_score(e, a.brief) > 0][: a.limit]
        lines.append('## 1. 与题目相关的梗（按相关度）')
        if not rel:
            lines.append('（无直接关键词命中，下面用随机/字数候选）')
        else:
            lines.append('| 词条 | 归属 | 约音节 | 语气 | 敏感 | 用法摘录 | id |')
            lines.append('|---|---|---:|---|---|---|---|')
            for e in rel:
                lines.append(f"| {e['term']} | {PERSON_NAMES[e['person']]} | {count_syllables(e['term'])} | {e['tone']} | {e.get('sensitivity','none')} | {e['usage'][:46]}… | `{e['id']}` |")
        lines.append('')
    lines.append('## 2. 押韵/句尾参考')
    g = defaultdict(list)
    for e in es:
        rg, yun = entry_rhyme(e)
        if rg:
            g[rg].append(entry_last_char(e))
    focus = a.rhyme
    groups = sorted(g.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    if focus:
        groups = [kv for kv in groups if focus in kv[0]] + [kv for kv in groups if focus not in kv[0]]
    for rg, chars in groups[:6]:
        uniq = list(OrderedDict.fromkeys(chars))[:12]
        mark = ' ★' if focus and focus in rg else ''
        lines.append(f"- **{rg}**{mark}：{' '.join(uniq)}")
    if not HAS_PINYIN:
        lines.append('- （未安装 pypinyin：当前只按末字列出，建议用 venv_index 运行本脚本）')
    lines.append('')
    lines.append('## 3. 逐句字数槽与候选')
    used_rhyme = focus
    for nm, slots in sections:
        if not slots:
            continue
        lines.append(f'### {nm}（{len(slots)} 句：{",".join(map(str, slots))}）')
        for i, n in enumerate(slots, 1):
            pool = list(by_len[n])
            if not pool:
                pool = [e for m in (n-1, n+1) for e in by_len[m]]
            # 优先安全/高可信/有切片/相关
            pool = sorted(pool, key=lambda e: (-brief_score(e, a.brief), 0 if md.is_safe(e) else 1, 0 if e.get('confidence')=='high' else 1, 0 if e.get('clips') else 1))
            cands = pool[: a.per_slot]
            cc = []
            for e in cands:
                rg, _ = entry_rhyme(e)
                flag = '' if md.is_safe(e) else '!敏感 '
                tag = f"（{PERSON_NAMES[e['person']]}，{rg or '韵?'}）{flag}"
                cc.append(f"{e['term']}{tag}")
            lines.append(f"{i}. `[{n}字]` {' ； '.join(cc) if cc else '（无正好字数的词条，需自写连接词）'}")
        lines.append('')
    lines.append('## 4. 可直接取用的完整词条（含出处/切片，按相关度）')
    for e in es[: a.limit]:
        rg, _ = entry_rhyme(e)
        clip = f"{len(e['clips'])} 个切片" if e.get('clips') else '无切片'
        lines.append(f"- **{e['term']}**（{PERSON_NAMES[e['person']]}｜{count_syllables(e['term'])}字｜{e['tone']}｜{clip}｜`{e['id']}`）：{e['lyric']}")
    lines.append('')
    lines.append('> 下一步：按每行字数写连接词；写完运行 `scripts/lyric_fill.py audit --lyrics 草稿.txt --slots ... --safe-only` 检查归属/敏感/字数/押韵。')
    text = '\n'.join(lines) + '\n'
    if a.out:
        Path(a.out).write_text(text, encoding='utf8')
        print('written', a.out, '| entries used', min(len(es), a.limit), '| sections', [(nm, len(sl)) for nm, sl in sections])
    else:
        print(text)


def cmd_audit(a, doc):
    p = Path(a.lyrics)
    raw = p.read_text(encoding='utf-8-sig').splitlines()
    if a.section:
        slots = []
        section_slots = []
        for s in a.section:
            nm, sl = s.split(':', 1)
            ss = parse_slots(sl); section_slots.append((nm.strip(), len(ss))); slots += ss
    else:
        slots = parse_slots(a.slots)
    lines = []
    for ln in raw:
        s = ln.strip()
        if not s or s.startswith('#'):
            continue
        s = re.sub(r'^\s*(?:\[[^\]]+\]|第?\s*\d+\s*[.、:：)]|\d+\s*[-—])\s*', '', s)
        lines.append(s)
    rows = []
    all_ok = True
    for i, s in enumerate(lines):
        want = slots[i] if i < len(slots) else None
        cnt = count_syllables(s)
        matches = find_terms_in_line(doc, s)
        owners = sorted({m[2]['person'] for m in matches})
        sens = [(m[2]['term'], m[2].get('sensitivity')) for m in matches if not md.is_safe(m[2])]
        lowc = [(m[2]['term'], m[2].get('confidence')) for m in matches if m[2].get('confidence') != 'high']
        bad_owner = bool(a.people) and any(o not in a.people for o in owners)
        issues = []
        if want is not None and cnt != want:
            issues.append(f'字数 {cnt}≠{want}')
            all_ok = False
        if len(owners) > 1 and not a.duet:
            issues.append('一句含多人归属: ' + ','.join(PERSON_NAMES[o] for o in owners))
        if bad_owner:
            issues.append('归属不在指定人物: ' + ','.join(PERSON_NAMES[o] for o in owners))
        if a.safe_only and sens:
            issues.append('含敏感词: ' + ','.join(f'{t}({x})' for t, x in sens))
            all_ok = False
        if lowc:
            issues.append('非 high 置信: ' + ','.join(f'{t}({c})' for t, c in lowc))
        last = PUNCT.sub('', s)[-1] if PUNCT.sub('', s) else ''
        yun, fin = final_of_char(last)
        rg = rhyme_group(fin) if fin else ''
        rows.append(dict(line=i+1, text=s, syllables=cnt, want=want, ok_syllables=(want is None or cnt == want),
                         matches=[dict(term=m[2]['term'], alias=m[1], id=m[2]['id'], person=m[2]['person'], sensitivity=m[2].get('sensitivity','none'), confidence=m[2].get('confidence','high')) for m in matches],
                         owners=owners, last=last, rhyme_group=rg, final=fin, issues=issues))
        if a.strict and issues:
            all_ok = False
    if a.json:
        print(json.dumps(dict(file=str(p), total_lines=len(rows), slots=slots, all_ok=all_ok, rows=rows), ensure_ascii=False, indent=1))
    else:
        print(f"审计 {p}：{len(lines)} 行" + (f"，字数槽 {len(slots)} 个" if slots else '') + f"；判定 {'通过' if all_ok else '有问题'}")
        for r in rows:
            m = ' / '.join(f"{x['term']}[{PERSON_NAMES[x['person']]}]" for x in r['matches']) or '—'
            rg = f" 韵:{r['rhyme_group']}({r['final']})" if r['rhyme_group'] else ''
            st = 'OK' if not r['issues'] else ' ! ' + '; '.join(r['issues'])
            w = f"/{r['want']}" if r['want'] is not None else ''
            print(f"L{r['line']:02d} [{r['syllables']}{w}] {r['text']}  | 梗: {m}{rg}  | {st}")
        if not HAS_PINYIN:
            print('（未安装 pypinyin，押韵列为空；建议用 venv_index 运行本脚本）')
    return 0 if all_ok else 1


def main():
    md.utf8_stdout()
    ap = argparse.ArgumentParser(description='动物园梗词典填词工作台（电棍/山泥若/炫狗）')
    sub = ap.add_subparsers(dest='cmd', required=True)
    sp = sub.add_parser('worksheet', help='生成填词工作单（相关梗 + 押韵 + 逐句候选）')
    sp.add_argument('--brief', default='', help='题目/关键词/故事梗概')
    sp.add_argument('--people', default='', help='逗号分隔 otto,shanniruo,xuandog；省略=全部')
    sp.add_argument('--slots', default='', help='一句的字数槽，如 7,7,8,5,6,6,7,8,4')
    sp.add_argument('--section', action='append', default=[], help='名称:字数,字数...（可多次；给了就忽略 --slots）')
    sp.add_argument('--rhyme', default='', help='主押韵辙，如 中东 / 江阳 / 言前 / 一七')
    sp.add_argument('--safe-only', action='store_true', help='排除敏感词条（粗口/涉赌/涉毒/真实姓名等）')
    sp.add_argument('--limit', type=int, default=18, help='相关词条展示上限')
    sp.add_argument('--per-slot', type=int, default=4, help='每句候选数')
    sp.add_argument('--seed', type=int, default=None)
    sp.add_argument('--out', default='', help='写入 Markdown 文件；省略则打印')
    sp.set_defaults(func=cmd_worksheet)
    sp = sub.add_parser('audit', help='审计成稿：字数、归属、敏感、押韵')
    sp.add_argument('--lyrics', required=True, help='草稿 txt：每行一句，可带 [归属] / 编号前缀')
    sp.add_argument('--slots', default='', help='字数槽，如 4,8,7,6,6,5,8,7,7')
    sp.add_argument('--section', action='append', default=[], help='名称:字数,字数...（可多次）')
    sp.add_argument('--people', default='', help='允许的归属，如 otto 或 otto,xuandog')
    sp.add_argument('--safe-only', action='store_true', help='含敏感词即失败')
    sp.add_argument('--strict', action='store_true', help='任何 issue（含归属混用/非high置信）都算失败')
    sp.add_argument('--duet', action='store_true', help='允许一句里出现多人归属（合唱/联动）')
    sp.add_argument('--json', action='store_true')
    sp.set_defaults(func=cmd_audit)
    sp = sub.add_parser('rhyme', help='按十三辙列出可用词尾')
    sp.add_argument('--people', default=''); sp.add_argument('--safe-only', action='store_true')
    sp.add_argument('--brief', default=''); sp.add_argument('--group', default='')
    sp.set_defaults(func=cmd_rhyme)
    a = ap.parse_args()
    a.people = [p.strip() for p in a.people.split(',') if p.strip()] if hasattr(a, 'people') and a.people else []
    doc = md.load()
    sys.exit(a.func(a, doc) or 0)


if __name__ == '__main__':
    main()
