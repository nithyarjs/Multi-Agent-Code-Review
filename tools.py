"""CrewAI tool wrappers around checks.py."""
from crewai.tools import tool

import checks
from checks import FENCE, LANGUAGES, extract_code, run_tests  # noqa: F401  (re-exported)


@tool("run_pylint")
def run_pylint(code: str) -> str:
    """Run Pylint on Python code and return the findings."""
    return checks.pylint_check(code)


@tool("run_bandit")
def run_bandit(code: str) -> str:
    """Run Bandit security scan on Python code."""
    return checks.bandit_check(code)


@tool("run_flake8")
def run_flake8(code: str) -> str:
    """Run Flake8 style check on Python code."""
    return checks.flake8_check(code)


@tool("run_gcc_check")
def run_gcc_check(code: str) -> str:
    """Compile C code with gcc warnings enabled and return errors and warnings."""
    return checks.gcc_check(code)


@tool("run_javac_check")
def run_javac_check(code: str) -> str:
    """Compile Java code with javac lint warnings enabled and return errors and warnings."""
    return checks.javac_check(code)
