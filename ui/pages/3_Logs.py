"""
Streamlit UI for viewing consolidated logs.

This page displays logs from the generator scripts in real-time.
"""

import sys
import time
from pathlib import Path

import streamlit as st

# Add paths for imports
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\ui")

from ui.sidebar import render_sidebar
from ui.state_manager import GeneratorType, GeneratorStatus, get_generator_status

# Configuration
LOG_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\utils\logs\consolidated_logs\app.log"


def read_log_file(last_lines: int = 50) -> str:
    """Read the last N lines from the generator log file."""
    try:
        if not Path(LOG_FILE).exists():
            return "Log file not found. Generator hasn't been started yet."

        with open(LOG_FILE, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            # Reverse the lines so latest appears on top
            return ''.join(reversed(lines[-last_lines:]))
    except Exception as e:
        return f"Error reading log: {e}"


def main():
    """Main Streamlit application for viewing logs."""
    # Render sidebar
    render_sidebar()

    st.title("📝 Generator Logs")
    st.markdown("---")

    # Check if any generator is running
    steam_running = get_generator_status(GeneratorType.STEAM) == GeneratorStatus.RUNNING
    icloud_running = get_generator_status(GeneratorType.ICLOUD) == GeneratorStatus.RUNNING

    st.header("Real-time Log Viewer")

    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        log_lines = st.slider("Number of log lines to display", 10, 500, 100)
    with col2:
        auto_refresh = st.checkbox("Auto-refresh logs", value=True)
    with col3:
        if st.button("🔄 Refresh Logs"):
            st.rerun()

    st.markdown("---")

    # Display logs
    logs = read_log_file(log_lines)
    st.code(logs, language="log")

    # Auto-refresh if enabled and any generator is running
    if auto_refresh and (steam_running or icloud_running):
        time.sleep(2)  # Wait 2 seconds
        st.rerun()


if __name__ == "__main__":
    st.set_page_config(
        page_title="Generator Logs",
        page_icon="📝",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    main()
