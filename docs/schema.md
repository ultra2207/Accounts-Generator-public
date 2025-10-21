# Database Schema

This document describes the complete structure of the Accounts-Generator SQLite database (`C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\database\database.db`).

## Overview

The database is designed to manage:
1. **iCloud accounts** and their associated HideMyEmail addresses
2. **Steam accounts** created for various purposes
3. Relationships between iCloud emails, HideMyEmail addresses, and Steam accounts

### Database Configuration

- **Type**: SQLite3
- **Location**: `C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\database\database.db`
- **PRAGMA Settings**:
  - `foreign_keys = ON`: Foreign key constraints are enforced
  - `journal_mode = WAL`: Write-Ahead Logging enabled for better concurrency

---

## Tables

### 1. `icloud_mails`

Stores iCloud account information and tracks generated HideMyEmail addresses.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `mail_id` | TEXT | PRIMARY KEY | Unique iCloud email address |
| `app_password` | TEXT | NOT NULL | App-specific password for authentication |
| `password` | TEXT | NULLABLE | Main account password (optional) |
| `signup_mail` | TEXT | NULLABLE | Alternative signup email (optional) |
| `num_hidemyemail_mails` | INTEGER | DEFAULT 0, CHECK (0-740) | Counter of active/inactive HideMyEmail addresses |
| `cookie` | TEXT | NULLABLE | Session cookie for iCloud authentication |

**Notes**:
- `num_hidemyemail_mails` is automatically maintained by database triggers
- Maximum of 740 HideMyEmail addresses per iCloud account (Apple's limit)
- Only counts emails in `active` or `inactive` state (excludes `deleted`)

---

### 2. `hidemyemail_mails`

Stores HideMyEmail addresses generated from iCloud accounts.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `hidemyemail_mail_id` | TEXT | PRIMARY KEY | Unique HideMyEmail address |
| `icloud_mail` | TEXT | NOT NULL, FOREIGN KEY | Reference to parent iCloud account |
| `steam_linked` | INTEGER | DEFAULT 0, CHECK (0 or 1) | Whether linked to a Steam account (boolean) |
| `verified` | INTEGER | DEFAULT 0, CHECK (0 or 1) | Whether email is verified (boolean) |
| `state` | TEXT | DEFAULT 'active', CHECK (active\|inactive\|deleted) | Email state: active, inactive, or deleted |
| `anonymousId` | TEXT | NULLABLE | Anonymous identifier for the email |

**Foreign Key**:
- `icloud_mail` → `icloud_mails.mail_id`

---

### 3. `steam_accounts`

Stores Steam accounts created/managed by the system.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `steam_id` | TEXT | PRIMARY KEY | Unique Steam account ID |
| `username` | TEXT | NOT NULL | Steam username |
| `password` | TEXT | NOT NULL | Steam account password |
| `email` | TEXT | NOT NULL, FOREIGN KEY | HideMyEmail address linked to the account |
| `creation_date` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Account creation timestamp |
| `verified` | INTEGER | DEFAULT 0, CHECK (0 or 1) | Whether email is verified (boolean) |
| `guard_enabled` | INTEGER | DEFAULT 0, CHECK (0 or 1) | Whether Steam Guard is enabled (boolean) |
| `shared_secret` | TEXT | NULLABLE | Steam Guard shared secret for 2FA |
| `identity_secret` | TEXT | NULLABLE | Steam Guard identity secret |
| `revocation_code` | TEXT | NULLABLE | Steam Guard revocation/recovery code |

**Foreign Key**:
- `email` → `hidemyemail_mails.hidemyemail_mail_id`

---

## Database Triggers

Triggers automatically maintain data consistency and enforce business rules:

### 1. `update_hidemyemail_count_on_insert`
- **Trigger**: AFTER INSERT ON `hidemyemail_mails`
- **Action**: Updates `icloud_mails.num_hidemyemail_mails` by counting all active/inactive emails
- **Purpose**: Maintain accurate count when new HideMyEmail addresses are added

### 2. `update_hidemyemail_count_on_delete`
- **Trigger**: AFTER DELETE ON `hidemyemail_mails`
- **Action**: Updates `icloud_mails.num_hidemyemail_mails` by counting all active/inactive emails
- **Purpose**: Maintain accurate count when HideMyEmail addresses are deleted

### 3. `update_hidemyemail_count_on_state_change`
- **Trigger**: AFTER UPDATE OF `state` ON `hidemyemail_mails`
- **Action**: Updates `icloud_mails.num_hidemyemail_mails` by counting all active/inactive emails
- **Purpose**: Ensure count excludes emails marked as deleted

### 4. `check_hidemyemail_limit`
- **Trigger**: BEFORE INSERT ON `hidemyemail_mails`
- **Action**: Raises an error if attempting to exceed 740 HideMyEmail limit
- **Purpose**: Prevent violating Apple's 740 HideMyEmail address limit per account
- **Error Message**: "HideMyEmail limit reached for this iCloud account (max 740)"

---

## Entity Relationships

```
┌─────────────────────┐
│   icloud_mails      │
├─────────────────────┤
│ mail_id (PK)        │
│ app_password        │
│ password            │
│ signup_mail         │
│ num_hidemyemail_... │
│ cookie              │
└────────┬────────────┘
         │ (1:N)
         │
         ▼
┌─────────────────────────────┐
│  hidemyemail_mails          │
├─────────────────────────────┤
│ hidemyemail_mail_id (PK)    │
│ icloud_mail (FK) ──────────→│ icloud_mails.mail_id
│ steam_linked                │
│ verified                    │
│ state                       │
│ anonymousId                 │
└────────┬────────────────────┘
         │ (1:N)
         │
         ▼
┌──────────────────────────────┐
│   steam_accounts             │
├──────────────────────────────┤
│ steam_id (PK)                │
│ username                     │
│ password                     │
│ email (FK) ───────────────→  │ hidemyemail_mails.hidemyemail_mail_id
│ creation_date                │
│ verified                     │
│ guard_enabled                │
│ shared_secret                │
│ identity_secret              │
│ revocation_code              │
└──────────────────────────────┘
```

---

## Key Constraints & Rules

1. **Foreign Key Enforcement**: Enabled globally for referential integrity
2. **HideMyEmail Limit**: Maximum 740 addresses per iCloud account (enforced by trigger)
3. **Boolean Fields**: Use integers (0 = false, 1 = true) for `steam_linked`, `verified`, `guard_enabled`
4. **State Values**: Only `'active'`, `'inactive'`, or `'deleted'` allowed
5. **Cascade Logic**: 
   - Deleting an `icloud_mails` entry would violate FK constraint (prevented)
   - Deleting a `hidemyemail_mails` entry triggers count update

---

## Usage Patterns

### Finding unused HideMyEmail addresses
```sql
SELECT hidemyemail_mail_id, icloud_mail
FROM hidemyemail_mails
WHERE steam_linked = 0 AND state = 'active'
ORDER BY rowid ASC
LIMIT 1;
```

### Getting active iCloud accounts with available emails
```sql
SELECT DISTINCT im.mail_id
FROM icloud_mails im
WHERE im.num_hidemyemail_mails > 0;
```

### Getting Steam accounts without Steam Guard
```sql
SELECT steam_id, username, password, email, verified, guard_enabled
FROM steam_accounts
WHERE guard_enabled = 0
ORDER BY creation_date ASC;
```

### Linking a HideMyEmail to Steam
```sql
UPDATE hidemyemail_mails
SET steam_linked = 1
WHERE hidemyemail_mail_id = ?;
```

### Marking a HideMyEmail as deleted
```sql
UPDATE hidemyemail_mails
SET state = 'deleted'
WHERE hidemyemail_mail_id = ?;
```

---

## Database Maintenance

- **Backup**: Regularly backup `database.db` file
- **WAL Mode**: Automatic checkpoint files (`database.db-shm`, `database.db-wal`) may exist during operations
- **Integrity**: Run `PRAGMA integrity_check;` periodically to detect corruption
- **Optimization**: Run `VACUUM;` after bulk deletions to reclaim space
