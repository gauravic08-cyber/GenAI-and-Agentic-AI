"""Command-line chat for the travel planner.

    python -m travel_planner                      # interactive chat (memory across turns)
    python -m travel_planner -q "Plan 3 days in Rome"   # single question
"""
import argparse
import uuid

from langgraph.types import Command

from . import build_graph, new_turn


def run_turn(graph, user_input, config, interactive=True):
    """Run one turn, handling human-in-the-loop pauses."""
    result = graph.invoke(new_turn(user_input), config=config)

    # The search agent may pause to ask for missing details (interrupt)
    while result.get("__interrupt__"):
        question = result["__interrupt__"][0].value
        print(f"\n[{question['agent']} needs more details]\n{question['question']}\n")
        if not interactive:
            print("(single-question mode: re-run with all details included)")
            return
        answer = input("Your answer: ").strip()
        result = graph.invoke(Command(resume=answer), config=config)

    tasks = ", ".join(t["source"].replace("_node", "") for t in result.get("tasks", []))
    print(f"\n[agents used: {tasks}]\n")
    print(result["final_answer"])


def main():
    parser = argparse.ArgumentParser(description="Multi-Agent Travel Planner (LangGraph)")
    parser.add_argument("-q", "--query", help="Ask a single question and exit")
    args = parser.parse_args()

    graph = build_graph()
    config = {"configurable": {"thread_id": f"cli-{uuid.uuid4().hex[:8]}"}}

    if args.query:
        run_turn(graph, args.query, config, interactive=False)
        return

    print("Multi-Agent Travel Planner - type 'exit' to quit.\n")
    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if user_input.lower() in {"exit", "quit", "q"}:
            break
        if user_input:
            run_turn(graph, user_input, config)


if __name__ == "__main__":
    main()
