# -*- coding: utf-8 -*-
"""科技指数「水下期」统计：从历史高点回撤>=thr 起，到重新收复该高点止"""
import urllib.request, ssl, json, os, statistics as st

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
UA = {'User-Agent': 'Mozilla/5.0'}

INDICES = [
    ('sz399006', '创业板指', 2010),
    ('sh000993', '全指信息', 2012),
    ('sh000688', '科创50', 2019),
    ('us.IXIC', '纳斯达克', 2007),
]


def fetch(sym, cnt=500):
    u = f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={sym},month,,,{cnt},qfq'
    r = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30, context=ctx).read().decode())
    d = r['data'][sym]
    k = d.get('month') or d.get('qfqmonth')
    # 字段序：日期,开,收,高,低,量
    return [{'d': x[0], 'o': float(x[1]), 'c': float(x[2]), 'h': float(x[3]), 'l': float(x[4])} for x in k]


def underwater(rows, thr=0.20):
    """返回不重叠的水下期 [(peak_i, trough_i, recover_i|None)]"""
    eps = []
    i = 0
    n = len(rows)
    while i < n:
        # 从 i 起找该段内最高点作为峰
        peak_i = i
        j = i
        # 先推进到出现 20% 回撤为止，同时记录过程中最高点
        started = False
        while j < n:
            if rows[j]['c'] > rows[peak_i]['c']:
                peak_i = j
            if rows[j]['c'] <= rows[peak_i]['c'] * (1 - thr):
                started = True
                break
            j += 1
        if not started:
            break
        # 从 j 起找最低点
        trough_i = j
        k = j
        recover_i = None
        pk = rows[peak_i]['c']
        while k < n:
            if rows[k]['c'] < rows[trough_i]['c']:
                trough_i = k
            if rows[k]['c'] >= pk:
                recover_i = k
                break
            k += 1
        eps.append((peak_i, trough_i, recover_i))
        i = recover_i + 1 if recover_i is not None else n
    return eps


print('=' * 108)
allrecs = []
for sym, name, _ in INDICES:
    rows = fetch(sym)
    eps = underwater(rows)
    print(f'\n### {name}（{rows[0]["d"][:7]} 起，{len(rows)} 个月，回撤阈值20%，数据源腾讯月线前复权）')
    print(f"{'历史高点':<12}{'低点':<12}{'收复月':<12}{'峰':>9}{'谷':>9}{'回撤%':>8}{'下跌月':>7}{'修复月':>7}{'合计月':>7}")
    for pi, ti, ri in eps:
        pk, tr = rows[pi]['c'], rows[ti]['c']
        dd = (tr / pk - 1) * 100
        downm = ti - pi
        upm = (ri - ti) if ri is not None else None
        tot = (ri - pi) if ri is not None else None
        print(f"{rows[pi]['d'][:7]:<12}{rows[ti]['d'][:7]:<12}{(rows[ri]['d'][:7] if ri is not None else '未收复'):<12}"
              f"{pk:>9.0f}{tr:>9.0f}{dd:>8.1f}{downm:>7}{(upm if upm is not None else '-'):>7}{(tot if tot is not None else '-'):>7}")
        allrecs.append({'idx': name, 'peak': rows[pi]['d'][:7], 'trough': rows[ti]['d'][:7],
                        'rec': rows[ri]['d'][:7] if ri is not None else None,
                        'dd': dd, 'down': downm, 'up': upm, 'tot': tot})

# 手工补充：纳斯达克 2000 互联网泡沫（腾讯月线自 2007 起，无此前数据）
allrecs.append({'idx': '纳斯达克', 'peak': '2000-03', 'trough': '2002-10', 'rec': '2015-04',
                'dd': -77.9, 'down': 31, 'up': 150, 'tot': 181, 'note': '手工补录史实'})

print('\n' + '=' * 108)
print('### 按回撤深度分档（含纳指2000泡沫）')


def bucket(dd):
    if dd > -25: return 'A 浅回撤 20-25%'
    if dd > -40: return 'B 中回撤 25-40%'
    if dd > -55: return 'C 深回撤 40-55%'
    return 'D 极端 >55%'


groups = {}
for r in allrecs:
    groups.setdefault(bucket(r['dd']), []).append(r)

for k in sorted(groups):
    v = groups[k]
    done = [x for x in v if x['tot'] is not None]
    print(f'\n{k}   n={len(v)}（已收复 {len(done)}）')
    for x in sorted(v, key=lambda y: y['peak']):
        rec = x['rec'] or '未收复'
        tot = f"{x['tot']}月" if x['tot'] is not None else '-'
        print(f"   {x['idx']:<7} {x['peak']}→{x['trough']}  {x['dd']:>6.1f}%  下跌{x['down']:>3}月  修复{(str(x['up'])+'月') if x['up'] is not None else '-':>6}  合计{tot:>7}")
    if done:
        print(f"   ==> 合计中位 {st.median([x['tot'] for x in done]):.0f} 月 | 下跌中位 {st.median([x['down'] for x in done]):.0f} 月 | 修复中位 {st.median([x['up'] for x in done]):.0f} 月")

os.makedirs('out', exist_ok=True)
json.dump(allrecs, open('out/tech_underwater.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n落盘 out/tech_underwater.json')