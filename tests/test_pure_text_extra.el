# Tests for text_extra module
import text_extra

def test_center():
    result = text_extra.center("hi", 10, " ")
    assert len(result) == 10
    assert "hi" in result
    print("✓ test_center")

def test_ljust():
    result = text_extra.ljust("hi", 10, " ")
    assert result == "hi        "
    print("✓ test_ljust")

def test_rjust():
    result = text_extra.rjust("hi", 10, " ")
    assert result == "        hi"
    print("✓ test_rjust")

def test_zfill():
    result = text_extra.zfill("42", 5)
    assert result == "00042"

    result2 = text_extra.zfill("-42", 5)
    assert result2 == "-0042"
    print("✓ test_zfill")

def test_expandtabs():
    result = text_extra.expandtabs("a\tb", 4)
    assert result == "a   b"

    result2 = text_extra.expandtabs("a\tb", 0)
    assert result2 == "ab"

    result3 = text_extra.expandtabs("a\tb", -2)
    assert result3 == "ab"
    print("✓ test_expandtabs")

def test_partition():
    result = text_extra.partition("hello-world", "-")
    assert result == ["hello", "-", "world"]

    result2 = text_extra.partition("helloworld", "-")
    assert result2 == ["helloworld", "", ""]
    print("✓ test_partition")

def test_rpartition():
    result = text_extra.rpartition("a-b-c", "-")
    assert result == ["a-b", "-", "c"]
    print("✓ test_rpartition")

def test_removeprefix():
    result = text_extra.removeprefix("hello world", "hello ")
    assert result == "world"

    result2 = text_extra.removeprefix("hello world", "bye ")
    assert result2 == "hello world"
    print("✓ test_removeprefix")

def test_removesuffix():
    result = text_extra.removesuffix("hello.txt", ".txt")
    assert result == "hello"

    result2 = text_extra.removesuffix("hello.txt", ".md")
    assert result2 == "hello.txt"
    print("✓ test_removesuffix")

def test_count_substr():
    count = text_extra.count_substr("aaaa", "aa")
    assert count == 2
    print("✓ test_count_substr")

def test_reverse_str():
    result = text_extra.reverse_str("hello")
    assert result == "olleh"
    print("✓ test_reverse_str")

def test_is_palindrome():
    assert text_extra.is_palindrome("racecar")
    assert not text_extra.is_palindrome("hello")
    print("✓ test_is_palindrome")

def test_title_case():
    result = text_extra.title_case("hello world")
    assert result == "Hello World"
    print("✓ test_title_case")

def test_swap_case():
    result = text_extra.swap_case("Hello World")
    assert result == "hELLO wORLD"
    print("✓ test_swap_case")

def test_truncate():
    result = text_extra.truncate("hello world", 8, "...")
    assert result == "hello..."

    result2 = text_extra.truncate("hi", 10, "...")
    assert result2 == "hi"
    print("✓ test_truncate")

def test_wrap_text():
    lines = text_extra.wrap_text("the quick brown fox", 10)
    assert len(lines) == 2
    assert lines[0] == "the quick"
    assert lines[1] == "brown fox"
    print("✓ test_wrap_text")

def test_levenshtein_distance():
    dist = text_extra.levenshtein_distance("kitten", "sitting")
    assert dist == 3

    dist2 = text_extra.levenshtein_distance("abc", "abc")
    assert dist2 == 0
    print("✓ test_levenshtein_distance")

def run_all():
    test_center()
    test_ljust()
    test_rjust()
    test_zfill()
    test_expandtabs()
    test_partition()
    test_rpartition()
    test_removeprefix()
    test_removesuffix()
    test_count_substr()
    test_reverse_str()
    test_is_palindrome()
    test_title_case()
    test_swap_case()
    test_truncate()
    test_wrap_text()
    test_levenshtein_distance()
    print("\n✅ All text_extra tests passed!")

run_all()
