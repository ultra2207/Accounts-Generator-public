import sqlite3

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
    print("Tables and triggers created successfully.")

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
                print(f"Skipping invalid line: {line}")
                continue
            mail_id, app_password = parts
            # Insert or ignore if exists
            conn.execute('''
                INSERT OR IGNORE INTO icloud_mails (mail_id, app_password, password, linked_outlook)
                VALUES (?, ?, NULL, NULL)
            ''', (mail_id, app_password))
    
    conn.commit()
    conn.close()
    print("iCloud mails updated successfully.")






if __name__ == "__main__":
    create_icloud_tables()
