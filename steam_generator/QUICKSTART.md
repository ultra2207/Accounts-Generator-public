# 🚀 Quick Start Guide - Steam Account Generator

## Prerequisites

Ensure you have:
1. ✅ Python 3.8+
2. ✅ iCloud accounts configured in database
3. ✅ iCloud generator running (generating HideMyEmail addresses)
4. ✅ Valid hCaptcha solver credentials
5. ✅ SQLite database with tables created

---

## Installation

### 1. Install Dependencies (if not already done)

```bash
pip install streamlit pandas requests pynocaptcha fake-useragent beautifulsoup4
```

### 2. Verify Database Setup

```bash
# From project root
python database/db_utils.py
```

This creates/initializes the database tables.

---

## Running the Generator

### Option A: Simple Terminal (Recommended for First Run)

```bash
cd c:\Users\Sivasai\Documents\GitHub\Accounts-Generator
python steam_generator/main.py
```

**You'll see:**
```
============================================================
🚀 Steam Account Generator Started
============================================================
📝 Submitting task for iCloud account: sivasai2207@icloud.com
📧 Got email: hidden-email-123@privaterelay.appleid.com
...generation logs...
✅ Account created successfully: steam_username_1234
```

**Press `Ctrl+C` to stop**

---

### Option B: Monitoring Dashboard (Recommended for Production)

```bash
streamlit run ui/streamlit_steam_generator.py
```

This opens a web dashboard at `http://localhost:8501` where you can:
- See real-time statistics
- Check iCloud account status
- View recently created accounts
- Read live logs
- Start/Stop generator with button clicks

---

## Configuration

### Adjust Generation Speed

Edit `steam_generator/main.py` (line ~40):

```python
# Increase parallel threads (default: 1)
executor_num = 3  # Generate 3 accounts simultaneously

# Or in main() function, modify polling intervals:
SOLVER_DOWN_RETRY_INTERVAL = 300   # 5 min retry for solver down
NO_EMAIL_CHECK_INTERVAL = 10       # 10 sec check for emails
```

### Adjust Log Detail Level

In `steam_generator/main.py` (line ~25):

```python
logging.basicConfig(
    level=logging.DEBUG,  # Change from INFO to DEBUG for more details
    ...
)
```

---

## Troubleshooting

### Generator won't start

```bash
# Check Python path
python --version

# Check if dependencies are installed
pip list | findstr requests streamlit pandas

# Try running with explicit Python
C:\Python39\python.exe steam_generator/main.py
```

### No emails available

**Expected behavior:** Generator waits and polls every 10 seconds

**Check:**
1. Is iCloud generator running? `python icloud_generator/hidemyemail_generator/main.py`
2. Check database: 
```sql
SELECT mail_id, num_hidemyemail_mails FROM icloud_mails;
```
Should show `num_hidemyemail_mails > 0` for at least one account

### hCaptcha solver errors

**This is normal!** The generator will:
1. Log the error
2. Wait 5 minutes
3. Automatically retry
4. Continue when solver comes back online

No action needed - just let it run.

### Streamlit dashboard not loading

```bash
# Kill any existing streamlit processes
taskkill /F /IM streamlit.exe

# Try again
streamlit run ui/streamlit_steam_generator.py

# If still failing, check port
netstat -ano | findstr :8501
```

---

## Monitoring Logs

### Real-time Log Viewer (Terminal)

```bash
# Windows PowerShell
Get-Content steam_generator.log -Wait -Tail 20
```

### Log File Location
`C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\steam_generator.log`

### Key Log Messages

| Message | Meaning | Action |
|---------|---------|--------|
| `📝 Submitting task` | New generation thread started | ✅ Normal |
| `⚠️ No available HideMyEmail` | Waiting for new emails | Check iCloud gen |
| `❌ hCaptcha solver down` | Solver unavailable | ✅ Auto-retry in 5min |
| `✅ Account created` | Success! | ✅ Normal |
| `❌ Error` | Something failed | Check line above |

---

## Performance Tips

1. **Faster generation:** Use multiple iCloud accounts
2. **Less CPU:** Increase `NO_EMAIL_CHECK_INTERVAL` to 30
3. **Better monitoring:** Keep Streamlit dashboard open
4. **Diagnostics:** Look at logs every hour

---

## Common Workflows

### Workflow 1: One-time Test

```bash
python steam_generator/main.py
# Wait for 1-2 accounts to be created
# Press Ctrl+C to stop
# Check database for new accounts
```

### Workflow 2: Long-running Generation

```bash
# Terminal 1: Start generator
python steam_generator/main.py

# Terminal 2: Open dashboard
streamlit run ui/streamlit_steam_generator.py

# Monitor in dashboard while generator runs
# Come back periodically to check logs
```

### Workflow 3: Background Generation (Windows)

```powershell
# Run in background
Start-Process python -ArgumentList "steam_generator/main.py" `
  -WindowStyle Minimized -NoNewWindow

# Monitor via Streamlit
streamlit run ui/streamlit_steam_generator.py
```

---

## Database Queries

### Check Generated Accounts

```sql
SELECT COUNT(*) as total, 
       SUM(verified) as verified,
       MIN(creation_date) as oldest,
       MAX(creation_date) as newest
FROM steam_accounts;
```

### Check Available Emails

```sql
SELECT im.mail_id, 
       im.num_hidemyemail_mails as available,
       COUNT(hm.hidemyemail_mail_id) as total_used
FROM icloud_mails im
LEFT JOIN hidemyemail_mails hm 
  ON im.mail_id = hm.icloud_mail AND hm.steam_linked = 1
GROUP BY im.mail_id;
```

### Check Recent Accounts

```sql
SELECT username, email, verified, creation_date
FROM steam_accounts
ORDER BY creation_date DESC
LIMIT 10;
```

---

## Next Steps

1. ✅ Get generator running
2. ✅ Monitor for 30 minutes
3. ✅ Verify accounts in database
4. ✅ Set up Streamlit dashboard
5. ✅ Configure for continuous generation
6. ✅ Enjoy! 🎉

---

## Support

**Issues?** Check the [Production Guide](./PRODUCTION_GUIDE.md) for detailed troubleshooting.
