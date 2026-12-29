from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


# Expressions
class Expr:
    pass


@dataclass
class Literal(Expr):
    value: object


@dataclass
class Var(Expr):
    name: str


@dataclass
class Unary(Expr):
    op: str
    right: Expr


@dataclass
class Binary(Expr):
    left: Expr
    op: str
    right: Expr
    aug_op: str | None = None  # e.g. '__iadd__' when desugared from '+='


@dataclass
class ChainedComparison(Expr):
    """A Python-style chained comparison (`a < b == c in d`), equivalent
    to `a < b and b == c and c in d` but evaluating each operand only
    once. Not representable as a plain left-associative Binary tree,
    since that would evaluate `((a < b) == c) in d` instead - a
    different (and generally wrong) computation. `negate[i]` is True
    for a `not in`/`is not` link, negating just that one pairwise
    result (ops[i] is still the positive form, 'in'/'is')."""
    operands: List[Expr]
    ops: List[str]
    negate: List[bool] = field(default_factory=list)


@dataclass
class Call(Expr):
    callee: Expr
    args: List[Expr]
    kw_args: List[tuple[str, Expr]]  # list of (name, expr)
    line: int = 0
    star_args: List[Expr] = field(default_factory=list)  # positional unpack *iterable
    kw_star_args: List[Expr] = field(default_factory=list)  # keyword unpack **mapping
    # Preserve original order of arguments for linter checks.
    # Entries are tuples of (kind, index) where kind in {'pos','kw','star','kwstar'}
    # and index refers to the position within args/kw_args/star_args/kw_star_args respectively.
    arg_order: List[tuple[str, int]] = field(default_factory=list)


@dataclass
class Index(Expr):
    sequence: Expr
    index: Expr


@dataclass
class SliceExpr(Expr):
    sequence: Expr
    start: Expr | None
    end: Expr | None
    step: Expr | None


@dataclass
class ListLiteral(Expr):
    elements: List[Expr]


@dataclass
class DictLiteral(Expr):
    entries: List[tuple[Expr, Expr]]


@dataclass
class TupleLiteral(Expr):
    elements: List[Expr]

@dataclass
class SetLiteral(Expr):
    elements: List[Expr]

@dataclass
class InterpString(Expr):
    parts: List[Expr]  # sequence of Literal(str), arbitrary expressions, or FormattedValue

@dataclass
class FormattedValue(Expr):
    value: Expr    # the expression to format
    spec: str      # the format spec string (e.g. ".2f", ">10", "x")
    conversion: str | None = None  # 'r', 's', or 'a' from !r/!s/!a
    self_doc: str | None = None    # the original source text for f"{expr=}"

@dataclass
class CompClause:
    var: "str | tuple"
    iterable: Expr
    condition: Expr | None
    is_async: bool = False

@dataclass
class ListComprehension(Expr):
    expr: Expr
    var: "str | tuple"
    iterable: Expr
    condition: Expr | None
    extra_clauses: List[CompClause] = field(default_factory=list)
    is_async: bool = False

@dataclass
class DictComprehension(Expr):
    key: Expr
    value: Expr
    var: "str | tuple"
    iterable: Expr
    condition: Expr | None
    extra_clauses: List[CompClause] = field(default_factory=list)
    is_async: bool = False

@dataclass
class SetComprehension(Expr):
    expr: Expr
    var: "str | tuple"
    iterable: Expr
    condition: Expr | None
    extra_clauses: List[CompClause] = field(default_factory=list)
    is_async: bool = False

@dataclass
class GeneratorExpression(Expr):
    """Generator expression: (expr for var in iterable [if condition])"""
    expr: Expr
    var: "str | tuple"
    iterable: Expr
    condition: Expr | None
    extra_clauses: List[CompClause] = field(default_factory=list)
    is_async: bool = False

@dataclass
class StarPattern(Expr):
    name: str
    # Optional general target expression for starred attribute/subscript
    # targets (e.g. `*b.x, y = ...` / `*d["k"], y = ...`), matching
    # CPython's star_target grammar. Simple `*name` targets leave this
    # None and use `.name`.
    target: "Expr | None" = None

@dataclass
class Spread(Expr):
    """A `*expr` entry inside a list/set/tuple literal, e.g. [*a, 1, 2]."""
    value: Expr


@dataclass
class Await(Expr):
    """Await expression: await <expr>"""
    expr: Expr
    line: int = 0


@dataclass
class Yield(Expr):
    """Yield expression: yield <expr>"""
    value: Optional[Expr]
    line: int = 0


@dataclass
class YieldFrom(Expr):
    """Yield from expression: yield from <iterable>

    Delegates iteration to a sub-iterable, yielding each value from it.
    """
    delegate: Expr
    line: int = 0


@dataclass
class AssignExpr(Expr):
    """Assignment expression (walrus operator): name := value"""
    name: str
    value: Expr
    line: int = 0


@dataclass
class Lambda(Expr):
    params: List[str]
    body: Expr
    line: int = 0
    vararg: Optional[str] = None
    kwvar: Optional[str] = None


@dataclass
class ConditionalExpr(Expr):
    """Ternary/conditional expression: true_value if condition else false_value"""
    true_value: Expr
    condition: Expr
    false_value: Expr
    line: int = 0


# Statements
class Stmt:
    pass


@dataclass
class ExprStmt(Stmt):
    expr: Expr
    line: int = 0


@dataclass
class Assign(Stmt):
    name: str
    value: Expr
    line: int = 0

@dataclass
class AttrAssign(Stmt):
    obj: Expr
    attr: str
    value: Expr
    line: int = 0

@dataclass
class IndexAssign(Stmt):
    sequence: Expr
    index: Expr
    value: Expr
    line: int = 0

@dataclass
class DestructureAssign(Stmt):
    names: List[str]
    value: Expr
    line: int = 0

@dataclass
class DestructureAssignNested(Stmt):
    pattern: TupleLiteral
    value: Expr
    line: int = 0


@dataclass
class Block(Stmt):
    statements: List[Stmt]


@dataclass
class If(Stmt):
    cond: Expr
    then_branch: Block
    elifs: List[tuple[Expr, Block]]
    else_branch: Optional[Block]
    line: int = 0


@dataclass
class While(Stmt):
    cond: Expr
    body: Block
    line: int = 0
    else_body: Optional[Block] = None


@dataclass
class For(Stmt):
    var: str | Expr  # Can be a string (simple variable) or Expr (TupleLiteral for unpacking)
    iterable: Expr
    body: Block
    line: int = 0
    is_async: bool = False  # True for async for
    else_body: Optional[Block] = None


@dataclass
class FuncDef(Stmt):
    name: str
    params: List[str]
    body: Block
    line: int = 0
    vararg: Optional[str] = None
    kwvar: Optional[str] = None  # **kwargs capture
    is_async: bool = False  # True for async def
    decorators: Optional[List[Expr]] = None  # Decorator expressions
    posonly_count: int = 0  # Number of positional-only params (before /)

@dataclass
class ClassDef(Stmt):
    name: str
    base: Optional[Var]         # single-base compat (first of bases, or None)
    body: Block
    line: int = 0
    decorators: Optional[List[Expr]] = None  # Decorator expressions
    bases: Optional[List[Var]] = None        # all bases for multiple inheritance
    class_kwargs: Optional[Dict[str, Expr]] = None  # keyword=value class-def args (e.g. `class B(A, tag="x"):`), forwarded to __init_subclass__


@dataclass
class Return(Stmt):
    value: Optional[Expr]
    line: int = 0


@dataclass
class Break(Stmt):
    line: int = 0


@dataclass
class Continue(Stmt):
    line: int = 0


@dataclass
class PassStmt(Stmt):
    line: int = 0

@dataclass
class AnnAssign(Stmt):
    """A variable annotation: `name: Type` (value=None) or `name: Type = value`.
    The annotation expr is tracked for ordered field discovery (e.g. by a
    @dataclass decorator) but never type-checked/enforced."""
    name: str
    annotation: Expr
    value: "Expr | None"
    line: int = 0


@dataclass
class AssertStmt(Stmt):
    expr: Expr
    message: Expr | None
    line: int = 0

@dataclass
class RaiseStmt(Stmt):
    expr: Optional[Expr]
    line: int = 0
    cause: Optional[Expr] = None  # raise X from Y

@dataclass
class DelStmt(Stmt):
    target: Expr  # Var, Subscript, or Attribute access expr
    line: int = 0

@dataclass
class GlobalStmt(Stmt):
    names: List[str]
    line: int = 0

@dataclass
class NonlocalStmt(Stmt):
    names: List[str]
    line: int = 0

@dataclass
class TryExcept(Stmt):
    try_block: Block
    handlers: List[tuple[Optional[str], Optional[str], Block]]  # (type_name, var_name, block)
    else_block: Optional[Block]
    finally_block: Optional[Block]
    line: int = 0
    except_star_handlers: Optional[List[tuple[str, Optional[str], Block]]] = None  # except* handlers

@dataclass
class ImportStmt(Stmt):
    name: str
    line: int = 0

@dataclass
class FromImportStmt(Stmt):
    module: str
    names: list[tuple[str, str]]  # (orig, alias)
    line: int = 0

@dataclass
class With(Stmt):
    expr: Expr
    var: Optional[str]
    body: Block
    line: int = 0
    is_async: bool = False  # True for async with

# Pattern matching
@dataclass
class Match(Stmt):
    expr: Expr
    cases: list["Case"]
    line: int = 0

@dataclass
class Case:
    pattern: "Pattern"
    guard: Optional[Expr]
    body: Block

class Pattern:
    pass

@dataclass
class WildcardPattern(Pattern):
    pass

@dataclass
class LiteralPattern(Pattern):
    value: object

@dataclass
class VarPattern(Pattern):
    name: str

@dataclass
class ValuePattern(Pattern):
    """A dotted-name value pattern (e.g. `case Status.PENDING:`): matched
    by evaluating `expr` at match time and comparing with `==`, not bound
    as a variable - distinct from VarPattern, which binds a bare name."""
    expr: Expr

@dataclass
class TuplePattern(Pattern):
    elements: List[Pattern]

@dataclass
class DictPattern(Pattern):
    entries: List[tuple[str, Pattern]]
    rest: Optional[str] = None  # `**rest` catch-all binding (PEP 634)

@dataclass
class OrPattern(Pattern):
    options: List[Pattern]

@dataclass
class AsPattern(Pattern):
    """`pattern as name`: matches if the wrapped pattern matches, and
    additionally binds the whole matched value to `name`."""
    pattern: Pattern
    name: str

@dataclass
class ClassPattern(Pattern):
    name: str
    args: List[Pattern]
    kwargs: List[tuple[str, Pattern]] = field(default_factory=list)

@dataclass
class StarRestPattern(Pattern):
    name: str
