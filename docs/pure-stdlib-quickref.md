# Pure EL Standard Library - Quick Reference

## Data Format Modules

### JSON (pure_json.el)
```el
import pure_json

# Parse JSON
data = pure_json.loads("{\"name\": \"Alice\", \"age\": 30}")
print(data["name"])  # Alice

# Generate JSON
obj = {}
obj["users"] = ["Alice", "Bob"]
json_str = pure_json.dumps(obj, 2)  # 2 = indent spaces
print(json_str)
```

### YAML (yaml.el)
```el
import yaml

# Parse YAML
yaml_str = "name: Alice\nage: 30\nhobbies:\n  - reading\n  - coding"
data = yaml.loads(yaml_str)
print(data["hobbies"][0])  # reading

# Generate YAML
obj = {}
obj["server"] = {}
obj["server"]["host"] = "localhost"
obj["server"]["port"] = 8080
yaml_output = yaml.dumps(obj)
```

### TOML (toml.el)
```el
import toml

# Parse TOML
toml_str = "[database]\nhost = \"localhost\"\nport = 5432"
config = toml.loads(toml_str)
print(config["database"]["port"])  # 5432

# Generate TOML
cfg = {}
cfg["app_name"] = "MyApp"
server = {}
server["port"] = 3000
cfg["server"] = server
toml_output = toml.dumps(cfg)
```

### CSV (csv.el)
```el
import csv

# Parse CSV
text = "name,age,city\nAlice,30,NYC\nBob,25,LA"
rows = csv.reader(text, ",")
print(rows[1])  # ["Alice", "30", "NYC"]

# Parse with headers as dict
dicts = csv.DictReader(text, ",")
print(dicts[0]["name"])  # Alice

# Write CSV
data = [["name", "age"], ["Alice", 30], ["Bob", 25]]
csv_str = csv.writer(data, ",")

# Extract column
ages = csv.get_column_by_name(text, "age", ",")
print(ages)  # ["30", "25"]
```

## Data Structures

### Heap (heap.el)
```el
import heap

# Min-heap priority queue
h = []
heap.heappush(h, 5)
heap.heappush(h, 1)
heap.heappush(h, 3)

smallest = heap.heappop(h)  # 1
print(heap.peek(h))  # 3 (doesn't remove)

# Get N smallest/largest
nums = [5, 2, 8, 1, 9]
heap.heapify(nums)
top3 = heap.nsmallest(nums, 3)  # [1, 2, 5]
```

### Deque (deque.el)
```el
import deque

# Double-ended queue
d = deque.deque([1, 2, 3])

deque.appendleft(d, 0)   # [0, 1, 2, 3]
deque.appendright(d, 4)  # [0, 1, 2, 3, 4]

first = deque.popleft(d)  # 0
last = deque.popright(d)  # 4

deque.rotate(d, 1)  # Rotate right: [3, 1, 2]
deque.rotate(d, -1) # Rotate left: [1, 2, 3]
```

### Counter (counter.el)
```el
import counter

# Count occurrences
words = ["apple", "banana", "apple", "cherry", "banana", "apple"]
c = counter.Counter(words)

print(counter.get_count(c, "apple"))  # 3

# Most common items
top2 = counter.most_common(c, 2)
# [[\"apple\", 3], [\"banana\", 2]]

counter.increment(c, "cherry")  # Increment count
total = counter.total(c)  # Sum of all counts

# Update with another collection
counter.update_counts(c, ["apple", "date"])
```

## Text Processing

### Text Extra (text_extra.el)
```el
import text_extra

# String alignment
centered = text_extra.center("hello", 15, "*")  # "****hello*****"
left = text_extra.ljust("hi", 10, " ")          # "hi        "
right = text_extra.rjust("hi", 10, " ")         # "        hi"
padded = text_extra.zfill("42", 5)              # "00042"

# String manipulation
reversed = text_extra.reverse_str("hello")      # "olleh"
is_palin = text_extra.is_palindrome("racecar")  # true
title = text_extra.title_case("hello world")    # "Hello World"
swapped = text_extra.swap_case("Hello")         # "hELLO"

# Splitting and trimming
parts = text_extra.partition("a-b-c", "-")       # ["a", "-", "b-c"]
rparts = text_extra.rpartition("a-b-c", "-")     # ["a-b", "-", "c"]
no_prefix = text_extra.removeprefix("hello.txt", "hello.")  # "txt"
no_suffix = text_extra.removesuffix("hello.txt", ".txt")    # "hello"

# Advanced operations
truncated = text_extra.truncate("long text here", 8, "...")  # "long..."
lines = text_extra.wrap_text("the quick brown fox jumps", 10)
# ["the quick", "brown fox", "jumps"]

# Edit distance
distance = text_extra.levenshtein_distance("kitten", "sitting")  # 3
```

## Practical Examples

### Configuration File Parser
```el
import toml

config_str = "[app]
name = \"MyApp\"
version = \"1.0\"

[database]
host = \"localhost\"
port = 5432
"

config = toml.loads(config_str)
db_port = config["database"]["port"]
```

### Data Processing Pipeline
```el
import csv
import counter

# Load CSV data
data = "product,quantity\napple,5\nbanana,3\napple,2\ncherry,1"
rows = csv.DictReader(data, ",")

# Count products
products = []
i = 0
while i < len(rows):
    products = append(products, rows[i]["product"])
    i = i + 1

product_counts = counter.Counter(products)
most_popular = counter.most_common(product_counts, 1)
print(most_popular)  # [["apple", 2]]
```

### Priority Task Queue
```el
import heap

tasks = []
heap.heappush(tasks, (1, "Critical bug"))
heap.heappush(tasks, (5, "Low priority"))
heap.heappush(tasks, (2, "Important feature"))

# Process in priority order
while len(tasks) > 0:
    priority_and_task = heap.heappop(tasks)
    priority = priority_and_task[0]
    task = priority_and_task[1]
    print("Processing:", task)
```

### JSON API Response Handler
```el
import pure_json

response = "{
  \"users\": [
    {\"name\": \"Alice\", \"active\": true},
    {\"name\": \"Bob\", \"active\": false}
  ],
  \"total\": 2
}"

data = pure_json.loads(response)
active_users = []
i = 0
while i < len(data["users"]):
    user = data["users"][i]
    if user["active"]:
        active_users = append(active_users, user["name"])
    i = i + 1

print(active_users)  # ["Alice"]
```

### Text Analysis
```el
import text_extra
import counter

text = "the quick brown fox jumps over the lazy dog"
words = split(text, " ")

# Word frequency
word_counts = counter.Counter(words)
most_common = counter.most_common(word_counts, 3)

# Text statistics
total_chars = len(text)
avg_word_len = total_chars // len(words)

# Find palindromes
palindromes = []
i = 0
while i < len(words):
    if text_extra.is_palindrome(words[i]):
        palindromes = append(palindromes, words[i])
    i = i + 1
```

## Module Loading

All Pure EL modules are automatically available when using the `import` statement:

```el
import pure_json    # JSON parsing
import yaml         # YAML parsing
import toml         # TOML parsing
import csv          # CSV handling
import heap         # Heap/priority queue
import deque        # Double-ended queue
import counter      # Counting collections
import text_extra   # Advanced string ops
```

No Python dependencies required - pure EL implementation!
