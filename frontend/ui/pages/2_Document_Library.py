"""Document Library — browse all indexed documents."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared_styles import inject_css  # noqa: E402
from nav import render_nav             # noqa: E402

API_BASE = os.getenv("API_BASE", "http://localhost:8000")

st.set_page_config(
    page_title="Document Library — FinSight",
    page_icon="📂",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_css()
render_nav()

st.markdown("""
<div class="hero-container">
    <div class="hero-badge">📂 Knowledge Base</div>
    <div class="hero-title">Document Library</div>
    <div class="hero-subtitle">
        Browse every financial document indexed in FinSight. See coverage by company,
        year, and document type — and know exactly what you can ask about.
    </div>
</div>
""", unsafe_allow_html=True)


@st.cache_data(ttl=60, show_spinner=False)
def fetch_documents() -> dict:
    try:
        resp = requests.get(f"{API_BASE}/api/query/documents", timeout=15)
        if resp.ok:
            return resp.json()
    except Exception as e:
        st.error(f"Could not reach API: {e}")
    return {"documents": [], "total_chunks": 0}


@st.cache_data(ttl=60, show_spinner=False)
def fetch_companies() -> list[str]:
    try:
        resp = requests.get(f"{API_BASE}/api/query/companies", timeout=10)
        if resp.ok:
            return resp.json().get("companies", [])
    except Exception:
        pass
    return []


with st.spinner("Loading document index…"):
    payload = fetch_documents()

docs = payload.get("documents", [])
total_chunks = payload.get("total_chunks", 0)

if not docs:
    st.warning("No documents found. Make sure the backend is running and has indexed content (`make ingest`).")
    st.stop()

df = pd.DataFrame(docs)

# ── Stats row ─────────────────────────────────────────────────────────────────
companies_indexed = df["company"].nunique() if "company" in df.columns else 0
doc_count = len(df)

c1, c2, c3, c4 = st.columns(4)
c1.metric("📄 Documents", doc_count)
c2.metric("🏢 Companies", companies_indexed)
c3.metric("🧩 Total Chunks", f"{total_chunks:,}")
c4.metric("📊 Avg Chunks / Doc", f"{total_chunks // max(doc_count, 1):,}")

st.markdown("---")

# ── Filters ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="section-header">🔎 Filter Library</div>', unsafe_allow_html=True)

    all_companies = sorted(df["company"].dropna().unique().tolist()) if "company" in df.columns else []
    sel_company = st.selectbox("Company", ["All"] + all_companies)

    all_years = sorted(df["year"].dropna().unique().tolist(), reverse=True) if "year" in df.columns else []
    sel_year = st.selectbox("Year", ["All"] + [str(int(y)) for y in all_years if y])

    all_types = sorted(df["document_type"].dropna().unique().tolist()) if "document_type" in df.columns else []
    sel_type = st.selectbox("Document Type", ["All"] + all_types)

    st.markdown("---")
    if st.button("🔄 Refresh Index", use_container_width=True):
        fetch_documents.clear()
        fetch_companies.clear()
        st.rerun()

    st.markdown("""
    <div class="help-tip">
        <span>💡</span>
        <span>To add documents, use the <b>Upload</b> section on the main page or run <code>make ingest</code>.</span>
    </div>
    """, unsafe_allow_html=True)

# Apply filters
filtered_df = df.copy()
if sel_company != "All" and "company" in filtered_df.columns:
    filtered_df = filtered_df[filtered_df["company"] == sel_company]
if sel_year != "All" and "year" in filtered_df.columns:
    filtered_df = filtered_df[filtered_df["year"].astype(str).str.startswith(sel_year)]
if sel_type != "All" and "document_type" in filtered_df.columns:
    filtered_df = filtered_df[filtered_df["document_type"] == sel_type]

# ── Coverage chart ────────────────────────────────────────────────────────────
st.markdown("### 📊 Document Coverage")

coverage_tabs = st.tabs(["By Company", "By Document Type", "By Year"])

with coverage_tabs[0]:
    if "company" in df.columns and "chunk_count" in df.columns:
        company_agg = df.groupby("company")["chunk_count"].sum().sort_values(ascending=False)
        st.bar_chart(company_agg, height=280)
        st.caption("Total indexed chunks per company. More chunks = more content available to query.")

with coverage_tabs[1]:
    if "document_type" in df.columns and "chunk_count" in df.columns:
        type_agg = df.groupby("document_type")["chunk_count"].sum().sort_values(ascending=False)
        st.bar_chart(type_agg, height=220)

with coverage_tabs[2]:
    if "year" in df.columns and "chunk_count" in df.columns:
        year_agg = df.groupby("year")["chunk_count"].sum().sort_values()
        st.bar_chart(year_agg, height=220)

st.markdown("---")

# ── Document Table ────────────────────────────────────────────────────────────
st.markdown(f"### 📋 Indexed Documents ({len(filtered_df)} shown)")

display_cols = ["source_id", "company", "year", "quarter", "document_type", "chunk_count"]
available_cols = [c for c in display_cols if c in filtered_df.columns]

if not filtered_df.empty:
    display_df = filtered_df[available_cols].copy()
    display_df.columns = [c.replace("_", " ").title() for c in available_cols]
    display_df = display_df.sort_values("Company", ascending=True) if "Company" in display_df.columns else display_df

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Chunk Count": st.column_config.ProgressColumn(
                "Chunks",
                min_value=0,
                max_value=int(filtered_df["chunk_count"].max()) if "chunk_count" in filtered_df.columns else 100,
                format="%d",
            ),
        },
    )
else:
    st.info("No documents match the selected filters.")

# ── Per-company breakdown ─────────────────────────────────────────────────────
if sel_company == "All" and "company" in df.columns:
    st.markdown("---")
    st.markdown("### 🏢 Per-company breakdown")

    for company in sorted(df["company"].dropna().unique()):
        co_df = df[df["company"] == company]
        with st.expander(f"{company} — {len(co_df)} document(s), {co_df['chunk_count'].sum():,} chunks"):
            show_cols = [c for c in ["source_id", "year", "quarter", "document_type", "chunk_count"] if c in co_df.columns]
            mini = co_df[show_cols].copy()
            mini.columns = [c.replace("_", " ").title() for c in show_cols]
            st.dataframe(mini, use_container_width=True, hide_index=True)
