# Test pure EL regex engine

import regex

print("Testing basic matching...")

# Test compile
pattern = regex.compile("hello")
assert pattern != null, "compile should return pattern object"
assert pattern["pattern"] == "hello", "pattern should be stored"

# Test match (beginning of string)
m = regex.rematch("hello", "hello world")
assert m != null, "should match at beginning"
assert m["matched_text"] == "hello", "matched text should be 'hello'"
assert m["start"] == 0, "should start at 0"
assert m["end"] == 5, "should end at 5"

m = regex.rematch("world", "hello world")
assert m == null, "should not match if not at beginning"

print("Basic matching OK")

# Test fullmatch
print("Testing fullmatch...")
m = regex.fullmatch("hello", "hello")
assert m != null, "should match entire string"

m = regex.fullmatch("hello", "hello world")
assert m == null, "should not match if extra text"

m = regex.fullmatch("hello", "say hello")
assert m == null, "should not match if prefix"

print("fullmatch OK")

# Test search (anywhere in string)
print("Testing search...")
m = regex.search("world", "hello world")
assert m != null, "should find pattern anywhere"
assert m["matched_text"] == "world", "matched text should be 'world'"
assert m["start"] == 6, "should start at position 6"

m = regex.search("xyz", "hello world")
assert m == null, "should return null if not found"

print("search OK")

# Test dot metacharacter
print("Testing dot metacharacter...")
m = regex.rematch("h.llo", "hello")
assert m != null, "dot should match any character"

m = regex.rematch("h.llo", "hallo")
assert m != null, "dot should match different character"

m = regex.fullmatch("...", "abc")
assert m != null, "dots should match any characters"

print("dot metacharacter OK")

# Test quantifiers: * (zero or more)
print("Testing * quantifier...")
m = regex.fullmatch("ab*c", "ac")
assert m != null, "* should match zero occurrences"

m = regex.fullmatch("ab*c", "abc")
assert m != null, "* should match one occurrence"

m = regex.fullmatch("ab*c", "abbc")
assert m != null, "* should match two occurrences"

m = regex.fullmatch("ab*c", "abbbbbc")
assert m != null, "* should match many occurrences"

print("* quantifier OK")

# Test quantifiers: + (one or more)
print("Testing + quantifier...")
m = regex.fullmatch("ab+c", "ac")
assert m == null, "+ should not match zero occurrences"

m = regex.fullmatch("ab+c", "abc")
assert m != null, "+ should match one occurrence"

m = regex.fullmatch("ab+c", "abbc")
assert m != null, "+ should match two occurrences"

m = regex.fullmatch("ab+c", "abbbbbc")
assert m != null, "+ should match many occurrences"

print("+ quantifier OK")

# Test quantifiers: ? (zero or one)
print("Testing ? quantifier...")
m = regex.fullmatch("ab?c", "ac")
assert m != null, "? should match zero occurrences"

m = regex.fullmatch("ab?c", "abc")
assert m != null, "? should match one occurrence"

m = regex.fullmatch("ab?c", "abbc")
assert m == null, "? should not match two occurrences"

print("? quantifier OK")

# Test anchors
print("Testing anchors...")
m = regex.fullmatch("^hello", "hello")
assert m != null, "^ should match at beginning"

m = regex.fullmatch("world$", "world")
assert m != null, "$ should match at end"

m = regex.fullmatch("^hello$", "hello")
assert m != null, "^...$ should match exact string"

m = regex.fullmatch("^hello$", "hello world")
assert m == null, "^...$ should not match with extra text"

print("anchors OK")

# Test character classes
print("Testing character classes...")
m = regex.fullmatch("[abc]", "a")
assert m != null, "[abc] should match 'a'"

m = regex.fullmatch("[abc]", "b")
assert m != null, "[abc] should match 'b'"

m = regex.fullmatch("[abc]", "d")
assert m == null, "[abc] should not match 'd'"

m = regex.fullmatch("[a-z]", "m")
assert m != null, "[a-z] should match 'm'"

m = regex.fullmatch("[a-z]", "A")
assert m == null, "[a-z] should not match 'A'"

m = regex.fullmatch("[0-9]", "5")
assert m != null, "[0-9] should match '5'"

print("character classes OK")

# Test negated character classes
print("Testing negated character classes...")
m = regex.fullmatch("[^abc]", "d")
assert m != null, "[^abc] should match 'd'"

m = regex.fullmatch("[^abc]", "a")
assert m == null, "[^abc] should not match 'a'"

m = regex.fullmatch("[^0-9]", "x")
assert m != null, "[^0-9] should match 'x'"

m = regex.fullmatch("[^0-9]", "5")
assert m == null, "[^0-9] should not match '5'"

print("negated character classes OK")

# Test IGNORECASE flag
print("Testing IGNORECASE flag...")
m = regex.rematch("HELLO", "hello", regex.IGNORECASE)
assert m != null, "IGNORECASE should match different case"

m = regex.rematch("hello", "HELLO", regex.IGNORECASE)
assert m != null, "IGNORECASE should work both ways"

pattern = regex.compile("WoRlD", regex.IGNORECASE)
m = regex.search(pattern, "hello world")
assert m != null, "compiled pattern with IGNORECASE should work"

print("IGNORECASE flag OK")

# Test findall
print("Testing findall...")
matches = regex.findall("a", "banana")
assert len(matches) == 3, "should find all 'a' in 'banana'"
assert matches[0] == "a", "first match should be 'a'"
assert matches[1] == "a", "second match should be 'a'"
assert matches[2] == "a", "third match should be 'a'"

matches = regex.findall("[0-9]+", "abc123def456ghi")
assert len(matches) == 2, "should find two number sequences"
assert matches[0] == "123", "first match should be '123'"
assert matches[1] == "456", "second match should be '456'"

matches = regex.findall("x", "hello world")
assert len(matches) == 0, "should return empty list if no matches"

print("findall OK")

# Test split
print("Testing split...")
parts = regex.split(" ", "hello world test")
assert len(parts) == 3, "should split into 3 parts"
assert parts[0] == "hello", "first part should be 'hello'"
assert parts[1] == "world", "second part should be 'world'"
assert parts[2] == "test", "third part should be 'test'"

parts = regex.split("[,;]", "a,b;c,d")
assert len(parts) == 4, "should split on multiple delimiters"

parts = regex.split(" ", "hello world test", maxsplit=1)
assert len(parts) == 2, "maxsplit should limit splits"
assert parts[0] == "hello", "first part with maxsplit"
assert parts[1] == "world test", "second part with maxsplit"

print("split OK")

# Test sub (substitution)
print("Testing sub...")
result = regex.sub("world", "universe", "hello world")
assert result == "hello universe", "should replace pattern"

result = regex.sub("a", "X", "banana")
assert result == "bXnXnX", "should replace all occurrences"

result = regex.sub("a", "X", "banana", count=2)
assert result == "bXnXna", "count should limit replacements"

result = regex.sub("[0-9]", "X", "abc123def456")
assert result == "abcXXXdefXXX", "should replace with pattern"

print("sub OK")

# Test subn (substitution with count)
print("Testing subn...")
result = regex.subn("a", "X", "banana")
assert result[0] == "bXnXnX", "should return replaced string"
assert result[1] == 3, "should return count of replacements"

result = regex.subn("x", "Y", "hello")
assert result[0] == "hello", "should return unchanged if no match"
assert result[1] == 0, "should return 0 if no replacements"

print("subn OK")

# Test escape
print("Testing escape...")
escaped = regex.escape("a.b*c+d?")
assert "\\." in escaped, "should escape dot"
assert "\\*" in escaped, "should escape star"
assert "\\+" in escaped, "should escape plus"
assert "\\?" in escaped, "should escape question"

print("escape OK")

# Test complex patterns
print("Testing complex patterns...")
# Note: Escape sequences not yet implemented, use . for now
m = regex.fullmatch("^[a-z]+@[a-z]+.[a-z]+$", "user@domain.com")
assert m != null, "should match email-like pattern"

# Note: {3} not implemented, use repeated patterns instead
m = regex.search("[0-9][0-9][0-9]", "abc12345def")
assert m != null, "should match digit sequence"

print("complex patterns OK")

print("\nAll regex tests passed!")
