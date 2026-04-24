"""
iCloud Account Configuration Manager

This module manages credentials, cookies, headers, and parameters for multiple iCloud accounts.
Currently configured accounts are stored in ICLOUD_ACCOUNTS dictionary.
"""

import sqlite3
from pathlib import Path

# Dictionary mapping iCloud email addresses to their credentials and configuration
ICLOUD_ACCOUNTS = {}

# Common headers used for all accounts (these are the same across accounts)
COMMON_HEADERS = {
    'Accept': '*/*',
    'Accept-Language': 'en-US,en;q=0.7',
    'Connection': 'keep-alive',
    'Content-Type': 'text/plain',
    'Origin': 'https://www.icloud.com',
    'Referer': 'https://www.icloud.com/',
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-site',
    'Sec-GPC': '1',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36',
    'sec-ch-ua': '"Brave";v="141", "Not?A_Brand";v="8", "Chromium";v="141"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
}

MAILDOMAIN_BASE_URL = 'https://p68-maildomainws.icloud.com'
ROOT_DIR = Path(__file__).resolve().parents[2]
DB_FILE = str(ROOT_DIR / "database" / "database.db")


def get_account_config(icloud_mail: str):
    """
    Get configuration for a specific iCloud account.
    
    Args:
        icloud_mail (str): The iCloud email address
        
    Returns:
        dict: Configuration dict with 'cookies' and 'params' keys, or None if not found
    """
    if icloud_mail not in ICLOUD_ACCOUNTS:
        return None
    return ICLOUD_ACCOUNTS[icloud_mail]


def get_cookies(icloud_mail: str):
    """
    Get the raw Cookie header string for a specific iCloud account.
    
    Args:
        icloud_mail (str): The iCloud email address
        
    Returns:
        str: Raw cookie string, or None if the account is not found or has no cookie.
    """
    try:
        conn = sqlite3.connect(DB_FILE, timeout=30)
        conn.execute('PRAGMA busy_timeout = 30000;')
        cursor = conn.cursor()
        cursor.execute(
            "SELECT cookie FROM icloud_mails WHERE mail_id = ?",
            (icloud_mail,)
        )
        row = cursor.fetchone()
        conn.close()

        if row and row[0]:
            return row[0].strip()
    except sqlite3.Error:
        pass

    config = get_account_config(icloud_mail)
    if not config:
        return None

    cookies = config.get("cookies")
    if isinstance(cookies, str):
        return cookies.strip()
    if isinstance(cookies, dict):
        return "; ".join(f"{key}={value}" for key, value in cookies.items())
    return None


def get_params(icloud_mail: str):
    """
    Get API parameters for a specific iCloud account.
    
    Args:
        icloud_mail (str): The iCloud email address
        
    Returns:
        dict: Parameters dictionary, or None if account not found
    """
    config = get_account_config(icloud_mail)
    return config.get("params") if config else None


def get_headers():
    """
    Get common headers (same for all accounts).
    
    Returns:
        dict: Headers dictionary
    """
    return COMMON_HEADERS.copy()


def get_maildomain_base_url():
    """
    Get the Apple maildomain service base URL used by HideMyEmail requests.

    Returns:
        str: Base URL for the maildomain service.
    """
    return MAILDOMAIN_BASE_URL


def add_account(icloud_mail: str, cookies: dict, params: dict):
    """
    Add a new iCloud account to the configuration.
    
    Args:
        icloud_mail (str): The iCloud email address
        cookies (dict): Cookies dictionary for this account
        params (dict): API parameters dictionary for this account
    """
    ICLOUD_ACCOUNTS[icloud_mail] = {
        "cookies": cookies,
        "params": params
    }


def list_accounts():
    """
    Get list of all configured iCloud accounts.
    
    Returns:
        list: List of iCloud email addresses
    """
    return list(ICLOUD_ACCOUNTS.keys())
