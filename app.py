import json
import os
import sqlite3
from io import BytesIO
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from google import genai
from PIL import Image

load_dotenv()

# --- Page Config (must be first Streamlit command) ---
st.set_page_config(
    page_title="MediBridge AI — Smart Health Companion",
    page_icon="💊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- Custom CSS for a Professional Landing Page & App UI ---
st.markdown("""
<style>
    /* Global spacing & clean typography */
    .block-container {
        padding-top: 4.5rem;
        padding-bottom: 3rem;
        max-width: 1120px;
    }

    /* Top navbar brand */
    .nav-brand {
        font-size: 1.35rem;
        font-weight: 800;
        color: #0F172A;
        letter-spacing: -0.02em;
    }
    .nav-brand span {
        color: #0284C7;
    }

    /* Hero section */
    .hero-box {
        background: linear-gradient(135deg, #0F172A 0%, #0369A1 100%);
        padding: 4rem 3rem;
        border-radius: 20px;
        color: #FFFFFF;
        margin: 1.2rem 0 2.5rem 0;
        box-shadow: 0 20px 40px -15px rgba(2, 132, 199, 0.3);
    }
    .hero-badge {
        display: inline-block;
        background: rgba(255, 255, 255, 0.16);
        color: #E0F2FE;
        padding: 0.35rem 0.9rem;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 600;
        letter-spacing: 0.03em;
        margin-bottom: 1.2rem;
    }
    .hero-title {
        font-size: 2.9rem;
        font-weight: 800;
        line-height: 1.15;
        margin: 0 0 1rem 0;
        color: #FFFFFF;
    }
    .hero-sub {
        font-size: 1.12rem;
        line-height: 1.65;
        color: #E0F2FE;
        max-width: 650px;
        margin-bottom: 0;
    }

    /* Section headings */
    .section-title {
        font-size: 1.6rem;
        font-weight: 700;
        color: #0F172A;
        margin: 1.5rem 0 0.3rem 0;
    }
    .section-sub {
        color: #64748B;
        font-size: 0.98rem;
        margin-bottom: 1.2rem;
    }

    /* Feature cards */
    .feature-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 1.5rem;
        height: 100%;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
    }
    .feature-icon {
        font-size: 1.7rem;
        margin-bottom: 0.6rem;
    }
    .feature-title {
        font-size: 1.08rem;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 0.4rem;
    }
    .feature-desc {
        font-size: 0.93rem;
        color: #475569;
        line-height: 1.55;
        margin: 0;
    }

    /* Step cards */
    .step-card {
        background: #F0F9FF;
        border: 1px solid #BAE6FD;
        border-radius: 14px;
        padding: 1.25rem 1.4rem;
    }
    .step-num {
        font-size: 0.8rem;
        font-weight: 800;
        color: #0284C7;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }
    .step-text {
        font-size: 0.96rem;
        font-weight: 600;
        color: #0F172A;
        margin-top: 0.3rem;
    }

    /* Footer */
    .footer {
        margin-top: 3rem;
        padding-top: 1.2rem;
        border-top: 1px solid #E2E8F0;
        text-align: center;
        color: #64748B;
        font-size: 0.86rem;
    }
</style>
""", unsafe_allow_html=True)

# --- API Key Loading (Streamlit Cloud secrets OR local .env) ---
def get_api_key() -> str:
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY", "")

api_key = get_api_key()
client = genai.Client(api_key=api_key) if api_key else None
MODEL_ID = "gemini-3.5-flash"
import time

def generate_with_retry(contents, retries=3, delay=2):
    for attempt in range(retries):
        try:
            return client.models.generate_content(
                model=MODEL_ID,
                contents=contents,
            )
        except Exception as e:
            if "503" in str(e) or "UNAVAILABLE" in str(e):
                if attempt < retries - 1:
                    time.sleep(delay * (attempt + 1))
                    continue
            raise

# --- SQLite Database Helpers ---
DB_NAME = "medibridge.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS medications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            dosage TEXT,
            schedule TEXT,
            pills_left INTEGER DEFAULT 30,
            taken_today INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

def add_medication(name: str, dosage: str, schedule: str, pills_left: int = 30):
    conn = sqlite3.connect(DB_NAME)
    conn.execute(
        "INSERT INTO medications (name, dosage, schedule, pills_left) VALUES (?, ?, ?, ?)",
        (name, dosage, schedule, pills_left),
    )
    conn.commit()
    conn.close()

def get_medications():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM medications").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def mark_dose_taken(med_id: int):
    conn = sqlite3.connect(DB_NAME)
    conn.execute(
        "UPDATE medications SET taken_today = 1, pills_left = MAX(0, pills_left - 1) WHERE id = ?",
        (med_id,),
    )
    conn.commit()
    conn.close()

def reset_daily_doses():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("UPDATE medications SET taken_today = 0")
    conn.commit()
    conn.close()

def load_clinics():
    clinic_file = Path(__file__).parent / "sample_data" / "clinics.json"
    if clinic_file.exists():
        return json.loads(clinic_file.read_text(encoding="utf-8"))
    return []

init_db()

# --- Navigation State ---
if "page" not in st.session_state:
    st.session_state.page = "landing"

def go_to(page_name: str):
    st.session_state.page = page_name
    st.rerun()

# ==============================================================================
# LANDING PAGE
# ==============================================================================
if st.session_state.page == "landing":
    # Navbar
    nav_l, nav_r = st.columns([4, 1])
    with nav_l:
        st.markdown('<div class="nav-brand">💊 MediBridge <span>AI</span></div>', unsafe_allow_html=True)
    with nav_r:
        if st.button("Open Workspace", type="primary", use_container_width=True):
            go_to("app")

    # Hero Section
    st.markdown("""
    <div class="hero-box">
        <div class="hero-badge">SDG 3 • GOOD HEALTH &amp; WELL-BEING</div>
        <h1 class="hero-title">Healthcare instructions,<br>made clear in your language.</h1>
        <p class="hero-sub">
            MediBridge AI helps patients and caregivers understand prescriptions in plain language,
            stay on top of daily doses with refill alerts, prepare symptom summaries for doctors,
            and locate nearby pharmacies and clinics.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Primary CTA Row
    cta1, cta2, cta3 = st.columns([1.4, 1.4, 3])
    with cta1:
        if st.button("Get Started — It's Free", type="primary", use_container_width=True):
            go_to("app")
    with cta2:
        if st.button("Explore Features ↓", use_container_width=True):
            st.toast("Scroll down to explore all 4 MediBridge AI modules.")

    # Features Section
    st.markdown('<div class="section-title">Everything you need in one health companion</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Designed for clarity, accessibility, and multilingual care.</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">📄</div>
            <div class="feature-title">Prescription Explainer (OCR + AI)</div>
            <p class="feature-desc">
                Upload a photo of a prescription or paste text to receive structured, plain-language
                dosing schedules and side-effect questions in English, Hindi, Marathi, Konkani, Spanish, or French.
            </p>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">⏰</div>
            <div class="feature-title">Smart Adherence &amp; Refill Tracker</div>
            <p class="feature-desc">
                Log medications, track daily doses with one click, and get instant low-supply alerts
                whenever a bottle drops to 5 pills or fewer.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.write("")
    col3, col4 = st.columns(2)
    with col3:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">🩺</div>
            <div class="feature-title">Symptom &amp; Side-Effect Triage</div>
            <p class="feature-desc">
                Describe how you feel in natural language to get a clean clinician-ready summary,
                follow-up questions, and urgent red-flag indicators.
            </p>
        </div>
        """, unsafe_allow_html=True)
    with col4:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">🏥</div>
            <div class="feature-title">Resource &amp; Clinic Finder</div>
            <p class="feature-desc">
                Quickly filter nearby public clinics, 24/7 pharmacies, and community health centers
                by category and operating hours.
            </p>
        </div>
        """, unsafe_allow_html=True)

    # How It Works Section
    st.markdown('<div class="section-title">How it works</div>', unsafe_allow_html=True)
    st.write("")
    s1, s2, s3 = st.columns(3)
    with s1:
        st.markdown("""
        <div class="step-card">
            <div class="step-num">Step 1</div>
            <div class="step-text">Choose your preferred language in the workspace sidebar.</div>
        </div>
        """, unsafe_allow_html=True)
    with s2:
        st.markdown("""
        <div class="step-card">
            <div class="step-num">Step 2</div>
            <div class="step-text">Upload a prescription, add daily meds, or describe symptoms.</div>
        </div>
        """, unsafe_allow_html=True)
    with s3:
        st.markdown("""
        <div class="step-card">
            <div class="step-num">Step 3</div>
            <div class="step-text">Follow clear schedules and bring concise summaries to your doctor.</div>
        </div>
        """, unsafe_allow_html=True)

    # Footer
    st.markdown("""
    <div class="footer">
        <strong>MediBridge AI</strong> &nbsp;•&nbsp; Built for Accessible, Multilingual Health Literacy (SDG 3)
    </div>
    """, unsafe_allow_html=True)

# ==============================================================================
# MAIN APP WORKSPACE
# ==============================================================================
else:
    if st.sidebar.button("← Back to Home", use_container_width=True):
        go_to("landing")

    st.sidebar.markdown("---")
    language = st.sidebar.selectbox(
        "Preferred Language",
        ["English", "Hindi", "Marathi", "Konkani", "Spanish", "French"],
    )

    st.markdown('<div class="nav-brand">💊 MediBridge <span>AI</span></div>', unsafe_allow_html=True)
    st.caption("Multilingual Prescription Explainer, Adherence Tracker & Symptom Triage")

    if not client:
        st.warning("`GEMINI_API_KEY` not found. Add it to your local `.env` file or Streamlit Secrets to enable AI features.")

    tab1, tab2, tab3, tab4 = st.tabs([
        "📄 Prescription Explainer",
        "⏰ Adherence & Refill Tracker",
        "🩺 Symptom Triage Chat",
        "🏥 Clinic Finder",
    ])

    # Tab 1: Prescription Explainer (OCR + LLM)
    with tab1:
        st.subheader("Upload a Prescription Photo or Paste Text")
        uploaded_file = st.file_uploader("Upload prescription image", type=["png", "jpg", "jpeg"])
        rx_text = st.text_area("Or paste prescription text here", height=120)

        if st.button("Explain Prescription", type="primary"):
            if not client:
                st.error("Please set GEMINI_API_KEY first.")
            elif not uploaded_file and not rx_text.strip():
                st.warning("Please upload an image or enter prescription text.")
            else:
                with st.spinner("Analyzing prescription..."):
                    prompt = f"""
                    You are MediBridge AI, a compassionate health literacy assistant.
                    Extract the medications, dosages, frequencies, and key warnings from the provided prescription.
                    Explain everything in plain, easy-to-read {language} suitable for older adults.
                    Structure your response with:
                    1. Medication Name & Purpose
                    2. When & How to Take It
                    3. Key Warnings / Side Effects to Ask a Doctor About
                    """
                    contents = [prompt]
                    if rx_text.strip():
                        contents.append(f"Prescription text:\n{rx_text}")
                    if uploaded_file:
                        img = Image.open(BytesIO(uploaded_file.getvalue()))
                        contents.append(img)

                    try:
                        response = generate_with_retry(contents)
                        
                        st.markdown(response.text)
                    except Exception as e:
                        st.error(f"Could not process prescription: {e}")

    # Tab 2: Adherence & Refill Tracker
    with tab2:
        st.subheader("Daily Schedule & Low-Supply Alerts")
        col_a, col_b = st.columns([4, 1])
        with col_b:
            if st.button("Reset Today's Doses"):
                reset_daily_doses()
                st.rerun()

        with st.expander("Add a New Medication"):
            c1, c2, c3, c4 = st.columns(4)
            name = c1.text_input("Medication Name")
            dosage = c2.text_input("Dosage (e.g., 500mg)")
            schedule = c3.text_input("Schedule (e.g., Morning after food)")
            pills = c4.number_input("Pills Left", min_value=1, value=30)
            if st.button("Save Medication") and name.strip():
                add_medication(name.strip(), dosage.strip(), schedule.strip(), int(pills))
                st.rerun()

        meds = get_medications()
        if not meds:
            st.info("No medications added yet. Use 'Add a New Medication' above to start tracking.")
        for m in meds:
            c1, c2, c3 = st.columns([3, 2, 1])
            c1.markdown(f"**{m['name']}** ({m['dosage']}) — {m['schedule']}")
            if m["pills_left"] <= 5:
                c2.error(f"Low supply: {m['pills_left']} pills left!")
            else:
                c2.success(f"Supply: {m['pills_left']} pills")
            if m["taken_today"]:
                c3.button("Taken ✅", key=f"t_{m['id']}", disabled=True)
            elif c3.button("Mark Taken", key=f"m_{m['id']}"):
                mark_dose_taken(m["id"])
                st.rerun()

    # Tab 3: Symptom Triage Chat
    with tab3:
        st.subheader("Symptom & Side-Effect Triage")
        if "messages" not in st.session_state:
            st.session_state.messages = []

        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        if prompt := st.chat_input("Describe any symptoms or possible side effects..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.chat_message("assistant"):
                if not client:
                    st.error("Please set GEMINI_API_KEY first.")
                else:
                    with st.spinner("Reviewing symptoms..."):
                        triage_prompt = f"""
                        You are MediBridge AI, a symptom & side-effect triage assistant.
                        Respond in {language}.
                        Based on the user's description:
                        1. Summarize the symptoms clearly so they can show it to a doctor.
                        2. Ask 2 short follow-up clarifying questions (e.g., duration, severity, meds taken).
                        3. Highlight any red-flag signs that require urgent/emergency care immediately.

                        User message: {prompt}
                        """
                        try:
                            response = generate_with_retry(triage_prompt)
                            st.markdown(response.text)
                            st.session_state.messages.append({"role": "assistant", "content": response.text})
                        except Exception as e:
                            st.error(f"Unable to reach triage service: {e}")

    # Tab 4: Clinic Finder
    with tab4:
        st.subheader("Nearby Pharmacies & Public Clinics")
        clinics = load_clinics()
        category = st.selectbox("Filter by type", ["All", "Public Clinic", "24/7 Pharmacy", "Community Health Center"])
        filtered = clinics if category == "All" else [c for c in clinics if c["type"] == category]
        if not filtered:
            st.info("No matching clinics found.")
        for c in filtered:
            st.markdown(f"**{c['name']}** — *{c['type']}* | {c['area']} ({c['hours']})")