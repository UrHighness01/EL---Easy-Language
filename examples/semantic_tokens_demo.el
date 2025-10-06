# Semantic Tokens Demo
# This file demonstrates semantic token highlighting in the EL LSP server.

from std import print, len

# Global variable
counter = 0

# Function definition with parameters
fn increment(x, step) {
    # Keywords, operators, and variables should be highlighted
    let result = x + step
    return result
}

# Class definition
class Calculator {
    # Method definition
    fn add(self, a, b) {
        return a + b
    }

    fn multiply(self, x, y) {
        # Local variable
        let product = x * y
        return product
    }
}

# Test the semantic highlighting
let calc = Calculator()
let sum = calc.add(5, 3)
let product = calc.multiply(10, 20)

# Call to imported function
print("Sum:", sum)
print("Product:", product)

# Conditional with operators
if sum > 0 and product > 0 {
    print("Both positive")
}

# Loop with range
for i in range(5) {
    counter = counter + 1
    let value = increment(i, 1)
    print("Value:", value)
}

# String literals and numbers
let message = "Hello, World!"
let pi = 3.14159
let answer = 42

# Comments should be highlighted as comments
# TODO: Add more examples
