# -*- coding: utf-8 -*-
"""生成纯A股行业分析报告：A股行业周期分析.html"""
import json,csv,collections,re,os

BASE='/Users/openclaw002/projects/stock-value-research'
SRC=f'{BASE}/价值投资ETF·选股规则.html'   # 复用样式
OUT=f'{BASE}/A股行业周期分析.html'

s=open(SRC,encoding='utf-8').read()
css=s[s.index('<style>')+7:s.index('</style>')]

# ---------- 数据 ----------
SER=collections.defaultdict(dict)
for r in csv.DictReader(open(f'{BASE}/data/申万行业利润_20年序列.csv',encoding='utf-8')):
    if r['net_profit_yi']: SER[r['industry']][int(r['year'])]=float(r['net_profit_yi'])
VAL={r['sector']:r for r in csv.DictReader(open(f'{BASE}/data/sw_industry_valuation_percentile.csv',encoding='utf-8'))}
CYC=list(csv.DictReader(open(f'{BASE}/data/价值100_行业周期位置.csv',encoding='utf-8')))
FOOD=json.load(open(f'{BASE}/data/食品饮料_行业利润.json',encoding='utf-8'))

# 行业按 2025 利润降序
def y25(ind):
    d=SER[ind]; return d.get(2025) or d.get(2024) or 0
ORDER=sorted(SER,key=lambda i:-y25(i))

# ---------- 图：每组一张多行业曲线（指数化，2007=100） ----------
PALETTE=['#1b3a5c','#b91c1c','#15803d','#b45309','#6d28d9','#0e7490','#be185d','#4d7c0f','#a16207','#334155']

def multi_line(inds):
    """组内各行业归母净利润（亿元）叠在一张图上，线性轴，绝对金额"""
    W,H=1000,500; L,R,T,B=72,148,34,120
    yrs=list(range(2007,2027))
    series=[]
    for ind in inds:
        d=SER.get(ind,{})
        if not d: continue
        series.append((ind,[d.get(y) for y in yrs]))
    if not series: return ''
    allv=[v for _,vs in series for v in vs if v is not None]
    hi=max(allv); lo=min(min(allv),0)
    # 负值年份（如钢铁 2015 的 −508）会把轴拉爆：轴下界收在负值的 1/3 处，极端点单独标注
    neg=min(allv)
    # 负值年份留出专门的标注带：轴下界取负值的 1/3，负值点画在轴底
    axis_lo = min(lo,0) if neg > -0.25*hi else neg/3
    if axis_lo>0: axis_lo=0
    # 底部为负值标注预留空间
    hi=hi*1.06
    rng=(hi-axis_lo) or 1
    def X(i): return L+(W-L-R)*i/(len(yrs)-1)
    def Y(v): return T+(H-T-B)*(1-(v-axis_lo)/rng)
    def fmt(v):
        av=abs(v)
        if av>=10000: return f'{v/10000:.1f}万亿'
        if av>=1000: return f'{v:,.0f}'
        return f'{v:,.0f}'
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    # 网格 + Y 轴
    for k in range(6):
        y=T+(H-T-B)*k/5; v=hi-rng*k/5
        out.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#eef1f5"/>')
        out.append(f'<text x="{L-8}" y="{y+4:.1f}" text-anchor="end" font-size="10.5" fill="#6b7885">{fmt(v)}</text>')
    # 零轴
    if axis_lo<0:
        yz=Y(0)
        out.append(f'<line x1="{L}" y1="{yz:.1f}" x2="{W-R}" y2="{yz:.1f}" stroke="#c8d0d8" stroke-width="1.1"/>')
        out.append(f'<text x="{L-8}" y="{yz+4:.1f}" text-anchor="end" font-size="10" fill="#9aa5b1">0</text>')
    # 口径切换竖线
    bx=(X(yrs.index(2016))+X(yrs.index(2017)))/2
    out.append(f'<line x1="{bx:.1f}" y1="{T-4}" x2="{bx:.1f}" y2="{H-B}" stroke="#c8d0d8" stroke-width="1.1" stroke-dasharray="4 3"/>')
    out.append(f'<text x="{bx+4:.1f}" y="{T-4}" font-size="9" fill="#a8b3bd">口径切换</text>')
    # 曲线
    for k,(ind,vs) in enumerate(series):
        col=PALETTE[k%len(PALETTE)]
        segs=[];cur=[]
        for i,v in enumerate(vs):
            if v is None:
                if cur: segs.append(cur); cur=[]
            else: cur.append(f'{X(i):.1f},{Y(v):.1f}')
        if cur: segs.append(cur)
        for sg in segs:
            out.append(f'<polyline points="{" ".join(sg)}" fill="none" stroke="{col}" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round"/>')
        # 末点
        last=None
        for i in range(len(vs)-1,-1,-1):
            if vs[i] is not None: last=i; break
        if last is not None:
            out.append(f'<circle cx="{X(last):.1f}" cy="{Y(vs[last]):.1f}" r="3.4" fill="{col}"/>')
        # 负值极小点：画在轴底加向下箭头
        if neg<axis_lo:
            for i,v in enumerate(vs):
                if v is not None and v<axis_lo:
                    yy=max(Y(v),H-B-2)
                    out.append(f'<circle cx="{X(i):.1f}" cy="{yy:.1f}" r="3.6" fill="#b91c1c"/>')
                    out.append(f'<path d="M{X(i):.1f},{yy+4} l0,8 m-3,-3 l3,3 l3,-3" stroke="#b91c1c" stroke-width="1.2" fill="none"/>')
                    # 文字放在轴底以下、与年份行分开
                    out.append(f'<text x="{X(i):.1f}" y="{H-B+34:.1f}" text-anchor="middle" font-size="9.5" fill="#b91c1c">{v:,.0f}亿</text>')
    # 年份标签
    for i,y in enumerate(yrs):
        if y%2==1 or y==2026:
            out.append(f'<text x="{X(i):.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10.5" fill="#9aa5b1">{y}</text>')
    # 右侧图例
    lx=W-R+8; ly=T+4
    for k,(ind,vs) in enumerate(series):
        col=PALETTE[k%len(PALETTE)]
        d=SER[ind]
        v25=d.get(2025); v26=d.get(2026)
        hi_y=d.get(2024) or d.get(2022)
        out.append(f'<line x1="{lx}" y1="{ly-4}" x2="{lx+16}" y2="{ly-4}" stroke="{col}" stroke-width="2.4"/>')
        out.append(f'<text x="{lx+21}" y="{ly}" font-size="11" fill="#12181f">{ind}</text>')
        out.append(f'<text x="{lx+21}" y="{ly+13}" font-size="9.5" fill="#6b7885">2025 {v25:,.0f}亿</text>')
        if v26 is not None and v25:
            ch=(v26/v25-1)*100
            cc='#b91c1c' if ch>=0 else '#15803d'
            out.append(f'<text x="{lx+21}" y="{ly+26}" font-size="9.5" fill="{cc}">2026 {v26:,.0f}亿 {ch:+.0f}%</text>')
        ly+=42
    # 底部说明
    out.append(f'<text x="{L+8}" y="{H-B+58}" font-size="9.5" fill="#9aa5b1">纵轴＝归母净利润（亿元，绝对金额）；不同颜色＝不同行业；竖虚线＝口径切换（2016/2017）。</text>')
    out.append(f'<text x="{L+8}" y="{H-B+73}" font-size="9.5" fill="#9aa5b1">右图例给出各行业 2025、2026 的实际利润与同比变化；曲线末点为 2026 年（截至 12-02 的滚动口径）。</text>')
    out.append(f'<text x="{L+8}" y="{H-B+88}" font-size="9.5" fill="#9aa5b1">利润为负的年份以轴底红点＋箭头单独标注；本组内各行业量级相近，曲线高度可直接比较。</text>')
    out.append('</svg>')
    return ''.join(out)

def group_table(inds):
    """组内各行业关键数值表"""
    out=[]
    out.append('<table><thead><tr><th class="l">行业</th><th>2025 利润（亿）</th><th>20 年峰值</th><th>20 年谷值</th><th>峰值年份</th><th>当前 vs 峰值</th></tr></thead><tbody>')
    for ind in sorted(inds,key=lambda x:-(SER[x].get(2025) or 0)):
        d=SER[ind]; ys=sorted(d); vs=[d[y] for y in ys]
        hi=max(vs); li=vs.index(hi); lo=min(vs)
        v25=d.get(2025)
        pos=(v25/hi*100) if (v25 and hi>0) else None
        color='#b91c1c' if (pos is not None and pos>=85) else ('#15803d' if (pos is not None and pos<=40) else '#12181f')
        out.append(f'<tr><td class="l">{ind}</td><td>{v25:,.0f}</td><td>{hi:,.0f}</td><td>{lo:,.0f}</td><td>{ys[li]}</td><td style="color:{color};font-weight:600">{pos:.0f}%</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

# ---------- 图：行业利润小图网格 ----------
def grid_svg(inds, cols=3):
    cw,ch=336,212
    rowsn=(len(inds)+cols-1)//cols
    W=cols*cw; H=rowsn*ch
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k,ind in enumerate(inds):
        r,c=divmod(k,cols); ox,oy=c*cw,r*ch
        out.append(f'<g transform="translate({ox},{oy})">')
        out.append(f'<rect x="4" y="4" width="{cw-8}" height="{ch-8}" rx="8" fill="#fff" stroke="#e3e8ee"/>')
        d=SER[ind]; yrs=sorted(d); vs=[d[y] for y in yrs]
        lo,hi=min(vs),max(vs)
        axis_lo = min(lo,0) if lo < -0.3*hi else lo
        L,R,T,B=54,12,34,30
        w2,h2=cw-8,ch-8
        def X(i): return L+(w2-L-R)*i/(len(yrs)-1)
        def Y(v): return T+(h2-T-B)*(1-(v-axis_lo)/(hi-axis_lo))
        out.append(f'<text x="12" y="20" font-size="12.5" font-weight="700" fill="#1b3a5c">{ind}</text>')
        def fmt(v):
            if abs(v)>=10000: return f'{v/10000:.1f}T'
            if abs(v)>=1000: return f'{v/1000:.1f}k'
            return f'{v:,.0f}'
        _t=d.get(2025) or d.get(2024) or 0
        _lab=f'2025 {_t/10000:.2f}T' if _t>=10000 else (f'2025 {_t/1000:.1f}k' if _t>=1000 else f'2025 {_t:,.0f}')
        out.append(f'<text x="{w2-12}" y="20" text-anchor="end" font-size="10" fill="#6b7885">{_lab}</text>')
        if axis_lo<0:
            out.append(f'<line x1="{L}" y1="{Y(0):.1f}" x2="{w2-R}" y2="{Y(0):.1f}" stroke="#c9d2dc"/>')
        pts=' '.join(f'{X(i):.1f},{Y(v):.1f}' for i,v in enumerate(vs))
        base=Y(0) if axis_lo<0 else h2-B
        out.append(f'<polygon points="{L},{base:.1f} '+pts+f' {X(len(vs)-1):.1f},{base:.1f}" fill="#1b3a5c" opacity=".07"/>')
        out.append(f'<polyline points="{pts}" fill="none" stroke="#1b3a5c" stroke-width="1.7" stroke-linejoin="round"/>')
        i20=yrs.index(2020) if 2020 in yrs else None
        if i20:
            pts2=' '.join(f'{X(i):.1f},{Y(v):.1f}' for i,v in enumerate(vs) if i>=i20)
            out.append(f'<polyline points="{pts2}" fill="none" stroke="#0f766e" stroke-width="1.7" stroke-linejoin="round"/>')
        hi=max(range(len(vs)),key=lambda i:vs[i]); li=min(range(len(vs)),key=lambda i:vs[i])
        out.append(f'<circle cx="{X(hi):.1f}" cy="{Y(vs[hi]):.1f}" r="3" fill="#b91c1c"/>')
        _ly=max(Y(vs[li]),h2-B-2)
        out.append(f'<circle cx="{X(li):.1f}" cy="{_ly:.1f}" r="3" fill="#15803d"/>')
        if vs[li]<axis_lo:
            out.append(f'<path d="M{X(li):.1f},{_ly+4} l0,6 m-2.5,-2.5 l2.5,2.5 l2.5,-2.5" stroke="#15803d" stroke-width="1.2" fill="none"/>')
        out.append(f'<text x="10" y="{T+2}" font-size="8.5" fill="#6b7885">峰值 {fmt(hi)}</text>')
        _gl=f'谷值 {fmt(lo)}'+(' ⚠' if lo<axis_lo else '')
        out.append(f'<text x="10" y="{h2-B-8}" font-size="8.5" fill="#6b7885">{_gl}</text>')
        for i,y in enumerate(yrs):
            if y in (2007,2013,2019,2026):
                _tx=min(max(X(i),L+8),w2-R-8)
                out.append(f'<text x="{_tx:.1f}" y="{h2-9}" text-anchor="middle" font-size="8.5" fill="#9aa5b1">{y}</text>')
        out.append('</g>')
    out.append('</svg>')
    return ''.join(out)

# ---------- 单行业大图（用于重点行业） ----------
def big_svg(ind,w=1000,h=300):
    d=SER[ind]; yrs=sorted(d); vs=[d[y] for y in yrs]
    lo,hi=min(vs),max(vs); rng=(hi-lo) or 1
    L,R,T,B=60,60,26,36
    def X(i): return L+(w-L-R)*i/(len(yrs)-1)
    def Y(v): return T+(h-T-B)*(1-(v-lo)/rng)
    out=[f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(5):
        y=T+(h-T-B)*k/4; v=hi-rng*k/4
        out.append(f'<line x1="{L}" y1="{y:.1f}" x2="{w-R}" y2="{y:.1f}" stroke="#eef1f5"/>')
        out.append(f'<text x="{L-8}" y="{y+4:.1f}" text-anchor="end" font-size="10.5" fill="#6b7885">{v:,.0f}</text>')
    if lo<0:
        out.append(f'<line x1="{L}" y1="{Y(0):.1f}" x2="{w-R}" y2="{Y(0):.1f}" stroke="#c9d2dc"/>')
    pts=' '.join(f'{X(i):.1f},{Y(v):.1f}' for i,v in enumerate(vs))
    base=Y(0) if lo<0 else h-B
    out.append(f'<polygon points="{L},{base:.1f} '+pts+f' {X(len(vs)-1):.1f},{base:.1f}" fill="#1b3a5c" opacity=".08"/>')
    out.append(f'<polyline points="{pts}" fill="none" stroke="#1b3a5c" stroke-width="2.4" stroke-linejoin="round"/>')
    for i,y in enumerate(yrs):
        if y in (2007,2011,2016,2020,2026):
            out.append(f'<text x="{X(i):.1f}" y="{h-12}" text-anchor="middle" font-size="10.5" fill="#9aa5b1">{y}</text>')
    hi=max(range(len(vs)),key=lambda i:vs[i]); li=min(range(len(vs)),key=lambda i:vs[i])
    for i,col,lab,dy in [(hi,'#b91c1c','高',-11),(li,'#15803d','低',18)]:
        out.append(f'<circle cx="{X(i):.1f}" cy="{Y(vs[i]):.1f}" r="4.5" fill="{col}"/>')
        out.append(f'<text x="{X(i):.1f}" y="{Y(vs[i])+dy:.1f}" text-anchor="middle" font-size="11" fill="{col}">{lab} {yrs[i]} · {vs[i]:,.0f}</text>')
    out.append('</svg>')
    return ''.join(out)

# ---------- 利润分层表 ----------
def layer_rows():
    """按 2025 利润在 20 年区间中的位置分层"""
    out=[]
    for ind in ORDER:
        d=SER[ind]; yrs=sorted(d); vs=[d[y] for y in yrs]
        cur=vs[-1]; hi=max(vs); lo=min(vs)
        pos=(cur-lo)/((hi-lo) or 1)
        yoy=None
        if len(vs)>=2 and vs[-2]!=0: yoy=(cur/vs[-2]-1)*100
        out.append(dict(industry=ind,cur=cur,hi=hi,lo=lo,pos=pos*100,yoy=yoy,
                        peak_year=yrs[vs.index(hi)],trough_year=yrs[vs.index(lo)]))
    return out

LAYERS=layer_rows()

def color_pos(p):
    if p<20: return '#15803d','历史低位'
    if p<40: return '#3f9c8f','偏低'
    if p<60: return '#9fb3c6','中位'
    if p<80: return '#d97706','偏高'
    return '#b91c1c','高位'

def layer_table(rows):
    out='<table>\n  <thead><tr><th class="l">行业</th><th>2025 利润（亿）</th><th>20年峰值</th><th>20年谷值</th><th>当前位置</th><th>最新同比</th></tr></thead>\n  <tbody>\n'
    for r in rows:
        c,lab=color_pos(r['pos'])
        yoy=f'{r["yoy"]:+.1f}%' if r['yoy'] is not None else '—'
        yc='var(--up)' if (r['yoy'] or 0)>=0 else 'var(--down)'
        out+=(f'    <tr><td class="l">{r["industry"]}</td><td>{r["cur"]:,.0f}</td>'
              f'<td>{r["hi"]:,.0f}（{r["peak_year"]}）</td><td>{r["lo"]:,.0f}（{r["trough_year"]}）</td>'
              f'<td><span class="tag" style="background:{c}1a;color:{c};border:1px solid {c}55">{lab} {r["pos"]:.0f}%</span></td>'
              f'<td style="color:{yc}">{yoy}</td></tr>\n')
    out+='  </tbody>\n</table>\n'
    return out

# ---------- 估值-利润背离图 ----------
def scatter_svg():
    """X=利润在20年区间的位置(%)，Y=PE历史分位(%)，识别「利润高但PE低」的顶部风险"""
    W,H=1000,420; L,R,T,B=64,26,26,52
    items=[]
    for r in LAYERS:
        v=VAL.get(r['industry'])
        if not v: continue
        pe=float(v['ttm_pe_pct'])
        items.append((r['industry'],r['pos'],pe,r['cur']))
    xmax,xmin=100,0
    pmax=100
    def X(p): return L+(W-L-R)*(p-xmin)/(xmax-xmin)
    def Y(p): return T+(H-T-B)*(1-p/pmax)
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    # 象限底色
    out.append(f'<rect x="{X(0):.1f}" y="{Y(50):.1f}" width="{X(50)-X(0):.1f}" height="{Y(0)-Y(50):.1f}" fill="#0f766e" opacity=".05"/>')
    out.append(f'<rect x="{X(50):.1f}" y="{Y(100):.1f}" width="{X(100)-X(50):.1f}" height="{Y(50)-Y(100):.1f}" fill="#b91c1c" opacity=".05"/>')
    for k in range(6):
        y=T+(H-T-B)*k/5
        out.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#eef1f5"/>')
        out.append(f'<text x="{L-8}" y="{y+4:.1f}" text-anchor="end" font-size="10.5" fill="#6b7885">{pmax-pmax*k/5:.0f}%</text>')
    for p in (0,25,50,75,100):
        out.append(f'<text x="{X(p):.1f}" y="{H-B+18}" text-anchor="middle" font-size="10.5" fill="#6b7885">{p}%</text>')
    # 中线
    out.append(f'<line x1="{L}" y1="{Y(50):.1f}" x2="{W-R}" y2="{Y(50):.1f}" stroke="#c9d2dc" stroke-dasharray="4 3"/>')
    out.append(f'<line x1="{X(50):.1f}" y1="{T}" x2="{X(50):.1f}" y2="{H-B}" stroke="#c9d2dc" stroke-dasharray="4 3"/>')
    # 点
    for name,px,py,cur in items:
        cx,cy=X(px),Y(py)
        # 右上（利润高位+PE高位）= 涨过了；右下（利润高位+PE低位）= 顶部信号
        if px>=50 and py<40: c='#b91c1c'
        elif px>=50 and py>=40: c='#d97706'
        elif px<50 and py<40: c='#15803d'
        else: c='#9fb3c6'
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="6" fill="{c}" opacity=".85"/>')
        out.append(f'<text x="{cx:.1f}" y="{cy-10:.1f}" text-anchor="middle" font-size="10" fill="#3d4a57">{name}</text>')
    out.append(f'<text x="{L}" y="14" font-size="11" fill="#6b7885">纵轴：PE 历史百分位（越低越便宜）　横轴：行业利润在 20 年区间中的位置（越右利润越高）</text>')
    out.append(f'<text x="{(L+X(50))/2:.1f}" y="{H-12}" text-anchor="middle" font-size="10.5" fill="#15803d">利润低位</text>')
    out.append(f'<text x="{(X(50)+W-R)/2:.1f}" y="{H-12}" text-anchor="middle" font-size="10.5" fill="#b91c1c">利润高位</text>')
    out.append('</svg>')
    return ''.join(out)

# ---------- 食品饮料大图（20年） ----------
FOOD_SER={}
for r in csv.DictReader(open(f'{BASE}/data/申万行业利润_20年序列.csv',encoding='utf-8')):
    if r['industry']=='食品饮料' and r['net_profit_yi']:
        FOOD_SER[int(r['year'])]=dict(v=float(r['net_profit_yi']),src=r['source'])
FOOD_OFF=json.load(open(f'{BASE}/data/食品饮料_行业利润.json',encoding='utf-8'))

def _fmt(v):
    if abs(v)>=10000: return f'{v/10000:.2f}T'
    if abs(v)>=1000: return f'{v/1000:.1f}k'
    return f'{v:,.0f}'

def food_big():
    yrs=sorted(FOOD_SER)
    vs=[FOOD_SER[y]['v'] for y in yrs]
    W,H=1000,392; L,R,T,B=62,110,30,80
    # 上界必须覆盖官方对照点（官方 2024=2170 > 反推峰值 2011），再留余量
    offs=[r['net_profit'] for r in FOOD_OFF['rows']]
    hi=max(max(vs),max(offs))*1.06; lo=0
    rng=(hi-lo) or 1
    def X(i): return L+(W-L-R)*i/(len(yrs)-1)
    def Y(v): return T+(H-T-B)*(1-(v-lo)/rng)
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(6):
        y=T+(H-T-B)*k/5; v=hi-rng*k/5
        out.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#eef1f5"/>')
        out.append(f'<text x="{L-8}" y="{y+4:.1f}" text-anchor="end" font-size="10.5" fill="#6b7885">{_fmt(v)}</text>')
    # 口径切换竖线
    bx=(X(yrs.index(2016))+X(yrs.index(2017)))/2
    out.append(f'<line x1="{bx:.1f}" y1="{T-4}" x2="{bx:.1f}" y2="{H-B}" stroke="#b45309" stroke-width="1.2" stroke-dasharray="4 3"/>')
    out.append(f'<text x="{bx+4:.1f}" y="{T-6}" text-anchor="middle" font-size="10" fill="#b45309">口径切换</text>')
    # 面积 + 两段折线
    pts=' '.join(f'{X(i):.1f},{Y(v):.1f}' for i,v in enumerate(vs))
    out.append(f'<polygon points="{L},{H-B} '+pts+f' {X(len(vs)-1):.1f},{H-B}" fill="#1b3a5c" opacity=".07"/>')
    i1=yrs.index(2016); i2=yrs.index(2017)
    seg1=' '.join(f'{X(i):.1f},{Y(vs[i]):.1f}' for i in range(0,i1+1))
    seg2=' '.join(f'{X(i):.1f},{Y(vs[i]):.1f}' for i in range(i1,len(yrs)))
    out.append(f'<polyline points="{seg1}" fill="none" stroke="#1b3a5c" stroke-width="2.6" stroke-linejoin="round"/>')
    out.append(f'<polyline points="{seg2}" fill="none" stroke="#15803d" stroke-width="2.6" stroke-linejoin="round"/>')
    # 官方全年口径对照（空心圈）——画在折线之上
    for r in FOOD_OFF['rows']:
        y=r['year']
        if y not in FOOD_SER: continue
        ox=X(yrs.index(y)); oy=Y(r['net_profit'])
        ry=Y(FOOD_SER[y]['v'])
        # 与反推点之间画细虚线，说明两者口径差
        out.append(f'<line x1="{ox:.1f}" y1="{oy:.1f}" x2="{ox:.1f}" y2="{ry:.1f}" stroke="#b45309" stroke-width="1" stroke-dasharray="2.5 2.5" opacity=".7"/>')
        out.append(f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="4" fill="#fff" stroke="#b45309" stroke-width="1.8"/>')
    # 年份标签
    for i,y in enumerate(yrs):
        if y%2==1 or y==2026:
            out.append(f'<text x="{X(i):.1f}" y="{H-48}" text-anchor="middle" font-size="10.5" fill="#9aa5b1">{y}</text>')
    # 峰值（标在左侧空白，避开官方圈）
    hi_i=max(range(len(vs)),key=lambda i:vs[i])
    out.append(f'<circle cx="{X(hi_i):.1f}" cy="{Y(vs[hi_i]):.1f}" r="4.5" fill="#b91c1c"/>')
    # 标签放到左上空白区，引线连到峰值点，避开所有对照圈
    lx=L+10; ly=T+12
    out.append(f'<text x="{lx}" y="{ly}" font-size="11.5" fill="#b91c1c">峰值 {yrs[hi_i]} · {vs[hi_i]:,.0f}亿（反推口径）</text>')
    _mx=(lx+175+X(hi_i)-8)/2
    out.append(f'<path d="M{lx+175},{ly-4} L{_mx},{ly-4} L{X(hi_i)-8},{Y(vs[hi_i])-7}" stroke="#b91c1c" stroke-width="1" fill="none" stroke-dasharray="3 2" opacity=".85"/>')
    # 谷值
    lo_i=min(range(len(vs)),key=lambda i:vs[i])
    out.append(f'<circle cx="{X(lo_i):.1f}" cy="{Y(vs[lo_i]):.1f}" r="4.5" fill="#15803d"/>')
    lx2=L+10; ly2=H-B-34
    _tx=f'谷值 {yrs[lo_i]} · {vs[lo_i]:,.0f}亿'
    out.append(f'<rect x="{lx2-3}" y="{ly2-13}" width="{len(_tx)*11.5+8}" height="17" rx="3" fill="#fff" opacity=".92"/>')
    out.append(f'<text x="{lx2}" y="{ly2}" font-size="11" fill="#15803d">{_tx}</text>')
    _mx2=(lx2+125+X(lo_i)+6)/2
    out.append(f'<path d="M{lx2+125},{ly2-4} L{_mx2},{ly2-4} L{X(lo_i)+6},{Y(vs[lo_i])-5}" stroke="#15803d" stroke-width="1" fill="none" stroke-dasharray="3 2" opacity=".8"/>')
    # 右侧 2025 / 2026 标注（错开两行，避免重叠）
    i25=yrs.index(2025); i26=yrs.index(2026)
    out.append(f'<text x="{W-R+8}" y="{Y(vs[i25])-6:.1f}" font-size="11.5" fill="#12181f">2025 {vs[i25]:,.0f}亿</text>')
    out.append(f'<text x="{W-R+8}" y="{Y(vs[i25])+9:.1f}" font-size="10.5" fill="#b91c1c">同比 −13.8%</text>')
    out.append(f'<text x="{W-R+8}" y="{Y(vs[i26])+22:.1f}" font-size="11.5" fill="#12181f">2026 {vs[i26]:,.0f}亿</text>')
    out.append(f'<text x="{W-R+8}" y="{Y(vs[i26])+37:.1f}" font-size="10.5" fill="#15803d">同比 −4.2%</text>')
    # 图例
    lg=[('#1b3a5c','2007-2016 · Wind 官方全年汇总'),('#15803d','2017-2026 · 年末 TTM 快照'),('#b45309','2022-2025 官方全年口径对照（空心圈）')]
    lx=L+8
    for col,lab in lg:
        out.append(f'<line x1="{lx}" y1="{H-26}" x2="{lx+16}" y2="{H-26}" stroke="{col}" stroke-width="2.6"/>')
        out.append(f'<text x="{lx+21}" y="{H-22}" font-size="10" fill="#6b7885">{lab}</text>')
        lx+=26+len(lab)*7.2
    out.append(f'<line x1="{lx+6}" y1="{H-26}" x2="{lx+22}" y2="{H-26}" stroke="#b45309" stroke-width="1.2" stroke-dasharray="4 3"/>')
    out.append(f'<text x="{lx+27}" y="{H-22}" font-size="10" fill="#6b7885">口径切换（虚线处）</text>')
    out.append(f'<text x="{L+8}" y="{H-6}" font-size="9.5" fill="#9aa5b1">注：虚线左侧为 Wind 官方全年汇总口径，右侧为年末 TTM 快照反推口径；跨虚线的同比不可直接比较</text>')
    out.append('</svg>')
    return ''.join(out)

def food_yoy():
    import math
    yrs=sorted(FOOD_SER); vs=[FOOD_SER[y]['v'] for y in yrs]
    gr=[(vs[i]/vs[i-1]-1)*100 for i in range(1,len(yrs))]
    W,H=1000,212; L,R,T,B=62,60,24,54
    lo=math.floor(min(gr)/10)*10-2; hi=math.ceil(max(gr)/10)*10+2
    rng=(hi-lo) or 1
    def X(i): return L+(W-L-R)*i/(len(yrs)-1)
    def Y(v): return T+(H-T-B)*(1-(v-lo)/rng)
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(5):
        y=T+(H-T-B)*k/4; v=hi-rng*k/4
        out.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#eef1f5"/>')
        out.append(f'<text x="{L-8}" y="{y+4:.1f}" text-anchor="end" font-size="10" fill="#6b7885">{v:+.0f}%</text>')
    yz=Y(0)
    out.append(f'<line x1="{L}" y1="{yz:.1f}" x2="{W-R}" y2="{yz:.1f}" stroke="#c8d0d8" stroke-width="1.2"/>')
    bw=24
    for j,g in enumerate(gr):
        i=j+1
        x=X(i)-bw/2
        col='#b91c1c' if g>=0 else '#15803d'
        if g>=0:
            y=Y(g); h=yz-y
        else:
            y=yz; h=Y(g)-yz
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="{max(h,1.2):.1f}" fill="{col}" rx="2" opacity=".88"/>')
    # 年份标签
    for i,y in enumerate(yrs):
        if y%2==1 or y==2026:
            out.append(f'<text x="{X(i):.1f}" y="{H-14}" text-anchor="middle" font-size="9.5" fill="#9aa5b1">{y}</text>')
    # 增速标签：正数在柱上方，负数在柱下方但不压年份（留出 B=40）
    for j,g in enumerate(gr):
        i=j+1
        if i not in (1,4,9,13,17,18,19): continue
        col='#b91c1c' if g>=0 else '#15803d'
        if g>=0:
            ty=Y(g)-6; tx=X(i)
        else:
            # 负值：标签放在柱底（零轴）正下方一点，不压年份行
            ty=min(Y(g)+12, H-32); tx=X(i)
        out.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" font-size="10" fill="{col}">{g:+.0f}%</text>')
    out.append('</svg>')
    return ''.join(out)


# ---------- 02 章：筛出的下行的行业 → 二级拆解 ----------
# 筛选规则：2025 年归母净利润 > 1000 亿，且 2025、2026 连续两年同比下行
# 特殊放行：房地产（申万一级）——六年利润跌 86%，跌幅远超门槛内所有行业，
#           但 2025 年利润仅 241 亿、达不到 1000 亿门槛，故单独列入
SPECIAL_PASS=['房地产']

def pick_declining(threshold=1000):
    out=[]
    for ind,d in SER.items():
        v25,v26,v24=d.get(2025),d.get(2026),d.get(2024)
        if not v25 or v25<=threshold: continue
        if not (v24 and v26 and v24>0 and v25>0): continue
        yy25=(v25/v24-1)*100; yy26=(v26/v25-1)*100
        if yy25<0 and yy26<0:
            out.append(dict(industry=ind,v2025=v25,y2025=yy25,y2026=yy26,v2026=v26,
                            special=False))
    # 特殊放行
    for ind in SPECIAL_PASS:
        d=SER.get(ind,{})
        v25,v26,v24=d.get(2025),d.get(2026),d.get(2024)
        if v25 and v26 and v24 and v24>0:
            out.append(dict(industry=ind,v2025=v25,y2025=(v25/v24-1)*100,
                            y2026=(v26/v25-1)*100,v2026=v26,special=True))
    return sorted(out,key=lambda r:-r['v2025'])
DECLINING=pick_declining()
# 边界案例：利润>1000亿但被规则排除的（说明为什么排除）
BOUNDARY=[]
for ind,d in SER.items():
    v25,v26,v24=d.get(2025),d.get(2026),d.get(2024)
    if not v25 or v25<=1000: continue
    if not (v24 and v26 and v24>0 and v25>0): continue
    yy25=(v25/v24-1)*100; yy26=(v26/v25-1)*100
    if not (yy25<0 and yy26<0):
        BOUNDARY.append(dict(industry=ind,v2025=v25,y2025=yy25,y2026=yy26,v2026=v26))
BOUNDARY=sorted(BOUNDARY,key=lambda r:-r['v2025'])

SUB_SER=collections.defaultdict(dict)
SUB_L1={}
for r in csv.DictReader(open(f'{BASE}/data/四个行业_二级利润序列.csv',encoding='utf-8')):
    SUB_SER[r['board_name']][int(r['year'])]=float(r['net_profit_yi'])
    SUB_L1[r['board_name']]=r['level1']
SUB_VER=list(csv.DictReader(open(f'{BASE}/data/四个行业_二级验证_三季报口径.csv',encoding='utf-8')))
L1_SUB={'食品饮料':['白酒Ⅱ','非白酒','饮料乳品','食品加工','休闲食品','调味发酵品Ⅱ'],
        '电力设备':['电池','光伏设备','电网设备','风电设备','其他电源设备Ⅱ','电机Ⅱ'],
        '公用事业':['电力','燃气Ⅱ','环保设备Ⅱ'],
        '房地产':['房地产开发','房地产服务']}
SUB_COLOR={'保险Ⅱ':'#b91c1c','证券Ⅱ':'#1b3a5c','多元金融':'#b45309',
 '白酒Ⅱ':'#b91c1c','非白酒':'#a16207','饮料乳品':'#15803d','食品加工':'#0e7490','休闲食品':'#6d28d9','调味发酵品Ⅱ':'#334155',
 '电池':'#15803d','光伏设备':'#b91c1c','风电设备':'#b45309','电网设备':'#1b3a5c','其他电源设备Ⅱ':'#0e7490','电机Ⅱ':'#a16207',
 '电力':'#1b3a5c','燃气Ⅱ':'#b45309','环保设备Ⅱ':'#15803d',
 '房地产开发':'#b91c1c','房地产服务':'#15803d'}

def sub_chart(l1):
    """某一级行业下各二级板块的利润曲线（绝对金额，同图）"""
    subs=[x for x in L1_SUB[l1] if x in SUB_SER]
    W,H=1000,470; L,R,T,B=72,150,34,104
    yrs=list(range(2017,2027))
    allv=[v for b in subs for v in SUB_SER[b].values()]
    hi=max(allv)*1.06; neg=min(allv)
    axis_lo=min(0,neg) if neg>-0.25*hi else neg/3
    if axis_lo>0: axis_lo=0
    hi=max(hi,axis_lo+1)
    rng=(hi-axis_lo) or 1
    def X(i): return L+(W-L-R)*i/(len(yrs)-1)
    def Y(v): return T+(H-T-B)*(1-(v-axis_lo)/rng)
    def fmt(v):
        if abs(v)>=10000: return f'{v/10000:.1f}万亿'
        return f'{v:,.0f}'
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(6):
        y=T+(H-T-B)*k/5; v=hi-rng*k/5
        out.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#eef1f5"/>')
        out.append(f'<text x="{L-8}" y="{y+4:.1f}" text-anchor="end" font-size="10.5" fill="#6b7885">{fmt(v)}</text>')
    if axis_lo<0:
        yz=Y(0)
        out.append(f'<line x1="{L}" y1="{yz:.1f}" x2="{W-R}" y2="{yz:.1f}" stroke="#c8d0d8" stroke-width="1.1"/>')
    for b in subs:
        col=SUB_COLOR.get(b,'#1b3a5c')
        vs=[SUB_SER[b].get(y) for y in yrs]
        segs=[];cur=[]
        for i,v in enumerate(vs):
            if v is None:
                if cur: segs.append(cur);cur=[]
            else: cur.append(f'{X(i):.1f},{Y(v):.1f}')
        if cur: segs.append(cur)
        for sg in segs:
            out.append(f'<polyline points="{" ".join(sg)}" fill="none" stroke="{col}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>')
        last=None
        for i in range(len(vs)-1,-1,-1):
            if vs[i] is not None: last=i; break
        if last is not None:
            out.append(f'<circle cx="{X(last):.1f}" cy="{Y(vs[last]):.1f}" r="3.4" fill="{col}"/>')
    for i,y in enumerate(yrs):
        if y%2==1 or y==2026:
            out.append(f'<text x="{X(i):.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10.5" fill="#9aa5b1">{y}</text>')
    lx=W-R+8; ly=T+4
    for b in subs:
        col=SUB_COLOR.get(b,'#1b3a5c')
        d=SUB_SER[b]
        v25=d.get(2025); v26=d.get(2026)
        out.append(f'<line x1="{lx}" y1="{ly-4}" x2="{lx+16}" y2="{ly-4}" stroke="{col}" stroke-width="2.4"/>')
        out.append(f'<text x="{lx+21}" y="{ly}" font-size="11" fill="#12181f">{b}</text>')
        if v25 is not None:
            out.append(f'<text x="{lx+21}" y="{ly+13}" font-size="9.5" fill="#6b7885">2025 {v25:,.0f}亿</text>')
        if v26 is not None and v25:
            ch=(v26/v25-1)*100
            cc='#b91c1c' if ch>=0 else '#15803d'
            out.append(f'<text x="{lx+21}" y="{ly+26}" font-size="9.5" fill="{cc}">2026 {v26:,.0f}亿 {ch:+.0f}%</text>')
        ly+=42
    out.append(f'<text x="{L+8}" y="{H-B+58}" font-size="9.5" fill="#9aa5b1">纵轴＝归母净利润（亿元）；不同颜色＝不同二级板块；2026 为截至 12-02 的滚动口径。</text>')
    out.append(f'<text x="{L+8}" y="{H-B+73}" font-size="9.5" fill="#9aa5b1">数据由东方财富板块总市值 ÷ PE(TTM) 反推，剔亏损股、市值加权；方向与量级已用三季报口径交叉验证。</text>')
    out.append(f'<text x="{L+8}" y="{H-B+88}" font-size="9.5" fill="#9aa5b1">一级行业"下行"往往只是某一个二级板块拖累，其余二级可能正在上行——这正是本章要拆开看的原因。</text>')
    out.append('</svg>')
    return ''.join(out)

def sub_table(l1):
    subs=[x for x in L1_SUB[l1] if x in SUB_SER]
    out=['<table><thead><tr><th class="l">二级板块</th><th>2024 利润（亿）</th><th>2025 利润（亿）</th><th>2026 利润（亿）</th><th>2025 同比</th><th>2026 同比</th><th>当前 vs 10年峰值</th></tr></thead><tbody>']
    for b in sorted(subs,key=lambda x:-(SUB_SER[x].get(2026) or 0)):
        d=SUB_SER[b]
        v24,v25,v26=d.get(2024),d.get(2025),d.get(2026)
        hi=max(d.values())
        pos=(v26/hi*100) if (v26 and hi>0) else None
        def yoy(a,b):
            return f'{(b/a-1)*100:+.1f}%' if (a and b and a>0) else '—'
        c25='color:#b91c1c' if (v24 and v25 and v25<v24) else ''
        c26='color:#b91c1c' if (v25 and v26 and v26<v25) else ''
        pc='#b91c1c' if (pos and pos>=85) else ('#15803d' if (pos and pos<=40) else '#12181f')
        out.append(f'<tr><td class="l">{b}</td><td>{v24:,.0f}</td><td>{v25:,.0f}</td><td>{v26:,.0f}</td>'
                   f'<td style="{c25}">{yoy(v24,v25)}</td><td style="{c26}">{yoy(v25,v26)}</td>'
                   f'<td style="color:{pc};font-weight:600">{pos:.0f}%</td></tr>' if pos else
                   f'<tr><td class="l">{b}</td><td>{v24:,.0f}</td><td>{v25:,.0f}</td><td>{v26:,.0f}</td>'
                   f'<td style="{c25}">{yoy(v24,v25)}</td><td style="{c26}">{yoy(v25,v26)}</td><td>—</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

def ver_table(l1):
    vs=[v for v in SUB_VER if v['level1']==l1]
    if not vs: return ''
    out=['<table><thead><tr><th class="l">口径指标</th><th>数值</th><th>同比</th><th class="l">说明</th><th class="l">出处</th></tr></thead><tbody>']
    for v in vs:
        val=f"{float(v['value']):,.2f}" if v['value'] not in ('',None) else '—'
        yoy=v['yoy'] if v['yoy'] not in ('',None) else '—'
        if yoy!='—':
            try: yoy=f'{float(yoy):+.1f}%'
            except: pass
        out.append(f'<tr><td class="l">{v["metric"]}</td><td>{val}</td><td>{yoy}</td><td class="l">{v["note"]}</td><td class="l">{v["source"]}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

# 一级筛选表
def pick_table():
    out=['<table><thead><tr><th class="l">一级行业</th><th>2025 利润（亿）</th><th>2025 同比</th><th>2026 利润（亿）</th><th>2026 同比</th><th>2024→2026 累计</th><th class="l">是否入选</th></tr></thead><tbody>']
    allr=sorted([r for r in DECLINING+BOUNDARY],key=lambda r:-r['v2025'])
    sel={r['industry'] for r in DECLINING}
    for r in allr:
        v24=r['v2025']/(1+r['y2025']/100)
        cum=(r['v2026']/v24-1)*100
        if r['industry'] in sel:
            tag='<span class="tag ok">入选</span>' if not r.get('special') else '<span class="tag ok">入选 · 特殊放行</span>'
        else:
            tag='<span class="tag">未入选</span>'
        def cl(v):
            if v<0: return 'color:#b91c1c'
            if v>0: return 'color:#15803d'
            return ''
        out.append(f'<tr><td class="l">{r["industry"]}</td><td>{r["v2025"]:,.0f}</td>'
                   f'<td style="{cl(r["y2025"])}">{r["y2025"]:+.1f}%</td><td>{r["v2026"]:,.0f}</td>'
                   f'<td style="{cl(r["y2026"])}">{r["y2026"]:+.1f}%</td>'
                   f'<td style="{cl(cum)};font-weight:600">{cum:+.1f}%</td><td class="l">{tag}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

# 选出的行业在一级层面的曲线
def picked_chart():
    W,H=1000,430; L,R,T,B=72,150,34,92
    yrs=list(range(2017,2027))
    inds=[r['industry'] for r in DECLINING]
    allv=[SER[i].get(y) for i in inds for y in yrs if SER[i].get(y) is not None]
    hi=max(allv)*1.08; lo=min(min(allv),0); rng=(hi-lo) or 1
    def X(i): return L+(W-L-R)*i/(len(yrs)-1)
    def Y(v): return T+(H-T-B)*(1-(v-lo)/rng)
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(6):
        y=T+(H-T-B)*k/5; v=hi-rng*k/5
        out.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#eef1f5"/>')
        out.append(f'<text x="{L-8}" y="{y+4:.1f}" text-anchor="end" font-size="10.5" fill="#6b7885">{v:,.0f}</text>')
    PAL=['#b91c1c','#1b3a5c','#15803d','#b45309']
    for k,ind in enumerate(inds):
        col=PAL[k%len(PAL)]
        if SER[ind].get(2025) and SER[ind][2025]<=1000: col='#b45309'   # 特殊放行
        vs=[SER[ind].get(y) for y in yrs]
        segs=[];cur=[]
        for i,v in enumerate(vs):
            if v is None:
                if cur: segs.append(cur);cur=[]
            else: cur.append(f'{X(i):.1f},{Y(v):.1f}')
        if cur: segs.append(cur)
        for sg in segs:
            out.append(f'<polyline points="{" ".join(sg)}" fill="none" stroke="{col}" stroke-width="2.6" stroke-linejoin="round"/>')
        last=None
        for i in range(len(vs)-1,-1,-1):
            if vs[i] is not None: last=i; break
        if last is not None:
            out.append(f'<circle cx="{X(last):.1f}" cy="{Y(vs[last]):.1f}" r="3.6" fill="{col}"/>')
    for i,y in enumerate(yrs):
        if y%2==1 or y==2026:
            out.append(f'<text x="{X(i):.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10.5" fill="#9aa5b1">{y}</text>')
    lx=W-R+8; ly=T+6
    for k,ind in enumerate(inds):
        col=PAL[k%len(PAL)]
        d=SER[ind]; v25=d.get(2025); v26=d.get(2026); v24=d.get(2024)
        out.append(f'<line x1="{lx}" y1="{ly-4}" x2="{lx+16}" y2="{ly-4}" stroke="{col}" stroke-width="2.6"/>')
        _tag='（特殊放行）' if (SER[ind].get(2025) and SER[ind][2025]<=1000) else ''
        out.append(f'<text x="{lx+21}" y="{ly}" font-size="12" fill="#12181f">{ind}{_tag}</text>')
        out.append(f'<text x="{lx+21}" y="{ly+15}" font-size="9.5" fill="#6b7885">2025 {v25:,.0f}亿 · {((v25/v24-1)*100):+.1f}%</text>')
        out.append(f'<text x="{lx+21}" y="{ly+29}" font-size="9.5" fill="#b91c1c">2026 {v26:,.0f}亿 · {((v26/v25-1)*100):+.1f}%</text>')
        ly+=48
    out.append(f'<text x="{L+8}" y="{H-B+52}" font-size="9.5" fill="#9aa5b1">纵轴＝归母净利润（亿元）；这三个行业连续两年下滑，2026 是截至 12-02 的滚动口径。</text>')
    out.append(f'<text x="{L+8}" y="{H-B+67}" font-size="9.5" fill="#9aa5b1">筛选规则：2025 年利润 &gt; 1000 亿，且 2025、2026 同比连续为负。</text>')
    out.append('</svg>')
    return ''.join(out)


# ---------- 03 章：下跌二级板块 × 价值指数成份股 交集 ----------
VH=json.load(open(f'{BASE}/data/下跌二级板块_价值股.json',encoding='utf-8'))
VH_ROWS=VH['rows']
VH_DOWN=VH['down_boards']
VH_BOARDS=sorted(VH_DOWN,key=lambda b:VH_DOWN[b]['cum'])

def vh_down_chart():
    """7 个下跌板块的两年累计跌幅条形图"""
    W,H=1000,300; L,R,T,B=110,90,26,44
    bs=VH_BOARDS
    mx=min(VH_DOWN[b]['cum'] for b in bs)*1.18
    def X(v): return L+(W-L-R)*v/mx
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(5):
        x=L+(W-L-R)*k/4; v=mx*k/4
        out.append(f'<line x1="{x:.1f}" y1="{T}" x2="{x:.1f}" y2="{H-B}" stroke="#f4f6f9"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{v:.0f}%</text>')
    xz=X(0)
    out.append(f'<line x1="{xz:.1f}" y1="{T-4}" x2="{xz:.1f}" y2="{H-B}" stroke="#c8d0d8" stroke-width="1.1"/>')
    for i,b in enumerate(bs):
        d=VH_DOWN[b]
        y=T+i*((H-T-B)/len(bs))+8
        bh=(H-T-B)/len(bs)-14
        w=xz-X(d['cum'])
        n=len([r for r in VH_ROWS if r['board']==b])
        col='#b91c1c' if d['cum']<-20 else '#d97706'
        out.append(f'<text x="{L-8}" y="{y+bh*0.72:.1f}" text-anchor="end" font-size="12" fill="#3d4a57">{b}</text>')
        out.append(f'<rect x="{xz-w:.1f}" y="{y:.1f}" width="{w:.1f}" height="{bh:.1f}" fill="{col}" rx="2" opacity=".85"/>')
        out.append(f'<text x="{xz-w-8:.1f}" y="{y+bh*0.72:.1f}" text-anchor="end" font-size="11" fill="{col}">{d["cum"]:+.1f}%</text>')
        if n:
            out.append(f'<text x="{xz+10:.1f}" y="{y+bh*0.72:.1f}" font-size="10.5" fill="#6b7885">{n} 只价值股</text>')
        else:
            out.append(f'<text x="{xz+10:.1f}" y="{y+bh*0.72:.1f}" font-size="10.5" fill="#a8b3bd">无价值股</text>')
    out.append(f'<text x="{L+8}" y="{H-6}" font-size="9.5" fill="#9aa5b1">2024 → 2026 归母净利润累计变动；越靠左跌幅越大。红色＝跌幅超 20%。</text>')
    out.append('</svg>')
    return ''.join(out)

def vh_table():
    """价值股完整清单：一级行业 / 二级行业 / 估值 / 盈利 / 权重"""
    out=['<table class="vtbl"><thead><tr>'
         '<th class="l">二级行业</th><th class="l">一级行业</th><th>板块<br>两年累计</th><th class="l">价值股</th>'
         '<th>现价</th><th>PE(TTM)</th><th>PB</th><th>市值<br>（亿）</th>'
         '<th>三季报净利<br>（亿）</th><th>净利<br>同比</th><th>ROE</th><th>毛利率</th>'
         '<th>在指数中<br>最高权重</th><th class="l">见于哪几个指数</th>'
         '</tr></thead><tbody>']
    for b in VH_BOARDS:
        d=VH_DOWN[b]
        rows=[r for r in VH_ROWS if r['board']==b]
        if not rows:
            out.append(f'<tr><td class="l"><strong>{b}</strong></td><td class="l">{d["level1"]}</td>'
                       f'<td style="color:#b91c1c;font-weight:600">{d["cum"]:+.1f}%</td>'
                       f'<td class="l" style="color:#8c99a6">—</td><td colspan="10" class="l" style="color:#8c99a6">'
                       f'五个价值指数均无成份股</td></tr>')
            continue
        for i,r in enumerate(rows):
            pe=r['pe_ttm']; pb=r['pb']
            pec='#b91c1c' if (pe is not None and pe<0) else ('#15803d' if (pe is not None and pe<15) else '#12181f')
            pbc='#15803d' if (pb is not None and pb<1) else '#12181f'
            yoy=r.get('profit_yoy')
            yc='#b91c1c' if (yoy is not None and yoy<0) else ('#15803d' if yoy is not None else '#12181f')
            rc='#b91c1c' if (r.get('roe') is not None and r['roe']<0) else '#12181f'
            b2=f'<strong>{b}</strong>' if i==0 else ''
            l1=f'<span style="color:#6b7885">{d["level1"]}</span>' if i==0 else ''
            cum=f'<strong style="color:#b91c1c">{d["cum"]:+.1f}%</strong>' if i==0 else ''
            out.append(
                f'<tr><td class="l">{b2}</td><td class="l">{l1}</td>'
                f'<td style="color:#b91c1c;font-weight:600">{cum}</td>'
                f'<td class="l">{r["name"]} <span style="color:#9aa5b1;font-size:11px">{r["code"]}</span></td>'
                f'<td>{r["price"]}</td>'
                f'<td style="color:{pec};font-weight:600">{pe if pe is not None else "—"}</td>'
                f'<td style="color:{pbc};font-weight:600">{pb}</td>'
                f'<td>{r["mktcap_yi"]:,.0f}</td>'
                f'<td>{r.get("profit_yi"):,.1f}</td>'
                f'<td style="color:{yc}">{yoy:+.1f}%</td>'
                f'<td style="color:{rc}">{r.get("roe"):.1f}%</td>'
                f'<td>{r.get("gross_margin"):.1f}%</td>'
                f'<td><strong>{r["max_weight"]:.3f}%</strong></td>'
                f'<td class="l">{r["indices"]}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

def vh_chart():
    """价值股估值排序图：按 PB 升序的横向条形"""
    rows=sorted([r for r in VH_ROWS if r['pb'] is not None],key=lambda r:r['pb'])
    W,H=1000,26*len(rows)+104; L,R,T,B=150,130,32,70
    xmax=max(r['pb'] for r in rows)*1.12
    def X(v): return L+(W-L-R)*v/xmax
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k in range(6):
        x=L+(W-L-R)*k/5; v=xmax*k/5
        out.append(f'<line x1="{x:.1f}" y1="{T-10}" x2="{x:.1f}" y2="{H-B}" stroke="#f4f6f9"/>')
        out.append(f'<text x="{x:.1f}" y="{H-B+16:.1f}" text-anchor="middle" font-size="10" fill="#9aa5b1">{v:.1f}</text>')
    out.append(f'<text x="{L+(W-L-R)/2:.1f}" y="{H-B+34:.1f}" text-anchor="middle" font-size="10.5" fill="#6b7885">市净率 PB（倍）</text>')
    x1=X(1)
    out.append(f'<line x1="{x1:.1f}" y1="{T-10}" x2="{x1:.1f}" y2="{H-B}" stroke="#b45309" stroke-width="1.1" stroke-dasharray="5 4"/>')
    out.append(f'<text x="{x1:.1f}" y="{T-14}" text-anchor="middle" font-size="9.5" fill="#b45309">PB=1</text>')
    for i,r in enumerate(rows):
        y=T+i*26+3
        bh=17
        w=max(X(r['pb'])-L,1)
        pe=r['pe_ttm']
        col='#b91c1c' if (pe is not None and pe<0) else ('#15803d' if r['pb']<1 else '#1b3a5c')
        out.append(f'<text x="{L-10}" y="{y+bh*0.76:.1f}" text-anchor="end" font-size="11.5" fill="#12181f">{r["name"]}</text>')
        out.append(f'<rect x="{L}" y="{y}" width="{w:.1f}" height="{bh}" fill="{col}" rx="2" opacity=".85"/>')
        out.append(f'<text x="{L+w+8:.1f}" y="{y+bh*0.76:.1f}" font-size="10.5" fill="#3d4a57">PB {r["pb"]:.2f} · PE {pe if pe is not None else "亏损"}</text>')
    out.append(f'<text x="{L+8}" y="{H-B+52:.1f}" font-size="9.5" fill="#9aa5b1">按 PB 升序排列；红色＝当期亏损（PE 为负），绿色＝破净（PB&lt;1），深蓝＝PB≥1。数据为 2026-12-02 收盘。</text>')
    out.append(f'<text x="{L+8}" y="{H-B+68:.1f}" font-size="9.5" fill="#9aa5b1">贵州茅台 PB 6.83 为全组最高（唯一既不便宜也不破净的）；中国平安 PB 0.96、PE 7.81 为全组最低。</text>')
    out.append('</svg>')
    return ''.join(out)


def build_groups():
    gs=[['银行']]
    rest=[x for x in ORDER if x!='银行']
    cur=[]
    for x in rest:
        trial=cur+[x]
        vals=[y25(t) for t in trial]
        if cur and (len(trial)>6 or max(vals)/max(min(vals),1)>2.5):
            gs.append(cur);cur=[x]
        else: cur=trial
    if cur: gs.append(cur)
    return gs
GROUPS=build_groups()

grids=''
for gi,g in enumerate(GROUPS):
    vs=[y25(x) for x in g]
    gname=f'第{gi+1}组'
    if gi==0: gname='第一组 · 单独看'
    grids+=f'<p class="lab">{gname} · {len(g)} 个行业 · 2025 年利润 {min(vs):,.0f}~{max(vs):,.0f} 亿</p>\n'
    grids+=f'<div class="chart"><p class="cs">纵轴＝归母净利润（亿元）；不同颜色＝不同行业；竖虚线＝口径切换（2016/2017）</p>{multi_line(g)}</div>\n'
    grids+=f'<div class="chart"><p class="cs">本组各行业关键数值</p>{group_table(g)}</div>\n'


# 利润分层
lowp=[r for r in LAYERS if r['pos']<25]
highp=[r for r in LAYERS if r['pos']>=70]

html=f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>A股行业周期分析</title><style>
{css}
</style></head><body>

<div class="sidebar">
  <div class="brand">A股行业周期分析</div>
  <a class="leaf" href="#s00">00 报告体系目录</a>

  <div class="navgroup" data-key="s01">
    <div class="navrow"><a class="leaf" href="#s01">01 一级行业筛选</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s01">入选的 3 个行业</a>
      <a class="subleaf" href="#s01">全部千亿行业筛选表</a>
    </div>
  </div>

  <div class="navgroup" data-key="s02">
    <div class="navrow"><a class="leaf" href="#s02">02 二级行业拆解</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s02a">2.1 食品饮料</a>
      <a class="subleaf" href="#s02b">2.2 电力设备</a>
      <a class="subleaf" href="#s02c">2.3 公用事业</a>
      <a class="subleaf" href="#s02d">2.4 房地产（特殊放行）</a>
      <a class="subleaf" href="#s02e">2.5 四个行业合看</a>
    </div>
  </div>

  <div class="navgroup" data-key="s03v">
    <div class="navrow"><a class="leaf" href="#s03v">03 下跌板块里的价值股</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s03va">3.1 白酒Ⅱ · 茅台</a>
      <a class="subleaf" href="#s03vb">3.2 电力 · 11 只</a>
      <a class="subleaf" href="#s03vc">3.3 房地产 · 光伏 · 电网</a>
      <a class="subleaf" href="#s03vd">3.4 红利低波的贡献</a>
    </div>
  </div>

  <div class="navgroup" data-key="s02old">
    <div class="navrow"><a class="leaf" href="#s02old">04 利润分层与背离</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s02old">利润在 20 年区间的位置</a>
      <a class="subleaf" href="#s02old">利润位置 vs 估值位置</a>
    </div>
  </div>

  <div class="navgroup" data-key="s03">
    <div class="navrow"><a class="leaf" href="#s03">05 周期位置怎么判断</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s03">三维判据：盈利 / 估值 / 边际</a>
    </div>
  </div>

  <div class="navgroup" data-key="s04">
    <div class="navrow"><a class="leaf" href="#s04">06 各行业周期位置</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s04">钢铁 · 煤炭 · 有色</a>
    </div>
  </div>

  <div class="navgroup" data-key="s05">
    <div class="navrow"><a class="leaf" href="#s05">07 案例：食品饮料</a></div>
    <div class="navkids">
      <a class="subleaf" href="#s05">20 年利润走势与增速</a>
    </div>
  </div>

  <div class="grp">相关报告</div>
  <a class="leaf" href="./价值投资ETF·选股规则.html">价值投资指数 · 逐一分析</a>
  <a class="leaf" href="./价值指数·行业周期分析.html">价值指数 · 行业周期分析</a>
  <div class="grp">其他层级 · 待建</div>
  <a class="leaf dim">总纲 · 全体系入口</a>
</div>

<header><div class="inner">
  <div class="kicker">行业专项 · 纯行业视角</div>
  <h1>A股行业周期分析</h1>
  <p>31 个申万一级行业的利润周期：现在在哪、往哪走、贵不贵</p>
  <div class="meta">数据截止：2026-12-02 · 利润序列 2007-2026 · 估值分位 2026-12-02 · 报告日期 2026-12-02</div>
</div></header>

<div class="wrap">

<div class="crumb">
  <a href="./价值投资ETF·选股规则.html">价值投资指数 · 逐一分析</a> › 行业专项 › <span class="cur">A股行业周期分析</span>
</div>

<h2 id="s00"><span class="num">00</span>报告体系目录</h2>
<p class="sub">这份报告走一条线：<strong>一级行业在跌 → 哪个二级在拖后腿 → 跌下去的板块里，价值指数买了什么</strong>。最后落到"周期位置怎么判断"和"各行业现在处在哪一段"。</p>
<div class="cards">
  <div class="card"><div class="t">① 起点</div><div class="v" style="font-size:17px">一级行业筛选</div><div class="n">利润 &gt; 1000 亿 · 连续两年下行</div><div class="d">31 个申万一级行业里挑出 3 个：食品饮料、电力设备、公用事业。</div></div>
  <div class="card"><div class="t">② 中间</div><div class="v" style="font-size:17px">二级拆解</div><div class="n">15 个二级板块逐个看</div><div class="d">看清是一块拖累还是全面下行——两者应对完全不同。</div></div>
  <div class="card"><div class="t">③ 落地</div><div class="v" style="font-size:17px">价值股清单</div><div class="n">7 个下跌板块 × 5 个价值指数</div><div class="d">17 只命中股，逐个标估值与权重，含红利低波。</div></div>
</div>
<div class="box">
  <h4>这份报告回答三个问题</h4>
  <p><strong>① 哪些大行业在真的下行？</strong>不是所有下跌都值得看——跌一年可能是高基数，连续两年才是趋势。筛选规则见 01 章，边界案例也一并交代。</p>
  <p><strong>② 是哪一块在拖后腿？</strong>一级行业的数字会被单个二级板块绑架。拆开看才知道该等哪个信号。</p>
  <p><strong>③ 跌下去的机会在哪？</strong>把下跌板块和五个价值指数的持仓取交集，看这些产品实际买了什么、估值在什么位置。</p>
</div>
<div class="box">
  <p>数据全部来自公开渠道（Wind、东方财富、中证指数公司）与公开研报，<strong>不构成买卖建议</strong>。报告日期 2026-12-02，利润序列覆盖 2007-2026，其中 2017 年起为「总市值 ÷ PE(TTM)」反推口径，口径断点见附录 B。</p>
</div>

<h2 id="s01"><span class="num">01</span>一级行业筛选：哪些大行业在连续下行</h2>
<p class="sub">这一章做一件事：在 31 个申万一级行业里，找出<strong>利润规模大、而且正在连续下行</strong>的那些。规模小的下行噪音大，周期意义有限；只跌一年的也可能是高基数。筛选条件两条：2025 年归母净利润 &gt; 1000 亿，且 2025、2026 同比连续为负。</p>
<div class="chart">
  <p class="ct">入选的 3 个一级行业 · 归母净利润（亿元）</p>
  <p class="cs">2024 见顶 → 2025、2026 连续两年回落；2026 为截至 12-02 的滚动口径</p>
  {picked_chart()}
  <p class="cap">数据见 data/申万行业利润_20年序列.csv。</p>
</div>
<div class="chart">
  <p class="cs">全部「利润 &gt; 1000 亿」的行业 · 按 2025 年利润排序，含入选判定</p>
  {pick_table()}
  <p class="cap">红色＝同比为负。数据见 data/申万行业利润_20年序列.csv；口径说明见附录 B。</p>
</div>
<div class="box">
  <h4>筛选结果，以及两个必须说清的边界</h4>
  <p>按上述规则，<strong>入选 3 个行业：食品饮料（2025 年 1733 亿、−13.8%）、电力设备（1724 亿、−1.7%）、公用事业（1493 亿、−7.4%）</strong>——这三个都在 2026 年继续下滑，2024→2026 累计分别 −17.4%、−10.8%、−12.4%。</p>
  <p><strong>另有一个特殊放行：房地产。</strong>它 2025 年利润只有 241 亿，达不到 1000 亿门槛，所以按规则本该筛掉——但它的利润从 2020 年 1,406 亿跌到 2026 年 195 亿，<strong>六年跌 86%，是门槛内所有行业的 5 倍以上</strong>。跌得这么深的行业不分析是报告的盲区，所以单独立一章（见 02.4）。</p>
  <p><strong>边界一：非银金融（6369 亿）被排除了。</strong>它 2026 年确实大跌 24.7%，但 2025 年是 <strong>+63.0% 的暴增</strong>（2024 年 3906 亿 → 2025 年 6369 亿），属于「高基数上的回落」，不是连续下行。硬套规则就会误判——这类应该单独立一个案例，而不是混进「连续下行」的名单。</p>
  <p><strong>边界二：交通运输（1424 亿，2025 −8.2%）、石油石化（2656 亿，2025 −23.7%）、基础化工（2449 亿，2025 −12.9%）在 2026 年已经转正</strong>（分别 +20.3%、+30.2%、+30.9%），属于「跌一年就反弹」，同样不符合连续下行。</p>
  <p><strong>边界三：汽车（1342 亿）与家用电器（1179 亿）</strong>虽然 2025 年还是正的，但 2026 年分别 −28.8%、−9.7%，属于「刚开始下行」，还没到连续两年的门槛，留在观察名单。</p>
  <p class="muted"><strong>门槛的作用是控制噪音，不是判断好坏。</strong>利润不到千亿的行业，跌 10% 也可能只是行业太小、样本噪音大；房地产是唯一的例外——它利润基数大、跌幅深、连续 5 年在下台阶，属于「生意本身在崩」，与门槛内「估值变便宜」的性质完全不同，所以必须单独看。</p>
</div>
<div class="box warn">
  <h4>为什么必须先过一遍完整的一级行业</h4>
  <p>如果直接拿「最近一年下行」当筛选条件，会挑出 6 个行业：非银金融、食品饮料、电力设备、公用事业、汽车、家用电器。这里面混了三种性质完全不同的情况——<strong>连续下行、刚开始下行、高基数回落</strong>。三种的应对方式完全不同：连续下行要等边际改善，高基数回落要回到高位再比较，刚开始下行则需要先确认是不是趋势。</p>
  <p>所以筛选这一层不能省。<strong>下一步对入选的 3 个行业做二级拆解，看清楚到底是哪一块在拖后腿。</strong></p>
</div>
<h2 id="s02"><span class="num">02</span>二级行业拆解：到底是哪一块在拖后腿</h2>
<p class="sub">上一章挑出 3 个连续下行的行业（另加房地产特殊放行）。这一章把它们拆到二级板块，看清<strong>是哪一个二级在跌、其余的是否还在涨</strong>——一级行业的数字会把性质完全不同的情况混在一起。</p>
<div class="box warn">
  <h4>先给结论：这 3 个"下行"，是 3 种不同的情况</h4>
  <p><strong>① 食品饮料：拖累高度集中在白酒。</strong>白酒 2024 年 1570 亿 → 2026 年 1198 亿，占全行业 1733 亿利润的大头；而饮料乳品、食品加工、调味品三个板块 2026 年全部在涨。</p>
  <p><strong>② 电力设备：总量在涨，是利润在搬家。</strong>电池利润 +54.8% 创纪录，光伏却亏 188 亿。行业指数前三季跌 18.18%，跌的不是需求，是利润分配。</p>
  <p><strong>③ 公用事业：三个二级板块温和回落，没有板块间搬家。</strong>电力 2024 年 1538 亿 → 2026 年 1309 亿（−14.9%），燃气也在降，但幅度都是十几个点，不是断崖。</p>
  <p><strong>④ 房地产：跌得最深，而且是唯一特殊放行的。</strong>六年利润跌 86%，2025 年只剩 241 亿、达不到 1000 亿门槛。但房地产开发两年累计 −46.1%、连续 5 年下滑，是本报告里唯一「生意本身在崩」而非「估值变便宜」的行业。</p>
  <p><strong>④ 房地产：跌得最深，而且是唯一特殊放行的。</strong>六年利润跌 86%，2025 年只剩 241 亿、达不到 1000 亿门槛。但房地产开发两年累计 −46.1%、连续 5 年下滑，是本报告里唯一「生意本身在崩」而非「估值变便宜」的行业。</p>
</div>

<h3 class="sec" id="s02a">02.1 食品饮料：白酒一个板块，扛住了全行业一半的跌幅</h3>
<p class="sub">一级行业 2025 年 −13.8%、2026 年 −4.2%，但拆开看六个二级板块，只有两个在跌。</p>
<div class="chart">
  <p class="ct">食品饮料 · 各二级板块归母净利润（亿元）</p>
  <p class="cs">白酒（红）、非白酒（棕）、饮料乳品（绿）、食品加工（青）、休闲食品（紫）、调味品（灰蓝）</p>
  {sub_chart('食品饮料')}
  <p class="cap">数据见 data/四个行业_二级利润序列.csv。</p>
</div>
<div class="chart">
  <p class="cs">各二级板块关键数值</p>
  {sub_table('食品饮料')}
</div>
<div class="box">
  <h4>三个判断</h4>
  <p><strong>① 白酒确实在筑底，而且边际在改善。</strong>白酒归母 2024 年 1570 亿 → 2025 年 1322 亿 → 2026 年 1198 亿。三季报口径：CS 白酒前三季归母 973.7 亿、同比 −9.5%；<strong>Q3 单季降幅环比收窄 7.0/8.4/9.7 个百分点</strong>，扣非净利降幅由 Q2 的 −22.4% 收窄 9.7 个百分点；Q3 销售回款同比 −6.5%，回款与收入的增速差由 −11.0pct 转为 <strong>+3.5pct，现金流质量边际改善</strong>。改善来自供给端控货去库，不是需求扩张——需求端尚未实质回暖。</p>
  <p><strong>② 价格带分化比行业整体方向更重要。</strong>次高端白酒 Q3 归母净利仅 19.3 亿、同比 −43.4%，扣非净利率降到 12.8%；但高端里茅台是唯一双增的，区域酒里今世缘 +15.5%、古井 +3.7%，迎驾贡酒利润已率先转正。<strong>「白酒下行」这个说法太粗</strong>——下行的是次高端和中档大众酒，高端和强区域在提前修复。</p>
  <p><strong>③ 大众品内部也在分化。</strong>零食前三季归母 28.4 亿、同比 +138.3%（营收 +5.9%），软饮料营收 +11.9%、利润 +9.0%，预加工食品营收 +10.4%；但乳制品利润 −12.6%、饮料 Q3 利润 −14.2%（油价推高 PET 成本）、休闲食品 Q3 扣非 −8.3%。调味品更典型：Q3 <strong>营收 +4.2% 但利润 −7.5%</strong>——大豆和 PET 瓶涨价吃掉了收入增长，已有企业开始探讨提价。</p>
</div>
<div class="chart">
  <p class="cs">食品饮料 · 三季报口径交叉验证</p>
  {ver_table('食品饮料')}
</div>

<h3 class="sec" id="s02b">02.2 电力设备：利润在搬家，不是需求在消失</h3>
<p class="sub">一级行业 2026 年 −9.2%，但六个二级板块里，电池在创新高、光伏在亏钱。</p>
<div class="chart">
  <p class="ct">电力设备 · 各二级板块归母净利润（亿元）</p>
  <p class="cs">电池（绿）、光伏设备（红）、电网设备（深蓝）、风电设备（橙）、其他电源（青）、电机（棕）</p>
  {sub_chart('电力设备')}
  <p class="cap">数据见 data/四个行业_二级利润序列.csv。</p>
</div>
<div class="chart">
  <p class="cs">各二级板块关键数值</p>
  {sub_table('电力设备')}
</div>
<div class="box">
  <h4>这是三个行业里最值得单独讲的一个</h4>
  <p><strong>需求完全没消失，利润却在搬家。</strong>2026 前三季度新能源车销量 1247.2 万辆、同比 +11.1%，动力电池装车 576.3GWh；电池板块营收 1.32 万亿、<strong>同比 +54.24%，归母净利 1079.15 亿、同比 +54.77%</strong>，是全行业盈利最强的板块。</p>
  <p><strong>亏钱的是光伏。</strong>光伏设备前三季归母 <strong>−187.92 亿</strong>，是唯一归母净利为负的行业，净利率 −25.04%、ROE −6.58%；国内前三季新增装机约 110GW、<strong>同比 −34%</strong>。但二季度是行业亏损低点，三季度普遍减亏（天合光能归母同比转正 +53.77%，晶澳降幅收窄至 2.32%）。</p>
  <p><strong>风电是最典型的"收入涨、利润垮"。</strong>前三季营收 +5.81%，归母只有 35.36 亿、同比 −45.76%；Q3 单季归母净利仅 0.10 亿、同比 −99.44%。</p>
  <p><strong>电网设备是被误伤的一个。</strong>2025 年 368 亿 → 2026 年 347 亿，看着在跌，但它是电力设备里唯一有确定性支撑的：电网投资与 AI 数据中心用电需求相关，与新能源装机周期无关。</p>
  <p class="muted">对投资的含义：申万电力设备一级行业指数前三季跌 18.18%，其中光伏设备 −29.37%、光伏电池组件 −32.35%、锂电池 −16.39%，而<strong>锂电隔膜逆势 +9.66%</strong>。市场不是按利润增速定价，是按"盈利何时修复"的预期定价。利润从下游整车、电池、组件环节向中上游材料和具备壁垒的细分环节转移——能留住定价权的才能拿到利润。</p>
</div>
<div class="chart">
  <p class="cs">电力设备 · 三季报口径交叉验证</p>
  {ver_table('电力设备')}
</div>

<h3 class="sec" id="s02c">02.3 公用事业：温和回落，不是周期反转</h3>
<p class="sub">一级行业 2026 年 −5.3%，三个二级板块都在小幅回落，幅度都不大。</p>
<div class="chart">
  <p class="ct">公用事业 · 各二级板块归母净利润（亿元）</p>
  <p class="cs">电力（深蓝）、燃气（橙）、环保设备（绿）</p>
  {sub_chart('公用事业')}
  <p class="cap">数据见 data/四个行业_二级利润序列.csv。</p>
</div>
<div class="chart">
  <p class="cs">各二级板块关键数值</p>
  {sub_table('公用事业')}
</div>
<div class="box">
  <h4>为什么说它不是周期问题</h4>
  <p>电力 2024 年 1538 亿 → 2026 年 1309 亿，跌 14.9%；燃气 130 → 104 亿，跌 20%；环保设备 33 → 34 亿，基本平。<strong>三个板块的曲线都没有出现"冲高再落"的形态</strong>——电力只是从 2024 年的高位缓慢回落，燃气和环保基本走平。</p>
  <p>这与前两个行业有本质区别：<strong>公用事业没有出现板块间的利润搬家</strong>，也没有出现盈利塌陷。它的驱动因素是煤价（成本端）和电价（收入端），属于温和的成本传导，不是景气周期。</p>
  <p class="muted">按 05.10 的三维判据：盈利水平（A）只算小幅回落，估值水平（B）申万公用事业 PE 分位 76.6%、PB 分位 28.3%——<strong>估值不便宜，边际方向（C）也没有转好</strong>。所以它不属于周期底部机会，属于稳态资产。</p>
</div>

<h3 class="sec" id="s02d">02.4 房地产：跌得最深，却是唯一被特殊放行的</h3>
<p class="sub">申万一级「房地产」的利润从 2020 年 1,406 亿掉到 2026 年 195 亿，六年跌 86%。它没通过 01 章的「利润 &gt; 1000 亿」门槛，但跌幅远超门槛内所有行业，因此单独放行。</p>
<div class="chart">
  <p class="ct">房地产 · 各二级板块归母净利润（亿元）</p>
  <p class="cs">房地产开发（红）、房地产服务（绿）</p>
  {sub_chart('房地产')}
  <p class="cap">数据见 data/四个行业_二级利润序列.csv。房地产开发 + 房地产服务 合计与申万一级口径一致（2025 年 225+16＝241 亿）。</p>
</div>
<div class="chart">
  <p class="cs">各二级板块关键数值</p>
  {sub_table('房地产')}
</div>
<div class="box">
  <h4>三个判断</h4>
  <p><strong>① 这是本报告里跌得最深、但还没到底的行业。</strong>房地产开发利润连续 5 年下滑（2021 年 963 亿 → 2026 年 173 亿，累计 −82%），两年累计 −46.1%，在 8 个下跌板块里排第二。关键区别是：<strong>它跌了 5 年还没止跌</strong>——2025 年 −29.9%、2026 年 −23.1%，降幅虽在收窄，但绝对水平仍在下台阶。这与白酒「跌 2 年、降幅收窄且现金流已改善」是完全不同的位置。</p>
  <p><strong>② 房地产服务反而在反弹，是唯一的反向信号。</strong>2026 年房地产服务利润 22.4 亿、<strong>同比 +42.3%</strong>，两年累计 +50.2%。这是 8 个下跌板块里唯一一个两年累计还在涨的二级。轻资产（物管、代建）比重资产（开发）抗跌得多——开发要承担地价和存货，服务只赚管理费。</p>
  <p><strong>③ 估值已经很便宜，但便宜是结果不是机会。</strong>房地产开发板块 2026 年 PE 43.78 倍（2024 年 31.57、2025 年 45.28）——<strong>注意 PE 反而升高了</strong>，因为分母（利润）塌得比分子（市值）快。这是周期底部的典型特征：<strong>股价跌了、利润跌得更多，PE 看着反而贵</strong>。要判断底部该看 PB 而不是 PE：申万房地产 PB 分位已在历史低位区，但只有盈利真正企稳，PE 才会重新变得有参考意义。</p>
</div>
<div class="box warn">
  <h4>为什么它值得单列，而不是并进其他三个行业</h4>
  <p>门槛内的三个行业（食品饮料、电力设备、公用事业）有一个共同点：<strong>利润体量在千亿以上，下跌幅度在 10%~17% 之间</strong>，跌的是估值里的"贵"，不是生意本身的崩。房地产不一样——<strong>它是生意本身在崩</strong>：六年利润跌 86%、2025 年利润只剩 241 亿、板块市值从 1.01 万亿缩到 7,580 亿。</p>
  <p>所以对它的判断标准要换一套：<strong>不是"跌了多少、便不便宜"，而是"供给出清到什么程度、什么时候能止跌"</strong>。这也解释了为什么 03 章里价值指数在房地产上只敢拿两只、且都极小仓位——红利低波拿中国国贸（因为它是收租模式、不是开发商），国证自由现金流拿天健集团（0.17%，符合现金流标准但仓位极低）。</p>
</div>

<h3 class="sec" id="s02e">02.5 这四个行业合起来看</h3>
<div class="cards">
  <div class="card"><div class="t">① 最该警惕的</div><div class="v warn">光伏设备</div><div class="n">归母 −187.92 亿 · 同比 −237.83%</div><div class="d">唯一亏损的行业，但 Q2 是低点、Q3 在减亏。</div></div>
  <div class="card"><div class="t">② 已经在筑底的</div><div class="v good">白酒Ⅱ</div><div class="n">Q3 降幅环比收窄 9.7pct</div><div class="d">回款增速差已转正 +3.5pct，现金流先修复。</div></div>
  <div class="card"><div class="t">③ 跌得最狠但性质特殊的</div><div class="v">风电设备</div><div class="n">Q3 单季利润同比 −99.44%</div><div class="d">收入还在涨，是成本与价格战问题。</div></div>
  <div class="card"><div class="t">④ 最不需要担心的</div><div class="v good">公用事业</div><div class="n">三个二级板块全部小幅回落</div><div class="d">无利润搬家、无盈利塌陷，稳态资产。</div></div>
  <div class="card"><div class="t">⑤ 跌得最深的</div><div class="v warn">房地产开发</div><div class="n">两年累计 −46.1% · 连续 5 年下滑</div><div class="d">PE 反升到 43.78 倍——利润塌得比市值快。</div></div>
  <div class="card"><div class="t">⑤ 跌得最深的</div><div class="v warn">房地产开发</div><div class="n">两年累计 −46.1% · 连续 5 年下滑</div><div class="d">PE 反而升到 43.78 倍——利润塌得比市值快。</div></div>
</div>
<div class="box">
  <h4>方法上的一个提醒</h4>
  <p>这一章反复出现同一个模式：<strong>一级行业的方向判断，几乎总是被某一个二级板块绑架</strong>。食品饮料被白酒拖累、电力设备被光伏拖累——如果只看一级行业数字，会把两个完全不同性质的情况混成"下行"这一个词。</p>
  <p>所以看一级行业时，正确的问法不是"这个行业是不是在下行"，而是<strong>"是哪个二级在下行，其他二级在往哪走"</strong>。前者只能得到一个笼统结论，后者才知道该等什么信号。</p>
</div>

<h2 id="s03v"><span class="num">03</span>下跌的二级板块里，有哪些价值股</h2>
<p class="sub">前两章做的是行业层面的事：哪些一级行业在连续下行、哪些二级板块在拖累。这一章把它们接到产品上——<strong>这些正在下跌的板块里，五个价值指数买了哪些股票</strong>。</p>
<div class="box warn">
  <h4>筛选条件与一个必须先说的结论</h4>
  <p><strong>条件</strong>：第二章那 15 个二级板块里，<strong>2024→2026 两年累计归母净利润跌幅超过 5%</strong>的板块，共 8 个（含特殊放行的房地产）；再取这 8 个板块的成分股，与五个价值指数（<strong>中证红利低波动、国证价值100、国证自由现金流、中证800自由现金流、中证全指自由现金流</strong>——红利低波同样算作价值股）的成份股求交集。</p>
  <p><strong>结论先给</strong>：8 个下跌板块里，<strong>6 个有价值股，共 19 只</strong>。真正有分量的有 4 只：<strong>贵州茅台</strong>（中证800自由现金流 11.46%）、<strong>中国国贸</strong>（中证红利低波动 2.15%）、<strong>华能蒙电</strong>（中证红利低波动 1.74%）、<strong>中国平安</strong>（中证红利低波动 1.62%）；其余 15 只单只权重全部低于 0.8%。剩下 2 个板块（<strong>非白酒、电机Ⅱ</strong>）价值指数确实一只都没买。</p>
</div>
<div class="chart">
  <p class="ct">7 个下跌板块 · 两年累计归母净利润跌幅</p>
  <p class="cs">2024 → 2026 累计变动；口径：板块总市值 ÷ PE(TTM) 反推</p>
  {vh_down_chart()}
  <p class="cap">数据见 data/下跌二级板块_价值股.csv。</p>
</div>
<div class="chart">
  <p class="ct">价值股估值排序（按 PB 升序）</p>
  <p class="cs">横轴＝市净率 PB；红色＝当期亏损，绿色＝破净，深蓝＝PB≥1</p>
  {vh_chart()}
  <p class="cap">数据为 2026-12-02 收盘，取自东方财富行情接口。</p>
</div>
<div class="chart">
  <p class="cs">完整清单</p>
  {vh_table()}
  <p class="cap">板块归属按东方财富板块成分股判定；价值指数权重取各自最新报告期截面（红利低波 2026-09-30，其余 2026-12-02）。现价与估值、盈利数据为 2026-12-02 收盘，净利/同比/ROE/毛利率为 2026 年三季报口径（PE(TTM)、PB 为最新价对应）。</p>
</div>

<h3 class="sec" id="s03va">03.1 白酒Ⅱ：唯一的重仓，价值指数买了茅台</h3>
<p class="sub">板块两年累计 −23.7%，价值指数在这块只有 1 只股票。</p>
<div class="box">
  <h4>贵州茅台：占中证800自由现金流 11.46%，是全部价值股中权重最大的一只</h4>
  <p>中证800自由现金流的十大权重里，贵州茅台以 <strong>11.46% 排第一</strong>（第二是电信 10.96%，第三是海油 9.60%）。白酒板块两年利润从 1570 亿掉到 1198 亿（−23.7%），茅台就踩在这个位置上。</p>
  <p>当前估值 PE(TTM) 21.55 倍、PB 6.83 倍，市值 1.85 万亿。<strong>PB 6.83 是这 15 只里最高的</strong>——其余 14 只 PB 全部在 0.76~2.02 之间。也就是说，在这批"下跌板块的价值股"里，茅台是<strong>唯一一个估值不便宜、也不破净的</strong>。</p>
  <p class="muted">这不矛盾：茅台是高端酒，2026 年三季报里高端价格带是唯一双增的部分（茅台是高端酒中唯一双增标的），次高端和中档才在大幅下滑。<strong>白酒板块在跌，但跌的是中低端；价值指数买的是高端。</strong></p>
</div>

<h3 class="sec" id="s03vb">03.2 电力：11 只价值股，但全是小仓位</h3>
<p class="sub">板块两年累计 −14.9%，是唯一有 10 只价值股入选的板块。</p>
<div class="box">
  <h4>破净的多、权重的小</h4>
  <p>10 只电力股里 <strong>6 只 PB&lt;1</strong>（长青集团 1.01、联美控股 1.00、郴电国际 0.76、银星能源 0.93、浙能电力 0.98，另加长城科技同属电网设备 0.91）；PE 最低的是京能电力 9.75 倍、华电国际 11.41 倍、长青集团 11.04 倍。</p>
  <p>但<strong>单只权重全部在 0.62% 以下</strong>——浙能电力 0.619%（国证价值100）、申能股份 0.616%（国证价值100）、中闽能源 0.598%（国证自由现金流/中证全指）、黔源电力 0.569%（同上）、华电国际 0.458%（价值100）。这些是<strong>分散持有的稳定现金流资产</strong>，不是重仓。</p>
  <p class="muted">为什么价值指数会拿一篮子电力股？因为它们满足"经营现金流稳定、分红率高"这一条——这是红利低波和自由现金流系列的选股标准。<strong>所以持有电力股不是因为看好火电周期，而是因为它符合"能持续分红"的筛选条件</strong>。板块两年跌 14.9%，但对指数的影响微乎其微。</p>
</div>

<h3 class="sec" id="s03vc">03.3 房地产开发、光伏设备与电网设备：跌得最狠，持有却极轻</h3>
<p class="sub">房地产开发两年累计 −46.1%、光伏设备 −51.1%，是所有下跌板块里跌得最深的两个。</p>
<div class="box">
  <h4>房地产开发：跌 46%，价值指数只敢拿两只、且都极轻</h4>
  <p>这个板块两年利润从 321 亿掉到 173 亿（<strong>−46.1%</strong>），但五个价值指数只持有 2 只：</p>
  <p><strong>中国国贸</strong>（中证红利低波动 2.147%）——PE 16.51、PB 2.21。它是红利低波里唯一一只房地产股。名字叫"国贸"容易被误解成贸易公司，实质是<strong>北京国贸大厦的包租商</strong>：2026 前三季度租金收入占营收 73.6%，归母净利 9.68 亿、同比 +2.90%，资产负债率仅 13.64%、净现金约 32.3 亿。<strong>它被红利低波选中，是因为商业模式是收租而非开发</strong>——这是「行业分类」与「商业模式」错配的典型。</p>
  <p><strong>天健集团</strong>（国证自由现金流 0.170%）——<strong>PE 为负（当期亏损）、PB 0.44 深度破净</strong>。它能进自由现金流指数是靠现金流标准，但仓位只有 0.17%，说明连指数自己在这个板块上都极度谨慎。</p>
  <p class="muted">两个案例放在一起说明一件事：<strong>同样是"房地产"标签，一个被当成收租资产买，一个被当成开发股买</strong>——前者 PE 16、PB 2.21、盈利在涨；后者亏损、PB 0.44。<strong>分类标签在投资上几乎没有信息量，商业模式才有。</strong></p>
</div>

<div class="box">
  <h4>天合光能：PE 为负，但被中证800自由现金流持有</h4>
  <p>光伏设备板块两年从 474 亿掉到 232 亿（<strong>−51.1%</strong>），是 8 个下跌板块里最惨的。价值指数在这块的持仓只有 <strong>天合光能 1 只</strong>，占中证800自由现金流 0.80%。</p>
  <p><strong>天合光能当前 PE(TTM) 为 −7.77 倍——公司在亏损</strong>。这与板块数据一致：光伏设备是所有新能源板块里唯一归母净利为负的（前三季 −187.92 亿、净利率 −25.04%、ROE −6.58%）。</p>
  <p>但有个反向信号值得注意：<strong>天合光能 2026 年三季报归母净利同比转正 +53.77%</strong>，是光伏组件企业里最早减亏的一批；二季度是行业亏损低点。所以它的 PE 为负是"刚刚要转正"的时点状态，不是继续恶化的信号。</p>
  <p class="muted">另外三只在电网设备（两年累计 −8.0%）：宏力达 PE 73.22 倍、凯发电气 39.74 倍、长城科技 14.28 倍——估值都在中高位，权重都在 0.12% 以下。</p>
</div>

<h3 class="sec" id="s03vd">03.4 红利低波的贡献，和两个真正没人买的板块</h3>
<div class="cards">
  <div class="card"><div class="t">① 中国平安</div><div class="v good">1.62%</div><div class="n">保险Ⅱ · 中证红利低波动</div><div class="d">PE 7.81、PB 0.96 破净，是这批里估值最低的。</div></div>
  <div class="card"><div class="t">② 华能蒙电</div><div class="v good">1.74%</div><div class="n">电力 · 中证红利低波动</div><div class="d">PE 16.14、PB 2.10，权重第二高。</div></div>
  <div class="card"><div class="t">③ 分类≠商业模式</div><div class="v good">中国国贸</div><div class="n">房地产 · 中证红利低波动 2.15%</div><div class="d">实为国贸大厦包租商，租金占营收 73.6%。</div></div>
</div>
<div class="box">
  <h4>红利低波是这批持仓里最"防御"的一只</h4>
  <p>把红利低波算进来之后，命中 2 只：<strong>中国平安</strong>（保险Ⅱ，1.62%）和<strong>华能蒙电</strong>（电力，1.74%）。虽然它们所在的板块都在跌，但两只的估值是全组最低的一档：<strong>中国平安 PE 7.81 倍、PB 0.96（破净）</strong>，在这 17 只里估值最低。</p>
  <p>这正是红利低波的选股逻辑在起作用——它要的是<strong>低估值 + 高股息 + 低波动</strong>，不是利润高增长。所以保险利润回落 41.8% 这种事，对它不是"踩雷"，而是<strong>它本来就在等的估值便宜</strong>。</p>
  <p>对比之下，三个自由现金流指数的编制规则明确剔除了金融业，所以它们在这批下跌板块里的持仓全是实业。两条路线面对同一个下跌板块，选择完全不同：<strong>红利低波买"跌下来变便宜的"，自由现金流买"现金流本身就稳的"</strong>。</p>
</div>
<div class="box">
  <h4>真正没人买的两个板块</h4>
  <p><strong>非白酒（两年 −35.5%）</strong>：价值指数只买茅台，不买其他酒类。啤酒、预调酒、区域酒都不在名单里。</p>
  <p><strong>电机Ⅱ（两年 −5.3%）</strong>：板块 2026 年利润只有 19 亿，池子太小，任何指数都装不下。</p>
  <p class="muted">所以如果你想在这批下跌板块里找"跌下去有机会"的价值股，<strong>能拿到的最直接标的是天合光能</strong>——但它现在还在亏损（PE 为负）、PB 1.11，也没有安全垫。真要找安全垫，是中国平安这种 PE 7.8、PB 0.96 的，但它的下跌原因是股市波动而非经营恶化。</p>
</div>

<div class="box">
  <h4>这一章的方法，和它的局限</h4>
  <p><strong>方法</strong>：行业利润的两年累计跌幅 → 二级板块成分股（东财口径）→ 与五个价值指数成份股求交集 → 叠加当前估值。</p>
  <p><strong>局限</strong>：① 二级板块归属用的是东方财富分类，与申万二级不完全一致，同一只股票可能归到不同板块；② 板块利润是反推值，与年报口径有 3~10% 的差；③ <strong>价值指数的成份股是按"自由现金流"或"红利低波"筛出来的，与"利润在跌"没有因果关系</strong>——它们同时出现在这里，多半是因为恰好符合了选股标准，不是因为指数预判了下跌；④ 五个指数的成份股报告期不同（红利低波为 2026-09-30，其余为 2026-12-02 日频截面），权重不可直接横向比较。</p>
</div>

<h2 id="s02old"><span class="num">04</span>利润分层与背离</h2>
<p class="sub">这一章只回答两件事：现在各行业利润在自己的历史区间里处于什么位置；利润位置和估值位置是否一致。</p>
<div class="cards">
  <div class="card"><div class="t">① 利润在低位</div><div class="v good">{len(lowp)} 个行业</div><div class="n">位于 20 年区间底部 25% 以内</div><div class="d">建筑材料、钢铁、房地产等，利润已接近历史最差。</div></div>
  <div class="card"><div class="t">② 利润在高位</div><div class="v warn">{len(highp)} 个行业</div><div class="n">位于 20 年区间顶部 30% 以上</div><div class="d">电子、有色、石油石化等，利润接近历史最好。</div></div>
  <div class="card"><div class="t">③ 最该警惕的</div><div class="v" style="font-size:17px">利润高 + PE 低</div><div class="n">市场已在定价利润回落</div><div class="d">有色金属就是典型：PE 分位 0.55%，利润却在历史高位。</div></div>
</div>
<p class="lab">各行业利润的 20 年位置</p>
<div class="chart">
  <p class="ct">当前位置 ＝（当前利润 − 20年谷值）÷（20年峰值 − 谷值）</p>
  <p class="cs">100%＝利润在历史最高点，0%＝利润在历史最低点。最新同比为 2025→2026 变化。</p>
  {layer_table(LAYERS)}
  <p class="cap">口径：利润序列见 data/申万行业利润_20年序列.csv；当前位置按各行业自身 20 年区间计算，不同行业之间不可直接比绝对值。</p>
</div>
<p class="lab">利润位置 vs 估值位置</p>
<div class="chart">
  <p class="ct">散点：横轴利润位置，纵轴 PE 历史百分位</p>
  <p class="cs">左上＝利润低但估值贵；右下＝利润高但估值便宜（市场在定价利润回落，最危险）</p>
  {scatter_svg()}
  <p class="cap">口径：横轴来自本章利润序列，纵轴来自乐咕乐股申万行业 PE 历史百分位（2026-12-02）。仅收录 31 个行业中两者口径可比的行业。</p>
</div>
<div class="box warn">
  <h4>周期股最容易踩的坑</h4>
  <p><strong>利润在高位时，PE 反而最低。</strong>因为 PE = 市值 ÷ 利润，利润越厚 PE 越低。这时候看到「PE 只有 5 倍」，以为捡到了便宜货——实际是市场已经预判利润要塌。有色金属 2026 年 PE 历史分位仅 0.55%，而它的利润正处于 20 年最高区域，这就是教科书式的顶部信号。</p>
  <p>反过来，<strong>利润在谷底时 PE 反而最高</strong>，看起来「很贵」，但那可能是机会。钢铁 2026 年 PE 分位 69.8%（利润太薄导致失真），PB 分位却只有 14.6%——周期股上看 PB 更可靠。</p>
</div>

<h2 id="s03"><span class="num">05</span>周期位置怎么判断</h2>
<p class="sub">这一章只讲方法：凭什么说一个行业在周期的哪一段。</p>
<div class="box">
  <h4>三个维度，缺一不可</h4>
  <ul>
    <li><strong>A 盈利水平</strong>——利润同比是高位、接近零还是转负亏损？这是「现在在哪」。</li>
    <li><strong>B 估值水平</strong>——PE-TTM 与 PB 的历史百分位。这是「市场预期到哪了」。</li>
    <li><strong>C 边际方向</strong>——利润增速的环比变化方向、关键商品价格的走势。这是「往哪走」，<strong>底部必须有 C 指向改善，否则只是「跌到一半」</strong>。</li>
  </ul>
  <p><strong>关键区分：「估值低」不等于「周期底部」。</strong>只有 A 显示盈利已接近最差、且 C 显示边际改善或已企稳，才判为周期底部。B 低只说明便宜——市场预期它盈利要回落时，估值分位同样会很低，这恰恰是<strong>风险信号</strong>。</p>
</div>

<h2 id="s04"><span class="num">06</span>各行业周期位置</h2>
<p class="sub">这一章把 31 个行业逐个给结论。结论依据见附录 B 的 A/B/C 三列。</p>
<p class="lab">重点行业单图</p>
<div class="chart">
  <p class="ct">钢铁：20 年利润曲线</p>
  <p class="cs">2015 年 −508 亿是全行业最深的一次亏损，2021 年 +804 亿是峰值</p>
  {big_svg('钢铁')}
</div>
<div class="chart">
  <p class="ct">煤炭：20 年利润曲线</p>
  <p class="cs">2015 年 −48 亿、2022 年 +2370 亿，典型的强周期</p>
  {big_svg('煤炭')}
</div>
<div class="chart">
  <p class="ct">有色金属：20 年利润曲线</p>
  <p class="cs">2022 年后利润一路抬升，2026 年处于历史最高区——但 PE 分位只有 0.55%</p>
  {big_svg('有色金属')}
</div>
<div class="box">
  <h4>怎么用这份清单</h4>
  <p>判断一个行业是否值得参与，顺序是：<strong>先看利润在周期的哪一段（A）→ 再看估值是不是已经反映了（B）→ 最后看边际方向有没有转（C）</strong>。三者中缺 A 就是接刀，缺 C 就是赌拐点，只有 B 低而 A、C 都不支持，就是陷阱。</p>
</div>

<h2 id="s05"><span class="num">07</span>案例：食品饮料</h2>
<p class="sub">这一节用食品饮料做个完整案例：把 20 年利润曲线、增速节奏和细分结构放在一起看。</p>
<div class="chart">
  <p class="ct">申万食品饮料一级行业 · 归母净利润 20 年走势（亿元）</p>
  <p class="cs">2007-2016 为 Wind 官方汇总口径；2017 起用年末 TTM 快照反推；空心圈为 2022-2025 官方全年口径对照</p>
  {food_big()}
  <p class="cap">数据见 data/申万行业利润_20年序列.csv（口径说明见附录 B）。<strong>注意</strong>：右段为年末 TTM 快照（如 2025-12-31 那点 = 2024Q4+2025Q1~Q3 的滚动利润），与官方全年口径差 3~10%；跨 2016/2017 的同比不可直接读。</p>
</div>
<div class="chart">
  <p class="ct">申万食品饮料一级行业 · 归母净利润同比增速</p>
  <p class="cs">红＝增长 · 绿＝下滑 · 单位：%</p>
  {food_yoy()}
  <p class="cap">增速的转折点比利润绝对值更早出现，这是判断周期位置的关键。</p>
</div>
<div class="cards">
  <div class="card"><div class="t">① 20 年长什么样</div><div class="v">104 → 2011</div><div class="n">2007 年 104 亿 → 2024 年峰值 2011 亿</div><div class="d">17 年利润涨了近 20 倍，这是典型的消费升级长牛。</div></div>
  <div class="card"><div class="t">② 顶在哪</div><div class="v">2024 年</div><div class="n">官方全年 2170.5 亿 · +5.6%</div><div class="d">增速已从 2023 年的 +16.9% 腰斩到 +5.6%，2024 就是顶。</div></div>
  <div class="card"><div class="t">③ 跌多深</div><div class="v warn">2025 −13.8%</div><div class="n">TTM 1733 亿 · 官方 1785 亿</div><div class="d">Q4 单季营收 −30%、净利 −46%，是全年最惨一段。</div></div>
  <div class="card"><div class="t">④ 拐点信号</div><div class="v good">2026Q1 +3.2%</div><div class="n">营收 +3.48%、净利 +3.24%</div><div class="d">由负转正，白酒降幅从 −18.1% 收窄到 −0.69%。</div></div>
</div>
<div class="box">
  <h4>20 年曲线给了三个新信息</h4>
  <p><strong>① 这一次下跌，在 20 年尺度上只是第一次真正回撤。</strong>2007 年以来行业利润从 104 亿涨到 2011 亿，中间只有 2014 年一次小回落（−5.1%），2015 年还创了新高 590 亿。2025 年这轮 −13.8% 是<strong>样本期内的最大单年跌幅</strong>，也是第一次出现连续两年负增长。</p>
  <p><strong>② 涨了 17 年，估值早透支了。</strong>这轮下跌之前的 2021-2024 年，食品饮料的 PE-TTM 分位长期处在 80% 以上的高位。利润增速从 +50% 掉到 +5.6% 的过程里，估值没有同步回落——这是典型的「利润见顶、估值还没跌完」。</p>
  <p><strong>③ 真正的拐点信号在 2026Q1，不是 2025 年报。</strong>行业整体营收 +3.48%、净利 +3.24%，结束了连续下滑；白酒降幅从 −18.13% 收窄到 −0.69%。这是<strong>边际改善的实证</strong>，而不是靠估值便宜推断的。</p>
</div>
<div class="box">
  <h4>跌幅来自哪里</h4>
  <p>2025 年利润下跌几乎全来自<strong>白酒</strong>：它一家占全行业利润的 71%，营收 −18.13%、净利 −24.10%，产量 354.9 万千升、同比 −12.1%，已连续第九年下滑。</p>
  <p>其余赛道是另一幅景象——预制菜 +27.3%、软饮料营收 +11.07%、净利 +21.9%、休闲零食市场规模增速回落至 2%~3%。<strong>所以这不是「食品饮料不行了」，是「白酒不行了，而大众品还在增长」</strong>：修复会很慢且不均衡，靠的是报表出清和价盘修复，价盘比报表慢。</p>
</div>

<h2 id="sA"><span class="num">A</span>数据来源与截止日</h2>
<table>
  <thead><tr><th class="l">数据项</th><th class="l">来源</th><th class="l">截止日 / 口径</th></tr></thead>
  <tbody>
    <tr><td class="l">行业利润序列 2007-2016</td><td class="l">Wind「A股财务指标」申万一级行业归母净利润合计（公开检索）</td><td class="l">每年 31 个行业，单位亿元；官方汇总口径</td></tr>
    <tr><td class="l">行业利润序列 2017-2026</td><td class="l">东方财富 RPT_VALUEINDUSTRY_DET：行业总市值 ÷ PE(TTM) 反推</td><td class="l">每年最后可得交易日；2026 年为前三季度滚动口径</td></tr>
    <tr><td class="l">行业估值分位</td><td class="l">乐咕乐股「申万行业滚动/静态市盈率、市净率、股息率」一览表</td><td class="l">2026-12-02，31 个申万一级行业</td></tr>
    <tr><td class="l">行业分类映射</td><td class="l">本项目 scripts/build_sw_industry_mapping.py</td><td class="l">东财三级板块按业务归属归拢为申万一级，非官方口径</td></tr>
    <tr><td class="l">二级行业利润序列（02 章）</td><td class="l">东方财富 RPT_VALUEINDUSTRY_DET（板块总市值 ÷ PE_TTM 反推）</td><td class="l">食品饮料 6 个、电力设备 6 个、公用事业 3 个、房地产 2 个，共 17 个板块 × 2017-2026；2026 为截至 12-02 的滚动口径。数据文件 data/四个行业_二级利润序列.csv / .json</td></tr>
    <tr><td class="l">下跌二级板块 × 价值股交集（03 章）</td><td class="l">东方财富板块成分股 + 五个价值指数（含中证红利低波动）成份股求交集；估值取东财行情接口</td><td class="l">筛选：2024→2026 两年累计归母净利润跌幅 &gt; 5% 的 8 个二级板块（含房地产特殊放行）；命中价值股 19 只（白酒Ⅱ 1 / 电力 11 / 电网设备 3 / 保险Ⅱ 1 / 光伏设备 1 / 房地产开发 2），非白酒、电机Ⅱ 无价值股。数据文件 data/下跌二级板块_价值股.csv / .json</td></tr>
    <tr><td class="l">二级行业三季报交叉验证</td><td class="l">Wind A股概念板块表 + 各券商 2026Q3 行业总结</td><td class="l">保险、证券、白酒、乳制品、软饮料、零食、调味品、光伏、风电、电池、储能等 19 条口径指标，用于验证反推序列的方向与量级。数据文件 data/四个行业_二级验证_三季报口径.csv / .json</td></tr>
    <tr><td class="l">食品饮料案例（20 年曲线 + 官方口径对照）</td><td class="l">Wind「A股财务指标」2007-2016 + 东财 PE/市值反推 2017-2026；官方全年口径对照取自 Wind「A股概念板块表」+ 万联证券行业研报</td><td class="l">20 年序列 2007-2026；官方全年口径对照覆盖 2022-2025；2026Q1 边际数据来自万联证券 2026-11-27</td></tr>
    <tr><td class="l">数据文件</td><td class="l">本项目 data 目录</td><td class="l">申万行业利润_20年序列、申万行业利润_2007起_历史段、申万行业利润序列_2017起、东财行业估值历史_年度、sw_industry_valuation_percentile</td></tr>
  </tbody>
</table>

<h2 id="sB"><span class="num">B</span>口径说明与局限</h2>
<div class="box warn">
  <h4>必须知道的四个局限</h4>
  <p>① <strong>2016→2017 是口径断点。</strong>前段是 Wind 官方汇总，后段是市值÷PE 反推。跨这两年的同比不可直接比较——钢铁 2016→2017 变化 +251%、基础化工 +133%，都是断点造成的，不是真实增长。</p>
  <p>② <strong>反推口径与官方口径不完全一致。</strong>校验：食品饮料 2025 年反推 1733 亿 vs 官方 1785 亿（差 2.9%），银行 2.1 万亿 vs 约 2.1 万亿（吻合）。</p>
  <p>③ <strong>行业边界是本项目自己映射的。</strong>东财用自有三级分类，本项目按业务归属归拢为申万一级，映射脚本见 scripts/build_sw_industry_mapping.py，可复核可修改。</p>
  <p>④ <strong>2026 年不是全年。</strong>利润为前三季度滚动口径，与 2025 年全年不可直接比增速。</p>
</div>
<div class="box">
  <p><strong>与其它报告的关系</strong>：指数的编制规则、估值温度、成份股与调样历史，见 <a href="./价值投资ETF·选股规则.html">价值投资指数 · 逐一分析</a>；以价值指数成份股为样本的周期分析，见 <a href="./价值指数·行业周期分析.html">价值指数 · 行业周期分析</a>。本报告只回答「行业在周期哪一段」这一个问题。</p>
</div>

<footer>
  <p><strong>免责声明</strong>：本报告基于公开数据与公开行业研报，仅供参考，不构成投资建议。市场有风险，投资需谨慎。任何投资决策应结合个人风险承受能力、资金状况和投资目标独立判断，必要时咨询持牌专业机构。过往表现不预示未来收益。</p>
  <p>项目：A股股票投资研究 · 行业周期专项 · 生成于 2026-12-02</p>
</footer>

</div></body></html>
'''
open(OUT,'w',encoding='utf-8').write(html)
print('新报告已生成：',OUT,'长度',len(html))
print('行业数',len(ORDER))
