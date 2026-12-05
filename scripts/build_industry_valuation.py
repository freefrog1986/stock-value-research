"""整理申万一级行业 PE/PB 近十年估值数据，输出长表 CSV + 宽表 JSON。

数据来源：Wind Alice（get_financial_data / get_index_fundamentals）
数据时点：2026-12-01 收盘
口径：PE_TTM（滚动市盈率）、PB_LF（最新市净率）；分位为当前值在近 10 年日频序列中的百分位，越小越接近历史低位。
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
AS_OF = "2026-12-01"
SOURCE = "Wind Alice · get_financial_data / get_index_fundamentals"

# windcode, 行业名, PE_TTM, PB_LF, PE近10年分位%, PB近10年分位%
ROWS = [
    ("801010.SI", "农林牧渔", 84.24, 2.35, 89.1179, 9.5631),
    ("801030.SI", "基础化工", 21.39, 1.81, 43.1575, 21.4757),
    ("801040.SI", "钢铁", 33.83, 0.88, 89.4477, 10.8821),
    ("801050.SI", "有色金属", 12.55, 2.24, 0.5359, 37.3866),
    ("801080.SI", "电子", 39.53, 4.53, 37.8813, 83.5944),
    ("801110.SI", "家用电器", 15.99, 2.32, 60.3462, 14.8392),
    ("801120.SI", "食品饮料", 23.06, 3.48, 27.0816, 5.6472),
    ("801130.SI", "纺织服饰", 23.77, 1.64, 42.4567, 13.8500),
    ("801140.SI", "轻工制造", 32.32, 1.60, 83.2234, 7.9555),
    ("801150.SI", "医药生物", 28.88, 2.40, 26.9580, 5.6884),
    ("801160.SI", "公用事业", 24.70, 1.52, 75.3092, 33.8005),
    ("801170.SI", "交通运输", 15.71, 1.16, 31.6983, 1.5664),
    ("801180.SI", "房地产", 10.82, 0.71, 36.8096, 10.6760),
    ("801200.SI", "商贸零售", 29.75, 1.48, 49.9588, 26.1748),
    ("801210.SI", "社会服务", 39.25, 2.31, 31.4509, 3.2152),
    ("801230.SI", "综合", 61.86, 1.90, 84.0890, 52.8854),
    ("801710.SI", "建筑材料", 29.91, 1.27, 83.3883, 18.0544),
    ("801720.SI", "建筑装饰", 14.35, 0.62, 82.1517, 1.0717),
    ("801730.SI", "电力设备", 22.88, 2.14, 13.4790, 18.7964),
    ("801740.SI", "国防军工", 50.66, 2.72, 9.1509, 30.9975),
    ("801750.SI", "计算机", 55.15, 3.29, 40.9728, 24.0313),
    ("801760.SI", "传媒", 34.83, 2.39, 42.4567, 40.5606),
    ("801770.SI", "通信", 30.23, 3.64, 18.6727, 85.9439),
    ("801780.SI", "银行", 6.79, 0.54, 71.6818, 38.0874),
    ("801790.SI", "非银金融", 11.34, 1.02, 3.9159, 6.1006),
    ("801880.SI", "汽车", 24.55, 1.93, 45.3833, 27.1228),
    ("801890.SI", "机械设备", 35.18, 2.67, 71.9291, 66.4468),
    ("801950.SI", "煤炭", 16.14, 1.46, 81.3608, 69.5796),
    ("801960.SI", "石油石化", 13.59, 1.28, 21.4845, 27.9472),
    ("801970.SI", "环保", 21.49, 1.32, 34.2268, 6.9662),
    ("801980.SI", "美容护理", 25.74, 2.11, 1.2778, 0.2885),
]


def main():
    DATA.mkdir(exist_ok=True)

    # 长表 CSV：每个行业 2 行（PE / PB）
    with open(DATA / "industry_valuation_long.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["windcode", "industry", "indicator", "value", "unit", "pct_10y", "date", "source"])
        for code, name, pe, pb, pe_pct, pb_pct in ROWS:
            w.writerow([code, name, "PE_TTM", pe, "倍", round(pe_pct, 4), AS_OF, SOURCE])
            w.writerow([code, name, "PB_LF", pb, "倍", round(pb_pct, 4), AS_OF, SOURCE])

    # 宽表 JSON
    payload = {
        "as_of": AS_OF,
        "source": SOURCE,
        "universe": "申万一级行业（31 个）",
        "definition": "分位 = 当前估值在近 10 年日频序列中的百分位，数值越小越接近历史低位",
        "rows": [
            {
                "windcode": c,
                "industry": n,
                "pe_ttm": pe,
                "pb_lf": pb,
                "pe_pct_10y": round(pe_pct, 4),
                "pb_pct_10y": round(pb_pct, 4),
            }
            for c, n, pe, pb, pe_pct, pb_pct in ROWS
        ],
    }
    (DATA / "industry_valuation_wide.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 排序输出：按 max(PE分位, PB分位) 升序 —— 两个数都低才排前面
    ranked = sorted(ROWS, key=lambda r: max(r[4], r[5]))
    print(f"{'行业':<8} {'PE':>7} {'PE分位':>8} {'PB':>6} {'PB分位':>8} {'双低上限':>8}")
    for code, name, pe, pb, pe_pct, pb_pct in ranked:
        flag = "  <<< 双低" if max(pe_pct, pb_pct) < 30 else ""
        print(f"{name:<8} {pe:>7.2f} {pe_pct:>7.1f}% {pb:>6.2f} {pb_pct:>7.1f}% {max(pe_pct,pb_pct):>7.1f}%{flag}")


if __name__ == "__main__":
    main()
