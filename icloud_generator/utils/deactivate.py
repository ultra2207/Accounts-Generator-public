import sqlite3
import requests
import json
import sys
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")

from icloud_generator.utils.sync import fetch_hidemyemail_data, sync_hidemyemail_mails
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
        
        fetch_data = fetch_hidemyemail_data()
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
        data = json.dumps({"anonymousId": anonymous_id})
        response = requests.post(
            'https://p126-maildomainws.icloud.com/v1/hme/deactivate',
            params=PARAMS,
            cookies=COOKIES,
            headers=HEADERS,
            data=data,
        )
        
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
            'success': response.status_code == 200,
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