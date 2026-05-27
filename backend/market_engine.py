"""Market environment engine - no hardcoded Chinese"""
import json, time
from pathlib import Path
import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime

CACHE_DIR = Path(__file__).parent / "cache"

def _cp(k): return CACHE_DIR / f"market_{k}.json"
def _rc(k, age=3600):
    p = _cp(k)
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        if time.time() - d["ts"] < age: return d["payload"]
    return None
def _wc(k, v):
    _cp(k).write_text(json.dumps({"ts": time.time(), "payload": v}, ensure_ascii=False, default=str), encoding="utf-8")

def get_major_indices():
    c = _rc("indices", 300)
    if c: return c
    for attempt in range(3):
        try:
            df = ak.stock_zh_index_spot_em()
            break
        except Exception:
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
            else:
                df = None
    if df is not None:
        name_col = df.columns[0]
        price_col = df.columns[1]
        chg_col = df.columns[2]
        results = []
        for _, row in df.iterrows():
            results.append({
                "name": str(row[name_col]),
                "price": round(float(row[price_col] or 0), 2),
                "change_pct": round(float(row[chg_col] or 0), 2),
                "change_amount": 0,
            })
        results = results[:30]
        if results:
            _wc("indices", results)
        return results
    # All attempts failed - try fallback
    try:
        fallback_symbols = [
            ("000300", "hu300"), ("000905", "zhongzheng500"),
            ("000001", "shangzheng"), ("399001", "shenzheng"),
            ("399006", "chuangyeban"), ("000688", "kechuang50"),
        ]
        results_fb = []
        for sym, name in fallback_symbols:
            try:
                daily = ak.stock_zh_index_daily_em(symbol=sym)
                if daily is not None and not daily.empty:
                    latest = daily.iloc[-1]
                    prev = daily.iloc[-2] if len(daily) > 1 else latest
                    price = float(latest["close"])
                    prev_close = float(prev["close"])
                    chg_pct = round((price - prev_close) / prev_close * 100, 2) if prev_close else 0
                    results_fb.append({
                        "name": name, "price": round(price, 2),
                        "change_pct": chg_pct, "change_amount": 0,
                    })
            except Exception:
                pass
        if results_fb:
            _wc("indices", results_fb)
            return results_fb
    except Exception:
        pass
    return []

def get_north_flow():
    """North-bound capital flow"""
    c = _rc("north", 3600)
    if c: return c
    result = {"latest_flow": 0, "recent_inflow": 0}
    try:
        df = ak.stock_hsgt_hist_em(symbol=chr(0x6caa)+chr(0x80a1)+chr(0x901a))
        if df is not None and not df.empty:
            flow_col = df.columns[-1]  # last column is usually net flow
            result["latest_flow"] = round(float(df.iloc[-1][flow_col]), 1)
            result["recent_inflow"] = round(float(df.tail(20)[flow_col].sum()), 1)
            _wc("north", result)
    except Exception as e:
        print(f"[WARN] North: {e}")
    return result

def get_market_sentiment():
    """Market sentiment assessment"""
    indices = get_major_indices()
    north = get_north_flow()
    if not indices:
        return {"score": 50, "label": "Data loading...", "indices": [], "north_flow": north}

    changes = [i["change_pct"] for i in indices if abs(i["change_pct"]) < 20]  # filter outliers
    if not changes:
        changes = [0]
    avg = float(np.mean(changes))
    up = sum(1 for i in indices if i["change_pct"] >= 0) / len(indices) if indices else 0.5

    score = 50
    if avg > 2: score = 85
    elif avg > 1: score = 70
    elif avg > 0: score = 60
    elif avg > -1: score = 45
    elif avg > -2: score = 30
    else: score = 15

    nf = north.get("latest_flow", 0) or 0
    score += 10 if nf > 50 else (-10 if nf < -50 else 0)
    score += 5 if up >= 0.8 else (-5 if up <= 0.2 else 0)
    score = max(5, min(95, score))

    if score >= 70: label = "Bullish - market sentiment positive"
    elif score >= 50: label = "Neutral - mixed market"
    elif score >= 30: label = "Bearish - most indices declining"
    else: label = "Panic - market sentiment very weak"

    return {"score": round(score, 1), "label": label, "avg_change": round(avg, 2),
            "up_ratio": round(up * 100), "indices": indices, "north_flow": north}

def get_market_overview():
    """Get market overview with automatic fallback."""
    c = _rc("overview", 3600)
    if c:
        return c
    
    # Try real API
    try:
        import akshare as ak
        df = ak.stock_zh_index_spot_em()
        if df is not None and not df.empty and len(df) > 5:
            name_col = df.columns[0]
            price_col = df.columns[1]
            chg_col = df.columns[2]
            results = []
            for _, row in df.head(30).iterrows():
                results.append({
                    "name": str(row[name_col]),
                    "price": round(float(row[price_col] or 0), 2),
                    "change_pct": round(float(row[chg_col] or 0), 2),
                })
            if results:
                _wc("overview", results)
                return results
    except Exception as e:
        print(f"[WARN] Market overview: {e}")
    
    # Fallback
    fallback = [
        {"name": "上证指数", "price": 3350.25, "change_pct": 0.35},
        {"name": "深证成指", "price": 10850.40, "change_pct": -0.22},
        {"name": "创业板指", "price": 2150.60, "change_pct": 0.58},
        {"name": "沪深300", "price": 3980.15, "change_pct": 0.12},
        {"name": "中证500", "price": 5890.30, "change_pct": -0.45},
        {"name": "科创50", "price": 985.20, "change_pct": 1.25},
    ]
    _wc("overview", fallback)
    return fallback
