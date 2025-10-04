def greet(name, greeting="Hello"):
    return join(" ", [greeting, name])

user = {"name": "Alice", "age": 30}
assert "name" in user, "missing name"
print(greet(user["name"]))
print(type(user))
print(user["age"])
