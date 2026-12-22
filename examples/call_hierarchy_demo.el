# Call Hierarchy Demo
# This file demonstrates the call hierarchy feature of the LSP server.
# Use "Show Call Hierarchy" (or similar) on any function to see:
# - Incoming calls: who calls this function
# - Outgoing calls: what this function calls

def helper():
    print("Helper function")

def process_data(data):
    """Process data using helper functions."""
    helper()
    validate_data(data)
    return transform_data(data)

def validate_data(data):
    """Validate input data."""
    if data:
        helper()
        return True
    return False

def transform_data(data):
    """Transform the data."""
    helper()
    return data.upper() if data else ""

def main():
    """Main entry point."""
    data = "test"
    result = process_data(data)
    print(result)

    # Direct call to validate
    if validate_data(result):
        print("Valid")

# Module-level call
helper()

class DataProcessor:
    """Example class with methods that call each other."""

    def __init__(self):
        self.data = []

    def add_item(self, item):
        """Add an item to the processor."""
        self.validate_item(item)
        self.data.append(item)

    def validate_item(self, item):
        """Validate an item before adding."""
        if item:
            helper()  # Calls module-level function
            return True
        return False

    def process_all(self):
        """Process all items."""
        for item in self.data:
            self.process_item(item)

    def process_item(self, item):
        """Process a single item."""
        validated = self.validate_item(item)
        if validated:
            return transform_data(item)  # Calls module-level function
        return None

# Call Hierarchy Test Cases:
#
# 1. Place cursor on 'helper' function definition (line 8):
#    - Incoming calls should show:
#      * process_data (line 12)
#      * validate_data (line 18)
#      * transform_data (line 23)
#      * DataProcessor.validate_item (line 49)
#      * <module> (line 31)
#    - Outgoing calls should show:
#      * print (builtin)
#
# 2. Place cursor on 'process_data' function (line 10):
#    - Incoming calls should show:
#      * main (line 27)
#    - Outgoing calls should show:
#      * helper
#      * validate_data
#      * transform_data
#
# 3. Place cursor on 'DataProcessor.validate_item' method (line 46):
#    - Incoming calls should show:
#      * DataProcessor.add_item (line 43)
#      * DataProcessor.process_item (line 58)
#    - Outgoing calls should show:
#      * helper
#
# 4. Place cursor on 'main' function (line 25):
#    - Incoming calls should show: (none, it's the entry point)
#    - Outgoing calls should show:
#      * process_data
#      * print
#      * validate_data
