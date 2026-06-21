import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'data', 'clawbot.db')
SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'schema.sql')

def get_connection(passphrase: str = None) -> sqlite3.Connection:
    """
    Mở kết nối tới database.
    Hiện tại dùng sqlite3 chuẩn. Sau này khi dùng sqlcipher3 có thể thay đổi import 
    và thêm logic: conn.execute(f"PRAGMA key='{passphrase}'")
    """
    # Đảm bảo thư mục data/ tồn tại
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Khởi tạo database từ schema nếu chưa tồn tại"""
    conn = get_connection()
    with open(SCHEMA_PATH, 'r', encoding='utf-8') as f:
        schema_script = f.read()
    conn.executescript(schema_script)
    conn.commit()
    conn.close()
