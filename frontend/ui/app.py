from __future__ import annotations

import os
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
from visualizer import generate_charts  # noqa: E402


# ──────────────────────────────────────────────
# Helpers: conversation memory, follow-ups, export
# ──────────────────────────────────────────────

def _build_query_with_context(query: str, messages: list, max_pairs: int = 2) -> str:
    """Prepend recent Q&A history so the LLM can handle follow-up questions."""
    qa_pairs: list[tuple[str, str]] = []
    i = 0
    while i < len(messages):
        if messages[i]["role"] == "user":
            user_q = messages[i]["content"]
            if i + 1 < len(messages) and messages[i + 1]["role"] == "assistant":
                ai_ans = messages[i + 1].get("data", {}).get("answer", "")[:250]
                qa_pairs.append((user_q, ai_ans))
                i += 2
                continue
        i += 1

    recent = qa_pairs[-max_pairs:]
    if not recent:
        return query

    lines = []
    for q, a in recent:
        lines.append(f"Q: {q}")
        lines.append(f"A: {a.rstrip()}{'...' if len(a) >= 250 else ''}")

    return f"[Conversation context:\n" + "\n".join(lines) + f"]\n\nFollow-up question: {query}"


def _generate_follow_ups(query: str, company: str, year: str, quarter: str) -> list[str]:
    """Generate 3 contextual follow-up question suggestions."""
    q_lower = query.lower()
    co = company or "the company"
    period = f"{quarter} FY{year}" if quarter and year else (f"FY{year}" if year else "this period")

    suggestions: list[str] = []

    if any(w in q_lower for w in ["revenue", "earnings", "sales", "topline"]):
        suggestions.append(f"What were the main cost drivers affecting {co}'s margins in {period}?")
    if any(w in q_lower for w in ["profit", "margin", "ebitda", "pat"]):
        suggestions.append(f"How did {co}'s operating expenses trend in {period}?")
    if any(w in q_lower for w in ["risk", "challenge", "concern", "threat"]):
        suggestions.append(f"What mitigation strategies did {co} outline for these risks?")
    if any(w in q_lower for w in ["q3", "q2", "q1", "q4", "quarter"]):
        quarters = ["Q1", "Q2", "Q3", "Q4"]
        curr = next((q for q in quarters if q.lower() in q_lower), None)
        if curr:
            idx = quarters.index(curr)
            prev = quarters[idx - 1] if idx > 0 else quarters[-1]
            prev_yr = year if idx > 0 else (str(int(year) - 1) if year.isdigit() else year)
            suggestions.append(f"How does this compare to {co}'s {prev} FY{prev_yr} results?")
    if any(w in q_lower for w in ["annual", "fy", "year"]):
        suggestions.append(f"What is {co}'s management guidance for the next fiscal year?")

    generic = [
        f"What key risks did {co} highlight in {period}?",
        f"What segments drove {co}'s growth in {period}?",
        f"What is management's outlook for {co} going forward?",
        f"How did {co}'s capital expenditure change in {period}?",
    ]
    for g in generic:
        if len(suggestions) >= 3:
            break
        if g not in suggestions:
            suggestions.append(g)

    return suggestions[:3]


def _export_chat_as_markdown(messages: list) -> str:
    lines = [
        f"# FinSight AI — Research Session",
        f"*Exported: {datetime.now().strftime('%Y-%m-%d %H:%M')}*",
        "",
        "---",
        "",
    ]
    for msg in messages:
        if msg["role"] == "user":
            lines.append(f"## 🧑 Question\n\n{msg['content']}\n")
        elif msg["role"] == "assistant":
            data = msg.get("data", {})
            lines.append(f"## 📊 Answer\n\n{data.get('answer', '')}\n")
            if data.get("key_points"):
                lines.append("**Key Points:**\n")
                lines.extend(f"- {p}" for p in data["key_points"])
                lines.append("")
            if data.get("citations"):
                lines.append("**Citations:** " + ", ".join(c["label"] for c in data["citations"]) + "\n")
            if data.get("web_sources"):
                lines.append("**Web Sources:**\n")
                for ws in data["web_sources"]:
                    lines.append(f"- [{ws['title']}]({ws['url']})")
                lines.append("")
            lines.append("---\n")
    return "\n".join(lines)

API_BASE = os.getenv("API_BASE", "http://localhost:8000")

# ──────────────────────────────────────────────
# Page Configuration
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="FinSight AI — Financial Research Copilot",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────────
# Inject Custom CSS — Premium Dark Theme + Animations
# ──────────────────────────────────────────────
st.markdown("""
<style>
/* ── Import Google Font ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

/* ── Global Reset ── */
html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

/* ── Main container ── */
.stApp {
    background: linear-gradient(135deg, #0a0e1a 0%, #111827 40%, #0f172a 100%);
}

/* ── Hide Streamlit's auto-generated page nav (we use our own) ── */
[data-testid="stSidebarNav"] { display: none !important; }

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #111827 0%, #1e293b 100%) !important;
    border-right: 1px solid rgba(99, 102, 241, 0.15);
}
section[data-testid="stSidebar"] .stMarkdown h1,
section[data-testid="stSidebar"] .stMarkdown h2,
section[data-testid="stSidebar"] .stMarkdown h3 {
    color: #e2e8f0 !important;
    font-weight: 600 !important;
}

/* ── Hero Section ── */
.hero-container {
    text-align: center;
    padding: 2.5rem 1rem 1.5rem;
    animation: fadeInDown 0.8s ease-out;
}
.hero-title {
    font-size: 2.6rem;
    font-weight: 800;
    background: linear-gradient(135deg, #818cf8, #6366f1, #a78bfa, #c084fc);
    background-size: 200% auto;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: shimmer 4s ease infinite;
    margin-bottom: 0.3rem;
    letter-spacing: -0.02em;
}
.hero-subtitle {
    font-size: 1.1rem;
    color: #94a3b8;
    font-weight: 400;
    max-width: 650px;
    margin: 0 auto 0.6rem auto;
    line-height: 1.6;
}
.hero-badge {
    display: inline-block;
    background: rgba(99, 102, 241, 0.12);
    border: 1px solid rgba(99, 102, 241, 0.25);
    padding: 0.35rem 1rem;
    border-radius: 999px;
    font-size: 0.78rem;
    color: #a5b4fc;
    font-weight: 500;
    letter-spacing: 0.03em;
    margin-bottom: 0.3rem;
}

@keyframes shimmer {
    0% { background-position: 0% center; }
    50% { background-position: 200% center; }
    100% { background-position: 0% center; }
}
@keyframes fadeInDown {
    from { opacity: 0; transform: translateY(-18px); }
    to { opacity: 1; transform: translateY(0); }
}
@keyframes fadeInUp {
    from { opacity: 0; transform: translateY(18px); }
    to { opacity: 1; transform: translateY(0); }
}
@keyframes fadeIn {
    from { opacity: 0; }
    to { opacity: 1; }
}
@keyframes slideInLeft {
    from { opacity: 0; transform: translateX(-20px); }
    to { opacity: 1; transform: translateX(0); }
}
@keyframes pulse-ring {
    0% { box-shadow: 0 0 0 0 rgba(99,102,241,0.25); }
    70% { box-shadow: 0 0 0 8px rgba(99,102,241,0); }
    100% { box-shadow: 0 0 0 0 rgba(99,102,241,0); }
}

/* ── Feature Cards ── */
.features-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 1rem;
    margin: 1rem auto 1.5rem auto;
    max-width: 900px;
    animation: fadeInUp 0.8s ease-out 0.2s both;
}
.feature-card {
    background: rgba(30, 41, 59, 0.6);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(99, 102, 241, 0.12);
    border-radius: 12px;
    padding: 1.2rem 1rem;
    text-align: center;
    transition: all 0.3s cubic-bezier(.4,0,.2,1);
}
.feature-card:hover {
    border-color: rgba(99, 102, 241, 0.4);
    transform: translateY(-3px);
    box-shadow: 0 8px 30px rgba(99, 102, 241, 0.1);
}
.feature-icon {
    font-size: 1.6rem;
    margin-bottom: 0.5rem;
}
.feature-title {
    font-size: 0.85rem;
    font-weight: 600;
    color: #e2e8f0;
    margin-bottom: 0.3rem;
}
.feature-desc {
    font-size: 0.73rem;
    color: #94a3b8;
    line-height: 1.45;
}

/* ── Glass Cards ── */
.glass-card {
    background: rgba(30, 41, 59, 0.45);
    backdrop-filter: blur(16px);
    border: 1px solid rgba(99, 102, 241, 0.1);
    border-radius: 14px;
    padding: 1.4rem;
    margin-bottom: 1rem;
    animation: fadeIn 0.5s ease-out;
}
.glass-card-header {
    font-size: 0.95rem;
    font-weight: 600;
    color: #c4b5fd;
    margin-bottom: 0.6rem;
    display: flex;
    align-items: center;
    gap: 0.45rem;
}

/* ── Mode Selector Pills ── */
.mode-indicator {
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    padding: 0.2rem 0.65rem;
    border-radius: 999px;
    font-size: 0.68rem;
    font-weight: 600;
    letter-spacing: 0.03em;
}
.mode-easy {
    background: rgba(52, 211, 153, 0.12);
    border: 1px solid rgba(52, 211, 153, 0.3);
    color: #6ee7b7;
}
.mode-medium {
    background: rgba(251, 191, 36, 0.12);
    border: 1px solid rgba(251, 191, 36, 0.3);
    color: #fcd34d;
}
.mode-advanced {
    background: rgba(244, 63, 94, 0.12);
    border: 1px solid rgba(244, 63, 94, 0.3);
    color: #fda4af;
}

/* ── Chat Messages ── */
.stChatMessage {
    animation: fadeInUp 0.3s ease-out;
}
div[data-testid="stChatMessageContent"] {
    background: rgba(30, 41, 59, 0.4) !important;
    border: 1px solid rgba(99, 102, 241, 0.08) !important;
    border-radius: 12px !important;
}

/* ── Metrics ── */
div[data-testid="stMetricValue"] {
    color: #a5b4fc !important;
    font-weight: 700 !important;
}
div[data-testid="stMetricLabel"] {
    color: #94a3b8 !important;
}

/* ── Buttons ── */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #6366f1, #8b5cf6) !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: all 0.25s ease !important;
}
.stButton > button[kind="primary"]:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 20px rgba(99, 102, 241, 0.35) !important;
}
.stButton > button {
    border-radius: 10px !important;
    transition: all 0.25s ease !important;
}

/* ── Expanders ── */
.streamlit-expanderHeader {
    background: rgba(30, 41, 59, 0.4) !important;
    border-radius: 10px !important;
    border: 1px solid rgba(99, 102, 241, 0.1) !important;
}

/* ── Dataframes ── */
.stDataFrame {
    border-radius: 10px;
    overflow: hidden;
}

/* ── Chat Input ── */
div[data-testid="stChatInput"] {
    border-top: 1px solid rgba(99, 102, 241, 0.12) !important;
}
div[data-testid="stChatInput"] textarea {
    background: rgba(30, 41, 59, 0.5) !important;
    border: 1px solid rgba(99, 102, 241, 0.2) !important;
    border-radius: 12px !important;
    color: #e2e8f0 !important;
}

/* ── Tooltips / Help ── */
.help-tip {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    background: rgba(99, 102, 241, 0.08);
    border: 1px solid rgba(99, 102, 241, 0.15);
    border-radius: 8px;
    padding: 0.45rem 0.8rem;
    margin: 0.3rem 0;
    font-size: 0.76rem;
    color: #a5b4fc;
    line-height: 1.5;
    animation: fadeIn 0.5s ease-out;
}
.help-tip-icon {
    font-size: 0.9rem;
    flex-shrink: 0;
}

/* ── Divider ── */
hr {
    border-color: rgba(99, 102, 241, 0.1) !important;
}

/* ── Section titles ── */
.section-header {
    font-size: 0.85rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #6366f1;
    margin: 1.2rem 0 0.5rem 0;
    display: flex;
    align-items: center;
    gap: 0.4rem;
}

/* ── Status Indicator ── */
.status-dot {
    display: inline-block;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #34d399;
    animation: pulse-ring 1.8s infinite;
    margin-right: 5px;
}

/* ── Onboarding banner ── */
.onboarding-banner {
    background: linear-gradient(135deg, rgba(99,102,241,0.08), rgba(168,85,247,0.06));
    border: 1px solid rgba(99, 102, 241, 0.15);
    border-radius: 12px;
    padding: 1rem 1.2rem;
    margin: 0.5rem 0 1rem 0;
    animation: fadeInUp 0.6s ease-out 0.3s both;
}
.onboarding-title {
    font-size: 0.88rem;
    font-weight: 600;
    color: #c4b5fd;
    margin-bottom: 0.4rem;
}
.onboarding-text {
    font-size: 0.76rem;
    color: #94a3b8;
    line-height: 1.6;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(99,102,241,0.2); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: rgba(99,102,241,0.4); }
</style>
""", unsafe_allow_html=True)


# ──────────────────────────────────────────────
# Session State Init
# ──────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "show_hero" not in st.session_state:
    st.session_state.show_hero = True


# ──────────────────────────────────────────────
# Sidebar
# ──────────────────────────────────────────────
# ── Session state for answer mode ──────────────────────────────────────────────
if "answer_mode" not in st.session_state:
    st.session_state.answer_mode = "medium"

with st.sidebar:
    # ── Branding + Navigation ──
    st.markdown("""
    <div style="padding:1rem 0.25rem 0.6rem;text-align:center;">
        <div style="font-size:1.45rem;font-weight:800;
            background:linear-gradient(135deg,#818cf8,#c084fc);
            -webkit-background-clip:text;-webkit-text-fill-color:transparent;
            letter-spacing:-0.02em;">📊 FinSight AI</div>
        <div style="font-size:0.68rem;color:#64748b;margin-top:0.1rem;letter-spacing:0.04em;">
            Financial Research Copilot
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("---")
    st.page_link("app.py",                          label="🏠  Home")
    st.page_link("pages/1_Learn_FinSight.py",       label="📚  Learn FinSight")
    st.page_link("pages/2_Document_Library.py",     label="📂  Document Library")
    st.page_link("pages/3_Analytics_Dashboard.py",  label="📊  Analytics Dashboard")
    st.markdown("---")

    # --- Filters ---
    st.markdown('<div class="section-header">🔎 Data Filters</div>', unsafe_allow_html=True)

    @st.cache_data(ttl=30, show_spinner=False)
    def _fetch_companies() -> list[str]:
        try:
            resp = requests.get(f"{API_BASE}/api/query/companies", timeout=10)
            if resp.ok:
                return resp.json().get("companies", [])
        except Exception as e:
            st.warning(f"⚠️ Could not connect to API to fetch companies. Is the backend running? ({e})")
        
        # Explicitly clear cache so we retry next time if it fails
        _fetch_companies.clear()
        return ["Reliance", "TCS", "Infosys", "HDFC Bank"]  # Fallback subset

    available_companies = _fetch_companies()
    company_options = [""] + available_companies
    company = st.selectbox(
        "Company",
        options=company_options,
        format_func=lambda x: "All Companies" if x == "" else x,
        help="Filter responses to a specific company's filings and transcripts.",
    )

    year = st.text_input("Year", help="e.g. 2024 — narrows context to a specific fiscal year")
    quarter = st.selectbox("Quarter", ["", "Q1", "Q2", "Q3", "Q4"], help="Filter to a specific quarter")
    doc_type = st.selectbox(
        "Document Type",
        ["", "earnings_call", "annual_report", "regulatory_filing"],
        help="Restrict to a specific type of financial document.",
    )

    st.markdown("")

    # --- Web Search Toggle ---
    st.markdown('<div class="section-header">🌐 Live Data</div>', unsafe_allow_html=True)

    web_search_enabled = st.toggle(
        "Enable Web Search",
        value=True,
        help="When enabled, the AI searches the web for recent data to supplement indexed documents.",
    )
    if web_search_enabled:
        st.markdown("""
        <div class="help-tip">
            <span class="help-tip-icon">🌐</span>
            <span>Web search is <b>active</b>. Responses will include live market data and recent news alongside indexed documents.</span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("")

    # --- Export chat ---
    if st.session_state.get("messages"):
        st.markdown('<div class="section-header">💾 Session</div>', unsafe_allow_html=True)
        md_export = _export_chat_as_markdown(st.session_state.messages)
        st.download_button(
            label="📥 Export Chat as Markdown",
            data=md_export,
            file_name=f"finsight_{datetime.now().strftime('%Y%m%d_%H%M')}.md",
            mime="text/markdown",
            use_container_width=True,
            help="Download your full conversation as a Markdown file.",
        )
        if st.button("🗑️ Clear Chat", use_container_width=True):
            st.session_state.messages = []
            st.rerun()

    st.markdown("")
    st.markdown("---")
    st.markdown("""
    <div style="text-align:center; padding:.5rem 0;">
        <div style="font-size:.72rem; color:#64748b;">Powered by</div>
        <div style="font-size:.85rem; font-weight:700; color:#818cf8;">FinSight AI Engine v2.0</div>
        <div style="font-size:.68rem; color:#475569; margin-top:.2rem;">RAG · LLM · Web Search</div>
    </div>
    """, unsafe_allow_html=True)


# ──────────────────────────────────────────────
# Hero Section (shown when chat is empty)
# ──────────────────────────────────────────────
if not st.session_state.messages:
    st.markdown("""
    <div class="hero-container">
        <div class="hero-badge">🔒 Source-Grounded · No Hallucination · No Investment Advice</div>
        <div class="hero-title">FinSight AI</div>
        <div class="hero-subtitle">
            The intelligent financial research copilot for analysts & enthusiasts.
            Ask questions about earnings calls, annual reports, and regulatory filings — grounded in real documents with full citations.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Feature cards
    st.markdown("""
    <div class="features-grid">
        <div class="feature-card">
            <div class="feature-icon">📄</div>
            <div class="feature-title">Document-Grounded</div>
            <div class="feature-desc">Every answer is backed by indexed filings & transcripts with full citations</div>
        </div>
        <div class="feature-card">
            <div class="feature-icon">🔍</div>
            <div class="feature-title">Smart Retrieval</div>
            <div class="feature-desc">Semantic search with temporal awareness — compare QoQ and YoY effortlessly</div>
        </div>
        <div class="feature-card">
            <div class="feature-icon">🌐</div>
            <div class="feature-title">Web-Augmented</div>
            <div class="feature-desc">Supplements answers with live web data for the most current market context</div>
        </div>
        <div class="feature-card">
            <div class="feature-icon">🛡️</div>
            <div class="feature-title">Compliance-Safe</div>
            <div class="feature-desc">Built-in guardrails prevent investment advice, price predictions & speculation</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Onboarding guide
    st.markdown("""
    <div class="onboarding-banner">
        <div class="onboarding-title">👋 New Here? Quick Start Guide</div>
        <div class="onboarding-text">
            <b>1.</b> Pick an <b>Answer Mode</b> just above the chat box — Easy for quick summaries, Advanced for full research reports.<br>
            <b>2.</b> Optionally select a <b>Company</b>, <b>Year</b>, or <b>Quarter</b> in the sidebar to focus your query.<br>
            <b>3.</b> Type your question below — e.g. <i>"How did TCS perform in Q3 FY24?"</i><br>
            <b>4.</b> Explore the response: key metrics, charts, citations, source figures, and quality scores are shown automatically.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Sample queries
    st.markdown('<div class="section-header" style="justify-content:center;">💬 Try asking</div>', unsafe_allow_html=True)
    sample_cols = st.columns(3)
    sample_queries = [
        "How did Reliance perform in Q3 FY24 compared to Q3 FY23?",
        "What are the key risks highlighted in TCS FY24 annual report?",
        "Summarize Infosys Q2 FY24 earnings call highlights.",
    ]
    for i, sq in enumerate(sample_queries):
        with sample_cols[i]:
            if st.button(sq, key=f"sample_{i}", use_container_width=True):
                st.session_state.messages.append({"role": "user", "content": sq})
                st.rerun()

    # Upload section inside an expander to keep hero clean
    with st.expander("📎 Upload Financial Documents", expanded=False):
        st.markdown("""
        <div class="help-tip">
            <span class="help-tip-icon">📁</span>
            <span>Upload PDF, TXT, JSON, or CSV files to add them to the knowledge base. They'll be indexed and available for querying immediately.</span>
        </div>
        """, unsafe_allow_html=True)

        upload_cols = st.columns([2, 1, 1, 1])
        with upload_cols[0]:
            uploaded_file = st.file_uploader(
                "Choose a document",
                type=["pdf", "txt", "json", "md", "csv"],
                help="Supported: PDF, TXT, JSON, MD, CSV",
            )
        with upload_cols[1]:
            upload_company = st.selectbox(
                "Company",
                options=[""] + available_companies,
                format_func=lambda x: "Select company..." if x == "" else x,
                key="upload_company",
            )
        with upload_cols[2]:
            upload_year = st.text_input("Year", key="upload_year")
        with upload_cols[3]:
            upload_quarter = st.selectbox(
                "Quarter",
                ["NA", "Q1", "Q2", "Q3", "Q4"],
                key="upload_quarter",
            )

        if uploaded_file is not None:
            upload_doc_type = st.selectbox(
                "Document type",
                ["earnings_call", "annual_report", "regulatory_filing", "document"],
                key="upload_doc_type",
            )
            if st.button("📤 Upload & Index Document", type="primary"):
                if not upload_company:
                    st.warning("Please select a company for the uploaded document.")
                else:
                    with st.spinner(f"Uploading and indexing {uploaded_file.name}..."):
                        try:
                            files = {
                                "file": (uploaded_file.name, uploaded_file, uploaded_file.type or "application/pdf")
                            }
                            form_data = {
                                "company": upload_company,
                                "year": upload_year.strip() or "2024",
                                "quarter": upload_quarter,
                                "document_type": upload_doc_type,
                            }
                            resp = requests.post(
                                f"{API_BASE}/api/ingest/upload",
                                files=files,
                                data=form_data,
                                timeout=60,
                            )
                            if resp.ok:
                                result = resp.json()
                                job_id = result["details"].get("job_id")
                                
                                import time
                                progress_bar = st.progress(0)
                                status_text = st.empty()

                                while True:
                                    status_resp = requests.get(f"{API_BASE}/api/ingest/status/{job_id}", timeout=10)
                                    if not status_resp.ok:
                                        st.error(f"Failed to fetch job status: {status_resp.status_code}")
                                        break
                                        
                                    data = status_resp.json()
                                    progress = data.get("progress", 0)
                                    progress_bar.progress(progress / 100.0)
                                    detail = data.get("status_detail", "")
                                    label = f"{detail} ({progress}%)" if detail else f"Processing… {progress}%"
                                    status_text.text(label)

                                    if data.get("status") == "completed":
                                        chunks = data.get("chunks", 0)
                                        st.success(f"✅ Indexed **{uploaded_file.name}** — {chunks} chunks for **{upload_company}**.")
                                        _fetch_companies.clear()
                                        break
                                    elif data.get("status") in ["failed", "not_found"]:
                                        st.error(f"❌ Failed: {data.get('error', 'Unknown error')}")
                                        break

                                    time.sleep(0.4)
                            else:
                                st.error(f"Upload failed: {resp.status_code} | {resp.text}")
                        except Exception as e:
                            st.error(f"Upload error: {e}")


# ──────────────────────────────────────────────
# AI Response Renderer
# ──────────────────────────────────────────────
def render_ai_response(data: dict, mode: str = "medium"):
    """Render the AI response within a chat message context."""
    answer = data.get("answer", "")
    llm_used = data.get("llm_used", True)

    # ── Mode badge (above answer) ──
    badge_html = {
        "easy": '<span class="mode-indicator mode-easy">🟢 Easy Mode</span>',
        "medium": '<span class="mode-indicator mode-medium">🟡 Medium Mode</span>',
        "advanced": '<span class="mode-indicator mode-advanced">🔴 Advanced Mode</span>',
    }
    st.markdown(badge_html.get(mode, badge_html["medium"]), unsafe_allow_html=True)

    # ── AI unavailable banner ──
    if not llm_used:
        st.warning(
            "⚠️ **AI synthesis unavailable** — showing raw document excerpts. "
            "Ensure `GOOGLE_API_KEY` is set and the Gemini API is reachable.",
            icon=None,
        )

    # ── Main answer ──
    st.markdown(answer)

    # ── Citation pills (inline, after answer) ──
    citations = data.get("citations", [])
    if citations:
        pills_html = " ".join(
            f'<span style="display:inline-block;background:#1e293b;border:1px solid #334155;'
            f'border-radius:4px;padding:2px 8px;font-size:0.72rem;color:#94a3b8;margin:2px 2px 4px 0;">'
            f'📄 {c["label"].split("|")[0].strip()}</span>'
            for c in citations
        )
        st.markdown(
            f'<div style="margin-top:6px;margin-bottom:8px;">{pills_html}</div>',
            unsafe_allow_html=True,
        )

    # ── Key Findings (numbered list, medium/advanced only) ──
    if data.get("key_points") and mode != "easy":
        st.markdown("#### Key Findings")
        for i, point in enumerate(data["key_points"], 1):
            st.markdown(f"{i}. {point}")

    # ── Data Gaps / Limitations ──
    if data.get("limitations"):
        non_trivial = [l for l in data["limitations"] if "retrieved" not in l.lower() or len(l) > 60]
        if non_trivial:
            with st.expander("⚠️ Data Gaps & Caveats"):
                for lim in non_trivial:
                    st.markdown(f"- {lim}")

    # ── Source Evidence expander ──
    retrieved = data.get("retrieved", [])
    if retrieved:
        top_chunks = sorted(retrieved, key=lambda x: x.get("score", 0), reverse=True)[:3]
        with st.expander("📄 Source Evidence"):
            for chunk in top_chunks:
                score = chunk.get("score", 0)
                score_color = "#22c55e" if score >= 0.5 else "#f59e0b" if score >= 0.3 else "#ef4444"
                st.markdown(
                    f'<span style="font-weight:600;color:#e2e8f0;">{chunk["source_id"]}</span>'
                    f'&nbsp;&nbsp;<span style="font-size:0.75rem;background:{score_color}22;'
                    f'color:{score_color};border:1px solid {score_color}44;border-radius:4px;'
                    f'padding:1px 6px;">score {score:.3f}</span>',
                    unsafe_allow_html=True,
                )
                st.caption(chunk.get("text_preview", "")[:400])
                st.divider()

    # ── Auto-generated visualizations from answer data ──
    charts = generate_charts(answer)
    if charts:
        with st.expander("📊 Data Visualizations", expanded=True):
            for chart in charts:
                st.plotly_chart(chart, use_container_width=True)

    # ── Quality metrics + web sources (collapsible) ──
    with st.expander("📊 Quality Metrics · Web Sources"):
        q_cols = st.columns(4)
        with q_cols[0]:
            st.metric("⏱️ Latency", f"{data.get('latency_ms', 0):.0f} ms")
        with q_cols[1]:
            st.metric("✅ Faithfulness", f"{data.get('faithfulness', 0):.2f}")
        with q_cols[2]:
            st.metric("🎯 Relevance", f"{data.get('relevance', 0):.2f}")
        with q_cols[3]:
            st.metric("🤖 AI Used", "Yes" if llm_used else "No")

        if data.get("web_sources"):
            st.markdown("**🌐 Web Sources**")
            for ws in data["web_sources"]:
                st.markdown(f"- [{ws['title']}]({ws['url']})")
                st.caption(ws.get("snippet", ""))


# ──────────────────────────────────────────────
# Display Chat History
# ──────────────────────────────────────────────
for message in st.session_state.messages:
    with st.chat_message(message["role"], avatar="👤" if message["role"] == "user" else "📊"):
        if message["role"] == "user":
            st.markdown(message["content"])
        else:
            render_ai_response(message["data"], mode=message.get("mode", "medium"))


# ──────────────────────────────────────────────
# Chat Input + Query Execution
# ──────────────────────────────────────────────
# ── Suggested follow-ups (shown after last assistant message) ──────────────────
if (
    st.session_state.messages
    and st.session_state.messages[-1]["role"] == "assistant"
):
    last_user = next(
        (m["content"] for m in reversed(st.session_state.messages) if m["role"] == "user"),
        "",
    )
    follow_ups = _generate_follow_ups(last_user, company, year.strip(), quarter)
    st.markdown(
        '<div style="font-size:0.78rem; color:#6366f1; font-weight:600; '
        'text-transform:uppercase; letter-spacing:0.07em; margin: 0.5rem 0 0.3rem;">💡 Suggested follow-ups</div>',
        unsafe_allow_html=True,
    )
    fu_cols = st.columns(3)
    for i, fu in enumerate(follow_ups):
        with fu_cols[i]:
            if st.button(fu, key=f"fu_{hash(fu)}_{len(st.session_state.messages)}", use_container_width=True):
                st.session_state.messages.append({"role": "user", "content": fu})
                st.rerun()


# ── Inline Answer Mode selector ────────────────────────────────────────────────
_mode_cfg = {
    "easy":     ("🟢", "Easy",     "mode-easy"),
    "medium":   ("🟡", "Medium",   "mode-medium"),
    "advanced": ("🔴", "Advanced", "mode-advanced"),
}
_mode_descs = {
    "easy":     "Plain-language summary · Key takeaways only",
    "medium":   "Balanced analysis · Key metrics & moderate detail",
    "advanced": "Full research report · Deep analytical commentary",
}
st.markdown(
    '<div style="font-size:0.72rem;font-weight:700;text-transform:uppercase;'
    'letter-spacing:0.07em;color:#475569;margin-bottom:4px;">Answer Mode</div>',
    unsafe_allow_html=True,
)
_pill_cols = st.columns([1.1, 1.1, 1.4, 6])
for _col, (_mk, (_emoji, _label, _cls)) in zip(_pill_cols, _mode_cfg.items()):
    _active = st.session_state.answer_mode == _mk
    if _col.button(
        f"{_emoji} {_label}",
        key=f"_am_{_mk}",
        type="primary" if _active else "secondary",
        use_container_width=True,
    ):
        st.session_state.answer_mode = _mk
        st.rerun()

mode_key = st.session_state.answer_mode
_e, _l, _cls = _mode_cfg[mode_key]
st.markdown(
    f'<div style="font-size:0.73rem;color:#64748b;margin-bottom:0.4rem;">'
    f'<span class="mode-indicator {_cls}">{_e} {_mode_descs[mode_key]}</span></div>',
    unsafe_allow_html=True,
)

if prompt := st.chat_input("Ask about financial documents — e.g. 'How did Reliance perform in Q3 FY24?'"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="👤"):
        st.markdown(prompt)

    # Build filters
    filters: dict = {}
    if company:
        filters["company"] = company
    if year.strip().isdigit():
        filters["year"] = int(year.strip())
    if quarter:
        filters["quarter"] = quarter
    if doc_type:
        filters["document_type"] = doc_type

    # Inject conversation context for follow-up awareness
    prior = [m for m in st.session_state.messages[:-1]]  # exclude the message just appended
    query_with_context = _build_query_with_context(prompt, prior)

    with st.chat_message("assistant", avatar="📊"):
        with st.spinner("🔍 Searching documents & synthesising report..."):
            try:
                response = requests.post(
                    f"{API_BASE}/api/query",
                    json={
                        "query": query_with_context,
                        "filters": filters,
                        "web_search_enabled": web_search_enabled,
                        "answer_mode": mode_key,
                    },
                    timeout=90,
                )
            except requests.exceptions.RequestException as e:
                st.error(f"Connection error: {e}")
                response = None

        if response and response.ok:
            data = response.json()
            render_ai_response(data, mode=mode_key)
            st.session_state.messages.append({"role": "assistant", "data": data, "mode": mode_key})
        elif response:
            error_msg = f"Query failed: {response.status_code} | {response.text}"
            st.error(error_msg)
            st.session_state.messages.append({"role": "assistant", "data": {"answer": error_msg}, "mode": mode_key})
