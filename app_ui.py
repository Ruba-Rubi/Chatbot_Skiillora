"""
Skillora Platform - Policy & Law Chatbot
Streamlit frontend connected to the FastAPI backend.
"""

import html
import os

import requests
import streamlit as st
import streamlit.components.v1 as components


st.set_page_config(
    page_title="Skillora Legal Guide",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

BACKEND = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")

USER_TYPES = ["Any", "Client", "Manufacturer", "Labour"]
POLICY_CATEGORIES = [
    "Any",
    "🛡️ PPC Law & Fraud Prevention",
    "✔️ Verification Process",
    "📋 Platform Policies",
    "⚖️ Dispute Resolution",
    "💼 Business Rules",
    "🔒 Data & Privacy",
    "❌ Penalties & Consequences",
]

EXAMPLE_QUESTIONS = [
    "What documents are required for Skillora verification?",
    "How does PPC law protect against fraud on the platform?",
    "What happens if a user violates platform policy?",
    "How can a manufacturer dispute a payment issue?",
    "What are the steps for profile verification?",
    "What are my rights under PPC law?",
]


def load_backend_meta():
    try:
        response = requests.get(f"{BACKEND}/meta", timeout=3)
        response.raise_for_status()
        meta = response.json()
        user_types_api = [u for u in meta.get("user_types", []) if u]
        categories_api = [c for c in meta.get("policy_categories", []) if c]
        return (
            list(dict.fromkeys(USER_TYPES + user_types_api)),
            list(dict.fromkeys(POLICY_CATEGORIES + categories_api)),
        )
    except Exception:
        return USER_TYPES, POLICY_CATEGORIES


def ask_backend(query, user_type, category):
    response = requests.get(
        f"{BACKEND}/ask",
        params={
            "query": query,
            "user_type": "" if user_type == "Any" else user_type,
            "category": "" if category == "Any" else category,
        },
        timeout=60,
    )
    response.raise_for_status()
    return response.json().get("answer", "No answer was returned.")


def voice_input_component():
    components.html("""
        <div style="display:flex;align-items:center;gap:10px;margin:6px 0;">
            <button onclick="startVoice()" style="padding:8px 18px;border-radius:999px;border:none;
                background:linear-gradient(135deg,#2583ff,#1557d6);color:#fff;font-weight:800;
                font-size:0.92rem;cursor:pointer;">🎙️ Speak</button>
            <span id="vst" style="font-size:0.82rem;color:#6b7280;"></span>
        </div>
        <script>
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        function startVoice(){
            if(!SR){document.getElementById('vst').innerText='❌ Not supported';return;}
            const r=new SR(); r.lang='ur-PK'; r.interimResults=false;
            document.getElementById('vst').innerText='🔴 Listening...';
            r.onresult=function(e){
                const t=e.results[0][0].transcript;
                document.getElementById('vst').innerText='✅ Sending: '+t;
                const url=new URL(window.parent.location.href);
                url.searchParams.set('voice_query', t);
                window.parent.location.href=url.toString();
            };
            r.onerror=function(e){document.getElementById('vst').innerText='⚠️ '+e.error;};
            r.start();
        }
        </script>
    """, height=55)


def tts_component(text: str):
    """Browser speechSynthesis se last AI reply sunao."""
    safe = text.replace("`", "'").replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")
    components.html(
        f"""
        <button onclick="speakText()" style="
            padding:6px 16px; border-radius:999px; border:none;
            background:linear-gradient(135deg,#19c6d8,#0e93a1);
            color:#fff; font-weight:800; font-size:0.85rem; cursor:pointer;
            box-shadow:0 6px 16px rgba(25,198,216,0.28);">
            🔊 Listen
        </button>
        <script>
        function speakText() {{
            if (!window.speechSynthesis) return;
            window.speechSynthesis.cancel();
            const u = new SpeechSynthesisUtterance("{safe}");
            u.lang = 'ur-PK';
            u.rate = 0.92;
            window.speechSynthesis.speak(u);
        }}
        </script>
        """,
        height=44,
    )


def submit_question(query, user_type, category):
    clean_question = query.strip()
    if not clean_question:
        st.warning("Please write a question first.")
        return

    st.session_state.messages.append({"role": "user", "content": clean_question})
    with st.spinner("Skillora AI is checking your policy and law context..."):
        try:
            answer = ask_backend(clean_question, user_type, category)
        except requests.exceptions.ConnectionError:
            answer = "Cannot connect to backend. Start it with: uvicorn backend.main:app --reload --port 8000"
        except requests.exceptions.HTTPError as exc:
            answer = f"Backend error: {exc}"
        except Exception as exc:
            answer = f"Error: {exc}"
    st.session_state.messages.append({"role": "assistant", "content": answer})
    st.session_state.clear_question_input = True
    st.rerun()


if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Assalam o Alaikum. Ask me about Skillora verification, platform rules, "
                "PPC fraud sections, disputes, privacy, or penalties."
            ),
        }
    ]

if st.session_state.get("clear_question_input"):
    st.session_state.question_input = ""
    st.session_state.clear_question_input = False

if "question_input" not in st.session_state:
    st.session_state.question_input = ""

if "mode_control" not in st.session_state:
    st.session_state.mode_control = "Light"

_vq = st.query_params.get("voice_query", "")
if _vq and _vq != st.session_state.get("_last_vq", ""):
    st.session_state._last_vq = _vq
    st.session_state._auto_submit = _vq
    st.query_params.clear()

all_types, all_cats = load_backend_meta()
current_mode = st.session_state.get("mode_control", "Light")
dark = current_mode == "Dark"

theme = {
    "app_bg": "#071326" if dark else "#edf5ff",
    "panel": "#0f1b2f" if dark else "#ffffff",
    "panel_soft": "#14233d" if dark else "#f7fbff",
    "line": "rgba(191,219,254,0.20)" if dark else "rgba(37, 99, 235, 0.16)",
    "text": "#f8fafc" if dark else "#101828",
    "muted": "#c8d5e8" if dark else "#4b607a",
    "blue": "#2583ff",
    "blue_dark": "#1557d6",
    "cyan": "#19c6d8",
    "user_bg": "#1d4ed8" if dark else "#e8f1ff",
    "assistant_bg": "#172033" if dark else "#ffffff",
}


def render_messages():
    rows = []
    for message in st.session_state.messages:
        role = "user" if message["role"] == "user" else "assistant"
        label = "You" if role == "user" else "Skillora AI"
        safe_content = html.escape(message["content"])
        rows.append(
            f"""
            <div class="message {role}">
                <div class="message-label">{label}</div>
                <div class="message-text">{safe_content}</div>
            </div>
            """
        )
    return "\n".join(rows)


st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

* {{
    box-sizing: border-box;
}}

html, body, [class*="css"] {{
    font-family: 'Inter', sans-serif;
}}

.stApp {{
    background:
        radial-gradient(circle at 16% 0%, {"rgba(37,131,255,0.24)" if not dark else "rgba(37,131,255,0.16)"}, transparent 34%),
        radial-gradient(circle at 88% 10%, {"rgba(25,198,216,0.16)" if not dark else "rgba(25,198,216,0.10)"}, transparent 28%),
        {theme["app_bg"]};
    color: {theme["text"]};
}}

.block-container {{
    max-width: 1240px;
    padding: 0.85rem 1rem 1.15rem;
}}

#MainMenu, footer, header {{
    visibility: hidden;
}}

.page-title {{
    margin: 0 0 1rem;
    text-align: center;
    padding: 1.15rem 1rem 0.35rem;
}}

.page-title h1 {{
    margin: 0;
    color: {theme["text"]};
    font-size: clamp(2rem, 4vw, 3.3rem);
    line-height: 1;
    font-weight: 900;
    letter-spacing: 0;
}}

.page-title h2 {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin: 0.55rem 0 0;
    padding: 0.46rem 1rem;
    border-radius: 999px;
    color: #ffffff;
    background: linear-gradient(135deg, {theme["blue"]}, {theme["cyan"]});
    font-size: clamp(0.95rem, 2vw, 1.25rem);
    line-height: 1.2;
    font-weight: 850;
    letter-spacing: 0;
    box-shadow: 0 12px 28px rgba(37, 131, 255, 0.25);
}}

div[data-testid="stVerticalBlockBorderWrapper"] {{
    border: 1px solid {theme["line"]} !important;
    border-radius: 24px !important;
    background: {theme["panel"]} !important;
    box-shadow: 0 24px 70px rgba(21, 87, 214, 0.14);
}}

.panel-title {{
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    margin: 0 0 0.85rem;
    color: {theme["text"]};
    font-size: 1.08rem;
    font-weight: 900;
}}

.panel-title:before {{
    content: "";
    width: 0.7rem;
    height: 0.7rem;
    border-radius: 999px;
    background: linear-gradient(135deg, {theme["blue"]}, {theme["cyan"]});
    box-shadow: 0 0 0 5px {"rgba(37,131,255,0.13)" if not dark else "rgba(37,131,255,0.20)"};
}}

.section-label {{
    margin: 0.95rem 0 0.45rem;
    color: {theme["muted"]};
    font-size: 0.74rem;
    font-weight: 900;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}}

.message {{
    display: grid;
    grid-template-columns: 7.2rem minmax(0, 1fr);
    gap: 0.9rem;
    padding: 0.9rem 0;
    border-bottom: 1px solid {theme["line"]};
    color: {theme["text"]};
    font-size: 0.95rem;
    line-height: 1.7;
    white-space: pre-wrap;
}}

.message:last-child {{
    border-bottom: 0;
}}

.message-label {{
    color: {theme["blue"]};
    font-size: 0.76rem;
    font-weight: 900;
    letter-spacing: 0.06em;
    text-transform: uppercase;
}}

.message.user .message-text {{
    color: {"#dbeafe" if dark else "#0f4bc2"};
    font-weight: 800;
}}

.message-text {{
    overflow-wrap: anywhere;
}}

.input-help {{
    margin: 0.85rem 0 0.45rem;
    padding: 0;
    color: {theme["muted"]};
    font-size: 0.82rem;
    font-weight: 700;
}}

.stTextArea textarea {{
    min-height: 86px !important;
    border-radius: 16px !important;
    border: 1px solid {theme["line"]} !important;
    background: {"rgba(255,255,255,0.92)" if not dark else "rgba(15,23,42,0.86)"} !important;
    color: {theme["text"]} !important;
    line-height: 1.55 !important;
}}

.stTextArea textarea:focus {{
    box-shadow: inset 0 0 0 2px rgba(47, 128, 255, 0.35) !important;
}}

.stButton > button {{
    min-height: 2.55rem;
    border-radius: 16px !important;
    border: 1px solid {theme["line"]} !important;
    background: {"linear-gradient(180deg, #ffffff, #f7fbff)" if not dark else "linear-gradient(180deg, #172033, #12213a)"} !important;
    color: {theme["text"]} !important;
    font-weight: 800 !important;
    box-shadow: 0 10px 22px rgba(21, 87, 214, 0.08) !important;
    white-space: normal !important;
    transition: transform 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease !important;
}}

.stButton > button:hover {{
    border-color: rgba(47, 128, 255, 0.52) !important;
    transform: translateY(-1px);
    box-shadow: 0 16px 30px rgba(21, 87, 214, 0.15) !important;
}}

.stButton > button[kind="primary"] {{
    border: 0 !important;
    border-radius: 999px !important;
    background: linear-gradient(135deg, {theme["blue"]}, {theme["blue_dark"]}) !important;
    color: #ffffff !important;
    box-shadow: 0 16px 32px rgba(37, 131, 255, 0.28) !important;
}}

div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {{
    border-radius: 16px;
    border-color: {theme["line"]};
    background: {"#ffffff" if not dark else "#172033"};
    color: {theme["text"]};
    box-shadow: 0 10px 20px rgba(21, 87, 214, 0.06);
}}

div[data-testid="stVerticalBlock"] div[data-testid="stVerticalBlockBorderWrapper"]:first-of-type {{
    position: relative;
    overflow: hidden;
}}

div[data-testid="stVerticalBlock"] div[data-testid="stVerticalBlockBorderWrapper"]:first-of-type:before {{
    content: "";
    position: absolute;
    inset: 0 0 auto 0;
    height: 0.35rem;
    background: linear-gradient(90deg, {theme["blue"]}, {theme["cyan"]});
}}

div[role="radiogroup"] label {{
    color: {theme["text"]} !important;
}}

@media (max-width: 860px) {{
    .message {{
        grid-template-columns: 1fr;
        gap: 0.15rem;
    }}
}}
</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="page-title">
        <h1>Skillora Legal Guide</h1>
        <h2>Chatbot</h2>
    </div>
    """,
    unsafe_allow_html=True,
)

left_col, right_col = st.columns([0.34, 0.66], gap="large")

with left_col:
    with st.container(border=True):
        st.markdown('<div class="panel-title">Options</div>', unsafe_allow_html=True)
        user_type_choice = st.selectbox("Role", all_types, key="user_type_choice")
        category_choice = st.selectbox("Policy Topic", all_cats, key="category_choice")
        st.radio("Theme", ["Light", "Dark"], horizontal=True, key="mode_control")

        st.markdown('<div class="section-label">Quick Questions</div>', unsafe_allow_html=True)
        for idx, question in enumerate(EXAMPLE_QUESTIONS):
            if st.button(question, key=f"quick_{idx}", use_container_width=True):
                submit_question(question, user_type_choice, category_choice)

with right_col:
    with st.container(border=True):
        st.markdown('<div class="panel-title">Chat</div>', unsafe_allow_html=True)
        with st.container(height=430, border=False):
            for message in st.session_state.messages:
                role = "user" if message["role"] == "user" else "assistant"
                label = "You" if role == "user" else "Skillora AI"
                safe_content = html.escape(message["content"])
                st.markdown(
                    f"""
                    <div class="message {role}">
                        <div class="message-label">{label}</div>
                        <div class="message-text">{safe_content}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.markdown('<div class="input-help">Type your question below. English answers in English, Roman Urdu answers in Roman Urdu.</div>', unsafe_allow_html=True)
        question_text = st.text_area(
            "Ask Skillora",
            key="question_input",
            placeholder="Type your question here...",
            label_visibility="collapsed",
        )

        # Voice Input
        voice_input_component()

        send_col, clear_col = st.columns([2.8, 1], gap="small")
        if send_col.button("Send", use_container_width=True, type="primary"):
            submit_question(question_text, user_type_choice, category_choice)

        if st.session_state.get("_auto_submit"):
            submit_question(st.session_state.pop("_auto_submit"), user_type_choice, category_choice)

        if clear_col.button("Clear", use_container_width=True):
            st.session_state.messages = [
                {
                    "role": "assistant",
                    "content": (
                        "Chat cleared. Ask me about Skillora verification, platform rules, "
                        "PPC fraud sections, disputes, privacy, or penalties."
                    ),
                }
            ]
            st.session_state.clear_question_input = True
            st.rerun()

        # TTS: last AI reply sunne ka button
        last_ai = next(
            (m["content"] for m in reversed(st.session_state.messages) if m["role"] == "assistant"),
            None,
        )
        if last_ai:
            st.markdown('<div class="section-label">Listen to last reply</div>', unsafe_allow_html=True)
            tts_component(last_ai)
