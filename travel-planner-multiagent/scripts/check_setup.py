"""Check that your environment is ready.

    python scripts/check_setup.py           # Python version, packages, API keys
    python scripts/check_setup.py --online  # also verifies each API key with a tiny request
"""
import argparse
import importlib.util
import json
import os
import sys
import urllib.request

OK, FAIL = "[ OK ]", "[FAIL]"
PACKAGES = {
    "langgraph": "langgraph", "langchain": "langchain", "langchain-openai": "langchain_openai",
    "langchain-tavily": "langchain_tavily", "deepagents": "deepagents", "tavily-python": "tavily",
    "google-search-results": "serpapi", "python-dotenv": "dotenv", "ipykernel": "ipykernel",
}
KEYS = ("OPENAI_API_KEY", "TAVILY_API_KEY", "SERPAPI_API_KEY")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--online", action="store_true", help="verify API keys with tiny live requests")
    online = parser.parse_args().online
    problems = 0

    v = sys.version_info
    py_ok = v >= (3, 10)
    print(f"{OK if py_ok else FAIL} Python {v.major}.{v.minor}.{v.micro} ({sys.executable})")
    if not py_ok:
        print("       LangGraph 1.x needs Python 3.10+")
        problems += 1

    for pkg, mod in PACKAGES.items():
        found = importlib.util.find_spec(mod) is not None
        problems += not found
        print(f"{OK if found else FAIL} package {pkg}" + ("" if found else "  -> pip install -r requirements.txt"))

    try:
        from dotenv import find_dotenv, load_dotenv
        env_path = find_dotenv(usecwd=True)
        load_dotenv(env_path)
        # A missing .env is only a problem if the keys aren't set some other way (checked below)
        print(f"{OK if env_path else '[NOTE]'} .env file {env_path or 'not found -> copy .env.example to .env'}")
    except ImportError:
        pass

    for k in KEYS:
        val = os.getenv(k, "")
        problems += not val
        print(f"{OK if val else FAIL} {k} " + (f"set ({val[:6]}...)" if val else "missing"))

    if online and not problems:
        print("\nVerifying API keys online...")
        problems += not check("OpenAI", _openai)
        problems += not check("Tavily", _tavily)
        problems += not check("SerpAPI", _serpapi)

    print("\nAll good - you're ready to go!" if not problems else f"\n{problems} problem(s) found - fix them and re-run.")
    sys.exit(1 if problems else 0)


def check(name, fn):
    try:
        detail = fn()
        print(f"{OK} {name}: {detail}")
        return True
    except Exception as e:
        print(f"{FAIL} {name}: {str(e)[:200]}")
        return False


def _openai():
    from langchain_openai import ChatOpenAI
    model = os.getenv("OPENAI_MODEL", "gpt-4o")
    ChatOpenAI(model=model, max_tokens=5).invoke("Reply with OK")
    return f"model {model} responded"


def _tavily():
    from tavily import TavilyClient
    r = TavilyClient(api_key=os.environ["TAVILY_API_KEY"]).search("Eiffel Tower", max_results=1)
    return f"{len(r.get('results', []))} result(s)"


def _serpapi():
    # account endpoint: validates the key without using a search credit
    url = "https://serpapi.com/account.json?api_key=" + os.environ["SERPAPI_API_KEY"]
    with urllib.request.urlopen(url, timeout=20) as resp:
        data = json.load(resp)
    if "error" in data:
        raise RuntimeError(data["error"])
    return f"{data.get('total_searches_left', '?')} searches left this month"


if __name__ == "__main__":
    main()
