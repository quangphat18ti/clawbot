import sys
import os

# Đảm bảo Python có thể tìm thấy module clawbot
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from clawbot.db.seed import seed_data
from clawbot.scraper.runner import run_daily_scrape

def main():
    print("--- Bước 1. Khởi tạo và Seed dữ liệu mẫu vào Database ---")
    seed_data()
    
    print("\n--- Bước 2. Chạy Scraper Runner để quét và Upsert dữ liệu ---")
    run_daily_scrape()
            
if __name__ == "__main__":
    main()
