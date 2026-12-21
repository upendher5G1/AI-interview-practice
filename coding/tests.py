from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import CodingProblem, CodingSubmission
from .sandbox import CodeSecurityError, _static_check, run_against_test_cases, run_code

User = get_user_model()


class StaticCheckTests(TestCase):
    def test_allows_safe_code(self):
        _static_check("n = int(input())\nprint(n * 2)")  # should not raise

    def test_blocks_os_import(self):
        with self.assertRaises(CodeSecurityError):
            _static_check("import os\nos.system('ls')")

    def test_blocks_subprocess_import(self):
        with self.assertRaises(CodeSecurityError):
            _static_check("import subprocess\nsubprocess.run(['ls'])")

    def test_blocks_from_import(self):
        with self.assertRaises(CodeSecurityError):
            _static_check("from os import system\nsystem('ls')")

    def test_blocks_eval(self):
        with self.assertRaises(CodeSecurityError):
            _static_check("eval('1+1')")

    def test_blocks_exec(self):
        with self.assertRaises(CodeSecurityError):
            _static_check("exec('print(1)')")

    def test_blocks_open(self):
        with self.assertRaises(CodeSecurityError):
            _static_check("open('/etc/passwd').read()")

    def test_blocks_dunder_import(self):
        with self.assertRaises(CodeSecurityError):
            _static_check("__import__('os').system('ls')")

    def test_syntax_error_reported_as_security_error(self):
        with self.assertRaises(CodeSecurityError):
            _static_check("def f(:\n  pass")


@override_settings(CODE_EXECUTION_ENABLED=True)
class SandboxExecutionTests(TestCase):
    @override_settings(CODE_EXECUTION_ENABLED=False)
    def test_execution_is_disabled_when_deployment_is_not_isolated(self):
        result = run_code("print('hello')")
        self.assertFalse(result.ok)
        self.assertIn("disabled", result.security_error.lower())

    @override_settings(CODE_EXECUTION_ENABLED=True, CODE_EXECUTION_MAX_SOURCE_CHARS=10)
    def test_rejects_oversized_source(self):
        result = run_code("print('this is too long')")
        self.assertFalse(result.ok)
        self.assertIn("characters", result.security_error)

    def test_runs_simple_code(self):
        result = run_code("n = int(input())\nprint(n * 2)", stdin_text="5")
        self.assertEqual(result.stdout.strip(), "10")
        self.assertTrue(result.ok)

    def test_blocks_dangerous_code_before_running(self):
        result = run_code("import os\nos.system('echo hacked')")
        self.assertIsNotNone(result.security_error)
        self.assertFalse(result.ok)

    def test_timeout_on_infinite_loop(self):
        result = run_code("while True:\n    pass")
        self.assertTrue(result.timed_out)

    def test_captures_runtime_error(self):
        result = run_code("print(1/0)")
        self.assertIn("ZeroDivisionError", result.stderr)

    def test_run_against_test_cases_all_pass(self):
        code = "n = int(input())\nprint(n * n)"
        cases = [
            {"input": "3", "expected_output": "9"},
            {"input": "4", "expected_output": "16"},
        ]
        result = run_against_test_cases(code, cases)
        self.assertTrue(result["passed"])
        self.assertEqual(len(result["cases"]), 2)

    def test_run_against_test_cases_partial_fail(self):
        code = "n = int(input())\nprint(n * n)"
        cases = [
            {"input": "3", "expected_output": "9"},
            {"input": "4", "expected_output": "999"},
        ]
        result = run_against_test_cases(code, cases)
        self.assertFalse(result["passed"])
        self.assertTrue(result["cases"][0]["passed"])
        self.assertFalse(result["cases"][1]["passed"])


class SeedCommandTests(TestCase):
    def test_seed_creates_problems_across_categories(self):
        call_command("seed_coding_problems")
        self.assertTrue(CodingProblem.objects.filter(category="beginner").exists())
        self.assertTrue(CodingProblem.objects.filter(category="intermediate").exists())
        self.assertTrue(CodingProblem.objects.filter(category="advanced").exists())

    def test_seed_is_idempotent(self):
        call_command("seed_coding_problems")
        first = CodingProblem.objects.count()
        call_command("seed_coding_problems")
        self.assertEqual(first, CodingProblem.objects.count())


@override_settings(CODE_EXECUTION_ENABLED=True)
class CodingProblemViewTests(TestCase):
    def setUp(self):
        call_command("seed_coding_problems")
        self.user = User.objects.create_user(
            username="codeuser", email="code@example.com", password="StrongPass123!"
        )
        self.client.login(username="codeuser", password="StrongPass123!")

    def test_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("coding:list"))
        self.assertEqual(response.status_code, 302)

    def test_list_view_loads(self):
        response = self.client.get(reverse("coding:list"))
        self.assertEqual(response.status_code, 200)

    def test_filter_by_category(self):
        response = self.client.get(reverse("coding:list"), {"category": "beginner"})
        for p in response.context["problems"]:
            self.assertEqual(p.category, "beginner")

    def test_submit_correct_solution_passes(self):
        problem = CodingProblem.objects.get(title="Factorial")
        code = (
            "n = int(input())\n"
            "result = 1\n"
            "for i in range(1, n + 1):\n"
            "    result *= i\n"
            "print(result)"
        )
        response = self.client.post(
            reverse("coding:detail", kwargs={"slug": problem.slug}), {"code": code}
        )
        self.assertEqual(response.status_code, 200)
        submission = CodingSubmission.objects.get(user=self.user, problem=problem)
        self.assertTrue(submission.passed)

    def test_submit_dangerous_code_fails_safely(self):
        problem = CodingProblem.objects.get(title="Factorial")
        code = "import os\nos.system('echo pwned')"
        response = self.client.post(
            reverse("coding:detail", kwargs={"slug": problem.slug}), {"code": code}
        )
        self.assertEqual(response.status_code, 200)
        submission = CodingSubmission.objects.get(user=self.user, problem=problem)
        self.assertFalse(submission.passed)

    def test_submit_incorrect_solution_fails(self):
        problem = CodingProblem.objects.get(title="Factorial")
        code = "n = int(input())\nprint(0)"
        self.client.post(reverse("coding:detail", kwargs={"slug": problem.slug}), {"code": code})
        submission = CodingSubmission.objects.get(user=self.user, problem=problem)
        self.assertFalse(submission.passed)
