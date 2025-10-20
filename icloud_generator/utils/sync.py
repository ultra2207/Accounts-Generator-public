import sqlite3
import requests
import sys
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")

from utils.logger import get_custom_logger

logger = get_custom_logger()

# Database configuration
DB_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\database\database.db"

# Apple API configuration
COOKIES = {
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
}

HEADERS = {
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

PARAMS = {
    'clientBuildNumber': '2538Build17',
    'clientMasteringNumber': '2538Build17',
    'clientId': '8e04150f-1f21-445a-87ab-725eb374c62d',
    'dsid': '18261457370',
}


def fetch_hidemyemail_data():
    """
    Fetch the latest HideMyEmail data directly from Apple's API.
    
    Returns:
        dict: The parsed JSON data with structure:
            {
                "success": bool,
                "timestamp": int,
                "result": {
                    "forwardToEmails": [...],
                    "hmeEmails": [
                        {
                            "hme": "email@icloud.com",
                            "isActive": bool,
                            "anonymousId": str,
                            ...other fields...
                        },
                        ...
                    ],
                    "selectedForwardTo": str
                }
            }
    """
    try:
        response = requests.get(
            'https://p126-maildomainws.icloud.com/v2/hme/list',
            params=PARAMS,
            cookies=COOKIES,
            headers=HEADERS
        )
        response.raise_for_status()
        data = response.json()
        return data
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching HideMyEmail data: {e}")
        return None
    except ValueError as e:
        logger.error(f"Error parsing JSON response: {e}")
        return None


def sync_hidemyemail_mails(icloud_mail, fetch_data):
    """
    Synchronize the hidemyemail_mails table with the real-world data from fetch.json.
    
    Synchronization logic:
    - If email is in fetch data and isActive=true -> state='active'
    - If email is in fetch data and isActive=false -> state='inactive'
    - If email is NOT in fetch data -> state='deleted'
    
    Args:
        icloud_mail (str): The iCloud mail address to sync for
        fetch_data (dict): The parsed fetch.json data
    
    Returns:
        dict: Sync statistics {
            'added': int,
            'updated': int,
            'deleted': int,
            'unchanged': int,
            'total_in_fetch': int
        }
    """
    if fetch_data is None or not fetch_data.get('success'):
        logger.error("Error: Invalid fetch data")
        return None
    
    # Extract HME emails from fetch data
    hme_emails = fetch_data.get('result', {}).get('hmeEmails', [])
    fetched_hmes = {email['hme']: email for email in hme_emails}
    
    conn = sqlite3.connect(DB_FILE)
    conn.execute('PRAGMA foreign_keys = ON;')
    cursor = conn.cursor()
    
    stats = {
        'added': 0,
        'updated': 0,
        'deleted': 0,
        'unchanged': 0,
        'total_in_fetch': len(fetched_hmes)
    }
    
    # Get all current hidemyemail mails for this iCloud account
    cursor.execute(
        'SELECT hidemyemail_mail_id, state FROM hidemyemail_mails WHERE icloud_mail = ?',
        (icloud_mail,)
    )
    db_hmes = {row[0]: row[1] for row in cursor.fetchall()}
    
    # Update or add fetched emails
    for hme_email, hme_data in fetched_hmes.items():
        is_active = hme_data.get('isActive', False)
        new_state = 'active' if is_active else 'inactive'
        anonymous_id = hme_data.get('anonymousId')
        
        if hme_email in db_hmes:
            # Email exists in DB, check if state needs updating
            current_state = db_hmes[hme_email]
            if current_state != new_state:
                cursor.execute(
                    'UPDATE hidemyemail_mails SET state = ?, anonymousId = ? WHERE hidemyemail_mail_id = ?',
                    (new_state, anonymous_id, hme_email)
                )
                stats['updated'] += 1
                logger.info(f"Updated {hme_email}: {current_state} -> {new_state}")
            else:
                # Update anonymousId even if state didn't change
                cursor.execute(
                    'UPDATE hidemyemail_mails SET anonymousId = ? WHERE hidemyemail_mail_id = ?',
                    (anonymous_id, hme_email)
                )
                stats['unchanged'] += 1
        else:
            # New email, insert it
            try:
                cursor.execute(
                    '''INSERT INTO hidemyemail_mails 
                       (hidemyemail_mail_id, icloud_mail, state, steam_linked, verified, anonymousId)
                       VALUES (?, ?, ?, 0, 0, ?)''',
                    (hme_email, icloud_mail, new_state, anonymous_id)
                )
                stats['added'] += 1
                logger.info(f"Added {hme_email}: state={new_state}, anonymousId={anonymous_id}")
            except sqlite3.IntegrityError as e:
                logger.error(f"Error inserting {hme_email}: {e}")
    
    # Mark emails not in fetch data as deleted
    for hme_email, current_state in db_hmes.items():
        if hme_email not in fetched_hmes:
            if current_state != 'deleted':
                cursor.execute(
                    'UPDATE hidemyemail_mails SET state = ? WHERE hidemyemail_mail_id = ?',
                    ('deleted', hme_email)
                )
                stats['deleted'] += 1
                logger.info(f"Marked as deleted {hme_email}: {current_state} -> deleted")
            else:
                # Already marked as deleted, no change needed
                stats['unchanged'] += 1
    
    conn.commit()
    conn.close()
    
    return stats


def sync_all_accounts():
    """
    Synchronize HideMyEmail data for all iCloud accounts in the database.
    
    Returns:
        dict: Combined sync statistics for all accounts
    """
    fetch_data = fetch_hidemyemail_data()
    if fetch_data is None:
        logger.error("Cannot proceed with sync: fetch data is invalid")
        return None
    
    # Get the forward-to email (the primary iCloud account) from fetch data
    icloud_mail = fetch_data.get('result', {}).get('selectedForwardTo')
    
    if not icloud_mail:
        logger.error("Error: Could not determine iCloud mail from fetch data")
        return None
    
    logger.info(f"\nSyncing HideMyEmail data for: {icloud_mail}")
    logger.info("=" * 60)
    
    stats = sync_hidemyemail_mails(icloud_mail, fetch_data)
    
    if stats:
        logger.info("\n" + "=" * 60)
        logger.info("Sync Summary:")
        logger.info(f"  Total emails in fetch:  {stats['total_in_fetch']}")
        logger.info(f"  Added:                  {stats['added']}")
        logger.info(f"  Updated:                {stats['updated']}")
        logger.info(f"  Deleted:                {stats['deleted']}")
        logger.info(f"  Unchanged:              {stats['unchanged']}")
        logger.info("=" * 60)
    
    return stats


def sync_for_specific_account(icloud_mail):
    """
    Synchronize HideMyEmail data for a specific iCloud account.
    
    Note: This requires that the API response contains data for the specified account.
    
    Args:
        icloud_mail (str): The iCloud mail address to sync
    
    Returns:
        dict: Sync statistics
    """
    fetch_data = fetch_hidemyemail_data()
    if fetch_data is None:
        logger.error("Cannot proceed with sync: fetch data is invalid")
        return None
    
    logger.info(f"\nSyncing HideMyEmail data for: {icloud_mail}")
    logger.info("=" * 60)
    
    stats = sync_hidemyemail_mails(icloud_mail, fetch_data)
    
    if stats:
        logger.info("\n" + "=" * 60)
        logger.info("Sync Summary:")
        logger.info(f"  Total emails in fetch:  {stats['total_in_fetch']}")
        logger.info(f"  Added:                  {stats['added']}")
        logger.info(f"  Updated:                {stats['updated']}")
        logger.info(f"  Deleted:                {stats['deleted']}")
        logger.info(f"  Unchanged:              {stats['unchanged']}")
        logger.info("=" * 60)
    
    return stats


if __name__ == "__main__":
    # Example usage
    sync_all_accounts()
