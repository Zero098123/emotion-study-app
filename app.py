import os
import uuid
import pandas as pd
import streamlit as st

EXCEL_PATH = "dataset.xlsx"
VIDEO_DIR = "videos"  # Put your 30-60s .mp4 clips here

# Standard BFI-44 Items (1-indexed) and Reverse-Scored Keys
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

# Choose either Ekman's 6 or eMotions 6
EMOTIONS = ["Happiness", "Sadness", "Anger", "Fear", "Disgust", "Surprise"]

def compute_ocean(responses: dict) -> dict:
    scores = {"O": [], "C": [], "E": [], "A": [], "N": []}
    for idx, _, trait, is_rev in BFI44_ITEMS:
        val = responses[idx]
        if is_rev:
            val = 6 - val  # Reverse-score formula: x -> 6 - x
        scores[trait].append(val)
    return {t: round(sum(vals) / len(vals), 4) for t, vals in scores.items()}

st.set_page_config(page_title="Personality & Video Emotion Study", layout="centered")

if "step" not in st.session_state:
    st.session_state.step = "profile"
    st.session_state.person_id = str(uuid.uuid4())[:8]
    st.session_state.video_idx = 0

# --- STEP 1: Demographics & BFI-44 ---
if st.session_state.step == "profile":
    st.title("Part 1: Participant Profile & BFI-44")
    st.caption("Please rate how much you agree with each statement (1 = Disagree strongly, 5 = Agree strongly).")
    
    with st.form("bfi_form"):
        col1, col2, col3 = st.columns(3)
        age = col1.number_input("Age", min_value=12, max_value=99, value=18)
        gender = col2.selectbox("Gender", ["Female", "Male", "Other / Prefer not to say"])
        culture = col3.text_input("Language / Culture", value="Uzbek")
        
        st.divider()
        st.subheader("I see Myself as Someone Who...")
        responses = {}
        for idx, text, _, _ in BFI44_ITEMS:
            responses[idx] = st.slider(f"{idx}. {text}", 1, 5, 3, key=f"q_{idx}")
            
        submitted = st.form_submit_button("Start Video Session")
        if submitted:
            st.session_state.demographics = {"age": age, "gender": gender, "culture": culture}
            st.session_state.ocean = compute_ocean(responses)
            videos = sorted([f for f in os.listdir(VIDEO_DIR) if f.endswith((".mp4", ".mov", ".avi"))])
            st.session_state.videos = videos[:15]  # Cap at 15 clips per session
            st.session_state.step = "videos"
            st.rerun()

# --- STEP 2: Video Watching & 6-Emotion Rating ---
elif st.session_state.step == "videos":
    videos = st.session_state.videos
    v_idx = st.session_state.video_idx
    
    if v_idx >= len(videos):
        st.success("All videos completed! Thank you for participating.")
        st.stop()
        
    current_video = videos[v_idx]
    st.title(f"Video {v_idx + 1} of {len(videos)}")
    st.video(os.path.join(VIDEO_DIR, current_video))
    
    st.markdown("### Rate the emotions you felt while watching (1 = Not felt, 5 = Felt strongly)")
    with st.form(f"rating_form_{v_idx}"):
        ratings = {}
        cols = st.columns(2)
        for i, emo in enumerate(EMOTIONS):
            ratings[f"r_{i+1}_{emo.lower()}"] = cols[i % 2].slider(emo, 1, 5, 1, key=f"emo_{v_idx}_{i}")
            
        if st.form_submit_button("Submit & Next Video"):
            row = {
                "person_id": st.session_state.person_id,
                "video_id": current_video,
                **st.session_state.demographics,
                **st.session_state.ocean,
                **ratings,
            }
            # Rescale 1-5 to 0-1 labels: y = (r - 1) / 4
            for i, emo in enumerate(EMOTIONS):
                row[f"y_{i+1}"] = (ratings[f"r_{i+1}_{emo.lower()}"] - 1) / 4.0
                
            df_new = pd.DataFrame([row])
            if os.path.exists(EXCEL_PATH):
                df_existing = pd.read_excel(EXCEL_PATH)
                df_out = pd.concat([df_existing, df_new], ignore_index=True)
            else:
                df_out = df_new
            df_out.to_excel(EXCEL_PATH, index=False)
            
            st.session_state.video_idx += 1
            st.rerun()
