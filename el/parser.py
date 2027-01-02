from __future__ import annotations

from typing import Dict, List, Optional

from .tokens import Token, TokenType
from .ast_nodes import (
    Expr,
    Literal,
    InterpString,
    FormattedValue,
    Var,
    Unary,
    Binary,
    Call,
    Index,
    ListLiteral,
    DictLiteral,
    SetLiteral,
    TupleLiteral,
    ListComprehension,
    DictComprehension,
    SetComprehension,
    GeneratorExpression,
    StarPattern,
    Spread,
    Await,
    Yield,
    YieldFrom,
    Stmt,
    ExprStmt,
    Assign,
    IndexAssign,
    DestructureAssign,
    DestructureAssignNested,
    Block,
    If,
    While,
    For,
    FuncDef,
    Return,
    Break,
    Continue,
    PassStmt,
    AnnAssign,
    SliceExpr,
    RaiseStmt,
    TryExcept,
    ImportStmt,
    FromImportStmt,
    With,
    Match,
    Case,
    Pattern,
    WildcardPattern,
    LiteralPattern,
    VarPattern,
    TuplePattern,
    DictPattern,
    OrPattern,
    ClassPattern,
)


class ParseError(Exception):
    pass


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Token:
        return self.tokens[self.pos]

    def peek_next(self) -> Token:
        if self.pos + 1 < len(self.tokens):
            return self.tokens[self.pos + 1]
        return self.tokens[-1]

    def peek_ahead(self, offset: int) -> Token:
        """Peek ahead by offset positions"""
        pos = self.pos + offset
        if pos < len(self.tokens):
            return self.tokens[pos]
        return self.tokens[-1]

    def match(self, *types: TokenType) -> bool:
        if self.peek().type in types:
            self.pos += 1
            return True
        return False

    def consume(self, t: TokenType, msg: str):
        if self.peek().type == t:
            self.pos += 1
            return self.tokens[self.pos - 1]
        raise ParseError(f"{msg} at {self.peek().line}:{self.peek().column}")

    def at_end(self) -> bool:
        return self.peek().type == TokenType.EOF

    def skip_newlines(self):
        """Skip any newline tokens (for handling blank lines and comments)."""
        while self.peek().type == TokenType.NEWLINE:
            self.pos += 1

    def parse(self) -> Block:
        stmts: List[Stmt] = []
        while not self.at_end():
            if self.match(TokenType.NEWLINE):
                continue
            stmts.append(self.statement())
        return Block(stmts)

    def _parse_tuple_element(self) -> Expr:
        # A bare tuple element may itself be a spread, e.g. "x = 1, 2,
        # *rest" or "return a, *b" - mirrors the '*expr' handling
        # already supported inside list/set/dict literal elements.
        if self.match(TokenType.STAR):
            return Spread(self.expression())
        return self.expression()

    def _parse_assignment_rhs(self) -> Expr:
        # A bare comma-separated sequence on the right of "=" is an
        # implicit tuple (Python convention), e.g. "a, b = b, a" (swap)
        # or "x = 1, 2" -- previously only a *parenthesized* tuple worked
        # on the right-hand side ("x = (1, 2)"), the bare form raised
        # "Unexpected token COMMA". A leading element may also be a
        # spread ("x = *a, *b"), so this checks for STAR before the
        # first element too, not just subsequent ones.
        value = self._parse_tuple_element()
        if self.peek().type == TokenType.COMMA:
            elements = [value]
            while self.match(TokenType.COMMA):
                if self.peek().type in (TokenType.NEWLINE, TokenType.EOF, TokenType.DEDENT):
                    break
                elements.append(self._parse_tuple_element())
            value = TupleLiteral(elements)
        return value

    # Statements
    def statement(self) -> Stmt:
        # Check for decorators first
        decorators = []
        while self.peek().type == TokenType.AT:
            self.pos += 1  # consume @
            # Parse decorator expression (can be name or call)
            dec_expr = self.call()  # This handles both simple names and function calls
            decorators.append(dec_expr)
            self.optional_newlines()

        tok = self.peek().type
        if tok == TokenType.ASYNC:
            # Lookahead: async def | async for | async with
            next_tok = self.peek_ahead(1).type if self.pos + 1 < len(self.tokens) else None
            if next_tok == TokenType.DEF:
                func_def = self.func_def()
                if decorators:
                    func_def.decorators = decorators
                return func_def
            elif next_tok == TokenType.FOR:
                return self.for_stmt()
            elif next_tok == TokenType.WITH:
                return self.with_stmt()
            else:
                raise ParseError(f"Expected 'def', 'for', or 'with' after 'async' at line {self.peek().line}")
        if tok == TokenType.DEF:
            func_def = self.func_def()
            if decorators:
                func_def.decorators = decorators
            return func_def
        if tok == TokenType.CLASS:
            class_def = self.class_def()
            if decorators:
                class_def.decorators = decorators
            return class_def
        if decorators:
            raise ParseError(f"Decorators can only be applied to functions and classes at line {self.peek().line}")
        if tok == TokenType.IF:
            return self.if_stmt()
        if tok == TokenType.WHILE:
            return self.while_stmt()
        if tok == TokenType.FOR:
            return self.for_stmt()
        if tok == TokenType.RETURN:
            return self.return_stmt()
        if tok == TokenType.BREAK:
            line = self.peek().line
            self.pos += 1
            self.optional_newlines()
            return Break(line)
        if tok == TokenType.CONTINUE:
            line = self.peek().line
            self.pos += 1
            self.optional_newlines()
            return Continue(line)
        if tok == TokenType.PASS:
            line = self.peek().line
            self.pos += 1
            self.optional_newlines()
            return PassStmt(line)
        if tok == TokenType.ASSERT:
            self.pos += 1
            expr = self.expression()
            msg = None
            if self.match(TokenType.COMMA):
                msg = self.expression()
            self.optional_newlines()
            from .ast_nodes import AssertStmt  # local import to avoid circular earlier
            return AssertStmt(expr, msg, self.peek().line)
        if tok in (TokenType.GLOBAL, TokenType.NONLOCAL):
            from .ast_nodes import GlobalStmt as _GlobalStmt, NonlocalStmt as _NonlocalStmt
            is_global = (tok == TokenType.GLOBAL)
            line = self.tokens[self.pos].line
            self.pos += 1
            names = [self.consume(TokenType.IDENT, "Expected name").lexeme]
            while self.match(TokenType.COMMA):
                names.append(self.consume(TokenType.IDENT, "Expected name").lexeme)
            self.optional_newlines()
            return _GlobalStmt(names, line) if is_global else _NonlocalStmt(names, line)
        if tok == TokenType.DEL:
            from .ast_nodes import DelStmt as _DelStmt
            self.pos += 1
            target = self.expression()
            targets = [_DelStmt(target, getattr(target, 'line', 0))]
            # `del a, b[0], c.attr` - comma-separated multiple targets in
            # one del statement.
            while self.match(TokenType.COMMA):
                if self.peek().type in (TokenType.NEWLINE, TokenType.EOF):
                    break
                next_target = self.expression()
                targets.append(_DelStmt(next_target, getattr(next_target, 'line', 0)))
            self.optional_newlines()
            if len(targets) == 1:
                return targets[0]
            return Block(targets)
        if tok == TokenType.RAISE:
            self.pos += 1
            expr = None
            cause = None
            if self.peek().type not in (TokenType.NEWLINE, TokenType.DEDENT):
                expr = self.expression()
                if self.peek().type == TokenType.FROM:
                    self.pos += 1  # consume 'from'
                    cause = self.expression()
            self.optional_newlines()
            return RaiseStmt(expr, self.peek().line, cause)
        if tok == TokenType.TRY:
            return self.try_stmt()
        if tok == TokenType.IMPORT:
            return self.import_stmt()
        if tok == TokenType.FROM:
            return self.from_import_stmt()
        if tok == TokenType.WITH:
            return self.with_stmt()
        if tok == TokenType.MATCH:
            return self.match_stmt()
        # Special handling for extended unpacking: *rest, a = ...
        # If we see a STAR token at statement level, it must be part of destructuring
        if tok == TokenType.STAR:
            return self._parse_extended_unpacking_statement()
        # assignment or expr
        start_line = self.peek().line
        expr = self.expression(allow_bare_walrus=False)

        def _list_target_to_tuple(e: Expr) -> Expr:
            # `[a, b] = ...` (a list-literal assignment target) is just
            # as valid in Python as `(a, b) = ...` or bare `a, b = ...` -
            # they all desugar to the same unpacking assignment. EL's
            # destructuring-assignment logic below only ever recognized
            # TupleLiteral targets, so a bracket-literal target (and any
            # nested bracket sub-pattern, e.g. `[a, [b, c]] = ...`)
            # previously crashed with "Unexpected token EQ" - normalize
            # every ListLiteral in the target tree into the equivalent
            # TupleLiteral before any of that logic sees it.
            if isinstance(e, ListLiteral):
                return TupleLiteral([_list_target_to_tuple(el) for el in e.elements])
            if isinstance(e, TupleLiteral):
                return TupleLiteral([_list_target_to_tuple(el) for el in e.elements])
            if isinstance(e, Spread) and isinstance(e.value, Var):
                # `*b` inside a bracket target (e.g. `[a, *b] = ...`)
                # parses generically as a list-literal Spread entry
                # (the same node a plain `[*other, 1, 2]` list display
                # uses), not the dedicated StarPattern a destructuring
                # target expects.
                return StarPattern(e.value.name)
            return e

        if isinstance(expr, ListLiteral) and self.peek().type in (TokenType.EQ, TokenType.COMMA):
            expr = _list_target_to_tuple(expr)

        # Variable annotation: `name: Type` (bare declaration, a no-op at
        # runtime like Python's own un-assigned annotation) or
        # `name: Type = value` (annotated assignment - the annotation
        # itself is parsed and discarded, never enforced).
        if isinstance(expr, Var) and self.peek().type == TokenType.COLON:
            self.consume(TokenType.COLON, "Expected ':'")
            annotation_expr = self.expression()  # not enforced, but tracked for field discovery
            value = None
            if self.match(TokenType.EQ):
                value = self.expression()
            self.optional_newlines()
            return AnnAssign(expr.name, annotation_expr, value, start_line)

        # Check for implicit tuple in assignment (e.g., "a, b = ..." without parens)
        # This handles cases like "a, *rest = ..." or "a, b, c = ..."
        # BUT: Don't do this if expr is already a TupleLiteral (from parentheses)
        def _is_unpack_target(e: Expr) -> bool:
            # A valid tuple-unpacking assignment target: a plain name,
            # `obj[index]`, `obj.attr`, or a nested tuple of these.
            from .ast_nodes import Binary as _TB
            if isinstance(e, (Var, Index, TupleLiteral)):
                return True
            return isinstance(e, _TB) and e.op == 'attr'

        def _parse_unpack_target_element() -> Expr:
            if self.match(TokenType.STAR):
                # Starred target may itself be an attribute/subscript
                # target or a parenthesized tuple pattern, e.g.
                # `a, *b.x = ...` / `a, *d["k"] = ...` (CPython's
                # star_target: '*' star_target).
                if (self.peek().type == TokenType.IDENT
                        and self.peek_ahead(1).type in (TokenType.DOT, TokenType.LBRACK)):
                    return StarPattern("", self.call())
                if self.peek().type == TokenType.LPAREN:
                    return StarPattern("", self.expression())
                if self.peek().type == TokenType.LBRACK:
                    return StarPattern("", _list_target_to_tuple(self.expression()))
                ident_tok = self.consume(TokenType.IDENT, "Expected variable name after '*'")
                return StarPattern(ident_tok.lexeme)
            # A nested tuple `(a, b)`, a nested list `[a, b]` (just as
            # valid a destructuring sub-target as a parenthesized tuple
            # - see _list_target_to_tuple), a plain name, or an
            # `obj[i]`/`obj.attr` target - self.call() parses any of
            # the latter two generically via its postfix subscript/
            # attribute-access chain.
            if self.peek().type == TokenType.LPAREN:
                return self.expression()
            if self.peek().type == TokenType.LBRACK:
                return _list_target_to_tuple(self.expression())
            target = self.call()
            if not _is_unpack_target(target):
                raise ParseError("Left side of destructuring must be variable names, subscripts, attributes, or tuples")
            return target

        if _is_unpack_target(expr) and not isinstance(expr, TupleLiteral) and self.peek().type == TokenType.COMMA:
            # This is an implicit tuple: a, b, ...
            # We need to parse it as a tuple pattern for destructuring
            elements: List[Expr] = [expr]
            while self.match(TokenType.COMMA):
                # A trailing comma right before '=' (e.g. `x, = (10,)`,
                # a single-element tuple-unpacking target) previously
                # fell through to _parse_unpack_target_element(), which
                # tried to parse a target starting at the '=' token
                # itself ("Unexpected token EQ") - the end-of-LHS check
                # must happen before parsing the next element, not after.
                if self.peek().type == TokenType.EQ:
                    break
                elements.append(_parse_unpack_target_element())
            # Now expr should be a TupleLiteral
            expr = TupleLiteral(elements)
        # Also handle TupleLiteral followed by comma (for nested unpacking like (a, *rest), b = ...)
        elif isinstance(expr, TupleLiteral) and self.peek().type == TokenType.COMMA:
            # Build implicit tuple with the already-parsed tuple as first element
            elements: List[Expr] = [expr]
            while self.match(TokenType.COMMA):
                if self.peek().type == TokenType.EQ:
                    break
                elements.append(_parse_unpack_target_element())
            expr = TupleLiteral(elements)

        # Augmented-assignment operator tokens, shared by all assignment
        # target kinds below (plain name, attribute, and index/subscript --
        # previously only plain names supported += etc. at all, so
        # `self.count += 1` / `arr[i] += 1` / `d[k] += 1` failed to parse).
        aug_op_map = {
            TokenType.PLUSEQ: "+",
            TokenType.MINUSEQ: "-",
            TokenType.STAREQ: "*",
            TokenType.SLASHEQ: "/",
            TokenType.SLASH2EQ: "//",
            TokenType.PERCENTEQ: "%",
            TokenType.POWEQ: "**",
            TokenType.PIPEEQ: "|",
            TokenType.AMPERSANDEQ: "&",
            TokenType.CARETEQ: "^",
            TokenType.LSHIFTEQ: "<<",
            TokenType.RSHIFTEQ: ">>",
            TokenType.ATEQ: "@",
        }
        # Dunder name tried first for each augmented op (e.g. __iadd__ for +=)
        # before falling back to the plain binary op's own dunder dispatch.
        aug_iop_dunder = {
            "+": "__iadd__", "-": "__isub__", "*": "__imul__", "/": "__itruediv__",
            "//": "__ifloordiv__", "%": "__imod__", "**": "__ipow__",
            "|": "__ior__", "&": "__iand__", "^": "__ixor__",
            "<<": "__ilshift__", ">>": "__irshift__",
            "@": "__imatmul__",
        }

        from .ast_nodes import AttrAssign, Literal as _Lit, Binary as _Bin

        def _build_assign_for_target(target: Expr, val: Expr, line: int) -> Stmt:
            # Any valid chained-assignment target (plain name, attribute,
            # or subscript) desugars to its own statement kind here.
            if isinstance(target, Var):
                return Assign(target.name, val, line)
            if isinstance(target, _Bin) and target.op == 'attr':
                if not isinstance(target.right, _Lit) or not isinstance(target.right.value, str):
                    raise ParseError("Invalid attribute name on left-hand side")
                return AttrAssign(target.left, target.right.value, val, line)
            if isinstance(target, Index):
                return IndexAssign(target.sequence, target.index, val, line)
            raise ParseError("Invalid assignment target in chained assignment")

        def _parse_chained_rhs() -> Expr:
            # After the first target's '=' has already been consumed,
            # parse the rest of the right-hand side - detecting further
            # chained targets of ANY kind (e.g. `self.a = self.b = 5` or
            # `d[k] = x.y = 5`, not just plain names like `a = b = 5`)
            # by checking whether the parsed expression is itself a
            # valid assignment target immediately followed by another
            # '='. Previously this chain detection only existed for
            # plain Var targets (via 2-token IDENT/EQ lookahead before
            # ever parsing an expression), so an attribute or subscript
            # appearing anywhere in the chain crashed with "Unexpected
            # token EQ" - the attribute/subscript's own '=' branch just
            # called self.expression() once and never checked for a
            # further '=' afterward.
            intermediate_targets: List[Expr] = []
            while True:
                val = self._parse_tuple_element()
                if self.peek().type == TokenType.EQ and _is_unpack_target(val) and not isinstance(val, TupleLiteral):
                    self.consume(TokenType.EQ, "Expected '='")
                    intermediate_targets.append(val)
                    continue
                if self.peek().type == TokenType.COMMA:
                    elements = [val]
                    while self.match(TokenType.COMMA):
                        if self.peek().type in (TokenType.NEWLINE, TokenType.EOF, TokenType.DEDENT):
                            break
                        elements.append(self._parse_tuple_element())
                    val = TupleLiteral(elements)
                break
            if not intermediate_targets:
                return val
            # Desugar right-to-left: the rightmost target gets the RHS
            # (evaluated exactly once), then every earlier target reads
            # back whatever was just stored there - each target node is
            # itself already a valid read expression (Var/attr/index),
            # so it can be reused directly as that read-back source.
            self._pending_chain_targets = intermediate_targets
            return val

        if isinstance(expr, Var):
            # Simple assignment
            if self.match(TokenType.EQ):
                value = _parse_chained_rhs()
                self.optional_newlines()
                chain = getattr(self, '_pending_chain_targets', None)
                if chain is not None:
                    self._pending_chain_targets = None
                    all_targets = [expr] + chain
                    # Evaluate the RHS exactly once into a synthetic
                    # temp, then assign every target from it in
                    # left-to-right source order (matching Python's own
                    # chained-assignment evaluation order) - assigning
                    # the rightmost target first and having earlier
                    # ones read back from it (as for a plain name chain,
                    # where the order is unobservable) silently reverses
                    # the visible order for targets with real side
                    # effects, e.g. `d["x"] = d["y"] = 10` inserting
                    # "y" into the dict before "x".
                    self._chain_tmp_counter = getattr(self, '_chain_tmp_counter', 0) + 1
                    tmp_name = f"__chain_tmp_{self._chain_tmp_counter}__"
                    stmts = [Assign(tmp_name, value, self.peek().line)]
                    for t in all_targets:
                        stmts.append(_build_assign_for_target(t, Var(tmp_name), self.peek().line))
                    return Block(stmts)
                return Assign(expr.name, value, self.peek().line)
            # Augmented assignments: desugar to name = name OP expr
            for ttype, op in aug_op_map.items():
                if self.match(ttype):
                    rhs = self.expression()
                    self.optional_newlines()
                    return Assign(expr.name, Binary(Var(expr.name), op, rhs, aug_iop_dunder.get(op)), self.peek().line)
        # Attribute assignment: (obj.attr) = expr
        if isinstance(expr, _Bin) and expr.op == 'attr':
            if self.match(TokenType.EQ):
                value = _parse_chained_rhs()
                self.optional_newlines()
                chain = getattr(self, '_pending_chain_targets', None)
                if chain is not None:
                    self._pending_chain_targets = None
                    all_targets = [expr] + chain
                    # Evaluate the RHS exactly once into a synthetic
                    # temp, then assign every target from it in
                    # left-to-right source order (matching Python's own
                    # chained-assignment evaluation order) - assigning
                    # the rightmost target first and having earlier
                    # ones read back from it (as for a plain name chain,
                    # where the order is unobservable) silently reverses
                    # the visible order for targets with real side
                    # effects, e.g. `d["x"] = d["y"] = 10` inserting
                    # "y" into the dict before "x".
                    self._chain_tmp_counter = getattr(self, '_chain_tmp_counter', 0) + 1
                    tmp_name = f"__chain_tmp_{self._chain_tmp_counter}__"
                    stmts = [Assign(tmp_name, value, self.peek().line)]
                    for t in all_targets:
                        stmts.append(_build_assign_for_target(t, Var(tmp_name), self.peek().line))
                    return Block(stmts)
                if not isinstance(expr.right, _Lit) or not isinstance(expr.right.value, str):
                    raise ParseError("Invalid attribute name on left-hand side")
                return AttrAssign(expr.left, expr.right.value, value, self.peek().line)
            for ttype, op in aug_op_map.items():
                if self.match(ttype):
                    rhs = self.expression()
                    self.optional_newlines()
                    if not isinstance(expr.right, _Lit) or not isinstance(expr.right.value, str):
                        raise ParseError("Invalid attribute name on left-hand side")
                    attr_name = expr.right.value
                    current = _Bin(expr.left, 'attr', _Lit(attr_name))
                    return AttrAssign(expr.left, attr_name, Binary(current, op, rhs, aug_iop_dunder.get(op)), self.peek().line)
        # Index assignment: sequence[index] = value
        if isinstance(expr, Index):
            if self.match(TokenType.EQ):
                value = _parse_chained_rhs()
                self.optional_newlines()
                chain = getattr(self, '_pending_chain_targets', None)
                if chain is not None:
                    self._pending_chain_targets = None
                    all_targets = [expr] + chain
                    # Evaluate the RHS exactly once into a synthetic
                    # temp, then assign every target from it in
                    # left-to-right source order (matching Python's own
                    # chained-assignment evaluation order) - assigning
                    # the rightmost target first and having earlier
                    # ones read back from it (as for a plain name chain,
                    # where the order is unobservable) silently reverses
                    # the visible order for targets with real side
                    # effects, e.g. `d["x"] = d["y"] = 10` inserting
                    # "y" into the dict before "x".
                    self._chain_tmp_counter = getattr(self, '_chain_tmp_counter', 0) + 1
                    tmp_name = f"__chain_tmp_{self._chain_tmp_counter}__"
                    stmts = [Assign(tmp_name, value, self.peek().line)]
                    for t in all_targets:
                        stmts.append(_build_assign_for_target(t, Var(tmp_name), self.peek().line))
                    return Block(stmts)
                return IndexAssign(expr.sequence, expr.index, value, self.peek().line)
            for ttype, op in aug_op_map.items():
                if self.match(ttype):
                    rhs = self.expression()
                    self.optional_newlines()
                    current = Index(expr.sequence, expr.index)
                    return IndexAssign(expr.sequence, expr.index, Binary(current, op, rhs, aug_iop_dunder.get(op)), self.peek().line)
        # Slice assignment: sequence[start:end:step] = value (the slice
        # itself, a SliceExpr, is reused as IndexAssign's "index" - the
        # interpreter builds a real slice() object from it at exec time).
        if isinstance(expr, SliceExpr) and self.match(TokenType.EQ):
            value = self._parse_assignment_rhs()
            self.optional_newlines()
            return IndexAssign(expr.sequence, expr, value, self.peek().line)
        # Destructuring assignment: (a, b) = expr (flat) or nested like (a, (b, c)) = expr
        if isinstance(expr, TupleLiteral) and self.match(TokenType.EQ):
            value_expr = _parse_chained_rhs()
            # A chain after a tuple-destructuring target, e.g.
            # `a, b = c = [1, 2]` - evaluate the RHS exactly once into a
            # synthetic temp, destructure from that temp, then assign
            # every later chain target from it too, in left-to-right
            # source order (mirroring the plain-target chain handling
            # above).
            chain = getattr(self, '_pending_chain_targets', None)
            chain_pre_stmts: List[Stmt] = []
            chain_post_stmts: List[Stmt] = []
            if chain:
                self._pending_chain_targets = None
                self._chain_tmp_counter = getattr(self, '_chain_tmp_counter', 0) + 1
                tmp_name = f"__chain_tmp_{self._chain_tmp_counter}__"
                chain_pre_stmts = [Assign(tmp_name, value_expr, self.peek().line)]
                value_expr = Var(tmp_name)
                chain_post_stmts = [_build_assign_for_target(t, Var(tmp_name), self.peek().line) for t in chain]
            # Determine if nested
            flat = True
            has_star = False
            for el in expr.elements:
                if isinstance(el, StarPattern):
                    has_star = True
                if isinstance(el, TupleLiteral):
                    flat = False
                    break
                if not _is_unpack_target(el) and not isinstance(el, StarPattern):
                    raise ParseError("Left side of destructuring must be variable names, subscripts, attributes, or tuples")
                if isinstance(el, (Index,)) or (isinstance(el, _Bin) and el.op == 'attr'):
                    flat = False
            # Validate that each tuple level has at most one star pattern
            def _validate_star_counts(tup: TupleLiteral):
                from .ast_nodes import StarPattern as _Star, TupleLiteral as _TL
                if sum(1 for e in tup.elements if isinstance(e, _Star)) > 1:
                    raise ParseError("Multiple '*' in one tuple pattern are not allowed")
                for e in tup.elements:
                    if isinstance(e, _TL):
                        _validate_star_counts(e)
            _validate_star_counts(expr)
            self.optional_newlines()
            if flat and not has_star:
                names: List[str] = []
                for el in expr.elements:
                    if not isinstance(el, Var):  # safety
                        raise ParseError("Left side of destructuring must be variable names")
                    names.append(el.name)
                destructure_stmt: Stmt = DestructureAssign(names, value_expr, self.peek().line)
            else:
                destructure_stmt = DestructureAssignNested(expr, value_expr, self.peek().line)
            if chain_pre_stmts or chain_post_stmts:
                return Block(chain_pre_stmts + [destructure_stmt] + chain_post_stmts)
            return destructure_stmt
        self.optional_newlines()
        # Use the starting token's line for better accuracy
        return ExprStmt(expr, start_line)

    def _parse_extended_unpacking_statement(self) -> Stmt:
        """
        Parse extended unpacking at statement level: *rest, a = ...
        This is called when we see a STAR token at the beginning of a statement.
        """
        from .ast_nodes import Spread as _Spread, ListLiteral as _LL, TupleLiteral as _TL

        def _to_pattern(e: Expr) -> Expr:
            # Normalize list-literal target forms ([a, b] / [*r, a]) into
            # the TupleLiteral/StarPattern shape _bind_pattern expects.
            if isinstance(e, _LL):
                sub: List[Expr] = []
                for el in e.elements:
                    if isinstance(el, _Spread):
                        if isinstance(el.value, Var):
                            sub.append(StarPattern(el.value.name))
                        else:
                            sub.append(StarPattern("", el.value))
                    else:
                        sub.append(_to_pattern(el))
                return _TL(sub)
            if isinstance(e, _TL):
                return _TL([_to_pattern(x) for x in e.elements])
            return e

        def _parse_ext_target() -> Expr:
            if self.peek().type == TokenType.LPAREN:
                return self.expression()
            if self.peek().type == TokenType.LBRACK:
                return _to_pattern(self.expression())
            if (self.peek().type == TokenType.IDENT
                    and self.peek_ahead(1).type in (TokenType.DOT, TokenType.LBRACK)):
                return self.call()
            var_tok = self.consume(TokenType.IDENT, "Expected variable name")
            return Var(var_tok.lexeme)

        def _parse_star_target() -> Expr:
            tgt = _parse_ext_target()
            if isinstance(tgt, Var):
                return StarPattern(tgt.name)
            return StarPattern("", tgt)

        # Build a tuple pattern with star at the beginning
        self.consume(TokenType.STAR, "Expected '*'")
        elements: List[Expr] = [_parse_star_target()]

        # Parse remaining elements
        self.consume(TokenType.COMMA, "Expected ',' after star pattern")
        while True:
            if self.peek().type == TokenType.EQ:
                # Trailing comma: `*a, = [1, 2]`
                break
            if self.match(TokenType.STAR):
                elements.append(_parse_star_target())
            else:
                elements.append(_parse_ext_target())

            if not self.match(TokenType.COMMA):
                break

        # Now we must have an = sign
        self.consume(TokenType.EQ, "Expected '=' in extended unpacking assignment")
        # Support an implicit tuple RHS (e.g. `*a, b = 1, 2`), like the
        # normal assignment path does.
        value_expr = self._parse_assignment_rhs()

        # Validate: only one star pattern allowed
        star_count = sum(1 for e in elements if isinstance(e, StarPattern))
        if star_count > 1:
            raise ParseError("Multiple '*' in one pattern are not allowed")

        self.optional_newlines()
        # Create DestructureAssignNested since we have a star pattern
        tuple_pattern = TupleLiteral(elements)
        return DestructureAssignNested(tuple_pattern, value_expr, self.peek().line)

    def _skip_type_param_list(self) -> List[str]:
        """Parse a PEP 695 type-parameter list, e.g. the `[T]`/`[K, V:
        bound]`/`[*Ts]`/`[**P]` right after a `def`/`class` name (`def
        first[T](...)`, `class Stack[T]:`). EL doesn't enforce
        generics/type parameters at all (subscripted generic bases like
        `Generic[T]` are likewise parsed-and-discarded - see
        `class_def`), so the bound/default expressions are discarded;
        only the bare parameter names are kept (returned), so the
        interpreter can bind each one to its own name - the same no-op
        stand-in `typing.TypeVar(name)` already returns - letting
        annotations that reference it (`def first[T](x: T) -> T:`)
        evaluate instead of raising Undefined variable."""
        names: List[str] = []
        if self.peek().type != TokenType.LBRACK:
            return names
        depth = 0
        while True:
            tok = self.peek()
            if tok.type == TokenType.LBRACK:
                depth += 1
            elif tok.type == TokenType.RBRACK:
                depth -= 1
            elif tok.type == TokenType.EOF:
                raise ParseError("Unclosed '[' in type parameter list")
            elif tok.type == TokenType.IDENT:
                prev = self.tokens[self.pos - 1] if self.pos > 0 else None
                # Only a name directly after '[', ',', '*' or '**' is a
                # type-param name itself - not e.g. the `bound` in `T:
                # bound` or the `default` in `T = default`.
                if prev is not None and prev.type in (TokenType.LBRACK, TokenType.COMMA, TokenType.STAR, TokenType.POW):
                    names.append(tok.lexeme)
            self.pos += 1
            if depth == 0:
                break
        return names

    def func_def(self) -> FuncDef:
        # Check for async keyword
        is_async = False
        if self.match(TokenType.ASYNC):
            is_async = True

        def_tok = self.consume(TokenType.DEF, "Expected 'def'")
        # 'match' is only a statement-starting soft keyword in real
        # Python (contextual on 'match EXPR:' + 'case' blocks following)
        # - EL's lexer instead always tokenizes it as TokenType.MATCH,
        # which otherwise made `def match(...):` unconditionally fail to
        # parse even though nothing here is ambiguous with a match
        # statement (e.g. pathlib.Path.match(), a real Python method).
        if self.peek().type in (TokenType.MATCH, TokenType.CASE):
            name_tok = self.peek()
            self.pos += 1
        else:
            name_tok = self.consume(TokenType.IDENT, "Expected function name")
        name = name_tok.lexeme
        type_params = self._skip_type_param_list()
        self.consume(TokenType.LPAREN, "Expected '('")
        params: List[str] = []
        vararg: Optional[str] = None
        kwvar: Optional[str] = None
        defaults: dict[str, Expr] = {}
        posonly_count: int = 0
        kwonly_start: Optional[int] = None  # index into params where keyword-only params begin
        annotations: dict[str, Expr] = {}  # param/return name -> annotation expr (not enforced, like Python)
        if self.peek().type != TokenType.RPAREN:
            while True:
                # Check for / separator (positional-only marker)
                if self.match(TokenType.SLASH):
                    posonly_count = len(params)
                    if not self.match(TokenType.COMMA):
                        break
                    continue
                # **kwargs capture (uses POW token from lexer for '**')
                if self.match(TokenType.POW):
                    ident_tok = self.consume(TokenType.IDENT, "Expected kwvar name")
                    kwvar = ident_tok.lexeme
                    if self.match(TokenType.COLON):
                        annotations[kwvar] = self.expression()
                    if self.peek().type != TokenType.RPAREN:
                        raise ParseError("**kwargs must be last parameter")
                    break
                if self.match(TokenType.STAR):
                    # A bare '*' (not immediately followed by an identifier) is
                    # the keyword-only marker: every parameter parsed after it
                    # can only be supplied by keyword, never positionally.
                    # '*name' (an IDENT right after '*') is always the vararg -
                    # there's no syntactic ambiguity to resolve here.
                    if self.peek().type != TokenType.IDENT:
                        if not self.match(TokenType.COMMA):
                            raise ParseError("Expected parameter name after bare '*'")
                        kwonly_start = len(params)
                        continue
                    ident_tok = self.consume(TokenType.IDENT, "Expected vararg name")
                    vararg = ident_tok.lexeme
                    if self.match(TokenType.COLON):
                        annotations[vararg] = self.expression()
                    kwonly_start = len(params)
                    # Allow keyword-only params (with optional defaults) and/or
                    # **kwargs after *vararg, e.g. def f(*args, key=1, **kw):
                    while self.match(TokenType.COMMA):
                        if self.peek().type == TokenType.RPAREN:
                            break
                        if self.match(TokenType.POW):
                            ident_tok = self.consume(TokenType.IDENT, "Expected kwvar name")
                            kwvar = ident_tok.lexeme
                            if self.match(TokenType.COLON):
                                annotations[kwvar] = self.expression()
                            break
                        ident_tok = self.consume(TokenType.IDENT, "Expected parameter name")
                        ident = ident_tok.lexeme
                        if self.match(TokenType.COLON):
                            annotations[ident] = self.expression()
                        if self.match(TokenType.EQ):
                            val_expr = self.expression()
                            defaults[ident] = val_expr
                        params.append(ident)
                    if self.peek().type != TokenType.RPAREN:
                        raise ParseError("Vararg must be followed only by keyword-only params and/or **kwargs")
                    break
                ident_tok = self.consume(TokenType.IDENT, "Expected parameter name")
                ident = ident_tok.lexeme
                if self.match(TokenType.COLON):
                    annotations[ident] = self.expression()
                if self.match(TokenType.EQ):
                    val_expr = self.expression()
                    defaults[ident] = val_expr
                params.append(ident)
                if not self.match(TokenType.COMMA):
                    break
                if self.peek().type == TokenType.RPAREN:
                    break
        self.consume(TokenType.RPAREN, "Expected ')'")
        if self.match(TokenType.ARROW):
            annotations['return'] = self.expression()
        self.consume(TokenType.COLON, "Expected ':' after function header")
        body = self._suite()
        # Attach defaults onto FuncDef via monkey patch attribute (keeps AST stable)
        # Use the line of the function header for FuncDef.line (for better diagnostics)
        fn = FuncDef(name, params, body, line=def_tok.line or name_tok.line, vararg=vararg, kwvar=kwvar, is_async=is_async, posonly_count=posonly_count)
        setattr(fn, "_default_exprs", defaults)
        if type_params:
            setattr(fn, "type_params", type_params)
        if kwonly_start is not None:
            setattr(fn, "kwonly_count", len(params) - kwonly_start)
        if annotations:
            setattr(fn, "_annotation_exprs", annotations)
        return fn

    def block(self) -> Block:
        stmts: List[Stmt] = []
        while not self.match(TokenType.DEDENT):
            if self.match(TokenType.NEWLINE):
                continue
            stmts.append(self.statement())
        return Block(stmts)

    def _suite(self) -> Block:
        """Parse the body right after a compound statement header's ':' -
        either an indented block on following lines, or Python's
        single-line form (`if x: y = 1`, `def f(): pass`). A semicolon
        is tokenized as a NEWLINE with lexeme ';' (see lexer), so a real
        line break (lexeme '\\n') is what distinguishes "body starts on
        the next line" from "body is the rest of this line"."""
        if self.peek().type == TokenType.NEWLINE and self.peek().lexeme == "\n":
            self.consume(TokenType.NEWLINE, "Expected newline after ':'")
            self.skip_newlines()
            self.consume(TokenType.INDENT, "Expected indented block")
            return self.block()
        # Single-line suite: one or more simple statements on this same
        # line, separated by ';' (Python's simple_stmts rule, e.g.
        # `def f(): a = 1; return a`). statement() consumes its own
        # trailing NEWLINE token(s) via optional_newlines(), so inspect
        # which ones it consumed: a trailing NEWLINE with lexeme ';'
        # means another statement follows on this line; a real '\n'
        # (or EOF) ends the suite.
        stmts: List[Stmt] = []
        while True:
            start_pos = self.pos
            stmts.append(self.statement())
            consumed_nl = [t for t in self.tokens[start_pos:self.pos]
                           if t.type == TokenType.NEWLINE]
            if not consumed_nl or consumed_nl[-1].lexeme != ";":
                break
            if self.peek().type in (TokenType.EOF, TokenType.DEDENT):
                break
        return Block(stmts)

    def if_stmt(self) -> If:
        self.consume(TokenType.IF, "Expected 'if'")
        cond = self.expression()
        self.consume(TokenType.COLON, "Expected ':'")
        then_b = self._suite()
        elifs: List[tuple[Expr, Block]] = []
        else_b: Optional[Block] = None
        while self.match(TokenType.ELIF):
            ec = self.expression()
            self.consume(TokenType.COLON, "Expected ':'")
            eb = self._suite()
            elifs.append((ec, eb))
        if self.match(TokenType.ELSE):
            self.consume(TokenType.COLON, "Expected ':'")
            else_b = self._suite()
        return If(cond, then_b, elifs, else_b)

    def while_stmt(self) -> While:
        wtok = self.consume(TokenType.WHILE, "Expected 'while'")
        cond = self.expression()
        self.consume(TokenType.COLON, "Expected ':'")
        body = self._suite()
        else_body: Optional[Block] = None
        if self.match(TokenType.ELSE):
            self.consume(TokenType.COLON, "Expected ':'")
            else_body = self._suite()
        return While(cond, body, line=wtok.line, else_body=else_body)

    def _parse_target_pattern_element(self) -> Expr:
        """Parse one element of a binding-target pattern: a star
        pattern, a plain name, or a parenthesized (possibly nested)
        sub-pattern of the same - shared by `for` loop targets and
        `with ... as (...)` targets. Deliberately never calls
        self.expression() for the parenthesized case, since the full
        expression grammar's 'in' operator would otherwise swallow a
        for-loop's own trailing "in <iterable>" as if it were a
        membership test inside the parens."""
        if self.match(TokenType.STAR):
            ident_tok = self.consume(TokenType.IDENT, "Expected variable name after '*'")
            return StarPattern(ident_tok.lexeme)
        if self.match(TokenType.LPAREN) or self.match(TokenType.LBRACK):
            closing = TokenType.RPAREN if self.tokens[self.pos - 1].type == TokenType.LPAREN else TokenType.RBRACK
            sub_elements: List[Expr] = []
            if self.peek().type != closing:
                sub_elements.append(self._parse_target_pattern_element())
                while self.match(TokenType.COMMA):
                    if self.peek().type == closing:
                        break
                    sub_elements.append(self._parse_target_pattern_element())
            self.consume(closing, f"Expected '{')' if closing == TokenType.RPAREN else ']'}'")
            return TupleLiteral(sub_elements)
        if (self.peek().type == TokenType.IDENT
                and self.peek_ahead(1).type in (TokenType.DOT, TokenType.LBRACK)):
            # Attribute / subscript target: `for d["k"] in ...`,
            # `for b.x in ...` - parse the postfix chain as a target
            # expression (the interpreter's _bind_pattern already
            # handles attr/Index targets).
            return self.call()
        var_tok = self.consume(TokenType.IDENT, "Expected variable name")
        return Var(var_tok.lexeme)

    def for_stmt(self) -> For:
        # Check for async keyword
        is_async = False
        if self.match(TokenType.ASYNC):
            is_async = True

        ftok = self.consume(TokenType.FOR, "Expected 'for'")

        # Parse loop variable(s) - can be a simple var or a (possibly
        # nested) tuple pattern, e.g. "for a, (b, c) in pairs:" - each
        # element can itself be a parenthesized sub-pattern, a plain
        # name, or a star pattern, mirroring assignment's
        # _parse_unpack_target_element() (not reused directly since it's
        # a closure local to statement(), but the same element grammar).
        first_elem = self._parse_target_pattern_element()
        if self.peek().type == TokenType.COMMA:
            elements: List[Expr] = [first_elem]
            while self.match(TokenType.COMMA):
                if self.peek().type == TokenType.IN:
                    break
                elements.append(self._parse_target_pattern_element())
            var: str | Expr = TupleLiteral(elements)
        elif isinstance(first_elem, Var):
            # Simple variable - keep the historical plain-string
            # representation rather than wrapping it in a TupleLiteral,
            # since For.var's other consumers (exec, etc.) special-case
            # a bare str.
            var = first_elem.name
        else:
            var = first_elem

        self.consume(TokenType.IN, "Expected 'in'")
        iterable = self.expression()
        self.consume(TokenType.COLON, "Expected ':'")
        body = self._suite()
        else_body: Optional[Block] = None
        if self.match(TokenType.ELSE):
            self.consume(TokenType.COLON, "Expected ':'")
            else_body = self._suite()
        return For(var, iterable, body, line=ftok.line, is_async=is_async, else_body=else_body)

    def return_stmt(self) -> Return:
        self.consume(TokenType.RETURN, "Expected 'return'")
        if self.peek().type in (TokenType.NEWLINE, TokenType.DEDENT):
            self.optional_newlines()
            return Return(None)
        # "return a, b" (bare tuple, no parens) is the common way to return
        # multiple values -- reuse the same implicit-tuple collection as
        # assignment's right-hand side.
        val = self._parse_assignment_rhs()
        self.optional_newlines()
        return Return(val)

    def class_def(self):
        from .ast_nodes import ClassDef, Var as _Var
        self.consume(TokenType.CLASS, "Expected 'class'")
        name_tok = self.consume(TokenType.IDENT, "Expected class name")
        type_params = self._skip_type_param_list()
        base: _Var | None = None
        bases_list: list[_Var] = []
        class_kwargs: Dict[str, object] = {}
        def _parse_base_entry():
            # A base may be a dotted name (e.g. abc.ABC), built as a
            # single Var("abc.ABC") the same way dotted names are
            # resolved elsewhere (module attribute lookup by name), or a
            # `keyword=value` class-definition argument (e.g.
            # `metaclass=...`, or an arbitrary one like `tag="x"` meant
            # for __init_subclass__). EL has no metaclass support, so
            # `metaclass=` itself is still discarded, but every other
            # keyword is kept (its value expression, evaluated later at
            # class-creation time) so __init_subclass__ can see it.
            ident_tok = self.consume(TokenType.IDENT, "Expected base class name")
            name = ident_tok.lexeme
            while self.match(TokenType.DOT):
                part_tok = self.consume(TokenType.IDENT, "Expected name after '.' in base class")
                name += "." + part_tok.lexeme
            if self.match(TokenType.EQ):
                val_expr = self.expression()
                if name != "metaclass":
                    class_kwargs[name] = val_expr
                return None
            # A subscripted generic base (e.g. `class Box(Generic[T]):`
            # or `class Pair(Generic[K, V]):`) - EL doesn't enforce
            # generics/type parameters at all, so the subscript is
            # parsed and discarded; the base itself is just `Generic`.
            if self.peek().type == TokenType.LBRACK:
                depth = 0
                while True:
                    if self.peek().type == TokenType.LBRACK:
                        depth += 1
                    elif self.peek().type == TokenType.RBRACK:
                        depth -= 1
                    elif self.peek().type == TokenType.EOF:
                        raise ParseError("Unclosed '[' in generic base class")
                    self.pos += 1
                    if depth == 0:
                        break
            return _Var(name)

        if self.match(TokenType.LPAREN):
            if self.peek().type != TokenType.RPAREN:
                entry = _parse_base_entry()
                if entry is not None:
                    bases_list.append(entry)
                while self.match(TokenType.COMMA):
                    if self.peek().type == TokenType.RPAREN:
                        break
                    entry2 = _parse_base_entry()
                    if entry2 is not None:
                        bases_list.append(entry2)
            self.consume(TokenType.RPAREN, "Expected ')' after base list")
        if bases_list:
            base = bases_list[0]
        self.consume(TokenType.COLON, "Expected ':' after class header")
        body = self._suite()
        node = ClassDef(name_tok.lexeme, base, body, line=name_tok.line)
        if len(bases_list) > 1:
            node.bases = bases_list
        if class_kwargs:
            node.class_kwargs = class_kwargs
        if type_params:
            setattr(node, "type_params", type_params)
        return node

    def optional_newlines(self):
        while self.match(TokenType.NEWLINE):
            pass

    def try_stmt(self) -> TryExcept:
        self.consume(TokenType.TRY, "Expected 'try'")
        self.consume(TokenType.COLON, "Expected ':'")
        try_block = self._suite()
        handlers: List[tuple[Optional[str], Optional[str], Block]] = []
        else_block = None
        finally_block = None
        except_star_handlers = []
        while self.match(TokenType.EXCEPT):
            is_star = self.match(TokenType.STAR)
            type_name = None
            type_names: Optional[List[str]] = None
            var_name = None

            def _parse_dotted_type_name() -> str:
                ident_tok = self.consume(TokenType.IDENT, "Expected identifier")
                type_parts = [ident_tok.lexeme]
                while self.peek().type == TokenType.DOT and self.peek_ahead(1).type == TokenType.IDENT:
                    self.consume(TokenType.DOT, "Expected '.'")
                    type_parts.append(self.consume(TokenType.IDENT, "Expected identifier").lexeme)
                return ".".join(type_parts)

            if self.peek().type == TokenType.LPAREN and self.peek_ahead(1).type == TokenType.IDENT:
                # except (TypeA, TypeB) [as e]:
                self.consume(TokenType.LPAREN, "Expected '('")
                type_names = [_parse_dotted_type_name()]
                while self.match(TokenType.COMMA):
                    if self.peek().type == TokenType.RPAREN:
                        break
                    type_names.append(_parse_dotted_type_name())
                self.consume(TokenType.RPAREN, "Expected ')'")
                if self.match(TokenType.AS):
                    var_name = self.consume(TokenType.IDENT, "Expected variable name").lexeme
            elif self.peek().type == TokenType.IDENT:
                # Parse dotted exception type name (e.g., asyncio.TimeoutError)
                type_name = _parse_dotted_type_name()
                if self.match(TokenType.AS):
                    var_name = self.consume(TokenType.IDENT, "Expected variable name").lexeme
                else:
                    # optional second IDENT treated as variable without 'as'
                    if self.peek().type == TokenType.IDENT:
                        var_name = self.consume(TokenType.IDENT, "Expected variable name").lexeme
            self.consume(TokenType.COLON, "Expected ':'")
            blk = self._suite()
            if is_star:
                except_star_handlers.append((type_name or '', var_name, blk))
            elif type_names is not None:
                # Expand `except (A, B) as e:` into one handler per type,
                # all sharing the same var_name/block, so no interpreter
                # changes are needed to support multi-type handlers.
                for tn in type_names:
                    handlers.append((tn, var_name, blk))
            else:
                handlers.append((type_name, var_name, blk))
        if self.match(TokenType.ELSE):
            self.consume(TokenType.COLON, "Expected ':'")
            else_block = self._suite()
        if self.match(TokenType.FINALLY):
            self.consume(TokenType.COLON, "Expected ':'")
            finally_block = self._suite()
        if not handlers and not finally_block and not except_star_handlers:
            raise ParseError("'try' requires at least one except or finally")
        node = TryExcept(try_block, handlers, else_block, finally_block, line=self.peek().line)
        if except_star_handlers:
            node.except_star_handlers = except_star_handlers
        return node

    def import_stmt(self):
        self.consume(TokenType.IMPORT, "Expected 'import'")

        def _parse_one_import() -> ImportStmt:
            # dotted module name: IDENT ('.' IDENT)*
            first = self.consume(TokenType.IDENT, "Expected module name")
            parts = [first.lexeme]
            while self.match(TokenType.DOT):
                ident = self.consume(TokenType.IDENT, "Expected name after '.'")
                parts.append(ident.lexeme)
            full_name = ".".join(parts)
            alias = None
            if self.match(TokenType.AS):
                alias_tok = self.consume(TokenType.IDENT, "Expected alias name")
                alias = alias_tok.lexeme
            node = ImportStmt(full_name, line=first.line)
            if alias:
                # store alias on node (dynamic attribute)
                setattr(node, 'alias', alias)
            return node

        imports = [_parse_one_import()]
        # `import a, b.c as d, e` - comma-separated multiple modules in
        # one statement.
        while self.match(TokenType.COMMA):
            imports.append(_parse_one_import())
        self.optional_newlines()
        if len(imports) == 1:
            return imports[0]
        return Block(imports)

    def from_import_stmt(self) -> FromImportStmt:
        self.consume(TokenType.FROM, "Expected 'from'")
        # Support relative imports: leading dots indicate level. The
        # lexer tokenizes a run of 3 dots as a single ELLIPSIS token
        # (used elsewhere for the `...` literal), so `from ...pkg import
        # x` (3+ levels up) must count that as 3 dots, not fail to match
        # any DOT at all.
        rel_level = 0
        while True:
            if self.match(TokenType.DOT):
                rel_level += 1
            elif self.match(TokenType.ELLIPSIS):
                rel_level += 3
            else:
                break
        parts: list[str] = []
        first_tok = None
        if self.peek().type == TokenType.IDENT:
            first_tok = self.consume(TokenType.IDENT, "Expected module name")
            parts.append(first_tok.lexeme)
            while self.match(TokenType.DOT):
                ident = self.consume(TokenType.IDENT, "Expected name after '.'")
                parts.append(ident.lexeme)
        mod_name = ".".join(parts)
        self.consume(TokenType.IMPORT, "Expected 'import'")
        names: list[tuple[str,str]] = []
        # support star import: from mod import *
        if self.match(TokenType.STAR):
            names.append(("*", "*"))
        elif self.match(TokenType.LPAREN):
            # Parenthesized import list spanning lines:
            # `from mod import (a, b)` (lexer already suppresses newlines
            # inside brackets).
            while not self.match(TokenType.RPAREN):
                orig_tok = self.consume(TokenType.IDENT, "Expected symbol name")
                alias = orig_tok.lexeme
                if self.match(TokenType.AS):
                    alias_tok = self.consume(TokenType.IDENT, "Expected alias")
                    alias = alias_tok.lexeme
                names.append((orig_tok.lexeme, alias))
                if not self.match(TokenType.COMMA):
                    self.consume(TokenType.RPAREN, "Expected ')' in import list")
                    break
        else:
            while True:
                orig_tok = self.consume(TokenType.IDENT, "Expected symbol name")
                alias = orig_tok.lexeme
                if self.match(TokenType.AS):
                    alias_tok = self.consume(TokenType.IDENT, "Expected alias")
                    alias = alias_tok.lexeme
                names.append((orig_tok.lexeme, alias))
                if not self.match(TokenType.COMMA):
                    break
        self.optional_newlines()
        # When relative, remember the level on the node for interpreter resolution
        node = FromImportStmt(mod_name, names, line=(first_tok.line if first_tok else self.peek().line))
        if rel_level > 0:
            setattr(node, 'relative_level', rel_level)
        return node

    def with_stmt(self) -> With:
        # Check for async keyword
        is_async = False
        if self.match(TokenType.ASYNC):
            is_async = True

        self.consume(TokenType.WITH, "Expected 'with'")

        def _parse_with_items(allow_trailing_comma: bool = False) -> list[tuple[Expr, Optional[str | Expr]]]:
            items: list[tuple[Expr, Optional[str | Expr]]] = []
            while True:
                if allow_trailing_comma:
                    self.skip_newlines()
                expr = self.expression()
                var: Optional[str | Expr] = None
                if self.match(TokenType.AS):
                    # "as (a, b)" (possibly nested) tuple-unpacking target,
                    # e.g. `with CM() as (a, (b, c)):` - matching a context
                    # manager's __enter__ returning a tuple. A bare
                    # "as a, b" (no parens) is NOT tuple unpacking: that's
                    # two separate context managers (`a` and the next
                    # manager `b`, with no `as` of its own), so this only
                    # takes the parenthesized form.
                    if self.peek().type in (TokenType.LPAREN, TokenType.LBRACK):
                        var = self._parse_target_pattern_element()
                    elif (self.peek().type == TokenType.IDENT
                          and self.peek_ahead(1).type in (TokenType.DOT, TokenType.LBRACK)):
                        # Attribute/subscript target: `with cm() as b.x:`
                        # or `as d["k"]:` - matching CPython's star_target
                        # grammar (previously the parser consumed only the
                        # leading IDENT and then failed expecting ':').
                        var = self.call()
                    else:
                        var = self.consume(TokenType.IDENT, "Expected variable name after 'as'").lexeme
                items.append((expr, var))
                if allow_trailing_comma:
                    self.skip_newlines()
                if not self.match(TokenType.COMMA):
                    break
                if allow_trailing_comma:
                    self.skip_newlines()
                    if self.peek().type == TokenType.RPAREN:
                        break
            return items

        # Multiple context managers in one statement ("with A() as a, B() as
        # b:") desugar to nested With nodes, each with the next one (and
        # finally the real body) as its own body -- so __exit__ for each
        # manager still runs in the correct reverse order on the way out,
        # exactly as if they'd been written as nested `with` statements by
        # hand. No AST/interpreter/optimizer changes needed for this.
        managers: list[tuple[Expr, Optional[str | Expr]]] = []
        # PEP 617 parenthesized with-items: `with (A() as a, B() as b):`
        # (optionally spanning multiple lines, with an optional trailing
        # comma before the closing paren) - previously only the
        # unparenthesized form was handled, so the leading '(' was
        # consumed by self.expression()'s own parenthesized-expression
        # parsing instead, which doesn't understand 'as' inside it
        # ("Expected ')' after expression" once it hit the 'as' token).
        # Detected via backtracking: try the parenthesized-items reading,
        # and fall back to a single (possibly itself parenthesized)
        # expression if it doesn't actually fit that shape.
        parsed_parenthesized = False
        if self.peek().type == TokenType.LPAREN:
            saved_pos = self.pos
            try:
                self.consume(TokenType.LPAREN, "Expected '('")
                self.skip_newlines()
                candidate_items = _parse_with_items(allow_trailing_comma=True)
                self.skip_newlines()
                if self.peek().type == TokenType.RPAREN:
                    self.consume(TokenType.RPAREN, "Expected ')'")
                    if self.peek().type == TokenType.COLON:
                        managers = candidate_items
                        parsed_parenthesized = True
            except ParseError:
                pass
            if not parsed_parenthesized:
                self.pos = saved_pos
        if not parsed_parenthesized:
            managers = _parse_with_items()

        self.consume(TokenType.COLON, "Expected ':'")
        body = self._suite()

        result: With | None = None
        for expr, var in reversed(managers):
            inner_body = body if result is None else Block([result])
            result = With(expr, var, inner_body, is_async=is_async)
        assert result is not None
        return result

    def match_stmt(self) -> Match:
        self.consume(TokenType.MATCH, "Expected 'match'")
        target = self.expression()
        self.consume(TokenType.COLON, "Expected ':'")
        self.consume(TokenType.NEWLINE, "Expected newline")
        self.skip_newlines()
        self.consume(TokenType.INDENT, "Expected indented block")
        cases: list[Case] = []
        while self.peek().type == TokenType.CASE:
            self.consume(TokenType.CASE, "Expected 'case'")
            pat = self.parse_pattern()
            guard = None
            if self.match(TokenType.IF):
                guard = self.expression()
            self.consume(TokenType.COLON, "Expected ':'")
            body = self._suite()
            cases.append(Case(pat, guard, body))
        # close match block (consume the DEDENT that matches the 'match' INDENT)
        self.consume(TokenType.DEDENT, "Expected end of 'match' block")
        return Match(target, cases)

    def parse_pattern(self) -> Pattern:
        def parse_simple_pattern() -> Pattern:
            tok = self.peek()
            # wildcard
            if tok.type == TokenType.IDENT and tok.lexeme == '_':
                self.pos += 1
                return WildcardPattern()
            # dotted name: either a class pattern with a dotted class name
            # (e.g. `mod.Point(x, y)`) or a value pattern (e.g.
            # `case Status.PENDING:`), matched by evaluating the dotted
            # expression at match time and comparing with '==' rather
            # than being bound as a variable.
            if tok.type == TokenType.IDENT and self.peek_next().type == TokenType.DOT:
                from .ast_nodes import Var as _PatVar, Binary as _PatBinary, Literal as _PatLiteral
                dotted_name = tok.lexeme
                dotted_expr: Expr = _PatVar(tok.lexeme)
                self.pos += 1
                while self.peek().type == TokenType.DOT and self.tokens[self.pos + 1].type == TokenType.IDENT:
                    self.pos += 1  # consume '.'
                    part = self.peek().lexeme
                    dotted_name += "." + part
                    dotted_expr = _PatBinary(dotted_expr, 'attr', _PatLiteral(part))
                    self.pos += 1  # consume IDENT
                if self.peek().type != TokenType.LPAREN:
                    from .ast_nodes import ValuePattern as _ValuePattern
                    return _ValuePattern(dotted_expr)
                # Dotted class pattern: fall through to the class-pattern
                # parsing below with the already-consumed dotted name.
                self.pos += 1  # consume '('
                class_name = dotted_name
                args: list[Pattern] = []
                kw_args: list[tuple[str, Pattern]] = []
                if self.peek().type != TokenType.RPAREN:
                    while True:
                        t = self.peek()
                        if t.type == TokenType.IDENT and self.tokens[self.pos + 1].type == TokenType.EQ:
                            key = t.lexeme
                            self.pos += 2
                            val_pat = self.parse_pattern()
                            kw_args.append((key, val_pat))
                        else:
                            args.append(self.parse_pattern())
                        if self.match(TokenType.COMMA):
                            if self.peek().type == TokenType.RPAREN:
                                break
                            else:
                                continue
                        else:
                            break
                self.consume(TokenType.RPAREN, "Expected ')' in class pattern")
                return ClassPattern(class_name, args, kw_args)
            # class pattern: Name(x, y, _)
            # Lookahead IDENT LPAREN
            if tok.type == TokenType.IDENT and self.peek_next().type == TokenType.LPAREN:
                class_name = tok.lexeme
                self.pos += 2  # consume IDENT and '('
                args: list[Pattern] = []
                kw_args: list[tuple[str, Pattern]] = []
                if self.peek().type != TokenType.RPAREN:
                    while True:
                        t = self.peek()
                        # keyword-style: IDENT '=' pattern (Python's class
                        # pattern syntax, e.g. `Point(x=0, y=0)`)
                        if t.type == TokenType.IDENT and self.tokens[self.pos+1].type == TokenType.EQ:
                            key = t.lexeme
                            self.pos += 2  # IDENT and '='
                            val_pat = self.parse_pattern()
                            kw_args.append((key, val_pat))
                        else:
                            # Positional sub-pattern: a name/'_' (bound by
                            # position via __match_args__), a literal
                            # (e.g. `Vec3(0, 0, 0)`), or any other nested
                            # pattern Python's match syntax allows there.
                            args.append(self.parse_pattern())
                        if self.match(TokenType.COMMA):
                            # Allow trailing comma
                            if self.peek().type == TokenType.RPAREN:
                                break
                            else:
                                continue
                        else:
                            break
                self.consume(TokenType.RPAREN, "Expected ')' in class pattern")
                return ClassPattern(class_name, args, kw_args)
            # signed number literal pattern: `case -1:`
            if tok.type == TokenType.MINUS and self.peek_ahead(1).type == TokenType.NUMBER:
                self.pos += 1
                lit = self.primary()
                from .ast_nodes import Literal as _Lit
                if isinstance(lit, _Lit):
                    return LiteralPattern(-lit.value)
            # literal
            if tok.type in (TokenType.NUMBER, TokenType.STRING, TokenType.TRUE, TokenType.FALSE, TokenType.NULL):
                lit = self.primary()
                from .ast_nodes import Literal as _Lit
                if isinstance(lit, _Lit):
                    return LiteralPattern(lit.value)
            # variable binding
            if tok.type == TokenType.IDENT:
                self.pos += 1
                return VarPattern(tok.lexeme)
            # tuple pattern (supports a single *name rest)
            if tok.type == TokenType.LPAREN:
                self.pos += 1
                elements: list[Pattern] = []
                has_comma = False
                if self.peek().type != TokenType.RPAREN:
                    # first element may be '*' IDENT
                    if self.match(TokenType.STAR):
                        ident_tok = self.consume(TokenType.IDENT, "Expected name after * in pattern")
                        from .ast_nodes import StarRestPattern as _StarRest
                        elements.append(_StarRest(ident_tok.lexeme))
                    else:
                        elements.append(self.parse_pattern())
                    while self.match(TokenType.COMMA):
                        has_comma = True
                        if self.peek().type == TokenType.RPAREN:
                            break
                        if self.match(TokenType.STAR):
                            ident_tok = self.consume(TokenType.IDENT, "Expected name after * in pattern")
                            from .ast_nodes import StarRestPattern as _StarRest
                            elements.append(_StarRest(ident_tok.lexeme))
                        else:
                            elements.append(self.parse_pattern())
                self.consume(TokenType.RPAREN, "Expected ')' in pattern")
                # A single uncomma'd element in parens is grouping, e.g.
                # `(1 | 2)` == the inner pattern - not a 1-tuple pattern
                # (which would require a sequence value to match).
                if len(elements) == 1 and not has_comma:
                    return elements[0]
                return TuplePattern(elements)
            # list/sequence pattern: [pat, ...] (supports a single *name
            # rest) - matched the same way as a tuple pattern, since
            # Python's match treats `[...]` and `(...)` sequence patterns
            # identically (both match any list or tuple at runtime).
            if tok.type == TokenType.LBRACK:
                self.pos += 1
                elements = []
                if self.peek().type != TokenType.RBRACK:
                    if self.match(TokenType.STAR):
                        ident_tok = self.consume(TokenType.IDENT, "Expected name after * in pattern")
                        from .ast_nodes import StarRestPattern as _StarRest
                        elements.append(_StarRest(ident_tok.lexeme))
                    else:
                        elements.append(self.parse_pattern())
                    while self.match(TokenType.COMMA):
                        if self.peek().type == TokenType.RBRACK:
                            break
                        if self.match(TokenType.STAR):
                            ident_tok = self.consume(TokenType.IDENT, "Expected name after * in pattern")
                            from .ast_nodes import StarRestPattern as _StarRest
                            elements.append(_StarRest(ident_tok.lexeme))
                        else:
                            elements.append(self.parse_pattern())
                self.consume(TokenType.RBRACK, "Expected ']' in pattern")
                return TuplePattern(elements)
            # dict pattern: {"k": pat, ...}
            if tok.type == TokenType.LBRACE:
                self.pos += 1
                entries: list[tuple[str, Pattern]] = []
                rest_name = None
                if self.peek().type != TokenType.RBRACE:
                    while True:
                        if self.match(TokenType.POW):
                            ident_tok = self.consume(TokenType.IDENT, "Expected name after '**' in mapping pattern")
                            rest_name = ident_tok.lexeme
                            if self.match(TokenType.COMMA) and self.peek().type != TokenType.RBRACE:
                                raise ParseError("'**' must be the last element in a mapping pattern")
                            break
                        key_expr = self.expression()
                        from .ast_nodes import Literal as _Lit
                        if isinstance(key_expr, _Lit):
                            # Literal keys (str/int/float/bool/null/bytes)
                            key_val = key_expr.value
                        else:
                            # Dotted value-pattern key (e.g. Status.PENDING):
                            # evaluated and compared by == at match time.
                            key_val = key_expr
                        self.consume(TokenType.COLON, "Expected ':' in dict pattern")
                        entries.append((key_val, self.parse_pattern()))
                        if not self.match(TokenType.COMMA):
                            break
                self.consume(TokenType.RBRACE, "Expected '}' in dict pattern")
                return DictPattern(entries, rest_name)
            raise ParseError("Invalid pattern")

        first = parse_simple_pattern()
        if self.match(TokenType.PIPE):
            options: list[Pattern] = [first]
            options.append(parse_simple_pattern())
            while self.match(TokenType.PIPE):
                options.append(parse_simple_pattern())
            first = OrPattern(options)
        if self.match(TokenType.AS):
            from .ast_nodes import AsPattern as _AsPattern
            name_tok = self.consume(TokenType.IDENT, "Expected name after 'as' in pattern")
            return _AsPattern(first, name_tok.lexeme)
        return first

    # Expressions with precedence
    def expression(self, allow_bare_walrus: bool = True) -> Expr:
        if self.peek().type == TokenType.LAMBDA:
            return self.lambda_expr()
        # Check for walrus operator (assignment expression)
        # We need to check if this is a simple identifier followed by :=
        if self.peek().type == TokenType.IDENT:
            # Look ahead for :=
            saved_pos = self.pos
            name = self.peek().lexeme
            self.pos += 1  # consume identifier
            if self.match(TokenType.WALRUS):
                if not allow_bare_walrus:
                    # Matches CPython: `x := True` as a standalone
                    # statement is a SyntaxError (named expressions
                    # can't rebind an unparenthesized target at the
                    # top level of an expression statement); wrapping
                    # it in parens - `(x := True)` - is fine, since
                    # that recurses back into expression() with the
                    # default allow_bare_walrus=True.
                    raise ParseError(
                        "Named expression must be parenthesized when used as a statement"
                    )
                # This is an assignment expression
                value = self.expression()
                from .ast_nodes import AssignExpr
                return AssignExpr(name, value, self.peek().line)
            else:
                # Not a walrus, restore position and continue normally
                self.pos = saved_pos
        return self.conditional_expr()

    def lambda_expr(self) -> Expr:
        line = self.peek().line
        self.consume(TokenType.LAMBDA, "Expected 'lambda'")
        params: List[str] = []
        vararg: Optional[str] = None
        kwvar: Optional[str] = None
        default_exprs: Dict[str, Expr] = {}
        posonly_count = 0
        kwonly_start: Optional[int] = None
        if self.peek().type != TokenType.COLON:
            while True:
                if self.match(TokenType.SLASH):
                    posonly_count = len(params)
                    if not self.match(TokenType.COMMA):
                        break
                    continue
                if self.match(TokenType.POW):
                    kwvar = self.consume(TokenType.IDENT, "Expected name after '**'").lexeme
                    break
                if self.match(TokenType.STAR):
                    if self.peek().type != TokenType.IDENT:
                        if not self.match(TokenType.COMMA):
                            raise ParseError("Expected parameter name after bare '*'")
                        kwonly_start = len(params)
                        continue
                    vararg = self.consume(TokenType.IDENT, "Expected name after '*'").lexeme
                    kwonly_start = len(params)
                else:
                    pname = self.consume(TokenType.IDENT, "Expected parameter name").lexeme
                    params.append(pname)
                    if self.match(TokenType.EQ):
                        default_exprs[pname] = self.conditional_expr()
                if not self.match(TokenType.COMMA):
                    break
                if self.peek().type == TokenType.COLON:
                    break
        self.consume(TokenType.COLON, "Expected ':' after lambda parameters")
        body = self.expression()
        from .ast_nodes import Lambda
        lam = Lambda(params, body, line, vararg, kwvar)
        if default_exprs:
            lam._default_exprs = default_exprs  # type: ignore[attr-defined]
        if kwonly_start is not None:
            setattr(lam, 'kwonly_count', len(params) - kwonly_start)
        if posonly_count:
            setattr(lam, 'posonly_count', posonly_count)
        return lam

    def conditional_expr(self) -> Expr:
        """Parse ternary conditional: expr if condition else expr"""
        expr = self.or_expr()

        # Check for 'if' keyword (ternary conditional)
        if self.peek().type == TokenType.IF:
            self.pos += 1  # consume 'if'
            condition = self.or_expr()
            self.consume(TokenType.ELSE, "Expected 'else' in conditional expression")
            false_value = self.conditional_expr()  # Right-associative
            from .ast_nodes import ConditionalExpr
            return ConditionalExpr(expr, condition, false_value, self.peek().line)

        return expr

    def or_expr(self) -> Expr:
        expr = self.and_expr()
        while self.match(TokenType.OR):
            right = self.and_expr()
            expr = Binary(expr, "or", right)
        return expr

    def and_expr(self) -> Expr:
        expr = self.equality()
        while self.match(TokenType.AND):
            right = self.equality()
            expr = Binary(expr, "and", right)
        return expr

    def equality(self) -> Expr:
        # All of Python's comparison operators (<, <=, >, >=, ==, !=, in,
        # not in, is, is not) sit at one precedence level and chain
        # together into a single `and`-of-adjacent-pairs comparison, e.g.
        # `1 < 2 == 2` means `1 < 2 and 2 == 2` (True), not `(1 < 2) ==
        # 2` (False) - so they're all parsed by one loop here rather
        # than split across two tiers (which previously only chained
        # correctly within each tier separately, silently falling back
        # to evaluating the first tier's bool result against the next
        # operand whenever a mix like `<` then `==` appeared unparenthesized).
        operands: list[Expr] = [self.not_expr()]
        ops: list[str] = []
        negate: list[bool] = []
        while True:
            if self.match(TokenType.LT):
                op, neg = "<", False
            elif self.match(TokenType.LTE):
                op, neg = "<=", False
            elif self.match(TokenType.GT):
                op, neg = ">", False
            elif self.match(TokenType.GTE):
                op, neg = ">=", False
            elif self.match(TokenType.EQEQ):
                op, neg = "==", False
            elif self.match(TokenType.BANGEQ):
                op, neg = "!=", False
            elif self.match(TokenType.IN):
                op, neg = "in", False
            elif self.match(TokenType.NOT):
                if self.match(TokenType.IN):
                    op, neg = "in", True
                else:
                    raise ParseError("'not' must be followed by 'in' in this context")
            elif self.match(TokenType.IS):
                if self.match(TokenType.NOT):
                    op, neg = "is", True
                else:
                    op, neg = "is", False
            else:
                break
            ops.append(op)
            negate.append(neg)
            operands.append(self.not_expr())
        if not ops:
            return operands[0]
        if len(ops) == 1:
            if negate[0]:
                return Unary("not", Binary(operands[0], ops[0], operands[1]))
            return Binary(operands[0], ops[0], operands[1])
        from .ast_nodes import ChainedComparison as _ChainedComparison
        return _ChainedComparison(operands, ops, negate)

    def not_expr(self) -> Expr:
        """Handle 'not' operator (logical negation)"""
        if self.match(TokenType.NOT):
            if self.peek().type == TokenType.IN:
                self.pos -= 1
                return self.bitwise_or()
            # Bare 'not' binds looser than comparisons (but tighter than
            # 'and'/'or'): `not a in b` means `not (a in b)`, and
            # `not a < b == c` means `not (a < b == c)` - so the operand
            # must be able to consume a full comparison chain, not just
            # a single bitwise_or() term, otherwise `not 1 in [2, 3]`
            # parsed as `(not 1) in [2, 3]` instead.
            expr = self.equality()
            return Unary("not", expr)
        return self.bitwise_or()

    def bitwise_or(self) -> Expr:
        """Parse bitwise OR (|) operator"""
        expr = self.bitwise_xor()
        while self.match(TokenType.PIPE):
            right = self.bitwise_xor()
            expr = Binary(expr, "|", right)
        return expr

    def bitwise_xor(self) -> Expr:
        """Parse bitwise XOR (^) operator"""
        expr = self.bitwise_and()
        while self.match(TokenType.CARET):
            right = self.bitwise_and()
            expr = Binary(expr, "^", right)
        return expr

    def bitwise_and(self) -> Expr:
        """Parse bitwise AND (&) operator"""
        expr = self.shift_expr()
        while self.match(TokenType.AMPERSAND):
            right = self.shift_expr()
            expr = Binary(expr, "&", right)
        return expr

    def shift_expr(self) -> Expr:
        """Parse bit shift operators (<< and >>)"""
        expr = self.term()
        while True:
            if self.match(TokenType.LSHIFT):
                expr = Binary(expr, "<<", self.term())
            elif self.match(TokenType.RSHIFT):
                expr = Binary(expr, ">>", self.term())
            else:
                break
        return expr

    def term(self) -> Expr:
        expr = self.factor()
        while True:
            if self.match(TokenType.PLUS):
                expr = Binary(expr, "+", self.factor())
            elif self.match(TokenType.MINUS):
                expr = Binary(expr, "-", self.factor())
            else:
                break
        return expr

    def factor(self) -> Expr:
        expr = self.unary()
        while True:
            if self.match(TokenType.STAR):
                expr = Binary(expr, "*", self.unary())
            elif self.match(TokenType.SLASH):
                expr = Binary(expr, "/", self.unary())
            elif self.match(TokenType.SLASH2):
                expr = Binary(expr, "//", self.unary())
            elif self.match(TokenType.PERCENT):
                expr = Binary(expr, "%", self.unary())
            elif self.match(TokenType.AT):
                expr = Binary(expr, "@", self.unary())
            else:
                break
        return expr

    def power(self) -> Expr:
        expr = self.call()
        if self.match(TokenType.POW):
            # '**' is right-associative, and binds tighter than a leading
            # unary '-'/'+'/'~' on its right-hand side (e.g. 2 ** -1), so
            # the RHS recurses into unary() rather than power().
            return Binary(expr, "**", self.unary())
        return expr

    def unary(self) -> Expr:
        line = self.peek().line
        if self.match(TokenType.AWAIT):
            expr = self.unary()
            return Await(expr, line=line)
        if self.match(TokenType.YIELD):
            # Check for yield from
            if self.match(TokenType.FROM):
                expr = self.expression()
                return YieldFrom(expr, line=line)
            # yield can have optional value - parse full expression
            if self.peek().type in (TokenType.NEWLINE, TokenType.EOF, TokenType.RPAREN, TokenType.RBRACK, TokenType.RBRACE, TokenType.COMMA):
                return Yield(None, line=line)
            # "yield a, b" (bare tuple, no parens) mirrors "return a, b":
            # reuse the same implicit-tuple collection as assignment's RHS.
            expr = self._parse_assignment_rhs()
            return Yield(expr, line=line)
        if self.match(TokenType.NOT):
            return Unary("not", self.unary())
        if self.match(TokenType.MINUS):
            # Unary '-'/'+'/'~' bind looser than '**', so -2 ** 2 == -(2 ** 2).
            return Unary("-", self.unary())
        if self.match(TokenType.PLUS):
            return Unary("+", self.unary())
        if self.match(TokenType.TILDE):
            return Unary("~", self.unary())
        return self.power()

    def _parse_comp_loop_var(self, err_msg: str) -> "str | tuple":
        """Parse a comprehension/genexpr loop variable: a bare name
        (x for x in ...), a tuple-unpacking pattern (k, v for k, v in
        ... / (k, v) for (k, v) in ...), or a nested sub-pattern within
        either (a, (b, c) for a, (b, c) in ...) - returns a plain str
        for a bare name, or a (possibly nested) tuple of str/tuple for
        a pattern. Star patterns aren't supported here (only in full
        `for` statements) - this covers the common dict.items()-style
        and nested-unpacking cases."""
        def parse_element() -> "str | tuple":
            if self.peek().type in (TokenType.LPAREN, TokenType.LBRACK):
                # `[a, b]` is just as valid a comprehension loop-variable
                # sub-pattern as `(a, b)` - e.g. `for [a, b] in pairs`
                # (matching Python's own `for [a, b] in pairs:`) -
                # previously only the parenthesized form was accepted
                # here.
                opening = self.peek().type
                closing = TokenType.RPAREN if opening == TokenType.LPAREN else TokenType.RBRACK
                self.pos += 1
                items: List["str | tuple"] = []
                if self.peek().type != closing:
                    items.append(parse_element())
                    while self.match(TokenType.COMMA):
                        if self.peek().type == closing:
                            break
                        items.append(parse_element())
                self.consume(closing, f"Expected '{')' if closing == TokenType.RPAREN else ']'}' after loop variable")
                return tuple(items)
            return self.consume(TokenType.IDENT, err_msg).lexeme

        first = parse_element()
        if self.peek().type != TokenType.COMMA:
            return first
        names: List["str | tuple"] = [first]
        while self.match(TokenType.COMMA):
            if self.peek().type == TokenType.IN:
                break
            names.append(parse_element())
        return tuple(names)

    def _parse_extra_comp_if_conditions(self, cond: Optional[Expr]) -> Optional[Expr]:
        """Consume any further 'if' clauses after a comprehension clause's
        first one (Python allows chaining any number: `for x in y if a if
        b if c`), ANDing them together with the already-parsed `cond`
        (which may be None if there wasn't a first 'if' at all)."""
        while self.match(TokenType.IF):
            nxt = self.or_expr()
            cond = nxt if cond is None else Binary(cond, "and", nxt)
        return cond

    def _try_parse_genexpr_tail(self, first: Expr) -> Optional[Expr]:
        """If the next token(s) start a generator-expression tail ('for ...'
        or 'async for ...') following an already-parsed leading expression,
        parse the rest of it (loop var/iterable/condition/any extra for/if
        clauses) and return the GeneratorExpression. Does NOT consume a
        closing ')' -- callers decide what follows. Returns None (with the
        parser position unchanged) if this isn't a generator expression.

        Shared by the parenthesized-expression site ("(x for x in y)") and
        a bare call argument ("sum(x for x in y)", no extra parens needed
        around the genexpr when it's the call's only argument).
        """
        is_async_genexpr: Optional[bool] = False
        if self.match(TokenType.ASYNC):
            if self.peek().type == TokenType.FOR:
                is_async_genexpr = True
                self.consume(TokenType.FOR, "Expected 'for' after 'async'")
            else:
                # Not async for, backtrack
                self.pos -= 1
                is_async_genexpr = False
                return None
        elif self.match(TokenType.FOR):
            pass
        else:
            return None

        var = self._parse_comp_loop_var("Expected loop variable in generator expression")
        self.consume(TokenType.IN, "Expected 'in' in generator expression")
        iter_expr = self.or_expr()  # Use or_expr to avoid ternary parsing in comprehension
        cond_expr = None
        if self.match(TokenType.IF):
            cond_expr = self.or_expr()  # Use or_expr to avoid ternary parsing
        cond_expr = self._parse_extra_comp_if_conditions(cond_expr)

        from .ast_nodes import CompClause
        extras: list[CompClause] = []
        while True:
            clause_is_async = False
            if self.match(TokenType.ASYNC):
                if self.peek().type == TokenType.FOR:
                    clause_is_async = True
                    self.consume(TokenType.FOR, "Expected 'for' after 'async'")
                else:
                    break
            elif self.match(TokenType.FOR):
                clause_is_async = False
            else:
                break

            vtok = self._parse_comp_loop_var("Expected loop variable in generator expression")
            self.consume(TokenType.IN, "Expected 'in' in generator expression")
            it_expr = self.or_expr()  # Use or_expr to avoid ternary parsing in comprehension
            c_expr = None
            if self.match(TokenType.IF):
                c_expr = self.or_expr()  # Use or_expr to avoid ternary parsing
            c_expr = self._parse_extra_comp_if_conditions(c_expr)
            extras.append(CompClause(vtok, it_expr, c_expr, clause_is_async))

        return GeneratorExpression(first, var, iter_expr, cond_expr, extras, is_async_genexpr)

    def call(self) -> Expr:
        expr = self.primary()
        while True:
            if self.match(TokenType.LPAREN):
                args: List[Expr] = []
                kw_args: List[tuple[str, Expr]] = []
                star_args: List[Expr] = []
                kw_star_args: List[Expr] = []
                arg_order: List[tuple[str, int]] = []
                if self.peek().type != TokenType.RPAREN:
                    while True:
                        # **kw unpack
                        if self.match(TokenType.POW):
                            kw_star_args.append(self.expression())
                            arg_order.append(('kwstar', len(kw_star_args) - 1))
                        # *arg unpack (ensure not **)
                        elif self.match(TokenType.STAR):
                            # record order by inserting sentinel in args list
                            star_args.append(self.expression())
                            from .ast_nodes import Var as _Var
                            args.append(_Var("__STAR_SENTINEL__"))
                            arg_order.append(('star', len(star_args) - 1))
                        # keyword arg (IDENT '=') but not equality '=='
                        elif self.peek().type == TokenType.IDENT and self.tokens[self.pos + 1].type == TokenType.EQ and self.tokens[self.pos + 2].type != TokenType.EQ:
                            name = self.consume(TokenType.IDENT, "Expected identifier").lexeme
                            self.consume(TokenType.EQ, "Expected '=' in keyword argument")
                            val = self.expression()
                            kw_args.append((name, val))
                            arg_order.append(('kw', len(kw_args) - 1))
                        else:
                            first_arg = self.expression()
                            # A bare generator expression as the call's only
                            # argument doesn't need its own parens, e.g.
                            # sum(x for x in y) -- but only when nothing else
                            # has been parsed yet (it must be the sole arg).
                            if not args and not kw_args and not star_args and not kw_star_args:
                                genexpr = self._try_parse_genexpr_tail(first_arg)
                                if genexpr is not None:
                                    args.append(genexpr)
                                    arg_order.append(('pos', len(args) - 1))
                                    break
                            args.append(first_arg)
                            arg_order.append(('pos', len(args) - 1))
                        if not self.match(TokenType.COMMA):
                            break
                        if self.peek().type == TokenType.RPAREN:
                            break
                call_line = self.peek().line
                self.consume(TokenType.RPAREN, "Expected ')'")
                expr = Call(expr, args, kw_args, line=call_line, star_args=star_args, kw_star_args=kw_star_args, arg_order=arg_order)
            elif self.match(TokenType.LBRACK):
                # slice or index
                if self.peek().type == TokenType.RBRACK:
                    raise ParseError("Empty index [] not allowed")
                start = end = step = None
                save_pos = self.pos
                had_colon = False
                def parse_optional_expr():
                    if self.peek().type in (TokenType.RBRACK, TokenType.COLON):
                        return None
                    return self.expression()
                first = parse_optional_expr()
                if self.match(TokenType.COLON):
                    had_colon = True
                    start = first
                    end = parse_optional_expr()
                    if self.match(TokenType.COLON):
                        step = parse_optional_expr()
                else:
                    # simple index
                    expr_index = first
                    if expr_index is None:
                        raise ParseError("Invalid index expression")
                    # Multi-arg subscript, e.g. Dict[str, int] - Python
                    # parses this as indexing with a tuple; EL's own
                    # list/dict indexing never uses multiple args, but
                    # typing-style generics (and NumPy-style multi-dim
                    # indexing) rely on this.
                    if self.peek().type == TokenType.COMMA:
                        index_elements = [expr_index]
                        while self.match(TokenType.COMMA):
                            if self.peek().type == TokenType.RBRACK:
                                break
                            index_elements.append(self.expression())
                        expr_index = TupleLiteral(index_elements)
                    self.consume(TokenType.RBRACK, "Expected ']' after index")
                    expr = Index(expr, expr_index)
                    continue
                self.consume(TokenType.RBRACK, "Expected ']' to close slice")
                expr = SliceExpr(expr, start, end, step)
            elif self.match(TokenType.DOT):
                # attribute access - allow keywords as attribute names
                name_tok = self.peek()
                if name_tok.type == TokenType.IDENT:
                    self.pos += 1
                    attr_name = name_tok.lexeme
                elif name_tok.type.name in ['MATCH', 'CASE', 'ASYNC', 'AWAIT', 'CLASS', 'DEF', 'IF', 'ELSE', 'ELIF', 'WHILE', 'FOR', 'IN', 'RETURN', 'BREAK', 'CONTINUE', 'PASS', 'TRY', 'EXCEPT', 'FINALLY', 'RAISE', 'DEL', 'WITH', 'AS', 'IMPORT', 'FROM', 'AND', 'OR', 'NOT', 'IS', 'TRUE', 'FALSE', 'NULL']:
                    # Allow keywords as attribute names
                    self.pos += 1
                    attr_name = name_tok.lexeme
                else:
                    raise ParseError(f"Expected attribute name at {name_tok.line}:{name_tok.column}")
                expr = Binary(expr, 'attr', Literal(attr_name))
            else:
                break
        return expr

    def _istring_parts(self, raw: str) -> list[Expr]:
        """Parse one ISTRING token's raw content into its literal-text/
        expression parts (the body of what primary()'s ISTRING branch
        used to build inline), factored out so adjacent-literal
        concatenation can combine several STRING/ISTRING tokens (e.g.
        `f"{x}" f" and {y}"`, or an f-string next to a plain string)
        into one InterpString instead of only ever consuming a single
        token - every part after the first literal used to be silently
        dropped."""
        parts: list[Expr] = []
        buf: list[str] = []
        i = 0
        while i < len(raw):
            # Literal brace escapes: {{ -> { and }} -> } (Python f-string
            # convention), checked before treating { as an expression start.
            if raw[i] == '{' and i + 1 < len(raw) and raw[i + 1] == '{':
                buf.append('{')
                i += 2
                continue
            if raw[i] == '}' and i + 1 < len(raw) and raw[i + 1] == '}':
                buf.append('}')
                i += 2
                continue
            if raw[i] == '{':
                # flush buffer
                if buf:
                    parts.append(Literal(''.join(buf)))
                    buf = []
                # find closing '}' (no nested braces inside expressions for simplicity)
                j = i + 1
                depth = 1
                while j < len(raw) and depth > 0:
                    if raw[j] == '{':
                        depth += 1
                    elif raw[j] == '}':
                        depth -= 1
                        if depth == 0:
                            break
                    j += 1
                if j >= len(raw) or raw[j] != '}':
                    raise ParseError("Unclosed { in interpolated string")
                expr_src = raw[i+1:j]
                # Detect a top-level ':' that separates expression from format spec.
                # Top-level means not inside (), [], or {}.
                fmt_spec: str = ""
                colon_pos = -1
                _depth = 0
                _in_str: str | None = None
                _k = 0
                while _k < len(expr_src):
                    _ch = expr_src[_k]
                    if _in_str is not None:
                        if _ch == '\\':
                            _k += 1
                        elif _ch == _in_str:
                            _in_str = None
                    elif _ch in ("'", '"'):
                        _in_str = _ch
                    elif _ch in "([{":
                        _depth += 1
                    elif _ch in ")]}":
                        _depth -= 1
                    elif _ch == ":" and _depth == 0:
                        colon_pos = _k
                        break
                    _k += 1
                if colon_pos != -1:
                    fmt_spec = expr_src[colon_pos + 1:]
                    expr_src = expr_src[:colon_pos]
                # Detect a top-level '!r'/'!s'/'!a' conversion suffix
                # (must come after the expression, before any ':' spec,
                # and not be part of a '!=' comparison).
                conversion: str | None = None
                if (len(expr_src) >= 2 and expr_src[-2] == '!'
                        and expr_src[-1] in ('r', 's', 'a')):
                    conversion = expr_src[-1]
                    expr_src = expr_src[:-2]
                # Detect the self-documenting f"{expr=}" suffix: a
                # trailing '=' not part of '==', '!=', '<=', '>='.
                self_doc: str | None = None
                stripped = expr_src.rstrip()
                if (stripped.endswith('=')
                        and not stripped.endswith(('==', '!=', '<=', '>='))):
                    self_doc = expr_src
                    expr_src = stripped[:-1]
                # Parse inner expression. Lexer treats leading
                # whitespace as significant indentation (it's
                # designed for whole-program input, line 1 column 1
                # included) - an f-string field like `f"{ {1, 2} }"`
                # (deliberate spacing, or just `{1,2,3}`'s leading
                # space before a set/dict literal) fed its leading
                # space straight to the lexer and got a spurious
                # INDENT token, breaking the sub-parse entirely.
                # Stripping is safe here: Python expression syntax
                # itself is whitespace-insensitive at this level.
                from .lexer import Lexer as _L
                inner_tokens = _L(expr_src.strip()).lex()
                # Create a tiny parser to parse a single expression
                inner_p = Parser(inner_tokens)
                inner_expr = inner_p.expression()
                if fmt_spec or conversion or self_doc:
                    parts.append(FormattedValue(inner_expr, fmt_spec, conversion, self_doc))
                else:
                    parts.append(inner_expr)
                i = j + 1
            else:
                buf.append(raw[i])
                i += 1
        if buf:
            parts.append(Literal(''.join(buf)))
        return parts

    def primary(self) -> Expr:
        tok = self.peek()
        if tok.type == TokenType.ISTRING or tok.type == TokenType.STRING:
            # Adjacent string/f-string literals are concatenated at
            # parse time (Python's implicit string-literal
            # concatenation: `"a" "b"` == "ab", `f"{x}" f" and {y}"`
            # == f"{x} and {y}", including across a line break inside
            # parens or a backslash continuation) - collect every
            # consecutive STRING/ISTRING token's parts into one
            # InterpString (or a plain Literal if none of them were
            # actually an f-string).
            all_parts: list[Expr] = []
            saw_istring = False
            while True:
                t = self.peek()
                if t.type == TokenType.ISTRING:
                    self.pos += 1
                    saw_istring = True
                    all_parts.extend(self._istring_parts(t.lexeme))
                elif t.type == TokenType.STRING:
                    self.pos += 1
                    all_parts.append(Literal(t.lexeme))
                else:
                    break
            if not saw_istring:
                return Literal(''.join(p.value for p in all_parts))  # type: ignore[attr-defined]
            # Merge adjacent plain-Literal parts (e.g. the boundary
            # between two concatenated literals) into one, matching
            # what a single token's own buffering already produces.
            # Only merge actual string-literal text chunks: a
            # non-FormattedValue expression part that happens to parse
            # to a Literal (e.g. `f"a{1}b"`'s `1` -> Literal(1), or
            # `f"{x}{y}"` with literal ints) is a value to be
            # stringified at eval time, not text - merging it via
            # `str + int` crashed the parser (and merging int+int
            # produced the wrong answer, `f"{1}{2}"` -> "3").
            merged: list[Expr] = []
            for p in all_parts:
                if (isinstance(p, Literal) and isinstance(p.value, str)
                        and merged and isinstance(merged[-1], Literal)
                        and isinstance(merged[-1].value, str)):
                    merged[-1] = Literal(merged[-1].value + p.value)
                else:
                    merged.append(p)
            return InterpString(merged)
        if tok.type == TokenType.NUMBER:
            self.pos += 1
            if tok.lexeme[-1:].lower() == "j":
                return Literal(complex(0, float(tok.lexeme[:-1])))
            is_non_decimal = tok.lexeme[:2].lower() in ("0b", "0o", "0x")
            if not is_non_decimal and ("." in tok.lexeme or "e" in tok.lexeme.lower()):
                return Literal(float(tok.lexeme))
            try:
                # Base 0 auto-detects the 0b/0o/0x prefix and - exactly
                # like real Python's own grammar - rejects a plain
                # decimal literal with a leading zero (e.g. `007`), which
                # otherwise reads as accidental octal. Without this
                # try/except, that case raised an unguarded Python
                # ValueError straight out of the parser instead of a
                # clean, catchable syntax error.
                return Literal(int(tok.lexeme, 0))
            except ValueError:
                raise ParseError(
                    f"Invalid decimal literal '{tok.lexeme}' at line {tok.line}: "
                    f"leading zeros in decimal integer literals are not permitted; "
                    f"use an 0o prefix for octal integers"
                )
        if tok.type == TokenType.BYTES:
            self.pos += 1
            # Bytes-literal escapes (e.g. \xff) are already resolved to a
            # raw byte value 0-255 (chr(0xff)) by the lexer's shared
            # escape handling - encode with latin-1 (a direct 1:1
            # codepoint<->byte mapping for 0-255) rather than utf-8,
            # which would re-encode e.g. chr(0xff) into the two-byte
            # UTF-8 sequence for U+00FF instead of the single raw byte
            # 0xFF, corrupting every non-ASCII byte in the literal.
            value = tok.lexeme
            while self.peek().type == TokenType.BYTES:
                value += self.peek().lexeme
                self.pos += 1
            return Literal(value.encode('latin-1', errors='surrogateescape'))
        if tok.type == TokenType.TRUE:
            self.pos += 1
            return Literal(True)
        if tok.type == TokenType.FALSE:
            self.pos += 1
            return Literal(False)
        if tok.type == TokenType.NULL:
            self.pos += 1
            return Literal(None)
        if tok.type == TokenType.ELLIPSIS:
            self.pos += 1
            return Literal(...)
        if tok.type == TokenType.IDENT:
            self.pos += 1
            return Var(tok.lexeme)
        if tok.type in (TokenType.MATCH, TokenType.CASE):
            # 'match'/'case' are only statement-starting soft keywords
            # in real Python - the match-STATEMENT itself is dispatched
            # before expression parsing ever runs (on 'match EXPR:' at
            # statement start), and CASE is only ever consumed inside
            # its own case-block loop - so seeing either token here
            # unambiguously means it's being used as a plain identifier
            # (e.g. calling a function/method literally named `match`,
            # like pathlib.Path.match()).
            self.pos += 1
            return Var(tok.lexeme)
        if tok.type == TokenType.LBRACK:
            self.pos += 1
            elements: List[Expr] = []
            if self.peek().type != TokenType.RBRACK:
                # A leading '*expr' unambiguously means a list literal with a
                # spread entry, e.g. [*other, 1, 2] -- never a comprehension.
                if self.peek().type == TokenType.STAR:
                    self.consume(TokenType.STAR, "Expected '*'")
                    elements.append(Spread(self.expression()))
                    while self.match(TokenType.COMMA):
                        if self.peek().type == TokenType.RBRACK:
                            break
                        if self.match(TokenType.STAR):
                            elements.append(Spread(self.expression()))
                        else:
                            elements.append(self.expression())
                    self.consume(TokenType.RBRACK, "Expected ']' to close list")
                    return ListLiteral(elements)
                # potential comprehension lookahead: expr 'for' IDENT 'in' or 'async for'
                start_pos = self.pos
                expr_first = self.expression()
                # Check for async for or regular for
                is_async_comp = False
                if self.match(TokenType.ASYNC):
                    if self.peek().type == TokenType.FOR:
                        is_async_comp = True
                        self.consume(TokenType.FOR, "Expected 'for' after 'async'")
                    else:
                        # Not a comprehension, backtrack
                        self.pos = start_pos
                        if self.match(TokenType.STAR):
                            elements.append(Spread(self.expression()))
                        else:
                            elements.append(self.expression())
                        while self.match(TokenType.COMMA):
                            if self.peek().type == TokenType.RBRACK:
                                break
                            if self.match(TokenType.STAR):
                                elements.append(Spread(self.expression()))
                            else:
                                elements.append(self.expression())
                        self.consume(TokenType.RBRACK, "Expected ']' to close list")
                        return ListLiteral(elements)
                elif self.match(TokenType.FOR):
                    is_async_comp = False
                else:
                    # normal list literal path
                    elements.append(expr_first)
                    while self.match(TokenType.COMMA):
                        if self.peek().type == TokenType.RBRACK:
                            break
                        if self.match(TokenType.STAR):
                            elements.append(Spread(self.expression()))
                        else:
                            elements.append(self.expression())
                    self.consume(TokenType.RBRACK, "Expected ']' to close list")
                    return ListLiteral(elements)

                # We have a comprehension (async or sync)
                var = self._parse_comp_loop_var("Expected loop variable in comprehension")
                self.consume(TokenType.IN, "Expected 'in' in comprehension")
                iter_expr = self.or_expr()  # Use or_expr to avoid ternary parsing in comprehension
                cond_expr = None
                if self.match(TokenType.IF):
                    cond_expr = self.or_expr()  # Use or_expr to avoid ternary parsing
                cond_expr = self._parse_extra_comp_if_conditions(cond_expr)
                # parse optional extra clauses: ([ASYNC] FOR IDENT IN expr [IF expr]*)*
                from .ast_nodes import CompClause
                extras: list[CompClause] = []
                while True:
                    clause_is_async = False
                    if self.match(TokenType.ASYNC):
                        if self.peek().type == TokenType.FOR:
                            clause_is_async = True
                            self.consume(TokenType.FOR, "Expected 'for' after 'async'")
                        else:
                            break
                    elif self.match(TokenType.FOR):
                        clause_is_async = False
                    else:
                        break

                    vtok = self._parse_comp_loop_var("Expected loop variable in comprehension")
                    self.consume(TokenType.IN, "Expected 'in' in comprehension")
                    it_expr = self.or_expr()  # Use or_expr to avoid ternary parsing in comprehension
                    c_expr = None
                    if self.match(TokenType.IF):
                        c_expr = self.or_expr()  # Use or_expr to avoid ternary parsing
                    c_expr = self._parse_extra_comp_if_conditions(c_expr)
                    extras.append(CompClause(vtok, it_expr, c_expr, clause_is_async))
                self.consume(TokenType.RBRACK, "Expected ']' to close comprehension")
                return ListComprehension(expr_first, var, iter_expr, cond_expr, extras, is_async_comp)
            # Empty list literal
            self.consume(TokenType.RBRACK, "Expected ']' to close empty list")
            return ListLiteral([])
        if tok.type == TokenType.LBRACE:
            self.pos += 1
            from .ast_nodes import DictLiteral, SetLiteral, SetComprehension, DictComprehension
            # Empty set literal is ambiguous with empty dict {}; we follow Python: {} is dict
            if self.peek().type == TokenType.RBRACE:
                self.consume(TokenType.RBRACE, "Expected '}' to close dict")
                return DictLiteral([])
            # A leading '**expr' unambiguously means a dict literal with a
            # dict-unpacking entry, e.g. {**other, "c": 3}.
            if self.peek().type == TokenType.POW:
                self.consume(TokenType.POW, "Expected '**'")
                spread_expr = self.expression()
                entries = [(None, spread_expr)]
                while self.match(TokenType.COMMA):
                    if self.peek().type == TokenType.RBRACE:
                        break
                    if self.match(TokenType.POW):
                        entries.append((None, self.expression()))
                    else:
                        key = self.expression()
                        self.consume(TokenType.COLON, "Expected ':' in dict entry")
                        value = self.expression()
                        entries.append((key, value))
                self.consume(TokenType.RBRACE, "Expected '}' to close dict")
                return DictLiteral(entries)
            # A leading '*expr' (single star) unambiguously means a set
            # literal with a spread entry, e.g. {*other, 3, 4}.
            if self.peek().type == TokenType.STAR:
                self.consume(TokenType.STAR, "Expected '*'")
                set_elements: List[Expr] = [Spread(self.expression())]
                while self.match(TokenType.COMMA):
                    if self.peek().type == TokenType.RBRACE:
                        break
                    if self.match(TokenType.STAR):
                        set_elements.append(Spread(self.expression()))
                    else:
                        set_elements.append(self.expression())
                self.consume(TokenType.RBRACE, "Expected '}' to close set")
                return SetLiteral(set_elements)
            # Parse first expression to disambiguate dict vs set
            first_expr = self.expression()
            # Dict path if followed by ':'
            if self.match(TokenType.COLON):
                val_expr = self.expression()
                # Dict comprehension?
                is_async_comp = False
                if self.match(TokenType.ASYNC):
                    if self.peek().type == TokenType.FOR:
                        is_async_comp = True
                        self.consume(TokenType.FOR, "Expected 'for' after 'async'")
                    else:
                        # Regular dict literal
                        entries: List[tuple[Expr, Expr]] = [(first_expr, val_expr)]
                        while self.match(TokenType.COMMA):
                            if self.peek().type == TokenType.RBRACE:
                                break
                            if self.match(TokenType.POW):
                                entries.append((None, self.expression()))
                                continue
                            key = self.expression()
                            self.consume(TokenType.COLON, "Expected ':' in dict entry")
                            value = self.expression()
                            entries.append((key, value))
                        self.consume(TokenType.RBRACE, "Expected '}' to close dict")
                        return DictLiteral(entries)
                elif self.match(TokenType.FOR):
                    is_async_comp = False
                else:
                    # Regular dict literal
                    entries: List[tuple[Expr, Expr]] = [(first_expr, val_expr)]
                    while self.match(TokenType.COMMA):
                        if self.peek().type == TokenType.RBRACE:
                            break
                        if self.match(TokenType.POW):
                            entries.append((None, self.expression()))
                            continue
                        key = self.expression()
                        self.consume(TokenType.COLON, "Expected ':' in dict entry")
                        value = self.expression()
                        entries.append((key, value))
                    self.consume(TokenType.RBRACE, "Expected '}' to close dict")
                    return DictLiteral(entries)

                # We have a dict comprehension (async or sync)
                var = self._parse_comp_loop_var("Expected loop variable in dict comprehension")
                self.consume(TokenType.IN, "Expected 'in' in dict comprehension")
                iter_expr = self.or_expr()  # Use or_expr to avoid ternary parsing in comprehension
                cond_expr = None
                if self.match(TokenType.IF):
                    cond_expr = self.or_expr()  # Use or_expr to avoid ternary parsing
                cond_expr = self._parse_extra_comp_if_conditions(cond_expr)
                from .ast_nodes import CompClause
                extras: list[CompClause] = []
                while True:
                    clause_is_async = False
                    if self.match(TokenType.ASYNC):
                        if self.peek().type == TokenType.FOR:
                            clause_is_async = True
                            self.consume(TokenType.FOR, "Expected 'for' after 'async'")
                        else:
                            break
                    elif self.match(TokenType.FOR):
                        clause_is_async = False
                    else:
                        break

                    vtok = self._parse_comp_loop_var("Expected loop variable in dict comprehension")
                    self.consume(TokenType.IN, "Expected 'in' in dict comprehension")
                    it_expr = self.or_expr()  # Use or_expr to avoid ternary parsing in comprehension
                    c_expr = None
                    if self.match(TokenType.IF):
                        c_expr = self.or_expr()  # Use or_expr to avoid ternary parsing
                    c_expr = self._parse_extra_comp_if_conditions(c_expr)
                    extras.append(CompClause(vtok, it_expr, c_expr, clause_is_async))
                self.consume(TokenType.RBRACE, "Expected '}' to close dict comprehension")
                return DictComprehension(first_expr, val_expr, var, iter_expr, cond_expr, extras, is_async_comp)
            # Not a dict: could be set comprehension or set literal
            is_async_comp = False
            if self.match(TokenType.ASYNC):
                if self.peek().type == TokenType.FOR:
                    is_async_comp = True
                    self.consume(TokenType.FOR, "Expected 'for' after 'async'")
                else:
                    # Set literal: {expr, expr, ...}
                    elements: List[Expr] = [first_expr]
                    while self.match(TokenType.COMMA):
                        # allow trailing comma before '}'
                        if self.peek().type == TokenType.RBRACE:
                            break
                        if self.match(TokenType.STAR):
                            elements.append(Spread(self.expression()))
                        else:
                            elements.append(self.expression())
                    self.consume(TokenType.RBRACE, "Expected '}' to close set")
                    return SetLiteral(elements)
            elif self.match(TokenType.FOR):
                is_async_comp = False
            else:
                # Set literal: {expr, expr, ...}
                elements: List[Expr] = [first_expr]
                while self.match(TokenType.COMMA):
                    # allow trailing comma before '}'
                    if self.peek().type == TokenType.RBRACE:
                        break
                    if self.match(TokenType.STAR):
                        elements.append(Spread(self.expression()))
                    else:
                        elements.append(self.expression())
                self.consume(TokenType.RBRACE, "Expected '}' to close set")
                return SetLiteral(elements)

            # We have a set comprehension (async or sync)
            var = self._parse_comp_loop_var("Expected loop variable in set comprehension")
            self.consume(TokenType.IN, "Expected 'in' in set comprehension")
            iter_expr = self.or_expr()  # Use or_expr to avoid ternary parsing in comprehension
            cond_expr = None
            if self.match(TokenType.IF):
                cond_expr = self.or_expr()  # Use or_expr to avoid ternary parsing
            cond_expr = self._parse_extra_comp_if_conditions(cond_expr)
            from .ast_nodes import CompClause
            extras: list[CompClause] = []
            while True:
                clause_is_async = False
                if self.match(TokenType.ASYNC):
                    if self.peek().type == TokenType.FOR:
                        clause_is_async = True
                        self.consume(TokenType.FOR, "Expected 'for' after 'async'")
                    else:
                        break
                elif self.match(TokenType.FOR):
                    clause_is_async = False
                else:
                    break

                vtok = self._parse_comp_loop_var("Expected loop variable in set comprehension")
                self.consume(TokenType.IN, "Expected 'in' in set comprehension")
                it_expr = self.or_expr()  # Use or_expr to avoid ternary parsing in comprehension
                c_expr = None
                if self.match(TokenType.IF):
                    c_expr = self.or_expr()  # Use or_expr to avoid ternary parsing
                c_expr = self._parse_extra_comp_if_conditions(c_expr)
                extras.append(CompClause(vtok, it_expr, c_expr, clause_is_async))
            self.consume(TokenType.RBRACE, "Expected '}' to close set comprehension")
            return SetComprehension(first_expr, var, iter_expr, cond_expr, extras, is_async_comp)
        if tok.type == TokenType.LPAREN:
            self.pos += 1
            # Could be tuple literal, parenthesized expression, or generator expression
            if self.peek().type == TokenType.RPAREN:
                self.consume(TokenType.RPAREN, "Expected ')' after expression")
                return TupleLiteral([])

            # Allow a starred element in a tuple literal: bare `*name`
            # stays a StarPattern (so unpacking targets like
            # `(*rest, a) = ...` keep working), while any other
            # expression after `*` (e.g. `(*await f(), 1)`,
            # `(*items(), 1)`) parses as a Spread - matching Python.
            def _parse_tuple_star_element():
                if self.peek().type == TokenType.IDENT and self.peek_ahead(1).type in (TokenType.COMMA, TokenType.RPAREN):
                    ident_tok = self.consume(TokenType.IDENT, "Expected name after * in pattern")
                    return StarPattern(ident_tok.lexeme)
                return Spread(self.expression())

            if self.peek().type == TokenType.STAR:
                self.consume(TokenType.STAR, "Expected '*'")
                first = _parse_tuple_star_element()
            else:
                # Parse first expression - could be start of generator expression
                checkpoint = self.pos
                first = self.expression()

                # Check for generator expression: (expr for var in iterable)
                genexpr = self._try_parse_genexpr_tail(first)
                if genexpr is not None:
                    self.consume(TokenType.RPAREN, "Expected ')' to close generator expression")
                    return genexpr

            # Tuple literal or parenthesized expression
            if self.match(TokenType.COMMA):
                elements = [first]
                # Allow trailing comma
                if self.peek().type == TokenType.RPAREN:
                    self.consume(TokenType.RPAREN, "Expected ')' to close tuple")
                    return TupleLiteral(elements)
                while True:
                    if self.match(TokenType.STAR):
                        elements.append(_parse_tuple_star_element())
                    else:
                        elements.append(self.expression())
                    if not self.match(TokenType.COMMA):
                        break
                    if self.peek().type == TokenType.RPAREN:
                        break
                self.consume(TokenType.RPAREN, "Expected ')' to close tuple")
                return TupleLiteral(elements)
            else:
                self.consume(TokenType.RPAREN, "Expected ')' after expression")
                return first
        raise ParseError(f"Unexpected token {tok.type.name} at {tok.line}:{tok.column}")
