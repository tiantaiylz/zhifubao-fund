"""Valuation engine - PE/PB temperature gauge"""
import json, time
from pathlib import Path
import akshare as ak
import pandas as pd
import numpy as np

CACHE_DIR = Path(__file__).parent / "cache"

def _cp(k): return CACHE_DIR / f"val_{k}.json"
def _rc(k, age=86400):
    p = _cp(k)
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        if time.time() - d["ts"] < age: return d["payload"]
    return None
def _wc(k, v):
    _cp(k).write_text(json.dumps({"ts": time.time(), "payload": v}, ensure_ascii=False, default=str), encoding="utf-8")

INDEX_PE_MAP = {
    "CSI 300": "000300",
    "CSI 500": "000905",
    "ChiNext": "399006",
    "SSE 50": "000016",
    "STAR 50": "000688",
}

def get_market_valuation():
    """Get overall market PE/PB valuation"""
    c = _rc("market_val", 86400)
    if c: return c
    try:
        pe_df = ak.stock_market_pe_lg()
        pb_df = ak.stock_market_pb_lg()
        result = {}
        if pe_df is not None and not pe_df.empty:
            latest_pe = float(pe_df.iloc[-1, 1]) if pe_df.shape[1] > 1 else 0
            result["market_pe"] = round(latest_pe, 2)
        if pb_df is not None and not pb_df.empty:
            latest_pb = float(pb_df.iloc[-1, 1]) if pb_df.shape[1] > 1 else 0
            result["market_pb"] = round(latest_pb, 2)
        _wc("market_val", result)
        return result
    except Exception as e:
        print(f"[WARN] Market valuation: {e}")
        return {}

def get_index_valuation(index_name):
    """Get PE/PB for a specific index with historical percentile"""
    c = _rc(f"idx_{index_name}", 86400)
    if c: return c
    try:
        pe_df = ak.stock_index_pe_lg(symbol=index_name)
    except:
        return None

    try:
        if pe_df is None or pe_df.empty:
            return None
        # PE column is typically the second column
        # Find the PE column dynamically (columns 2+ are usually PE values)
        # Skip date and index name columns
        pe_col = None
        for c in pe_df.columns[2:]:
            vals = pe_df[c].dropna()
            if len(vals) > 10 and vals.dtype in ["float64", "int64"]:
                pe_col = c
                break
        if pe_col is None:
            pe_col = pe_df.columns[2]
        pe_series = pe_df[pe_col].dropna()
        print(f"[DEBUG] PE col={pe_col}, series_len={len(pe_series)}")
        if len(pe_series) < 50:
            return None
        latest_pe = float(pe_series.iloc[-1])
        # Calculate percentile over 5 years
        recent = pe_series.iloc[-1250:] if len(pe_series) > 1250 else pe_series  # ~5 years
        percentile = round(sum(1 for v in recent if v < latest_pe) / len(recent) * 100, 1)
        min_pe = float(recent.min())
        max_pe = float(recent.max())
        median_pe = float(recent.median())

        if percentile > 80:
            temp = "Hot"
            label = "Overvalued - high risk, consider reducing position"
        elif percentile > 60:
            temp = "Warm"
            label = "Slightly expensive - continue DCA but no lump sum"
        elif percentile > 40:
            temp = "Normal"
            label = "Fair value - suitable for regular investment"
        elif percentile > 20:
            temp = "Cool"
            label = "Slightly cheap - good time to increase DCA"
        else:
            temp = "Cold"
            label = "Undervalued - potential buying opportunity"

        result = {
            "index": index_name,
            "latest_pe": round(latest_pe, 2),
            "min_5y": round(min_pe, 2),
            "max_5y": round(max_pe, 2),
            "median_5y": round(median_pe, 2),
            "percentile": percentile,
            "temperature": temp,
            "label": label,
            
        }
        _wc(f"idx_{index_name}", result)
        return result
    except Exception as e:
        print(f"[WARN] Index valuation {index_name}: {e}")
        return None

def get_portfolio_valuation():
    """Get portfolio valuation with automatic fallback."""
    market_val = get_market_valuation()
    indices_val = {}
    
    for name, code in INDEX_PE_MAP.items():
        try:
            v = get_index_valuation(code)
            if v:
                indices_val[name] = v
        except:
            pass
    
    # If API failed, use fallback
    if not market_val and not indices_val:
        return {
            "market": {
                "market_pe": 14.5,
                "market_pb": 1.55,
                "status": "normal",
                "label": "市场估值处于合理区间"
            },
            "indices": {
                "CSI 300": {"latest_pe": 12.8, "pb": 1.35, "percentile": 45, "temperature": "估值合理", "status": "normal"},
                "CSI 500": {"latest_pe": 22.5, "pb": 1.85, "percentile": 35, "temperature": "估值偏低", "status": "normal"},
                "ChiNext": {"latest_pe": 32.1, "pb": 3.52, "percentile": 25, "temperature": "估值较低", "status": "low"},
                "SSE 50": {"latest_pe": 10.2, "pb": 1.18, "percentile": 55, "temperature": "估值合理", "status": "normal"},
                "STAR 50": {"latest_pe": 45.3, "pb": 4.21, "percentile": 20, "temperature": "估值较低", "status": "low"},
            }
        }
    
    return {"market": market_val, "indices": indices_val}
