import logging
import os
import sys
import asyncio
from dotenv import load_dotenv

from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters

# Đảm bảo Python có thể tìm thấy module clawbot
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from clawbot.db.connection import get_connection
from clawbot.scraper.runner import run_daily_scrape

class ColorFormatter(logging.Formatter):
    """Logging Formatter có màu sắc và cấu trúc giống zerolog trong Golang"""
    RESET = "\033[0m"
    CYAN = "\033[36m"
    YELLOW = "\033[33m"
    RED = "\033[31m"
    GRAY = "\033[90m"

    def format(self, record):
        # Chọn màu prefix dựa vào level
        if record.levelno == logging.INFO:
            level_fmt = f"{self.CYAN}INF{self.RESET}"
        elif record.levelno == logging.WARNING:
            level_fmt = f"{self.YELLOW}WRN{self.RESET}"
        elif record.levelno >= logging.ERROR:
            level_fmt = f"{self.RED}ERR{self.RESET}"
        else:
            level_fmt = f"{self.GRAY}DBG{self.RESET}"
            
        # Format giống zerolog console writer: time | level | message
        log_fmt = f"{self.GRAY}%(asctime)s{self.RESET} | {level_fmt} | %(message)s"
        formatter = logging.Formatter(log_fmt, datefmt="%I:%M%p")
        return formatter.format(record)

# Xóa các handler cũ nếu có và áp dụng format mới
root_logger = logging.getLogger()
if root_logger.hasHandlers():
    root_logger.handlers.clear()

handler = logging.StreamHandler()
handler.setFormatter(ColorFormatter())
logging.basicConfig(level=logging.INFO, handlers=[handler])

load_dotenv()
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
AUTHORIZED_CHAT_ID = os.environ.get("AUTHORIZED_CHAT_ID")

async def is_authorized(update: Update) -> bool:
    if not AUTHORIZED_CHAT_ID:
        return False
    chat_id = str(update.effective_chat.id)
    if chat_id != str(AUTHORIZED_CHAT_ID):
        logging.warning(f"Chặn tin nhắn từ người dùng lạ: Chat ID = {chat_id}")
        await update.message.reply_text("⛔️ Bạn không có quyền giao tiếp với bot này.")
        return False
    return True

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_authorized(update):
        return
    await update.message.reply_text(
        "👋 Chào mừng bạn! Tôi là Clawbot.\n\n"
        "Các lệnh hiện có:\n"
        "🔹 /status - Xem trạng thái danh mục và giá NAV mới nhất\n"
        "🔹 /scrape - Yêu cầu cào dữ liệu NAV lập tức"
    )

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_authorized(update):
        return
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT i.fund_name, i.total_shares, i.avg_buy_price, 
               (SELECT current_nav_price FROM market_nav_history m WHERE m.fund_name = i.fund_name ORDER BY trading_date DESC LIMIT 1) as latest_nav,
               (SELECT trading_date FROM market_nav_history m WHERE m.fund_name = i.fund_name ORDER BY trading_date DESC LIMIT 1) as nav_date
        FROM investment_portfolio i
        ORDER BY i.layer_type, i.fund_name
    """)
    rows = cursor.fetchall()
    conn.close()
    
    if not rows:
        await update.message.reply_text("📭 Danh mục hiện đang trống.")
        return

    message = "📊 <b>TRẠNG THÁI DANH MỤC CLAWBOT</b> 📊\n\n"
    total_asset_value = 0.0
    
    for row in rows:
        fund_name = row['fund_name']
        shares = row['total_shares']
        latest_nav = row['latest_nav'] or 0.0
        nav_date = row['nav_date'] or "N/A"
        
        current_value = shares * latest_nav
        total_asset_value += current_value
        
        message += f"🔹 <b>{fund_name}</b>\n"
        message += f"   - NAV mới nhất: <code>{latest_nav:,.2f} VNĐ</code> (Ngày {nav_date})\n"
        message += f"   - Đang nắm giữ: <code>{shares:,.2f}</code> CCQ\n"
        message += f"   - Giá trị hiện tại: <code>{current_value:,.0f} VNĐ</code>\n\n"
        
    message += f"💰 <b>Tổng giá trị tài sản:</b> <code>{total_asset_value:,.0f} VNĐ</code>"
    
    await update.message.reply_html(message)

async def scrape_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_authorized(update):
        return
        
    await update.message.reply_text("🔄 Đang tiến hành cào dữ liệu NAV mới nhất từ FMarket. Quá trình này có thể mất vài giây...")
    
    try:
        loop = asyncio.get_event_loop()
        # Chạy hàm đồng bộ run_daily_scrape trong một luồng riêng để không block bot
        await loop.run_in_executor(None, run_daily_scrape)
        await update.message.reply_text("✅ Quá trình cào dữ liệu NAV đã hoàn tất!\n\nGõ /status để xem giá mới nhất.")
    except Exception as e:
        logging.error(f"Lỗi khi cào dữ liệu qua lệnh /scrape: {e}")
        await update.message.reply_text(f"❌ Có lỗi xảy ra trong quá trình cào dữ liệu:\n{e}")

async def unknown_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_authorized(update):
        return
    await update.message.reply_text("🤖 Tôi chưa hiểu ý bạn. Gõ /start để xem các lệnh có sẵn.")

def run_bot():
    if not TELEGRAM_BOT_TOKEN or not AUTHORIZED_CHAT_ID:
        print("❌ LỖI: Vui lòng tạo file .env chứa TELEGRAM_BOT_TOKEN và AUTHORIZED_CHAT_ID.")
        return

    try:
        asyncio.get_event_loop()
    except RuntimeError:
        asyncio.set_event_loop(asyncio.new_event_loop())

    print("Khởi động Telegram Bot (Long-polling mode)... Nhấn Ctrl+C để dừng.")
    
    application = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()
    
    application.add_handler(CommandHandler('start', start_command))
    application.add_handler(CommandHandler('status', status_command))
    application.add_handler(CommandHandler('scrape', scrape_command))
    application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), unknown_message))
    
    application.run_polling()

if __name__ == '__main__':
    run_bot()
