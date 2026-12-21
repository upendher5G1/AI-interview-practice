import ast
import logging
import os
import subprocess
import sys

from django.conf import settings

# `resource` is POSIX-only (Linux/macOS) — it does not exist on Windows.
# Import it conditionally so the module (and everything that imports it,
# including coding/views.py and api/views.py) doesn't crash Django's
# startup with a ModuleNotFoundError on Windows.
IS_WINDOWS = os.name == "nt"
if not IS_WINDOWS:
    import resource

logger = logging.getLogger("ai")

# Anything importing these modules, or using these builtins, is rejected
# before we ever run the code. This is a simple denylist, not a full
# sandbox — good enough for a coding-practice feature, not for hostile
# untrusted code at scale.
BLOCKED_IMPORTS = {
    "os", "sys", "subprocess", "socket", "shutil", "pathlib", "importlib",
    "ctypes", "multiprocessing", "threading", "asyncio", "requests", "urllib",
    "http", "ftplib", "smtplib", "telnetlib", "pickle", "marshal", "shelve",
}
BLOCKED_NAMES = {
    "eval", "exec", "compile", "__import__", "open", "globals",
    "locals", "vars", "exit", "quit", "breakpoint", "memoryview",
}


class CodeSecurityError(Exception):
    """Raised when submitted code fails the static safety check."""


class CodeExecutionResult:
    def __init__(self, stdout="", stderr="", timed_out=False, security_error=None):
        self.stdout = stdout
        self.stderr = stderr
        self.timed_out = timed_out
        self.security_error = security_error

    @property
    def ok(self):
        return not self.timed_out and not self.security_error and not self.stderr


def _static_check(code):
    """Parses the code and rejects anything touching a blocked import or name.
    Raises CodeSecurityError with a human-readable reason on violation."""
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        raise CodeSecurityError(f"Syntax error: {exc}") from exc

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in BLOCKED_IMPORTS:
                    raise CodeSecurityError(f"Importing '{root}' is not allowed.")
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if root in BLOCKED_IMPORTS:
                raise CodeSecurityError(f"Importing '{root}' is not allowed.")
        elif isinstance(node, ast.Name) and node.id in BLOCKED_NAMES:
            raise CodeSecurityError(f"Using '{node.id}' is not allowed.")
        elif isinstance(node, ast.Attribute) and node.attr in BLOCKED_NAMES:
            raise CodeSecurityError(f"Using '{node.attr}' is not allowed.")


def _limit_resources():
    """preexec_fn: applied inside the child process before exec, to cap
    CPU time and address space so a runaway or memory-bomb script can't
    take down the host. POSIX-only (Linux/macOS) — subprocess.run doesn't
    support preexec_fn at all on Windows, so this is never wired up there
    (see run_code). On Windows dev machines, the subprocess timeout below
    is still the primary safeguard against runaway code."""
    cpu_seconds = getattr(settings, "CODE_EXECUTION_TIMEOUT_SECONDS", 5)
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
    mem_bytes = 256 * 1024 * 1024  # 256MB
    resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))


def run_code(code, stdin_text=""):
    """
    Runs `code` in a subprocess with stdin_text piped in, after a static
    safety check. Returns a CodeExecutionResult. Never raises for
    ordinary code errors (syntax errors, exceptions, timeouts) — those
    are reported in the result instead.
    """
    if not getattr(settings, "CODE_EXECUTION_ENABLED", getattr(settings, "DEBUG", False)):
        return CodeExecutionResult(
            security_error=(
                "Code execution is disabled on this deployment. Configure a dedicated, "
                "isolated code-runner service before enabling public submissions."
            )
        )

    max_source = getattr(settings, "CODE_EXECUTION_MAX_SOURCE_CHARS", 20000)
    max_stdin = getattr(settings, "CODE_EXECUTION_MAX_STDIN_CHARS", 10000)
    if not isinstance(code, str) or len(code) > max_source:
        return CodeExecutionResult(security_error=f"Source code must be at most {max_source} characters.")
    if not isinstance(stdin_text, str) or len(stdin_text) > max_stdin:
        return CodeExecutionResult(security_error=f"Input must be at most {max_stdin} characters.")

    try:
        _static_check(code)
    except CodeSecurityError as exc:
        return CodeExecutionResult(security_error=str(exc))

    timeout = getattr(settings, "CODE_EXECUTION_TIMEOUT_SECONDS", 5)
    max_output = getattr(settings, "CODE_EXECUTION_MAX_OUTPUT_CHARS", 10000)

    try:
        # preexec_fn is POSIX-only; subprocess.run raises ValueError if it's
        # passed at all on Windows, so it must be omitted there rather than
        # just left to fail silently.
        extra_kwargs = {} if IS_WINDOWS else {"preexec_fn": _limit_resources}
        proc = subprocess.run(
            [sys.executable, "-I", "-c", code],
            input=stdin_text,
            capture_output=True,
            text=True,
            timeout=timeout,
            **extra_kwargs,
        )
        return CodeExecutionResult(
            stdout=proc.stdout[:max_output],
            stderr=proc.stderr[:max_output],
        )
    except subprocess.TimeoutExpired:
        return CodeExecutionResult(timed_out=True, stderr="Execution timed out.")
    except Exception as exc:
        logger.exception("Sandbox execution failed unexpectedly")
        return CodeExecutionResult(stderr=f"Execution failed: {exc}")


def run_against_test_cases(code, test_cases):
    """
    Runs code once per test case (each with its own stdin) and returns a
    dict summary: {"passed": bool, "cases": [{"input", "expected", "actual", "passed"}, ...]}
    """
    case_results = []
    all_passed = True

    for case in test_cases:
        stdin_text = case.get("input", "")
        expected = (case.get("expected_output", "") or "").strip()

        exec_result = run_code(code, stdin_text=stdin_text)

        if exec_result.security_error:
            case_results.append({
                "input": stdin_text, "expected": expected, "actual": "",
                "passed": False, "error": exec_result.security_error,
            })
            all_passed = False
            continue

        if exec_result.timed_out:
            case_results.append({
                "input": stdin_text, "expected": expected, "actual": "",
                "passed": False, "error": "Timed out",
            })
            all_passed = False
            continue

        actual = exec_result.stdout.strip()
        passed = actual == expected and not exec_result.stderr
        case_results.append({
            "input": stdin_text, "expected": expected, "actual": actual,
            "passed": passed, "error": exec_result.stderr or "",
        })
        if not passed:
            all_passed = False

    return {"passed": all_passed, "cases": case_results}
