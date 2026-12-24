# GenAI & Agentic AI

Projects on retrieval-augmented generation (RAG), LLM agents and multi-agent
systems, in Python.

| Project | What it does | Built with |
|---|---|---|
| [AxiomCart AI assistant](axiomcart-ai-assistant/) | Shopping assistant where a router sends each question to a product agent, a support agent or both. Supports text and voice. | LangGraph, LangChain, ChromaDB, OpenAI |
| [Hello Agent](week-0-csv-faq-agent/) | Web app that answers questions from uploaded CSV files | Streamlit, LangChain, pandas, OpenAI |
| [SupportDesk RAG workshop](supportdesk-rag-workshop/) | Six modules on support tickets: embeddings, chunking, indexing, RAG pipeline, evaluation and agentic RAG | LangChain, LlamaIndex, FAISS, ChromaDB, OpenAI |
| [Agentic AI foundations](agentic-ai/foundations-and-reflex-agents/) | Notebooks on calling LLMs, a CSV agent and a CRM lead qualifier agent | OpenAI function calling, LangChain, OpenRouter |

## About me

I'm Gaurav Karolia, a senior data engineer and technical lead with 15+ years of
experience in banking, payments and anti-money laundering (AML) data. I'm now
building on that with generative AI and agentic AI.

- **Data engineering:** Snowflake, SQL/T-SQL, dbt, Airflow, SSIS
- **GenAI projects here:** LangGraph, LangChain, RAG, OpenAI, Streamlit
- **Connect:** [LinkedIn](https://www.linkedin.com/in/gaurav-karolia-6a092255/)

## Getting started

```bash
git clone https://github.com/gauravic08-cyber/GenAI-and-Agentic-AI.git
```

Each project has its own README and dependencies, so use a separate virtual
environment for each one. All of them need an OpenAI API key. Keep keys in a
`.env` file or in Colab Secrets, and never commit them.

Source credits are in each project's README.
