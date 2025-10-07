# FFI Example: Using Python's datetime module

print("=== Python FFI Example: DateTime ===\n")

# Import Python's datetime module
dt = py_import("datetime")

# Get current datetime
now = dt.datetime.now()
print("Current datetime:", now)

# Get current date and time separately
today = dt.date.today()
print("Today's date:", today)

# Create a specific datetime
birthday = dt.datetime(1990, 5, 15, 14, 30)
print("Birthday:", birthday)

# Format datetime
formatted = birthday.strftime("%B %d, %Y at %I:%M %p")
print("Formatted:", formatted)

# Date arithmetic
from_days = dt.timedelta(days=7)
next_week = today + from_days
print("Next week:", next_week)

# Get day of week
weekday = today.strftime("%A")
print("Today is:", weekday)

print("\n=== DateTime Example Complete ===")
