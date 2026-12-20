import streamlit as st
from api_client import find_similar_urls, search_query
from components import apply_minimal_style, render_meta_badges, render_source_card

st.set_page_config(page_title="NeuralLens Search", page_icon="🔎", layout="wide")
apply_minimal_style()

# Initialize session state for search history
if "history" not in st.session_state:
    st.session_state.history = []

# Sidebar: History & Filters
with st.sidebar:
    st.markdown("### Search History")
    if not st.session_state.history:
        st.caption("Your recent searches will appear here.")
    else:
        for item in reversed(st.session_state.history[-10:]):
            st.caption(f"• {item}")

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

# Header
st.title("NeuralLens")
st.caption("Semantic AI search — describe what you're looking for in plain English.")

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
        user_input = st.text_input("Query", placeholder=placeholder, label_visibility="collapsed")
    with col2:
        submitted = st.form_submit_button("Search", use_container_width=True)

# Handle Search
if submitted and user_input.strip():
    query = user_input.strip()
    if query not in st.session_state.history:
        st.session_state.history.append(query)

    with st.spinner("Searching semantic index and synthesizing grounded answer..."):
        try:
            if mode == "similar":
                result = find_similar_urls(query)
            else:
                result = search_query(query, mode=mode, domain_filter=domain_filter)
        except Exception as exc:
            st.error(f"Could not reach the search backend: {exc}")
            st.stop()

    st.divider()
    render_meta_badges(result)

    left_col, right_col = st.columns([3, 2], gap="large")
    with left_col:
        st.subheader("Synthesized Answer")
        st.markdown(result.get("answer", "No answer returned."))

        # One-click Markdown export
        export_md = f"# {query}\n\n{result.get('answer', '')}\n\n## Sources\n"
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