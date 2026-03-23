import streamlit as st
import yfinance as yf
import pandas as pd
import pandas_ta as ta
import plotly.graph_objects as go
import requests

st.set_page_config(page_title="Commodity Scanner V3", layout="wide")
st.title("💎 Commodity Scanner V3")

commodities = {
    "Gold": "GC=F",
    "Silver": "SI=F",
    "Crude Oil": "CL=F",
    "Natural Gas": "NG=F",
    "Copper": "HG=F"
}

timeframe = st.selectbox("Timeframe", ["1h", "1d", "1wk"])
scan = st.button("Scan Market")

def get_data(symbol):
    df = yf.download(symbol, period="1y", interval=timeframe)
    df['EMA50'] = ta.ema(df['Close'], length=50)
    df['RSI'] = ta.rsi(df['Close'], length=14)
    df['ATR'] = ta.atr(df['High'], df['Low'], df['Close'])
    df['ADX'] = ta.adx(df['High'], df['Low'], df['Close'])['ADX_14']
    bb = ta.bbands(df['Close'])
    df = pd.concat([df, bb], axis=1)
    df['VolMA'] = ta.sma(df['Volume'], length=20)
    return df

def analyze(df):
    last = df.iloc[-1]
    score = 0

    if last['Close'] > last['EMA50']:
        score += 1
    if last['RSI'] < 40:
        score += 1
    if last['Close'] < last['BBL_20_2.0']:
        score += 1
    if last['Volume'] > last['VolMA']:
        score += 1
    if last['ADX'] > 25:
        score += 1

    if score >= 4:
        signal = "BUY"
    elif score <= 1:
        signal = "SELL"
    else:
        signal = "NEUTRAL"

    return score, signal, last['Close']

results = []

if scan:
    for name, ticker in commodities.items():
        df = get_data(ticker)
        score, signal, price = analyze(df)
        results.append([name, price, score, signal])

    st.table(pd.DataFrame(results, columns=["Asset", "Price", "Score", "Signal"]))

selected = st.selectbox("Chart", list(commodities.keys()))
df = get_data(commodities[selected])

fig = go.Figure()
fig.add_trace(go.Candlestick(
    x=df.index,
    open=df['Open'],
    high=df['High'],
    low=df['Low'],
    close=df['Close']
))
fig.add_trace(go.Scatter(x=df.index, y=df['EMA50'], name="EMA50"))
st.plotly_chart(fig, use_container_width=True)