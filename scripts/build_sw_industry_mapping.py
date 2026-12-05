# -*- coding: utf-8 -*-
"""申万31个一级行业 ↔ 东财行业板块分组映射，汇总行业利润序列。

东财用自有三级分类，本映射按「申万一级行业的业务范围」把东财板块归拢，
用于拼合行业利润总盘。映射依据为各板块主营业务归属，已逐一核对。
"""
import json,csv,collections

BASE='/Users/openclaw002/projects/stock-value-research'

SW_MAP={
'农林牧渔':['种植业','养殖业','饲料','渔业','农产品加工','农业综合Ⅱ'],
'基础化工':['化学制品','化学原料','化学纤维','农化制品','塑料','橡胶','炼化及贸易'],
'钢铁':['普钢','特钢Ⅱ','冶钢原料'],
'有色金属':['小金属','贵金属','能源金属','工业金属','金属新材料'],
'电子':['半导体','元件','光学光电子','消费电子','电子化学品Ⅱ','其他电子Ⅱ'],
'汽车':['汽车整车','汽车零部件','汽车服务','商用车','乘用车'],
'家用电器':['白色家电','黑色家电','小家电','厨卫电器','照明设备Ⅱ','家电零部件Ⅱ','其他家电Ⅱ'],
'食品饮料':['白酒Ⅱ','饮料乳品','食品加工','休闲食品','调味发酵品Ⅱ','非白酒'],
'纺织服饰':['纺织制造','服装家纺','饰品'],
'轻工制造':['造纸','包装印刷','家居用品','文娱用品'],
'医药生物':['化学制药','中药Ⅱ','生物制品','医疗器械','医疗服务','医药商业'],
'公用事业':['电力','燃气Ⅱ'],
'交通运输':['航运港口','物流','铁路公路','航空机场'],
'房地产':['房地产开发','房地产服务'],
'商贸零售':['商业百货','贸易Ⅱ','互联网电商','专业连锁Ⅱ','一般零售'],
'社会服务':['旅游及景区','旅游零售Ⅱ','酒店餐饮','教育','专业服务','人力资源服务'],
'银行':['银行Ⅱ'],
'非银金融':['证券Ⅱ','保险Ⅱ','多元金融'],
'综合':['综合Ⅱ'],
'建筑材料':['装修建材','水泥','玻璃玻纤'],
'建筑装饰':['基础建设','房屋建设Ⅱ','专业工程','装修装饰Ⅱ','工程咨询服务Ⅱ'],
'电力设备':['光伏设备','风电设备','电网设备','其他电源设备Ⅱ','电机Ⅱ','电池'],
'机械设备':['通用设备','专用设备','工程机械','自动化设备'],
'国防军工':['航天装备Ⅱ','航空装备Ⅱ','军工电子Ⅱ','航海装备Ⅱ'],
'计算机':['软件开发','计算机设备','IT服务Ⅱ'],
'传媒':['出版','影视院线','广告营销','游戏Ⅱ','数字媒体'],
'通信':['通信服务','通信设备'],
'煤炭':['煤炭开采','焦炭Ⅱ'],
'石油石化':['油气开采Ⅱ','油服工程','炼化及贸易'],
'环保':['环保设备Ⅱ'],
'美容护理':['医疗美容'],
}

def main():
    rows=list(csv.DictReader(open(f'{BASE}/data/东财行业估值历史_年度.csv',encoding='utf-8')))
    by_board=collections.defaultdict(dict)
    for r in rows:
        by_board[r['board_name']][int(r['year'])]=r
    all_names=set(by_board)
    # 检查映射里不存在的板块名
    bad=set()
    for sw,bl in SW_MAP.items():
        for b in bl:
            if b not in all_names: bad.add((sw,b))
    if bad: print('⚠ 映射中不存在的板块（将忽略）:',bad)
    out=[]
    for sw,bl in SW_MAP.items():
        for y in range(2017,2027):
            np_=0.0; mc=0.0; used=[]; pbw=0.0
            for b in bl:
                r=by_board.get(b,{}).get(y)
                if not r or not r['net_profit_yi']: continue
                np_+=float(r['net_profit_yi']); mc+=float(r['total_mc_yi'] or 0)
                pbw+=float(r['pb'] or 0); used.append(b)
            out.append(dict(industry=sw,year=y,
                net_profit_yi=round(np_,2) if used else None,
                total_mc_yi=round(mc,2) if used else None,
                pb_avg=round(pbw/len(used),3) if used else None,
                n_boards=len(used),boards='|'.join(used)))
    out.sort(key=lambda r:(r['industry'],r['year']))
    with open(f'{BASE}/data/申万行业利润序列_2017起.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['industry','year','net_profit_yi','total_mc_yi','pb_avg','n_boards','boards'])
        w.writeheader(); w.writerows(out)
    json.dump(dict(source='东方财富 RPT_VALUEINDUSTRY_DET（PE/市值反推利润）+ 申万↔东财板块映射',
      asof='2026-12-04',
      note='行业利润 = Σ(东财子板块总市值/PE_TTM)，单位亿元；映射为按业务归属的板块归拢，非官方申万口径，仅用于看长周期趋势',
      mapping=SW_MAP, rows=out),open(f'{BASE}/data/申万行业利润序列_2017起.json','w'),ensure_ascii=False,indent=2)
    print('落盘',len(out),'行')
    print('\n各行业 2025 年利润（亿元）：')
    for r in out:
        if r['year']==2025:
            v=f"{r['net_profit_yi']:,.0f}" if r['net_profit_yi'] else '—'
            print(f"  {r['industry']:<8}{v:>10}  ({r['n_boards']} 板块)")
    # 序列完整度
    print('\n各行业有效年份数：')
    cnt=collections.Counter(r['industry'] for r in out if r['net_profit_yi'])
    for k,v in sorted(cnt.items(),key=lambda x:-x[1]):
        print(f'  {k:<8}{v}')

if __name__=='__main__':
    main()
