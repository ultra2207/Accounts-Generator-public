"""
steamguard setup
enter username
enter password
get 2fa code and enter it
WAIT FOR 5 second and then hit enter
get 2fa code and enter it
HIT enter and wait 5 secs
get shared secret from mafile and store account in json
"""

import sqlite3
from datetime import datetime
import time


zcontent = b'dftgszkiuaa@hotmail.com:s40wcFDcsJm:M.C559_BAY.0.U.-CkXgPF!eEqTwIILWzw7YVj!bWIrq1kHRrHiKkQzHgtqOojbq!cyWF*!2Tc9GXfCbbPSP3U6MiGKy2DrQ5jYVIAUdxrqyldZKigSftZdcKyb1iEPwlJ7Txlf8yK3zDZcBzXDRw81L5setTFzmFsqOF4pR9XmPA1qPWuuLkCg9f5PvH6uVK7p6K0BsfEF2y*KgSTcYn4OJFN4a1En9dB9dOTBkYXV0CdKvExguL3veNO6VZssolPeJ9J3k2VVpj9!rnQuYUHiHWY2tK28XhBt!2NszwVyQ1TfKWFL9393PzQ5Mk1HnrRlgCOPo76f47jE2g6qZbwlw3NyapjBZEXbf6zYZp8tNUbS30h!uae549fW3x9tTeS0vawH7sEcTTis!xnU3MI37!w0HXVvdeimckYg$:8b4ba9dd-3ea5-4e5f-86f1-ddba2230dcf2\r\nlbpjotiuo0co3@hotmail.com:PGXh3DIc5:M.C519_BAY.0.U.-ClsrrfUjUnDmcPHBOaL40ZAwfS1MrRD*jXWli53XQCS9wZabJbfLkYpaQGk76TAIXJNynoRZU8IuQSYLljOu9BvXl6V9qXsW2OtIM*mpHLubyMRNSwb!zr0mn!vK!v4yfbq*nRE*86dN3i77vh6sc93PC!VzRC8iF6rmm7bCu71sNAQ3QRDOPgOmXgjo9K4kh093IDTlowoWAN6mXL4w*b*in6nEoCUA*45dcQTvAqaPPAayXWs0Tpj5zWbauCsi8SugH8U0csLwp7PNjHRBvBnhF34edapG52JU!EptBAT0rCKKibmGgtf8iCMndVviJIbuv!0Dwdjv299LjlsppbMmROwZ!UBOr35zxg22oAl67SO*8*48XyIE5!4ow!dlndbAxusnqKnKxjt68shNS6Q$:8b4ba9dd-3ea5-4e5f-86f1-ddba2230dcf2\r\n'

content = zcontent
    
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

# Print added emails
print("Added/Updated emails:")
for email in added_emails:
    print(email)