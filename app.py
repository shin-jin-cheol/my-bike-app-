import os
from pathlib import Path
from datetime import datetime, timezone, timedelta

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from bike_api import BikeAPIError, fetch_stations
from station_map import show_station_map
import ui

st.set_page_config(page_title="SEOUL 따릉이 NAV", page_icon=str(Path(__file__).with_name("blank_icon.png")), layout="wide")
ui.inject_css()

# 로컬: .env 의 값을 환경변수로 읽는다. 배포: Streamlit Secrets 값이 환경변수로 설정된다.
load_dotenv(Path(__file__).parent / ".env")
api_key = os.getenv("SEOUL_API_KEY", "").strip()
if not api_key:
    try:
        api_key = str(st.secrets.get("SEOUL_API_KEY", "")).strip()
    except FileNotFoundError:
        pass
if not api_key:
    ui.header()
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
    ui.header()
    st.error(str(error))
    st.button("다시 시도", type="primary", on_click=load_data.clear)
    st.stop()

ui.header(fetched_at)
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
ui.section("대여소 지도")
if not map_data.empty:
    show_station_map(map_data)
else:
    st.info("표시 가능한 좌표가 없습니다.")
if len(map_data) < len(filtered):
    st.caption("좌표가 없거나 서울 주변 범위를 벗어난 대여소는 지도에서 제외했습니다.")

ui.section("대여소 목록")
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
ui.footer()
