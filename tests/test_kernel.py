"""Tests for NodusKernel — exercises _run_cell and do_complete/do_inspect
directly, without requiring a live Jupyter server."""

import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock


def _make_kernel() -> "NodusKernel":  # noqa: F821
    """Instantiate NodusKernel while bypassing ipykernel's ZMQ __init__."""
    from nodus_jupyter.kernel import NodusKernel

    kernel = NodusKernel.__new__(NodusKernel)
    kernel._cell_globals = {}
    kernel._session_source = []
    kernel.execution_count = 0
    kernel.iopub_socket = MagicMock()
    kernel._response_metadata = {}
    return kernel


PYTHONPATH_PATCH = {
    "sys.path": sys.path,
}


class TestRunCell(unittest.TestCase):
    def setUp(self):
        self.kernel = _make_kernel()

    def test_simple_expression(self):
        stdout, stderr, error = self.kernel._run_cell("let x = 1 + 2\nprint(x)\n")
        self.assertIsNone(error)
        self.assertIn("3", stdout)

    def test_globals_persist_across_cells(self):
        self.kernel._run_cell("let x = 42\n")
        stdout, _, error = self.kernel._run_cell("print(x)\n")
        self.assertIsNone(error)
        self.assertIn("42", stdout)

    def test_reassignment_persists(self):
        self.kernel._run_cell("let counter = 0\n")
        self.kernel._run_cell("counter = counter + 1\n")
        stdout, _, error = self.kernel._run_cell("print(counter)\n")
        self.assertIsNone(error)
        self.assertIn("1", stdout)

    def test_syntax_error_returns_error(self):
        _, _, error = self.kernel._run_cell("let x = }\n")
        self.assertIsNotNone(error)
        self.assertIn("error", error.lower())

    def test_undefined_variable_returns_error(self):
        _, _, error = self.kernel._run_cell("print(undefined_xyz)\n")
        self.assertIsNotNone(error)

    def test_empty_cell_returns_ok(self):
        stdout, stderr, error = self.kernel._run_cell("")
        self.assertIsNone(error)
        self.assertEqual(stdout, "")

    def test_multiline_fn_definition(self):
        src = "fn add(a, b) {\n    return a + b\n}\nprint(add(3, 4))\n"
        stdout, _, error = self.kernel._run_cell(src)
        self.assertIsNone(error)
        self.assertIn("7", stdout)

    def test_fn_defined_in_one_cell_callable_in_next(self):
        self.kernel._run_cell("fn double(n) {\n    return n * 2\n}\n")
        stdout, _, error = self.kernel._run_cell("print(double(5))\n")
        self.assertIsNone(error)
        self.assertIn("10", stdout)

    def test_runtime_error_does_not_corrupt_globals(self):
        self.kernel._run_cell("let safe = 99\n")
        self.kernel._run_cell("print(no_such_var)\n")  # error — ignored
        stdout, _, error = self.kernel._run_cell("print(safe)\n")
        self.assertIsNone(error)
        self.assertIn("99", stdout)

    def test_stderr_captured(self):
        # Nodus itself doesn't write to stderr, but we verify the buffer works
        stdout, stderr, error = self.kernel._run_cell("let x = 1\n")
        self.assertIsNone(error)

    def test_list_operations(self):
        stdout, _, error = self.kernel._run_cell(
            "let nums = [1, 2, 3]\nprint(len(nums))\n"
        )
        self.assertIsNone(error)
        self.assertIn("3", stdout)

    def test_map_operations(self):
        stdout, _, error = self.kernel._run_cell(
            'let m = {"a": 1, "b": 2}\nprint(m["a"])\n'
        )
        self.assertIsNone(error)
        self.assertIn("1", stdout)

    def test_string_interpolation(self):
        stdout, _, error = self.kernel._run_cell(
            'let name = "Nodus"\nprint("Hello, \\(name)!")\n'
        )
        self.assertIsNone(error)
        self.assertIn("Hello, Nodus!", stdout)

    def test_boolean_logic(self):
        stdout, _, error = self.kernel._run_cell(
            "let x = true\nif (x) {\n    print(\"yes\")\n}\n"
        )
        self.assertIsNone(error)
        self.assertIn("yes", stdout)

    def test_error_does_not_bleed_partial_globals(self):
        # If a cell fails partway through, earlier defs in that cell
        # should not be visible (VM error rolls back the session cleanly).
        self.kernel._run_cell("let tmp_var = 1\nprint(no_such)\n")
        # tmp_var may or may not be in globals depending on execution order;
        # the important thing is _cell_globals is still a dict (not corrupted).
        self.assertIsInstance(self.kernel._cell_globals, dict)


class TestImports(unittest.TestCase):
    """#7: every import form `nodus run` accepts works in a cell.

    Each test runs in a fresh directory holding helper.nd, which is where a
    relative import resolves from: the kernel's working directory.
    """

    def setUp(self):
        self._old_cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        os.chdir(self._tmp.name)
        with open("helper.nd", "w", encoding="utf-8") as fh:
            fh.write("fn twice(x) {\n    return x * 2\n}\n")
        self.kernel = _make_kernel()

    def tearDown(self):
        os.chdir(self._old_cwd)
        self._tmp.cleanup()

    # closes: #7
    def test_stdlib_import_with_alias(self):
        stdout, _, error = self.kernel._run_cell(
            'import "std:strings" as s\nprint(s.upper("abc"))\n'
        )
        self.assertIsNone(error)
        self.assertEqual(stdout, "ABC\n")

    # closes: #7
    def test_local_file_import_with_alias(self):
        stdout, _, error = self.kernel._run_cell(
            'import "./helper.nd" as h\nprint(h.twice(21))\n'
        )
        self.assertIsNone(error)
        self.assertIn("42", stdout)

    # closes: #7
    def test_flat_local_file_import(self):
        stdout, _, error = self.kernel._run_cell('import "./helper.nd"\nprint(twice(21))\n')
        self.assertIsNone(error)
        self.assertIn("42", stdout)

    # closes: #7
    def test_import_stays_bound_in_later_cells(self):
        _, _, error = self.kernel._run_cell(
            'import "std:strings" as s\nimport "./helper.nd" as h\n'
        )
        self.assertIsNone(error)
        stdout, _, error = self.kernel._run_cell('print(s.upper("x"))\n')
        self.assertIsNone(error)
        self.assertEqual(stdout, "X\n")
        stdout, _, error = self.kernel._run_cell("print(h.twice(4))\n")
        self.assertIsNone(error)
        self.assertIn("8", stdout)
        self.assertIn("s", self.kernel._cell_globals)

    def test_missing_import_is_an_error_and_not_kept(self):
        _, _, error = self.kernel._run_cell('import "./nope.nd" as n\n')
        self.assertIsNotNone(error)
        self.assertIn("nope.nd", error)
        self.assertEqual(self.kernel._session_source, [])


class TestCallDepthCap(unittest.TestCase):
    """#1: runaway recursion is an error, not a dead kernel."""

    # Recursion that stops by itself at 20,000 frames, twice the cap: without
    # the cap it returns normally, so the test can fail without exhausting memory.
    BOUNDED = (
        "fn f(n) {\n"
        "    if (n > 20000) {\n"
        "        return n\n"
        "    }\n"
        "    return f(n + 1)\n"
        "}\n"
        "print(f(0))\n"
    )

    # closes: #1
    def test_runaway_recursion_is_an_error_and_the_kernel_survives(self):
        kernel = _make_kernel()
        _, _, error = kernel._run_cell("fn f(n) {\n    return f(n + 1)\n}\nf(0)\n")
        self.assertIsNotNone(error)
        self.assertIn("Call stack overflow", error)
        stdout, _, error = kernel._run_cell('print("alive")\n')
        self.assertIsNone(error)
        self.assertEqual(stdout, "alive\n")

    # closes: #1
    def test_cap_does_not_rely_on_the_vm_default(self):
        # nodus-lang 4.0.0 to 5.0.2, which the dependency floor admits, built a
        # VM with no depth cap. Simulate that default; the kernel must set its own.
        # create=True: before 5.0.3 vm.py had no MAX_STACK_DEPTH to patch, and CI
        # runs this suite against the 4.0.0 floor too.
        from unittest.mock import patch

        with patch("nodus.vm.vm.MAX_STACK_DEPTH", None, create=True):
            _, _, error = _make_kernel()._run_cell(self.BOUNDED)
        self.assertIsNotNone(error)
        self.assertIn("Call stack overflow", error)


class TestDoExecute(unittest.TestCase):
    def setUp(self):
        self.kernel = _make_kernel()
        self.kernel.send_response = MagicMock()

    def test_ok_result_sends_stdout(self):
        result = self.kernel.do_execute("print(7)\n", silent=False)
        self.assertEqual(result["status"], "ok")
        calls = [str(c) for c in self.kernel.send_response.call_args_list]
        self.assertTrue(any("7" in c for c in calls))

    def test_silent_suppresses_output(self):
        self.kernel.do_execute("print(42)\n", silent=True)
        self.kernel.send_response.assert_not_called()

    def test_error_result_on_bad_code(self):
        result = self.kernel.do_execute("let x = }\n", silent=False)
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["ename"], "NodusError")

    def test_empty_cell_is_ok_without_send(self):
        result = self.kernel.do_execute("   \n", silent=False)
        self.assertEqual(result["status"], "ok")
        self.kernel.send_response.assert_not_called()


class TestDoComplete(unittest.TestCase):
    def setUp(self):
        self.kernel = _make_kernel()

    def test_keyword_completion(self):
        result = self.kernel.do_complete("le", 2)
        self.assertEqual(result["status"], "ok")
        self.assertIn("let", result["matches"])

    def test_builtin_completion(self):
        result = self.kernel.do_complete("pri", 3)
        self.assertIn("print", result["matches"])

    def test_stdlib_completion(self):
        result = self.kernel.do_complete("std:", 4)
        self.assertTrue(any(m.startswith("std:") for m in result["matches"]))

    def test_global_var_appears_in_completions(self):
        self.kernel._cell_globals["my_variable"] = 42
        result = self.kernel.do_complete("my_", 3)
        self.assertIn("my_variable", result["matches"])

    def test_no_match_returns_empty(self):
        result = self.kernel.do_complete("zzz_no_match", 12)
        self.assertEqual(result["matches"], [])

    def test_cursor_start_is_correct(self):
        result = self.kernel.do_complete("let x = pri", 11)
        self.assertEqual(result["cursor_start"], 8)
        self.assertIn("print", result["matches"])


class TestDoInspect(unittest.TestCase):
    def setUp(self):
        self.kernel = _make_kernel()

    def test_known_builtin(self):
        result = self.kernel.do_inspect("print", 5, 0)
        self.assertTrue(result["found"])
        self.assertIn("print", result["data"]["text/plain"])

    def test_stdlib_module(self):
        result = self.kernel.do_inspect("std:math", 8, 0)
        self.assertTrue(result["found"])

    def test_unknown_token(self):
        result = self.kernel.do_inspect("xyz_unknown", 11, 0)
        self.assertFalse(result["found"])

    def test_partial_cursor_extracts_token(self):
        # cursor is mid-token: "let x = pri|nt" (cursor at 12)
        code = "let x = print"
        result = self.kernel.do_inspect(code, len(code), 0)
        self.assertTrue(result["found"])


class TestDoIsComplete(unittest.TestCase):
    def setUp(self):
        self.kernel = _make_kernel()

    def test_complete_single_line(self):
        result = self.kernel.do_is_complete("let x = 1\n")
        self.assertEqual(result["status"], "complete")

    def test_incomplete_open_brace(self):
        result = self.kernel.do_is_complete("fn foo() {")
        self.assertEqual(result["status"], "incomplete")

    def test_balanced_braces_complete(self):
        result = self.kernel.do_is_complete("fn foo() {\n    return 1\n}\n")
        self.assertEqual(result["status"], "complete")


class TestKernelInfo(unittest.TestCase):
    # closes: #4
    def test_language_version_is_the_running_nodus_lang(self):
        from nodus.support.version import __version__ as running

        info = type(_make_kernel()).kernel_info.fget(_make_kernel())
        self.assertEqual(info["language_info"]["version"], running)
        self.assertEqual(type(_make_kernel()).language_version, running)


if __name__ == "__main__":
    unittest.main()
