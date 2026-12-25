# Multi-Agent Travel Planner (LangGraph)

A travel assistant made of several cooperating AI agents. You can ask it for an itinerary, live flights, live hotels, or all three at once. It works out which agents are needed, runs them **in parallel** and merges their answers into one plan.

```
                    START
                      │
               ┌──────▼──────┐   reads recent conversation, splits the request
               │ orchestrator │   into tasks (structured output)
               └──────┬──────┘
          Send() fan-out ─ agents run in PARALLEL
          ┌───────────┴────────────┐
 ┌────────▼────────┐      ┌────────▼─────────┐
 │  search agent   │◄─┐   │  planner agent   │◄─┐
 └────────┬────────┘  │   └────────┬─────────┘  │
 ┌────────▼────────┐  │   ┌────────▼─────────┐  │
 │ search tools    ├──┘   │ planner tools    ├──┘
 │ flights, hotels │      │ web search,      │
 │ ask_user (HITL) │      │ itinerary deep   │
 └─────────────────┘      │ agent (as a tool)│
                          └──────────────────┘
          └───────────┬────────────┘
               ┌──────▼──────┐   waits for ALL branches (defer=True),
               │ synthesizer  │   merges the answers
               └──────┬──────┘
                     END
```

## What you'll learn

| Concept | Where |
|---|---|
| Custom tools with Pydantic input schemas | `travel_planner/tools.py` |
| Prebuilt ReAct agents (`create_agent`) | `travel_planner/agents.py` |
| Deep Agents and **agent-as-a-tool** (hierarchical agents) | `travel_planner/agents.py` |
| Graph **state and reducers** (`operator.add`, `add_messages`, custom reducer) | `travel_planner/state.py` |
| **Orchestrator–worker** pattern with structured-output routing | `travel_planner/nodes.py` |
| **Parallel fan-out with `Send`** and fan-in with `defer=True` | `nodes.py`, `graph.py` |
| Hand-written tool loops | `nodes.py` |
| **Persistence and conversation memory** (checkpointer + `thread_id`) | `graph.py` |
| **Human-in-the-loop** with `interrupt()` and `Command(resume=...)` | `nodes.py`, `__main__.py` |

The **notebook** builds everything step by step and is best for learning. The **`travel_planner` package** contains the same code split into modules, with a command-line chat.

---

## 1. Prerequisites

- **Python 3.10 or newer** (tested on 3.11). Check with `python --version`.
- **VS Code** with the **Python** and **Jupyter** extensions. VS Code suggests them when you open this folder.
- **API keys:**

| Key | Get it at | Used for |
|---|---|---|
| `OPENAI_API_KEY` | https://platform.openai.com/api-keys | The LLM (gpt-4o) |
| `TAVILY_API_KEY` | https://app.tavily.com (free tier) | Web search |
| `SERPAPI_API_KEY` | https://serpapi.com/manage-api-key (free: 250 searches/month) | Google Flights and Google Hotels |

## 2. Setup

Open a terminal in this folder (in VS Code: **Terminal → New Terminal**).

**Windows (PowerShell)**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```
If PowerShell blocks the activate script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

**Using conda instead?**
```bash
conda create -n travel_agents python=3.11 -y
conda activate travel_agents
pip install -r requirements.txt
```

Next, open `.env` and paste in your three keys. `.env` is git-ignored, so your keys stay on your machine.

Finally, check everything:
```bash
python scripts/check_setup.py --online
```
You should see `[ OK ]` on every line, ending with **"All good - you're ready to go!"**

## 3. Run it

### Option A: the notebook
1. Open `notebooks/Multi_Agent_Travel_Planner_V2.ipynb`.
2. Click **Select Kernel** (top right), choose **Python Environments…**, then pick `.venv` (or your conda env).
3. Click **Run All**, or run the cells one at a time as you follow along.

The notebook also works on **Google Colab**. Upload it and add your keys under **Colab → 🔑 Secrets**. The first cell installs the packages automatically.

### Option B: command-line chat
```bash
python -m travel_planner
```
```
You: What is the best time to visit Jaipur?
You: Major historical sites there?          <- memory: "there" is understood as Jaipur
You: Find me a hotel in London for a weekend trip
[search_agent needs more details]           <- human-in-the-loop pause
Your answer: 2027-01-22 to 2027-01-24, 1 adult, 1 room, 4-star, up to $300/night
```
Single question:
```bash
python -m travel_planner -q "Plan a 3-day trip to Rome for a food lover"
```
In VS Code you can also use **Run and Debug → "Travel Planner: chat (CLI)"**.

## 4. Example prompts

| Prompt | Agents used |
|---|---|
| "What is the best season to visit Jodhpur?" | planner |
| "Plan a 2-day itinerary for Agra for a history lover" | planner, which calls the itinerary deep agent |
| "Find one-way flights from JFK to CDG on 2027-01-21 for 1 adult" | search |
| "I'm planning a 5-day solo trip to Paris from 2027-01-21 to 2027-01-26. Create a day-by-day itinerary, find one-way flights from JFK to CDG on 2027-01-21 for 1 adult, and hotels in Paris for 1 adult, 1 room, check-in 2027-01-21, check-out 2027-01-26, 4-star or above, up to $250/night." | search + planner in parallel, then synthesizer |
| "Find me a hotel in London for a weekend trip" | search, which pauses to ask you for details |

> **Use future dates.** Google Flights and Hotels return nothing for dates that have already passed.

## 5. Project structure

```
travel-planner-multiagent/
├── notebooks/
│   └── Multi_Agent_Travel_Planner_V2.ipynb   # step-by-step build (VS Code or Colab)
├── travel_planner/                        # the same system as a Python package
│   ├── config.py      # loads .env, creates the chat models
│   ├── prompts.py     # all system prompts
│   ├── tools.py       # Tavily search, flight & hotel search (SerpAPI), ask_user
│   ├── agents.py      # itinerary deep agent (+ as a tool), stand-alone agents
│   ├── state.py       # graph state, reducers, router output schema
│   ├── nodes.py       # orchestrator, Send dispatch, agent/tool nodes, synthesizer
│   ├── graph.py       # builds and compiles the graph
│   └── __main__.py    # command-line chat (python -m travel_planner)
├── scripts/
│   └── check_setup.py # verifies Python, packages and API keys
├── .vscode/           # recommended extensions, settings, run configurations
├── .env.example       # template for your API keys
└── requirements.txt   # pinned, tested package versions
```

## 6. Troubleshooting

| Symptom | Fix |
|---|---|
| `Missing API key(s): ...` | Create `.env` in the repo root (copy `.env.example`) and fill in the keys |
| Search agent says "issue with the API key" | Check `SERPAPI_API_KEY`. A real key is 64 characters. Run `python scripts/check_setup.py --online` |
| On Colab, the wrong key is used | Colab Secrets take priority. The keys cell prints where each key came from; update or delete the old secret |
| "No flights found" / "No hotels found" | Use future dates and specific airport codes (JFK, CDG, ...) |
| `Python ... is too old` / import errors in the notebook | The wrong kernel is selected. Choose `.venv` via **Select Kernel** |
| Notebook output cut off | Click **"View as a scrollable element"**. The repo's `.vscode/settings.json` already raises the limit |
| `ModuleNotFoundError: travel_planner` | Run commands from the repo root with the virtual environment activated |

