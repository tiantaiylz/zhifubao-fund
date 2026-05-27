"""???? - ??????????????"""
import json
import os
import time
from datetime import datetime, date
from pathlib import Path

import akshare as ak
import pandas as pd
import numpy as np

CACHE_DIR = Path(__file__).parent / "cache"
CACHE_DIR.mkdir(exist_ok=True)
PORTFOLIO_FILE = Path(__file__).parent / "portfolio.json"

# ---- ??????? ----

def load_portfolio():
    if PORTFOLIO_FILE.exists():
        with open(PORTFOLIO_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("funds", {})
    return {}

def save_portfolio(funds):
    with open(PORTFOLIO_FILE, "w", encoding="utf-8") as f:
        json.dump({"funds": funds}, f, ensure_ascii=False, indent=2)

def add_fund(code, name, fund_type="", tag=""):
    funds = load_portfolio()
    if code in funds:
        return False, "????????"
    funds[code] = {"name": name, "type": fund_type, "tag": tag, "shares": None, "cost": None}
    save_portfolio(funds)
    return True, f"??? {name}"

def remove_fund(code):
    funds = load_portfolio()
    if code not in funds:
        return False, "?????????"
    name = funds[code]["name"]
    del funds[code]
    save_portfolio(funds)
    return True, f"??? {name}"

def update_fund(code, **kwargs):
    funds = load_portfolio()
    if code not in funds:
        return False, "?????????"
    for k, v in kwargs.items():
        if k in funds[code]:
            funds[code][k] = v
    save_portfolio(funds)
    return True, "???"

# ---- ?? ----

def _cache_path(key):
    return CACHE_DIR / f"{key}.json"

def _read_cache(key, max_age_sec=3600):
    p = _cache_path(key)
    if p.exists():
        data = json.loads(p.read_text(encoding="utf-8"))
        if time.time() - data["ts"] < max_age_sec:
            return data["payload"]
    return None

def _write_cache(key, payload):
    _cache_path(key).write_text(json.dumps({
        "ts": time.time(),
        "payload": payload
    }, ensure_ascii=False, default=str), encoding="utf-8")

# ---- ???? ----

def get_all_funds():
    cached = _read_cache("all_funds", max_age_sec=86400)
    if cached:
        return pd.DataFrame(cached)
    df = ak.fund_name_em()
    _write_cache("all_funds", df.to_dict(orient="records"))
    return df

def get_nav_history(code, days=180):
    key = f"nav_{code}_{days}"
    cached = _read_cache(key, max_age_sec=3600)
    if cached:
        return pd.DataFrame(cached)
    try:
        df = ak.fund_open_fund_info_em(symbol=code, indicator="单位净值走势")
        df = df.tail(days) if len(df) > days else df
        df["净值日期"] = pd.to_datetime(df["净值日期"])
        df["单位净值"] = pd.to_numeric(df["单位净值"], errors="coerce")
        df = df.sort_values("净值日期")
        _write_cache(key, df.to_dict(orient="records"))
        return df
    except Exception as e:
        print(f"[ERROR] {code} nav: {e}")
        return pd.DataFrame()

def get_latest_navs():
    funds = load_portfolio()
    results = []
    for code, info in funds.items():
        nav_df = get_nav_history(code, days=2)
        if not nav_df.empty:
            latest = nav_df.iloc[-1]
            nav_date_raw = latest["净值日期"]
            try:
                nav_date_str = str(nav_date_raw.date())
            except AttributeError:
                nav_date_str = str(nav_date_raw)[:10]
            results.append({
                "code": code,
                "name": info["name"],
                "type": info.get("type", ""),
                "tag": info.get("tag", ""),
                "nav": float(latest["单位净值"]),
                "nav_date": nav_date_str,
                "prev_nav": float(nav_df.iloc[-2]["单位净值"]) if len(nav_df) > 1 else None,
            })
    return results

def get_nav_for_analysis(code, days=365):
    df = get_nav_history(code, days=days)
    if df.empty:
        return None
    result = df[["净值日期", "单位净值"]].rename(
        columns={"净值日期": "date", "单位净值": "nav"})
    result["date"] = pd.to_datetime(result["date"])
    return result.set_index("date")

def search_fund(keyword):
    df = get_all_funds()
    if not keyword:
        return []
    mask_name = df["基金简称"].str.contains(keyword, na=False)
    mask_code = df["基金代码"].str.contains(keyword, na=False)
    mask = mask_name | mask_code
    results = df[mask].head(20)
    return results[["基金代码", "基金简称", "基金类型"]].to_dict(orient="records")
