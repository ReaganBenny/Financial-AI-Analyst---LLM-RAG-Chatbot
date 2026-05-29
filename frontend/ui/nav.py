"""Shared sidebar navigation — imported by every page to keep nav consistent."""
from __future__ import annotations
import streamlit as st


def render_nav() -> None:
    """Render branding + nav links at the top of the sidebar."""
    with st.sidebar:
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
        st.page_link("app.py",                           label="🏠  Home")
        st.page_link("pages/1_Learn_FinSight.py",        label="📚  Learn FinSight")
        st.page_link("pages/2_Document_Library.py",      label="📂  Document Library")
        st.page_link("pages/3_Analytics_Dashboard.py",   label="📊  Analytics Dashboard")
        st.markdown("---")
