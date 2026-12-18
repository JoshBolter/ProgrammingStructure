from .errors import Diagnostic
from .expr import Call, Assign, Binary, Grouping, Literal, Unary, Variable
from .token_type import TokenType
from .expr import Logical
from .stmt import BreakStatement, IfStatement, FunctionStatement, ReturnStatement
from .stmt import (
    BlockStatement, ExpressionStatement, PrintStatement, VarStatement, WhileStatement
)


class _ParseError(Exception):
    pass


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.current = 0
        self.errors = []
        self.loop_depth = 0
        self.function_depth = 0

    def parse(self):
        try:
            expression = self._expression()
            if not self._check(TokenType.EOF):
                token = self._peek()
                if token.type == TokenType.RIGHT_PAREN:
                    self._fail(token, "Unexpected ')' without a matching '('.")
                self._fail(
                    token, f"Unexpected token after expression: {token.lexeme!r}."
                )
            return expression
        except _ParseError:
            return None
        except RecursionError:
            token = self._peek()
            self.errors.append(Diagnostic(
                token.line, token.column, "Expression is too deeply nested.",
                "Syntax error",
            ))
            return None

    def parse_statements(self):
        statements = []
        while not self._check(TokenType.EOF):
            start = self.current
            try:
                statements.append(self._declaration())
            except _ParseError:
                self._synchronize()
            except RecursionError:
                token = self._peek()
                self.errors.append(Diagnostic(
                    token.line, token.column,
                    "Expression is too deeply nested.", "Syntax error",
                ))
                self._synchronize()
            if self.current == start:
                self.current += 1
        return statements

    def _declaration(self):
        if self._match(TokenType.FUN):
            return self._function_declaration()
        if self._match(TokenType.VAR):
            return self._var_declaration()
        return self._statement()

    def _function_declaration(self):
        name = self._consume(TokenType.IDENTIFIER, "Expected function name.")
        self._consume(TokenType.LEFT_PAREN, "Expected '(' after function name.")
        params = []
        if not self._check(TokenType.RIGHT_PAREN):
            while True:
                param = self._consume(TokenType.IDENTIFIER, "Expected parameter name.")
                if any(p.lexeme == param.lexeme for p in params):
                    self._fail(param, "Duplicate parameter.")
                params.append(param)
                if not self._match(TokenType.COMMA):
                    break
        self._consume(TokenType.RIGHT_PAREN, "Expected ')' after parameters.")
        self._consume(TokenType.LEFT_BRACE, "Expected '{' before function body.")
        previous_loop_depth = self.loop_depth
        self.loop_depth = 0
        self.function_depth += 1
        try:
            body = self._block()
        finally:
            self.loop_depth = previous_loop_depth
            self.function_depth -= 1
        return FunctionStatement(name, params, body)

    def _return_statement(self):
        keyword = self._previous()
        if self.function_depth == 0:
            self._fail(keyword, "Cannot return outside a function.")
        value = None if self._check(TokenType.SEMICOLON) else self._expression()
        self._consume(TokenType.SEMICOLON, "Expected ';' after return value.")
        return ReturnStatement(keyword, value)

    def _var_declaration(self):
        name = self._consume(TokenType.IDENTIFIER, 'Expected a variable name.')
        initializer = self._expression() if self._match(TokenType.EQUAL) else None
        self._consume(TokenType.SEMICOLON, "Expected ';' after variable declaration.")
        return VarStatement(name, initializer)

    def _statement(self):
        if self._match(TokenType.RETURN):
            return self._return_statement()
        if self._match(TokenType.IF):
            return self._if_statement()
        if self._match(TokenType.BREAK):
            return self._break_statement()
        if self._check(TokenType.VAR):
            self._fail(self._peek(), "Variable declarations require braces in a statement body.")
        if self._match(TokenType.FOR):
            return self._for_statement()
        if self._match(TokenType.WHILE):
            return self._while_statement()
        if self._match(TokenType.LEFT_BRACE):
            return BlockStatement(self._block())
        if self._match(TokenType.PRINT):
            expression = self._expression()
            self._consume(TokenType.SEMICOLON, "Expected ';' after print statement.")
            return PrintStatement(expression)
        return self._expression_statement()

    def _expression_statement(self):
        expression = self._expression()
        self._consume(TokenType.SEMICOLON, "Expected ';' after expression.")
        return ExpressionStatement(expression)

    def _block(self):
        statements = []
        while not self._check(TokenType.RIGHT_BRACE) and not self._check(TokenType.EOF):
            statements.append(self._declaration())
        self._consume(TokenType.RIGHT_BRACE, "Expected '}' after block.")
        return statements

    def _if_statement(self):
        self._consume(TokenType.LEFT_PAREN, "Expected '(' after 'if'.")
        condition = self._expression()
        self._consume(TokenType.RIGHT_PAREN, "Expected ')' after if condition.")
        then_branch = self._statement()
        else_branch = self._statement() if self._match(TokenType.ELSE) else None
        return IfStatement(condition, then_branch, else_branch)

    def _break_statement(self):
        keyword = self._previous()
        if self.loop_depth == 0:
            self._fail(keyword, "Cannot use 'break' outside a loop.")
        self._consume(TokenType.SEMICOLON, "Expected ';' after 'break'.")
        return BreakStatement()

    def _loop_body(self):
        self.loop_depth += 1
        try:
            return self._statement()
        finally:
            self.loop_depth -= 1

    def _while_statement(self):
        self._consume(TokenType.LEFT_PAREN, "Expected '(' after 'while'.")
        condition = self._expression()
        self._consume(TokenType.RIGHT_PAREN, "Expected ')' after while condition.")
        return WhileStatement(condition, self._loop_body())

    def _for_statement(self):


        self._consume(TokenType.LEFT_PAREN, "Expected '(' after 'for'.")
        try:
            if self._match(TokenType.SEMICOLON):
                initializer = None
            elif self._match(TokenType.VAR):
                initializer = self._var_declaration()
            else:
                initializer = self._expression_statement()

            condition = None
            if not self._check(TokenType.SEMICOLON):
                condition = self._expression()
            self._consume(TokenType.SEMICOLON, "Expected ';' after for-loop condition.")

            increment = None
            if not self._check(TokenType.RIGHT_PAREN):
                increment = self._expression()
            self._consume(TokenType.RIGHT_PAREN, "Expected ')' after for-loop clauses.")
        except _ParseError:


            self._discard_invalid_for()
            raise
        body = self._loop_body()


        if increment is not None:
            body = BlockStatement([body, ExpressionStatement(increment)])
        if condition is None:
            condition = Literal(True)
        body = WhileStatement(condition, body)
        if initializer is not None:
            body = BlockStatement([initializer, body])
        return body

    def _discard_invalid_for(self):
        depth = 1
        while depth and not self._check(TokenType.EOF):
            token = self._peek()
            self.current += 1
            if token.type == TokenType.LEFT_PAREN:
                depth += 1
            elif token.type == TokenType.RIGHT_PAREN:
                depth -= 1


        if self._match(TokenType.LEFT_BRACE):
            depth = 1
            while depth and not self._check(TokenType.EOF):
                token = self._peek()
                self.current += 1
                if token.type == TokenType.LEFT_BRACE:
                    depth += 1
                elif token.type == TokenType.RIGHT_BRACE:
                    depth -= 1
        else:
            while not self._check(TokenType.EOF):
                if self._match(TokenType.SEMICOLON):
                    break
                self.current += 1

    def _consume(self, token_type, message):
        if self._match(token_type):
            return self._previous()
        self._fail(self._peek(), message)

    def _synchronize(self):
        if self._check(TokenType.SEMICOLON):
            self.current += 1
            return
        while not self._check(TokenType.EOF):
            if self.current > 0 and self._previous().type == TokenType.SEMICOLON:
                return
            if self._peek().type in {
                TokenType.PRINT, TokenType.NUMBER, TokenType.STRING,
                TokenType.TRUE, TokenType.FALSE, TokenType.NIL,
                TokenType.LEFT_PAREN, TokenType.LEFT_BRACE,
                TokenType.BANG, TokenType.MINUS, TokenType.IDENTIFIER,
                TokenType.VAR, TokenType.WHILE, TokenType.FOR,
                TokenType.IF, TokenType.BREAK, TokenType.FUN, TokenType.RETURN,
            }:
                return
            self.current += 1

    def _expression(self):
        return self._assignment()

    def _assignment(self):
        expression = self._or()
        if self._match(TokenType.EQUAL):
            operator = self._previous()
            value = self._assignment()
            if isinstance(expression, Variable):
                return Assign(expression.name, value)
            self._fail(operator, 'Invalid assignment target.')
        return expression

    def _or(self):
        expression = self._and()
        while self._match(TokenType.OR):
            operator = self._previous()
            self._require_operand(operator)
            expression = Logical(expression, operator, self._and())
        return expression

    def _and(self):
        expression = self._equality()
        while self._match(TokenType.AND):
            operator = self._previous()
            self._require_operand(operator)
            expression = Logical(expression, operator, self._equality())
        return expression

    def _equality(self):
        return self._binary(
            self._comparison, TokenType.BANG_EQUAL, TokenType.EQUAL_EQUAL
        )

    def _comparison(self):
        return self._binary(
            self._term, TokenType.GREATER, TokenType.GREATER_EQUAL,
            TokenType.LESS, TokenType.LESS_EQUAL,
        )

    def _term(self):
        return self._binary(self._factor, TokenType.MINUS, TokenType.PLUS)

    def _factor(self):
        return self._binary(
            self._unary, TokenType.SLASH, TokenType.STAR, TokenType.PERCENT
        )

    def _binary(self, operand, *operators):
        expression = operand()
        while self._match(*operators):
            operator = self._previous()
            self._require_operand(operator)
            expression = Binary(expression, operator, operand())
        return expression

    def _unary(self):
        if self._match(TokenType.BANG, TokenType.MINUS):
            operator = self._previous()
            self._require_operand(operator)
            return Unary(operator, self._unary())
        return self._call()

    def _call(self):
        expression = self._primary()
        while self._match(TokenType.LEFT_PAREN):
            arguments = []
            if not self._check(TokenType.RIGHT_PAREN):
                while True:
                    arguments.append(self._expression())
                    if not self._match(TokenType.COMMA):
                        break
            paren = self._consume(TokenType.RIGHT_PAREN, "Expected ')' after arguments.")
            expression = Call(expression, paren, arguments)
        return expression

    def _primary(self):
        if self._match(TokenType.FALSE):
            return Literal(False)
        if self._match(TokenType.TRUE):
            return Literal(True)
        if self._match(TokenType.NIL):
            return Literal(None)
        if self._match(TokenType.NUMBER, TokenType.STRING):
            return Literal(self._previous().literal)
        if self._match(TokenType.IDENTIFIER):
            return Variable(self._previous())
        if self._match(TokenType.LEFT_PAREN):
            opening = self._previous()
            if self._check(TokenType.RIGHT_PAREN):
                self._fail(self._peek(), "Expected an expression inside parentheses.")
            expression = self._expression()
            if not self._match(TokenType.RIGHT_PAREN):
                self._fail(
                    self._peek(),
                    f"Expected ')' to close '(' from line {opening.line}, "
                    f"column {opening.column}.",
                )
            return Grouping(expression)

        token = self._peek()
        if token.type == TokenType.EOF:
            self._fail(token, "Expected an expression before end of input.")
        if token.type == TokenType.RIGHT_PAREN:
            self._fail(token, "Unexpected ')' without a matching '('.")
        if token.type in {
            TokenType.PLUS, TokenType.SLASH, TokenType.STAR, TokenType.PERCENT,
            TokenType.EQUAL_EQUAL, TokenType.BANG_EQUAL, TokenType.GREATER,
            TokenType.AND, TokenType.OR,
            TokenType.GREATER_EQUAL, TokenType.LESS, TokenType.LESS_EQUAL,
        }:
            self._fail(token, f"Missing left operand before {token.lexeme!r}.")
        self._fail(token, f"Expected an expression; found {token.lexeme!r}.")

    def _require_operand(self, operator):
        if self._peek().type not in {
            TokenType.NUMBER, TokenType.STRING, TokenType.TRUE, TokenType.FALSE,
            TokenType.NIL, TokenType.LEFT_PAREN, TokenType.BANG, TokenType.MINUS,
            TokenType.IDENTIFIER,
        }:
            self._fail(
                self._peek(), f"Expected an expression after {operator.lexeme!r}."
            )

    def _match(self, *types):
        if self._peek().type in types:
            self.current += 1
            return True
        return False

    def _check(self, token_type):
        return self._peek().type == token_type

    def _peek(self):
        return self.tokens[self.current]

    def _previous(self):
        return self.tokens[self.current - 1]

    def _fail(self, token, message):
        self.errors.append(Diagnostic(
            token.line, token.column, message, "Syntax error"
        ))
        raise _ParseError()
