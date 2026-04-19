import sqlite3
import sys
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict

import pandas as pd
import streamlit as st

# Add repository root to path so `ui.*` imports work when Streamlit runs this page directly.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ui.sidebar import render_sidebar
from ui.state_manager import GeneratorType, GeneratorStatus, get_generator_status, set_generator_status, set_generator_start_time
from database.db_utils import get_solver_stats
from utils.logger import get_custom_logger

# Initialize logger
logger = get_custom_logger()

# Configuration
DB_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\database\database.db"
STEAM_GENERATOR_SCRIPT = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\steam_generator\main.py"

# Session state keys - THESE WERE MISSING
STATE_RUNNING = "steam_running"
STATE_START_TIME = "steam_start_time"
STATE_PROCESS = "steam_process"
STATE_TARGET = "steam_target"


def start_generator():
    """Start the Steam account generator in a subprocess."""
    if get_generator_status(GeneratorType.STEAM) != GeneratorStatus.RUNNING:
        try:
            logger.info("🚀 Starting Steam Account Generator...")
            # Start the generator script as a subprocess
            process = subprocess.Popen(
                [sys.executable, STEAM_GENERATOR_SCRIPT],
                stdout=None,
                stderr=None,
                universal_newlines=True
            )
            st.session_state[STATE_PROCESS] = process
            st.session_state[STATE_RUNNING] = True
            st.session_state[STATE_START_TIME] = datetime.now()
            set_generator_status(GeneratorType.STEAM, GeneratorStatus.RUNNING)
            set_generator_start_time(GeneratorType.STEAM, datetime.now().timestamp())
            logger.success("✅ Steam Account Generator successfully started!")
            st.success("✅ Steam Account Generator started!")
        except Exception as e:
            logger.error(f"❌ Failed to start generator: {e}")
            st.error(f"❌ Failed to start generator: {e}")


def stop_generator():
    """Stop the running Steam account generator."""
    if STATE_PROCESS in st.session_state and st.session_state[STATE_PROCESS]:
        try:
            logger.warning("⏹️ Stopping Steam Account Generator...")
            st.session_state[STATE_PROCESS].terminate()
            # Wait for process to terminate
            st.session_state[STATE_PROCESS].wait(timeout=5)
            st.session_state[STATE_RUNNING] = False
            set_generator_status(GeneratorType.STEAM, GeneratorStatus.STOPPED)
            logger.success("✅ Steam Account Generator successfully stopped!")
            st.success("✅ Steam Account Generator stopped!")
        except subprocess.TimeoutExpired:
            logger.warning("⚠️ Generator did not terminate gracefully, forcing kill...")
            st.session_state[STATE_PROCESS].kill()
            st.session_state[STATE_RUNNING] = False
            set_generator_status(GeneratorType.STEAM, GeneratorStatus.STOPPED)
            logger.warning("⚠️ Generator forcefully terminated!")
            st.warning("⚠️ Generator forcefully terminated!")
        except Exception as e:
            logger.error(f"❌ Error stopping generator: {e}")
            st.error(f"❌ Error stopping generator: {e}")


def check_generator_status() -> bool:
    """Check if the generator process is still running."""
    if STATE_PROCESS in st.session_state and st.session_state[STATE_PROCESS]:
        return st.session_state[STATE_PROCESS].poll() is None
    return False


def get_steam_accounts_stats() -> Dict:
    """Fetch statistics about generated Steam accounts."""
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row

        query = """
            SELECT 
                COUNT(*) as total_accounts,
                SUM(CASE WHEN verified = 1 THEN 1 ELSE 0 END) as verified_accounts,
                SUM(CASE WHEN verified = 0 THEN 1 ELSE 0 END) as unverified_accounts,
                SUM(CASE WHEN guard_enabled = 1 THEN 1 ELSE 0 END) as guard_enabled_count,
                MIN(creation_date) as first_created,
                MAX(creation_date) as last_created
            FROM steam_accounts
        """

        cursor = conn.execute(query)
        result = cursor.fetchone()
        conn.close()

        if result:
            return dict(result)
        return {}
    except Exception as e:
        st.error(f"Database error: {e}")
        return {}


def get_accounts_last_hour() -> int:
    """Get count of accounts created in the last hour."""
    try:
        conn = sqlite3.connect(DB_FILE)
        one_hour_ago = (datetime.now() - timedelta(hours=1)).strftime('%Y-%m-%d %H:%M:%S')

        cursor = conn.execute("""
            SELECT COUNT(*) as count
            FROM steam_accounts
            WHERE creation_date >= ?
        """, (one_hour_ago,))

        result = cursor.fetchone()
        conn.close()

        return result[0] if result else 0
    except Exception as e:
        st.error(f"Error getting last hour accounts: {e}")
        return 0


def calculate_eta(current_total: int, target: int, rate_per_hour: float) -> str:
    """Calculate ETA to reach target based on current rate."""
    if rate_per_hour <= 0:
        return "N/A (no generation rate)"

    if current_total >= target:
        return "Target reached! 🎉"

    accounts_needed = target - current_total
    hours_needed = accounts_needed / rate_per_hour

    if hours_needed < 1:
        minutes = int(hours_needed * 60)
        return f"{minutes} minutes"
    elif hours_needed < 24:
        hours = int(hours_needed)
        minutes = int((hours_needed - hours) * 60)
        return f"{hours}h {minutes}m"
    else:
        days = int(hours_needed / 24)
        hours = int(hours_needed % 24)
        return f"{days}d {hours}h"


def get_recent_steam_accounts(limit: int = 10) -> pd.DataFrame:
    """Get recently created Steam accounts."""
    try:
        conn = sqlite3.connect(DB_FILE)

        query = """
            SELECT 
                username,
                email,
                CASE WHEN verified = 1 THEN '✅ Yes' ELSE '❌ No' END as verified,
                CASE WHEN guard_enabled = 1 THEN '✅ Yes' ELSE '❌ No' END as guard_enabled,
                creation_date
            FROM steam_accounts
            ORDER BY creation_date DESC
            LIMIT ?
        """

        df = pd.read_sql_query(query, conn, params=(limit,))
        conn.close()

        # Format date column
        if not df.empty:
            df['Creation Time'] = pd.to_datetime(df['creation_date']).dt.strftime('%Y-%m-%d %H:%M:%S')
            return df[['username', 'email', 'verified', 'guard_enabled', 'Creation Time']]

        return pd.DataFrame()
    except Exception as e:
        st.error(f"Error fetching recent accounts: {e}")
        return pd.DataFrame()


def get_generation_rate() -> Dict:
    """Calculate accounts generated per hour."""
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.execute("""
            SELECT 
                COUNT(*) as total_accounts,
                (julianday('now') - julianday(MIN(creation_date))) * 24 as hours_elapsed
            FROM steam_accounts
        """)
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


def get_solver_stats_table() -> pd.DataFrame:
    """Load solver stats ordered by ascending all_time_cost_per_success."""
    try:
        stats = get_solver_stats()
        if not stats:
            return pd.DataFrame()

        df = pd.DataFrame(stats)
        desired_columns = [
            'solver_name',
            'all_time_cost_per_success',
            'all_time_attempts',
            'all_time_successes',
            'all_time_success_rate_percent',
            'all_time_total_cost',
            'last_30d_attempts',
            'last_30d_successes',
            'last_30d_success_rate_percent',
            'last_30d_total_cost',
            'last_30d_cost_per_success',
            'updated_at',
        ]
        df = df[[column for column in desired_columns if column in df.columns]]

        if 'all_time_cost_per_success' in df.columns:
            df = df.sort_values(
                by='all_time_cost_per_success',
                ascending=True,
                na_position='last',
            )

        return df.reset_index(drop=True)
    except Exception as e:
        st.error(f"Error loading solver stats: {e}")
        return pd.DataFrame()


def main():
    """Main Streamlit application for Steam Generator monitoring."""
    # Render sidebar
    render_sidebar()
    
    # Initialize session state
    if STATE_RUNNING not in st.session_state:
        st.session_state[STATE_RUNNING] = False
    if STATE_START_TIME not in st.session_state:
        st.session_state[STATE_START_TIME] = None
    if STATE_TARGET not in st.session_state:
        st.session_state[STATE_TARGET] = 100

    # Sync status with shared state manager - only update if process state changed
    if check_generator_status():
        # Process is still running
        if not st.session_state[STATE_RUNNING]:
            # Update local state to match
            st.session_state[STATE_RUNNING] = True
    else:
        # Process is not running
        if st.session_state[STATE_RUNNING]:
            # Process died, update state
            st.session_state[STATE_RUNNING] = False
            set_generator_status(GeneratorType.STEAM, GeneratorStatus.STOPPED)
    
    # Settings panel moved to bottom
    
    # Main content
    st.title("Steam Account Generator")
    st.markdown("---")

    # Generator Control at the top
    st.header("Generator Control")

    control_col1, control_col2 = st.columns(2)

    with control_col1:
        if st.button("▶️ Start Generator", key="start_btn", disabled=st.session_state[STATE_RUNNING], width='stretch'):
            start_generator()
            st.rerun()

    with control_col2:
        if st.button("⏹️ Stop Generator", key="stop_btn", width='stretch'):
            stop_generator()
            st.rerun()

    st.markdown("---")

    # Main content tabs
    tab1, tab2 = st.tabs([
        "📊 Statistics",
        "🔄 Recent Accounts"
    ])

    # Tab 1: Statistics
    with tab1:
        st.header("Generation Statistics")

        stats = get_steam_accounts_stats()
        rate = get_generation_rate()
        last_hour_count = get_accounts_last_hour()

        if stats and stats.get('total_accounts', 0) > 0:
            # Top row metrics
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                total_accounts = stats.get('total_accounts', 0)
                st.metric(
                    "Total Steam Accounts",
                    f"{total_accounts:,}",
                    delta=f"{rate['rate']:.2f} /hour"
                )

            with col2:
                st.metric(
                    "Accounts (Last Hour)",
                    f"{last_hour_count:,}",
                    delta="Last 60 minutes"
                )

            with col3:
                verified = stats.get('verified_accounts', 0)
                total = stats.get('total_accounts', 0)
                verified_pct = (verified / total * 100) if total > 0 else 0
                st.metric("Verified Accounts", f"{verified:,}", delta=f"{verified_pct:.1f}%")

            with col4:
                guard = stats.get('guard_enabled_count', 0)
                guard_pct = (guard / total * 100) if total > 0 else 0
                st.metric("Guard Enabled", f"{guard_pct:.1f}%", delta=f"{guard:,} accounts")

            st.markdown("---")

            # ETA Box
            st.subheader("🎯 Target Progress")
            target_col1, target_col2, target_col3, target_col4 = st.columns([1.5, 1.5, 1.5, 1.2])

            with target_col1:
                progress = (total_accounts / st.session_state[STATE_TARGET]) * 100 if st.session_state[STATE_TARGET] > 0 else 0
                st.metric("Progress", f"{min(progress, 100):.1f}%")

            with target_col2:
                remaining = max(0, st.session_state[STATE_TARGET] - total_accounts)
                st.metric("Remaining", f"{remaining:,}")

            with target_col3:
                eta = calculate_eta(total_accounts, st.session_state[STATE_TARGET], rate['rate'])
                st.metric("ETA", eta)

            with target_col4:
                target = st.number_input(
                    "Target",
                    min_value=1,
                    max_value=1000000,
                    value=st.session_state[STATE_TARGET],
                    step=100,
                    help="Set your target number of Steam accounts"
                )
                st.session_state[STATE_TARGET] = target

            # Progress bar
            progress_value = min(total_accounts / st.session_state[STATE_TARGET], 1.0) if st.session_state[STATE_TARGET] > 0 else 0
            st.progress(progress_value)

        else:
            st.info("No Steam accounts generated yet. Start the generator to begin!")

        st.markdown("---")
        st.subheader("Solver Efficiency")
        solver_df = get_solver_stats_table()

        if not solver_df.empty:
            display_df = solver_df.copy()
            if 'all_time_cost_per_success' in display_df.columns:
                display_df['all_time_cost_per_success'] = display_df['all_time_cost_per_success'].apply(
                    lambda value: f"{value:.6f}" if pd.notna(value) else "N/A"
                )
            if 'last_30d_cost_per_success' in display_df.columns:
                display_df['last_30d_cost_per_success'] = display_df['last_30d_cost_per_success'].apply(
                    lambda value: f"{value:.6f}" if pd.notna(value) else "N/A"
                )

            if 'all_time_success_rate_percent' in display_df.columns:
                display_df['all_time_success_rate_percent'] = display_df['all_time_success_rate_percent'].apply(
                    lambda value: f"{value:.2f}%" if pd.notna(value) else "N/A"
                )
            if 'last_30d_success_rate_percent' in display_df.columns:
                display_df['last_30d_success_rate_percent'] = display_df['last_30d_success_rate_percent'].apply(
                    lambda value: f"{value:.2f}%" if pd.notna(value) else "N/A"
                )

            st.dataframe(display_df, width='stretch', hide_index=True)
        else:
            st.info("No solver attempts recorded yet.")

    # Tab 2: Recent Accounts
    with tab2:
        st.header("Recently Generated Accounts")

        limit = st.slider("Number of accounts to display", 5, 50, 10)

        accounts_df = get_recent_steam_accounts(limit)
        if not accounts_df.empty:
            st.dataframe(accounts_df, width='stretch', hide_index=True)
        else:
            st.info("No Steam accounts generated yet.")


if __name__ == "__main__":
    st.set_page_config(
        page_title="Steam Account Generator",
        page_icon="🎮",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    main()
