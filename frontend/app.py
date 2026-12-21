import streamlit as st
from api_client import find_similar_urls, search_query
from components import (
    apply_minimal_style,
    format_citations,
    render_hero,
    render_meta_badges,
    render_source_card,
)

st.set_page_config(page_title="NeuralLens Search", page_icon="🔎", layout="wide")
apply_minimal_style()

# Initialize session state
if "history" not in st.session_state:
    st.session_state.history = []
if "active_query" not in st.session_state:
    st.session_state.active_query = ""
if "trigger_search" not in st.session_state:
    st.session_state.trigger_search = False

SAMPLE_PROMPTS = [
    "Best lightweight open-source RAG frameworks for Python in 2026",
    "How EV charging suitability models use Uber H3 hexagonal grids",
    "Real-world pros and cons of FastAPI vs Flask for AI prototypes",
]

# Sidebar: History & Filters
with st.sidebar:
    st.markdown("### Search History")
    if not st.session_state.history:
        st.caption("Your recent searches will appear here.")
    else:
        for idx, item in enumerate(reversed(st.session_state.history[-10:])):
            if st.button(item, key=f"hist_{idx}", use_container_width=True):
                st.session_state.active_query = item
                st.session_state.trigger_search = True
                st.rerun()

    st.divider()
    st.markdown("### Filters")
    domain_filter = st.selectbox(
        "Source focus",
        options=["all", "github", "reddit", "arxiv"],
        format_func=lambda x: {
            "all": "All Web",
            "github": "GitHub / Code",
            "reddit": "Reddit / Discussions",
            "arxiv": "arXiv / Research Papers",
        }[x],
    )

    days_back = st.selectbox(
        "Recency",
        options=[None, 7, 30, 90],
        format_func=lambda x: "Any time" if x is None else f"Last {x} days",
    )

# Centered Hero Header
render_hero()

# Mode selector
mode = st.radio(
    "Search Mode",
    options=["quick", "deep", "similar"],
    format_func=lambda x: {
        "quick": "Ask Anything (Quick)",
        "deep": "Deep Research",
        "similar": "Find Similar URL",
    }[x],
    horizontal=True,
    label_visibility="collapsed",
)

# Search Input Form
placeholder = (
    "Paste a URL (e.g., https://example.com)..."
    if mode == "similar"
    else "Ask anything or describe a vague idea..."
)
with st.form("search_form"):
    col1, col2 = st.columns([5, 1])
    with col1:
        user_input = st.text_input(
            "Query",
            value=st.session_state.active_query,
            placeholder=placeholder,
            label_visibility="collapsed",
        )
    with col2:
        submitted = st.form_submit_button("Search", use_container_width=True)

# Decide whether to run a search
query_to_run = None
if submitted and user_input.strip():
    query_to_run = user_input.strip()
    st.session_state.active_query = query_to_run
elif st.session_state.trigger_search and st.session_state.active_query:
    query_to_run = st.session_state.active_query
    st.session_state.trigger_search = False

# Results vs. Clean Empty State
if query_to_run:
    if query_to_run not in st.session_state.history:
        st.session_state.history.append(query_to_run)

    with st.spinner("Searching semantic index and synthesizing grounded answer..."):
        try:
            if mode == "similar":
                result = find_similar_urls(query_to_run, days_back=days_back)
            else:
                result = search_query(
                    query_to_run,
                    mode=mode,
                    domain_filter=domain_filter,
                    days_back=days_back,
                )
        except Exception as exc:
            st.error(f"Could not reach the search backend: {exc}")
            st.stop()

    st.divider()
    render_meta_badges(result)

    left_col, right_col = st.columns([3, 2], gap="large")
    with left_col:
        st.subheader("Synthesized Answer")
        formatted_answer = format_citations(
            result.get("answer", "No answer returned."),
            result.get("sources", []),
        )
        st.markdown(
            f'<div class="answer-card">{formatted_answer}</div>',
            unsafe_allow_html=True,
        )

        # One-click Markdown export
        export_md = f"# {query_to_run}\n\n{result.get('answer', '')}\n\n## Sources\n"
        for s in result.get("sources", []):
            export_md += f"- [{s['id']}] [{s['title']}]({s['url']})\n"
        st.download_button(
            "Download Brief (.md)",
            data=export_md,
            file_name="research_brief.md",
            mime="text/markdown",
        )

    with right_col:
        st.subheader("Sources")
        for source in result.get("sources", []):
            render_source_card(source)
else:
    st.divider()
    st.markdown("**Try a sample search**")
    cols = st.columns(len(SAMPLE_PROMPTS))
    for i, prompt in enumerate(SAMPLE_PROMPTS):
        with cols[i]:
            if st.button(prompt, key=f"sample_{i}", use_container_width=True):
                st.session_state.active_query = prompt
                st.session_state.trigger_search = True
                st.rerun()