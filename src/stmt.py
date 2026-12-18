from dataclasses import dataclass

from .expr import Expr
from .tokens import Token


class Stmt:
    pass


@dataclass(frozen=True)
class FunctionStatement(Stmt):
    name: Token
    params: list[Token]
    body: list[Stmt]


@dataclass(frozen=True)
class ReturnStatement(Stmt):
    keyword: Token
    value: Expr | None


@dataclass(frozen=True)
class ExpressionStatement(Stmt):
    expression: Expr


@dataclass(frozen=True)
class PrintStatement(Stmt):
    expression: Expr


@dataclass(frozen=True)
class VarStatement(Stmt):
    name: Token
    initializer: Expr | None


@dataclass(frozen=True)
class BlockStatement(Stmt):
    statements: list[Stmt]


@dataclass(frozen=True)
class WhileStatement(Stmt):
    condition: Expr
    body: Stmt


@dataclass(frozen=True)
class IfStatement(Stmt):
    condition: Expr
    then_branch: Stmt
    else_branch: Stmt | None


@dataclass(frozen=True)
class BreakStatement(Stmt):
    pass
