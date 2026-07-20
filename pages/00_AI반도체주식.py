import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
from datetime import datetime

st.set_page_config(page_title="AI 반도체 주식 분석", layout="wide", page_icon="🤖")

# ---------------------------
# AI 반도체 관련 종목 목록
# ---------------------------
AI_CHIP_STOCKS = {
    "엔비디아 (NVDA)": "NVDA",
    "AMD (AMD)": "AMD",
    "TSMC (TSM)": "TSM",
    "인텔 (INTC)": "INTC",
    "브로드컴 (AVGO)": "AVGO",
    "퀄컴 (QCOM)": "QCOM",
    "마이크론 (MU)": "MU",
    "ASML (ASML)": "ASML",
    "ARM 홀딩스 (ARM)": "ARM",
    "마벨 테크놀로지 (MRVL)": "MRVL",
    "SK하이닉스 (000660.KS)": "000660.KS",
    "삼성전자 (005930.KS)": "005930.KS",
    "온세미 (ON)": "ON",
    "텍사스인스트루먼트 (TXN)": "TXN",
    "램리서치 (LRCX)": "LRCX",
    "어플라이드머티리얼즈 (AMAT)": "AMAT",
}

st.title("🤖 AI 반도체 주식 전문 분석 대시보드")
st.caption("데이터 출처: Yahoo Finance (yfinance) | 실시간 시세는 최대 15분 지연될 수 있습니다.")

# ---------------------------
# 사이드바
# ---------------------------
st.sidebar.header("⚙️ 분석 설정")

selected_names = st.sidebar.multiselect(
    "분석할 AI 반도체 종목 선택",
    options=list(AI_CHIP_STOCKS.keys()),
    default=["엔비디아 (NVDA)", "AMD (AMD)", "TSMC (TSM)", "브로드컴 (AVGO)", "SK하이닉스 (000660.KS)"]
)

period_options = {
    "1개월": "1mo", "3개월": "3mo", "6개월": "6mo",
    "1년": "1y", "2년": "2y", "5년": "5y", "연초 이후": "ytd",
}
period_label = st.sidebar.selectbox("조회 기간", list(period_options.keys()), index=3)
period = period_options[period_label]

st.sidebar.markdown("---")
show_ma = st.sidebar.checkbox("이동평균선 표시 (20/60/120일)", value=True)
show_rsi = st.sidebar.checkbox("RSI 지표 표시", value=True)

st.sidebar.markdown("---")
st.sidebar.info("📌 이 대시보드는 GPU, 파운드리, 메모리, 팹리스 등 AI 반도체 밸류체인 전반의 종목을 다룹니다.")

if not selected_names:
    st.warning("좌측 사이드바에서 최소 1개 이상의 종목을 선택해주세요.")
    st.stop()

tickers = [AI_CHIP_STOCKS[n] for n in selected_names]

# ---------------------------
# 데이터 로드 함수
# ---------------------------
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
    rsi = 100 - (100 / (1 + rs))
    return rsi

data_store = {}
info_store = {}
for name in selected_names:
    ticker = AI_CHIP_STOCKS[name]
    data_store[name] = load_history(ticker, period)
    info_store[name] = load_info(ticker)

# ---------------------------
# 1. 요약 카드
# ---------------------------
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
    change = last_price - prev_price
    pct_change = (change / prev_price * 100) if prev_price != 0 else 0
    with cols[i]:
        st.metric(
            label=name,
            value=f"{last_price:,.2f}",
            delta=f"{pct_change:.2f}%"
        )

st.markdown("---")

# ---------------------------
# 2. 밸류에이션 비교 테이블
# ---------------------------
st.subheader("💰 밸류에이션 및 펀더멘털 비교")

valuation_rows = []
for name in selected_names:
    info = info_store[name]
    valuation_rows.append({
        "종목": name,
        "현재가": info.get("currentPrice", np.nan),
        "시가총액(억$)": round(info.get("marketCap", 0) / 1e8, 1) if info.get("marketCap") else np.nan,
        "PER": round(info.get("trailingPE", np.nan), 2) if info.get("trailingPE") else np.nan,
        "선행PER": round(info.get("forwardPE", np.nan), 2) if info.get("forwardPE") else np.nan,
        "PBR": round(info.get("priceToBook", np.nan), 2) if info.get("priceToBook") else np.nan,
        "매출성장률(%)": round(info.get("revenueGrowth", 0) * 100, 2) if info.get("revenueGrowth") else np.nan,
        "영업이익률(%)": round(info.get("operatingMargins", 0) * 100, 2) if info.get("operatingMargins") else np.nan,
        "52주 최고": info.get("fiftyTwoWeekHigh", np.nan),
        "52주 최저": info.get("fiftyTwoWeekLow", np.nan),
        "배당수익률(%)": round(info.get("dividendYield", 0) * 100, 2) if info.get("dividendYield") else 0.0,
    })

val_df = pd.DataFrame(valuation_rows).set_index("종목")
st.dataframe(val_df, use_container_width=True)

st.markdown("---")

# ---------------------------
# 3. 개별 종목 상세 차트 (가격 + MA + 거래량 + RSI)
# ---------------------------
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

        n_rows = 1 + 1 + (1 if show_rsi else 0)
        row_heights = [0.6, 0.2] + ([0.2] if show_rsi else [])

        subplot_titles = [f"{name} 주가 및 이동평균선", "거래량"] + (["RSI (14일)"] if show_rsi else [])

        fig = make_subplots(
            rows=n_rows, cols=1,
            shared_xaxes=True,
            row_heights=row_heights,
            vertical_spacing=0.05,
            subplot_titles=subplot_titles
        )

        fig.add_trace(go.Candlestick(
            x=df.index, open=df["Open"], high=df["High"],
            low=df["Low"], close=df["Close"], name="가격"
        ), row=1, col=1)

        if show_ma:
            fig.add_trace(go.Scatter(x=df.index, y=df["MA20"], name="MA20", line=dict(width=1.2, color="orange")), row=1, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df["MA60"], name="MA60", line=dict(width=1.2, color="green")), row=1, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df["MA120"], name="MA120", line=dict(width=1.2, color="purple")), row=1, col=1)

        colors = ["red" if row["Close"] >= row["Open"] else "blue" for _, row in df.iterrows()]
        fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="거래량", marker_color=colors), row=2, col=1)

        if show_rsi:
            fig.add_trace(go.Scatter(x=df.index, y=df["RSI"], name="RSI", line=dict(color="brown")), row=3, col=1)
            fig.add_hline(y=70, line_dash="dash", line_color="red", row=3, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="blue", row=3, col=1)

        fig.update_layout(
            height=750,
            xaxis_rangeslider_visible=False,
            template="plotly_white",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=10, r=10, t=60, b=10),
        )
        st.plotly_chart(fig, use_container_width=True)

        info = info_store[name]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("PER", f"{info.get('trailingPE', 'N/A')}")
        c2.metric("PBR", f"{info.get('priceToBook', 'N/A')}")
        c3.metric("영업이익률", f"{round(info.get('operatingMargins', 0)*100, 2) if info.get('operatingMargins') else 'N/A'}%")
        c4.metric("매출성장률", f"{round(info.get('revenueGrowth', 0)*100, 2) if info.get('revenueGrowth') else 'N/A'}%")

st.markdown("---")

# ---------------------------
# 4. 수익률 비교 (정규화)
# ---------------------------
st.subheader("🔄 종목 간 수익률 비교 (기준일 = 0%)")

fig_compare = go.Figure()
for name in selected_names:
    df = data_store[name]
    if df.empty:
        continue
    normalized = (df["Close"] / df["Close"].iloc[0] - 1) * 100
    fig_compare.add_trace(go.Scatter(x=df.index, y=normalized, mode="lines", name=name))

fig_compare.update_layout(
    height=500, template="plotly_white",
    yaxis_title="수익률 (%)", xaxis_title="날짜",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    margin=dict(l=10, r=10, t=40, b=10),
)
st.plotly_chart(fig_compare, use_container_width=True)

st.markdown("---")

# ---------------------------
# 5. 상관관계 히트맵
# ---------------------------
st.subheader("🔗 종목 간 상관관계 (일별 수익률 기준)")

returns_df = pd.DataFrame()
for name in selected_names:
    df = data_store[name]
    if not df.empty:
        returns_df[name] = df["Close"].pct_change()

if not returns_df.empty and returns_df.shape[1] > 1:
    corr = returns_df.corr()
    fig_corr = px.imshow(
        corr, text_auto=".2f", color_continuous_scale="RdBu_r",
        zmin=-1, zmax=1, aspect="auto"
    )
    fig_corr.update_layout(height=500, margin=dict(l=10, r=10, t=30, b=10))
    st.plotly_chart(fig_corr, use_container_width=True)
else:
    st.info("상관관계 분석을 위해 2개 이상의 종목을 선택해주세요.")

st.markdown("---")

# ---------------------------
# 6. 시가총액 비교 (버블 차트)
# ---------------------------
st.subheader("🏢 시가총액 vs PER 비교")

bubble_rows = []
for name in selected_names:
    info = info_store[name]
    mcap = info.get("marketCap", 0)
    per = info.get("trailingPE", 0)
    if mcap and per:
        bubble_rows.append({
            "종목": name,
            "시가총액(억$)": mcap / 1e8,
            "PER": per,
            "영업이익률(%)": round(info.get("operatingMargins", 0) * 100, 2) if info.get("operatingMargins") else 0,
        })

if bubble_rows:
    bubble_df = pd.DataFrame(bubble_rows)
    fig_bubble = px.scatter(
        bubble_df, x="PER", y="시가총액(억$)", size="시가총액(억$)",
        color="종목", hover_name="종목",
        text="종목", size_max=60,
        labels={"PER": "PER (배)", "시가총액(억$)": "시가총액 (억 달러)"}
    )
    fig_bubble.update_traces(textposition="top center")
    fig_bubble.update_layout(height=550, template="plotly_white", margin=dict(l=10, r=10, t=30, b=10))
    st.plotly_chart(fig_bubble, use_container_width=True)
else:
    st.info("밸류에이션 데이터가 부족하여 버블 차트를 표시할 수 없습니다.")

st.caption(f"마지막 업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
