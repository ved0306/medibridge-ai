# MediBridge AI (SDG 3 — Good Health & Well-Being)

A free, multilingual health literacy and medication adherence companion built with **Streamlit**, **SQLite**, and the **Google Gemini API (`gemini-3.5-flash`)**. MediBridge AI helps older adults, caregivers, and patients understand prescriptions in plain language, track daily medication schedules, prepare symptom summaries for doctors, and locate nearby pharmacies and public clinics.

## Key Features
1. **Prescription Explainer (OCR + AI):** Upload a prescription photo (`PNG`/`JPG`/`JPEG`) or paste text to receive plain-language dosing schedules, timing instructions, and key side-effect warnings in multiple languages (`English`, `Hindi`, `Marathi`, `Konkani`, `Spanish`, `French`).
2. **Smart Adherence & Refill Tracker:** Add medications, mark daily doses as taken with one click, reset daily progress, and receive automatic low-supply alerts when pills drop to 5 or fewer.
3. **Symptom & Side-Effect Triage Chat:** Guided conversational assistant that summarizes symptoms for a clinician, asks clarifying follow-up questions, and highlights urgent red-flag signs.
4. **Resource & Clinic Finder:** Filterable directory of sample public clinics, 24/7 pharmacies, and community health centers by category and operating hours.

## System Architecture
```text
User (Web Browser)
        │
        ▼
Streamlit Single-App UI (`app.py`)
  ├── Landing Page & Navigation Router (`st.session_state`)
  └── 4-Tab Workspace & Language Selector
        ├──► Prescription Explainer (OCR + LLM) ──► Google Gemini API (`gemini-3.5-flash`)
        ├──► Symptom & Side-Effect Triage Chat  ──► Google Gemini API (`gemini-3.5-flash`)
        ├──► Adherence & Refill Tracker         ──► SQLite Database (`medibridge.db`)
        └──► Clinic Finder                      ──► Local JSON (`sample_data/clinics.json`)
```

## Project Structure
```text
medibridge-ai/
├── .streamlit/
│   └── config.toml              # Custom medical-blue theme
├── sample_data/
│   ├── clinics.json             # Sample pharmacies & public clinics
│   └── sample_prescription.txt  # Sample anonymized prescription text
├── screenshots/                 # App screenshots for documentation
├── app.py                       # Main Streamlit app (UI + SQLite + Gemini API)
├── requirements.txt             # Python dependencies
├── .env.example                 # Safe template for API key configuration
├── .gitignore                   # Excludes .env, venv/, *.db, secrets.toml
└── README.md                    # Project documentation
```

## Run Locally (VS Code)
1. **Clone the repository:**
   ```bash
   git clone https://github.com/ved0306/medibridge-ai.git
   cd medibridge-ai
   ```
2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   ```
3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Configure your API key:**
   Create a `.env` file in the root folder (based on `.env.example`) and add your free key from Google AI Studio:
   ```env
   GEMINI_API_KEY=your_google_ai_studio_api_key_here
   ```
5. **Start the application:**
   ```bash
   streamlit run app.py
   ```

## Free Deployment (Streamlit Community Cloud)
1. Ensure this repository is **Public** on GitHub (`.env` and `medibridge.db` are automatically ignored via `.gitignore`).
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Click **Create app** and select `ved0306/medibridge-ai`, branch `main`, and main file path `app.py`.
4. Open **Advanced settings → Secrets** and add:
   ```toml
   GEMINI_API_KEY = "your_google_ai_studio_api_key_here"
   ```
5. Click **Deploy**.
6. Link : https://medibridge-ai-web.streamlit.app

## Tech Stack
* **Frontend & UI:** Streamlit + Custom CSS
* **AI & OCR:** Google Gemini API (`google-genai` SDK, `gemini-3.5-flash`) with automatic `503` retry handling
* **Database:** SQLite (`sqlite3`)
* **Utilities:** Pillow (`PIL`), `python-dotenv`
* **Hosting:** GitHub + Streamlit Community Cloud

## Security & Privacy Notes
* Never commit `.env` or `.streamlit/secrets.toml` to GitHub.
* Always use anonymized or sample prescriptions during demos and testing.
