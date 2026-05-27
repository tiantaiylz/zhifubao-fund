"""Backtest engine - DCA simulation and stress testing"""
import numpy as np
import pandas as pd
from data_engine import get_nav_for_analysis

def dca_backtest(code, monthly_amount=1000, years=3):
    """Simulate dollar-cost averaging for a fund"""
    nav_df = get_nav_for_analysis(code, days=years*365)
    if nav_df is None or len(nav_df) < 12:
        return None
    
    navs = nav_df["nav"].dropna()
    dates = nav_df.index
    
    # Monthly investment on the first available trading day of each month
    monthly_dates = []
    monthly_navs = []
    current_month = None
    for i, (d, n) in enumerate(zip(dates, navs)):
        m = d.month
        y = d.year
        key = (y, m)
        if key != current_month:
            monthly_dates.append(d)
            monthly_navs.append(n)
            current_month = key
    
    if len(monthly_navs) < 3:
        return None
    
    # Calculate DCA
    total_invested = 0
    total_shares = 0
    share_series = []
    cost_series = []
    
    for nav in monthly_navs:
        shares = monthly_amount / nav
        total_shares += shares
        total_invested += monthly_amount
        share_series.append(total_shares)
        cost_series.append(total_invested)
    
    latest_nav = float(navs.iloc[-1])
    current_value = total_shares * latest_nav
    total_return = current_value - total_invested
    total_return_pct = (current_value / total_invested - 1) * 100
    
    # Average cost per share
    avg_cost = total_invested / total_shares if total_shares > 0 else 0
    
    # Monthly returns for each investment
    monthly_returns = []
    for i, (nav, invested) in enumerate(zip(monthly_navs, cost_series)):
        if i < len(monthly_navs) - 1:
            ret = (latest_nav / nav - 1) * 100
            monthly_returns.append(round(ret, 1))
    
    return {
        "code": code,
        "monthly_amount": monthly_amount,
        "years": years,
        "total_invested": round(total_invested, 0),
        "current_value": round(current_value, 0),
        "total_return": round(total_return, 0),
        "total_return_pct": round(total_return_pct, 1),
        "avg_cost_per_share": round(avg_cost, 4),
        "latest_nav": round(latest_nav, 4),
        "months_invested": len(monthly_navs),
        "best_month_return": round(max(monthly_returns), 1) if monthly_returns else 0,
        "worst_month_return": round(min(monthly_returns), 1) if monthly_returns else 0,
    }

def stress_test(code, scenario_drop=-30):
    """Simulate a market crash scenario"""
    nav_df = get_nav_for_analysis(code, days=365*3)
    if nav_df is None or len(nav_df) < 20:
        return None
    
    navs = nav_df["nav"].dropna()
    current_nav = float(navs.iloc[-1])
    
    # Historical max drawdown
    cummax = navs.cummax()
    drawdowns = (navs - cummax) / cummax
    historical_max_dd = float(drawdowns.min() * 100)
    
    # Simulated scenario
    crash_nav = current_nav * (1 + scenario_drop / 100)
    
    # Recovery time estimate (based on historical drawdown recovery)
    recovery_days = 0
    for i in range(len(drawdowns)):
        if drawdowns.iloc[i] <= scenario_drop / 100:
            # Found a similar drawdown, check recovery
            for j in range(i, len(drawdowns)):
                if drawdowns.iloc[j] >= 0:
                    recovery_days = j - i
                    break
            break
    
    # Current risk metrics
    recent_navs = navs.tail(60)
    recent_max = float(recent_navs.max())
    recent_dd = (current_nav - recent_max) / recent_max * 100
    
    return {
        "code": code,
        "current_nav": round(current_nav, 4),
        "historical_max_dd": round(historical_max_dd, 1),
        "recent_drawdown": round(recent_dd, 1),
        "scenario_drop": scenario_drop,
        "scenario_nav": round(crash_nav, 4),
        "scenario_loss_pct": round(scenario_drop, 1),
        "estimated_recovery_days": recovery_days,
        "risk_level": "High" if historical_max_dd < -25 else ("Medium" if historical_max_dd < -15 else "Low"),
    }

def portfolio_stress_test(codes):
    """Stress test for entire portfolio"""
    results = {}
    for code in codes:
        st = stress_test(code)
        if st:
            from data_engine import load_portfolio
            funds = load_portfolio()
            st["name"] = funds.get(code, {}).get("name", code)
            results[code] = st
    
    if not results:
        return {"funds": [], "avg_max_dd": 0, "avg_recovery_days": 0}
    
    avg_dd = np.mean([r["historical_max_dd"] for r in results.values()])
    avg_recovery = np.mean([r["estimated_recovery_days"] for r in results.values() if r["estimated_recovery_days"] > 0])
    
    return {
        "funds": results,
        "avg_max_dd": round(float(avg_dd), 1),
        "avg_recovery_days": round(float(avg_recovery), 0) if avg_recovery else 0,
        "advice": "Portfolio has significant downside risk - ensure you can tolerate these drawdowns." if avg_dd < -20 else (
            "Moderate risk - drawdowns are within normal range for equity funds." if avg_dd < -10 else
            "Low historical drawdown risk - portfolio is relatively defensive."
        )
    }
