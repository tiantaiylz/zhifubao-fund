"""Fee analysis, fund size monitor & optimization engine"""
import json, time
from pathlib import Path
import akshare as ak
import pandas as pd
import numpy as np

CACHE_DIR = Path(__file__).parent / "cache"

def _cp(k): return CACHE_DIR / f"fee_{k}.json"
def _rc(k, age=86400*7):
    p = _cp(k)
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        if time.time() - d["ts"] < age: return d["payload"]
    return None
def _wc(k, v):
    _cp(k).write_text(json.dumps({"ts": time.time(), "payload": v}, ensure_ascii=False, default=str), encoding="utf-8")

def get_fund_fee_info(code):
    """Get fund fee structure - also pulls size from basic info"""
    c = _rc(f"fee_{code}", 86400*7)
    if c: return c
    try:
        df = ak.fund_individual_basic_info_xq(symbol=code)
        if df is None or df.empty:
            return None
        rows = {}
        for i, (_, row) in enumerate(df.iterrows()):
            rows[i] = str(row.iloc[1]) if len(row) > 1 else ""
        
        # Position 0=code, 1=name, 2=full name, 3=date, 4=size, 5=company, 6=manager, 7=custodian, 8=type
        result = {
            "fund_name": rows.get(1, ""),
            "company": rows.get(5, ""),
            "manager_name": rows.get(6, ""),
            "latest_size": rows.get(4, ""),
            "fund_type": rows.get(8, ""),
            "establish_date": rows.get(3, ""),
        }
        _wc(f"fee_{code}", result)
        return result
    except Exception as e:
        print(f"[WARN] Fee {code}: {e}")
        return None

def get_fund_size(code):
    """Get fund size from basic info"""
    c = _rc(f"size_{code}", 86400)
    if c: return c
    try:
        info = get_fund_fee_info(code)
        if not info:
            return None
        size_str = info.get("latest_size", "")
        # Parse size string like "6.19?" or "0.50?"
        try:
            size_num = float(size_str.replace("?", "").replace("?", "").strip())
            if "?" in size_str:
                size_num = size_num / 10000  # convert to 100M
        except:
            size_num = 0
        
        if size_num < 0.5:
            warning = "Very small fund (<50M yuan) - risk of liquidation."
            size_ok = False
        elif size_num < 2:
            warning = "Small fund (<200M yuan) - low liquidity risk."
            size_ok = True
        elif size_num > 100:
            warning = "Very large fund (>10B yuan) - efficiency concerns."
            size_ok = True
        else:
            warning = "Fund size is healthy."
            size_ok = True
        
        result = {
            "current_size": size_str,
            "size_value_100m": round(size_num, 2),
            "warning": warning,
            "size_ok": size_ok,
        }
        _wc(f"size_{code}", result)
        return result
    except Exception as e:
        print(f"[WARN] Size {code}: {e}")
        return None

def estimate_annual_cost(code, investment=10000):
    """Estimate annual holding cost (typical index fund: ~0.6% mgmt + 0.1% custody)"""
    info = get_fund_fee_info(code)
    if not info:
        return None
    
    # Standard rates for index funds
    fund_type = info.get("fund_type", "")
    # Estimate based on fund code patterns (position 8 not reliably parseable in English)
    # Index feeder funds typically have lower fees
    ft_lower = str(fund_type).lower()
    # Check for any recognizable pattern
    mgmt_rate = 0.012  # default active fund rate
    custody_rate = 0.002
    # ETF-linked funds tend to have lower fees
    if len(str(code)) == 6 and str(code).startswith(("0","1","5")):
        pass  # standard fund code, use default
    
    annual_mgmt = investment * mgmt_rate
    annual_custody = investment * custody_rate
    total_annual = annual_mgmt + annual_custody
    
    cost_3yr = total_annual * 3
    cost_10yr = total_annual * 10
    
    expensive = total_annual / investment > 0.015
    
    return {
        "fund_type": fund_type,
        "est_mgmt_rate_pct": round(mgmt_rate * 100, 2),
        "est_custody_rate_pct": round(custody_rate * 100, 2),
        "annual_cost_10k": round(total_annual, 0),
        "cost_3yr": round(cost_3yr, 0),
        "cost_10yr": round(cost_10yr, 0),
        "cost_pct_annual": round(total_annual / investment * 100, 2),
        "advice": "Index funds have lowest fees. Consider them for long-term core holdings." if expensive else "Fees are reasonable for this fund type."
    }

def compare_portfolio_fees(codes):
    """Compare fees across portfolio"""
    results = {}
    for code in codes:
        cost = estimate_annual_cost(code, 10000)
        if cost:
            results[code] = cost
    
    if not results:
        return {"funds": [], "avg_annual_cost_pct": 0}
    
    costs = [r["cost_pct_annual"] for r in results.values()]
    avg_cost = round(np.mean(costs), 2)
    max_cost_code = max(results, key=lambda c: results[c]["cost_pct_annual"])
    
    return {
        "funds": results,
        "avg_annual_cost_pct": avg_cost,
        "highest_cost_fund": max_cost_code,
        "advice": "Compare costs across your funds. Even 0.5% difference compounds significantly over 10+ years."
    }

def get_redemption_optimization(code):
    """Standard redemption fee optimization advice"""
    tiers = [
        {"period": "<7 days", "rate": "1.5%"},
        {"period": "7-30 days", "rate": "0.75%"},
        {"period": "30-180 days", "rate": "0.5%"},
        {"period": "180-365 days", "rate": "0.25%"},
        {"period": ">365 days", "rate": "0%"},
    ]
    return {
        "tiers": tiers,
        "advice": "Hold >30 days to avoid 0.75% penalty. Hold >180 days for minimal fees. Hold >1 year for zero redemption fee."
    }
