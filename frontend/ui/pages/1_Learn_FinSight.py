"""Learn FinSight — novice-friendly guide page."""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

# Allow importing shared_styles from the parent ui/ directory
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared_styles import inject_css  # noqa: E402
from nav import render_nav             # noqa: E402

st.set_page_config(
    page_title="Learn FinSight AI",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_css()
render_nav()

# ── Hero ───────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero-container">
    <div class="hero-badge">📚 Beginner's Guide</div>
    <div class="hero-title">Learn FinSight AI</div>
    <div class="hero-subtitle">
        Everything you need to know to get the most out of your AI financial research copilot.
        No finance or tech background required.
    </div>
</div>
""", unsafe_allow_html=True)

tabs = st.tabs([
    "🚀 Getting Started",
    "📖 Reading Results",
    "💹 Financial Glossary",
    "🧠 How It Works",
    "❓ FAQ",
])

# ── Tab 1: Getting Started ─────────────────────────────────────────────────────
with tabs[0]:
    st.markdown("## Welcome to FinSight AI")
    st.markdown("""
    FinSight AI is an intelligent research assistant for **financial documents** — earnings call
    transcripts, annual reports, and regulatory filings. You ask questions in plain English and
    it gives you grounded, cited answers backed by the actual documents.
    """)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("""
        <div class="info-card">
            <div class="info-card-title">✅ What FinSight can do</div>
            <div class="info-card-text">
                • Answer questions about a company's financials<br>
                • Compare performance across quarters or years<br>
                • Summarise earnings call highlights<br>
                • Identify risk factors mentioned in filings<br>
                • Search live web data to supplement documents<br>
                • Show exactly which document each fact came from
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="info-card">
            <div class="info-card-title">🚫 What FinSight won't do</div>
            <div class="info-card-text">
                • Give buy / sell recommendations<br>
                • Predict future stock prices<br>
                • Speculate beyond what the documents say<br>
                • Make investment decisions for you<br><br>
                <em>These guardrails are intentional — financial advice
                requires a licensed professional.</em>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### Step-by-step: Your first query")

    steps = [
        ("Choose an Answer Mode", "In the sidebar, pick **🟢 Easy** if you're new — it gives plain-language summaries without jargon. Switch to **🟡 Medium** or **🔴 Advanced** as you get comfortable."),
        ("Set optional filters", "You can narrow results to a specific **Company**, **Year**, or **Quarter**. Leave them blank to search across everything indexed."),
        ("Type your question", "Use the chat box at the bottom of the main page. Example: *\"How did Reliance perform in Q3 FY24 compared to Q3 FY23?\"*"),
        ("Read the response", "The AI shows its answer, key bullet points, and which documents it used. Scroll down for quality scores and full source excerpts."),
        ("Ask follow-ups", "You can ask follow-up questions — FinSight remembers your conversation context within the session."),
    ]

    for i, (title, body) in enumerate(steps, 1):
        st.markdown(f"""
        <div style="display:flex; align-items:flex-start; gap:1rem; margin-bottom:1rem;">
            <div class="step-badge">{i}</div>
            <div>
                <div style="font-size:0.9rem; font-weight:700; color:#e2e8f0; margin-bottom:0.25rem;">{title}</div>
                <div class="step-content">{body}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### Answer Mode Guide")

    m1, m2, m3 = st.columns(3)
    with m1:
        st.markdown("""
        <div class="info-card">
            <div class="info-card-title"><span class="mode-pill pill-easy">🟢 Easy</span></div>
            <div class="info-card-text">
                <strong>Best for:</strong> First-time users, quick summaries<br><br>
                Plain English only. No financial jargon. 3–5 bullet takeaways.
                Great when you just want "the gist" of a quarter's results.
                <br><br>
                <em>Example output: "Reliance reported higher revenue this quarter
                driven by its retail segment. Margins improved slightly."</em>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with m2:
        st.markdown("""
        <div class="info-card">
            <div class="info-card-title"><span class="mode-pill pill-medium">🟡 Medium</span></div>
            <div class="info-card-text">
                <strong>Best for:</strong> Regular users, structured analysis<br><br>
                Includes key metrics, comparisons, and a structured summary.
                Balanced between depth and readability.
                <br><br>
                <em>Example output: "Revenue grew 15% YoY to INR 2.42T.
                EBITDA margin improved 120 bps. Management flagged forex
                headwinds as a key risk…"</em>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with m3:
        st.markdown("""
        <div class="info-card">
            <div class="info-card-title"><span class="mode-pill pill-advanced">🔴 Advanced</span></div>
            <div class="info-card-text">
                <strong>Best for:</strong> Analysts, deep research<br><br>
                Full professional research report with executive summary,
                detailed analysis, risk section, and all data points.
                <br><br>
                <em>Example output: Multi-section report with sub-sections
                for each business segment, financial ratios, management
                commentary, and risk considerations.</em>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### Sample questions to try")
    examples = [
        ("🏢 Company overview", "Summarise TCS Q3 FY24 earnings call highlights."),
        ("📊 Comparison", "How did Reliance perform in Q3 FY24 compared to Q3 FY23?"),
        ("⚠️ Risk analysis", "What are the key risks highlighted in Infosys FY24 annual report?"),
        ("💰 Financials", "What was TCS revenue and operating margin in Q1 FY24?"),
        ("📈 Trends", "How has Reliance's EBITDA margin trended over the last 3 quarters?"),
        ("🌐 Management view", "What is Infosys management's outlook for the next quarter?"),
    ]
    eg_cols = st.columns(2)
    for i, (label, q) in enumerate(examples):
        with eg_cols[i % 2]:
            st.markdown(f"""
            <div class="term-card">
                <div class="term-name">{label}</div>
                <div class="term-def">"{q}"</div>
            </div>
            """, unsafe_allow_html=True)


# ── Tab 2: Reading Results ─────────────────────────────────────────────────────
with tabs[1]:
    st.markdown("## Understanding FinSight Responses")
    st.markdown("Here's a breakdown of every section you'll see after asking a question.")

    sections = [
        ("💬 The Answer", "#c4b5fd",
         "The main response — a narrative explanation grounded in retrieved document passages. "
         "Everything stated here is supported by at least one indexed document or web source. "
         "If information isn't in the documents, FinSight will say so."),
        ("🔑 Key Points", "#6ee7b7",
         "A bullet-point summary of the most important facts from the answer. "
         "Useful for quick scanning. Each point is traceable back to a source document."),
        ("📄 Citations", "#fcd34d",
         "The list of documents the answer drew from — e.g., 'Reliance_Q3_FY24_Earnings_Call'. "
         "You can use these to find and verify the original source yourself. "
         "FinSight will never cite a document it didn't actually retrieve."),
        ("🌐 Web Sources", "#93c5fd",
         "When web search is enabled, FinSight supplements indexed documents with live web data. "
         "These sources are shown separately so you know what came from your documents vs. the web."),
        ("✅ Faithfulness Score", "#86efac",
         "A score from 0–1 measuring how well the answer is supported by the retrieved context. "
         "0.8+ is excellent. A low score may mean the LLM added information not in the documents — "
         "treat low-faithfulness answers with extra caution."),
        ("🎯 Relevance Score", "#fda4af",
         "A score from 0–1 measuring how closely the retrieved document chunks matched your question. "
         "Low relevance usually means the indexed documents don't cover your topic well — "
         "try adding more documents or relaxing filters."),
        ("⏱️ Latency", "#d9f99d",
         "How long the full query took — from document retrieval through LLM synthesis. "
         "Longer times are expected for Advanced mode or when web search is active."),
        ("📊 Retrieved Context", "#e9d5ff",
         "The raw document excerpts that were passed to the AI. Expanding this section lets you "
         "read the exact passages the AI used — useful for verifying answers."),
    ]

    for title, color, desc in sections:
        st.markdown(f"""
        <div class="info-card" style="border-left: 3px solid {color}30;">
            <div class="info-card-title" style="color:{color};">{title}</div>
            <div class="info-card-text">{desc}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### When FinSight refuses to answer")
    st.markdown("""
    <div class="info-card" style="border-left: 3px solid #f87171;">
        <div class="info-card-title" style="color:#f87171;">🛡️ Guardrail Triggered</div>
        <div class="info-card-text">
            FinSight will decline queries that ask for:<br>
            • <strong>Buy/sell recommendations</strong> — "Should I buy Reliance stock?"<br>
            • <strong>Price predictions</strong> — "Will TCS stock go up next month?"<br>
            • <strong>Investment advice</strong> — "Where should I put my money?"<br><br>
            This is a deliberate safety feature, not a bug. For investment decisions,
            consult a SEBI-registered financial advisor.
        </div>
    </div>
    """, unsafe_allow_html=True)


# ── Tab 3: Financial Glossary ──────────────────────────────────────────────────
with tabs[2]:
    st.markdown("## Financial Terms Glossary")
    st.markdown("Common terms you'll encounter in Indian corporate filings and earnings calls.")

    search_term = st.text_input("🔍 Search glossary", placeholder="e.g. EBITDA, FY, QoQ...")

    glossary = [
        ("FY (Fiscal Year)", "The 12-month financial year. In India, FY runs from April 1 to March 31. FY24 = April 2023 to March 2024."),
        ("Q1 / Q2 / Q3 / Q4", "Quarters of the fiscal year. Q1 FY24 = April–June 2023. Q4 FY24 = January–March 2024."),
        ("QoQ (Quarter-over-Quarter)", "Comparison between two consecutive quarters. Shows short-term trend. E.g., Q3 vs Q2."),
        ("YoY (Year-over-Year)", "Comparison between the same quarter in different years. E.g., Q3 FY24 vs Q3 FY23. Removes seasonality."),
        ("EBITDA", "Earnings Before Interest, Tax, Depreciation & Amortisation. A measure of core operating profitability. Higher = better."),
        ("EBITDA Margin", "EBITDA as a percentage of revenue. Shows how efficiently a company converts revenue into profit."),
        ("PAT (Profit After Tax)", "Net profit — what's left after all costs, interest, depreciation, and taxes. The 'bottom line'."),
        ("PBT (Profit Before Tax)", "Profit before subtracting taxes. Useful for comparing companies with different tax rates."),
        ("CAGR", "Compound Annual Growth Rate. Shows the steady annual growth rate over multiple years. E.g., 'Revenue grew at 12% CAGR over 5 years'."),
        ("Revenue / Topline", "Total money earned by the company. Also called 'top line' since it's the first line of the income statement."),
        ("EBIT", "Earnings Before Interest and Tax. Operating profit. Useful for comparing companies regardless of how they're financed."),
        ("EPS (Earnings Per Share)", "Net profit divided by total shares outstanding. Shows how much profit each share earns."),
        ("Capex", "Capital Expenditure. Money spent on long-term assets like factories, equipment, or technology infrastructure."),
        ("ROCE", "Return on Capital Employed. Measures how efficiently a company uses its capital to generate profit."),
        ("ROE (Return on Equity)", "Net profit divided by shareholders' equity. Shows how well management generates returns for shareholders."),
        ("Debt-to-Equity Ratio", "Total debt divided by equity. Lower is generally safer. High D/E means the company is heavily financed by debt."),
        ("Working Capital", "Current assets minus current liabilities. A measure of short-term financial health. Negative = potential liquidity risk."),
        ("NIM (Net Interest Margin)", "Banking term. Interest income minus interest expense, divided by earning assets. Key profitability metric for banks."),
        ("GNPA / NNPA", "Gross/Net Non-Performing Assets. Banking loans that are overdue. Higher = more stressed loans on the books."),
        ("CASA Ratio", "Current Account + Savings Account deposits as % of total deposits. Higher = cheaper funding for the bank."),
        ("INR (Indian Rupee)", "Currency. Figures in Indian filings are often in INR crore (1 crore = 10 million) or INR billion/trillion."),
        ("Crore", "Indian unit: 1 crore = 10 million. INR 100 crore = INR 1 billion roughly."),
        ("Basis Points (bps)", "1/100th of a percentage point. 100 bps = 1%. Used for margins and interest rates. '120 bps improvement' = 1.2% improvement."),
        ("Guidance", "Management's forward-looking forecast for revenue, margins, or growth. Not a guarantee."),
        ("SEBI", "Securities and Exchange Board of India. The market regulator, equivalent to the SEC in the US."),
        ("NIFTY / SENSEX", "India's main stock market indices. NIFTY 50 tracks 50 large companies; SENSEX tracks 30."),
        ("Dividend", "A portion of profits paid out to shareholders. Shown as Rs X per share."),
        ("Buyback", "When a company repurchases its own shares, reducing shares outstanding and often boosting EPS."),
        ("Attrition", "Employee turnover rate. High attrition (especially in IT) increases recruitment and training costs."),
        ("Forex / FX Risk", "Risk from currency exchange rate movements. Indian IT companies earn in USD but report in INR."),
    ]

    filtered = [
        (term, defn) for term, defn in glossary
        if not search_term or search_term.lower() in term.lower() or search_term.lower() in defn.lower()
    ]

    if not filtered:
        st.info("No terms matched your search. Try a broader keyword.")
    else:
        col_a, col_b = st.columns(2)
        for i, (term, defn) in enumerate(filtered):
            col = col_a if i % 2 == 0 else col_b
            with col:
                st.markdown(f"""
                <div class="term-card">
                    <div class="term-name">{term}</div>
                    <div class="term-def">{defn}</div>
                </div>
                """, unsafe_allow_html=True)


# ── Tab 4: How It Works ────────────────────────────────────────────────────────
with tabs[3]:
    st.markdown("## How FinSight AI Works")
    st.markdown("A plain-English explanation of the technology powering your answers.")

    st.markdown("""
    <div class="info-card">
        <div class="info-card-title">🗂️ The Filing Cabinet Analogy</div>
        <div class="info-card-text">
            Imagine a brilliant research assistant who has <strong>read every document in a giant filing cabinet</strong>.
            When you ask a question, they don't guess or rely on memory — they physically go to the cabinet,
            pull out the most relevant pages, read them carefully, and write you a precise answer based
            only on what those pages say. Then they hand you the pages so you can verify.<br><br>
            That's exactly what FinSight does — digitally.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### The 4 steps behind every answer")

    pipeline_steps = [
        ("📥 Document Ingestion", "When a financial document (PDF, earnings call transcript, annual report) is uploaded, FinSight reads and splits it into ~1,400-character chunks. Each chunk captures one idea or section.", "#818cf8"),
        ("🔢 Embedding (Semantic Encoding)", "Each chunk is converted into a list of numbers (a 'vector') using Google's text-embedding-004 model. This encodes the meaning of the text — similar ideas end up as similar numbers.", "#6ee7b7"),
        ("🔍 Retrieval", "When you ask a question, your question is also converted to a vector. FinSight then finds the document chunks whose vectors are closest to your question's vector — these are the most semantically relevant passages.", "#fcd34d"),
        ("🤖 Synthesis (Gemini 2.5 Flash)", "The top-matching chunks are passed to Google's Gemini 2.5 Flash language model along with your question. Gemini reads the chunks and writes a grounded answer — it cannot add facts not present in the retrieved context.", "#f9a8d4"),
    ]

    for icon_title, body, color in pipeline_steps:
        st.markdown(f"""
        <div class="info-card" style="border-left: 4px solid {color}50;">
            <div class="info-card-title" style="color:{color};">{icon_title}</div>
            <div class="info-card-text">{body}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### Why RAG is better than a general chatbot")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("""
        <div class="info-card" style="border-top: 2px solid #f87171;">
            <div class="info-card-title" style="color:#f87171;">❌ General ChatGPT / Gemini</div>
            <div class="info-card-text">
                • Trained on internet data up to a cutoff date<br>
                • May hallucinate financial figures<br>
                • Cannot cite specific filings<br>
                • No access to your private or specific documents<br>
                • No audit trail for answers
            </div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown("""
        <div class="info-card" style="border-top: 2px solid #6ee7b7;">
            <div class="info-card-title" style="color:#6ee7b7;">✅ FinSight RAG Approach</div>
            <div class="info-card-text">
                • Answers only from indexed documents<br>
                • Every fact is traceable to a source<br>
                • Works on documents you upload<br>
                • Faithfulness score tells you if the answer is grounded<br>
                • Web search adds live data on top
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### About the AI models used")
    st.markdown("""
    | Component | Model | Purpose |
    |---|---|---|
    | **Embeddings** | Google `text-embedding-004` | Converts text to semantic vectors (768 dimensions) |
    | **Language Model** | Google `gemini-2.5-flash` | Reads retrieved context and generates answers |
    | **Web Search** | DuckDuckGo | Fetches live market context |
    """)


# ── Tab 5: FAQ ─────────────────────────────────────────────────────────────────
with tabs[4]:
    st.markdown("## Frequently Asked Questions")

    faqs = [
        ("Can FinSight give me investment advice?",
         "No — this is intentional. FinSight is a research and information tool, not a financial advisor. "
         "Queries asking for buy/sell recommendations or price predictions are blocked by built-in guardrails. "
         "For investment decisions, consult a SEBI-registered financial advisor."),
        ("How current is the data?",
         "FinSight answers from two sources: (1) indexed documents — these are as current as the last upload, "
         "and (2) live web search — which fetches recent news and data in real time when enabled. "
         "The sample documents cover Reliance, TCS, and Infosys up to FY24. You can add more recent documents via the upload feature."),
        ("Can I upload my own documents?",
         "Yes. Use the 'Upload Financial Documents' section on the main page. Supported formats: PDF, TXT, JSON, and CSV. "
         "After upload, the document is chunked, embedded, and immediately available for querying."),
        ("Why does FinSight sometimes say it doesn't know?",
         "FinSight only answers from documents it has indexed. If you ask about a company or period not in the knowledge base, "
         "it will say so rather than making something up. This is a feature, not a bug — it prevents hallucination."),
        ("What is a 'hallucination' in AI?",
         "A hallucination is when an AI generates plausible-sounding but false information. "
         "FinSight mitigates this by restricting the LLM to only use retrieved document chunks. "
         "The Faithfulness Score helps you detect when an answer may have strayed from the source material."),
        ("What does 'FY' mean in Indian context?",
         "FY = Fiscal Year. In India, the fiscal year runs from April 1 to March 31. "
         "So FY24 = April 1, 2023 to March 31, 2024. This is different from the calendar year (Jan–Dec). "
         "Q1 FY24 = April–June 2023."),
        ("Why are some answers in a different currency format?",
         "Indian companies report in Indian Rupees (INR). Large figures use crore (1 crore = 10 million) "
         "or trillion. The sample documents are for Indian companies (Reliance, TCS, Infosys). "
         "If you upload international filings, those will be in their local currency."),
        ("How do I improve answer quality?",
         "Try these: (1) Use filters to narrow to the relevant company/period. "
         "(2) Be specific — 'What was Reliance Q3 FY24 consolidated revenue?' gets better results than 'Tell me about Reliance'. "
         "(3) Use Advanced mode for detailed research. "
         "(4) Enable web search for recent context. "
         "(5) Upload the document you need if it's not indexed yet."),
        ("Is my data private?",
         "Documents you upload are indexed locally. Queries and document text are sent to Google's Gemini API for processing. "
         "Review Google's data handling policies if you're uploading confidential documents."),
        ("What is the difference between Faithfulness and Relevance scores?",
         "Faithfulness = 'Is the answer supported by what was retrieved?' (quality of the LLM's synthesis). "
         "Relevance = 'Did the retrieval find the right passages?' (quality of the search). "
         "You want both to be high. Low faithfulness means the LLM may have added unsupported claims. "
         "Low relevance means the search didn't find good context — try rephrasing your question or checking filters."),
    ]

    for q, a in faqs:
        with st.expander(q):
            st.markdown(f"""
            <div style="font-size:0.85rem; color:#cbd5e1; line-height:1.7; padding: 0.2rem 0;">
                {a}
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("""
    <div class="help-tip">
        <span>💡</span>
        <span>Still have questions? Try asking FinSight directly — it can explain its own responses and methodology.</span>
    </div>
    """, unsafe_allow_html=True)
