# Clawbot Project Overview

**Clawbot** là một hệ thống tự động hóa theo dõi danh mục đầu tư cá nhân, thay thế quy trình cập nhật thủ công bằng một engine tự động. Hệ thống giúp tự lấy giá trị tài sản, tính toán độ lệch phân bổ, cảnh báo khi vượt ngưỡng rủi ro và xuất báo cáo định kỳ.

## 🛠 Tech Stack

- **Ngôn ngữ chính:** Python (phù hợp scraping và tính toán dữ liệu tài chính).
- **Database:** SQLite + SQLCipher (Gọn nhẹ, mã hóa dữ liệu tại chỗ, đảm bảo quyền riêng tư).
- **Bot thông báo:** Telegram Bot API (sử dụng cơ chế long-polling để giữ server local).
- **Lên lịch (Scheduling):** `cron` (chạy script cục bộ).

## 🏗 Kiến trúc 4 Lớp (4-Tier Architecture)

Core engine hoàn toàn độc lập với lớp hiển thị:

1. **Scraper Module (Adapter Pattern):** Chạy lúc 17:00 ICT hàng ngày để thu thập dữ liệu giá/NAV công khai (qua API hoặc cào HTML). Fallback nhập tay cho tài sản không có giá thị trường như tiền gửi.
2. **Data Layer:** Quản lý cấu trúc dữ liệu (`leverage_loans`, `investment_portfolio`, `market_nav_history`, `contribution_history`). Toàn bộ dữ liệu nằm trên máy cá nhân và được mã hóa.
3. **Computation Layer (Pure functions):** Xử lý business logic: tính toán định giá, độ lệch phân bổ (deviation), XIRR (thay vì CAGR), và kiểm tra **Circuit Breaker** (ngưỡng cắt lỗ động dựa trên % sụt giảm của cấu trúc đòn bẩy).
4. **Exporter Layer:** Đẩy dữ liệu ra các định dạng mong muốn:
   - Ghi file `YYYY-MM.md` trực tiếp vào Obsidian Vault.
   - Gửi cảnh báo/báo cáo định kỳ lúc 17:30 ICT qua Telegram Bot.

## 🚀 Trạng thái hiện tại: Giai đoạn 0

Dự án đang ở **Giai đoạn 0 — Spike xác minh khả năng lấy dữ liệu**.

- **Trọng tâm:** Khảo sát rủi ro cao nhất — xác minh xem từng sản phẩm cụ thể trong danh mục (Topi, quỹ VCBF, SSI-SCA, DCDS, v.v.) có thể scrape qua API/HTML hay phải nhập tay.
- Kết quả của giai đoạn này sẽ quyết định việc thiết kế cụ thể các adapter trong Scraper Module ở Giai đoạn 2.

## 💡 Điểm lưu ý (Key Design Decisions)

- **Bảo mật tuyệt đối:** Dữ liệu tài chính không rời khỏi máy tính cá nhân. Việc sử dụng Telegram Bot long-polling loại bỏ nhu cầu mở cổng mạng nội bộ.
- **Circuit Breaker:** Tính toán rủi ro một cách linh động (không hard-code số tiền cụ thể) để đảm bảo an toàn cho khoản vay đòn bẩy từ gia đình.
- **Xử lý lỗi Scraper:** Lỗi từ một nguồn dữ liệu đơn lẻ sẽ không làm hỏng (crash) toàn bộ quá trình cập nhật hàng ngày.
