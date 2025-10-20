"""
Streamlit UI for Steam Account Generator.

This UI provides real-time monitoring and control of the Steam account generation process,
showing progress, statistics, and logs.
"""

import sqlite3
import sys
import subprocess
from datetime import datetime
from typing import Dict
from pathlib import Path

import pandas as pd
import streamlit as st

# Add root path to sys.path for imports
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")

# Configuration
DB_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\database\database.db"
STEAM_GENERATOR_SCRIPT = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\steam_generator\main.py"
LOG_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\steam_generator.log"

# Session state keys
STATE_PROCESS = "steam_process"
STATE_RUNNING = "steam_running"
STATE_START_TIME = "steam_start_time"
STATE_LAST_LOG_READ = "steam_last_log_read"


def start_generator():
    """Start the Steam account generator in a subprocess."""
    if STATE_RUNNING not in st.session_state or not st.session_state[STATE_RUNNING]:
        try:
            # Start the generator script as a subprocess
            process = subprocess.Popen(
                [sys.executable, STEAM_GENERATOR_SCRIPT],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            st.session_state[STATE_PROCESS] = process
            st.session_state[STATE_RUNNING] = True
            st.session_state[STATE_START_TIME] = datetime.now()
            st.success("✅ Steam Account Generator started!")
        except Exception as e:
            st.error(f"❌ Failed to start generator: {e}")


def stop_generator():
    """Stop the running Steam account generator."""
    if STATE_PROCESS in st.session_state and st.session_state[STATE_PROCESS]:
        try:
            st.session_state[STATE_PROCESS].terminate()
            # Wait for process to terminate
            st.session_state[STATE_PROCESS].wait(timeout=5)
            st.session_state[STATE_RUNNING] = False
            st.success("✅ Steam Account Generator stopped!")
        except subprocess.TimeoutExpired:
            st.session_state[STATE_PROCESS].kill()
            st.session_state[STATE_RUNNING] = False
            st.warning("⚠️ Generator forcefully terminated!")
        except Exception as e:
            st.error(f"❌ Error stopping generator: {e}")


def check_generator_status() -> bool:
    """Check if the generator process is still running."""
    if STATE_PROCESS in st.session_state and st.session_state[STATE_PROCESS]:
        return st.session_state[STATE_PROCESS].poll() is None
    return False


def get_steam_accounts_stats() -> pd.DataFrame:
    """Fetch statistics about generated Steam accounts."""
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        
        query = '''
            SELECT 
                COUNT(*) as total_accounts,
                SUM(CASE WHEN verified = 1 THEN 1 ELSE 0 END) as verified_accounts,
                SUM(CASE WHEN verified = 0 THEN 1 ELSE 0 END) as unverified_accounts,
                SUM(CASE WHEN guard_enabled = 1 THEN 1 ELSE 0 END) as guard_enabled_count,
                MIN(creation_date) as first_created,
                MAX(creation_date) as last_created
            FROM steam_accounts
        '''
        
        cursor = conn.execute(query)
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return dict(result)
        return {}
    except Exception as e:
        st.error(f"Database error: {e}")
        return {}


def get_steam_accounts_by_status() -> pd.DataFrame:
    """Get Steam accounts grouped by verification status."""
    try:
        conn = sqlite3.connect(DB_FILE)
        
        query = '''
            SELECT 
                verified,
                COUNT(*) as count,
                MIN(creation_date) as oldest,
                MAX(creation_date) as newest
            FROM steam_accounts
            GROUP BY verified
        '''
        
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        # Rename columns
        df['Status'] = df['verified'].apply(lambda x: '✅ Verified' if x else '⏳ Unverified')
        df['Count'] = df['count']
        df['Oldest'] = pd.to_datetime(df['oldest']).dt.strftime('%Y-%m-%d %H:%M:%S')
        df['Newest'] = pd.to_datetime(df['newest']).dt.strftime('%Y-%m-%d %H:%M:%S')
        
        return df[['Status', 'Count', 'Oldest', 'Newest']]
    except Exception as e:
        st.error(f"Error fetching accounts by status: {e}")
        return pd.DataFrame()


def get_recent_steam_accounts(limit: int = 10) -> pd.DataFrame:
    """Get recently created Steam accounts."""
    try:
        conn = sqlite3.connect(DB_FILE)
        
        query = '''
            SELECT 
                username,
                email,
                CASE WHEN verified = 1 THEN '✅ Yes' ELSE '❌ No' END as verified,
                CASE WHEN guard_enabled = 1 THEN '✅ Yes' ELSE '❌ No' END as guard_enabled,
                creation_date
            FROM steam_accounts
            ORDER BY creation_date DESC
            LIMIT ?
        '''
        
        df = pd.read_sql_query(query, conn, params=(limit,))
        conn.close()
        
        # Format date column
        df['Creation Time'] = pd.to_datetime(df['creation_date']).dt.strftime('%Y-%m-%d %H:%M:%S')
        
        return df[['username', 'email', 'verified', 'guard_enabled', 'Creation Time']]
    except Exception as e:
        st.error(f"Error fetching recent accounts: {e}")
        return pd.DataFrame()


def get_icloud_accounts_status() -> pd.DataFrame:
    """Get status of iCloud accounts and available emails."""
    try:
        conn = sqlite3.connect(DB_FILE)
        
        query = '''
            SELECT 
                mail_id,
                num_hidemyemail_mails,
                CASE 
                    WHEN num_hidemyemail_mails > 500 THEN '✅ Plenty'
                    WHEN num_hidemyemail_mails > 100 THEN '🟡 Medium'
                    WHEN num_hidemyemail_mails > 0 THEN '🟠 Low'
                    ELSE '❌ None'
                END as availability
            FROM icloud_mails
            ORDER BY num_hidemyemail_mails DESC
        '''
        
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        # Rename columns
        df.columns = ['iCloud Account', 'Available Emails', 'Status']
        
        return df
    except Exception as e:
        st.error(f"Error fetching iCloud accounts: {e}")
        return pd.DataFrame()


def read_log_file(last_lines: int = 50) -> str:
    """Read the last N lines from the generator log file."""
    try:
        if not Path(LOG_FILE).exists():
            return "Log file not found. Generator hasn't been started yet."
        
        with open(LOG_FILE, 'r') as f:
            lines = f.readlines()
            return ''.join(lines[-last_lines:])
    except Exception as e:
        return f"Error reading log: {e}"


def get_generation_rate() -> Dict:
    """Calculate accounts generated per hour."""
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.execute('''
            SELECT 
                COUNT(*) as total_accounts,
                (julianday('now') - julianday(MIN(creation_date))) * 24 as hours_elapsed
            FROM steam_accounts
        ''')
        result = cursor.fetchone()
        conn.close()
        
        if result and result[1] and result[1] > 0:
            rate = result[0] / result[1]
        else:
            rate = 0
        
        return {
            'total': result[0] if result else 0,
            'rate': rate,
            'hours': result[1] if result else 0
        }
    except Exception as e:
        st.error(f"Error calculating generation rate: {e}")
        return {'total': 0, 'rate': 0, 'hours': 0}


def main():
    """Main Streamlit application for Steam Generator monitoring."""
    st.set_page_config(
        page_title="Steam Account Generator",
        page_icon="🎮",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    st.title("🎮 Steam Account Generator")
    st.markdown("---")
    
    # Initialize session state
    if STATE_RUNNING not in st.session_state:
        st.session_state[STATE_RUNNING] = False
    if STATE_START_TIME not in st.session_state:
        st.session_state[STATE_START_TIME] = None
    
    # Sidebar controls
    with st.sidebar:
        st.header("⚙️ Control Panel")
        
        # Status indicator
        if check_generator_status():
            st.success("✅ Generator is RUNNING")
        else:
            st.session_state[STATE_RUNNING] = False
            st.info("⏸️ Generator is STOPPED")
        
        # Control buttons
        col1, col2 = st.columns(2)
        with col1:
            if st.button("▶️ Start Generator", use_container_width=True):
                start_generator()
                st.rerun()
        
        with col2:
            if st.button("⏹️ Stop Generator", use_container_width=True):
                stop_generator()
                st.rerun()
        
        st.markdown("---")
        
        # Configuration
        st.header("📋 Configuration")
        st.info(f"""
        **Database:** {DB_FILE}
        **Script:** {STEAM_GENERATOR_SCRIPT}
        **Log File:** {LOG_FILE}
        """)
    
    # Main content tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Statistics",
        "📧 iCloud Status",
        "🔄 Recent Accounts",
        "📝 Logs",
        "ℹ️ Information"
    ])
    
    # Tab 1: Statistics
    with tab1:
        st.header("Generation Statistics")
        
        stats = get_steam_accounts_stats()
        rate = get_generation_rate()
        
        if stats:
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric(
                    "Total Accounts",
                    f"{stats.get('total_accounts', 0):,}",
                    delta=f"{rate['rate']:.2f} /hour"
                )
            
            with col2:
                verified = stats.get('verified_accounts', 0)
                total = stats.get('total_accounts', 0)
                pct = (verified / total * 100) if total > 0 else 0
                st.metric("Verified Accounts", f"{verified:,}", delta=f"{pct:.1f}%")
            
            with col3:
                unverified = stats.get('unverified_accounts', 0)
                st.metric("Unverified Accounts", f"{unverified:,}")
            
            with col4:
                guard = stats.get('guard_enabled_count', 0)
                st.metric("Guard Enabled", f"{guard:,}")
            
            st.markdown("---")
            
            # Accounts by status
            st.subheader("Accounts by Verification Status")
            status_df = get_steam_accounts_by_status()
            if not status_df.empty:
                st.dataframe(status_df, use_container_width=True, hide_index=True)
        else:
            st.info("No Steam accounts generated yet. Start the generator to begin!")
    
    # Tab 2: iCloud Status
    with tab2:
        st.header("iCloud Accounts Status")
        
        icloud_df = get_icloud_accounts_status()
        if not icloud_df.empty:
            # Display as styled dataframe
            st.dataframe(icloud_df, use_container_width=True, hide_index=True)
            
            # Summary
            st.markdown("---")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                total_emails = icloud_df['Available Emails'].sum()
                st.metric("Total Available Emails", f"{total_emails:,}")
            
            with col2:
                active_accounts = len(icloud_df[icloud_df['Available Emails'] > 0])
                st.metric("Active Accounts", active_accounts)
            
            with col3:
                inactive_accounts = len(icloud_df[icloud_df['Available Emails'] == 0])
                st.metric("Inactive Accounts", inactive_accounts)
        else:
            st.warning("No iCloud accounts found. Please configure iCloud accounts first.")
    
    # Tab 3: Recent Accounts
    with tab3:
        st.header("Recently Generated Accounts")
        
        limit = st.slider("Number of accounts to display", 5, 50, 10)
        
        accounts_df = get_recent_steam_accounts(limit)
        if not accounts_df.empty:
            st.dataframe(accounts_df, use_container_width=True, hide_index=True)
        else:
            st.info("No Steam accounts generated yet.")
    
    # Tab 4: Logs
    with tab4:
        st.header("Generator Logs")
        
        col1, col2 = st.columns([3, 1])
        with col1:
            log_lines = st.slider("Number of log lines to display", 10, 200, 50)
        with col2:
            if st.button("🔄 Refresh"):
                st.rerun()
        
        # Display logs in a code block
        logs = read_log_file(log_lines)
        st.code(logs, language="log")
    
    # Tab 5: Information
    with tab5:
        st.header("ℹ️ Information & Documentation")
        
        st.subheader("How it works")
        st.markdown("""
        ### Steam Account Generator
        
        The Steam Account Generator is a multithreaded application that automatically creates Steam accounts
        using HideMyEmail addresses from your iCloud accounts.
        
        **Key Features:**
        - 🚀 **Multithreaded Generation**: Spawn multiple generation threads for each iCloud account
        - 📧 **HideMyEmail Integration**: Uses HideMyEmail for unique email addresses
        - 🔄 **Automatic Retry**: Handles solver service downtime with automatic retry
        - ⏸️ **Intelligent Waiting**: Waits for new emails if none are available
        - 📊 **Real-time Monitoring**: Track progress through this dashboard
        
        **Requirements:**
        1. iCloud accounts configured with HideMyEmail enabled
        2. iCloud Generator running to generate HideMyEmail addresses
        3. Valid hCaptcha solver credentials
        4. Internet connection with proxy support (optional)
        
        **Status Indicators:**
        - ✅ Green = All systems operational
        - 🟡 Yellow = Minor issues, generator still running
        - ❌ Red = Critical issues, manual intervention may be needed
        """)
        
        st.markdown("---")
        
        st.subheader("Troubleshooting")
        st.markdown("""
        **Generator not starting?**
        - Check that the script path is correct
        - Ensure Python and all dependencies are installed
        - Check logs for error messages
        
        **No emails available?**
        - Make sure the iCloud Generator is running
        - Check that iCloud accounts have HideMyEmail enabled
        - Verify database connectivity
        
        **hCaptcha solver errors?**
        - Check your solver credentials in the main.py
        - Verify your account has sufficient balance
        - Generator will automatically retry after 5 minutes
        
        **Accounts not being created?**
        - Check Steam API availability
        - Verify proxy credentials if using proxy
        - Review logs for detailed error messages
        """)


if __name__ == "__main__":
    main()
