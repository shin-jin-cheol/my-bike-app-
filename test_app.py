"""Offline checks: synthetic API fixtures, never live rental results."""
import os
from pathlib import Path
import unittest
from unittest.mock import patch, Mock

import requests
from streamlit.testing.v1 import AppTest
from bike_api import BikeAPIError, fetch_stations

APP = Path(__file__).with_name("app.py")
ROW = {"stationId": "TEST-1", "stationName": "테스트 대여소", "parkingBikeTotCnt": "3", "stationLatitude": "37.55", "stationLongitude": "126.98"}


def reply(rows):
    return Mock(json=lambda: {"rentBikeStatus": {"RESULT": {"CODE": "INFO-000"}, "row": rows}})


class Checks(unittest.TestCase):
    def test_pagination(self):
        with patch("bike_api.requests.get", side_effect=[reply([ROW] * 1000), reply([ROW])]) as get:
            self.assertEqual(len(fetch_stations("test-only")), 1001)
            self.assertIn("/1001/2000/", get.call_args.args[0])

    def test_network_error_redacted(self):
        with patch("bike_api.time.sleep"), patch("bike_api.requests.get", side_effect=requests.Timeout("secret-key-in-url")):
            with self.assertRaises(BikeAPIError) as error:
                fetch_stations("test-only")
            self.assertNotIn("secret-key", str(error.exception))

    def test_retry_after_timeout(self):
        with patch("bike_api.time.sleep"), patch("bike_api.requests.get", side_effect=[requests.Timeout("x"), reply([ROW])]) as get:
            self.assertEqual(len(fetch_stations("test-only")), 1)
            self.assertEqual(get.call_count, 2)

    def test_auth_error(self):
        with patch("bike_api.requests.get", return_value=Mock(json=lambda: {"RESULT": {"CODE": "INFO-100"}})):
            with self.assertRaises(BikeAPIError):
                fetch_stations("test-only")

    def test_missing_key(self):
        with patch.dict(os.environ, {"SEOUL_API_KEY": ""}):
            app = AppTest.from_file(str(APP))
            app.secrets["SEOUL_API_KEY"] = ""
            app.run(timeout=20)
            self.assertEqual(len(app.exception), 0)
            self.assertIn("API 키", app.info[0].value)

    def test_search_and_availability(self):
        empty = dict(ROW, stationId="TEST-2", stationName="빈 대여소", parkingBikeTotCnt="0")
        with patch.dict(os.environ, {"SEOUL_API_KEY": "synthetic-test-key"}), patch("bike_api.fetch_stations", return_value=[ROW, empty]):
            app = AppTest.from_file(str(APP)).run(timeout=20)
            self.assertEqual(len(app.exception), 0)
            self.assertEqual(app.metric[0].value, "2곳")
            app.selectbox[0].select("TEST-1").run()
            self.assertEqual(len(app.exception), 0)
            self.assertTrue(any("st-name\">테스트 대여소<" in item.value for item in app.markdown))
            self.assertTrue(any("map.kakao.com/link/to/" in item.url for item in app.get("link_button")))
            app.checkbox[0].check().run()
            self.assertEqual(app.metric[0].value, "1곳")
            self.assertEqual(app.dataframe[0].value.iloc[0]["대여소"], "테스트 대여소")
            app.checkbox[1].check().run()
            self.assertFalse(app.checkbox[0].value)
            self.assertEqual(app.metric[0].value, "1곳")
            self.assertEqual(app.dataframe[0].value.iloc[0]["대여소"], "빈 대여소")

            app.checkbox[0].check().run()
            self.assertFalse(app.checkbox[1].value)
            self.assertEqual(app.dataframe[0].value.iloc[0]["대여소"], "테스트 대여소")
            app.checkbox[0].uncheck().run()
            self.assertEqual(app.metric[0].value, "2곳")
            app.text_input[0].input("없는 검색어").run()
            self.assertIn("검색 결과가 없습니다", app.info[0].value)
            self.assertEqual(len(app.exception), 0)


if __name__ == "__main__":
    print("OFFLINE CHECKS: synthetic fixtures only; live API and browser map rendering not verified.", flush=True)
    unittest.main(verbosity=2)





