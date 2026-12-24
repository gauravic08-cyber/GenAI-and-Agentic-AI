# Agentic AI Foundations and Reflex Agents

Class notebooks from a live *Agentic AI Foundations and Reflex Agents* course
session (October 2026). The notebooks come from the course.

| Notebook | What it shows |
|---|---|
| [01_calling_llms](01_calling_llms.ipynb) | Calling OpenAI, Anthropic and Gemini with their own SDKs, and many models through OpenRouter |
| [02_csv_faq_agent](02_csv_faq_agent.ipynb) | A LangChain agent that answers questions from four CSV files |
| [03_crm_lead_qualifier_agent](03_crm_lead_qualifier_agent.ipynb) | A sales lead agent built with OpenAI function calling and a think, act, observe loop (mock data) |

A finished web app version of the CSV agent is in
[week-0-csv-faq-agent](../../week-0-csv-faq-agent/).

## Run

Open a notebook in Google Colab and add your keys under **Secrets** (the key
icon on the left):

- `OPENAI_APIKEY`: all notebooks
- `CLAUDE_APIKEY`, `GEMINI_APIKEY`, `OPENROUTER_APIKEY`: notebook 01 only
