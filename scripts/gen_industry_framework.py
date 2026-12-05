# -*- coding: utf-8 -*-
"""
重写 A股行业周期分析.html 的 01/02/03 章：
01 行业地图（介绍 / 规模 / 近10年利润 / 赚钱效率）
02 周期判别（分类 / 位置 / 波动幅度）
03 投资落点
数据全部来自项目已有 CSV，脚本自动生成。
"""
import csv,json,collections,math,os

BASE='/Users/openclaw002/projects/stock-value-research'
OUT=f'{BASE}/A股行业周期分析.html'

# ---------------- 数据 ----------------
SER=collections.defaultdict(dict)          # 行业 → 年份 → 利润(亿)
for r in csv.DictReader(open(f'{BASE}/data/申万行业利润_20年序列.csv',encoding='utf-8')):
    if r['net_profit_yi']: SER[r['industry']][int(r['year'])]=float(r['net_profit_yi'])
INTRO={r['industry']:r for r in csv.DictReader(open(f'{BASE}/data/行业介绍.csv',encoding='utf-8'))}
CYC={r['sector']:r for r in csv.DictReader(open(f'{BASE}/data/行业周期位置_全行业.csv',encoding='utf-8'))}
VAL={r['sector']:r for r in csv.DictReader(open(f'{BASE}/data/sw_industry_valuation_percentile.csv',encoding='utf-8'))}
# 行业估值长表（PE/PB/股息率的 10 年分位）
IVL=collections.defaultdict(dict)
for r in csv.DictReader(open(f'{BASE}/data/industry_valuation_long.csv',encoding='utf-8')):
    if r['value']: IVL[r['industry']][r['indicator']]=(float(r['value']),float(r['pct_10y']) if r['pct_10y'] else None)

ORDER=sorted(SER,key=lambda i:-(SER[i].get(2025) or SER[i].get(2024) or 0))

# 个股筛选数据（建筑装饰 / 食品饮料 / 公用事业），2026-12-04 估值 + 2025 年报
STOCKS=[]
for r in csv.DictReader(open(f'{BASE}/data/建筑装饰_个股筛选.csv',encoding='utf-8')):
    STOCKS.append(dict(sector='建筑装饰',name=r['name'],code=r['code'],mc=float(r['mc']),
        pe=float(r['pe']),pb=float(r['pb']),dy=float(r['dy']),yoy=float(r['np25']),
        debt=float(r['debt']),roe8=float(r['roe8']),verdict=r['result'],
        why='破净+高股息，利润仍在跌但没崩' if r['result']=='通过' else r['fails']))
for r in csv.DictReader(open(f'{BASE}/data/食品饮料公用事业_个股筛选.csv',encoding='utf-8-sig')):
    roe8=float(r['roe_avg_8y']) if r['roe_avg_8y'] else None
    dy=float(r['div_yield']) if r['div_yield'] else None
    STOCKS.append(dict(sector=r['sector'],name=r['name'],code=r['code'],mc=float(r['mktcap_yi']),
        pe=float(r['pe_ttm']),pb=float(r['pb']),dy=dy,yoy=float(r['profit_yoy_2025']),
        debt=float(r['debt_ratio']),roe8=roe8,verdict=r['verdict'],
        why='通过硬门槛' if r['verdict']=='通过' else r['reject_reason'],
        note=r['note']))
SEC_ORDER=['建筑装饰','食品饮料','公用事业']

import json as _json
BUFFETT=_json.load(open(f'{BASE}/data/巴菲特四指标_个股.json',encoding='utf-8'))['rows']
BUFFETT_BY_NAME={r['name']:r for r in BUFFETT}
DIVFIN=_json.load(open(f'{BASE}/data/个股_分红融资比.json',encoding='utf-8'))['rows']
DIVFIN_BY_NAME={r['name']:r for r in DIVFIN}
# ROE 波动率（变异系数 CV＝8年ROE标准差 ÷ 8年均值），第五硬条件：≤0.30 保留
CV_LIMIT=0.30
ROE_CV={}
for _f in ('建筑装饰_个股筛选.json','食品饮料公用事业_个股筛选.json'):
    for _r in _json.load(open(f'{BASE}/data/{_f}',encoding='utf-8'))['rows']:
        _s=[v for v in (_r.get('roe_series_2018_2025') or []) if isinstance(v,(int,float))]
        if len(_s)<5: continue
        _m=sum(_s)/len(_s)
        if _m<=0: continue
        ROE_CV[_r['name']]=math.sqrt(sum((v-_m)**2 for v in _s)/len(_s))/abs(_m)
for _x in STOCKS: _x['roe_cv']=ROE_CV.get(_x['name'])
# 申万二级行业归属与相对行业超额（2025年报）：公司利润同比 − 二级行业利润同比
BOARD={r['name']:r for r in _json.load(open(f'{BASE}/data/个股_二级行业归属.json',encoding='utf-8'))['rows']}
for _x in STOCKS:
    _b=BOARD.get(_x['name'],{})
    _x['board']=_b.get('board')
    _x['board_yoy']=_b.get('board_yoy_2025')
    _x['excess']=_b.get('excess_pct')
# 10年PE/PB历史分位（Wind，截至2026-12-04），替代原绝对值估值门槛
VALPCT={r['name']:r for r in _json.load(open(f'{BASE}/data/个股_估值历史分位.json',encoding='utf-8'))['rows']}
for _x in STOCKS:
    _p=VALPCT.get(_x['name'])
    _x['pe_pct']=_p['pe_pct_10y'] if _p else None
    _x['pb_pct']=_p['pb_pct_10y'] if _p else None
    _x['val_n']=min(_p['pe_n'],_p['pb_n']) if _p else 0
# 分红融资比（8年累计分红÷8年累计融资）：绿≥1、橙0.5~1、红<0.5
for _x in STOCKS:
    _d=DIVFIN_BY_NAME.get(_x['name'],{})
    _x['divfin']=_d.get('ratio')
# 前景观察：2020→2025 营业总收入5年复合增速。只展示、不参与最终建议判定——
# 成长快≠便宜、也不代表能买；异常样本在数据文件中显式标注
REVG={r['name']:r for r in _json.load(open(f'{BASE}/data/个股_营收增长.json',encoding='utf-8'))['rows']}
for _x in STOCKS:
    _r=REVG.get(_x['name'],{})
    _x['rev_cagr']=_r.get('cagr_5y')
    _x['rev_flag']=_r.get('flag','')
# 量价差（2025销量增速−2025收入增速）：只展示不参与判定。
# 负值=收入增速快于销量(提价/结构升级)绿；0~5pct橙；>5pct红(以价换量/结构下沉)。
VP={r['name']:r for r in _json.load(open(f'{BASE}/data/个股_量价差.json',encoding='utf-8'))['rows']}
for _x in STOCKS:
    _v=VP.get(_x['name'],{})
    _x['vol_gap']=_v.get('gap')
    _x['vol_scope']=_v.get('scope','')
    _x['vol_flag']=_v.get('flag','')
    _x['vol_status']=_v.get('status','na')
# 商业模式两指标（只展示不判定）：资本开支/营收%、经营现金流/净利润倍
MODEL={r['name']:r for r in _json.load(open(f'{BASE}/data/个股_商业模式.json',encoding='utf-8'))['rows']}
for _x in STOCKS:
    _m=MODEL.get(_x['name'],{})
    _x['capex_rev']=_m.get('capex_rev')
    _x['ocf_np']=_m.get('ocf_np')
    _x['model_flag']=_m.get('flag','')

PALETTE=['#1b3a5c','#b91c1c','#15803d','#b45309','#6d28d9','#0e7490','#be185d','#4d7c0f','#a16207','#334155',
         '#0369a1','#7c2d12','#065f46','#854d0e','#4c1d95','#155e75','#9d174d','#3f6212','#78350f','#1e293b',
         '#7e22ce','#0f766e','#be123c','#4d7c0f','#a21caf','#1d4ed8','#c2410c','#059669','#9333ea','#0891b2','#65a30d']

def y25(ind):
    d=SER[ind]; return d.get(2025) or d.get(2024) or 0

# ---------------- 图1：规模分布 ----------------
def chart_scale():
    """31 个行业 2025 年利润规模分布（横向条形）"""
    W,H=1000,31*22+90; L,R,T,B=110,110,28,52
    data=sorted([(i,y25(i)) for i in ORDER],key=lambda x:-x[1])
    mx=max(v for _,v in data)*1.02
    def X(v): return L+(W-L-R)*v/mx
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(6):
        x=L+(W-L-R)*k/5; v=mx*k/5
        out.append(f'<line x1="{x:.1f}" y1="{T-6}" x2="{x:.1f}" y2="{H-B}" stroke="#f4f6f9"/>')
        lab=f'{v:,.0f}' if v<10000 else f'{v/10000:.1f}万亿'
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{lab}</text>')
    for i,(ind,v) in enumerate(data):
        y=T+i*22+3; bh=15
        cls=CYC.get(ind,{}).get('cycle_class','')
        col='#b91c1c' if 'PPI' in cls else ('#15803d' if 'CPI' in cls else ('#1b3a5c' if '金融' in cls else '#8c99a6'))
        w=max(X(v)-L,1)
        out.append(f'<text x="{L-10}" y="{y+bh*0.76:.1f}" text-anchor="end" font-size="11" fill="#12181f">{ind}</text>')
        out.append(f'<rect x="{L}" y="{y}" width="{w:.1f}" height="{bh}" fill="{col}" rx="2" opacity=".88"/>')
        out.append(f'<text x="{L+w+8:.1f}" y="{y+bh*0.76:.1f}" font-size="10" fill="#6b7885">{v:,.0f}亿</text>')
    out.append(f'<text x="{L+8}" y="{H-30}" font-size="9.5" fill="#9aa5b1">2025 年归母净利润（亿元）。颜色＝周期属性：<tspan fill="#b91c1c">红</tspan> 顺 PPI、<tspan fill="#15803d">绿</tspan> 顺 CPI、<tspan fill="#1b3a5c">深蓝</tspan> 顺金融周期、灰＝与周期基本无关。</text>')
    out.append(f'<text x="{L+8}" y="{H-14}" font-size="9.5" fill="#9aa5b1">注意：一个行业可能同时顺多个周期（如汽车顺 PPI＋CPI＋金融），此处按优先级着色。</text>')
    out.append('</svg>')
    return ''.join(out)

# ---------------- 图2：近 10 年利润走势（按规模分 6 组） ----------------
def build_groups(nmax=6, ratio=6.0):
    gs=[];cur=[]
    for x in ORDER:
        trial=cur+[x]
        vs=[y25(t) for t in trial]
        if cur and (len(trial)>nmax or max(vs)/max(min(vs),1)>ratio):
            gs.append(cur);cur=[x]
        else: cur=trial
    if cur: gs.append(cur)
    return gs
GROUPS=build_groups()

def chart_group(g):
    """组内多行业利润曲线（绝对金额）"""
    W,H=1000,430; L,R,T,B=70,140,30,92
    yrs=list(range(2016,2027))
    allv=[SER[i].get(y) for i in g for y in yrs if SER[i].get(y) is not None]
    hi=max(allv)*1.06; lo=min(min(allv),0)
    if lo<0: lo=lo/3
    rng=(hi-lo) or 1
    def X(i): return L+(W-L-R)*i/(len(yrs)-1)
    def Y(v): return T+(H-T-B)*(1-(v-lo)/rng)
    def fmt(v):
        if abs(v)>=10000: return f'{v/10000:.1f}万亿'
        return f'{v:,.0f}'
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(6):
        y=T+(H-T-B)*k/5; v=hi-rng*k/5
        out.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#eef1f5"/>')
        out.append(f'<text x="{L-8}" y="{y+4:.1f}" text-anchor="end" font-size="10.5" fill="#6b7885">{fmt(v)}</text>')
    if lo<0:
        yz=Y(0)
        out.append(f'<line x1="{L}" y1="{yz:.1f}" x2="{W-R}" y2="{yz:.1f}" stroke="#c8d0d8" stroke-width="1.1"/>')
    for k,ind in enumerate(g):
        col=PALETTE[k%len(PALETTE)]
        vs=[SER[ind].get(y) for y in yrs]
        segs=[];cur2=[]
        for i,v in enumerate(vs):
            if v is None:
                if cur2: segs.append(cur2);cur2=[]
            else: cur2.append(f'{X(i):.1f},{Y(v):.1f}')
        if cur2: segs.append(cur2)
        for sg in segs:
            out.append(f'<polyline points="{" ".join(sg)}" fill="none" stroke="{col}" stroke-width="2.2" stroke-linejoin="round"/>')
        last=None
        for i in range(len(vs)-1,-1,-1):
            if vs[i] is not None: last=i; break
        if last is not None:
            out.append(f'<circle cx="{X(last):.1f}" cy="{Y(vs[last]):.1f}" r="3.4" fill="{col}"/>')
    for i,y in enumerate(yrs):
        if y%2==0 or y==2026:
            out.append(f'<text x="{X(i):.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10.5" fill="#9aa5b1">{y}</text>')
    lx=W-R+8; ly=T+4
    for k,ind in enumerate(g):
        col=PALETTE[k%len(PALETTE)]
        d=SER[ind]; v25=d.get(2025); v26=d.get(2026); v16=d.get(2016)
        out.append(f'<line x1="{lx}" y1="{ly-4}" x2="{lx+16}" y2="{ly-4}" stroke="{col}" stroke-width="2.4"/>')
        out.append(f'<text x="{lx+21}" y="{ly}" font-size="11" fill="#12181f">{ind}</text>')
        ch=(v26/v25-1)*100 if v25 and v26 else None
        c='#b91c1c' if (ch is not None and ch<0) else '#15803d'
        out.append(f'<text x="{lx+21}" y="{ly+13}" font-size="9.5" fill="#6b7885">2025 {v25:,.0f}亿</text>')
        if ch is not None:
            out.append(f'<text x="{lx+21}" y="{ly+26}" font-size="9.5" fill="{c}">2026 {v26:,.0f}亿 {ch:+.0f}%</text>')
        ly+=42
    out.append(f'<text x="{L+8}" y="{H-B+40}" font-size="9.5" fill="#9aa5b1">纵轴＝归母净利润（亿元）；不同颜色＝不同行业。2026 为截至 12-04 的 TTM 滚动口径，非全年。</text>')
    out.append(f'<text x="{L+8}" y="{H-B+56}" font-size="9.5" fill="#9aa5b1">分组原则：组内各行业 2025 年利润相差不超过 6 倍、最多 6 个行业，保证曲线高度可直接横向比较。</text>')
    out.append('</svg>')
    return ''.join(out)

# ---------------- 图3：赚钱效率（利润 ÷ 市值） ----------------
def chart_roe():
    """行业利润/市值（ROE 代理）排序条形图"""
    W,H=1000,31*22+96; L,R,T,B=120,120,28,58
    # 行业总市值：其下所有二级板块 2026 年市值加总
    MC={}
    for r in csv.DictReader(open(f'{BASE}/data/东财行业估值历史_年度.csv',encoding='utf-8')):
        if r['year']=='2026':
            MC[r['board_name']]=float(r['total_mc_yi'])
    # 申万一级 → 其下二级板块市值合计
    import re
    src=open(f'{BASE}/scripts/build_sw_industry_mapping.py',encoding='utf-8').read()
    m=re.search(r'MAP\s*=\s*\{(.*?)\n\}',src,re.S)
    pairs=re.findall(r"'([^']+)':\s*\[([^\]]*)\]",m.group(1))
    sw2east={}
    for k,v in pairs:
        sw2east[k]=re.findall(r"'([^']+)'",v)
    rows=[]
    for ind in ORDER:
        subs=sw2east.get(ind,[])
        mc=sum(MC.get(b,0) for b in subs)
        p=SER[ind].get(2026) or SER[ind].get(2025) or 0
        rows.append((ind,p,mc,(p/mc*100) if mc>0 else None))
    rows.sort(key=lambda x:-(x[3] or 0))
    mx=max((r[3] for r in rows if r[3] is not None),default=1)*1.08
    def X(v): return L+(W-L-R)*v/mx
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(6):
        x=L+(W-L-R)*k/5; v=mx*k/5
        out.append(f'<line x1="{x:.1f}" y1="{T-6}" x2="{x:.1f}" y2="{H-B}" stroke="#f4f6f9"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{v:.1f}%</text>')
    out.append(f'<text x="{L+(W-L-R)/2:.1f}" y="{H-B+32:.1f}" text-anchor="middle" font-size="10.5" fill="#6b7885">行业利润 ÷ 行业总市值（2026 年，%）</text>')
    for i,(ind,p,mc,r) in enumerate(rows):
        y=T+i*22+3; bh=15
        if r is None:
            out.append(f'<text x="{L-10}" y="{y+bh*0.76:.1f}" text-anchor="end" font-size="11" fill="#8c99a6">{ind}</text>')
            continue
        w=max(X(r)-L,1)
        col='#b91c1c' if r>=12 else ('#15803d' if r<4 else '#1b3a5c')
        out.append(f'<text x="{L-10}" y="{y+bh*0.76:.1f}" text-anchor="end" font-size="11" fill="#12181f">{ind}</text>')
        out.append(f'<rect x="{L}" y="{y}" width="{w:.1f}" height="{bh}" fill="{col}" rx="2" opacity=".88"/>')
        out.append(f'<text x="{L+w+8:.1f}" y="{y+bh*0.76:.1f}" font-size="10" fill="#6b7885">{r:.1f}%</text>')
    out.append(f'<text x="{L+8}" y="{H-26}" font-size="9.5" fill="#9aa5b1">这是行业整体的"赚钱效率"：1 元的市值一年赚多少利润。红色≥12%、绿色&lt;4%。市值按东方财富板块 2026 年总市值，</text>')
    out.append(f'<text x="{L+8}" y="{H-10}" font-size="9.5" fill="#9aa5b1">行业利润按其下所有二级板块加总，两边口径一致。</text>')
    out.append('</svg>')
    return ''.join(out)

# ---------------- 图4：利润波动幅度 ----------------
def chart_amplitude():
    """周期强度：利润增速标准差（主）+ 峰谷倍数（辅）"""
    import statistics
    W,H=1000,31*22+96; L,R,T,B=120,150,28,62
    rows=[]
    for ind in ORDER:
        d=SER[ind]
        ys=sorted(y for y in d if y>=2016)
        vs=[d[y] for y in ys]
        gr=[(vs[i]/vs[i-1]-1)*100 for i in range(1,len(vs)) if vs[i-1]>0]
        sd=statistics.pstdev(gr) if len(gr)>2 else 0
        hi=max(vs); lo=min(vs)
        ratio=(hi/lo) if lo>0 else None
        rows.append((ind,sd,ratio))
    rows.sort(key=lambda x:-x[1])
    mx=max(r[1] for r in rows)*1.08
    def X(v): return L+(W-L-R)*v/mx
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(6):
        x=L+(W-L-R)*k/5; v=mx*k/5
        out.append(f'<line x1="{x:.1f}" y1="{T-6}" x2="{x:.1f}" y2="{H-B}" stroke="#f4f6f9"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{v:.0f}%</text>')
    out.append(f'<text x="{L+(W-L-R)/2:.1f}" y="{H-B+34:.1f}" text-anchor="middle" font-size="10.5" fill="#6b7885">近 10 年利润同比增速的标准差（%）→ 越大＝利润越颠</text>')
    for i,(ind,sd,ratio) in enumerate(rows):
        y=T+i*22+3; bh=15
        w=max(X(sd)-L,1)
        col='#b91c1c' if sd>=50 else ('#d97706' if sd>=25 else '#15803d')
        out.append(f'<text x="{L-10}" y="{y+bh*0.76:.1f}" text-anchor="end" font-size="11" fill="#12181f">{ind}</text>')
        out.append(f'<rect x="{L}" y="{y}" width="{w:.1f}" height="{bh}" fill="{col}" rx="2" opacity=".88"/>')
        rt=f'{ratio:.1f}x' if ratio else '谷值≤0'
        out.append(f'<text x="{L+w+8:.1f}" y="{y+bh*0.76:.1f}" font-size="10" fill="#6b7885">{sd:.0f}% · 峰谷 {rt}</text>')
    out.append(f'<text x="{L+8}" y="{H-34}" font-size="9.5" fill="#9aa5b1">条形＝同比增速标准差；红色≥50%（强周期）、橙 25%~50%（中周期）、绿&lt;25%（弱周期/非周期）。右侧「峰谷」＝20 年最高利润 ÷ 最低利润。</text>')
    out.append(f'<text x="{L+8}" y="{H-18}" font-size="9.5" fill="#9aa5b1">用标准差而不是「峰值−谷值」÷峰值：后者在谷值接近 0 时必然趋近 100%，31 个行业会挤在 39%~93% 区间分不出高低。</text>')
    out.append('</svg>')
    return ''.join(out)

# ---------------- 图5：周期位置矩阵 ----------------
def chart_matrix():
    """四象限散点：只标注关键行业，其余靠下方四象限清单"""
    W,H=1000,470; L,R,T,B=70,160,30,86
    pts=[]
    for ind in ORDER:
        d=SER[ind]
        if not d: continue
        ys=sorted(d); vs=[d[y] for y in ys]
        hi=max(vs); lo=min(vs)
        cur=d.get(2026) or d.get(2025) or 0
        if hi<=lo: continue
        pos=(cur-lo)/(hi-lo)*100
        import statistics as _st
        _ys=sorted(y for y in d if y>=2016); _vs=[d[y] for y in _ys]
        _gr=[(_vs[i]/_vs[i-1]-1)*100 for i in range(1,len(_vs)) if _vs[i-1]>0]
        amp=_st.pstdev(_gr) if len(_gr)>2 else 0
        v=VAL.get(ind,{})
        if not v.get('ttm_pe_pct'): continue
        pts.append((ind,pos,float(v['ttm_pe_pct']),amp))
    if not pts: return ''
    def X(v):
        W0=(W-L-R)
        if v<=60: return L+W0*0.55*(v/60)
        return L+W0*0.55+W0*0.45*((v-60)/40)
    def Y(v): return T+(H-T-B)*(1-v/100)
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for v in [0,20,40,60,70,80,90,100]:
        x=X(v)
        out.append(f'<line x1="{x:.1f}" y1="{T}" x2="{x:.1f}" y2="{H-B}" stroke="#f4f6f9"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{v}</text>')
    for k in range(6):
        y=T+(H-T-B)*k/5
        out.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#f4f6f9"/>')
        out.append(f'<text x="{L-8}" y="{y+4:.1f}" text-anchor="end" font-size="10" fill="#9aa5b1">{100-k*20}</text>')
    out.append(f'<text x="{L+(W-L-R)/2:.1f}" y="{H-B+34:.1f}" text-anchor="middle" font-size="10.5" fill="#6b7885">利润在 20 年区间的位置（%）→ 越右＝利润越接近历史高点</text>')
    out.append(f'<text x="{L-46}" y="{T+(H-T-B)/2:.1f}" transform="rotate(-90 {L-46},{T+(H-T-B)/2:.1f})" text-anchor="middle" font-size="10.5" fill="#6b7885">PE 历史分位（%）→ 越上＝估值越贵</text>')
    out.append(f'<line x1="{X(50):.1f}" y1="{T}" x2="{X(50):.1f}" y2="{H-B}" stroke="#d8dee6" stroke-width="1.2" stroke-dasharray="5 4"/>')
    out.append(f'<line x1="{L}" y1="{Y(50):.1f}" x2="{W-R}" y2="{Y(50):.1f}" stroke="#d8dee6" stroke-width="1.2" stroke-dasharray="5 4"/>')
    for lab,tx,ty in [('左上 利润低·估值贵',12,12),('右上 利润高·估值贵',90,12),
                      ('左下 利润低·估值便宜',12,95),('右下 利润高·估值便宜',90,95)]:
        out.append(f'<text x="{X(tx):.1f}" y="{Y(ty):.1f}" text-anchor="middle" font-size="10" fill="#b8c0c9">{lab}</text>')
    # 只标关键行业（本次讨论过、有明确结论的）
    KEY={'有色金属','房地产','电力设备','环保','医药生物','钢铁','建筑材料','银行','基础化工',
         '石油石化','家电','食品饮料','通信','计算机','机械设备','电子','非银金融'}
    used=[]
    for ind,pos,pe,amp in sorted(pts,key=lambda x:-x[3]):
        cx=X(pos); cy=Y(pe)
        rad=5+min(amp,110)/110*8
        cls=CYC.get(ind,{}).get('cycle_class','')
        col='#b91c1c' if 'PPI' in cls else ('#15803d' if 'CPI' in cls else '#1b3a5c')
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="{col}" opacity=".45" stroke="{col}" stroke-width="1.3"/>')
        if ind not in KEY: continue
        placed=None
        for dy in (-14,14,-28,28,-42,42):
            for dx in (0,-42,42,-84,84):
                tx=cx+dx; ty=cy+dy
                if not any(abs(tx-u[0])<38 and abs(ty-u[1])<11 for u in used):
                    placed=(tx,ty); break
            if placed: break
        if placed is None: placed=(cx,cy-14)
        tx,ty=placed
        used.append((tx,ty))
        anch='middle' if abs(tx-cx)<1 else ('end' if tx<cx else 'start')
        out.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anch}" font-size="10" fill="#12181f">{ind}</text>')
    out.append(f'<text x="{L+8}" y="{H-B+54}" font-size="9.5" fill="#9aa5b1">气泡大小＝利润增速标准差（越大越周期）；颜色＝周期属性。为避免标签重叠，只标注 17 个关键行业，完整清单见下方四象限表。</text>')
    out.append(f'<text x="{L+8}" y="{H-B+70}" font-size="9.5" fill="#9aa5b1">PE 分位取申万行业 2026-12-02 快照，虚线为 50% 分界。横轴 60% 之后放大，便于区分"利润接近历史高点"的一批行业。</text>')
    out.append('</svg>')
    return ''.join(out)

def tbl_quadrant():
    """四象限清单表"""
    import statistics as _st
    buckets=collections.defaultdict(list)
    for ind in ORDER:
        d=SER[ind]
        ys=sorted(d); vs=[d[y] for y in ys]
        hi=max(vs); lo=min(vs)
        cur=d.get(2026) or d.get(2025) or 0
        if hi<=lo: continue
        pos=(cur-lo)/(hi-lo)*100
        v=VAL.get(ind,{})
        if not v.get('ttm_pe_pct'): continue
        pe=float(v['ttm_pe_pct'])
        q=('右' if pos>=50 else '左')+('下' if pe>=50 else '上')
        buckets[q].append((ind,pos,pe))
    TITLES={'右上':'利润高 · 估值贵 —— 利润接近历史高点，估值还在低位（最矛盾）',
            '右下':'利润高 · 估值便宜 —— 利润与估值同处高位（最危险）',
            '左上':'利润低 · 估值贵 —— 利润到底但估值没跌到位（最难受）',
            '左下':'利润低 · 估值便宜 —— 按定义的机会区，但需等方向确认'}
    out=['<table><thead><tr><th class="l">象限</th><th class="l">含义</th><th class="l">行业（利润位置 / PE 分位）</th></tr></thead><tbody>']
    for q in ['右上','右下','左上','左下']:
        items=buckets.get(q,[])
        out.append(f'<tr><td class="l"><strong>{q}</strong></td>'
                   f'<td class="l" style="font-size:12px">{TITLES[q]}</td>'
                   f'<td class="l">{"、".join(f"{i}（{p:.0f}%/{pe:.0f}%）" for i,p,pe in sorted(items,key=lambda x:-x[1])) or "—"}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

# ---------------- 表格 ----------------
def tbl_intro():
    """31 个行业介绍表（按产业链分组）"""
    order=[]
    for g in ['上游·资源','上游+中游','上游·农产品','中游·材料','中游·制造','中游·工程',
              '下游·科技','下游·消费','下游·制造','下游·地产','其他·公用','其他·运输','其他·服务','其他·金融','其他·多元']:
        order.append(g)
    out=['<table><thead><tr><th class="l">产业链位置</th><th class="l">行业</th><th class="l">靠什么赚钱</th><th class="l">成本/收入锚在哪</th><th class="l">二级板块</th></tr></thead><tbody>']
    for g in order:
        items=[(i,INTRO[i]) for i in ORDER if INTRO.get(i,{}).get('group')==g]
        if not items: continue
        for k,(ind,r) in enumerate(items):
            out.append(f'<tr><td class="l">{"<strong>"+g+"</strong>" if k==0 else ""}</td>'
                       f'<td class="l"><strong>{ind}</strong></td>'
                       f'<td class="l">{r["how"]}</td>'
                       f'<td class="l">{r["anchor"]}</td>'
                       f'<td class="l" style="color:#6b7885;font-size:12px">{r["subs"]}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

def tbl_cycle():
    """31 个行业周期位置表"""
    out=['<table><thead><tr><th class="l">行业</th><th class="l">周期属性</th><th class="l">当前阶段</th>'
         '<th>周期强度</th><th>PE 分位</th><th>PB 分位</th><th class="l">结论</th></tr></thead><tbody>']
    # 按阶段排序：底部/待确认 → 上行 → 平稳 → 高位/下行
    def rank(ind):
        ph=CYC.get(ind,{}).get('phase','')
        if '底部' in ph or '低位' in ph: return 0
        if '上行' in ph: return 1
        if '平稳' in ph or '稳态' in ph: return 2
        if '下行' in ph or '回落' in ph or '偏高' in ph: return 3
        return 4
    for ind in sorted(ORDER,key=lambda i:(rank(i),-y25(i))):
        d=SER[ind]
        ys=sorted(d); vs=[d[y] for y in ys]
        hi=max(vs); lo=min(vs)
        import statistics as _st
        _ys=sorted(y for y in d if y>=2016); _vs=[d[y] for y in _ys]
        _gr=[(_vs[i]/_vs[i-1]-1)*100 for i in range(1,len(_vs)) if _vs[i-1]>0]
        amp=_st.pstdev(_gr) if len(_gr)>2 else 0
        c=CYC.get(ind,{})
        v=VAL.get(ind,{})
        cls=c.get('cycle_class','')
        cls_disp=cls.replace('、',' / ') if cls else '—'
        pe=v.get('ttm_pe_pct',''); pb=v.get('pb_pct','')
        ph=c.get('phase','')
        pc='#15803d' if any(k in ph for k in ('底部','景气上行')) else ('#b91c1c' if any(k in ph for k in ('高位','下行','深度','偏高')) else '#12181f')
        out.append(f'<tr><td class="l"><strong>{ind}</strong></td>'
                   f'<td class="l" style="font-size:12px">{cls_disp}</td>'
                   f'<td class="l" style="color:{pc};font-weight:600">{ph}</td>'
                   f'<td>{amp:.0f}%</td><td>{pe}</td><td>{pb}</td>'
                   f'<td class="l">{c.get("verdict","")}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

def tbl_landing():
    """投资落点表"""
    rows=[]
    for ind in ORDER:
        d=SER[ind]
        ys=sorted(d); vs=[d[y] for y in ys]
        hi=max(vs); lo=min(vs)
        cur=d.get(2026) or d.get(2025) or 0
        import statistics as _st
        _ys=sorted(y for y in d if y>=2016); _vs=[d[y] for y in _ys]
        _gr=[(_vs[i]/_vs[i-1]-1)*100 for i in range(1,len(_vs)) if _vs[i-1]>0]
        amp=_st.pstdev(_gr) if len(_gr)>2 else 0
        pos=(cur-lo)/(hi-lo)*100 if hi>lo else 50
        c=CYC.get(ind,{})
        ph=c.get('phase','')
        v=VAL.get(ind,{})
        pe=float(v['ttm_pe_pct']) if v.get('ttm_pe_pct') else None
        pb=float(v['pb_pct']) if v.get('pb_pct') else None
        # 判断
        # 判定优先级：体量 → 阶段 → 估值
        if '体量过小' in ph or (y25(ind)<30):
            bucket='D-略过'; reason='利润体量过小，不影响组合'
        elif any(k in ph for k in ('高位','偏高','回落')):
            # 利润在高位：估值也高 → 危险；估值低 → 分歧（可能是机会，要看边际）
            if pe is not None and pe>=60:
                bucket='C-规避'; reason='利润在高位且估值也在高位，分母随时会塌'
            else:
                bucket='B-等待确认'; reason='利润在高位但估值低：市场在定价利润回落，需等价格验证'
        elif any(k in ph for k in ('深度下行','盈利下行中')):
            bucket='C-规避'; reason='盈利仍在下行，未见边际改善'
        elif '上行' in ph:
            pbv=float(v['pb_pct']) if v.get('pb_pct') else None
            if pe is not None and pe<40 and (pbv is None or pbv<60):
                bucket='A-重点关注'; reason=f'景气上行 + 估值低分位（PE {pe:.0f}% / PB {pbv:.0f}%）'
            else:
                bucket='B-等待确认'; reason=f'景气上行但估值已不低（PE {pe:.0f}% / PB {pbv:.0f}%），追高性价比下降'
        elif '底部' in ph:
            # 周期底部时 PE 会被低利润撑大，要用 PB 辅助判定
            pb=float(v['pb_pct']) if v.get('pb_pct') else None
            pe_low = pe is not None and pe<30
            pb_low = pb is not None and pb<35
            if pe_low and pb_low:
                bucket='A-重点关注'; reason=f'周期底部特征 + 估值双低（PE {pe:.0f}% / PB {pb:.0f}%）'
            elif pb_low:
                bucket='A-重点关注'; reason=f'周期底部特征 + PB 低分位 {pb:.0f}%（PE {pe:.0f}% 因低利润被撑大）'
            elif pe_low:
                bucket='B-等待确认'; reason=f'底部特征，PE 分位低但 PB 分位 {pb:.0f}% 仍偏高'
            else:
                bucket='B-等待确认'; reason='底部特征但估值未到低位'
        elif any(k in ph for k in ('稳态','平稳','稳定')):
            if pe is not None and pe>=85:
                bucket='C-规避'; reason='盈利稳但估值已到极端高分位，性价比差'
            else:
                bucket='B-持有'; reason='盈利稳定，适合作为底仓'
        else:
            bucket='B-持有'; reason='—'
        rows.append(dict(ind=ind,bucket=bucket,reason=reason,phase=ph,amp=amp,pos=pos,pe=pe,pb=pb,
                         cls=c.get('cycle_class',''),verdict=c.get('verdict','')))
    order={'A-重点关注':0,'B-持有':1,'B-等待确认':2,'C-规避':3,'D-略过':4}
    rows.sort(key=lambda r:(order.get(r['bucket'],9),-y25(r['ind'])))
    out=['<table><thead><tr><th class="l">分组</th><th class="l">行业</th><th class="l">周期属性</th><th class="l">当前阶段</th>'
         '<th>利润位置</th><th>PE 分位</th><th class="l">为什么</th></tr></thead><tbody>']
    for r in rows:
        bc={'A-重点关注':'#15803d','B-持有':'#1b3a5c','B-等待确认':'#d97706','C-规避':'#b91c1c','D-略过':'#9aa5b1'}[r['bucket']]
        out.append(f'<tr><td class="l"><span style="color:{bc};font-weight:700">{r["bucket"]}</span></td>'
                   f'<td class="l"><strong>{r["ind"]}</strong></td>'
                   f'<td class="l" style="font-size:12px">{r["cls"].replace("、"," / ") or "—"}</td>'
                   f'<td class="l">{r["phase"]}</td>'
                   f'<td>{float(r["pos"]):.0f}%</td><td>{float(r["pe"]):.0f}%</td>' if r['pe'] is not None else
                   f'<tr><td class="l"><span style="color:{bc};font-weight:700">{r["bucket"]}</span></td>'
                   f'<td class="l"><strong>{r["ind"]}</strong></td>'
                   f'<td class="l" style="font-size:12px">{r["cls"].replace("、"," / ") or "—"}</td>'
                   f'<td class="l">{r["phase"]}</td><td>{float(r["pos"]):.0f}%</td><td>—</td>')
        out.append(f'<td class="l">{r["reason"]}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)


# ---------- 底部筛选 ----------
FINAL=list(csv.DictReader(open(f'{BASE}/data/底部筛选_最终清单.csv',encoding='utf-8')))
for r in FINAL:
    for k in ('pos','y2025','y2026','pe_pct','pb_pct','size_yi','peak','trough','cur'):
        if r.get(k) not in (None,''): r[k]=float(r[k])

def ind_metrics(ind):
    """单个行业的全套指标"""
    d=SER[ind]; ys=sorted(d); vs=[d[y] for y in ys]
    hi=max(vs); lo=min(vs); cur=d.get(2026) or d.get(2025) or 0
    pos=(cur-lo)/(hi-lo)*100 if hi>lo else 50
    y26=(d[2026]/d[2025]-1)*100 if d.get(2025) and d.get(2026) else None
    y25=(d[2025]/d[2024]-1)*100 if d.get(2024) and d.get(2025) else None
    v=VAL.get(ind,{})
    return dict(ind=ind,pos=pos,y25=y25,y26=y26,
      pe=float(v['ttm_pe_pct']) if v.get('ttm_pe_pct') else None,
      pb=float(v['pb_pct']) if v.get('pb_pct') else None,
      peak=hi,trough=lo,cur=cur,size=d.get(2025) or 0,
      peak_year=ys[vs.index(hi)],trough_year=ys[vs.index(lo)],
      phase=CYC.get(ind,{}).get('phase',''),cls=CYC.get(ind,{}).get('cycle_class',''),
      verdict=CYC.get(ind,{}).get('verdict',''),note=CYC.get(ind,{}).get('note',''))

def trend_label(y25,y26):
    if y25 is None or y26 is None: return '—','—'
    ch=y26-y25
    if ch>3: return '收窄','#15803d'
    if ch<-3: return '扩大','#b91c1c'
    return '持平','#d97706'

# ---------- 2.1 利润位置 ----------
def chart_pos():
    """31 个行业的利润位置（当前利润在 20 年区间的位置）"""
    W,H=1000,31*22+96; L,R,T,B=120,150,30,72
    rows=[]
    for ind in ORDER:
        m=ind_metrics(ind)
        rows.append((ind,m['pos'],m))
    rows.sort(key=lambda x:x[1])
    mx=100
    def X(v): return L+(W-L-R)*v/mx
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(6):
        x=L+(W-L-R)*k/5; v=mx*k/5
        out.append(f'<line x1="{x:.1f}" y1="{T-6}" x2="{x:.1f}" y2="{H-B}" stroke="#f4f6f9"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{v:.0f}%</text>')
    out.append(f'<text x="{L+(W-L-R)/2:.1f}" y="{H-B+34:.1f}" text-anchor="middle" font-size="10.5" fill="#6b7885">利润位置＝（当前利润 − 20年谷值）÷（20年峰值 − 谷值）</text>')
    for i,(ind,pos,m) in enumerate(rows):
        y=T+i*22+3; bh=15
        w=max(X(pos)-L,1)
        col='#b91c1c' if pos<=30 else ('#d97706' if pos<=60 else '#15803d')
        out.append(f'<text x="{L-10}" y="{y+bh*0.76:.1f}" text-anchor="end" font-size="11" fill="#12181f">{ind}</text>')
        out.append(f'<rect x="{L}" y="{y}" width="{w:.1f}" height="{bh}" fill="{col}" rx="2" opacity=".88"/>')
        out.append(f'<text x="{L+w+8:.1f}" y="{y+bh*0.76:.1f}" font-size="10" fill="#6b7885">{pos:.0f}% · 谷{m["trough_year"]} 峰{m["peak_year"]}</text>')
    out.append(f'<text x="{L+8}" y="{H-40}" font-size="9.5" fill="#9aa5b1">红色≤30%＝利润在 20 年区间的底部三分之一；橙色 30%~60%＝中段；绿色 &gt;60%＝利润在历史高位。</text>')
    out.append(f'<text x="{L+8}" y="{H-24}" font-size="9.5" fill="#9aa5b1">当前利润用 2026 年（截至 12-04 的 TTM 滚动口径），谷值与峰值取各行业 20 年自身区间。不同行业之间不可比绝对值。</text>')
    out.append('</svg>')
    return ''.join(out)

def tbl_bottom():
    """处在底部的行业名单（位置 ≤60%）"""
    rows=[]
    for ind in ORDER:
        m=ind_metrics(ind)
        if m['pos']<=60: rows.append((ind,m))
    rows.sort(key=lambda x:x[1]['pos'])
    out=['<table><thead><tr><th class="l">行业</th><th>利润位置</th><th>谷值年份</th><th>峰值年份</th>'
         '<th>当前利润（亿）</th><th class="l">周期属性</th><th class="l">阶段结论</th></tr></thead><tbody>']
    for ind,m in rows:
        pc='#b91c1c' if m['pos']<=30 else '#d97706'
        out.append(f'<tr><td class="l"><strong>{ind}</strong></td>'
                   f'<td style="color:{pc};font-weight:700">{m["pos"]:.0f}%</td>'
                   f'<td>{m["trough_year"]}</td><td>{m["peak_year"]}</td>'
                   f'<td>{m["cur"]:,.0f}</td>'
                   f'<td class="l" style="font-size:12px">{m["cls"].replace("、"," / ") or "—"}</td>'
                   f'<td class="l" style="font-size:12px">{m["phase"]}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

# ---------- 3.1 利润方向 ----------
def chart_direction():
    """31 个行业 2026 年利润同比：谁在涨谁在跌"""
    W,H=1000,31*22+96; L,R,T,B=120,140,30,72
    rows=[]
    for ind in ORDER:
        m=ind_metrics(ind)
        if m['y26'] is None: continue
        rows.append((ind,m['y26'],m))
    rows.sort(key=lambda x:x[1])
    lo=min(r[1] for r in rows)*1.15; hi=max(r[1] for r in rows)*1.15
    rng=(hi-lo) or 1
    def X(v): return L+(W-L-R)*(v-lo)/rng
    xz=X(0)
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for v in [lo+(hi-lo)*k/5 for k in range(6)]:
        x=X(v)
        out.append(f'<line x1="{x:.1f}" y1="{T-6}" x2="{x:.1f}" y2="{H-B}" stroke="#f4f6f9"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{v:+.0f}%</text>')
    out.append(f'<line x1="{xz:.1f}" y1="{T-6}" x2="{xz:.1f}" y2="{H-B}" stroke="#c8d0d8" stroke-width="1.2"/>')
    out.append(f'<text x="{L+(W-L-R)/2:.1f}" y="{H-B+34:.1f}" text-anchor="middle" font-size="10.5" fill="#6b7885">2026 年利润同比（%）→ 竖线右侧＝利润在涨，左侧＝在跌</text>')
    for i,(ind,y26,m) in enumerate(rows):
        y=T+i*22+3; bh=15
        x1=X(y26); w=xz-x1
        col='#15803d' if y26>0 else '#b91c1c'
        out.append(f'<text x="{L-10}" y="{y+bh*0.76:.1f}" text-anchor="end" font-size="11" fill="#12181f">{ind}</text>')
        out.append(f'<rect x="{x1:.1f}" y="{y}" width="{max(w,1):.1f}" height="{bh}" fill="{col}" rx="2" opacity=".88"/>')
        out.append(f'<text x="{L-118}" y="{y+bh*0.76:.1f}" text-anchor="end" font-size="10" fill="{col}">{y26:+.1f}%</text>')
    out.append(f'<text x="{L+8}" y="{H-40}" font-size="9.5" fill="#9aa5b1">绿色＝利润在涨，红色＝利润在跌。2026 为截至 12-04 的 TTM 滚动口径，非全年。</text>')
    out.append(f'<text x="{L+8}" y="{H-24}" font-size="9.5" fill="#9aa5b1">这一节只回答"方向"，不回答"跌到哪"——那是 2.1 节的事。</text>')
    out.append('</svg>')
    return ''.join(out)

# ---------- 3.2 降幅方向 ----------
def chart_trend():
    """降幅收窄还是扩大：拐点信号"""
    W,H=1000,31*22+100; L,R,T,B=210,150,30,76
    rows=[]
    for ind in ORDER:
        m=ind_metrics(ind)
        if m['y25'] is None or m['y26'] is None: continue
        if m['y26']>=0: continue      # 只看还在跌的
        ch=m['y26']-m['y25']
        rows.append((ind,ch,m))
    rows.sort(key=lambda x:-x[1])
    lo=min(r[1] for r in rows)*1.15; hi=max(r[1] for r in rows)*1.15
    rng=(hi-lo) or 1
    def X(v): return L+(W-L-R)*(v-lo)/rng
    xz=X(0)
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for v in [lo+(hi-lo)*k/5 for k in range(6)]:
        x=X(v)
        out.append(f'<line x1="{x:.1f}" y1="{T-6}" x2="{x:.1f}" y2="{H-B}" stroke="#f4f6f9"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{v:+.0f}pct</text>')
    out.append(f'<line x1="{xz:.1f}" y1="{T-6}" x2="{xz:.1f}" y2="{H-B}" stroke="#c8d0d8" stroke-width="1.2"/>')
    out.append(f'<text x="{L+(W-L-R)/2:.1f}" y="{H-B+34:.1f}" text-anchor="middle" font-size="10.5" fill="#6b7885">降幅变化＝2026 同比 − 2025 同比（pct）→ 竖线右侧＝降幅在收窄</text>')
    for i,(ind,ch,m) in enumerate(rows):
        y=T+i*22+3; bh=15
        x1=X(ch); w=xz-x1
        lab,col=trend_label(m['y25'],m['y26'])
        out.append(f'<text x="118" y="{y+bh*0.76:.1f}" text-anchor="middle" font-size="11" fill="#12181f">{ind}</text>')
        out.append(f'<rect x="{x1:.1f}" y="{y}" width="{max(w,1):.1f}" height="{bh}" fill="{col}" rx="2" opacity=".88"/>')
        out.append(f'<text x="62" y="{y+bh*0.76:.1f}" text-anchor="middle" font-size="9.5" fill="{col}">{m["y25"]:+.0f}→{m["y26"]:+.0f}</text>')
    out.append(f'<text x="{L+8}" y="{H-46}" font-size="9.5" fill="#9aa5b1">只列 2026 年利润仍在下跌的行业。绿色＝降幅收窄（25 年 −40% → 26 年 −15%，接近拐点）；红色＝降幅扩大（还没到底）。</text>')
    out.append(f'<text x="{L+8}" y="{H-30}" font-size="9.5" fill="#9aa5b1">左侧数字＝「2025 同比 → 2026 同比」。降幅收窄是周期股最可靠的边际改善信号，通常比价格反弹早 6~12 个月出现。</text>')
    out.append('</svg>')
    return ''.join(out)

# ---------- 4.2 安全垫 ----------
def chart_safety():
    """PB 分位排序：安全边际"""
    W,H=1000,31*22+96; L,R,T,B=120,150,30,72
    rows=[]
    for ind in ORDER:
        m=ind_metrics(ind)
        if m['pb'] is None: continue
        rows.append((ind,m['pb'],m))
    rows.sort(key=lambda x:x[1])
    def X(v): return L+(W-L-R)*v/100
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(6):
        x=L+(W-L-R)*k/5; v=100*k/5
        out.append(f'<line x1="{x:.1f}" y1="{T-6}" x2="{x:.1f}" y2="{H-B}" stroke="#f4f6f9"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{v:.0f}%</text>')
    out.append(f'<text x="{L+(W-L-R)/2:.1f}" y="{H-B+34:.1f}" text-anchor="middle" font-size="10.5" fill="#6b7885">PB 历史分位（%）→ 越左＝资产端越便宜</text>')
    for i,(ind,pb,m) in enumerate(rows):
        y=T+i*22+3; bh=15
        w=max(X(pb)-L,1)
        col='#15803d' if pb<=20 else ('#d97706' if pb<=50 else '#b91c1c')
        out.append(f'<text x="{L-10}" y="{y+bh*0.76:.1f}" text-anchor="end" font-size="11" fill="#12181f">{ind}</text>')
        out.append(f'<rect x="{L}" y="{y}" width="{w:.1f}" height="{bh}" fill="{col}" rx="2" opacity=".88"/>')
        out.append(f'<text x="{L+w+8:.1f}" y="{y+bh*0.76:.1f}" font-size="10" fill="#6b7885">PB {pb:.0f}% · PE {m["pe"]:.0f}%</text>')
    out.append(f'<text x="{L+8}" y="{H-40}" font-size="9.5" fill="#9aa5b1">绿色≤20%＝资产端明显便宜；橙色 20%~50%＝中性；红色 &gt;50%＝资产端不便宜。右侧同时给出 PE 分位，注意两者常相反。</text>')
    out.append(f'<text x="{L+8}" y="{H-24}" font-size="9.5" fill="#9aa5b1">这一节只讲估值贵贱，不讲利润方向。</text>')
    out.append('</svg>')
    return ''.join(out)

# ---------- 个股建议：基础门槛 + 巴芒硬条件 ----------
GATE={'建筑装饰':(3.0,10.0),'食品饮料':(2.0,20.0),'公用事业':(3.0,10.0)}  # 股息率下限, 8年均ROE下限
PCT_MAX=30.0       # PE/PB 10年历史分位上限
MIN_DAYS=1214      # 约5年日频样本，不足不参与分位门槛

def gate_fail(x):
    """估值门槛改为10年分位：PE分位<30% 且 PB分位<30%；叠加股息率与8年均ROE底线。"""
    dy_min,roe_min=GATE[x['sector']]
    if x.get('val_n',0)<MIN_DAYS: return '估值样本不足5年'
    if x.get('pe_pct') is None or x['pe_pct']>=PCT_MAX: return f"PE 10年分位{x.get('pe_pct')}%≥30%"
    if x.get('pb_pct') is None or x['pb_pct']>=PCT_MAX: return f"PB 10年分位{x.get('pb_pct')}%≥30%"
    if x['dy'] is None or x['dy']<dy_min: return f"股息率{x['dy']}%<{dy_min}%"
    if x['roe8'] is None or x['roe8']<roe_min: return f"8年均ROE{x['roe8']}%<{roe_min}%"
    return None

def act_of(x):
    """基础门槛建议：买入/关注/剔除 + 颜色 + 排序权重"""
    g=gate_fail(x)
    x['gate_reason']=g
    if g: return '剔除','#b91c1c',2
    # 利润拐点：绝对转正，或明显跑赢所属申万二级行业（超额≥5pct）
    if x['yoy']>0 or (x.get('excess') is not None and x['excess']>=5):
        return '买入','#16a34a',0
    return '关注','#d97706',1

def buff_eval(x):
    """巴芒四条硬条件：ROIC≥8%、毛利率σ≤6、有息负债率≤40%，盈余收益率三档：
    ≥3%绿（不降级）／2%~3%橙（降为关注）／<2%红（剔除）。只数过线条数，不设权重。"""
    b=BUFFETT_BY_NAME.get(x['name'])
    if not b:
        return None
    oy=b.get('owner_yield')
    if oy is None:
        oy_tier='red'
    elif oy>=3:
        oy_tier='green'
    elif oy>=2:
        oy_tier='orange'
    else:
        oy_tier='red'
    checks=(b['roic_avg']>=8, b['gm_sd']<=6,
            oy_tier!='red', b['debt_avg']<=40)
    fails=[]
    if not checks[0]: fails.append(f"ROIC {b['roic_avg']:.1f}% < 8%")
    if not checks[1]: fails.append(f"毛利率σ {b['gm_sd']:.1f} > 6")
    if oy_tier=='red': fails.append(f"盈余收益率 {oy:.1f}% < 2%" if oy is not None else "盈余收益率缺失")
    if not checks[3]: fails.append(f"有息负债率 {b['debt_avg']:.1f}% > 40%")
    n=sum(checks)
    col=('#16a34a' if (n==4 and oy_tier=='green') else
         '#d97706' if (n==4 and oy_tier=='orange') else '#b91c1c')
    rc='#16a34a' if checks[0] else '#b91c1c'
    gc='#16a34a' if checks[1] else '#b91c1c'
    oc={'green':'#16a34a','orange':'#d97706','red':'#b91c1c'}[oy_tier]
    dc='#16a34a' if checks[3] else '#b91c1c'
    oys=f'{oy:.1f}%' if oy is not None else '—'
    tier_note='' if oy_tier=='green' else ('；盈余率橙档，买入降为关注' if oy_tier=='orange' else '')
    html=(f'<div style="color:{col};font-weight:700">巴芒 {n}/4</div>'
          f'<div>ROIC <span style="color:{rc}">{b["roic_avg"]:.1f}%</span> · σ <span style="color:{gc}">{b["gm_sd"]:.1f}</span></div>'
          f'<div>盈余率 <span style="color:{oc}">{oys}</span> · 负债 <span style="color:{dc}">{b["debt_avg"]:.1f}%</span></div>')
    return dict(count=n,fails=fails,html=html,oy_tier=oy_tier,
                title=f'巴芒 {n}/4；'+('；'.join(fails) if fails else '四条硬条件全过')+tier_note)

def final_act(x):
    """最终建议：门槛过线后，巴芒三条全过 + 盈余率非红档 + ROE波动CV≤0.30 + 分红融资比非红档 才保留。
    盈余率橙档(2%~3%)与分红融资比橙档(0.5~1)保留但不给买入，一律降为关注；红档剔除。"""
    base,ac,brank=act_of(x)
    c=x.get('roe_cv')
    cv_ok=c is not None and c<=CV_LIMIT
    cv_title=(f'ROE波动CV {c:.2f} {"≤" if cv_ok else ">"} {CV_LIMIT:.2f}'
              if c is not None else 'ROE序列不足5年')
    if base=='剔除':
        return dict(base=base,final=base,color='#b91c1c',rank=2,ev=None,
                    cv_ok=cv_ok,title=f'未过门槛：{x.get("gate_reason") or "原门槛未过"}；'+cv_title)
    ev=buff_eval(x)
    df=x.get('divfin')
    if df is None:
        df_tier='green'  # 融资为0，纯分红
        df_title='分红融资比 纯分红（无股权融资）'
    elif df>=1:
        df_tier='green'; df_title=f'分红融资比 {df:.2f} ≥1'
    elif df>=0.5:
        df_tier='orange'; df_title=f'分红融资比 {df:.2f} 在0.5~1，降为关注'
    else:
        df_tier='red'; df_title=f'分红融资比 {df:.2f} <0.5'
    if ev and ev['count']==4 and cv_ok and df_tier!='red':
        final='关注' if (ev['oy_tier']=='orange' or df_tier=='orange') else base
    else:
        final='剔除'
    color={'买入':'#16a34a','关注':'#d97706','剔除':'#b91c1c'}[final]
    return dict(base=base,final=final,color=color,rank={'买入':0,'关注':1,'剔除':2}[final],
                ev=ev,cv_ok=cv_ok,df_tier=df_tier,
                title=(ev['title'] if ev else '未做巴芒体检')+'；'+df_title+'；'+cv_title)

def tbl_stock_compare():
    """三行业个股总表：每个指标独立一列，只保留最终建议"""
    sec_th={'建筑装饰':(10,1.0,3.0,10.0),'食品饮料':(25,None,2.0,20.0),'公用事业':(25,None,3.0,10.0)}
    out=['<div style="overflow-x:auto"><table class="mtbl" style="font-size:11.8px"><thead>']
    out.append('<tr><th class="l">行业</th><th class="l">公司</th><th class="l">二级行业</th>'
         '<th>市值</th><th>PE分位</th><th>PB分位</th><th>股息率</th>'
         '<th>ROE</th><th>ROE波动</th><th>利润同比</th><th>超额</th><th>营收5年增</th><th>量价差</th>'
         '<th>ROIC</th><th>毛利率σ</th><th>资本开支</th><th>现金/净利</th><th>盈余率</th><th>分红融资</th><th>负债率</th>'
         '<th>建议</th></tr>')
    # 精简解释行：每列一句话，字少
    out.append('<tr style="background:#f8fafc">'
         '<th class="l" style="font-size:9.5px;font-weight:400;color:#9aa5b1">一级分类</th>'
         '<th class="l" style="font-size:9.5px;font-weight:400;color:#9aa5b1">公司名</th>'
         '<th class="l" style="font-size:9.5px;font-weight:400;color:#9aa5b1">细分赛道</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">亿元</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">10年位置</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">10年位置</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">分红回报</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">8年均值</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">越稳越好</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">2025增速</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">跑赢同行</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">规模扩张</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">提价/降价</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">投入回报</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">毛利波动</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">占营收比</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">利润含金量</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">所有者盈余</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">分红/融资</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">有息负债</th>'
         '<th style="font-size:9.5px;font-weight:400;color:#9aa5b1">最终结论</th></tr></thead><tbody>')
    counts={'sectors':{},'final':{'买入':0,'关注':0,'剔除':0}}
    for sec in SEC_ORDER:
        sub=[x for x in STOCKS if x['sector']==sec]
        counts['sectors'][sec]=(sum(1 for x in sub if x['verdict']=='通过'),len(sub))
    ranked=sorted([(x,final_act(x)) for x in STOCKS],key=lambda t:(t[1]['rank'],-(t[0]['roe8'] or -99)))
    for x,f in ranked:
        sec=x['sector']; pe_max,pb_max,dy_min,roe_min=sec_th[sec]
        peC='#16a34a' if 0<x['pe']<pe_max else '#b91c1c'
        pbC='#16a34a' if (pb_max and x['pb']<pb_max) else ('#5f5e5a' if pb_max is None else '#b91c1c')
        dyC='#16a34a' if (x['dy'] is not None and x['dy']>=dy_min) else '#b91c1c'
        roeC='#16a34a' if (x['roe8'] is not None and x['roe8']>=roe_min) else '#b91c1c'
        yoyC='#16a34a' if x['yoy']>0 else ('#d97706' if x['yoy']>-30 else '#b91c1c')
        dy_s=f"{x['dy']:.2f}%" if x['dy'] is not None else '未披露'
        roe_s=f"{x['roe8']:.1f}%" if x['roe8'] is not None else '未取数'
        yoy_s=f"{x['yoy']:+.2f}%" if 0<x['yoy']<0.1 else f"{x['yoy']:+.1f}%"
        cv=x.get('roe_cv')
        cv_s=f'{cv:.2f}' if cv is not None else '—'
        cvC='#16a34a' if (cv is not None and cv<=CV_LIMIT) else ('#b91c1c' if cv is not None else '#9aa5b1')
        ex=x.get('excess')
        ex_s=f'{ex:+.1f}' if ex is not None else '—'
        exC='#16a34a' if (ex is not None and ex>=5) else ('#d97706' if (ex is not None and ex>=0) else '#b91c1c')
        rg=x.get('rev_cagr')
        rg_s=f'{rg:+.1f}%' if rg is not None else '—'
        rgC='#16a34a' if (rg is not None and rg>=10) else ('#d97706' if (rg is not None and rg>=0) else ('#b91c1c' if rg is not None else '#9aa5b1'))
        vg=x.get('vol_gap')
        vg_s=f'{vg:+.1f}' if vg is not None else '—'
        vgC=('#16a34a' if (vg is not None and vg<0) else
             '#d97706' if (vg is not None and vg<=5) else
             '#b91c1c' if vg is not None else '#9aa5b1')
        pp=x.get('pe_pct'); bp=x.get('pb_pct')
        pp_s=f'{pp:.1f}%' if pp is not None else '—'
        bp_s=f'{bp:.1f}%' if bp is not None else '—'
        okpp=(x.get('val_n',0)>=MIN_DAYS and pp is not None and pp<PCT_MAX)
        okbp=(x.get('val_n',0)>=MIN_DAYS and bp is not None and bp<PCT_MAX)
        ppC='#16a34a' if okpp else '#b91c1c'
        bpC='#16a34a' if okbp else '#b91c1c'
        b=BUFFETT_BY_NAME.get(x['name'])
        if b:
            rc='#16a34a' if b['roic_avg']>=8 else '#b91c1c'
            gc='#16a34a' if b['gm_sd']<=6 else '#b91c1c'
            _oy=b.get('owner_yield')
            oc=('#16a34a' if (_oy is not None and _oy>=3) else
                '#d97706' if (_oy is not None and _oy>=2) else '#b91c1c')
            dc='#16a34a' if b['debt_avg']<=40 else '#b91c1c'
            roic_s=f"{b['roic_avg']:.1f}%"; sd_s=f"{b['gm_sd']:.1f}"
            owner_s=(f"{_oy:.1f}%" if _oy is not None else '—'); debt_s=f"{b['debt_avg']:.1f}%"
        else:
            rc=gc=oc=dc='#9aa5b1'
            roic_s=sd_s=owner_s=debt_s='—'
        _df=x.get('divfin')
        if _df is None:
            df_s='纯分红'; dfC='#16a34a'
        else:
            df_s=(f'{_df:.1f}' if _df<10 else f'{_df:.0f}')
            dfC='#16a34a' if _df>=1 else ('#d97706' if _df>=0.5 else '#b91c1c')
        cr=x.get('capex_rev'); on=x.get('ocf_np')
        cr_s=f'{cr:.1f}%' if cr is not None else '—'
        on_s=f'{on:.2f}' if on is not None else '—'
        # 资本开支/营收：轻资产好，绿<10%、橙10~20%、红>20%；只展示不判定
        crC='#16a34a' if (cr is not None and cr<10) else ('#d97706' if (cr is not None and cr<=20) else ('#b91c1c' if cr is not None else '#9aa5b1'))
        # 经营现金流/净利：≥1绿（利润变现金）、0.5~1橙、<0.5红；只展示不判定
        onC='#16a34a' if (on is not None and on>=1) else ('#d97706' if (on is not None and on>=0.5) else ('#b91c1c' if on is not None else '#9aa5b1'))
        btitle=f['title'].replace('<','&lt;').replace('>','&gt;')+f'；相对行业超额{ex_s}pct；营收5年CAGR {rg_s}（2020→2025）'
        btitle+=f'；资本开支/营收{cr_s}（2025）；经营现金流/净利{on_s}（TTM净利=市值÷PE，与年报现金流有时间口径差）'
        if x.get('model_flag'): btitle+='；⚠'+x['model_flag']
        if x.get('rev_flag'):
            btitle+='；⚠'+x['rev_flag']
        if vg is not None:
            btitle+=f'；量价差{vg_s}pct（{x.get("vol_scope")}销量增速−收入增速，2024→2025）'
        else:
            btitle+='；量价差：'+x.get('vol_flag','无实物销量口径')
        if x.get('vol_flag') and x.get('vol_status')!='na':
            btitle+='；⚠'+x['vol_flag']
        counts['final'][f['final']]+=1
        out.append(f'<tr title="{btitle}"><td class="l" style="font-weight:700">{sec}</td>'
                   f'<td class="l"><strong>{x["name"]}</strong></td>'
                   f'<td class="l">{x["board"] or "—"}<br><span style="font-size:10px;color:#9aa5b1">行业{("%.1f%%" % x["board_yoy"]) if x["board_yoy"] is not None else "—"}</span></td>'
                   f'<td>{x["mc"]:,.0f}</td>'
                   f'<td><span style="font-weight:600">{x["pe"]:.1f}</span>'
                   f'<br><span style="color:{ppC};font-size:10px;font-weight:700">分位 {pp_s}</span></td>'
                   f'<td><span>{x["pb"]:.2f}</span>'
                   f'<br><span style="color:{bpC};font-size:10px;font-weight:700">分位 {bp_s}</span></td>'
                   f'<td style="color:{dyC};font-weight:600">{dy_s}</td>'
                   f'<td style="color:{roeC};font-weight:700">{roe_s}</td>'
                   f'<td style="color:{cvC};font-weight:600">{cv_s}</td>'
                   f'<td style="color:{yoyC}">{yoy_s}</td>'
                   f'<td style="color:{exC};font-weight:700">{ex_s}</td>'
                   f'<td style="color:{rgC};font-weight:700">{rg_s}</td>'
                   f'<td style="color:{vgC};font-weight:700">{vg_s}</td>'
                   f'<td style="color:{rc};font-weight:600">{roic_s}</td>'
                   f'<td style="color:{gc}">{sd_s}</td>'
                   f'<td style="color:{crC};font-weight:600">{cr_s}</td>'
                   f'<td style="color:{onC};font-weight:600">{on_s}</td>'
                   f'<td style="color:{oc};font-weight:600">{owner_s}</td>'
                   f'<td style="color:{dfC};font-weight:600">{df_s}</td>'
                   f'<td style="color:{dc};font-weight:600">{debt_s}</td>'
                   f'<td style="color:{f["color"]};font-weight:700">{f["final"]}</td></tr>')
    out.append('</tbody></table></div>')
    return ''.join(out),counts

def tbl_final():
    """最终清单：三条件 + 格局硬规则"""
    out=['<table><thead><tr><th class="l">行业</th><th>利润位置</th><th>2025 同比</th><th>2026 同比</th>'
         '<th>降幅</th><th>PB 分位</th><th>PE 分位</th><th>2025 利润（亿）</th>'
         '<th class="l">竞争格局</th><th class="l">结论</th><th class="l">买它的理由与风险</th></tr></thead><tbody>']
    REASON={
     '钢铁':'<strong>不买。</strong>供给端有碳双控与反内卷预期，利润从 −40.8% 收窄到 −14.9%，PB 15%，数据面达标；但<strong>宝钢只是包钢的 1.56 倍</strong>——第一名没有碾压性优势，按倍数≥2x 的新规则属"几家平分"，复苏时利润会被价格战分走。这是本版规则收紧后被剔除的标的。',
     '建筑装饰':'<strong>可买。</strong>PB 0% 是全市场最低，降幅连续两年稳定（−10.4% → −8.3%），属典型底部横盘；中国建筑是中铁的 2.03 倍，虽 CR3 仅 25% 但生意上是绝对龙头。风险：Q3 在加速恶化，PE 66% 说明利润还没见底；地方财政与回款是主要变量',
     '农林牧渔':'<strong>再等。</strong>PB 7% 极低，是最标准的生猪周期底部，牧原是温氏的 1.85 倍有明确龙头。风险：降幅在扩大（+41.7% → −23.2%），还没到底，等降幅收窄再动手',
     '房地产':'<strong>不买。</strong>利润位置 0% ＋ PB 2% ＋ 降幅收窄，三项数据都最漂亮，但<strong>无龙头（1.08x）</strong>——招商蛇口与保利发展市值几乎一样，没有定价权，利润回升会被价格战分走。且资本开支连续两年大幅收缩、股息率 2.24%，问题在现金流与治理。赔率最高、确定性最低',
     '轻工制造':'<strong>不买。</strong>PB 20%、PE 27% 都便宜，降幅持平，但<strong>无龙头（1.99x）</strong>，公牛、太阳纸业、裕同各做各的细分。家居是内需可选的滞后环节，地产竣工仍下行',
     '传媒':'<strong>不买。</strong>PB 10%、PE 29% 都不贵，但<strong>无龙头（1.01x）</strong>——世纪华通、分众传媒市值几乎完全相同，这是"出不来横扫型龙头"最极端的例子。加上资本开支连续两年收缩但股息率仅 2.59%，下行里缺补偿',
     '纺织服饰':'<strong>不买。</strong>PB 11%，但<strong>无龙头（1.04x）</strong>，且降幅在扩大。外需依赖度高、关税与汇率波动大，股息率 4.10% 尚可但无龙头',
    }
    for r in FINAL:
        ind=r['industry']
        lab,col=trend_label(r['y2025'],r['y2026'])
        tier=SUM[ind]['tier']
        tc='#16a34a' if float(SUM[ind]['lead'])>=2 else '#b91c1c'   # 倍数≥2绿，<2红
        vd=SUM[ind]['verdict']
        vc,vbg=VC.get(vd,('#334155','#f1f5f9'))
        out.append(f'<tr><td class="l"><strong>{ind}</strong></td>'
                   f'<td style="font-weight:700">{float(r["pos"]):.0f}%</td>'
                   f'<td style="color:#b91c1c">{r["y2025"]:+.1f}%</td>'
                   f'<td style="color:#b91c1c">{r["y2026"]:+.1f}%</td>'
                   f'<td style="color:{col};font-weight:600">{lab}</td>'
                   f'<td style="color:#15803d;font-weight:700">{float(r["pb_pct"]):.0f}%</td>'
                   f'<td>{float(r["pe_pct"]):.0f}%</td>'
                   f'<td>{float(r["size_yi"]):,.0f}</td>'
                   f'<td class="l" style="color:{tc};font-weight:600">{tier}</td>'
                   f'<td class="l"><span style="color:{vc};background:{vbg};padding:1px 6px;border-radius:3px;font-weight:700;white-space:nowrap">{vd}</span></td>'
                   f'<td class="l" style="font-size:11.5px">{REASON.get(ind,"")}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)


# ---------- 总表与竞争格局 ----------
import json as _json
_CKKEYS=['size','pos','dir','trend','pb','cycle','tier','dl']
SUM={}
for _r in csv.DictReader(open(f'{BASE}/data/总表_31行业.csv',encoding='utf-8')):
    try:
        _c=_json.loads(_r['checks']) if isinstance(_r['checks'],str) else _r['checks']
        # list 格式 → dict
        if isinstance(_c,list):
            _d={}
            for _i,_k in enumerate(_CKKEYS):
                if _i<len(_c) and isinstance(_c[_i],(list,tuple)):
                    _d[_k]=(bool(_c[_i][0]), _c[_i][1])
                else:
                    _d[_k]=(True,'')
            _r['checks']=_d
        elif isinstance(_c,dict):
            _r['checks']={k:(bool(v[0]),v[1]) for k,v in _c.items()}
        else:
            _r['checks']={k:(True,'') for k in _CKKEYS}
    except Exception:
        _r['checks']={k:(True,'') for k in _CKKEYS}
    SUM[_r['industry']]=_r
CONC={r['industry']:r for r in csv.DictReader(open(f'{BASE}/data/行业竞争格局.csv',encoding='utf-8'))}
ROE8={r['industry']:r for r in csv.DictReader(open(f'{BASE}/data/行业ROE_8年序列.csv',encoding='utf-8'))}
CAPEX={r['industry']:r for r in csv.DictReader(open(f'{BASE}/data/行业资本开支_20年序列.csv',encoding='utf-8'))}
VC={'可买':('#16a34a','#dcfce7'),'配置':('#16a34a','#dcfce7'),
    '关注':('#d97706','#fef3c7'),'持有':('#d97706','#fef3c7'),'再等':('#d97706','#fef3c7'),
    '不买':('#b91c1c','#fee2e2'),'规避':('#b91c1c','#fee2e2'),'略过':('#b91c1c','#fee2e2')}

def tbl_master():
    """31 行业一览总表：9 列判定，全表统一绿/橙/红三色语义"""
    G,O,R='#16a34a','#d97706','#b91c1c'
    TH = ''.join([
      '<th class="l">行业</th>',
      '<th class="l">① 规模<br><span style="font-weight:400;font-size:10px;color:#9aa5b1">≥200亿</span></th>',
      '<th class="l">② 利润位置<br><span style="font-weight:400;font-size:10px;color:#9aa5b1">底部≤60%</span></th>',
      '<th class="l">③ 利润趋势<br><span style="font-weight:400;font-size:10px;color:#9aa5b1">跌且收窄</span></th>',
      '<th class="l">④ 估值 PB<br><span style="font-weight:400;font-size:10px;color:#9aa5b1">≤35%</span></th>',
      '<th class="l">⑤ 竞争格局<br><span style="font-weight:400;font-size:10px;color:#9aa5b1">倍数≥2 或 CR3≥30%</span></th>',
      '<th class="l">⑥ 资本开支<br><span style="font-weight:400;font-size:10px;color:#9aa5b1">开支×ROE</span></th>',
      '<th class="l">⑦ 年均 ROE<br><span style="font-weight:400;font-size:10px;color:#9aa5b1">≥5%</span></th>',
      '<th class="l">⑧ 股息率<br><span style="font-weight:400;font-size:10px;color:#9aa5b1">≥1.5%</span></th>',
      '<th class="l">⑨ 政策方向<br><span style="font-weight:400;font-size:10px;color:#9aa5b1">顺风/中性/逆风</span></th>',
      '<th class="l">最终结论</th>'])
    out=[f'<table class="mtbl"><thead><tr>{TH}</tr></thead><tbody>']
    order={'可买':0,'配置':1,'关注':2,'持有':3,'再等':4,'不买':5,'规避':6,'略过':7}
    def cell(tone, detail, title=None):
        col={'g':G,'o':O,'r':R}[tone]
        mark='●' if tone=='g' else '○'
        tt=title or detail
        return (f'<td class="l" title="{tt}"><span style="color:{col};font-weight:700;font-size:13px">{mark}</span>'
                f'<span style="font-size:11px;color:{col};font-weight:600"> {detail}</span></td>')
    for ind in sorted(ORDER,key=lambda i:(order.get(SUM[i]['verdict'],9),-float(SUM[i]['size_yi']))):
        r=SUM[ind]; v=r['verdict']; vc,vbg=VC.get(v,('#334155','#f1f5f9'))
        c=r['checks']
        size=float(r['size_yi'])
        pk=r.get('pos_kind','底部')
        c1=cell('g' if c['size'][0] else 'r', f'{size:,.0f}亿',
                f'归母净利 {size:,.0f} 亿；门槛 ≥200 亿')
        c2=cell({'底部':'g','趋势高位':'o','周期高位':'r'}[pk], f'{float(r["pos_pct"]):.0f}% · {pk}')
        dr=r['direction']; tr=r['trend']
        if dr=='跌':
            if tr=='收窄': c3=cell('g','跌·收窄','利润仍在跌，但跌幅比去年收窄——最接近拐点')
            elif tr=='持平': c3=cell('g','跌·持平','利润仍在跌，跌幅与去年相当')
            else: c3=cell('r','跌·扩大','利润仍在跌，且跌幅比去年扩大——还在恶化')
        else:
            if pk=='周期高位': c3=cell('r','已转正·冲顶','利润已转正且处于周期高位——正被推向峰值，危险')
            else: c3=cell('o','已转正·底部已过','利润已转正，底部过去——中性，走持有/配置路径')
        pb=float(r['pb_pct'])
        c4=cell('g' if pb<=35 else ('o' if pb<=60 else 'r'), f'{pb:.0f}%')
        t=r['tier']; cr3=float(r['cr3']); lead=float(r['lead'])
        tg={'强龙头':'g','寡头分散':'g','中集中平分':'o','真分散':'r'}.get(t,'r')
        c5=cell(tg, f'{lead:.2f}x · {t}',
                f'CR3={cr3:.1f}%，龙头倍数={lead:.2f}x。绿=倍数≥2（有碾压者）；橙=倍数<2但CR3≥30%（行业集中，通过但留意）；红=倍数<2且CR3<30%（真分散，一票剔除）')
        # ⑥ 资本开支×ROE趋势：开支涨+ROE涨=有效扩产(绿)；开支涨+ROE降=无效扩张(红)
        cg=r.get('capex_grade','橙'); y24=float(r.get('capex_yoy24',0)); y25=float(r.get('capex_yoy25',0))
        tone={'绿':'g','橙':'o','红':'r'}[cg]
        cd=r.get('capex_desc','')
        c6=cell(tone, f'{cg} {y25:+.0f}%',
                f'资本开支同比：2024 {y24:+.1f}%、2025 {y25:+.1f}%。{cd}。判定=开支×ROE趋势：开支涨+回报涨=有效扩产(绿)；开支涨+回报降=无效扩张(红，一票否决)；连续收缩=真出清(绿)')
        # ⑦ 年均ROE：绿≥8% / 橙 5-8% / 红<5%（一票剔除）
        rg=r.get('roe_grade','橙'); ra=float(r.get('roe_avg',0)); rl=float(r.get('roe_last',0))
        c7=cell({'绿':'g','橙':'o','红':'r'}[rg], f'{ra:.1f}%',
                f'8 年均 ROE {ra:.1f}%，最新 {rl:.1f}%。绿≥8%（长期好生意）；橙 5%~8%（及格）；红<5%（长期不赚钱，一票剔除）。年均看生意质量，不看单年——底部那一年 ROE 难看恰恰可能是买点')
        # ⑧ 股息率：绿≥3% / 橙 1.5-3% / 红<1.5%（等待没补偿，不单独否决）
        dg=r.get('div_grade','橙'); dy=float(r.get('div_yield',0)); dp=float(r.get('div_pct',0))
        c8=cell({'绿':'g','橙':'o','红':'r'}[dg], f'{dy:.2f}%',
                f'股息率 {dy:.2f}%，历史分位 {dp:.0f}%。绿≥3%；橙 1.5%~3%；红<1.5%（底部等待没补偿，不单独否决）')
        pv=r.get('policy_view','中性'); pd=r.get('policy_direction','未点名'); pn=r.get('policy_nature','无')
        c9=cell({'顺风':'g','中性':'o','逆风':'r'}[pv], f'{pv}·{pn}',
                f'国家规划方向：{pd}；政策性质：{pn}。顺风=点名+扶持+风险可控；逆风=政策在压制/限制；中性=其余')
        out.append(
          f'<tr><td class="l"><strong>{ind}</strong></td>{c1}{c2}{c3}{c4}{c5}{c6}{c7}{c8}{c9}'
          f'<td class="l"><span style="color:{vc};background:{vbg};padding:1px 7px;border-radius:3px;font-weight:700;white-space:nowrap">{v}</span></td></tr>')
    out.append('</tbody></table>')
    out.append('<p style="font-size:11px;color:#8c99a6;margin-top:8px">'
      '<span style="color:#16a34a;font-weight:700;font-size:13px">●</span> '
      '<span style="color:#16a34a;font-weight:600">绿＝通过</span>　'
      '<span style="color:#d97706;font-weight:700;font-size:13px">○</span> '
      '<span style="color:#d97706;font-weight:600">橙＝中性，需留意</span>　'
      '<span style="color:#b91c1c;font-weight:700;font-size:13px">○</span> '
      '<span style="color:#b91c1c;font-weight:600">红＝危险／硬伤</span>（悬停可看完整说明）<br>'
      '<b>全表只有绿橙红三色，语义一致。</b>'
      '「③ 利润趋势」把方向与降幅合成一列：方向问"在不在跌"，降幅问"跌得比去年快还是慢"。'
      '⑤ 竞争格局双条件：<b>倍数≥2x（绿，有碾压者）</b>或<b>CR3≥30%（橙，行业集中、通过但需留意）</b>；两者都不满足＝真分散（红，一票剔除）。'
      '⑥ 资本开支看"钱花出去有没有赚回来"：<b>开支涨＋ROE 涨＝有效扩产（绿）；开支涨＋ROE 降＝无效扩张（红，一票否决）</b>。'
      '⑦ 年均 ROE 回答"这门生意长期赚不赚钱"：<b>8 年均 &lt;5% 一票剔除</b>；≥5% 不额外加分。'
      '⑧ 股息率回答"底部等待有没有补偿"：<b>低于 1.5% 不单独否决</b>，只是提醒拿不住。'
      '⑨ 政策方向：<span style="color:#16a34a;font-weight:600">顺风</span>＝规划点名+扶持+风险可控　'
      '<span style="color:#d97706;font-weight:600">中性</span>＝未点名或性质混合　'
      '<span style="color:#b91c1c;font-weight:600">逆风</span>＝政策在压制/限制（一票否决）。'
      '判断要不要买，核心仍是 <b>② 利润位置</b>——它回答"现在在周期哪一段"。'
      '</p>')
    return ''.join(out)

def chart_roe_avg():
    """31 行业 ROE 8 年均值排序：均值柱 + 最新点"""
    W,H=1000,31*22+80; L,R,T,B=110,120,26,66
    rows=[]
    for ind in ORDER:
        if ind not in ROE8: continue
        r=ROE8[ind]
        rows.append((ind,float(r['roe_avg']),float(r['roe_last']),float(r['roe_sd'])))
    rows.sort(key=lambda x:-x[1])
    vmin=min(min(r[1],r[2]) for r in rows); vmax=max(max(r[1],r[2]) for r in rows)*1.12
    z0=L+(W-L-R)*(-vmin)/(vmax-vmin) if vmin<0 else L
    def X(v): return L+(W-L-R)*(v-vmin)/(vmax-vmin)
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(6):
        v=vmin+(vmax-vmin)*k/5; x=X(v)
        out.append(f'<line x1="{x:.1f}" y1="{T-6}" x2="{x:.1f}" y2="{H-B}" stroke="#f4f6f9"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{v:.0f}%</text>')
    if vmin<0:
        out.append(f'<line x1="{z0:.1f}" y1="{T-6}" x2="{z0:.1f}" y2="{H-B}" stroke="#9aa5b1"/>')
    for i,(ind,avg,last,sd) in enumerate(rows):
        y=T+i*22+3; bh=15
        x1=min(X(avg),z0); x2=max(X(avg),z0)
        col='#16a34a' if avg>=10 else ('#d97706' if avg>=5 else '#b91c1c')
        out.append(f'<text x="{L-10}" y="{y+bh*0.76:.1f}" text-anchor="end" font-size="11" fill="#12181f">{ind}</text>')
        out.append(f'<rect x="{x1:.1f}" y="{y:.1f}" width="{max(x2-x1,1):.1f}" height="{bh}" fill="{col}" rx="2" opacity=".55"/>')
        out.append(f'<circle cx="{X(last):.1f}" cy="{y+bh/2:.1f}" r="3.5" fill="#12181f"/>')
        out.append(f'<text x="{W-R+8:.1f}" y="{y+bh*0.76:.1f}" font-size="10" fill="#6b7885">均{avg:.1f}% 现{last:.1f}% σ{sd:.1f}</text>')
    out.append(f'<text x="{L+8}" y="{H-30}" font-size="9.5" fill="#9aa5b1">灰柱＝2018–2025 八年均值（绿≥10%、橙 5~10%、红&lt;5%），黑点＝2025 年最新值，σ＝八年标准差。</text>')
    out.append(f'<text x="{L+8}" y="{H-14}" font-size="9.5" fill="#9aa5b1">来源 Wind Alice 申万一级行业 ROE 整体法年度序列，见 data/行业ROE_8年序列.csv。</text>')
    out.append('</svg>')
    return ''.join(out)

def chart_conc_scatter():
    """竞争格局 × 周期位置散点"""
    W,H=1000,450; L,R,T,B=112,170,30,86
    pts=[]
    for ind in ORDER:
        if ind not in CONC: continue
        d=SER[ind]; ys=sorted(d); vs=[d[y] for y in ys]
        hi=max(vs); lo=min(vs); cur=d.get(2026) or d.get(2025) or 0
        pos=(cur-lo)/(hi-lo)*100 if hi>lo else 50
        pts.append((ind,float(CONC[ind]['cr3']),pos,float(CONC[ind]['lead_ratio'])))
    def X(v): return L+(W-L-R)*v/100
    def Y(v): return T+(H-T-B)*(1-v/100)
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(6):
        x=X(100*k/5); y=Y(100*k/5)
        out.append(f'<line x1="{x:.1f}" y1="{T}" x2="{x:.1f}" y2="{H-B}" stroke="#f4f6f9"/>')
        out.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#f4f6f9"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{100*k/5:.0f}%</text>')
        out.append(f'<text x="{L-10}" y="{y+4:.1f}" text-anchor="end" font-size="10" fill="#9aa5b1">{100-100*k/5:.0f}%</text>')
    out.append(f'<text x="{L+(W-L-R)/2:.1f}" y="{H-B+34:.1f}" text-anchor="middle" font-size="10.5" fill="#6b7885">CR3：前 3 大公司市值占行业比重（%）→ 越右＝越集中</text>')
    out.append(f'<text x="{L-76}" y="{T+(H-T-B)/2:.1f}" transform="rotate(-90 {L-76},{T+(H-T-B)/2:.1f})" text-anchor="middle" font-size="10.5" fill="#6b7885">利润位置（%）→ 越下＝越接近周期底部</text>')
    out.append(f'<line x1="{X(30):.1f}" y1="{T}" x2="{X(30):.1f}" y2="{H-B}" stroke="#d8dee6" stroke-width="1.1" stroke-dasharray="5 4"/>')
    out.append(f'<line x1="{L}" y1="{Y(60):.1f}" x2="{W-R}" y2="{Y(60):.1f}" stroke="#d8dee6" stroke-width="1.1" stroke-dasharray="5 4"/>')
    for lab,tx,ty in [('强龙头·底部',22,88),('强龙头·高位',78,88),('无龙头·底部',22,12),('无龙头·高位',78,12)]:
        out.append(f'<text x="{X(tx):.1f}" y="{Y(ty):.1f}" text-anchor="middle" font-size="9.5" fill="#c3cad2">{lab}</text>')
    used=[]
    for ind,cr3,pos,lead in sorted(pts,key=lambda x:-x[1]):
        cx=X(cr3); cy=Y(pos)
        col='#16a34a' if lead>=2 else ('#d97706' if cr3>=30 else '#b91c1c')   # 绿=倍数≥2，橙=CR3≥30，红=真分散
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="{col}" opacity=".55" stroke="{col}" stroke-width="1.3"/>')
        placed=None
        for dy in (-13,13,-26,26,-39,39,-52,52,-65,65,-78,78):
            for dx in (0,-44,44,-88,88,-132,132):
                tx=cx+dx; ty=cy+dy
                if not any(abs(tx-u[0])<42 and abs(ty-u[1])<11 for u in used):
                    placed=(tx,ty); break
            if placed: break
        if placed is None: placed=(cx,cy-13)
        tx,ty=placed
        used.append((tx,ty))
        anch='middle' if abs(tx-cx)<1 else ('end' if tx<cx else 'start')
        if abs(tx-cx)>60 or abs(ty-cy)>40:
            out.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{tx:.1f}" y2="{ty-3:.1f}" stroke="#c3cad2" stroke-width="0.7"/>')
        out.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anch}" font-size="9.5" fill="#12181f">{ind}</text>')
    out.append(f'<text x="{L+8}" y="{H-B+54}" font-size="9.5" fill="#9aa5b1">绿＝倍数≥2x（有碾压者）；橙＝倍数&lt;2x但CR3≥30%（行业集中）；红＝真分散。虚线为利润位置=60%。</text>')
    out.append(f'<text x="{L+8}" y="{H-B+70}" font-size="9.5" fill="#9aa5b1">数据：Wind Alice 2026-12-04 市值口径；注意 CR3 用市值而非营收，与现成报告的 CR5 口径不同。</text>')
    out.append('</svg>')
    return ''.join(out)

def tbl_conc():
    """竞争格局总表"""
    rows=[(ind,CONC[ind]) for ind in ORDER if ind in CONC]
    rows.sort(key=lambda x:-float(x[1]['lead_ratio']))
    out=['<table><thead><tr><th class="l">行业</th><th>CR1</th><th>CR3</th><th>龙头倍数</th>'
         '<th>家数</th><th>行业总市值<br>（万亿）</th><th class="l">前 3 大</th><th class="l">格局（双条件判定）</th></tr></thead><tbody>']
    for ind,c in rows:
        tier=SUM[ind]['tier']
        lead=float(c['lead_ratio'])
        tc='#16a34a' if lead>=2 else '#b91c1c'
        out.append(f'<tr><td class="l"><strong>{ind}</strong></td>'
                   f'<td>{float(c["top1_cr1"]):.1f}%</td>'
                   f'<td style="font-weight:700">{float(c["cr3"]):.1f}%</td>'
                   f'<td style="font-weight:700;color:{tc}">{lead:.2f}x</td>'
                   f'<td>{int(c["n"])}</td>'
                   f'<td>{float(c["total_mc_yi"])/10000:.2f}</td>'
                   f'<td class="l" style="font-size:11.5px">{c["top1"]}、{c["top2"]}、{c["top3"]}</td>'
                   f'<td class="l" style="color:{tc};font-weight:600">{tier}（≥2x通过）</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

# ---------- 04 章：政策分析 ----------
POL={r['industry']:r for r in csv.DictReader(open(f'{BASE}/data/行业政策敏感度.csv',encoding='utf-8'))}
PF={r['industry']:r for r in csv.DictReader(open(f'{BASE}/data/行业政策方向.csv',encoding='utf-8'))}
PF={r['industry']:r for r in csv.DictReader(open(f'{BASE}/data/行业政策方向.csv',encoding='utf-8'))}

def pol_stats(ind):
    """返回 (增速标准差, 近10年最大单年跌幅, 跌幅发生的年份)"""
    import statistics as _st
    d=SER[ind]
    ys=sorted(y for y in d if y>=2016); vs=[d[y] for y in ys]
    gr=[(vs[i]/vs[i-1]-1)*100 for i in range(1,len(vs)) if vs[i-1]>0]
    sd=_st.pstdev(gr) if len(gr)>2 else 0
    ch=[((vs[i]/vs[i-1]-1)*100, ys[i]) for i in range(1,len(vs)) if vs[i-1]>0]
    worst=min(ch) if ch else (0,0)
    return sd,worst[0],worst[1]

def chart_pol_sensitivity():
    """政策敏感度 × 利润波动幅度 散点：越右上越'政策主导且颠'"""
    W,H=1000,450; L,R,T,B=70,170,34,86
    pts=[]
    for ind,r in POL.items():
        if ind not in SER: continue
        sd,worst,wy=pol_stats(ind)
        yv={'强':3,'中':2,'弱':1}.get(r['sensitivity'],0)
        if not yv: continue
        pts.append((ind,sd,yv,r,wy))
    if not pts: return ''
    xmax=max(p[1] for p in pts)*1.10
    def X(v): return L+(W-L-R)*v/xmax
    def Y(v): return T+(H-T-B)*(1-(v-0.5)/3)
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(6):
        x=L+(W-L-R)*k/5; v=xmax*k/5
        out.append(f'<line x1="{x:.1f}" y1="{T}" x2="{x:.1f}" y2="{H-B}" stroke="#f4f6f9"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{v:.0f}%</text>')
    # 三条水平带（强/中/弱）
    for yv,lab,col in [(3,'政策强敏感','#b91c1c'),(2,'政策中敏感','#d97706'),(1,'政策弱敏感','#15803d')]:
        y=Y(yv)
        out.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="{col}" stroke-width="1" stroke-dasharray="5 4" opacity=".5"/>')
        out.append(f'<text x="{L+6}" y="{y-6:.1f}" font-size="10" fill="{col}" font-weight="600">{lab}</text>')
    out.append(f'<text x="{L+(W-L-R)/2:.1f}" y="{H-B+34:.1f}" text-anchor="middle" font-size="10.5" fill="#6b7885">近 10 年利润同比增速的标准差（%）→ 越右＝利润越颠</text>')
    used=[]
    for ind,sd,yv,r,wy in sorted(pts,key=lambda x:(x[2],-x[1])):
        cx=X(sd); cy=Y(yv)
        col={'强':'#b91c1c','中':'#d97706','弱':'#15803d'}[r['sensitivity']]
        rad=6
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad}" fill="{col}" opacity=".5" stroke="{col}" stroke-width="1.4"/>')
        placed=None
        for dy in (0,-13,13,-26,26,-39,39):
            for dx in (0,-42,42,-84,84):
                tx=cx+dx; ty=cy+dy-4
                if not any(abs(tx-u[0])<38 and abs(ty-u[1])<11 for u in used):
                    placed=(tx,ty); break
            if placed: break
        if placed is None: placed=(cx,cy-13)
        tx,ty=placed
        used.append((tx,ty))
        anch='middle' if abs(tx-cx)<1 else ('end' if tx<cx else 'start')
        out.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anch}" font-size="10" fill="#12181f">{ind}</text>')
    out.append(f'<text x="{L+8}" y="{H-B+56}" font-size="9.5" fill="#9aa5b1">只有覆盖了 20 个行业的横轴坐标；标签为行业名。注意看三条带子里点的分布——</text>')
    out.append(f'<text x="{L+8}" y="{H-B+72}" font-size="9.5" fill="#9aa5b1">最颠的钢铁（97%）、通信（93%）都不在"政策强敏感"带里，而政策最敏感的 4 个行业反而集中在左边。</text>')
    out.append('</svg>')
    return ''.join(out)

def tbl_policy_future():
    """未来政策方向：31 行业 × 4 维度 + 综合判定"""
    out=['<table><thead><tr><th class="l">行业</th><th class="l">① 方向</th>'
         '<th class="l">② 力度</th><th class="l">③ 性质</th><th class="l">④ 风险</th>'
         '<th class="l">综合</th><th class="l">判断依据（悬停看全文）</th></tr></thead><tbody>']
    tone={'顺风':'#16a34a','中性':'#d97706','逆风':'#b91c1c'}
    order={'顺风':0,'中性':1,'逆风':2}
    rows=sorted(SUM,key=lambda i:(order.get(SUM[i].get('policy_view','中性'),9),
                                  {'点名':0,'混合':1,'未点名':2}.get(PF.get(i,{}).get('direction','未点名'),9),i))
    for ind in rows:
        f=PF.get(ind,{})
        if not f: continue
        pv=f['policy_view']; col=tone[pv]
        d=f['direction']; t=f['tool']; n=f['nature']; rk=f['risk']
        basis=f['basis']
        short=basis[:34]+('…' if len(basis)>34 else '')
        out.append(f'<tr><td class="l"><strong>{ind}</strong></td>'
                   f'<td class="l" style="font-size:11.5px">{d}</td>'
                   f'<td class="l" style="font-size:11.5px">{t}</td>'
                   f'<td class="l" style="font-size:11.5px">{n}</td>'
                   f'<td class="l" style="font-size:11.5px">{rk}</td>'
                   f'<td class="l" style="color:{col};font-weight:700">{pv}</td>'
                   f'<td class="l" title="{basis}" style="font-size:11px;color:#6b7885">{short}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

def tbl_policy_future():
    """未来政策方向：31 行业 × 4 维度 + 综合判定"""
    out=['<table><thead><tr><th class="l">行业</th><th class="l">① 方向</th>'
         '<th class="l">② 力度</th><th class="l">③ 性质</th><th class="l">④ 风险</th>'
         '<th class="l">综合</th><th class="l">判断依据（悬停看全文）</th></tr></thead><tbody>']
    tone={'顺风':'#16a34a','中性':'#d97706','逆风':'#b91c1c'}
    order={'顺风':0,'中性':1,'逆风':2}
    rows=sorted(SUM,key=lambda i:(order.get(SUM[i].get('policy_view','中性'),9),
                                  {'点名':0,'混合':1,'未点名':2}.get(PF.get(i,{}).get('direction','未点名'),9),i))
    for ind in rows:
        f=PF.get(ind,{})
        if not f: continue
        pv=f['policy_view']; col=tone[pv]
        d=f['direction']; t=f['tool']; n=f['nature']; rk=f['risk']
        basis=f['basis']
        short=basis[:34]+('…' if len(basis)>34 else '')
        out.append(f'<tr><td class="l"><strong>{ind}</strong></td>'
                   f'<td class="l" style="font-size:11.5px">{d}</td>'
                   f'<td class="l" style="font-size:11.5px">{t}</td>'
                   f'<td class="l" style="font-size:11.5px">{n}</td>'
                   f'<td class="l" style="font-size:11.5px">{rk}</td>'
                   f'<td class="l" style="color:{col};font-weight:700">{pv}</td>'
                   f'<td class="l" title="{basis}" style="font-size:11px;color:#6b7885">{short}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

def tbl_policy():
    """政策敏感度总表"""
    out=['<table><thead><tr><th class="l">行业</th><th class="l">政策敏感度</th><th class="l">政策类型</th>'
         '<th>利润波动</th><th class="l">关键政策与时点</th><th class="l">对投资的含义</th></tr></thead><tbody>']
    order={'强':0,'中':1,'弱':2}
    rows=[]
    for ind,r in POL.items():
        if ind not in SER: continue
        sd,worst,wy=pol_stats(ind)
        rows.append((r['sensitivity'],ind,r,sd,worst,wy))
    rows.sort(key=lambda x:(order.get(x[0],9),-x[3]))
    for sens,ind,r,sd,worst,wy in rows:
        sc={'强':'#b91c1c','中':'#d97706','弱':'#15803d'}[sens]
        out.append(f'<tr><td class="l"><strong>{ind}</strong></td>'
                   f'<td class="l"><span style="color:{sc};font-weight:700">{sens}</span></td>'
                   f'<td class="l" style="font-size:12px">{r["policy_type"]}</td>'
                   f'<td title="最大单年跌幅">{sd:.0f}%</td>'
                   f'<td class="l" style="font-size:12px">{r["policy"]}</td>'
                   f'<td class="l" style="font-size:12px">{r["implication"]}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

def tbl_policy_evidence():
    """政策断点证据表：政策事件 → 利润反应"""
    EV=[
     ('2018-12','医药生物','「4+7」集采开标，平均降价 52%（最高 96%）',
      '医药板块指数 2018-05-29 → 2019-01-04 跌 36.79%；中信医药指数下半年 −29.8%、化学制药 −31.5%',
      '但 2019 全年医药 +42.4%、化学制药 +58.0%——利空一次性出尽后，反而是买点'),
     ('2021-07','社会服务','「双减」：义务教育学科类培训转非营利或停办',
      '教育板块营收增速从 +10.4% 转为 −15% 附近；社会服务利润 2022 −28%、2024 −10%、2025 −10%、2026 −13%',
      '不是压价而是<strong>把一个赛道整个关掉</strong>——商业模式边界被改变，无法用降价消化'),
     ('2020-09','钢铁/建材/电力设备','碳达峰碳中和目标提出',
      '钢铁 2021 +73%（限产推价）、2022 −33%；电力设备 2021 +61%（强制装机）；建材 2021 −35%',
      '政策一出手就把利润周期从"需求决定"改成"供给决定"，这是政策制造的高点'),
     ('2021-10','煤炭','保供稳价：电煤库存下限目标、限价保供',
      '煤炭 2021 +113%、2022 +82% 连续两年暴涨；公用事业 2021 −16%（煤价冲击）、2022 +41%（电价传导后修复）',
      '保供政策给上涨装上了天花板；煤价冲击先打到火电，电价修复后到——这是政策造成的<strong>传导时滞</strong>'),
     ('2024-05','房地产','新「国九条」+ 新房限价放松 + 收储',
      '房地产利润 2024 −33%、2025 −28%、2026 −19%——<strong>政策放松已发生，利润仍未回来</strong>',
      '土地财政、房价、融资三条线都松了，说明是慢变量不是拐点。2026 或为触底企稳的关键年份'),
     ('2026-04','钢铁/建材/化工/公用事业','《碳达峰碳中和综合评价考核办法》印发，首次纳入党内法规，党政同责、一票否决',
      '建材碳排放强度居前；2014-2017 考核期内约 70% 行业实现碳排放下降且 PPI 回升；钢铁、非金属矿、有色的碳排放量-价格弹性绝对值最高',
      '限产从"临时行政命令"变成"刚性制度约束"，供给收缩更持续——这是当前最重要的政策主线'),
     ('2025-07','汽车/光伏/锂电','「反内卷」：全国统一大市场条例即将出台，重点行业产能调控加强',
      '汽车 2026 −29%（价格战）；光伏设备两年累计 −51.1%（产能过剩 + 价格战）；电池 +54.8%（格局好）',
      '反内卷对<strong>格局好的行业是利好</strong>（电池、基础化工），对格局差的是续命（光伏）'),
     ('2026-09','医药生物','工信部等十部门《医药工业发展「十五五」规划》+ 第十二批集采设两档价差管控',
      '第十二批集采 65 种全部采购成功；报价低于均值 2 个标准差的产品即便中选也不带量——排除极端低价',
      '政策从"压价"转向"反内卷"，对头部仿制药是长期利好；创新药产业规模增速目标年均 20%+'),
     ('2025-12','食品饮料','消费税改革讨论 + 育儿补贴',
      '食品饮料 2025 −13.8%、2026 −4.2%——下滑主因是需求与人口结构，不是政策',
      '消费税是悬在白酒头上的风险但至今未落地；当前不要把需求问题误判成政策问题'),
     ('2026-04','非银金融','银保「报行合一」65 号文执行，从"管佣金"升级为"管费用结构"',
      '保险 2026 前三季归母 −35.08%，但营运利润 +8.3%；预定利率下调、分红险替代增额寿',
      '监管在<strong>主动降低</strong>利润对股市的敏感度——这是让利润变可预测，不是制造波动'),
    ]
    out=['<table><thead><tr><th class="l">时点</th><th class="l">涉及行业</th><th class="l">政策内容</th>'
         '<th class="l">利润/市场反应</th><th class="l">读法</th></tr></thead><tbody>']
    for t,ind,pol,resp,read in EV:
        out.append(f'<tr><td class="l"><strong>{t}</strong></td><td class="l">{ind}</td>'
                   f'<td class="l" style="font-size:12px">{pol}</td>'
                   f'<td class="l" style="font-size:12px">{resp}</td>'
                   f'<td class="l" style="font-size:12px">{read}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

def chart_policy_calendar():
    """政策事件时间线：横轴年份，标出 2016 至今的关键政策及其当年行业利润反应"""
    EV=[(2016,'钢铁/煤炭','供给侧去产能','钢铁 +153%'),(2018,'医药','「4+7」集采','医药 +31%（次年才反映）'),
        (2020,'钢铁/建材/电力设备','碳达峰碳中和','钢铁 +153%→次年 +73%'),
        (2021,'社会服务','双减','社会服务 −28%（次年）'),
        (2021,'煤炭','保供稳价','煤炭 +113%'),
        (2022,'房地产','金融十六条/稳地产','房地产 −37%'),
        (2024,'房地产','新「国九条」','房地产 −33%'),
        (2025,'汽车/光伏','反内卷','汽车 +5%、光伏 −24%'),
        (2026,'钢铁/建材/化工','碳双控考核（党政同责）','钢铁 −15%、建材 +23%'),
        (2026,'医药','医药工业「十五五」规划','医药 +1%（政策转向）')]
    W,H=1000,300; L,R,T,B=70,60,30,66
    yrs=list(range(2016,2027))
    def X(y): return L+(W-L-R)*(y-2016)/(2026-2016)
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    ymid=T+(H-T-B)*0.42
    out.append(f'<line x1="{L}" y1="{ymid:.1f}" x2="{W-R}" y2="{ymid:.1f}" stroke="#c8d0d8" stroke-width="1.4"/>')
    for i,y in enumerate(yrs):
        x=X(y)
        out.append(f'<line x1="{x:.1f}" y1="{ymid-6:.1f}" x2="{x:.1f}" y2="{ymid+6:.1f}" stroke="#c8d0d8"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{y}</text>')
    EV2=sorted(EV,key=lambda e:(e[0], e[1]))
    # 上下交错
    above=[e for i,e in enumerate(EV2) if i%2==0]
    below=[e for i,e in enumerate(EV2) if i%2==1]
    def draw(items,up):
        for idx,(y,ind,pol,resp) in enumerate(items):
            x=X(y)
            if up:
                ty=T+8+idx*17
                out.append(f'<line x1="{x:.1f}" y1="{ymid:.1f}" x2="{x:.1f}" y2="{ty+8:.1f}" stroke="#d8dee6" stroke-width="0.9"/>')
                out.append(f'<circle cx="{x:.1f}" cy="{ymid:.1f}" r="3" fill="#b91c1c"/>')
                out.append(f'<text x="{x+4:.1f}" y="{ty+8:.1f}" font-size="9.5" fill="#12181f">{pol}</text>')
                out.append(f'<text x="{x+4:.1f}" y="{ty+20:.1f}" font-size="9" fill="#8c99a6">{ind} · {resp}</text>')
            else:
                ty=H-B-14-idx*30
                out.append(f'<line x1="{x:.1f}" y1="{ymid:.1f}" x2="{x:.1f}" y2="{ty:.1f}" stroke="#d8dee6" stroke-width="0.9"/>')
                out.append(f'<circle cx="{x:.1f}" cy="{ymid:.1f}" r="3" fill="#1b3a5c"/>')
                out.append(f'<text x="{x+4:.1f}" y="{ty:.1f}" font-size="9.5" fill="#12181f">{pol}</text>')
                out.append(f'<text x="{x+4:.1f}" y="{ty+12:.1f}" font-size="9" fill="#8c99a6">{ind} · {resp}</text>')
    draw(above,True); draw(below,False)
    out.append(f'<text x="{L+8}" y="{H-8}" font-size="9.5" fill="#9aa5b1">红线＝抬升行业利润的政策（供给收缩、价格管制、准入放开）；蓝线＝压制利润的政策。括号内是政策落地当年该行业的利润同比。</text>')
    out.append('</svg>')
    return ''.join(out)

# ---------- 07 章：资本开支与股息率 ----------
CAPEX={r['industry']:r for r in csv.DictReader(open(f'{BASE}/data/行业资本开支_20年序列.csv',encoding='utf-8'))}
VALY={r['sector']:r for r in csv.DictReader(open(f'{BASE}/data/sw_industry_valuation_percentile.csv',encoding='utf-8'))}

def chart_capex():
    """31 行业资本开支 2024/2025 同比：绿=连续两年收缩，红=连续两年扩产"""
    W,H=1000,31*22+90; L,R,T,B=120,150,30,72
    rows=[]
    for ind in ORDER:
        c=CAPEX.get(ind)
        if not c: continue
        y24=float(c['yoy2024']); y25=float(c['yoy2025'])
        if y24<0 and y25<0: g='绿'
        elif y24>0 and y25>0: g='红'
        else: g='橙'
        rows.append((ind,y24,y25,g))
    rows.sort(key=lambda x:x[2])
    mx=max(max(abs(r[1]),abs(r[2])) for r in rows)*1.1
    def X(v): return L+(W-L-R)/2+ (W-L-R)/2*v/mx
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in (-2,-1,0,1,2):
        x=X(mx*k/2)
        out.append(f'<line x1="{x:.1f}" y1="{T-6}" x2="{x:.1f}" y2="{H-B}" stroke="#eef1f5"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{mx*k/2:+.0f}%</text>')
    x0=X(0)
    out.append(f'<line x1="{x0:.1f}" y1="{T-6}" x2="{x0:.1f}" y2="{H-B}" stroke="#9aa5b1" stroke-width="1"/>')
    col={'绿':'#16a34a','橙':'#d97706','红':'#b91c1c'}
    for i,(ind,y24,y25,g) in enumerate(rows):
        y=T+i*22+2
        w24=abs(X(y24)-x0); w25=abs(X(y25)-x0)
        x24=min(X(y24),x0); x25=min(X(y25),x0)
        out.append(f'<text x="{L-10}" y="{y+15:.1f}" text-anchor="end" font-size="11" fill="#12181f">{ind}</text>')
        out.append(f'<rect x="{x24:.1f}" y="{y:.1f}" width="{max(w24,1):.1f}" height="7" fill="#c3cad2" rx="1.5"/>')
        out.append(f'<rect x="{x25:.1f}" y="{y+8:.1f}" width="{max(w25,1):.1f}" height="7" fill="{col[g]}" rx="1.5" opacity=".9"/>')
        out.append(f'<text x="{W-R+8:.1f}" y="{y+14:.1f}" font-size="10" fill="{col[g]}">{g} {y25:+.0f}%</text>')
    out.append(f'<text x="{L+8}" y="{H-40}" font-size="9.5" fill="#9aa5b1">灰条＝2024 同比，彩条＝2025 同比。绿＝连续两年收缩（真出清），红＝连续两年扩产（一票否决），橙＝转向或走平。</text>')
    out.append(f'<text x="{L+8}" y="{H-24}" font-size="9.5" fill="#9aa5b1">口径：申万一级行业「购建固定资产、无形资产和其他长期资产支付的现金」合计，年度；来源 Wind Alice，见 data/行业资本开支_20年序列.csv。</text>')
    out.append('</svg>')
    return ''.join(out)

def chart_div_yield():
    """31 行业股息率排序"""
    W,H=1000,31*22+80; L,R,T,B=110,120,26,66
    rows=[(ind,float(VALY[ind]['div_yield']),float(VALY[ind]['div_pct'])) for ind in ORDER if ind in VALY]
    rows.sort(key=lambda x:-x[1])
    mx=max(r[1] for r in rows)*1.12
    def X(v): return L+(W-L-R)*v/mx
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(6):
        x=L+(W-L-R)*k/5; v=mx*k/5
        out.append(f'<line x1="{x:.1f}" y1="{T-6}" x2="{x:.1f}" y2="{H-B}" stroke="#f4f6f9"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{v:.1f}%</text>')
    for i,(ind,dy,dpt) in enumerate(rows):
        y=T+i*22+3; bh=15; w=max(X(dy)-L,1)
        c='#16a34a' if dy>=3 else ('#d97706' if dy>=1.5 else '#b91c1c')
        out.append(f'<text x="{L-10}" y="{y+bh*0.76:.1f}" text-anchor="end" font-size="11" fill="#12181f">{ind}</text>')
        out.append(f'<rect x="{L}" y="{y}" width="{w:.1f}" height="{bh}" fill="{c}" rx="2" opacity=".88"/>')
        out.append(f'<text x="{L+w+8:.1f}" y="{y+bh*0.76:.1f}" font-size="10" fill="#6b7885">{dy:.2f}% · 分位{dpt:.0f}%</text>')
    out.append(f'<text x="{L+8}" y="{H-30}" font-size="9.5" fill="#9aa5b1">绿≥3%、橙 1.5%~3%、红&lt;1.5%。股息率低于 1.5% 不单独否决，但底部横盘期缺少补偿。</text>')
    out.append(f'<text x="{L+8}" y="{H-14}" font-size="9.5" fill="#9aa5b1">数据截至 2026-12-02，来源 data/sw_industry_valuation_percentile.csv；分位为该股息率的历史百分位。</text>')
    out.append('</svg>')
    return ''.join(out)

def tbl_capex_div():
    """资本开支与股息率明细"""
    out=['<table><thead><tr><th class="l">行业</th><th>开支24同比</th><th>开支25同比</th>'
         '<th class="l">开支判定</th><th>年均 ROE</th><th>股息率</th><th>历史分位</th><th class="l">结论</th></tr></thead><tbody>']
    order2={'红':0,'橙':1,'绿':2}
    rows=sorted(ORDER,key=lambda i:(order2.get(SUM[i].get('capex_grade','橙'),9),-float(SUM[i].get('div_yield',0))))
    tone={'绿':'#16a34a','橙':'#d97706','红':'#b91c1c'}
    for ind in rows:
        r=SUM[ind]
        cg=r.get('capex_grade','橙'); rg=r.get('roe_grade','橙'); dg=r.get('div_grade','橙')
        y24=float(r.get('capex_yoy24',0)); y25=float(r.get('capex_yoy25',0))
        dy=float(r.get('div_yield',0)); dp=float(r.get('div_pct',0))
        out.append(f'<tr><td class="l"><strong>{ind}</strong></td>'
                   f'<td>{y24:+.1f}%</td><td>{y25:+.1f}%</td>'
                   f'<td class="l" style="color:{tone[cg]};font-weight:700">{cg} · {r.get("capex_desc","")}</td>'
                   f'<td style="color:{tone[rg]};font-weight:700">{float(r.get("roe_avg",0)):.1f}%</td>'
                   f'<td style="color:{tone[dg]};font-weight:700">{dy:.2f}%</td><td>{dp:.0f}%</td>'
                   f'<td class="l">{r["verdict"]}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)


# ---------- 位置性质 ----------
POSK={r['industry']:r for r in csv.DictReader(open(f'{BASE}/data/行业位置性质.csv',encoding='utf-8'))}
for _r in POSK.values():
    for _k in ('pos','gap','cyc','cagr'):
        if _r.get(_k) not in (None,''): _r[_k]=float(_r[_k])

def chart_pos_kind():
    """位置性质：底部 / 趋势高位 / 周期高位"""
    W,H=1000,520; L,R,T,B=90,190,30,150
    rows=[]
    for ind in ORDER:
        if ind not in POSK: continue
        k=POSK[ind]
        rows.append((ind,float(k['pos']),k['pos_kind'],float(k['cyc']),float(k['gap']),float(k['cagr'])))
    rows.sort(key=lambda x:-x[1])
    CYC_MAX=max(float(k['cyc']) for k in POSK.values())*1.12
    def X(v): return L+(W-L-R)*v/100
    def Y(v): return T+(H-T-B)*(1-min(v,CYC_MAX)/CYC_MAX)
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    # 分区背景
    out.append(f'<rect x="{L}" y="{T}" width="{X(60)-L:.1f}" height="{H-T-B}" fill="#dcfce7" opacity=".45"/>')
    out.append(f'<rect x="{X(60):.1f}" y="{T}" width="{W-R-X(60):.1f}" height="{H-T-B}" fill="#fee2e2" opacity=".30"/>')
    out.append(f'<line x1="{X(60):.1f}" y1="{T}" x2="{X(60):.1f}" y2="{H-B}" stroke="#b91c1c" stroke-width="1.4" stroke-dasharray="6 4"/>')
    for k in range(6):
        x=X(100*k/5); y=Y(CYC_MAX*k/5)
        out.append(f'<line x1="{x:.1f}" y1="{T}" x2="{x:.1f}" y2="{H-B}" stroke="#e8ecf1"/>')
        out.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#e8ecf1"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{100*k/5:.0f}%</text>')
        _cv=CYC_MAX-CYC_MAX*k/5
        _ct=f'{_cv:.0f}%' if _cv>=10 else f'{_cv:.1f}%'
        out.append(f'<text x="{L-10}" y="{y+4:.1f}" text-anchor="end" font-size="10" fill="#9aa5b1">{_ct}</text>')
    # 100% 参考线（周期起伏阈值）
    if CYC_MAX>100:
        y1=Y(100)
        out.append(f'<line x1="{L}" y1="{y1:.1f}" x2="{W-R}" y2="{y1:.1f}" stroke="#b91c1c" stroke-width="1" stroke-dasharray="4 4" opacity=".55"/>')
        out.append(f'<text x="{W-R-4}" y="{y1-5:.1f}" text-anchor="end" font-size="9" fill="#b91c1c">100% 阈值</text>')
    out.append(f'<text x="{L+(W-L-R)/2:.1f}" y="{H-B+34:.1f}" text-anchor="middle" font-size="10.5" fill="#6b7885">利润位置（%）→ 越右＝利润越接近历史高点</text>')
    out.append(f'<text x="{L-62}" y="{T+(H-T-B)/2:.1f}" transform="rotate(-90 {L-62},{T+(H-T-B)/2:.1f})" text-anchor="middle" font-size="10.5" fill="#6b7885">周期起伏（%）→ 越上＝利润摆动越大</text>')
    # 图例
    for i,(lab,col) in enumerate([('底部（位置≤60%）','#15803d'),('趋势高位','#0e7490'),('周期高位（危险）','#b91c1c')]):
        out.append(f'<circle cx="{L+16+i*130}" cy="{T-12}" r="5" fill="{col}" opacity=".6" stroke="{col}"/>')
        out.append(f'<text x="{L+26+i*130}" y="{T-8}" font-size="10" fill="#3d4a57">{lab}</text>')
    used=[]
    for ind,pos,kind,cyc,gap,cagr in rows:
        cx=X(pos); cy=Y(min(cyc,120))
        col={'底部':'#15803d','趋势高位':'#0e7490','周期高位':'#b91c1c'}[kind]
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="{col}" opacity=".55" stroke="{col}" stroke-width="1.3"/>')
        placed=None
        for dy in (-13,13,-26,26,-39,39,-52,52):
            for dx in (0,-44,44,-88,88):
                tx=cx+dx; ty=cy+dy
                if not any(abs(tx-u[0])<42 and abs(ty-u[1])<11 for u in used):
                    placed=(tx,ty); break
            if placed: break
        if placed is None: placed=(cx,cy-13)
        tx,ty=placed
        used.append((tx,ty))
        anch='middle' if abs(tx-cx)<1 else ('end' if tx<cx else 'start')
        if abs(tx-cx)>60 or abs(ty-cy)>40:
            out.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{tx:.1f}" y2="{ty-3:.1f}" stroke="#c3cad2" stroke-width="0.7"/>')
        out.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anch}" font-size="9.5" fill="#12181f">{ind}</text>')
    out.append(f'<text x="{L+8}" y="{H-B+54}" font-size="9.5" fill="#9aa5b1">周期起伏＝利润相对自身趋势线的摆动幅度（2013/2015/2018 三个起点对数回归残差的中位数）。</text>')
    out.append(f'<text x="{L+8}" y="{H-B+70}" font-size="9.5" fill="#9aa5b1">绿色区＝位置低（周期底部候选）；红色区＝位置高，其中还要看纵轴：摆动小的（下方）是穿越周期，摆动大的（上方）是周期冲高。</text>')
    out.append(f'<text x="{L+8}" y="{H-B+86}" font-size="9.5" fill="#9aa5b1">上方三个红点是周期高位：通信 234%、钢铁 245%、有色金属 149%；下方密集区是穿越周期的稳定行业。</text>')
    out.append('</svg>')
    return ''.join(out)

def tbl_pos_kind():
    """位置性质总表"""
    rows=[]
    for ind in ORDER:
        if ind not in POSK: continue
        k=POSK[ind]
        rows.append((ind,k))
    rows.sort(key=lambda x:-float(x[1]['pos']))
    out=['<table><thead><tr><th class="l">行业</th><th>利润位置</th><th class="l">性质</th>'
         '<th>偏离趋势</th><th>周期起伏</th><th>趋势增速</th><th class="l">读法</th></tr></thead><tbody>']
    for ind,k in rows:
        kind=k['pos_kind']
        kc={'底部':'#15803d','趋势高位':'#0e7490','周期高位':'#b91c1c'}[kind]
        gap=float(k['gap']); cyc=float(k['cyc']); cagr=float(k['cagr'])
        if kind=='底部':
            read='位置在 20 年区间下半部，是周期底部候选'
        elif kind=='趋势高位':
            read=('利润靠长期趋势累积上来，位置高是常态——' +
                  ('摆动很小，典型的穿越周期' if cyc<50 else '虽有摆动但幅度可接受'))
        else:
            read='利润被周期推到历史高位，随时可能回落——危险'
        out.append(f'<tr><td class="l"><strong>{ind}</strong></td>'
                   f'<td style="font-weight:700">{float(k["pos"]):.0f}%</td>'
                   f'<td class="l" style="color:{kc};font-weight:700">{kind}</td>'
                   f'<td>{gap:+.0%}</td><td>{cyc:.0%}</td><td>{cagr:+.0%}</td>'
                   f'<td class="l" style="font-size:11.5px">{read}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

# ---------------- 组装 ----------------
STOCK_TABLE,STOCK_COUNTS=tbl_stock_compare()
group_html=''
for gi,g in enumerate(GROUPS):
    vs=[y25(x) for x in g]
    group_html+=f'<p class="lab">第 {gi+1} 组 · {len(g)} 个行业 · 2025 年利润 {min(vs):,.0f}~{max(vs):,.0f} 亿</p>\n'
    group_html+=f'<div class="chart"><p class="cs">纵轴＝归母净利润（亿元）；不同颜色＝不同行业</p>{chart_group(g)}</div>\n'

html=open(f'{BASE}/价值投资ETF·选股规则.html',encoding='utf-8').read()
css=html[html.index('<style>')+7:html.index('</style>')]

BODY=f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>A股行业投资框架</title><style>
{css}
</style></head><body>

<div class="sidebar">
  <div class="brand">A股行业投资框架</div>
  <a class="leaf" href="#s00">00 核心结论</a>
  <a class="leaf" href="#sM">M 一览总表</a>

  <div class="navgroup" data-key="s01">
    <div class="navrow"><a class="leaf" href="#s01">01 行业地图</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s01a">1.1 靠什么赚钱</a>
      <a class="subleaf" href="#s01b">1.2 利润规模</a>
      <a class="subleaf" href="#s01c">1.3 周期属性</a>
      <a class="subleaf" href="#s01d">1.4 周期强度</a>
    </div>
  </div>

  <div class="navgroup" data-key="s02">
    <div class="navrow"><a class="leaf" href="#s02">02 找周期底部</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s02a">2.1 利润位置</a>
      <a class="subleaf" href="#s02b">2.2 底部名单</a>
      <a class="subleaf" href="#s02c">2.3 位置的质量</a>
    </div>
  </div>

  <div class="navgroup" data-key="s03">
    <div class="navrow"><a class="leaf" href="#s03">03 利润还在下行吗</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s03a">3.1 利润方向</a>
      <a class="subleaf" href="#s03b">3.2 降幅方向</a>
    </div>
  </div>

  <div class="navgroup" data-key="s04">
    <div class="navrow"><a class="leaf" href="#s04">04 估值安全垫</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s04a">4.1 为什么看 PB</a>
      <a class="subleaf" href="#s04b">4.2 安全垫排序</a>
    </div>
  </div>

  <div class="navgroup" data-key="s05">
    <div class="navrow"><a class="leaf" href="#s05">05 政策分析</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s05a">5.1 政策断点</a>
      <a class="subleaf" href="#s05b">5.2 敏感度总表</a>
      <a class="subleaf" href="#s05c">5.3 四种作用方式</a>
      <a class="subleaf" href="#s05d">5.4 未来政策方向</a>
      <a class="subleaf" href="#s05d">5.4 未来政策方向</a>
    </div>
  </div>

  <div class="navgroup" data-key="s06">
    <div class="navrow"><a class="leaf" href="#s06">06 供给端</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s06a">6.1 资本开支</a>
      <a class="subleaf" href="#s06b">6.2 股息率</a>
      <a class="subleaf" href="#s06c">6.3 全表</a>
    </div>
  </div>

<div class="navgroup" data-key="s07">
    <div class="navrow"><a class="leaf" href="#s07">07 竞争格局</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s07a">7.1 谁有绝对赢家</a>
      <a class="subleaf" href="#s07b">7.2 集中度×周期位置</a>
      <a class="subleaf" href="#s07c">7.3 龙头倍数</a>
      <a class="subleaf" href="#s07d">7.4 年均 ROE</a>
    </div>
  </div>

  <div class="navgroup" data-key="s08">
    <div class="navrow"><a class="leaf" href="#s08">08 最终清单</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s08">7 个行业与买入理由</a>
    </div>
  </div>
  <div class="navgroup" data-key="s09">
    <div class="navrow"><a class="leaf" href="#s09">09 个股总表</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s09">门槛 + 五条硬条件</a>
    </div>
  </div>

<div class="grp">相关报告</div>
  <a class="leaf" href="./价值投资ETF·选股规则.html">价值投资指数 · 逐一分析</a>
  <a class="leaf" href="./价值指数·行业周期分析.html">价值指数 · 行业周期分析</a>
</div>

<header>
  <div class="kicker">行业专项 · 投资框架</div>
  <h1>A股行业投资框架</h1>
  <div class="meta">利润/位置/趋势：截至 2026-12-04（TTM 滚动）· 估值/股息快照：2026-12-02 · 利润序列 2007-2026 · 周期结论 2026Q3 券商总结 · 报告日期 2026-12-05</div>
</header>

<div class="wrap">
<div class="crumb">
  <a href="./价值投资ETF·选股规则.html">价值投资指数 · 逐一分析</a> › 行业专项 › <span class="cur">A股行业投资框架</span>
</div>

<h2 id="s00"><span class="num">00</span>核心结论</h2>
<p class="sub">这份报告只回答一个问题：<strong>现在有哪些行业处在周期底部、利润还在下行、同时估值有安全垫——可以用大安全边际买进去</strong>。走四步筛，每步一个主题。</p>

<div class="cards">
  <div class="card"><div class="t">第 1 步 · 找底部</div><div class="v" style="font-size:17px">利润位置 ≤ 60%</div><div class="n">当前利润在 20 年区间的下半部</div><div class="d">7 个行业进入候选。</div></div>
  <div class="card"><div class="t">第 2 步 · 验方向</div><div class="v" style="font-size:17px">2026 利润同比 &lt; 0</div><div class="n">利润确实还在跌</div><div class="d">6 个行业留下。</div></div>
  <div class="card"><div class="t">第 3 步 · 看安全垫</div><div class="v" style="font-size:17px">PB 分位 ≤ 35%</div><div class="n">资产端便宜</div><div class="d">7 个行业进入最终清单。</div></div>
</div>

<div class="box warn">
  <h4>最终答案：7 个候选，只有 1 个能买</h4>
  <p><strong>可买 1 个：建筑装饰。</strong>同时满足全部九项门槛：规模 ≥200 亿、位置在底部、利润趋势为跌且持平、PB ≤35%、<strong>龙头倍数≥2x</strong>（中国建筑 2.03x）、资本开支有效（橙·转向）、年均 ROE 8.4%、股息率 3.57%、<strong>政策顺风</strong>（十五五现代化基础设施体系）。</p>
  <p><strong>不买 5 个：房地产、轻工制造、传媒、钢铁、农林牧渔。</strong>前三个数据面漂亮但倍数只有 1.08x / 1.99x / 1.01x；钢铁（1.56x）与农林牧渔（1.85x）是本版新剔除的——CR3 看着有 38% / 41%，但第一名压不住第二名，和没有龙头是同一个问题。</p>
  <p><strong>规避 3 个：通信、电子、有色金属。</strong>这三个是<strong>周期高位</strong>——利润位置 100% 但靠周期冲上来的（02.3 节）：通信周期起伏 234%（5G 建设脉冲）、有色金属 149%、电子偏离趋势 +31%。位置高 + 强周期 + 估值不便宜（PB 47%/95%/29%），是全表最需要警惕的组合。</p>
  <p class="muted"><strong>为什么真分散行业不能买：</strong>周期底部赚的是"涨价 × 产能"的利润弹性，<strong>涨价能力来自定价权</strong>——它有两个来源：碾压性龙头（倍数≥2x），或行业集中（CR3≥30%，外面抢不到食）。倍数&lt;2x <strong>且</strong> CR3&lt;30% 时两条都不占，行业一旦复苏第一轮价格战就会把回升的利润让价掉。<strong>PB 便宜只保证"资产跌不动"，不保证"有人能把资产变成利润"。</strong></p>
</div>

<div class="box">
  <h4>三句话方法论</h4>
  <p><strong>① 「周期底部」是位置，不是方向。</strong>利润位置低只说明它曾经跌到那里过，不说明现在还在跌。房地产位置 0%、医药生物位置 87%，两个都在利润下行，但一个已连跌 6 年、一个刚转正。</p>
  <p><strong>② 「利润下行」不等于「快见底」。</strong>要看降幅是在收窄还是扩大。周期股最可靠的边际改善信号是降幅收窄，它通常比价格反弹早 6~12 个月出现。</p>
  <p><strong>③ 「便宜」要看 PB 不是 PE。</strong>周期底部时利润低会把 PE 的分母撑大——钢铁 PE 分位 70%（看着贵）但 PB 分位 15%（很便宜）；房地产 PE 0.79% 极低，但那是利润快归零的假便宜。</p>
  <p><strong>④ 数据再漂亮，又散又没龙头就不买。</strong>定价权有两条证据：倍数≥2x（有碾压者）或 CR3≥30%（行业集中），满足其一即可。只有两条都不满足才剔除——因为周期底部投资的前提是"利润回升时有人能拿走大部分"，而不是"行业整体会变好"。</p>
</div>

<h2 id="sM"><span class="num">M</span>一览总表：31 个行业 × 各节结论</h2>
<p class="sub">一张表看完所有结论。行是 31 个申万一级行业，列是各章的判断，按最终结论排序。</p>
<div class="chart">
  <p class="ct">31 个行业一览表</p>
  <p class="cs">每格是那一节的结论；末列是综合判断。表头标注了对应的章节号</p>
  {tbl_master()}
  <p class="cap"><b>九列判定（● 绿＝通过，○ 橙＝中性需留意，○ 红＝危险／硬伤）</b>：① 规模见 01.2（≥200 亿）｜② 利润位置见 02.1 与 02.3（≤60% 且须为「底部」，核心）｜③ 利润趋势见 03.1–03.2（方向＋降幅合并：跌且收窄／持平）｜④ 估值 PB 见 04.2（≤35%）｜⑤ 竞争格局见 07.1（<b>倍数≥2x 或 CR3≥30%</b>）｜⑥ 资本开支见 06.1（开支×ROE：扩产+回报升才通过）｜⑦ 年均 ROE 见 07.4（≥5%，低于一票剔除）｜⑧ 股息率见 06.2（≥1.5%，不单独否决）｜⑨ 政策方向见 05.4（顺风才可买/配置，逆风一票否决）。｜数据文件 data/总表_31行业.csv。</p>
<div class="box warn">
  <h4>怎么读这张表</h4>
  <p><strong>先看末列。</strong></p>
  <p><strong>可买 1 个：建筑装饰</strong>——同时满足全部九项门槛：规模 ≥200 亿 + 位置在底部 + 利润趋势为跌且持平 + PB ≤35% + <strong>龙头倍数 2.03x</strong> + 资本开支有效 + 年均 ROE 8.4% + 股息率 3.57% + <strong>政策顺风</strong>。</p>
  <p><strong>不买 5 个：房地产、传媒、轻工制造、钢铁、农林牧渔</strong>——前三个倍数只有 1.08x / 1.01x / 1.99x；钢铁（1.56x）与农林牧渔（1.85x）虽 CR3 有 38% / 41%，但第一名压不住第二名，同属"几家平分"，被一票否决。</p>
  <p><strong>规避 3 个：通信、电子、有色金属</strong>——<strong>周期高位</strong>（见 02.3 节）：利润位置都是 100%，但靠周期脉冲冲上来的，不是趋势涨上来的。通信周期起伏 234%（2022 年利润 +293% 的 5G 建设脉冲）、有色金属 149%、电子偏离趋势 +31%。<strong>位置高 + 强周期 + 估值不便宜</strong>＝最危险的组合。</p>
  <p><strong>计算机</strong>原本是唯一的"配置"机会（趋势高位、PB 仅 14%、海康威视 2.08 倍），但本版被<b>年均 ROE 3.3%&lt;5%</b> 一票剔除——长期不赚钱的生意，估值再便宜也不碰。这就是第 ⑦ 列新增的意义。</p>
  <p><strong>关注</strong> 2 个：<strong>食品饮料</strong>（趋势高位、PB 仅 15%、降幅从 −13.8% 收窄到 −4.2%、强龙头）、<strong>公用事业</strong>（趋势高位、PB 28%、降幅持平、寡头分散）——它们方向在改善、估值便宜，只是位置还没回到底部。</p>
  <p class="muted">横着看一行能发现交叉信号：<strong>「真分散 + 连续扩产」= 最差的组合</strong>——既没龙头又分散意味着竞争激烈，还在扩产意味着供给继续增加；<strong>「倍数≥2x + 降幅收窄 + 停止扩产」= 最好的组合</strong>（建筑装饰）。</p>
</div>
<div class="box">
  <h4>为什么只有 ② 利润位置是核心判断</h4>
  <p><strong>周期位置回答"什么时候买"，波动强度和周期叠加只回答"这个行业长什么样"。</strong>这两类信息有用，但它们不能决定买不买——用它们排除行业会犯两种错：</p>
  <p><strong>① 用波动强度排除＝把周期股全排除。</strong>周期波动越大，底部机会越大——钢铁波动 97% 恰恰是它值得买的原因，而不是不该买的理由。波动强度只告诉你<strong>买入后要拿多久、仓位要多大</strong>。</p>
  <p><strong>② 用周期叠加排除＝把"变量多"和"不该买"混为一谈。</strong>叠加多条周期确实让拐点更难判断，但那是<strong>研究难度问题，不是收益问题</strong>。汽车顺 PPI＋CPI＋金融三个周期，它仍然有明确的周期位置和比亚迪 3.59 倍的龙头。叠加数只告诉你<strong>跟踪时要盯几个价格</strong>。</p>
  <p><strong>所以本表只有九列判定，全部是"要不要买"意义上的门槛。</strong>原来的「利润方向」与「降幅」已合并为「③ 利润趋势」——方向问"在不在跌"，降幅问"跌得比去年快还是慢"，必须合起来看：都在跌，收窄的是接近拐点（可买／关注），扩大的是还在恶化（再等）。方向已转正的行业降幅本来就是空的，合并后不再占一列。第 ⑥ 列资本开支回答"钱花出去有没有赚回来"，第 ⑦ 列年均 ROE 回答"这门生意长期赚不赚钱"，第 ⑧ 列股息率回答"底部等待有没有补偿"，第 ⑨ 列政策方向回答"未来国家要不要扶持它"。利润波动强度（01.4）与周期叠加个数（01.3）回答的是"这个行业长什么样"，不占本表位置——需要时回对应章节看。</p>
</div>
<div class="box">
  <h4>为什么食品饮料只是「关注」而不是「可买」</h4>
  <p>它的数据面比两个"可买"标的还好：<strong>强龙头</strong>（贵州茅台是五粮液的 6.54 倍）、<strong>PB 分位仅 15%</strong>、<strong>降幅在收窄</strong>（−13.8% → −4.2%）、股息率 4.43%、资本开支连续两年收缩、政策敏感度弱。</p>
  <p><strong>唯一卡住它的是位置这一项：利润位置 82%，性质是「趋势高位」。</strong>它的利润已从 2024 年的低点回升（2024 年 2,011 亿 → 2026 年 1,661 亿，中间虽有回落但仍高于 2023 年的 1,849 亿）。按 02.3 节的判据，这属于<strong>趋势高位而非周期高位</strong>——周期起伏只有 30%、偏离趋势 −25%，说明它不是被周期冲上去的，而是自己涨上来的。</p>
  <p><strong>所以这不是"危险"，而是"时机未到"。</strong>趋势高位的行业，利润在跌 + 估值低 = 值得等；等它再跌一波、位置回到 60% 以下，它就是第三个可买标的——而且是质量最高的一个。</p>
  <p><strong>所以它是「等位置」而不是「等方向」</strong>：方向上它已经在改善（降幅收窄），位置上它还不够低。</p>
  <p class="muted">这条也说明了四步筛选的取舍：位置门槛会把"已经跌透但正在回升"的行业挡在门外（食品饮料、煤炭、建筑材料），把"仍在底部但格局差"的挡在里面（房地产）。前者用「配置」和「关注」两档接住，后者用「不买」拦住。</p>
</div>
</div>

<h2 id="s01"><span class="num">01</span>行业地图：31 个行业的基本盘</h2>
<p class="sub">这一章只做铺垫。分四节，每节一个主题——<strong>商业模式、规模、周期属性、周期强度</strong>，节与节之间不交叉。</p>

<h3 class="sec" id="s01a">1.1 靠什么赚钱：31 个行业的商业模式</h3>
<p class="sub">每个行业说清"靠什么赚钱"和"成本或收入锚在哪"——这是判断它有没有周期的前提。</p>
<div class="chart">
  <p class="ct">31 个申万一级行业 · 商业模式与成本锚</p>
  <p class="cs">按产业链位置分组：上游 4 个、中游 6 个、下游 14 个、其他 7 个</p>
  {tbl_intro()}
  <p class="cap">「成本/收入锚」指这个行业的利润最跟着哪个价格走——这是判断它有没有周期的关键。</p>
</div>
<div class="box">
  <h4>本节结论：31 个行业只有一种赚钱方式真正跟着价格走</h4>
  <p><strong>① 卖资源</strong>（煤炭、有色、石油石化）：利润＝价格 × 产量，价格外生，波动直接放大到利润。</p>
  <p><strong>② 做加工</strong>（钢铁、基础化工、电力设备、机械）：利润＝价差，收入端和成本端都是商品价格。</p>
  <p><strong>③ 卖品牌与产品</strong>（食品饮料、家电、医药）：利润靠销量、提价能力和品牌溢价，价格波动影响小。</p>
  <p><strong>④ 提供服务与金融</strong>（银行、非银、公用事业、交通运输、社会服务）：靠利差、手续费、租金或流量赚钱，与商品价格基本无关。</p>
  <p class="muted">这四类的区分在 1.3 节会用周期属性印证——<strong>能靠提价赚钱的行业，利润波动天然小</strong>。</p>
</div>

<h3 class="sec" id="s01b">1.2 利润规模：31 个行业有多大差距</h3>
<p class="sub">这一节只讲各行业的利润体量差多少倍。<strong>不掺周期、不掺估值。</strong></p>
<div class="chart">
  <p class="ct">2025 年归母净利润规模（亿元）</p>
  <p class="cs">条形长度＝利润规模</p>
  {chart_scale()}
  <p class="cap">数据见 data/申万行业利润_20年序列.csv。</p>
</div>
<div class="box">
  <h4>本节结论：头部极度集中，尾部可以直接忽略</h4>
  <p><strong>银行 2.11 万亿一家占 31 个行业利润的 1/4</strong>，是第二名非银金融（6369 亿）的 3.3 倍；前三名（银行、非银、电子）合计超过全部行业利润的三成。</p>
  <p><strong>最大最小差 176 倍</strong>：银行 2.11 万亿 vs 美容护理 12 亿。美容护理、综合、环保三个加起来不到银行的二十分之一——<strong>它们的任何结论都会被噪音主导，本报告的最终清单里不会出现它们</strong>。</p>
  <p class="muted">这一步的意义：<strong>后面筛选时，量级太小的行业直接不用看</strong>。买一只 12 亿利润的行业，对组合没有任何实质影响。</p>
</div>

<h3 class="sec" id="s01c">1.3 周期属性：谁跟着什么价格走</h3>
<p class="sub">这一节只讲每个行业的利润受什么驱动。<strong>不掺当前位置、不掺估值。</strong></p>
<div class="box">
  <h4>周期分四类（国元证券《行业比较：行业认知》）</h4>
  <p><strong>顺 PPI</strong>——利润跟着工业品出厂价走：煤炭、有色、石油石化、钢铁、基础化工、建筑材料、机械设备、电力设备、房地产、汽车、家电。</p>
  <p><strong>顺 CPI</strong>——利润跟着消费品价格走：农林牧渔、食品饮料、汽车、家电、美容护理、电子、通信、传媒、商贸零售、医药生物、纺织服饰、轻工制造、社会服务。</p>
  <p><strong>顺金融周期</strong>——利润跟着利率与信用走：银行、非银金融、房地产、建筑装饰、电力设备、汽车。</p>
  <p><strong>与周期基本无关</strong>：社会服务（部分）、医药生物（医院）、农林牧渔（种业）。</p>
</div>
<div class="chart">
  <p class="cs">31 个行业的周期属性</p>
  {tbl_cycle()}
  <p class="cap">周期属性来自国元证券 2023-08-04；阶段与 PE/PB 分位为对照信息，来自 data/行业周期位置_全行业.csv 与 data/sw_industry_valuation_percentile.csv。</p>
</div>
<div class="box">
  <h4>本节结论：多重周期叠加是最该避开的方向</h4>
  <p><strong>多数行业是"多重周期叠加"。</strong>汽车顺 PPI＋CPI＋金融周期，家电是 PPI＋CPI＋金融周期，房地产是 PPI＋金融周期——这三个行业同时受多条线影响。</p>
  <p><strong>只受一条线约束的只有少数：</strong>煤炭/钢铁/有色只顺 PPI，食品饮料/传媒/商贸零售只顺 CPI，银行/非银只顺金融周期。</p>
  <p class="muted">叠加的周期越多，变量越多，越难判断拐点。<strong>反过来看，银行"只受金融周期约束"反而是优势</strong>——变量少，盈利就可预测。</p>
</div>

<h3 class="sec" id="s01d">1.4 周期强度：哪些行业利润最颠</h3>
<p class="sub">这一节只讲利润的波动幅度。用<strong>近 10 年利润同比增速的标准差</strong>衡量。</p>
<div class="chart">
  <p class="ct">周期强度：利润增速标准差 + 峰谷倍数</p>
  <p class="cs">条形＝近 10 年利润同比增速的标准差；右侧＝20 年最高利润 ÷ 最低利润</p>
  {chart_amplitude()}
  <p class="cap">数据见 data/申万行业利润_20年序列.csv。</p>
</div>
<div class="box">
  <h4>本节结论：31 个行业分成两拨，且与 1.3 节高度吻合</h4>
  <p><strong>强周期（标准差 ≥50%）8 个</strong>：农林牧渔（108%）、钢铁（97%）、通信（93%）、美容护理（71%）、基础化工（55%）、石油石化（51%）、煤炭（51%）、有色金属（50%）。</p>
  <p><strong>弱周期/非周期（&lt;25%）</strong>：银行（9%）、家用电器（12%）、食品饮料（13%）、机械设备（17%）、医药生物（18%）、计算机（19%）、交通运输（23%）。</p>
  <p><strong>只顺一条线的行业（银行、食品饮料）波动最小；叠加多条线的（钢铁、汽车）波动最大</strong>——这与 1.3 节的分类互相印证。</p>
  <p class="muted">一个例外：通信（93%）标准差很高但峰谷倍数只有 13.9 倍，它的利润是"上下台阶"式（5G 建设期爆发 → 运营期回落），不是"大起大落"式，性质和钢铁完全不同。</p>
</div>

<h2 id="s02"><span class="num">02</span>找周期底部：现在谁在周期的底部</h2>
<p class="sub">第一步筛选。周期底部的定义：<strong>当前利润处在自己 20 年区间的下半部</strong>。这一章只讲位置，不讲方向、不讲估值。</p>

<h3 class="sec" id="s02a">2.1 利润位置：现在在周期哪一段</h3>
<div class="chart">
  <p class="ct">31 个行业的利润位置</p>
  <p class="cs">＝（当前利润 − 20 年谷值）÷（20 年峰值 − 谷值）</p>
  {chart_pos()}
  <p class="cap">数据见 data/申万行业利润_20年序列.csv。</p>
</div>
<div class="box">
  <h4>本节结论：7 个行业进入底部候选</h4>
  <p><strong>利润位置 ≤ 60% 的共 7 个</strong>：房地产（0%）、环保（15%）、建筑材料（31%）、商贸零售（37%）、农林牧渔（43%）、美容护理（49%）、纺织服饰（50%）。</p>
  <p>按位置从低到高：<strong>房地产</strong>（0%）· 环保（15%）· 建筑材料（31%）· 商贸零售（37%）· 农林牧渔（43%）· 美容护理（49%）· 纺织服饰（50%）</p>
  <p class="muted">注意：<strong>利润位置低 ≠ 现在便宜，也 ≠ 马上要涨</strong>。房地产位置 0% 意味着利润已经跌到 20 年最低，但也意味着它跌了 6 年还没止跌。位置只回答"在周期哪一段"。</p>
</div>

<h3 class="sec" id="s02b">2.2 底部名单：7 个候选</h3>
<div class="chart">
  <p class="cs">利润位置 ≤ 60% 的行业</p>
  {tbl_bottom()}
  <p class="cap">数据见 data/申万行业利润_20年序列.csv。</p>
</div>
<div class="box">
  <h4>本节结论：候选池是 7 个，但这一步没排除任何行业</h4>
  <p><strong>7 个候选：房地产、环保、建筑材料、商贸零售、农林牧渔、美容护理、纺织服饰。</strong></p>
  <p class="muted">只有"位置"这一维是宽松的。钢铁（52%）与轻工制造（55%）位置虽在中段偏下，但它们是典型周期股底部，会在下一节因为利润仍在下行而重新出现。<strong>本节不筛掉任何行业，只标出"哪些在底部"。</strong></p>
</div>

<h3 class="sec" id="s02c">2.3 位置的质量：位置高有两种完全不同的含义</h3>
<p class="sub">"利润位置高"可能是坏事，也可能是好事——<strong>取决于这个位置是趋势累积上来的，还是周期冲上去的</strong>。这一节给出一个可算的判据。</p>
<div class="chart">
  <p class="ct">利润位置 × 周期起伏</p>
  <p class="cs">横轴＝利润位置｜纵轴＝利润相对自身趋势线的摆动幅度</p>
  {chart_pos_kind()}
  <p class="cap">数据见 data/行业位置性质.csv。计算方法：用 2013/2015/2018 三个起点分别对 ln(利润) 做线性回归，取中位数。</p>
</div>
<div class="box warn">
  <h4>本节结论：位置高要分「趋势高位」和「周期高位」，只有后者危险</h4>
  <p><strong>怎么算：</strong></p>
  <p><strong>① 周期起伏</strong>＝利润相对自身趋势线的摆动幅度（回归残差的标准差）。这个数大，说明利润是"涨上去又跌下来"的；小，说明利润基本贴着趋势走。</p>
  <p><strong>② 偏离趋势</strong>＝当前利润 ÷ 趋势线预测值 − 1。<strong>明显为正</strong>说明现在是周期冲高（超出了趋势该有的水平）；<strong>贴近或为负</strong>说明位置高是趋势给的。</p>
  <p><strong>判据：</strong>位置 ≤60% → <strong>底部</strong>（周期底部候选）；位置 &gt;60% 且（周期起伏 ≥100% <strong>或</strong> 偏离趋势 &gt;+25%）→ <strong>周期高位（危险）</strong>；否则 → <strong>趋势高位（穿越周期，正常）</strong>。</p>
  <p><strong>31 个行业分布：底部 13 个 · 趋势高位 15 个 · 周期高位 3 个。</strong></p>
</div>
<div class="chart">
  <p class="cs">位置性质总表</p>
  {tbl_pos_kind()}
  <p class="cap">「偏离趋势」为正＝当前利润超出趋势线；「周期起伏」越大＝利润摆动越剧烈；「趋势增速」为年化斜率。</p>
</div>
<div class="box">
  <h4>三个最有说服力的对照</h4>
  <p><strong>电子 vs 通信：</strong>两个都是位置 100%，但电子周期起伏仅 37%、偏离趋势 +31%、趋势增速 +16%——<strong>利润靠 AI 需求真涨上来的，位置高是成长</strong>；通信周期起伏 234%、趋势增速 +25%——<strong>利润是 5G 建设脉冲冲出来的（2022 年 +293%），位置高是脉冲</strong>。</p>
  <p><strong>银行：</strong>位置 100%，但周期起伏只有 14%（全市场最低）、偏离趋势 −2%、趋势增速 +5%——<strong>典型的稳定复利，位置高完全正常</strong>。这正是"位置高不等于危险"的最好例证。</p>
  <p><strong>有色金属：</strong>位置 100%、周期起伏 149%、偏离趋势 −6%——利润已到历史峰值且摆动剧烈，是<strong>典型的周期高位</strong>。它的 PE 分位只有 0.55%（看着极便宜），正是"利润高位 + 估值极低"这个经典陷阱。</p>
</div>
<div class="box">
  <h4>同一件事，在不同位置性质下含义相反</h4>
  <p><strong>"利润转正"本身不是坏事，坏不坏取决于它在周期的哪一段。</strong>这一点在总表③列里体现：未通过门槛时，橙色写"已转正·底部已过"（中性），红色写"已转正·冲顶"（危险）。</p>
  <p>把 31 个行业按「位置性质 × 利润是否转正」交叉，PB 分位（估值便宜程度）呈现清晰的规律：</p>
  <p><strong>底部 × 仍在跌</strong>（7 个）：PB 均值 <strong>9%</strong>——最便宜的一组，正是我们想买的。<strong>底部 × 已转正</strong>（6 个）：PB 均值 30%——底部过去了，估值回升。</p>
  <p><strong>趋势高位 × 仍在跌</strong>（7 个）：PB 均值 <strong>16%</strong>——利润在跌但估值还便宜，是"等一等"的好位置（食品饮料、非银金融、汽车）。<strong>趋势高位 × 已转正</strong>（8 个）：PB 均值 30%——穿越周期的正常状态。</p>
  <p><strong>周期高位 × 已转正</strong>（3 个）：PB 均值 <strong>57%</strong>——最贵的一组。利润被周期推向峰值，估值也跟着涨，此时进场就是接盘。</p>
  <p class="muted">一句话：<strong>利润转正在底部和趋势高位只是"时间过去了"，在周期高位才是"价格到顶了"</strong>。所以③列的绿点不是"跌是好事"，而是"跌是底部投资的必要条件"——真正决定好坏的是②列的位置性质。</p>
</div>
<div class="box">
  <h4>对判定链的修正</h4>
  <p>原先"位置 ≤60%"是一刀切，会误伤穿越周期的行业——食品饮料（趋势高位、PB 仅 15%、降幅收窄）就是被它挡住的。</p>
  <p>现在改为：<strong>只有"底部"才算底部候选；"周期高位"直接进入规避档（危险）；"趋势高位"不因位置高被否决，而是走"持有/配置"路径</strong>——因为它的利润还在往上走，估值低就是真便宜。</p>
  <p class="muted">最终新增「规避」一档：<strong>通信、电子、有色金属</strong>（周期高位）。它们的位置高、估值也不便宜（PB 47%、95%、29%），是全表最需要警惕的三个。</p>
</div>

<h2 id="s03"><span class="num">03</span>利润还在下行吗：底部 ≠ 马上反弹</h2>
<p class="sub">第二步筛选。加一个方向条件：<strong>2026 年利润同比仍为负</strong>。这一章同时看两件事——跌不跌，以及跌得是快是慢。</p>
<p class="muted"><strong>为什么正文分两节、总表却合并成一列？</strong>这两件事在逻辑上是先后两步（先确认在跌，再看跌幅变化），所以正文分开讲；但总表里 17 个利润已转正的行业，"降幅"那一格全是空的，白占一列。因此总表把它们合成「③ 利润趋势」——方向问"在不在跌"，降幅问"跌得比去年快还是慢"，一句话说清组合状态。</p>

<h3 class="sec" id="s03a">3.1 利润方向：谁在涨谁在跌</h3>
<div class="chart">
  <p class="ct">31 个行业 2026 年利润同比</p>
  <p class="cs">竖线右侧＝利润在涨，左侧＝在跌</p>
  {chart_direction()}
  <p class="cap">2026 为截至 12-04 的 TTM 滚动口径，非全年。</p>
</div>
<div class="box">
  <h4>本节结论：14 个在跌、17 个在涨，交叉后剩 6 个</h4>
  <p><strong>跌得最狠的：</strong>非银金融（−24.7%）、汽车（−28.8%）、传媒（−23.6%）、农林牧渔（−23.2%）、电力设备（−9.2%）、建筑装饰（−8.3%）、公用事业（−5.3%）、食品饮料（−4.2%）。</p>
  <p><strong>把 2.1 的位置和这一节交叉，候选缩小到 6 个</strong>：房地产（位置 0%、−18.9%）、农林牧渔（43%、−23.2%）、纺织服饰（50%、−13.3%）、传媒（53%、−23.6%）、轻工制造（55%、−15.2%）、建筑装饰（57%、−8.3%）。</p>
  <p class="muted">被这一步淘汰的三个位置够低的行业：商贸零售（位置 37% 但 2026 已 +19.0%）、建筑材料（31% 但 +22.9%）、环保（15% 但 +4.3%）——<strong>位置够低，但利润已经转正，不符合"还在下行"</strong>。</p>
</div>

<h3 class="sec" id="s03b">3.2 降幅方向：收窄还是扩大</h3>
<p class="sub">同样是下跌，跌幅在收窄和在扩大是完全不同的两件事。<strong>这一节是整个筛选里最关键的一步。</strong></p>
<div class="chart">
  <p class="ct">降幅变化：2026 同比 − 2025 同比</p>
  <p class="cs">只列 2026 年利润仍在下跌的行业；竖线右侧＝降幅在收窄</p>
  {chart_trend()}
  <p class="cap">数据见 data/申万行业利润_20年序列.csv。</p>
</div>
<div class="box">
  <h4>本节结论：把候选分成"可以买"和"还要等"两堆</h4>
  <p><strong>降幅收窄（接近拐点）：</strong>房地产（−28.3% → −18.9%）、钢铁（−40.8% → −14.9%）、食品饮料（−13.8% → −4.2%）、公用事业（−7.4% → −5.3%）、建筑装饰（−10.4% → −8.3%）、轻工制造（−16.8% → −15.2%）。</p>
  <p><strong>降幅扩大（还没到底）：</strong>农林牧渔（+41.7% → −23.2%）、传媒（+17.7% → −23.6%）、纺织服饰（+0.4% → −13.3%）、汽车（+5.1% → −28.8%）、非银金融（+63.0% → −24.7%）、电力设备（−1.7% → −9.2%）、家用电器（+9.2% → −9.7%）。</p>
  <p class="muted"><strong>降幅收窄是周期股最可靠的边际改善信号</strong>——它通常比价格上涨早 6~12 个月出现，因为股价反映预期，而降幅收窄是已经发生的实际数据。反过来，降幅扩大时 PB 再低也不该买：<strong>利润还会继续往下掉</strong>。</p>
</div>

<h2 id="s04"><span class="num">04</span>估值安全垫：便宜不便宜</h2>
<p class="sub">第三步筛选。最后一道关：<strong>资产端有没有安全垫</strong>。这一章先讲方法，再讲排序。</p>

<h3 class="sec" id="s04a">4.1 为什么看 PB 而不是 PE</h3>
<div class="box warn">
  <h4>周期底部时，PE 会骗人</h4>
  <p>PE ＝ 市值 ÷ 利润。周期底部的利润很低，<strong>分母被压小，PE 就会显得很高</strong>——这是数学必然，不是估值贵。</p>
  <p><strong>钢铁</strong>：PE 分位 70%（看着贵）但 PB 分位只有 15%（很便宜）。利润从 −40.8% 掉到 −14.9% 的过程把 PE 撑大了，PB 才反映真实的资产价格。</p>
  <p><strong>建筑材料</strong>：PE 分位 82%，PB 分位 29%。同样的道理。</p>
  <p><strong>房地产</strong>：PE 分位 0.79%（全市场最低）但 PB 分位 2.42%。<strong>这里的"极低 PE"是假象</strong>——利润快归零了，PE 的分母没了，PE 自然趋近 0。这不是便宜，是分母要消失。</p>
</div>
<div class="box">
  <h4>本节结论：统一用 PB 分位 ≤ 35% 作门槛</h4>
  <p>PB 是资产端的价格，周期底部的资产价格是真实且可比的；PE 的分母在底部不可靠。</p>
  <p>本报告统一采用 <strong>PB 分位 ≤ 35%</strong>：含义是<strong>市场给这个行业的净资产定价，比过去 10 年里 65% 的时间都便宜</strong>。</p>
  <p class="muted">代价必须说清：<strong>PB 低不代表盈利能恢复</strong>。房地产 PB 2%、农林牧渔 PB 7%，资产便宜但利润还在掉——<strong>资产端的安全垫只能保证"跌不太多"，不能保证"会涨"</strong>。这就是为什么必须和 03 章的方向条件一起看。</p>
</div>

<h3 class="sec" id="s04b">4.2 安全垫排序：谁的资产最便宜</h3>
<div class="chart">
  <p class="ct">31 个行业的 PB 历史分位</p>
  <p class="cs">越左＝资产端越便宜</p>
  {chart_safety()}
  <p class="cap">数据见 data/sw_industry_valuation_percentile.csv，2026-12-02 快照。</p>
</div>
<div class="box">
  <h4>本节结论：13 个行业有安全垫，与前两步交叉后剩 7 个</h4>
  <p><strong>PB 分位 ≤ 35% 的共 13 个</strong>，其中建筑装饰（0%）、房地产（2%）、农林牧渔（7%）、传媒（10%）、纺织服饰（11%）、钢铁（15%）、轻工制造（20%）同时通过了前三步，进入最终清单。</p>
  <p><strong>被这一步淘汰的三个</strong>：计算机（PB 14%）、医药生物（PB 10%）、环保（PB 0%）——它们资产便宜，但 <strong>2026 年利润已经转正</strong>，底部已经过去，方向条件不满足。</p>
  <p class="muted">还有 4 个被第二步淘汰：钢铁、轻工制造虽然资产便宜，但它们 2026 年利润同比为负（−14.9%、−15.2%），符合"还在下行"；而商贸零售（+19.0%）、建筑材料（+22.9%）、环保（+4.3%）利润已转正，不符合。</p>
</div>


<h2 id="s05"><span class="num">05</span>政策分析：过去谁被政策改变，未来谁在顺风里</h2>
<p class="sub">前两章把行业按「周期 / 非周期」分了类。但周期只是表象——<strong>利润为什么会大起大落，才决定了这波下行该等什么信号、什么时候能走</strong>。这一章回答：31 个行业里，有几个是政策在决定利润。</p>
<div class="box warn">
  <h4>一个反直觉的发现</h4>
  <p>直觉上应该是「政策越管，利润越颠」。但实测<strong>正好相反</strong>：</p>
  <p><strong>政策强敏感的 4 个行业，润增速标准差平均只有 23%；中敏感的 9 个平均 49%；弱敏感的 7 个平均 32%。</strong>最颠的两个行业——钢铁（97%）、通信（93%）——都不在「政策强敏感」带里。</p>
  <p><strong>为什么？</strong>因为强政策往往伴随<strong>明确的规则和明确的执行</strong>：集采有降价清单、双减有转非营利路径、碳双控有考核指标。这些一旦落地，利润的变化是<strong>一次性、可预期、有边界的</strong>——利空出尽就过去了（2019 年医药 +42%）。</p>
  <p>反而是那些「政策只在关键时点出手」的中间地带最容易颠：钢铁的限产松紧随基建和地产政策反复切换、通信的 5G 建设由运营商资本开支节奏决定——<strong>没有明确规则，只有一次次的事件</strong>。</p>
</div>
<div class="chart">
  <p class="ct">政策敏感度 × 利润波动幅度</p>
  <p class="cs">横轴＝利润增速标准差，纵轴＝政策敏感度分三档</p>
  {chart_pol_sensitivity()}
  <p class="cap">政策敏感度见 data/行业政策敏感度.csv；波动幅度由 data/申万行业利润_20年序列.csv 计算。</p>
</div>

<h3 class="sec" id="s05a">5.1 政策事件与利润反应：10 个断点</h3>
<p class="sub">下表把 2016 年至今 10 个关键政策与它落地后行业的利润反应放在一起。</p>
<div class="chart">
  <p class="cs">政策事件 → 利润反应</p>
  {tbl_policy_evidence()}
  <p class="cap">政策时点与内容来自公开发布；利润与市场反应来自 Wind、行业统计与公开研报。</p>
</div>
<div class="chart">
  <p class="ct">政策事件时间线（2016 至今）</p>
  <p class="cs">红线＝抬升利润的政策，蓝线＝压制利润的政策</p>
  {chart_policy_calendar()}
</div>

<h3 class="sec" id="s05b">5.2 20 个行业的政策敏感度与含义</h3>
<div class="chart">
  <p class="cs">政策敏感度总表</p>
  {tbl_policy()}
  <p class="cap">数据见 data/行业政策敏感度.csv。</p>
</div>

<h3 class="sec" id="s05c">5.3 政策的四种作用方式，投资含义完全不同</h3>
<div class="box">
  <h4>① 一次性关停型 —— 利空出尽就是买点</h4>
  <p><strong>代表：医药生物（集采）、社会服务（双减）</strong>。政策的做法是直接改变游戏规则，而不是慢慢挤牙膏。这类利空的特征是<strong>冲击一次性、集中、幅度巨大</strong>：医药板块指数 2018-05-29 到 2019-01-04 跌 36.79%，然后 2019 年全年涨 42.4%。</p>
  <p class="muted">投资含义：<strong>不要在利空落地时恐慌，但要确认它真落地了。</strong>判断标准是"规则是否已明确"——集采已经搞了 12 批、降价幅度有历史参照，边际冲击在递减。</p>
</div>
<div class="box">
  <h4>② 供给管制型 —— 政策直接制造周期</h4>
  <p><strong>代表：钢铁、煤炭、水泥、基础化工</strong>。这类政策不改变需求，只改变供给，所以利润波动被放大成"政策周期"。<strong>2026 年 4 月《碳达峰碳中和综合评价考核办法》是最重要的一条</strong>——它首次把碳排放双控纳入党内法规体系，党政同责、一票否决。历史上 2014-2017 考核期内约 70% 的行业实现碳排放下降，同时 PPI 回升；钢铁、非金属矿、有色的碳排放量-价格弹性绝对值最高。</p>
  <p class="muted">投资含义：<strong>政策收紧时买入、放松时卖出</strong>，而且要盯住"限产执行力度"这个高频指标。碳双控与"反内卷"如果同时收紧，钢铁、水泥、化工会有供给侧共振。</p>
</div>
<div class="box">
  <h4>③ 需求与融资管制型 —— 慢变量，不要指望拐点</h4>
  <p><strong>代表：房地产、汽车、电力设备（补贴退坡）</strong>。房地产是最极端的例子：政策放松已经发生（2024-05 新「国九条」、限价放松、收储），<strong>但利润六年累计跌 86%、至今没回来</strong>。这是因为土地财政、房价、融资三条线要同时转向，而它们转向的速度以年计。</p>
  <p class="muted">投资含义：<strong>政策放松只是必要条件，不是充分条件</strong>。看房地产要盯销量和土地成交，看汽车要盯周度零售和价格战的实际降幅。</p>
</div>
<div class="box">
  <h4>④ 监管平滑型 —— 政策让利润变可预测</h4>
  <p><strong>代表：银行、公用事业、非银金融</strong>。这类行业的政策不是制造波动，而是<strong>削减波动</strong>：银行受净息差指导、资本充足率、拨备要求约束，利润几乎不波动（标准差 9%，全市场最低）；公用事业受电价管制，煤价冲击会传导但有时滞；保险在 2026 年通过预定利率下调、分红险替代、银保「报行合一」主动降低利润对股市的敏感度。</p>
  <p class="muted">投资含义：<strong>这类行业不提供弹性，但提供确定性</strong>。银行 PE 分位 98.5% 是市场偏好抬升的重估，不是基本面变好——它的"便宜"来自极高的分母。</p>
</div>
<div class="box warn">
  <h4>回到 06 章：政策视角改变了什么</h4>
  <p><strong>① 06 章的清单里，政策风险要分开看。</strong><strong>钢铁</strong>受碳双控与反内卷影响，是<strong>政策正在收紧的方向</strong>——这既是风险也是催化，取决于执行力度；而轻工制造、建筑装饰更多是地产需求端的问题，政策能起的作用有限。</p>
  <p><strong>② 有几个"下行"根本不该等政策转向。</strong>食品饮料 2025 −13.8%、2026 −4.2%，主因是需求与人口结构，不是政策——<strong>不要把需求问题误判成政策问题然后等政策</strong>。消费税至今未落地，等它是等不到的。</p>
  <p><strong>③ 政策主导的行业，判断信号要换一套。</strong>市场型周期等"PPI 拐头""库存见底"，政策型周期等的是<strong>政策文件、细则、执行数据</strong>：集采看批次降幅与是否"反内卷"、碳双控看各省方案与考核结果、反内卷看全国统一大市场条例落地与产能调控力度。</p>
</div>


<h3 class="sec" id="s05d">5.4 未来政策方向：谁在顺风里</h3>
<p class="sub">5.1–5.3 回答的是"政策过去怎么改变了利润"，这一节换到挡风玻璃前面：<strong>未来五年，哪些行业是政策真金白银要扶持的</strong>。这一节的结果已进入总表第 ⑦ 列判定。</p>
<div class="box">
  <h4>四个维度：从"想扶持"到"真落地"再到"会不会过头"</h4>
  <p><strong>① 方向——国家规划点没点名。</strong>最硬的是十五五纲要点名的八大新兴支柱产业（新一代信息技术、新能源、新材料、智能网联新能源汽车、机器人、生物医药、高端装备、航空航天）与六大未来产业（量子科技、生物制造、氢能和核聚变能、脑机接口、具身智能、6G）；其次是专项规划单独成篇或升格为"强国"规划（如《石油天然气发展"十五五"规划》首次独立成篇）；再次是地方规划提及率（31 省中新能源 31 省全提、具身智能 25 省）。</p>
  <p><strong>② 力度——钱到位没有。</strong>政策工具分三套：给要素（补贴、产业基金、贷款贴息、园区）、造环境（减税、融资、审批提速、立标准）、拉需求（政府采购、示范区、场景开放）。最硬的四项是补贴、税收、信贷、土地。<strong>注意发文数量 ≠ 政策力度</strong>——配套工具完整的省份，哪怕发文少，力度反而更强。</p>
  <p><strong>③ 性质——是在"扶"还是在"管"。</strong>这维最容易被忽略。同样叫"政策强相关"，集采、双减、三道红线是<strong>利空</strong>，反内卷、设备更新、以旧换新是<strong>利好</strong>。医药就是活例子：2018 集采是管，2026 十五五规划 + 集采两档价差管控是扶，政策已经转向。</p>
  <p><strong>④ 风险——会不会扶持过头。</strong>政策不是越多越好。三类风险：地方没产业基础却硬上（错配）、各地重复布局（同质化）、企业一窝蜂涌入但利润率往下走还继续加码（产能过剩）。电力设备就是现成的例子——宁德时代 4.86x 有绝对赢家、政策支持强，但锂电产能过剩的教训摆在那。</p>
  <p class="muted">来源：十五五规划纲要（2026-03）、十五五专项规划、新华社 31 省产业战略扫描（2026-05）、国泰海通《产业政策分析框架与政策指数构建》、证券时报专项规划解析（2026）。</p>
</div>
<div class="box warn">
  <h4>综合判定：三个硬条件，不打分</h4>
  <p><strong>顺风（12 个）＝ 方向点名 ＋ 性质扶持 ＋ 风险非高。</strong>三条全是硬条件，满足才算政策加持。</p>
  <p><strong>逆风（7 个）＝ 政策性质是管制。</strong>一票否决——政策正在压制或限制这个行业，数据面再好也不买。</p>
  <p><strong>中性（12 个）＝ 其余。</strong>未点名、或点名但性质混合、或风险高。<strong>数据面达标也只能"关注"，不能进可买/配置档。</strong></p>
  <p class="muted">为什么不做综合打分：权重是黑箱、没有市场共识。三档判定每条都能回到规划原文复核，逐行依据见 data/行业政策方向.csv。</p>
</div>
<div class="chart">
  <p class="ct">31 个行业的未来政策方向</p>
  <p class="cs">按顺风 → 中性 → 逆风排序；末列为核心判断依据，悬停看全文</p>
  {tbl_policy_future()}
  <p class="cap">数据：data/行业政策方向.csv / .json。申万行业与规划中的产业不是一一对应，映射依据逐行写入 basis 字段，可人工复核。</p>
</div>
<div class="box">
  <h4>和 5.1–5.3 交叉看，才有完整结论</h4>
  <p><strong>高敏感 ＋ 顺风 ＝ 政策顺风车</strong>（电子、通信、计算机、机械设备）——政策既会影响它的利润，方向又是扶持，这类行业政策一出手就是催化。</p>
  <p><strong>高敏感 ＋ 逆风 ＝ 要躲的</strong>（钢铁、煤炭、建筑材料、房地产）——政策是它利润波动的主因，但方向是限产、保供、管制，波动来自"松紧切换"而不是成长。</p>
  <p><strong>低敏感 ＋ 顺风 ＝ 慢变量</strong>（公用事业、交通运输、非银金融）——政策托底但不制造弹性，适合做底仓不适合博弹性。</p>
  <p class="muted">最容易犯的错：把"政策敏感度高"当成"政策支持度高"。一个是过去被政策搅得厉害，一个是未来被政策扶持——两件事，甚至可能相反。</p>
</div>

<h3 class="sec" id="s05d">5.4 未来政策方向：谁在顺风里</h3>
<p class="sub">5.1–5.3 回答的是"政策过去怎么改变了利润"，这一节换到挡风玻璃前面：<strong>未来五年，哪些行业是政策真金白银要扶持的</strong>。这一节的结果已进入总表第 ⑦ 列判定。</p>
<div class="box">
  <h4>四个维度：从"想扶持"到"真落地"再到"会不会过头"</h4>
  <p><strong>① 方向——国家规划点没点名。</strong>最硬的是十五五纲要点名的八大新兴支柱产业（新一代信息技术、新能源、新材料、智能网联新能源汽车、机器人、生物医药、高端装备、航空航天）与六大未来产业（量子科技、生物制造、氢能和核聚变能、脑机接口、具身智能、6G）；其次是专项规划单独成篇或升格为"强国"规划（如《石油天然气发展"十五五"规划》首次独立成篇）；再次是地方规划提及率（31 省中新能源 31 省全提、具身智能 25 省）。</p>
  <p><strong>② 力度——钱到位没有。</strong>政策工具分三套：给要素（补贴、产业基金、贷款贴息、园区）、造环境（减税、融资、审批提速、立标准）、拉需求（政府采购、示范区、场景开放）。最硬的四项是补贴、税收、信贷、土地。<strong>注意发文数量 ≠ 政策力度</strong>——配套工具完整的省份，哪怕发文少，力度反而更强。</p>
  <p><strong>③ 性质——是在"扶"还是在"管"。</strong>这维最容易被忽略。同样叫"政策强相关"，集采、双减、三道红线是<strong>利空</strong>，反内卷、设备更新、以旧换新是<strong>利好</strong>。医药就是活例子：2018 集采是管，2026 十五五规划 + 集采两档价差管控是扶，政策已经转向。</p>
  <p><strong>④ 风险——会不会扶持过头。</strong>政策不是越多越好。三类风险：地方没产业基础却硬上（错配）、各地重复布局（同质化）、企业一窝蜂涌入但利润率往下走还继续加码（产能过剩）。电力设备就是现成的例子——宁德时代 4.86x 有绝对赢家、政策支持强，但锂电产能过剩的教训摆在那。</p>
  <p class="muted">来源：十五五规划纲要（2026-03）、十五五专项规划、新华社 31 省产业战略扫描（2026-05）、国泰海通《产业政策分析框架与政策指数构建》、证券时报专项规划解析（2026）。</p>
</div>
<div class="box warn">
  <h4>综合判定：三个硬条件，不打分</h4>
  <p><strong>顺风（12 个）＝ 方向点名 ＋ 性质扶持 ＋ 风险非高。</strong>三条全是硬条件，满足才算政策加持。</p>
  <p><strong>逆风（7 个）＝ 政策性质是管制。</strong>一票否决——政策正在压制或限制这个行业，数据面再好也不买。</p>
  <p><strong>中性（12 个）＝ 其余。</strong>未点名、或点名但性质混合、或风险高。<strong>数据面达标也只能"关注"，不能进可买/配置档。</strong></p>
  <p class="muted">为什么不做综合打分：权重是黑箱、没有市场共识。三档判定每条都能回到规划原文复核，逐行依据见 data/行业政策方向.csv。</p>
</div>
<div class="chart">
  <p class="ct">31 个行业的未来政策方向</p>
  <p class="cs">按顺风 → 中性 → 逆风排序；末列为核心判断依据，悬停看全文</p>
  {tbl_policy_future()}
  <p class="cap">数据：data/行业政策方向.csv / .json。申万行业与规划中的产业不是一一对应，映射依据逐行写入 basis 字段，可人工复核。</p>
</div>
<div class="box">
  <h4>和 5.1–5.3 交叉看，才有完整结论</h4>
  <p><strong>高敏感 ＋ 顺风 ＝ 政策顺风车</strong>（电子、通信、计算机、机械设备）——政策既会影响它的利润，方向又是扶持，这类行业政策一出手就是催化。</p>
  <p><strong>高敏感 ＋ 逆风 ＝ 要躲的</strong>（钢铁、煤炭、建筑材料、房地产）——政策是它利润波动的主因，但方向是限产、保供、管制，波动来自"松紧切换"而不是成长。</p>
  <p><strong>低敏感 ＋ 顺风 ＝ 慢变量</strong>（公用事业、交通运输、非银金融）——政策托底但不制造弹性，适合做底仓不适合博弹性。</p>
  <p class="muted">最容易犯的错：把"政策敏感度高"当成"政策支持度高"。一个是过去被政策搅得厉害，一个是未来被政策扶持——两件事，甚至可能相反。</p>
</div>

<h2 id="s06"><span class="num">06</span>供给端：行业还在扩产吗</h2>
<p class="sub">前面五章讲的是「利润和估值」。这一章看供给：<strong>利润在底部时，全行业有没有停止扩产</strong>——但更关键的是「<strong>钱花出去有没有赚回来</strong>」。这是原来的「退市率」换掉的原因——退市看的是"公司数量减少"，太慢、太极端；资本开支看的是"还敢不敢建新产能"，每年都在变。</p>

<h3 class="sec" id="s06a">6.1 资本开支：真出清还是假底部</h3>
<div class="chart">
  <p class="ct">31 个行业的资本开支同比（2024 / 2025）</p>
  <p class="cs">开支下降且 ROE 回升＝有效出清；开支上升但 ROE 下滑＝无效扩张</p>
  {chart_capex()}
  <p class="cap">数据来自 Wind Alice「购建固定资产、无形资产和其他长期资产支付的现金」行业合计，年度口径，2018–2025。见 data/行业资本开支_20年序列.csv。</p>
</div>
<div class="box warn">
  <h4>本节结论：不看增速本身，看「开支 × 回报」</h4>
  <p><strong>有效扩产（绿）</strong>：电子——资本开支连续两年增长（+6.3%／+16.8%），但 ROE 从 4.4% 升到 7.0%，算力需求是真来了，投的钱赚回来了。原来只按增速判「红」是错杀，本版改判通过。</p>
  <p><strong>无效扩张（红，一票否决）</strong>：银行、交通运输——开支同样在涨，ROE 却从 9.8% 降到 8.8%、7.8% 降到 6.7%，需求没来还在铺摊子，回报被摊薄。</p>
  <p><strong>扩张但回报走平（橙）</strong>：公用事业——开支两年 +10.4%／+8.8%，ROE 8.9%→8.6% 基本持平，电网投资有规划支撑但回报未兑现，本版从「不买」回到「关注」。</p>
  <p><strong>连续两年收缩（绿）</strong>：建筑材料、房地产、传媒、食品饮料、电力设备、医药生物、基础化工、石油石化、通信、钢铁等——供给端在实打实地退，价格才有回升的基础。</p>
  <p class="muted">周期反转链条里卡住的那一步：利润见底只是起点。资本开支是「动作」，ROE 是「效果」——只有两者同向向上，扩产才是真景气，否则就是新增供给压垮价格。</p>
</div>

<h3 class="sec" id="s06b">6.2 股息率：底部等待有没有补偿</h3>
<div class="chart">
  <p class="ct">31 个行业的股息率</p>
  <p class="cs">便宜之外，等的两三年有没有分红</p>
  {chart_div_yield()}
  <p class="cap">数据截至 2026-12-02，来源 data/sw_industry_valuation_percentile.csv。</p>
</div>
<div class="box">
  <h4>本节结论：股息率补的是 PB 看不到的东西</h4>
  <p><strong>PB 说"资产便宜"，股息率说"等的这段时间有没有补偿"</strong>。煤炭 5.01%、银行 4.66%、食品饮料 4.43%、纺织服饰 4.10%、家用电器 3.97%、石油石化 3.70%、建筑装饰 3.57%——底部横盘时，这些分红能覆盖时间成本。</p>
  <p><strong>计算机 1.22%、综合 1.16%、电子 0.60%</strong> 股息率最低。但这一项<strong>不单独否决</strong>——成长型行业本来就不靠分红，股息率只是提醒：如果你打算在底部长期持有，这些行业拿不住。</p>
  <p class="muted">注意周期顶部的陷阱：利润冲高时股息率会虚高，必须和利润位置一起看，不能单用。</p>
</div>

<h3 class="sec" id="s06c">6.3 全表：供给与补偿</h3>
<div class="chart">
  <p class="cs">按供给判定排序，红→橙→绿</p>
  {tbl_capex_div()}
  <p class="cap">判定规则：资本开支绿＝连续两年收缩，或开支涨＋ROE 涨（有效扩产）；红＝开支涨＋ROE 降（无效扩张，一票否决）；橙＝其余。年均 ROE 绿≥8%、橙 5%~8%、红&lt;5%（一票剔除）。股息率绿≥3%、橙 1.5%~3%、红&lt;1.5%。</p>
</div>

<h2 id="s07"><span class="num">07</span>竞争格局：有没有龙头，决定怎么买</h2>
<p class="sub">前面六章讲的是"这个行业赚不赚钱、便不便宜"。这一章换一个角度：<strong>这个行业里有没有能横扫的龙头</strong>。这决定了周期底部买入时，是"买龙头"还是"只能分散买"。</p>
<p class="muted"><strong>判定口径（本版修正）：定价权有两条独立的证据，满足其一即通过。</strong>第一条<strong>龙头倍数＝第 1 名 ÷ 第 2 名市值，≥2x</strong>——老大体型碾压老二，复苏时它能拿走大部分利润（绿）。第二条<strong>CR3＝前三家合计占比，≥30%</strong>——行业本身集中，外面小公司抢不到食，竞争少（橙，通过但需留意）。只有两条都不满足（倍数&lt;2 且 CR3&lt;30%）才判"真分散"剔除。<strong>为什么不能只看倍数：</strong>银行 CR3 高达 49% 但倍数只 1.15x、建材 CR3 33% 但倍数 1.31x——这两个行业 8 年均 ROE 有 10.5%／10.3%，比所有"寡头分散"行业都赚钱，只按倍数判会把它们错杀。数据也支持：四类格局里强龙头平均 ROE 10.4%、有集中度的平分 8.2%、寡头分散 7.1%、真分散 5.2%——<strong>CR3 高不比倍数高差</strong>。</p>

<h3 class="sec" id="s07a">7.1 龙头倍数：谁有绝对赢家</h3>
<div class="chart">
  <p class="ct">31 个行业的竞争格局</p>
  <p class="cs">CR1＝第 1 大公司市值占比；CR3＝前 3 大合计；龙头倍数＝第 1 名 ÷ 第 2 名市值</p>
  {tbl_conc()}
  <p class="cap">数据来自 Wind Alice 2026-12-04：各行业前 3 大公司总市值、占行业总市值比重、行业总市值、上市公司家数。数据见 data/行业竞争格局.csv。</p>
</div>
<div class="box">
  <h4>本节结论：13 个有碾压龙头（绿），5 个行业集中但无碾压者（橙），13 个真分散（红）</h4>
  <p><strong>绿档 13 个：强龙头 6 个 + 寡头分散 7 个。</strong>强龙头是 CR3≥50% 的几家垄断——石油石化 83.7%（中国石油一家占 49.1%）、煤炭 70.3%、食品饮料 58.7%（茅台是五粮液的 <strong>6.54 倍</strong>）、家用电器 57.2%、通信 51.4%、综合 59.7%。寡头分散是 CR3&lt;50% 但倍数≥2——电力设备（宁德时代 4.86x）、汽车（比亚迪 3.59x）、公用事业（长江电力 3.45x）、电子（3.26x）、有色金属（2.49x）、计算机（海康威视 2.08x）、建筑装饰（中国建筑 2.03x）。<strong>这两类都是"一家说了算"。</strong></p>
  <p><strong>橙档 5 个：行业集中但没有碾压者。</strong>银行（CR3 49.1%、倍数 1.15x）、农林牧渔（40.7%、1.85x）、非银金融（36.4%、1.03x）、钢铁（38.0%、1.56x）、建筑材料（32.6%、1.31x）——第一名压不住第二名，但前三家加起来占了三到五成，长尾抢不到食。银行年均 ROE 10.5%、建材 10.3%，赚钱能力不输绿档，因此<strong>通过但需留意</strong>：复苏时要盯头部之间会不会打价格战。</p>
  <p><strong>倍数&lt;2x（18 个）：原来的"有龙头"5 个 + "无龙头"13 个。</strong>这 18 个共同特征是第一名压不住第二名——原"有龙头"里，农林牧渔 1.85x、钢铁 1.56x、建材 1.31x、银行 1.15x、非银 1.03x；原"无龙头"里，传媒 <strong>1.01x</strong>、交通运输 1.03x、环保 1.03x、房地产 1.08x 等。</p>
  <p class="muted"><strong>关键修正：CR3≥30% 不等于有龙头。</strong>银行 CR3 49% 看着集中，但工行只是第二名的 1.15 倍；钢铁 CR3 38%，宝钢 1.56 倍——第一名都没有碾压性优势，复苏时凭什么让别人让价？所以这一版把"有龙头"并入"几家平分"，不再放行。代价是钢铁从"可买"降为"不买"，可买名单只剩建筑装饰（2.03x）。</p>
</div>

<h3 class="sec" id="s07b">7.2 集中度与盈利质量：相关，但不必然</h3>
<div class="chart">
  <p class="ct">竞争格局 × 周期位置</p>
  <p class="cs">横轴＝CR3（越右越集中）· 纵轴＝利润位置（越下越接近底部）</p>
  {chart_conc_scatter()}
  <p class="cap">数据见 data/行业竞争格局.csv 与 data/申万行业利润_20年序列.csv。</p>
</div>
<div class="box warn">
  <h4>本节结论：CR3 与行业 ROE 正相关 r = +0.44，但区分度有限</h4>
  <p>把 31 个行业放在一起算，<strong>集中度越高，行业整体越赚钱</strong>：CR3 ↔ 行业 ROE（利润÷市值）相关系数 <strong>+0.440</strong>；CR3 ↔ 利润波动幅度 +0.251。<strong>龙头地位稳固的行业，利润质量更好、波动更小。</strong></p>
  <p><strong>但也有反例，不能简单套用：</strong></p>
  <p><strong>石油石化 CR3 83.7% 最高，却处在利润高位（99%）</strong>——集中度高不代表现在便宜。<strong>基础化工 CR3 只有 12.7%（倍数 1.40x），行业 ROE 却高达 8.5%</strong>——说明这个行业的问题不是竞争格局，而是<strong>处在强周期高点</strong>（2026 利润 +31%，位置 100%）。</p>
  <p class="muted">这与国信证券的现成结论一致：他们用 HHI 指数测出"高度竞争最突出的是钢铁、建材、纺服、美护"（盈利下滑同时仍过度扩张产能）——<strong>我的数据里这四个行业 CR3 分别是 38%、32.6%、21.1%、26.7%，全在中低区间</strong>，两种口径互相印证。</p>
</div>

<h3 class="sec" id="s07c">7.3 龙头倍数：一个容易被忽略的指标</h3>
<div class="box">
  <h4>为什么 CR3 之外还要看"龙头倍数"</h4>
  <p>CR3 高有两种截然不同的原因：</p>
  <p><strong>① 第 1 名一家独大</strong>（倍数高）——贵州茅台是五粮液的 6.54 倍、中国神华是陕西煤业的 3.89 倍、宁德时代是国电南瑞的 4.86 倍。这类行业<strong>买龙头就等于买行业</strong>，龙头享受定价权。</p>
  <p><strong>② 前几名体量接近</strong>（倍数低）——交通运输 1.03x、非银金融 1.03x、传媒 1.01x、纺织服饰 1.04x。这类行业 CR3 可能不低（交通运输 22.3%、非银 36.4%），但<strong>没有一家能说了算</strong>，买谁都可能被对手打价格战。</p>
  <p><strong>第三类：生意高度集中但市值被打散</strong>——电力设备 CR3 只有 23.1%，但宁德时代是第 2 名的 4.86 倍、比亚迪是第 2 名的 3.59 倍。<strong>生意是寡头的（宁德、比亚迪各占一个细分），但投资逻辑多元（市值分散在多家）</strong>。这类行业龙头溢价最明显。</p>
</div>
<div class="box warn">
  <h4>回到最终清单：真分散的一律不买</h4>
  <p><strong>本版修正了只看倍数的偏差。</strong>银行（1.15x／CR3 49.1%）、建材（1.31x／32.6%）、农林牧渔（1.85x／40.7%）倍数不到 2x，但行业集中、年均 ROE 分别有 10.5%／10.3%／5.8%，本版改判通过。真正被剔除的是<strong>倍数&lt;2 且 CR3&lt;30% 的 13 个行业</strong>：房地产（1.08x／21.7%）、传媒（1.01x／15.2%）、纺织服饰（1.04x／21.1%）等——既没有碾压者，行业又散，复苏时利润会被价格战分掉。</p>
  <p><strong>为什么"倍数&lt;2x 且 CR3&lt;30%"就不能买？</strong>周期底部投资的核心前提是<strong>"利润回升时，有人能拿走大部分"</strong>。两条定价权证据都不占意味着：</p>
  <p><strong>① 无法确认赢家</strong>——358 家公司里第一名只是第二名的 1.01 倍（传媒），你不知道复苏的利润会落到谁头上。</p>
  <p><strong>② 利润回升会被价格战吃掉</strong>——既无碾压龙头、行业又散，一旦回暖各家抢份额 → 涨价收益被让价。周期股的利润弹性来自"涨价 × 产能"，没有定价权就没有涨价能力。</p>
  <p><strong>③ 安全垫是假的</strong>——PB 低只保证"资产便宜"，但资产便宜不等于有人能把它变成利润。传媒的资产会被 1.01x 的价格战消耗掉。</p>
  <p><strong>最终清单因此从 7 个收缩到 1 个：建筑装饰（中国建筑是第 2 名的 2.03 倍）。</strong>钢铁虽数据面达标且 CR3 38% 已通过格局关，但政策逆风仍判不买；农林牧渔（CR3 40.7%）本版改判通过，但降幅还在扩大，列为"再等"——它是下一批最值得看的。电力设备（宁德时代 4.86x）有绝对赢家，同样因降幅扩大在"再等"。</p>
  <p><strong>反向风险也要说清</strong>：中金的实证发现，<strong>高集中度行业里高资本开支 → 下一期 ROE 提升；中低集中度行业里高资本开支 → 下一期 ROE 下降</strong>。所以有绝对赢家的行业如果集体扩产（锂电的产能周期），<strong>格局优势会被新增供给抹平</strong>——买龙头不等于安全，要同时看资本开支方向。</p>
  <p class="muted">最后一条口径提醒：本节的集中度用<strong>市值</strong>计算，与现成报告用<strong>营收/产量</strong>（真实市场份额）不同。市值口径回答的是"这个行业的钱往哪集中"，不是"谁抢了谁的份额"——两个口径各有用途，且方向一致（前述国信 HHI 结论即交叉印证）。</p>
</div>

<h3 class="sec" id="s07d">7.4 年均 ROE：这门生意长期赚不赚钱</h3>
<p class="sub">前面几节讲的是"现在贵不便宜、谁说了算"。这一节换个尺度：<strong>把八年 ROE 平均，看这门生意长期是不是好生意</strong>。本版起它是第 ⑦ 列判定项：<strong>年均 &lt;5% 直接剔除</strong>，≥5% 不额外加分。</p>
<div class="chart">
  <p class="ct">31 个行业的 ROE 八年均值与最新值</p>
  <p class="cs">均值看长期生意质量，黑点看当下位置</p>
  {chart_roe_avg()}
  <p class="cap">数据来自 Wind Alice 申万一级行业 ROE（整体法），2018–2025 年度，见 data/行业ROE_8年序列.csv。</p>
</div>
<div class="box">
  <h4>本节结论：年均 ROE 管"这门生意能不能碰"，不管"现在买不买"</h4>
  <p><strong>第一档 15%+：食品饮料 20.5%、家用电器 16.3%</strong>——长期高回报、波动还小（σ 1.4 / 1.1），是典型的好生意。护城河来自品牌，不靠周期。</p>
  <p><strong>第二档 8~13%：煤炭 13.3%、银行 10.5%、建材 10.3%、有色 9.8%</strong>——回报不低但波动大。煤炭 σ 4.0，2022 年冲到 21.7%、2025 年回落到 8.4%，<strong>年均高不等于年年高</strong>，这正是周期行业的特征。</p>
  <p><strong>垫底：房地产 −0.6%、综合 −1.3%</strong>——八年下来不赚钱。年均 ROE 为负的行业，PB 再便宜也要小心，因为净资产在持续缩水。</p>
  <p><strong>进判定链的正确用法是设门槛，不是排序：</strong>年均 &lt;5% 剔除——计算机 3.3%、传媒 2.0%、房地产 −0.6% 这类长期不回报的生意，PB 再便宜也不碰。≥5% 只算及格，不因为 ROE 高就去追——食品饮料 20.5% 仍是全表最高，但它在周期高位、PB 15%，照样只能"关注"。</p>
  <p class="muted">为什么用<strong>八年均值</strong>而不是最新一年：单年 ROE 是同步指标，生意最差那年也最难看，而那常常正是买点——用它筛会把底部行业全排除。八年平均抹平了周期波动，回答的是"这门生意长期赚不赚钱"，和"何时买"是两件事，正好分工。</p>
</div>

<h2 id="s08"><span class="num">08</span>最终清单：7 个候选，1 个可买</h2>
<p class="sub">四步筛完的结果，再加一条硬规则：<strong>倍数&lt;2x 且 CR3&lt;30% 的真分散行业一律不买</strong>。每个行业写清<strong>买它的理由</strong>和<strong>最大的风险</strong>。</p>
<div class="chart">
  <p class="ct">最终清单 · 7 个行业</p>
  <p class="cs">按 PB 分位从低到高排序</p>
  {tbl_final()}
  <p class="cap">筛选条件：① 利润位置 ≤ 60%（周期底部）；② 2026 年利润同比 &lt; 0（仍在下行）；③ PB 分位 ≤ 35%（安全边际）；④ 2025 年利润 ≥ 100 亿（有实质体量）。数据见 data/底部筛选_最终清单.csv。</p>
</div>
<div class="box warn">
  <h4>结论：7 个候选，只剩 1 个能买</h4>
  <p><strong>可买 1 个：建筑装饰。</strong>满足全部九项门槛——规模 ≥200 亿、位置在底部（57%）、利润趋势跌且持平、PB ≤35%（0%）、<strong>龙头倍数 2.03x</strong>、资本开支有效、年均 ROE 8.4%、股息率 3.57%、<strong>政策顺风</strong>。</p>
  <p><strong>不买 5 个：房地产、轻工制造、传媒、钢铁、农林牧渔。</strong>前三个倍数 1.08x / 1.99x / 1.01x；钢铁（1.56x）与农林牧渔（1.85x）数据面达标但第一名压不住第二名，同属"几家平分"，被 07 章规则一票否决。</p>
  <p class="muted"><strong>为什么这一条不能松</strong>：周期底部买入赚的是"涨价 × 产能"的利润弹性，而<strong>涨价能力来自定价权，定价权来自龙头地位</strong>。没有龙头的行业一旦复苏，第一轮价格战就会把回升的利润让价掉——你等到的基本面改善，可能已经被竞争消灭了。<strong>PB 便宜只保证"资产跌不动"，不保证"有人能把资产变成利润"。</strong></p>
  <p><strong>下一个该看的是农林牧渔</strong>（PB 7%、牧原 1.85 倍有龙头），它唯一的障碍是降幅还在扩大——等猪价企稳、利润降幅收窄，它就是第三个可买标的。</p>
</div>
<div class="box">
  <h4>最后两句</h4>
  <p><strong>① 这份清单的边界。</strong>它只回答"哪些行业在周期底部、利润还在跌、资产便宜"，不回答"该买哪只股票"、不回答"该配多少"。行业筛完还要落到个股层面——同是钢铁，龙头和尾部公司的资产负债表完全不同。</p>
  <p><strong>② 最大的系统性风险。</strong>如果宏观层面出现全面衰退，这 7 个行业会同时下行——<strong>它们都是"下行行业"，不是"防御行业"</strong>。真正的分散要靠加上银行、公用事业、食品饮料这类利润稳定的行业（见 01.4 节的弱周期组）。</p>
  <p class="muted">本报告基于公开数据与公开研报，不构成买卖建议。</p>
</div>


<h2 id="s09"><span class="num">09</span>个股总表：门槛 + 五条硬条件</h2>
<p class="sub">行业判完还要落到公司。这一节只做一件事：<strong>把三个行业筛出的 51 家公司放在同一张表里，每个指标各自一列</strong>：市值、PE（含 10 年分位）、PB（含 10 年分位）、股息率、8 年均 ROE、ROE 波动 CV、利润同比、相对超额、ROIC、毛利率波动 σ、所有者盈余、有息负债率全部拆开，方便逐项复核。表里只保留<strong>最终建议</strong>一列。判定分三道：门槛先跑一遍，巴芒四条件再跑一遍，ROE 波动 CV 最后再筛一遍，三道都过才给出买入或关注。<strong>估值门槛不再用 PE&lt;25／PB&lt;1 的绝对值，改用 10 年历史分位 &lt;30%</strong>——同一个倍数在不同行业、不同年代含义完全不同，分位才回答"现在贵不贵"。<strong>利润拐点也不只看绝对同比：利润转正为买入；利润虽跌但跑赢所属申万二级行业 ≥5pct，也算买入</strong>。巴芒硬条件：ROIC 八年均值 ≥8%、毛利率波动 σ≤6、有息负债率 ≤40%；第五条件 ROE 波动 CV≤0.30。<strong>盈余收益率（8 年均盈余 ÷ 当前市值）设三档：≥3% 绿不降级、2%~3% 橙降为关注、&lt;2% 红剔除</strong>——3% 一刀切太狠（茅台 2.9% 差 0.1 个点被剔），改成橙色保留但不给买入。<strong>分红融资比（8 年累计分红 ÷ 8 年累计股权融资）同样三档：≥1 绿不降级（分红盖过融资）、0.5~1 橙降为关注、&lt;0.5 红剔除</strong>——它回答"这股票是用来分红还是融资"：贵州茅台 410 倍、山西汾酒 193 倍是纯回报股东；中国建筑只有 1.43 倍，分红 3592 亿的同时融资 2512 亿，几乎把分红又借了回去。盈余收益率为相对数，避免大公司绝对盈余高却回报薄；51 家四指标与分红融资数据已全部补齐。只数过线条数，不设权重。全表按最终建议排序，同档按 8 年均 ROE 从高到低。</p>
<div class="chart">
  <p class="ct">三行业候选公司 · 一张总表</p>
  <p class="cs">绿＝指标过线/买入　橙＝关注　红＝剔除；PE/PB 分位 &lt;30% 绿、≥30% 红；盈余收益率 ≥3% 绿、2%~3% 橙（降为关注）、&lt;2% 红；分红融资比 ≥1 绿、0.5~1 橙（降为关注）、&lt;0.5 红；相对超额 ≥+5pct 绿、0~5pct 橙、&lt;0 红；鼠标悬停可看失败项</p>
  {STOCK_TABLE}
  <p class="cap">估值与历史分位截至 2026-12-04；ROE、ROE 波动 CV 与巴芒四指标为 2018–2025 年报口径；利润同比与二级行业同比为 2025 年报。新门槛：三行业统一 PE 10 年分位 &lt;30% 且 PB 10 年分位 &lt;30%，再叠加股息率（建筑装饰/公用事业 ≥3%、食品饮料 ≥2%）与 8 年均 ROE（建筑装饰/公用事业 ≥10%、食品饮料 ≥20%）；历史样本不足 5 年（约 1214 个交易日）不参与分位判定。PE/PB 分位＝当前值在 2016-12-05 至 2026-12-04 日频序列中的序位占比，按 Wind Alice 取数，明细见 data/个股_估值历史分位.csv/.json（华润新能源仅 106 天、华电新能 338 天、陕西能源 887 天等已标注）。硬条件：ROIC≥8%／毛利率σ≤6／有息负债率≤40%／ROE 波动 CV≤0.30；盈余收益率三档：≥3% 绿、2%~3% 橙（降为关注）、&lt;2% 红（剔除）；分红融资比三档：≥1 绿、0.5~1 橙（降为关注）、&lt;0.5 红（剔除），融资为 0 记纯分红。分红与融资均为 2018–2025 现金流量表累计口径，数据见 data/个股_分红融资比.csv/.json。51 家四指标序列均为 2018–2025 年报，华润新能源仅 2021 年起 5 年已标注；大唐发电 2022 年 ROIC 114% 为 Wind 异常值，未静默修正（该公司已被有息负债率剔除）。二级行业为申万口径，相对超额＝公司 2025 利润同比 − 所属二级行业 2025 利润同比，单位百分点（pct）；食饮/公用二级同比取 data/四个行业_二级利润序列.csv，建筑装饰取 Wind 2026-12-05。另有一组白酒板块口径 −24.1%，与申万白酒Ⅱ −15.8% 方向一致、幅度不同，本表统一用申万口径。所有者盈余＝经营现金流净额 − 资本开支。</p>
</div>
<div class="box">
  <h4>本节结论：盈余率改三档，买入 1 家、关注 4 家</h4>
  <p><strong>最终建议：买入 {STOCK_COUNTS['final']['买入']}、关注 {STOCK_COUNTS['final']['关注']}、剔除 {STOCK_COUNTS['final']['剔除']}。</strong>唯一买入是山西汾酒：ROIC 35.6%、毛利率 σ 3.1、盈余收益率 3.4%、有息负债率 0.4%，全在绿档。</p>
  <p><strong>关注档 4 家：贵州茅台、东鹏饮料、海天味业、今世缘。</strong>它们门槛和其余硬条件都过了，只是盈余收益率落在 2%~3% 橙档——茅台 2.9%、海天 2.6%、今世缘 2.4%、东鹏 2.2%。3% 一刀切时这四家全被剔除，其中茅台只差 0.1 个点；改成橙色更合理：留着，但不给买入。</p>
  <p><strong>分红融资比这一条目前没刷掉人，但把管理层态度看清楚了。</strong>茅台 410 倍、汾酒 193 倍几乎是纯回报；今世缘融资为 0，纯分红。四家关注档分红融资比都 &gt;1，分红盖过融资。反过来中国建筑只有 1.43 倍——分红 3592 亿同时融资 2512 亿，等于把分红又借了回去；中国铁建 0.74 倍、中国电建 0.64 倍，融资大于分红。红档 (&lt;0.5) 11 家全是公用事业和建筑央企。</p>
  <p class="muted">盈余收益率＝8 年均所有者盈余 ÷ 当前市值，所有者盈余＝经营现金流净额 − 资本开支；≥3% 绿、2%~3% 橙、&lt;2% 红，橙档保留为关注。分红融资比＝8 年累计分红 ÷ 8 年累计股权融资，≥1 绿、0.5~1 橙、&lt;0.5 红。51 家四指标 2018–2025 年报口径，华润新能源仅 5 年已标注；大唐发电 2022 年 ROIC 114% 为 Wind 异常值，未静默修正。表里的买入是本行业动作建议，不是涨跌预测。</p>
</div>
</div></body></html>'''

open(OUT,'w',encoding='utf-8').write(BODY)
print('已生成',OUT,len(BODY))
print('分组数',len(GROUPS),[len(g) for g in GROUPS])
print('行业数',len(ORDER))
