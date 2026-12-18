from dataclasses import dataclass
from math import isfinite

from .expr import Call, Assign, Binary, Grouping, Literal, Unary, Variable
from .token_type import TokenType
from .expr import Logical
from .stmt import BreakStatement, IfStatement, FunctionStatement, ReturnStatement
from .stmt import (BlockStatement, ExpressionStatement, PrintStatement, VarStatement, WhileStatement)


@dataclass(frozen=True)
class EvaluationStep:
    operator: str
    operands: tuple[object, ...]
    result: object


class EvaluationError(Exception):
    def __init__(self, operator, message):
        super().__init__(
            f"[line {operator.line}, column {operator.column}] Runtime error: {message}"
        )


class _BreakSignal(Exception):
    pass


class _ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


@dataclass
class JoshFunction:
    declaration: FunctionStatement
    closure: object

    @property
    def arity(self):
        return len(self.declaration.params)

    def call(self, evaluator, arguments, token):
        previous = evaluator.environment
        evaluator.environment = Environment(self.closure)
        for param, value in zip(self.declaration.params, arguments):
            evaluator.environment.define(param.lexeme, value)
        try:
            for statement in self.declaration.body:
                evaluator.execute(statement, evaluator._on_print)
        except _ReturnSignal as signal:
            return signal.value
        finally:
            evaluator.environment = previous
        return None


@dataclass
class NativeFunction:
    arity: int
    implementation: object

    def call(self, evaluator, arguments, token):
        return self.implementation(arguments, token)


def _is_integer(arguments, token):
    value = arguments[0]
    return type(value) in (int, float) and isfinite(value) and value % 1 == 0


def _raise_error(arguments, token):
    raise EvaluationError(token, str(arguments[0]))



class Environment:
    def __init__(self, enclosing=None):
        self.values = {}
        self.enclosing = enclosing

    def define(self, name, value):
        self.values[name] = value

    def get(self, name_token):
        if name_token.lexeme in self.values:
            return self.values[name_token.lexeme]
        if self.enclosing is not None:
            return self.enclosing.get(name_token)
        raise EvaluationError(name_token, f"Undefined variable '{name_token.lexeme}'.")

    def assign(self, name_token, value):
        if name_token.lexeme in self.values:
            self.values[name_token.lexeme] = value
            return
        if self.enclosing is not None:
            self.enclosing.assign(name_token, value)
            return
        raise EvaluationError(name_token, f"Undefined variable '{name_token.lexeme}'.")


class Evaluator:
    def __init__(self):
        self.steps: list[EvaluationStep] = []
        self.environment = Environment()
        self._on_print = print
        self.environment.define("isInteger", NativeFunction(1, _is_integer))
        self.environment.define("error", NativeFunction(1, _raise_error))

    def execute(self, statement, on_print=print):
        self._on_print = on_print
        if isinstance(statement, FunctionStatement):
            self.environment.define(statement.name.lexeme, JoshFunction(statement, self.environment))
        elif isinstance(statement, ReturnStatement):
            value = self._evaluate(statement.value) if statement.value is not None else None
            raise _ReturnSignal(value)
        elif isinstance(statement, ExpressionStatement):
            self._evaluate(statement.expression)
        elif isinstance(statement, PrintStatement):
            on_print(self._evaluate(statement.expression))
        elif isinstance(statement, VarStatement):
            value = self._evaluate(statement.initializer) if statement.initializer is not None else None
            self.environment.define(statement.name.lexeme, value)
        elif isinstance(statement, BlockStatement):
            previous = self.environment
            self.environment = Environment(previous)
            try:
                for child in statement.statements:
                    self.execute(child, on_print)
            finally:
                self.environment = previous
        elif isinstance(statement, IfStatement):
            if self._truthy(self._evaluate(statement.condition)):
                self.execute(statement.then_branch, on_print)
            elif statement.else_branch is not None:
                self.execute(statement.else_branch, on_print)
        elif isinstance(statement, BreakStatement):
            raise _BreakSignal()
        elif isinstance(statement, WhileStatement):
            while self._truthy(self._evaluate(statement.condition)):
                try:
                    self.execute(statement.body, on_print)
                except _BreakSignal:
                    break
        else:
            raise TypeError(f"Unsupported statement: {type(statement).__name__}")

    def evaluate(self, expression):
        self.steps.clear()
        return self._evaluate(expression)

    def _evaluate(self, expression):
        if isinstance(expression, Call):
            callee = self._evaluate(expression.callee)
            arguments = [self._evaluate(arg) for arg in expression.arguments]
            if not isinstance(callee, (JoshFunction, NativeFunction)):
                raise EvaluationError(expression.paren, "Can only call functions.")
            if len(arguments) != callee.arity:
                raise EvaluationError(expression.paren,
                                      f"Expected {callee.arity} arguments but got {len(arguments)}.")
            return callee.call(self, arguments, expression.paren)
        if isinstance(expression, Literal):
            return expression.value
        if isinstance(expression, Variable):
            return self.environment.get(expression.name)
        if isinstance(expression, Assign):
            value = self._evaluate(expression.value)
            self.environment.assign(expression.name, value)
            return value
        if isinstance(expression, Grouping):
            return self._evaluate(expression.expression)
        if isinstance(expression, Unary):
            right = self._evaluate(expression.right)
            operator = expression.operator
            if operator.type == TokenType.MINUS:
                result = -self._number(right, operator)
            elif operator.type == TokenType.BANG:
                result = not self._truthy(right)
            else:
                raise EvaluationError(operator, "Unsupported unary operator.")
            self._record(operator, (right,), result)
            return result
        if isinstance(expression, Logical):
            left = self._evaluate(expression.left)
            truthy = self._truthy(left)
            if (expression.operator.type == TokenType.OR and truthy or
                    expression.operator.type == TokenType.AND and not truthy):
                self._record(expression.operator, (left,), left)
                return left
            right = self._evaluate(expression.right)
            self._record(expression.operator, (left, right), right)
            return right
        if isinstance(expression, Binary):
            left = self._evaluate(expression.left)
            right = self._evaluate(expression.right)
            operator = expression.operator
            result = self._binary(operator, left, right)
            self._record(operator, (left, right), result)
            return result
        raise TypeError(f"Unsupported expression: {type(expression).__name__}")

    def _binary(self, operator, left, right):
        kind = operator.type
        if kind == TokenType.EQUAL_EQUAL:
            return self._equal(left, right)
        if kind == TokenType.BANG_EQUAL:
            return not self._equal(left, right)
        if kind == TokenType.PLUS and isinstance(left, str) and isinstance(right, str):
            return left + right
        if kind in {
            TokenType.PLUS, TokenType.MINUS, TokenType.STAR,
            TokenType.SLASH, TokenType.PERCENT,
            TokenType.GREATER, TokenType.GREATER_EQUAL,
            TokenType.LESS, TokenType.LESS_EQUAL,
        }:
            a = self._number(left, operator)
            b = self._number(right, operator)
            if kind == TokenType.PLUS:
                result = a + b
            elif kind == TokenType.MINUS:
                result = a - b
            elif kind == TokenType.STAR:
                result = a * b
            elif kind == TokenType.SLASH:
                if b == 0:
                    raise EvaluationError(operator, "Division by zero.")
                result = a / b
            elif kind == TokenType.PERCENT:
                if b == 0:
                    raise EvaluationError(operator, "Division by zero in remainder.")
                result = a % b
            elif kind == TokenType.GREATER:
                return a > b
            elif kind == TokenType.GREATER_EQUAL:
                return a >= b
            elif kind == TokenType.LESS:
                return a < b
            else:
                return a <= b
            if not isfinite(result):
                raise EvaluationError(operator, "Numeric result is outside the supported range.")
            return result
        raise EvaluationError(operator, "Unsupported binary operator.")

    @staticmethod
    def _number(value, operator):
        if isinstance(value, bool):
            return float(value)
        if isinstance(value, (int, float)):
            return float(value)
        raise EvaluationError(operator, "Operand must be a number or boolean.")

    @staticmethod
    def _truthy(value):
        if value is None or value is False:
            return False
        if isinstance(value, (int, float)) and value == 0:
            return False
        return True

    @staticmethod
    def _equal(left, right):
        numeric = (int, float, bool)
        if isinstance(left, numeric) and isinstance(right, numeric):
            return float(left) == float(right)
        if isinstance(left, str) and isinstance(right, str):
            return left == right
        return left is None and right is None

    def _record(self, operator, operands, result):
        self.steps.append(EvaluationStep(operator.lexeme, operands, result))
