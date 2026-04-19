import sys
from pathlib import Path

import streamlit as st

# Add repository root to path so `ui.*` imports work when Streamlit runs this file directly.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ui.sidebar import render_sidebar

st.set_page_config(
    page_title="Account Generators",
    page_icon="🎮",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Render sidebar with status
render_sidebar()

st.title("🎮 Account Generators")
st.markdown("""
## Welcome to Account Generators

Select a generator from the sidebar to get started:

- **iCloud Generator** - Generate and manage HideMyEmail addresses
- **Steam Generator** - Generate Steam accounts automatically
- **Logs** - Monitor all logs in real time
### How to use:
1. Navigate using the sidebar menu
2. Click the **Start Generator** button to begin
3. Monitor progress in real-time using the Logs page

Both generators run as independent services. Their status is displayed in the sidebar.
""")