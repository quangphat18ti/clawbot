from clawbot.db.connection import get_connection, init_db

def seed_data():
    """Tạo mới cấu trúc DB và đưa vào danh sách các quỹ mẫu."""
    init_db()
    conn = get_connection()
    cursor = conn.cursor()
    
    # Xóa dữ liệu cũ nếu chạy lại seed
    cursor.execute("DELETE FROM investment_portfolio")
    
    # Thêm các quỹ vào bảng investment_portfolio
    # Thông số mẫu (total_shares, avg_buy_price) sẽ cần cập nhật thật sau khi hệ thống hoạt động
    funds = [
        ('Co phieu', 'DCDE', 'FMarket', 'GROWTH', 1000.0, 20000.0, 10.0, 'API'),
        ('Co phieu', 'SSI-SCA', 'FMarket', 'GROWTH', 1000.0, 30000.0, 10.0, 'API'),
        ('Co phieu', 'VCBF-BCF', 'FMarket', 'GROWTH', 1000.0, 30000.0, 10.0, 'API'),
        ('Co phieu', 'VESAF', 'FMarket', 'GROWTH', 1000.0, 25000.0, 10.0, 'API'),
        ('Co phieu', 'DCDS', 'FMarket', 'GROWTH', 1000.0, 80000.0, 10.0, 'API'),
        ('Co phieu', 'VCBF-MGF', 'FMarket', 'GROWTH', 1000.0, 10000.0, 10.0, 'API'),
        ('Trai phieu', 'VCBF-TBF', 'FMarket', 'BUFFER', 1000.0, 35000.0, 15.0, 'API'),
        ('Tien gui', 'VNDBF', 'FMarket', 'BASE', 1000.0, 15000.0, 15.0, 'API'),
        ('Tien gui', 'Topi_12T', 'Topi', 'BASE', 1.0, 50000000.0, 10.0, 'MANUAL'),
    ]
    
    cursor.executemany("""
        INSERT INTO investment_portfolio (
            asset_class, fund_name, platform_name, layer_type, 
            total_shares, avg_buy_price, target_allocation_pct, nav_source_type
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, funds)
    
    conn.commit()
    conn.close()
    print("✅ Đã khởi tạo cấu trúc Database và chèn dữ liệu mẫu vào investment_portfolio thành công.")

if __name__ == "__main__":
    seed_data()
