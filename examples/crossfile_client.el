# Module B: Uses DatabaseConnection from module A

import crossfile_module

def setup_database():
    """Set up a database connection using the module."""
    # Use the factory function
    conn = crossfile_module.create_connection("db.example.com", 3306)

    # Call methods on DatabaseConnection
    if conn:
        conn.connect()
        # Do some work...
        conn.disconnect()

    return conn

def main():
    # Create connection directly
    db = crossfile_module.DatabaseConnection("localhost", 5432)
    db.connect()

    # Use retry function
    backup_db = crossfile_module.retry_connection("backup.example.com", 5433)

    # Access global constant
    print("Max retries:", crossfile_module.MAX_RETRIES)

    db.disconnect()

# Test cross-file references:
# 1. Find all references to "DatabaseConnection" (should appear in both files)
# 2. Find all references to "create_connection" (should appear in both files)
# 3. Find all references to "MAX_RETRIES" (should appear in both files)
# 4. Local variable "conn" should only show references in this file
