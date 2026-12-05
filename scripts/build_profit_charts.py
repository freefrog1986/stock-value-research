# -*- coding: utf-8 -*-
"""生成各行业近20年利润走势图（SVG 小图网格）"""
import json,csv,collections,os

BASE='/Users/openclaw002/projects/stock-value-research'
rows=list(csv.DictReader(open(f'{BASE}/data/申万行业利润_20年序列.csv',encoding='utf-8')))
SER=collections.defaultdict(dict)
for r in rows:
    if r['net_profit_yi']:
        SER[r['industry']][int(r['year'])]=float(r['net_profit_yi'])

# 行业按「2025 利润规模」降序，便于阅读
size={ind:sum(v.values()) for ind,v in SER.items()}
ORDER=sorted(SER,key=lambda i:-size[i])

def mini_svg(ind, w=320, h=150):
    """单行业利润走势小图"""
    d=SER[ind]; yrs=sorted(d)
    if len(yrs)<2: return ''
    vs=[d[y] for y in yrs]
    lo,hi=min(vs),max(vs); rng=(hi-lo) or 1
    L,R,T,B=34,8,14,22
    def X(i): return L+(w-L-R)*i/(len(yrs)-1)
    def Y(v): return T+(h-T-B)*(1-(v-lo)/rng)
    out=[f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto;display:block" xmlns="http://www.w3.org/2000/svg">']
    # 零轴（有负值时）
    if lo<0:
        zy=Y(0)
        out.append(f'<line x1="{L}" y1="{zy:.1f}" x2="{w-R}" y2="{zy:.1f}" stroke="#c9d2dc" stroke-width="1"/>')
    # 面积 + 线
    pts=' '.join(f'{X(i):.1f},{Y(v):.1f}' for i,v in enumerate(vs))
    if lo<0:
        area=f'{L},{Y(0):.1f} '+pts+f' {X(len(vs)-1):.1f},{Y(0):.1f}'
        out.append(f'<polygon points="{area}" fill="#1b3a5c" opacity=".07"/>')
    else:
        area=f'{L},{h-B} '+pts+f' {X(len(vs)-1):.1f},{h-B}'
        out.append(f'<polygon points="{area}" fill="#1b3a5c" opacity=".07"/>')
    out.append(f'<polyline points="{pts}" fill="none" stroke="#1b3a5c" stroke-width="1.6" stroke-linejoin="round"/>')
    # 2020 之后用浅色区分（口径切换后）
    idx20=yrs.index(2020) if 2020 in yrs else None
    if idx20 is not None and idx20>0:
        pts2=' '.join(f'{X(i):.1f},{Y(v):.1f}' for i,v in enumerate(vs) if i>=idx20)
        out.append(f'<polyline points="{pts2}" fill="none" stroke="#0f766e" stroke-width="1.6" stroke-linejoin="round"/>')
    # 峰值谷底标注
    hi=max(range(len(vs)),key=lambda i:vs[i]); lo_i=min(range(len(vs)),key=lambda i:vs[i])
    for i,col,dy in [(hi,'#b91c1c',-5),(lo_i,'#15803d',11)]:
        out.append(f'<circle cx="{X(i):.1f}" cy="{Y(vs[i]):.1f}" r="2.4" fill="{col}"/>')
    # 轴标签
    out.append(f'<text x="{L-3}" y="{T+3}" text-anchor="end" font-size="8.5" fill="#6b7885">{hi/10000:.1f}万亿</text>' if hi>10000 else
               f'<text x="{L-3}" y="{T+3}" text-anchor="end" font-size="8.5" fill="#6b7885">{hi:,.0f}</text>')
    out.append(f'<text x="{L-3}" y="{h-B+3}" text-anchor="end" font-size="8.5" fill="#6b7885">{lo:,.0f}</text>')
    # 年份
    out.append(f'<text x="{L}" y="{h-6}" font-size="8" fill="#9aa5b1">{yrs[0]}</text>')
    out.append(f'<text x="{w-R}" y="{h-6}" text-anchor="end" font-size="8" fill="#9aa5b1">{yrs[-1]}</text>')
    out.append('</svg>')
    return ''.join(out)

def grid_svg(inds, cols=3):
    """把多张小图排成一张 SVG 网格"""
    cw,ch=336,212
    rowsn=(len(inds)+cols-1)//cols
    W=cols*cw; H=rowsn*ch
    out=[f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" xmlns="http://www.w3.org/2000/svg">']
    for k,ind in enumerate(inds):
        r,c=divmod(k,cols)
        ox,oy=c*cw,r*ch
        out.append(f'<g transform="translate({ox},{oy})">')
        out.append(f'<rect x="4" y="4" width="{cw-8}" height="{ch-8}" rx="8" fill="#fff" stroke="#e3e8ee"/>')
        d=SER[ind]; yrs=sorted(d); vs=[d[y] for y in yrs]
        lo,hi=min(vs),max(vs); rng=(hi-lo) or 1
        # 若有极端负值（如钢铁2015的-508），把Y轴下界收在 -0.5*hi 附近，极端点用单独的红色标记+虚线引出
        axis_lo = min(lo, 0) if lo < -0.3*hi else lo
        L,R,T,B=54,12,34,30
        w2,h2=cw-8,ch-8
        def X(i): return L+(w2-L-R)*i/(len(yrs)-1)
        def Y(v): return T+(h2-T-B)*(1-(v-axis_lo)/(hi-axis_lo))
        out.append(f'<text x="12" y="20" font-size="12.5" font-weight="700" fill="#1b3a5c">{ind}</text>')
        _t=vs[-2]
        _lab = f'2025 {_t/10000:.2f}T' if _t>=10000 else (f'2025 {_t/1000:.1f}k' if _t>=1000 else f'2025 {_t:,.0f}')
        out.append(f'<text x="{w2-12}" y="20" text-anchor="end" font-size="10" fill="#6b7885">{_lab}</text>')
        if lo<0:
            out.append(f'<line x1="{L}" y1="{Y(0):.1f}" x2="{w2-R}" y2="{Y(0):.1f}" stroke="#c9d2dc"/>')
        pts=' '.join(f'{X(i):.1f},{Y(v):.1f}' for i,v in enumerate(vs))
        base = Y(0) if axis_lo<0 else h2-B
        out.append(f'<polygon points="{L},{base:.1f} '+pts+f' {X(len(vs)-1):.1f},{base:.1f}" fill="#1b3a5c" opacity=".07"/>')
        out.append(f'<polyline points="{pts}" fill="none" stroke="#1b3a5c" stroke-width="1.7" stroke-linejoin="round"/>')
        i20=yrs.index(2020) if 2020 in yrs else None
        if i20:
            pts2=' '.join(f'{X(i):.1f},{Y(v):.1f}' for i,v in enumerate(vs) if i>=i20)
            out.append(f'<polyline points="{pts2}" fill="none" stroke="#0f766e" stroke-width="1.7" stroke-linejoin="round"/>')
        hi=max(range(len(vs)),key=lambda i:vs[i]); li=min(range(len(vs)),key=lambda i:vs[i])
        out.append(f'<circle cx="{X(hi):.1f}" cy="{Y(vs[hi]):.1f}" r="3" fill="#b91c1c"/>')
        _ly = max(Y(vs[li]), h2-B-2)
        out.append(f'<circle cx="{X(li):.1f}" cy="{_ly:.1f}" r="3" fill="#15803d"/>')
        if vs[li]<axis_lo:
            out.append(f'<path d="M{X(li):.1f},{_ly+4} l0,6 m-2.5,-2.5 l2.5,2.5 l2.5,-2.5" stroke="#15803d" stroke-width="1.2" fill="none"/>')
        def fmt(v):
            if abs(v)>=10000: return f'{v/10000:.1f}T'
            if abs(v)>=1000: return f'{v/1000:.1f}k'
            return f'{v:,.0f}'
        out.append(f'<text x="10" y="{T+2}" font-size="8.5" fill="#6b7885">峰值 {fmt(hi)}</text>')
        _gl = f'谷值 {fmt(lo)}' + (' ⚠' if lo<axis_lo else '')
        out.append(f'<text x="10" y="{h2-B-8}" font-size="8.5" fill="#6b7885">{_gl}</text>')
        for i,y in enumerate(yrs):
            if y in (2007,2013,2019,2026):
                _tx = min(max(X(i), L+8), w2-R-8)
                out.append(f'<text x="{_tx:.1f}" y="{h2-9}" text-anchor="middle" font-size="8.5" fill="#9aa5b1">{y}</text>')
        out.append('</g>')
    out.append('</svg>')
    return ''.join(out)

if __name__=='__main__':
    print('行业数',len(ORDER))
    for i in range(0,len(ORDER),9):
        chunk=ORDER[i:i+9]
        svg=grid_svg(chunk)
        fn=f'/tmp/grid_{i//9}.svg'
        open(fn,'w',encoding='utf-8').write(svg)
        print(f'  组 {i//9+1}: {chunk} → {fn} ({len(svg)} 字符)')
    json.dump(ORDER,open('/tmp/industry_order.json','w'),ensure_ascii=False)
