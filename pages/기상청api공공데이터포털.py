
import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import unquote

# --------------------------------------------------
# 1. 페이지 기본 설정
# --------------------------------------------------

st.set_page_config(
    page_title="오늘의 날씨 예보",
    page_icon="🌤️",
    layout="wide"
)

KST = ZoneInfo("Asia/Seoul")

# --------------------------------------------------
# 2. 디자인 CSS
# --------------------------------------------------

st.markdown("""
<style>
.stApp {
    background: linear-gradient(
        135deg,
        #fafdff 0%,
        #edf9ff 45%,
        #e2f4ff 75%,
        #f7fcff 100%
    );
    background-attachment: fixed;
}

.stApp::before {
    content: "☁️       ☁️          ☁️";
    position: fixed;
    top: 10%;
    left: -20%;
    width: 140%;
    font-size: 55px;
    letter-spacing: 100px;
    opacity: 0.20;
    white-space: nowrap;
    pointer-events: none;
    z-index: 0;
    animation: cloudMove 100s linear infinite;
}

.stApp::after {
    content: "☁️          ☁️       ☁️";
    position: fixed;
    top: 65%;
    left: -30%;
    width: 150%;
    font-size: 45px;
    letter-spacing: 120px;
    opacity: 0.13;
    white-space: nowrap;
    pointer-events: none;
    z-index: 0;
    animation: cloudMove 140s linear infinite;
}

@keyframes cloudMove {
    0% { transform: translateX(0); }
    100% { transform: translateX(35%); }
}

.block-container {
    position: relative;
    z-index: 1;
    padding-top: 2rem;
}

.main-title {
    text-align: center;
    color: #2477aa;
    font-size: 42px;
    font-weight: 800;
    margin-bottom: 8px;
}

.sub-title {
    text-align: center;
    color: #648ba5;
    font-size: 17px;
    margin-bottom: 30px;
}

.weather-box {
    background: rgba(255,255,255,0.78);
    border: 1px solid rgba(255,255,255,0.9);
    border-radius: 25px;
    padding: 28px;
    text-align: center;
    box-shadow: 0 8px 25px rgba(90,160,200,0.10);
}

.temperature {
    font-size: 76px;
    font-weight: 800;
    color: #2585bd;
}

.weather-date {
    color: #648ba5;
    font-size: 17px;
}

.section-title {
    color: #2477aa;
    font-size: 25px;
    font-weight: 800;
    margin-top: 35px;
    margin-bottom: 15px;
}

div[data-testid="stDataFrame"] {
    background: rgba(255,255,255,0.85);
    border-radius: 15px;
}

.stSelectbox label {
    color: #2477aa !important;
    font-weight: bold;
}

</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# 3. API 키 불러오기
# --------------------------------------------------

try:
    API_KEY = unquote(st.secrets["kma_api"])
except Exception:
    st.error(
        "API 키를 찾을 수 없습니다. "
        "Streamlit Secrets에 kma_api가 등록되어 있는지 확인해주세요."
    )
    st.stop()


# --------------------------------------------------
# 4. 전국 17개 시·도 좌표
# 대표 도시의 기상청 격자 좌표 사용
# --------------------------------------------------

REGIONS = {
    "서울특별시": {"nx": 60, "ny": 127},
    "부산광역시": {"nx": 98, "ny": 76},
    "대구광역시": {"nx": 89, "ny": 90},
    "인천광역시": {"nx": 55, "ny": 124},
    "광주광역시": {"nx": 58, "ny": 74},
    "대전광역시": {"nx": 67, "ny": 100},
    "울산광역시": {"nx": 102, "ny": 84},
    "세종특별자치시": {"nx": 66, "ny": 103},
    "경기도": {"nx": 60, "ny": 121},
    "강원특별자치도": {"nx": 73, "ny": 134},
    "충청북도": {"nx": 69, "ny": 106},
    "충청남도": {"nx": 55, "ny": 100},
    "전북특별자치도": {"nx": 63, "ny": 89},
    "전라남도": {"nx": 51, "ny": 67},
    "경상북도": {"nx": 91, "ny": 106},
    "경상남도": {"nx": 90, "ny": 77},
    "제주특별자치도": {"nx": 52, "ny": 38}
}


# --------------------------------------------------
# 5. 기상청 API 요청 함수
# --------------------------------------------------

BASE_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0"
)


def call_api(endpoint, params):

    url = f"{BASE_URL}/{endpoint}"

    params["serviceKey"] = API_KEY
    params["dataType"] = "JSON"
    params["pageNo"] = 1
    params["numOfRows"] = 1000

    response = requests.get(
        url,
        params=params,
        timeout=20
    )

    response.raise_for_status()

    result = response.json()["response"]

    header = result["header"]

    if header["resultCode"] != "00":
        raise Exception(
            f"기상청 API 오류: {header['resultMsg']} "
            f"(코드: {header['resultCode']})"
        )

    return result["body"]["items"]["item"]


# --------------------------------------------------
# 6. 최신 단기예보 발표시각 계산
# --------------------------------------------------

def get_latest_forecast_base():

    now = datetime.now(KST) - timedelta(minutes=10)

    base_times = [
        "0200", "0500", "0800", "1100",
        "1400", "1700", "2000", "2300"
    ]

    for base_time in reversed(base_times):

        hour = int(base_time[:2])

        candidate = now.replace(
            hour=hour,
            minute=0,
            second=0,
            microsecond=0
        )

        if candidate <= now:
            return candidate.strftime("%Y%m%d"), base_time

    yesterday = now - timedelta(days=1)

    return yesterday.strftime("%Y%m%d"), "2300"


# --------------------------------------------------
# 7. 현재 기온 가져오기
# 초단기실황 API
# --------------------------------------------------

@st.cache_data(ttl=600)
def get_current_temperature(nx, ny):

    now = datetime.now(KST) - timedelta(minutes=20)

    base_date = now.strftime("%Y%m%d")
    base_time = now.strftime("%H00")

    items = call_api(
        "getUltraSrtNcst",
        {
            "base_date": base_date,
            "base_time": base_time,
            "nx": nx,
            "ny": ny
        }
    )

    for item in items:

        if item["category"] == "T1H":
            return float(item["obsrValue"])

    raise Exception("현재 기온 자료를 찾을 수 없습니다.")


# --------------------------------------------------
# 8. 3일간의 날씨 예보 가져오기
# 단기예보 API
# --------------------------------------------------

@st.cache_data(ttl=1800)
def get_weather_forecast(nx, ny):

    base_date, base_time = get_latest_forecast_base()

    items = call_api(
        "getVilageFcst",
        {
            "base_date": base_date,
            "base_time": base_time,
            "nx": nx,
            "ny": ny
        }
    )

    forecast = {}

    for item in items:

        key = (
            item["fcstDate"],
            item["fcstTime"]
        )

        if key not in forecast:
            forecast[key] = {}

        forecast[key][item["category"]] = item["fcstValue"]

    return forecast


# --------------------------------------------------
# 9. 날씨 상태 변환
# --------------------------------------------------

def get_weather_text(sky, pty):

    sky_text = {
        "1": "맑음 ☀️",
        "3": "구름 많음 ⛅",
        "4": "흐림 ☁️"
    }

    pty_text = {
        "1": "비 🌧️",
        "2": "비/눈 🌨️",
        "3": "눈 ❄️",
        "4": "소나기 🌦️",
        "5": "빗방울 🌦️",
        "6": "빗방울/눈날림 🌨️",
        "7": "눈날림 ❄️"
    }

    if pty and pty != "0":
        return pty_text.get(pty, "강수 🌧️")

    return sky_text.get(sky, "정보 없음")


# --------------------------------------------------
# 10. 메인 화면
# --------------------------------------------------

st.markdown(
    '<div class="main-title">🌤️ 오늘의 날씨 예보</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">'
    '기상청 데이터로 확인하는 우리 지역 날씨'
    '</div>',
    unsafe_allow_html=True
)

# 지역 선택

col1, col2, col3 = st.columns([1, 2, 1])

with col2:

    selected_region = st.selectbox(
        "📍 날씨를 확인할 지역을 선택하세요",
        list(REGIONS.keys())
    )


# 선택 지역 좌표

nx = REGIONS[selected_region]["nx"]
ny = REGIONS[selected_region]["ny"]


# --------------------------------------------------
# 11. 현재 날짜와 기온
# --------------------------------------------------

now = datetime.now(KST)

st.markdown(
    '<div class="section-title">🌡️ 현재 날씨</div>',
    unsafe_allow_html=True
)

try:

    current_temp = get_current_temperature(nx, ny)

    st.markdown(
        f"""
        <div class="weather-box">
            <div class="weather-date">
                {now.strftime("%Y년 %m월 %d일")}
            </div>
            <div style="font-size:22px; color:#648ba5; margin-top:12px;">
                {selected_region}
            </div>
            <div class="temperature">
                {current_temp:.1f}℃
            </div>
            <div style="color:#648ba5; font-size:16px;">
                현재 기온
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

except Exception as e:

    st.warning(
        "현재 기온을 불러오지 못했습니다. "
        "잠시 후 다시 시도해주세요."
    )

    with st.expander("오류 내용 확인"):
        st.code(str(e))


# --------------------------------------------------
# 12. 3일간 예보
# --------------------------------------------------

st.markdown(
    '<div class="section-title">📅 앞으로 3일간의 날씨 예보</div>',
    unsafe_allow_html=True
)

st.caption(
    "아침 06시 · 정오 12시 · 저녁 18시 기준 예보입니다."
)

try:

    forecast_data = get_weather_forecast(nx, ny)

    today = datetime.now(KST).date()

    # 오늘부터 3일간

    forecast_rows = []

    time_slots = {
        "아침 (06시)": "0600",
        "정오 (12시)": "1200",
        "저녁 (18시)": "1800"
    }

    for day_index in range(3):

        target_date = today + timedelta(days=day_index)

        date_key = target_date.strftime("%Y%m%d")

        for slot_name, target_time in time_slots.items():

            key = (date_key, target_time)

            weather = forecast_data.get(key, {})

            # 예보 데이터 확인

            if not weather:

                temp = "-"
                weather_text = "예보 없음"
                pop = "-"

            else:

                temp_value = weather.get("TMP", "-")
                sky_value = weather.get("SKY", "1")
                pty_value = weather.get("PTY", "0")
                pop_value = weather.get("POP", "-")

                temp = (
                    f"{float(temp_value):.1f}℃"
                    if temp_value != "-"
                    else "-"
                )

                weather_text = get_weather_text(
                    sky_value,
                    pty_value
                )

                pop = (
                    f"{pop_value}%"
                    if pop_value != "-"
                    else "-"
                )

            # 날짜 표시

            if day_index == 0:
                date_text = "오늘"
            elif day_index == 1:
                date_text = "내일"
            else:
                date_text = "모레"

            forecast_rows.append({
                "날짜": (
                    f"{date_text} "
                    f"({target_date.strftime('%m/%d')})"
                ),
                "시간": slot_name,
                "기온": temp,
                "날씨": weather_text,
                "강수 확률": pop
            })

    df = pd.DataFrame(forecast_rows)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        height=380
    )

    st.info(
        "💡 기온과 강수 확률은 기상청 예보 자료를 기준으로 합니다."
    )

except Exception as e:

    st.error("날씨 예보를 불러오지 못했습니다.")

    with st.expander("오류 내용 확인"):
        st.code(str(e))


# --------------------------------------------------
# 13. 하단 안내
# --------------------------------------------------

st.markdown("---")

st.markdown(
    """
    <div style="
        text-align:center;
        color:#7196ad;
        font-size:14px;
        padding:15px;
    ">
        🌈 기상청 공공데이터포털 API 활용<br>
        오늘도 날씨처럼 맑고 좋은 하루 보내세요!
    </div>
    """,
    unsafe_allow_html=True
)


