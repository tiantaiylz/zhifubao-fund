"""Advice engine - plain English for non-professional users"""
import numpy as np

def generate_advice(analysis):
    """Generate beginner-friendly investment advice from technical analysis.
    Includes specific take-profit/stop-loss prices for newbie investors."""
    score = analysis["score"]
    indicators = analysis.get("indicators", {})
    returns = analysis.get("returns", {})
    detail = analysis.get("detail", [])

    rsi = indicators.get("rsi")
    macd_signal = indicators.get("macd_signal", "")
    macd_dif = indicators.get("macd_dif") or 0
    macd_dea = indicators.get("macd_dea") or 0
    macd_bar = indicators.get("macd_bar") or 0
    bb_pos = indicators.get("bb_position")
    bb_upper = indicators.get("bb_upper")
    bb_lower = indicators.get("bb_lower")
    ret_5d = returns.get("ret_5d") or 0
    ret_20d = returns.get("ret_20d") or 0
    ret_60d = returns.get("ret_60d") or 0
    max_dd = returns.get("max_drawdown") or 0
    nav = analysis.get("nav")
    ma5 = indicators.get("ma5")
    ma20 = indicators.get("ma20")
    ma60 = indicators.get("ma60")

    parts = []
    alert_level = "normal"
    signal_light = "green"  # green/yellow/red

    # ---- Part 1: Trend Analysis ----
    trend_desc = []
    if nav and ma5 and ma20 and ma60 and nav > ma5 and ma5 > ma20 and ma20 > ma60:
        trend_desc.append("均线多头排列，上升趋势强劲")
    elif nav and ma20 and nav > ma20:
        trend_desc.append("价格位于20日均线上方，趋势偏多")
    elif nav and ma5 and nav > ma5:
        trend_desc.append("短线站上5日均线，短期企稳")
    elif nav and ma20 and nav < ma20:
        trend_desc.append("价格位于20日均线下方，趋势偏弱")
    else:
        trend_desc.append("价格横盘震荡，无明显方向")

    if ret_20d > 10:
        trend_desc.append(f"近20天涨幅{ret_20d:.1f}%，上涨动力强")
    elif ret_20d > 0:
        trend_desc.append(f"近20天小幅上涨{ret_20d:.1f}%")
    elif ret_20d > -5:
        trend_desc.append(f"近20天小跌{abs(ret_20d):.1f}%，属于正常波动")
    else:
        trend_desc.append(f"近20天下跌{abs(ret_20d):.1f}%，回调幅度较大")

    parts.append({"title": "趋势判断", "text": "。".join(trend_desc) + "。"})

    # ---- Part 2: Risk Assessment ----
    risk_items = []
    if rsi is not None:
        if rsi > 80:
            risk_items.append(f"RSI={rsi:.0f}，处于严重超买区，短期回调概率高")
            signal_light = "red"
        elif rsi > 70:
            risk_items.append(f"RSI={rsi:.0f}，进入超买区域，注意回落风险")
        elif rsi < 30:
            risk_items.append(f"RSI={rsi:.0f}，处于超卖区，可能存在反弹机会")
        elif rsi < 40:
            risk_items.append(f"RSI偏低={rsi:.0f}，市场情绪较弱")

    if bb_pos is not None:
        if bb_pos > 90:
            risk_items.append("价格触及布林带上轨，统计学上回落概率较高")
        elif bb_pos < 10:
            risk_items.append("价格触及布林带下轨，可能超跌")

    if max_dd < -20:
        risk_items.append(f"历史最大回撤{abs(max_dd):.0f}%，波动较大，请做好心理准备")
        signal_light = "yellow"
    elif max_dd < -10:
        risk_items.append(f"历史最大回撤{abs(max_dd):.0f}%，中等波动")
    elif max_dd < 0:
        risk_items.append(f"历史最大回撤{abs(max_dd):.0f}%，波动较小")

    if ret_60d is not None and ret_60d > 40:
        risk_items.append(f"近60天涨幅{ret_60d:.1f}%，累计获利盘较多，注意止盈")

    if macd_dif < macd_dea and macd_bar < 0:
        risk_items.append("MACD指标转弱，绿柱放大")

    if not risk_items:
        risk_items.append("当前无明显风险信号")

    parts.append({"title": "风险评估", "text": "。".join(risk_items) + "。"})

    # ---- Part 3: Price Targets (New!) ----
    price_targets = {}
    if nav and nav > 0:
        # Take-profit targets
        tp_targets = [
            {"label": "保守止盈 (+10%)", "price": round(nav * 1.10, 4), "pct": "+10%"},
            {"label": "目标止盈 (+15%)", "price": round(nav * 1.15, 4), "pct": "+15%"},
            {"label": "乐观止盈 (+20%)", "price": round(nav * 1.20, 4), "pct": "+20%"},
        ]
        # Stop-loss targets
        sl_targets = [
            {"label": "警示止损 (-5%)", "price": round(nav * 0.95, 4), "pct": "-5%"},
            {"label": "强制止损 (-10%)", "price": round(nav * 0.90, 4), "pct": "-10%"},
            {"label": "极限止损 (-15%)", "price": round(nav * 0.85, 4), "pct": "-15%"},
        ]
        # Support/Resistance based targets
        if ma20:
            sl_targets.insert(0, {"label": f"MA20支撑 ({ma20:.4f})", "price": round(ma20, 4), "pct": f"{round((ma20-nav)/nav*100, 1):+}%"})
        if ma60:
            sl_targets.append({"label": f"MA60强支撑 ({ma60:.4f})", "price": round(ma60, 4), "pct": f"{round((ma60-nav)/nav*100, 1):+}%"})
        if bb_upper:
            tp_targets.insert(0, {"label": f"布林上轨 ({bb_upper:.4f})", "price": round(bb_upper, 4), "pct": f"{round((bb_upper-nav)/nav*100, 1):+}%"})
        price_targets = {"take_profit": tp_targets, "stop_loss": sl_targets}

    parts.append({
        "title": "关键价位参考",
        "text": f"当前净值: {nav:.4f}。以下价位仅供参考，请结合市场环境判断。",
        "targets": price_targets
    })

    # ---- Part 4: Action Guide ----
    actions = []

    # Strong sell
    if rsi and rsi > 80 and ret_20d > 20:
        actions.append({
            "level": "danger",
            "icon": "stop",
            "title": "强烈卖出信号 - 建议分批止盈",
            "desc": f"基金20天暴涨{ret_20d:.1f}%，RSI={rsi:.0f}严重超买。建议卖出1/3到1/2仓位锁定利润。"
        })
        alert_level = "danger"
        signal_light = "red"
    elif rsi and rsi > 75 and ret_20d > 15:
        actions.append({
            "level": "warning",
            "icon": "alert",
            "title": "考虑部分止盈",
            "desc": f"20天收益{ret_20d:.1f}%不错，但短线过热。建议卖出20-30%锁定部分利润。"
        })
        if alert_level == "normal": alert_level = "warning"
        signal_light = "yellow"

    # Near upper Bollinger
    if bb_pos and bb_pos > 95:
        actions.append({
            "level": "warning",
            "icon": "alert",
            "title": "布林带上轨附近 - 减仓观望",
            "desc": "价格已到布林带上轨，统计上回调概率高。建议适当减仓。"
        })
        if alert_level == "normal": alert_level = "warning"
        signal_light = "yellow"

    # MACD death cross
    if macd_dif < macd_dea and macd_bar < 0 and ret_5d < -2:
        actions.append({
            "level": "warning",
            "icon": "alert",
            "title": "MACD死叉 + 短线下跌 - 减仓等待",
            "desc": "技术面出现卖出信号配合短线下跌。建议减仓等待趋势明朗。"
        })
        if alert_level == "normal": alert_level = "warning"
        signal_light = "yellow"

    # Deep decline
    if ret_20d < -8:
        actions.append({
            "level": "danger",
            "icon": "stop",
            "title": "大幅下跌 - 评估止损",
            "desc": f"20天下跌{abs(ret_20d):.1f}%。请判断：基本面未变则持有；趋势恶化则果断止损。"
        })
        alert_level = "danger"
        signal_light = "red"

    # Oversold bounce
    if rsi and rsi < 30 and ret_20d < -8:
        actions.append({
            "level": "info",
            "icon": "info",
            "title": "超跌反弹机会",
            "desc": "RSI超卖且短线急跌，可能有反弹。但不要全仓抄底，小仓位试探即可。"
        })

    # Golden cross buy signal
    if macd_dif > macd_dea and macd_bar > 0 and isinstance(macd_signal, str) and "gold" in macd_signal.lower():
        actions.append({
            "level": "success",
            "icon": "check",
            "title": "MACD金叉买入信号",
            "desc": "技术面出现金叉，趋势转多。可考虑分批买入，设置好止损位。"
        })
        if alert_level == "normal" and score >= 60:
            signal_light = "green"

    # RSI neutral zone buy
    if rsi and 30 <= rsi <= 45 and score >= 50 and ret_20d > -5:
        actions.append({
            "level": "success",
            "icon": "check",
            "title": "回调中可考虑逢低建仓",
            "desc": f"RSI={rsi:.0f}处于中性偏低区域，技术面尚可。可小额分批建仓。"
        })

    # Default - no strong signals
    if not actions:
        if score >= 70:
            actions.append({
                "level": "success",
                "icon": "check",
                "title": "趋势健康 - 继续持有",
                "desc": "各项指标健康，无卖出信号。建议继续持有。想加仓可等小回调再进。"
            })
            signal_light = "green"
        elif score >= 45:
            actions.append({
                "level": "info",
                "icon": "info",
                "title": "走势平稳 - 持有观望",
                "desc": "没有强买卖信号。已持有继续拿住，未持有等待更明确信号。"
            })
        else:
            actions.append({
                "level": "warning",
                "icon": "alert",
                "title": "趋势偏弱 - 谨慎对待",
                "desc": "技术面不太乐观。若已亏损建议设止损；若未持有建议观望等待。"
            })
            signal_light = "yellow"

    # Score escalation
    if score < 30 and alert_level == "normal":
        alert_level = "danger"
        signal_light = "red"
    elif score < 45 and alert_level == "normal":
        alert_level = "warning"
        signal_light = "yellow"

    # ---- Part 5: Beginner's Guide ----
    beginner_guide = []
    beginner_guide.append("新手投资三步法：")
    beginner_guide.append("1. 定投优先：不要一次性全部买入，分批定投可平摊成本、降低风险")
    beginner_guide.append("2. 止盈不止损（定投策略下）：定投的核心是越跌越买，但赚钱了要记得止盈")
    if nav and nav > 0:
        beginner_guide.append(f"3. 参考止盈点：当前净值{nav:.4f}，+15%止盈目标价={nav*1.15:.4f}，到了就卖，不要贪心")
    beginner_guide.append("4. 保持耐心：基金投资是长跑，不要因为短期涨跌频繁操作")

    parts.append({"title": "新手投资指南", "text": "\n".join(beginner_guide)})

    # ---- One-liner ----
    if alert_level == "danger":
        oneliner = "风险信号触发 - 建议优先关注此持仓"
    elif alert_level == "warning":
        oneliner = "有一些需要关注的地方，但不必恐慌"
    elif score >= 65:
        oneliner = "整体健康，继续持有"
    elif score >= 45:
        oneliner = "表现尚可，维持现有策略"
    else:
        oneliner = "短期偏弱，观望等待"

    return {
        "oneliner": oneliner,
        "alert_level": alert_level,
        "signal_light": signal_light,
        "parts": parts,
        "actions": actions,
    }

# ---- Detailed Advice (Beginner-Friendly) ----
def generate_detailed_advice(analysis):
    """Generate comprehensive, beginner-friendly investment advice with clear action steps."""
    nav = analysis.get("nav")
    score = analysis.get("score", 50)
    indicators = analysis.get("indicators", {})
    returns = analysis.get("returns", {})

    rsi = indicators.get("rsi")
    ret_5d = returns.get("ret_5d") or 0
    ret_20d = returns.get("ret_20d") or 0
    ret_60d = returns.get("ret_60d") or 0
    max_dd = returns.get("max_drawdown") or 0
    macd_signal = indicators.get("macd_signal", "")

    sections = []

    # Section 1: Current Status
    status = {"title": "\u5f53\u524d\u72b6\u6001", "items": []}
    if nav:
        status["items"].append(f"\u5f53\u524d\u51c0\u503c: {nav:.4f}")
    if ret_5d is not None:
        direction = "\u4e0a\u6da8" if ret_5d >= 0 else "\u4e0b\u8dcc"
        status["items"].append(f"\u8fd15\u65e5: {direction}{abs(ret_5d):.2f}%")
    if ret_20d is not None:
        direction = "\u4e0a\u6da8" if ret_20d >= 0 else "\u4e0b\u8dcc"
        status["items"].append(f"\u8fd120\u65e5: {direction}{abs(ret_20d):.2f}%")
    if score:
        if score >= 70:
            status["items"].append(f"\u7efc\u5408\u8bc4\u5206: {score}\u5206 (\u5065\u5eb7)")
        elif score >= 45:
            status["items"].append(f"\u7efc\u5408\u8bc4\u5206: {score}\u5206 (\u5c1a\u53ef)")
        else:
            status["items"].append(f"\u7efc\u5408\u8bc4\u5206: {score}\u5206 (\u504f\u5f31)")
    sections.append(status)

    # Section 2: What This Means
    meaning = {"title": "\u8fd9\u610f\u5473\u7740\u4ec0\u4e48", "items": []}
    if rsi is not None:
        if rsi > 70:
            meaning["items"].append(f"RSI={rsi:.0f}\uff0c\u5e02\u573a\u60c5\u7eea\u8f83\u9ad8\uff0c\u77ed\u671f\u53ef\u80fd\u56de\u8c03\u3002\u7c7b\u4f3c\u4e8e\u300c\u8dd1\u5f97\u592a\u5feb\u9700\u8981\u5598\u53e3\u6c14\u300d")
        elif rsi < 30:
            meaning["items"].append(f"RSI={rsi:.0f}\uff0c\u5e02\u573a\u60c5\u7eea\u4f4e\u8ff7\uff0c\u53ef\u80fd\u88ab\u8fc7\u5ea6\u8d29\u5356\u3002\u7c7b\u4f3c\u4e8e\u300c\u4e1c\u897f\u4fbf\u5b9c\u4e86\u4f46\u6ca1\u4eba\u6562\u4e70\u300d")
    if max_dd < -20:
        meaning["items"].append(f"\u5386\u53f2\u6700\u5927\u56de\u64a4{abs(max_dd):.0f}%\uff0c\u8fd9\u53ea\u57fa\u91d1\u6ce2\u52a8\u8f83\u5927\uff0c\u5c5e\u4e8e\u9ad8\u98ce\u9669\u9ad8\u56de\u62a5\u7c7b\u578b")
    if "gold" in str(macd_signal).lower():
        meaning["items"].append("MACD\u91d1\u53c9\uff0c\u6280\u672f\u9762\u770b\u591a\uff0c\u4e0a\u6da8\u52a8\u529b\u5728\u589e\u5f3a")
    sections.append(meaning)

    # Section 3: What You Should Do
    action_steps = {"title": "\u4f60\u5e94\u8be5\u505a\u4ec0\u4e48", "items": []}
    if score >= 70:
        action_steps["items"].append("[OK] \u5df2\u6301\u6709: \u7ee7\u7eed\u6301\u6709\uff0c\u4e0d\u8981\u6025\u4e8e\u5356\u51fa")
        action_steps["items"].append("[OK] \u672a\u6301\u6709: \u7b49\u5f85\u5c0f\u56de\u8c03\u65f6\u5206\u6279\u4e70\u5165\uff0c\u4e0d\u8981\u8ffd\u9ad8")
    elif score >= 45:
        action_steps["items"].append("[WARN] \u5df2\u6301\u6709: \u7ee7\u7eed\u89c2\u5bdf\uff0c\u5982\u679c\u4e8f\u635f\u8d85\u8fc710%\u8003\u8651\u51cf\u4ed3")
        action_steps["items"].append("[WARN] \u672a\u6301\u6709: \u7b49\u5f85\u66f4\u660e\u786e\u4fe1\u53f7\u518d\u5165\u573a")
    else:
        action_steps["items"].append("[STOP] \u5df2\u6301\u6709: \u8bbe\u7f6e\u6b62\u635f\u4f4d\uff0c\u8003\u8651\u51cf\u4ed3\u89c2\u671b")
        action_steps["items"].append("[STOP] \u672a\u6301\u6709: \u4e0d\u8981\u4e70\u5165\uff0c\u7b49\u5f85\u8d8b\u52bf\u6539\u5584")
    action_steps["items"].append("[TIP] \u65b0\u624b\u5efa\u8bae: \u4e0d\u8981\u4e00\u6b21\u6027\u4e70\u5165\uff0c\u5206\u6279\u5b9a\u6295\u53ef\u4ee5\u964d\u4f4e\u98ce\u9669")
    if nav and nav > 0:
        action_steps["items"].append(f"[TARGET] \u53c2\u8003\u6b62\u76c8\u4ef7: {nav*1.15:.4f} (+15%)\uff0c\u5230\u4e86\u5c31\u8003\u8651\u5356\u51fa")
    sections.append(action_steps)

    return {
        "sections": sections,
        "verdict": "\u5efa\u8bae\u6301\u6709" if score >= 60 else ("\u5efa\u8bae\u89c2\u671b" if score >= 40 else "\u5efa\u8bae\u8c28\u614e"),
        "score": score,
    }


# ---- Sell Alert System ----
def generate_sell_alert(analysis):
    """Generate specific sell/exit alerts with clear trigger conditions for beginners."""
    nav = analysis.get("nav")
    indicators = analysis.get("indicators", {})
    returns = analysis.get("returns", {})

    rsi = indicators.get("rsi")
    ret_20d = returns.get("ret_20d") or 0
    ret_60d = returns.get("ret_60d") or 0
    bb_pos = indicators.get("bb_position")
    macd_dif = indicators.get("macd_dif") or 0
    macd_dea = indicators.get("macd_dea") or 0
    ma20 = indicators.get("ma20")
    ma60 = indicators.get("ma60")

    alerts = []
    urgency = "low"

    if rsi and rsi > 80:
        alerts.append({
            "type": "danger", "icon": "RED",
            "title": "\u4e25\u91cd\u8d85\u4e70\u8b66\u544a",
            "desc": f"RSI={rsi:.0f}\u5df2\u8fbe\u4e25\u91cd\u8d85\u4e70\u533a\u57df\uff0c\u77ed\u671f\u56de\u8c03\u6982\u7387\u6781\u9ad8\u3002\u5efa\u8bae\u7acb\u5373\u5356\u51fa50%\u4ed3\u4f4d\u3002",
            "trigger": f"\u89e6\u53d1\u6761\u4ef6: RSI>80"
        })
        urgency = "high"
    elif rsi and rsi > 70:
        alerts.append({
            "type": "warning", "icon": "YELLOW",
            "title": "\u8d85\u4e70\u63d0\u793a",
            "desc": f"RSI={rsi:.0f}\u8fdb\u5165\u8d85\u4e70\u533a\u57df\uff0c\u5efa\u8bae\u51cf\u4ed30-30%\u3002",
            "trigger": f"\u89e6\u53d1\u6761\u4ef6: RSI>70"
        })
        urgency = "medium"

    if ret_20d > 25:
        alerts.append({
            "type": "danger", "icon": "RED",
            "title": "\u77ed\u671f\u66b4\u6da8\u8b66\u544a",
            "desc": f"20\u65e5\u6da8\u5e45{ret_20d:.1f}%\uff0c\u77ed\u671f\u6da8\u5e45\u8fc7\u5927\u3002\u5efa\u8bae\u5356\u51fa\u81f3\u5c111/3\u4ed3\u4f4d\u9501\u5b9a\u5229\u6da6\u3002",
            "trigger": f"\u89e6\u53d1\u6761\u4ef6: 20\u65e5\u6da8\u5e45>25%"
        })
        urgency = "high"
    elif ret_20d > 15:
        alerts.append({
            "type": "warning", "icon": "YELLOW",
            "title": "\u6ce8\u610f\u6b62\u76c8",
            "desc": f"20\u65e5\u6da8\u5e45{ret_20d:.1f}%\u4e0d\u9519\uff0c\u53ef\u8003\u8651\u5356\u51fa\u5c0f\u90e8\u5206\u9501\u5b9a\u6536\u76ca\u3002",
            "trigger": f"\u89e6\u53d1\u6761\u4ef6: 20\u65e5\u6da8\u5e45>15%"
        })
        if urgency == "low": urgency = "medium"

    if bb_pos and bb_pos > 95:
        alerts.append({
            "type": "warning", "icon": "YELLOW",
            "title": "\u5e03\u6797\u5e26\u4e0a\u8f68\u8b66\u793a",
            "desc": "\u4ef7\u683c\u5df2\u5230\u5e03\u6797\u5e26\u4e0a\u8f68\uff0c\u7edf\u8ba1\u4e0a\u56de\u8c03\u6982\u7387\u9ad8\u3002\u5efa\u8bae\u51cf\u4ed3\u89c2\u671b\u3002",
            "trigger": f"\u89e6\u53d1\u6761\u4ef6: \u5e03\u6797\u5e26\u4f4d\u7f6e>{bb_pos}%"
        })
        if urgency == "low": urgency = "medium"

    if macd_dif < macd_dea and ret_20d < -2:
        alerts.append({
            "type": "warning", "icon": "YELLOW",
            "title": "MACD\u6b7b\u53c9\u8b66\u544a",
            "desc": "MACD\u51fa\u73b0\u6b7b\u53c9\u4fe1\u53f7\uff0c\u77ed\u671f\u8d8b\u52bf\u8f6c\u5f31\u3002\u5efa\u8bae\u51cf\u4ed3\u89c2\u671b\u3002",
            "trigger": "\u89e6\u53d1\u6761\u4ef6: MACD\u6b7b\u53c9 + \u77ed\u671f\u4e0b\u8dcc"
        })
        if urgency == "low": urgency = "medium"

    if nav and ma60 and nav < ma60:
        alerts.append({
            "type": "danger", "icon": "RED",
            "title": "\u8dcc\u7834\u957f\u671f\u5747\u7ebf",
            "desc": f"\u4ef7\u683c\u8dcc\u7834MA60({ma60:.4f})\uff0c\u957f\u671f\u8d8b\u52bf\u53ef\u80fd\u8f6c\u5f31\u3002\u5efa\u8bae\u8bbe\u7f6e\u4e25\u683c\u6b62\u635f\u4f4d\u3002",
            "trigger": f"\u89e6\u53d1\u6761\u4ef6: \u4ef7\u683c<MA60({ma60:.4f})"
        })
        urgency = "high"

    if ret_60d > 50:
        alerts.append({
            "type": "info", "icon": "BLUE",
            "title": "\u957f\u671f\u5927\u5e45\u76c8\u5229",
            "desc": f"60\u65e5\u6da8\u5e45{ret_60d:.1f}%\uff0c\u5efa\u8bae\u9002\u5f53\u6b62\u76c8\u3002\u522b\u8ba9\u5229\u6da6\u56de\u5410\u3002",
            "trigger": f"\u89e6\u53d1\u6761\u4ef6: 60\u65e5\u6da8\u5e45>50%"
        })

    if not alerts:
        alerts.append({
            "type": "safe", "icon": "GREEN",
            "title": "\u6682\u65e0\u5356\u51fa\u4fe1\u53f7",
            "desc": "\u5f53\u524d\u672a\u89e6\u53d1\u5356\u51fa\u6761\u4ef6\uff0c\u53ef\u7ee7\u7eed\u6301\u6709\u89c2\u5bdf\u3002\u5efa\u8bae\u6bcf\u5468\u68c0\u67e5\u4e00\u6b21\u3002",
            "trigger": "\u65e0"
        })

    return {"alerts": alerts, "urgency": urgency, "has_alerts": urgency != "low"}


# ---- Profit Target Calculator ----
def generate_profit_target(analysis):
    """Calculate and suggest profit targets and stop-loss levels for beginners."""
    nav = analysis.get("nav")
    indicators = analysis.get("indicators", {})
    returns = analysis.get("returns", {})

    if not nav or nav <= 0:
        return {"error": "\u65e0\u6cd5\u8ba1\u7b97\uff0c\u7f3a\u5c11\u51c0\u503c\u6570\u636e"}

    ret_20d = returns.get("ret_20d") or 0
    ma20 = indicators.get("ma20")
    ma60 = indicators.get("ma60")
    bb_upper = indicators.get("bb_upper")
    bb_lower = indicators.get("bb_lower")
    max_dd = returns.get("max_drawdown") or 0

    if abs(max_dd) > 30:
        target_pcts = [12, 20, 30]
    elif abs(max_dd) > 15:
        target_pcts = [10, 15, 25]
    else:
        target_pcts = [8, 12, 18]

    profit_targets = []
    for pct in target_pcts:
        profit_targets.append({
            "label": f"+{pct}%\u6b62\u76c8",
            "price": round(nav * (1 + pct/100), 4),
            "pct": f"+{pct}%",
            "desc": f"\u5230\u8fbe{nav*(1+pct/100):.4f}\u65f6\u5356\u51fa\u9501\u5b9a\u5229\u6da6"
        })

    loss_targets = [
        {"label": "\u8f7b\u5fae\u56de\u8c03 (-5%)", "price": round(nav * 0.95, 4), "pct": "-5%", "desc": "\u6b63\u5e38\u6ce2\u52a8\uff0c\u4e0d\u5fc5\u6050\u614c"},
        {"label": "\u8b66\u793a\u7ebf (-8%)", "price": round(nav * 0.92, 4), "pct": "-8%", "desc": "\u5f00\u59cb\u5173\u6ce8\uff0c\u8003\u8651\u662f\u5426\u51cf\u4ed3"},
        {"label": "\u5f3a\u5236\u6b62\u635f (-12%)", "price": round(nav * 0.88, 4), "pct": "-12%", "desc": "\u5fc5\u987b\u6267\u884c\u6b62\u635f\uff0c\u4fdd\u62a4\u672c\u91d1"},
    ]

    if ma20:
        profit_targets.insert(0, {
            "label": f"MA20\u538b\u529b ({ma20:.4f})",
            "price": round(ma20, 4),
            "pct": f"{round((ma20-nav)/nav*100, 1):+}%",
            "desc": "\u77ed\u671f\u5747\u7ebf\u9644\u8fd1\u53ef\u80fd\u9047\u963b\u529b"
        })
    if bb_upper and bb_upper > nav * 1.01:
        profit_targets.append({
            "label": f"\u5e03\u6797\u4e0a\u8f68 ({bb_upper:.4f})",
            "price": round(bb_upper, 4),
            "pct": f"{round((bb_upper-nav)/nav*100, 1):+}%",
            "desc": "\u7edf\u8ba1\u5b66\u4e0a\u7684\u5f3a\u538b\u529b\u4f4d"
        })
    if bb_lower and bb_lower < nav:
        loss_targets.append({
            "label": f"\u5e03\u6797\u4e0b\u8f68 ({bb_lower:.4f})",
            "price": round(bb_lower, 4),
            "pct": f"{round((bb_lower-nav)/nav*100, 1):+}%",
            "desc": "\u7edf\u8ba1\u5b66\u4e0a\u7684\u5f3a\u652f\u6491\u4f4d"
        })

    summary = f"\u5f53\u524d\u51c0\u503c {nav:.4f}\uff0c\u5efa\u8bae\u5728{nav*1.15:.4f}\u9644\u8fd1\u6b62\u76c8\uff0c\u5728{nav*0.92:.4f}\u8bbe\u7f6e\u6b62\u635f\u3002"

    return {
        "current_nav": round(nav, 4),
        "profit_targets": profit_targets,
        "loss_targets": loss_targets,
        "summary": summary,
        "rule_of_thumb": "\u6b62\u76c8\u4e0d\u6b62\u635f\uff0c\u8ba9\u5229\u6da6\u5954\u8dd1\uff0c\u622a\u65ad\u4e8f\u635f\uff01"
    }
