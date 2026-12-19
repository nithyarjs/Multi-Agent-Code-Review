import difflib

import streamlit as st

from agents import review

st.set_page_config(page_title="Code Review Assistant", layout="wide")
st.title("Multi-Agent Code Review Assistant")
st.caption("Python only. Agents: Error Detector, Quality Reviewer, Code Improver, "
           "Test Engineer, Report Writer.")

code = st.text_area("Paste your Python code", height=300)

if st.button("Review my code") and code.strip():
    try:
        with st.spinner("Agents are reviewing..."):
            res = review(code)
    except Exception as e:  # rate limits, bad API key, etc.
        st.error(f"Review failed: {e}")
        st.stop()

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
        st.code(res["fixed"], language="python")
    with tab4:
        diff = difflib.unified_diff(code.splitlines(), res["fixed"].splitlines(),
                                    "original", "fixed", lineterm="")
        st.code("\n".join(diff) or "No changes", language="diff")
    with tab5:
        st.code(res["tests"], language="python")
        st.text(res["test_result"])
