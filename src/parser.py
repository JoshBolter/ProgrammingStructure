from .errors import Diagnostic
from .expr import Assign, Binary, Grouping, Literal, Unary, Variable
from .token_type import TokenType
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
        return statements

    def _declaration(self):
        if self._match(TokenType.VAR):
            return self._var_declaration()
        return self._statement()

    def _var_declaration(self):
        name = self._consume(TokenType.IDENTIFIER, 'Expected a variable name.')
        initializer = self._expression() if self._match(TokenType.EQUAL) else None
        self._consume(TokenType.SEMICOLON, "Expected ';' after variable declaration.")
        return VarStatement(name, initializer)

    def _statement(self):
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

    def _while_statement(self):
        self._consume(TokenType.LEFT_PAREN, "Expected '(' after 'while'.")
        condition = self._expression()
        self._consume(TokenType.RIGHT_PAREN, "Expected ')' after while condition.")
        return WhileStatement(condition, self._statement())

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
        body = self._statement()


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
            }:
                return
            self.current += 1

    def _expression(self):
        return self._assignment()

    def _assignment(self):
        expression = self._equality()
        if self._match(TokenType.EQUAL):
            operator = self._previous()
            value = self._assignment()
            if isinstance(expression, Variable):
                return Assign(expression.name, value)
            self._fail(operator, 'Invalid assignment target.')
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
        return self._primary()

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
