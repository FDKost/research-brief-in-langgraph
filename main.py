import os
import sys

from graph import run_graph

def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py \"<topic>\"")
        sys.exit(1)
    topic = sys.argv[1]
    print(f"Generating research brief for topic: {topic}\n")
    run_graph(topic)

if __name__ == "__main__":
    main()
