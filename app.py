"""
app.py
Streamlit web app wrapping the query_engine into a polished chat interface.

Run this with:
    streamlit run app.py
It will open a browser tab with a chat window.
"""

import streamlit as st
from query_engine import load_query_engine, ask

st.set_page_config(
    page_title="DevDocs Assistant",
    page_icon="📚",
    layout="centered",
)

# ---------- Custom styling (small CSS tweaks on top of the theme) ----------
st.markdown(
    """
    <style>
    .stChatMessage { border-radius: 12px; }
    .source-pill {
        display: inline-block;
        background-color: #EEF2FF;
        color: #3730A3;
        padding: 2px 10px;
        border-radius: 999px;
        font-size: 0.8rem;
        margin: 2px 4px 2px 0;
    }
    .subtitle {
        color: #6B7280;
        font-size: 0.95rem;
        margin-top: -8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Header ----------
st.title("📚 DevDocs Assistant")
st.markdown(
    '<p class="subtitle">Ask a question about the Python <b>requests</b> library. '
    "Answers are grounded in real documentation and GitHub issues, and run 100% locally.</p>",
    unsafe_allow_html=True,
)
st.divider()

EXAMPLE_QUESTIONS = [
    "How do I send a POST request with JSON data?",
    "How do I set a request timeout?",
    "How do I add custom headers to a request?",
    "How do I handle SSL certificate errors?",
]

# ---------- Sidebar ----------
with st.sidebar:
    st.header("Try an example")
    for q in EXAMPLE_QUESTIONS:
        if st.button(q, use_container_width=True):
            st.session_state.pending_question = q

    st.divider()
    if st.button("🗑️ Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.caption(
        "Built as a local RAG (Retrieval-Augmented Generation) demo using "
        "ChromaDB, hybrid vector + keyword search, and a local Ollama model. "
        "No cloud API calls."
    )

# ---------- Load the query engine once, with a clear error if it fails ----------
@st.cache_resource
def get_query_engine():
    return load_query_engine()

try:
    with st.spinner("Loading local model and knowledge base... (first load takes longest)"):
        query_engine = get_query_engine()
    engine_ready = True
except Exception as e:
    engine_ready = False
    st.error(
        "Couldn't load the assistant. This usually means Ollama isn't running.\n\n"
        f"Details: {e}"
    )
    st.info(
        "Fix: open the Ollama app (check your system tray), then refresh this page. "
        "You can verify Ollama is working by running `ollama list` in a terminal."
    )

# ---------- Chat state ----------
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_question" not in st.session_state:
    st.session_state.pending_question = None

# ---------- Display chat history ----------
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and message.get("sources"):
            pills = "".join(
                f'<span class="source-pill">{s}</span>' for s in message["sources"]
            )
            st.markdown(pills, unsafe_allow_html=True)

# ---------- Handle input (either typed or clicked from sidebar) ----------
typed_question = st.chat_input("Ask something about requests...", disabled=not engine_ready)
question = st.session_state.pending_question or typed_question
st.session_state.pending_question = None  # reset after use

if question and engine_ready:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        try:
            with st.spinner("Thinking... (local model, may take 10-60 seconds)"):
                answer, sources = ask(query_engine, question)

            st.markdown(answer)

            if sources:
                pills = "".join(f'<span class="source-pill">{s}</span>' for s in sources)
                st.markdown(pills, unsafe_allow_html=True)

            st.session_state.messages.append(
                {"role": "assistant", "content": answer, "sources": sources}
            )

        except Exception as e:
            error_msg = f"Something went wrong generating a response: {e}"
            st.error(error_msg)
            st.session_state.messages.append(
                {"role": "assistant", "content": error_msg, "sources": []}
            )