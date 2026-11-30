"""Service-style look: global CSS, brand header and footer."""
from html import escape

import streamlit as st

GREEN = "#16734B"
GRAY = "#68717D"
BLUE = "#235FD3"

BIKE_SVG = """<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2"
stroke-linecap="round" stroke-linejoin="round"><circle cx="5.5" cy="17" r="3.5"/><circle cx="18.5" cy="17" r="3.5"/>
<path d="M15 6h2l1.5 11M5.5 17 9 9h6l-6.5 8M9 9 8 6H6"/></svg>"""

CSS = """
<style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css');
html, body, .stApp, .stMarkdown, input, textarea, button, label, [data-testid="stMetric"] {
  font-family: 'Pretendard Variable', Pretendard, -apple-system, 'Malgun Gothic', sans-serif !important;
}
.block-container { padding-top: 1.6rem; padding-bottom: 2rem; max-width: 1400px; }
header[data-testid="stHeader"] { background: transparent; }
footer { visibility: hidden; }

/* brand header */
.nav-hero { display:flex; justify-content:space-between; align-items:center; gap:16px; flex-wrap:wrap;
  background: linear-gradient(120deg, #0F5A3A 0%, #16734B 55%, #2A9466 100%);
  color:#fff; border-radius:18px; padding:20px 26px; margin-bottom:18px;
  box-shadow: 0 8px 24px rgba(22,115,75,.18); }
.nav-brand { display:flex; align-items:center; gap:14px; }
.nav-logo { width:46px; height:46px; border-radius:14px; background:rgba(255,255,255,.16);
  display:flex; align-items:center; justify-content:center; }
.nav-title { font-size:1.45rem; font-weight:800; letter-spacing:-.02em; line-height:1.2; }
.nav-sub { font-size:.92rem; opacity:.85; margin-top:2px; }
.nav-live { display:flex; align-items:center; gap:8px; background:rgba(255,255,255,.14);
  border:1px solid rgba(255,255,255,.25); border-radius:999px; padding:7px 14px; font-size:.88rem; font-weight:600; }
.nav-dot { width:8px; height:8px; border-radius:50%; background:#7CF0B4; box-shadow:0 0 0 4px rgba(124,240,180,.25); }

/* KPI cards: same size, label and value each on one line */
[data-testid="stMetric"] { background:#fff; border:1px solid #E4E9E6; border-radius:16px;
  box-shadow:0 2px 10px rgba(23,33,43,.04); padding:14px 18px; min-width:0;
  height:108px; box-sizing:border-box; display:flex; flex-direction:column; justify-content:center; }
[data-testid="stMetricLabel"] p { font-size:clamp(.78rem, 1.05vw, .88rem); color:#5B6672; font-weight:600; }
[data-testid="stMetricValue"] { font-size:clamp(1.15rem, 2vw, 1.7rem); font-weight:800; color:#17212B; }
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] *, [data-testid="stMetricValue"], [data-testid="stMetricValue"] * {
  white-space:nowrap !important; overflow:visible !important; text-overflow:clip !important; }

/* section titles */
.sec-title { font-size:1.08rem; font-weight:750; color:#17212B; margin:22px 0 8px; display:flex; align-items:center; gap:8px; }
.sec-title:before { content:''; width:4px; height:18px; border-radius:2px; background:#16734B; display:inline-block; }

/* map legend */
.legend { display:flex; gap:14px; flex-wrap:wrap; font-size:.84rem; color:#4A5561; margin:2px 0 8px; }
.legend span { display:inline-flex; align-items:center; gap:6px; }
.legend i { width:10px; height:10px; border-radius:50%; display:inline-block; }
[data-testid="stDeckGlJsonChart"] { border-radius:16px; overflow:hidden; border:1px solid #E4E9E6; }

/* station detail card */
.st-card { margin-bottom:16px; background:#fff; border:1px solid #E4E9E6; border-radius:16px; padding:20px; box-shadow:0 2px 10px rgba(23,33,43,.05); }
.st-name { font-size:1.15rem; font-weight:800; color:#17212B; line-height:1.35; margin:8px 0 14px; }
.st-badge { display:inline-block; font-size:.78rem; font-weight:700; padding:4px 10px; border-radius:999px; }
.st-badge.ok { background:#E5F4EC; color:#16734B; }
.st-badge.none { background:#EEF0F2; color:#68717D; }
.st-count { font-size:2.4rem; font-weight:850; color:#16734B; letter-spacing:-.03em; }
.st-count small { font-size:1rem; font-weight:600; color:#5B6672; margin-left:4px; }
.st-meta { font-size:.8rem; color:#7A8590; margin-top:12px; line-height:1.6; }
.panel-hint { font-size:.86rem; color:#5B6672; margin:0 0 10px; }

/* buttons: wrap long labels instead of cutting them with ... */
[data-testid="stButton"] button, [data-testid="stLinkButton"] a { height:auto; min-height:2.6rem; padding:8px 14px; }
[data-testid="stButton"] button *, [data-testid="stLinkButton"] a * {
  white-space:normal !important; overflow:visible !important; text-overflow:clip !important; word-break:keep-all; line-height:1.35; }

/* sidebar */
section[data-testid="stSidebar"] { background:#fff; border-right:1px solid #E4E9E6; }
.refresh-warn { color:#D93025; font-size:.86rem; font-weight:700; line-height:1.6; margin:6px 0 4px; }
.side-brand { font-weight:800; font-size:1.05rem; color:#16734B; margin-bottom:6px; }

.nav-footer { margin-top:28px; padding-top:16px; border-top:1px solid #E4E9E6; font-size:.8rem; color:#7A8590; line-height:1.7; }
.nav-footer a { color:#16734B; text-decoration:none; font-weight:600; }
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def header(fetched_at=None):
    live = (f'<div class="nav-live"><span class="nav-dot"></span>{fetched_at:%m월 %d일 %H:%M} 조회 기준</div>'
            if fetched_at else "")
    st.markdown(
        f'<div class="nav-hero"><div class="nav-brand"><div class="nav-logo">{BIKE_SVG}</div>'
        f'<div><div class="nav-title">SEOUL 따릉이 NAV</div>'
        f'<div class="nav-sub">서울 공공자전거 대여소별 자전거 현황</div></div></div>{live}</div>',
        unsafe_allow_html=True)


def section(title):
    st.markdown(f'<div class="sec-title">{escape(title)}</div>', unsafe_allow_html=True)


def footer():
    st.markdown(
        '<div class="nav-footer">데이터 출처: 서울 열린데이터광장 공공자전거 실시간 대여정보 · '
        '<a href="https://data.seoul.go.kr/dataList/OA-15493/A/1/datasetView.do" target="_blank">API 안내</a><br>'
        '자전거 수는 조회 후에도 달라질 수 있습니다.<br>대여 전 따릉이 공식 앱에서 다시 확인하세요.<br>'
        '이 서비스는 예측 서비스가 아니며, 서울시가 제공한 정보를 그대로 보여줍니다.</div>',
        unsafe_allow_html=True)
