from el.fixer import apply_fixes


def test_disable_next_with_leading_blank_lines():
    # Two leading blank lines before the suppression; ensure mapping aligns
    src = (
        "\n\n"
        "# ellint: disable-next=L3026\n"
        "if (x):\n"
        "    pass\n"
    )
    out, changed = apply_fixes(src, rules={"L3026"})
    assert out == src and not changed
