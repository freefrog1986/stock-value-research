#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
拉取申万一级行业的东财板块周线（2015-01-01 ~ 2026-12-02），按 2026 年总市值加权
合成行业指数，落盘为 data/行业指数_周线.csv

- 每个子板块周线失败自动重试（指数退避 sleep），结果缓存到 data/.cache/kline/
- 每完成一个行业即增量写盘（读回已有 CSV，替换该行业分片后整体重写）
"""
import csv
import json
import os
import subprocess
import sys
import time

ROOT = "/Users/openclaw002/projects/stock-value-research"
DATA = os.path.join(ROOT, "data")
CACHE = os.path.join(DATA, ".cache", "kline")
OUT_CSV = os.path.join(DATA, "行业指数_周线.csv")
MC_CSV = os.path.join(DATA, "东财行业估值历史_年度.csv")
BOARDMAP = "/tmp/boardmap.json"
LOG = os.path.join(DATA, ".cache", "fetch.log")

MIN_BARS = 150
ALIAS = {
    "人力资源服务": "社会服务",
    "商业百货": "一般零售",
    "汽车整车": "乘用车",
}
# 别名解析后仍缺代码时，用东财真实板块代码兜底（人工核验过板块名一致）
FALLBACK_CODE = {"人力资源服务": "BK1568"}

KLINE_URL = ("https://push2his.eastmoney.com/api/qt/stock/kline/get"
             "?secid=90.{code}&klt=102&fqt=1&beg=20150101&end=20261202"
             "&fields1=f1,f2&fields2=f51,f53&lmt=2000")
UA = "Mozilla/5.0"


def log(msg):
    line = "[%s] %s" % (time.strftime("%H:%M:%S"), msg)
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def fetch_kline(code, name):
    """抓取单个板块周线，返回 {date: close}；失败返回 None。带缓存。"""
    os.makedirs(CACHE, exist_ok=True)
    cache_file = os.path.join(CACHE, code + ".json")
    if os.path.exists(cache_file):
        try:
            with open(cache_file, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass

    url = KLINE_URL.format(code=code)
    tmp = os.path.join(CACHE, code + ".tmp")
    fails = 0
    for attempt in range(1, 21):
        try:
            r = subprocess.run(
                ["curl", "-s", "-A", UA, "--max-time", "25", "-o", tmp, url],
                capture_output=True, text=True, timeout=40)
            if r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 50:
                with open(tmp, encoding="utf-8") as f:
                    raw = f.read()
                if raw.lstrip().startswith("{"):
                    obj = json.loads(raw)
                    data = obj.get("data") or {}
                    klines = data.get("klines") or []
                    if klines:
                        series = {}
                        for k in klines:
                            parts = k.split(",")
                            dt, close = parts[0], parts[1]
                            v = float(close)
                            if v > 0:
                                series[dt] = v
                        if series:
                            with open(cache_file, "w", encoding="utf-8") as f:
                                json.dump(series, f, ensure_ascii=False)
                            log("  fetch OK %s (%s) bars=%d attempt=%d" % (name, code, len(series), attempt))
                            return series
            fails += 1
        except Exception as e:
            log("  fetch ERR %s (%s): %s" % (name, code, e))
            fails += 1
        # 退避：普通失败 1.5s，连续失败拉长到 5s
        time.sleep(1.5 if fails < 3 else 5)
    log("  fetch FAILED %s (%s) after 20 attempts" % (name, code))
    return None


def load_mc():
    mc = {}
    with open(MC_CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["year"] == "2026":
                try:
                    v = float(r["total_mc_yi"])
                except Exception:
                    v = 0.0
                mc[r["board_name"]] = v
    return mc


def main():
    with open(BOARDMAP, encoding="utf-8") as f:
        bm = json.load(f)
    code_map = bm["code"]
    need = bm["need"]
    mc = load_mc()

    # ---- 解析每个行业的子板块：别名 -> 东财板块名 -> 代码 + 市值权重 ----
    plans = {}
    for sw, boards in need.items():
        picked = []
        seen_code = {}
        for b in boards:
            eff = ALIAS.get(b, b)
            code = code_map.get(eff) or FALLBACK_CODE.get(b)
            if not code:
                log("SKIP %s / %s: 无板块代码 (effective=%s)" % (sw, b, eff))
                continue
            if code in seen_code:
                log("DEDUP %s: %s 与 %s 同为 %s，忽略重复" % (sw, b, seen_code[code], code))
                continue
            seen_code[code] = b
            w = mc.get(eff, 0.0)
            if w <= 0:
                log("SKIP %s / %s: 无 2026 年市值权重 (effective=%s)" % (sw, b, eff))
                continue
            picked.append({"name": b, "eff": eff, "code": code, "weight": w})
        plans[sw] = picked

    # ---- 逐行业抓取并合成 ----
    results = {}   # sw -> {date: value}
    stats = {}     # sw -> dict
    for i, (sw, picked) in enumerate(plans.items(), 1):
        log("=== [%d/%d] %s : %d 个子板块 %s" %
            (i, len(plans), sw, len(picked), [p["name"] for p in picked]))
        if not picked:
            stats[sw] = {"status": "FAILED", "reason": "无可用子板块"}
            continue

        series_map = {}
        for p in picked:
            s = fetch_kline(p["code"], p["name"])
            if s is None:
                log("  板块无数据，跳过: %s (%s)" % (p["name"], p["code"]))
                continue
            if len(s) < MIN_BARS:
                log("  板块周线不足 %d 条(%d)，跳过: %s" % (MIN_BARS, len(s), p["name"]))
                continue
            p["bars"] = len(s)
            series_map[p["code"]] = (p, s)

        if not series_map:
            stats[sw] = {"status": "FAILED", "reason": "所有子板块周线获取失败或不足%d条" % MIN_BARS}
            log("  >>> %s 全部子板块失败" % sw)
            continue

        # 日期交集
        common = None
        for code, (_, s) in series_map.items():
            dset = set(s.keys())
            common = dset if common is None else (common & dset)
        common = sorted(common)
        if not common:
            stats[sw] = {"status": "FAILED", "reason": "子板块日期无交集"}
            continue

        wsum = sum(p["weight"] for p, _ in series_map.values())
        comp = {}
        for dt in common:
            acc = 0.0
            for p, s in series_map.values():
                base = s[sorted(s.keys())[0]]
                acc += p["weight"] * (s[dt] / base)
            comp[dt] = acc / wsum

        results[sw] = comp
        stats[sw] = {
            "status": "OK",
            "bars": len(common),
            "start": common[0],
            "end": common[-1],
            "first": round(comp[common[0]], 6),
            "last": round(comp[common[-1]], 6),
            "sub_boards": [(p["name"], p["code"], p["weight"], len(s))
                           for p, s in series_map.values()],
        }
        log("  >>> %s OK bars=%d %s~%s first=%.4f last=%.4f" %
            (sw, len(common), common[0], common[-1], comp[common[0]], comp[common[-1]]))

        # ---- 增量写盘：读回已有 CSV，替换本行业分片后重写 ----
        write_csv(results)
        time.sleep(0.3)

    # 最终完整写盘
    write_csv(results)

    # ---- 汇总报告 ----
    with open(os.path.join(DATA, ".cache", "industry_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    ok = sum(1 for v in stats.values() if v["status"] == "OK")
    log("DONE: %d/%d 行业成功" % (ok, len(stats)))
    return 0 if ok == len(stats) else 1


def write_csv(results):
    existing = []
    if os.path.exists(OUT_CSV):
        with open(OUT_CSV, encoding="utf-8") as f:
            existing = [r for r in csv.DictReader(f)]
    kept = [r for r in existing if r["industry"] not in results]
    rows = kept + [{"industry": sw, "date": dt, "index_value": "%.6f" % v}
                   for sw, comp in results.items() for dt, v in comp.items()]
    tmp = OUT_CSV + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["industry", "date", "index_value"])
        w.writeheader()
        for r in rows:
            w.writerow(r)
    os.replace(tmp, OUT_CSV)


if __name__ == "__main__":
    sys.exit(main())
