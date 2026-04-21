import json

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel

_ = load_dotenv()

DEFAULT_MODEL = "gpt-5.4-mini"
DATA_FILENAME = "data.json"

client = OpenAI()


class SentimentAnalysis(BaseModel):
    keywords: list[str]
    joy: int
    sadness: int
    anger: int
    anxiety: int
    calmness: int


def load_data(filename):
    try:
        with open(filename, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return {}


def save_data(filename, data):
    try:
        with open(filename, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4, ensure_ascii=False)
    except Exception as e:
        print(e)


def sentiment_analysis(content):
    prompt = f"""
    당신은 일기 애플리케이션의 감정 분석 AI입니다.
    다음은 사용자가 작성한 일기의 본문입니다.
    ---
    {content}
    ---
    이 본문을 토대로 핵심 키워드 5개와 감정 점수(각 0~10)를 채워 주세요.
    """
    response = client.responses.parse(
        model=DEFAULT_MODEL,
        input=prompt,
        text_format=SentimentAnalysis,
        temperature=0.1,
    )
    return response.output_parsed


def generate_message(today_data, recent_data):
    prompt = f"""
    당신은 일기 애플리케이션의 감정 분석 AI입니다.
    당신은 이미 일기에서 데이터를 분석했습니다.
    분석한 데이터의 형태는 다음과 같습니다.
    ---
    {{
      "date": "2025-02-02",
      "keywords": ["축구", "슛", "친구", "즐거웠다", "신난다"],
      "joy": 8,
      "sadness": 0,
      "anger": 0,
      "anxiety": 0,
      "calmness": 1,
    }}
    ---
    데이터는 다음과 같은 의미입니다.
    - 날짜 (date)
    - 일기에서 추출한 핵심 키워드 5개 (keywords)
    - 감정 점수 (0~10점)
      - 기쁨 (joy)
      - 슬픔 (sadness)
      - 분노 (anger)
      - 불안 (anxiety)
      - 평온 (calmness)

    다음은 오늘 일기 본문에서 당신이 분석한 데이터입니다.
    ---
    {today_data}
    ---
    다음은 최근 7개의 일기에서 당신이 분석한 데이터입니다.
    ---
    {recent_data}
    ---
    
    위 데이터를 바탕으로 사용자에게 보낼 짧은 응원 메시지 한 통을 작성해 주세요.
    - 최근 감정 상태의 변화를 알려 주는 내용 (만약 최근 데이터가 없다면 생략합니다)
    - 오늘의 일기에 대해 위로와 공감하는 내용
    - 계속 일기를 쓸 수 있도록 응원하는 내용
    메시지의 스타일은 다음과 같이 해주세요.
    - 적당한 이모지를 섞어 친근한 느낌
    - JSON이나 따옴표로 감싸지 말고, 메시지 본문만 출력합니다.
    """
    response = client.responses.create(
        model=DEFAULT_MODEL,
        input=prompt,
        temperature=0.8,
    )
    return response.output_text.strip()


def calc_total_score(item):
    score = (
        2 * item["joy"] +
        1.5 * item["calmness"] -
        2 * item["sadness"] -
        1.5 * item["anxiety"] -
        1.5 * item["anger"] +
        50
    )

    return round(score / 8.5, 2)



data = load_data(DATA_FILENAME)

items = []
for item in data.values():
    items.append(item)
items.sort(key=lambda x: x["date"])
items = items[-30:]

with st.sidebar:
    st.header("감정 일기 ✍️")
    selected_date = st.date_input("날짜")
    date_str = selected_date.strftime("%Y-%m-%d")
    
    default_content = ""
    total_score = None
    message = None
    if date_str in data:
        default_content = data[date_str]["content"]
        total_score = data[date_str]["total_score"]
        message = data[date_str]["message"]
    
    content = st.text_area("내용", default_content, height=200)
    clicked = st.button("저장")
    if clicked:
        analyzed = sentiment_analysis(content)
        today_data = {
            "date": date_str,
            "keywords": analyzed.keywords,
            "joy": analyzed.joy,
            "sadness": analyzed.sadness,
            "anger": analyzed.anger,
            "anxiety": analyzed.anxiety,
            "calmness": analyzed.calmness,
        }
        recent_data = []
        for item in items[-7:]:
            recent_data.append({
                "date": item["date"],
                "keywords": item["keywords"],
                "joy": item["joy"],
                "sadness": item["sadness"],
                "anger": item["anger"],
                "anxiety": item["anxiety"],
                "calmness": item["calmness"],
            })
        message = generate_message(today_data, recent_data)
        new_item = {
            "date": date_str,
            "content": content,
            "keywords": analyzed.keywords,
            "total_score": calc_total_score(analyzed.model_dump()),
            "joy": analyzed.joy,
            "sadness": analyzed.sadness,
            "anger": analyzed.anger,
            "anxiety": analyzed.anxiety,
            "calmness": analyzed.calmness,
            "message": message,
        }
        data[date_str] = new_item
        save_data(DATA_FILENAME, data)
        st.rerun()
        
    if total_score is None:
        st.metric("오늘의 일기 점수", "0/10점")
    else:
        st.metric("오늘의 일기 점수", f"{total_score}/10점")
    if message is None:
        st.info("작성한 일기가 없어요. 일기를 써 보세요!")
    else:
        st.info(message)

st.subheader("최근 일기 통계")
st.caption("가장 최근 일기 30개 기준으로 통계를 보여줍니다.")

st.text("내 감정 변화")
total_scores = []
for item in items:
    total_scores.append({
        "date": item["date"][5:],
        "total_score": item["total_score"],
    })  
st.line_chart(total_scores, x="date", x_label="날짜",
                y="total_score", y_label="감정 점수")


st.text("감정 그래프")
emotion_scores = []
for item in items:
    emotion_scores.append({
        "날짜": item["date"][5:],
        "기쁨": item["joy"],
        "슬픔": item["sadness"],
        "분노": item["anger"],
        "불안": item["anxiety"],
        "평온": item["calmness"],
    })
st.line_chart(
    emotion_scores,
    x="날짜",
    y=["기쁨", "슬픔", "분노", "불안", "평온"],
    height=300,
)
