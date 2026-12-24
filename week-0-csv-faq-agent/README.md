# Hello Agent: CSV FAQ Agent

Upload CSV files, ask a question in plain English, and get an answer taken only
from those files. If the answer isn't there, the agent is told to say so.

This is the Week 0 mini project from the *Applied Agentic AI for SWEs* course.
The assignment, starter notebook and sample datasets come from the course.

## Run the web app

You need Python 3.10+ and an OpenAI API key.

```bash
cd week-0-csv-faq-agent
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Paste your key in the sidebar, upload the files from `Datasets/`, and try:

- What is the return policy for electronics?
- What are the visiting hours in the hospital?
- What is the API rate limit for the free plan?
- Who won the last cricket world cup? (not in the files)

## How it works

1. `app.py` reads each uploaded CSV into a pandas data frame and shows a preview.
2. `faq_agent.py` builds a system prompt that lists the files and sets the
   data-only rules.
3. A LangChain data frame agent (`gpt-4o-mini`, temperature 0) writes pandas code
   to search the data, runs it, and turns the result into an answer.

`Hello_Agent_CSV_FAQ_Agent.ipynb` is the notebook version, with a chat loop.

## Limits

- **Run it only on your own computer, with files you trust.** The agent runs
  Python code written by the model, with no sandbox. Don't host it publicly.
- File previews and search results are sent to OpenAI, so don't upload
  confidential data.
- The data-only rule is a prompt instruction, not a guarantee. Check important
  answers against the file.
- Each question is separate: the web app doesn't remember earlier ones.
