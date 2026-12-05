from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "inputs"


class VariableAcceptanceTests(unittest.TestCase):
    def run_cli(self, arguments=(), source=None):
        result = subprocess.run(
            [sys.executable, "-m", "src.main", "--run", *arguments],
            input=source,
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=5,
            check=False,
        )
        self.assertNotIn("Traceback", result.stderr)
        return result

    def run_fixture(self, name):
        return self.run_cli([str(FIXTURES / name)])

    def assert_success(self, name, expected):
        result = self.run_fixture(name)
        self.assertEqual(
            (result.returncode, result.stdout, result.stderr),
            (0, expected, ""),
        )

    def assert_syntax_error(self, name, expected_output="", fragments=()):
        result = self.run_fixture(name)
        self.assertEqual(result.returncode, 65, result.stderr)
        self.assertEqual(result.stdout, expected_output)
        self.assertIn("Syntax error", result.stderr)
        self.assertIn("[line ", result.stderr)
        for fragment in fragments:
            self.assertIn(fragment, result.stderr)
        return result

    def assert_runtime_error(self, name, variable, expected_output=""):
        result = self.run_fixture(name)
        self.assertEqual(result.returncode, 70, result.stderr)
        self.assertEqual(result.stdout, expected_output)
        self.assertIn("Runtime error", result.stderr)
        self.assertIn(f"Undefined variable '{variable}'", result.stderr)
        self.assertIn("[line ", result.stderr)
        return result

    def test_textbook_scope_output(self):
        self.assert_success(
            "textbook_scope.josh",
            "inner a\nouter b\nglobal c\nouter a\nouter b\nglobal c\n"
            "global a\nglobal b\nglobal c\n",
        )

    def test_declaration_access_and_assignment(self):
        self.assert_success("variables.josh", "hello\n5\n10\n")

    def test_missing_initializer_defaults_to_nil(self):
        self.assert_success("missing_initializer.josh", "nil\n")

    def test_redeclaration_replaces_same_scope_binding(self):
        self.assert_success("redeclaration.josh", "2\nnil\n")

    def test_initializer_reads_previous_same_scope_binding(self):
        self.assert_success("initializer_previous_binding.josh", "11\n")

    def test_shadow_initializer_reads_enclosing_binding(self):
        self.assert_success("initializer_outer_binding.josh", "11\n10\n")

    def test_assignment_updates_enclosing_binding(self):
        self.assert_success("outer_assignment.josh", "2\n2\n")

    def test_assignment_updates_nearest_shadow_binding(self):
        self.assert_success("shadowing.josh", "changed\nchanged\nglobal\n")

    def test_sibling_and_empty_blocks_are_isolated(self):
        self.assert_success("sibling_scopes.josh", "first\nsecond\n")

    def test_local_variable_is_unavailable_after_block(self):
        self.assert_runtime_error("out_of_scope.josh", "hidden", "1\n")

    def test_read_before_declaration_is_runtime_error(self):
        self.assert_runtime_error("undefined_read.josh", "future")

    def test_assignment_does_not_implicitly_declare(self):
        self.assert_runtime_error("undefined_assignment.josh", "missing")

    def test_first_declaration_cannot_initialize_from_itself(self):
        self.assert_runtime_error("undefined_self_initializer.josh", "x")

    def test_chained_assignment_returns_assigned_value(self):
        self.assert_success("chained_assignment.josh", "7\n7\n7\n")

    def test_nil_variable_can_be_assigned_later(self):
        self.assert_success("assign_after_nil.josh", "nil\n5\n")

    def test_literal_is_invalid_assignment_target(self):
        self.assert_syntax_error(
            "invalid_literal_target.josh", "recovered\n", ("Invalid assignment target",)
        )

    def test_parenthesized_identifier_is_invalid_assignment_target(self):
        self.assert_syntax_error(
            "invalid_grouped_target.josh", "1\n", ("Invalid assignment target",)
        )

    def test_computed_expression_is_invalid_assignment_target(self):
        self.assert_syntax_error(
            "invalid_expression_target.josh", "1\n", ("Invalid assignment target",)
        )

    def test_declaration_requires_identifier(self):
        self.assert_syntax_error(
            "invalid_variable_name.josh", "recovered\n", ("variable name",)
        )

    def test_equals_requires_initializer_expression(self):
        self.assert_syntax_error(
            "missing_initializer_expression.josh", "recovered\n", ("Expected an expression",)
        )

    def test_variable_declaration_requires_semicolon(self):
        self.assert_syntax_error(
            "missing_declaration_semicolon.josh",
            "recovered\n",
            ("';' after variable declaration",),
        )

    def test_assignment_requires_value_and_preserves_prior_value(self):
        self.assert_syntax_error(
            "missing_assignment_value.josh", "1\n", ("Expected an expression",)
        )

    def test_unmatched_opening_brace_is_reported(self):
        self.assert_syntax_error(
            "unmatched_open.josh", fragments=("Expected '}'", "'{'", "line 1")
        )

    def test_unmatched_closing_brace_is_reported(self):
        self.assert_syntax_error(
            "unmatched_close.josh", fragments=("Unexpected '}'", "matching '{'")
        )

    def test_closing_brace_after_semicolon_does_not_hang(self):
        self.assert_syntax_error(
            "unmatched_close_after_statement.josh",
            "1\n2\n",
            ("Unexpected '}'", "matching '{'"),
        )

    def test_missing_outer_brace_in_nested_blocks_is_reported(self):
        self.assert_syntax_error(
            "unmatched_nested_open.josh", fragments=("Expected '}'", "'{'", "line 1")
        )

    def test_extra_brace_after_nested_block_recovers(self):
        self.assert_syntax_error(
            "unmatched_nested_close.josh",
            "1\n2\n",
            ("Unexpected '}'", "matching '{'"),
        )

    def test_repeated_unmatched_braces_advance_and_recover(self):
        result = self.assert_syntax_error(
            "repeated_closing_braces.josh", "recovered\n", ("Unexpected '}'",)
        )
        self.assertEqual(result.stderr.count("Unexpected '}'"), 2)

    def test_recovery_retains_current_block_scope(self):
        self.assert_syntax_error(
            "recovery_same_scope.josh",
            "local\nchanged\nglobal\n",
            ("Expected an expression",),
        )

    def test_recovery_retains_nested_block_scope(self):
        self.assert_syntax_error(
            "recovery_nested_scope.josh",
            "inner\nouter\nglobal\n",
            ("Invalid assignment target",),
        )

    def test_malformed_statement_does_not_consume_its_closing_brace(self):
        result = self.assert_syntax_error(
            "recovery_before_closing_brace.josh",
            "global\n",
            ("Expected an expression",),
        )
        self.assertNotIn("Unexpected '}'", result.stderr)
        self.assertNotIn("Expected '}'", result.stderr)

    def test_runtime_failure_stops_later_statements(self):
        self.assert_runtime_error("runtime_stops_execution.josh", "missing", "before\n")

    def test_prompt_restores_global_scope_after_runtime_failure(self):
        source = (FIXTURES / "prompt_runtime_recovery.josh").read_text(encoding="utf-8")
        result = self.run_cli(source=source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "global\n")
        self.assertIn("Runtime error", result.stderr)
        self.assertIn("Undefined variable 'missing'", result.stderr)
        self.assertIn("Undefined variable 'hidden'", result.stderr)
        self.assertNotIn("Undefined variable 'a'", result.stderr)
        self.assertEqual(result.stderr.count("Runtime error"), 2)

    def test_prompt_preserves_variables_and_continues_after_syntax_error(self):
        source = (FIXTURES / "prompt_syntax_recovery.josh").read_text(encoding="utf-8")
        result = self.run_cli(source=source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "kept\n")
        self.assertIn("Syntax error", result.stderr)
        self.assertNotIn("Runtime error", result.stderr)

    def test_invalid_loop_bodies_cannot_run_forever_during_recovery(self):
        for name in ("recovery_invalid_while_body.josh", "recovery_invalid_for_body.josh"):
            with self.subTest(name=name):
                self.assert_syntax_error(name, "9\n", ("Expected an expression",))


if __name__ == "__main__":
    unittest.main()
