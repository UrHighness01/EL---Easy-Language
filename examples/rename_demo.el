# Rename Symbol Demo

# Test 1: Rename a global function
def calculate_total(items, tax_rate):
    """Calculate total with tax."""
    subtotal = sum(items)
    tax = subtotal * tax_rate
    return subtotal + tax

# Usage of calculate_total
total1 = calculate_total([10, 20, 30], 0.08)
total2 = calculate_total([100, 200], 0.1)

# Test 2: Rename a class
class ShoppingCart:
    def __init__(self):
        self.items = []

    def add_item(self, item):
        self.items.append(item)

    def get_total(self, tax_rate):
        return calculate_total(self.items, tax_rate)

# Usage of ShoppingCart
cart1 = ShoppingCart()
cart2 = ShoppingCart()

# Test 3: Rename a local variable (should only affect local scope)
def process_order(cart):
    """Process an order."""
    # Local variable 'result'
    result = cart.get_total(0.08)
    print("Order total:", result)
    return result

def validate_order(cart):
    """Validate an order."""
    # Different 'result' variable (should NOT be renamed together)
    result = len(cart.items) > 0
    return result

# Test 4: Rename with shadowing
value = 100  # Global variable

def compute_discount(price):
    """Compute discount."""
    value = price * 0.1  # Local variable shadows global
    return value  # Should only rename local 'value'

discount = compute_discount(50)
print("Global value:", value)  # Should still reference global 'value'

# Instructions:
# 1. Try renaming 'calculate_total' -> Should rename in lines 4, 11, 12, 18
# 2. Try renaming 'ShoppingCart' -> Should rename in lines 14, 23, 24, 25, 26
# 3. Try renaming local 'result' in process_order -> Should only rename line 29, 30, 31
# 4. Try renaming local 'result' in validate_order -> Should only rename line 35, 36
# 5. Try renaming local 'value' in compute_discount -> Should only rename line 42, 43
# 6. Try renaming global 'value' -> Should only rename line 40, 45 (not line 42, 43)
