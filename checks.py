"""Core checks with no CrewAI dependency, so they can be tested on their own."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

LANGUAGES = ["Python", "C", "Java"]
FENCE = {"Python": "python", "C": "c", "Java": "java"}


def _run(cmd, cwd, timeout=20, stdin=None):
    try:
        r = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True,
                           text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return -1, "Timed out (possible infinite loop)."
    except OSError as e:
        return -1, f"Could not run {cmd[0]}: {e}"


def _write(folder, name, text):
    with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
        f.write(text)


# ---------- Python ----------
def _py_tool(code, args):
    with tempfile.TemporaryDirectory() as d:
        _write(d, "submission.py", code)
        _, out = _run([sys.executable, "-m"] + args + ["submission.py"], d)
        return out or "No issues found."


def pylint_check(code):
    return _py_tool(code, ["pylint", "--disable=C0114,C0116"])


def bandit_check(code):
    return _py_tool(code, ["bandit", "-q"])


def flake8_check(code):
    return _py_tool(code, ["flake8"])


def run_pytest(fixed_code, test_code):
    with tempfile.TemporaryDirectory() as d:
        _write(d, "submission.py", fixed_code)
        _write(d, "test_submission.py", test_code)
        _, out = _run([sys.executable, "-m", "pytest", "-q", "--tb=short"], d, timeout=30)
        return out or "No output from pytest."


# ---------- C and Java ----------
def java_class_name(code):
    m = re.search(r"public\s+(?:final\s+)?class\s+(\w+)", code)
    return m.group(1) if m else "Main"


def gcc_check(code):
    gcc = shutil.which("gcc")
    if not gcc:
        return "gcc not found. Install a C compiler (MinGW-w64 or MSYS2 on Windows)."
    with tempfile.TemporaryDirectory() as d:
        _write(d, "submission.c", code)
        _, out = _run([gcc, "-Wall", "-Wextra", "-O2", "-c", "submission.c", "-o", "submission.o"], d)
        return out or "No issues found."


def javac_check(code):
    javac = shutil.which("javac")
    if not javac:
        return "javac not found. Install the JDK (Java Development Kit)."
    name = java_class_name(code)
    with tempfile.TemporaryDirectory() as d:
        _write(d, f"{name}.java", code)
        _, out = _run([javac, "-Xlint:all", f"{name}.java"], d)
        return out or "No issues found."


def _compile(language, code, d):
    """Compile in folder d. Returns (run_command, error_text)."""
    if language == "C":
        gcc = shutil.which("gcc")
        if not gcc:
            return None, "gcc not found. Install a C compiler."
        _write(d, "submission.c", code)
        exe = os.path.join(d, "prog.exe" if os.name == "nt" else "prog")
        rc, out = _run([gcc, "submission.c", "-o", exe], d, timeout=30)
        return ([exe], None) if rc == 0 else (None, out)
    javac, java = shutil.which("javac"), shutil.which("java")
    if not (javac and java):
        return None, "JDK not found. Install Java (javac and java)."
    name = java_class_name(code)
    _write(d, f"{name}.java", code)
    rc, out = _run([javac, f"{name}.java"], d, timeout=30)
    return ([java, "-cp", d, name], None) if rc == 0 else (None, out)


# ---------- helpers shared by all languages ----------
def extract_code(text):
    """Return the first fenced code block of any language, else the text itself."""
    m = re.search(r"```[A-Za-z+#]*\n(.*?)```", text, re.S)
    return m.group(1) if m else text


def extract_json(text):
    m = re.search(r"```(?:json)?\n(.*?)```", text, re.S)
    if m:
        return m.group(1)
    start, end = text.find("["), text.rfind("]")
    return text[start:end + 1] if start != -1 and end > start else text


def run_program_tests(language, code, tests_text):
    """Compile a C/Java program and run each {input, expected} case."""
    try:
        cases = json.loads(extract_json(tests_text))
        if not isinstance(cases, list) or not cases:
            raise ValueError
    except ValueError:
        return "Could not read the test cases (invalid JSON)."
    with tempfile.TemporaryDirectory() as d:
        cmd, err = _compile(language, code, d)
        if err:
            return f"Compile failed:\n{err}"
        lines, passed = [], 0
        for i, case in enumerate(cases, 1):
            given = str(case.get("input", ""))
            expected = str(case.get("expected", "")).strip()
            _, got = _run(cmd, d, timeout=10, stdin=given)
            ok = got.strip() == expected
            passed += ok
            lines.append(f"Test {i}: {'PASS' if ok else 'FAIL'}"
                         + ("" if ok else f" | input={given!r} expected={expected!r} got={got.strip()[:200]!r}"))
        return "\n".join(lines) + f"\n{passed}/{len(cases)} tests passed"


def run_tests(language, fixed_code, tests_text):
    if language == "Python":
        return run_pytest(fixed_code, tests_text)
    return run_program_tests(language, fixed_code, tests_text)
