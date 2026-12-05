# Lab 6: Control Flow

## Setup and running the program

This lab uses Python 3.10 or newer. To run a test, open a terminal in the main repository folder and run:

```sh
python -m src.main --run test/lab6/if_while.lox
```

Replace the file name with whichever test you want to run. `--eval` evaluates an expression, `--trace` shows the steps used to evaluate it, and leaving out the flag prints the AST. All of the test files for this lab are in `test/lab6/`.

## If and while statements

An `if` statement checks a condition and runs one of two branches depending on the result. If there is no `else` and the condition is false, nothing happens. A `while` loop keeps running its body until the condition becomes false. The rules from the previous labs are still used, so `nil`, `false`, and `0` are all considered false.

### If and while example

File: `test/lab6/if_while.lox`

```lox
var x = 3;
if (x > 2) print "greater"; else print "smaller";
if (false) print "wrong"; else print "else";
if (true) { var local = 9; print local; }
while (x > 0) {
    print x;
    x = x - 1;
}
while (false) print "wrong";
```

Output:

```text
greater
else
9
3
2
1
```

Exit code: 0.

### Variable declarations without braces

Variable declarations inside an `if` statement need braces. This is because `_statement()` handles the body of the `if`, while `_declaration()` handles variable declarations. Using braces creates a block where variables can be declared. The example above declares `local` inside a block and prints `9`. Without the braces, the following code gives a syntax error.

File: `test/lab6/var_without_braces.lox`

```lox
if (true) var x = 5;
```

Error output:

```text
[line 1, column 11] Syntax error: Variable declarations require braces in a statement body.
```

Exit code: 65.

### Dangling else

The dangling else problem comes up when there are two nested `if` statements but only one `else`. In this case, the `else` goes with the closest `if` that does not already have one. This works because the parser finishes parsing the inner `if` before it gets back to the outer one. Braces can be used if the `else` is supposed to go with the outer `if` instead.

File: `test/lab6/dangling_else.lox`

```lox
if (true)
    if (false) print "inner true";
    else print "inner else";
if (false) {
    if (true) print "inner true";
} else print "outer else";
```

Output:

```text
inner else
outer else
```

Exit code: 0.

### Parentheses syntax errors

Both `if` and `while` require parentheses around the condition. The following examples show what happens when one of them is missing. Some tests print more than one error because the parser tries to continue after finding the first one. The program does not execute if there are any syntax errors.

### If missing opening parenthesis

File: `test/lab6/if_missing_open.lox`

```lox
if true) print 1;
```

Error output:

```text
[line 1, column 4] Syntax error: Expected '(' after 'if'.
[line 1, column 8] Syntax error: Expected ';' after expression.
```

Exit code: 65.

### If missing closing parenthesis

File: `test/lab6/if_missing_close.lox`

```lox
if (true
```

Error output:

```text
[line 2, column 1] Syntax error: Expected ')' after if condition.
```

Exit code: 65.

### While missing opening parenthesis

File: `test/lab6/while_missing_open.lox`

```lox
while true) print 1;
```

Error output:

```text
[line 1, column 7] Syntax error: Expected '(' after 'while'.
[line 1, column 11] Syntax error: Expected ';' after expression.
```

Exit code: 65.

### While missing closing parenthesis

File: `test/lab6/while_missing_close.lox`

```lox
while (true
```

Error output:

```text
[line 2, column 1] Syntax error: Expected ')' after while condition.
```

Exit code: 65.

## For statements and desugaring

Desugaring is basically taking one part of a language and rewriting it using other parts of the language that already exist. Instead of having a separate way of executing `for` loops, the parser turns them into `while` loops. The initializer runs before the loop starts, the condition determines when the loop ends, and the increment runs after the body each time. If there is no condition, it defaults to `true`. If there is an initializer, it gets put in a block with the loop so that variables declared there stay in scope for the loop. Most of this code was already present in Lab 5. The main change here is tracking whether the body is inside a loop so that `break` works.

### Parsing code

```python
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
```

### For loop examples

File: `test/lab6/for_loops.lox`

```lox
for (var i = 0; i < 3; i = i + 1) print i;
var j = 0;
for (; j < 2; j = j + 1) print j + 10;
for (var k = 0; k < 2;) {
    print k + 20;
    k = k + 1;
}
for (j = 2; j > 0; j = j - 1) print j + 30;
```

Output:

```text
0
1
2
10
11
20
21
32
31
```

Exit code: 0.

### Variable scope in a for loop

File: `test/lab6/for_scope.lox`

```lox
var i = 9;
for (var i = 0; i < 1; i = i + 1) print i;
print i;
```

Output:

```text
0
9
```

Exit code: 0.

### For loop syntax errors

### For missing opening parenthesis

File: `test/lab6/for_missing_open.lox`

```lox
for var i = 0; i < 2; i = i + 1) print i;
```

Error output:

```text
[line 1, column 5] Syntax error: Expected '(' after 'for'.
[line 1, column 32] Syntax error: Expected ';' after expression.
```

Exit code: 65.

### For missing closing parenthesis

File: `test/lab6/for_missing_close.lox`

```lox
for (var i = 0; i < 2; i = i + 1
```

Error output:

```text
[line 2, column 1] Syntax error: Expected ')' after for-loop clauses.
```

Exit code: 65.

## Logical operators

`and` has a higher precedence than `or`, so it gets evaluated first unless parentheses change the order. Both have a lower precedence than equality comparisons. These operators also use short-circuit evaluation. If the left side of `and` is false, there is no reason to evaluate the right side. The same applies to `or` when the left side is true. The evaluator returns the operand that determines the result. The division by zero examples below show that the right side is not always evaluated. The tests with `n` also show that assignments on the skipped side never happen.

File: `test/lab6/logical.lox`

```lox
print true or false and false;
print (true or false) and false;
print false and (1 / 0);
print true or (1 / 0);
print nil or "fallback";
print 0 and "skipped";
var n = 0;
true or (n = 1);
false and (n = 2);
print n;
false or (n = 3);
print n;
```

Output:

```text
true
false
false
true
fallback
0
0
3
```

Exit code: 0.

### Missing logical operand

File: `test/lab6/logical_missing_operand.lox`

```lox
print true and;
```

Error output:

```text
[line 1, column 15] Syntax error: Expected an expression after 'and'.
```

Exit code: 65.

## Extra credit: Break statements

`break` was also added for extra credit. The parser keeps track of how many loops it is currently inside. If that number is zero, using `break` results in a syntax error. When a break statement runs, it raises `_BreakSignal` in the evaluator. This lets it get out of any blocks or `if` statements until it reaches the closest loop. Since `for` loops are turned into `while` loops, the same code works for both. The increment is skipped when a `for` loop breaks, and the previous variable environment is restored when leaving a block.

### Breaking out of nested loops

File: `test/lab6/break_nested.lox`

```lox
var i = 0;
while (true) {
    i = i + 1;
    for (var j = 0; j < 3; j = j + 1) {
        if (j == 1) { var local = 10; break; }
        print j;
    }
    print i;
    if (i == 2) break;
}
print "done";
var n = 0;
for (;; n = n + 1) break;
print n;
```

Output:

```text
0
1
0
2
done
0
```

Exit code: 0.

### Variable scope after a break

File: `test/lab6/break_scope.lox`

```lox
var x = 5;
while (true) {
    var x = 10;
    if (true) { break; }
}
print x;
```

Output:

```text
5
```

Exit code: 0.

### Break outside a loop

File: `test/lab6/break_outside.lox`

```lox
if (true) { break; }
```

Error output:

```text
[line 1, column 13] Syntax error: Cannot use 'break' outside a loop.
[line 1, column 20] Syntax error: Expected an expression; found '}'.
```

Exit code: 65.

### Break after a loop

File: `test/lab6/break_after_loop.lox`

```lox
while (false) print 1; break;
```

Error output:

```text
[line 1, column 24] Syntax error: Cannot use 'break' outside a loop.
```

Exit code: 65.

### Missing semicolon

File: `test/lab6/break_missing_semicolon.lox`

```lox
while (true) { break }
```

Error output:

```text
[line 1, column 22] Syntax error: Expected ';' after 'break'.
```

Exit code: 65.

## Testing

All 18 test files passed locally. The working programs returned an exit code of 0, and the programs with syntax errors returned 65. Four additional checks passed for arithmetic, logical operator precedence in the AST, trace output, and nested variable scope. These results are from local testing.
