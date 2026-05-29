"""Auto-generate Plotly charts from AI answer text.

Extracts markdown tables and key financial metrics, converts them to
bar / line / pie charts that render inline in the chat response.
"""
from __future__ import annotations

import re

import plotly.graph_objects as go

# ── Palette matching app dark theme ────────────────────────────────────────────
_COLORS = ["#6366f1", "#a78bfa", "#34d399", "#fbbf24", "#f87171",
           "#38bdf8", "#c084fc", "#4ade80", "#fb923c", "#e879f9"]

_DARK_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(15,23,42,0)",
    plot_bgcolor="rgba(15,23,42,0.3)",
    font=dict(family="Inter, sans-serif", size=12, color="#e2e8f0"),
    legend=dict(
        bgcolor="rgba(30,41,59,0.8)",
        bordercolor="rgba(99,102,241,0.2)",
        borderwidth=1,
        font=dict(size=11),
    ),
    margin=dict(t=40, b=40, l=60, r=20),
    xaxis=dict(gridcolor="rgba(99,102,241,0.1)", zerolinecolor="rgba(99,102,241,0.15)"),
    yaxis=dict(gridcolor="rgba(99,102,241,0.1)", zerolinecolor="rgba(99,102,241,0.15)"),
)


# ── Helpers ────────────────────────────────────────────────────────────────────

def _to_float(text: str) -> float | None:
    """Extract a float from a cell that may contain Rs., %, commas, etc."""
    clean = re.sub(r"[^\d.\-]", "", text.replace(",", ""))
    try:
        return float(clean) if clean not in ("", "-") else None
    except ValueError:
        return None


def _is_numeric_col(values: list[float | None]) -> bool:
    non_null = [v for v in values if v is not None]
    return len(non_null) >= 2


# ── Markdown table parser ──────────────────────────────────────────────────────

def _parse_markdown_tables(text: str) -> list[dict]:
    """Return list of {headers, rows} dicts from all markdown tables in text."""
    tables: list[dict] = []
    pattern = re.compile(
        r"(?m)^(\|.+\|)\s*\n\|[-| :]+\|\s*\n((?:\|.+\|\s*\n?)+)"
    )
    for m in pattern.finditer(text):
        header_line = m.group(1)
        body = m.group(2)
        headers = [h.strip() for h in header_line.split("|") if h.strip()]
        rows = []
        for line in body.strip().splitlines():
            cells = [c.strip() for c in line.split("|") if c.strip()]
            if cells:
                rows.append(cells)
        if headers and rows:
            tables.append({"headers": headers, "rows": rows})
    return tables


def _table_to_figure(headers: list[str], rows: list[list[str]]) -> go.Figure | None:
    """Convert a parsed table to a Plotly bar chart. Returns None if not chartable."""
    if len(headers) < 2 or len(rows) < 1:
        return None

    label_col = [row[0] for row in rows if row]

    # Collect numeric series from columns 1..N
    series: list[tuple[str, list[float]]] = []
    for ci, header in enumerate(headers[1:], start=1):
        vals = [_to_float(row[ci]) if ci < len(row) else None for row in rows]
        if _is_numeric_col(vals):
            series.append((header, [v if v is not None else 0.0 for v in vals]))

    if not series:
        return None

    # Detect if data looks like a time-series (quarters / years in labels)
    time_like = any(
        re.search(r"\b(Q[1-4]|FY\d{2,4}|20\d{2}|H[12])\b", lbl, re.I)
        for lbl in label_col
    )

    fig = go.Figure()
    if time_like and len(series) == 1:
        # Single-series time data → line chart
        name, vals = series[0]
        fig.add_trace(go.Scatter(
            x=label_col, y=vals, mode="lines+markers+text",
            name=name,
            line=dict(color=_COLORS[0], width=2.5),
            marker=dict(size=7, color=_COLORS[0]),
            text=[f"{v:,.0f}" for v in vals],
            textposition="top center",
            textfont=dict(size=10),
        ))
    else:
        for i, (name, vals) in enumerate(series):
            fig.add_trace(go.Bar(
                name=name, x=label_col, y=vals,
                marker_color=_COLORS[i % len(_COLORS)],
                text=[f"{v:,.1f}" for v in vals],
                textposition="outside",
                textfont=dict(size=10),
            ))

    fig.update_layout(
        **_DARK_LAYOUT,
        barmode="group",
        title=dict(
            text=" vs ".join(h for h, _ in series) if len(series) > 1 else series[0][0],
            font=dict(size=13, color="#a5b4fc"),
            x=0,
        ),
    )
    return fig


# ── Metric-pair extractor ──────────────────────────────────────────────────────
# Catches patterns like:
#   Revenue: ₹100,365 crore (FY25) vs ₹98,282 crore (FY24)
#   EBITDA grew 18% to ₹22,800 crore

def _extract_metric_bars(text: str) -> go.Figure | None:
    """Pull (label, value) pairs from bullet-point or inline numeric patterns."""
    # Look for: something: number(unit) or something grew/fell X%
    patterns = [
        # "Key: 100,365 crore / Rs. 100 / 45%"
        re.compile(r"[*•\-]\s*\*{0,2}([^:*\n]{4,40})\*{0,2}[:\s]+(?:Rs\.?|₹|INR)?\s*([\d,]+(?:\.\d+)?)\s*(?:crore|cr|%|bn|lakh)?", re.I),
        # "Segment X: Rs. 56.5 crore"
        re.compile(r"\b([A-Z][A-Za-z &/]{3,35})\s*[:\-–]\s*(?:Rs\.?|₹)?\s*([\d,]+(?:\.\d+)?)\s*(?:crore|cr|bn|lakh|%)?", re.I),
    ]
    pairs: list[tuple[str, float]] = []
    seen_labels: set[str] = set()

    for pat in patterns:
        for m in pat.finditer(text):
            label = m.group(1).strip().rstrip(":").strip()
            val = _to_float(m.group(2))
            if val is None or val == 0:
                continue
            # De-duplicate / skip generic labels
            key = label.lower()[:20]
            if key in seen_labels:
                continue
            if any(skip in key for skip in ("section", "overview", "summary", "note", "source", "page")):
                continue
            seen_labels.add(key)
            pairs.append((label[:35], val))
        if len(pairs) >= 8:
            break

    if len(pairs) < 2:
        return None

    pairs = pairs[:8]
    labels = [p[0] for p in pairs]
    values = [p[1] for p in pairs]

    fig = go.Figure(go.Bar(
        x=values, y=labels, orientation="h",
        marker=dict(
            color=values,
            colorscale=[[0, "#4338ca"], [0.5, "#7c3aed"], [1, "#c026d3"]],
            showscale=False,
        ),
        text=[f"{v:,.1f}" for v in values],
        textposition="outside",
        textfont=dict(size=10, color="#e2e8f0"),
    ))
    layout = {**_DARK_LAYOUT}
    layout["yaxis"] = dict(autorange="reversed", tickfont=dict(size=10), **_DARK_LAYOUT["yaxis"])
    fig.update_layout(
        **layout,
        title=dict(text="Key Metrics", font=dict(size=13, color="#a5b4fc"), x=0),
        height=max(200, 50 + 40 * len(pairs)),
    )
    return fig


# ── Growth / percentage extractor ─────────────────────────────────────────────

def _extract_growth_chart(text: str) -> go.Figure | None:
    """Find labelled percentage figures and build a comparison bar chart."""
    # Patterns like "108% increase in Incubating Businesses"
    #               "Established Businesses grew 49%"
    #               "Revenue declined 31%"
    patterns = [
        re.compile(r"([\d.]+)\s*%\s*(?:increase|growth|jump|rise|up|grew|higher)\s+(?:in|for|of)\s+([A-Z][^.,\n]{4,45})", re.I),
        re.compile(r"([A-Z][^.,\n]{4,40})\s+(?:grew|rose|increased|declined|fell|dropped)\s+(?:by\s+)?([\d.]+)\s*%", re.I),
        re.compile(r"([\d.]+)\s*%\s+(?:decline|fall|drop|lower|decrease)\s+(?:in|for|of)\s+([A-Z][^.,\n]{4,45})", re.I),
    ]

    entries: list[tuple[str, float, bool]] = []  # (label, pct, is_positive)
    seen: set[str] = set()

    for pat in patterns:
        for m in pat.finditer(text):
            groups = m.groups()
            if re.match(r"^\d", groups[0]):
                pct_str, label = groups[0], groups[1]
            else:
                label, pct_str = groups[0], groups[1]
            try:
                pct = float(pct_str)
            except ValueError:
                continue
            label = label.strip().rstrip(".,").strip()[:40]
            key = label.lower()[:20]
            if key in seen:
                continue
            seen.add(key)
            positive = not re.search(r"declin|fall|drop|lower|decreas", m.group(0), re.I)
            if not positive:
                pct = -pct
            entries.append((label, pct, positive))
        if len(entries) >= 6:
            break

    if len(entries) < 2:
        return None

    entries = entries[:6]
    labels = [e[0] for e in entries]
    values = [e[1] for e in entries]
    colors = [_COLORS[0] if e[2] else "#f87171" for e in entries]

    fig = go.Figure(go.Bar(
        x=labels, y=values,
        marker_color=colors,
        text=[f"{v:+.1f}%" for v in values],
        textposition="outside",
        textfont=dict(size=11, color="#e2e8f0"),
    ))
    layout = {**_DARK_LAYOUT}
    layout["yaxis"] = dict(ticksuffix="%", **_DARK_LAYOUT["yaxis"])
    fig.update_layout(
        **layout,
        title=dict(text="Growth Rates (%)", font=dict(size=13, color="#a5b4fc"), x=0),
        height=320,
    )
    return fig


# ── Public API ─────────────────────────────────────────────────────────────────

def generate_charts(answer: str) -> list[go.Figure]:
    """Extract all chartable data from `answer` and return up to 3 Plotly figures."""
    charts: list[go.Figure] = []

    # 1. Markdown tables (highest priority — most structured)
    for tbl in _parse_markdown_tables(answer):
        fig = _table_to_figure(tbl["headers"], tbl["rows"])
        if fig:
            charts.append(fig)
        if len(charts) >= 2:
            break

    # 2. Growth / percentage chart
    if len(charts) < 2:
        fig = _extract_growth_chart(answer)
        if fig:
            charts.append(fig)

    # 3. Key metric bars (fallback)
    if len(charts) < 1:
        fig = _extract_metric_bars(answer)
        if fig:
            charts.append(fig)

    return charts[:3]
