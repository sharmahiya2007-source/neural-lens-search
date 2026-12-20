import streamlit as st


def apply_minimal_style():
    st.markdown(
        """
        <style>
            .stApp { background-color: #FFFFFF; color: #111827; }
            .source-card {
                border: 1px solid #E5E7EB;
                border-radius: 10px;
                padding: 14px 16px;
                margin-bottom: 12px;
                background-color: #FAFAFA;
            }
            .source-title {
                font-weight: 600;
                font-size: 0.98rem;
                color: #111827;
                text-decoration: none;
            }
            .source-domain {
                font-size: 0.8rem;
                color: #6B7280;
                margin-bottom: 4px;
            }
            .source-snippet {
                font-size: 0.88rem;
                color: #374151;
                line-height: 1.45;
            }
            .badge {
                display: inline-block;
                padding: 2px 8px;
                border-radius: 999px;
                font-size: 0.75rem;
                font-weight: 500;
                background-color: #EEF2FF;
                color: #3730A3;
                margin-right: 6px;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_source_card(source: dict):
    st.markdown(
        f"""
        <div class="source-card">
            <div class="source-domain">[{source['id']}] &middot; {source.get('domain', 'web')}</div>
            <a class="source-title" href="{source['url']}" target="_blank">{source['title']}</a>
            <div class="source-snippet">{source.get('snippet', '')}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_meta_badges(result: dict):
    latency = result.get("latency_ms", 0)
    cache_label = "Cache Hit" if result.get("cache_hit") else "Live Web"
    count = len(result.get("sources", []))
    st.markdown(
        f'<span class="badge">{cache_label}</span>'
        f'<span class="badge">{latency} ms</span>'
        f'<span class="badge">{count} sources</span>',
        unsafe_allow_html=True,
    )