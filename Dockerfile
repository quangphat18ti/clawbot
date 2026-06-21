# Sử dụng image Python gọn nhẹ
FROM python:3.11-slim

# Thiết lập thư mục làm việc trong container
WORKDIR /app

# Đặt biến môi trường
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Copy toàn bộ mã nguồn vào container
COPY . /app/

# Nếu sau này dự án cần cài thêm thư viện (ví dụ Pytest, pysqlcipher3),
# bạn có thể bỏ comment đoạn dưới đây:
# RUN pip install --no-cache-dir -r requirements.txt

# Thiết lập volume cho thư mục data để không bị mất DB khi container khởi động lại
VOLUME ["/app/data"]

# Mặc định khi chạy container sẽ thực thi script main.py (chạy scraper 1 lần)
# Để chạy dưới dạng Cronjob, bạn có thể override CMD hoặc dùng giải pháp cron/supervisord
CMD ["python3", "main.py"]
