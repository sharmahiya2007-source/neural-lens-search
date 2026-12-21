import re
import streamlit as st


def apply_minimal_style() -> None:
    st.markdown(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

            /* Base canvas & typography */
            .stApp {
                background-color: #FAF9F6 !important;
                font-family: 'Plus Jakarta Sans', -apple-system, sans-serif !important;
                color: #1C1917 !important;
            }
            /* Hide default Streamlit chrome (toolbar, Deploy button, footer) */
            header[data-testid="stHeader"] {
                background: transparent !important;
                height: 0 !important;
            }
            #MainMenu, footer, .stDeployButton {
                display: none !important;
            }
            /* Tighter, intentional page container */
            .block-container {
                max-width: 920px !important;
                padding-top: 2.2rem !important;
                padding-bottom: 4rem !important;
            }
            /* Sidebar: warm stone surface */
            section[data-testid="stSidebar"] {
                background-color: #F4F2EE !important;
                border-right: 1px solid #E7E5E4 !important;
            }
            section[data-testid="stSidebar"] h3 {
                font-family: 'JetBrains Mono', monospace !important;
                font-size: 0.7rem !important;
                text-transform: uppercase !important;
                letter-spacing: 0.1em !important;
                color: #78716C !important;
                margin-bottom: 0.6rem !important;
            }

            /* Editorial Hero */
            .hero-wrap {
                text-align: center;
                margin: 1.8rem 0 1.4rem 0;
            }
            .hero-eyebrow {
                font-family: 'JetBrains Mono', monospace;
                font-size: 0.68rem;
                letter-spacing: 0.14em;
                text-transform: uppercase;
                color: #78716C;
                margin-bottom: 0.5rem;
            }
            .hero-title {
                font-family: 'Instrument Serif', Georgia, serif !important;
                font-size: 3.6rem !important;
                font-weight: 400 !important;
                letter-spacing: -0.02em !important;
                color: #1C1917 !important;
                line-height: 1.02 !important;
                margin: 0 !important;
            }
            .hero-title span {
                font-style: italic;
                color: #57534E;
            }
            .hero-subtitle {
                font-family: 'Plus Jakarta Sans', sans-serif;
                font-size: 0.96rem;
                color: #57534E;
                margin-top: 0.6rem;
                font-weight: 400;
            }

            /* Mode selector centered & tight */
            div[data-testid="stRadio"] > div {
                justify-content: center !important;
                gap: 0.75rem !important;
                margin-bottom: 0.35rem !important;
            }
            div[data-testid="stRadio"] label {
                font-family: 'Plus Jakarta Sans', sans-serif !important;
                font-size: 0.84rem !important;
                font-weight: 500 !important;
                color: #44403C !important;
            }

            /* Elevated search bar */
            div[data-testid="stForm"] {
                border: none !important;
                padding: 0 !important;
                background: transparent !important;
            }
            div[data-testid="stTextInput"] input {
                background-color: #FFFFFF !important;
                color: #1C1917 !important;
                border: 1px solid #D6D3D1 !important;
                border-radius: 14px !important;
                padding: 0.9rem 1.15rem !important;
                font-family: 'Plus Jakarta Sans', sans-serif !important;
                font-size: 0.95rem !important;
                box-shadow: 0 4px 20px rgba(28, 25, 23, 0.04) !important;
                transition: all 0.18s ease;
            }
            div[data-testid="stTextInput"] input:focus {
                border-color: #1C1917 !important;
                box-shadow: 0 6px 24px rgba(28, 25, 23, 0.08) !important;
            }
            div[data-testid="stFormSubmitButton"] button {
                background-color: #1C1917 !important;
                color: #FAF9F6 !important;
                border: none !important;
                border-radius: 14px !important;
                padding: 0.88rem 1.2rem !important;
                font-family: 'Plus Jakarta Sans', sans-serif !important;
                font-size: 0.9rem !important;
                font-weight: 600 !important;
                letter-spacing: 0.01em !important;
                box-shadow: 0 4px 12px rgba(28, 25, 23, 0.14) !important;
                transition: all 0.15s ease;
            }
            div[data-testid="stFormSubmitButton"] button:hover {
                background-color: #292524 !important;
                transform: translateY(-1px);
            }

            /* Sample prompt & history buttons */
            .stButton > button {
                background-color: #FFFFFF !important;
                color: #44403C !important;
                border: 1px solid #E7E5E4 !important;
                border-radius: 12px !important;
                text-align: left !important;
                font-family: 'Plus Jakarta Sans', sans-serif !important;
                font-size: 0.82rem !important;
                line-height: 1.45 !important;
                padding: 0.8rem 0.95rem !important;
                height: auto !important;
                white-space: normal !important;
                box-shadow: none !important;
                transition: all 0.15s ease;
            }
            .stButton > button:hover {
                border-color: #A8A29E !important;
                color: #1C1917 !important;
                background-color: #FFFFFF !important;
                transform: translateY(-1px);
                box-shadow: 0 4px 14px rgba(28, 25, 23, 0.05) !important;
            }

            /* Thin warm divider */
            hr {
                border-color: #E7E5E4 !important;
                margin: 1.4rem 0 !important;
            }

            /* Section subheaders */
            h3 {
                font-family: 'Instrument Serif', Georgia, serif !important;
                font-size: 1.55rem !important;
                font-weight: 400 !important;
                letter-spacing: -0.01em !important;
                color: #1C1917 !important;
            }

            /* Answer card */
            .answer-card {
                background: #FFFFFF;
                border: 1px solid #E7E5E4;
                border-radius: 16px;
                padding: 1.5rem 1.7rem;
                font-family: 'Plus Jakarta Sans', sans-serif;
                font-size: 0.95rem;
                line-height: 1.72;
                color: #292524;
                box-shadow: 0 2px 12px rgba(28, 25, 23, 0.03);
            }
            .answer-card h3 {
                font-family: 'Instrument Serif', Georgia, serif;
                font-size: 1.35rem;
                margin: 1rem 0 0.35rem 0;
                color: #1C1917;
            }
            .cite-pill {
                font-family: 'JetBrains Mono', monospace;
                display: inline-block;
                font-size: 0.68rem;
                font-weight: 500;
                color: #1C1917 !important;
                background: #F4F2EE;
                border: 1px solid #D6D3D1;
                border-radius: 5px;
                padding: 0.05rem 0.38rem;
                margin: 0 0.12rem;
                vertical-align: middle;
                text-decoration: none !important;
                transition: background 0.15s ease;
            }
            .cite-pill:hover {
                background: #1C1917;
                color: #FAF9F6 !important;
                border-color: #1C1917;
            }

            /* Source cards */
            .source-card {
                background-color: #FFFFFF;
                border: 1px solid #E7E5E4;
                border-radius: 14px;
                padding: 1rem 1.1rem;
                margin-bottom: 0.7rem;
                transition: all 0.15s ease;
            }
            .source-card:hover {
                border-color: #A8A29E;
                transform: translateY(-1px);
                box-shadow: 0 6px 16px rgba(28, 25, 23, 0.05);
            }
            .source-header {
                display: flex;
                align-items: center;
                gap: 0.45rem;
                margin-bottom: 0.3rem;
            }
            .source-favicon {
                width: 14px;
                height: 14px;
                border-radius: 3px;
            }
            .source-domain {
                font-family: 'JetBrains Mono', monospace;
                font-size: 0.7rem;
                color: #78716C;
            }
            .source-title {
                font-family: 'Plus Jakarta Sans', sans-serif;
                font-weight: 600;
                font-size: 0.9rem;
                color: #1C1917 !important;
                text-decoration: none !important;
                display: block;
                line-height: 1.38;
            }
            .source-title:hover {
                text-decoration: underline !important;
            }
            .source-snippet {
                font-size: 0.82rem;
                color: #57534E;
                margin-top: 0.38rem;
                line-height: 1.5;
            }

            /* Meta pills (JetBrains Mono) */
            .meta-row {
                display: flex;
                gap: 0.45rem;
                margin-bottom: 0.9rem;
            }
            .meta-badge {
                font-family: 'JetBrains Mono', monospace;
                font-size: 0.7rem;
                color: #57534E;
                background-color: #F4F2EE;
                border: 1px solid #E7E5E4;
                border-radius: 999px;
                padding: 0.2rem 0.65rem;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero() -> None:
    st.markdown(
        """
        <div class="hero-wrap">
            <div class="hero-eyebrow">Neural Search Engine · v1.0</div>
            <h1 class="hero-title">Neural<span>Lens</span></h1>
            <p class="hero-subtitle">Ask in plain English. Get grounded answers with verified sources.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_meta_badges(result: dict) -> None:
    latency = result.get("latency_ms", 0)
    cache_label = "CACHE HIT" if result.get("cache_hit") else "LIVE FETCH"
    mode = result.get("mode", "quick").upper()
    st.markdown(
        f"""
        <div class="meta-row">
            <span class="meta-badge">{mode}</span>
            <span class="meta-badge">{latency} ms</span>
            <span class="meta-badge">{cache_label}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def format_citations(text: str, sources: list) -> str:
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