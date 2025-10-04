import textwrap
from el.linter import lint_source


def test_ambiguous_keyword_suppresses_suggestion():
    src = textwrap.dedent(
        """
        def f(reverse, reversion):
            pass
        f(reveres=True)
        """
    ).lstrip("\n")
    diags = lint_source(src, filename="<test>")
    msgs = [d.message for d in diags if d.code == 'L3016']
    # Ensure we do not show a 'did you mean' when top matches are close
    assert any("Unexpected keyword 'reveres'" in m for m in msgs)
    assert not any("did you mean" in m for m in msgs)
