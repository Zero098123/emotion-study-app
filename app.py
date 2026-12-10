import uuid
from datetime import datetime
import requests
import streamlit as st

WEBHOOK_URL = "https://script.google.com/macros/s/AKfycbxIU0JrDwOYYl8f-Fa8ucWgD7dFuOduRR2sdM6RAxDpM3pdgJkllO83ba2v3eLBpPfXgw/exec"

# Replace with your 15-18 Unlisted YouTube URLs (or public YouTube clip URLs)
VIDEOS = [
    {"id": "clip_01", "url": "https://www.youtube.com/watch?v=hdueIQ2ovlg"},
    {"id": "clip_02", "url": "https://www.youtube.com/watch?v=dB7K7E9n96c"},
    {"id": "clip_03", "url": "https://www.youtube.com/watch?v=pn-_9LQjptw"},
    {"id": "clip_04", "url": "https://www.youtube.com/watch?v=EmrDlGk-8Ao"},
    {"id": "clip_05", "url": "https://www.youtube.com/watch?v=V-MLRFT515Y"},
]

BFI44_ITEMS = [
    (1, "Is talkative", "E", False),
    (2, "Tends to find fault with others", "A", True),
    (3, "Does a thorough job", "C", False),
    (4, "Is depressed, blue", "N", False),
    (5, "Is original, comes up with new ideas", "O", False),
    (6, "Is reserved", "E", True),
    (7, "Is helpful and unselfish with others", "A", False),
    (8, "Can be somewhat careless", "C", True),
    (9, "Is relaxed, handles stress well", "N", True),
    (10, "Is curious about many different things", "O", False),
    (11, "Is full of energy", "E", False),
    (12, "Starts quarrels with others", "A", True),
    (13, "Is a reliable worker", "C", False),
    (14, "Can be tense", "N", False),
    (15, "Is ingenious, a deep thinker", "O", False),
    (16, "Generates a lot of enthusiasm", "E", False),
    (17, "Has a forgiving nature", "A", False),
    (18, "Tends to be disorganized", "C", True),
    (19, "Worries a lot", "N", False),
    (20, "Has an active imagination", "O", False),
    (21, "Tends to be quiet", "E", True),
    (22, "Is generally trusting", "A", False),
    (23, "Tends to be lazy", "C", True),
    (24, "Is emotionally stable, not easily upset", "N", True),
    (25, "Is inventive", "O", False),
    (26, "Has an assertive personality", "E", False),
    (27, "Can be cold and aloof", "A", True),
    (28, "Perseveres until the task is finished", "C", False),
    (29, "Can be moody", "N", False),
    (30, "Values artistic, aesthetic experiences", "O", False),
    (31, "Is sometimes shy, inhibited", "E", True),
    (32, "Is considerate and kind to almost everyone", "A", False),
    (33, "Does things efficiently", "C", False),
    (34, "Remains calm in tense situations", "N", True),
    (35, "Prefers work that is routine", "O", True),
    (36, "Is outgoing, sociable", "E", False),
    (37, "Is sometimes rude to others", "A", True),
    (38, "Makes plans and follows through with them", "C", False),
    (39, "Gets nervous easily", "N", False),
    (40, "Likes to reflect, play with ideas", "O", False),
    (41, "Has few artistic interests", "O", True),
    (42, "Likes to cooperate with others", "A", False),
    (43, "Is easily distracted", "C", True),
    (44, "Is sophisticated in art, music, or literature", "O", False),
]

EMOTIONS = ["Happiness", "Sadness", "Anger", "Fear", "Disgust", "Surprise"]

def compute_ocean(responses: dict) -> dict:
    scores = {"O": [], "C": [], "E": [], "A": [], "N": []}
    for idx, _, trait, is_rev in BFI44_ITEMS:
        val = 6 - responses[idx] if is_rev else responses[idx]
        scores[trait].append(val)
    return {t: round(sum(vals) / len(vals), 4) for t, vals in scores.items()}

st.set_page_config(page_title="Video Emotion Study", layout="centered")

if "step" not in st.session_state:
    st.session_state.step = "profile"
    st.session_state.person_id = str(uuid.uuid4())[:8]
    st.session_state.video_idx = 0

if st.session_state.step == "profile":
    st.title("Part 1: Profile & Personality Questionnaire")
    with st.form("bfi_form"):
        c1, c2, c3 = st.columns(3)
        age = c1.number_input("Age", 12, 99, 18)
        gender = c2.selectbox("Gender", ["Female", "Male", "Other / Prefer not to say"])
        culture = c3.text_input("Language / Culture", value="Uzbek")
        
        st.divider()
        st.write("**Rate how much you agree (1 = Disagree strongly, 5 = Agree strongly):**")
        responses = {
            idx: st.slider(f"{idx}. {text}", 1, 5, 3, key=f"q_{idx}")
            for idx, text, _, _ in BFI44_ITEMS
        }
        if st.form_submit_button("Continue to Videos"):
            st.session_state.demographics = {"age": age, "gender": gender, "culture": culture}
            st.session_state.ocean = compute_ocean(responses)
            st.session_state.step = "videos"
            st.rerun()

elif st.session_state.step == "videos":
    idx = st.session_state.video_idx
    if idx >= len(VIDEOS):
        st.success("Thank you! Your responses have been recorded.")
        st.stop()

    clip = VIDEOS[idx]
    st.title(f"Video {idx + 1} of {len(VIDEOS)}")
    st.video(clip["url"])

    with st.form(f"rate_{idx}"):
        st.write("**Rate each emotion you felt (1 = Not felt, 5 = Felt strongly):**")
        cols = st.columns(2)
        ratings = [
            cols[i % 2].slider(emo, 1, 5, 1, key=f"e_{idx}_{i}")
            for i, emo in enumerate(EMOTIONS)
        ]
        if st.form_submit_button("Submit & Next"):
            y_scaled = [round((r - 1) / 4.0, 4) for r in ratings]
            d = st.session_state.demographics
            o = st.session_state.ocean
            row = [
                datetime.utcnow().isoformat(),
                st.session_state.person_id,
                clip["id"],
                d["age"], d["gender"], d["culture"],
                o["O"], o["C"], o["E"], o["A"], o["N"],
                *ratings,
                *y_scaled
            ]
            res = requests.post(WEBHOOK_URL, json=row, timeout=10)
            if res.status_code == 200:
                st.session_state.video_idx += 1
                st.rerun()
            else:
                st.error("Failed to save response. Please try clicking Submit again.")
