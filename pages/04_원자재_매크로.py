import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
from datetime import datetime

st.set_page_config(page_title="원자재 & 매크로 분석", layout="wide", page_icon="🛢️")

MACRO_ASSETS = {
    "금 선물 (GC=F)": "GC=F",
    "원유 WTI (CL=F)": "CL=F",
    "천연가스 (NG=F)": "NG=F",
    "구리 선물 (HG=F)": "HG=F",
    "달러인덱스 (DX-Y.NYB)": "DX-Y.NYB",
    "달러/원 환율 (KRW=X)": "KRW=X",
    "미국 10년물 국채금리 (^TNX)": "^TNX",
    "S&P 500 (^GSPC)": "^GSPC",
}

st.title("🛢️ 원자재 & 매크로 지표 대시보드")
st.caption("데이터 출처: Yahoo Finance (yfinance) | 금리는 수익률(%) 기준입니다.")

st.sidebar.header("⚙️ 분석 설정")
selected_names = st.sidebar.multiselect(
    "분석할 지표 선택",
    options=list(MACRO_ASSETS.keys()),
    default=["금 선물 (GC=F)", "원유 WTI (CL=F)", "달러/원 환율 (KRW=X)", "미국 10년물 국채금리 (^TNX)"]
)

period_options = {"1개월": "1mo", "3개월": "3mo", "6개월": "6mo", "1년": "1y", "2년": "2y", "5년": "5y", "연초 이후": "ytd"}
period_label = st.sidebar.selectbox("조회 기간", list(period_options.keys()), index=3)
period = period_options[period_label]

st.sidebar.markdown("---")
show_ma = st.sidebar.checkbox("이동평균선 표시 (20/60일)", value=True)
st.sidebar.markdown("---")
st.sidebar.info("📌 원자재, 환율, 금리, 대표 주가지수를 함께 비교해 매크로 흐름을 파악합니다.")

if not selected_names:
    st.warning("좌측 사이드바에서 최소 1개 이상의 지표를 선택해주세요.")
    st.stop()

@st.cache_data(ttl=600)
def load_history(ticker, period):
    return yf.Ticker(ticker).history(period=period)

data_store = {}
for name in selected_names:
    ticker = MACRO_ASSETS[name]
    data_store[name] = load_history(ticker, period)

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
        st.metric(label=name, value=f"{last_price:,.2f}", delta=f"{change:,.2f} ({pct_change:.2f}%)")

st.markdown("---")
st.subheader("📈 개별 지표 상세 차트")
tabs = st.tabs(selected_names)
for tab, name in zip(tabs, selected_names):
    with tab:
        df = data_store[name].copy()
        if df.empty:
            st.error(f"{name} 데이터를 불러올 수 없습니다.")
            continue
        df["MA20"] = df["Close"].rolling(20).mean()
        df["MA60"] = df["Close"].rolling(60).mean()

        has_volume = "Volume" in df.columns and df["Volume"].sum() > 0
        n_rows = 2 if has_volume else 1
        row_heights = [0.75, 0.25] if has_volume else [1.0]
        titles = [f"{name} 추이"] + (["거래량"] if has_volume else [])

        fig = make_subplots(rows=n_rows, cols=1, shared_xaxes=True, row_heights=row_heights,
                             vertical_spacing=0.05, subplot_titles=titles)
        fig.add_trace(go.Candlestick(x=df.index, open=df["Open"], high=df["High"],
                                      low=df["Low"], close=df["Close"], name="가격"), row=1, col=1)
        if show_ma:
            fig.add_trace(go.Scatter(x=df.index, y=df["MA20"], name="MA20", line=dict(width=1.2, color="orange")), row=1, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df["MA60"], name="MA60", line=dict(width=1.2, color="green")), row=1, col=1)

        if has_volume:
            colors = ["red" if r["Close"] >= r["Open"] else "blue" for _, r in df.iterrows()]
            fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="거래량", marker_color=colors), row=2, col=1)

        fig.update_layout(height=650, xaxis_rangeslider_visible=False, template="plotly_white",
                           legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                           margin=dict(l=10, r=10, t=60, b=10))
        st.plotly_chart(fig, use_container_width=True)

st.markdown("---")
st.subheader("🔄 지표 간 변동률 비교 (기준일 = 0%)")
fig_compare = go.Figure()
for name in selected_names:
    df = data_store[name]
    if df.empty:
        continue
    normalized = (df["Close"] / df["Close"].iloc[0] - 1) * 100
    fig_compare.add_trace(go.Scatter(x=df.index, y=normalized, mode="lines", name=name))
fig_compare.update_layout(height=500, template="plotly_white", yaxis_title="변동률 (%)", xaxis_title="날짜",
                           legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                           margin=dict(l=10, r=10, t=40, b=10))
st.plotly_chart(fig_compare, use_container_width=True)

st.markdown("---")
st.subheader("🔗 지표 간 상관관계 (일별 변동률 기준)")
returns_df = pd.DataFrame()
for name in selected_names:
    df = data_store[name]
    if not df.empty:
        returns_df[name] = df["Close"].pct_change()
if returns_df.shape[1] > 1:
    corr = returns_df.corr()
    fig_corr = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1, aspect="auto")
    fig_corr.update_layout(height=500, margin=dict(l=10, r=10, t=30, b=10))
    st.plotly_chart(fig_corr, use_container_width=True)
else:
    st.info("상관관계 분석을 위해 2개 이상의 지표를 선택해주세요.")

st.caption(f"마지막 업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
