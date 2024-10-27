import requests
import sqlite3
from datetime import datetime
import time


DEFAULT_ADD = 2

# URLs
hotmail_num_query = 'http://bee-mails.com/getStock?emailType=hotmail'
credits_query = 'http://bee-mails.com/getBalance?key=e83e8c2cea5b4e79b615f6d3d00d2fee539879'
hotmail_extract_query = f'http://bee-mails.com/getEmail?num={DEFAULT_ADD}&key=e83e8c2cea5b4e79b615f6d3d00d2fee539879&emailType=hotmail&format=txt'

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
    not_enough_emails = True

    while not_enough_emails:
        hotmail_stock_json = fetch_hotmail_stock()

        if hotmail_stock_json['data']<DEFAULT_ADD:
            print('Not enough emails, trying again after 4 seconds...')
            time.sleep(4)

        else:
            not_enough_emails = False

    response = requests.get(hotmail_extract_query)
    content = response.content
    
    # Connect to SQLite database
    conn = sqlite3.connect('emails.db')
    cursor = conn.cursor()
    
    # Create table if it doesn't exist
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS emails (
            email_id TEXT PRIMARY KEY,
            password TEXT,
            refresh_token TEXT,
            client_id TEXT,
            extraction_time INTEGER,
            human_readable_time TEXT
        )
    ''')
    
    # Process the content
    lines = content.decode().split('\r\n')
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
                
                # Try to insert the new record
                try:
                    cursor.execute('''
                        INSERT OR REPLACE INTO emails 
                        (email_id, password, refresh_token, client_id, extraction_time, human_readable_time)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (email, password, refresh_token, client_id, current_timestamp, human_readable))
                    
                    added_emails.append(email)
                    
                except sqlite3.Error as e:
                    print(f"Error inserting {email}: {e}")
    
    # Commit changes and close connection
    conn.commit()
    conn.close()


def print_all_records():
    # Connect to the SQLite database 'emails.db'
    conn = sqlite3.connect('emails.db')
    cursor = conn.cursor()

    # Execute a query to select all records from the emails table
    cursor.execute("SELECT * FROM emails")

    # Fetch all results
    records = cursor.fetchall()

    # Print each record
    for record in records:
        print(record)

    # Close the connection
    conn.close()


def check_database():
    try:
        # Connect to the database
        conn = sqlite3.connect('emails.db')
        cursor = conn.cursor()
        
        # Count the number of rows in emails table
        cursor.execute('SELECT COUNT(*) FROM emails')
        count = cursor.fetchone()[0]
        
        # Close connection
        conn.close()
        
        # Return False if less than 2 emails, otherwise return count
        return count if count >= 2 else False
        
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return False
    except Exception as e:
        print(f"Error: {e}")
        return False

