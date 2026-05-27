"""??????? - ??????"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime

scheduler = BackgroundScheduler()

def start_scheduler():
    """??????"""
    from data_engine import get_nav_history, load_portfolio, get_all_funds
    from ranking_engine import get_fund_ranking
    from market_engine import get_market_sentiment

    def refresh_navs():
        """????? 16:00 ????"""
        funds = load_portfolio()
        for code in funds:
            try:
                # ????????
                cache_file = __import__("data_engine").CACHE_DIR / f"nav_{code}_365.json"
                cache_file_180 = __import__("data_engine").CACHE_DIR / f"nav_{code}_180.json"
                if cache_file.exists():
                    cache_file.unlink()
                if cache_file_180.exists():
                    cache_file_180.unlink()
                get_nav_history(code, days=365)
                print(f"[Scheduler] Refreshed nav: {code}")
            except Exception as e:
                print(f"[Scheduler] Failed nav refresh {code}: {e}")

    def refresh_rankings():
        """???????"""
        funds = load_portfolio()
        for code in funds:
            try:
                get_fund_ranking(code)
            except Exception as e:
                print(f"[Scheduler] Failed ranking {code}: {e}")

    def refresh_market():
        """?????????"""
        try:
            get_market_sentiment()
        except Exception as e:
            print(f"[Scheduler] Failed market: {e}")

    def refresh_fund_list():
        """????????"""
        try:
            get_all_funds()
        except Exception as e:
            print(f"[Scheduler] Failed fund list: {e}")

    # ??? 16:00 ????
    scheduler.add_job(refresh_navs, "cron", day_of_week="mon-fri", hour=16, minute=0,
                       id="refresh_navs", replace_existing=True)

    # ??? 9:00 ????
    scheduler.add_job(refresh_rankings, "cron", day_of_week="mon", hour=9, minute=0,
                       id="refresh_rankings", replace_existing=True)

    # ?????????
    scheduler.add_job(refresh_market, "interval", hours=1, id="refresh_market", replace_existing=True)

    # ?? 8:00 ??????
    scheduler.add_job(refresh_fund_list, "cron", hour=8, minute=0,
                       id="refresh_fund_list", replace_existing=True)

    scheduler.start()
    print(f"[Scheduler] Started at {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("[Scheduler] Jobs: nav(mon-fri 16:00), ranking(mon 9:00), market(every 1h), fund_list(daily 8:00)")

def stop_scheduler():
    scheduler.shutdown()
