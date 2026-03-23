import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from streamlit_autorefresh import st_autorefresh
import streamlit.components.v1 as components
def check_password():
    def password_entered():
        if st.session_state["password"] == "Concept25,": # <--- TADY SI ZMĚŇ HESLO
            st.session_state["password_correct"] = True
            del st.session_state["password"]
        else:
            st.session_state["password_correct"] = False

    if "password_correct" not in st.session_state:
        st.text_input("Zadej heslo pro přístup k terminálu", type="password", on_change=password_entered, key="password")
        return False
    elif not st.session_state["password_correct"]:
        st.text_input("Špatné heslo, zkus to znovu", type="password", on_change=password_entered, key="password")
        st.error("😕 Přístup zamítnut")
        return False
    else:
        return True

if not check_password():
    st.stop() # Zastaví zbytek aplikace, dokud není heslo správně
# ------------------------------
# --- 1. KONFIGURACE A AUTO-REFRESH (60s) ---
st.set_page_config(page_title="PRO Market Intelligence", layout="wide")
st_autorefresh(interval=60000, key="global_refresh")

st.markdown("""
    <style>
    .main { background-color: #0e1117; }
    [data-testid="stMetricValue"] { font-size: 1.4rem; color: #00ffcc; }
    .stMetric { background-color: #1e2130; padding: 10px; border-radius: 8px; border: 1px solid #333; }
    </style>
    """, unsafe_allow_html=True)

# --- 2. SEZNAM AKTIV ---
assets = {
    "Zlato": "GC=F", "Stříbro": "SI=F", "Ropa": "CL=F", 
    "S&P 500": "ES=F", "Nasdaq": "NQ=F", "Bitcoin": "BTC-USD"
}

# --- 3. FUNKCE PRO DATA ---
def get_data(symbol, period="60d", interval="1d"):
    try:
        df = yf.download(symbol, period=period, interval=interval, progress=False)
        if df.empty: return None
        if isinstance(df.columns, pd.MultiIndex): 
            df.columns = df.columns.get_level_values(0)
        
        # Indikátory
        df['EMA50'] = df['Close'].ewm(span=50, adjust=False).mean()
        df['MA20'] = df['Close'].rolling(window=20).mean()
        df['Std'] = df['Close'].rolling(window=20).std()
        df['BBL'] = df['MA20'] - (df['Std'] * 2)
        df['BBU'] = df['MA20'] + (df['Std'] * 2)
        
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        df['RSI'] = 100 - (100 / (1 + (gain/loss)))
        
        # MACD
        exp1 = df['Close'].ewm(span=12, adjust=False).mean()
        exp2 = df['Close'].ewm(span=26, adjust=False).mean()
        df['MACD_Hist'] = exp1 - exp2 - (exp1 - exp2).ewm(span=9, adjust=False).mean()
        
        return df
    except:
        return None

# --- 4. ZVUKOVÉ UPOZORNĚNÍ (JS) ---
def play_sound():
    components.html("""
        <audio autoplay><source src="https://www.soundjay.com" type="audio/mpeg"></audio>
    """, height=0)

# --- 5. SIDEBAR: EKONOMICKÝ KALENDÁŘ ---
st.sidebar.title("🗓️ Kalendář zpráv")

with st.sidebar:
    # Opravený TradingView widget
    components.html("""
        <div class="tradingview-widget-container">
          <div class="tradingview-widget-container__widget"></div>
          <script type="text/javascript" src="https://s3.tradingview.com" async>
          {
          "colorTheme": "dark",
          "isTransparent": true,
          "width": "100%",
          "height": "400",
          "locale": "cs",
          "importanceFilter": "-1,0,1"
          }
          </script>
        </div>
    """, height=420)
    
    st.sidebar.markdown("---")
    st.sidebar.info("⏱️ Auto-obnova aktivní (60s)")

# --- 6. GLOBÁLNÍ SKENER ---
st.title("🌐 Globální Market Intelligence")
new_signal = False

cols = st.columns(len(assets))
for i, (name, ticker) in enumerate(assets.items()):
    data = get_data(ticker)
    if data is not None:
        last = data.iloc[-1]
        # Bezpečné získání čísel přes .squeeze() a float()
        price = float(last['Close'].squeeze())
        rsi = float(last['RSI'].squeeze())
        bbl = float(last['BBL'].squeeze())
        bbu = float(last['BBU'].squeeze())
        
        status = "⚖️ Neutral"
        if price < bbl and rsi < 35: 
            status = "🚀 NÁKUP"
            new_signal = True
        elif price > bbu and rsi > 65: 
            status = "📉 PRODEJ"
            new_signal = True
            
        with cols[i]:
            st.metric(name, f"${price:,.1f}", status)

if new_signal:
    play_sound()
    st.toast("⚠️ Nový obchodní signál detekován!", icon="🔥")

# --- 7. DETAILNÍ GRAF ---
st.markdown("---")
selected = st.selectbox("Vyber aktivum pro detailní analýzu:", list(assets.keys()))
df = get_data(assets[selected], "1y", "1d")

if df is not None:
    # 3-patrový graf (Cena, RSI, MACD)
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, 
                        vertical_spacing=0.03, row_heights=[0.5, 0.25, 0.25])
    
    # 1. Patro: Svíčky
    fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], 
                                 low=df['Low'], close=df['Close'], name="Cena"), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df['EMA50'], name="Trend (EMA50)", line=dict(color='orange')), row=1, col=1)
    
    # 2. Patro: RSI
    fig.add_trace(go.Scatter(x=df.index, y=df['RSI'], name="RSI", line=dict(color='#00ffcc')), row=2, col=1)
    fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)
    
    # 3. Patro: MACD
    colors = ['#00ffcc' if float(v) > 0 else '#ff4b4b' for v in df['MACD_Hist']]
    fig.add_trace(go.Bar(x=df.index, y=df['MACD_Hist'], name="MACD", marker_color=colors), row=3, col=1)
    
    fig.update_layout(height=850, template="plotly_dark", xaxis_rangeslider_visible=False,
                      margin=dict(l=50, r=50, t=30, b=30))
    st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("Data se nepodařilo načíst. Zkus jiné aktivum.")



