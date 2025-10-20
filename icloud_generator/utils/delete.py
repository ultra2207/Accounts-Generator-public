import sqlite3
import requests
import json
import sys
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")

from icloud_generator.utils.sync import fetch_hidemyemail_data, sync_hidemyemail_mails
from deactivate import get_hme_info, deactivate_hidemyemail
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


def delete_hidemyemail(hidemyemail_id):
    """
    Delete a HideMyEmail address.
    
    If the anonymousId is not found in the database, warns and syncs first,
    then proceeds with deletion.
    
    Args:
        hidemyemail_id (str): The HideMyEmail address to delete
    
    Returns:
        dict: {
            'success': bool,
            'message': str,
            'status_code': int (if request was made)
        }
    """
    logger.info(f"\n{'='*60}")
    logger.info(f"Deleting HideMyEmail: {hidemyemail_id}")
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
    
    # Make API request to delete
    try:
        data = json.dumps({"anonymousId": anonymous_id})
        response = requests.post(
            'https://p126-maildomainws.icloud.com/v1/hme/delete',
            params=PARAMS,
            cookies=COOKIES,
            headers=HEADERS,
            data=data,
        )
        
        # Update database with deleted state
        conn = sqlite3.connect(DB_FILE)
        conn.execute('PRAGMA foreign_keys = ON;')
        cursor = conn.cursor()
        
        cursor.execute(
            'UPDATE hidemyemail_mails SET state = ? WHERE hidemyemail_mail_id = ?',
            ('deleted', hidemyemail_id)
        )
        conn.commit()
        conn.close()
        
        logger.info(f"✓ Successfully deleted {hidemyemail_id}")
        logger.info(f"  API Response Status: {response.status_code}")
        
        return {
            'success': response.status_code == 200,
            'message': f"Deletion request sent (Status: {response.status_code})",
            'status_code': response.status_code
        }
    
    except requests.exceptions.RequestException as e:
        logger.error(f"✗ Error making deletion request: {e}")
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


def deactivate_and_delete(hidemyemail_id):
    """
    Deactivate and then delete a HideMyEmail address.
    
    This is a wrapper function that first deactivates the email,
    then deletes it.
    
    Args:
        hidemyemail_id (str): The HideMyEmail address to deactivate and delete
    
    Returns:
        dict: {
            'deactivate_success': bool,
            'deactivate_message': str,
            'delete_success': bool,
            'delete_message': str
        }
    """
    # from deactivate import deactivate_hidemyemail # Already imported at top
    
    logger.info(f"\n{'='*60}")
    logger.info(f"Deactivating and Deleting: {hidemyemail_id}")
    logger.info(f"{'='*60}")
    
    # Step 1: Deactivate
    deactivate_result = deactivate_hidemyemail(hidemyemail_id)
    
    if not deactivate_result.get('success'):
        logger.warning("\n⚠️  Deactivation failed, aborting delete operation")
        return {
            'deactivate_success': False,
            'deactivate_message': deactivate_result.get('message'),
            'delete_success': False,
            'delete_message': 'Skipped (deactivation failed)'
        }
    
    # Step 2: Delete
    delete_result = delete_hidemyemail(hidemyemail_id)
    
    return {
        'deactivate_success': deactivate_result.get('success'),
        'deactivate_message': deactivate_result.get('message'),
        'delete_success': delete_result.get('success'),
        'delete_message': delete_result.get('message')
    }


def purge(
    purge_linked_guard_enabled_emails=True,
    purge_linked_failed_emails=True,
    remove_failed_rows=True
):
    """
    Purges HideMyEmail addresses based on their link status in the database.

    1. Deactivates/deletes emails linked to Steam accounts with guard enabled.
    2. Deactivates/deletes emails linked to Steam but not verified.
       - Optionally removes these failed email rows from the database.
    
    Args:
        purge_linked_guard_enabled_emails (bool): 
            If True, purge emails linked to guard-enabled accounts.
        purge_linked_failed_emails (bool): 
            If True, purge emails that are steam_linked=1 but verified=0.
        remove_failed_rows (bool): 
            If True and purging failed emails, remove the row from 
            hidemyemail_mails table after successful deletion.
    
    Returns:
        dict: A summary of purge operations.
    """

    logger.info("🚀 STARTING PURGE OPERATION 🚀")

    logger.info("Settings:")
    logger.info(f"  - Purge Guard-Enabled: {purge_linked_guard_enabled_emails}")
    logger.info(f"  - Purge Failed/Unverified: {purge_linked_failed_emails}")
    logger.info(f"  - Remove Failed Rows: {remove_failed_rows}")

    results = {
        'guard_purged_count': 0,
        'guard_purge_failures': 0,
        'failed_purged_count': 0,
        'failed_purge_failures': 0,
        'failed_rows_removed': 0,
        'failed_rows_remove_errors': 0,
        'errors': []
    }
    
    guard_emails_to_purge = []
    failed_emails_to_purge = []
    
    # Fetch emails to purge without keeping connection open
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.execute('PRAGMA foreign_keys = ON;')
        cursor = conn.cursor()
        
        # --- 1. Get Guard-Enabled Emails ---
        if purge_linked_guard_enabled_emails:
            query_guard = """
                SELECT hme.hidemyemail_mail_id
                FROM hidemyemail_mails hme
                JOIN steam_accounts sa ON hme.hidemyemail_mail_id = sa.email
                WHERE sa.guard_enabled = 1 AND hme.state != 'deleted'
            """
            cursor.execute(query_guard)
            guard_emails_to_purge = [row[0] for row in cursor.fetchall()]

        # --- 2. Get Failed/Unverified Emails ---
        if purge_linked_failed_emails:
            query_failed = """
                SELECT hidemyemail_mail_id
                FROM hidemyemail_mails
                WHERE steam_linked = 1 AND verified = 0 AND state != 'deleted'
            """
            cursor.execute(query_failed)
            failed_emails_to_purge = [row[0] for row in cursor.fetchall()]
        
        conn.close()
    
    except sqlite3.Error as e:
        logger.error(f"\n✗✗✗ CRITICAL DATABASE ERROR: {e} ✗✗✗")
        results['errors'].append(f"Critical DB error: {e}")
        return results
    
    # Now process the emails (connections will be opened/closed inside deactivate_and_delete)
    failed_emails_to_remove = []  # Collect successful purges for row removal
    
    # --- 1. Purge Guard-Enabled Emails ---
    if purge_linked_guard_enabled_emails:
        logger.info("\n[Phase 1: Purging Guard-Enabled Emails]")
        logger.info(f"Found {len(guard_emails_to_purge)} guard-enabled email(s) to purge.")

        for email_id in guard_emails_to_purge:
            logger.info(f"\nProcessing guard-enabled email: {email_id}")
            res = deactivate_and_delete(email_id)
            if res.get('delete_success'):
                results['guard_purged_count'] += 1
            else:
                results['guard_purge_failures'] += 1
                results['errors'].append(f"Failed to purge {email_id}: {res.get('delete_message')}")

    # --- 2. Purge Failed/Unverified Emails ---
    if purge_linked_failed_emails:
        logger.info("\n[Phase 2: Purging Failed/Unverified Emails]")
        logger.info(f"Found {len(failed_emails_to_purge)} failed/unverified email(s) to purge.")

        for email_id in failed_emails_to_purge:
            logger.info(f"\nProcessing failed/unverified email: {email_id}")
            res = deactivate_and_delete(email_id)
            
            if res.get('delete_success'):
                results['failed_purged_count'] += 1
                
                # Collect for row removal
                if remove_failed_rows:
                    failed_emails_to_remove.append(email_id)
            else:
                results['failed_purge_failures'] += 1
                results['errors'].append(f"Failed to purge {email_id}: {res.get('delete_message')}")
    
    # --- 3. Remove Failed Rows ---
    if remove_failed_rows and failed_emails_to_remove:
        try:
            conn = sqlite3.connect(DB_FILE)
            conn.execute('PRAGMA foreign_keys = ON;')
            cursor = conn.cursor()
            
            for email_id in failed_emails_to_remove:
                print(f"  -> Removing row for {email_id} from database...")
                try:
                    cursor.execute(
                        'DELETE FROM hidemyemail_mails WHERE hidemyemail_mail_id = ?',
                        (email_id,)
                    )
                    print("  ✓ Row removed.")
                    results['failed_rows_removed'] += 1
                except sqlite3.Error as e:
                    print(f"  ✗ Error removing row for {email_id}: {e}")
                    results['failed_rows_remove_errors'] += 1
                    results['errors'].append(f"Failed to remove row {email_id}: {e}")
            
            conn.commit()
            conn.close()
        
        except sqlite3.Error as e:
            print(f"\n✗✗✗ CRITICAL DATABASE ERROR during row removal: {e} ✗✗✗")
            results['errors'].append(f"Critical DB error during removal: {e}")
        except Exception as e:
            print(f"\n✗✗✗ UNEXPECTED ERROR during row removal: {e} ✗✗✗")
            results['errors'].append(f"Unexpected error during removal: {e}")

    # --- 4. Final Cleanup: Remove any remaining failed/unverified rows ---
    if remove_failed_rows:
        print("\n[Phase 3: Final Cleanup - Removing Remaining Failed Rows]")
        try:
            conn = sqlite3.connect(DB_FILE)
            conn.execute('PRAGMA foreign_keys = ON;')
            cursor = conn.cursor()
            
            # Find any remaining rows with steam_linked=1 and verified=0
            cursor.execute(
                'SELECT hidemyemail_mail_id FROM hidemyemail_mails WHERE steam_linked = 1 AND verified = 0'
            )
            remaining_failed_rows = cursor.fetchall()
            
            if remaining_failed_rows:
                print(f"Found {len(remaining_failed_rows)} remaining failed/unverified row(s) to clean up.")
                for (email_id,) in remaining_failed_rows:
                    print(f"  -> Removing remaining failed row for {email_id}...")
                    try:
                        cursor.execute(
                            'DELETE FROM hidemyemail_mails WHERE hidemyemail_mail_id = ?',
                            (email_id,)
                        )
                        print("  ✓ Row removed.")
                        results['failed_rows_removed'] += 1
                    except sqlite3.Error as e:
                        print(f"  ✗ Error removing remaining row for {email_id}: {e}")
                        results['failed_rows_remove_errors'] += 1
                        results['errors'].append(f"Failed to remove remaining row {email_id}: {e}")
                
                conn.commit()
            else:
                print("No remaining failed/unverified rows found.")
            
            conn.close()
        
        except sqlite3.Error as e:
            print(f"\n✗✗✗ CRITICAL DATABASE ERROR during final cleanup: {e} ✗✗✗")
            results['errors'].append(f"Critical DB error during final cleanup: {e}")
        except Exception as e:
            print(f"\n✗✗✗ UNEXPECTED ERROR during final cleanup: {e} ✗✗✗")
            results['errors'].append(f"Unexpected error during final cleanup: {e}")

    # --- 5. Final Report ---
    print("🏁 PURGE OPERATION COMPLETE 🏁")

    print("Summary:")
    if purge_linked_guard_enabled_emails:
        print(f"  Guard-Enabled Emails Purged: {results['guard_purged_count']}")
        print(f"  Guard-Enabled Purge Failures: {results['guard_purge_failures']}")
    if purge_linked_failed_emails:
        print(f"  Failed/Unverified Emails Purged: {results['failed_purged_count']}")
        print(f"  Failed/Unverified Purge Failures: {results['failed_purge_failures']}")
        if remove_failed_rows:
            print(f"  Failed Rows Removed from DB: {results['failed_rows_removed']}")
            print(f"  Failed Row Remove Errors: {results['failed_rows_remove_errors']}")
    
    if results['errors']:
        print("\nErrors Encountered:")
        for err in results['errors']:
            print(f"  - {err}")
    
    print(f"{'='*80}")
    return results

# Example of how to run (optional, for testing)
if __name__ == "__main__":
    purge()
    
    print("delete.py loaded. Includes delete_hidemyemail, deactivate_and_delete, and purge.")