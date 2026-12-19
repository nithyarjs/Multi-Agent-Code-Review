import os
import re
import subprocess
import sys
import tempfile

from crewai.tools import tool


def _run(cmd, cwd, timeout=20):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout + r.stderr).strip() or "No issues found."
    except subprocess.TimeoutExpired:
        return "Timed out (possible infinite loop)."


def _with_file(code, cmd):
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "submission.py"), "w", encoding="utf-8") as f:
            f.write(code)
        return _run(cmd + ["submission.py"], d)


@tool("run_pylint")
def run_pylint(code: str) -> str:
    """Run Pylint on Python code and return the findings."""
    return _with_file(code, [sys.executable, "-m", "pylint", "--disable=C0114,C0116"])


@tool("run_bandit")
def run_bandit(code: str) -> str:
    """Run Bandit security scan on Python code."""
    return _with_file(code, [sys.executable, "-m", "bandit", "-q"])


@tool("run_flake8")
def run_flake8(code: str) -> str:
    """Run Flake8 style check on Python code."""
    return _with_file(code, [sys.executable, "-m", "flake8"])


def extract_code(text: str) -> str:
    """Pull the first ```python block out of an LLM reply."""
    m = re.search(r"```(?:python)?\n(.*?)```", text, re.S)
    return m.group(1) if m else text


def run_pytest(fixed_code: str, test_code: str) -> str:
    """Run LLM-written tests against the fixed code in a temp directory."""
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "submission.py"), "w", encoding="utf-8") as f:
            f.write(fixed_code)
        with open(os.path.join(d, "test_submission.py"), "w", encoding="utf-8") as f:
            f.write(test_code)
        return _run([sys.executable, "-m", "pytest", "-q", "--tb=short"], d, timeout=30)
