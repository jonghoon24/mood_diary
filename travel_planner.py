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
    description: str
    why_recommended: str
    tips: list[str]


class Neighborhood(BaseModel):
    name: str
    vibe: str
    good_for: list[str]
    price_level: str


class Weather(BaseModel):
    climate_summary: str
    expected_conditions: str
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
    - neighborhoods: 숙소를 잡기 좋은 지역 3곳.
      - 실제 호텔 이름이나 가격은 쓰지 말고, 동네의 분위기와 어떤 여행자에게 맞는지를 중심으로.
      - price_level은 "저가 / 중가 / 고가" 수준의 정성적 표현만.
    - weather:
      - climate_summary: 해당 여행지의 전반적인 기후 특성.
      - expected_conditions: '{travel_month}'에 예상되는 날씨 (평년 기준 또는 최신 예보).
      - packing_tips: 시기에 맞춰 챙기면 좋은 것들 3~5개.
    - budget: 1인 기준, 원화(KRW)로 표기. **단일 숫자 금지, 반드시 범위로**.
      - 범위 표기는 물결표(~) 대신 **하이픈(-)이나 '에서'를 사용**.
        예: "8-15만원 (3성급 기준)", "1만원에서 3만원 (현지 식당 한 끼)"
      - total_range는 기간 전체 총액 범위.
      - notes에 "시즌/환율/개인 소비에 따라 달라질 수 있으니 참고용"임을 반드시 명시.
    - sample_itinerary: {duration + 1}일 분량의 **참고용 샘플 일정**.
      - 실제 고정 일정이 아니라, "이 여행지에서 하루를 이렇게 보낼 수도 있다"는 감을 주는 예시.
      - 각 날마다:
        - day: 1부터 시작하는 일차
        - theme: 그 날의 테마 (예: "구시가지 도보 탐방", "자연/휴식", "시장·먹거리 데이")
        - morning / afternoon / evening: 각 시간대에 할 만한 활동을 2~3문장으로 서술형.
      - 동선이 자연스럽게 같은 지역끼리 묶을 것.
      - 위에서 추천한 restaurants / attractions / neighborhoods의 장소를 자연스럽게 녹여낼 것.
    - Place.tips: 방문 시간대, 웨이팅, 교통 등 실용적인 팁 위주.
    - why_recommended: 사용자의 여행 스타일과 어떻게 맞는지 구체적으로.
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


def render_place_card(place):
    with st.container(border=True):
        st.markdown(f"**{place['name']}**  ·  _{place['category']}_")
        st.write(place["description"])
        st.markdown(f"👉 **추천 이유**: {place['why_recommended']}")
        if place.get("tips"):
            with st.expander("💡 방문 팁"):
                for tip in place["tips"]:
                    st.markdown(f"- {tip}")


def render_guide(entry):
    guide = entry["guide"]

    st.divider()
    st.subheader(f"🌍 {entry['destination']} 여행 가이드")
    st.write(guide["destination_summary"])
    st.caption(f"📅 추천 시즌: {guide['best_season']}")

    col_w, col_b = st.columns(2)

    with col_w:
        with st.container(border=True):
            st.markdown("#### 🌤️ 날씨")
            st.write(guide["weather"]["climate_summary"])
            st.markdown(
                f"**{entry['travel_month']} 예상**  \n{guide['weather']['expected_conditions']}"
            )
            st.markdown("**짐 싸기 팁**")
            for tip in guide["weather"]["packing_tips"]:
                st.markdown(f"- {tip}")

    with col_b:
        with st.container(border=True):
            st.markdown("#### 💰 예상 예산 (1인 기준)")
            budget = guide["budget"]
            st.markdown(f"**총 예산 범위**: {md_safe(budget['total_range'])}")
            st.markdown(f"- 🏨 숙박 / 박: {md_safe(budget['accommodation_per_night'])}")
            st.markdown(f"- 🍽️ 식사 / 일: {md_safe(budget['meal_per_day'])}")
            st.markdown(f"- 🚃 교통: {md_safe(budget['transportation'])}")
            st.markdown(f"- 🎟️ 관광 / 입장료: {md_safe(budget['attractions'])}")
            st.caption(f"ℹ️ {budget['notes']}")

    st.markdown("### 🏘️ 숙소 잡기 좋은 지역")
    st.caption(
        "AI가 추천하는 동네와 그 이유예요. 실제 호텔 가격·예약 가능 여부는 예약 사이트에서 확인해 주세요."
    )
    neighborhoods = guide["neighborhoods"]
    if neighborhoods:
        nbh_cols = st.columns(len(neighborhoods))
        for col, nbh in zip(nbh_cols, neighborhoods):
            with col, st.container(border=True):
                st.markdown(f"**{nbh['name']}**")
                st.caption(nbh["vibe"])
                st.markdown(f"💵 가격대: {nbh['price_level']}")
                st.markdown("**이런 분께**")
                for g in nbh["good_for"]:
                    st.markdown(f"- {g}")

    st.markdown("### 🧭 큐레이션")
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

    itinerary = guide.get("sample_itinerary", [])
    if itinerary:
        st.markdown("### 🗓️ 참고용 샘플 일정")
        st.caption(
            "실제 일정이 아니라 '이렇게 보낼 수도 있어요'라는 감을 드리기 위한 예시예요. "
            "원하는 대로 자유롭게 바꿔 보세요."
        )
        day_labels = [f"Day {d['day']} · {d['theme']}" for d in itinerary]
        day_tabs = st.tabs(day_labels)
        for tab, day in zip(day_tabs, itinerary):
            with tab:
                st.markdown(f"**🌅 오전**  \n{day['morning']}")
                st.markdown(f"**☀️ 오후**  \n{day['afternoon']}")
                st.markdown(f"**🌙 저녁**  \n{day['evening']}")

    st.caption("⚠️ AI가 생성한 정보는 참고용이에요. 영업시간·가격은 방문 전에 꼭 확인해 주세요.")


data = load_data(DATA_FILENAME)

st.title("AI 여행 도우미 ✈️")
st.caption(
    "여행지를 알려주시면 맛집 · 관광지 · 숙소 지역 · 날씨 · 예산까지 AI가 한 번에 정리해 드려요."
)

with st.sidebar:
    st.markdown("### 🗂️ 이전에 만든 가이드")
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
