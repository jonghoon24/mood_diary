import json

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel

_ = load_dotenv()

DEFAULT_MODEL = "gpt-5.4-mini"
DATA_FILENAME = "data.json"

client = OpenAI()

st.set_page_config(
    page_title="감정 일기",
    page_icon="✍️",
)


class DiaryAnalysis(BaseModel):
    keywords: list[str]
    joy: int
    sadness: int
    anger: int
    anxiety: int
    calmness: int
    message: str


def load_data(filename):
    try:
        with open(filename, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return {}


def save_data(filename, data):
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def analyze_diary(content):
    prompt = f"""
    당신은 일기 애플리케이션의 감정 분석 AI입니다.
    다음은 사용자가 작성한 일기의 본문입니다.
    ---
    {content}
    ---
    이 본문을 토대로 아래 필드를 채워 주세요.
    - keywords: 핵심 키워드 5개
    - joy / sadness / anger / anxiety / calmness: 감정 점수 (각 0~10점)
    - message: 사용자에게 보낼 짧은 응원 메시지
      - 오늘의 일기에 위로와 공감을 표현합니다.
      - 계속 일기를 쓸 수 있도록 응원합니다.
      - 적당한 이모지를 섞어 친근하게 작성합니다.
    """
    response = client.responses.parse(
        model=DEFAULT_MODEL,
        input=prompt,
        text_format=DiaryAnalysis,
    )
    return response.output_parsed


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

st.title("감정 일기 ✍️")
st.caption("오늘 하루를 적어 보세요. AI가 감정을 살펴보고 다정한 한마디를 건네 드려요.")

with st.form("diary_form"):
    selected_date = st.date_input("일기 날짜")
    date_str = selected_date.strftime("%Y-%m-%d")
    selected_entry = data.get(date_str, {})
    default_content = selected_entry.get("content", "")
    content = st.text_area(
        "오늘의 이야기",
        default_content,
        height=220,
        placeholder="오늘 있었던 일, 기분, 떠오른 생각을 편하게 적어 보세요.",
    )
    clicked = st.form_submit_button(
        "오늘의 감정 알아보기",
      
    )

if clicked:
    analyzed = analyze_diary(content)
    today_data = {
        "date": date_str,
        "content": content,
        "keywords": analyzed.keywords,
        "joy": analyzed.joy,
        "sadness": analyzed.sadness,
        "anger": analyzed.anger,
        "anxiety": analyzed.anxiety,
        "calmness": analyzed.calmness,
        "message": analyzed.message,
    }
    today_data["total_score"] = calc_total_score(today_data)

    data[date_str] = today_data
    save_data(DATA_FILENAME, data)

selected_entry = data.get(date_str)

st.divider()
st.subheader(f"🌿 {date_str}의 감정 분석")
if not selected_entry:
    st.info("이 날짜에 저장된 일기가 아직 없어요. 위에 일기를 적고 분석해 보세요 🙂")
else:
    st.metric("오늘의 감정 점수", f"{selected_entry['total_score']} / 10")

    st.caption("감정 분포")
    emotion_scores = {
        "기쁨": selected_entry["joy"],
        "슬픔": selected_entry["sadness"],
        "분노": selected_entry["anger"],
        "불안": selected_entry["anxiety"],
        "평온": selected_entry["calmness"],
    }
    st.bar_chart(emotion_scores)

    st.caption("오늘의 키워드")
    st.write(" · ".join(selected_entry.get("keywords", [])))

    st.info(selected_entry["message"])
