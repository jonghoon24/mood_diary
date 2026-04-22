import json

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel

_ = load_dotenv()

DEFAULT_MODEL = "gpt-5.4-mini"
DATA_FILENAME = "travel_data.json"

client = OpenAI()

st.set_page_config(
    page_title="AI 여행 도우미",
    page_icon="✈️",
    layout="wide",
)


class Place(BaseModel):
    name: str
    category: str
    tagline: str
    tips: list[str]


class Neighborhood(BaseModel):
    name: str
    vibe: str
    good_for: list[str]
    price_level: str


class Weather(BaseModel):
    climate_summary: str
    expected_conditions: str
    avg_temp_high_c: int
    avg_temp_low_c: int
    rainy_days_per_month: int
    packing_tips: list[str]


class Budget(BaseModel):
    accommodation_per_night: str
    meal_per_day: str
    transportation: str
    attractions: str
    total_range: str
    notes: str


class DayPlan(BaseModel):
    day: int
    theme: str
    summary: str
    morning: str
    afternoon: str
    evening: str


class TravelGuide(BaseModel):
    destination_summary: str
    best_season: str
    weather: Weather
    budget: Budget
    neighborhoods: list[Neighborhood]
    restaurants: list[Place]
    attractions: list[Place]
    hidden_gems: list[Place]
    sample_itinerary: list[DayPlan]


def md_safe(text):
    if not text:
        return text
    return text.replace("~", "\\~")


def load_data(filename):
    try:
        with open(filename, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return {}


def save_data(filename, data):
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def generate_travel_guide(destination, styles, duration, travel_month, request):
    styles_text = ", ".join(styles) if styles else "특별한 선호 없음"
    request_text = request.strip() if request else "없음"

    prompt = f"""
    당신은 여행 정보 큐레이션 AI입니다.
    사용자가 자유롭게 참고할 수 있도록, 딱딱한 일정표가 아니라 '추천 큐레이션' 형식으로 정보를 정리해 주세요.

    [사용자 정보]
    - 여행지: {destination}
    - 여행 스타일: {styles_text}
    - 여행 기간: {duration}박 {duration + 1}일
    - 출발 예정 시기: {travel_month}
    - 추가 요청: {request_text}

    [웹 검색 활용 방법 — 매우 중요]
    - **한 출처에만 의존하지 말 것.** 공식 관광청 사이트(visitlondon.com, japan-guide.com 등)만 참고하면
      내용이 뻔해지고 관광객 대상 정보에 치우칩니다.
    - 다음과 같은 **다양한 종류의 출처를 최소 2가지 이상** 교차 참고하세요:
      1) 현지인/거주자 관점: Reddit(r/travel, r/해당도시), 현지 블로그, 네이버 블로그
      2) 음식 전문 리뷰: Tabelog(일본), Eater, TimeOut, 식신, Michelin Guide
      3) 여행 커뮤니티: Tripadvisor 포럼, Lonely Planet 포럼
      4) 최근 뉴스/매거진 기사 (1~2년 이내)
    - 여러 출처에서 **공통적으로 언급**되는 장소를 우선순위로.
    - 관광객 대상 관광지 식당(가격만 비싸고 최근 평가가 낮은 곳)은 피하고,
      최근 리뷰가 꾸준히 좋은 곳 위주로.
    - **확실하지 않은 장소/이름은 포함하지 말 것.** 실제로 존재하고 현재 운영 중인 곳만.

    [작성 지침]
    - restaurants / attractions / hidden_gems: 각각 4개씩 추천.
      - hidden_gems는 '조금 덜 유명한 관광지'가 아니라, 현지인이나 재방문 여행자 사이에서
        언급되는 곳을 찾을 것.
    - Place.tagline: 설명과 추천 이유를 자연스럽게 합친 요약. 1~2문장 정도로 자유롭게.
      예: "24시간 운영하는 런던 베이글의 성지로, 소금에 절인 솔트비프 베이글이 시그니처예요."
    - Place.tips: 방문 시간대, 웨이팅, 교통 등 실용적인 팁 2~3개.
    - neighborhoods: 숙소 잡기 좋은 지역 3곳.
      - vibe: 동네 분위기를 1~2문장으로.
      - good_for: "이런 분께 추천" 태그 2~3개. 짧은 키워드 형태. 예: ["첫 방문자", "쇼핑 러버", "야경 스팟"]
      - price_level: 반드시 **"저가" / "중가" / "고가" 셋 중 하나**로만.
      - 실제 호텔 이름이나 가격은 쓰지 말 것.
    - weather:
      - climate_summary: 전반적인 기후 특성을 1~2문장으로.
      - expected_conditions: '{travel_month}' 예상 날씨를 1~2문장으로.
      - avg_temp_high_c / avg_temp_low_c: '{travel_month}'의 **평년 최고/최저 기온 정수(°C)**.
      - rainy_days_per_month: '{travel_month}'에 비가 오는 날 수 (정수, 0~30). 평년 기준.
      - packing_tips: 3~5개.
    - budget: 1인 기준, 원화(KRW). **단일 숫자 금지, 반드시 범위로**.
      - 범위 표기는 물결표(~) 대신 **하이픈(-) 사용**. 예: "8-15만원", "1-3만원".
      - total_range는 기간 전체 총액 범위.
      - notes에 "시즌/환율/개인 소비에 따라 달라질 수 있으니 참고용"임을 반드시 명시.
    - sample_itinerary: {duration + 1}일 분량의 **참고용 샘플 일정**.
      - 표 형식으로 표시되므로 **모든 텍스트를 매우 간결**하게 작성할 것.
      - 실제 고정 일정이 아니라, "이 여행지에서 하루를 이렇게 보낼 수도 있다"는 감을 주는 예시.
      - 각 날마다:
        - day: 1부터 시작하는 일차
        - theme: 그 날의 테마. **10자 이내의 짧은 문구**. 예: "구시가지 탐방", "자연·힐링"
        - summary: 그 날의 핵심을 **15자 이내의 짧은 문구**로. 예: "현지인 동선으로 걷기"
        - morning / afternoon / evening: **30자 이내의 짧은 구문 1~2개**로 활동 요약.
          예시:
            morning: "브릭레인 베이글에서 솔트비프 아침"
            afternoon: "테이트 모던 관람 · 밀레니엄 브리지 산책"
            evening: "보로 마켓에서 저녁 · 펍에서 에일 한 잔"
      - 동선이 자연스럽게 같은 지역끼리 묶을 것.
      - 위에서 추천한 restaurants / attractions / neighborhoods의 장소를 자연스럽게 녹여낼 것.
    - 모든 텍스트는 한국어로 작성.
    """

    response = client.responses.parse(
        model=DEFAULT_MODEL,
        input=prompt,
        tools=[{"type": "web_search"}],
        text_format=TravelGuide,
        reasoning={"effort": "low"},
    )
    return response.output_parsed


def rain_stats(weather, trip_days):
    monthly = weather.get("rainy_days_per_month")
  
    expected_days = monthly / 30 * trip_days

    if expected_days < 0.5:
        expected_text = "1일 미만"
    else:
        expected_text = f"약 {round(expected_days)}일"

    return {
        "monthly": monthly,
        "expected_text": expected_text,
    }


def render_place_card(place):
    name = place["name"]
    category = place.get("category", "")
    tagline = place.get("tagline") or place.get("description", "")

    label = f"📍 {name}  ·  {category}"
    if tagline:
        label += f"  ·  {tagline}"

    with st.expander(label):
        tips = place.get("tips", [])
        if tips:
            for tip in tips:
                st.write(f"💡 {tip}")
        else:
            st.caption("추가 팁 정보가 없어요.")


def render_summary_metrics(entry, guide):
    weather = guide["weather"]
    budget = guide["budget"]
    duration = entry["duration"]
    trip_days = duration + 1

    stats = rain_stats(weather, trip_days)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📅 기간", f"{duration}박 {trip_days}일")
    col2.metric(
        f"🌡️ {entry['travel_month']} 기온",
        f"{weather['avg_temp_low_c']}–{weather['avg_temp_high_c']}°C",
    )
    col3.metric(
        "☔ 기간 중 비 예상",
        stats["expected_text"],
        delta=f"{entry['travel_month']} 평균 {stats['monthly']}일",
        delta_color="off",
    )
    col4.metric("💰 예상 예산 (1인)", md_safe(budget["total_range"]))


def render_weather_card(entry, weather):
    with st.container(border=True):
        st.subheader("🌤️ 날씨")

        st.caption(weather["climate_summary"])

        st.caption(f"{entry['travel_month']} 예상")
        st.write(weather["expected_conditions"])

        tips = weather.get("packing_tips", [])
        if tips:
            with st.expander("🎒 챙기면 좋아요"):
                for tip in tips:
                    st.write(f"• {tip}")


def render_budget_card(budget):
    with st.container(border=True):
        st.subheader("💰 예산 상세 (1인 기준)")

        for label, value in [
            ("🏨 숙박 / 박", budget["accommodation_per_night"]),
            ("🍽️ 식사 / 일", budget["meal_per_day"]),
            ("🚃 교통", budget["transportation"]),
            ("🎟️ 관광 / 입장료", budget["attractions"]),
        ]:
            c1, c2 = st.columns([1, 1])
            c1.write(label)
            c2.write(md_safe(value))

        st.warning(budget["notes"], icon="⚠️")


def render_neighborhoods(neighborhoods):
    if not neighborhoods:
        return

    st.subheader("🏘️ 숙소 잡기 좋은 지역")
    st.caption(
        "AI가 추천하는 동네와 그 이유예요. 실제 호텔 가격·예약 가능 여부는 예약 사이트에서 확인해 주세요."
    )

    cols = st.columns(len(neighborhoods))
    for col, nbh in zip(cols, neighborhoods):
        with col, st.container(border=True):
            st.subheader(nbh["name"])
            st.caption(nbh["vibe"])

            price = nbh.get("price_level", "")
            if price:
                st.caption(f"가격대 · {price}")

            tags = nbh.get("good_for", [])
            if tags:
                st.caption("이런 분께")
                st.write("  ·  ".join(tags))


def render_curation(guide):
    st.subheader("🧭 큐레이션")
    st.caption("각 장소를 클릭하면 방문 팁이 펼쳐져요.")

    tab_food, tab_spot, tab_hidden = st.tabs(["🍜 맛집", "📍 관광지", "💎 숨은 명소"])

    with tab_food:
        for p in guide["restaurants"]:
            render_place_card(p)
    with tab_spot:
        for p in guide["attractions"]:
            render_place_card(p)
    with tab_hidden:
        for p in guide["hidden_gems"]:
            render_place_card(p)


def render_itinerary(guide):
    itinerary = guide.get("sample_itinerary", [])
    if not itinerary:
        return

    st.subheader("🗓️ 참고용 샘플 일정")
    st.caption(
        "실제 일정이 아니라 '이렇게 보낼 수도 있어요'라는 감을 드리기 위한 예시예요. "
        "원하는 대로 자유롭게 바꿔 보세요."
    )

    rows = [
        {
            "일자": f"Day {d['day']}",
            "🎯 테마": d["theme"],
            "🌅 오전": d["morning"],
            "☀️ 오후": d["afternoon"],
            "🌙 저녁": d["evening"],
        }
        for d in itinerary
    ]

    st.dataframe(rows, hide_index=True, use_container_width=True)


def render_guide(entry):
    guide = entry["guide"]

    st.divider()
    st.subheader(f"🌍 {entry['destination']} 여행 가이드")
    st.write(guide["destination_summary"])
    st.caption(f"📅 추천 시즌: {guide['best_season']}")

    render_summary_metrics(entry, guide)

    col_w, col_b = st.columns(2)
    with col_w:
        render_weather_card(entry, guide["weather"])
    with col_b:
        render_budget_card(guide["budget"])

    render_neighborhoods(guide["neighborhoods"])
    render_curation(guide)
    render_itinerary(guide)

    st.caption("⚠️ AI가 생성한 정보는 참고용이에요. 영업시간·가격은 방문 전에 꼭 확인해 주세요.")


data = load_data(DATA_FILENAME)

st.title("AI 여행 도우미 ✈️")
st.caption(
    "여행지를 알려주시면 맛집 · 관광지 · 숙소 지역 · 날씨 · 예산까지 AI가 한 번에 정리해 드려요."
)

with st.sidebar:
    st.subheader("🗂️ 이전에 만든 가이드")
    if not data:
        st.caption("아직 생성한 가이드가 없어요.")
    else:
        for key in reversed(list(data.keys())):
            if st.button(key, key=f"history_{key}", use_container_width=True):
                st.session_state["last_key"] = key
                st.rerun()

with st.form("travel_form"):
    col1, col2 = st.columns(2)
    with col1:
        destination = st.text_input(
            "여행지",
            placeholder="예: 교토, 방콕, 제주",
        )
        duration = st.number_input(
            "여행 기간 (박)",
            min_value=1,
            max_value=14,
            value=3,
        )
    with col2:
        travel_month = st.selectbox(
            "출발 시기",
            [
                "1월", "2월", "3월", "4월", "5월", "6월",
                "7월", "8월", "9월", "10월", "11월", "12월",
            ],
        )
        styles = st.multiselect(
            "여행 스타일",
            ["맛집", "자연", "문화/역사", "쇼핑", "액티비티", "힐링", "사진 스팟"],
        )

    request = st.text_area(
        "추가 요청 (선택)",
        placeholder="예: 비건 식당 위주로 / 아이랑 같이 / 대중교통 중심",
        height=80,
    )

    submitted = st.form_submit_button("AI 여행 가이드 만들기 ✨")

if submitted:
    if not destination.strip():
        st.warning("여행지를 입력해 주세요.")
        st.stop()

    with st.spinner(f"'{destination.strip()}' 여행 정보를 모으고 있어요... 🔎"):
        guide = generate_travel_guide(
            destination=destination.strip(),
            styles=styles,
            duration=duration,
            travel_month=travel_month,
            request=request,
        )

    key = f"{destination.strip()} · {travel_month} · {duration}박"
    data[key] = {
        "destination": destination.strip(),
        "travel_month": travel_month,
        "duration": duration,
        "styles": styles,
        "request": request.strip(),
        "guide": guide.model_dump(),
    }
    save_data(DATA_FILENAME, data)
    st.session_state["last_key"] = key

last_key = st.session_state.get("last_key")
if last_key and last_key in data:
    render_guide(data[last_key])
else:
    st.info(
        "위의 폼을 채우고 **AI 여행 가이드 만들기**를 눌러 보세요.  \n"
        "이전에 만든 가이드는 왼쪽 사이드바에서 다시 볼 수 있어요."
    )
