import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import yfinance as yf
import os
from datetime import datetime, date, timezone, timedelta
from scipy.stats import norm
import streamlit.components.v1 as components

# ตั้งค่าหน้าเว็บ: ใช้ชื่อ Futures & Options Payoff และไอคอน 📈
st.set_page_config(
    page_title="Futures & Options Payoff", 
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="auto"
)

# กำหนดโซนเวลา Bangkok (UTC+7)
BANGKOK_TZ = timezone(timedelta(hours=7))

# --- CSS พิเศษช่วยปรับแต่งการแสดงผลบนมือถือ, สัญลักษณ์สี, ตาราง, และไอคอนการ์ดสรุปผล Payoff ---
st.markdown("""
    <style>
    .stMetric {
        background-color: #f8f9fa;
        padding: 10px 12px;
        border-radius: 8px;
        border: 1px solid #e9ecef;
        box-shadow: 0 1px 2px rgba(0,0,0,0.05);
    }
    .stMetric [data-testid="stMetricLabel"] {
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        font-size: 13px;
    }
    .stMetric [data-testid="stMetricValue"] {
        font-size: 20px;
        font-weight: 700;
        line-height: 1.25;
    }
    .stMetric [data-testid="stMetricDelta"] {
        font-size: 12px;
        white-space: normal;
        line-height: 1.25;
    }
    .sig-status-box {
        background-color: #f0f7ff;
        border: 1px solid #bae6fd;
        border-left: 5px solid #0284c7;
        border-radius: 8px;
        padding: 10px 14px;
        line-height: 1.45;
        font-size: 13.5px;
        color: #0f172a;
        margin-bottom: 6px;
    }
    .sig-status-title {
        display: flex;
        align-items: center;
        gap: 6px;
        font-weight: 700;
        font-size: 14px;
        margin-bottom: 4px;
        color: #0369a1;
    }
    .sig-status-sub {
        font-size: 12.5px;
        color: #334155;
        word-break: break-word;
    }
    .badge-long-fu { background-color: #e2f0d9; color: #385723; padding: 2px 6px; border-radius: 4px; font-weight: 600; font-size: 11px; display: inline-block; }
    .badge-short-fu { background-color: #fce4d6; color: #c65911; padding: 2px 6px; border-radius: 4px; font-weight: 600; font-size: 11px; display: inline-block; }
    .badge-long-call { background-color: #d9e1f2; color: #1f3864; padding: 1px 5px; border-radius: 4px; font-weight: 700; font-size: 10.5px; display: inline-block; }
    .badge-short-call { background-color: #f2d9d9; color: #c00000; padding: 1px 5px; border-radius: 4px; font-weight: 700; font-size: 10.5px; display: inline-block; }
    .badge-long-put { background-color: #fff2cc; color: #7f6000; padding: 1px 5px; border-radius: 4px; font-weight: 700; font-size: 10.5px; display: inline-block; }
    .badge-short-put { background-color: #e1d5e7; color: #351c75; padding: 1px 5px; border-radius: 4px; font-weight: 700; font-size: 10.5px; display: inline-block; }

    /* สี Badge สำหรับคอลัมน์ Status */
    .badge-status-open { background-color: #d3f9d8; color: #1b5e20; border: 1px solid #8ce99a; padding: 2px 8px; border-radius: 999px; font-weight: 700; font-size: 11px; display: inline-block; }
    .badge-status-close { background-color: #e7f5ff; color: #1864ab; border: 1px solid #a5d8ff; padding: 2px 8px; border-radius: 999px; font-weight: 700; font-size: 11px; display: inline-block; }
    
    .scrollable-table-container {
        width: 100%;
        overflow-x: auto;
        white-space: nowrap;
        border: 1px solid #e9ecef;
        border-radius: 6px;
        padding: 4px;
        background-color: #ffffff;
    }
    .scrollable-table-container table {
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
    }
    .scrollable-table-container th, .scrollable-table-container td {
        padding: 6px 10px;
        text-align: left;
        border-bottom: 1px solid #dee2e6;
    }
    .scrollable-table-container th {
        background-color: #f8f9fa;
        font-weight: bold;
    }

    /* CSS ตาราง Streaming Option Chain (Call ซ้าย - Strike กลาง - Put ขวา) แบบพอดีจอไม่ต้องเลื่อนซ้ายขวา */
    .streaming-chain-container {
        width: 100%;
        border: 1px solid #ced4da;
        border-radius: 8px;
        background-color: #ffffff;
        box-shadow: 0 2px 4px rgba(0,0,0,0.04);
        margin-top: 6px;
        overflow: hidden;
    }
    .streaming-chain-table {
        width: 100%;
        table-layout: fixed;
        border-collapse: collapse;
        font-size: 12px;
    }
    .streaming-chain-table th, .streaming-chain-table td {
        padding: 5px 4px;
        border-bottom: 1px solid #e9ecef;
        border-right: 1px solid #f1f3f5;
        vertical-align: middle;
        word-wrap: break-word;
        overflow-wrap: break-word;
    }
    .sc-header-call {
        background-color: #1f3864;
        color: #ffffff;
        text-align: center;
        font-size: 13px;
        font-weight: 700;
        padding: 7px 4px !important;
    }
    .sc-header-stk {
        background-color: #212529;
        color: #ffd43b;
        text-align: center;
        font-size: 13px;
        font-weight: 800;
        padding: 7px 4px !important;
        width: 8.5%;
    }
    .sc-header-put {
        background-color: #5f3dc4;
        color: #ffffff;
        text-align: center;
        font-size: 13px;
        font-weight: 700;
        padding: 7px 4px !important;
    }
    .sc-sub-call {
        background-color: #edf2ff;
        color: #1f3864;
        text-align: right;
        font-weight: 600;
        font-size: 11px;
        line-height: 1.25;
        width: 7.625%;
    }
    .sc-sub-stk {
        background-color: #f1f3f5;
        color: #212529;
        text-align: center;
        font-weight: 700;
        font-size: 11.5px;
        width: 8.5%;
    }
    .sc-sub-put {
        background-color: #f3f0ff;
        color: #351c75;
        text-align: right;
        font-weight: 600;
        font-size: 11px;
        line-height: 1.25;
        width: 7.625%;
    }
    .sc-cell-num {
        text-align: right;
        font-variant-numeric: tabular-nums;
        color: #212529;
        font-size: 12px;
        line-height: 1.35;
    }
    .sc-cell-stk {
        background-color: #f8f9fa;
        color: #0b7285;
        text-align: center;
        font-weight: 800;
        font-size: 12.5px;
        border-left: 2px solid #adb5bd;
        border-right: 2px solid #adb5bd;
    }
    .sc-atm-row {
        background-color: #fffdf0;
    }
    .sc-atm-row td.sc-cell-stk {
        background-color: #fff3bf;
        color: #d9480f;
    }

    @media (max-width: 1100px) {
        .streaming-chain-table th, .streaming-chain-table td {
            padding: 4px 2px;
            font-size: 10.5px;
        }
        .sc-sub-call, .sc-sub-put, .sc-sub-stk {
            font-size: 9.5px;
        }
        .sc-cell-stk {
            font-size: 11px;
        }
        .badge-long-call, .badge-short-call, .badge-long-put, .badge-short-put {
            padding: 0px 3px;
            font-size: 9px;
        }
    }

    /* CSS การ์ดไอคอนปรับเพิ่มขนาดตัวหนังสือให้ใหญ่ขึ้นตามคำขอ */
    .payoff-icon-card {
        background-color: #ffffff;
        border: 1px solid #e0e0e0;
        border-radius: 8px;
        padding: 12px 16px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
        display: flex;
        align-items: center;
        gap: 14px;
        height: 100%;
    }
    .payoff-icon-box {
        font-size: 26px;
        background: #f1f3f5;
        width: 46px;
        height: 46px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }
    .payoff-card-content {
        display: flex;
        flex-direction: column;
    }
    .payoff-card-title {
        font-size: 14px;
        color: #495057;
        font-weight: 700;
        margin-bottom: 2px;
    }
    .payoff-card-val {
        font-size: 18px;
        font-weight: 800;
        color: #212529;
        line-height: 1.2;
    }
    .payoff-card-sub {
        font-size: 12px;
        color: #6c757d;
        margin-top: 2px;
    }

    @media (max-width: 768px) {
        .main .block-container {
            padding-left: 1rem;
            padding-right: 1rem;
        }
        .stMetric [data-testid="stMetricValue"] {
            font-size: 17px;
        }
    }
    </style>
""", unsafe_allow_html=True)

def get_type_badge_html(type_str):
    t_val = str(type_str).strip()
    badge_class = "badge-long-fu"
    if "Short Futures" in t_val:
        badge_class = "badge-short-fu"
    elif "Long Call" in t_val:
        badge_class = "badge-long-call"
    elif "Short Call" in t_val:
        badge_class = "badge-short-call"
    elif "Long Put" in t_val:
        badge_class = "badge-long-put"
    elif "Short Put" in t_val:
        badge_class = "badge-short-put"
    return f'<span class="{badge_class}">{t_val}</span>'

def get_status_badge_html(status_str):
    s_val = str(status_str).strip()
    if s_val.lower() == "open":
        return f'<span class="badge-status-open">● {s_val}</span>'
    elif s_val.lower() == "close":
        return f'<span class="badge-status-close">■ {s_val}</span>'
    return f'<span>{s_val}</span>'

# --- ฟังก์ชันคำนวณ Indicator และสัญญาณซื้อ-ขายแบบลด Noise เน้นความแม่นยำ ---
def compute_low_noise_signals(df_in, ema_fast=20, ema_slow=50, ema_trend=100,
                              macd_fast=12, macd_slow=26, macd_sig=9,
                              rsi_len=14, min_cooldown=4, require_close_confirm=True):
    df = df_in.copy()
    close = pd.to_numeric(df["Close"], errors="coerce")
    high = pd.to_numeric(df["High"], errors="coerce")
    low = pd.to_numeric(df["Low"], errors="coerce")

    # 1. EMA (Fast, Slow, Trend Filter)
    ema_f = close.ewm(span=ema_fast, adjust=False).mean()
    ema_s = close.ewm(span=ema_slow, adjust=False).mean()
    ema_t = close.ewm(span=ema_trend, adjust=False).mean()
    ema_t_slope = ema_t - ema_t.shift(2)

    # 2. MACD (12, 26, 9) + Zero-Line & Histogram Momentum Filter
    ema_m_fast = close.ewm(span=macd_fast, adjust=False).mean()
    ema_m_slow = close.ewm(span=macd_slow, adjust=False).mean()
    macd_line = ema_m_fast - ema_m_slow
    signal_line = macd_line.ewm(span=macd_sig, adjust=False).mean()
    macd_hist = macd_line - signal_line

    # 3. RSI (Wilder's Smoothing / EWM)
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1.0 / rsi_len, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1.0 / rsi_len, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    rsi = rsi.fillna(50.0)

    # 4. โครงสร้างสัญญาณแบบลด Noise (เน้นซื้อที่ถูก/ย่อตัวในขาขึ้น และขายที่แพง/เด้งในขาลง)
    bull_trend = (close >= ema_t * 0.995) & (ema_t_slope >= -abs(ema_t_slope).rolling(10).mean().fillna(0) * 0.25) & (ema_f >= ema_s * 0.995)
    bull_macd_cross = (macd_line > signal_line) & (macd_line.shift(1) <= signal_line.shift(1))
    bull_pullback_rebound = (
        (close >= ema_f * 0.992) &
        (rsi >= 34.0) & (rsi <= 62.0) & (rsi > rsi.shift(1)) &
        (macd_hist > macd_hist.shift(1)) & (macd_line >= signal_line * 0.88)
    )
    raw_buy = bull_trend & (bull_macd_cross | bull_pullback_rebound)
    if require_close_confirm:
        raw_buy = raw_buy & (close >= close.shift(1))

    bear_trend = (close <= ema_t * 1.005) & (ema_t_slope <= abs(ema_t_slope).rolling(10).mean().fillna(0) * 0.25) & (ema_f <= ema_s * 1.005)
    bear_macd_cross = (macd_line < signal_line) & (macd_line.shift(1) >= signal_line.shift(1))
    bear_rebound_reject = (
        (close <= ema_f * 1.008) &
        (rsi >= 38.0) & (rsi <= 68.0) & (rsi < rsi.shift(1)) &
        (macd_hist < macd_hist.shift(1)) & (macd_line <= signal_line * 1.12)
    )
    raw_sell = bear_trend & (bear_macd_cross | bear_rebound_reject)
    if require_close_confirm:
        raw_sell = raw_sell & (close <= close.shift(1))

    # 5. Cooldown & Alternating Filter: ป้องกันสัญญาณถี่ซ้ำ และสลับทิศทางให้สอดคล้องรอบ (Buy -> Sell -> Buy)
    signals = ["HOLD"] * len(df)
    reasons = [""] * len(df)
    last_sig = None
    last_idx = -999

    for i in range(len(df)):
        if i < max(min(ema_trend, len(df) // 3), 15):
            continue
        if (i - last_idx) < min_cooldown:
            continue

        is_b = bool(raw_buy.iloc[i])
        is_s = bool(raw_sell.iloc[i])

        if is_b and is_s:
            continue

        if is_b and last_sig != "BUY":
            signals[i] = "BUY"
            r_parts = ["EMA ขาขึ้น"]
            if bool(bull_macd_cross.iloc[i]):
                r_parts.append("MACD ตัดขึ้น")
            else:
                r_parts.append("ย่อตัวรับ EMA/MACD ดีดขึ้น")
            r_parts.append(f"RSI {rsi.iloc[i]:.1f} (โซนเข้าซื้อได้เปรียบ)")
            reasons[i] = " + ".join(r_parts)
            last_sig = "BUY"
            last_idx = i

        elif is_s and last_sig != "SELL":
            signals[i] = "SELL"
            r_parts = ["EMA ขาลง"]
            if bool(bear_macd_cross.iloc[i]):
                r_parts.append("MACD ตัดลง")
            else:
                r_parts.append("เด้งชนแนวต้าน/MACD กดลง")
            r_parts.append(f"RSI {rsi.iloc[i]:.1f} (โซนขายได้เปรียบ)")
            reasons[i] = " + ".join(r_parts)
            last_sig = "SELL"
            last_idx = i

    df["EMA_Fast"] = ema_f
    df["EMA_Slow"] = ema_s
    df["EMA_Trend"] = ema_t
    df["MACD"] = macd_line
    df["MACD_Signal"] = signal_line
    df["MACD_Hist"] = macd_hist
    df["RSI"] = rsi
    df["Signal"] = signals
    df["Signal_Reason"] = reasons
    return df

# --- ฟังก์ชันจัดการไฟล์พอร์ตและระบบสำรองข้อมูล ---
ARCHIVE_FILE = "trade_history_archive.csv"
BACKUP_DIR = "backup_portfolios"

if not os.path.exists(BACKUP_DIR):
    os.makedirs(BACKUP_DIR)

def init_archive_file():
    expected_cols = [
        "ID", "Market", "Strategy", "Series", "Type", "Status", 
        "Strike", "Premium", "Contracts", "Commission", "TradeDate", "ExpiryDate", "EntrySpot", "RefID", "PortfolioSource", "SavedAt"
    ]
    if not os.path.exists(ARCHIVE_FILE):
        df_arch = pd.DataFrame(columns=expected_cols)
        df_arch.to_csv(ARCHIVE_FILE, index=False)

init_archive_file()

def get_available_portfolios():
    files = [f for f in os.listdir('.') if f.startswith('portfolio_') and f.endswith('.csv')]
    if not files:
        default_files = ["portfolio_1.csv", "portfolio_2.csv", "portfolio_3.csv"]
        for df_file in default_files:
            if not os.path.exists(df_file):
                empty_df = pd.DataFrame(columns=[
                    "ID", "Market", "Strategy", "Series", "Type", "Status", 
                    "Strike", "Premium", "Contracts", "Commission", "TradeDate", "ExpiryDate", "EntrySpot", "RefID"
                ])
                empty_df.to_csv(df_file, index=False)
        files = default_files
    return sorted(files)

def get_portfolio_summary():
    files = get_available_portfolios()
    summary_data = []
    for f in files:
        if os.path.exists(f):
            try:
                df = pd.read_csv(f)
                num_trades = len(df)
            except:
                num_trades = 0
            file_size = os.path.getsize(f)
            mod_time = datetime.fromtimestamp(os.path.getmtime(f), BANGKOK_TZ).strftime("%Y-%m-%d %H:%M")
        else:
            num_trades = 0
            file_size = 0
            mod_time = "N/A"
        summary_data.append({
            "พอร์ต": f,
            "รายการ": num_trades,
            "ขนาด": f"{file_size} B",
            "แก้ไข": mod_time
        })
    return pd.DataFrame(summary_data)

def load_trades_from_file(file_name):
    expected_cols = [
        "ID", "Market", "Strategy", "Series", "Type", "Status", 
        "Strike", "Premium", "Contracts", "Commission", "TradeDate", "ExpiryDate", "EntrySpot", "RefID"
    ]
    if os.path.exists(file_name):
        try:
            df = pd.read_csv(file_name)
        except:
            df = pd.DataFrame(columns=expected_cols)
            
        for col in expected_cols:
            if col not in df.columns:
                if col == "Status":
                    df[col] = "Open"
                elif col in ["TradeDate", "ExpiryDate"]:
                    df[col] = str(date.today())
                elif col in ["EntrySpot", "Strike", "Premium", "Commission"]:
                    df[col] = 0.0
                elif col in ["Contracts", "ID", "RefID"]:
                    df[col] = 0
                else:
                    df[col] = "N/A"
        return df
    return pd.DataFrame(columns=expected_cols)

def save_trades_to_file(df, file_name):
    df.to_csv(file_name, index=False)
    backup_path = os.path.join(BACKUP_DIR, f"{file_name}.bak")
    df.to_csv(backup_path, index=False)
    
    if os.path.exists(ARCHIVE_FILE):
        df_arch = pd.read_csv(ARCHIVE_FILE)
    else:
        df_arch = pd.DataFrame()
    
    df_copy = df.copy()
    df_copy["PortfolioSource"] = file_name
    df_copy["SavedAt"] = datetime.now(BANGKOK_TZ).strftime("%Y-%m-%d %H:%M:%S")
    
    updated_arch = pd.concat([df_arch, df_copy], ignore_index=True).drop_duplicates(subset=["PortfolioSource", "ID", "TradeDate", "Strike", "Type"], keep="last")
    updated_arch.to_csv(ARCHIVE_FILE, index=False)

# --- สมุดบันทึกประจำพอร์ต ---
def get_journal_filename(portfolio_name):
    return f"journal_{portfolio_name}.csv"

def load_journal(portfolio_name):
    j_file = get_journal_filename(portfolio_name)
    expected_cols = ["Timestamp", "Title", "SpotPrice", "Volatility", "TotalPnL", "Notes"]
    if os.path.exists(j_file):
        try:
            df_j = pd.read_csv(j_file)
        except:
            df_j = pd.DataFrame(columns=expected_cols)
        for col in expected_cols:
            if col not in df_j.columns:
                df_j[col] = ""
        return df_j
    return pd.DataFrame(columns=expected_cols)

def save_journal_entry(portfolio_name, title, spot, vol, pnl, notes):
    j_file = get_journal_filename(portfolio_name)
    df_j = load_journal(portfolio_name)
    new_entry = pd.DataFrame([{
        "Timestamp": datetime.now(BANGKOK_TZ).strftime("%Y-%m-%d %H:%M:%S"),
        "Title": title,
        "SpotPrice": spot,
        "Volatility": vol,
        "TotalPnL": pnl,
        "Notes": notes
    }])
    df_j = pd.concat([df_j, new_entry], ignore_index=True)
    df_j.to_csv(j_file, index=False)

# --- ดึงข้อมูลตลาด ---
@st.cache_data(ttl=10)
def get_market_data(market_type):
    try:
        if market_type == "TFEX USD/THB":
            ticker_str, default_p, default_v = "THB=X", 35.0, 0.08
        else:
            ticker_str, default_p, default_v = "^SET50.BK", 950.0, 0.18
            
        ticker = yf.Ticker(ticker_str)
        price = None
        if hasattr(ticker, "fast_info") and "last_price" in ticker.fast_info:
            price = float(ticker.fast_info["last_price"])
        
        hist = ticker.history(period="6mo")
        if not hist.empty and len(hist) > 1:
            hist['Log_Return'] = np.log(hist['Close'] / hist['Close'].shift(1))
            calc_vol = float(hist['Log_Return'].std() * np.sqrt(252))
            if np.isnan(calc_vol) or calc_vol <= 0:
                calc_vol = default_v
        else:
            calc_vol = default_v

        if not price:
            price = float(hist['Close'].iloc[-1]) if not hist.empty else default_p
                
        update_time = datetime.now(BANGKOK_TZ).strftime("%Y-%m-%d %H:%M:%S")
        return price, calc_vol, update_time
    except:
        default_p = 35.0 if market_type == "TFEX USD/THB" else 950.0
        default_v = 0.08 if market_type == "TFEX USD/THB" else 0.18
        update_time = datetime.now(BANGKOK_TZ).strftime("%Y-%m-%d %H:%M:%S")
        return default_p, default_v, update_time

@st.cache_data(ttl=60)
def get_historical_series(market_type, period_str, interval_str):
    ticker_str = "THB=X" if market_type == "TFEX USD/THB" else "^SET50.BK"
    try:
        ticker = yf.Ticker(ticker_str)
        df_hist = ticker.history(period=period_str, interval=interval_str)
        if df_hist is None or df_hist.empty:
            return pd.DataFrame()
        df_hist = df_hist.reset_index()
        dt_col = "Datetime" if "Datetime" in df_hist.columns else ("Date" if "Date" in df_hist.columns else df_hist.columns[0])
        df_hist = df_hist.rename(columns={dt_col: "Timestamp"})
        if pd.api.types.is_datetime64_any_dtype(df_hist["Timestamp"]):
            if df_hist["Timestamp"].dt.tz is not None:
                df_hist["Timestamp"] = df_hist["Timestamp"].dt.tz_convert(BANGKOK_TZ).dt.tz_localize(None)
        for col in ["Open", "High", "Low", "Close", "Volume"]:
            if col not in df_hist.columns:
                df_hist[col] = 0.0
            else:
                df_hist[col] = pd.to_numeric(df_hist[col], errors="coerce")
        df_hist = df_hist.dropna(subset=["Close"]).reset_index(drop=True)
        return df_hist
    except:
        return pd.DataFrame()

# --- Black-Scholes Formula ---
def bs_option_price(S, K, T, r, sigma, option_type):
    if T <= 0:
        return np.maximum(0, S - K) if option_type == "Call" else np.maximum(0, K - S)
    vol = sigma if sigma > 0 else 0.15
    d1 = (np.log(S / K) + (r + 0.5 * vol ** 2) * T) / (vol * np.sqrt(T))
    d2 = d1 - vol * np.sqrt(T)
    if option_type == "Call":
        return S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    else:
        return K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-1 * d1)

def bs_greeks(S, K, T, r, sigma, option_type):
    if T <= 0:
        delta = (1.0 if S > K else 0.0) if option_type == "Call" else (-1.0 if S < K else 0.0)
        return {"Delta": delta, "Gamma": 0.0, "Theta": 0.0, "Vega": 0.0}
    vol = sigma if sigma > 0 else 0.15
    d1 = (np.log(S / K) + (r + 0.5 * vol ** 2) * T) / (vol * np.sqrt(T))
    d2 = d1 - vol * np.sqrt(T)
    if option_type == "Call":
        delta = norm.cdf(d1)
        theta = (- (S * norm.pdf(d1) * vol) / (2 * np.sqrt(T)) - r * K * np.exp(-r * T) * norm.cdf(d2)) / 365.0
    else:
        delta = norm.cdf(d1) - 1
        theta = (- (S * norm.pdf(d1) * vol) / (2 * np.sqrt(T)) + r * K * np.exp(-r * T) * norm.cdf(-d2)) / 365.0
    gamma = norm.pdf(d1) / (S * vol * np.sqrt(T))
    vega = S * norm.pdf(d1) * np.sqrt(T) / 100.0
    return {"Delta": delta, "Gamma": gamma, "Theta": theta, "Vega": vega}

# --- UI หลัก: Futures & Options Payoff ---
st.title("📈 Futures & Options Payoff")

# --- Sidebar ---
st.sidebar.header("📁 จัดการพอร์ต")
available_portfolios = get_available_portfolios()
active_portfolio = st.sidebar.selectbox("เลือกพอร์ต", available_portfolios)

st.sidebar.markdown("---")
st.sidebar.subheader("💾 สำรอง / นำเข้า")
current_df_for_download = load_trades_from_file(active_portfolio)
csv_bytes = current_df_for_download.to_csv(index=False).encode('utf-8')
st.sidebar.download_button(label=f"📥 ดาวน์โหลด `{active_portfolio}`", data=csv_bytes, file_name=active_portfolio, mime="text/csv")

uploaded_file = st.sidebar.file_uploader("📤 อัปโหลดพอร์ต", type=["csv"])
if uploaded_file is not None:
    import_target_name = st.sidebar.text_input("ชื่อไฟล์ปลายทาง", value=uploaded_file.name)
    col_imp1, col_imp2 = st.sidebar.columns(2)
    with col_imp1:
        if st.button("✅ ยืนยัน"):
            if import_target_name:
                if not import_target_name.endswith(".csv"): import_target_name += ".csv"
                try:
                    uploaded_file.seek(0)
                    save_trades_to_file(pd.read_csv(uploaded_file), import_target_name)
                    st.sidebar.success("สำเร็จ!")
                    st.rerun()
                except Exception as e:
                    st.sidebar.error(f"ผิดพลาด: {e}")
    with col_imp2:
        if st.button("❌ ยกเลิก"): st.rerun()

st.sidebar.markdown("---")
st.sidebar.subheader("➕ สร้างพอร์ตใหม่")
new_port_name = st.sidebar.text_input("ชื่อไฟล์พอร์ต (เช่น port_new.csv)")
if st.sidebar.button("สร้างพอร์ต"):
    if new_port_name:
        if not new_port_name.endswith(".csv"): new_port_name += ".csv"
        if not os.path.exists(new_port_name):
            save_trades_to_file(pd.DataFrame(columns=["ID", "Market", "Strategy", "Series", "Type", "Status", "Strike", "Premium", "Contracts", "Commission", "TradeDate", "ExpiryDate", "EntrySpot", "RefID"]), new_port_name)
            st.sidebar.success("สร้างสำเร็จ!")
            st.rerun()
        else:
            st.sidebar.warning("ชื่อซ้ำ")

st.sidebar.markdown("---")
st.sidebar.subheader("📂 สรุปพอร์ต")
st.sidebar.dataframe(get_portfolio_summary(), use_container_width=True, hide_index=True)

st.sidebar.markdown("---")
st.sidebar.header("⚙ ตั้งค่าตลาด")
selected_market = st.sidebar.selectbox("ตลาด", ["TFEX USD/THB", "TFEX SET50"])

current_spot, auto_volatility, last_update_time = get_market_data(selected_market)

# --- ส่วนจัดการการรีเฟรชราคาอ้างอิง ---
st.sidebar.markdown("---")
st.sidebar.subheader("🔄 ระบบรีเฟรชราคาอ้างอิง")

if "refresh_mode" not in st.session_state:
    st.session_state["refresh_mode"] = "อัตโนมัติ (ทุก 5 นาที)"

col_rf_btn1, col_rf_btn2 = st.sidebar.columns(2)
with col_rf_btn1:
    if st.button("⏹️ หยุดรีเฟรชอัตโนมัติ", use_container_width=True, key="btn_stop_auto_refresh"):
        st.session_state["refresh_mode"] = "ไม่อัตโนมัติ (กดเอง)"
        st.rerun()
with col_rf_btn2:
    if st.button("▶️ เปิดรีเฟรชอัตโนมัติ", use_container_width=True, key="btn_start_auto_refresh"):
        st.session_state["refresh_mode"] = "อัตโนมัติ (ทุก 5 นาที)"
        st.rerun()

refresh_mode = st.sidebar.radio(
    "โหมดการรีเฟรชราคา",
    ["อัตโนมัติ (ทุก 5 นาที)", "ไม่อัตโนมัติ (กดเอง)"],
    key="refresh_mode"
)

# ถ้าเลือกโหมดอัตโนมัติ ให้ทำการแทรก Script เพื่อสั่งรีเฟรชหน้า Streamlit ทุกๆ 300 วินาที (5 นาที)
if refresh_mode == "อัตโนมัติ (ทุก 5 นาที)":
    st.sidebar.caption("⏱️ กำลังทำงาน: รีเฟรชอัตโนมัติทุกๆ 5 นาที")
    components.html(
        """
        <script>
            setTimeout(function(){
                window.parent.location.reload();
            }, 300000);
        </script>
        """,
        height=0,
        width=0
    )
else:
    st.sidebar.caption("⏸️ หยุดการรีเฟรชอัตโนมัติแล้ว (กดปุ่มรีเฟรชราคาเพื่ออัปเดตเอง)")

col_head1, col_head2 = st.columns([1, 2])
with col_head1:
    if st.button("🔄 รีเฟรชราคา"):
        st.cache_data.clear()
        st.rerun()
with col_head2:
    st.metric(label=f"Spot ({selected_market})", value=f"{current_spot:,.4f}")

st.markdown(f"*อัปเดตล่าสุด:* `{last_update_time}`")
st.markdown("---")

spot_price = st.sidebar.number_input("ราคาอ้างอิง", value=float(current_spot), format="%.4f")
volatility_input = st.sidebar.slider("Volatility (%)", 1.0, 100.0, float(auto_volatility * 100)) / 100.0

risk_free_rate = 0.025
contract_multiplier = 1000 if selected_market == "TFEX USD/THB" else 200

trades_df = load_trades_from_file(active_portfolio)
if not trades_df.empty:
    trades_df["ID"] = pd.to_numeric(trades_df["ID"], errors='coerce').fillna(0).astype(int)
    trades_df["RefID"] = pd.to_numeric(trades_df["RefID"], errors='coerce').fillna(0).astype(int)

current_year = date.today().year
short_year = str(current_year)[-2:]
next_short_year = str(current_year + 1)[-2:]
prefix_code = "USD" if selected_market == "TFEX USD/THB" else "S50"
month_codes = ["H", "J", "K", "M", "N", "Q", "U", "V", "X", "Z"]
generated_series_options = [f"{prefix_code}{m}{yr}" for yr in [short_year, next_short_year] for m in month_codes]

# --- ฟอร์มเพิ่มสัญญา ---
st.sidebar.subheader("➕ เพิ่มสัญญา")

position_status = st.sidebar.selectbox("สถานะ", options=["Open", "Close"], index=0)

ref_id_input = 0
if position_status == "Close":
    open_list = trades_df[trades_df["Status"] == "Open"]
    if not open_list.empty:
        open_ids = open_list["ID"].tolist()
        ref_id_input = st.sidebar.selectbox("จับคู่ปิดกับ Open ID บรรทัดที่", options=open_ids)
    else:
        st.sidebar.warning("ยังไม่มี Open ในพอร์ตสำหรับจับคู่ปิด")

if "form_key" not in st.session_state: st.session_state["form_key"] = 0

with st.sidebar.form(key=f"trade_form_{st.session_state['form_key']}"):
    strategy_name = st.text_input("กลยุทธ์", value="")
    series_name = st.selectbox("ซีรีส์", options=generated_series_options, index=0)
    position_type = st.selectbox("ประเภท", options=["Long Futures", "Short Futures", "Long Call Option", "Short Call Option", "Long Put Option", "Short Put Option"], index=0)
    
    strike_input_str = st.text_input("Strike Price", value="")
    premium = st.number_input("พรีเมี่ยม / ราคาปิด", value=0.0, format="%.2f")
    contracts = st.number_input("สัญญา", value=1, min_value=1, step=1)
    commission = st.number_input("ค่าคอมฯ/สัญญา", value=0.0, format="%.2f")
    trade_date = st.date_input("วันที่เทรด", value=date.today())
    expiry_date = st.date_input("วันหมดอายุ", value=date.today() + timedelta(days=30))
    
    confirm_add = st.checkbox("☑ ยืนยัน", value=False)
    submitted = st.form_submit_button("บันทึก")
    
    if submitted:
        if not confirm_add:
            st.sidebar.error("โปรดติ๊กยืนยัน")
        elif not strike_input_str.strip():
            st.sidebar.error("โปรดระบุ Strike")
        else:
            try:
                strike_val = float(strike_input_str.strip())
            except ValueError:
                strike_val = None
                st.sidebar.error("Strike ไม่ถูกต้อง")
                
            if strike_val is not None:
                new_id = int(trades_df["ID"].max() + 1) if not trades_df.empty and "ID" in trades_df.columns and not pd.isna(trades_df["ID"].max()) else 1
                new_row = pd.DataFrame([{
                    "ID": int(new_id), "Market": selected_market, "Strategy": strategy_name if strategy_name else "Strategy #1", 
                    "Series": series_name, "Type": position_type, "Status": position_status, 
                    "Strike": float(strike_val), "Premium": premium, "Contracts": contracts, "Commission": commission, 
                    "TradeDate": str(trade_date), "ExpiryDate": str(expiry_date), "EntrySpot": spot_price, "RefID": int(ref_id_input) if position_status == "Close" else 0
                }])
                trades_df = pd.concat([trades_df, new_row], ignore_index=True)
                save_trades_to_file(trades_df, active_portfolio)
                st.sidebar.success("บันทึกสำเร็จ!")
                st.session_state["form_key"] += 1
                st.rerun()

# --- กราฟข้อมูลราคาย้อนหลัง / เรียลไทม์ (ขยายอัตโนมัติ + บาร์เลื่อน + สัญญาณซื้อ-ขาย EMA / MACD / RSI) ---
st.subheader(f"📉 กราฟข้อมูลราคาย้อนหลัง / เรียลไทม์ ({selected_market})")
timeframe_map = {
    "5 นาที (ย้อนหลัง 5 วัน)": ("5d", "5m"),
    "15 นาที (ย้อนหลัง 5 วัน)": ("5d", "15m"),
    "1 ชั่วโมง (ย้อนหลัง 1 เดือน)": ("1mo", "1h"),
    "1 วัน (ย้อนหลัง 3 เดือน)": ("3mo", "1d"),
    "1 วัน (ย้อนหลัง 6 เดือน)": ("6mo", "1d"),
    "1 วัน (ย้อนหลัง 1 ปี)": ("1y", "1d"),
    "1 สัปดาห์ (ย้อนหลัง 2 ปี)": ("2y", "1wk"),
    "1 เดือน (ย้อนหลัง 5 ปี)": ("5y", "1mo"),
}

spacing_options = [
    "ห่างกัน (สบายตา / ไม่ถีบกัน)",
    "มาตรฐาน",
    "ชิดกัน (กระชับ)"
]
if "chart_spacing_mode" not in st.session_state:
    st.session_state["chart_spacing_mode"] = "ห่างกัน (สบายตา / ไม่ถีบกัน)"

col_tf1, col_tf2, col_tf3, col_tf4, col_tf5 = st.columns([1.45, 1.0, 1.15, 0.75, 0.75])
with col_tf1:
    sel_tf_label = st.selectbox("เลือก Timeframe", options=list(timeframe_map.keys()), index=0)
with col_tf2:
    chart_style = st.selectbox("รูปแบบกราฟ", options=["แท่งเทียน (Candlestick)", "เส้นราคาปิด (Line)"], index=0)
with col_tf3:
    sel_spacing_mode = st.selectbox("ระยะห่างกราฟ", options=spacing_options, key="chart_spacing_mode")
with col_tf4:
    st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
    if st.button("↔️ สลับห่าง/ชิด", use_container_width=True, help="กดเพื่อสลับระหว่างกราฟห่างกันกับชิดกัน"):
        curr_idx = spacing_options.index(st.session_state["chart_spacing_mode"])
        st.session_state["chart_spacing_mode"] = spacing_options[(curr_idx + 1) % len(spacing_options)]
        st.rerun()
with col_tf5:
    st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
    show_sma20 = st.checkbox("SMA 20", value=True)

tf_period, tf_interval = timeframe_map[sel_tf_label]
is_intraday_5m = (tf_interval == "5m")

# ตัวช่วยปรับหน้าต่างการมองเห็นและบาร์เลื่อน เพื่อแก้ปัญหาข้อมูล 5 นาทีซ้อนกัน
vis_col1, vis_col2, vis_col3, vis_col4 = st.columns([1.15, 1.1, 1.0, 0.9])
with vis_col1:
    default_window_opt = "ล่าสุด 80 แท่ง (ขยายชัด)" if is_intraday_5m else "ทั้งหมด (All)"
    window_opts = ["ล่าสุด 80 แท่ง (ขยายชัด)", "ล่าสุด 150 แท่ง", "ล่าสุด 300 แท่ง", "ทั้งหมด (All)"]
    sel_window_opt = st.selectbox(
        "ช่วงแท่งเทียนที่เปิดดูเริ่มต้น",
        options=window_opts,
        index=window_opts.index(default_window_opt)
    )
with vis_col2:
    auto_expand_x = st.checkbox("ขยายความกว้างอัตโนมัติ + เลื่อนแนวนอน", value=is_intraday_5m)
with vis_col3:
    show_range_slider = st.checkbox("แสดงบาร์เลื่อนช่วงเวลาด้านล่าง", value=True)
with vis_col4:
    show_sma50 = st.checkbox("แสดง SMA 50", value=False)

default_cooldown = 8 if is_intraday_5m else 4

with st.expander("🎯 ตั้งค่าสัญญาณซื้อ-ขาย (EMA + MACD + RSI โหมดลด Noise เน้นความแม่นยำ)", expanded=True):
    s_c1, s_c2, s_c3, s_c4 = st.columns(4)
    with s_c1:
        show_trade_signals = st.checkbox("แสดงจุด BUY / SELL บนกราฟ", value=True)
        min_cooldown_bars = st.number_input("เว้นระยะห่างขั้นต่ำ (แท่งเทียน)", min_value=1, max_value=50, value=default_cooldown, step=1)
    with s_c2:
        ema_fast_len = st.number_input("EMA เร็ว (Fast)", min_value=5, max_value=50, value=20, step=1)
        ema_slow_len = st.number_input("EMA ช้า (Slow)", min_value=10, max_value=120, value=50, step=1)
    with s_c3:
        ema_trend_len = st.number_input("EMA กรองเทรนด์หลัก", min_value=20, max_value=250, value=100, step=5)
        rsi_period = st.number_input("RSI Period", min_value=5, max_value=30, value=14, step=1)
    with s_c4:
        show_sub_ind = st.checkbox("แสดงแผง MACD & RSI ด้านล่าง", value=True)
        confirm_bar_close = st.checkbox("ยืนยันแท่งเทียนปิดตามทิศทาง", value=False)

hist_series_df = get_historical_series(selected_market, tf_period, tf_interval)

if not hist_series_df.empty and len(hist_series_df) >= 2:
    full_sig_df = compute_low_noise_signals(
        hist_series_df,
        ema_fast=int(ema_fast_len),
        ema_slow=int(ema_slow_len),
        ema_trend=int(ema_trend_len),
        macd_fast=12,
        macd_slow=26,
        macd_sig=9,
        rsi_len=int(rsi_period),
        min_cooldown=int(min_cooldown_bars),
        require_close_confirm=bool(confirm_bar_close)
    )

    # เลือกช่วงแท่งเทียนที่แสดงเริ่มต้น (ยังคงเก็บค่าสถิติรวมและตัดช่วงเพื่อขยายแกนราคา/แท่งเทียนให้ดูง่าย)
    if sel_window_opt == "ล่าสุด 80 แท่ง (ขยายชัด)" and len(full_sig_df) > 80:
        sig_df = full_sig_df.tail(80).reset_index(drop=True)
    elif sel_window_opt == "ล่าสุด 150 แท่ง" and len(full_sig_df) > 150:
        sig_df = full_sig_df.tail(150).reset_index(drop=True)
    elif sel_window_opt == "ล่าสุด 300 แท่ง" and len(full_sig_df) > 300:
        sig_df = full_sig_df.tail(300).reset_index(drop=True)
    else:
        sig_df = full_sig_df.reset_index(drop=True)

    price_fmt = "%.4f" if selected_market == "TFEX USD/THB" else "%.2f"
    first_close = float(sig_df["Close"].iloc[0])
    last_close = float(sig_df["Close"].iloc[-1])
    high_val = float(sig_df["High"].max())
    low_val = float(sig_df["Low"].min())
    pct_change = ((last_close - first_close) / first_close * 100.0) if first_close != 0 else 0.0

    # แถบ Metric ด้านบนกราฟ จัดระยะห่างชัดเจน ไม่ทับกัน
    m_col1, m_col2, m_col3, m_col4 = st.columns(4, gap="small")
    m_col1.metric("ราคาล่าสุด", price_fmt % last_close, f"{pct_change:+.2f}%")
    m_col2.metric("สูงสุดในช่วงที่ดู", price_fmt % high_val)
    m_col3.metric("ต่ำสุดในช่วงที่ดู", price_fmt % low_val)
    m_col4.metric("แท่งที่แสดง / ทั้งหมด", f"{len(sig_df):,} / {len(full_sig_df):,}")

    st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)

    buy_rows = sig_df[sig_df["Signal"] == "BUY"]
    sell_rows = sig_df[sig_df["Signal"] == "SELL"]
    latest_rsi = float(sig_df["RSI"].iloc[-1])
    latest_macd = float(sig_df["MACD"].iloc[-1])
    latest_macdsig = float(sig_df["MACD_Signal"].iloc[-1])
    latest_emaf = float(sig_df["EMA_Fast"].iloc[-1])
    latest_emat = float(sig_df["EMA_Trend"].iloc[-1])

    last_buy_idx = buy_rows.index[-1] if not buy_rows.empty else -1
    last_sell_idx = sell_rows.index[-1] if not sell_rows.empty else -1

    if last_buy_idx > last_sell_idx:
        latest_action_title = "🟢 แนะนำล่าสุด: BUY (เข้าซื้อสะสม/ย่อซื้อ)"
        latest_action_detail = f"ราคา {price_fmt % float(sig_df.loc[last_buy_idx, 'Close'])} | {sig_df.loc[last_buy_idx, 'Signal_Reason']}"
    elif last_sell_idx > last_buy_idx:
        latest_action_title = "🔴 แนะนำล่าสุด: SELL (ขายทำกำไร/ชอร์ตตามเทรนด์ลง)"
        latest_action_detail = f"ราคา {price_fmt % float(sig_df.loc[last_sell_idx, 'Close'])} | {sig_df.loc[last_sell_idx, 'Signal_Reason']}"
    else:
        latest_action_title = "⚪ สถานะปัจจุบัน: HOLD / รอจุดได้เปรียบ"
        latest_action_detail = "รอโครงสร้าง EMA + MACD + RSI สอดคล้องกันเพื่อลดความเสี่ยงสัญญาณหลอก"

    # แถบสถานะสัญญาณและตัวชี้วัด จัดเป็นคอลัมน์แยกอิสระ ไม่ให้ข้อความซ้อนทับกัน
    sig_c1, sig_c2, sig_c3, sig_c4 = st.columns([1.7, 0.8, 0.8, 0.8], gap="small")
    with sig_c1:
        st.markdown(
            f"""
            <div class="sig-status-box">
                <div class="sig-status-title">{latest_action_title}</div>
                <div class="sig-status-sub">{latest_action_detail}</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with sig_c2:
        ema_bias = "ขาขึ้น" if last_close >= latest_emat else "ขาลง"
        st.metric("EMA เทรนด์", ema_bias, f"Fast {price_fmt % latest_emaf}")
    with sig_c3:
        macd_bias = "ตัดขึ้น" if latest_macd >= latest_macdsig else "ตัดลง"
        st.metric("MACD", macd_bias, f"{latest_macd:+.4f}" if selected_market == "TFEX USD/THB" else f"{latest_macd:+.2f}")
    with sig_c4:
        rsi_zone = "ย่อซื้อ" if 34 <= latest_rsi <= 62 else ("ขายเด้ง" if 38 <= latest_rsi <= 68 else ("Overbought" if latest_rsi > 70 else ("Oversold" if latest_rsi < 30 else "กลาง")))
        st.metric("RSI", f"{latest_rsi:.1f}", rsi_zone)

    # ตั้งค่าระยะห่างของกราฟตามโหมดที่เลือก (ห่างกัน / มาตรฐาน / ชิดกัน)
    if sel_spacing_mode == "ห่างกัน (สบายตา / ไม่ถีบกัน)":
        v_spacing = 0.085 if show_sub_ind else 0.10
        row_heights_4 = [0.46, 0.14, 0.20, 0.20]
        row_heights_2 = [0.74, 0.26]
        chart_h = 920 if show_sub_ind else 620
        sig_offset_mult = 0.065 if is_intraday_5m else 0.055
        marker_sz = 16
        sig_font_sz = 11
        top_margin = 100
        legend_y = 1.065
    elif sel_spacing_mode == "ชิดกัน (กระชับ)":
        v_spacing = 0.022 if show_sub_ind else 0.025
        row_heights_4 = [0.53, 0.13, 0.17, 0.17]
        row_heights_2 = [0.79, 0.21]
        chart_h = 680 if show_sub_ind else 450
        sig_offset_mult = 0.032 if is_intraday_5m else 0.024
        marker_sz = 14
        sig_font_sz = 10
        top_margin = 80
        legend_y = 1.035
    else:  # มาตรฐาน
        v_spacing = 0.048 if show_sub_ind else 0.055
        row_heights_4 = [0.50, 0.14, 0.18, 0.18]
        row_heights_2 = [0.76, 0.24]
        chart_h = 780 if show_sub_ind else 520
        sig_offset_mult = 0.048 if is_intraday_5m else 0.038
        marker_sz = 15
        sig_font_sz = 10.5
        top_margin = 90
        legend_y = 1.05

    # คำนวณความกว้างกราฟอัตโนมัติให้แท่งเทียน 5 นาทีไม่ซ้อนกัน และเลื่อนซ้าย-ขวาได้
    px_per_bar = 22 if is_intraday_5m else 13
    computed_chart_w = max(1100, min(4200, int(len(sig_df) * px_per_bar))) if auto_expand_x else None

    if show_sub_ind:
        fig_hist = make_subplots(
            rows=4, cols=1,
            shared_xaxes=True,
            vertical_spacing=v_spacing,
            row_heights=row_heights_4,
            subplot_titles=("ราคา & สัญญาณซื้อ-ขาย", "Volume", "MACD (12, 26, 9)", f"RSI ({int(rsi_period)})")
        )
    else:
        fig_hist = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=v_spacing,
            row_heights=row_heights_2,
            subplot_titles=("ราคา & สัญญาณซื้อ-ขาย", "Volume")
        )

    # ใช้ index ข้อความเวลาเพื่อให้แท่ง 5 นาทีเรียงต่อกันเป็นระเบียบ ไม่มีช่องว่างกลางคืน/วันหยุดมาบีบแท่งเทียนซ้อนกัน
    x_labels = sig_df["Timestamp"].dt.strftime("%d/%m %H:%M") if is_intraday_5m else sig_df["Timestamp"].dt.strftime("%Y-%m-%d")

    if chart_style == "แท่งเทียน (Candlestick)":
        fig_hist.add_trace(
            go.Candlestick(
                x=x_labels,
                open=sig_df["Open"],
                high=sig_df["High"],
                low=sig_df["Low"],
                close=sig_df["Close"],
                name=selected_market,
                increasing_line_color="#2b8a3e",
                increasing_fillcolor="#40c057",
                decreasing_line_color="#c92a2a",
                decreasing_fillcolor="#fa5252"
            ),
            row=1, col=1
        )
    else:
        fig_hist.add_trace(
            go.Scatter(
                x=x_labels,
                y=sig_df["Close"],
                mode="lines",
                name=f"{selected_market} Close",
                line=dict(color="#1c7ed6", width=2.2)
            ),
            row=1, col=1
        )

    if show_sma20 and len(sig_df) >= 20:
        sma20_series = sig_df["Close"].rolling(window=20).mean()
        fig_hist.add_trace(
            go.Scatter(
                x=x_labels,
                y=sma20_series,
                mode="lines",
                name="SMA 20",
                line=dict(color="#f59f00", width=1.6)
            ),
            row=1, col=1
        )

    if show_sma50 and len(sig_df) >= 50:
        sma50_series = sig_df["Close"].rolling(window=50).mean()
        fig_hist.add_trace(
            go.Scatter(
                x=x_labels,
                y=sma50_series,
                mode="lines",
                name="SMA 50",
                line=dict(color="#7950f2", width=1.6, dash="dash")
            ),
            row=1, col=1
        )

    fig_hist.add_trace(
        go.Scatter(
            x=x_labels,
            y=sig_df["EMA_Fast"],
            mode="lines",
            name=f"EMA {int(ema_fast_len)}",
            line=dict(color="#0ca678", width=1.5)
        ),
        row=1, col=1
    )
    fig_hist.add_trace(
        go.Scatter(
            x=x_labels,
            y=sig_df["EMA_Trend"],
            mode="lines",
            name=f"EMA Trend {int(ema_trend_len)}",
            line=dict(color="#364fc7", width=1.7, dash="dot")
        ),
        row=1, col=1
    )

    # สัญลักษณ์ BUY และ SELL บนกราฟให้มองเห็นชัดเจน และปรับระยะเยื้องตามโหมดห่าง/ชิด
    price_span = max(high_val - low_val, last_close * 0.005)
    if show_trade_signals:
        buy_y = np.minimum(sig_df.loc[buy_rows.index, "Low"], sig_df.loc[buy_rows.index, "Close"]) - (price_span * sig_offset_mult) if not buy_rows.empty else []
        sell_y = np.maximum(sig_df.loc[sell_rows.index, "High"], sig_df.loc[sell_rows.index, "Close"]) + (price_span * sig_offset_mult) if not sell_rows.empty else []

        if not buy_rows.empty:
            fig_hist.add_trace(
                go.Scatter(
                    x=x_labels.loc[buy_rows.index],
                    y=buy_y,
                    mode="markers+text",
                    name="▲ BUY (สัญญาณซื้อ)",
                    marker=dict(symbol="triangle-up", size=marker_sz, color="#12b886", line=dict(color="#1b4332", width=1.5)),
                    text=["▲ BUY"] * len(buy_rows),
                    textposition="bottom center",
                    textfont=dict(size=sig_font_sz, color="#1b5e20", family="Arial Black"),
                    customdata=buy_rows["Signal_Reason"],
                    hovertemplate="<b>▲ BUY</b><br>ราคา: %{y:.4f}<br>เหตุผล: %{customdata}<extra></extra>"
                ),
                row=1, col=1
            )

        if not sell_rows.empty:
            fig_hist.add_trace(
                go.Scatter(
                    x=x_labels.loc[sell_rows.index],
                    y=sell_y,
                    mode="markers+text",
                    name="▼ SELL (สัญญาณขาย)",
                    marker=dict(symbol="triangle-down", size=marker_sz, color="#fa5252", line=dict(color="#7f1d1d", width=1.5)),
                    text=["▼ SELL"] * len(sell_rows),
                    textposition="top center",
                    textfont=dict(size=sig_font_sz, color="#c92a2a", family="Arial Black"),
                    customdata=sell_rows["Signal_Reason"],
                    hovertemplate="<b>▼ SELL</b><br>ราคา: %{y:.4f}<br>เหตุผล: %{customdata}<extra></extra>"
                ),
                row=1, col=1
            )

    vol_colors = [
        "#40c057" if c >= o else "#fa5252"
        for c, o in zip(sig_df["Close"], sig_df["Open"])
    ]
    fig_hist.add_trace(
        go.Bar(
            x=x_labels,
            y=sig_df["Volume"].fillna(0),
            name="Volume",
            marker_color=vol_colors,
            opacity=0.65
        ),
        row=2, col=1
    )

    if show_sub_ind:
        hist_colors = ["#2b8a3e" if v >= 0 else "#c92a2a" for v in sig_df["MACD_Hist"].fillna(0)]
        fig_hist.add_trace(
            go.Bar(
                x=x_labels,
                y=sig_df["MACD_Hist"],
                name="MACD Hist",
                marker_color=hist_colors,
                opacity=0.55
            ),
            row=3, col=1
        )
        fig_hist.add_trace(
            go.Scatter(
                x=x_labels,
                y=sig_df["MACD"],
                mode="lines",
                name="MACD",
                line=dict(color="#1c7ed6", width=1.6)
            ),
            row=3, col=1
        )
        fig_hist.add_trace(
            go.Scatter(
                x=x_labels,
                y=sig_df["MACD_Signal"],
                mode="lines",
                name="Signal",
                line=dict(color="#f59f00", width=1.5, dash="dash")
            ),
            row=3, col=1
        )

        fig_hist.add_trace(
            go.Scatter(
                x=x_labels,
                y=sig_df["RSI"],
                mode="lines",
                name="RSI",
                line=dict(color="#7950f2", width=1.8)
            ),
            row=4, col=1
        )
        fig_hist.add_hline(y=70, line_dash="dot", line_color="#c92a2a", line_width=1, row=4, col=1)
        fig_hist.add_hline(y=50, line_dash="dash", line_color="#868e96", line_width=1, row=4, col=1)
        fig_hist.add_hline(y=30, line_dash="dot", line_color="#2b8a3e", line_width=1, row=4, col=1)

    # ปรับขอบเขตแกนราคา (y-axis) ขยายอัตโนมัติให้เผื่อที่ว่างด้านบน/ล่างสำหรับป้าย ▲ BUY และ ▼ SELL
    y_pad = price_span * (sig_offset_mult + 0.08)
    y_min_auto = low_val - y_pad
    y_max_auto = high_val + y_pad

    layout_kwargs = dict(
        title=dict(
            text=f"ราคาย้อนหลัง {selected_market} • {sel_tf_label} (▲ BUY: {len(buy_rows)} | ▼ SELL: {len(sell_rows)})",
            y=0.99, x=0.0, xanchor="left", yanchor="top",
            font=dict(size=15)
        ),
        xaxis_rangeslider_visible=bool(show_range_slider),
        xaxis_rangeslider_thickness=0.05 if show_range_slider else 0.0,
        dragmode="pan",
        hovermode="x unified",
        template="plotly_white",
        height=chart_h,
        margin=dict(t=top_margin, b=45, l=55, r=40),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=legend_y,
            xanchor="left",
            x=0.0,
            bgcolor="rgba(255,255,255,0.85)",
            bordercolor="#e9ecef",
            borderwidth=1,
            font=dict(size=11.5)
        )
    )
    if computed_chart_w is not None:
        layout_kwargs["width"] = computed_chart_w

    fig_hist.update_layout(**layout_kwargs)
    fig_hist.update_annotations(font=dict(size=12.5, color="#212529"))
    fig_hist.update_yaxes(title_text="ราคา", range=[y_min_auto, y_max_auto], autorange=False, row=1, col=1)
    fig_hist.update_yaxes(title_text="Volume", row=2, col=1)
    if show_sub_ind:
        fig_hist.update_yaxes(title_text="MACD", row=3, col=1)
        fig_hist.update_yaxes(title_text="RSI", range=[0, 100], row=4, col=1)
        fig_hist.update_xaxes(title_text="วัน / เวลา", nticks=min(len(sig_df), 24), row=4, col=1)
    else:
        fig_hist.update_xaxes(title_text="วัน / เวลา", nticks=min(len(sig_df), 24), row=2, col=1)

    if auto_expand_x and computed_chart_w is not None:
        st.caption("↔️ โหมดขยายอัตโนมัติเปิดอยู่: สามารถใช้แถบเลื่อนด้านล่างกราฟ, ลากเลื่อนบนกราฟ หรือเลื่อนบาร์แนวนอนของกรอบกราฟได้ทันที")
        st.markdown('<div style="width: 100%; overflow-x: auto; border: 1px solid #e9ecef; border-radius: 8px; padding: 6px; background: #ffffff;">', unsafe_allow_html=True)
        st.plotly_chart(fig_hist, use_container_width=False, config={"scrollZoom": True, "displayModeBar": True})
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.plotly_chart(fig_hist, use_container_width=True, config={"scrollZoom": True, "displayModeBar": True})

    active_signals_df = sig_df[sig_df["Signal"].isin(["BUY", "SELL"])].tail(10).iloc[::-1]
    if not active_signals_df.empty:
        with st.expander("📋 ประวัติสัญญาณ BUY / SELL ล่าสุด (คัดกรองด้วย EMA + MACD + RSI)", expanded=True):
            sig_table_rows = []
            for _, srow in active_signals_df.iterrows():
                s_code = srow["Signal"]
                s_badge = '<span class="badge-status-open">▲ BUY</span>' if s_code == "BUY" else '<span class="badge-short-call">▼ SELL</span>'
                sig_table_rows.append({
                    "วัน / เวลา": str(srow["Timestamp"]),
                    "สัญญาณ": s_badge,
                    "ราคาปิด": price_fmt % float(srow["Close"]),
                    "RSI": f"{float(srow['RSI']):.1f}",
                    "MACD Hist": f"{float(srow['MACD_Hist']):+.4f}" if selected_market == "TFEX USD/THB" else f"{float(srow['MACD_Hist']):+.2f}",
                    "เหตุผลสัญญาณ": srow["Signal_Reason"]
                })
            st.markdown(
                f'<div class="scrollable-table-container">{pd.DataFrame(sig_table_rows).to_html(escape=False, index=False)}</div>',
                unsafe_allow_html=True
            )
else:
    st.info("ไม่สามารถโหลดข้อมูลราคาย้อนหลังสำหรับ Timeframe นี้ได้ในขณะนี้ โปรดลองเปลี่ยน Timeframe หรือกดรีเฟรชราคา")

st.markdown("<br>", unsafe_allow_html=True)

# --- ตารางจัดการข้อมูล ---
st.subheader("📋 จัดการพอร์ตข้อมูลการเทรด")
active_df_to_use = trades_df.copy()

if not trades_df.empty:
    # แสดงคำอธิบายสี Status, สีไฮไลต์แถว Open และสี Badge ของประเภทการเทรด 6 ขา
    st.markdown(
        """
        <div style="font-size: 13px; margin-bottom: 6px; display: flex; gap: 14px; flex-wrap: wrap; align-items: center;">
            <span><b>สเตตัส (Status):</b></span>
            <span class="badge-status-open">● Open</span>
            <span class="badge-status-close">■ Close</span>
            <span>|</span>
            <span><b>คำอธิบายแถว Open:</b></span>
            <span><span style="display:inline-block; width:14px; height:14px; background-color:#e9ecef; border:1px solid #adb5bd; vertical-align:middle; margin-right:4px;"></span>ปิดครบทุกสัญญาแล้ว</span>
            <span><span style="display:inline-block; width:14px; height:14px; background-color:#fff3cd; border:1px solid #ffc107; vertical-align:middle; margin-right:4px;"></span>ปิดบางส่วน (ยังไม่ครบสัญญา)</span>
        </div>
        <div style="font-size: 12px; margin-bottom: 10px; display: flex; gap: 8px; flex-wrap: wrap; align-items: center;">
            <span><b>สีประเภทการเทรด (6 ขา):</b></span>
            <span class="badge-long-fu">Long Futures</span>
            <span class="badge-short-fu">Short Futures</span>
            <span class="badge-long-call">Long Call Option</span>
            <span class="badge-short-call">Short Call Option</span>
            <span class="badge-long-put">Long Put Option</span>
            <span class="badge-short-put">Short Put Option</span>
        </div>
        """,
        unsafe_allow_html=True
    )

    if "filter_types" not in st.session_state:
        st.session_state["filter_types"] = []
    if "filter_statuses" not in st.session_state:
        st.session_state["filter_statuses"] = []
    if "filter_open_states" not in st.session_state:
        st.session_state["filter_open_states"] = []
    if "filter_strikes" not in st.session_state:
        st.session_state["filter_strikes"] = []

    all_type_options = [
        "Long Futures", "Short Futures",
        "Long Call Option", "Short Call Option",
        "Long Put Option", "Short Put Option"
    ]
    all_status_options = ["Open", "Close"]
    all_open_state_options = ["เปิดอยู่", "ปิดบางส่วน", "ปิดครบ"]

    strike_num_series = pd.to_numeric(trades_df["Strike"], errors="coerce").dropna()
    strike_label_map = {}
    all_strike_options = []
    for s_val in sorted(strike_num_series.unique().tolist()):
        s_float = float(s_val)
        label_str = f"{s_float:,.4f}" if selected_market == "TFEX USD/THB" else f"{s_float:,.2f}"
        all_strike_options.append(label_str)
        strike_label_map[label_str] = s_float

    # กรองค่าใน session_state ให้ตรงกับ options ปัจจุบันเสมอเพื่อป้องกัน Streamlit แจ้งเตือน
    valid_session_strikes = [s for s in st.session_state["filter_strikes"] if s in all_strike_options]
    if valid_session_strikes != st.session_state["filter_strikes"]:
        st.session_state["filter_strikes"] = valid_session_strikes

    f_col1, f_col2, f_col3, f_col4, f_col5 = st.columns([2.0, 1.1, 1.4, 1.5, 0.8])
    with f_col1:
        selected_filter_types = st.multiselect(
            "กรองประเภทการเทรด (เลือกได้หลายรายการ)",
            options=all_type_options,
            key="filter_types",
            placeholder="ทั้งหมด (เลือกได้หลายสัญลักษณ์)"
        )
    with f_col2:
        selected_filter_statuses = st.multiselect(
            "กรองสเตตัส (Status)",
            options=all_status_options,
            key="filter_statuses",
            placeholder="Open / Close"
        )
    with f_col3:
        selected_filter_open_states = st.multiselect(
            "กรองสถานะการปิด Open",
            options=all_open_state_options,
            key="filter_open_states",
            placeholder="เปิดอยู่ / ปิดบางส่วน / ปิดครบ"
        )
    with f_col4:
        selected_filter_strikes = st.multiselect(
            "กรอง Strike (เลือกได้หลายรายการ)",
            options=all_strike_options,
            key="filter_strikes",
            placeholder="ทุก Strike"
        )
    with f_col5:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("♻️ ล้างตัวกรอง", use_container_width=True):
            st.session_state["filter_types"] = []
            st.session_state["filter_statuses"] = []
            st.session_state["filter_open_states"] = []
            st.session_state["filter_strikes"] = []
            st.rerun()

    selected_strike_floats = [strike_label_map[lbl] for lbl in selected_filter_strikes if lbl in strike_label_map]

    close_rows_all = trades_df[trades_df["Status"] == "Close"].copy()
    close_rows_all["ID"] = pd.to_numeric(close_rows_all["ID"], errors='coerce').fillna(0).astype(int)
    close_rows_all["RefID"] = pd.to_numeric(close_rows_all["RefID"], errors='coerce').fillna(0).astype(int)
    close_rows_all["Strike"] = pd.to_numeric(close_rows_all["Strike"], errors='coerce').fillna(0.0)
    close_rows_all["Contracts"] = pd.to_numeric(close_rows_all["Contracts"], errors='coerce').fillna(0).astype(int)

    html_rows = []
    cols_list = list(trades_df.columns)
    shown_count = 0

    for idx, r in trades_df.iterrows():
        status_val = str(r.get("Status", "")).strip()
        type_val = str(r.get("Type", "")).strip()
        row_strike_val = float(pd.to_numeric(r.get("Strike", np.nan), errors='coerce')) if pd.notna(pd.to_numeric(r.get("Strike", np.nan), errors='coerce')) else None
        row_bg = ""
        row_color = ""
        status_note = ""
        open_state_category = ""

        if status_val == "Open":
            o_id = int(pd.to_numeric(r.get("ID", 0), errors='coerce') or 0)
            o_ser = str(r.get("Series", "")).strip()
            o_type = str(r.get("Type", "")).strip()
            o_stk = float(pd.to_numeric(r.get("Strike", 0.0), errors='coerce') or 0.0)
            o_qty = int(pd.to_numeric(r.get("Contracts", 0), errors='coerce') or 0)

            direct_closes = close_rows_all[close_rows_all["RefID"] == o_id]
            auto_closes = close_rows_all[
                (close_rows_all["RefID"] == 0) &
                (close_rows_all["Series"].astype(str).str.strip() == o_ser) &
                (close_rows_all["Type"].astype(str).str.strip() == o_type) &
                (('Futures' in o_type) | (np.isclose(close_rows_all["Strike"], o_stk, atol=1e-4)))
            ]

            combined_closes = pd.concat([direct_closes, auto_closes], ignore_index=True).drop_duplicates(subset=["ID"])
            c_qty_sum = int(combined_closes["Contracts"].sum()) if not combined_closes.empty else 0

            if o_qty > 0 and c_qty_sum >= o_qty:
                row_bg = "#e9ecef"
                row_color = "#495057"
                status_note = f"ปิดครบ ({c_qty_sum}/{o_qty})"
                open_state_category = "ปิดครบ"
            elif 0 < c_qty_sum < o_qty:
                row_bg = "#fff3cd"
                row_color = "#664d03"
                status_note = f"ปิดบางส่วน ({c_qty_sum}/{o_qty})"
                open_state_category = "ปิดบางส่วน"
            else:
                status_note = f"เปิดอยู่ (0/{o_qty})"
                open_state_category = "เปิดอยู่"

        # ตรวจสอบเงื่อนไขตัวกรองแบบเลือกหลายรายการ
        if selected_filter_types and type_val not in selected_filter_types:
            continue
        if selected_filter_statuses and status_val not in selected_filter_statuses:
            continue
        if selected_filter_open_states:
            if status_val != "Open" or open_state_category not in selected_filter_open_states:
                continue
        if selected_strike_floats:
            if row_strike_val is None or not any(np.isclose(row_strike_val, sf, atol=1e-4) for sf in selected_strike_floats):
                continue

        shown_count += 1
        tr_style = f' style="background-color:{row_bg}; color:{row_color};"' if row_bg else ""
        cells_html = ""
        for col in cols_list:
            val = r.get(col, "")
            if col == "Type":
                cells_html += f"<td>{get_type_badge_html(val)}</td>"
            elif col == "Status":
                cells_html += f"<td>{get_status_badge_html(val)}</td>"
            else:
                cells_html += f"<td>{val}</td>"
        cells_html += f"<td><b>{status_note}</b></td>" if status_note else "<td>-</td>"
        html_rows.append(f"<tr{tr_style}>{cells_html}</tr>")

    st.caption(f"แสดง {shown_count:,} จากทั้งหมด {len(trades_df):,} รายการ")

    headers_html = "".join([f"<th>{col}</th>" for col in cols_list]) + "<th>สถานะการปิด Open</th>"
    if html_rows:
        highlight_table_html = (
            '<div class="scrollable-table-container" style="margin-bottom: 12px;">'
            f'<table><thead><tr>{headers_html}</tr></thead><tbody>{"".join(html_rows)}</tbody></table>'
            '</div>'
        )
        st.markdown(highlight_table_html, unsafe_allow_html=True)
    else:
        st.info("ไม่พบรายการที่ตรงกับตัวกรองที่เลือก")

    with st.expander("✏️ แก้ไข / เพิ่มแถวในตาราง (Data Editor)", expanded=False):
        edited_df = st.data_editor(trades_df, num_rows="dynamic", use_container_width=True, key="editor")
        active_df_to_use = edited_df
        if st.button("💾 บันทึกตาราง"):
            save_trades_to_file(edited_df, active_portfolio)
            st.success("บันทึกสำเร็จ!")
            st.rerun()
    
    st.markdown("---")
    del_id = st.selectbox("เลือก ID ที่ต้องการลบ", options=active_df_to_use["ID"].tolist() if not active_df_to_use.empty else [])
    confirm_del = st.checkbox("ยืนยันการลบ", value=False)
    if st.button("🗑️ ลบรายการ"):
        if confirm_del:
            updated_trades = active_df_to_use[active_df_to_use["ID"] != del_id].reset_index(drop=True)
            save_trades_to_file(updated_trades, active_portfolio)
            st.success("ลบเรียบร้อย")
            st.rerun()
        else:
            st.warning("โปรดติ๊กยืนยัน")
else:
    st.info("พอร์ตว่าง")

# --- รวมพอร์ต & Archive ---
st.markdown("<br>", unsafe_allow_html=True)
st.subheader("🔀 รวมพอร์ตและประวัติ")
tab_m1, tab_m2 = st.tabs(["เลือกพอร์ตวิเคราะห์", "ประวัติ (Archive)"])

with tab_m1:
    selected_ports = st.multiselect("เลือกพอร์ต", options=available_portfolios, default=[active_portfolio])
    combined_trades_df = pd.DataFrame()
    if selected_ports:
        dfs = []
        for p in selected_ports:
            p_df = active_df_to_use.copy() if p == active_portfolio else load_trades_from_file(p)
            if not p_df.empty:
                p_df['Source_Portfolio'] = p
                dfs.append(p_df)
        if dfs:
            combined_trades_df = pd.concat(dfs, ignore_index=True)

with tab_m2:
    if os.path.exists(ARCHIVE_FILE):
        arch_df = pd.read_csv(ARCHIVE_FILE)
        if not arch_df.empty:
            arch_ports = arch_df["PortfolioSource"].unique().tolist() if "PortfolioSource" in arch_df.columns else []
            sel_arch = st.selectbox("เลือกจาก Archive", options=arch_ports)
            filt_arch = arch_df[arch_df["PortfolioSource"] == sel_arch] if sel_arch else arch_df
            st.dataframe(filt_arch, use_container_width=True)
            if st.button("📥 กู้คืนชุดนี้"):
                save_trades_to_file(filt_arch.drop(columns=["PortfolioSource", "SavedAt"], errors="ignore"), active_portfolio)
                st.success("กู้คืนสำเร็จ!")
                st.rerun()

market_trades = pd.DataFrame()
if not combined_trades_df.empty and "Market" in combined_trades_df.columns:
    market_trades = combined_trades_df[combined_trades_df["Market"] == selected_market].copy()
    if not market_trades.empty:
        market_trades["ID"] = pd.to_numeric(market_trades["ID"], errors='coerce').fillna(0).astype(int)
        market_trades["RefID"] = pd.to_numeric(market_trades["RefID"], errors='coerce').fillna(0).astype(int)

st.markdown("<br>", unsafe_allow_html=True)

# --- สรุปสัญญาแยกตามประเภท ---
st.subheader("📊 สรุปสัญญา")
if not market_trades.empty:
    types_list = ["Long Futures", "Short Futures", "Long Call Option", "Short Call Option", "Long Put Option", "Short Put Option"]
    contract_summary_data = []
    
    for t_item in types_list:
        sub_df = market_trades[market_trades["Type"] == t_item]
        total_cnt = sub_df["Contracts"].sum() if not sub_df.empty else 0
        open_rows = sub_df[sub_df["Status"] == "Open"]
        close_rows = sub_df[sub_df["Status"] == "Close"]
        open_cnt = open_rows["Contracts"].sum() if not open_rows.empty else 0
        close_cnt = close_rows["Contracts"].sum() if not close_rows.empty else 0
        net_open_cnt = max(0, open_cnt - close_cnt)
        
        contract_summary_data.append({
            "ประเภท": get_type_badge_html(t_item),
            "ทั้งหมด": int(total_cnt),
            "Open": int(open_cnt),
            "Close": int(close_cnt),
            "คงเหลือ": int(net_open_cnt)
        })
    st.markdown(pd.DataFrame(contract_summary_data).to_html(escape=False, index=False), unsafe_allow_html=True)
else:
    st.info("ไม่มีสัญญาในตลาดนี้")

st.markdown("<br>", unsafe_allow_html=True)

# --- ตาราง Streaming Option Chain (ฝั่ง Call ซ้าย - STK ตรงกลาง - ฝั่ง Put ขวา) ---
st.subheader("📺 กระดานสรุป Options แบบ Streaming (Call ซ้าย | STK กลาง | Put ขวา)")
if not market_trades.empty:
    opt_df = market_trades[market_trades["Type"].astype(str).str.contains("Call|Put", case=False, na=False)].copy()
    if not opt_df.empty:
        opt_df["Type_Clean"] = opt_df["Type"].astype(str).str.strip()
        opt_df["Series_Clean"] = opt_df["Series"].astype(str).str.strip()
        opt_df["Status_Clean"] = opt_df["Status"].astype(str).str.strip()
        opt_df["Strike_Num"] = pd.to_numeric(opt_df["Strike"], errors='coerce').fillna(0.0)
        opt_df["Premium_Num"] = pd.to_numeric(opt_df["Premium"], errors='coerce').fillna(0.0)
        opt_df["Contracts_Num"] = pd.to_numeric(opt_df["Contracts"], errors='coerce').fillna(0).astype(int)
        opt_df["ID_Num"] = pd.to_numeric(opt_df["ID"], errors='coerce').fillna(0).astype(int)
        opt_df["RefID_Num"] = pd.to_numeric(opt_df["RefID"], errors='coerce').fillna(0).astype(int)

        avail_series = ["ทั้งหมด (All Series)"] + sorted(opt_df["Series_Clean"].unique().tolist())
        sel_stream_series = st.selectbox("เลือกซีรีส์สำหรับกระดาน Streaming", options=avail_series, index=0)
        if sel_stream_series != "ทั้งหมด (All Series)":
            opt_df = opt_df[opt_df["Series_Clean"] == sel_stream_series]

        def calc_side_metrics(df_sub, target_types):
            lines_open_qty = []
            lines_open_avg = []
            lines_close_qty = []
            lines_close_avg = []
            lines_rem_qty = []
            lines_rem_avg = []

            for t_name in target_types:
                t_rows = df_sub[df_sub["Type_Clean"] == t_name]
                if t_rows.empty:
                    continue

                open_r = t_rows[t_rows["Status_Clean"] == "Open"]
                close_r = t_rows[t_rows["Status_Clean"] == "Close"]

                o_qty = int(open_r["Contracts_Num"].sum())
                c_qty = int(close_r["Contracts_Num"].sum())

                o_avg = float((open_r["Premium_Num"] * open_r["Contracts_Num"]).sum()) / o_qty if o_qty > 0 else 0.0
                c_avg = float((close_r["Premium_Num"] * close_r["Contracts_Num"]).sum()) / c_qty if c_qty > 0 else 0.0

                # คำนวณจำนวนคงเหลือและราคาเฉลี่ยคงเหลือจากการหักคู่ที่ปิดไปแต่ละรายการ Open
                rem_total_qty = 0
                rem_weighted_sum = 0.0
                for _, orow in open_r.iterrows():
                    oid = int(orow["ID_Num"])
                    o_item_qty = int(orow["Contracts_Num"])
                    o_item_prem = float(orow["Premium_Num"])

                    matched_c = close_r[
                        (close_r["RefID_Num"] == oid) |
                        ((close_r["RefID_Num"] == 0) & (close_r["Series_Clean"] == orow["Series_Clean"]))
                    ]
                    closed_for_this = int(matched_c["Contracts_Num"].sum()) if not matched_c.empty else 0
                    item_rem = max(0, o_item_qty - closed_for_this)
                    rem_total_qty += item_rem
                    rem_weighted_sum += item_rem * o_item_prem

                max_possible_rem = max(0, o_qty - c_qty)
                if rem_total_qty > max_possible_rem:
                    rem_total_qty = max_possible_rem
                    rem_weighted_sum = rem_total_qty * o_avg

                r_avg = (rem_weighted_sum / rem_total_qty) if rem_total_qty > 0 else 0.0

                if "Long Call" in t_name:
                    short_tag = '<span class="badge-long-call">L</span>'
                elif "Short Call" in t_name:
                    short_tag = '<span class="badge-short-call">S</span>'
                elif "Long Put" in t_name:
                    short_tag = '<span class="badge-long-put">L</span>'
                else:
                    short_tag = '<span class="badge-short-put">S</span>'

                lines_open_qty.append(f"{short_tag} {o_qty:,}" if o_qty > 0 else f"{short_tag} 0")
                lines_open_avg.append(f"{o_avg:,.2f}" if o_qty > 0 else "-")
                lines_close_qty.append(f"{c_qty:,}" if c_qty > 0 else "0")
                lines_close_avg.append(f"{c_avg:,.2f}" if c_qty > 0 else "-")
                lines_rem_qty.append(f"<strong>{rem_total_qty:,}</strong>" if rem_total_qty > 0 else "0")
                lines_rem_avg.append(f"<strong>{r_avg:,.2f}</strong>" if rem_total_qty > 0 else "-")

            if not lines_open_qty:
                return ["-", "-", "-", "-", "-", "-"]

            return [
                "<br>".join(lines_open_qty),
                "<br>".join(lines_open_avg),
                "<br>".join(lines_close_qty),
                "<br>".join(lines_close_avg),
                "<br>".join(lines_rem_qty),
                "<br>".join(lines_rem_avg),
            ]

        all_strikes = sorted(opt_df["Strike_Num"].unique().tolist())
        closest_atm_stk = min(all_strikes, key=lambda x: abs(x - spot_price)) if all_strikes else None

        stream_rows_html = []
        for stk_val in all_strikes:
            stk_slice = opt_df[np.isclose(opt_df["Strike_Num"], stk_val, atol=1e-4)]
            call_cells = calc_side_metrics(stk_slice, ["Long Call Option", "Short Call Option"])
            put_cells = calc_side_metrics(stk_slice, ["Long Put Option", "Short Put Option"])

            is_atm = (closest_atm_stk is not None and np.isclose(stk_val, closest_atm_stk, atol=1e-4))
            tr_open_tag = '<tr class="sc-atm-row">' if is_atm else '<tr>'

            row_str = (
                f"{tr_open_tag}"
                f'<td class="sc-cell-num">{call_cells[0]}</td>'
                f'<td class="sc-cell-num">{call_cells[1]}</td>'
                f'<td class="sc-cell-num">{call_cells[2]}</td>'
                f'<td class="sc-cell-num">{call_cells[3]}</td>'
                f'<td class="sc-cell-num">{call_cells[4]}</td>'
                f'<td class="sc-cell-num">{call_cells[5]}</td>'
                f'<td class="sc-cell-stk">{stk_val:,.2f}</td>'
                f'<td class="sc-cell-num">{put_cells[0]}</td>'
                f'<td class="sc-cell-num">{put_cells[1]}</td>'
                f'<td class="sc-cell-num">{put_cells[2]}</td>'
                f'<td class="sc-cell-num">{put_cells[3]}</td>'
                f'<td class="sc-cell-num">{put_cells[4]}</td>'
                f'<td class="sc-cell-num">{put_cells[5]}</td>'
                "</tr>"
            )
            stream_rows_html.append(row_str)

        legend_html = (
            '<div style="font-size: 12px; margin-bottom: 6px; color: #495057;">'
            '<strong>คำอธิบายสัญลักษณ์:</strong> '
            '<span class="badge-long-call">L</span> = Long Call, '
            '<span class="badge-short-call">S</span> = Short Call | '
            '<span class="badge-long-put">L</span> = Long Put, '
            '<span class="badge-short-put">S</span> = Short Put | '
            f'ไฮไลต์สีเหลืองตรงกลาง = Strike ใกล้ราคา Spot ปัจจุบัน ({spot_price:,.2f})'
            '</div>'
        )
        st.markdown(legend_html, unsafe_allow_html=True)

        thead_html = (
            "<thead>"
            "<tr>"
            '<th colspan="6" class="sc-header-call">ฝั่ง CALL (ซ้าย)</th>'
            '<th class="sc-header-stk">STRIKE</th>'
            '<th colspan="6" class="sc-header-put">ฝั่ง PUT (ขวา)</th>'
            "</tr>"
            "<tr>"
            '<th class="sc-sub-call">จำนวน<br>เปิด</th>'
            '<th class="sc-sub-call">ราคาเฉลี่ย<br>เปิด</th>'
            '<th class="sc-sub-call">จำนวน<br>ปิด</th>'
            '<th class="sc-sub-call">ราคาเฉลี่ย<br>ปิด</th>'
            '<th class="sc-sub-call">จำนวน<br>คงเหลือ</th>'
            '<th class="sc-sub-call">ราคาเฉลี่ย<br>คงเหลือ</th>'
            '<th class="sc-sub-stk">STK</th>'
            '<th class="sc-sub-put">จำนวน<br>เปิด</th>'
            '<th class="sc-sub-put">ราคาเฉลี่ย<br>เปิด</th>'
            '<th class="sc-sub-put">จำนวน<br>ปิด</th>'
            '<th class="sc-sub-put">ราคาเฉลี่ย<br>ปิด</th>'
            '<th class="sc-sub-put">จำนวน<br>คงเหลือ</th>'
            '<th class="sc-sub-put">ราคาเฉลี่ย<br>คงเหลือ</th>'
            "</tr>"
            "</thead>"
        )
        tbody_html = f"<tbody>{''.join(stream_rows_html)}</tbody>"
        streaming_table_html = (
            '<div class="streaming-chain-container">'
            f'<table class="streaming-chain-table">{thead_html}{tbody_html}</table>'
            '</div>'
        )
        st.markdown(streaming_table_html, unsafe_allow_html=True)
    else:
        st.info("ยังไม่มีรายการ Options (Call / Put) ในตลาดนี้")
else:
    st.info("ไม่มีสัญญาในตลาดนี้")

st.markdown("<br>", unsafe_allow_html=True)

# --- ตารางสรุปแยกตามประเภทการเทรดและซีรีส์ (จำนวนเปิด/ปิด ราคาเฉลี่ยเปิด/ปิด จำนวนคงเหลือ) ---
st.subheader("📑 สรุปตำแหน่งคงเหลือและราคาเฉลี่ยตามประเภท & ซีรีส์")
if not market_trades.empty:
    mt_clean = market_trades.copy()
    mt_clean["Type_Clean"] = mt_clean["Type"].astype(str).str.strip()
    mt_clean["Series_Clean"] = mt_clean["Series"].astype(str).str.strip()
    mt_clean["Status_Clean"] = mt_clean["Status"].astype(str).str.strip()
    mt_clean["Strike_Num"] = pd.to_numeric(mt_clean["Strike"], errors='coerce').fillna(0.0)
    mt_clean["Premium_Num"] = pd.to_numeric(mt_clean["Premium"], errors='coerce').fillna(0.0)
    mt_clean["Contracts_Num"] = pd.to_numeric(mt_clean["Contracts"], errors='coerce').fillna(0).astype(int)

    # กำหนดคีย์จัดกลุ่ม: Futures จัดกลุ่มตาม (Type, Series) ส่วน Options จัดกลุ่มตาม (Type, Series, Strike)
    mt_clean["Strike_Group"] = np.where(
        mt_clean["Type_Clean"].str.contains("Futures", case=False, na=False),
        -1.0,
        mt_clean["Strike_Num"]
    )

    series_summary_rows = []
    grouped = mt_clean.groupby(["Type_Clean", "Series_Clean", "Strike_Group"], sort=True)

    for (t_name, s_name, stk_grp), grp_df in grouped:
        open_grp = grp_df[grp_df["Status_Clean"] == "Open"]
        close_grp = grp_df[grp_df["Status_Clean"] == "Close"]

        open_qty_sum = int(open_grp["Contracts_Num"].sum())
        close_qty_sum = int(close_grp["Contracts_Num"].sum())
        rem_qty_sum = max(0, open_qty_sum - close_qty_sum)

        is_futures = "Futures" in t_name
        price_col = "Strike_Num" if is_futures else "Premium_Num"

        if open_qty_sum > 0:
            avg_open_val = (open_grp[price_col] * open_grp["Contracts_Num"]).sum() / open_qty_sum
            avg_open_str = f"{avg_open_val:,.4f}" if selected_market == "TFEX USD/THB" and is_futures else f"{avg_open_val:,.2f}"
        else:
            avg_open_str = "-"

        if close_qty_sum > 0:
            avg_close_val = (close_grp[price_col] * close_grp["Contracts_Num"]).sum() / close_qty_sum
            avg_close_str = f"{avg_close_val:,.4f}" if selected_market == "TFEX USD/THB" and is_futures else f"{avg_close_val:,.2f}"
        else:
            avg_close_str = "-"

        strike_display = "-" if is_futures else f"{stk_grp:,.2f}"

        series_summary_rows.append({
            "ประเภทการเทรด": get_type_badge_html(t_name),
            "ซีรีส์": s_name,
            "Strike": strike_display,
            "จำนวนเปิด": open_qty_sum,
            "จำนวนปิด": close_qty_sum,
            "ราคาเฉลี่ยเปิด": avg_open_str,
            "ราคาเฉลี่ยปิด": avg_close_str,
            "จำนวนคงเหลือ": rem_qty_sum
        })

    if series_summary_rows:
        df_series_summary = pd.DataFrame(series_summary_rows)
        st.markdown(f'<div class="scrollable-table-container">{df_series_summary.to_html(escape=False, index=False)}</div>', unsafe_allow_html=True)
    else:
        st.info("ไม่มีข้อมูลสำหรับสรุปตามซีรีส์")
else:
    st.info("ไม่มีสัญญาในตลาดนี้")

st.markdown("<br>", unsafe_allow_html=True)

# --- ตารางสรุปสถานะและ P&L ปัจจุบัน ---
st.subheader("📊 สถานะและ P&L ปัจจุบัน")
total_pnl_sum = 0.0
if not market_trades.empty:
    summary_list = []
    open_trades_df = market_trades[market_trades["Status"] == "Open"]
    close_trades_df = market_trades[market_trades["Status"] == "Close"]
    
    matched_close_ids = set()
    row_seq = 1
    
    for _, open_row in open_trades_df.iterrows():
        p_src = open_row.get("Source_Portfolio", active_portfolio)
        open_id = int(open_row["ID"])
        ser, stk, p_type = open_row["Series"], float(open_row["Strike"]), open_row["Type"]
        open_qty, open_prem = int(open_row["Contracts"]), float(open_row["Premium"])
        comm_unit_open = float(open_row["Commission"])
        
        matching_closes = close_trades_df[
            (close_trades_df["RefID"] == open_id) | 
            ((close_trades_df["RefID"] == 0) & 
             (close_trades_df["Series"] == ser) & 
             (close_trades_df["Type"] == p_type) & 
             (('Futures' in p_type) | (close_trades_df["Strike"] == stk)))
        ]
        
        for _, c_item in matching_closes.iterrows():
            matched_close_ids.add(int(c_item["ID"]))
        
        closed_qty = matching_closes["Contracts"].sum() if not matching_closes.empty else 0
        rem_qty = max(0, open_qty - closed_qty)
        type_badge_html = get_type_badge_html(p_type)
        
        rem_pnl = 0.0
        if rem_qty > 0:
            mult_qty = rem_qty * contract_multiplier
            comm_rem = comm_unit_open * rem_qty
            if p_type == "Long Futures": rem_pnl = (spot_price - stk) * mult_qty - comm_rem
            elif p_type == "Short Futures": rem_pnl = (stk - spot_price) * mult_qty - comm_rem
            elif p_type == "Long Call Option": rem_pnl = (np.maximum(0, spot_price - stk) - open_prem) * mult_qty - comm_rem
            elif p_type == "Short Call Option": rem_pnl = (open_prem - np.maximum(0, spot_price - stk)) * mult_qty - comm_rem
            elif p_type == "Long Put Option": rem_pnl = (np.maximum(0, stk - spot_price) - open_prem) * mult_qty - comm_rem
            elif p_type == "Short Put Option": rem_pnl = (open_prem - np.maximum(0, stk - spot_price)) * mult_qty - comm_rem
        
        if matching_closes.empty:
            summary_list.append({
                "ลำดับ": row_seq, "พอร์ต": p_src, "ซีรีส์": ser, "Strike": stk, "ประเภท": type_badge_html,
                "Open": f"ID {open_id} ({open_qty} สัญญา)", "Close": "", "P&L สุทธิ (บาท)": f"{round(rem_pnl, 2):,}"
            })
            row_seq += 1
        else:
            for _, c_row in matching_closes.iterrows():
                c_id = int(c_row["ID"])
                c_qty = int(c_row["Contracts"])
                c_prem = float(c_row["Premium"])
                c_strike_close = float(c_row["Strike"])
                comm_unit_close = float(c_row["Commission"])
                
                c_comm = (comm_unit_open * c_qty) + (comm_unit_close * c_qty)
                mult_c = c_qty * contract_multiplier
                
                if "Futures" in p_type:
                    c_pnl = ((c_strike_close - stk) * mult_c) - c_comm if "Long" in p_type else ((stk - c_strike_close) * mult_c) - c_comm
                else:
                    c_pnl = ((c_prem - open_prem) * mult_c) - c_comm if "Long" in p_type else ((open_prem - c_prem) * mult_c) - c_comm
                
                total_paired_pnl = rem_pnl + c_pnl
                summary_list.append({
                    "ลำดับ": row_seq, "พอร์ต": p_src, "ซีรีส์": ser, "Strike": stk, "ประเภท": type_badge_html,
                    "Open": f"ID {open_id} (เหลือ {rem_qty})" if rem_qty > 0 else f"ID {open_id} (ปิดหมด)", 
                    "Close": f"ID {c_id} ({c_qty} @ {c_strike_close if 'Futures' in p_type else c_prem})", 
                    "P&L สุทธิ (บาท)": f"{round(total_paired_pnl, 2):,}"
                })
                row_seq += 1

    unmatched_closes = close_trades_df[~close_trades_df["ID"].isin(matched_close_ids)]
    for _, c_row in unmatched_closes.iterrows():
        p_src = c_row.get("Source_Portfolio", active_portfolio)
        c_id = int(c_row["ID"])
        ser, stk, p_type = c_row["Series"], float(c_row["Strike"]), c_row["Type"]
        c_qty = int(c_row["Contracts"])
        c_prem = float(c_row["Premium"])
        c_comm = float(c_row["Commission"]) * c_qty
        mult_c = c_qty * contract_multiplier
        type_badge_html = get_type_badge_html(p_type)
        
        standalone_pnl = (c_prem * mult_c) - c_comm
        summary_list.append({
            "ลำดับ": row_seq, "พอร์ต": p_src, "ซีรีส์": ser, "Strike": stk, "ประเภท": type_badge_html,
            "Open": "-", "Close": f"ID {c_id} (Unmatched, {c_qty} สัญญา)", "P&L สุทธิ (บาท)": f"{round(standalone_pnl, 2):,}"
        })
        row_seq += 1

    summary_df = pd.DataFrame(summary_list)
    if not summary_df.empty:
        raw_pnl_list = [float(str(item["P&L สุทธิ (บาท)"]).replace(",", "")) for item in summary_list]
        total_pnl_sum = sum(raw_pnl_list)
        total_sum_row = pd.DataFrame([{
            "ลำดับ": "", "พอร์ต": "รวมทั้งหมด", "ซีรีส์": "-", "Strike": "-", "ประเภท": "-",
            "Open": "", "Close": "", "P&L สุทธิ (บาท)": f"{round(total_pnl_sum, 2):,}"
        }])
        summary_df = pd.concat([summary_df, total_sum_row], ignore_index=True)
    
    st.markdown(f'<div class="scrollable-table-container">{summary_df.to_html(escape=False, index=False)}</div>', unsafe_allow_html=True)
else:
    st.info("ไม่มีสัญญาในตลาดนี้")

st.markdown("<br>", unsafe_allow_html=True)

# --- สมุดบันทึกพอร์ต ---
st.subheader(f"📝 บันทึก: `{active_portfolio}`")
with st.form("journal_form"):
    j_title = st.text_input("หัวข้อ", "บันทึกประจำวัน")
    j_notes = st.text_area("รายละเอียด")
    if st.form_submit_button("💾 บันทึก"):
        save_journal_entry(active_portfolio, j_title, spot_price, volatility_input, total_pnl_sum, j_notes)
        st.success("บันทึกสำเร็จ!")
        st.rerun()

journal_df = load_journal(active_portfolio)
if not journal_df.empty:
    for idx, row in journal_df.iloc[::-1].iterrows():
        with st.expander(f"📌 [{row['Timestamp']}] {row['Title']} (P&L: {row['TotalPnL']:,.2f} ฿)"):
            st.markdown(f"Spot: `{row['SpotPrice']}` | Vol: `{float(row['Volatility'])*100:.2f}%`")
            st.markdown(f"> {row['Notes']}")

st.markdown("<br><br>", unsafe_allow_html=True)

# ==========================================
# กราฟที่ 1: Net Expiry Payoff (ปรับผลสรุปเป็นกลุ่มไอคอนเล็ก ตัวหนังสือใหญ่ขึ้น เพิ่มระบุราคาขอบเขต)
# ==========================================
st.subheader(f"📈 1. Payoff วันหมดอายุ ({selected_market})")
payoff_mode = st.selectbox("หน่วย", ["บาทรวม (THB)", "จุด (Points)"])

# สร้างช่วงราคาครอบคลุม พร้อมรวมราคา Spot ปัจจุบันและ Strike ทุกอันเข้าไป เพื่อป้องกัน Linear Interpolation Error ณ จุดหักมุม
base_prices = np.linspace(spot_price * 0.85, spot_price * 1.15, 300)
extra_prices = [spot_price]
if not market_trades.empty and "Strike" in market_trades.columns:
    extra_prices.extend(market_trades["Strike"].dropna().unique().tolist())

price_range = np.unique(np.sort(np.append(base_prices, extra_prices)))
total_payoff = np.zeros_like(price_range)
total_greeks = {"Delta": 0.0, "Gamma": 0.0, "Theta": 0.0, "Vega": 0.0}

today = date.today()
fig = go.Figure()

if not market_trades.empty:
    open_trades_df = market_trades[market_trades["Status"] == "Open"]
    close_trades_df = market_trades[market_trades["Status"] == "Close"]
    
    for _, open_row in open_trades_df.iterrows():
        open_id = int(open_row["ID"])
        p_type, stk, prem = open_row["Type"], float(open_row["Strike"]), float(open_row["Premium"])
        open_qty = int(open_row["Contracts"])
        comm_unit_open = float(open_row["Commission"])
        
        try:
            T = max((datetime.strptime(str(open_row["ExpiryDate"]), "%Y-%m-%d").date() - today).days, 0) / 365.0
        except:
            T = 30 / 365.0
            
        matching_closes = close_trades_df[
            (close_trades_df["RefID"] == open_id) | 
            ((close_trades_df["RefID"] == 0) & 
             (close_trades_df["Series"] == open_row["Series"]) & 
             (close_trades_df["Type"] == p_type) & 
             (('Futures' in p_type) | (close_trades_df["Strike"] == stk)))
        ]
        
        closed_qty = matching_closes["Contracts"].sum() if not matching_closes.empty else 0
        rem_qty = max(0, open_qty - closed_qty)
        
        if rem_qty > 0:
            mult_qty = (rem_qty * contract_multiplier if payoff_mode == "บาทรวม (THB)" else rem_qty)
            comm_rem = (comm_unit_open * rem_qty) if payoff_mode == "บาทรวม (THB)" else ((comm_unit_open * rem_qty) / contract_multiplier)
            payoff_rem = np.zeros_like(price_range)
            
            if p_type == "Long Futures": payoff_rem = (price_range - stk) * mult_qty - comm_rem
            elif p_type == "Short Futures": payoff_rem = (stk - price_range) * mult_qty - comm_rem
            elif p_type == "Long Call Option": payoff_rem = (np.maximum(0, price_range - stk) - prem) * mult_qty - comm_rem
            elif p_type == "Short Call Option": payoff_rem = (prem - np.maximum(0, price_range - stk)) * mult_qty - comm_rem
            elif p_type == "Long Put Option": payoff_rem = (np.maximum(0, stk - price_range) - prem) * mult_qty - comm_rem
            elif p_type == "Short Put Option": payoff_rem = (prem - np.maximum(0, stk - price_range)) * mult_qty - comm_rem
                
            total_payoff += payoff_rem
            opt_flag = "Call" if "Call" in p_type else ("Put" if "Put" in p_type else None)
            if opt_flag:
                g = bs_greeks(spot_price, stk, T, risk_free_rate, volatility_input, opt_flag)
                dir_s = 1 if "Long" in p_type else -1
                total_greeks["Delta"] += g["Delta"] * rem_qty * contract_multiplier * dir_s
                total_greeks["Gamma"] += g["Gamma"] * rem_qty * contract_multiplier * dir_s
                total_greeks["Theta"] += g["Theta"] * rem_qty * dir_s
                total_greeks["Vega"] += g["Vega"] * rem_qty * contract_multiplier * dir_s
            else:
                total_greeks["Delta"] += 1.0 * rem_qty * contract_multiplier * (1 if "Long" in p_type else -1)
            
        if not matching_closes.empty:
            for _, c_row in matching_closes.iterrows():
                c_qty = int(c_row["Contracts"])
                c_prem = float(c_row["Premium"])
                c_strike_close = float(c_row["Strike"])
                comm_unit_close = float(c_row["Commission"])
                
                c_comm = (comm_unit_open * c_qty) + (comm_unit_close * c_qty)
                c_comm_scaled = c_comm if payoff_mode == "บาทรวม (THB)" else (c_comm / contract_multiplier)
                mult_c = (c_qty * contract_multiplier if payoff_mode == "บาทรวม (THB)" else c_qty)
                
                if "Futures" in p_type:
                    locked_val = ((c_strike_close - stk) * mult_c) - c_comm_scaled if "Long" in p_type else ((stk - c_strike_close) * mult_c) - c_comm_scaled
                else:
                    locked_val = ((c_prem - prem) * mult_c) - c_comm_scaled if "Long" in p_type else ((prem - c_prem) * mult_c) - c_comm_scaled
                    
                total_payoff += np.full_like(price_range, locked_val)

be_points = []
for j in range(len(price_range) - 1):
    if total_payoff[j] * total_payoff[j+1] < 0:
        x1, x2 = price_range[j], price_range[j+1]
        y1, y2 = total_payoff[j], total_payoff[j+1]
        if y2 - y1 != 0: be_points.append(x1 - y1 * (x2 - x1) / (y2 - y1))

max_pnl_val, price_at_max = total_payoff[np.argmax(total_payoff)], price_range[np.argmax(total_payoff)]
min_pnl_val, price_at_min = total_payoff[np.argmin(total_payoff)], price_range[np.argmin(total_payoff)]
unit_label = "บาท" if payoff_mode == "บาทรวม (THB)" else "จุด"
be_str = ", ".join([f"{bp:,.2f}" for bp in be_points]) if be_points else "ไม่มี"

# กำหนดราคาซ้ายสุดและขวาสุด
left_price_val = price_range[0]
right_price_val = price_range[-1]

# --- ผลสรุป Payoff ---
st.markdown("#### 🎯 ผลสรุป Payoff")
col_card1, col_card2, col_card3, col_card4 = st.columns(4)

with col_card1:
    st.markdown(f"""
    <div class="payoff-icon-card">
        <div class="payoff-icon-box" style="background:#e6fcf5; color:#0ca678;">🟢</div>
        <div class="payoff-card-content">
            <span class="payoff-card-title">กำไรสูงสุด</span>
            <span class="payoff-card-val" style="color:#2b8a3e;">{max_pnl_val:,.2f} <span style="font-size:13px; font-weight:normal;">{unit_label}</span></span>
            <span class="payoff-card-sub">ที่ราคา {price_at_max:,.2f}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col_card2:
    st.markdown(f"""
    <div class="payoff-icon-card">
        <div class="payoff-icon-box" style="background:#fff5f5; color:#f03e3e;">🔴</div>
        <div class="payoff-card-content">
            <span class="payoff-card-title">ขาดทุนสูงสุด</span>
            <span class="payoff-card-val" style="color:#c92a2a;">{min_pnl_val:,.2f} <span style="font-size:13px; font-weight:normal;">{unit_label}</span></span>
            <span class="payoff-card-sub">ที่ราคา {price_at_min:,.2f}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col_card3:
    st.markdown(f"""
    <div class="payoff-icon-card">
        <div class="payoff-icon-box" style="background:#e7f5ff; color:#1c7ed6;">📊</div>
        <div class="payoff-card-content">
            <span class="payoff-card-title">ขอบเขต ซ้าย / ขวา</span>
            <span class="payoff-card-val" style="font-size:16px;">{total_payoff[0]:,.0f} / {total_payoff[-1]:,.0f} <span style="font-size:12px; font-weight:normal;">{unit_label}</span></span>
            <span class="payoff-card-sub">ราคา {left_price_val:,.2f} / {right_price_val:,.2f}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col_card4:
    st.markdown(f"""
    <div class="payoff-icon-card">
        <div class="payoff-icon-box" style="background:#fff9db; color:#f59f00;">💡</div>
        <div class="payoff-card-content">
            <span class="payoff-card-title">จุดคุ้มทุน (BE)</span>
            <span class="payoff-card-val" style="font-size:15px;">{be_str}</span>
            <span class="payoff-card-sub">Break-Even Point</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# วาดกราฟ Net Expiry Payoff
fig.add_trace(go.Scatter(
    x=price_range, 
    y=np.where(total_payoff >= 0, total_payoff, 0), 
    mode='lines', 
    name='Profit Zone', 
    line=dict(width=0), 
    fill='tozeroy', 
    fillcolor='rgba(40, 167, 69, 0.12)',
    showlegend=False
))

fig.add_trace(go.Scatter(
    x=price_range, 
    y=np.where(total_payoff < 0, total_payoff, 0), 
    mode='lines', 
    name='Loss Zone', 
    line=dict(width=0), 
    fill='tozeroy', 
    fillcolor='rgba(220, 53, 69, 0.10)',
    showlegend=False
))

fig.add_trace(go.Scatter(
    x=price_range, 
    y=total_payoff, 
    mode='lines', 
    name='Net Expiry Payoff', 
    line=dict(color='#2b6cb0', width=3)
))

if be_points:
    fig.add_trace(go.Scatter(x=be_points, y=[0]*len(be_points), mode='markers+text', name='Break-even', marker=dict(color='#d97706', size=9, symbol='diamond'), text=[f"BE: {bp:.2f}" for bp in be_points], textposition="bottom center"))

fig.add_hline(y=0, line_color="#4a5568", line_width=1)
fig.add_vline(x=spot_price, line_dash="dot", line_color="#e53e3e", line_width=1.5)
spot_pnl_expiry = np.interp(spot_price, price_range, total_payoff)
fig.add_annotation(x=spot_price, y=1.03, yref="paper", text=f"Spot: {spot_price:,.2f} ({spot_pnl_expiry:+,.2f})", showarrow=False, font=dict(color="#e53e3e", size=12))

fig.update_layout(
    title=dict(text=f"Net Expiry Payoff ({payoff_mode})", y=0.98, x=0.0, xanchor='left', yanchor='top'),
    xaxis_title="Underlying Price", yaxis_title=f"P&L ({payoff_mode})",
    hovermode="x unified", template="plotly_white", height=450, margin=dict(t=50, b=40, l=40, r=40),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
)
st.plotly_chart(fig, use_container_width=True)
st.markdown("<br><br>", unsafe_allow_html=True)

# ==========================================
# กราฟที่ 2: จำลอง Payoff รายวัน และปัจจัยความเสี่ยง
# ==========================================
st.subheader("⏱ 2. จำลอง Payoff รายวัน และปัจจัยความเสี่ยง")

col_sim_ctrl1, col_sim_ctrl2, col_sim_ctrl3 = st.columns([1.2, 1, 1])
with col_sim_ctrl1:
    days_pass_input = st.number_input("จำนวนวันที่ผ่านไป (Time Decay Test)", min_value=0, max_value=120, value=7, step=1)
with col_sim_ctrl2:
    vol_shift_input = st.slider("ปรับเปลี่ยน Volatility (%) (Vol Shift)", -30.0, 30.0, 5.0, step=0.5)
with col_sim_ctrl3:
    show_fill_areas = st.checkbox("เปิดแสดงสีพื้นที่ใต้เส้น (Filled Area)", value=True)

# คำนวณเส้นสภาวะทั้ง 3 แบบ
payoff_today = np.zeros_like(price_range)           # 1. เส้นปัจจุบัน (T+0)
payoff_greeks_time = np.zeros_like(price_range)    # 2. เส้นที่รวมค่ากรีก (Time Decay)
payoff_vol_shift = np.zeros_like(price_range)      # 3. เส้นที่รวม Volatility Change (%)

if not market_trades.empty:
    open_trades_sim = market_trades[market_trades["Status"] == "Open"]
    close_trades_sim = market_trades[market_trades["Status"] == "Close"]
    
    for _, open_row in open_trades_sim.iterrows():
        open_id = int(open_row["ID"])
        p_type, stk, prem = open_row["Type"], float(open_row["Strike"]), float(open_row["Premium"])
        open_qty = int(open_row["Contracts"])
        comm_unit_open = float(open_row["Commission"])
        
        matching_closes = close_trades_sim[
            (close_trades_sim["RefID"] == open_id) | 
            ((close_trades_sim["RefID"] == 0) & 
             (close_trades_sim["Series"] == open_row["Series"]) & 
             (close_trades_sim["Type"] == p_type) & 
             (('Futures' in p_type) | (close_trades_sim["Strike"] == stk)))
        ]
        
        closed_qty = matching_closes["Contracts"].sum() if not matching_closes.empty else 0
        rem_qty = max(0, open_qty - closed_qty)
        
        if rem_qty > 0:
            mult_qty = (rem_qty * contract_multiplier if payoff_mode == "บาทรวม (THB)" else rem_qty)
            comm_rem = (comm_unit_open * rem_qty) if payoff_mode == "บาทรวม (THB)" else ((comm_unit_open * rem_qty) / contract_multiplier)
            
            try:
                T_today = max((datetime.strptime(str(open_row["ExpiryDate"]), "%Y-%m-%d").date() - today).days, 0) / 365.0
            except:
                T_today = 30 / 365.0
                
            T_future = max(0.0, T_today - (days_pass_input / 365.0))
            vol_adjusted = max(0.01, volatility_input + (vol_shift_input / 100.0))
            
            # คำนวณแต่ละตำแหน่งราคาใน Price Range
            if "Futures" in p_type:
                v_fut = (price_range - stk) * mult_qty - comm_rem if "Long" in p_type else (stk - price_range) * mult_qty - comm_rem
                payoff_today += v_fut
                payoff_greeks_time += v_fut
                payoff_vol_shift += v_fut
            else:
                opt_kind = "Call" if "Call" in p_type else "Put"
                
                # 1. เส้นปัจจุบัน
                p_tod = np.array([bs_option_price(p, stk, T_today, risk_free_rate, volatility_input, opt_kind) for p in price_range])
                payoff_today += ((p_tod - prem) * mult_qty - comm_rem) if "Long" in p_type else ((prem - p_tod) * mult_qty - comm_rem)
                
                # 2. เส้นรวมค่ากรีก (Theta decay / เวลาผ่านไป)
                p_grk = np.array([bs_option_price(p, stk, T_future, risk_free_rate, volatility_input, opt_kind) for p in price_range])
                payoff_greeks_time += ((p_grk - prem) * mult_qty - comm_rem) if "Long" in p_type else ((prem - p_grk) * mult_qty - comm_rem)
                
                # 3. เส้นรวมค่า Volatility Change (%)
                p_vol = np.array([bs_option_price(p, stk, T_future, risk_free_rate, vol_adjusted, opt_kind) for p in price_range])
                payoff_vol_shift += ((p_vol - prem) * mult_qty - comm_rem) if "Long" in p_type else ((prem - p_vol) * mult_qty - comm_rem)

        # บวกผลของรายการที่ปิดไปแล้วเข้ามาด้วย
        if not matching_closes.empty:
            for _, c_row in matching_closes.iterrows():
                c_qty = int(c_row["Contracts"])
                c_prem = float(c_row["Premium"])
                c_strike_close = float(c_row["Strike"])
                comm_unit_close = float(c_row["Commission"])
                
                c_comm = (comm_unit_open * c_qty) + (comm_unit_close * c_qty)
                c_comm_scaled = c_comm if payoff_mode == "บาทรวม (THB)" else (c_comm / contract_multiplier)
                mult_c = (c_qty * contract_multiplier if payoff_mode == "บาทรวม (THB)" else c_qty)
                
                if "Futures" in p_type:
                    locked_val = ((c_strike_close - stk) * mult_c) - c_comm_scaled if "Long" in p_type else ((stk - c_strike_close) * mult_c) - c_comm_scaled
                else:
                    locked_val = ((c_prem - prem) * mult_c) - c_comm_scaled if "Long" in p_type else ((prem - c_prem) * mult_c) - c_comm_scaled
                    
                payoff_today += np.full_like(price_range, locked_val)
                payoff_greeks_time += np.full_like(price_range, locked_val)
                payoff_vol_shift += np.full_like(price_range, locked_val)

fig_daily_sim = go.Figure()

# 1. เส้นปัจจุบัน T+0 (โทนสีน้ำเงินนุ่มนวล)
fill_today = 'tozeroy' if show_fill_areas else None
fig_daily_sim.add_trace(go.Scatter(
    x=price_range, y=payoff_today,
    mode='lines',
    name='1. เส้นปัจจุบัน (T+0)',
    line=dict(color='#4c6ef5', width=2.5),
    fill=fill_today,
    fillcolor='rgba(76, 110, 245, 0.08)'
))

# 2. เส้นรวมค่ากรีก / เวลาผ่านไป (โทนสีส้มนุ่มนวล)
fill_greeks = 'tozeroy' if show_fill_areas else None
fig_daily_sim.add_trace(go.Scatter(
    x=price_range, y=payoff_greeks_time,
    mode='lines',
    name=f'2. รวมค่ากรีก (+{days_pass_input} วัน)',
    line=dict(color='#ff922b', width=2.5, dash='dash'),
    fill=fill_greeks,
    fillcolor='rgba(255, 146, 43, 0.08)'
))

# 3. เส้นรวม Volatility (%) (โทนสีม่วง/เขียวนุ่มนวล)
fill_vol = 'tozeroy' if show_fill_areas else None
fig_daily_sim.add_trace(go.Scatter(
    x=price_range, y=payoff_vol_shift,
    mode='lines',
    name=f'3. รวม Volatility ({vol_shift_input:+.1f}%)',
    line=dict(color='#20c997', width=2.5, dash='dot'),
    fill=fill_vol,
    fillcolor='rgba(32, 201, 151, 0.08)'
))

# เส้น Net Expiry เพื่อเปรียบเทียบ
fig_daily_sim.add_trace(go.Scatter(
    x=price_range, y=total_payoff,
    mode='lines',
    name='Net Expiry Payoff',
    line=dict(color='#adb5bd', width=1.5, dash='longdash')
))

fig_daily_sim.add_hline(y=0, line_color="#495057", line_width=1)
fig_daily_sim.add_vline(x=spot_price, line_dash="dot", line_color="#e53e3e", line_width=1.5)

fig_daily_sim.update_layout(
    title=dict(
        text="เปรียบเทียบ Payoff ปัจจุบัน vs การสลายตัวของเวลา (Greeks) vs ความผันผวน (Volatility Shift)",
        y=0.96,
        x=0.0,
        xanchor='left',
        yanchor='top'
    ),
    xaxis_title="Underlying Price",
    yaxis_title=f"P&L ({payoff_mode})",
    hovermode="x unified",
    template="plotly_white",
    height=520,
    margin=dict(t=70, b=80, l=40, r=40),
    legend=dict(
        orientation="h",
        yanchor="top",
        y=-0.22,
        xanchor="center",
        x=0.5
    )
)

st.plotly_chart(fig_daily_sim, use_container_width=True)

st.markdown("<br><br>", unsafe_allow_html=True)

# ==========================================
# สรุป Greeks
# ==========================================
st.subheader("📐 สรุป Greeks พอร์ต")
g1, g2, g3, g4 = st.columns(4)
g1.metric("Delta", f"{total_greeks['Delta']:,.2f}")
g2.metric("Gamma", f"{total_greeks['Gamma']:,.4f}")
g3.metric("Theta (Daily)", f"{total_greeks['Theta']:,.2f} ฿")
g4.metric("Vega", f"{total_greeks['Vega']:,.2f}")
