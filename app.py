import difflib

import streamlit as st

from agents import review
from tools import FENCE, LANGUAGES

st.set_page_config(page_title="Code Review Assistant", layout="wide")
st.title("Multi-Agent Code Review Assistant")
st.caption("Languages: Python, C, Java. Agents: Error Detector, Quality Reviewer, "
           "Code Improver, Test Engineer, Report Writer.")

language = st.selectbox("Language", LANGUAGES)
if language == "C":
    st.info("C and Java programs should read input from the keyboard (stdin) and print "
            "results, so the tests can run them. Needs gcc installed.")
elif language == "Java":
    st.info("Java needs the JDK installed (javac and java). Use a main method that reads "
            "from System.in and prints results.")

code = st.text_area(f"Paste your {language} code", height=300)

if st.button("Review my code") and code.strip():
    try:
        with st.spinner("Agents are reviewing..."):
            res = review(code, language)
    except Exception as e:  # rate limits, bad API key, etc.
        st.error(f"Review failed: {e}")
        st.stop()

    fence = FENCE[language]
    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        ["Report", "Errors & Style", "Fixed Code", "Diff", "Tests"])
    with tab1:
        st.markdown(res["report"])
        st.download_button("Download report", res["report"], "review_report.md")
    with tab2:
        st.subheader("Errors")
        st.markdown(res["errors"])
        st.subheader("Style")
        st.markdown(res["style"])
    with tab3:
        st.code(res["fixed"], language=fence)
    with tab4:
        diff = difflib.unified_diff(code.splitlines(), res["fixed"].splitlines(),
                                    "original", "fixed", lineterm="")
        st.code("\n".join(diff) or "No changes", language="diff")
    with tab5:
        st.code(res["tests"], language="python" if language == "Python" else "json")
        st.text(res["test_result"])
