"""分析引擎 - 技术指标计算与信号评分"""
import numpy as np
import pandas as pd
from datetime import datetime

def calc_ma(data, window):
    """移动均线"""
    return data.rolling(window=window).mean()

def calc_ema(data, window):
    """指数移动均线"""
    return data.ewm(span=window, adjust=False).mean()

def calc_macd(data, fast=12, slow=26, signal=9):
    """MACD"""
    ema_fast = calc_ema(data, fast)
    ema_slow = calc_ema(data, slow)
    dif = ema_fast - ema_slow
    dea = calc_ema(dif, signal)
    macd_bar = 2 * (dif - dea)
    return dif, dea, macd_bar

def calc_rsi(data, window=14):
    """RSI"""
    delta = data.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/window, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/window, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

def calc_bollinger(data, window=20, n_std=2):
    """布林带"""
    ma = calc_ma(data, window)
    std = data.rolling(window=window).std()
    upper = ma + n_std * std
    lower = ma - n_std * std
    return upper, ma, lower

def calc_max_drawdown(data):
    """最大回撤"""
    cummax = data.cummax()
    drawdown = (data - cummax) / cummax
    return float(drawdown.min()) if not drawdown.empty else 0

def analyze_fund(nav_df):
    """
    对单只基金做全面技术分析，返回评分和指标数据。
    nav_df: DataFrame with index=date, column='nav'
    """
    if nav_df is None or len(nav_df) < 30:
        return None

    nav = nav_df["nav"].astype(float)
    latest_nav = float(nav.iloc[-1])
    latest_date = str(nav.index[-1])[:10]

    # 基础数据
    ma5 = float(calc_ma(nav, 5).iloc[-1]) if len(nav) >= 5 else None
    ma10 = float(calc_ma(nav, 10).iloc[-1]) if len(nav) >= 10 else None
    ma20 = float(calc_ma(nav, 20).iloc[-1]) if len(nav) >= 20 else None
    ma60 = float(calc_ma(nav, 60).iloc[-1]) if len(nav) >= 60 else None

    # MACD
    if len(nav) >= 35:
        dif, dea, bar = calc_macd(nav)
        macd_dif = float(dif.iloc[-1])
        macd_dea = float(dea.iloc[-1])
        macd_bar = float(bar.iloc[-1])
        macd_signal = "金叉" if macd_dif > macd_dea else ("死叉" if macd_dif < macd_dea else "平")
    else:
        macd_dif = macd_dea = macd_bar = macd_signal = None

    # RSI
    rsi_val = float(calc_rsi(nav).iloc[-1]) if len(nav) >= 15 else None

    # 布林带
    if len(nav) >= 22:
        bb_upper, bb_mid, bb_lower = calc_bollinger(nav)
        bb_upper = float(bb_upper.iloc[-1])
        bb_mid = float(bb_mid.iloc[-1])
        bb_lower = float(bb_lower.iloc[-1])
        bb_position = round((latest_nav - bb_lower) / (bb_upper - bb_lower) * 100, 1) if bb_upper != bb_lower else 50
    else:
        bb_upper = bb_mid = bb_lower = bb_position = None

    # 近期涨跌幅
    ret_5d = float((nav.iloc[-1] / nav.iloc[-6] - 1) * 100) if len(nav) >= 6 else None
    ret_20d = float((nav.iloc[-1] / nav.iloc[-21] - 1) * 100) if len(nav) >= 21 else None
    ret_60d = float((nav.iloc[-1] / nav.iloc[-61] - 1) * 100) if len(nav) >= 61 else None

    # 最大回撤
    max_dd = float(calc_max_drawdown(nav) * 100)

    # ---- 综合评分 (0-100) ----
    score = 50  # 基准分
    detail = []

    # 趋势得分 (30分)
    trend = 15
    if ma5 and ma20:
        if latest_nav > ma5 > ma20:
            trend = 30
            detail.append("多头排列")
        elif latest_nav > ma20:
            trend = 22
            detail.append("站上20日线")
        elif latest_nav > ma5:
            trend = 18
            detail.append("站上5日线")
        else:
            trend = 8
            detail.append("跌破重要均线")

    # MACD得分 (20分)
    macd_score = 10
    if macd_signal:
        if macd_signal == "金叉":
            if macd_bar > 0:
                macd_score = 20
                detail.append("MACD金叉+红柱")
            else:
                macd_score = 15
                detail.append("MACD金叉")
        elif macd_signal == "死叉":
            macd_score = 5
            detail.append("MACD死叉")

    # RSI得分 (15分)
    rsi_score = 8
    if rsi_val is not None:
        if 30 <= rsi_val <= 70:
            rsi_score = 12
            detail.append("RSI中性健康")
        elif rsi_val < 30:
            rsi_score = 15
            detail.append("RSI超卖(可能反弹)")
        elif rsi_val > 80:
            rsi_score = 4
            detail.append("RSI超买(警惕)")

    # 近期动量得分 (15分)
    momentum = 8
    if ret_20d is not None:
        if ret_20d > 5:
            momentum = 15
            detail.append("近20日强势")
        elif ret_20d > 0:
            momentum = 12
            detail.append("近20日正收益")
        elif ret_20d > -5:
            momentum = 6
            detail.append("近20日小幅回调")

    # 回撤惩罚 (最多-15分)
    dd_penalty = 0
    if max_dd < -20:
        dd_penalty = -15
        detail.append("历史回撤较大")
    elif max_dd < -10:
        dd_penalty = -5

    score = trend + macd_score + rsi_score + momentum + dd_penalty
    score = max(0, min(100, score))

    # 信号灯
    if score >= 70:
        signal = "🟢 强势"
    elif score >= 45:
        signal = "🟡 观望"
    else:
        signal = "🔴 弱势"

    return {
        "date": latest_date,
        "nav": round(latest_nav, 4),
        "score": round(score, 1),
        "signal": signal,
        "detail": detail,
        "indicators": {
            "ma5": round(ma5, 4) if ma5 else None,
            "ma10": round(ma10, 4) if ma10 else None,
            "ma20": round(ma20, 4) if ma20 else None,
            "ma60": round(ma60, 4) if ma60 else None,
            "macd_dif": round(macd_dif, 4) if macd_dif else None,
            "macd_dea": round(macd_dea, 4) if macd_dea else None,
            "macd_bar": round(macd_bar, 4) if macd_bar else None,
            "macd_signal": macd_signal,
            "rsi": round(rsi_val, 1) if rsi_val else None,
            "bb_upper": round(bb_upper, 4) if bb_upper else None,
            "bb_mid": round(bb_mid, 4) if bb_mid else None,
            "bb_lower": round(bb_lower, 4) if bb_lower else None,
            "bb_position": bb_position,
        },
        "returns": {
            "ret_5d": round(ret_5d, 2) if ret_5d else None,
            "ret_20d": round(ret_20d, 2) if ret_20d else None,
            "ret_60d": round(ret_60d, 2) if ret_60d else None,
            "max_drawdown": round(max_dd, 2),
        }
    }

def analyze_all(data_engine_func):
    """分析全部持仓"""
    from data_engine import load_portfolio as _load_portfolio
    results = {}
    for code, info in _load_portfolio().items():
        nav_df = data_engine_func(code, days=365)
        analysis = analyze_fund(nav_df)
        if analysis:
            analysis["name"] = info["name"]
            analysis["type"] = info["type"]
            analysis["tag"] = info["tag"]
            results[code] = analysis
    return results
