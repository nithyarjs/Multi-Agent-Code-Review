# Multi-Agent Code Review Assistant

Paste Python code; five CrewAI agents review it and return errors, style comments,
a fixed version, a diff, real pytest results and a scored report.

## Flow
Code -> Error Detector (Pylint + Bandit) -> Quality Reviewer (Flake8)
     -> Code Improver -> Test Engineer -> pytest run -> Report Writer -> Streamlit

## Setup
```bash
python -m venv venv
venv\Scripts\activate            # Windows  (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env           # Mac/Linux: cp .env.example .env
# open .env and paste your Gemini or Groq API key
streamlit run app.py
```

## Try it
Paste the contents of `samples/buggy.py`.

## Troubleshooting
- Rate-limit errors on the free tier: switch to a Groq model via MODEL_NAME, or retry after a minute.
- CrewAI errors after upgrading: run `pip freeze > requirements.txt` once it works so versions are pinned.
- Model not found: change MODEL_NAME in .env to a model your key supports.
- Code runs only in temporary folders with a timeout; do not paste untrusted code you would not run yourself.

## Files
- app.py: Streamlit UI
- agents.py: agents, tasks, crews
- tools.py: Pylint/Bandit/Flake8/pytest wrappers
