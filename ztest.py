import sqlite3

def drop_steam_account_tags_table(db_name):
    # Connect to the SQLite database
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    
    # Drop the steam_account_tags table
    cursor.execute("DROP TABLE IF EXISTS steam_account_tags;")
    print("Dropped table: steam_account_tags")
    
    # Commit changes and close the connection
    conn.commit()
    conn.close()

# Example usage
drop_steam_account_tags_table('database.db')
