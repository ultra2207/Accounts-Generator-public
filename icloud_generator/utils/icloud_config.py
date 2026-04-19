"""
iCloud Account Configuration Manager

This module manages credentials, cookies, headers, and parameters for multiple iCloud accounts.
Currently configured accounts are stored in ICLOUD_ACCOUNTS dictionary.
"""

import sqlite3

# Dictionary mapping iCloud email addresses to their credentials and configuration
ICLOUD_ACCOUNTS = {
    "sivasai2207@icloud.com": {
        "cookies": {
            'X-APPLE-WEBAUTH-PCS-Events': '"S2V5QXBwbDoBAAAA8QEAAACF1/ex6xDpzZfCLRigg94+98hgH9N0eb4nUjh1dWcYfA=="',
            'X-APPLE-WEBAUTH-PCS-Documents': '"S2V5QXBwbDoBAAAAAgEAAAASlx4sHeIKr8h0/Me9I6ITk/t80MkMQMqW26nrl5kgxw=="',
            'X-APPLE-WEBAUTH-PCS-Photos': '"S2V5QXBwbDoBAAAAAwEAAAB5T2X6mHFXQuX4vDmVXEtXPdBRaYXICja/LiipOHgP+Q=="',
            'X-APPLE-WEBAUTH-PCS-Cloudkit': '"S2V5QXBwbDoBAAAABAEAAADXXDcLZ6/B52uSam0BI/27+VHu0u2o4oW423ULJaINwA=="',
            'X-APPLE-WEBAUTH-PCS-Safari': '"S2V5QXBwbDoBAAAAFgEAAADGwi8/ulzlAbVpgP4Njms2kANxNtHUWexYHqtb5bSfyA=="',
            'X-APPLE-WEBAUTH-PCS-Mail': '"S2V5QXBwbDoBAAAABwEAAABtiUmluGBtKeNc71uJzlRcvRBq+JhHf+DMiOSgI/3ODQ=="',
            'X-APPLE-WEBAUTH-PCS-Notes': '"S2V5QXBwbDoBAAAACQEAAAA/mosvTRtb27aQ6EssgXjoQIdc0iaosNsHcyDO26beFA=="',
            'X-APPLE-WEBAUTH-PCS-News': '"S2V5QXBwbDoBAAAACwEAAAADBV69/E7BZ3jUBETUYVJZxBqgMd5AyhhLq3Me5FY89A=="',
            'X-APPLE-WEBAUTH-PCS-Sharing': '"S2V5QXBwbDoBAAAADAEAAABe5wywN6HV7X+lHF2t6FiXg24wD7Db3ggIueazKq1hjg=="',
            'X-APPLE-WEBAUTH-USER': '"v=1:s=1:d=18261457370"',
            'X_APPLE_WEB_KB-XICNTDVJ0D3C6WE1LSUAZQFUQDY': '"v=1:t=AQ==BST_IAAAAAAABLwIAAAAAGjslSURDmdzLmljbG91ZC5hdXRovQAUg-4OLXkS1obWGdOp7OARxsIfS2IarHEY98lsqtIIMAAHQhwNsLDGOJXte0y2vLyt7wplb1AR_udOlDItnWP_vTnQzJdNoWjwa6wZwkS--5xYm295CrOSZk6VKkLNLc6uLR0L-84fnzAz8VFw42cJIvrIXg~~"',
            'X-APPLE-DS-WEB-SESSION-TOKEN': '"AQGdCIBS6kl+6RahdocxQF5whtKSuWhL6hWGpjuAXxhxSAKgX4h2Bj7av/gREqzPrAbWlkxxKKw04R9FMfQiEIPBCSOO1SVLEZGAH+YUwEY0q9YN9lDQirOIMfrXj9AuFaDZlcCItm8l+/cHAwz/U3RBfEo+Pco2PuFXbGvG7QFerxBeLbYk5+HCu+dDVCydd1QbGC40ZZiD6I/FBtFRIeLGeud7M33AAaOLEPGJYxBmFi1bONnz5oG7CsRmZi1yXMSGVW6JBkJhr3AUjBK01XFpfPhbEmMgAFJ1zDzFwy+NdNJoqa2BFwRKcuC2Xo5Q6Pg3mc/6Md+TwRgCTuvKa+MrPx1RTFWdIywZ2UxPYr/PYNKniJgmOtmgW9hTQeRJFn7lhK0LyKbZOPGCs8Fbov9pcArg7WIZzUCgbe7Ef5A//mRQT2g7hPOAukGNJe/1e7n/ZsAALX4L4n4PbJNRcAKtb6+R/V21+UnpUO5R4dCJzue9MVgnDH3x4ktPLlFYzN6vCBt8OVXA28nI6NFaPss7u9G/x3JYyBvc+Qd509vFp6golq4XJyQ4ILKjjKKX2fxtaMnQw+ciXOgvU4f5R8i/kp+uXK3onZ3UpOVnTJ7c0HZJ5VZ3q3zIriOTdh8IyAeCTowDQDpMqD3aYEiBvrwXq/+hPRfiv8ueF/TU+zWvJiXSbLJtnPHfx1NVFXN1ay5Ehu1wVc+6GD4G4q9S/98AyAnSdSMuhqymSuTcKHzLaUKvVl2KSCBjgL7SPif+xCSD+K8HtpU="',
            'X-APPLE-WEB-ID': '02F82DA013D4E4CED2834D739E9F8C84B1DA2CFA',
            'X-APPLE-WEBAUTH-VALIDATE': '"v=1:t=AQ==BST_IAAAAAAABLwIAAAAAGj161cRDmdzLmljbG91ZC5hdXRovQAeSfUBS05VuQ0TsVlMHbyAsynVhTnRWQ_hgb1S1Z7DYArW0b30gsQR_dsrEnsKDSoeaUYre_5Iq9KIuYHQMCycZPcpnlTTXCudtqbVZxLdqNR6WvStrDUyKr0C-ixacNplXF4fKZY1RvvKnOYVSSVFFtVsrg~~"',
            'X-APPLE-WEBAUTH-TOKEN': '"v=2:t=AQ==BST_IAAAAAAABLwIAAAAAGj166URDmdzLmljbG91ZC5hdXRovQAW5iVXNvkkC0MDSPlCsEwSXFCijmGTB_bGgX85VEqe45Oyp7EnDnIDq4A27v1FF65EmYnC3HZAz_VPZ7L96oTkdXh0zrZdZtzavIW0U3FzC5nd1zaWWRAHO_CJo844bjz2U9oTtl8PcEF0EfNfGY9-FeiU7A~~"',
        },
        "params": {
            'clientBuildNumber': '2538Build17',
            'clientMasteringNumber': '2538Build17',
            'clientId': '8e04150f-1f21-445a-87ab-725eb374c62d',
            'dsid': '18261457370',
        }
    }
}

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
DB_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\database\database.db"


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
