import re
import streamlit as st


def apply_minimal_style() -> None:
    st.markdown(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

            html, body, [class*="css"] {
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            }
            /* Main layout */
            .block-container {
                max-width: 980px;
                padding-top: 2.75rem;
                padding-bottom: 4rem;
            }
            /* Hero title & subtitle */
            .hero-wrap {
                text-align: center;
                margin-bottom: 1.75rem;
                margin-top: 1.5rem;
            }
            .hero-badge {
                display: inline-block;
                font-size: 0.72rem;
                font-weight: 600;
                letter-spacing: 0.06em;
                text-transform: uppercase;
                color: #475569;
                background: #F1F5F9;
                border: 1px solid #E2E8F0;
                border-radius: 999px;
                padding: 0.25rem 0.7rem;
                margin-bottom: 0.75rem;
            }
            .hero-title {
                font-size: 2.5rem;
                font-weight: 700;
                letter-spacing: -0.04em;
                color: #0F172A;
                margin: 0;
                line-height: 1.1;
            }
            .hero-subtitle {
                font-size: 1rem;
                color: #64748B;
                margin-top: 0.55rem;
            }
            /* Sidebar */
            section[data-testid="stSidebar"] {
                background-color: #F8FAFC;
                border-right: 1px solid #E2E8F0;
            }
            /* Remove clunky border around st.form */
            div[data-testid="stForm"] {
                border: none !important;
                padding: 0 !important;
                background: transparent !important;
            }
            /* Elevated search input */
            div[data-testid="stTextInput"] input {
                background-color: #FFFFFF !important;
                color: #0F172A !important;
                border: 1px solid #CBD5E1 !important;
                border-radius: 12px !important;
                padding: 0.8rem 1rem !important;
                font-size: 0.96rem !important;
                box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04) !important;
                transition: border-color 0.15s ease, box-shadow 0.15s ease;
            }
            div[data-testid="stTextInput"] input:focus {
                border-color: #0F172A !important;
                box-shadow: 0 0 0 3px rgba(15, 23, 42, 0.08) !important;
            }
            /* Primary Search button */
            div[data-testid="stFormSubmitButton"] button {
                background-color: #0F172A !important;
                color: #FFFFFF !important;
                border: none !important;
                border-radius: 12px !important;
                padding: 0.78rem 1.1rem !important;
                font-weight: 500 !important;
                box-shadow: 0 2px 6px rgba(15, 23, 42, 0.12) !important;
                transition: background-color 0.15s ease, transform 0.1s ease;
            }
            div[data-testid="stFormSubmitButton"] button:hover {
                background-color: #1E293B !important;
                transform: translateY(-1px);
            }
            /* Sample prompt & history buttons */
            .stButton > button {
                background-color: #FFFFFF !important;
                color: #334155 !important;
                border: 1px solid #E2E8F0 !important;
                border-radius: 12px !important;
                text-align: left !important;
                font-size: 0.84rem !important;
                line-height: 1.42 !important;
                padding: 0.8rem 0.95rem !important;
                height: auto !important;
                white-space: normal !important;
                box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03) !important;
                transition: all 0.15s ease;
            }
            .stButton > button:hover {
                background-color: #F8FAFC !important;
                border-color: #94A3B8 !important;
                color: #0F172A !important;
                transform: translateY(-1px);
            }
            /* Answer container */
            .answer-card {
                background: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 14px;
                padding: 1.35rem 1.5rem;
                line-height: 1.65;
                color: #1E293B;
                box-shadow: 0 1px 4px rgba(15, 23, 42, 0.03);
            }
            .cite-pill {
                display: inline-block;
                font-size: 0.72rem;
                font-weight: 600;
                color: #0F172A;
                background: #F1F5F9;
                border: 1px solid #CBD5E1;
                border-radius: 5px;
                padding: 0.05rem 0.35rem;
                margin: 0 0.1rem;
                vertical-align: middle;
                text-decoration: none;
            }
            /* Source cards with favicon & hover lift */
            .source-card {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
                padding: 0.95rem 1.05rem;
                margin-bottom: 0.75rem;
                transition: border-color 0.15s ease, transform 0.12s ease, box-shadow 0.15s ease;
            }
            .source-card:hover {
                border-color: #94A3B8;
                transform: translateY(-1px);
                box-shadow: 0 4px 12px rgba(15, 23, 42, 0.05);
            }
            .source-header {
                display: flex;
                align-items: center;
                gap: 0.45rem;
                margin-bottom: 0.25rem;
            }
            .source-favicon {
                width: 15px;
                height: 15px;
                border-radius: 3px;
            }
            .source-domain {
                font-size: 0.74rem;
                color: #64748B;
                font-weight: 500;
            }
            .source-title {
                font-weight: 600;
                font-size: 0.92rem;
                color: #0F172A !important;
                text-decoration: none !important;
                display: block;
                line-height: 1.35;
            }
            .source-title:hover {
                color: #2563EB !important;
            }
            .source-snippet {
                font-size: 0.83rem;
                color: #475569;
                margin-top: 0.4rem;
                line-height: 1.45;
            }
            /* Meta pills */
            .meta-row {
                display: flex;
                gap: 0.5rem;
                margin-bottom: 1.1rem;
            }
            .meta-badge {
                font-size: 0.75rem;
                font-weight: 500;
                color: #475569;
                background-color: #F8FAFC;
                border: 1px solid #E2E8F0;
                border-radius: 999px;
                padding: 0.22rem 0.7rem;
            }
            /* Segmented radio pills */
            div[data-testid="stRadio"] > div {
                justify-content: center;
                gap: 0.5rem;
                margin-bottom: 0.5rem;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero() -> None:
    st.markdown(
        """
        <div class="hero-wrap">
            <div class="hero-badge">Semantic AI Search</div>
            <h1 class="hero-title">NeuralLens</h1>
            <p class="hero-subtitle">Describe what you're looking for in plain English and get grounded, cited answers.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_meta_badges(result: dict) -> None:
    latency = result.get("latency_ms", 0)
    cache_label = "Cache hit" if result.get("cache_hit") else "Live fetch"
    mode = result.get("mode", "quick").title()
    st.markdown(
        f"""
        <div class="meta-row">
            <span class="meta-badge">Mode: {mode}</span>
            <span class="meta-badge">{latency} ms</span>
            <span class="meta-badge">{cache_label}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def format_citations(text: str, sources: list) -> str:
    """Replaces [1], [2] with crisp inline citation pills linked to their source URLs."""
    url_map = {str(s.get("id")): s.get("url", "#") for s in sources}

    def _replace(match: re.Match) -> str:
        nums = [n.strip() for n in match.group(1).split(",")]
        pills = []
        for n in nums:
            href = url_map.get(n, "#")
            pills.append(f'<a class="cite-pill" href="{href}" target="_blank">{n}</a>')
        return "".join(pills)

    return re.sub(r"\[(\d+(?:\s*,\s*\d+)*)\]", _replace, text)


def render_source_card(source: dict) -> None:
    title = source.get("title", "Untitled Source")
    url = source.get("url", "#")
    domain = source.get("domain", "web")
    snippet = source.get("snippet", "")
    sid = source.get("id", "")
    favicon_url = f"https://www.google.com/s2/favicons?domain={domain}&sz=32"
    st.markdown(
        f"""
        <div class="source-card">
            <div class="source-header">
                <img class="source-favicon" src="{favicon_url}" alt="" />
                <span class="source-domain">{domain} · #{sid}</span>
            </div>
            <a class="source-title" href="{url}" target="_blank">{title}</a>
            <div class="source-snippet">{snippet}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )