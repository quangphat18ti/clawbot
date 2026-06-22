# Clawbot 🤖

**Clawbot** là một công cụ (engine) tự động hóa theo dõi danh mục đầu tư cá nhân hoàn toàn độc lập, chạy nội bộ (100% local) trên máy tính người dùng.

Mục tiêu cốt lõi của Clawbot là lấy dữ liệu thị trường định kỳ, định giá tài sản, kiểm tra ngưỡng cảnh báo rủi ro (Circuit Breaker) để bảo vệ các khoản vay đòn bẩy gia đình, sau đó xuất báo cáo ra các nền tảng khác nhau (Obsidian, Telegram).

## 🛠 Công nghệ sử dụng

- **Ngôn ngữ:** Python 3
- **Database:** SQLite (Hỗ trợ cấu trúc lưu trữ nhẹ nhàng vào một file vật lý `clawbot.db`)
- **Kiến trúc:** 4 Tier Architecture (Scraper Layer, Data Layer, Computation Layer, Exporter Layer)

## 📂 Cấu trúc dự án

```text
clawbot/
├── clawbot/
│   ├── db/
│   │   ├── connection.py    # Xử lý kết nối và tạo schema SQLite
│   │   ├── schema.sql       # Chứa định nghĩa các bảng
│   │   └── seed.py          # Script chèn danh mục quỹ mẫu ban đầu
│   └── scraper/
│       ├── base.py          # Base interface cho các Scraper Adapter
│       ├── fmarket_adapter.py # Adapter lấy dữ liệu quỹ từ FMarket API
│       └── runner.py        # Logic quét tất cả quỹ trong DB và Upsert dữ liệu mới
├── data/                    # Thư mục tự sinh chứa file DB (clawbot.db) và JSON cache
├── docs/                    # Tài liệu kiến trúc HLD, LLD, spike findings
├── tests/                   # Thư mục chứa Unit Tests
├── CLAUDE.md                # Tóm tắt dự án dành cho quá trình sử dụng LLM
├── PLAN.md                  # Lộ trình & Tiến độ các task dự án
└── main.py                  # Script gốc chạy Pipeline toàn dự án
```

## 🚀 Hướng dẫn chạy thử nghiệm

Dự án hiện tại chỉ sử dụng các module tiêu chuẩn (built-in) của Python nên không cần cài đặt thêm thư viện qua `pip`.

### 1. Chạy pipeline lấy dữ liệu (Scraper)

Lệnh dưới đây sẽ thực hiện 2 việc:

1. Khởi tạo cấu trúc Database (nếu chưa có) và nạp dữ liệu mẫu (seed data).
2. Gọi API thông qua `FMarketAdapter` để lấy giá NAV mới nhất của các quỹ mở, suau đó lưu (Upsert) lịch sử vào Database.

```bash
python3 main.py
```

### 2. Chạy bộ kiểm thử (Unit Tests)

Dự án được bao phủ bằng bộ Unit test để đảm bảo an toàn cho cấu trúc Database và kết nối Adapter.

```bash
python3 -m unittest discover tests
```

### 3. Chạy Telegram Bot (Giám sát qua điện thoại)

Clawbot tích hợp sẵn một bot Telegram để bạn nhận báo cáo và ra lệnh cào dữ liệu từ xa mà không cần động vào server.

1. **Cấu hình**: Copy file `.env.example` thành `.env` và điền `TELEGRAM_BOT_TOKEN` (từ @BotFather) cùng `AUTHORIZED_CHAT_ID` (để bảo mật chỉ bạn mới dùng được).
2. **Kích hoạt môi trường**: `source .venv/bin/activate`
3. **Chạy bot**: `python3 clawbot/exporter/telegram_bot.py`
4. **Trải nghiệm**: Lên Telegram gõ lệnh `/status` để xem định giá NAV, hoặc `/scrape` để quét dữ liệu tức thì.

### 4. Bật Web Dashboard (Giao diện đẹp, Realtime)

Clawbot tích hợp sẵn một Dashboard tự động đẩy lên Internet để bạn có thể xem trên điện thoại bất cứ lúc nào qua một đường link bảo mật.

1. Chạy lệnh tự động hóa: `python3 clawbot/exporter/start_dashboard.py`
2. Hệ thống sẽ **tự động bật Web**, **mở đường hầm Cloudflare**, lấy đường link HTTPS và gửi thẳng vào ứng dụng **Telegram** của bạn.
3. Khi không dùng nữa, quay lại Terminal ấn `Ctrl + C`, mọi thứ sẽ được dọn dẹp tắt ngầm an toàn và bot sẽ nhắn tin báo "Dashboard Offline".

## 📝 Cơ chế Database Upsert

Khi chạy `python3 main.py` lặp lại nhiều lần trong cùng 1 ngày, dữ liệu NAV sẽ không bị lưu trùng lặp. Hệ thống sử dụng cơ chế `ON CONFLICT DO UPDATE` của SQLite để tự động cập nhật giá mới nhất và thời gian quét cuối cùng, tránh tình trạng duplicate bản ghi lịch sử.
