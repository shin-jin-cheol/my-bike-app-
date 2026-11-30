"""SEOUL 따릉이 NAV - 서울시 공공자전거 대여소 현황 Streamlit 앱.

실행: streamlit run app.py
인증키: .env 에 SEOUL_API_KEY=발급받은키 를 적는다(.env.example 참고).
"""
import base64
import hashlib
import os
from datetime import datetime, timezone, timedelta
from html import escape
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import pydeck as pdk
import streamlit as st
from dotenv import load_dotenv

from bike_api import BikeAPIError, fetch_stations


# ---------- 화면 디자인 ----------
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

/* theme (instead of .streamlit/config.toml) */
.stApp { background:#F5F7F6; color:#17212B; }
[data-testid="stToolbar"] { display:none; }
[data-testid="stBaseButton-primary"] { background-color:#16734B !important; border-color:#16734B !important; color:#fff !important; }
[data-testid="stBaseButton-primary"]:hover { background-color:#0F5A3A !important; border-color:#0F5A3A !important; }
[data-testid="stCheckbox"] label:has(input:checked) > span:first-child { background-color:#16734B !important; border-color:#16734B !important; }
[data-testid="stTextInput"] div:focus-within { border-color:#16734B; }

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


# ---------- 대여소 지도 ----------
def pin_icon(color):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="48" height="64" viewBox="0 0 48 64">
    <path d="M24 62C19 53 3 36 3 24a21 21 0 1 1 42 0c0 12-16 29-21 38Z" fill="{color}" stroke="white" stroke-width="3"/>
    <circle cx="24" cy="24" r="8" fill="white"/></svg>'''
    return {"url": "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode(),
            "width": 48, "height": 64, "anchorX": 24, "anchorY": 62}


def count_label(count):
    return f'{int(count)}대' if pd.notna(count) else '확인할 수 없음'


def make_deck(frame, focus_id=None):
    records = []
    for row in frame.to_dict('records'):
        count = row['parkingBikeTotCnt']
        color = GREEN if pd.notna(count) and count > 0 else GRAY
        if row['stationId'] == focus_id:
            color = BLUE
        row['count_label'] = count_label(count)
        row['pin'] = pin_icon(color)
        # 미터 단위: 축소하면 작아지고 확대하면 커진다 (픽셀 범위는 아래에서 제한)
        row['pin_size'] = 80 if row['stationId'] == focus_id else 50
        records.append(row)
    focused = frame[frame['stationId'] == focus_id]
    if len(focused):
        point = focused.iloc[0]
        view = pdk.ViewState(latitude=float(point['lat']), longitude=float(point['lon']), zoom=16, pitch=0)
    elif len(frame) == 1 or (frame['lat'].nunique() == 1 and frame['lon'].nunique() == 1):
        view = pdk.ViewState(latitude=float(frame.iloc[0]['lat']), longitude=float(frame.iloc[0]['lon']), zoom=16)
    else:
        view = pdk.data_utils.compute_view(frame[['lon', 'lat']].values.tolist(), view_proportion=0.8)
        view.zoom = max(9, min(16, view.zoom))
    return pdk.Deck(
        layers=[pdk.Layer('IconLayer', id='station-pins', data=records,
                          get_icon='pin', get_position='[lon, lat]', get_size='pin_size',
                          size_units='"meters"',  # 따옴표: pydeck이 필드 참조식(@@=)으로 바꾸지 않게 함
                          size_min_pixels=8, size_max_pixels=40,
                          pickable=True, auto_highlight=True)],
        initial_view_state=view, map_provider='carto', map_style=pdk.map_styles.LIGHT,
        tooltip={'html': '<b>{stationName}</b><br/>대여 가능 <b>{count_label}</b>',
                 'style': {'fontSize': '14px', 'backgroundColor': '#17212B', 'color': 'white',
                           'borderRadius': '10px', 'padding': '8px 12px'}},
    )


def focus_station(station_id):
    st.session_state.map_focus = station_id


def station_card(row):
    count = row['parkingBikeTotCnt']
    available = pd.notna(count) and count > 0
    badge = '<span class="st-badge ok">대여 가능</span>' if available else '<span class="st-badge none">대여 불가</span>'
    number = (f'<div class="st-count">{int(count)}<small>대</small></div>' if pd.notna(count)
              else '<div class="st-count" style="color:#68717D;font-size:1.4rem">대수 확인 불가</div>')
    st.markdown(
        f'<div class="st-card">{badge}<div class="st-name">{escape(row["stationName"])}</div>'
        f'<div style="font-size:.82rem;color:#5B6672;font-weight:600">대여 가능한 자전거</div>{number}'
        f'<div class="st-meta">대여소 ID {escape(str(row["stationId"]))}<br>'
        f'위도 {row["lat"]:.6f} · 경도 {row["lon"]:.6f}</div></div>',
        unsafe_allow_html=True)
    url = f"https://map.kakao.com/link/to/{quote(row['stationName'], safe='')},{row['lat']},{row['lon']}"
    st.link_button('카카오맵 길찾기', url, type='primary', width='stretch')
    if st.session_state.get('map_focus') is not None:
        st.button('전체 지도로 돌아가기', on_click=focus_station, args=(None,), width='stretch')


def top_stations(frame):
    st.markdown('<p class="panel-hint">핀을 누르거나 아래 대여소를 고르면 상세 정보가 표시됩니다.</p>',
                unsafe_allow_html=True)
    st.markdown('**자전거가 많은 대여소 TOP 5**')
    top = frame.dropna(subset=['parkingBikeTotCnt']).nlargest(5, 'parkingBikeTotCnt')
    if top.empty:
        st.caption('표시할 대여소가 없습니다.')
    for rank, row in enumerate(top.itertuples(), 1):
        st.button(f"{rank}. {row.stationName} · {int(row.parkingBikeTotCnt)}대", key=f'top_{row.stationId}',
                  on_click=focus_station, args=(row.stationId,), width='stretch')


def show_station_map(frame):
    options = [None] + frame.sort_values('stationName')['stationId'].tolist()
    names = dict(zip(frame['stationId'], frame['stationName']))
    if st.session_state.get('map_focus') not in options:
        st.session_state.map_focus = None
    map_col, side_col = st.columns([2, 1], gap='medium')
    with map_col:
        focus = st.selectbox('확대해서 볼 대여소', options=options, key='map_focus',
                             format_func=lambda value: '검색 결과 전체 보기' if value is None else names[value])
        st.markdown(
            f'<div class="legend"><span><i style="background:{GREEN}"></i>대여 가능</span>'
            f'<span><i style="background:{GRAY}"></i>0대 · 미확인</span>'
            f'<span><i style="background:{BLUE}"></i>선택한 대여소</span></div>', unsafe_allow_html=True)
        identity = '|'.join(map(str, options)) + ':' + str(focus)
        chart_key = 'station_map_' + hashlib.sha256(identity.encode()).hexdigest()[:16]
        event = st.pydeck_chart(make_deck(frame, focus), height=560, key=chart_key,
                                on_select='rerun', selection_mode='single-object',
                                alt='서울시 대여소 좌표에 핀으로 표시한 지도. 대여소 목록에서도 위치를 선택할 수 있습니다.')
        st.caption('핀의 끝이 서울시에서 제공한 대여소 위치입니다.  \n개별 자전거의 GPS 위치는 제공하지 않습니다.')
    picked = event.selection.get('objects', {}).get('station-pins', [])
    detail_id = picked[0].get('stationId') if picked else focus
    details = frame[frame['stationId'] == detail_id]
    with side_col:
        if len(details):
            station_card(details.iloc[0])
        else:
            top_stations(frame)


# ---------- 앱 본문 ----------
st.set_page_config(page_title="SEOUL 따릉이 NAV", page_icon=":material/pedal_bike:", layout="wide")
inject_css()

# 로컬: .env 의 값을 환경변수로 읽는다. 배포: Streamlit Secrets 값이 환경변수로 설정된다.
load_dotenv(Path(__file__).parent / ".env")
api_key = os.getenv("SEOUL_API_KEY", "").strip()
if not api_key:
    try:
        api_key = str(st.secrets.get("SEOUL_API_KEY", "")).strip()
    except FileNotFoundError:
        pass
if not api_key:
    header()
    st.info("API 키 설정이 필요합니다. 앱 폴더의 .env 파일에 서울시 인증키를 입력하세요.")
    st.code("SEOUL_API_KEY=발급받은인증키", language="bash")
    st.caption(".env.example 을 .env 로 복사해 = 뒤에 키를 붙이고, 앱을 새로고침하세요.")
    st.stop()


@st.cache_data(ttl=60, max_entries=4, show_spinner=False)
def load_data(key):
    rows = fetch_stations(key)
    columns = ["stationId", "stationName", "parkingBikeTotCnt", "stationLatitude", "stationLongitude"]
    if not rows:
        return pd.DataFrame(columns=columns), datetime.now(timezone(timedelta(hours=9)))
    frame = pd.DataFrame(rows)
    if not set(columns).issubset(frame.columns):
        raise BikeAPIError("필수 대여소 정보가 누락되어 표시할 수 없습니다.")
    for column in columns[2:]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame.loc[frame["parkingBikeTotCnt"] < 0, "parkingBikeTotCnt"] = float("nan")
    frame["stationName"] = frame["stationName"].fillna("").astype(str)
    frame = frame.drop_duplicates("stationId")
    return frame, datetime.now(timezone(timedelta(hours=9)))


def select_availability():
    if st.session_state.available_only:
        st.session_state.empty_only = False


def select_empty():
    if st.session_state.empty_only:
        st.session_state.available_only = False


with st.sidebar:
    st.markdown('<div class="side-brand">SEOUL 따릉이 NAV</div>', unsafe_allow_html=True)
    st.subheader("대여소 찾기")
    query = st.text_input(
        "대여소 이름", placeholder="예: 여의도, 서울역",
        help="찾으려는 대여소 이름이나 장소를 입력하세요. 이름, 전화번호 등 개인정보는 입력하지 마세요.",
    )
    st.caption("대여소 이름이나 장소만 입력해 주세요.  \n개인정보는 입력하지 마세요.")
    st.markdown("**필터**")
    available_only = st.checkbox("대여 가능한 곳만 보기", key="available_only", on_change=select_availability)
    empty_only = st.checkbox("자전거가 0대인 대여소만 보기", key="empty_only", on_change=select_empty)
    st.divider()
    if st.button("최신 정보로 새로고침", type="primary", width="stretch"):
        load_data.clear()
    st.markdown('<p class="refresh-warn">화면은 자동으로 갱신되지 않습니다.<br>출발 전에 새로고침해 주세요.</p>',
                unsafe_allow_html=True)
    with st.expander("이용 안내"):
        st.write("이 앱은 서울시에서 제공하는 대여소 정보를 보여줍니다. AI가 대여량을 예측하는 서비스는 아닙니다.")
        st.write("자전거 수는 조회 후에도 달라질 수 있습니다. 대여할 때는 따릉이 공식 앱에서 다시 확인하세요.")
        st.write("서울시 데이터 제공이 늦어지거나 연결이 끊기면 최신 정보를 확인하지 못할 수 있습니다.")

try:
    with st.spinner("서울시 대여소 정보를 불러오는 중입니다..."):
        data, fetched_at = load_data(api_key)
except BikeAPIError as error:
    header()
    st.error(str(error))
    st.button("다시 시도", type="primary", on_click=load_data.clear)
    st.stop()

header(fetched_at)
if data.empty:
    st.info("서울시 API에서 반환한 대여소가 없습니다.")
    st.stop()

filtered = data[data["stationName"].str.contains(query.strip(), case=False, regex=False)].copy()
if available_only:
    filtered = filtered[filtered["parkingBikeTotCnt"] > 0]
elif empty_only:
    filtered = filtered[filtered["parkingBikeTotCnt"] == 0]

bikes = int(filtered["parkingBikeTotCnt"].sum())
open_count = int((filtered["parkingBikeTotCnt"] > 0).sum())
c1, c2, c3, c4 = st.columns(4)
c1.metric("검색된 대여소", f"{len(filtered):,}곳")
c2.metric("확인된 자전거", f"{bikes:,}대")
c3.metric("대여 가능한 대여소", f"{open_count:,}곳")
c4.metric("대여 가능 비율", f"{open_count / len(filtered):.0%}" if len(filtered) else "-")
if filtered.empty:
    st.info("검색 결과가 없습니다. 검색어나 필터를 바꿔보세요.")
    st.stop()

if filtered["parkingBikeTotCnt"].isna().any():
    st.warning("자전거 수를 확인할 수 없는 대여소가 있습니다. 합계에서 제외했습니다.")
map_data = filtered.rename(columns={"stationLatitude": "lat", "stationLongitude": "lon"})
map_data = map_data[map_data["lat"].between(37, 38) & map_data["lon"].between(126, 128)]
section("대여소 지도")
if not map_data.empty:
    show_station_map(map_data)
else:
    st.info("표시 가능한 좌표가 없습니다.")
if len(map_data) < len(filtered):
    st.caption("좌표가 없거나 서울 주변 범위를 벗어난 대여소는 지도에서 제외했습니다.")

section("대여소 목록")
table = filtered[["stationName", "parkingBikeTotCnt", "stationId"]].sort_values("parkingBikeTotCnt", ascending=False)
table.insert(1, "상태", table["parkingBikeTotCnt"].map(
    lambda n: "대여 가능" if pd.notna(n) and n > 0 else ("0대" if pd.notna(n) else "확인 불가")))
table = table.rename(columns={"stationName": "대여소", "parkingBikeTotCnt": "대여 가능 대수", "stationId": "대여소 ID"})
top_count = table["대여 가능 대수"].max()
st.dataframe(
    table, hide_index=True, width="stretch", height=420,
    column_config={
        "대여 가능 대수": st.column_config.ProgressColumn(
            "대여 가능 대수", format="%d대", min_value=0,
            max_value=int(top_count) if pd.notna(top_count) and top_count > 0 else 1),
    },
)
footer()
