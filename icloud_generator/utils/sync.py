import sqlite3
import requests
import sys
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")

from utils.logger import get_custom_logger
from icloud_generator.utils.icloud_config import get_cookies, get_params, get_headers, get_maildomain_base_url, list_accounts

logger = get_custom_logger()

# Database configuration
DB_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\database\database.db"


def fetch_hidemyemail_data(icloud_mail: str):
    """
    Fetch the latest HideMyEmail data directly from Apple's API for a specific account.
    
    Args:
        icloud_mail (str): The iCloud email address
    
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
        cookie_string = get_cookies(icloud_mail)
        params = get_params(icloud_mail)
        headers = get_headers()
        base_url = get_maildomain_base_url()
        
        if cookie_string is None or params is None:
            logger.error(f"Configuration not found for account: {icloud_mail}")
            return None

        headers["Cookie"] = cookie_string
        
        response = requests.get(
            f'{base_url}/v2/hme/list',
            params=params,
            headers=headers
        )
        response.raise_for_status()
        data = response.json()
        return data
    except requests.exceptions.HTTPError as e:
        body = getattr(getattr(e, 'response', None), 'text', '')
        if body:
            logger.error(f"Error fetching HideMyEmail data for {icloud_mail}: {e} | Response body: {body}")
        else:
            logger.error(f"Error fetching HideMyEmail data for {icloud_mail}: {e}")
        return None
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching HideMyEmail data for {icloud_mail}: {e}")
        return None
    except ValueError as e:
        logger.error(f"Error parsing JSON response for {icloud_mail}: {e}")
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


def sync_for_specific_account(icloud_mail):
    """
    Synchronize HideMyEmail data for a specific iCloud account.
    
    Args:
        icloud_mail (str): The iCloud mail address to sync
    
    Returns:
        dict: Sync statistics
    """
    fetch_data = fetch_hidemyemail_data(icloud_mail)
    if fetch_data is None:
        logger.error(f"Cannot proceed with sync for {icloud_mail}: fetch data is invalid")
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


def sync_all_accounts():
    """
    Synchronize HideMyEmail data for all configured iCloud accounts.
    
    Returns:
        dict: Dictionary with account names as keys and sync statistics as values
    """
    all_stats = {}
    
    for icloud_mail in list_accounts():
        logger.info(f"\n{'='*60}")
        logger.info(f"Processing account: {icloud_mail}")
        logger.info(f"{'='*60}")
        
        stats = sync_for_specific_account(icloud_mail)
        all_stats[icloud_mail] = stats
    
    logger.info(f"\n{'='*60}")
    logger.info("ALL ACCOUNTS SYNC COMPLETE")
    logger.info(f"{'='*60}")
    
    return all_stats


if __name__ == "__main__":
    # Example usage
    sync_all_accounts()
