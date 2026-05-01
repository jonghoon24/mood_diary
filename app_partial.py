import json

import streamlit as st


DATA_FILENAME = "diary_data.json"

st.set_page_config(
    page_title="감정 일기",
    page_icon="✍️",
)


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
    return {
        "keywords": ["키워드1", "키워드2", "키워드3", "키워드4", "키워드5"],
        "joy": 5,
        "sadness": 3,
        "anger": 1,
        "anxiety": 2,
        "calmness": 6,
        "message": "임시 메시지입니다.",
    }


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

selected_date = st.date_input("일기 날짜")
date_str = selected_date.strftime("%Y-%m-%d")
selected_entry = data.get(date_str, {})
default_content = selected_entry.get("content", "")

content = st.text_area(
    "오늘의 이야기",
    value=default_content,
    height=220,
    placeholder="오늘 있었던 일, 기분, 떠오른 생각을 편하게 적어 보세요.",
)

clicked = st.button("오늘의 감정 알아보기")

if clicked:
    analyzed = analyze_diary(content)
    today_data = {
        "date": date_str,
        "content": content,
        "keywords": analyzed["keywords"],
        "joy": analyzed["joy"],
        "sadness": analyzed["sadness"],
        "anger": analyzed["anger"],
        "anxiety": analyzed["anxiety"],
        "calmness": analyzed["calmness"],
        "message": analyzed["message"],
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
