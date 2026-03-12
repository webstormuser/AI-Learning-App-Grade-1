# app.py
import streamlit as st
import random
import tempfile
import re
from rapidfuzz import fuzz
import speech_recognition as sr
from gtts import gTTS
import PyPDF2
import io

st.set_page_config(page_title="Smart Learning App (Subject-aware)", layout="wide")
st.title("🎮 Smart Learning App for Kids — Subject-aware")

# ---------------------------
# Defaults / Word lists
# ---------------------------
DEFAULT_EN = ["hollow","peanut","chirpy","branch","friend","surprised","steal","squirrel"]
DEFAULT_HI = ["पेड़","चिड़िया","घोंसला","आँधी","शेर","जंगल","अंडे"]
DEFAULT_MR = ["पाणी","घर","शाळा","मित्र","पुस्तक","श्री"]

# ---------------------------
# Helper: extract words from uploaded PDF (optional)
# ---------------------------
def extract_words_from_pdf_buffer(pdf_buffer):
    try:
        reader = PyPDF2.PdfReader(pdf_buffer)
        tokens = []
        for page in reader.pages:
            text = page.extract_text() or ""
            tokens += re.findall(r"[^\W\d_]+", text, flags=re.UNICODE)
        # dedupe preserving order
        seen = set()
        out = []
        for t in tokens:
            t = t.strip()
            if not t:
                continue
            if t not in seen:
                seen.add(t)
                out.append(t)
        return out
    except Exception:
        return []

# ---------------------------
# Sidebar: optional PDF upload
# ---------------------------
st.sidebar.header("Data / Settings")
uploaded_pdf = st.sidebar.file_uploader("Upload dictation PDF (optional)", type=["pdf"])
if uploaded_pdf:
    pdf_words = extract_words_from_pdf_buffer(uploaded_pdf)
    # split tokens roughly by script
    EN_WORDS = [w.lower() for w in pdf_words if re.search(r"[A-Za-z]", w)]
    DEVA = [w for w in pdf_words if re.search(r"[\u0900-\u097F]", w)]
    EN_WORDS = EN_WORDS if EN_WORDS else DEFAULT_EN
    HI_WORDS = DEVA if DEVA else DEFAULT_HI
    MR_WORDS = DEVA if DEVA else DEFAULT_MR
else:
    EN_WORDS = DEFAULT_EN
    HI_WORDS = DEFAULT_HI
    MR_WORDS = DEFAULT_MR

# ---------------------------
# Session state initialization
# ---------------------------
if "stars" not in st.session_state:
    st.session_state["stars"] = 0
if "attempts" not in st.session_state:
    st.session_state["attempts"] = 0
if "correct" not in st.session_state:
    st.session_state["correct"] = 0

# Math question state (persist until Next pressed)
if "math_a" not in st.session_state:
    st.session_state["math_a"] = random.randint(1,10)
if "math_b" not in st.session_state:
    st.session_state["math_b"] = random.randint(1,10)
# Comparison state
if "comp_a" not in st.session_state:
    st.session_state["comp_a"] = random.randint(1,50)
if "comp_b" not in st.session_state:
    st.session_state["comp_b"] = random.randint(1,50)
# voice math state
if "math_voice_a" not in st.session_state:
    st.session_state["math_voice_a"] = random.randint(1,9)
if "math_voice_b" not in st.session_state:
    st.session_state["math_voice_b"] = random.randint(1,9)

# per-language current word (persist until Next)
if "en_word" not in st.session_state:
    st.session_state["en_word"] = random.choice(EN_WORDS)
if "hi_word" not in st.session_state:
    st.session_state["hi_word"] = random.choice(HI_WORDS)
if "mr_word" not in st.session_state:
    st.session_state["mr_word"] = random.choice(MR_WORDS)

# ---------------------------
# Subject & Mode selection (subject-aware modes)
# ---------------------------
subject = st.sidebar.selectbox("Choose Subject", ["Math","English","Hindi","Marathi","ENV"])

# Decide allowed modes by subject (disable by not showing option)
if subject == "Math":
    modes = ["Lesson","Oral Test","Dashboard"]
elif subject == "English":
    modes = ["Lesson","Oral Test","Writing Test","Composition","Dashboard"]
elif subject == "Hindi":
    # disable oral/writing/composition choices by not listing them
    modes = ["Lesson","Dashboard"]
elif subject == "Marathi":
    modes = ["Lesson","Dashboard"]
else:  # ENV
    # as requested: no Lesson for EVS
    modes = ["Composition","Dashboard"]

mode = st.sidebar.radio("Learning Mode", modes)

st.markdown(f"### Subject: **{subject}** — Mode: **{mode}**")
st.write("Stars:", st.session_state["stars"], "| Attempts:", st.session_state["attempts"], "| Correct:", st.session_state["correct"])

# ---------------------------
# UTILITY: play TTS
# ---------------------------
def play_tts(text, lang="en"):
    try:
        t = gTTS(text=text, lang=lang)
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
        t.save(tmp.name)
        st.audio(tmp.name)
    except Exception as e:
        st.warning("TTS not available: " + str(e))

# ---------------------------
# MATH — Lesson
# ---------------------------
if subject == "Math" and mode == "Lesson":
    st.header("🔢 Math — Lesson")

    tab_tables, tab_ops, tab_comp = st.tabs(["Tables","Operations","Comparison"])

    with tab_tables:
        table_n = st.selectbox("Choose table (1..12)", list(range(1,13)), index=2)
        if st.button("Show Table", key="show_table"):
            for i in range(1,13):
                st.write(f"{table_n} × {i} = {table_n*i}")

    with tab_ops:
        st.subheader("Operations — question stays until 'Next Question'")
        op = st.selectbox("Operation", ["Addition","Subtraction","Multiplication"], key="op_select")
        a = st.session_state["math_a"]
        b = st.session_state["math_b"]
        if op == "Addition":
            qtxt = f"{a} + {b}"
            correct_ans = a + b
        elif op == "Subtraction":
            A,B = max(a,b), min(a,b)
            qtxt = f"{A} - {B}"
            correct_ans = A - B
        else:
            qtxt = f"{a} × {b}"
            correct_ans = a * b

        st.write("Question:", qtxt)
        user_val = st.number_input("Enter answer:", step=1, key="op_answer")
        if st.button("Check Answer", key="check_op"):
            st.session_state["attempts"] += 1
            if user_val == correct_ans:
                st.success("Correct ⭐")
                st.session_state["stars"] += 1
                st.session_state["correct"] += 1
            else:
                st.error(f"Wrong — correct answer is {correct_ans}")

        if st.button("➡ Next Question", key="next_op"):
            st.session_state["math_a"] = random.randint(1,10)
            st.session_state["math_b"] = random.randint(1,10)
            st.rerun()

    with tab_comp:
        st.subheader("Comparison — Which is bigger?")
        a = st.session_state["comp_a"]
        b = st.session_state["comp_b"]
        st.write(f"Which number is bigger?  **{a}**  or  **{b}**")
        choice = st.radio("Select bigger number", [a,b], key="comp_choice")
        if st.button("Check Comparison", key="check_comp"):
            st.session_state["attempts"] += 1
            if choice == max(a,b):
                st.success("Correct ⭐")
                st.session_state["stars"] += 1
                st.session_state["correct"] += 1
            else:
                st.error(f"Wrong — bigger number is {max(a,b)}")
        if st.button("Next Comparison", key="next_comp"):
            st.session_state["comp_a"] = random.randint(1,50)
            st.session_state["comp_b"] = random.randint(1,50)
            st.rerun()

# ---------------------------
# MATH — Oral Test (numeric speech)
# ---------------------------
elif subject == "Math" and mode == "Oral Test":
    st.header("🔊 Math — Oral Test (speak the number)")
    a = st.session_state["math_voice_a"]
    b = st.session_state["math_voice_b"]
    st.write(f"What is **{a} + {b}**? Speak the number (e.g., 'eight' or '8').")
    if st.button("New Math Voice Question"):
        st.session_state["math_voice_a"] = random.randint(1,9)
        st.session_state["math_voice_b"] = random.randint(1,9)
        st.rerun()
    audio = st.audio_input("Record child's answer")
    if audio:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            tmp.write(audio.read())
            path = tmp.name
        r = sr.Recognizer()
        with sr.AudioFile(path) as source:
            audio_data = r.record(source)
        try:
            text = r.recognize_google(audio_data)
            st.write("Heard:", text)
            # try parse integer from recognized text
            m = re.search(r"-?\d+", text)
            val = int(m.group()) if m else None
            # fallback map words zero..twenty
            if val is None:
                word_map = {"zero":0,"one":1,"two":2,"three":3,"four":4,"five":5,"six":6,"seven":7,"eight":8,"nine":9,"ten":10}
                tokens = re.findall(r"[a-z]+", text.lower())
                for tk in tokens[::-1]:
                    if tk in word_map:
                        val = word_map[tk]; break
            st.session_state["attempts"] += 1
            correct_ans = a + b
            if val is not None and val == correct_ans:
                st.success("Correct ⭐")
                st.session_state["stars"] += 1
                st.session_state["correct"] += 1
            else:
                st.error(f"Incorrect — correct answer is {correct_ans}")
        except Exception as e:
            st.error("Transcription error: " + str(e))

# ---------------------------
# ENGLISH — all modes
# ---------------------------
elif subject == "English":
    # Lesson
    if mode == "Lesson":
        st.header("📚 English — Lesson")
        if "en_word" not in st.session_state:
            st.session_state["en_word"] = random.choice(EN_WORDS)
        st.markdown(f"### {st.session_state['en_word']}")
        st.image(f"https://source.unsplash.com/400x300/?{st.session_state['en_word']},cartoon")
        if st.button("🔊 Hear Word (English)", key="hear_en"):
            play = lambda txt: play_tts(txt, lang="en")
            play(st.session_state["en_word"])
        if st.button("Next English Word", key="next_en"):
            st.session_state["en_word"] = random.choice(EN_WORDS)
            st.rerun()

    # Oral Test (English letters)
    elif mode == "Oral Test":
        st.header("🎤 English — Oral Spelling Test")
        if "en_word" not in st.session_state:
            st.session_state["en_word"] = random.choice(EN_WORDS)
        st.write("Spell the word shown (letter by letter) or say the whole word.")
        st.write("Word (for parent):", st.session_state["en_word"])
        audio = st.audio_input("Record child's spelling")
        if st.button("Next English Oral", key="next_en_oral"):
            st.session_state["en_word"] = random.choice(EN_WORDS)
            st.rerun()
        if audio:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                tmp.write(audio.read()); path = tmp.name
            r = sr.Recognizer()
            with sr.AudioFile(path) as source:
                audio_data = r.record(source)
            try:
                text = r.recognize_google(audio_data)
                st.write("Heard:", text)
                # try extract letters (simple mapping)
                tokens = re.findall(r"[a-z]+", text.lower())
                # map common letter words to letters
                letter_map = {
                    "a":"a","ay":"a","b":"b","bee":"b","c":"c","cee":"c","d":"d","dee":"d",
                    "e":"e","ee":"e","f":"f","ef":"f","g":"g","gee":"g","h":"h","aitch":"h",
                    "i":"i","eye":"i","j":"j","jay":"j","k":"k","kay":"k","l":"l","el":"l",
                    "m":"m","em":"m","n":"n","en":"n","o":"o","oh":"o","p":"p","pee":"p",
                    "q":"q","cue":"q","r":"r","ar":"r","s":"s","ess":"s","t":"t","tee":"t",
                    "u":"u","you":"u","v":"v","vee":"v","w":"w","doubleyou":"w","x":"x","ex":"x","y":"y","why":"y","z":"z","zee":"z","zed":"z"
                }
                letters = []
                for tk in tokens:
                    if tk in letter_map:
                        letters.append(letter_map[tk])
                    elif len(tk) == 1:
                        letters.append(tk)
                spelled = "".join(letters) if letters else "".join(tokens)
                st.write("Detected:", spelled)
                score = fuzz.ratio(spelled, st.session_state["en_word"].lower())
                st.progress(score/100)
                st.session_state["attempts"] += 1
                if score >= 85:
                    st.success("Correct ⭐"); st.session_state["stars"] += 1; st.session_state["correct"] += 1
                else:
                    st.error("Incorrect"); st.write("Correct:", st.session_state["en_word"])
            except Exception as e:
                st.error("Transcription error: " + str(e))

    # Writing Test
    elif mode == "Writing Test":
        st.header("✍ English — Writing Test")
        if "en_word" not in st.session_state:
            st.session_state["en_word"] = random.choice(EN_WORDS)
        st.write("Write the spelling for:", st.session_state["en_word"])
        typed = st.text_input("Type child's answer", key="write_en")
        if st.button("Check Writing (EN)"):
            scored = fuzz.ratio(typed.strip().lower(), st.session_state["en_word"].lower())
            st.session_state["attempts"] += 1
            if scored >= 85:
                st.success("Correct ⭐"); st.session_state["stars"] += 1; st.session_state["correct"] += 1
            else:
                st.error("Incorrect — correct is " + st.session_state["en_word"])
        if st.button("Next English Writing"):
            st.session_state["en_word"] = random.choice(EN_WORDS)
            st.rerun()

    # Composition
    elif mode == "Composition":
        st.header("📝 English Composition")
        topic = st.selectbox("Topic", ["My School","Road Safety"])
        if topic == "My School":
            text = "My school is very beautiful. It has a big playground. I love my teachers."
        else:
            text = "We should follow traffic rules. Always cross at zebra crossing."
        st.info(text)
        recall = st.text_area("Write from memory")
        if st.button("Check Composition (EN)"):
            score = fuzz.ratio(recall.lower(), text.lower())
            st.write("Score:", score, "%")

# ---------------------------
# HINDI — only Lesson & Dashboard (oral/writing/composition disabled by UI)
# ---------------------------
elif subject == "Hindi":
    if mode == "Lesson":
        st.header("📘 हिंदी — Lesson")
        if "hi_word" not in st.session_state:
            st.session_state["hi_word"] = random.choice(HI_WORDS)
        st.markdown(f"### {st.session_state['hi_word']}")
        if st.button("🔊 सुनो (Listen Hindi)"):
            play_tts(st.session_state["hi_word"], lang="hi")
        if st.button("Next Hindi Word"):
            st.session_state["hi_word"] = random.choice(HI_WORDS)
            st.rerun()
    else:
        # mode should only be Dashboard (since we disabled others in modes list)
        st.info("Selected mode is not applicable for Hindi. Please choose 'Lesson' or 'Dashboard' from the sidebar.")

# ---------------------------
# MARATHI — only Lesson & Dashboard
# ---------------------------
elif subject == "Marathi":
    if mode == "Lesson":
        st.header("📗 मराठी — Lesson")
        if "mr_word" not in st.session_state:
            st.session_state["mr_word"] = random.choice(MR_WORDS)
        st.markdown(f"### {st.session_state['mr_word']}")
        if st.button("🔊 ऐका (Listen Marathi)"):
            play_tts(st.session_state["mr_word"], lang="mr")
        if st.button("Next Marathi Word"):
            st.session_state["mr_word"] = random.choice(MR_WORDS)
            st.rerun()
    else:
        st.info("Selected mode is not applicable for Marathi. Please choose 'Lesson' or 'Dashboard' from the sidebar.")

# ---------------------------
# ENV — no Lesson allowed (composition & dashboard only)
# ---------------------------
elif subject == "ENV":
    if mode == "Composition":
        st.header("🌍 EVS — Composition / Short Recall")
        topic = st.selectbox("Topic", ["Road Safety","My School"])
        if topic == "Road Safety":
            text = "We must follow traffic rules. Always cross the road safely."
        else:
            text = "My school is clean and has many classrooms."
        st.info(text)
        recall = st.text_area("Write from memory")
        if st.button("Check EVS Recall"):
            score = fuzz.ratio(recall.lower(), text.lower())
            st.write("Score:", score, "%")
    else:
        st.info("Selected mode is not applicable for EVS. Choose 'Composition' or 'Dashboard'.")

# ---------------------------
# DASHBOARD (global)
# ---------------------------
if mode == "Dashboard":
    st.header("📊 Parent Dashboard")
    attempts = st.session_state["attempts"]
    correct = st.session_state["correct"]
    stars = st.session_state["stars"]
    acc = round((correct/attempts*100),1) if attempts > 0 else 0.0
    st.metric("Stars", stars)
    st.metric("Attempts", attempts)
    st.metric("Correct", correct)
    st.metric("Accuracy %", f"{acc}%")
    # simple chart
    import pandas as pd
    days = list(range(1,8))
    scores = [min(100, max(30, random.randint(40,100))) for _ in days]
    df = pd.DataFrame({"day":days, "score":scores}).set_index("day")
    st.line_chart(df)

# EOF