# Sử dụng image Python gọn nhẹ
FROM python:3.11-slim

# Thiết lập thư mục làm việc trong container
WORKDIR /app

# Đặt biến môi trường
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Cài đặt các công cụ cần thiết và binary Cloudflared
RUN apt-get update && apt-get install -y wget curl sqlite3 && \
    ARCH=$(dpkg --print-architecture) && \
    wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-${ARCH} -O /usr/local/bin/cloudflared && \
    chmod +x /usr/local/bin/cloudflared && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# Copy requirements và cài đặt thư viện Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy toàn bộ mã nguồn vào container
COPY . /app/

# Thiết lập volume cho thư mục data để không bị mất DB khi container khởi động lại
VOLUME ["/app/data"]

# Mặc định khi chạy container sẽ báo lỗi nếu không truyền lệnh cụ thể (vì dùng docker-compose)
CMD ["echo", "Hãy chạy bằng docker-compose.yml"]
