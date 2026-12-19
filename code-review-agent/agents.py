import os

from crewai import LLM, Agent, Crew, Process, Task
from dotenv import load_dotenv

from tools import extract_code, run_bandit, run_flake8, run_pylint, run_pytest

load_dotenv()

# Change MODEL_NAME in .env to switch provider, e.g. groq/llama-3.3-70b-versatile
MODEL_NAME = os.getenv("MODEL_NAME", "gemini/gemini-2.0-flash")
API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GROQ_API_KEY")

llm = LLM(model=MODEL_NAME, api_key=API_KEY)

error_agent = Agent(
    role="Error Detector",
    goal="Find bugs and security issues using tools, then explain them simply",
    backstory="Senior reviewer who trusts tool output over guesses.",
    tools=[run_pylint, run_bandit], llm=llm, verbose=True)

quality_agent = Agent(
    role="Quality Reviewer",
    goal="Judge readability, naming and PEP8 style",
    backstory="Strict about clean code.",
    tools=[run_flake8], llm=llm)

fix_agent = Agent(
    role="Code Improver",
    goal="Return a corrected version of the code",
    backstory="Writes minimal, clear fixes.", llm=llm)

test_agent = Agent(
    role="Test Engineer",
    goal="Write 3-5 pytest cases including edge cases",
    backstory="Thinks about what could break the code.", llm=llm)

report_agent = Agent(
    role="Report Writer",
    goal="Merge all findings into one student-friendly report",
    backstory="Explains mistakes kindly and clearly.", llm=llm)


def review(code: str) -> dict:
    t_err = Task(
        description=("Run Pylint and Bandit on this code and explain every finding:\n"
                     f"```python\n{code}\n```"),
        expected_output="Bulleted list of issues with line numbers and severity",
        agent=error_agent)
    t_qual = Task(
        description=("Run Flake8 on this code and comment on naming and readability:\n"
                     f"```python\n{code}\n```"),
        expected_output="Bulleted style and readability comments",
        agent=quality_agent)
    t_fix = Task(
        description=f"Fix all issues found. Original code:\n```python\n{code}\n```",
        expected_output="Only the corrected code in one ```python block",
        agent=fix_agent, context=[t_err, t_qual])
    t_test = Task(
        description=("Write pytest tests for the corrected code. "
                     "Import with `from submission import *`."),
        expected_output="Only the test code in one ```python block",
        agent=test_agent, context=[t_fix])

    Crew(agents=[error_agent, quality_agent, fix_agent, test_agent],
         tasks=[t_err, t_qual, t_fix, t_test],
         process=Process.sequential).kickoff()

    fixed = extract_code(t_fix.output.raw)
    tests = extract_code(t_test.output.raw)
    test_result = run_pytest(fixed, tests)  # real execution, not LLM-made-up

    t_rep = Task(
        description=(f"Write the final Markdown review report.\n\nERRORS:\n{t_err.output.raw}\n\n"
                     f"STYLE:\n{t_qual.output.raw}\n\nTEST RESULTS:\n{test_result}\n\n"
                     "Sections: Summary, Errors, Style, Test Results, "
                     "Score out of 100 with a one-line reason."),
        expected_output="Markdown report", agent=report_agent)
    report = Crew(agents=[report_agent], tasks=[t_rep]).kickoff()

    return {"errors": t_err.output.raw, "style": t_qual.output.raw,
            "fixed": fixed, "tests": tests, "test_result": test_result,
            "report": report.raw}
