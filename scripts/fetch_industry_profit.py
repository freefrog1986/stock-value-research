# -*- coding: utf-8 -*-
"""抓取东财行业估值历史（PE/PB/总市值），反推行业净利润序列。
反推公式：行业净利润(TTM) = 行业总市值 / PE_TTM
输出：data/东财行业估值历史_年度.csv（每年最后交易日）
"""
import json,subprocess,time,csv,collections,os,sys

BASE='/Users/openclaw002/projects/stock-value-research'
OUT_CSV=f'{BASE}/data/东财行业估值历史_年度.csv'
OUT_JSON=f'{BASE}/data/东财行业估值历史_年度.json'

def fetch(url, timeout=30):
    for _ in range(3):
        r=subprocess.run(['curl','-sS','-m',str(timeout),'-A','Mozilla/5.0',
                          '-H','Referer: https://data.eastmoney.com/',url],
                         capture_output=True,text=True)
        try: return json.loads(r.stdout)
        except: time.sleep(1)
    return None

def board_list():
    """东财全部行业板块 name->code（按 BOARD_NAME 覆盖多 code 时取第一个）"""
    out={}
    for pn in (1,2,3):
        u=('https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_VALUEINDUSTRY_DET'
           f'&columns=BOARD_NAME,BOARD_CODE,TRADE_DATE&pageSize=500&pageNumber={pn}'
           '&sortColumns=TRADE_DATE&sortTypes=-1')
        d=fetch(u); r=(d or {}).get('result')
        if not r: break
        for x in r['data']:
            if x['BOARD_NAME'] not in out: out[x['BOARD_NAME']]=x['BOARD_CODE']
        if len(r['data'])<500: break
    return out

def one_board_history(code):
    """拉某板块全部历史（分页），返回 date->row"""
    hist={}
    for pn in range(1,7):
        u=('https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_VALUEINDUSTRY_DET'
           f'&columns=BOARD_NAME,BOARD_CODE,TRADE_DATE,PE_TTM,PB_MRQ,TOTAL_MARKET_CAP'
           f'&filter=(BOARD_CODE%3D%22{code}%22)&pageSize=500&pageNumber={pn}'
           '&sortColumns=TRADE_DATE&sortTypes=-1')
        d=fetch(u); r=(d or {}).get('result')
        if not r or not r.get('data'): break
        for x in r['data']:
            hist[x['TRADE_DATE'][:10]]=x
        if pn>=int(r.get('pages') or 1): break
    return hist

if __name__=='__main__':
    bs=board_list()
    print('板块数',len(bs),flush=True)
    rows=[]
    for i,(name,code) in enumerate(bs.items(),1):
        hist=one_board_history(code)
        if not hist: continue
        byyear={}
        for dt,x in hist.items():
            y=dt[:4]
            if y not in byyear or dt>byyear[y][0]: byyear[y]=(dt,x)
        for y,(dt,x) in byyear.items():
            pe=x['PE_TTM']; mc=x['TOTAL_MARKET_CAP']
            np_=mc/pe if (pe and pe>0 and mc) else None
            rows.append(dict(board_name=name,board_code=code,year=int(y),date=dt,
                pe=pe,pb=x['PB_MRQ'],
                total_mc_yi=round(mc/1e8,2) if mc else None,
                net_profit_yi=round(np_/1e8,2) if np_ else None))
        if i%10==0: print(f'  {i}/{len(bs)} 已处理',flush=True)
    rows.sort(key=lambda r:(r['board_name'],r['year']))
    with open(OUT_CSV,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['board_name','board_code','year','date','pe','pb','total_mc_yi','net_profit_yi'])
        w.writeheader(); w.writerows(rows)
    json.dump(dict(source='东方财富 RPT_VALUEINDUSTRY_DET',asof='2026-12-04',
      note='行业净利润(TTM) = 行业总市值 / PE_TTM，单位亿元；每年取最后一个可得交易日',
      rows=rows),open(OUT_JSON,'w'),ensure_ascii=False,indent=2)
    print('落盘',len(rows),'行')
