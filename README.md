# AI FEEDBACK INTELLIGENCE SYSTEM
### Commercial-Quality AI SaaS Platform developed for Lunetron Web Services Internship Project

---

## 🚀 Overview

The **AI Feedback Intelligence System** is an enterprise multi-purpose feedback analytics platform. It ingests feedback across multiple channels (multiple CSV & Excel batch cohorts, public website URL scraping, authenticated webhooks, and embedded forms), processes unstructured text through an AI/NLP pipeline, semantically clusters repeated complaints into trackable issues, calculates transparent multi-factor priority scores, analyzes historical trends across time, synthesizes grounded actionable recommendations, and provides a Retrieval-Augmented Generation (RAG) conversational assistant.

---

## 🛠️ Technology Stack

- **Frontend**: React.js 19, Vite, Tailwind CSS, Framer Motion, Recharts, Lucide React, Three.js, React Three Fiber (`@react-three/fiber`, `@react-three/drei`), Axios, React Router Dom.
- **Backend**: Python 3.10+, FastAPI, Pydantic v2, RESTful APIs, Uvicorn, Pandas, OpenPyXL, Scikit-learn, NLTK, ReportLab, BeautifulSoup4.
- **Database & Cloud Infrastructure**: Supabase PostgreSQL with `pgvector` vector embeddings (384-dimensional cosine distance), Row Level Security (RLS) policies, and Supabase Auth.
- **AI / NLP Pipeline**: Text normalization, VADER sentiment intensity analysis (-1.0 to +1.0), 10-domain automatic category classifier, TF-IDF topic extraction, repeated complaint clustering, transparent priority scoring algorithm, and grounded RAG assistant.

---

## 📁 System Architecture & Directory Structure

```
AI Feedback Intelligence System/
├── backend/
│   ├── app/
│   │   ├── main.py                     # FastAPI application setup & CORS configuration
│   │   ├── config.py                   # Pydantic BaseSettings environment settings
│   │   ├── database.py                 # Supabase client wrapper & resilient local engine
│   │   ├── schemas/                    # Pydantic validation schemas
│   │   ├── routes/                     # Modular REST API endpoints
│   │   │   ├── auth.py                 # Supabase authentication
│   │   │   ├── workspaces.py           # Multi-tenant workspace management
│   │   │   ├── upload.py               # Multiple CSV & Excel upload
│   │   │   ├── feedback.py             # Direct feedback intake & record explorer
│   │   │   ├── analysis.py             # Executive metrics & category breakdowns
│   │   │   ├── trends.py               # Historical cohort comparison (Sep vs Nov)
│   │   │   ├── issues.py               # Issue cluster tracking & resolution loop
│   │   │   ├── recommendations.py      # Grounded AI action recommendations
│   │   │   ├── chatbot.py              # Feedback Intelligence RAG Assistant
│   │   │   ├── integrations.py         # URL scrapers, Webhooks, Embedded widgets
│   │   │   └── reports.py              # ReportLab PDF & CSV export
│   │   └── services/                   # Modular AI/ML algorithms & pipelines
│   │       ├── file_processor.py       # Pandas/OpenPyXL parsing & automatic column mapping
│   │       ├── preprocessing.py        # Text normalization & duplicate filtering
│   │       ├── sentiment.py            # Polarity scoring & confidence calculation
│   │       ├── categorization.py       # Domain taxonomy classifier
│   │       ├── topic_extraction.py     # TF-IDF key phrase extraction
│   │       ├── issue_detection.py      # Semantic complaint clustering into issues
│   │       ├── priority_engine.py      # Transparent multi-factor severity scoring
│   │       ├── recommendation_engine.py# Evidence-grounded recommendation generator
│   │       ├── historical_analysis.py  # Cross-dataset cohort delta calculation
│   │       ├── chatbot_service.py      # RAG assistant with accurate DB queries
│   │       ├── report_generator.py     # ReportLab PDF & CSV builder
│   │       └── data_store.py           # State management
│   ├── database/
│   │   └── supabase_schema.sql         # Production DDL, pgvector, RLS, and triggers
│   ├── sample_data/                    # Demonstration cohorts (Sep, Oct, Nov)
│   ├── requirements.txt
│   └── .env.example
│
└── frontend/
    ├── src/
    │   ├── components/                 # Reusable UI (Sidebar, Navbar, Canvas3D)
    │   ├── pages/                      # 12 navigation pages + Landing + Auth
    │   ├── context/                    # AuthContext & WorkspaceContext
    │   ├── services/                   # Axios API & Supabase JS client
    │   ├── App.jsx                     # Protected routing configuration
    │   └── main.jsx
    ├── tailwind.config.js
    └── package.json
```

---

## ⚡ Setup & Execution Guide

### 1. Backend Setup
```bash
# Navigate to backend directory
cd backend

# Activate Python virtual environment (already initialized in backend/venv)
venv\Scripts\activate

# Run FastAPI development server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
API Documentation will be available at: `http://localhost:8000/docs`

### 2. Frontend Setup
```bash
# In a new terminal, navigate to frontend directory
cd frontend

# Run Vite development server
npm run dev
```
Web application will be accessible at: `http://localhost:5173`

---

## 🗄️ Supabase Cloud Configuration

1. In your [Supabase Dashboard](https://supabase.com), create a new project.
2. Open the **SQL Editor** in Supabase.
3. Paste the contents of `backend/database/supabase_schema.sql` and run it. This creates:
   - All 11 relational tables (`profiles`, `workspaces`, `workspace_members`, `datasets`, `feedback_records`, `detected_issues`, `recommendations`, `website_integrations`, `chatbot_conversations`, `chatbot_messages`, `analysis_jobs`).
   - `pgvector` extension and 384-dimensional cosine index.
   - Row Level Security (RLS) policies for complete tenant isolation.
   - Profile creation trigger on new user signup.
4. Add your Supabase URL and keys to `backend/.env` and `frontend/.env`.
*(Note: The system also includes an autonomous resilient local engine, enabling complete evaluation and local testing immediately even before setting cloud keys!)*

### Key & attribute conventions

- `backend/.env` needs the **secret key** (`sb_secret_…`) in `SUPABASE_SERVICE_ROLE_KEY`; the backend uses it so Row Level Security is bypassed for server-side aggregation.
- `frontend/.env` needs the **publishable key** (`sb_publishable_…`) in `VITE_SUPABASE_ANON_KEY`.
- Primary keys generated by the application (`workspaces`, `datasets`, `feedback_records`, `detected_issues`, `recommendations`, `website_integrations`, `chatbot_*`, `analysis_jobs`) are **TEXT** (e.g. `ws-enterprise-01`, `ds-…`, `iss-…`) so the in-memory engine and Postgres share the same identifiers. Auth-linked columns (`profiles.id`, `workspace_members.user_id`, `created_by`, `resolved_by`) remain **UUID** to match `auth.users`.
- Dataset/issue uploads are **upserts**: a complaint cluster recurring in a later cohort merges into the existing row, so resolution status is never reset.

---

## 🧪 Demonstration & Evaluation Workflow

1. **Landing Page**: Visit `http://localhost:5173` to experience the 3D neural core visual (React Three Fiber), feature highlights, and interactive architecture preview.
2. **Launch Platform**: Click "Launch Platform" or "Sign In" to access the dashboard.
   - With a connected Supabase project, sign in with the demo account seeded during setup (see your local notes; change its password in Supabase Auth before sharing the project).
   - Without Supabase keys, the frontend falls back to demo mode and logs in with any credentials.
3. **Multi-Workspace Isolation**: Switch between *Lunetron Enterprise*, *ABC University*, or click **"+ New"** to create a custom workspace.
4. **Load Multi-Month Cohorts**: Go to **Upload Datasets** and click **"Load Sep, Oct & Nov Cohorts"**. 142 realistic records will be processed through the AI engine.
5. **Issue Resolution Loop**:
   - Go to **Issue Detection**: Notice recurring Wi-Fi and hostel issues. Change status from `Pending` to `Resolved` or log remediation steps.
6. **Historical Trend Analysis**:
   - Go to **Trend Analysis**: Select *September* vs *November*. Verify the **+51.5% positive sentiment shift** and **93.1% drop in negative complaints**.
7. **Feedback Intelligence Assistant**:
   - Go to **AI Chatbot**: Ask questions like *"Compare September and November feedback"* or *"What are the most common complaints?"*. Notice the exact metrics and cited records.
8. **Export Audit Reports**:
   - Go to **Reports**: Click **Download PDF Report** to receive a compiled ReportLab audit report with executive tables and grounded recommendations.
