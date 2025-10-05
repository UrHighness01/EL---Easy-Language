from __future__ import annotations

from typing import List, Optional

from .tokens import Token, TokenType
from .ast_nodes import (
    Expr,
    Literal,
    InterpString,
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
    StarPattern,
    Stmt,
    ExprStmt,
    Assign,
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

    def parse(self) -> Block:
        stmts: List[Stmt] = []
        while not self.at_end():
            if self.match(TokenType.NEWLINE):
                continue
            stmts.append(self.statement())
        return Block(stmts)

    # Statements
    def statement(self) -> Stmt:
        tok = self.peek().type
        if tok == TokenType.DEF:
            return self.func_def()
        if tok == TokenType.IF:
            return self.if_stmt()
        if tok == TokenType.WHILE:
            return self.while_stmt()
        if tok == TokenType.FOR:
            return self.for_stmt()
        if tok == TokenType.RETURN:
            return self.return_stmt()
        if tok == TokenType.CLASS:
            return self.class_def()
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
        if tok == TokenType.RAISE:
            self.pos += 1
            expr = None
            if self.peek().type not in (TokenType.NEWLINE, TokenType.DEDENT):
                expr = self.expression()
            self.optional_newlines()
            return RaiseStmt(expr, self.peek().line)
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
        # assignment or expr
        start_line = self.peek().line
        expr = self.expression()
        if isinstance(expr, Var):
            # Simple assignment
            if self.match(TokenType.EQ):
                value = self.expression()
                self.optional_newlines()
                return Assign(expr.name, value, self.peek().line)
            # Augmented assignments: desugar to name = name OP expr
            op_map = {
                TokenType.PLUSEQ: "+",
                TokenType.MINUSEQ: "-",
                TokenType.STAREQ: "*",
                TokenType.SLASHEQ: "/",
                TokenType.SLASH2EQ: "//",
                TokenType.PERCENTEQ: "%",
                TokenType.POWEQ: "**",
            }
            for ttype, op in op_map.items():
                if self.match(ttype):
                    rhs = self.expression()
                    self.optional_newlines()
                    return Assign(expr.name, Binary(Var(expr.name), op, rhs), self.peek().line)
        # Attribute assignment: (obj.attr) = expr
        from .ast_nodes import AttrAssign, Literal as _Lit, Binary as _Bin
        if isinstance(expr, _Bin) and expr.op == 'attr' and self.match(TokenType.EQ):
            value = self.expression()
            self.optional_newlines()
            if not isinstance(expr.right, _Lit) or not isinstance(expr.right.value, str):
                raise ParseError("Invalid attribute name on left-hand side")
            return AttrAssign(expr.left, expr.right.value, value, self.peek().line)
        # Destructuring assignment: (a, b) = expr (flat) or nested like (a, (b, c)) = expr
        if isinstance(expr, TupleLiteral) and self.match(TokenType.EQ):
            value_expr = self.expression()
            # Determine if nested
            flat = True
            has_star = False
            for el in expr.elements:
                if isinstance(el, StarPattern):
                    has_star = True
                if isinstance(el, TupleLiteral):
                    flat = False
                    break
                if not isinstance(el, Var) and not isinstance(el, TupleLiteral) and not isinstance(el, StarPattern):
                    raise ParseError("Left side of destructuring must be variable names or tuples")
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
                return DestructureAssign(names, value_expr, self.peek().line)
            else:
                return DestructureAssignNested(expr, value_expr, self.peek().line)
        self.optional_newlines()
        # Use the starting token's line for better accuracy
        return ExprStmt(expr, start_line)

    def func_def(self) -> FuncDef:
        def_tok = self.consume(TokenType.DEF, "Expected 'def'")
        name_tok = self.consume(TokenType.IDENT, "Expected function name")
        name = name_tok.lexeme
        self.consume(TokenType.LPAREN, "Expected '('")
        params: List[str] = []
        vararg: Optional[str] = None
        kwvar: Optional[str] = None
        defaults: dict[str, Expr] = {}
        if self.peek().type != TokenType.RPAREN:
            while True:
                # **kwargs capture (uses POW token from lexer for '**')
                if self.match(TokenType.POW):
                    ident_tok = self.consume(TokenType.IDENT, "Expected kwvar name")
                    kwvar = ident_tok.lexeme
                    if self.peek().type != TokenType.RPAREN:
                        raise ParseError("**kwargs must be last parameter")
                    break
                if self.match(TokenType.STAR):
                    ident_tok = self.consume(TokenType.IDENT, "Expected vararg name")
                    vararg = ident_tok.lexeme
                    # allow , **kwargs after *vararg
                    if self.match(TokenType.COMMA):
                        if self.match(TokenType.POW):
                            ident_tok = self.consume(TokenType.IDENT, "Expected kwvar name")
                            kwvar = ident_tok.lexeme
                        else:
                            raise ParseError("Expected ** for kwvar after vararg")
                    if self.peek().type != TokenType.RPAREN:
                        raise ParseError("Vararg must be last (optionally followed by **kwargs)")
                    break
                ident_tok = self.consume(TokenType.IDENT, "Expected parameter name")
                ident = ident_tok.lexeme
                if self.match(TokenType.EQ):
                    val_expr = self.expression()
                    defaults[ident] = val_expr
                params.append(ident)
                if not self.match(TokenType.COMMA):
                    break
        self.consume(TokenType.RPAREN, "Expected ')'")
        self.consume(TokenType.COLON, "Expected ':' after function header")
        self.consume(TokenType.NEWLINE, "Expected newline after ':'")
        self.consume(TokenType.INDENT, "Expected indented block")
        body = self.block()
        # Attach defaults onto FuncDef via monkey patch attribute (keeps AST stable)
        # Use the line of the function header for FuncDef.line (for better diagnostics)
        fn = FuncDef(name, params, body, line=def_tok.line or name_tok.line, vararg=vararg, kwvar=kwvar)
        setattr(fn, "_default_exprs", defaults)
        return fn

    def block(self) -> Block:
        stmts: List[Stmt] = []
        while not self.match(TokenType.DEDENT):
            if self.match(TokenType.NEWLINE):
                continue
            stmts.append(self.statement())
        return Block(stmts)

    def if_stmt(self) -> If:
        self.consume(TokenType.IF, "Expected 'if'")
        cond = self.expression()
        self.consume(TokenType.COLON, "Expected ':'")
        self.consume(TokenType.NEWLINE, "Expected newline")
        self.consume(TokenType.INDENT, "Expected indented block")
        then_b = self.block()
        elifs: List[tuple[Expr, Block]] = []
        else_b: Optional[Block] = None
        while self.match(TokenType.ELIF):
            ec = self.expression()
            self.consume(TokenType.COLON, "Expected ':'")
            self.consume(TokenType.NEWLINE, "Expected newline")
            self.consume(TokenType.INDENT, "Expected indented block")
            eb = self.block()
            elifs.append((ec, eb))
        if self.match(TokenType.ELSE):
            self.consume(TokenType.COLON, "Expected ':'")
            self.consume(TokenType.NEWLINE, "Expected newline")
            self.consume(TokenType.INDENT, "Expected indented block")
            else_b = self.block()
        return If(cond, then_b, elifs, else_b)

    def while_stmt(self) -> While:
        wtok = self.consume(TokenType.WHILE, "Expected 'while'")
        cond = self.expression()
        self.consume(TokenType.COLON, "Expected ':'")
        self.consume(TokenType.NEWLINE, "Expected newline")
        self.consume(TokenType.INDENT, "Expected indented block")
        body = self.block()
        return While(cond, body, line=wtok.line)

    def for_stmt(self) -> For:
        ftok = self.consume(TokenType.FOR, "Expected 'for'")
        var = self.consume(TokenType.IDENT, "Expected loop variable name").lexeme
        self.consume(TokenType.IN, "Expected 'in'")
        iterable = self.expression()
        self.consume(TokenType.COLON, "Expected ':'")
        self.consume(TokenType.NEWLINE, "Expected newline")
        self.consume(TokenType.INDENT, "Expected indented block")
        body = self.block()
        return For(var, iterable, body, line=ftok.line)

    def return_stmt(self) -> Return:
        self.consume(TokenType.RETURN, "Expected 'return'")
        if self.peek().type in (TokenType.NEWLINE, TokenType.DEDENT):
            self.optional_newlines()
            return Return(None)
        val = self.expression()
        self.optional_newlines()
        return Return(val)

    def class_def(self):
        from .ast_nodes import ClassDef, Var as _Var
        self.consume(TokenType.CLASS, "Expected 'class'")
        name_tok = self.consume(TokenType.IDENT, "Expected class name")
        base: _Var | None = None
        if self.match(TokenType.LPAREN):
            if self.peek().type != TokenType.RPAREN:
                ident_tok = self.consume(TokenType.IDENT, "Expected base class name")
                base = _Var(ident_tok.lexeme)
            self.consume(TokenType.RPAREN, "Expected ')' after base list")
        self.consume(TokenType.COLON, "Expected ':' after class header")
        self.consume(TokenType.NEWLINE, "Expected newline")
        self.consume(TokenType.INDENT, "Expected indented block")
        body = self.block()
        return ClassDef(name_tok.lexeme, base, body, line=name_tok.line)

    def optional_newlines(self):
        while self.match(TokenType.NEWLINE):
            pass

    def try_stmt(self) -> TryExcept:
        self.consume(TokenType.TRY, "Expected 'try'")
        self.consume(TokenType.COLON, "Expected ':'")
        self.consume(TokenType.NEWLINE, "Expected newline")
        self.consume(TokenType.INDENT, "Expected indented block")
        try_block = self.block()
        handlers: List[tuple[Optional[str], Optional[str], Block]] = []
        else_block = None
        finally_block = None
        while self.match(TokenType.EXCEPT):
            type_name = None
            var_name = None
            if self.peek().type == TokenType.IDENT:
                # could be type or variable; lookahead for 'as'
                ident_tok = self.consume(TokenType.IDENT, "Expected identifier")
                type_name = ident_tok.lexeme
                if self.match(TokenType.AS):
                    var_name = self.consume(TokenType.IDENT, "Expected variable name").lexeme
                else:
                    # optional second IDENT treated as variable without 'as'
                    if self.peek().type == TokenType.IDENT:
                        var_name = self.consume(TokenType.IDENT, "Expected variable name").lexeme
            self.consume(TokenType.COLON, "Expected ':'")
            self.consume(TokenType.NEWLINE, "Expected newline")
            self.consume(TokenType.INDENT, "Expected indented block")
            handlers.append((type_name, var_name, self.block()))
        if self.match(TokenType.ELSE):
            self.consume(TokenType.COLON, "Expected ':'")
            self.consume(TokenType.NEWLINE, "Expected newline")
            self.consume(TokenType.INDENT, "Expected indented block")
            else_block = self.block()
        if self.match(TokenType.FINALLY):
            self.consume(TokenType.COLON, "Expected ':'")
            self.consume(TokenType.NEWLINE, "Expected newline")
            self.consume(TokenType.INDENT, "Expected indented block")
            finally_block = self.block()
        if not handlers and not finally_block:
            raise ParseError("'try' requires at least one except or finally")
        return TryExcept(try_block, handlers, else_block, finally_block, line=self.peek().line)

    def import_stmt(self) -> ImportStmt:
        self.consume(TokenType.IMPORT, "Expected 'import'")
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
        self.optional_newlines()
        node = ImportStmt(full_name, line=first.line)
        if alias:
            # store alias on node (dynamic attribute)
            setattr(node, 'alias', alias)
        return node

    def from_import_stmt(self) -> FromImportStmt:
        self.consume(TokenType.FROM, "Expected 'from'")
        # Support relative imports: leading dots indicate level
        rel_level = 0
        while self.match(TokenType.DOT):
            rel_level += 1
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
        self.consume(TokenType.WITH, "Expected 'with'")
        expr = self.expression()
        var: Optional[str] = None
        if self.match(TokenType.AS):
            var = self.consume(TokenType.IDENT, "Expected variable name after 'as'").lexeme
        self.consume(TokenType.COLON, "Expected ':'")
        self.consume(TokenType.NEWLINE, "Expected newline")
        self.consume(TokenType.INDENT, "Expected indented block")
        body = self.block()
        return With(expr, var, body)

    def match_stmt(self) -> Match:
        self.consume(TokenType.MATCH, "Expected 'match'")
        target = self.expression()
        self.consume(TokenType.COLON, "Expected ':'")
        self.consume(TokenType.NEWLINE, "Expected newline")
        self.consume(TokenType.INDENT, "Expected indented block")
        cases: list[Case] = []
        while self.peek().type == TokenType.CASE:
            self.consume(TokenType.CASE, "Expected 'case'")
            pat = self.parse_pattern()
            guard = None
            if self.match(TokenType.IF):
                guard = self.expression()
            self.consume(TokenType.COLON, "Expected ':'")
            self.consume(TokenType.NEWLINE, "Expected newline")
            self.consume(TokenType.INDENT, "Expected indented block")
            body = self.block()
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
            # class pattern: Name(x, y, _)
            # Lookahead IDENT LPAREN
            if tok.type == TokenType.IDENT and self.peek_next().type == TokenType.LPAREN:
                class_name = tok.lexeme
                self.pos += 2  # consume IDENT and '('
                args: list[Pattern] = []
                kw_args: list[tuple[str, Pattern]] = []
                if self.peek().type != TokenType.RPAREN:
                    # only allow simple variable names or '_' as wildcard
                    while True:
                        t = self.peek()
                        # keyword-style: IDENT ':' pattern
                        if t.type == TokenType.IDENT and self.tokens[self.pos+1].type == TokenType.COLON:
                            key = t.lexeme
                            self.pos += 2  # IDENT and ':'
                            val_pat = self.parse_pattern()
                            kw_args.append((key, val_pat))
                        elif t.type == TokenType.IDENT and t.lexeme == '_':
                            self.pos += 1
                            args.append(WildcardPattern())
                        elif t.type == TokenType.IDENT:
                            self.pos += 1
                            args.append(VarPattern(t.lexeme))
                        else:
                            raise ParseError("Class pattern arguments must be names or '_'")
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
                if self.peek().type != TokenType.RPAREN:
                    # first element may be '*' IDENT
                    if self.match(TokenType.STAR):
                        ident_tok = self.consume(TokenType.IDENT, "Expected name after * in pattern")
                        from .ast_nodes import StarRestPattern as _StarRest
                        elements.append(_StarRest(ident_tok.lexeme))
                    else:
                        elements.append(self.parse_pattern())
                    while self.match(TokenType.COMMA):
                        if self.match(TokenType.STAR):
                            ident_tok = self.consume(TokenType.IDENT, "Expected name after * in pattern")
                            from .ast_nodes import StarRestPattern as _StarRest
                            elements.append(_StarRest(ident_tok.lexeme))
                        else:
                            elements.append(self.parse_pattern())
                self.consume(TokenType.RPAREN, "Expected ')' in pattern")
                return TuplePattern(elements)
            # dict pattern: {"k": pat, ...}
            if tok.type == TokenType.LBRACE:
                self.pos += 1
                entries: list[tuple[str, Pattern]] = []
                if self.peek().type != TokenType.RBRACE:
                    while True:
                        key_expr = self.expression()
                        from .ast_nodes import Literal as _Lit
                        if not isinstance(key_expr, _Lit) or not isinstance(key_expr.value, str):
                            raise ParseError("Dict pattern keys must be string literals")
                        self.consume(TokenType.COLON, "Expected ':' in dict pattern")
                        entries.append((key_expr.value, self.parse_pattern()))
                        if not self.match(TokenType.COMMA):
                            break
                self.consume(TokenType.RBRACE, "Expected '}' in dict pattern")
                return DictPattern(entries)
            raise ParseError("Invalid pattern")

        first = parse_simple_pattern()
        if self.match(TokenType.PIPE):
            options: list[Pattern] = [first]
            options.append(parse_simple_pattern())
            while self.match(TokenType.PIPE):
                options.append(parse_simple_pattern())
            return OrPattern(options)
        return first

    # Expressions with precedence
    def expression(self) -> Expr:
        return self.or_expr()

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
        expr = self.comparison()
        while True:
            if self.match(TokenType.EQEQ):
                expr = Binary(expr, "==", self.comparison())
            elif self.match(TokenType.BANGEQ):
                expr = Binary(expr, "!=", self.comparison())
            # membership: 'in' and 'not in'
            elif self.match(TokenType.IN):
                right = self.comparison()
                expr = Binary(expr, "in", right)
            elif self.match(TokenType.NOT):
                # check for 'not in'
                if self.match(TokenType.IN):
                    right = self.comparison()
                    # Represent 'not in' as Unary(not, Binary(in)) for reuse
                    inner = Binary(expr, "in", right)
                    expr = Unary("not", inner)
                else:
                    # Fallback: treat as generic unary not; backtrack not feasible easily, raise clarity error
                    raise ParseError("'not' must be followed by 'in' in this context")
            else:
                break
        return expr

    def comparison(self) -> Expr:
        expr = self.term()
        while True:
            if self.match(TokenType.LT):
                expr = Binary(expr, "<", self.term())
            elif self.match(TokenType.LTE):
                expr = Binary(expr, "<=", self.term())
            elif self.match(TokenType.GT):
                expr = Binary(expr, ">", self.term())
            elif self.match(TokenType.GTE):
                expr = Binary(expr, ">=", self.term())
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
        expr = self.power()
        while True:
            if self.match(TokenType.STAR):
                expr = Binary(expr, "*", self.power())
            elif self.match(TokenType.SLASH):
                expr = Binary(expr, "/", self.power())
            elif self.match(TokenType.SLASH2):
                expr = Binary(expr, "//", self.power())
            elif self.match(TokenType.PERCENT):
                expr = Binary(expr, "%", self.power())
            else:
                break
        return expr

    def power(self) -> Expr:
        expr = self.unary()
        while self.match(TokenType.POW):
            expr = Binary(expr, "**", self.unary())
        return expr

    def unary(self) -> Expr:
        if self.match(TokenType.NOT):
            return Unary("not", self.unary())
        if self.match(TokenType.MINUS):
            return Unary("-", self.unary())
        return self.call()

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
                            args.append(self.expression())
                            arg_order.append(('pos', len(args) - 1))
                        if not self.match(TokenType.COMMA):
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
                    self.consume(TokenType.RBRACK, "Expected ']' after index")
                    expr = Index(expr, expr_index)
                    continue
                self.consume(TokenType.RBRACK, "Expected ']' to close slice")
                expr = SliceExpr(expr, start, end, step)
            elif self.match(TokenType.DOT):
                # attribute access becomes a Binary node with op 'attr' for simplicity
                name_tok = self.consume(TokenType.IDENT, "Expected attribute name")
                expr = Binary(expr, 'attr', Literal(name_tok.lexeme))
            else:
                break
        return expr

    def primary(self) -> Expr:
        tok = self.peek()
        if tok.type == TokenType.ISTRING:
            # Parse interpolated string content of the token into parts
            raw = tok.lexeme
            self.pos += 1
            parts: list[Expr] = []
            buf: list[str] = []
            i = 0
            while i < len(raw):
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
                    # Parse inner expression
                    from .lexer import Lexer as _L
                    inner_tokens = _L(expr_src).lex()
                    # Create a tiny parser to parse a single expression
                    inner_p = Parser(inner_tokens)
                    inner_expr = inner_p.expression()
                    parts.append(inner_expr)
                    i = j + 1
                else:
                    buf.append(raw[i])
                    i += 1
            if buf:
                parts.append(Literal(''.join(buf)))
            return InterpString(parts)
        if tok.type == TokenType.NUMBER:
            self.pos += 1
            if "." in tok.lexeme:
                return Literal(float(tok.lexeme))
            return Literal(int(tok.lexeme))
        if tok.type == TokenType.STRING:
            self.pos += 1
            return Literal(tok.lexeme)
        if tok.type == TokenType.TRUE:
            self.pos += 1
            return Literal(True)
        if tok.type == TokenType.FALSE:
            self.pos += 1
            return Literal(False)
        if tok.type == TokenType.NULL:
            self.pos += 1
            return Literal(None)
        if tok.type == TokenType.IDENT:
            self.pos += 1
            return Var(tok.lexeme)
        if tok.type == TokenType.LBRACK:
            self.pos += 1
            elements: List[Expr] = []
            if self.peek().type != TokenType.RBRACK:
                # potential comprehension lookahead: expr 'for' IDENT 'in'
                start_pos = self.pos
                expr_first = self.expression()
                if self.match(TokenType.FOR):
                    var_tok = self.consume(TokenType.IDENT, "Expected loop variable in comprehension")
                    self.consume(TokenType.IN, "Expected 'in' in comprehension")
                    iter_expr = self.expression()
                    cond_expr = None
                    if self.match(TokenType.IF):
                        cond_expr = self.expression()
                    # parse optional extra clauses: (FOR IDENT IN expr [IF expr])*
                    from .ast_nodes import CompClause
                    extras: list[CompClause] = []
                    while self.match(TokenType.FOR):
                        vtok = self.consume(TokenType.IDENT, "Expected loop variable in comprehension")
                        self.consume(TokenType.IN, "Expected 'in' in comprehension")
                        it_expr = self.expression()
                        c_expr = None
                        if self.match(TokenType.IF):
                            c_expr = self.expression()
                        extras.append(CompClause(vtok.lexeme, it_expr, c_expr))
                    self.consume(TokenType.RBRACK, "Expected ']' to close comprehension")
                    return ListComprehension(expr_first, var_tok.lexeme, iter_expr, cond_expr, extras)
                else:
                    # normal list literal path
                    elements.append(expr_first)
                    while self.match(TokenType.COMMA):
                        elements.append(self.expression())
            self.consume(TokenType.RBRACK, "Expected ']' to close list")
            return ListLiteral(elements)
        if tok.type == TokenType.LBRACE:
            self.pos += 1
            from .ast_nodes import DictLiteral, SetLiteral, SetComprehension, DictComprehension
            # Empty set literal is ambiguous with empty dict {}; we follow Python: {} is dict
            if self.peek().type == TokenType.RBRACE:
                self.consume(TokenType.RBRACE, "Expected '}' to close dict")
                return DictLiteral([])
            # Parse first expression to disambiguate dict vs set
            first_expr = self.expression()
            # Dict path if followed by ':'
            if self.match(TokenType.COLON):
                val_expr = self.expression()
                # Dict comprehension?
                if self.match(TokenType.FOR):
                    var_tok = self.consume(TokenType.IDENT, "Expected loop variable in dict comprehension")
                    self.consume(TokenType.IN, "Expected 'in' in dict comprehension")
                    iter_expr = self.expression()
                    cond_expr = None
                    if self.match(TokenType.IF):
                        cond_expr = self.expression()
                    from .ast_nodes import CompClause
                    extras: list[CompClause] = []
                    while self.match(TokenType.FOR):
                        vtok = self.consume(TokenType.IDENT, "Expected loop variable in dict comprehension")
                        self.consume(TokenType.IN, "Expected 'in' in dict comprehension")
                        it_expr = self.expression()
                        c_expr = None
                        if self.match(TokenType.IF):
                            c_expr = self.expression()
                        extras.append(CompClause(vtok.lexeme, it_expr, c_expr))
                    self.consume(TokenType.RBRACE, "Expected '}' to close dict comprehension")
                    return DictComprehension(first_expr, val_expr, var_tok.lexeme, iter_expr, cond_expr, extras)
                # Regular dict literal
                entries: List[tuple[Expr, Expr]] = [(first_expr, val_expr)]
                while self.match(TokenType.COMMA):
                    key = self.expression()
                    self.consume(TokenType.COLON, "Expected ':' in dict entry")
                    value = self.expression()
                    entries.append((key, value))
                self.consume(TokenType.RBRACE, "Expected '}' to close dict")
                return DictLiteral(entries)
            # Not a dict: could be set comprehension or set literal
            if self.match(TokenType.FOR):
                var_tok = self.consume(TokenType.IDENT, "Expected loop variable in set comprehension")
                self.consume(TokenType.IN, "Expected 'in' in set comprehension")
                iter_expr = self.expression()
                cond_expr = None
                if self.match(TokenType.IF):
                    cond_expr = self.expression()
                from .ast_nodes import CompClause
                extras: list[CompClause] = []
                while self.match(TokenType.FOR):
                    vtok = self.consume(TokenType.IDENT, "Expected loop variable in set comprehension")
                    self.consume(TokenType.IN, "Expected 'in' in set comprehension")
                    it_expr = self.expression()
                    c_expr = None
                    if self.match(TokenType.IF):
                        c_expr = self.expression()
                    extras.append(CompClause(vtok.lexeme, it_expr, c_expr))
                self.consume(TokenType.RBRACE, "Expected '}' to close set comprehension")
                return SetComprehension(first_expr, var_tok.lexeme, iter_expr, cond_expr, extras)
            # Set literal: {expr, expr, ...}
            elements: List[Expr] = [first_expr]
            while self.match(TokenType.COMMA):
                # allow trailing comma before '}'
                if self.peek().type == TokenType.RBRACE:
                    break
                elements.append(self.expression())
            self.consume(TokenType.RBRACE, "Expected '}' to close set")
            return SetLiteral(elements)
        if tok.type == TokenType.LPAREN:
            self.pos += 1
            # Could be tuple literal or parenthesized expression
            if self.peek().type == TokenType.RPAREN:
                self.consume(TokenType.RPAREN, "Expected ')' after expression")
                return TupleLiteral([])
            # Allow leading star pattern in tuple literal (e.g. (*rest, a))
            if self.peek().type == TokenType.STAR:
                self.consume(TokenType.STAR, "Expected '*'")
                ident_tok = self.consume(TokenType.IDENT, "Expected name after * in pattern")
                first = StarPattern(ident_tok.lexeme)
            else:
                first = self.expression()
            if self.match(TokenType.COMMA):
                elements = [first]
                # Allow trailing comma
                if self.peek().type == TokenType.RPAREN:
                    self.consume(TokenType.RPAREN, "Expected ')' to close tuple")
                    return TupleLiteral(elements)
                while True:
                    if self.match(TokenType.STAR):
                        ident_tok = self.consume(TokenType.IDENT, "Expected name after * in pattern")
                        elements.append(StarPattern(ident_tok.lexeme))
                    else:
                        elements.append(self.expression())
                    if not self.match(TokenType.COMMA):
                        break
                self.consume(TokenType.RPAREN, "Expected ')' to close tuple")
                return TupleLiteral(elements)
            else:
                self.consume(TokenType.RPAREN, "Expected ')' after expression")
                return first
        raise ParseError(f"Unexpected token {tok.type.name} at {tok.line}:{tok.column}")
