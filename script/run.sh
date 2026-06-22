#!/usr/bin/env bash

# Clawbot Development & Deployment Script
# Giúp quản lý dự án dễ dàng hơn chỉ với 1 câu lệnh.

# Màu sắc hiển thị cho đẹp
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

function show_help() {
    echo -e "${BLUE}🤖 Clawbot Management Script${NC}"
    echo "Sử dụng: ./script/run.sh [lệnh]"
    echo ""
    echo "Các lệnh hỗ trợ:"
    echo "  dev        : Chạy môi trường Local (Kích hoạt .venv, chạy Bot và Dashboard song song trên Mac)"
    echo "  bot        : Chỉ chạy Telegram Bot (Local)"
    echo "  dashboard  : Chỉ chạy Dashboard (Local)"
    echo "  docker     : Build và khởi động toàn bộ hệ thống bằng Docker Compose (Chạy ngầm)"
    echo "  stop       : Dừng toàn bộ hệ thống Docker"
    echo "  logs       : Xem log hệ thống Docker theo thời gian thực"
    echo "  help       : Hiển thị bảng hướng dẫn này"
}

case "$1" in
    dev)
        echo -e "${GREEN}🚀 Khởi động môi trường Local (Bot & Dashboard)...${NC}"
        source .venv/bin/activate
        # Chạy bot dưới nền
        python3 clawbot/exporter/telegram_bot.py &
        BOT_PID=$!
        # Chạy dashboard
        python3 clawbot/exporter/start_dashboard.py
        # Khi tắt dashboard (Ctrl+C), kill luôn con bot
        kill $BOT_PID
        ;;
    bot)
        echo -e "${GREEN}🚀 Khởi động Telegram Bot...${NC}"
        source .venv/bin/activate
        python3 clawbot/exporter/telegram_bot.py
        ;;
    dashboard)
        echo -e "${GREEN}🚀 Khởi động Web Dashboard...${NC}"
        source .venv/bin/activate
        python3 clawbot/exporter/start_dashboard.py
        ;;
    docker)
        echo -e "${GREEN}🐳 Đang Build và Start Docker Compose...${NC}"
        docker-compose up --build -d
        echo -e "${BLUE}Hệ thống đang chạy ngầm trong Docker! Dùng './script/run.sh logs' để xem trạng thái.${NC}"
        ;;
    stop)
        echo -e "${RED}🛑 Đang dừng hệ thống Docker...${NC}"
        docker-compose down
        ;;
    logs)
        docker-compose logs -f
        ;;
    *)
        show_help
        ;;
esac
