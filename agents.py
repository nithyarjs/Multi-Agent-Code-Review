import os

from crewai import LLM, Agent, Crew, Process, Task
from dotenv import load_dotenv

from tools import (FENCE, extract_code, run_bandit, run_flake8, run_gcc_check,
                   run_javac_check, run_pylint, run_tests)

load_dotenv()

# Change MODEL_NAME in .env to switch provider, e.g. groq/llama-3.3-70b-versatile
MODEL_NAME = os.getenv("MODEL_NAME", "gemini/gemini-3.5-flash-lite")
API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GROQ_API_KEY")

llm = LLM(model=MODEL_NAME, api_key=API_KEY)


def build_agents(language):
    """Pick analysis tools for the chosen language."""
    if language == "Python":
        error_tools, quality_tools = [run_pylint, run_bandit], [run_flake8]
    elif language == "C":
        error_tools, quality_tools = [run_gcc_check], []
    else:
        error_tools, quality_tools = [run_javac_check], []

    error_agent = Agent(
        role=f"{language} Error Detector",
        goal="Find bugs and security issues using tools, then explain them simply",
        backstory="Senior reviewer who trusts tool output over guesses.",
        tools=error_tools, llm=llm, verbose=True)
    quality_agent = Agent(
        role=f"{language} Quality Reviewer",
        goal="Judge readability, naming and coding style",
        backstory="Strict about clean code.",
        tools=quality_tools, llm=llm)
    fix_agent = Agent(
        role=f"{language} Code Improver",
        goal="Return a corrected version of the code",
        backstory="Writes minimal, clear fixes.", llm=llm)
    test_agent = Agent(
        role="Test Engineer",
        goal="Write 3-5 test cases including edge cases",
        backstory="Thinks about what could break the code.", llm=llm)
    report_agent = Agent(
        role="Report Writer",
        goal="Merge all findings into one student-friendly report",
        backstory="Explains mistakes kindly and clearly.", llm=llm)
    return error_agent, quality_agent, fix_agent, test_agent, report_agent


def review(code: str, language: str = "Python") -> dict:
    fence = FENCE[language]
    error_agent, quality_agent, fix_agent, test_agent, report_agent = build_agents(language)
    block = f"```{fence}\n{code}\n```"

    if language == "Python":
        err_desc = f"Run Pylint and Bandit on this Python code and explain every finding:\n{block}"
        qual_desc = f"Run Flake8 on this Python code and comment on naming and readability:\n{block}"
        fix_hint = ""
        test_desc = ("Write pytest tests for the corrected code. "
                     "Import with `from submission import *`. Return only code in one ```python block.")
    else:
        err_desc = (f"Run the compiler check tool on this {language} code and explain every "
                    f"error and warning. Also point out logic and security problems you notice:\n{block}")
        qual_desc = (f"No linter is available. Review this {language} code yourself for naming, "
                     f"indentation and readability:\n{block}")
        fix_hint = (" The program must read from standard input and print to standard output."
                    " Keep the same class name if it is Java.")
        test_desc = ("Create 3 to 5 test cases for the corrected program. Return ONLY a JSON array "
                     "in one ```json block. Each item has \"input\" (text sent to the program's "
                     "standard input, empty string if none) and \"expected\" (the exact text the "
                     "program prints).")

    t_err = Task(description=err_desc,
                 expected_output="Bulleted list of issues with line numbers and severity",
                 agent=error_agent, async_execution=True)
    t_qual = Task(description=qual_desc,
                  expected_output="Bulleted style and readability comments",
                  agent=quality_agent, async_execution=True)
    t_fix = Task(
        description=f"Fix all issues found.{fix_hint} Original code:\n{block}",
        expected_output=f"Only the corrected code in one ```{fence} block",
        agent=fix_agent, context=[t_err, t_qual])
    t_test = Task(description=test_desc,
                  expected_output="Only the test code or JSON in one code block",
                  agent=test_agent, context=[t_fix])

    Crew(agents=[error_agent, quality_agent, fix_agent, test_agent],
         tasks=[t_err, t_qual, t_fix, t_test],
         process=Process.sequential, tracing=False).kickoff()

    fixed = extract_code(t_fix.output.raw)
    tests = extract_code(t_test.output.raw) if language == "Python" else t_test.output.raw
    test_result = run_tests(language, fixed, tests)  # real execution, not LLM-made-up

    t_rep = Task(
        description=(f"Write the final Markdown review report for this {language} program.\n\n"
                     f"ERRORS:\n{t_err.output.raw}\n\nSTYLE:\n{t_qual.output.raw}\n\n"
                     f"TEST RESULTS:\n{test_result}\n\n"
                     "Sections: Summary, Errors, Style, Test Results, "
                     "Score out of 100 with a one-line reason."),
        expected_output="Markdown report", agent=report_agent)
    report = Crew(agents=[report_agent], tasks=[t_rep], tracing=False).kickoff()

    return {"language": language, "errors": t_err.output.raw, "style": t_qual.output.raw,
            "fixed": fixed, "tests": tests, "test_result": test_result,
            "report": report.raw}
