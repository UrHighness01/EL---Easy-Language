import textwrap
from el.linter import lint_source


def test_unexpected_keyword_suggests_user_param():
    src = textwrap.dedent(
        """
        def f(a, reverse, key):
            pass

        f(a=1, revrese=True)
        """
    ).lstrip("\n")
    diags = lint_source(src, filename="<test>")
    msgs = [d.message for d in diags if d.code == 'L3016']
    assert any("Unexpected keyword 'revrese'" in m for m in msgs)
    assert any("did you mean 'reverse'" in m for m in msgs)


def test_unexpected_keyword_suggests_builtin_keyword():
    src = textwrap.dedent(
        """
        a = sorted([3, 1], reve rse=true)
        """
    ).replace("reve rse", "reveres").replace("true", "true").lstrip("\n")
    # Fix capitalization and EL boolean literal if needed
    src = src.replace("true", "true")  # EL booleans may be lowercase; tests elsewhere rely on 'true'
    diags = lint_source(src, filename="<test>")
    msgs = [d.message for d in diags if d.code == 'L3016']
    # Expect a suggestion toward 'reverse'
    assert any("Unexpected keyword 'reveres'" in m for m in msgs)
    assert any("sorted(" in m and "did you mean 'reverse'" in m for m in msgs)
