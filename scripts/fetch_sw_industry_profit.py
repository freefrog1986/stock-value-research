# -*- coding: utf-8 -*-
"""抓取申万一级行业近20年年度归母净利润与营业收入（东财接口，成分股逐只取数后汇总）"""
import json,subprocess,time,collections,sys,os

BASE='/Users/openclaw002/projects/stock-value-research'

def fetch(url, referer='https://data.eastmoney.com/', timeout=30):
    r=subprocess.run(['curl','-sS','-m',str(timeout),'-A','Mozilla/5.0','-H',f'Referer: {referer}',url],
                     capture_output=True,text=True)
    try: return json.loads(r.stdout)
    except: return None

# 1) 行业板块代码表（东财 m:90 s:4 全部行业板块，按名称匹配申万一级）
def get_boards():
    url=('https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=500&po=1&np=1&fltt=2&invt=2'
         '&fid=f3&fs=m:90+s:4&fields=f12,f14')
    d=fetch(url,referer='https://quote.eastmoney.com/')
    return {x['f14']:x['f12'] for x in (d or {}).get('data',{}).get('diff',[])}

# 2) 某板块的成分股代码
def get_stocks(bk):
    url=(f'https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=600&po=1&np=1&fltt=2&invt=2'
         f'&fid=f3&fs=b:{bk}&fields=f12,f14')
    d=fetch(url,referer='https://quote.eastmoney.com/')
    return [(x['f12'],x['f14']) for x in (d or {}).get('data',{}).get('diff',[])]

# 3) 单只股票的历史年度财务（近 N 期年报）
def get_fin(code, limit=30):
    secu=code+'.'+('SH' if code.startswith('6') else 'SZ')
    url=('https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_F10_FINANCE_MAINFINADATA'
         f'&columns=SECUCODE,REPORT_DATE,REPORT_TYPE,PARENTNETPROFIT,TOTALOPERATEREVE'
         f'&filter=(SECUCODE%3D%22{secu}%22)&pageSize={limit}&sortColumns=REPORT_DATE&sortTypes=-1')
    d=fetch(url)
    r=(d or {}).get('result')
    if not r: return {}
    out={}
    for row in r['data']:
        if row.get('REPORT_TYPE')!='年报': continue
        y=row['REPORT_DATE'][:4]
        out[y]=dict(np=row.get('PARENTNETPROFIT'), rev=row.get('TOTALOPERATEREVE'))
    return out

if __name__=='__main__':
    boards=get_boards()
    print('行业板块总数',len(boards))
    print('样例:',list(boards.items())[:5])
