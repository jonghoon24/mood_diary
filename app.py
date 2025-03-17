import json

import streamlit as st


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


def calc_keyword_count(items):
    keyword_count = {}
    for item in items:
        for keyword in item["keywords"]:
            if keyword in keyword_count:
                keyword_count[keyword] += 1
            else:
                keyword_count[keyword] = 1
    return keyword_count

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
        new_item = {
            "date": date_str,
            "content": content,
            "keywords": [
                "키워드1",
                "키워드2",
                "키워드3",
                "키워드4",
                "키워드5"
            ],
            "total_score": 0,
            "joy": 0,
            "sadness": 0,
            "anger": 0,
            "anxiety": 0,
            "calmness": 0,
            "message": "예시 AI 메시지"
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
        st.info(f"{message}")


st.subheader(f"최근 일기 통계")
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

col21, col22 = st.columns(2)

with col21:
    st.text("키워드 통계")
    keyword_counts = calc_keyword_count(items)
    st.data_editor(keyword_counts, height=300, use_container_width=True)
  
with col22:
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