"""Shared dark-theme CSS injected into every Streamlit page."""
from __future__ import annotations

import streamlit as st

DARK_THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important; }
.stApp { background: linear-gradient(135deg, #0a0e1a 0%, #111827 40%, #0f172a 100%); }
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #111827 0%, #1e293b 100%) !important;
    border-right: 1px solid rgba(99,102,241,0.15);
}
section[data-testid="stSidebar"] .stMarkdown h1,
section[data-testid="stSidebar"] .stMarkdown h2,
section[data-testid="stSidebar"] .stMarkdown h3 { color: #e2e8f0 !important; font-weight: 600 !important; }
.hero-container { text-align: center; padding: 2.5rem 1rem 1.5rem; animation: fadeInDown 0.8s ease-out; }
.hero-title {
    font-size: 2.4rem; font-weight: 800;
    background: linear-gradient(135deg, #818cf8, #6366f1, #a78bfa, #c084fc);
    background-size: 200% auto; -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    animation: shimmer 4s ease infinite; margin-bottom: 0.3rem; letter-spacing: -0.02em;
}
.hero-subtitle { font-size: 1.05rem; color: #94a3b8; max-width: 650px; margin: 0 auto 0.6rem; line-height: 1.6; }
.hero-badge {
    display: inline-block; background: rgba(99,102,241,0.12);
    border: 1px solid rgba(99,102,241,0.25); padding: 0.35rem 1rem; border-radius: 999px;
    font-size: 0.78rem; color: #a5b4fc; font-weight: 500; letter-spacing: 0.03em;
}
.glass-card {
    background: rgba(30,41,59,0.45); backdrop-filter: blur(16px);
    border: 1px solid rgba(99,102,241,0.1); border-radius: 14px; padding: 1.4rem; margin-bottom: 1rem;
    animation: fadeIn 0.5s ease-out;
}
.glass-card-header { font-size: 0.95rem; font-weight: 600; color: #c4b5fd; margin-bottom: 0.6rem; }
.info-card {
    background: rgba(30,41,59,0.5); border: 1px solid rgba(99,102,241,0.15);
    border-radius: 12px; padding: 1.2rem 1.4rem; margin-bottom: 0.8rem;
}
.info-card-title { font-size: 0.9rem; font-weight: 700; color: #e2e8f0; margin-bottom: 0.4rem; }
.info-card-text { font-size: 0.82rem; color: #94a3b8; line-height: 1.65; }
.term-card {
    background: rgba(15,23,42,0.6); border: 1px solid rgba(99,102,241,0.1);
    border-radius: 10px; padding: 0.9rem 1.1rem; margin-bottom: 0.5rem;
}
.term-name { font-size: 0.88rem; font-weight: 700; color: #a5b4fc; margin-bottom: 0.2rem; }
.term-def { font-size: 0.8rem; color: #94a3b8; line-height: 1.55; }
.step-badge {
    display: inline-flex; align-items: center; justify-content: center;
    width: 28px; height: 28px; border-radius: 50%; background: rgba(99,102,241,0.2);
    border: 1px solid rgba(99,102,241,0.4); color: #a5b4fc; font-weight: 700; font-size: 0.85rem;
    margin-right: 0.6rem; flex-shrink: 0;
}
.step-row { display: flex; align-items: flex-start; gap: 0.3rem; margin-bottom: 0.8rem; }
.step-content { font-size: 0.84rem; color: #cbd5e1; line-height: 1.6; padding-top: 0.2rem; }
.help-tip {
    display: inline-flex; align-items: center; gap: 0.35rem;
    background: rgba(99,102,241,0.08); border: 1px solid rgba(99,102,241,0.15);
    border-radius: 8px; padding: 0.45rem 0.8rem; margin: 0.3rem 0;
    font-size: 0.76rem; color: #a5b4fc; line-height: 1.5;
}
.section-header {
    font-size: 0.85rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em;
    color: #6366f1; margin: 1.2rem 0 0.5rem 0;
}
.mode-pill {
    display: inline-block; padding: 0.25rem 0.75rem; border-radius: 999px;
    font-size: 0.75rem; font-weight: 600; margin: 0.2rem;
}
.pill-easy { background: rgba(52,211,153,0.12); border: 1px solid rgba(52,211,153,0.3); color: #6ee7b7; }
.pill-medium { background: rgba(251,191,36,0.12); border: 1px solid rgba(251,191,36,0.3); color: #fcd34d; }
.pill-advanced { background: rgba(244,63,94,0.12); border: 1px solid rgba(244,63,94,0.3); color: #fda4af; }
div[data-testid="stMetricValue"] { color: #a5b4fc !important; font-weight: 700 !important; }
div[data-testid="stMetricLabel"] { color: #94a3b8 !important; }
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #6366f1, #8b5cf6) !important;
    border: none !important; border-radius: 10px !important; font-weight: 600 !important;
}
.stDataFrame { border-radius: 10px; overflow: hidden; }
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-thumb { background: rgba(99,102,241,0.2); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: rgba(99,102,241,0.4); }
/* ── Hide Streamlit's auto-generated page nav (we use our own) ── */
[data-testid="stSidebarNav"] { display: none !important; }

/* ── Sidebar nav page-links ── */
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"] {
    display: flex !important;
    align-items: center !important;
    gap: 0.5rem !important;
    padding: 0.55rem 0.9rem !important;
    border-radius: 10px !important;
    font-size: 0.88rem !important;
    font-weight: 500 !important;
    color: #94a3b8 !important;
    text-decoration: none !important;
    transition: all 0.2s ease !important;
    margin-bottom: 2px !important;
}
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]:hover {
    background: rgba(99,102,241,0.1) !important;
    color: #c4b5fd !important;
}
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][aria-current="page"] {
    background: rgba(99,102,241,0.15) !important;
    color: #a5b4fc !important;
    font-weight: 600 !important;
    border-left: 2px solid #6366f1 !important;
}
/* ── Inline answer-mode bar ── */
.answer-mode-bar {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    padding: 0.4rem 0.2rem 0.3rem;
    margin-bottom: 0.2rem;
}
.answer-mode-label {
    font-size: 0.75rem;
    font-weight: 600;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    white-space: nowrap;
    margin-right: 0.3rem;
}
/* ── PDF image / figure card ── */
.figure-card {
    background: rgba(30,41,59,0.5);
    border: 1px solid rgba(99,102,241,0.15);
    border-radius: 12px;
    padding: 0.75rem;
    margin-bottom: 0.5rem;
    overflow: hidden;
}
.figure-caption {
    font-size: 0.72rem;
    color: #64748b;
    text-align: center;
    margin-top: 0.4rem;
    font-style: italic;
}
@keyframes shimmer { 0%,100% { background-position: 0% center; } 50% { background-position: 200% center; } }
@keyframes fadeInDown { from { opacity:0; transform:translateY(-18px); } to { opacity:1; transform:translateY(0); } }
@keyframes fadeInUp { from { opacity:0; transform:translateY(18px); } to { opacity:1; transform:translateY(0); } }
@keyframes fadeIn { from { opacity:0; } to { opacity:1; } }
</style>
"""


def inject_css() -> None:
    st.markdown(DARK_THEME_CSS, unsafe_allow_html=True)
