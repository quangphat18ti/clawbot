-- Khoản vay từ gia đình
CREATE TABLE IF NOT EXISTS leverage_loans (
    loan_id INTEGER PRIMARY KEY AUTOINCREMENT,
    lender_name VARCHAR(50) DEFAULT 'Ba Me',
    principal_amount DECIMAL(15, 2) NOT NULL,
    interest_rate_annual DECIMAL(4, 2) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    accumulated_interest DECIMAL(15, 2) DEFAULT 0.00,
    -- Ngưỡng circuit breaker tính ĐỘNG theo % sụt giảm, không hard-code số tuyệt đối
    circuit_breaker_drawdown_pct DECIMAL(4, 2) DEFAULT 50.00
);

-- Danh mục tài sản đang nắm giữ
CREATE TABLE IF NOT EXISTS investment_portfolio (
    asset_id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_class VARCHAR(30) NOT NULL,        -- 'Tien gui', 'Trai phieu', 'Co phieu'
    fund_name VARCHAR(20) NOT NULL,          -- 'DCDS', 'SSI-SCA', 'TOPI_F12'
    platform_name VARCHAR(30) NOT NULL,      -- 'DragonX', 'FMarket', 'Topi'
    layer_type VARCHAR(15) CHECK(layer_type IN ('BASE', 'BUFFER', 'GROWTH')),
    total_shares DECIMAL(15, 4) NOT NULL,
    avg_buy_price DECIMAL(15, 2) NOT NULL,
    target_allocation_pct DECIMAL(5, 2) NOT NULL,
    -- nguồn dữ liệu xác định ở Giai đoạn 0 của HLD
    nav_source_type VARCHAR(15) CHECK(nav_source_type IN ('API', 'SCRAPE_HTML', 'MANUAL')) NOT NULL,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(fund_name, platform_name)
);

-- Lịch sử NAV thu thập được
CREATE TABLE IF NOT EXISTS market_nav_history (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    fund_name VARCHAR(20) NOT NULL,
    current_nav_price DECIMAL(15, 2) NOT NULL,
    trading_date DATE NOT NULL,
    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (fund_name) REFERENCES investment_portfolio(fund_name),
    UNIQUE(fund_name, trading_date)
);

-- MỚI: lịch sử nạp/rút tiền — cần thiết để tính XIRR thay vì CAGR đơn giản
CREATE TABLE IF NOT EXISTS contribution_history (
    contribution_id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id INTEGER NOT NULL,
    amount DECIMAL(15, 2) NOT NULL,          -- dương = nạp, âm = rút
    contribution_date DATE NOT NULL,
    note VARCHAR(100),
    FOREIGN KEY (asset_id) REFERENCES investment_portfolio(asset_id)
);

-- MỚI: liên kết buffer asset nào tài trợ cho nghĩa vụ lãi của khoản vay nào
CREATE TABLE IF NOT EXISTS loan_buffer_link (
    link_id INTEGER PRIMARY KEY AUTOINCREMENT,
    loan_id INTEGER NOT NULL,
    asset_id INTEGER NOT NULL,
    FOREIGN KEY (loan_id) REFERENCES leverage_loans(loan_id),
    FOREIGN KEY (asset_id) REFERENCES investment_portfolio(asset_id)
);

CREATE INDEX IF NOT EXISTS idx_nav_history_fund_date ON market_nav_history(fund_name, trading_date);
CREATE INDEX IF NOT EXISTS idx_contribution_asset ON contribution_history(asset_id);
