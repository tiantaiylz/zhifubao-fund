"""
Flask API - 支付宝基金智能分析助手
提供基金组合分析、估值、排名、新闻、基金经理等全方位数据接口
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, jsonify, request
from flask_cors import CORS
from data_engine import (
    get_latest_navs, get_nav_for_analysis,
    get_nav_history, search_fund,
    load_portfolio, add_fund, remove_fund, update_fund,
)
from analysis import analyze_fund
from advice_engine import generate_advice, generate_detailed_advice, generate_sell_alert, generate_profit_target
from market_engine import get_market_overview, get_market_sentiment, get_major_indices
from ranking_engine import get_fund_ranking, get_all_rankings, get_correlation
from scheduler import start_scheduler, stop_scheduler
from valuation_engine import get_portfolio_valuation, get_index_valuation, get_market_valuation
from holdings_engine import analyze_portfolio_overlap, get_fund_holdings
from backtest_engine import dca_backtest, stress_test, portfolio_stress_test
from news_engine import get_news_sentiment_summary, get_fund_announcements, get_hot_keywords, get_realtime_news, get_fund_sentiment
from manager_engine import get_fund_manager, check_manager_changes, get_portfolio_manager_profiles
from fee_engine import get_fund_fee_info, get_fund_size, estimate_annual_cost, compare_portfolio_fees, get_redemption_optimization
import numpy as np

app = Flask(__name__)
CORS(app)

# ---- 定时任务 ----
try:
    start_scheduler()
except Exception as e:
    print(f"[WARN] 定时任务启动失败: {e}")

# ---- Routes ----
@app.route("/")
def index():
    frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend", "index.html")
    return open(frontend_path, encoding="utf-8").read()

# ---- 组合管理 ----
@app.route("/api/portfolio/manage", methods=["GET"])
def api_portfolio_manage():
    """获取完整组合管理数据"""
    funds = load_portfolio()
    return jsonify(funds)

@app.route("/api/portfolio/add", methods=["POST"])
def api_portfolio_add():
    """添加新基金"""
    data = request.get_json()
    code = data.get("code", "").strip()
    name = data.get("name", "").strip()
    fund_type = data.get("type", "")
    tag = data.get("tag", "")
    cost = data.get("cost")
    shares = data.get("shares")
    if not code or not name:
        return jsonify({"ok": False, "msg": "基金代码和名称不能为空"}), 400
    ok, msg = add_fund(code, name, fund_type, tag, cost=cost, shares=shares)
    return jsonify({"ok": ok, "msg": msg})

@app.route("/api/portfolio/remove", methods=["POST"])
def api_portfolio_remove():
    """删除基金"""
    data = request.get_json()
    code = data.get("code", "").strip()
    if not code:
        return jsonify({"ok": False, "msg": "基金代码不能为空"}), 400
    ok, msg = remove_fund(code)
    return jsonify({"ok": ok, "msg": msg})

@app.route("/api/portfolio/update", methods=["POST"])
def api_portfolio_update():
    """更新基金信息"""
    data = request.get_json()
    code = data.get("code", "").strip()
    if not code:
        return jsonify({"ok": False, "msg": "基金代码不能为空"}), 400
    kwargs = {k: v for k, v in data.items() if k != "code"}
    ok, msg = update_fund(code, **kwargs)
    return jsonify({"ok": ok, "msg": msg})

# ---- 核心数据 ----
@app.route("/api/portfolio")
def api_portfolio():
    """获取持仓组合概览"""
    navs = get_latest_navs()
    count = len(navs)
    return jsonify({"navs": navs, "count": count, "update_time": __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M")})

@app.route("/api/analyze")
def api_analyze():
    """全量技术分析 + 投资建议"""
    funds = load_portfolio()
    results = {}
    for code, info in funds.items():
        nav_df = get_nav_for_analysis(code, days=365)
        analysis = analyze_fund(nav_df)
        if analysis:
            analysis["name"] = info["name"]
            analysis["type"] = info.get("type", "")
            analysis["tag"] = info.get("tag", "")
            analysis["advice"] = generate_advice(analysis)
            analysis["detailed_advice"] = generate_detailed_advice(analysis)
            analysis["sell_alert"] = generate_sell_alert(analysis)
            analysis["profit_target"] = generate_profit_target(analysis)
            results[code] = analysis
    return jsonify(results)

@app.route("/api/analyze/<code>")
def api_analyze_single(code):
    """单只基金深度分析 + 建议"""
    nav_df = get_nav_for_analysis(code, days=365)
    result = analyze_fund(nav_df)
    if not result:
        return jsonify({"error": "暂无数据"}), 404
    funds = load_portfolio()
    if code in funds:
        result["name"] = funds[code]["name"]
        result["type"] = funds[code].get("type", "")
        result["tag"] = funds[code].get("tag", "")
    result["advice"] = generate_advice(result)
    result["detailed_advice"] = generate_detailed_advice(result)
    result["sell_alert"] = generate_sell_alert(result)
    result["profit_target"] = generate_profit_target(result)
    # Add per-fund sentiment
    fund_type = result.get("type", "")
    fund_tag = result.get("tag", "")
    fund_name = result.get("name", "")
    result["fund_sentiment"] = get_fund_sentiment(fund_type, fund_tag, fund_name)
    return jsonify(result)

@app.route("/api/nav/<code>")
def api_nav(code):
    """获取基金净值历史"""
    days = request.args.get("days", default=180, type=int)
    df = get_nav_history(code, days=days)
    if df.empty:
        return jsonify({"error": "暂无数据"}), 404
    data = []
    cols = list(df.columns)
    date_col = [c for c in cols if "date" in c.lower() or "日期" in c][0]
    nav_col = [c for c in cols if "nav" in c.lower() or "单位" in c][0]
    for _, row in df.iterrows():
        data.append({"date": str(row[date_col])[:10], "nav": float(row[nav_col])})
    return jsonify(data)

@app.route("/api/search")
def api_search():
    """搜索基金"""
    q = request.args.get("q", "")
    if not q or len(q) < 1:
        return jsonify([])
    return jsonify(search_fund(q))

@app.route("/api/health")
def api_health():
    return jsonify({"status": "ok"})

@app.route("/api/refresh", methods=["POST"])
def api_refresh():
    """Clear all caches to force fresh data fetch"""
    import glob as _glob
    cache_dir = os.path.join(os.path.dirname(__file__), "cache")
    count = 0
    for f in _glob.glob(os.path.join(cache_dir, "*.json")):
        try:
            os.remove(f)
            count += 1
        except:
            pass
    return jsonify({"ok": True, "cleared": count})

# ---- 市场行情 ----
@app.route("/api/market")
def api_market():
    """市场整体概况"""
    return jsonify(get_market_overview())

@app.route("/api/market/indices")
def api_market_indices():
    """主要指数行情"""
    return jsonify(get_major_indices())

# ---- 排名与相关性 ----
@app.route("/api/ranking/<code>")
def api_ranking(code):
    """单只基金排名"""
    result = get_fund_ranking(code)
    return jsonify(result) if result else (jsonify({"error": "暂无数据"}), 404)

@app.route("/api/rankings")
def api_rankings():
    """全部持仓基金排名"""
    funds = load_portfolio()
    rankings = get_all_rankings(list(funds.keys()))
    merged = {}
    for code, rank in rankings.items():
        merged[code] = {"name": funds.get(code, {}).get("name", code), "ranking": rank}
    return jsonify(merged)

@app.route("/api/correlation")
def api_correlation():
    """持仓相关性分析"""
    funds = load_portfolio()
    navs_dict = {}
    for code in funds:
        nav_df = get_nav_for_analysis(code, days=180)
        if nav_df is not None:
            navs_dict[code] = nav_df
    result = get_correlation(navs_dict)
    for p in result.get("pairs", []):
        p["name1"] = funds.get(p["code1"], {}).get("name", p["code1"])
        p["name2"] = funds.get(p["code2"], {}).get("name", p["code2"])
    return jsonify(result)

# ---- 仪表盘 ----
@app.route("/api/dashboard")
def api_dashboard():
    """综合仪表盘"""
    funds = load_portfolio()
    codes = list(funds.keys())
    analysis_results = {}
    for code, info in funds.items():
        nav_df = get_nav_for_analysis(code, days=365)
        a = analyze_fund(nav_df)
        if a:
            a["name"] = info["name"]
            a["type"] = info.get("type", "")
            a["tag"] = info.get("tag", "")
            a["advice"] = generate_advice(a)
            a["detailed_advice"] = generate_detailed_advice(a)
            a["sell_alert"] = generate_sell_alert(a)
            a["profit_target"] = generate_profit_target(a)
            analysis_results[code] = a
    rankings = get_all_rankings(codes)
    market = get_market_overview()
    navs_dict = {}
    for code in codes:
        nd = get_nav_for_analysis(code, days=180)
        if nd is not None:
            navs_dict[code] = nd
    correlation = get_correlation(navs_dict)
    for p in correlation.get("pairs", []):
        p["name1"] = funds.get(p["code1"], {}).get("name", p["code1"])
        p["name2"] = funds.get(p["code2"], {}).get("name", p["code2"])
    scores = [a["score"] for a in analysis_results.values() if a.get("score")]
    alerts = {}
    for code, a in analysis_results.items():
        adv = a.get("advice", {})
        lv = adv.get("alert_level", "normal")
        if lv != "normal":
            alerts[code] = {"name": funds[code]["name"], "level": lv, "oneliner": adv.get("oneliner", "")}
    return jsonify({
        "analysis": analysis_results,
        "rankings": rankings,
        "market": market,
        "correlation": correlation,
        "stats": {"count": len(codes), "avg_score": round(np.mean(scores), 1) if scores else 0, "alerts": alerts}
    })

# ---- 估值分析 ----
@app.route("/api/valuation")
def api_valuation():
    return jsonify(get_portfolio_valuation())

@app.route("/api/valuation/<index_name>")
def api_valuation_index(index_name):
    result = get_index_valuation(index_name)
    return jsonify(result) if result else (jsonify({"error": "暂无数据"}), 404)

# ---- 持仓穿透 ----
@app.route("/api/holdings/overlap")
def api_holdings_overlap():
    funds = load_portfolio()
    result = analyze_portfolio_overlap(list(funds.keys()))
    for o in result.get("overlaps", []):
        for f in o.get("funds", []):
            f["name"] = funds.get(f["code"], {}).get("name", f["code"])
    return jsonify(result)

@app.route("/api/holdings/<code>")
def api_holdings_fund(code):
    stocks = get_fund_holdings(code)
    return jsonify({"code": code, "stocks": stocks})

# ---- 回测 ----
@app.route("/api/backtest/dca/<code>")
def api_backtest_dca(code):
    amount = request.args.get("amount", default=1000, type=int)
    years = request.args.get("years", default=3, type=int)
    result = dca_backtest(code, monthly_amount=amount, years=years)
    return jsonify(result) if result else (jsonify({"error": "数据不足"}), 404)

@app.route("/api/backtest/stress/<code>")
def api_backtest_stress(code):
    drop = request.args.get("drop", default=-30, type=int)
    result = stress_test(code, scenario_drop=drop)
    return jsonify(result) if result else (jsonify({"error": "数据不足"}), 404)

@app.route("/api/backtest/stress")
def api_backtest_stress_all():
    from data_engine import load_portfolio
    funds = load_portfolio()
    result = portfolio_stress_test(list(funds.keys()))
    return jsonify(result)

# ---- 新闻与舆情 ----
@app.route("/api/news")
def api_news():
    return jsonify(get_news_sentiment_summary())

@app.route("/api/news/realtime")
def api_news_realtime():
    """获取实时财经新闻"""
    return jsonify(get_realtime_news())

@app.route("/api/news/keywords")
def api_news_keywords():
    return jsonify(get_hot_keywords())

@app.route("/api/news/announcements/<code>")
def api_news_announcements(code):
    result = get_fund_announcements(code)
    return jsonify({"code": code, "announcements": result})

# ---- 基金经理 ----
@app.route("/api/manager/<code>")
def api_manager(code):
    result = get_fund_manager(code)
    if result:
        result["code"] = code
        return jsonify(result)
    return jsonify({"error": "暂无数据"}), 404

@app.route("/api/manager/changes")
def api_manager_changes():
    from data_engine import load_portfolio
    funds = load_portfolio()
    result = check_manager_changes(list(funds.keys()))
    return jsonify(result)

@app.route("/api/manager/profiles")
def api_manager_profiles():
    from data_engine import load_portfolio
    funds = load_portfolio()
    result = get_portfolio_manager_profiles(list(funds.keys()))
    return jsonify(result)

# ---- 费率与规模 ----
@app.route("/api/fee/<code>")
def api_fee(code):
    result = get_fund_fee_info(code)
    if result:
        result["code"] = code
        return jsonify(result)
    return jsonify({"error": "暂无数据"}), 404

@app.route("/api/fee/cost/<code>")
def api_fee_cost(code):
    amount = request.args.get("amount", default=10000, type=int)
    result = estimate_annual_cost(code, investment=amount)
    if result:
        result["code"] = code
        return jsonify(result)
    return jsonify({"error": "暂无数据"}), 404

@app.route("/api/fee/compare")
def api_fee_compare():
    from data_engine import load_portfolio
    funds = load_portfolio()
    result = compare_portfolio_fees(list(funds.keys()))
    return jsonify(result)

@app.route("/api/fee/optimize/<code>")
def api_fee_optimize(code):
    result = get_redemption_optimization(code)
    if result:
        result["code"] = code
        return jsonify(result)
    return jsonify({"error": "暂无数据"}), 404

@app.route("/api/size/<code>")
def api_size(code):
    result = get_fund_size(code)
    if result:
        result["code"] = code
        return jsonify(result)
    return jsonify({"error": "暂无数据"}), 404

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"基金分析服务器启动，端口: {port}")
    app.run(host="0.0.0.0", port=port, debug=True)
