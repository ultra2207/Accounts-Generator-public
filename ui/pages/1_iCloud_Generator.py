"""
Streamlit UI for iCloud HideMyEmail Generator.

This UI provides real-time monitoring of HideMyEmail generation progress
across multiple iCloud accounts with a 740-email cap per account.
"""

import sqlite3
import sys
import threading
import time as time_module
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import pandas as pd
import streamlit as st

# Add paths for imports
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\ui")

from icloud_generator.hidemyemail_generator.main import MultiThreadedGenerator
from sidebar import render_sidebar
from state_manager import GeneratorType, GeneratorStatus, get_generator_status, set_generator_status, get_generator_start_time, set_generator_start_time
from utils.logger import get_custom_logger

# Initialize logger
logger = get_custom_logger()

# Configuration
DB_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\database\database.db"
MAX_EMAILS_PER_ACCOUNT = 740
EMAILS_PER_GENERATION = 5
GENERATION_INTERVAL_MINUTES = 30

# Session state keys (local to this page)
STATE_GENERATOR = "icloud_generator"
STATE_GENERATOR_THREAD = "icloud_generator_thread"
STATE_LAST_COUNT = "icloud_last_count"
STATE_LAST_UPDATE = "icloud_last_update"


def get_account_stats() -> List[Dict]:
    """Fetch current stats for all iCloud accounts with cookies."""
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        cursor = conn.execute('''
            SELECT mail_id, num_hidemyemail_mails 
            FROM icloud_mails 
            WHERE cookie IS NOT NULL AND cookie != ''
            ORDER BY num_hidemyemail_mails DESC
        ''')
        accounts = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return accounts
    except Exception as e:
        st.error(f"Database error: {e}")
        return []


def get_hidemyemail_count_by_state(icloud_mail: str) -> Tuple[int, int, int]:
    """
    Get counts of hidemyemail mails by state for an account.
    Returns (active_count, inactive_count, deleted_count)
    """
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.execute('''
            SELECT state, COUNT(*) as count
            FROM hidemyemail_mails
            WHERE icloud_mail = ?
            GROUP BY state
        ''', (icloud_mail,))
        counts = {"active": 0, "inactive": 0, "deleted": 0}
        for row in cursor.fetchall():
            state, count = row
            counts[state] = count
        conn.close()
        return counts["active"], counts["inactive"], counts["deleted"]
    except Exception as e:
        st.error(f"Error fetching state counts: {e}")
        return 0, 0, 0


def get_last_generation_time(icloud_mail: str) -> datetime:
    """Get the timestamp of the last generated email for an account."""
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.execute('''
            SELECT created_at 
            FROM hidemyemail_mails 
            WHERE icloud_mail = ? 
            ORDER BY created_at DESC 
            LIMIT 1
        ''', (icloud_mail,))
        result = cursor.fetchone()
        conn.close()
        if result and result[0]:
            return datetime.fromisoformat(result[0])
        return None
    except Exception:
        return None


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


def calculate_time_to_next_generation(account_email: str) -> Tuple[str, int]:
    """Calculate time remaining until next generation for an account."""
    last_gen = get_last_generation_time(account_email)
    
    if not last_gen:
        return "Ready", 0
    
    next_gen = last_gen + timedelta(minutes=GENERATION_INTERVAL_MINUTES)
    now = datetime.now()
    
    if now >= next_gen:
        return "Ready", 0
    
    remaining_seconds = int((next_gen - now).total_seconds())
    return format_time_delta(remaining_seconds), remaining_seconds


def calculate_eta_to_target(current_total: int, target: int, active_accounts: int) -> Dict:
    """Calculate ETA to reach a target number of emails."""
    if target <= current_total:
        return {
            "eta": "Already achieved",
            "eta_seconds": 0,
            "generations_needed": 0,
            "emails_to_delete": 0,
            "warning": None
        }
    
    emails_needed = target - current_total
    total_capacity = active_accounts * MAX_EMAILS_PER_ACCOUNT
    
    # Calculate if deletion is needed
    emails_to_delete = max(0, target - total_capacity)
    
    # Calculate generations needed (5 emails per account per 30 mins)
    emails_per_generation_cycle = active_accounts * EMAILS_PER_GENERATION
    generations_needed = (emails_needed + emails_per_generation_cycle - 1) // emails_per_generation_cycle
    
    eta_minutes = generations_needed * GENERATION_INTERVAL_MINUTES
    eta_seconds = eta_minutes * 60
    
    warning = None
    if emails_to_delete > 0:
        warning = f"⚠️ Target exceeds capacity. {emails_to_delete:,} old emails will be deleted."
    
    return {
        "eta": format_time_delta(eta_seconds),
        "eta_seconds": eta_seconds,
        "generations_needed": generations_needed,
        "emails_to_delete": emails_to_delete,
        "warning": warning,
        "eta_datetime": datetime.now() + timedelta(seconds=eta_seconds)
    }


def calculate_time_to_fill_account(current_count: int) -> Dict:
    """Calculate time to fill a single account to 740."""
    if current_count >= MAX_EMAILS_PER_ACCOUNT:
        return {"eta": "Complete", "eta_seconds": 0}
    
    emails_needed = MAX_EMAILS_PER_ACCOUNT - current_count
    generations_needed = (emails_needed + EMAILS_PER_GENERATION - 1) // EMAILS_PER_GENERATION
    eta_minutes = generations_needed * GENERATION_INTERVAL_MINUTES
    eta_seconds = eta_minutes * 60
    
    return {
        "eta": format_time_delta(eta_seconds),
        "eta_seconds": eta_seconds,
        "eta_datetime": datetime.now() + timedelta(seconds=eta_seconds)
    }


def calculate_progress_metrics(accounts: List[Dict]) -> Dict:
    """Calculate overall progress metrics."""
    total_capacity = len(accounts) * MAX_EMAILS_PER_ACCOUNT
    total_generated = sum(acc["num_hidemyemail_mails"] for acc in accounts)
    overall_percentage = (total_generated / total_capacity * 100) if total_capacity > 0 else 0
    
    accounts_at_limit = sum(1 for acc in accounts if acc["num_hidemyemail_mails"] >= MAX_EMAILS_PER_ACCOUNT)
    accounts_not_at_limit = len(accounts) - accounts_at_limit
    
    return {
        "total_capacity": total_capacity,
        "total_generated": total_generated,
        "overall_percentage": overall_percentage,
        "accounts_at_limit": accounts_at_limit,
        "accounts_not_at_limit": accounts_not_at_limit,
    }


def initialize_session_state():
    """Initialize Streamlit session state variables."""
    if STATE_GENERATOR not in st.session_state:
        st.session_state[STATE_GENERATOR] = None
    if STATE_LAST_COUNT not in st.session_state:
        st.session_state[STATE_LAST_COUNT] = {}
    if STATE_LAST_UPDATE not in st.session_state:
        st.session_state[STATE_LAST_UPDATE] = None
    if STATE_GENERATOR_THREAD not in st.session_state:
        st.session_state[STATE_GENERATOR_THREAD] = None
    if "refresh_interval" not in st.session_state:
        st.session_state["refresh_interval"] = 10
    if "show_settings" not in st.session_state:
        st.session_state["show_settings"] = False


def create_accounts_dataframe(accounts: List[Dict]) -> pd.DataFrame:
    """Create a DataFrame for accounts display."""
    data = []
    
    # Get running threads status if generator is active
    thread_status = {}
    is_running = get_generator_status(GeneratorType.ICLOUD) == GeneratorStatus.RUNNING
    if st.session_state.get(STATE_GENERATOR) and is_running:
        try:
            generator = st.session_state[STATE_GENERATOR]
            for thread in generator.threads:
                if thread.is_alive():
                    thread_status[thread.icloud_mail] = thread.current_status
        except Exception:
            pass
    
    for account in accounts:
        email = account["mail_id"]
        count = account["num_hidemyemail_mails"]
        remaining = MAX_EMAILS_PER_ACCOUNT - count
        percentage = (count / MAX_EMAILS_PER_ACCOUNT) * 100
        
        active, inactive, deleted = get_hidemyemail_count_by_state(email)
        fill_eta = calculate_time_to_fill_account(count)
        
        # Get next gen time - use thread status if available, otherwise calculate
        if email in thread_status:
            # Extract just the time part from status like "Waiting - 24m 30s left (10/740)"
            status_text = thread_status[email]
            if " - " in status_text and " left " in status_text:
                time_part = status_text.split(" - ")[1].split(" left ")[0]
                time_to_next = time_part
            else:
                time_to_next = "Generating..."
        else:
            time_to_next, _ = calculate_time_to_next_generation(email)
        
        # Determine status
        if percentage >= 100:
            status = "✅ Complete"
        elif percentage >= 80:
            status = "⚠️ Almost Full"
        else:
            status = "📧 Active"
        
        data.append({
            "Email": email,
            "Status": status,
            "Generated": f"{count}/{MAX_EMAILS_PER_ACCOUNT}",
            "Progress %": f"{percentage:.1f}%",
            "Remaining": remaining,
            "Active": active,
            "Inactive": inactive,
            "Deleted": deleted,
            "Next Gen": time_to_next,
            "Fill ETA": fill_eta["eta"]
        })
    
    return pd.DataFrame(data)


def start_generator_thread():
    """Start the generator in a separate daemon thread for non-blocking execution."""
    if st.session_state[STATE_GENERATOR] is None:
        st.session_state[STATE_GENERATOR] = MultiThreadedGenerator()
    
    # Get the generator instance before starting the thread
    generator_instance = st.session_state[STATE_GENERATOR]
    
    if st.session_state[STATE_GENERATOR_THREAD] is None or not st.session_state[STATE_GENERATOR_THREAD].is_alive():
        logger.info("🚀 Starting iCloud HideMyEmail Generator...")
        thread = threading.Thread(
            target=generator_instance.start,
            daemon=True,
            name="iCloudGeneratorThread"
        )
        thread.start()
        st.session_state[STATE_GENERATOR_THREAD] = thread
        set_generator_start_time(GeneratorType.ICLOUD, datetime.now().timestamp())
        logger.success("✅ iCloud HideMyEmail Generator successfully started!")


def stop_generator_thread():
    """Stop the generator thread."""
    logger.warning("⏹️ Stopping iCloud HideMyEmail Generator...")
    if st.session_state[STATE_GENERATOR]:
        try:
            for thread in st.session_state[STATE_GENERATOR].threads:
                thread.stop()
        except Exception as e:
            logger.trace(f"Exception during generator shutdown: {e}")
    st.session_state[STATE_GENERATOR] = None
    st.session_state[STATE_GENERATOR_THREAD] = None
    logger.success("✅ iCloud HideMyEmail Generator successfully stopped!")


def render_icloud_generator():
    """Render the iCloud generator control and monitoring page."""
    # Initialize variables
    is_running = get_generator_status(GeneratorType.ICLOUD) == GeneratorStatus.RUNNING
    start_time = get_generator_start_time(GeneratorType.ICLOUD)
    
    st.divider()
    
    # Settings panel
    if st.session_state.get("show_settings", False):
        st.subheader("⚙️ Settings")
        
        settings_col1, settings_col2 = st.columns(2)
        
        with settings_col1:
            st.subheader("🔄 Display Settings")
            refresh_interval = st.slider(
                "Dashboard refresh interval (seconds)",
                min_value=1,
                max_value=60,
                value=st.session_state.get("refresh_interval", 10),
                help="How often to refresh the dashboard display",
                key="refresh_slider"
            )
            
            if refresh_interval != st.session_state.get("refresh_interval", 10):
                st.session_state["refresh_interval"] = refresh_interval
                st.success(f"✅ Refresh interval updated: {refresh_interval} seconds")
        
        with settings_col2:
            st.subheader("⚠️ Actions")
            
            if st.button("🔄 Reset Generator", type="secondary", key="reset_btn"):
                if is_running:
                    stop_generator_thread()
                set_generator_status(GeneratorType.ICLOUD, GeneratorStatus.STOPPED)
                set_generator_start_time(GeneratorType.ICLOUD, None)
                st.success("✅ Generator reset successfully")
                st.rerun()
            
            if st.button("🗑️ Clear Session", type="secondary", key="clear_btn"):
                for key in list(st.session_state.keys()):
                    if key not in ["show_settings", "refresh_interval"]:
                        del st.session_state[key]
                st.success("✅ Session cleared")
                st.rerun()
        
        st.divider()
    
    st.title("📧 iCloud HideMyEmail Generator")
    st.markdown("Generate and manage HideMyEmail addresses across multiple iCloud accounts")
    
    # Control section
    st.subheader("🎮 Generator Control")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        if st.button(
            "▶️ Start Generator" if not is_running else "⏸️ Generator Running",
            disabled=is_running,
            key="start_btn"
        ):
            set_generator_status(GeneratorType.ICLOUD, GeneratorStatus.RUNNING)
            start_generator_thread()
            st.success("✅ Generator started successfully!")
            st.rerun()
    
    with col2:
        if st.button(
            "⏹️ Stop Generator",
            disabled=not is_running,
            key="stop_btn"
        ):
            stop_generator_thread()
            set_generator_status(GeneratorType.ICLOUD, GeneratorStatus.STOPPED)
            set_generator_start_time(GeneratorType.ICLOUD, None)
            st.info("ℹ️ Generator stopped.")
            st.rerun()
    
    with col3:
        if start_time:
            elapsed = (datetime.now() - datetime.fromtimestamp(start_time)).total_seconds()
            st.metric("Running For", format_time_delta(int(elapsed)))
        else:
            st.metric("Status", "⏹️ Stopped")
    
    with col4:
        # Thread status
        if st.session_state[STATE_GENERATOR_THREAD] and st.session_state[STATE_GENERATOR_THREAD].is_alive():
            st.metric("Thread Status", "🟢 Active")
        else:
            st.metric("Thread Status", "🔴 Inactive")
    
    with col5:
        if st.button("⚙️", key="settings_btn_main", width='stretch', help="Settings"):
            st.session_state["show_settings"] = not st.session_state.get("show_settings", False)
            st.rerun()
    
    st.divider()
    
    # Fetch data
    accounts = get_account_stats()
    
    if not accounts:
        st.warning("⚠️ No iCloud accounts with cookies found. Please add cookies first.")
        return
    
    metrics = calculate_progress_metrics(accounts)
    
    # Create layout with target calculator on top right
    col_main, col_calc = st.columns([2, 1])
    
    with col_main:
        st.subheader("📊 Statistics")
        
        # Overall metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Generated", f"{metrics['total_generated']:,}")
        
        with col2:
            st.metric("Total Capacity", f"{metrics['total_capacity']:,}")
        
        with col3:
            st.metric("Accounts at Limit", metrics['accounts_at_limit'])
        
        with col4:
            st.metric("Active Accounts", metrics['accounts_not_at_limit'])
        
        # Overall progress
        st.progress(
            min(metrics["overall_percentage"] / 100, 1.0),
            text=f"Overall Progress: {metrics['total_generated']:,} / {metrics['total_capacity']:,} ({metrics['overall_percentage']:.1f}%)"
        )
    
    with col_calc:
        # Target calculator mini widget
        st.subheader("🎯 Target Calculator")
        target = st.number_input(
            "Target emails",
            min_value=0,
            max_value=1000000,
            value=250,
            step=50,
            key="target_input"
        )
        
        eta_data = calculate_eta_to_target(
            metrics['total_generated'],
            target,
            metrics['accounts_not_at_limit']
        )
        
        st.metric("ETA", eta_data['eta'])
        st.caption(f"Generations: {eta_data['generations_needed']}")
    
    st.divider()
    
    # Account table
    st.subheader("📋 Account Status")
    
    df = create_accounts_dataframe(accounts)
    
    # Display dataframe with custom styling
    st.dataframe(
        df,
        width="stretch",
        hide_index=True,
        column_config={
            "Email": st.column_config.TextColumn("Email Address", width="medium"),
            "Status": st.column_config.TextColumn("Status", width="small"),
            "Generated": st.column_config.TextColumn("Generated", width="small"),
            "Progress %": st.column_config.TextColumn("Progress", width="small"),
            "Remaining": st.column_config.NumberColumn("Remaining", width="small"),
            "Active": st.column_config.NumberColumn("Active", width="small"),
            "Inactive": st.column_config.NumberColumn("Inactive", width="small"),
            "Deleted": st.column_config.NumberColumn("Deleted", width="small"),
            "Next Gen": st.column_config.TextColumn("Next Gen", width="small"),
            "Fill ETA": st.column_config.TextColumn("Fill ETA", width="small"),
        }
    )


def render_settings():
    """Render the settings page."""
    st.title("⚙️ Settings")
    st.markdown("Configure application behavior and preferences")
    
    st.divider()
    
    # Auto-refresh settings
    st.subheader("🔄 Display Settings")
    
    refresh_interval = st.slider(
        "Dashboard refresh interval (seconds)",
        min_value=1,
        max_value=60,
        value=st.session_state.get("refresh_interval", 10),
        help="How often to refresh the dashboard display",
        key="refresh_slider"
    )
    
    # Auto-save on change
    if refresh_interval != st.session_state.get("refresh_interval", 10):
        st.session_state["refresh_interval"] = refresh_interval
        st.success(f"✅ Refresh interval updated: {refresh_interval} seconds")
    
    st.divider()
    
    # Danger zone
    st.subheader("⚠️ Danger Zone")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🔄 Reset Generator", type="secondary"):
            is_running = get_generator_status(GeneratorType.ICLOUD) == GeneratorStatus.RUNNING
            if is_running:
                stop_generator_thread()
            set_generator_status(GeneratorType.ICLOUD, GeneratorStatus.STOPPED)
            set_generator_start_time(GeneratorType.ICLOUD, None)
            st.success("✅ Generator reset successfully")
            st.rerun()
    
    with col2:
        if st.button("🗑️ Clear Session", type="secondary"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.success("✅ Session cleared")
            st.rerun()


def main():
    """Main application entry point."""
    # Render sidebar
    render_sidebar()
    
    initialize_session_state()
    
    # Custom CSS for sidebar styling
    st.markdown("""
        <style>
        /* Style radio buttons to look like tabs */
        div[role="radiogroup"] label {
            background-color: transparent;
            padding: 0.5rem 1rem;
            border-radius: 0.5rem;
            transition: background-color 0.2s ease;
        }
        
        div[role="radiogroup"] label:hover {
            background-color: rgba(255, 255, 255, 0.05);
        }
        
        div[role="radiogroup"] label[data-checked="true"] {
            background-color: rgba(255, 75, 75, 0.2);
            font-weight: 600;
        }
        </style>
    """, unsafe_allow_html=True)
    
    # Always render the iCloud generator
    render_icloud_generator()
    
    # Auto-refresh logic
    is_running = get_generator_status(GeneratorType.ICLOUD) == GeneratorStatus.RUNNING
    if is_running:
        refresh_interval = st.session_state.get("refresh_interval", 10)
        time_module.sleep(refresh_interval)
        st.rerun()


# Main entry point for the page
if __name__ == "__main__":
    st.set_page_config(
        page_title="Accounts Generator",
        page_icon="🎯",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    main()
