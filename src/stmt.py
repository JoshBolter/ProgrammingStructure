from dataclasses import dataclass

from .expr import Expr
from .tokens import Token


class Stmt:
    pass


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
