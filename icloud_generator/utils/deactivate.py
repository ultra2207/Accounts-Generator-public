import sqlite3
import requests
import json
import sys
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")

from icloud_generator.utils.sync import fetch_hidemyemail_data, sync_hidemyemail_mails
from icloud_generator.utils.icloud_config import get_cookies, get_params, get_headers, get_maildomain_base_url
from utils.logger import get_custom_logger

logger = get_custom_logger()

# Database configuration
DB_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\database\database.db"


def get_hme_info(hidemyemail_id):
    """
    Get HideMyEmail info from database including anonymousId.
    
    Args:
        hidemyemail_id (str): The HideMyEmail address (e.g., "email@icloud.com")
    
    Returns:
        tuple: (hidemyemail_id, icloud_mail, anonymousId, state) or None if not found
    """
    conn = sqlite3.connect(DB_FILE)
    conn.execute('PRAGMA foreign_keys = ON;')
    cursor = conn.cursor()
    
    cursor.execute(
        'SELECT hidemyemail_mail_id, icloud_mail, anonymousId, state FROM hidemyemail_mails WHERE hidemyemail_mail_id = ?',
        (hidemyemail_id,)
    )
    result = cursor.fetchone()
    conn.close()
    
    return result


def deactivate_hidemyemail(hidemyemail_id):
    """
    Deactivate a HideMyEmail address.
    
    If the anonymousId is not found in the database, warns and syncs first,
    then proceeds with deactivation.
    
    Args:
        hidemyemail_id (str): The HideMyEmail address to deactivate
    
    Returns:
        dict: {
            'success': bool,
            'message': str,
            'status_code': int (if request was made)
        }
    """
    logger.info(f"\n{'='*60}")
    logger.info(f"Deactivating HideMyEmail: {hidemyemail_id}")
    logger.info(f"{'='*60}")
    
    # Get HME info from database
    hme_info = get_hme_info(hidemyemail_id)
    
    if hme_info is None:
        return {
            'success': False,
            'message': f"HideMyEmail '{hidemyemail_id}' not found in database"
        }
    
    hidemyemail_id, icloud_mail, anonymous_id, state = hme_info
    
    # Check if anonymousId is available
    if not anonymous_id:
        logger.warning(f"\n⚠️  WARNING: anonymousId is empty for {hidemyemail_id}")
        logger.info("Running sync to fetch the latest data...")
        
        fetch_data = fetch_hidemyemail_data(icloud_mail)
        if fetch_data:
            sync_hidemyemail_mails(icloud_mail, fetch_data)
            # Re-fetch the info after sync
            hme_info = get_hme_info(hidemyemail_id)
            if hme_info:
                hidemyemail_id, icloud_mail, anonymous_id, state = hme_info
        
        if not anonymous_id:
            return {
                'success': False,
                'message': f"anonymousId still not available after sync for {hidemyemail_id}"
            }
    
    # Make API request to deactivate
    try:
        # Get configuration for this account
        cookie_string = get_cookies(icloud_mail)
        params = get_params(icloud_mail)
        headers = get_headers()
        base_url = get_maildomain_base_url()
        
        if cookie_string is None or params is None:
            return {
                'success': False,
                'message': f"Configuration not found for account: {icloud_mail}"
            }

        headers["Cookie"] = cookie_string
        
        data = json.dumps({"anonymousId": anonymous_id})
        response = requests.post(
            f'{base_url}/v1/hme/deactivate',
            params=params,
            headers=headers,
            data=data,
        )

        if response.status_code != 200:
            logger.warning(f"✗ Deactivation request failed for {hidemyemail_id}: HTTP {response.status_code}")
            logger.warning(f"  Response body: {response.text}")
            return {
                'success': False,
                'message': f"Deactivation request failed (Status: {response.status_code})",
                'status_code': response.status_code
            }
        
        # Update database with inactive state
        conn = sqlite3.connect(DB_FILE)
        conn.execute('PRAGMA foreign_keys = ON;')
        cursor = conn.cursor()
        
        cursor.execute(
            'UPDATE hidemyemail_mails SET state = ? WHERE hidemyemail_mail_id = ?',
            ('inactive', hidemyemail_id)
        )
        conn.commit()
        conn.close()
        
        logger.info(f"✓ Successfully deactivated {hidemyemail_id}")
        logger.info(f"  API Response Status: {response.status_code}")
        
        return {
            'success': True,
            'message': f"Deactivation request sent (Status: {response.status_code})",
            'status_code': response.status_code
        }
    
    except requests.exceptions.RequestException as e:
        logger.error(f"✗ Error making deactivation request: {e}")
        return {
            'success': False,
            'message': f"Request error: {e}"
        }
    except sqlite3.Error as e:
        logger.error(f"✗ Error updating database: {e}")
        return {
            'success': False,
            'message': f"Database error: {e}"
        }


if __name__ == "__main__":
    # Example usage
    result = deactivate_hidemyemail("battery-stutter-0d@icloud.com")
    print(f"\nResult: {result}")