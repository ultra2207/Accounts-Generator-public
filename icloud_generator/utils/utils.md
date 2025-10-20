# iCloud Generator Utils Documentation

This document provides short documentation for all functions in the `icloud_generator/utils` folder.

## sync.py

### `fetch_hidemyemail_data()`
Fetches the latest HideMyEmail data directly from Apple's API.

**Returns:** Dictionary with parsed JSON data containing HideMyEmail emails and their status.

**Usage:** `data = fetch_hidemyemail_data()`

### `sync_hidemyemail_mails(icloud_mail, fetch_data)`
Synchronizes the hidemyemail_mails table with real-world data from Apple's API.

**Args:**
- `icloud_mail` (str): The iCloud mail address to sync for
- `fetch_data` (dict): The parsed API response data

**Returns:** Dictionary with sync statistics (added, updated, deleted, unchanged counts).

**Usage:** `stats = sync_hidemyemail_mails("user@icloud.com", fetch_data)`

### `sync_all_accounts()`
Synchronizes HideMyEmail data for all iCloud accounts in the database.

**Returns:** Combined sync statistics for all accounts.

**Usage:** `stats = sync_all_accounts()`

### `sync_for_specific_account(icloud_mail)`
Synchronizes HideMyEmail data for a specific iCloud account.

**Args:**
- `icloud_mail` (str): The iCloud mail address to sync

**Returns:** Sync statistics for the specified account.

**Usage:** `stats = sync_for_specific_account("user@icloud.com")`

## deactivate.py

### `get_hme_info(hidemyemail_id)`
Gets HideMyEmail info from database including anonymousId.

**Args:**
- `hidemyemail_id` (str): The HideMyEmail address

**Returns:** Tuple (hidemyemail_id, icloud_mail, anonymousId, state) or None if not found.

**Usage:** `info = get_hme_info("email@icloud.com")`

### `deactivate_hidemyemail(hidemyemail_id)`
Deactivates a HideMyEmail address via Apple's API and updates database state.

**Args:**
- `hidemyemail_id` (str): The HideMyEmail address to deactivate

**Returns:** Dictionary with success status, message, and API response code.

**Usage:** `result = deactivate_hidemyemail("email@icloud.com")`

## delete.py

### `delete_hidemyemail(hidemyemail_id)`
Deletes a HideMyEmail address via Apple's API and updates database state.

**Args:**
- `hidemyemail_id` (str): The HideMyEmail address to delete

**Returns:** Dictionary with success status, message, and API response code.

**Usage:** `result = delete_hidemyemail("email@icloud.com")`

### `deactivate_and_delete(hidemyemail_id)`
Deactivates and then deletes a HideMyEmail address.

**Args:**
- `hidemyemail_id` (str): The HideMyEmail address to process

**Returns:** Dictionary with deactivate and delete results.

**Usage:** `result = deactivate_and_delete("email@icloud.com")`

### `purge(purge_linked_guard_enabled_emails=True, purge_linked_failed_emails=True, remove_failed_rows=True)`
Purges HideMyEmail addresses based on their link status in the database.

**Args:**
- `purge_linked_guard_enabled_emails` (bool): Whether to purge emails linked to guard-enabled accounts
- `purge_linked_failed_emails` (bool): Whether to purge emails that are steam_linked=1 but verified=0
- `remove_failed_rows` (bool): Whether to remove failed email rows from database after processing

**Returns:** Dictionary with purge operation summary and statistics.

**Usage:** `results = purge()`
