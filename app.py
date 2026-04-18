import os
import json
import tempfile
import streamlit as st
from structured import structured
from unstructured import unstructured
from rag import Rag

# --- CONSTANTS ---
SETTINGS_FILE      = "settings.json"
STRUCTURED_TYPES   = ["csv", "tsv", "json", "jsonl", "xlsx", "xls"]
UNSTRUCTURED_TYPES = ["txt", "md", "pdf", "docx"]
ALL_TYPES          = STRUCTURED_TYPES + UNSTRUCTURED_TYPES

DEFAULT_SETTINGS = {
    "local_url":  "http://localhost:11434",
    "model":      "qwen",
    "chunk_size": 512,
    "overlap":    50
}

# --- SETTINGS HELPERS ---
def load_settings():
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "r") as f:
            return json.load(f)
    return DEFAULT_SETTINGS.copy()

def save_settings(settings: dict):
    with open(SETTINGS_FILE, "w") as f:
        json.dump(settings, f, indent=2)

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="LeanContext",
    page_icon="⬡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CUSTOM CSS ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600&display=swap');

* { font-family: 'IBM Plex Sans', sans-serif; }
code, .stCode { font-family: 'IBM Plex Mono', monospace; }

:root {
    --bg:         #0e0e0e;
    --surface:    #161616;
    --border:     #2a2a2a;
    --accent:     #00ff9d;
    --accent-dim: #00ff9d22;
    --text:       #e8e8e8;
    --muted:      #666;
}

.stApp { background: var(--bg); color: var(--text); }

[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border);
}
[data-testid="stSidebar"] * { color: var(--text) !important; }

input, textarea, [data-testid="stTextInput"] input {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    color: var(--text) !important;
    border-radius: 4px !important;
    font-family: 'IBM Plex Mono', monospace !important;
}
input:focus { border-color: var(--accent) !important; }

[data-testid="stSlider"] [data-baseweb="slider"] div[role="slider"] {
    background: var(--accent) !important;
}
.stSlider [data-baseweb="slider"] div { background: var(--accent) !important; }

.stButton button {
    background: transparent !important;
    border: 1px solid var(--accent) !important;
    color: var(--accent) !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-weight: 600 !important;
    letter-spacing: 0.05em !important;
    border-radius: 4px !important;
    transition: all 0.2s ease !important;
}
.stButton button:hover {
    background: var(--accent-dim) !important;
    transform: translateY(-1px);
}

[data-testid="stFileUploader"] {
    border: 1px dashed var(--border) !important;
    border-radius: 8px !important;
    background: var(--surface) !important;
    padding: 1rem;
    transition: border-color 0.2s;
}
[data-testid="stFileUploader"]:hover { border-color: var(--accent) !important; }

[data-testid="stChatMessage"] {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    margin-bottom: 0.75rem !important;
}
[data-testid="stChatInput"] textarea {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    color: var(--text) !important;
}

[data-testid="stTabs"] button {
    font-family: 'IBM Plex Mono', monospace !important;
    color: var(--muted) !important;
    border-bottom: 2px solid transparent !important;
}
[data-testid="stTabs"] button[aria-selected="true"] {
    color: var(--accent) !important;
    border-bottom: 2px solid var(--accent) !important;
}

.stSuccess { background: var(--accent-dim) !important; border-color: var(--accent) !important; }
hr { border-color: var(--border) !important; }
#MainMenu, footer, header { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# --- LOAD SETTINGS ---
settings = load_settings()

# --- SIDEBAR ---
with st.sidebar:
    st.markdown("## ⬡ LeanContext")
    st.markdown("---")

    st.markdown("#### 🔌 LLM Server")
    local_url = st.text_input("Ollama URL",  value=settings["local_url"],  label_visibility="collapsed", placeholder="http://localhost:11434")
    model     = st.text_input("Model name",  value=settings["model"],      label_visibility="collapsed", placeholder="qwen")

    st.markdown("---")
    st.markdown("#### ⚙️ Chunking")
    chunk_size = st.slider("Chunk size", min_value=64,  max_value=1024, value=settings["chunk_size"], step=64)
    overlap    = st.slider("Overlap",    min_value=0,   max_value=256,  value=settings["overlap"],    step=10)

    st.markdown("---")
    if st.button("⬡ Apply & Reset", use_container_width=True):
        new_settings = {
            "local_url":  local_url,
            "model":      model,
            "chunk_size": chunk_size,
            "overlap":    overlap
        }
        save_settings(new_settings)
        st.session_state.rag      = Rag(local_url=local_url, model=model, chunk_size=chunk_size, overlap=overlap)
        st.session_state.messages = []
        st.success("Settings saved. RAG engine ready.")

# --- INIT SESSION STATE ---
if "rag" not in st.session_state:
    st.session_state.rag = Rag(
        local_url=settings["local_url"],
        model=settings["model"],
        chunk_size=settings["chunk_size"],
        overlap=settings["overlap"]
    )
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- MAIN ---
st.markdown("## ⬡ LeanContext")
upload_tab, chat_tab = st.tabs(["  Upload  ", "  Chat  "])

# --- UPLOAD TAB ---
with upload_tab:
    st.markdown("##### Drop your files")
    st.caption(f"Supported: `{', '.join(ALL_TYPES)}`")

    files = st.file_uploader(
        "upload",
        type=ALL_TYPES,
        accept_multiple_files=True,
        label_visibility="collapsed"
    )

    if files and st.button("⬡ Index Files", use_container_width=True):
        for file in files:
            ext = file.name.split(".")[-1].lower()
            with tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}") as tmp:
                tmp.write(file.read())
                tmp_path = tmp.name
            try:
                with st.spinner(f"Processing `{file.name}`..."):
                    text = structured(tmp_path) if ext in STRUCTURED_TYPES else unstructured(tmp_path)
                    st.session_state.rag.add(text)
                st.success(f"`{file.name}` indexed.")
            except Exception as e:
                st.error(f"`{file.name}` failed: {e}")
            finally:
                os.unlink(tmp_path)

# --- CHAT TAB ---
with chat_tab:
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if query := st.chat_input("Ask anything about your documents..."):
        st.session_state.messages.append({"role": "user", "content": query})
        with st.chat_message("user"):
            st.markdown(query)

        with st.chat_message("assistant"):
            with st.spinner(""):
                answer = st.session_state.rag.ask(query)
            st.markdown(answer)

        st.session_state.messages.append({"role": "assistant", "content": answer})