from el.formatter import format_source


def test_format_trailing_spaces_and_newline():
    src = "a = 1  \n\n"
    out = format_source(src)
    assert out == "a = 1\n\n"  # trims trailing spaces but preserves empty line; ensures trailing newline


def test_format_tabs_to_spaces():
    src = "\t\tprint(1)\n"
    out = format_source(src)
    assert out.startswith("        ")  # 8 spaces
    assert out.endswith("\n")


def test_format_collapse_final_newlines_to_one():
    src = "print(1)\n\n\n"
    out = format_source(src)
    assert out == "print(1)\n"
