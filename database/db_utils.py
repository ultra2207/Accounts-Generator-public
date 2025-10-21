import sqlite3
import sys
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")

from utils.logger import get_custom_logger

logger = get_custom_logger()

DB_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\database\database.db"

def create_icloud_tables():
    """Create the initial iCloud and HideMyEmail tables."""
    conn = sqlite3.connect(DB_FILE)
    conn.execute('PRAGMA foreign_keys = ON;')  # Enable foreign keys
    conn.execute('PRAGMA journal_mode = WAL;')  # Enable WAL for better concurrency

    # Create icloud_mails table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS icloud_mails (
            mail_id TEXT PRIMARY KEY,
            app_password TEXT NOT NULL,
            password TEXT,
            signup_mail TEXT,
            num_hidemyemail_mails INTEGER DEFAULT 0 CHECK (num_hidemyemail_mails >= 0 AND num_hidemyemail_mails <= 740),
            cookie TEXT
        );
    ''')

    # Create hidemyemail_mails table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS hidemyemail_mails (
            hidemyemail_mail_id TEXT PRIMARY KEY,
            icloud_mail TEXT NOT NULL,
            steam_linked INTEGER DEFAULT 0 CHECK (steam_linked IN (0, 1)),
            verified INTEGER DEFAULT 0 CHECK (verified IN (0, 1)),
            state TEXT DEFAULT 'active' CHECK (state IN ('active', 'inactive', 'deleted')),
            FOREIGN KEY (icloud_mail) REFERENCES icloud_mails (mail_id)
        );
    ''')

    # Create trigger to update num_hidemyemail_mails when a new email is added
    # This counts all active and inactive hidemyemail IDs with that foreign key
    conn.execute('''
        CREATE TRIGGER IF NOT EXISTS update_hidemyemail_count_on_insert
        AFTER INSERT ON hidemyemail_mails
        FOR EACH ROW
        BEGIN
            UPDATE icloud_mails
            SET num_hidemyemail_mails = (
                SELECT COUNT(*) FROM hidemyemail_mails 
                WHERE icloud_mail = NEW.icloud_mail
                AND state IN ('active', 'inactive')
            )
            WHERE mail_id = NEW.icloud_mail;
        END;
    ''')

    # Create trigger to update num_hidemyemail_mails when an email is deleted
    # This counts all active and inactive hidemyemail IDs with that foreign key
    conn.execute('''
        CREATE TRIGGER IF NOT EXISTS update_hidemyemail_count_on_delete
        AFTER DELETE ON hidemyemail_mails
        FOR EACH ROW
        BEGIN
            UPDATE icloud_mails
            SET num_hidemyemail_mails = (
                SELECT COUNT(*) FROM hidemyemail_mails 
                WHERE icloud_mail = OLD.icloud_mail
                AND state IN ('active', 'inactive')
            )
            WHERE mail_id = OLD.icloud_mail;
        END;
    ''')

    # Create trigger to update num_hidemyemail_mails when state changes to 'deleted'
    # This ensures that when emails are marked as deleted, they're excluded from the count
    conn.execute('''
        CREATE TRIGGER IF NOT EXISTS update_hidemyemail_count_on_state_change
        AFTER UPDATE OF state ON hidemyemail_mails
        FOR EACH ROW
        BEGIN
            UPDATE icloud_mails
            SET num_hidemyemail_mails = (
                SELECT COUNT(*) FROM hidemyemail_mails 
                WHERE icloud_mail = NEW.icloud_mail
                AND state IN ('active', 'inactive')
            )
            WHERE mail_id = NEW.icloud_mail;
        END;
    ''')

    # Create trigger to prevent insertion if limit is reached
    conn.execute('''
        CREATE TRIGGER IF NOT EXISTS check_hidemyemail_limit
        BEFORE INSERT ON hidemyemail_mails
        FOR EACH ROW
        BEGIN
            SELECT RAISE(ABORT, 'HideMyEmail limit reached for this iCloud account (max 740)')
            WHERE (SELECT num_hidemyemail_mails FROM icloud_mails WHERE mail_id = NEW.icloud_mail) >= 740;
        END;
    ''')

    conn.commit()
    conn.close()
    logger.info("Tables and triggers created successfully.")

def update_icloud_mails():
    """Read icloud_mails.csv and insert/update the icloud_mails table."""
    csv_file = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\icloud_generator\hidemyemail-generator\icloud_mails.csv"
    
    conn = sqlite3.connect(DB_FILE)
    conn.execute('PRAGMA foreign_keys = ON;')
    
    with open(csv_file, 'r') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split(',')
            if len(parts) != 2:
                logger.warning(f"Skipping invalid line: {line}")
                continue
            mail_id, app_password = parts
            # Insert or ignore if exists
            conn.execute('''
                INSERT OR IGNORE INTO icloud_mails (mail_id, app_password, password, linked_outlook)
                VALUES (?, ?, NULL, NULL)
            ''', (mail_id, app_password))
    
    conn.commit()
    conn.close()
    logger.info("iCloud mails updated successfully.")


def create_steam_account_database():
    """Create the steam_accounts table to store Steam account information."""
    conn = sqlite3.connect(DB_FILE)
    conn.execute('PRAGMA foreign_keys = ON;')
    
    # Create steam_accounts table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS steam_accounts (
            steam_id TEXT PRIMARY KEY,
            username TEXT NOT NULL,
            password TEXT NOT NULL,
            email TEXT NOT NULL,
            creation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            verified INTEGER DEFAULT 0 CHECK (verified IN (0, 1)),
            guard_enabled INTEGER DEFAULT 0 CHECK (guard_enabled IN (0, 1)),
            shared_secret TEXT,
            identity_secret TEXT,
            revocation_code TEXT,
            FOREIGN KEY (email) REFERENCES hidemyemail_mails (hidemyemail_mail_id)
        );
    ''')
    
    conn.commit()
    conn.close()
    logger.info("Steam accounts table created successfully.")


def insert_steam_account(steam_id, username, password, email, verified=0, 
                         guard_enabled=0, shared_secret=None, 
                         identity_secret=None, revocation_code=None):
    """
    Insert a new Steam account into the database.
    
    Args:
        steam_id: Steam account ID
        username: Steam username
        password: Account password
        email: HideMyEmail address linked to the account
        verified: Whether the email is verified (0 or 1)
        guard_enabled: Whether Steam Guard is enabled (0 or 1)
        shared_secret: Steam Guard shared secret
        identity_secret: Steam Guard identity secret
        revocation_code: Steam Guard revocation code
    
    Returns:
        True if successful, False otherwise
    """
    conn = sqlite3.connect(DB_FILE)
    conn.execute('PRAGMA foreign_keys = ON;')
    
    try:
        conn.execute('''
            INSERT INTO steam_accounts 
            (steam_id, username, password, email, verified, guard_enabled, 
             shared_secret, identity_secret, revocation_code)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (steam_id, username, password, email, verified, guard_enabled,
              shared_secret, identity_secret, revocation_code))
        
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError as e:
        logger.error(f"Error inserting steam account: {e}")
        conn.close()
        return False


def get_oldest_unused_email():
    """
    Get the oldest unused HideMyEmail address that is not linked to Steam.
    
    Returns:
        Dictionary with email_id and icloud_mail, or None if no email is available
    """
    conn = sqlite3.connect(DB_FILE)
    conn.execute('PRAGMA foreign_keys = ON;')
    cursor = conn.cursor()
    
    query = '''
        SELECT hidemyemail_mail_id, icloud_mail
        FROM hidemyemail_mails
        WHERE steam_linked = 0 
          AND state = 'active'
        ORDER BY rowid ASC
        LIMIT 1
    '''
    
    cursor.execute(query)
    result = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    if result:
        hidemyemail_mail_id, icloud_mail = result
        return {
            "email_id": hidemyemail_mail_id,
            "icloud_mail": icloud_mail
        }
    else:
        return None


def update_email_used_status(email_id, used=True):
    """
    Update the steam_linked status of a HideMyEmail address.
    
    Args:
        email_id: The HideMyEmail address to update
        used: Whether the email is now linked to Steam (default True)
    
    Returns:
        True if successful, False otherwise
    """
    conn = sqlite3.connect(DB_FILE)
    conn.execute('PRAGMA foreign_keys = ON;')
    
    try:
        steam_linked_value = 1 if used else 0
        conn.execute('''
            UPDATE hidemyemail_mails
            SET steam_linked = ?
            WHERE hidemyemail_mail_id = ?
        ''', (steam_linked_value, email_id))
        
        conn.commit()
        rows_affected = conn.total_changes
        conn.close()
        
        if rows_affected > 0:
            return True
        else:
            logger.warning(f"No email found with id: {email_id}")
            return False
    except sqlite3.Error as e:
        logger.error(f"Error updating email used status: {e}")
        conn.close()
        return False


def update_email_verification_status(email_id, verified=True):
    """
    Update the verification status of a HideMyEmail address.
    
    Args:
        email_id: The HideMyEmail address to update
        verified: Whether the email is now verified (default True)
    
    Returns:
        True if successful, False otherwise
    """
    conn = sqlite3.connect(DB_FILE)
    conn.execute('PRAGMA foreign_keys = ON;')
    
    try:
        verified_value = 1 if verified else 0
        conn.execute('''
            UPDATE hidemyemail_mails
            SET verified = ?
            WHERE hidemyemail_mail_id = ?
        ''', (verified_value, email_id))
        
        conn.commit()
        rows_affected = conn.total_changes
        conn.close()
        
        if rows_affected > 0:
            return True
        else:
            logger.warning(f"No email found with id: {email_id}")
            return False
    except sqlite3.Error as e:
        logger.error(f"Error updating email verification status: {e}")
        conn.close()
        return False


def add_anonymous_id_column():
    """Add anonymousId column to hidemyemail_mails table if it doesn't exist."""
    conn = sqlite3.connect(DB_FILE)
    conn.execute('PRAGMA foreign_keys = ON;')
    cursor = conn.cursor()
    
    try:
        # Check if the column already exists
        cursor.execute("PRAGMA table_info(hidemyemail_mails)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'anonymousId' not in columns:
            # Add the column
            conn.execute('''
                ALTER TABLE hidemyemail_mails
                ADD COLUMN anonymousId TEXT
            ''')
            conn.commit()
            logger.info("Successfully added anonymousId column to hidemyemail_mails table.")
        else:
            logger.info("anonymousId column already exists.")
    
    except sqlite3.Error as e:
        logger.error(f"Error adding anonymousId column: {e}")
    finally:
        conn.close()


def get_active_icloud_accounts_with_emails():
    """
    Get list of active iCloud accounts that have available HideMyEmail addresses.
    
    Returns:
        List of iCloud mail IDs
    """
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.execute('PRAGMA foreign_keys = ON;')
        cursor = conn.cursor()
        
        query = '''
            SELECT DISTINCT im.mail_id
            FROM icloud_mails im
            WHERE im.num_hidemyemail_mails > 0
        '''
        
        cursor.execute(query)
        results = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return [row[0] for row in results] if results else []
    except sqlite3.Error as e:
        logger.error(f"Error getting active iCloud accounts: {e}")
        return []


def get_accounts_without_guard():
    """
    Get all Steam accounts that have guard_enabled = 0 (Steam Guard not yet set up).
    
    Returns:
        List of dictionaries containing account details with keys:
        - steam_id, username, password, email, verified, guard_enabled
    """
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.execute('PRAGMA foreign_keys = ON;')
        cursor = conn.cursor()
        
        query = '''
            SELECT steam_id, username, password, email, verified, guard_enabled
            FROM steam_accounts
            WHERE guard_enabled = 0
            ORDER BY creation_date ASC
        '''
        
        cursor.execute(query)
        results = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        accounts = []
        if results:
            for row in results:
                accounts.append({
                    'steam_id': row[0],
                    'username': row[1],
                    'password': row[2],
                    'email': row[3],
                    'verified': row[4],
                    'guard_enabled': row[5]
                })
        
        return accounts
    except sqlite3.Error as e:
        logger.error(f"Error getting accounts without guard: {e}")
        return []


def update_account_guard_enabled(username, guard_enabled=1, shared_secret=None, 
                                 identity_secret=None, revocation_code=None):
    """
    Update the guard_enabled status and secrets for a Steam account after successful setup.
    
    Args:
        username: Steam account username (used as primary key)
        guard_enabled: Whether Steam Guard is now enabled (default 1)
        shared_secret: Steam Guard shared secret
        identity_secret: Steam Guard identity secret
        revocation_code: Steam Guard revocation code
    
    Returns:
        True if successful, False otherwise
    """
    conn = sqlite3.connect(DB_FILE)
    conn.execute('PRAGMA foreign_keys = ON;')
    
    try:
        conn.execute('''
            UPDATE steam_accounts
            SET guard_enabled = ?,
                shared_secret = ?,
                identity_secret = ?,
                revocation_code = ?
            WHERE username = ?
        ''', (guard_enabled, shared_secret, identity_secret, revocation_code, username))
        
        conn.commit()
        rows_affected = conn.total_changes
        conn.close()
        
        if rows_affected > 0:
            return True
        else:
            logger.warning(f"No account found with username: {username}")
            return False
    except sqlite3.Error as e:
        logger.error(f"Error updating account guard status: {e}")
        conn.close()
        return False


if __name__ == "__main__":
    create_icloud_tables()
    create_steam_account_database()
