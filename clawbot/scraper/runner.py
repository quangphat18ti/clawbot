import logging
import sqlite3
from datetime import datetime

from clawbot.db.connection import get_connection, init_db
from clawbot.scraper.fmarket_adapter import FMarketAdapter
from clawbot.scraper.base import NavFetchError

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

def get_all_assets_requiring_scrape():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT fund_name, nav_source_type FROM investment_portfolio WHERE nav_source_type = 'API'")
    assets = cursor.fetchall()
    conn.close()
    return assets

def save_nav_history(conn: sqlite3.Connection, fund_name: str, current_nav_price: float, trading_date: str):
    cursor = conn.cursor()
    
    # 1. Upsert vào market_nav_history
    cursor.execute("""
        INSERT INTO market_nav_history (fund_name, current_nav_price, trading_date)
        VALUES (?, ?, ?)
        ON CONFLICT(fund_name, trading_date) DO UPDATE SET
            current_nav_price = excluded.current_nav_price,
            fetched_at = CURRENT_TIMESTAMP
    """, (fund_name, current_nav_price, trading_date))
    
    # 2. Cập nhật last_updated trong investment_portfolio
    cursor.execute("""
        UPDATE investment_portfolio
        SET last_updated = CURRENT_TIMESTAMP
        WHERE fund_name = ?
    """, (fund_name,))
    
    conn.commit()

def run_daily_scrape():
    logging.info("Bắt đầu tiến trình cào dữ liệu hằng ngày...")
    init_db()
    
    assets = get_all_assets_requiring_scrape()
    if not assets:
        logging.info("Không có quỹ nào cần cào dữ liệu API trong DB (Có thể chưa seed DB?).")
        return
        
    fmarket_adapter = FMarketAdapter()
    conn = get_connection()
    
    success_count = 0
    fail_count = 0
    
    for asset in assets:
        fund_name = asset['fund_name']
        source_type = asset['nav_source_type']
        
        if source_type == 'API':
            try:
                # Hiện tại tất cả quỹ API đều qua FMarketAdapter
                result = fmarket_adapter.fetch(fund_name)
                save_nav_history(conn, fund_name, result.price, result.trading_date.strftime("%Y-%m-%d"))
                logging.info(f"✅ Đã upsert {fund_name}: NAV={result.price:,.2f} VNĐ, ngày giao dịch {result.trading_date}")
                success_count += 1
            except NavFetchError as e:
                logging.error(f"❌ Lỗi khi lấy NAV cho {fund_name}: {e}")
                fail_count += 1
            except Exception as e:
                logging.error(f"❌ Lỗi không xác định khi lấy {fund_name}: {e}")
                fail_count += 1
                
    conn.close()
    logging.info(f"Hoàn tất. Thành công: {success_count}, Thất bại: {fail_count}")

if __name__ == "__main__":
    run_daily_scrape()
