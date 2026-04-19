import random
import time
import sqlite3
import asyncio
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup
import sys
import requests
from pathlib import Path
from rich.console import Console
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn, TimeElapsedColumn, TimeRemainingColumn
import yaml
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")
from utils.utils import (
    get_new_session_and_proxy, get_headers, generate_random_account_name,
    generate_random_password, get_headers_ap,
    check_account_name_availability, check_password_availability
)
from utils.icloud_email_utils import icloud_verify_email_url
from fake_useragent import UserAgent
from database.db_utils import (
    create_solver_tracking_tables,
    create_steam_account_database,
    record_solver_attempt,
    update_email_used_status,
    update_email_verification_status,
    insert_steam_account,
    get_active_icloud_accounts_with_emails
)
from utils.logger import get_custom_logger
import utils.farm_region_updater as farm_region_updater
from guard.main import apply_steamguard_all

logger = get_custom_logger()
console = Console()

# Database file path
DB_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\database\database.db"

# Log file path
LOG_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\utils\logs\consolidated_logs\app.log"

# Configuration
SOLVER_DOWN_RETRY_INTERVAL = 300  # 5 minutes
NO_EMAIL_CHECK_INTERVAL = 10  # Check for emails every 10 seconds
MAX_RETRIES = 3

# OnyxSolver configuration
ONYX_BASE_URL = "https://onyxsolver.io"
ONYX_API_KEY = "onyx_ada025903cb44b5093b1154b7e94c4a7"
STEAM_HCAPTCHA_SITEKEY = "e18a349a-46c2-46a0-87a8-74be79345c92"
ONYX_POLL_INTERVAL_SECONDS = 3
ONYX_TASK_TIMEOUT_SECONDS = 180
_onyx_balance_logged = False

ROOT_DIR = Path(__file__).resolve().parents[1]
CONFIG_FILE = ROOT_DIR / "config.yaml"


def _load_config():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as file:
            loaded = yaml.safe_load(file) or {}
            return loaded if isinstance(loaded, dict) else {}
    except FileNotFoundError:
        return {}
    except Exception as e:
        logger.warning(f"Failed to read {CONFIG_FILE}: {e}")
        return {}


CONFIG = _load_config()
CAPTCHA_CONFIG = CONFIG.get("captcha_solver", {}) if isinstance(CONFIG, dict) else {}

MYDISCT_BASE_URL = "https://solver-api.mydisct.com"
MYDISCT_API_KEY = str(CAPTCHA_CONFIG.get("mydisct", {}).get("api_key", "")).strip()
ONYX_API_KEY = str(CAPTCHA_CONFIG.get("onyx", {}).get("api_key", ONYX_API_KEY)).strip()
MYDISCT_CAPTCHA_TYPE = "HCAPTCHA_ENTERPRISE_TOKEN"
MYDISCT_POLL_INTERVAL_SECONDS = 5
MYDISCT_TASK_TIMEOUT_SECONDS = 180

# Prefer the configured solver; default to MyDisct.
CAPTCHA_MODE = str(CAPTCHA_CONFIG.get("active", "mydisct")).strip().lower()


def _extract_cookie_str(response):
    """Build a Steam cookie string from a transport response."""
    cookies = getattr(response, "cookies", None)
    if cookies:
        if hasattr(cookies, "get_dict"):
            cookie_dict = cookies.get_dict()
        elif isinstance(cookies, dict):
            cookie_dict = cookies
        elif isinstance(cookies, (list, tuple)):
            cookie_dict = {}
            for cookie in cookies:
                if isinstance(cookie, dict):
                    name = cookie.get("name") or cookie.get("key")
                    value = cookie.get("value")
                elif isinstance(cookie, (list, tuple)) and len(cookie) >= 2:
                    name, value = cookie[0], cookie[1]
                else:
                    name = getattr(cookie, "name", None)
                    value = getattr(cookie, "value", None)

                if name and value is not None:
                    cookie_dict[str(name)] = str(value)
        else:
            cookie_dict = {}

        if cookie_dict:
            return "; ".join([f"{k}={v}" for k, v in cookie_dict.items()])

    headers = getattr(response, "headers", {}) or {}
    cookie_header = None
    if hasattr(headers, "get"):
        cookie_header = headers.get("set-cookie") or headers.get("Set-Cookie")

    if isinstance(cookie_header, (list, tuple)):
        cookie_header = "; ".join(str(value) for value in cookie_header if value)

    if not cookie_header:
        return ""

    from http.cookies import SimpleCookie

    parsed = SimpleCookie()
    parsed.load(cookie_header)
    return "; ".join([f"{key}={morsel.value}" for key, morsel in parsed.items()])


def sleep_with_progress(seconds: int, message: str) -> None:
    """Sleep while showing a live terminal progress indicator."""
    if seconds <= 0:
        return

    with Progress(
        SpinnerColumn(),
        TextColumn("[bold]{task.description}"),
        BarColumn(bar_width=None),
        TimeElapsedColumn(),
        TimeRemainingColumn(),
        console=console,
        transient=True,
    ) as progress:
        task_id = progress.add_task(message, total=seconds)
        while not progress.finished:
            time.sleep(1)
            progress.update(task_id, advance=1)


def get_hcaptcha_error_wait_time():
    """
    Read recent hCaptcha solver errors from the log file and determine the wait time.
    Scans recent log lines, parses timestamps, and picks the newest matching error.
    For time-based errors:
    - "Your response to the CAPTCHA appears to be invalid": (15 minutes - age)
    - "low score issue": (15 minutes - age)
    
    Returns:
        Tuple of (wait_time_seconds, error_message)
    """
    try:
        from datetime import datetime, timedelta
        
        with open(LOG_FILE, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()

        # Only inspect a bounded tail so old errors do not dominate retries.
        candidate_errors = []
        for line in lines[-250:]:
            if len(line) < 19:
                continue

            try:
                log_time = datetime.strptime(line[:19], "%Y-%m-%d %H:%M:%S")
            except Exception:
                continue

            line_lower = line.lower()

            if 'request error' in line_lower:
                candidate_errors.append((log_time, 'request error', line))

            if 'low score' in line_lower:
                candidate_errors.append((log_time, 'low score', line))

            if 'appears to be invalid' in line_lower:
                candidate_errors.append((log_time, 'invalid captcha', line))

            if 'nocaptcha.io/user/package' in line_lower:
                candidate_errors.append((log_time, 'nocaptcha package', line))

            if 'insufficient' in line_lower and ('balance' in line_lower or 'quota' in line_lower or 'credit' in line_lower):
                candidate_errors.append((log_time, 'nocaptcha package', line))

        if candidate_errors:
            latest_time, latest_type, _ = max(candidate_errors, key=lambda x: x[0])
            current_time = datetime.now()
            time_diff = current_time - latest_time

            if latest_type == 'request error':
                logger.info("Detected 'request error' in logs - Waiting 10 seconds...")
                return 10, 'request error'

            if latest_type == 'low score':
                max_wait = timedelta(minutes=60)
                remaining_wait = max(0, (max_wait - time_diff).total_seconds())
                if remaining_wait > 0:
                    logger.info(f"Detected 'low score issue' from {time_diff} ago - Waiting {int(remaining_wait)} seconds...")
                    return int(remaining_wait), 'low score'
                logger.info("Low score issue is older than 60 mins - Waiting 10 seconds...")
                return 10, 'low score (old)'

            if latest_type == 'invalid captcha':
                max_wait = timedelta(minutes=15)
                remaining_wait = max(0, (max_wait - time_diff).total_seconds())
                if remaining_wait > 0:
                    logger.info(f"Detected invalid CAPTCHA response from {time_diff:.2f} ago - Waiting {int(remaining_wait)} seconds...")
                    return int(remaining_wait), 'invalid captcha'
                logger.info("Invalid CAPTCHA error is older than 15 mins - Waiting 10 seconds...")
                return 10, 'invalid captcha (old)'

            if latest_type == 'nocaptcha package':
                logger.error("Detected NoCaptcha package/quota issue in logs. Top up package or fix token.")
                return 300, 'nocaptcha package'
        
        # Default to 10 seconds if we can't determine the error
        logger.info("Unable to determine specific error from logs - Waiting 10 seconds...")
        return 10, "unknown error"
    
    except Exception as e:
        logger.error(f"Error reading log file for hCaptcha errors: {e}")
        return 10, "unknown error"


def get_unused_hme_id_specific_icloud(icloud_mail):
    """
    Get a random unused HideMyEmail ID for a specific iCloud account.
    
    Args:
        icloud_mail: The iCloud mail ID to filter by
    
    Returns:
        The HideMyEmail mail ID if available, None otherwise
    """
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.execute('PRAGMA foreign_keys = ON;')
        cursor = conn.cursor()
        
        query = '''
            SELECT hidemyemail_mail_id
            FROM hidemyemail_mails
            WHERE steam_linked = 0 
              AND state = 'active'
              AND icloud_mail = ?
            ORDER BY RANDOM()
            LIMIT 1
        '''
        
        cursor.execute(query, (icloud_mail,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        return result[0] if result else None
    except sqlite3.Error as e:
        logger.error(f"Error getting unused HME ID for icloud {icloud_mail}: {e}")
        return None


def wait_for_emails_available(icloud_mail):
    """
    Wait for unused emails to become available for a specific iCloud account.
    Checks every NO_EMAIL_CHECK_INTERVAL seconds and prompts user if none available.
    
    Args:
        icloud_mail: The iCloud mail ID to check for
    
    Returns:
        The HideMyEmail mail ID when available
    """
    first_check = True
    while True:
        email_id = get_unused_hme_id_specific_icloud(icloud_mail)
        if email_id:
            return email_id
        
        if first_check:
            logger.warning(
                f"WARNING: No available HideMyEmail addresses for {icloud_mail}. "
                f"Please ensure the iCloud generator is running and generating new HideMyEmail addresses. "
                f"Checking again in {NO_EMAIL_CHECK_INTERVAL} seconds..."
            )
            first_check = False
        
        time.sleep(NO_EMAIL_CHECK_INTERVAL)


def check_captcha_service_issues():
    """
    Check the log file for critical CAPTCHA service issues.
    Looks for:
    1. "Your response to the CAPTCHA appears to be invalid"
    2. "low score issue"
    Searches backwards and checks if either error is within 15 minutes.
    If yes, returns True (issue detected), if older than 15 mins returns False.
    
    Returns:
        True if critical issue detected within 15 minutes, False otherwise
    """
    try:
        from datetime import datetime, timedelta
        
        with open(LOG_FILE, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        
        # Search backwards for either error pattern
        for line in reversed(lines):
            error_found = None
            error_type = None
            
            # Check for both error types
            if "Your response to the CAPTCHA appears to be invalid" in line:
                error_found = True
                error_type = "invalid CAPTCHA response"
            elif "low score issue" in line.lower():
                error_found = True
                error_type = "low score issue"
            
            if error_found:
                # Extract datetime from the line (format: YYYY-MM-DD HH:MM:SS.mmm)
                try:
                    # Datetime is at the start of the line
                    datetime_str = line[:19]  # Get "YYYY-MM-DD HH:MM:SS"
                    log_time = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M:%S")
                    current_time = datetime.now()
                    time_diff = current_time - log_time
                    
                    # If the error is within 15 minutes, return True
                    if time_diff <= timedelta(minutes=15):
                        logger.warning(f"Detected {error_type} from {time_diff} ago - CAPTCHA service having issues")
                        return True
                    else:
                        issue_name = (error_type or "captcha issue").capitalize()
                        logger.info(f"{issue_name} found but it's {time_diff} old (older than 15 mins) - ignoring")
                        return False
                except Exception as parse_error:
                    logger.debug(f"Error parsing datetime from line: {parse_error}")
                    continue
        
        return False
    
    except Exception as e:
        logger.error(f"Error checking log file for captcha issues: {e}")
        return False


# Controls how hCaptcha is solved.
# - "manual": opens a browser window and waits for a human to solve the hCaptcha.
# - "onyx": uses OnyxSolver with internal proxies (ProxyLess mode).
# - "mydisct": uses MyDisct Solver with the API key from MYDISCT_API_KEY.


def _normalize_proxy_for_onyx(proxy_url):
    """Convert full proxy URL into Onyx format: user:pass@host:port."""
    if not proxy_url:
        return None

    cleaned = proxy_url.strip()
    if cleaned.startswith("http://"):
        cleaned = cleaned[len("http://"):]
    elif cleaned.startswith("https://"):
        cleaned = cleaned[len("https://"):]
    return cleaned.rstrip("/")


def onyx_get_balance_once():
    """Fetch and log Onyx account balance once per process startup."""
    global _onyx_balance_logged
    if _onyx_balance_logged:
        return

    try:
        response = requests.post(
            f"{ONYX_BASE_URL}/api/getBalance",
            json={"clientKey": ONYX_API_KEY},
            timeout=20,
        )
        payload = response.json()
        if payload.get("errorId") == 0:
            logger.info(f"Onyx balance: ${payload.get('balance', 0):.4f}")
        else:
            logger.warning(f"Unable to fetch Onyx balance: {payload}")
    except Exception as e:
        logger.warning(f"Failed to fetch Onyx balance: {e}")
    finally:
        _onyx_balance_logged = True


def onyx_create_task():
    """Create an Onyx hCaptcha task using ProxyLess mode (OnyxSolver's internal proxies)."""
    payload = {
        "clientKey": ONYX_API_KEY,
        "task": {
            "type": "PopularCaptchaTaskProxyless",
            "websiteURL": "https://store.steampowered.com/join/",
            "websiteKey": STEAM_HCAPTCHA_SITEKEY,
        },
    }
    response = requests.post(f"{ONYX_BASE_URL}/api/createTask", json=payload, timeout=30)
    result = response.json()
    if result.get("errorId") != 0:
        raise Exception(f"Onyx createTask failed: {result.get('errorDescription', result)}")
    if not result.get("taskId"):
        raise Exception(f"Onyx createTask missing taskId: {result}")
    return result["taskId"]


def onyx_get_task_result(task_id):
    """Poll Onyx until task result is ready or timeout is hit."""
    start = time.time()
    while time.time() - start < ONYX_TASK_TIMEOUT_SECONDS:
        response = requests.post(
            f"{ONYX_BASE_URL}/api/getTaskResult",
            json={"clientKey": ONYX_API_KEY, "taskId": task_id},
            timeout=30,
        )
        result = response.json()

        if result.get("status") == "ready":
            solution = result.get("solution") or {}
            token = solution.get("gRecaptchaResponse")
            if not token:
                raise Exception(f"Onyx task ready without token: {result}")
            return {
                "token": token,
                "userAgent": solution.get("userAgent"),
                "cost": solution.get("cost"),
            }

        if result.get("errorId") not in (None, 0):
            raise Exception(f"Onyx getTaskResult failed: {result.get('errorDescription', result)}")

        time.sleep(ONYX_POLL_INTERVAL_SECONDS)

    raise Exception("Timeout waiting for Onyx captcha solution")


def onyx_report_task_result(task_id, result):
    """Report whether the solved captcha token worked."""
    if not task_id:
        return
    if result not in ("success", "invalid"):
        return

    try:
        response = requests.post(
            f"{ONYX_BASE_URL}/api/reportTaskResult",
            json={
                "clientKey": ONYX_API_KEY,
                "taskId": task_id,
                "result": result,
            },
            timeout=20,
        )
        payload = response.json()
        if payload.get("errorId") != 0:
            logger.warning(f"Onyx reportTaskResult non-zero response: {payload}")
    except Exception as e:
        logger.warning(f"Onyx reportTaskResult failed: {e}")


def _cookie_string_to_payload(cookie_str, domain):
    """Convert a semicolon-delimited cookie string to the MyDisct cookie payload format."""
    cookies = []
    if not cookie_str:
        return cookies

    for kv in cookie_str.split(";"):
        kv = kv.strip()
        if not kv or "=" not in kv:
            continue
        name, value = kv.split("=", 1)
        cookies.append({
            "name": name,
            "value": value,
            "domain": domain,
            "path": "/",
        })

    return cookies


def _proxy_url_to_payload(proxy_url):
    """Convert a proxy URL into the MyDisct proxy payload format."""
    if not proxy_url:
        return None

    from urllib.parse import urlparse

    parsed = urlparse(proxy_url)
    if not parsed.hostname or not parsed.port:
        return None

    payload = {
        "protocol": parsed.scheme or "http",
        "host": parsed.hostname,
        "port": parsed.port,
    }
    if parsed.username:
        payload["username"] = parsed.username
    if parsed.password:
        payload["password"] = parsed.password
    return payload


def solve_Hcaptcha_manual(session=None, cookie_str=None, useragent=None, timeout=300):
    """Open a browser window and wait for the user to manually solve the hCaptcha.

    Returns:
        The hCaptcha response token (string).

    Notes:
        - This method uses Playwright and launches a visible browser window.
        - It polls the page for the hCaptcha response token in the standard
          textarea[name="h-captcha-response"].
    """

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        logger.error("Playwright is not installed. Please install playwright to use manual CAPTCHA mode.")
        raise

    logger.info("Opening browser window for manual hCaptcha solve. Please complete the hCaptcha in the opened window.")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context_kwargs = {}
        if useragent:
            context_kwargs["user_agent"] = useragent

        context = browser.new_context(**context_kwargs)

        # Apply cookies from the Steam session so the browser context matches.
        if cookie_str:
            cookies = []
            for kv in cookie_str.split(";"):
                kv = kv.strip()
                if not kv or "=" not in kv:
                    continue
                name, value = kv.split("=", 1)
                cookies.append({
                    "name": name,
                    "value": value,
                    "domain": ".store.steampowered.com",
                    "path": "/",
                })
            if cookies:
                context.add_cookies(cookies)

        page = context.new_page()
        page.goto("https://store.steampowered.com/join/?snr=1_60_4__62", wait_until="networkidle")

        start = time.time()
        while True:
            if time.time() - start > timeout:
                raise Exception("Manual hCaptcha solve timed out")

            try:
                token = page.evaluate(
                    "(() => { const t = document.querySelector('textarea[name=\"h-captcha-response\"]'); return t ? t.value : ''; })()"
                )
                if token and len(token) > 20:
                    logger.info("Detected hCaptcha response token (manual solve complete).")
                    return token
            except Exception:
                pass

            time.sleep(1)


def solve_Hcaptcha_onyx_with_retry():
    """Solve hCaptcha using OnyxSolver ProxyLess mode (internal proxies) with retries."""
    while True:
        try:
            task_id = onyx_create_task()
            solution = onyx_get_task_result(task_id)
            logger.info(f"Onyx solve complete. Task: {task_id}, cost: {solution.get('cost', 'N/A')}")
            return {
                "token": solution["token"],
                "task_id": task_id,
                "solver_useragent": solution.get("userAgent"),
                "solver_name": "onyx",
                "solver_cost": solution.get("cost", 0),
            }
        except Exception as e:
            logger.error(f"Onyx solver error: {e}")
            logger.info("Retrying Onyx solve in 10 seconds...")
            time.sleep(10)


def mydisct_create_task(cookie_str=None, proxy_url=None):
    """Create a MyDisct hCaptcha task using the documented auth and payload structure."""
    if not MYDISCT_API_KEY:
        raise Exception("MYDISCT_API_KEY is not configured")

    cookies = _cookie_string_to_payload(cookie_str, ".store.steampowered.com")
    proxy_payload = _proxy_url_to_payload(proxy_url)

    payload = {
        "auth": {"token": MYDISCT_API_KEY},
        "context": {
            "source": "api",
            "version": "1.0.0",
        },
        "captcha": {
            "type": MYDISCT_CAPTCHA_TYPE,
            "metadata": {
                "siteUrl": "https://store.steampowered.com/join/",
                "siteKey": STEAM_HCAPTCHA_SITEKEY,
            },
            "payload": {
                "invisible": True,
            },
        },
    }

    if cookies:
        payload["captcha"]["payload"]["cookies"] = cookies
    if proxy_payload:
        payload["captcha"]["payload"]["proxy"] = proxy_payload

    response = requests.post(
        f"{MYDISCT_BASE_URL}/createTask",
        headers={
            "Content-Type": "application/json",
            "apikey": MYDISCT_API_KEY,
        },
        json=payload,
        timeout=30,
    )

    result = response.json()
    if not result.get("success"):
        raise Exception(f"MyDisct createTask failed: {result}")

    task = result.get("task") or {}
    task_id = task.get("id")
    if not task_id:
        raise Exception(f"MyDisct createTask missing task id: {result}")

    return task_id


def mydisct_get_task_result(task_id):
    """Poll MyDisct until the task is completed or timeout is reached."""
    if not MYDISCT_API_KEY:
        raise Exception("MYDISCT_API_KEY is not configured")

    start = time.time()
    while time.time() - start < MYDISCT_TASK_TIMEOUT_SECONDS:
        response = requests.post(
            f"{MYDISCT_BASE_URL}/fetchResult",
            headers={
                "Content-Type": "application/json",
                "apikey": MYDISCT_API_KEY,
            },
            json={
                "auth": {"token": MYDISCT_API_KEY},
                "taskId": task_id,
            },
            timeout=30,
        )

        result = response.json()
        task = result.get("task") or {}
        status = task.get("status")

        if status == "completed":
            solution = task.get("result") or {}
            token = solution.get("token")
            if not token:
                raise Exception(f"MyDisct task completed without token: {result}")
            return {
                "token": token,
                "solver_useragent": solution.get("user_agent") or solution.get("userAgent"),
                "solver_cost": solution.get("cost", 0),
            }

        if status == "failed" or result.get("success") is False:
            raise Exception(f"MyDisct fetchResult failed: {result}")

        time.sleep(MYDISCT_POLL_INTERVAL_SECONDS)

    raise Exception("Timeout waiting for MyDisct captcha solution")


def solve_Hcaptcha_mydisct_with_retry(session=None, cookie_str=None, useragent=None, proxy_url=None):
    """Solve hCaptcha using MyDisct with retries."""
    while True:
        try:
            task_id = mydisct_create_task(cookie_str=cookie_str, proxy_url=proxy_url)
            solution = mydisct_get_task_result(task_id)
            logger.info(f"MyDisct solve complete. Task: {task_id}, cost: {solution.get('solver_cost', 'N/A')}")
            return {
                "token": solution["token"],
                "task_id": task_id,
                "solver_useragent": solution.get("solver_useragent") or useragent,
                "solver_name": "mydisct",
                "solver_cost": solution.get("solver_cost", 0),
            }
        except Exception as e:
            logger.error(f"MyDisct solver error: {e}")
            logger.info("Retrying MyDisct solve in 10 seconds...")
            time.sleep(10)


def solve_Hcaptcha_with_retry(session=None, cookie_str=None, useragent=None, proxy_url=None):
    """Solve hCaptcha using the configured mode."""
    if CAPTCHA_MODE == "manual":
        token = solve_Hcaptcha_manual(session=session, cookie_str=cookie_str, useragent=useragent)
        return {
            "token": token,
            "task_id": None,
            "solver_useragent": useragent,
            "solver_name": "manual",
            "solver_cost": 0,
        }
    if CAPTCHA_MODE == "mydisct":
        return solve_Hcaptcha_mydisct_with_retry(
            session=session,
            cookie_str=cookie_str,
            useragent=useragent,
            proxy_url=proxy_url,
        )
    return solve_Hcaptcha_onyx_with_retry()


def create_account_thread(icloud_mail, use_proxy=True, retries=MAX_RETRIES):
    """
    Create a Steam account using HideMyEmail for a specific iCloud account.
    Runs indefinitely, continuously attempting to create accounts for the assigned iCloud.
    
    Args:
        icloud_mail: The iCloud mail ID to use for getting HideMyEmail addresses
        use_proxy: Whether to use proxy (default True)
        retries: Number of retries on failure (default MAX_RETRIES) - used for inner loops only
    """
    # Infinite loop - thread runs forever, creating accounts for this iCloud account
    while True:
        # Wait for an available email for this specific iCloud account
        email_address = wait_for_emails_available(icloud_mail)
        logger.info(f"EMAIL ASSIGNED: {email_address} from iCloud account: {icloud_mail}")
        logger.info("Started captcha solve...")
        
        ua = UserAgent()
        useragent = ua.random
        session = None
        solver_attempt_start = None
        solver_attempt_logged = False
        solver_task_id = None
        solver_name = CAPTCHA_MODE
        solver_cost = 0

        def log_solver_attempt(result, error_message=None, response_body=None):
            nonlocal solver_attempt_logged
            if solver_attempt_logged:
                return

            solve_time_seconds = None
            if solver_attempt_start is not None:
                solve_time_seconds = round(time.time() - solver_attempt_start, 3)

            record_solver_attempt(
                solver_name=solver_name,
                result=result,
                cost=solver_cost or 0,
                solve_time_seconds=solve_time_seconds,
                solver_task_id=solver_task_id,
                error_message=error_message,
                response_text=response_body,
                target='steam',
            )
            solver_attempt_logged = True
        
        try:
            if CAPTCHA_MODE == "manual":
                # In manual mode, don't use the proxy during the captcha flow.
                # Proxies can invalidate the hCaptcha token if the solve happens from a different IP.
                proxy_url = None
            else:
                session, proxy_url = get_new_session_and_proxy()

            headers = get_headers(useragent)
            url = "https://store.steampowered.com/join/"
            params = {
                "": "",
                "snr": "1_60_4__62"
            }
            max_retries = 3
            retry_count = 0
            init_id = None
            response = None
            while retry_count < max_retries:
                try:
                    response = session.get(url, headers=headers, params=params)
                    soup = BeautifulSoup(response.text, "html.parser")
                    init_id_input = soup.find("input", {"id": "init_id"})
                    if init_id_input is None:
                        raise Exception("init_id input field not found in response")
                    init_id = init_id_input.get("value")
                    if not init_id:
                        raise Exception("init_id value is empty or missing")
                    break
                except Exception as e:
                    logger.error(f"Failed to open login page: {str(e)}")
                    retry_count += 1
                    if retry_count < max_retries:
                        if CAPTCHA_MODE == "manual":
                            logger.info("Retrying login page request (manual mode, no proxy)")
                        else:
                            session, proxy_url = get_new_session_and_proxy()
                            logger.info("Switching IP and retrying")
                    else:
                        raise Exception("Get init_id failed.")

            if response is None:
                raise Exception("Get init_id failed: empty response")

            cookie_str = _extract_cookie_str(response)
            logger.trace(f"Cookies: {cookie_str}")
            headers = get_headers(useragent, cookie_str)
            url = "https://store.steampowered.com/join/refreshcaptcha/"

            data = {
                "hcaptcha": "1",
                "count": "1"
            }
            solver_attempt_start = time.time()
            response = session.post(url, headers=headers, data=data)
            response_json = response.json()
            logger.trace(f'Refresh Captcha Response: {response_json}')
            gid = response_json['gid']
            solve_result = solve_Hcaptcha_with_retry(
                session=session,
                cookie_str=cookie_str,
                useragent=useragent,
                proxy_url=proxy_url,
            )
            HcaptchaResponse = solve_result.get("token")
            solver_task_id = solve_result.get("task_id")
            solver_name = solve_result.get("solver_name") or solver_name
            solver_cost = solve_result.get("solver_cost") or 0
            solver_useragent = solve_result.get("solver_useragent")
            if not HcaptchaResponse:
                raise Exception("Failed to solve hCaptcha - returned None")
            logger.info(f'HcaptchaResponse: {HcaptchaResponse[:20]}')

            # Use solver UA to avoid token/user-agent mismatch when provided by Onyx.
            if solver_useragent:
                useragent = solver_useragent

            headers = get_headers(useragent, cookie_str)
            url = "https://store.steampowered.com/join/ajaxverifyemail"
            data = {
                "email": email_address,
                "captchagid": gid,
                "captcha_text": HcaptchaResponse,
                "elang": '0',
                "init_id": init_id,
                "guest": "false"
            }
            response = session.post(url, headers=headers, data=data)

            # here email_address is used check
            try:
                response_json = response.json()
            except ValueError as e:
                logger.error(f"Error parsing JSON response: {e}")
                logger.error(f"Response text: {response.text}")
                logger.error(f"Response status code: {response.status_code}")
                log_solver_attempt("error", error_message=f"Invalid JSON response: {e}", response_body=response.text)
                raise Exception(f"Invalid JSON response from email verification endpoint: {e}")
            
            if response_json['success'] == 1:
                if CAPTCHA_MODE == "onyx":
                    onyx_report_task_result(solver_task_id, "success")
                log_solver_attempt("success", response_body=response.text)
                sessionid = response_json['sessionid']
                logger.info(f"Session ID: {sessionid}")
                update_email_used_status(email_address, True)
                ajax_retry_count = 0
                while ajax_retry_count < retries:
                    try:
                        ajax_check_email_verified(sessionid, cookie_str, session, useragent, email_address, icloud_mail)
                        break
                    except Exception as e:
                        logger.error(f'Error during ajax process: {str(e)}')
                        time.sleep(5)
                        ajax_retry_count += 1
            elif response_json.get('success') == 101:
                if CAPTCHA_MODE == "onyx":
                    onyx_report_task_result(solver_task_id, "invalid")
                captcha_invalid_due_to_detection = True
                log_solver_attempt("invalid", response_body=response.text)
                raise Exception("Captcha verification failed")
            else:
                logger.error(response.text)
                captcha_invalid_due_to_detection = False
                log_solver_attempt("error", response_body=response.text)
                raise Exception(f"Captcha verification failed: {response_json}")
            logger.debug(response.text)
            session.close()
            logger.info(f"Account creation completed for email: {email_address}")
        except Exception as e:
            captcha_invalid_due_to_detection = locals().get("captcha_invalid_due_to_detection", False)
            retry_delay = random.uniform(10, 20)
            if captcha_invalid_due_to_detection:
                logger.warning(
                    f"Captcha invalid due to invisible detection; retrying in {retry_delay:.1f} seconds..."
                )
            else:
                if solver_attempt_logged:
                    logger.debug(f"Steam account creation failed after solver response was handled: {str(e)}")
                else:
                    logger.error(f"Steam account creation failed: {str(e)}")
                if solver_attempt_start is not None and not solver_attempt_logged:
                    log_solver_attempt("error", error_message=str(e))
            sleep_with_progress(int(round(retry_delay)), "Retrying Steam CAPTCHA")
            
            try:
                if session:
                    session.close()
            except Exception:
                pass
            logger.debug(
                f"Failed to create account for email {email_address}. Fetching new email from iCloud {icloud_mail}..."
            )
            time.sleep(1)  # Brief delay before fetching a new email




def ajax_check_email_verified(g_creationSessionID, cookie_str, session, useragent, email_address, icloud_mail):
    """Check if email is verified and create Steam account once verified."""
    if not g_creationSessionID:
        return

    data = {'creationid': g_creationSessionID}
    url = 'https://store.steampowered.com/' + 'join/ajaxcheckemailverified'
    ap_headers = get_headers_ap(useragent, cookie_str)
    start_time = time.time()
    verified = False
    while True:
        if time.time() - start_time > 180:  # Exit loop after 3 minutes
            logger.warning("Email verification timeout (3 minutes)")
            break
        response = session.post(url, data=data, headers=ap_headers)
        if response.ok:
            try:
                success = response.json()
            except ValueError as e:
                logger.error(f"Error parsing JSON response: {e}")
                logger.error(f"Response text: {response.text}")
                logger.error(f"Response status code: {response.status_code}")
                time.sleep(2)
                continue
            if success['success'] == 1 or verified:
                update_email_verification_status(email_address, True)
                account_name = generate_random_account_name()
                result = check_account_name_availability(account_name, g_creationSessionID, ap_headers, session)
                if result:
                    if result['bAvailable']:
                        logger.info(f"Account name available: {account_name}")
                    else:
                        logger.info("Account name unavailable")
                        if 'rgSuggestions' in result and result['rgSuggestions']:
                            logger.info(f"Suggested account names: {result['rgSuggestions']}")
                            account_name = result['rgSuggestions'][0]
                else:
                    logger.warning("Unable to retrieve account name availability result")
                while True:
                    password = generate_random_password(random.randint(8, 12))

                    # Check password availability
                    password_result = check_password_availability(account_name, password, ap_headers, session)
                    if password_result:
                        if password_result['bAvailable']:
                            logger.info("Password available")
                            break  # Exit loop if password is available
                        else:
                            logger.debug("Password unavailable, generating a new password")
                create_steam_account(account_name, password, 1, g_creationSessionID, 0, False, cookie_str, session, email_address, useragent)
                break
            else:
                logger.info('Waiting for email verification...') 
                # Call iCloud email verification function
                if icloud_verify_email_url(icloud_mail, email_address, session, g_creationSessionID, useragent):
                    logger.info("Email verified successfully via iCloud")
                    verified = True
                else:
                    logger.debug("Retrying email verification...")
                time.sleep(2)
        else:
            logger.warning(f"API response not OK: {response.status_code}")
            time.sleep(5)




def create_steam_account(accountname, pass_word, lt, g_creationSessionID, g_embeddedAppID, g_bGuest, cookie_str, session, email_address, useragent):
    iAjaxCalls = 0  # Simulating ++iAjaxCalls
    ap_headers = get_headers_ap(useragent, cookie_str)
    data = {
        'accountname': accountname,
        'password': pass_word,
        'count': iAjaxCalls,
        'lt': lt,
        'creation_sessionid': g_creationSessionID,
        'embedded_appid': g_embeddedAppID,
        'guest': g_bGuest
    }

    url = 'https://store.steampowered.com/' + 'join/createaccount/'
    max_retries = 10
    delay = 10  # Starting delay in seconds

    for attempt in range(max_retries):
        try:
            response = session.post(url, data=data, headers=ap_headers)
            if response.ok:
                result = response.json()
                # Extract steam_id from the response if available, or generate placeholder
                steam_id = result.get('steamid', f'pending_{random.randint(10**15, 10**16 - 1)}')
                
                # Insert the Steam account into database
                db_insert_success = insert_steam_account(
                    steam_id=steam_id,
                    username=accountname,
                    password=pass_word,
                    email=email_address,
                    verified=1,  # Email verification will update this later
                    guard_enabled=0  # Steam Guard not enabled yet
                )
                
                if db_insert_success:
                    logger.info(f'Account created successfully: {accountname}')
                    logger.info('Steam account inserted into database.')
                    
                    # Apply Steam Guard to the newly created account
                    logger.info(f'Applying Steam Guard to {accountname}...')
                    try:
                        asyncio.run(apply_steamguard_all())
                        logger.info(f'Steam Guard applied successfully for {accountname}')
                    except Exception as e:
                        logger.error(f'Failed to apply Steam Guard for {accountname}: {e}')
                else:
                    logger.warning('Account created but failed to insert into database.')
                
                return result
            else:
                logger.warning(f'Attempt {attempt + 1}: Failed with status code {response.status_code}. Retrying in {delay} seconds...')
        
        except Exception as e:
            logger.warning(f'Attempt {attempt + 1}: An error occurred: {str(e)}. Retrying in {delay} seconds...')
        
        # Wait before next retry and double the delay
        time.sleep(delay)
        delay *= 2

    logger.error('Failed to create account after multiple attempts.')
    return None


def main():
    """
    Main entry point for the Steam account generator.
    Continuously generates accounts using available iCloud accounts.
    """
    executor_num = 1  # Number of parallel workers
    logger.info("=" * 60)
    logger.info("Steam Account Generator Started")
    logger.info("=" * 60)
    logger.info(f"CAPTCHA solver mode: {CAPTCHA_MODE}")

    if CAPTCHA_MODE == "mydisct" and not MYDISCT_API_KEY:
        raise RuntimeError("CAPTCHA_MODE is set to 'mydisct' but MYDISCT_API_KEY is not configured")

    logger.info("Refreshing cheapest farm region before starting worker threads...")
    try:
        farm_region_updater.update_cheapest_farm_region()
    except Exception as e:
        logger.error(f"Failed to refresh cheapest farm region: {e}")

    try:
        create_steam_account_database()
        create_solver_tracking_tables()
    except Exception as e:
        logger.error(f"Failed to initialize Steam database tables: {e}")

    if CAPTCHA_MODE == "onyx":
        onyx_get_balance_once()
    
    try:
        with ThreadPoolExecutor(max_workers=executor_num) as executor:
            futures = []
            task_counter = 0
            
            while True:
                # Get available iCloud accounts
                icloud_accounts = get_active_icloud_accounts_with_emails()
                
                if not icloud_accounts:
                    logger.warning(
                        "WARNING: No iCloud accounts found with available HideMyEmail addresses. "
                        "Please ensure the iCloud generator is running. "
                        "Checking again in 30 seconds..."
                    )
                    
                    # Apply Steam Guard to any accounts that don't have it yet
                    logger.info("Applying Steam Guard to accounts without guard enabled...")
                    try:
                        asyncio.run(apply_steamguard_all())
                        logger.info("Steam Guard batch processing completed")
                    except Exception as e:
                        logger.error(f"Failed to apply Steam Guard batch: {e}")
                    
                    sleep_with_progress(30, "Waiting for HideMyEmail availability")
                    continue
                
                # Submit tasks for each available iCloud account
                for icloud_mail in icloud_accounts:
                    if len(futures) < executor_num:
                        logger.info(f"Submitting task for iCloud account: {icloud_mail}")
                        future = executor.submit(create_account_thread, icloud_mail)
                        futures.append(future)
                        task_counter += 1
                
                # Process completed futures
                if futures:
                    done_futures = [f for f in futures if f.done()]
                    for future in done_futures:
                        try:
                            future.result()  # Check for exceptions
                            logger.info("Task completed successfully")
                        except Exception as e:
                            logger.error(f"Task failed with error: {e}")
                        finally:
                            futures.remove(future)
                
                # If no tasks are running, wait a bit before submitting more
                if len(futures) == 0:
                    time.sleep(2)
                else:
                    time.sleep(1)
    
    except KeyboardInterrupt:
        logger.info("Generator stopped by user")
    except Exception as e:
        logger.error(f"Fatal error in main: {e}")
        logger.info("Sleeping for 60 seconds....")
        sleep_with_progress(60, "Idle cooldown")
    finally:
        logger.info("=" * 60)
        logger.info("Steam Account Generator Stopped")
        logger.info("=" * 60)

if __name__ == "__main__":
    main()


