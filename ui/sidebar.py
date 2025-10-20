"""
Sidebar component for showing generator status and navigation.
"""

import streamlit as st
from datetime import datetime
from state_manager import GeneratorType, GeneratorStatus, get_generator_status, get_generator_start_time


def format_time_delta(seconds: int) -> str:
    """Format seconds into a human-readable time string."""
    if seconds < 0:
        return "N/A"
    
    days = seconds // 86400
    hours = (seconds % 86400) // 3600
    minutes = (seconds % 3600) // 60
    
    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0 or len(parts) == 0:
        parts.append(f"{minutes}m")
    
    return " ".join(parts)


def render_sidebar():
    """Render the sidebar with generator status."""
    st.sidebar.markdown("## 🎮 Generators Status")
    st.sidebar.divider()
    
    # iCloud Generator Status
    icloud_status = get_generator_status(GeneratorType.ICLOUD)
    icloud_start_time = get_generator_start_time(GeneratorType.ICLOUD)
    
    with st.sidebar:
        col1, col2 = st.columns([3, 1])
        with col1:
            if icloud_status == GeneratorStatus.RUNNING:
                st.success("🟢 **iCloud Gen:** Running")
            else:
                st.error("🔴 **iCloud Gen:** Stopped")
        with col2:
            if icloud_start_time:
                elapsed = (datetime.now() - datetime.fromtimestamp(icloud_start_time)).total_seconds()
                st.caption(format_time_delta(int(elapsed)))
    
    # Steam Generator Status
    steam_status = get_generator_status(GeneratorType.STEAM)
    steam_start_time = get_generator_start_time(GeneratorType.STEAM)
    
    with st.sidebar:
        col1, col2 = st.columns([3, 1])
        with col1:
            if steam_status == GeneratorStatus.RUNNING:
                st.success("🟢 **Steam Gen:** Running")
            else:
                st.error("🔴 **Steam Gen:** Stopped")
        with col2:
            if steam_start_time:
                elapsed = (datetime.now() - datetime.fromtimestamp(steam_start_time)).total_seconds()
                st.caption(format_time_delta(int(elapsed)))
    
    st.sidebar.divider()
