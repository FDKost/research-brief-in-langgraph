import os
import logging
from typing import Dict, Any

from langgraph.graph import GraphBuilder
from langchain.chat_models import ChatOpenAI
from langchain.tools.tavily import TavilySearchResults
from langchain.prompts import ChatPromptTemplate

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global LLM and Tavily client
llm = ChatOpenAI(temperature=0)
tavily_search = TavilySearchResults(
    api_key=os.getenv("TAVILY_API_KEY"),
    top_k=3,
    max_results=3,
)

# Node definitions
def outline_generator(state: Dict[str, Any]) -> Dict[str, Any]:
    topic = state["topic"]
    prompt = ChatPromptTemplate.from_template(
        "You are a research assistant. Given the topic: {topic}, generate a concise research plan with 4-5 steps. Return a numbered list."
    )
    chain = prompt | llm
    result = chain.invoke({"topic": topic})
    output = result.content
    outline = []
    for line in output.splitlines():
        line = line.strip()
        if line:
            if line[0].isdigit():
                idx = 0
                while idx < len(line) and (line[idx].isdigit() or line[idx] in ".-"):
                    idx += 1
                step = line[idx:].strip()
                if step:
                    outline.append(step)
            else:
                outline.append(line)
    if not outline:
        outline = [topic]
    state["outline"] = outline
    state["step_index"] = 0
    state["notes"] = []
    logger.info("\nOutline:")
    for i, step in enumerate(outline, 1):
        logger.info(f"{i}. {step}")
    return state

def web_search_node(state: Dict[str, Any]) -> Dict[str, Any]:
    step_index = state["step_index"]
    outline = state["outline"]
    if step_index >= len(outline):
        return state
    query = outline[step_index]
    logger.info(f"\n[Step {step_index+1}] Searching for: {query}")
    try:
        results = tavily_search.run(query)
        state["search_results"] = results
    except Exception as e:
        logger.error(f"Error during web search: {e}")
        state["search_results"] = []
    return state

def note_collector(state: Dict[str, Any]) -> Dict[str, Any]:
    results = state.get("search_results", [])
    if not results:
        note = f"No results found for step {state['step_index']+1}."
    else:
        snippets = "\n".join(
            [
                f"{r.get('title', '')}\n{r.get('snippet', '')}\nURL: {r.get('url', '')}"
                for r in results
            ]
        )
        prompt_template = ChatPromptTemplate.from_template(
            "You are a research assistant. Summarize the following search results into a concise note of 5-8 sentences. Focus on key facts and insights.\n\n{snippets}"
        )
        chain = prompt_template | llm
        result = chain.invoke({"snippets": snippets})
        note = result.content.strip()
    state["notes"].append(note)
    logger.info(f"[Step {state['step_index']+1}] Note:\n{note}\n")
    return state

def check_step(state: Dict[str, Any]) -> Dict[str, Any]:
    state["step_index"] += 1
    return state

def brief_synthesizer(state: Dict[str, Any]) -> Dict[str, Any]:
    outline = state["outline"]
    notes = state["notes"]
    outline_str = "\n".join([f"{i+1}. {step}" for i, step in enumerate(outline)])
    notes_str = "\n".join([f"{i+1}. {note}" for i, note in enumerate(notes)])
    prompt_template = ChatPromptTemplate.from_template(
        "Using the following outline and notes, produce a concise brief of ½–1 page with headings matching the outline steps. The brief should be cohesive and not just a concatenation.\n\nOutline:\n{outline}\n\nNotes:\n{notes}"
    )
    chain = prompt_template | llm
    result = chain.invoke({"outline": outline_str, "notes": notes_str})
    brief = result.content.strip()
    state["final_brief"] = brief
    logger.info("\nFinal Brief:\n")
    logger.info(brief)
    return state

def output_node(state: Dict[str, Any]) -> Dict[str, Any]:
    # Final brief already printed in brief_synthesizer
    return state

# Build the graph
builder = GraphBuilder()
builder.add_node("OutlineGenerator", outline_generator)
builder.add_node("WebSearchNode", web_search_node)
builder.add_node("NoteCollector", note_collector)
builder.add_node("CheckStep", check_step)
builder.add_node("BriefSynthesizer", brief_synthesizer)
builder.add_node("OutputNode", output_node)

builder.add_edge(builder.INIT, "OutlineGenerator")
builder.add_edge("OutlineGenerator", "WebSearchNode")
builder.add_edge("WebSearchNode", "NoteCollector")
builder.add_edge("NoteCollector", "CheckStep")
builder.add_conditional_edge(
    "CheckStep",
    "WebSearchNode",
    "BriefSynthesizer",
    lambda state: state["step_index"] < len(state["outline"]),
)
builder.add_edge("BriefSynthesizer", "OutputNode")
builder.add_edge("OutputNode", builder.END)

graph = builder.compile()

def run_graph(topic: str) -> Dict[str, Any]:
    initial_state = {"topic": topic}
    final_state = graph.invoke(initial_state)
    return final_state
