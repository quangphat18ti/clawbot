import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import os

# Đường dẫn tĩnh tới DB
DB_PATH = "data/clawbot.db"

st.set_page_config(page_title="Clawbot Dashboard", layout="wide", page_icon="🤖")

@st.cache_data(ttl=120)  # Cập nhật mỗi 2 phút
def load_data():
    if not os.path.exists(DB_PATH):
        return None
        
    conn = sqlite3.connect(DB_PATH)
    query = """
        SELECT i.fund_name, i.asset_class, i.platform_name, i.layer_type, 
               i.total_shares, i.avg_buy_price,
               (SELECT current_nav_price FROM market_nav_history m 
                WHERE m.fund_name = i.fund_name ORDER BY trading_date DESC LIMIT 1) as latest_nav,
               (SELECT trading_date FROM market_nav_history m 
                WHERE m.fund_name = i.fund_name ORDER BY trading_date DESC LIMIT 1) as nav_date
        FROM investment_portfolio i
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    
    # Tính toán giá trị hiện tại
    df['latest_nav'] = df['latest_nav'].fillna(0)
    df['current_value'] = df['total_shares'] * df['latest_nav']
    df['invested_value'] = df['total_shares'] * df['avg_buy_price']
    df['profit_loss'] = df['current_value'] - df['invested_value']
    df['profit_loss_pct'] = (df['profit_loss'] / df['invested_value'] * 100).fillna(0)
    
    return df

st.title("🤖 Clawbot Realtime Dashboard")
st.markdown("Dữ liệu được làm mới 2 phút/lần từ Database nội bộ.")

df = load_data()

if df is None or df.empty:
    st.warning("📭 Không tìm thấy dữ liệu trong Database. Vui lòng chạy `python main.py` để Seed dữ liệu.")
else:
    # Tổng tài sản
    total_asset = df['current_value'].sum()
    total_invested = df['invested_value'].sum()
    total_pl = total_asset - total_invested
    total_pl_pct = (total_pl / total_invested * 100) if total_invested > 0 else 0
    
    # Hiển thị các chỉ số tổng quan (Metrics)
    col1, col2, col3 = st.columns(3)
    col1.metric("Tổng Tài Sản Hiện Tại", f"{total_asset:,.0f} VNĐ")
    col2.metric("Tổng Vốn Đầu Tư", f"{total_invested:,.0f} VNĐ")
    col3.metric("Lợi Nhuận Tổng (P/L)", f"{total_pl:,.0f} VNĐ", f"{total_pl_pct:.2f}%")
    
    st.divider()
    
    # Biểu đồ phân bổ tài sản
    col_chart1, col_chart2 = st.columns(2)
    
    with col_chart1:
        st.subheader("Phân bổ theo Lớp tài sản")
        fig1 = px.pie(df, values='current_value', names='asset_class', hole=0.4,
                      color_discrete_sequence=px.colors.qualitative.Pastel)
        # Cập nhật UI chart
        fig1.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig1, use_container_width=True)
        
    with col_chart2:
        st.subheader("Phân bổ theo Quỹ (Fund)")
        fig2 = px.pie(df, values='current_value', names='fund_name', hole=0.4,
                      color_discrete_sequence=px.colors.qualitative.Set3)
        fig2.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig2, use_container_width=True)
        
    st.divider()
    
    # Bảng chi tiết
    st.subheader("Chi tiết Danh mục")
    display_df = df[['fund_name', 'asset_class', 'layer_type', 'total_shares', 'latest_nav', 'current_value', 'profit_loss', 'profit_loss_pct', 'nav_date']].copy()
    
    # Rename cột cho thân thiện
    display_df.columns = ['Mã Quỹ', 'Lớp Tài Sản', 'Layer', 'Số lượng CCQ', 'Giá NAV', 'Giá trị', 'P/L', 'P/L (%)', 'Ngày cập nhật']
    
    st.dataframe(
        display_df.style.format({
            'Số lượng CCQ': "{:,.2f}",
            'Giá NAV': "{:,.2f}",
            'Giá trị': "{:,.0f}",
            'P/L': "{:,.0f}",
            'P/L (%)': "{:.2f}%"
        }),
        use_container_width=True,
        hide_index=True
    )
