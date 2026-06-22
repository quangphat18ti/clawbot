# Clawbot — Low-Level Design (LLD)

**Phiên bản:** 1.0 **Ngày:** 21/06/2026 **Phạm vi:** Thiết kế chi tiết schema, module, và logic triển khai. Tài liệu này cụ thể hóa các thành phần đã nêu trong High-Level Design.

---

## 1. Cấu trúc thư mục dự án

```
clawbot/
├── clawbot/
│   ├── __init__.py
│   ├── config.py              # đọc .env, không hard-code secrets
│   ├── db/
│   │   ├── schema.sql
│   │   ├── connection.py      # mở SQLite + SQLCipher passphrase
│   │   └── seed.py
│   ├── scraper/
│   │   ├── base.py            # interface chung cho mọi adapter
│   │   ├── fmarket_adapter.py
│   │   ├── vcbf_adapter.py
│   │   ├── manual_adapter.py  # cho tiền gửi kỳ hạn, không có nguồn scrape
│   │   └── runner.py          # vòng lặp gọi từng adapter, log lỗi
│   ├── analytics/
│   │   ├── valuation.py       # asset value, class %, deviation
│   │   ├── circuit_breaker.py
│   │   └── performance.py     # CAGR / XIRR
│   └── exporter/
│       ├── obsidian.py
│       └── telegram_bot.py
├── tests/
├── .env.example
└── crontab.txt
```

## 2. Database Schema chi tiết (SQLite)

Schema dưới đây bổ sung 2 bảng so với bản nháp ban đầu: `contribution_history` (để tính XIRR chính xác khi có nhiều đợt nạp tiền khác thời điểm) và `loan_buffer_link` (model hóa rõ buffer asset nào đang tài trợ cho khoản vay nào, thay vì chỉ mô tả bằng lời).

```sql
-- Khoản vay từ gia đình
CREATE TABLE leverage_loans (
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
CREATE TABLE investment_portfolio (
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
CREATE TABLE market_nav_history (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    fund_name VARCHAR(20) NOT NULL,
    current_nav_price DECIMAL(15, 2) NOT NULL,
    trading_date DATE NOT NULL,
    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (fund_name) REFERENCES investment_portfolio(fund_name)
);

-- MỚI: lịch sử nạp/rút tiền — cần thiết để tính XIRR thay vì CAGR đơn giản
CREATE TABLE contribution_history (
    contribution_id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id INTEGER NOT NULL,
    amount DECIMAL(15, 2) NOT NULL,          -- dương = nạp, âm = rút
    contribution_date DATE NOT NULL,
    note VARCHAR(100),
    FOREIGN KEY (asset_id) REFERENCES investment_portfolio(asset_id)
);

-- MỚI: liên kết buffer asset nào tài trợ cho nghĩa vụ lãi của khoản vay nào
CREATE TABLE loan_buffer_link (
    link_id INTEGER PRIMARY KEY AUTOINCREMENT,
    loan_id INTEGER NOT NULL,
    asset_id INTEGER NOT NULL,
    FOREIGN KEY (loan_id) REFERENCES leverage_loans(loan_id),
    FOREIGN KEY (asset_id) REFERENCES investment_portfolio(asset_id)
);

CREATE INDEX idx_nav_history_fund_date ON market_nav_history(fund_name, trading_date);
CREATE INDEX idx_contribution_asset ON contribution_history(asset_id);
```

## 3. Module: Scraper

### 3.1 Interface chung (adapter pattern)

Mỗi nguồn dữ liệu là một adapter tuân theo cùng interface, để Runner không cần biết chi tiết từng nguồn:

```python
class NavSourceAdapter(ABC):
    @abstractmethod
    def fetch(self, fund_name: str) -> NavResult:
        """Trả về NavResult(price, trading_date) hoặc raise NavFetchError."""
```

### 3.2 Phân loại nguồn theo kết quả spike (Giai đoạn 0 của HLD)

| Loại nguồn        | Cách triển khai                                                                      | Ví dụ sản phẩm                                                                          |
|-------------------|--------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|
| API công khai     | Gọi trực tiếp endpoint kiểu FMarket public API (như cách thư viện vnstock đang dùng) | Các quỹ niêm yết trên FMarket: VESAF, DCDS, SSI-SCA...                                  |
| Scrape HTML       | `requests` + `BeautifulSoup` hoặc `playwright` nếu trang render bằng JS              | Sản phẩm không có API công khai, ví dụ một số quỹ VCBF nếu không xuất hiện trên FMarket |
| Nhập tay (MANUAL) | Không scrape — tính theo công thức lãi suất hợp đồng đã biết trước                   | Tiền gửi tiết kiệm kỳ hạn, VNDBF nếu là sản phẩm tiền gửi thuần                         |

`nav_source_type` trong bảng `investment_portfolio` quyết định Runner sẽ gọi adapter nào cho từng `fund_name`.

### 3.3 Runner — xử lý lỗi & staleness

```python
def run_daily_scrape():
    for asset in get_all_assets_requiring_scrape():
        try:
            result = get_adapter(asset.nav_source_type).fetch(asset.fund_name)
            if is_stale(result, max_age_days=3):
                log_warning(f"{asset.fund_name}: dữ liệu cũ hơn 3 ngày")
            save_nav_history(asset.fund_name, result)
        except NavFetchError as e:
            log_error(f"{asset.fund_name}: lỗi lấy NAV — {e}")
            # KHÔNG để một nguồn lỗi làm hỏng toàn bộ batch
            continue
    notify_if_any_source_failed()
```

Nguyên tắc: một nguồn lỗi không được làm dừng toàn bộ tiến trình; Computation Layer ở bước sau cần biết tài sản nào đang dùng giá cũ (stale) để không tính sai circuit breaker.

## 4. Module: Analytics

### 4.1 Công thức định giá (giữ nguyên từ spec gốc)

```
Asset Current Value = total_shares × current_nav_price
Actual Class % = Σ(Value of Assets in Class) / Total Portfolio Value × 100%
Deviation % = Actual Class % − Target Allocation %
```

### 4.2 Circuit breaker — tính động thay vì hard-code

```python
def check_circuit_breaker(loan: Loan, current_growth_layer_value: Decimal) -> bool:
    drawdown_threshold = loan.principal_amount * (1 - loan.circuit_breaker_drawdown_pct / 100)
    # Ví dụ: principal 200tr, drawdown_pct 50% → threshold = 100tr
    return current_growth_layer_value <= drawdown_threshold
```

Khi `True`, Exporter Layer gửi cảnh báo khẩn ngay lập tức (không đợi đến 17:30 ICT), bất kể trạng thái report định kỳ.

### 4.3 Hiệu suất — XIRR thay vì CAGR đơn giản

Vì growth layer được nạp dần qua nhiều thời điểm (không phải lump-sum một lần), CAGR đơn giản sẽ sai lệch. Dùng `contribution_history` để tính XIRR:

```python
def calculate_xirr(asset_id: int, current_value: Decimal) -> float:
    cashflows = get_contribution_history(asset_id)  # [(date, -amount), ...]
    cashflows.append((today(), current_value))       # giá trị hiện tại = dòng tiền dương cuối
    return xirr(cashflows)  # dùng thư viện pyxirr hoặc tự cài Newton-Raphson
```

## 5. Module: Exporter

### 5.1 Obsidian Exporter

Đọc template `_TEMPLATE.md` có sẵn trong vault, điền giá trị tính toán được, ghi ra `Tools/Dữ liệu danh mục/YYYY-MM.md`. Module này nên là pure function nhận `PortfolioSnapshot` và trả về string Markdown — không tự đọc DB, để dễ test.

### 5.2 Telegram Bot (thay cho Instagram Graph API)

Khuyến nghị dùng **long-polling** thay vì webhook để tránh phải mở server public-facing — giữ đúng nguyên tắc "dữ liệu chỉ nằm local" đã nêu trong HLD:

```python
async def handle_command(update: Update):
    if update.message.chat_id != AUTHORIZED_CHAT_ID:
        return  # whitelist 1 chat_id duy nhất, tương đương verify PSID trong spec gốc
    if update.message.text == "/status":
        await update.message.reply_text(generate_status_report())
    elif update.message.text == "/rebalance":
        await update.message.reply_text(generate_rebalance_suggestion())
```

Thông báo định kỳ 17:30 ICT và cảnh báo circuit breaker dùng `bot.send_message()` chủ động, không phụ thuộc vào việc người dùng có đang chat hay không.

## 6. Bảo mật & quản lý khóa mã hóa

- Dùng `SQLCipher` (không phải tự mã hóa file SQLite thủ công) — cho phép mở database bằng passphrase, không lưu rõ ràng (plaintext) ở bất kỳ đâu trong code hay file config.
- Passphrase nên được nhập qua biến môi trường tại thời điểm chạy cron (ví dụ inject từ secret manager của OS hoặc keyring), không hard-code trong `.env` nếu threat model bao gồm "máy bị truy cập trái phép".
- Token bot Telegram lưu trong `.env`, file này phải nằm trong `.gitignore`, không commit lên GitLab/GitHub kể cả private repo.

## 7. Lịch chạy (Scheduling)

```
# crontab.txt
0 17 * * * /usr/bin/python3 /path/to/clawbot/scraper/runner.py >> /var/log/clawbot.log 2>&1
30 17 * * * /usr/bin/python3 /path/to/clawbot/exporter/telegram_bot.py --send-daily-report >> /var/log/clawbot.log 2>&1
```

Circuit breaker check chạy ngay trong `runner.py` sau mỗi lần scrape thành công, không đợi lịch 17:30 riêng.

## 8. Kế hoạch kiểm thử (Testing)

- **Unit test Computation Layer:** Đây là phần quan trọng nhất cần test kỹ vì liên quan trực tiếp đến quyết định tài chính — test `check_circuit_breaker` với các giá trị biên (đúng ngưỡng, vừa dưới ngưỡng, vừa trên ngưỡng), test `calculate_xirr` với cashflow đã biết kết quả trước.
- **Integration test Scraper:** Mock response HTTP cho từng adapter, test cả trường hợp lỗi (timeout, response rỗng, NAV null) để đảm bảo Runner không crash toàn bộ batch.
- **Snapshot test Obsidian Exporter:** So sánh output Markdown với một file mẫu đã biết trước, tránh hỏng format khi sửa code sau này.
