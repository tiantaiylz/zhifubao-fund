"""Fund manager profile & change monitoring engine"""
import json, time
from pathlib import Path
from datetime import datetime
import akshare as ak
import pandas as pd

CACHE_DIR = Path(__file__).parent / "cache"

def _cp(k): return CACHE_DIR / f"mgr_{k}.json"
def _rc(k, age=86400*7):
    p = _cp(k)
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        if time.time() - d["ts"] < age: return d["payload"]
    return None
def _wc(k, v):
    _cp(k).write_text(json.dumps({"ts": time.time(), "payload": v}, ensure_ascii=False, default=str), encoding="utf-8")

def get_fund_manager(code):
    """Get fund manager information - uses position-based extraction"""
    c = _rc(f"profile_{code}", 86400*7)
    if c: return c
    try:
        df = ak.fund_individual_basic_info_xq(symbol=code)
        if df is None or df.empty:
            return None
        # Build dict with row index -> value (position-based, avoids Chinese key issues)
        rows = {}
        for i, (_, row) in enumerate(df.iterrows()):
            rows[i] = str(row.iloc[1]) if len(row) > 1 else ""
        
        # Known positions (based on akshare output):
        # 0=code, 1=short name, 2=full name, 3=establish date, 4=latest size
        # 5=company, 6=manager, 7=custodian, 8=type, 9=rating agency, 10=rating
        # 11=strategy, 12=objective, 13=benchmark
        result = {
            "fund_code": rows.get(0, ""),
            "fund_name": rows.get(1, ""),
            "fund_full_name": rows.get(2, ""),
            "establish_date": rows.get(3, ""),
            "latest_size": rows.get(4, ""),
            "company": rows.get(5, ""),
            "manager_name": rows.get(6, ""),
            "custodian": rows.get(7, ""),
            "fund_type": rows.get(8, ""),
            "rating": rows.get(10, ""),
            "strategy": rows.get(11, "")[:300] if rows.get(11) else "",
            "benchmark": rows.get(13, ""),
        }
        _wc(f"profile_{code}", result)
        return result
    except Exception as e:
        print(f"[WARN] Manager {code}: {e}")
        return None

def check_manager_changes(codes):
    """Check for recent manager changes across portfolio"""
    changes = []
    for code in codes:
        try:
            df = ak.fund_announcement_personnel_em(symbol=code)
            if df is not None and not df.empty:
                title_col = df.columns[1] if len(df.columns) > 1 else df.columns[0]
                date_col = df.columns[2] if len(df.columns) > 2 else df.columns[1]
                for _, row in df.head(3).iterrows():
                    title = str(row[title_col])
                    date = str(row[date_col])[:10]
                    if "change" in title.lower() or "manager" in title.lower() or "personnel" in title.lower() or "appoint" in title.lower() or "resign" in title.lower():
                        changes.append({
                            "code": code,
                            "date": date,
                            "title": title[:200],
                        })
        except:
            pass
    return {
        "has_changes": len(changes) > 0,
        "changes": changes,
        "advice": "Manager changes detected - review affected funds carefully." if changes else "No recent manager changes detected."
    }

def get_portfolio_manager_profiles(codes):
    """Get manager profiles for all portfolio funds"""
    profiles = {}
    for code in codes:
        mgr = get_fund_manager(code)
        if mgr:
            profiles[code] = mgr
    
    all_managers = set()
    for code, m in profiles.items():
        if m.get("manager_name"):
            all_managers.add(m["manager_name"])
    
    return {
        "profiles": profiles,
        "total_unique_managers": len(all_managers),
        "advice": "Fund managers identified." if all_managers else "Manager data unavailable."
    }
