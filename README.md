# Research Brief in LangGraph

## Requirements
- [high] State Definition: Define BriefState TypedDict with fields: topic (str), outline (list[str] | None), step_index (int), notes (list[str]), final_brief (str | None).
- [high] Outline Node: LLM node that generates 4–5 research plan points based on the topic.
- [high] Research Step Node: For each outline point, perform a single web search via Tavily and produce a brief note (5–8 sentences).
- [high] Synthesize Node: Combine all notes into a cohesive brief with appropriate headings, not just concatenation.
- [high] Graph Flow: START → outline → research_step → loop until step_index >= len(outline) → synthesize → END.
- [normal] Demo Output: Console output should display the outline, each step’s note prefixed with [Step i], and the final brief.
- [high] Tavily Integration: Use real web search results; avoid fabricated links.
- [high] Submission: Provide a README and ensure the project runs successfully.
