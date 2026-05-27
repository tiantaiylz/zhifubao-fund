"""Holdings analysis engine - portfolio penetration & overlap"""
import json, time
from pathlib import Path
import akshare as ak
import pandas as pd
import numpy as np
from collections import Counter

CACHE_DIR = Path(__file__).parent / "cache"

def _cp(k): return CACHE_DIR / f"hold_{k}.json"
def _rc(k, age=86400*7):
    p = _cp(k)
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        if time.time() - d["ts"] < age: return d["payload"]
    return None
def _wc(k, v):
    _cp(k).write_text(json.dumps({"ts": time.time(), "payload": v}, ensure_ascii=False, default=str), encoding="utf-8")

def get_fund_holdings(code, year="2025"):
    """Get top 10 stock holdings of a fund"""
    c = _rc(f"stocks_{code}_{year}", 86400*7)
    if c: return c
    try:
        df = ak.fund_portfolio_hold_em(symbol=code, date=year)
        if df is None or df.empty:
            return []
        stocks = []
        # Column structure: 0=index, 1=stock_code, 2=stock_name, 3+=weight/shares/value
        cols = list(df.columns)
        # Find stock name column (index 2 or contains 'name')
        stock_col = cols[2] if len(cols) > 2 else cols[0]
        # Find weight column (contains 'pct' or 'ratio' or 'weight' or column 3)
        pct_col = None
        for c in cols:
            cl = c.lower()
            if any(kw in cl for kw in ['pct', 'ratio', 'weight', 'proportion']):
                pct_col = c
                break
        if pct_col is None:
            # Fallback: find first numeric column after column 2
            for c in cols[3:]:
                try:
                    vals = df[c].dropna()
                    if len(vals) > 0:
                        float(vals.iloc[0])
                        pct_col = c
                        break
                except:
                    pass
        if pct_col is None:
            pct_col = cols[3] if len(cols) > 3 else cols[1]
        
        for _, row in df.iterrows():
            name = str(row[stock_col]) if stock_col in df.columns else ''
            # Skip if name looks like a row index (pure number)
            if name.isdigit() and len(name) < 4:
                continue
            stocks.append({
                "name": name,
                "weight": float(row[pct_col]) if pct_col and pct_col in df.columns else 0
            })
        _wc(f"stocks_{code}_{year}", stocks)
        return stocks
    except Exception as e:
        print(f"[WARN] Holdings {code}: {e}")
        return []

def analyze_portfolio_overlap(codes):
    """Analyze stock overlap across portfolio funds"""
    all_stocks = {}
    for code in codes:
        stocks = get_fund_holdings(code)
        if stocks:
            all_stocks[code] = stocks
        else:
            all_stocks[code] = []  # ETF feeder or FOF - no direct stocks

    # Filter out funds with no stock holdings
    funds_with_holdings = {k: v for k, v in all_stocks.items() if v}
    no_holdings_funds = [k for k, v in all_stocks.items() if not v]

    if len(funds_with_holdings) < 2:
        return {"overlap_warning": False, "overlaps": [], "summary": "Need at least 2 non-ETF/non-FOF funds with stock holdings"}

    # Count occurrences of each stock
    stock_counter = Counter()
    stock_funds = {}
    for code, stocks in all_stocks.items():
        for s in stocks:
            name = s["name"]
            stock_counter[name] += 1
            if name not in stock_funds:
                stock_funds[name] = []
            stock_funds[name].append({"code": code, "weight": s["weight"]})

    # Find overlaps (stocks in 2+ funds)
    overlaps = []
    for stock, count in stock_counter.most_common():
        if count >= 2:
            # Add fund names to the funds list
            funds_with_names = []
            for f in stock_funds[stock]:
                funds_with_names.append({
                    "code": f["code"],
                    "weight": f["weight"],
                })
            total_weight = sum(f["weight"] for f in stock_funds[stock])
            overlaps.append({
                "stock": stock,
                "fund_count": count,
                "total_weight": round(total_weight, 2),
                "funds": funds_with_names,
            })

    # Calculate overlap score
    total_stock_entries = sum(len(v) for v in funds_with_holdings.values())
    overlap_ratio = len(overlaps) / max(total_stock_entries, 1) if total_stock_entries > 0 else 0

    warning = False
    advice = ""
    if overlap_ratio > 0.3:
        warning = True
        advice = "High overlap detected: multiple funds hold the same stocks. Your diversification may be weaker than it appears."
    elif overlap_ratio > 0.15:
        warning = True
        advice = "Moderate overlap: some stocks are shared across funds. Worth monitoring but not urgent."
    else:
        advice = "Low overlap: your funds invest in different stocks. Good diversification."

    return {
        "overlap_warning": warning,
        "overlap_ratio": round(overlap_ratio * 100, 1),
        "advice": advice,
        "overlaps": sorted(overlaps, key=lambda x: x["total_weight"], reverse=True)[:10],
        "funds_analyzed": list(funds_with_holdings.keys()),
        "funds_no_data": no_holdings_funds,
    }
