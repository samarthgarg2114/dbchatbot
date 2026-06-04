"""app.py — Streamlit UI for PropBot (project_knowledge schema)"""
import streamlit as st
from db import test_connection
from query_handler import handle_query

st.set_page_config(page_title="PropBot", page_icon="🏢", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display&family=DM+Sans:wght@400;500;600&display=swap');
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; background:#0f1117; color:#e8e8e8; }
.title-block { background:linear-gradient(135deg,#1a1f2e,#16213e); border:1px solid #2a3550; border-radius:16px; padding:28px 36px; margin-bottom:24px; }
.title-block h1 { font-family:'DM Serif Display',serif; font-size:2.4rem; color:#f0c040; margin:0 0 6px 0; }
.title-block p  { color:#8893a8; margin:0; font-size:.95rem; }
.chat-user { background:#1e2a45; border-left:3px solid #f0c040; border-radius:12px; padding:12px 18px; margin:8px 0; font-size:.95rem; }
.chat-bot  { background:#161b27; border-left:3px solid #3a7bd5; border-radius:12px; padding:12px 18px; margin:8px 0; font-size:.95rem; }
.db-ok  { color:#4caf50; font-weight:600; }
.db-err { color:#f44336; font-weight:600; }
.stTextInput>div>div>input { background:#1a1f2e!important; border:1px solid #2a3550!important; border-radius:10px!important; color:#e8e8e8!important; padding:12px 16px!important; }
.stButton>button { background:#f0c040!important; color:#0f1117!important; border:none!important; border-radius:10px!important; font-weight:600!important; padding:10px 24px!important; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="title-block">
  <h1>🏢 PropBot</h1>
  <p>Real Estate Intelligence — Powered by your <code>project_knowledge</code> database</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### ⚙️ Status")
    ok, msg = test_connection()
    if ok:
        st.markdown('<span class="db-ok">● Database Connected</span>', unsafe_allow_html=True)
    else:
        st.markdown(f'<span class="db-err">✗ {msg}</span>', unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 💡 Try asking")
    hints = [
        "Show details of King Abdullah Financial District",
        "Tell me about Marassi Views",
        "Projects in Riyadh",
        "Mixed use projects",
        "List all projects",
        "List all cities",
        "List all asset types",
        "List all knowledge types",
        "Overview records",
        "Tenant mix records",
        "Footfall drivers",
        "Where is Roshn Front",
        "How many projects",
        "Latest records",
        "Search for Deloitte",
    ]
    for h in hints:
        st.markdown(f"<span style='color:#8893a8;font-size:.85rem'>• {h}</span>", unsafe_allow_html=True)

    st.markdown("---")
    if st.button("🗑️ Clear Chat"):
        st.session_state.messages = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.messages.append({
        "role": "bot",
        "text": (
            "👋 Welcome to **PropBot**!\n\n"
            "I'm connected to your `project_knowledge` table. Try:\n"
            "- *\"Show details of King Abdullah Financial District\"*\n"
            "- *\"Projects in Riyadh\"*\n"
            "- *\"List all projects\"*\n"
            "- Type **help** for all commands."
        )
    })

for msg in st.session_state.messages:
    css  = "chat-user" if msg["role"] == "user" else "chat-bot"
    icon = "👤" if msg["role"] == "user" else "🤖"
    st.markdown(f'<div class="{css}">{icon} {msg["text"]}</div>', unsafe_allow_html=True)
    if "dataframe" in msg:
        df = msg["dataframe"]
        st.dataframe(df, use_container_width=True, height=min(400, 60 + len(df) * 35))

st.markdown("---")
col1, col2 = st.columns([8, 1])
with col1:
    user_input = st.text_input(
        "", placeholder="Ask anything... e.g. 'Projects in Riyadh' or 'Tell me about Roshn Front'",
        key="user_input", label_visibility="collapsed"
    )
with col2:
    send = st.button("Send →")

if send and user_input.strip():
    q = user_input.strip()
    st.session_state.messages.append({"role": "user", "text": q})
    with st.spinner("Querying database..."):
        text, df = handle_query(q)
    bot = {"role": "bot", "text": text}
    if df is not None and not df.empty:
        bot["dataframe"] = df
    st.session_state.messages.append(bot)
    st.rerun()