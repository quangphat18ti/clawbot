# Clawbot — High-Level Design (HLD)

**Phiên bản:** 1.0 **Ngày:** 21/06/2026 **Phạm vi:** Thiết kế tổng thể hệ thống tự động hóa theo dõi danh mục đầu tư cá nhân

---

## 1. Mục tiêu hệ thống

Clawbot thay thế quy trình thủ công hiện tại (copy template Markdown, tự nhập giá trị từng tài sản mỗi tháng trong Obsidian) bằng một engine tự động: tự lấy giá trị tài sản, tự tính toán độ lệch phân bổ, tự cảnh báo khi vượt ngưỡng rủi ro, và tự xuất kết quả ra các lớp hiển thị khác nhau.

Nguyên tắc thiết kế cốt lõi: **engine độc lập với giao diện**. Obsidian, Telegram/Instagram, hay một WebApp sau này chỉ là lớp hiển thị (presentation layer) gắn vào cùng một core engine — không lớp nào được phép chứa business logic.

## 2. Bối cảnh bài toán

Danh mục đang được quản lý rải rác trên 4 nền tảng (Topi, FMarket, DragonX, VinaCapitalMio), tổng tài sản nền khoảng 135,131,000 VND, cộng thêm một cấu trúc đòn bẩy gia đình: 250,000,000 VND vốn (150 triệu tự có + 100 triệu vay từ ba mẹ), chia thành buffer layer (50 triệu, tài trợ lãi vay) và growth layer (200 triệu, đầu tư cổ phiếu/quỹ mở, kỳ vọng CAGR 15%/5 năm).

Vì khoản vay có chủ nợ là người thân, hệ thống cần một cơ chế giám sát rủi ro chặt — circuit breaker — kích hoạt cảnh báo khẩn khi growth layer giảm 50% giá trị, để bảo toàn phần gốc 100 triệu phải hoàn trả ba mẹ.

## 3. Kiến trúc tổng thể

```
                    ┌─────────────────────────────┐
                    │   NGUỒN DỮ LIỆU CÔNG KHAI    │
                    │  (NAV quỹ mở, lãi suất tiết   │
                    │   kiệm niêm yết công khai)    │
                    └───────────────┬───────────────┘
                                    │  Scraper Module (chạy 17:00 ICT)
                                    ▼
        ┌───────────────────────────────────────────────────┐
        │                  CLAWBOT CORE ENGINE                │
        │                                                     │
        │   ┌─────────────┐   ┌──────────────┐   ┌─────────┐ │
        │   │  Data Layer  │──▶│ Computation   │──▶│ Exporter│ │
        │   │  (SQLite,    │   │ Layer (PnL,   │   │  Layer  │ │
        │   │  encrypted)  │   │ deviation,    │   │         │ │
        │   │              │   │ circuit       │   │         │ │
        │   │              │   │ breaker)      │   │         │ │
        │   └─────────────┘   └──────────────┘   └────┬────┘ │
        └─────────────────────────────────────────────┼──────┘
                                                        │
                    ┌───────────────────────────────────┼───────────────────────┐
                    ▼                                   ▼                       ▼
        ┌────────────────────┐          ┌─────────────────────────┐  ┌──────────────────┐
        │ Obsidian Exporter   │          │  Telegram/Instagram Bot  │  │ Future Web/App   │
        │ (ghi YYYY-MM.md)    │          │  (cảnh báo 17:30 ICT)    │  │ Gateway (REST)   │
        └────────────────────┘          └─────────────────────────┘  └──────────────────┘
```

Bốn thành phần chính: **Scraper Module** (lấy dữ liệu thị trường công khai, không đăng nhập tài khoản thật), **Data Layer** (SQLite mã hóa, lưu số liệu sở hữu cá nhân — không bao giờ rời máy của người dùng), **Computation Layer** (thuần hàm tính toán, không phụ thuộc nguồn dữ liệu hay nơi xuất kết quả), và **Exporter Layer** (nhiều đầu ra độc lập, có thể bật/tắt riêng lẻ).

## 4. Luồng dữ liệu

1. 17:00 ICT hằng ngày: Scraper chạy theo lịch (cron), lấy NAV/giá trị mới nhất cho từng sản phẩm có nguồn công khai, ghi vào `market_nav_history`.
2. Computation Layer đọc `total_shares` (cố định, nhập tay khi có giao dịch) nhân với giá mới nhất, tính giá trị từng tài sản, gộp theo asset class, so với target allocation để ra độ lệch (deviation).
3. Computation Layer kiểm tra điều kiện circuit breaker dựa trên tổng giá trị growth layer hiện tại so với nguyên gốc khoản vay.
4. Exporter Layer được gọi: ghi file Markdown vào Obsidian vault, và nếu có điều kiện cảnh báo hoặc đến giờ báo cáo định kỳ (17:30 ICT) thì gửi qua bot.

## 5. Mô hình nghiệp vụ (mức khái niệm)

- **Phân bổ tài sản mục tiêu:** Tiền gửi 35%, Trái phiếu 15%, Cổ phiếu 50%, Vàng/Crypto 0%. Đây là baseline cho phần tài sản nền (135 triệu), tách biệt với phần đòn bẩy.
- **Cấu trúc đòn bẩy hai lớp:** Buffer layer (20% vốn vay) đảm bảo dòng tiền trả lãi hằng năm không phụ thuộc vào việc bán cổ phiếu lúc thị trường xấu. Growth layer (80% vốn vay) chịu toàn bộ biến động thị trường.
- **Circuit breaker:** Ngưỡng cảnh báo không nên hard-code theo số tuyệt đối (200 triệu → 100 triệu) mà nên tính động theo phần trăm sụt giảm so với nguyên gốc khoản vay đang active trong `leverage_loans`, để hệ thống vẫn đúng khi có khoản vay mới trong tương lai.

## 6. Lựa chọn công nghệ & lý do

| Thành phần           | Công nghệ                                               | Lý do                                                                                                                                                                                                    |
| -------------------- | ------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Ngôn ngữ chính       | Python                                                  | Hệ sinh thái scraping (`requests`, `playwright`) và thư viện dữ liệu tài chính Việt Nam (kiểu vnstock) mạnh hơn Go ở mảng này; ưu tiên iterate nhanh cho một cron job cá nhân hơn là hiệu năng thuần túy |
| Database             | SQLite + SQLCipher                                      | Gọn nhẹ, không cần server riêng, hỗ trợ mã hóa at-rest có passphrase thật (khác với mã hóa "trang trí")                                                                                                  |
| Scraper nguồn quỹ mở | API công khai dạng FMarket (qua thư viện kiểu vnstock)  | Tránh tự dựng scraper HTML dễ vỡ khi nguồn đã có API ổn định hơn                                                                                                                                         |
| Bot thông báo        | Telegram Bot API (khuyến nghị thay Instagram Graph API) | Không cần App Review / Business Verification của Meta; setup trong vài phút; phù hợp một bot dùng cá nhân                                                                                                |
| Lịch chạy            | cron (local) hoặc systemd timer                         | Đơn giản, không cần thêm hạ tầng orchestration cho quy mô 1 người dùng                                                                                                                                   |

## 7. Lộ trình triển khai theo giai đoạn

**Giai đoạn 0 — Spike xác minh khả năng lấy dữ liệu (rủi ro cao nhất, làm trước tiên):** Với từng sản phẩm trong danh mục (DCDE, VCBF-BCF, SSI-SCA, DCDS, VCBF-MGF, VESAF, VCBF-TBF, VNDBF, tiền gửi Topi...), xác minh thực tế: có API công khai? Chỉ scrape được HTML? Hay không có nguồn nào, phải nhập tay (trường hợp tiền gửi có kỳ hạn cố định)? Kết quả này quyết định thiết kế scraper ở giai đoạn 2.

**Giai đoạn 1 — Database & seed dữ liệu thật:** Dựng schema (chi tiết ở tài liệu Low-Level Design), nhập dữ liệu sở hữu hiện tại.

**Giai đoạn 2 — Scraper Module:** Build adapter riêng cho từng nguồn dữ liệu xác định ở Giai đoạn 0, có cơ chế fallback khi nguồn lỗi hoặc dữ liệu cũ (staleness check).

**Giai đoạn 3 — Computation Layer:** PnL, độ lệch phân bổ, circuit breaker tính động, có thể bổ sung XIRR cho chính xác hơn CAGR đơn giản khi có nhiều đợt nạp tiền.

**Giai đoạn 4 — Exporter Layer:** Làm Obsidian sync trước (không phụ thuộc bên thứ ba, dễ kiểm thử), Telegram bot sau.

## 8. Rủi ro & các điểm cần xác nhận trước khi triển khai

- **Khả năng scrape:** Không phải mọi sản phẩm đều có nguồn dữ liệu công khai để tự động hóa — cần chấp nhận một phần nhập tay (đặc biệt tiền gửi kỳ hạn, vốn không có "giá thị trường").
- **Mâu thuẫn riêng tư cục bộ vs. bot nhận lệnh:** Nếu bot cần _nhận_ lệnh (`/status`, `/rebalance`) qua webhook, cần một server public-facing — điều này mâu thuẫn với mục tiêu "100% dữ liệu chỉ nằm local". Khuyến nghị: dùng long-polling (Telegram hỗ trợ tốt) thay vì webhook, để bot vẫn chạy được từ máy cá nhân không cần mở cổng vào.
- **Quản lý khóa mã hóa:** "AES-256 encrypted" chỉ có ý nghĩa bảo vệ thật nếu khóa không nằm cùng chỗ với database — cần xác định rõ threat model (chống mất máy? chống rò rỉ khi backup cloud?) trước khi chọn cách lưu khóa.
- **ToS của các nền tảng:** Việc scrape dữ liệu công khai (kể cả khi không đăng nhập) nên được đối chiếu với điều khoản sử dụng của từng nền tảng trước khi chạy tự động dài hạn — đây là lưu ý thực tế, không phải tư vấn pháp lý.

## 9. Ngoài phạm vi (giai đoạn này)

WebApp/Mobile App gateway, rebalancing tự động (chỉ cảnh báo, không tự đặt lệnh), hỗ trợ đa người dùng, hỗ trợ đa loại tiền tệ ngoài VND.
