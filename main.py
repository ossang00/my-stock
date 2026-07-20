import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta

st.set_page_config(page_title="글로벌 주요 주식 대시보드", layout="wide")

# ---------------------------
# 종목 목록 (국가별 주요 지수 & 종목)
# ---------------------------
TICKERS = {
    "🇺🇸 S&P 500": "^GSPC",
    "🇺🇸 나스닥": "^IXIC",
    "🇺🇸 다우존스": "^DJI",
    "🇰🇷 코스피": "^KS11",
    "🇰🇷 코스닥": "^KQ11",
    "🇯🇵 니케이225": "^N225",
    "🇭🇰 항셍지수": "^HSI",
    "🇨🇳 상해종합": "000001.SS",
    "🇬🇧 FTSE 100": "^FTSE",
    "🇩🇪 DAX": "^GDAXI",
    "🇫🇷 CAC 40": "^FCHI",
    "🇮🇳 SENSEX": "^BSESN",
    "애플 (AAPL)": "AAPL",
    "마이크로소프트 (MSFT)": "MSFT",
    "엔비디아 (NVDA)": "NVDA",
    "구글 (GOOGL)": "GOOGL",
    "아마존 (AMZN)": "AMZN",
    "테슬라 (TSLA)": "TSLA",
    "삼성전자 (005930.KS)": "005930.KS",
}

st.title("🌐 글로벌 주요 주식 대시보드")
st.caption("데이터 출처: Yahoo Finance (yfinance)")

# ---------------------------
# 사이드바 설정
# ---------------------------
st.sidebar.header("설정")

selected_names = st.sidebar.multiselect(
    "조회할 종목/지수 선택",
    options=list(TICKERS.keys()),
    default=["🇺🇸 S&P 500", "🇰🇷 코스피", "🇯🇵 니케이225", "애플 (AAPL)"]
)

period_options = {
    "1개월": "1mo",
    "3개월": "3mo",
    "6개월": "6mo",
    "1년": "1y",
    "2년": "2y",
    "5년": "5y",
    "연초 이후": "ytd",
}
period_label = st.sidebar.selectbox("조회 기간", list(period_options.keys()), index=3)
period = period_options[period_label]

chart_type = st.sidebar.radio("차트 종류", ["캔들스틱", "라인"], index=0)

show_volume = st.sidebar.checkbox("거래량 표시", value=True)

st.sidebar.markdown("---")
st.sidebar.info("좌측에서 종목과 기간을 선택하면 아래 대시보드가 갱신됩니다.")

if not selected_names:
    st.warning("좌측 사이드바에서 최소 1개 이상의 종목을 선택해주세요.")
    st.stop()

# ---------------------------
# 데이터 로드 함수
# ---------------------------
@st.cache_data(ttl=600)
def load_data(ticker, period):
    df = yf.Ticker(ticker).history(period=period)
    return df

@st.cache_data(ttl=600)
def load_info(ticker):
    try:
        info = yf.Ticker(ticker).fast_info
        return info
    except Exception:
        return None

# ---------------------------
# 요약 카드 (현재가 / 등락률)
# ---------------------------
st.subheader("📊 요약")
cols = st.columns(len(selected_names))

summary_data = {}

for i, name in enumerate(selected_names):
    ticker = TICKERS[name]
    df = load_data(ticker, period)
    summary_data[name] = df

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
            delta=f"{change:,.2f} ({pct_change:.2f}%)"
        )

st.markdown("---")

# ---------------------------
# 개별 차트
# ---------------------------
st.subheader("📈 상세 차트")

tabs = st.tabs(selected_names)

for tab, name in zip(tabs, selected_names):
    with tab:
        ticker = TICKERS[name]
        df = summary_data[name]

        if df.empty:
            st.error(f"{name} 데이터를 불러올 수 없습니다.")
            continue

        if show_volume:
            fig = make_subplots(
                rows=2, cols=1,
                shared_xaxes=True,
                row_heights=[0.75, 0.25],
                vertical_spacing=0.03,
                subplot_titles=(f"{name} 가격", "거래량")
            )
        else:
            fig = make_subplots(rows=1, cols=1, subplot_titles=(f"{name} 가격",))

        if chart_type == "캔들스틱":
            fig.add_trace(
                go.Candlestick(
                    x=df.index,
                    open=df["Open"],
                    high=df["High"],
                    low=df["Low"],
                    close=df["Close"],
                    name=name
                ),
                row=1, col=1
            )
        else:
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df["Close"],
                    mode="lines",
                    name=name,
                    line=dict(width=2)
                ),
                row=1, col=1
            )

        if show_volume:
            colors = [
                "red" if row["Close"] >= row["Open"] else "blue"
                for _, row in df.iterrows()
            ]
            fig.add_trace(
                go.Bar(x=df.index, y=df["Volume"], name="거래량", marker_color=colors),
                row=2, col=1
            )

        fig.update_layout(
            height=650,
            xaxis_rangeslider_visible=False,
            template="plotly_white",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=10, r=10, t=60, b=10),
        )

        st.plotly_chart(fig, use_container_width=True)

        with st.expander("원본 데이터 보기"):
            st.dataframe(df.sort_index(ascending=False), use_container_width=True)

# ---------------------------
# 비교 차트 (정규화된 수익률)
# ---------------------------
st.markdown("---")
st.subheader("🔄 종목 간 수익률 비교 (기준일 = 0%)")

fig_compare = go.Figure()

for name in selected_names:
    df = summary_data[name]
    if df.empty:
        continue
    normalized = (df["Close"] / df["Close"].iloc[0] - 1) * 100
    fig_compare.add_trace(
        go.Scatter(
            x=df.index,
            y=normalized,
            mode="lines",
            name=name
        )
    )

fig_compare.update_layout(
    height=500,
    template="plotly_white",
    yaxis_title="수익률 (%)",
    xaxis_title="날짜",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    margin=dict(l=10, r=10, t=40, b=10),
)

st.plotly_chart(fig_compare, use_container_width=True)

st.caption(f"마지막 업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
