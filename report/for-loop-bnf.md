# In-Class: For Loop BNF

Josh Bolter  
CIS 343 - Structure of Programming Languages

## For-loop grammar

The `for` statement uses the grammar shown in the Control Flow lecture:

```text
program     -> declaration* EOF ;
declaration -> varDecl | statement ;
statement   -> exprStmt | printStmt | block | whileStmt | forStmt ;
varDecl     -> "var" IDENTIFIER ( "=" expression )? ";" ;
exprStmt    -> expression ";" ;
block       -> "{" declaration* "}" ;
whileStmt   -> "while" "(" expression ")" statement ;

forStmt     -> "for" "(" ( varDecl | exprStmt | ";" )
               expression? ";"
               expression? ")" statement ;
```

The initializer may be a variable declaration, an expression statement, or empty (`;`). The condition and increment are also optional. The `varDecl` and `exprStmt` rules already consume their own semicolons.

For example:

```text
for (var i = 0; i < 10; i = i + 1) print i;
```

The clauses are the initializer (`var i = 0`), condition (`i < 10`), and increment (`i = i + 1`). The `print i;` statement is the loop body. `for (;;) print 1;` is syntactically valid and runs indefinitely unless execution is interrupted.

## JoshLang implementation

The `for` keyword was already recognized by the scanner. I added variable declarations and assignments, block scopes, and `while` execution to make this grammar work in JoshLang. The parser translates each `for` into a `while` AST with an optional initializer before the loop and increment after each body execution. This is the *desugaring* approach from the Control Flow lecture.

Run the example from the project root:

```bash
python -m src.main --run test/for_loop_example.josh
```

Run the tests:

```bash
python -m unittest discover -s test -p "test_for_loop.py" -v
```
