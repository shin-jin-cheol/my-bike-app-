# SEOUL 따릉이 NAV

서울시 공공자전거(따릉이) 대여소별 자전거 수를 지도와 목록으로 보여주는 Streamlit 앱입니다.

- 데이터: 서울 열린데이터광장 공공자전거 실시간 대여정보 (bikeList)
- 화면의 숫자는 AI 예측값이 아니라 서울시 API의 응답값입니다.

## 로컬 실행

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .streamlit/secrets.toml.example .streamlit/secrets.toml   # 인증키 입력
.\.venv\Scripts\python.exe -m streamlit run app.py
```

## 배포 (Streamlit Community Cloud)

Main file path는 `app.py`, Advanced settings의 Secrets에 `SEOUL_API_KEY = "발급받은 인증키"`를 입력합니다.
인증키 파일(`.streamlit/secrets.toml`)은 Git에 올리지 않습니다.
