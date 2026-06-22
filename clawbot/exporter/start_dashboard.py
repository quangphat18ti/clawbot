import subprocess
import os
import sys
import re
import time
import signal
import requests
from dotenv import load_dotenv

# Đảm bảo Python có thể tìm thấy module clawbot
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

load_dotenv()
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
AUTHORIZED_CHAT_ID = os.environ.get("AUTHORIZED_CHAT_ID")

def send_telegram_message(message):
    if not TELEGRAM_BOT_TOKEN or not AUTHORIZED_CHAT_ID:
        print("⚠️ Bỏ qua gửi Telegram do thiếu TOKEN hoặc CHAT_ID.")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": AUTHORIZED_CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    }
    try:
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print(f"❌ Lỗi khi gửi Telegram: {e}")

def main():
    print("🚀 Đang khởi động Clawbot Dashboard Automation...")
    
    # 1. Chạy Streamlit ngầm
    print("Mở Streamlit server...")
    streamlit_proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "clawbot/exporter/dashboard.py", "--server.headless=true"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    
    # Đợi streamlit khởi động (2 giây)
    time.sleep(2)
    
    # 2. Chạy Cloudflared để mở đường hầm
    print("Đang mở đường hầm Cloudflare...")
    cloudflared_proc = subprocess.Popen(
        ["cloudflared", "tunnel", "--url", "http://localhost:8501"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )
    
    # 3. Quét Log tìm URL
    cloudflare_url = None
    url_pattern = re.compile(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com")
    
    print("⏳ Đang chờ cấp phát URL. Vui lòng đợi...")
    
    # Cloudflared in log ra luồng chung. Quét từng dòng log để lấy link.
    for line in cloudflared_proc.stdout:
        match = url_pattern.search(line)
        if match:
            cloudflare_url = match.group(0)
            break
            
    if cloudflare_url:
        print(f"\n✅ Đã lấy được URL: {cloudflare_url}")
        msg = (
            f"🟢 <b>Clawbot Dashboard Online</b>\n\n"
            f"Sếp ơi, link xem danh mục hôm nay đây:\n"
            f"<a href='{cloudflare_url}'>{cloudflare_url}</a>\n\n"
            f"<i>Link sẽ tự hủy khi tắt Terminal.</i>"
        )
        send_telegram_message(msg)
        print("📩 Đã gửi link qua Telegram thành công!")
    else:
        print("\n❌ Không tìm thấy URL của Cloudflare. Có thể gặp lỗi mạng.")
        
    print("\n---------------------------------------------------------")
    print("🌐 Hệ thống đang chạy ngầm. Ấn Ctrl+C để tắt toàn bộ.")
    print("---------------------------------------------------------")
    
    # 4. Xử lý dọn dẹp khi ấn Ctrl+C
    def cleanup(signum, frame):
        print("\n\n🧹 Đang dọn dẹp và tắt hệ thống...")
        cloudflared_proc.terminate()
        streamlit_proc.terminate()
        send_telegram_message("🔴 <b>Clawbot Dashboard Offline</b>\n\nĐường hầm đã được đóng an toàn.")
        print("👋 Tạm biệt!")
        sys.exit(0)
        
    # Lắng nghe sự kiện ngắt kết nối (Ctrl+C)
    signal.signal(signal.SIGINT, cleanup)
    signal.signal(signal.SIGTERM, cleanup)
    
    # Giữ script chạy mãi mãi để duy trì tiến trình ngầm
    cloudflared_proc.wait()

if __name__ == "__main__":
    main()
