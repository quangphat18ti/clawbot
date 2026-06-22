# Hướng dẫn Triển khai Clawbot (Deployment & Orchestration)

Tài liệu này hướng dẫn cách chạy toàn bộ hệ thống Clawbot (Database, Bot Telegram, Web Dashboard) bằng các công cụ tự động hóa. Hệ thống hỗ trợ 2 môi trường: **Dev (Chạy trực tiếp trên máy Mac)** và **Production (Chạy ngầm trong Docker)**.

---

## Kiến trúc Triển khai

Clawbot bao gồm 2 tiến trình (Services) chạy song song:

1. **Telegram Bot (`telegram_bot.py`)**: Lắng nghe và phản hồi tin nhắn từ Telegram.
2. **Web Dashboard (`start_dashboard.py`)**: Bật Streamlit Server, mở đường hầm Cloudflare, lấy URL và tự động gửi vào Telegram.

Cả 2 dịch vụ này đều sử dụng chung một cơ sở dữ liệu SQLite nằm tại `data/clawbot.db`.

---

## 🚀 Cách 1: Triển khai bằng Management Script (Môi trường Dev)

Chúng tôi đã viết sẵn một Bash Script tên là `script/run.sh` giúp bạn quản lý toàn bộ hệ thống mà không cần nhớ các lệnh dài dòng.

Mở Terminal tại thư mục gốc của dự án và chạy:

```bash
# Chạy đồng thời cả Bot và Web Dashboard (Khuyên dùng khi Dev)
./script/run.sh dev

# Chỉ chạy Telegram Bot
./script/run.sh bot

# Chỉ chạy Web Dashboard (và lấy link Cloudflare)
./script/run.sh dashboard
```

_Lưu ý: Bạn ấn `Ctrl + C` để thoát và script sẽ tự động dọn dẹp tắt hết các tiến trình ngầm._

---

## 🐳 Cách 2: Triển khai bằng Docker (Môi trường Production)

Để Clawbot chạy ổn định 24/7 (kể cả khi bạn tắt cửa sổ Terminal) mà không sợ lỗi môi trường Python, bạn nên dùng **Docker Compose**. Docker sẽ đóng gói tất cả mọi thứ (bao gồm cả thư viện Python và `cloudflared`) vào một container biệt lập.

### Yêu cầu

Đảm bảo máy Mac của bạn đã cài đặt [Docker Desktop](https://www.docker.com/products/docker-desktop/).

### Khởi chạy

Chỉ với 1 lệnh duy nhất thông qua Management Script:

```bash
./script/run.sh docker
```

_(Lệnh này tương đương với `docker-compose up --build -d`)_

Docker sẽ tự động tải image, cài đặt thư viện và khởi động ngầm 2 service. Điện thoại của bạn sẽ nhận được tin nhắn báo Link Dashboard ngay sau đó!

### Quản lý Docker

Xem toàn bộ log thời gian thực của cả Bot và Dashboard:

```bash
./script/run.sh logs
```

Dừng toàn bộ hệ thống Docker:

```bash
./script/run.sh stop
```

---

## 📝 Lưu ý về Database

Trong `docker-compose.yml`, thư mục `data/` của máy Mac được mount trực tiếp vào `/app/data/` bên trong Docker. Điều này đảm bảo rằng:

- DB của bạn không bao giờ bị mất khi Container khởi động lại.
- Bạn có thể xem và chỉnh sửa file SQLite trên máy Mac, và Docker sẽ nhận được ngay lập tức.
