# Clawbot - Kế hoạch phát triển (Implementation Plan)

Dưới đây là tiến trình phát triển dự án Clawbot theo lộ trình đã được định nghĩa trong tài liệu High-Level Design (HLD).

## Giai đoạn 0 — Spike xác minh khả năng lấy dữ liệu

- [x] Thử nghiệm lấy NAV qua API public của FMarket.
- [x] Đánh giá khả năng cào HTML hoặc nhập tay cho các quỹ.
- [x] Tổng hợp kết quả phân loại `nav_source_type` (`API`, `MANUAL`) vào `docs/data_source_findings.md`.

## Giai đoạn 1 — Database & seed dữ liệu thật

- [x] Thiết kế Database Schema SQLite (`clawbot/db/schema.sql`).
- [x] Viết wrapper kết nối Database (`clawbot/db/connection.py`).
- [x] Tạo script seed dữ liệu danh mục hiện tại (`clawbot/db/seed.py`).
- [x] Viết Unit test đảm bảo các câu lệnh Database thực thi chính xác.

## Giai đoạn 2 — Scraper Module

- [x] Xây dựng class/interface `NavSourceAdapter` chuẩn (`clawbot/scraper/base.py`).
- [x] Viết `FMarketAdapter` gọi API FMarket, fetch NAV, lưu JSON cache (`clawbot/scraper/fmarket_adapter.py`).
- [x] Viết `runner.py` quét toàn bộ `investment_portfolio`, lấy NAV mới và Upsert vào `market_nav_history`.

## Giai đoạn 3 — Computation Layer (Sắp tới)

- [ ] Tính toán PnL, định giá giá trị thực tế của mỗi tài sản (số lượng x giá NAV).
- [ ] Phân tích độ lệch phân bổ (deviation) so với target allocation.
- [ ] Xây dựng module **Circuit Breaker** tính toán động phần trăm sụt giảm của growth layer so với nguyên gốc khoản vay đòn bẩy.
- [ ] Tích hợp tính năng XIRR để tính hiệu suất chính xác dựa trên lịch sử dòng tiền nạp/rút (`contribution_history`).

## Giai đoạn 4 — Exporter Layer

- [ ] Obsidian Exporter: Xây dựng hàm đọc template, sinh chuỗi Markdown và xuất thẳng báo cáo định kỳ ra file YYYY-MM.md trong vault Obsidian.
- [x] Telegram Bot: Đã cài đặt Long-polling bot qua Telegram Bot API, tích hợp bảo mật qua Chat ID cá nhân. Đã hỗ trợ các lệnh: `/status` (xem trạng thái danh mục) và `/scrape` (cào dữ liệu thủ công). Tính năng tự động cảnh báo lúc 17:30 sẽ hoàn thiện sau khi làm xong Giai đoạn 3 (Computation Layer).
