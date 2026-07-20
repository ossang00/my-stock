import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
from datetime import datetime

st.set_page_config(page_title="빅테크 & 플랫폼 분석", layout="wide", page_icon="💻")

BIGTECH_STOCKS = {
    "애플 (AAPL)": "AAPL",
    "마이크로소프트 (MSFT)": "MSFT",
    "구글 (GOOGL)": "GOOGL",
    "아마존 (AMZN)": "AMZN",
    "메타 (META)": "META",
    "넷플릭스 (NFLX)": "NFLX",
    "네이버 (035420.KS)": "035420.KS",
    "카카오 (035720.KS)": "035720.KS",
}

st.title("💻 빅테크 & 플랫폼 기업 분석 대시보드")
st.caption("데이터 출처: Yahoo Finance (yfinance)")

st.sidebar.header("⚙️ 분석 설정")
selected_names = st.sidebar.multiselect(
    "분석할 종목 선택",
    options=list(BIGTECH_STOCKS.keys()),
    default=["애플 (AAPL)", "마이크로소프트 (MSFT)", "구글 (GOOGL)", "메타 (META)", "네이버 (035420.KS)"]
)

period_options = {"1개월": "1mo", "3개월": "3mo", "6개월": "6mo", "1년": "1y", "2년": "2y", "5년": "5y", "연초 이후": "ytd"}
period_label = st.sidebar.selectbox("조회 기간", list(period_options.keys()), index=3)
period = period_options[period_label]

st.sidebar.markdown("---")
show_ma = st.sidebar.checkbox("이동평균선 표시 (20/60/120일)", value=True)
show_rsi = st.sidebar.checkbox("RSI 지표 표시", value=True)
st.sidebar.markdown("---")
st.sidebar.info("📌 미국 빅테크와 국내 대표 플랫폼 기업을 함께 비교합니다.")

if not selected_names:
    st.warning("좌측 사이드바에서 최소 1개 이상의 종목을 선택해주세요.")
    st.stop()

@st.cache_data(ttl=600)
def load_history(ticker, period):
    return yf.Ticker(ticker).history(period=period)

@st.cache_data(ttl=1800)
def load_info(ticker):
    try:
        return yf.Ticker(ticker).info
    except Exception:
        return {}

def calc_rsi(series, window=14):
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(window).mean()
    avg_loss = loss.rolling(window).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

data_store, info_store = {}, {}
for name in selected_names:
    ticker = BIGTECH_STOCKS[name]
    data_store[name] = load_history(ticker, period)
    info_store[name] = load_info(ticker)

st.subheader("📊 실시간 요약")
cols = st.columns(len(selected_names))
for i, name in enumerate(selected_names):
    df = data_store[name]
    if df.empty:
        with cols[i]:
            st.metric(label=name, value="데이터 없음")
        continue
    last_price = df["Close"].iloc[-1]
    prev_price = df["Close"].iloc[-2] if len(df) > 1 else last_price
    pct_change = (last_price - prev_price) / prev_price * 100 if prev_price != 0 else 0
    with cols[i]:
        st.metric(label=name, value=f"{last_price:,.2f}", delta=f"{pct_change:.2f}%")

st.markdown("---")
st.subheader("💰 밸류에이션 및 펀더멘털 비교")
rows = []
for name in selected_names:
    info = info_store[name]
    rows.append({
        "종목": name,
        "현재가": info.get("currentPrice", np.nan),
        "시가총액(억$)": round(info.get("marketCap", 0) / 1e8, 1) if info.get("marketCap") else np.nan,
        "PER": round(info.get("trailingPE", np.nan), 2) if info.get("trailingPE") else np.nan,
        "선행PER": round(info.get("forwardPE", np.nan), 2) if info.get("forwardPE") else np.nan,
        "매출성장률(%)": round(info.get("revenueGrowth", 0) * 100, 2) if info.get("revenueGrowth") else np.nan,
        "영업이익률(%)": round(info.get("operatingMargins", 0) * 100, 2) if info.get("operatingMargins") else np.nan,
        "52주 최고": info.get("fiftyTwoWeekHigh", np.nan),
        "52주 최저": info.get("fiftyTwoWeekLow", np.nan),
    })
st.dataframe(pd.DataFrame(rows).set_index("종목"), use_container_width=True)

st.markdown("---")
st.subheader("📈 개별 종목 기술적 분석")
tabs = st.tabs(selected_names)
for tab, name in zip(tabs, selected_names):
    with tab:
        df = data_store[name].copy()
        if df.empty:
            st.error(f"{name} 데이터를 불러올 수 없습니다.")
            continue
        df["MA20"] = df["Close"].rolling(20).mean()
        df["MA60"] = df["Close"].rolling(60).mean()
        df["MA120"] = df["Close"].rolling(120).mean()
        df["RSI"] = calc_rsi(df["Close"])

        n_rows = 2 + (1 if show_rsi else 0)
        row_heights = [0.6, 0.2] + ([0.2] if show_rsi else [])
        titles = [f"{name} 주가 및 이동평균선", "거래량"] + (["RSI (14일)"] if show_rsi else [])

        fig = make_subplots(rows=n_rows, cols=1, shared_xaxes=True, row_heights=row_heights,
                             vertical_spacing=0.05, subplot_titles=titles)
        fig.add_trace(go.Candlestick(x=df.index, open=df["Open"], high=df["High"],
                                      low=df["Low"], close=df["Close"], name="가격"), row=1, col=1)
        if show_ma:
            fig.add_trace(go.Scatter(x=df.index, y=df["MA20"], name="MA20", line=dict(width=1.2, color="orange")), row=1, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df["MA60"], name="MA60", line=dict(width=1.2, color="green")), row=1, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df["MA120"], name="MA120", line=dict(width=1.2, color="purple")), row=1, col=1)

        colors = ["red" if r["Close"] >= r["Open"] else "blue" for _, r in df.iterrows()]
        fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="거래량", marker_color=colors), row=2, col=1)

        if show_rsi:
            fig.add_trace(go.Scatter(x=df.index, y=df["RSI"], name="RSI", line=dict(color="brown")), row=3, col=1)
            fig.add_hline(y=70, line_dash="dash", line_color="red", row=3, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="blue", row=3, col=1)

        fig.update_layout(height=750, xaxis_rangeslider_visible=False, template="plotly_white",
                           legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                           margin=dict(l=10, r=10, t=60, b=10))
        st.plotly_chart(fig, use_container_width=True)

st.markdown("---")
st.subheader("🔄 종목 간 수익률 비교 (기준일 = 0%)")
fig_compare = go.Figure()
for name in selected_names:
    df = data_store[name]
    if df.empty:
        continue
    normalized = (df["Close"] / df["Close"].iloc[0] - 1) * 100
    fig_compare.add_trace(go.Scatter(x=df.index, y=normalized, mode="lines", name=name))
fig_compare.update_layout(height=500, template="plotly_white", yaxis_title="수익률 (%)", xaxis_title="날짜",
                           legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                           margin=dict(l=10, r=10, t=40, b=10))
st.plotly_chart(fig_compare, use_container_width=True)

st.caption(f"마지막 업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
