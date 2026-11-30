"""Station pins positioned at the coordinates supplied by Seoul, plus the detail side panel."""
import base64
import hashlib
from html import escape
from urllib.parse import quote

import pandas as pd
import pydeck as pdk
import streamlit as st

from ui import BLUE, GRAY, GREEN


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
