import unittest
import os
import sqlite3
import shutil

import clawbot.db.connection as db_module
from clawbot.db.connection import init_db, get_connection
from clawbot.scraper.runner import save_nav_history

class TestDatabase(unittest.TestCase):
    def setUp(self):
        # Đảm bảo test không ghi đè vào DB thật
        self.test_db_dir = "test_data_dir"
        os.makedirs(self.test_db_dir, exist_ok=True)
        self.test_db_path = os.path.join(self.test_db_dir, "test.db")
        
        # Override DB_PATH trong module
        self.original_db_path = db_module.DB_PATH
        db_module.DB_PATH = self.test_db_path
        
        # Khởi tạo DB Schema
        init_db()
        
    def tearDown(self):
        # Trả lại DB_PATH
        db_module.DB_PATH = self.original_db_path
        # Xóa file test DB
        if os.path.exists(self.test_db_dir):
            shutil.rmtree(self.test_db_dir)

    def test_schema_created(self):
        """Kiểm tra xem schema có chạy đúng và tạo ra các bảng chưa"""
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='investment_portfolio'")
        self.assertIsNotNone(cursor.fetchone())
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='market_nav_history'")
        self.assertIsNotNone(cursor.fetchone())
        
        conn.close()

    def test_upsert_nav_history(self):
        """Kiểm tra logic Upsert: Insert nếu chưa có, Update nếu trùng ngày"""
        conn = get_connection()
        cursor = conn.cursor()
        
        # Tạo 1 quỹ mẫu để test foreign key constraint
        cursor.execute("""
            INSERT INTO investment_portfolio (
                asset_class, fund_name, platform_name, layer_type, 
                total_shares, avg_buy_price, target_allocation_pct, nav_source_type
            ) VALUES ('Co phieu', 'TEST-FUND', 'Platform', 'GROWTH', 1, 100, 10, 'API')
        """)
        conn.commit()
        
        # 1. Insert dòng mới
        save_nav_history(conn, "TEST-FUND", 15000.0, "2026-06-21")
        
        cursor.execute("SELECT current_nav_price FROM market_nav_history WHERE fund_name='TEST-FUND'")
        self.assertEqual(cursor.fetchone()['current_nav_price'], 15000.0)
        
        # 2. Upsert đè lên dòng cùng ngày (cập nhật giá mới là 16000.0)
        save_nav_history(conn, "TEST-FUND", 16000.0, "2026-06-21")
        
        cursor.execute("SELECT COUNT(*) as cnt FROM market_nav_history WHERE fund_name='TEST-FUND'")
        self.assertEqual(cursor.fetchone()['cnt'], 1, "Upsert lỗi, đã tạo ra dòng duplicate")
        
        cursor.execute("SELECT current_nav_price FROM market_nav_history WHERE fund_name='TEST-FUND'")
        self.assertEqual(cursor.fetchone()['current_nav_price'], 16000.0, "Upsert lỗi, không cập nhật giá")
        
        conn.close()

if __name__ == '__main__':
    unittest.main()
