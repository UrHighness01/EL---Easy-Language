# Module A: Defines some classes and functions

class DatabaseConnection:
    def __init__(self, host, port):
        self.host = host
        self.port = port

    def connect(self):
        print("Connecting to", self.host, ":", self.port)
        return True

    def disconnect(self):
        print("Disconnecting...")

def create_connection(host="localhost", port=5432):
    """Factory function to create database connections."""
    return DatabaseConnection(host, port)

# Global constant
MAX_RETRIES = 3

def retry_connection(host, port):
    """Retry connection with exponential backoff."""
    for attempt in range(MAX_RETRIES):
        conn = create_connection(host, port)
        if conn.connect():
            return conn
    return None
