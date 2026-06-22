# Clawbot - Kế hoạch phát triển (Implementation Plan)

Tài liệu này đóng vai trò như một la bàn (Compass) giúp hệ thống và người dùng luôn đồng bộ về **Những gì đã hoàn thành**, **Những gì đang triển khai**, và **Những gì cần làm tiếp theo**.

---

## ✅ Giai đoạn 0 — Spike xác minh khả năng lấy dữ liệu

- [x] Thử nghiệm lấy NAV qua API public của FMarket.
- [x] Đánh giá khả năng cào HTML hoặc nhập tay cho các quỹ.
- [x] Tổng hợp kết quả phân loại `nav_source_type` vào `docs/data_source_findings.md`.

## ✅ Giai đoạn 1 — Database & seed dữ liệu thật

- [x] Thiết kế Database Schema SQLite (`clawbot/db/schema.sql`).
- [x] Viết wrapper kết nối Database (`clawbot/db/connection.py`).
- [x] Tạo script seed dữ liệu danh mục hiện tại (`clawbot/db/seed.py`).
- [x] Viết Unit test đảm bảo các lệnh truy vấn an toàn.

## ✅ Giai đoạn 2 — Scraper Module

- [x] Xây dựng class `NavSourceAdapter` chuẩn (`clawbot/scraper/base.py`).
- [x] Viết `FMarketAdapter` gọi API FMarket, fetch NAV tự động.
- [x] Viết `runner.py` quét toàn bộ `investment_portfolio` và Upsert vào `market_nav_history`.

---

## 🚀 ĐANG TRIỂN KHAI: Giai đoạn 4 — Exporter Layer & Quản lý danh mục cơ bản

- [x] **Telegram Bot (Phần 1 - Core):** Thiết lập Long-polling bot, phân quyền bảo mật bằng Chat ID. Cấu hình Logging (giống zerolog).
- [x] **Telegram Bot (Phần 2 - Lệnh cơ bản):** Đã xây dựng lệnh `/status` (xem định giá NAV) và `/scrape` (quét thủ công).
- [ ] **Telegram Bot (Phần 3 - Lệnh nhập liệu):** Sẽ làm thêm các lệnh `/buy`, `/import` theo như phân tích BA.
- [ ] **Obsidian Exporter:** Xây dựng script xuất báo cáo tháng ra file `YYYY-MM.md` trong vault Obsidian.

---

## 🔜 SẮP TỚI: Giai đoạn 3 — Computation Layer & Xử lý nghiệp vụ

_(Lưu ý: Giai đoạn này tập trung vào số liệu thực tế thay vì giao diện)_

- [ ] Tính toán PnL, định giá giá trị thực tế của mỗi tài sản.
- [ ] **Xử lý tài sản tĩnh (Topi):** Chạy cronjob tự động cộng lãi (Accrued Interest) mỗi ngày cho các khoản vay/gửi Topi 3M, 6M.
- [ ] Phân tích độ lệch phân bổ (deviation) so với target allocation.
- [ ] Xây dựng module **Circuit Breaker** tính toán độ sụt giảm của Growth layer so với đòn bẩy.
- [ ] Tích hợp tính năng XIRR để tính hiệu suất dòng tiền.

---

## 🔮 TƯƠNG LAI: Giai đoạn 5 — Realtime Estimator & Visual Dashboard

_(Giai đoạn mở rộng phát sinh từ phân tích BA nhằm mang lại Killer Feature)_

- [x] **Web Dashboard (POC):** Dựng thành công Web Dashboard bằng Streamlit (`dashboard.py`) + Cloudflare Quick Tunnel.
- [ ] **Dashboard Automation:** Viết script `start_dashboard.py` tự động chạy ngầm Streamlit + Cloudflared, bắt link HTTPS và gửi tự động qua Telegram mỗi khi bật hệ thống.
- [ ] **Security:** Cài đặt mật khẩu bảo mật (Auth) cho giao diện Web Streamlit.
- [ ] **NAV Realtime Estimator:** Viết script cào dữ liệu Top 10 Holdings của quỹ và kéo API chứng khoán (như TCBS) để ước tính % thay đổi NAV ngay trong phiên giao dịch. Gửi cảnh báo Telegram lúc 14h00.
