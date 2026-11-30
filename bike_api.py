import time
from urllib.parse import quote
import requests

RETRIES = 3  # 서울시 서버가 잠깐 응답하지 않을 때를 대비해 다시 시도한다


class BikeAPIError(Exception):
    pass


def fetch_stations(api_key):
    """Fetch every page. Never expose a URL containing the API key in errors."""
    rows = []
    for start in range(1, 20001, 1000):
        url = f"http://openapi.seoul.go.kr:8088/{quote(api_key, safe='')}/json/bikeList/{start}/{start + 999}/"
        for attempt in range(RETRIES):
            try:
                response = requests.get(url, timeout=(5, 20))
                response.raise_for_status()
                payload = response.json()
                break
            except (requests.RequestException, ValueError):
                if attempt == RETRIES - 1:
                    raise BikeAPIError("서울시 API에 연결하지 못했습니다. 서울시 서버가 잠시 응답하지 않을 수 있습니다. "
                                       "잠시 후 다시 시도하세요.") from None
                time.sleep(1 + attempt)
        if not isinstance(payload, dict):
            raise BikeAPIError("서울시 API 응답 형식이 예상과 다릅니다.")
        body = payload.get("rentBikeStatus", {})
        result = payload.get("RESULT") or body.get("RESULT", {})
        code = result.get("CODE")
        if code == "INFO-200":
            return rows
        if code != "INFO-000":
            raise BikeAPIError("서울시 API가 요청을 거절했습니다. 인증키, 서비스 사용 권한 및 호출 한도를 확인하세요.")
        page = body.get("row")
        if not isinstance(page, list):
            raise BikeAPIError("대여소 목록을 읽지 못했습니다.")
        rows.extend(page)
        if len(page) < 1000:
            return rows
    raise BikeAPIError("조회 범위를 초과했습니다. API 응답을 확인해야 합니다.")
