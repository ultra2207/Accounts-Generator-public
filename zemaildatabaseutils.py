import requests
import sqlite3
from datetime import datetime
import time
import json


DEFAULT_ADD = 2

# URLs
hotmail_num_query = 'http://bee-mails.com/getStock?emailType=hotmail'
credits_query = 'http://bee-mails.com/getBalance?key=e83e8c2cea5b4e79b615f6d3d00d2fee539879'
hotmail_extract_query = f'http://bee-mails.com/getEmail?num={DEFAULT_ADD}&key=e83e8c2cea5b4e79b615f6d3d00d2fee539879&emailType=hotmail&format=txt'

# Function to get the oldest unused email from the database
def get_oldest_unused_email():
    # Connect to the database
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    query = '''
        SELECT email_id, refresh_token, client_id
        FROM emails
        WHERE used = FALSE 
          AND verified = FALSE 
          AND steam_guard = FALSE
          AND email_id NOT IN (
              SELECT email_id FROM steam_accounts
          )
        ORDER BY extraction_time ASC
        LIMIT 1
    '''
    
    cursor.execute(query)
    result = cursor.fetchone()
    
    # Close the cursor and the connection
    cursor.close()
    conn.close()
    
    if result:
        email_id, refresh_token, client_id = result
        return {
            "email_id": email_id,
            "refresh_token": refresh_token,
            "client_id": client_id
        }
    else:
        return None


# Function to get Hotmail stock information
def fetch_hotmail_stock():
    response = requests.get(hotmail_num_query)
    return response.json()  # Assumes the response is in JSON format

# Function to get the credits balance
def fetch_credits_balance():
    response = requests.get(credits_query)
    return response.json()  # Assumes the response is in JSON format

# Function to update database
def update_emails_database():

    # by default assume not enough for safety purpose
    not_enough_stock = True

    while not_enough_stock:
        hotmail_stock_json = fetch_hotmail_stock()
        # Use .get() to safely access 'data', defaulting to 0 if 'data' is missing
        stock_data = hotmail_stock_json.get('data', 0)

        # Check stock level
        if stock_data <= DEFAULT_ADD:
            print('Not enough emails, trying again after 4 seconds...')
            time.sleep(4)

        else:
            response = requests.get(hotmail_extract_query)
            content = response.content.decode('utf-8')
            if '"error"' in content or '"success":false' in content:
                print('Error extracting emails, trying again after 4 seconds...')
                time.sleep(4)
            else:
                not_enough_stock = False

    
    # Connect to SQLite database
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # Create table if it doesn't exist
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS emails (
            email_id TEXT PRIMARY KEY,
            password TEXT,
            refresh_token TEXT,
            client_id TEXT,
            extraction_time INTEGER,
            human_readable_time TEXT,
            used BOOLEAN DEFAULT FALSE,
            verified BOOLEAN DEFAULT FALSE,
            steam_guard BOOLEAN DEFAULT FALSE
        )
    ''')
    
    # Process the content
    lines = content.split('\r\n')
    added_emails = []
    
    current_timestamp = int(time.time())
    human_readable = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    for line in lines:
        if line:  # Skip empty lines
            parts = line.split(':')
            if len(parts) == 4:
                email = parts[0]
                password = parts[1]
                refresh_token = parts[2]
                client_id = parts[3]
                
                try:
                    cursor.execute('''
                        INSERT OR REPLACE INTO emails 
                        (email_id, password, refresh_token, client_id, extraction_time, 
                        human_readable_time, used, verified, steam_guard)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (email, password, refresh_token, client_id, current_timestamp, 
                         human_readable, False, False, False))
                    
                    added_emails.append(email)
                    
                except sqlite3.Error as e:
                    print(f"Error inserting {email}: {e}")
    
    # Commit changes and close connection
    conn.commit()
    conn.close()


def update_created_successfully(email_id, created_successfully_but_no_steamguard):
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        # Update the created_successfully_but_no_steamguard field for the specified email
        cursor.execute('''
            UPDATE steam_accounts
            SET created_successfully_but_no_steamguard = ?
            WHERE email_id = ?
        ''', (created_successfully_but_no_steamguard, email_id))
        
        # Commit the changes
        conn.commit()
        
        # Check if any row was updated
        if cursor.rowcount == 0:
            print(f"No account found with email: {email_id}")
        else:
            print(f"Updated created_successfully_but_no_steamguard for {email_id} to {created_successfully_but_no_steamguard}")
    
    except sqlite3.Error as e:
        print(f"Database error: {e}")
    
    finally:
        conn.close()


def check_database():
    try:
        # Connect to the database
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        # Count the number of rows in emails table that meet the criteria
        cursor.execute('''
            SELECT COUNT(*)
            FROM emails
            WHERE used = FALSE AND verified = FALSE AND steam_guard = FALSE
        ''')
        count = cursor.fetchone()[0]
        
        # Close connection
        conn.close()
        
        # Return False if less than 2 emails meet the criteria, otherwise return count
        return count if count >= 2 else False
        
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return False
    except Exception as e:
        print(f"Error: {e}")
        return False

def initialize_database():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS emails (
            email_id TEXT PRIMARY KEY,
            password TEXT,
            refresh_token TEXT,
            client_id TEXT,
            extraction_time INTEGER,
            human_readable_time TEXT,
            used BOOLEAN DEFAULT FALSE,
            verified BOOLEAN DEFAULT FALSE,
            steam_guard BOOLEAN DEFAULT FALSE
        )
    ''')
    
    # Create steam_accounts table with additional fields
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS steam_accounts (
            email_id TEXT PRIMARY KEY,
            username TEXT,
            password TEXT,
            email_verified BOOLEAN,
            steamguard_enabled BOOLEAN,
            shared_secret TEXT,
            identity_secret TEXT,  -- New field added
            created_successfully_but_no_steamguard BOOLEAN,  -- New field added
            createdAt INTEGER,
            createdAt_human_readable TEXT,
            FOREIGN KEY (email_id) REFERENCES emails(email_id) ON DELETE CASCADE
        )
    ''')
    
    # Create tags table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tags (
            tag_id INTEGER PRIMARY KEY AUTOINCREMENT,
            tag_name TEXT UNIQUE NOT NULL
        )
    ''')

    # Create steam_account_tags table to manage the many-to-many relationship
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS steam_account_tags (
            email_id TEXT,
            tag_id INTEGER,
            FOREIGN KEY (email_id) REFERENCES steam_accounts(email_id) ON DELETE CASCADE,
            FOREIGN KEY (tag_id) REFERENCES tags(tag_id) ON DELETE CASCADE,
            PRIMARY KEY (email_id, tag_id)
        )
    ''')

    conn.commit()
    conn.close()

def create_steam_account(email_id, username, password):
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        # Check if email exists and get verification status
        cursor.execute('SELECT verified, steam_guard FROM emails WHERE email_id = ?', (email_id,))
        result = cursor.fetchone()
        
        if result is None:
            raise ValueError(f"Email {email_id} does not exist in emails table")
            
        email_verified, steam_guard = result
        current_timestamp = int(time.time())
        human_readable = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Insert into steam_accounts with default values for new fields
        cursor.execute('''
            INSERT INTO steam_accounts 
            (email_id, username, password, email_verified, steamguard_enabled, 
            shared_secret, identity_secret, created_successfully_but_no_steamguard,
            createdAt, createdAt_human_readable)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (email_id, username, password, email_verified, steam_guard, 
              "", "", False,  # Set shared_secret and identity_secret to blank, created_successfully_but_no_steamguard to False
              current_timestamp, human_readable))
        
        conn.commit()
        print("Steam account created successfully.")
    
    except Exception as e:
        print(f"An error occurred: {e}")
    
    finally:
        conn.close()


def update_email_used_status(email_id, used):
    try:
         conn = sqlite3.connect('database.db')
         cursor = conn.cursor()
         
         # Check if email exists
         cursor.execute('SELECT 1 FROM emails WHERE email_id = ?', (email_id,))
         if not cursor.fetchone():
              raise ValueError(f"Email {email_id} does not exist")
              
         cursor.execute('''
              UPDATE emails 
              SET used = ?
              WHERE email_id = ?
         ''', (used, email_id))
         
         conn.commit()
         return True
         
    except sqlite3.Error as e:
         print(f"Database error: {e}")
         return False
    finally:
         conn.close()

def update_shared_secret(email_id, shared_secret):
   try:
       conn = sqlite3.connect('database.db')
       cursor = conn.cursor()
       
       # Check if account exists
       cursor.execute('SELECT 1 FROM steam_accounts WHERE email_id = ?', (email_id,))
       if not cursor.fetchone():
           raise ValueError(f"Steam account with email {email_id} does not exist")
           
       cursor.execute('''
           UPDATE steam_accounts 
           SET shared_secret = ?
           WHERE email_id = ?
       ''', (shared_secret, email_id))
       
       conn.commit()
       return True
       
   except sqlite3.Error as e:
       print(f"Database error: {e}")
       return False
   finally:
       conn.close()

def update_email_verification_status(email_id, verified):
   try:
       conn = sqlite3.connect('database.db')
       cursor = conn.cursor()
       
       # Check if email exists
       cursor.execute('SELECT 1 FROM emails WHERE email_id = ?', (email_id,))
       if not cursor.fetchone():
           raise ValueError(f"Email {email_id} does not exist")
           
       # Update emails table
       cursor.execute('''
           UPDATE emails 
           SET verified = ?
           WHERE email_id = ?
       ''', (verified, email_id))
       
       # Update corresponding steam account if it exists
       cursor.execute('''
           UPDATE steam_accounts 
           SET email_verified = ?
           WHERE email_id = ?
       ''', (verified, email_id))
       
       conn.commit()
       return True
       
   except sqlite3.Error as e:
       print(f"Database error: {e}")
       return False
   finally:
       conn.close()


def update_steamguard_status(email_id, steam_guard):
   try:
       conn = sqlite3.connect('database.db')
       cursor = conn.cursor()
       
       # Check if email exists
       cursor.execute('SELECT 1 FROM emails WHERE email_id = ?', (email_id,))
       if not cursor.fetchone():
           raise ValueError(f"Email {email_id} does not exist")
           
       # Update emails table
       cursor.execute('''
           UPDATE emails 
           SET steam_guard = ?
           WHERE email_id = ?
       ''', (steam_guard, email_id))
       
       # Update corresponding steam account if it exists
       cursor.execute('''
           UPDATE steam_accounts 
           SET steamguard_enabled = ?
           WHERE email_id = ?
       ''', (steam_guard, email_id))
       
       conn.commit()
       return True
       
   except sqlite3.Error as e:
       print(f"Database error: {e}")
       return False
   finally:
       conn.close()

def add_tags_to_account(email_id, tags):
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        # Check if account exists
        cursor.execute('SELECT 1 FROM steam_accounts WHERE email_id = ?', (email_id,))
        if not cursor.fetchone():
            raise ValueError(f"Steam account with email {email_id} does not exist")
        
        for tag in tags:
            # Insert tag if it doesn't exist
            cursor.execute('INSERT OR IGNORE INTO tags (tag_name) VALUES (?)', (tag,))
            
            # Retrieve tag_id for tag
            cursor.execute('SELECT tag_id FROM tags WHERE tag_name = ?', (tag,))
            tag_id = cursor.fetchone()[0]
            
            # Insert relationship into steam_account_tags
            cursor.execute('INSERT OR IGNORE INTO steam_account_tags (email_id, tag_id) VALUES (?, ?)', (email_id, tag_id))
        
        conn.commit()
        return True
    
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return False
    finally:
        conn.close()

def get_tags_for_account(email_id):
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        # Fetch tags for the account
        cursor.execute('''
            SELECT tags.tag_name 
            FROM tags
            INNER JOIN steam_account_tags ON tags.tag_id = steam_account_tags.tag_id
            WHERE steam_account_tags.email_id = ?
        ''', (email_id,))
        
        tags = [row[0] for row in cursor.fetchall()]
        return tags
    
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return []
    finally:
        conn.close()

def add_activated_tag(email_id):
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        # Check if account exists
        cursor.execute('SELECT 1 FROM steam_accounts WHERE email_id = ?', (email_id,))
        if not cursor.fetchone():
            raise ValueError(f"Steam account with email {email_id} does not exist")
        
        # Check if "activated" tag exists
        cursor.execute('''
            SELECT 1 FROM steam_account_tags
            INNER JOIN tags ON steam_account_tags.tag_id = tags.tag_id
            WHERE steam_account_tags.email_id = ? AND tags.tag_name = 'activated'
        ''', (email_id,))
        
        if not cursor.fetchone():
            # Add the "activated" tag if it's not present
            add_tags_to_account(email_id, ['activated'])
            print(f"'activated' tag added to account with email: {email_id}")
        else:
            print(f"'activated' tag already present for account with email: {email_id}")

    except sqlite3.Error as e:
        print(f"Database error: {e}")
    finally:
        conn.close()


def add_prime_tag(email_id):
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        # Check if account has the "activated" tag
        cursor.execute('''
            SELECT 1 FROM steam_account_tags
            INNER JOIN tags ON steam_account_tags.tag_id = tags.tag_id
            WHERE steam_account_tags.email_id = ? AND tags.tag_name = 'activated'
        ''', (email_id,))
        
        # If "activated" is not present, add both "activated" and "prime" tags
        if not cursor.fetchone():
            add_tags_to_account(email_id, ['activated', 'prime'])
            print(f"Both 'activated' and 'prime' tags added to account with email: {email_id}")
        else:
            # If "activated" exists, just add "prime"
            add_tags_to_account(email_id, ['prime'])
            print(f"'prime' tag added to account with email: {email_id}")

    except sqlite3.Error as e:
        print(f"Database error: {e}")
    finally:
        conn.close()


def get_activated_accounts():
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        # Fetch emails of accounts with "activated" tag
        cursor.execute('''
            SELECT steam_account_tags.email_id 
            FROM steam_account_tags
            INNER JOIN tags ON steam_account_tags.tag_id = tags.tag_id
            WHERE tags.tag_name = 'activated'
        ''')
        
        activated_accounts = [row[0] for row in cursor.fetchall()]
        return activated_accounts
    
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return []
    finally:
        conn.close()


def get_prime_accounts():
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        # Fetch emails of accounts with "prime" tag
        cursor.execute('''
            SELECT steam_account_tags.email_id 
            FROM steam_account_tags
            INNER JOIN tags ON steam_account_tags.tag_id = tags.tag_id
            WHERE tags.tag_name = 'prime'
        ''')
        
        prime_accounts = [row[0] for row in cursor.fetchall()]
        return prime_accounts
    
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return []
    finally:
        conn.close()

def dump_database_to_json():
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        # Query all data from steam_accounts table
        cursor.execute('''
            SELECT email_id, username, password, email_verified, steamguard_enabled,
                   shared_secret, identity_secret, created_successfully_but_no_steamguard,
                   createdAt, createdAt_human_readable
            FROM steam_accounts
        ''')
        
        accounts = []
        for row in cursor.fetchall():
            email_id, username, password, email_verified, steamguard_enabled, shared_secret, identity_secret, created_successfully_but_no_steamguard, created_at, created_at_human = row
            
            # Get tags associated with the account
            cursor.execute('''
                SELECT tags.tag_name
                FROM steam_account_tags
                INNER JOIN tags ON steam_account_tags.tag_id = tags.tag_id
                WHERE steam_account_tags.email_id = ?
            ''', (email_id,))
            tags = [tag[0] for tag in cursor.fetchall()]
            
            # Format account data
            account_data = {
                "user": {
                    "username": username,
                    "password": password
                },
                "email": {
                    "address": email_id
                },
                "email_verified": email_verified,
                "steamguard_enabled": steamguard_enabled,
                "created_successfully_but_no_steamguard": created_successfully_but_no_steamguard,  # Added here
                "metadata": {
                    "createdAt": created_at,
                    "createdAt_human_readable": created_at_human,
                    "tags": tags,
                    "guard": "mobile" if steamguard_enabled else "none"
                },
                "steamguard": {
                    "shared_secret": shared_secret,
                    "identity_secret": identity_secret  # Added here
                }
            }
            
            accounts.append(account_data)
        
        # Write to JSON file with UTF-8 encoding
        with open('steam_accounts.json', 'w', encoding='utf-8') as json_file:
            json.dump(accounts, json_file, indent=4)
        
        print("Database successfully dumped to steam_accounts.json")
    
    except sqlite3.Error as e:
        print(f"Database error: {e}")
    finally:
        conn.close()