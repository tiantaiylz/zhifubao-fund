"""Ranking engine - no hardcoded Chinese strings"""
import json, time
from pathlib import Path
import akshare as ak
import pandas as pd
import numpy as np

CACHE_DIR = Path(__file__).parent / "cache"

def _cp(k): return CACHE_DIR / f"rank_{k}.json"
def _rc(k, age=86400):
    p = _cp(k)
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        if time.time() - d["ts"] < age: return d["payload"]
    return None
def _wc(k, v):
    _cp(k).write_text(json.dumps({"ts": time.time(), "payload": v}, ensure_ascii=False, default=str), encoding="utf-8")

def _get_full_ranking():
    """Get full fund ranking, cached 1 day"""
    c = _rc("full", 86400)
    if c: return c
    try:
        # symbol = "??" (all funds)
        df = ak.fund_open_fund_rank_em(symbol="\u5168\u90e8")
        # Keep all columns except row number
        cols = [c for c in df.columns if c != df.columns[0]]
        result = df[cols].to_dict(orient="records")
        _wc("full", result)
        return result
    except Exception as e:
        print(f"[WARN] Full ranking: {e}")
        return []

def get_fund_ranking(code):
    """Get ranking for a single fund"""
    cached = _rc(f"single_{code}", 86400)
    if cached: return cached
    try:
        full = _get_full_ranking()
        if not full: return None
        # Find our fund - fund code is always the second column
        fund_data = None
        code_col = list(full[0].keys())[0]  # first non-index column = fund code
        for row in full:
            if str(row.get(code_col, "")) == code:
                fund_data = row
                break
        if not fund_data: return None
        # Identify period columns (anything that looks like a return period)
        period_cols = []
        for col in fund_data:
            if col == code_col: continue
            val = fund_data[col]
            if isinstance(val, (int, float)):
                period_cols.append(col)
        result = {}
        for col in period_cols[:8]:  # limit to 8 periods
            val = fund_data[col]
            if val is None or (isinstance(val, float) and np.isnan(val)):
                continue
            all_vals = []
            for row in full:
                v = row.get(col)
                if v is not None and not (isinstance(v, float) and np.isnan(v)):
                    all_vals.append(v)
            if all_vals:
                all_vals.sort(reverse=True)
                rank = sum(1 for v in all_vals if v > val) + 1
                total = len(all_vals)
                pct = round(rank / total * 100, 1)
                rating = "Excellent" if pct <= 20 else ("Good" if pct <= 40 else ("Average" if pct <= 60 else ("BelowAvg" if pct <= 80 else "Poor")))
                result[str(col)] = {"value": round(val, 2), "rank": rank, "total": total, "percentile": pct, "rating": rating}
        _wc(f"single_{code}", result)
        return result
    except Exception as e:
        print(f"[WARN] Ranking {code}: {e}")
        return None

def get_all_rankings(codes):
    results = {}
    for code in codes:
        rank = get_fund_ranking(code)
        if rank: results[code] = rank
    return results

def get_correlation(navs_dict):
    df = pd.DataFrame()
    for code, nav_df in navs_dict.items():
        if nav_df is not None and not nav_df.empty:
            df[code] = nav_df["nav"]
    if len(df.columns) < 2:
        return {"pairs": [], "avg_correlation": 0}
    returns = df.pct_change().dropna()
    if len(returns) < 20:
        return {"pairs": [], "avg_correlation": 0}
    corr = returns.corr()
    pairs = []
    codes_list = list(corr.columns)
    for i in range(len(codes_list)):
        for j in range(i+1, len(codes_list)):
            val = round(corr.iloc[i, j], 3)
            if val > 0.8:
                level = "VeryHigh" if val > 0.9 else "High"
                pairs.append({"code1": codes_list[i], "code2": codes_list[j], "correlation": val, "level": level})
    avg = round(float(np.mean([abs(corr.iloc[i, j]) for i in range(len(codes_list)) for j in range(i+1, len(codes_list))])), 3)
    return {"pairs": sorted(pairs, key=lambda x: x["correlation"], reverse=True), "avg_correlation": avg}
