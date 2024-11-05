import sqlite3

def add_email_to_emails_table(email_id, db_path="database.db"):
    try:
        # Connect to the SQLite database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Check if the email already exists in the table
        cursor.execute("SELECT email_id FROM emails WHERE email_id = ?", (email_id,))
        existing_email = cursor.fetchone()

        if existing_email:
            print(f"Email '{email_id}' already exists in the emails table.")
        else:
            # Insert the email if it doesn't exist
            cursor.execute("INSERT INTO emails (email_id) VALUES (?)", (email_id,))
            conn.commit()
            print(f"Email '{email_id}' added successfully to the emails table.")

        # Close the connection
        conn.close()

    except sqlite3.Error as e:
        print(f"An error occurred: {e}")

# Example usage:
add_email_to_emails_table("romano.rebuild689@passmail.net")
