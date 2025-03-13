import json
import os

import streamlit as st
from dotenv import load_dotenv, find_dotenv
from openai import OpenAI

_ = load_dotenv(find_dotenv())

API_KEY = os.environ["API_KEY"]
DEFAULT_MODEL = "gpt-4o-mini"

client = OpenAI(api_key=API_KEY)

def load_data(filename):
    data = None
    try:
        with open(filename, "r", encoding="utf-8") as file:
            data = json.load(file)
    except:
        data = {}
    return data

def save_data(filename, data):
    try:
        with open(filename, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4, ensure_ascii=False)
    except Exception as e:
        print(e)

def calc_average_total_score(items):
    total_score_sum = 0
    for item in items:
        total_score_sum += item["total_score"]
    return round(total_score_sum / len(items), 2)

def calc_char_count(items):
    char_count = 0
    for item in items:
        char_count += len(item["content"])
    return char_count

def calc_keyword_count(items):
    keyword_count = {}
    for item in items:
        for keyword in item["keywords"]:
            if keyword in keyword_count:
                keyword_count[keyword] += 1
            else:
                keyword_count[keyword] = 1
    return keyword_count

def chat_completion(messages, model=DEFAULT_MODEL, temperature=0.7, **kwargs):
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        **kwargs,
    )
    return response.choices[0].message.content

def sentiment_analysis(content):
    prompt = f"""
    당신은 일기 애플리케이션의 감정 분석 AI입니다.
    다음은 사용자가 작성한 일기의 본문입니다.
    ---
    {content}
    ---
    이 본문을 토대로 아래 데이터를 생성해 JSON으로 답변하세요.
    - 일기에서 추출한 핵심 키워드 5개 (keywords)
    - 감정 점수 (0~10점)
      - 기쁨 (joy)
      - 슬픔 (sadness)
      - 분노 (anger)
      - 불안 (anxiety)
      - 평온 (calmness)
    다음은 답변 JSON형식의 예시입니다.
    ---
    {{
      "keywords": ["축구", "슛", "친구", "즐거웠다", "신난다"]
      "joy": 8,
      "sadness": 0,
      "anger": 0,
      "anxiety": 0,
      "camness": 1,
    }}
    """
    messages = [{"role": "user", "content": prompt}]
    data = json.loads(chat_completion(messages, temperature=0.1,
                      response_format={"type": "json_object"}))
    return data

def generate_message(today_data, recent_data):
    prompt = f"""
    당신은 일기 애플리케이션의 감정 분석 AI입니다.
    당신은 이미 일기에서 데이터를 분석했습니다.
    분석한 데이터의 형태는 다음과 같습니다.
    ---
    {{
      "date": "2025-02-02"
      "keywords": ["축구", "슛", "친구", "즐거웠다", "신난다"]
      "joy": 8,
      "sadness": 0,
      "anger": 0,
      "anxiety": 0,
      "camness": 1,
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
    
    위 데이터를 활용해 다음과 같은 내용을 포함한 메시지를 생성해 JSON으로 답변하세요.
    - 최근 감정 상태의 변화를 알려 주는 내용 (만약 최근 데이터가 없다면 생략합니다)
    - 오늘의 일기에 대해 위로와 공감하는 내용
    - 계속 일기를 쓸 수 있도록 응원하는 내용
    메시지의 스타일은 다음과 같이 해주세요.
    - 적당한 이모지를 섞어 친근한 느낌
    
    다음은 답변 JSON형식의 예시입니다.
    ---
    {{ "message": "최근 많이 슬펐던 것 같은데 오늘은 기분이 나아져서 다행이에요, 친구들과 함께 즐거운 시간 보내셨나요?😄 내일 숙제가 걱정이지만 잘 해낼 거에요. 어떤 하루를 보내고 돌아 오실지 벌써부터 궁금해지는 걸요?" }}
    """
    messages = [{"role": "user", "content": prompt}]
    data = json.loads(chat_completion(messages, temperature=0.8,
                      response_format={"type": "json_object"}))
    return data["message"]

def calc_total_score(item):
    score = (
        2 * item["joy"] +
        1.5 * item["calmness"] -
        2 * item["sadness"] -
        1.5 * item["anxiety"] -
        1.5 * item["anger"]
    )

    return round((score * 2) / 7, 2)

FILENAME = "data.json"
data = load_data(FILENAME)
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
            "keywords": analyzed["keywords"],
            "joy": analyzed["joy"],
            "sadness": analyzed["sadness"],
            "anger": analyzed["anger"],
            "anxiety": analyzed["anxiety"],
            "calmness": analyzed["calmness"],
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
            "keywords": analyzed["keywords"],
            "total_score": calc_total_score(analyzed),
            "joy": analyzed["joy"],
            "sadness": analyzed["sadness"],
            "anger": analyzed["anger"],
            "anxiety": analyzed["anxiety"],
            "calmness": analyzed["calmness"],
            "message": message,
        }
        data[date_str] = new_item
        save_data(FILENAME, data)
        st.rerun()

    if total_score is None:
        st.metric("오늘의 일기 점수", "0/10점")
    else:
        st.metric("오늘의 일기 점수", f"{total_score}/10점")
    if message is None:
        st.info("작성한 일기가 없어요. 일기를 써 보세요!")
    else:
        st.info(message)

st.text(f"최근 일기 통계")

col11, col12, col13 = st.columns(3)

with col11:
    average_total_score = calc_average_total_score(items)
    st.metric("평균 감정 점수", f"{average_total_score}점", border=True)

with col12:
    item_count = len(items)
    st.metric("작성한 일기 수", f"{item_count}개", border=True)

with col13:
    char_count = calc_char_count(items)
    st.metric("작성한 글자 수", f"{char_count}자", border=True)

st.text("내 감정 변화")
total_scores = []
for item in items:
    total_scores.append({
        "date": item["date"][5:],
        "total_score": item["total_score"],
    })
st.line_chart(total_scores, x="date", x_label="날짜",
              y="total_score", y_label="감정 점수")

col31, col32 = st.columns(2)

with col31:
    st.text("키워드 통계")
    keyword_counts = calc_keyword_count(items)
    st.data_editor(keyword_counts, height=300, use_container_width=True)

with col32:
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
