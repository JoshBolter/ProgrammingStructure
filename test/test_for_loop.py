
"""Regression tests for JoshLang for loops and existing statement behavior."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import unittest

from src.main import JoshLang
from src.parser import Parser
from src.scanner import Scanner
from src.stmt import WhileStatement


class ForLoopTests(unittest.TestCase):
    def run_source(self, source):
        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = JoshLang(run_statements=True).run(source)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_standard_for_loop(self):
        code, out, err = self.run_source(
            'for (var i = 0; i < 3; i = i + 1) print i;'
        )
        self.assertEqual((code, out, err), (0, '0\n1\n2\n', ''))

    def test_predeclared_variable_initializer(self):
        code, out, err = self.run_source(
            'var i = 99; for (i = 0; i < 2; i = i + 1) print i; print i;'
        )
        self.assertEqual((code, out, err), (0, '0\n1\n2\n', ''))

    def test_omitted_initializer(self):
        code, out, err = self.run_source(
            'var i = 0; for (; i < 2; i = i + 1) print i;'
        )
        self.assertEqual((code, out, err), (0, '0\n1\n', ''))

    def test_omitted_increment(self):
        code, out, err = self.run_source(
            'for (var i = 0; i < 2;) { print i; i = i + 1; }'
        )
        self.assertEqual((code, out, err), (0, '0\n1\n', ''))

    def test_omitted_condition_allowed_by_grammar(self):
        source = 'for (;;) print 1;'
        tokens = Scanner(source).scan_tokens()
        parsed = Parser(tokens)
        statements = parsed.parse_statements()
        self.assertFalse(parsed.errors)
        self.assertEqual(len(statements), 1)
        self.assertIsInstance(statements[0], WhileStatement)
        

    def test_nested_loops_and_scope(self):
        source = (
            'for (var i = 1; i < 3; i = i + 1) '
            '{ for (var j = 0; j < 2; j = j + 1) print i * 10 + j; }'
        )
        code, out, err = self.run_source(source)
        self.assertEqual((code, out, err), (0, '10\n11\n20\n21\n', ''))

    def test_loop_variable_does_not_escape_scope(self):
        code, out, err = self.run_source(
            'for (var i = 0; i < 1; i = i + 1) print i; print i;'
        )
        self.assertEqual(code, 70)
        self.assertEqual(out, '0\n')
        self.assertIn("Undefined variable 'i'", err)

    def test_while_loop(self):
        code, out, err = self.run_source(
            'var n = 0; while (n < 3) { print n; n = n + 1; }'
        )
        self.assertEqual((code, out, err), (0, '0\n1\n2\n', ''))

    def test_assignment_is_right_associative(self):
        code, out, err = self.run_source('var a = 0; var b = 0; a = b = 3; print a + b;')
        self.assertEqual((code, out, err), (0, '6\n', ''))

    def test_missing_for_semicolon_is_syntax_error(self):
        code, out, err = self.run_source('for (var i = 0 i < 3; i = i + 1) print i;')
        self.assertEqual(code, 65)
        self.assertIn("Expected ';' after variable declaration", err)

    def test_existing_print_statements(self):
        code, out, err = self.run_source('4 + 2; print "one"; print true; print 1 + 2; print nil;')
        self.assertEqual((code, out, err), (0, 'one\ntrue\n3\nnil\n', ''))

    def test_existing_expression_ast(self):
        stdout = StringIO()
        with redirect_stdout(stdout):
            code = JoshLang().run('3 == 2 + 1')
        self.assertEqual(code, 0)
        self.assertEqual(stdout.getvalue(), '(== 3 (+ 2 1))\n')

    def test_existing_evaluation(self):
        stdout = StringIO()
        with redirect_stdout(stdout):
            code = JoshLang(evaluate=True).run('3 == 2 + 1')
        self.assertEqual(code, 0)
        self.assertEqual(stdout.getvalue(), 'true\n')


if __name__ == '__main__':
    unittest.main()

