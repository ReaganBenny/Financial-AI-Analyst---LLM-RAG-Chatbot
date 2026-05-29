"""Analytics Dashboard — risk trends and document insights."""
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
    page_title="Analytics — FinSight",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_css()
render_nav()

st.markdown("""
<div class="hero-container">
    <div class="hero-badge">📊 Insights</div>
    <div class="hero-title">Analytics Dashboard</div>
    <div class="hero-subtitle">
        Visualise risk trends, compare companies, and explore the knowledge base — all at a glance.
    </div>
</div>
""", unsafe_allow_html=True)


@st.cache_data(ttl=60, show_spinner=False)
def fetch_companies() -> list[str]:
    try:
        resp = requests.get(f"{API_BASE}/api/query/companies", timeout=10)
        if resp.ok:
            data = resp.json().get("companies", [])
            # Return only companies that have indexed documents
            doc_resp = requests.get(f"{API_BASE}/api/documents", timeout=10)
            if doc_resp.ok:
                indexed = {d["company"] for d in doc_resp.json().get("documents", []) if d.get("company")}
                return [c for c in data if c in indexed]
            return data
    except Exception:
        pass
    return ["Reliance", "TCS", "Infosys"]


@st.cache_data(ttl=120, show_spinner=False)
def fetch_risk_trends(company: str) -> list[dict]:
    try:
        resp = requests.get(f"{API_BASE}/api/query/risk-trends", params={"company": company}, timeout=30)
        if resp.ok:
            return resp.json().get("timeline", [])
    except Exception:
        pass
    return []


@st.cache_data(ttl=60, show_spinner=False)
def fetch_documents() -> dict:
    try:
        resp = requests.get(f"{API_BASE}/api/query/documents", timeout=15)
        if resp.ok:
            return resp.json()
    except Exception:
        pass
    return {"documents": [], "total_chunks": 0}


available_companies = fetch_companies()
doc_payload = fetch_documents()
all_docs = doc_payload.get("documents", [])

# ── Sidebar controls ──────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="section-header">⚙️ Dashboard Controls</div>', unsafe_allow_html=True)

    selected_companies = st.multiselect(
        "Companies to compare",
        options=available_companies,
        default=available_companies[:3] if available_companies else [],
        help="Select companies to include in risk trend comparison.",
    )

    _RISK_TERMS = [
        "regulatory", "compliance", "litigation", "forex",
        "supply chain", "data privacy", "cybersecurity", "attrition", "geopolitical",
    ]
    selected_terms = st.multiselect(
        "Risk terms to track",
        options=_RISK_TERMS,
        default=_RISK_TERMS[:4],
    )

    st.markdown("---")
    if st.button("🔄 Refresh Data", use_container_width=True):
        fetch_companies.clear()
        fetch_risk_trends.clear()
        fetch_documents.clear()
        st.rerun()


# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["⚠️ Risk Trend Comparison", "📊 Company Overview", "🗂️ Knowledge Base Stats"])

# ── Tab 1: Risk Trends ─────────────────────────────────────────────────────────
with tab1:
    st.markdown("### Risk Term Frequency Over Time")
    st.markdown(
        "Shows how often risk-related keywords appear in indexed documents, quarter by quarter. "
        "A spike may indicate increased management concern about a topic."
    )

    if not selected_companies:
        st.info("Select at least one company in the sidebar.")
    else:
        for term in selected_terms:
            st.markdown(f"#### `{term.title()}`")

            term_chart_data: dict[str, list] = {}
            all_periods: list[str] = []

            for company in selected_companies:
                with st.spinner(f"Loading {company}…"):
                    timeline = fetch_risk_trends(company)
                if not timeline:
                    continue
                periods = [f"Q{pt['quarter'].replace('Q','')} FY{pt['year']}" if not str(pt['quarter']).startswith('Q')
                           else f"{pt['quarter']} FY{pt['year']}" for pt in timeline]
                counts = [pt["counts"].get(term, 0) for pt in timeline]
                term_chart_data[company] = counts
                all_periods = periods  # use last company's periods as x-axis (aligned)

            if term_chart_data and all_periods:
                chart_df = pd.DataFrame(term_chart_data, index=all_periods)
                st.line_chart(chart_df, height=220)
            else:
                st.caption(f"No data for '{term}' in selected companies.")

            st.markdown("")

        # Total risk heat table
        st.markdown("---")
        st.markdown("### 🔥 Total Risk Mentions by Company & Period")

        heat_rows = []
        for company in selected_companies:
            timeline = fetch_risk_trends(company)
            for pt in timeline:
                period = f"{pt['quarter']} FY{pt['year']}"
                row = {"Company": company, "Period": period}
                for term in selected_terms:
                    row[term.title()] = pt["counts"].get(term, 0)
                row["Total"] = sum(pt["counts"].get(t, 0) for t in selected_terms)
                heat_rows.append(row)

        if heat_rows:
            heat_df = pd.DataFrame(heat_rows).sort_values(["Company", "Period"])
            st.dataframe(heat_df, use_container_width=True, hide_index=True)
        else:
            st.info("No risk data found. Ensure companies have indexed documents.")

# ── Tab 2: Company Overview ───────────────────────────────────────────────────
with tab2:
    st.markdown("### Company-level Document & Chunk Summary")

    if not all_docs:
        st.info("No documents indexed yet.")
    else:
        df_docs = pd.DataFrame(all_docs)

        # Aggregate by company
        if "company" in df_docs.columns and "chunk_count" in df_docs.columns:
            co_summary = (
                df_docs.groupby("company")
                .agg(
                    Documents=("source_id", "count"),
                    Total_Chunks=("chunk_count", "sum"),
                    Years=("year", lambda x: ", ".join(sorted(set(str(int(v)) for v in x if v)))),
                )
                .reset_index()
                .rename(columns={"company": "Company"})
                .sort_values("Total_Chunks", ascending=False)
            )

            st.dataframe(co_summary, use_container_width=True, hide_index=True)

            st.markdown("#### Documents indexed per company")
            st.bar_chart(co_summary.set_index("Company")["Documents"], height=280)

        # Document type distribution
        if "document_type" in df_docs.columns:
            st.markdown("#### Document type distribution")
            type_dist = df_docs["document_type"].value_counts().rename_axis("Type").reset_index(name="Count")
            col_a, col_b = st.columns([2, 1])
            with col_a:
                st.bar_chart(type_dist.set_index("Type"), height=220)
            with col_b:
                st.dataframe(type_dist, use_container_width=True, hide_index=True)

        # Year distribution
        if "year" in df_docs.columns:
            st.markdown("#### Coverage by fiscal year")
            year_dist = df_docs["year"].dropna().astype(int).value_counts().sort_index()
            st.bar_chart(year_dist, height=200)

# ── Tab 3: Knowledge Base Stats ───────────────────────────────────────────────
with tab3:
    st.markdown("### Knowledge Base At a Glance")

    total_chunks = doc_payload.get("total_chunks", 0)
    total_docs = len(all_docs)
    total_companies = len(set(d["company"] for d in all_docs if d.get("company")))
    avg_chunks = total_chunks // max(total_docs, 1)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("🧩 Total Chunks", f"{total_chunks:,}")
    k2.metric("📄 Documents", total_docs)
    k3.metric("🏢 Companies", total_companies)
    k4.metric("⊞ Avg Chunks/Doc", avg_chunks)

    st.markdown("---")
    st.markdown("### What's indexed")
    st.markdown("""
    <div class="info-card">
        <div class="info-card-title">📚 Sample Data Included Out of the Box</div>
        <div class="info-card-text">
            The knowledge base ships with 12 sample documents covering:<br>
            • <strong>Reliance</strong> — Q2 FY24, Q3 FY23, Q3 FY24 earnings calls + FY24 annual report<br>
            • <strong>TCS</strong> — Q1, Q2, Q3 FY24 earnings calls + FY23/FY24 annual reports<br>
            • <strong>Infosys</strong> — Q2, Q3 FY24 earnings calls + FY24 annual report<br><br>
            Add your own documents via the <strong>Upload</strong> section on the main page or
            by running <code>make ingest</code> with custom JSON/PDF files.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Embedding Model")
    st.markdown("""
    <div class="info-card">
        <div class="info-card-title">🔢 Google text-embedding-004</div>
        <div class="info-card-text">
            All document chunks and queries are encoded using Google's <code>text-embedding-004</code> model.
            This produces 768-dimensional dense vectors that capture semantic meaning — so a query
            about "revenue growth" will match chunks mentioning "topline improvement" even if the
            exact words don't appear.<br><br>
            Similarity is computed using cosine similarity between query and chunk vectors.
        </div>
    </div>
    """, unsafe_allow_html=True)
