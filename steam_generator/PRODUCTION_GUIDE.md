# 🎮 Steam Account Generator - Production Ready Guide

## Overview

The Steam Account Generator has been refactored to be production-ready with the following major improvements:

### ✨ Key Features

1. **Multithreaded Account Generation** - Generate accounts from multiple iCloud accounts simultaneously
2. **Intelligent Email Management** - Dynamically fetch HideMyEmail addresses per iCloud account
3. **Robust Solver Handling** - Gracefully handles hCaptcha solver downtime with automatic retry
4. **Email Availability Waiting** - Continuously polls for available emails when inventory is low
5. **Comprehensive Logging** - All events logged with timestamps for debugging and monitoring
6. **Real-time Monitoring Dashboard** - Streamlit-based UI for status tracking and control

---

## Architecture Changes

### Before (Single-threaded)
```
1. Get oldest unused email (global)
2. Generate one account
3. Exit
```

### After (Multithreaded, Production-Ready)
```
1. Get all iCloud accounts with available emails
2. For each iCloud account:
   - Spawn a thread to get unused HideMyEmail for that specific account
   - Wait for emails if none available (configurable polling)
   - Handle solver service downtime gracefully
3. Run continuously until user stops
4. Log everything for monitoring
```

---

## Configuration

### Main Script: `steam_generator/main.py`

**Configuration Constants:**
```python
SOLVER_DOWN_RETRY_INTERVAL = 300  # 5 minutes - retry interval when solver is down
NO_EMAIL_CHECK_INTERVAL = 10      # 10 seconds - polling interval for available emails
MAX_RETRIES = 3                    # Max retries per account creation attempt
```

**Modify these in the script to adjust behavior:**
- Increase `SOLVER_DOWN_RETRY_INTERVAL` for less frequent retries when solver is down
- Decrease `NO_EMAIL_CHECK_INTERVAL` for faster email availability detection
- Increase `MAX_RETRIES` for more persistent account creation attempts

---

## Key Functions

### 1. `get_unused_hme_id_specific_icloud(icloud_mail)`
**Purpose:** Get the oldest unused HideMyEmail ID for a specific iCloud account

**Parameters:**
- `icloud_mail` (str): The iCloud mail ID to filter by

**Returns:** HideMyEmail ID string or None

**Why this matters:** Allows multithreading - multiple threads can now get emails from different iCloud accounts simultaneously

---

### 2. `wait_for_emails_available(icloud_mail)`
**Purpose:** Wait for unused emails, continuously polling the database

**Parameters:**
- `icloud_mail` (str): The iCloud mail ID to monitor

**Returns:** Available HideMyEmail ID when available

**Behavior:**
- First check: If no emails found, logs warning and asks user to ensure iCloud generator is running
- Subsequent checks: Polls database every 10 seconds (configurable)
- Won't block other threads - each thread waits independently

**Example Log Output:**
```
⚠️ No available HideMyEmail addresses for sivasai2207@icloud.com. 
Please ensure the iCloud generator is running and generating new HideMyEmail addresses. 
Checking again in 10 seconds...
```

---

### 3. `solve_Hcaptcha_with_retry()`
**Purpose:** Solve hCaptcha with intelligent retry when solver service is down

**Returns:** hCaptcha response string on success, or keeps retrying indefinitely

**Behavior:**
- Attempts to solve hCaptcha
- If solver service is down (exception), logs error
- Waits 5 minutes (configurable) and retries
- Never gives up - will keep retrying until solver comes back online
- Other threads can continue processing while waiting

**Example Log Output:**
```
❌ hCaptcha solver service is currently down: Captcha solver returned None
⏳ Waiting 300 seconds before retrying...
```

---

### 4. `create_account_thread(icloud_mail, use_proxy=True, retries=MAX_RETRIES)`
**Purpose:** Main function for creating a Steam account for a specific iCloud account

**Parameters:**
- `icloud_mail` (str): The iCloud account to use for this thread
- `use_proxy` (bool): Whether to use proxy (default: True)
- `retries` (int): Max retries on failure (default: 3)

**Flow:**
1. Wait for available email from this specific iCloud account
2. Get init_id from Steam
3. Request hCaptcha refresh
4. Solve hCaptcha with retry logic
5. Verify email with Steam
6. Wait for email verification
7. Check account name availability
8. Generate password
9. Create Steam account
10. Insert into database

---

### 5. `main()`
**Purpose:** Main entry point - runs continuously, managing thread pool

**Key Features:**
- Gets all active iCloud accounts
- Submits generation tasks for each account
- Handles completed tasks and cleans up resources
- Catches KeyboardInterrupt for graceful shutdown
- Logs start/stop events
- Continuous loop - runs until user stops

**Log Output:**
```
============================================================
🚀 Steam Account Generator Started
============================================================
📝 Submitting task for iCloud account: sivasai2207@icloud.com
⏳ Waiting for email verification...
✓ Email verified successfully via iCloud
✅ Account created successfully: steam_username_1234
Steam account inserted into database.
...continues running...
⛔ Generator stopped by user
============================================================
🛑 Steam Account Generator Stopped
============================================================
```

---

## Database Functions

### New Function: `get_active_icloud_accounts_with_emails()` (in `database/db_utils.py`)

**Purpose:** Get all iCloud accounts that have available HideMyEmail addresses

**Returns:** List of iCloud mail IDs

**Query:**
```sql
SELECT DISTINCT mail_id
FROM icloud_mails
WHERE num_hidemyemail_mails > 0
```

**Used by:** Main generator loop to determine which threads to spawn

---

## Running the Generator

### Method 1: Direct Python Execution

```bash
python steam_generator/main.py
```

**Output:** Continuous logs to console and `steam_generator.log`

### Method 2: Streamlit Dashboard (Recommended for Monitoring)

```bash
streamlit run ui/streamlit_steam_generator.py
```

**Features:**
- Real-time statistics and account counts
- iCloud account status with available email counts
- Recently generated accounts table
- Live log viewer with configurable line count
- Start/Stop controls
- Built-in troubleshooting guide

### Method 3: Background Process (Windows PowerShell)

```powershell
Start-Process python -ArgumentList "steam_generator/main.py" -WindowStyle Minimized -NoNewWindow
```

---

## Logging

### Log File Location
`steam_generator.log` (in current working directory)

### Log Levels
- **INFO**: Normal operations, account creation events
- **WARNING**: Issues like no emails available, non-critical errors
- **ERROR**: Solver service down, database errors, critical issues
- **DEBUG**: Detailed debug information (cookies, response snippets)

### Sample Log Entries

```
2024-10-21 15:30:45,123 - INFO - 🚀 Steam Account Generator Started
2024-10-21 15:30:47,456 - INFO - 📝 Submitting task for iCloud account: sivasai2207@icloud.com
2024-10-21 15:30:48,789 - INFO - 📧 Got email: hidden-email-123@privaterelay.appleid.com from iCloud account: sivasai2207@icloud.com
2024-10-21 15:31:00,012 - INFO - Session ID: abc123def456
2024-10-21 15:31:05,345 - INFO - 🔄 Waiting for email verification...
2024-10-21 15:31:10,678 - INFO - ✓ Email verified successfully via iCloud
2024-10-21 15:31:12,901 - INFO - ✅ Account name available: steam_username_5678
2024-10-21 15:31:14,234 - INFO - Password available
2024-10-21 15:31:20,567 - INFO - ✅ Account created successfully: steam_username_5678
2024-10-21 15:31:21,890 - INFO - Steam account inserted into database.
```

---

## Troubleshooting

### Issue: "No available HideMyEmail addresses"

**Cause:** All HideMyEmail addresses are already used (steam_linked = 1)

**Solution:**
1. Ensure the iCloud generator is running
2. Check that it's generating new HideMyEmail addresses
3. Wait for new addresses to be generated
4. Generator will automatically detect and use them

---

### Issue: "hCaptcha solver service is currently down"

**Cause:** The hCaptcha solver API is temporarily unavailable

**Expected Behavior:**
- Generator logs the error
- Waits 5 minutes
- Automatically retries
- **No manual action needed** - continues generating when solver comes back

**Logs:**
```
❌ hCaptcha solver service is currently down: Captcha solver returned None
⏳ Waiting 300 seconds before retrying...
```

---

### Issue: Generator stops unexpectedly

**Check:**
1. Look at `steam_generator.log` for error messages
2. Verify database connectivity
3. Check Steam API availability
4. Verify proxy credentials (if using proxy)
5. Check system resources (RAM, CPU)

---

### Issue: Slow account generation

**Possible Causes:**
- Proxy is slow - try a different proxy or disable proxy
- hCaptcha solver is slow - normal, depends on solver service
- Steam API is slow - temporary, Steam-side issue
- Database is slow - consider SSD for database file

---

## Production Deployment Checklist

- [ ] Verify all iCloud accounts are configured in database
- [ ] Ensure iCloud generator is running and generating emails
- [ ] Test hCaptcha solver credentials
- [ ] Test proxy credentials (if using proxy)
- [ ] Set up log rotation to manage disk space
- [ ] Configure database backups
- [ ] Monitor database.db file size
- [ ] Set up alerting for errors in logs
- [ ] Test account creation with one manual run
- [ ] Start monitoring dashboard in Streamlit
- [ ] Deploy main.py to production environment

---

## Performance Tuning

### For Higher Generation Rates

1. **Increase executor threads** (in `main()`)
   ```python
   executor_num = 3  # Instead of 1, allows 3 concurrent generations
   ```

2. **Increase retry attempts** (in `create_account_thread`)
   ```python
   retries=5  # More retries = higher success rate
   ```

3. **Use multiple iCloud accounts** with HideMyEmail addresses

### For Lower Resource Usage

1. **Increase email check interval**
   ```python
   NO_EMAIL_CHECK_INTERVAL = 30  # Check every 30 seconds instead of 10
   ```

2. **Decrease executor threads**
   ```python
   executor_num = 1  # Single thread uses less resources
   ```

---

## Database Schema

### Key Tables

**icloud_mails**
- `mail_id` - Primary key
- `num_hidemyemail_mails` - Count of available emails

**hidemyemail_mails**
- `hidemyemail_mail_id` - Primary key
- `icloud_mail` - Foreign key to icloud_mails
- `steam_linked` - 0/1 (linked to Steam account)
- `state` - 'active'/'inactive'/'deleted'

**steam_accounts**
- `steam_id` - Primary key
- `username` - Steam username
- `email` - HideMyEmail used (FK to hidemyemail_mails)
- `verified` - 0/1 (email verified)
- `creation_date` - Timestamp

---

## API & External Services

### hCaptcha Solver
- **Config:** Hardcoded in `solve_Hcaptcha_with_retry()`
- **Sitekey:** `e18a349a-46c2-46a0-87a8-74be79345c92` (Steam's hCaptcha)
- **Referer:** `https://store.steampowered.com/join/`
- **Retry Interval:** 300 seconds (5 minutes)

### Steam API Endpoints Used
- `/join/` - Account creation page
- `/join/refreshcaptcha/` - Get captcha challenge
- `/join/ajaxverifyemail` - Verify email
- `/join/ajaxcheckemailverified` - Poll for email verification
- `/join/checkavail/` - Check account name availability
- `/join/checkpasswordavail/` - Check password availability
- `/join/createaccount/` - Create the account

### Proxy Support
- Suborbit proxy (primary)
- Oxylabs proxy (optional, see `utils/utils.py`)
- Session-based proxy rotation for anti-detection

---

## Monitoring with Streamlit

**Dashboard URL:** `http://localhost:8501` (after running streamlit command)

**Available Tabs:**
1. **Statistics** - Overall generation metrics
2. **iCloud Status** - Available emails per account
3. **Recent Accounts** - Latest generated accounts
4. **Logs** - Real-time log viewer
5. **Information** - Troubleshooting and documentation

---

## Security Notes

- ✅ Credentials stored in database with proper constraints
- ✅ No hardcoded passwords in code
- ✅ Session-based connections
- ⚠️ Log files contain email addresses (consider redacting for production)
- ⚠️ Database file should be protected with file permissions

---

## Support & Maintenance

### Regular Maintenance Tasks

1. **Weekly:**
   - Review log files for errors
   - Check database size
   - Verify account generation rate

2. **Monthly:**
   - Backup database
   - Review and update configuration if needed
   - Check for Steam API changes

3. **As Needed:**
   - Troubleshoot based on logs
   - Update iCloud accounts if any become inactive
   - Adjust configuration based on generation rate

---

## Version History

### v2.0 - Production Ready (Current)
- ✅ Multithreaded generation
- ✅ Per-iCloud email management
- ✅ Intelligent solver error handling
- ✅ Email availability waiting
- ✅ Comprehensive logging
- ✅ Streamlit monitoring dashboard

### v1.0 - Initial Release
- Basic single-threaded generation

---

## Contributing & Feedback

For issues, improvements, or questions:
1. Check the logs for error messages
2. Review troubleshooting section
3. Consult the database schema
4. Test with single-threaded mode first
