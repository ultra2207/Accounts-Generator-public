import random
import time
import sqlite3
import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup
import sys
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")
from utils.utils import (
    get_new_session_and_proxy, get_headers, generate_random_account_name,
    generate_random_password, get_headers_ap,
    check_account_name_availability, check_password_availability
)
from utils.icloud_email_utils import icloud_verify_email_url
from pynocaptcha import HcaptchaCracker
from fake_useragent import UserAgent
from database.db_utils import (
    update_email_used_status,
    update_email_verification_status,
    insert_steam_account,
    get_active_icloud_accounts_with_emails
)
from utils.logger import get_custom_logger
from guard.main import apply_steamguard_all

logger = get_custom_logger()

# Database file path
DB_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\database\database.db"

# Log file path
LOG_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\utils\logs\main.log"

# Configuration
SOLVER_DOWN_RETRY_INTERVAL = 300  # 5 minutes
NO_EMAIL_CHECK_INTERVAL = 10  # Check for emails every 10 seconds
MAX_RETRIES = 3


def get_hcaptcha_error_wait_time():
    """
    Read the most recent hCaptcha error from the log file and determine the wait time.
    Parses the actual error response to get the correct wait time.
    
    Returns:
        Tuple of (wait_time_seconds, error_message)
    """
    try:
        import re
        with open(LOG_FILE, 'r', encoding='utf-8', errors='ignore') as f:
            # Read the entire log file
            lines = f.readlines()
        
        # Search backwards from the end for lines with 'en_msg' (the JSON response)
        for line in reversed(lines):
            # Look for the JSON response with 'en_msg' from pynocaptcha - this is most reliable
            if 'en_msg' in line and ('pynocaptcha' in line.lower() or 'crackers' in line.lower()):
                try:
                    # Extract the en_msg value from the response
                    # Look for 'en_msg': 'value' or "en_msg": "value"
                    en_msg_match = re.search(r"'en_msg':\s*'([^']*)'", line)
                    if not en_msg_match:
                        en_msg_match = re.search(r'"en_msg":\s*"([^"]*)"', line)
                    
                    if en_msg_match:
                        en_msg = en_msg_match.group(1)
                        
                        # Check for 'request error' (highest priority, shortest wait)
                        if en_msg == 'request error':
                            logger.info("Detected 'request error' in logs - Waiting 5 seconds...")
                            return 5, "request error"
                        
                        # Check for 'low score' error
                        elif 'low score' in en_msg.lower():
                            logger.info("Detected 'low score' error in logs - Waiting 300 seconds...")
                            return 300, "low score"
                        
                        # Check for 'rate limit' error
                        elif 'rate limit' in en_msg.lower():
                            logger.info("Detected 'rate limit' error in logs - Waiting 300 seconds...")
                            return 300, "rate limit"
                        
                        # Check for 'service down' error
                        elif 'service' in en_msg.lower() and 'down' in en_msg.lower():
                            logger.info("Detected 'service down' error in logs - Waiting 300 seconds...")
                            return 300, "service down"
                        
                        # For any other error, return 10 seconds
                        else:
                            logger.info(f"Detected API error '{en_msg}' in logs - Waiting 10 seconds...")
                            return 10, en_msg
                except Exception as parse_error:
                    logger.debug(f"Error parsing en_msg from line: {parse_error}")
                    continue
    
    except Exception as e:
        logger.error(f"Error reading log file for hCaptcha errors: {e}")

    # Default to 10 seconds if we can't determine the error
    return 10, "unknown error"


def get_unused_hme_id_specific_icloud(icloud_mail):
    """
    Get the oldest unused HideMyEmail ID for a specific iCloud account.
    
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
            ORDER BY rowid ASC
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
    1. "low score issue"
    2. "Your response to the CAPTCHA appears to be invalid"
    
    These can span multiple lines in the log file.
    
    Returns:
        True if critical issues detected, False otherwise
    """
    try:
        # Read the last portion of the log file
        with open(LOG_FILE, 'r', encoding='utf-8', errors='ignore') as f:
            # Read the entire log file
            content = f.read()
        
        # Check for the two critical error patterns
        if "low score issue" in content.lower():
            logger.critical("Detected 'low score issue' in recent logs - CAPTCHA service having issues")
            return True
        
        if "Your response to the CAPTCHA appears to be invalid" in content:
            logger.critical("Detected invalid CAPTCHA response in recent logs - CAPTCHA service having issues")
            return True
        
        return False
    
    except Exception as e:
        logger.error(f"Error checking log file for captcha issues: {e}")
        return False


def solve_Hcaptcha_with_retry():
    """
    Solve hCaptcha with retry logic. If solver service is down, wait and retry.
    Runs crack() in a separate thread with a 30-second timeout.
    If timeout occurs, waits 120 seconds and retries.
    
    Returns:
        The hCaptcha response string, or None if failed after retries
    """
    while True:
        cracker = HcaptchaCracker(
            show_ad=False,
            debug=True,
            user_token="e39753d8-331c-47c3-8ab9-baa984da2aac",
            sitekey="e18a349a-46c2-46a0-87a8-74be79345c92",
            referer="https://store.steampowered.com/join/",
        )
        
        # Run crack() in a separate thread with 30-second timeout
        response = [None]  # Use list to store response from thread
        
        def crack_thread():
            response[0] = cracker.crack()
        
        thread = threading.Thread(target=crack_thread, daemon=True)
        thread.start()
        thread.join(timeout=50)  # Wait max 50 seconds
        
        # Check if thread is still alive (timeout occurred)
        if thread.is_alive():
            logger.error("ERROR: hCaptcha solver thread timeout (exceeded 50 seconds)")
            logger.info("INFO: Waiting 120 seconds before retrying...")
            time.sleep(120)
            continue
        
        # Thread completed, check the response
        response = response[0]
        
        if response is None:
            # Read the log file to determine the appropriate wait time
            wait_time, error_type = get_hcaptcha_error_wait_time()
            logger.error(f"ERROR: hCaptcha solver returned None - Error type: {error_type}")
            logger.info(f"INFO: Waiting {wait_time} seconds before retrying...")
            time.sleep(wait_time)
            continue
        
        # Check if response is a dictionary with error information
        if isinstance(response, dict):
            if "en_msg" in response:
                en_msg = response.get("en_msg", "")
                
                # If request error, wait 5 seconds
                if en_msg == "request error":
                    logger.error(f"ERROR: hCaptcha solver request error: {response}")
                    logger.info("INFO: Waiting 5 seconds before retrying...")
                    time.sleep(5)
                    continue
                
                # If low score issue, wait 300 seconds
                elif "low score" in en_msg.lower() or "score" in en_msg.lower():
                    logger.error(f"ERROR: hCaptcha solver low score issue: {response}")
                    logger.info("INFO: Waiting 300 seconds before retrying...")
                    time.sleep(300)
                    continue
                
                # For any other error, wait 120 seconds
                else:
                    logger.error(f"ERROR: hCaptcha solver error: {response}")
                    logger.info("INFO: Waiting 120 seconds before retrying...")
                    time.sleep(120)
                    continue
        
        if "generated_pass_UUID" not in response:
            logger.error(f"ERROR: No generated_pass_UUID in response: {response}")
            logger.info("INFO: Waiting 120 seconds before retrying...")
            time.sleep(120)
            continue
        
        return response["generated_pass_UUID"]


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
        
        ua = UserAgent()
        useragent = ua.random
        
        try:           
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
            while retry_count < max_retries:
                try:
                    response = session.get(url, headers=headers, params=params)
                    soup = BeautifulSoup(response.content, "html.parser")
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
                        session, proxy_url = get_new_session_and_proxy()
                        logger.info("Switching IP and retrying")
                    else:
                        raise Exception("Get init_id failed.")
            cookies = response.cookies.get_dict()
            cookie_str = '; '.join([f"{k}={v}" for k, v in cookies.items()])
            logger.debug(f"Cookies: {cookie_str}")
            headers = get_headers(useragent, cookie_str)
            url = "https://store.steampowered.com/join/refreshcaptcha/"

            data = {
                "hcaptcha": "1",
                "count": "1"
            }
            response = session.post(url, headers=headers, data=data)
            response_json = response.json()
            logger.info(f'Refresh Captcha Response: {response_json}')
            gid = response_json['gid']
            HcaptchaResponse = solve_Hcaptcha_with_retry()
            logger.info(f'HcaptchaResponse: {HcaptchaResponse[:20]}')
            if not HcaptchaResponse:
                raise Exception("Failed to solve hCaptcha - returned None")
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
                raise Exception(f"Invalid JSON response from email verification endpoint: {e}")
            
            if response_json['success'] == 1:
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
            else:
                logger.error(response.text)
                raise Exception("Captcha verification failed")
            logger.debug(response.text)
            session.close()
            logger.info(f"Account creation completed for email: {email_address}")
        except Exception as e:
            logger.error(f"Error in main: {str(e)}")
            logger.info("Sleeping for 3 seconds before checking logs....")
            time.sleep(3)
            
            # Check logs for critical captcha issues
            if check_captcha_service_issues():
                logger.critical("⚠️ CAPTCHA service is experiencing critical issues. Sleeping for 30 minutes...")
                time.sleep(1800)  # 30 minutes
            else:
                logger.info("Sleeping for 60 seconds....")
                time.sleep(60)
            
            try:
                session.close()
            except Exception:
                pass
            logger.warning(f"Failed to create account for email {email_address}. Fetching new email from iCloud {icloud_mail}...")
            time.sleep(5)  # Brief delay before fetching a new email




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
                    
                    time.sleep(30)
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
        time.sleep(60)
    finally:
        logger.info("=" * 60)
        logger.info("Steam Account Generator Stopped")
        logger.info("=" * 60)

if __name__ == "__main__":
    main()


