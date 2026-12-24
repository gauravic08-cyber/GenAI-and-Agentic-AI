"""Hello Agent: ask questions about CSV files. Run with: streamlit run app.py"""

import logging
import os

import pandas as pd
import streamlit as st

from faq_agent import ask

st.set_page_config(page_title="Hello Agent", page_icon="📄")
st.title("Hello Agent")
st.write("Upload your CSV files, then ask a question. Answers come only from your files.")

with st.sidebar:
    api_key = st.text_input(
        "OpenAI API key",
        type="password",
        help="Used for this session only. Leave empty to use OPENAI_API_KEY.",
    ) or os.environ.get("OPENAI_API_KEY", "")

uploads = st.file_uploader("CSV files", type="csv", accept_multiple_files=True)

tables: dict[str, pd.DataFrame] = {}
for number, upload in enumerate(uploads, start=1):
    name = upload.name if upload.name not in tables else f"{number}-{upload.name}"
    try:
        tables[name] = pd.read_csv(upload)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError):
        st.error(f"Could not read {upload.name}. Check that it is a valid UTF-8 CSV file.")

for name, table in tables.items():
    with st.expander(f"{name} ({len(table)} rows)"):
        st.dataframe(table.head())

with st.form("question_form"):
    question = st.text_input(
        "Your question", placeholder="What is the return policy for electronics?"
    )
    submitted = st.form_submit_button("Ask")

if submitted:
    if not tables:
        st.warning("Upload at least one CSV file first.")
    elif not question.strip():
        st.warning("Type a question first.")
    elif not api_key:
        st.warning("Add your OpenAI API key in the sidebar.")
    else:
        try:
            with st.spinner("Searching your files..."):
                answer = ask(question.strip(), tables, api_key)
            st.subheader("Answer")
            st.text(answer)
        except Exception:
            logging.exception("Question failed")
            st.error("Could not get an answer. Check your API key and OpenAI credit, "
                     "then try again. Details are in the terminal.")
