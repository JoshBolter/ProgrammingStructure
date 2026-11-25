# Lab 5: Variable

Josh Bolter  
CIS 343 - Structure of Programming Languages

## Overview

This version of JoshLang supports variable declarations, variable access, assignment, and nested block scope. The scanner, expression evaluator, statement support, and expression AST printer from the earlier work are reused. The variable behavior is handled by the parser, variable and assignment AST nodes, and an environment that stores names and values.

The tests check normal programs as well as syntax and runtime errors. The examples below show the actual standard output, standard error, and exit code produced by the included files.

## Design choices

### Access before declaration

A variable must exist before it can be read or assigned. Declarations take effect when execution reaches them. A later declaration does not make a variable available earlier in the program. If lookup reaches the end of the environment chain without finding the name, the interpreter reports an undefined-variable runtime error.

Assignment does not create variables. A statement such as `missing = 1;` fails unless `missing` has already been declared in the current scope or an enclosing scope.

### Missing initializer

A declaration without an initializer is allowed. It stores `nil`, which the evaluator represents with Python's `None`. The variable can be read immediately and assigned a different value later. The declarations `var value;` and `var value = nil;` therefore have the same initial value.

An omitted initializer is different from an incomplete initializer. `var value;` is valid, but `var value = ;` is a syntax error because the equals sign must be followed by an expression.

### Redeclaration

Redeclaring a variable in the same scope is allowed. The new declaration replaces the existing value in that environment. Redeclaring without an initializer replaces the old value with `nil`.

An initializer is evaluated before the declaration stores its new value. This lets `var x = x + 1;` use an existing `x` in the current or enclosing scope. If there is no existing binding, `var x = x;` raises an undefined-variable error. A failed initializer does not store the new declaration.

### Scope and assignment

Each block creates an environment with a reference to its enclosing environment. Lookup starts in the current environment and searches outward. A local declaration can shadow an outer variable without replacing it.

Assignment searches the same chain and updates the nearest existing binding. Assigning to a visible outer variable changes that variable. Declaring a new local variable with the same name creates a separate binding instead. Leaving a block restores the enclosing environment, so its local declarations are no longer visible.

The evaluator restores the enclosing environment in a `finally` block. This also happens when a runtime error interrupts a block. The prompt retains the same evaluator across entries, so global variables remain available after an error without leaving execution inside the failed local scope.

## Implementation

The variable and block portion of the grammar is:

```text
program     -> declaration* EOF
declaration -> varDecl | statement
varDecl     -> "var" IDENTIFIER ( "=" expression )? ";"
statement   -> exprStmt | printStmt | block | whileStmt | forStmt
exprStmt    -> expression ";"
printStmt   -> "print" expression ";"
block       -> "{" declaration* "}"
expression  -> assignment
assignment  -> IDENTIFIER "=" assignment | equality
```

The parser first parses an expression on the left of an equals sign and then checks whether that expression is a `Variable`. Only a bare variable identifier is accepted as an assignment target. Literals, computed expressions, and parenthesized identifiers are rejected. Assignment has lower precedence than the arithmetic and comparison operators, and it groups from right to left. An assignment expression returns the assigned value, which supports `a = b = 7`.

| File | Role |
| --- | --- |
| `src/scanner.py`, `src/token_type.py`, `src/tokens.py` | Recognize identifiers, keywords, braces, equals signs, literals, and other tokens with source locations. |
| `src/expr.py` | Define expression nodes, including `Variable` and `Assign`. |
| `src/stmt.py` | Define statement nodes, including `VarStatement` and `BlockStatement`. |
| `src/parser.py` | Parse declarations, assignment expressions, and blocks, and recover from syntax errors. |
| `src/evaluator.py` | Store bindings in `Environment`, evaluate variable access and assignments, and execute scoped statements. |
| `src/ast_printer.py` | Print expression ASTs, including variable names and assignment expressions. |
| `src/errors.py` | Format diagnostics with a line, column, error type, and message. |
| `src/main.py` | Run files or the interactive prompt and display output and diagnostics. |

## Setup and run instructions

Python 3.10 or newer is required. No third-party packages are needed. Run the commands from the project root, which contains `src`, `test`, and `report`. On Windows, `py -3` can be used in place of `python`. On macOS or Linux, use `python3` if needed.

Run the declaration and assignment example:

```text
python -m src.main --run test/lab5/inputs/variables.josh
```

Run the required textbook scope example:

```text
python -m src.main --run test/lab5/inputs/textbook_scope.josh
```

Run all Lab 5 tests:

```text
python -m unittest discover -s test/lab5 -p "test_*.py" -v
```

Run all included tests, including the earlier loop regression tests:

```text
python -m unittest discover -s test -p "test_*.py" -v
```

The default expression AST mode, `--scan`, `--eval`, and `--trace` remain available. The `--run` mode also retains the existing `for` and `while` support.

## Variable demonstrations

### Declaration, access, and assignment

Input: `test/lab5/inputs/variables.josh`

```text
var greeting = "hello";
print greeting;
var total = 2 + 3;
print total;
total = total * 2;
print total;
```

Standard output:

```text
hello
5
10
```

Standard error: none.

Exit code: `0`.

The program declares a string and a number, prints their values, and then updates the number using its previous value. Only print statements produce output.

### Declaration without an initializer

Input: `test/lab5/inputs/assign_after_nil.josh`

```text
var a;
print a;
a = 5;
print a;
```

Standard output:

```text
nil
5
```

Standard error: none.

Exit code: `0`.

The first read prints nil. The later assignment updates the existing binding and the next read prints 5.

### Redeclaration in the same scope

Input: `test/lab5/inputs/redeclaration.josh`

```text
var a = 1;
var a = 2;
print a;
var a;
print a;
```

Standard output:

```text
2
nil
```

Standard error: none.

Exit code: `0`.

The second declaration replaces 1 with 2. The final declaration has no initializer, so it replaces 2 with nil.

### Initializer uses a previous binding

Input: `test/lab5/inputs/initializer_previous_binding.josh`

```text
var x = 10;
var x = x + 1;
print x;
```

Standard output:

```text
11
```

Standard error: none.

Exit code: `0`.

The initializer reads the previous value before the redeclaration stores the new value. The result is 11.

### Assignment updates an enclosing variable

Input: `test/lab5/inputs/outer_assignment.josh`

```text
var a = 1;
{
  a = 2;
  print a;
}
print a;
```

Standard output:

```text
2
2
```

Standard error: none.

Exit code: `0`.

The block does not declare its own a. Its assignment finds the global binding, so both reads print the updated value.

### Assignment respects shadowing

Input: `test/lab5/inputs/shadowing.josh`

```text
var a = "global";
{
  var a = "outer";
  {
    a = "changed";
    print a;
  }
  print a;
}
print a;
```

Standard output:

```text
changed
changed
global
```

Standard error: none.

Exit code: `0`.

The nested block updates the nearest a, which belongs to the outer block. The global a remains unchanged. This distinguishes updating an enclosing binding from replacing every binding with the same name.

### Initializer uses an outer binding

Input: `test/lab5/inputs/initializer_outer_binding.josh`

```text
var x = 10;
{
  var x = x + 1;
  print x;
}
print x;
```

Standard output:

```text
11
10
```

Standard error: none.

Exit code: `0`.

The new local binding is stored after its initializer is evaluated. The initializer therefore reads the global value of 10 and the local value becomes 11. After the block, the global value is still 10.

### Chained assignment

Input: `test/lab5/inputs/chained_assignment.josh`

```text
var a = 0;
var b = 0;
print a = b = 7;
print a;
print b;
```

Standard output:

```text
7
7
7
```

Standard error: none.

Exit code: `0`.

The assignment to b is evaluated first and returns 7. That result is assigned to a. The enclosing print and the later reads all print 7.

## Required textbook scope example

### Nested variable lookup

Input: `test/lab5/inputs/textbook_scope.josh`

```text
var a = "global a";
var b = "global b";
var c = "global c";
{
  var a = "outer a";
  var b = "outer b";
  {
    var a = "inner a";
    print a;
    print b;
    print c;
  }
  print a;
  print b;
  print c;
}
print a;
print b;
print c;
```

Standard output:

```text
inner a
outer b
global c
outer a
outer b
global c
global a
global b
global c
```

Standard error: none.

Exit code: `0`.

In the innermost block, a resolves to inner a, b resolves to outer b, and c resolves to global c. After the innermost block ends, a resolves to outer a. The outer block still supplies b, and c still comes from the global scope. After the outer block ends, all three reads resolve to the global bindings. The inner declarations shadow the outer bindings; they do not overwrite them.

## Error handling

Syntax errors include unmatched braces, invalid assignment targets, malformed declarations, and missing expressions or semicolons. Parser recovery skips the malformed statement and keeps later valid statements in their original scope. A closing brace is preserved when recovering inside a block so it still closes that block. A stray top-level closing brace is consumed after it is reported, preventing repeated recovery at the same token.

An incomplete block at the end of a file is discarded and its child statements are not executed. Missing-brace diagnostics identify the opening brace. When a recovered syntax error occurs inside a loop body, that loop is discarded. Running a loop after removing a malformed update could otherwise leave its condition permanently true.

Runtime errors, including undefined variable reads and assignments, stop execution of the current run. Earlier output remains visible and later statements in that run are not executed. The prompt can accept another entry afterward.

For file execution, successful programs return 0, syntax or lexical errors return 65, and runtime errors return 70. If recovered statements encounter a runtime error, the runtime status takes precedence. File read failures use 74. Diagnostics are written to standard error; program print output goes to standard output.

The following examples cover the new variable-related errors and brace errors. Some inputs also include a valid statement after the error to demonstrate recovery.

### Read before declaration

Input: `test/lab5/inputs/undefined_read.josh`

```text
print future;
var future = 1;
```

Standard output: none.

Standard error:

```text
[line 1, column 7] Runtime error: Undefined variable 'future'.
```

Exit code: `70`.

The later declaration does not make future available at the earlier print statement. Execution stops at that read.

### Assignment to an undeclared variable

Input: `test/lab5/inputs/undefined_assignment.josh`

```text
missing = 1;
print missing;
```

Standard output: none.

Standard error:

```text
[line 1, column 1] Runtime error: Undefined variable 'missing'.
```

Exit code: `70`.

Assignment requires an existing binding and does not implicitly declare missing.

### Read after leaving a local scope

Input: `test/lab5/inputs/out_of_scope.josh`

```text
{
  var hidden = 1;
  print hidden;
}
print hidden;
```

Standard output:

```text
1
```

Standard error:

```text
[line 5, column 7] Runtime error: Undefined variable 'hidden'.
```

Exit code: `70`.

The local hidden value can be printed inside its block. Once the block ends, that binding is no longer available.

### Self-initialization without a previous binding

Input: `test/lab5/inputs/undefined_self_initializer.josh`

```text
var x = x + 1;
print x;
```

Standard output: none.

Standard error:

```text
[line 1, column 9] Runtime error: Undefined variable 'x'.
```

Exit code: `70`.

No x exists while the initializer is evaluated, so the declaration fails with an undefined-variable error.

### Literal assignment target

Input: `test/lab5/inputs/invalid_literal_target.josh`

```text
1 = 2;
print "recovered";
```

Standard output:

```text
recovered
```

Standard error:

```text
[line 1, column 3] Syntax error: Invalid assignment target.
```

Exit code: `65`.

A number is not a variable identifier. The invalid assignment is discarded and the following print statement runs.

### Computed assignment target

Input: `test/lab5/inputs/invalid_expression_target.josh`

```text
var a = 1;
a + 1 = 2;
print a;
```

Standard output:

```text
1
```

Standard error:

```text
[line 2, column 7] Syntax error: Invalid assignment target.
```

Exit code: `65`.

The expression a + 1 is a computed value, not a variable binding. The invalid statement does not change a.

### Parenthesized assignment target

Input: `test/lab5/inputs/invalid_grouped_target.josh`

```text
var a = 1;
(a) = 2;
print a;
```

Standard output:

```text
1
```

Standard error:

```text
[line 2, column 5] Syntax error: Invalid assignment target.
```

Exit code: `65`.

The left side is a grouping expression. This implementation requires a bare identifier for assignment, so a remains unchanged.

### Missing variable identifier

Input: `test/lab5/inputs/invalid_variable_name.josh`

```text
var 12 = 1;
print "recovered";
```

Standard output:

```text
recovered
```

Standard error:

```text
[line 1, column 5] Syntax error: Expected a variable name.
[line 1, column 8] Syntax error: Invalid assignment target.
```

Exit code: `65`.

A declaration must place an identifier immediately after var. Recovery reaches the next valid print statement.

### Missing initializer expression

Input: `test/lab5/inputs/missing_initializer_expression.josh`

```text
var a = ;
print "recovered";
```

Standard output:

```text
recovered
```

Standard error:

```text
[line 1, column 9] Syntax error: Expected an expression; found ';'.
```

Exit code: `65`.

An equals sign starts an initializer, so an expression is required after it. This is different from leaving the initializer out entirely.

### Missing declaration semicolon

Input: `test/lab5/inputs/missing_declaration_semicolon.josh`

```text
var a = 1
print "recovered";
```

Standard output:

```text
recovered
```

Standard error:

```text
[line 2, column 1] Syntax error: Expected ';' after variable declaration.
```

Exit code: `65`.

Every declaration must end with a semicolon. The malformed declaration is discarded and the next statement can still run.

### Missing assigned value

Input: `test/lab5/inputs/missing_assignment_value.josh`

```text
var a = 1;
a = ;
print a;
```

Standard output:

```text
1
```

Standard error:

```text
[line 2, column 5] Syntax error: Expected an expression; found ';'.
```

Exit code: `65`.

Assignment requires an expression after the equals sign. The invalid statement is discarded and the prior value remains available.

### Unmatched opening brace

Input: `test/lab5/inputs/unmatched_open.josh`

```text
{
  print 1;
```

Standard output: none.

Standard error:

```text
[line 3, column 1] Syntax error: Expected '}' to close '{' from line 1, column 1.
```

Exit code: `65`.

The file ends before the block closes. The diagnostic points back to the opening brace, and the incomplete block is not executed.

### Unmatched closing brace

Input: `test/lab5/inputs/unmatched_close_after_statement.josh`

```text
print 1;
}
print 2;
```

Standard output:

```text
1
2
```

Standard error:

```text
[line 2, column 1] Syntax error: Unexpected '}' without a matching '{'.
```

Exit code: `65`.

The closing brace has no matching opening brace. It is reported once, and the parser advances to the next valid statement.

### Unclosed outer block

Input: `test/lab5/inputs/unmatched_nested_open.josh`

```text
{
  {
    print 1;
  }
```

Standard output: none.

Standard error:

```text
[line 5, column 1] Syntax error: Expected '}' to close '{' from line 1, column 1.
```

Exit code: `65`.

The inner block closes correctly, but the outer block remains open. The outer opening brace is identified in the diagnostic.

## Recovery and prompt behavior

### Syntax recovery preserves the current block

Input: `test/lab5/inputs/recovery_same_scope.josh`

```text
var a = "global";
{
  var a = "local";
  var broken = ;
  print a;
  a = "changed";
  print a;
}
print a;
```

Standard output:

```text
local
changed
global
```

Standard error:

```text
[line 4, column 16] Syntax error: Expected an expression; found ';'.
```

Exit code: `65`.

The broken declaration is skipped without discarding the surrounding block. Later statements still use the local a, and leaving the block exposes the unchanged global a. The program returns 65 because a syntax error was reported.

### A runtime error stops the current file

Input: `test/lab5/inputs/runtime_stops_execution.josh`

```text
print "before";
print missing;
print "after";
```

Standard output:

```text
before
```

Standard error:

```text
[line 2, column 7] Runtime error: Undefined variable 'missing'.
```

Exit code: `70`.

The first print succeeds. The undefined read stops this run, so the final print statement does not execute.

### The prompt restores scope after a runtime error

Input: `test/lab5/inputs/prompt_runtime_recovery.josh`

```text
var a = "global";
{ var a = "local"; { var hidden = "secret"; print missing; } }
print a;
print hidden;
```

This input is passed to the statement prompt through standard input. Each line is a separate entry.

Standard output:

```text
global
```

Standard error:

```text
[line 1, column 51] Runtime error: Undefined variable 'missing'.
[line 1, column 7] Runtime error: Undefined variable 'hidden'.
```

Exit code: `0`.

The failed block restores the global environment. The next entry prints global, and hidden is still unavailable outside its block. The prompt reports errors for individual entries but keeps accepting input. It returns 0 when it reaches end of input, rather than returning the error status from an earlier entry.

To reproduce the prompt example in Windows Command Prompt, macOS, or Linux, use:

```text
python -m src.main --run < test/lab5/inputs/prompt_runtime_recovery.josh
```

In PowerShell, use:

```text
Get-Content test/lab5/inputs/prompt_runtime_recovery.josh | py -3 -m src.main --run
```

The prompt processes one complete entry per line. A block must be entered on one line in prompt mode. File mode supports multiline programs and blocks.

## Test results

The complete included suite passed all 48 tests: 35 Lab 5 tests and 13 earlier regression tests. The Lab 5 tests run the command-line program in subprocesses and compare exit status, standard output, and standard error. Each subprocess has a five-second timeout so a parser hang is reported as a failed test.

The tests cover declaration, access, assignment, omitted initializers, redeclaration, initializer lookup, chained assignment, nearest-scope updates, shadowing, sibling blocks, variables leaving scope, invalid targets, unmatched braces in both directions, repeated stray braces, syntax recovery within nested scopes, and prompt behavior after errors. The existing tests cover loop execution, loop scope, assignment associativity, print statements, expression AST output, and expression evaluation.

There are 36 Lab 5 input files under `test/lab5/inputs`. Two of them exercise the interactive prompt through standard input. The test runner handles those two inputs in prompt mode; the other inputs are executed as files.

## Repository organization and submission

All implementation files are under `src`, including the reused scanner, token definitions, AST classes, and AST printer. Lab 5 tests and inputs are under `test/lab5`, and this report is `report/lab5.md`. The earlier loop regression tests are also included under `test`.

After committing and pushing the files, submit the exact commit URL on Blackboard in the form specified by the handout:

```text
https://github.com/<owner>/<repo>/commit/<commit-hash>
```

The instructor needs access to that commit and should be able to reproduce the results using the commands in this report.
